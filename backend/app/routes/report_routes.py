import os
import io
import csv
import zipfile
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from backend.app.config.settings import settings
from backend.app.config.database import get_db
from backend.app.models.models import (
    Report, ReportStatus, Student, College, User, UserRole,
    AssessmentResult, AssessmentCategory, PsychometricResult,
    SkillGap, CareerAnalysis, Resume, BatchStudent
)
from backend.app.schemas.schemas import APIResponse, ReportStatusUpdate, ZipDownloadRequest
from backend.app.auth.security import (
    get_current_user, require_admin, require_tpo, verify_college_access, verify_student_access
)
from backend.app.reports.pdf_generator import generate_student_pdf_report, resolve_report_file_path
from backend.app.ai.ai_service import ai_service
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="/reports", tags=["Reports & Publishing"])

REPORTS_DIR = Path(settings.UPLOAD_DIR) / "reports"
os.makedirs(REPORTS_DIR, exist_ok=True)

@router.post("/generate/{student_id}", response_model=APIResponse)
async def generate_student_report(
    student_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # 1. Fetch scores
    results = db.query(AssessmentResult).filter(AssessmentResult.student_id == student_id).all()
    if not results:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Assessment evaluation results are missing for this student. Complete evaluation first."
        )

    tech_marks = 0.0
    tech_max = 0.0
    verbal_marks = 0.0
    verbal_max = 0.0
    apt_marks = 0.0
    apt_max = 0.0
    tot_marks = 0.0
    tot_max = 0.0
    topic_map = {}

    for res in results:
        cat = res.assessment.category if res.assessment else None
        marks_obtained = float(res.score or 0.0)
        max_marks = float(res.assessment.total_marks) if (res.assessment and res.assessment.total_marks) else float(res.total_questions or 0.0)
        if max_marks == 0.0:
            max_marks = float(res.total_questions or 1.0)

        tot_marks += marks_obtained
        tot_max += max_marks

        if cat == AssessmentCategory.TECHNICAL:
            tech_marks += marks_obtained
            tech_max += max_marks
        elif cat == AssessmentCategory.VERBAL:
            verbal_marks += marks_obtained
            verbal_max += max_marks
        elif cat == AssessmentCategory.APTITUDE:
            apt_marks += marks_obtained
            apt_max += max_marks

        if res.topic_breakdown:
            topic_map.update(res.topic_breakdown)

    tech_pct = round((tech_marks / tech_max * 100.0), 1) if tech_max > 0 else 0.0
    verbal_pct = round((verbal_marks / verbal_max * 100.0), 1) if verbal_max > 0 else 0.0
    apt_pct = round((apt_marks / apt_max * 100.0), 1) if apt_max > 0 else 0.0
    overall_pct = round((tot_marks / tot_max * 100.0), 1) if tot_max > 0 else 0.0

    scores_data = {
        "technical": tech_pct,
        "technical_score": tech_marks,
        "technical_max": tech_max or 20.0,
        "verbal": verbal_pct,
        "verbal_score": verbal_marks,
        "verbal_max": verbal_max or 20.0,
        "aptitude": apt_pct,
        "aptitude_score": apt_marks,
        "aptitude_max": apt_max or 20.0,
        "overall": overall_pct,
        "overall_score": tot_marks,
        "overall_max": tot_max or 60.0,
        "topic_breakdown": topic_map
    }

    # 2. Fetch Psychometrics
    psy = db.query(PsychometricResult).filter(PsychometricResult.student_id == student_id).first()
    if not psy or not psy.trait_scores:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Psychometric evaluation results are missing for this student. Complete psychometric assessment first."
        )

    # Normalize trait scores to 0-100 scale (handle records stored before normalization or from alternative code paths)
    # Also handle raw scale formats (0-5, 0-10, 0-20, etc.) by detecting and converting
    raw_traits = psy.trait_scores or {}
    normalized_traits = {}
    for trait, score in raw_traits.items():
        if isinstance(score, (int, float)):
            val = float(score)
            normalized_traits[trait] = val
        else:
            normalized_traits[trait] = 0.0

    # Detect if scores are on raw scale (need percentage conversion)
    # This handles any assessment size: 0-5, 0-10, 0-20, 0-100, etc.
    if normalized_traits:
        all_scores = list(normalized_traits.values())

        # Common assessment max scores to check against
        possible_maxes = [1.0, 5, 10, 20, 100]

        for possible_max in possible_maxes:
            # Check if all scores are <= possible_max and not all exactly 0 or max
            all_le_max = all(0.0 <= s <= possible_max for s in all_scores)
            not_all_exact = not all(s in (0.0, possible_max) for s in all_scores)

            if all_le_max and not_all_exact:
                # Convert raw score to percentage: (score / possible_max) * 100
                normalized_traits = {
                    t: round((s / possible_max) * 100.0, 1)
                    for t, s in normalized_traits.items()
                }
                break  # Found the right conversion, exit loop

        # Final clamp to 0-100 (as a safety measure)
        for trait in normalized_traits:
            normalized_traits[trait] = round(max(0.0, min(100.0, normalized_traits[trait])), 1)
    psy_data = {
        "trait_scores": normalized_traits,
        "dominant_traits": psy.dominant_traits or [],
        "development_traits": psy.development_traits or []
    }

    # 3. Fetch Skill Gaps & Career Analysis
    sg = db.query(SkillGap).filter(SkillGap.student_id == student_id).first()
    skill_gaps_data = {
        "technical_gaps": sg.technical_gaps if sg else [],
        "recommended_skills": sg.recommended_skills if sg else []
    }

    ca = db.query(CareerAnalysis).filter(CareerAnalysis.student_id == student_id).first()
    if not ca or not ca.primary_career_domains:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Career intelligence analysis is missing for this student. Complete AI career analysis first."
        )

    career_data = {
        "primary_career_domains": ca.primary_career_domains,
        "recommended_target_roles": ca.recommended_target_roles or [],
        "five_year_trajectory": ca.five_year_trajectory or {},
        "higher_education": ca.higher_education or [],
        "govt_careers": ca.govt_careers or [],
        "score_band": ca.score_band or ""
    }

    # 4. Generate AI Report Synthesis
    student_dict = {
        "student_id": student.student_code,
        "name": student.name,
        "usn": student.usn,
        "college_name": student.college.name if student.college else "Engineering College",
        "department": student.department,
        "semester": student.semester
    }

    ai_synthesis_obj, ai_metadata = await ai_service.synthesize_report({
        "student": student_dict,
        "assessment_scores": scores_data,
        "psychometric_traits": psy_data["trait_scores"],
        "skill_gaps": skill_gaps_data,
        "career_domains": career_data["primary_career_domains"]
    })
    ai_synthesis = ai_synthesis_obj.model_dump()

    # 5. Build PDF file
    pdf_filename = f"{student.student_code}_Career_Report.pdf"
    pdf_path = str(REPORTS_DIR / pdf_filename)

    generate_student_pdf_report(
        student_data=student_dict,
        scores_data=scores_data,
        psychometric_data=psy_data,
        skill_gaps_data=skill_gaps_data,
        career_data=career_data,
        ai_synthesis=ai_synthesis,
        output_path=pdf_path
    )

    # 6. Save or update Report record
    report = db.query(Report).filter(Report.student_id == student_id).first()
    if not report:
        report = Report(
            student_id=student_id,
            college_id=student.college_id,
            report_version=1
        )
        db.add(report)
    else:
        report.report_version += 1

    report.status = ReportStatus.UNDER_REVIEW
    report.pdf_path = pdf_path
    report.report_data = {
        "scores": scores_data,
        "psychometric": psy_data,
        "skill_gaps": skill_gaps_data,
        "career_analysis": career_data,
        "higher_education": career_data.get("higher_education", []),
        "govt_careers": career_data.get("govt_careers", []),
        "score_band": career_data.get("score_band", ""),
        "ai_synthesis": ai_synthesis
    }
    report.generated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(report)

    AuditService.log(
        db=db,
        action="REPORT_GENERATED",
        user=admin,
        resource="Report",
        resource_id=str(report.id),
        details={"student_id": student_id, "version": report.report_version}
    )

    data = {
        "id": report.id,
        "student_id": report.student_id,
        "college_id": report.college_id,
        "version": report.report_version,
        "status": report.status.value,
        "generated_at": report.generated_at.isoformat()
    }
    return APIResponse(success=True, message="Student PDF career report generated and ready for review", data=data)

@router.get("", response_model=APIResponse)
@router.get("/", response_model=APIResponse, include_in_schema=False)
def list_reports(
    college_id: Optional[int] = None,
    batch_id: Optional[int] = None,
    status_filter: Optional[ReportStatus] = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Report)

    if current_user.role == UserRole.TPO:
        query = query.filter(Report.college_id == current_user.college_id, Report.status == ReportStatus.PUBLISHED)
        if batch_id:
            query = query.filter(Report.batch_id == batch_id)
    elif current_user.role == UserRole.STUDENT:
        query = query.filter(Report.student_id == current_user.student_id, Report.status == ReportStatus.PUBLISHED)
        if batch_id:
            query = query.filter(Report.batch_id == batch_id)
    else:
        # Admin can filter
        if college_id:
            query = query.filter(Report.college_id == college_id)
        if batch_id:
            query = query.filter(Report.batch_id == batch_id)
        if status_filter:
            query = query.filter(Report.status == status_filter)

    total = query.count()
    reports = query.order_by(Report.created_at.desc()).offset(offset).limit(limit).all()

    data = []
    for r in reports:
        p = resolve_report_file_path(r)
        has_file = bool(p and p.exists() and p.stat().st_size > 0)
        data.append({
            "id": r.id,
            "report_id": r.id,
            "student_id": r.student_id,
            "batch_id": r.batch_id,
            "batch_code": r.batch.batch_code if r.batch else "N/A",
            "student_name": r.student.name if r.student else "N/A",
            "student_code": r.student.student_code if r.student else "N/A",
            "usn": r.student.usn if r.student else "N/A",
            "department": r.student.department if r.student else "N/A",
            "college_id": r.college_id,
            "college_name": r.college.name if r.college else "N/A",
            "report_version": r.report_version,
            "version": r.report_version,
            "status": r.status.value,
            "has_pdf": has_file,
            "generated_at": r.generated_at.isoformat() if r.generated_at else None,
            "approved_at": r.approved_at.isoformat() if r.approved_at else None,
            "published_at": r.published_at.isoformat() if r.published_at else None,
            "created_at": r.created_at.isoformat()
        })

    return APIResponse(success=True, data={"total": total, "reports": data, "items": data})


@router.get("/my-report", response_model=APIResponse)
def get_my_own_report(
    batch_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves the authenticated student's individual published report."""
    if current_user.role != UserRole.STUDENT or not current_user.student_id:
        raise HTTPException(status_code=403, detail="Only students can access this endpoint.")

    student = db.query(Student).filter(Student.id == current_user.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student record not found.")

    query = db.query(Report).filter(
        Report.student_id == student.id,
        Report.status == ReportStatus.PUBLISHED
    )
    if batch_id:
        query = query.filter(Report.batch_id == batch_id)
        report = query.order_by(Report.created_at.desc()).first()
    else:
        # Check if there is an authentic batch enrollment where snapshot matches student name
        bs_authentic = db.query(BatchStudent).filter(
            BatchStudent.student_id == student.id,
            BatchStudent.name_snapshot == student.name
        ).order_by(BatchStudent.created_at.desc()).first()
        if bs_authentic:
            report = db.query(Report).filter(
                Report.student_id == student.id,
                Report.batch_id == bs_authentic.batch_id,
                Report.status == ReportStatus.PUBLISHED
            ).first()
        else:
            report = query.order_by(Report.created_at.desc()).first()

    if not report:
        raise HTTPException(status_code=404, detail="No published assessment report found for your account yet.")

    p = resolve_report_file_path(report)
    has_file = bool(p and p.exists() and p.stat().st_size > 0)

    return APIResponse(
        success=True,
        message="Published student report retrieved successfully.",
        data={
            "id": report.id,
            "report_id": report.id,
            "student_id": student.id,
            "batch_id": report.batch_id,
            "student_name": student.name,
            "usn": student.usn,
            "department": student.department,
            "college_id": student.college_id,
            "status": report.status.value,
            "version": report.report_version,
            "has_pdf": has_file,
            "generated_at": report.generated_at.isoformat() if report.generated_at else None,
            "published_at": report.published_at.isoformat() if report.published_at else None,
            "report_data": report.report_data
        }
    )


@router.get("/{report_id}", response_model=APIResponse)
def get_report_details(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    # Enforce strict multi-tenant isolation
    if current_user.role == UserRole.TPO:
        verify_college_access(report.college_id, current_user)
        if report.status != ReportStatus.PUBLISHED:
            raise HTTPException(status_code=403, detail="Report is not yet published by Operations")
    elif current_user.role == UserRole.STUDENT:
        verify_student_access(report.student_id, current_user, db)
        if report.status != ReportStatus.PUBLISHED:
            raise HTTPException(status_code=403, detail="Your career report is under review and will be published shortly.")

    data = {
        "id": report.id,
        "student_id": report.student_id,
        "student_name": report.student.name if report.student else "N/A",
        "student_code": report.student.student_code if report.student else "N/A",
        "usn": report.student.usn if report.student else "N/A",
        "department": report.student.department if report.student else "N/A",
        "college_id": report.college_id,
        "college_name": report.college.name if report.college else "N/A",
        "report_version": report.report_version,
        "status": report.status.value,
        "has_pdf": bool(report.pdf_path and os.path.exists(report.pdf_path)),
        "report_data": report.report_data,
        "generated_at": report.generated_at.isoformat() if report.generated_at else None,
        "approved_at": report.approved_at.isoformat() if report.approved_at else None,
        "published_at": report.published_at.isoformat() if report.published_at else None,
        "created_at": report.created_at.isoformat()
    }
    return APIResponse(success=True, data=data)

@router.put("/{report_id}/status", response_model=APIResponse)
def update_report_status(
    report_id: int,
    status_in: ReportStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    old_status = report.status
    new_status = status_in.status

    report.status = new_status
    if new_status == ReportStatus.APPROVED and not report.approved_at:
        report.approved_at = datetime.now(timezone.utc)
    elif new_status == ReportStatus.PUBLISHED:
        report.published_at = datetime.now(timezone.utc)

    db.commit()

    AuditService.log(
        db=db,
        action=f"REPORT_STATUS_CHANGED_{new_status.value}",
        user=admin,
        resource="Report",
        resource_id=str(report.id),
        details={"from_status": old_status.value, "to_status": new_status.value}
    )

    return APIResponse(success=True, message=f"Report status updated to {new_status.value}")

@router.get("/student/{student_id}/full-diagnostic", response_model=APIResponse)
@router.get("/batches/{batch_id}/students/{student_id}/full-diagnostic", response_model=APIResponse)
def get_student_full_diagnostic(
    student_id: int,
    batch_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # Enforce multi-tenant access
    if current_user.role == UserRole.TPO:
        verify_college_access(student.college_id, current_user)
    elif current_user.role == UserRole.STUDENT:
        verify_student_access(student_id, current_user, db)

    # 1. Fetch scores with batch scoping
    q_results = db.query(AssessmentResult).filter(AssessmentResult.student_id == student_id)
    if batch_id:
        q_results = q_results.filter(AssessmentResult.batch_id == batch_id)
    results = q_results.all()

    scores = {}
    assessment_results_list = []
    for r in results:
        cat_name = r.assessment.category.value if r.assessment else "TECHNICAL"
        scores[cat_name] = {
            "score": r.score,
            "max_score": r.max_score,
            "percentage": r.percentage,
            "topic_breakdown": r.topic_breakdown or {}
        }
        assessment_results_list.append({
            "id": r.id,
            "assessment_id": r.assessment_id,
            "assessment_title": r.assessment.title if r.assessment else f"{cat_name.title()} Assessment",
            "category": cat_name,
            "score": r.score,
            "max_score": r.max_score,
            "percentage": r.percentage,
            "correct_count": r.correct_count or 0,
            "incorrect_count": r.incorrect_count or 0,
            "unattempted_count": r.unattempted_count or 0,
            "topic_breakdown": r.topic_breakdown or {}
        })

    # 2. Fetch psychometric with batch scoping
    q_psy = db.query(PsychometricResult).filter(PsychometricResult.student_id == student_id)
    if batch_id:
        q_psy = q_psy.filter(PsychometricResult.batch_id == batch_id)
    psy = q_psy.first()

    # Normalize trait scores to 0-100 scale (same logic as generate_student_report)
    raw_traits = psy.trait_scores if psy else {}
    normalized_traits = {}
    for trait, score in raw_traits.items():
        if isinstance(score, (int, float)):
            val = float(score)
            normalized_traits[trait] = val
        else:
            normalized_traits[trait] = 0.0

    # Detect if scores are on raw scale (need percentage conversion)
    # This handles any assessment size: 0-5, 0-10, 0-20, 0-100, etc.
    if normalized_traits:
        all_scores = list(normalized_traits.values())

        # Common assessment max scores to check against
        possible_maxes = [1.0, 5, 10, 20, 100]

        for possible_max in possible_maxes:
            # Check if all scores are <= possible_max and not all exactly 0 or max
            all_le_max = all(0.0 <= s <= possible_max for s in all_scores)
            not_all_exact = not all(s in (0.0, possible_max) for s in all_scores)

            if all_le_max and not_all_exact:
                # Convert raw score to percentage: (score / possible_max) * 100
                normalized_traits = {
                    t: round((s / possible_max) * 100.0, 1)
                    for t, s in normalized_traits.items()
                }
                break  # Found the right conversion, exit loop

        # Final clamp to 0-100 (as a safety measure)
        for trait in normalized_traits:
            normalized_traits[trait] = round(max(0.0, min(100.0, normalized_traits[trait])), 1)

    psychometric_data = {
        "trait_scores": normalized_traits,
        "dominant_traits": psy.dominant_traits if psy else [],
        "development_traits": psy.development_traits if psy else [],
        "behavioural_summary": psy.behavioural_summary if psy else ""
    }

    # 3. Skill gap & Career analysis with batch scoping
    q_sg = db.query(SkillGap).filter(SkillGap.student_id == student_id)
    if batch_id:
        q_sg = q_sg.filter(SkillGap.batch_id == batch_id)
    sg = q_sg.first()

    raw_tech_gaps = sg.technical_gaps if sg and sg.technical_gaps else []
    normalized_tech_gaps = []
    for g in raw_tech_gaps:
        if isinstance(g, dict):
            s_name = g.get("skill") or g.get("skill_or_topic") or "General Technical"
            sev = g.get("priority") or g.get("severity") or "Medium"
            normalized_tech_gaps.append({
                "skill": s_name,
                "skill_or_topic": s_name,
                "severity": sev,
                "priority": sev,
                "current_proficiency": g.get("current_proficiency", "60%"),
                "target_proficiency": g.get("target_proficiency", "85%+")
            })
        elif isinstance(g, str):
            normalized_tech_gaps.append({
                "skill": g,
                "skill_or_topic": g,
                "severity": "Medium",
                "priority": "Medium",
                "current_proficiency": "60%",
                "target_proficiency": "85%+"
            })

    skill_gaps_data = {
        "technical_gaps": normalized_tech_gaps,
        "aptitude_gaps": sg.aptitude_gaps if sg and sg.aptitude_gaps else [],
        "verbal_gaps": sg.verbal_gaps if sg and sg.verbal_gaps else [],
        "recommended_skills": sg.recommended_skills if sg and sg.recommended_skills else []
    }

    q_ca = db.query(CareerAnalysis).filter(CareerAnalysis.student_id == student_id)
    if batch_id:
        q_ca = q_ca.filter(CareerAnalysis.batch_id == batch_id)
    ca = q_ca.first()

    career_data = {
        "primary_career_domains": ca.primary_career_domains if ca and ca.primary_career_domains else [],
        "recommended_target_roles": ca.recommended_target_roles if ca and ca.recommended_target_roles else [],
        "emerging_specializations": ca.emerging_specializations if ca and ca.emerging_specializations else [],
        "five_year_trajectory": ca.five_year_trajectory if ca and ca.five_year_trajectory else {},
        "higher_education": ca.higher_education if ca and ca.higher_education else [],
        "govt_careers": ca.govt_careers if ca and ca.govt_careers else [],
        "score_band": ca.score_band if ca else ""
    }

    # 4. Report status with batch scoping
    q_rep = db.query(Report).filter(Report.student_id == student_id)
    if batch_id:
        q_rep = q_rep.filter(Report.batch_id == batch_id)
    report = q_rep.first()

    report_meta = {
        "id": report.id if report else None,
        "batch_id": report.batch_id if report else batch_id,
        "status": report.status.value if report else "NOT_GENERATED",
        "version": report.report_version if report else 0,
        "has_pdf": bool(report.pdf_path and os.path.exists(report.pdf_path)) if report else False,
        "generated_at": report.generated_at.isoformat() if report and report.generated_at else None,
        "approved_at": report.approved_at.isoformat() if report and report.approved_at else None,
        "published_at": report.published_at.isoformat() if report and report.published_at else None
    }

    student_data = {
        "id": student.id,
        "student_code": student.student_code,
        "name": student.name,
        "email": student.email,
        "usn": student.usn,
        "department": student.department,
        "semester": student.semester,
        "college_id": student.college_id,
        "college_name": student.college.name if student.college else "N/A"
    }

    return APIResponse(
        success=True,
        data={
            "student": student_data,
            "scores": scores,
            "assessment_results": assessment_results_list,
            "psychometric": psychometric_data,
            "psychometric_results": psychometric_data,
            "skill_gaps": skill_gaps_data,
            "career_analysis": career_data,
            "report": report_meta
        }
    )


@router.get("/{report_id}/download")
def download_individual_report_pdf(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    # Strict isolation
    if current_user.role == UserRole.TPO:
        verify_college_access(report.college_id, current_user)
        if report.status != ReportStatus.PUBLISHED:
            raise HTTPException(status_code=403, detail="Report is not yet published")
    elif current_user.role == UserRole.STUDENT:
        verify_student_access(report.student_id, current_user, db)
        if report.status != ReportStatus.PUBLISHED:
            raise HTTPException(status_code=403, detail="Report is not yet published")

    res_path = resolve_report_file_path(report)
    if not res_path or not res_path.exists() or res_path.stat().st_size == 0:
        raise HTTPException(status_code=404, detail="PDF report file does not exist on disk.")

    bs = db.query(BatchStudent).filter(
        BatchStudent.batch_id == report.batch_id,
        BatchStudent.student_id == report.student_id
    ).first()
    student_name = bs.name if (bs and bs.name) else (report.student.name if report.student else "Student")
    student_usn = bs.usn if (bs and bs.usn) else (report.student.usn if report.student else f"REP_{report.id}")
    filename = f"{student_usn}_{student_name.replace(' ', '_')}_Report.pdf"
    
    AuditService.log(
        db=db,
        action="REPORT_PDF_DOWNLOADED",
        user=current_user,
        resource="Report",
        resource_id=str(report.id),
        details={"student_usn": student_usn, "batch_id": report.batch_id}
    )

    return FileResponse(
        path=str(res_path),
        media_type="application/pdf",
        filename=filename
    )

@router.post("/download-zip")
def download_selected_reports_zip(
    zip_req: ZipDownloadRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not zip_req.report_ids:
        raise HTTPException(status_code=400, detail="No report IDs provided")

    query = db.query(Report).filter(Report.id.in_(zip_req.report_ids))

    if current_user.role == UserRole.TPO:
        query = query.filter(
            Report.college_id == current_user.college_id,
            Report.status == ReportStatus.PUBLISHED
        )
    elif current_user.role == UserRole.STUDENT:
        query = query.filter(
            Report.student_id == current_user.student_id,
            Report.status == ReportStatus.PUBLISHED
        )

    reports = query.all()
    if not reports:
        raise HTTPException(status_code=404, detail="No authorized reports found for the selected IDs.")

    # Validate file presence on disk for each requested report
    valid_files = []
    missing_files = []
    manifest_rows = [["Sl. No.", "Student Name", "USN", "College", "Batch Code", "Report Version", "Status", "Generation Date", "Report File", "Validation Result"]]

    for idx, rep in enumerate(reports, 1):
        bs = db.query(BatchStudent).filter(
            BatchStudent.batch_id == rep.batch_id,
            BatchStudent.student_id == rep.student_id
        ).first()
        st_name = bs.name if (bs and bs.name) else (rep.student.name if rep.student else "Student")
        st_usn = bs.usn if (bs and bs.usn) else (rep.student.usn if rep.student else f"REP_{rep.id}")
        batch_code = rep.batch.batch_code if rep.batch else "BATCH"
        college_code = rep.college.code if rep.college else "COL"
        version_num = rep.report_version or 1
        st_status = rep.status.value if rep.status else "UNKNOWN"
        gen_date = rep.generated_at.strftime("%Y-%m-%d %H:%M:%S") if rep.generated_at else "N/A"
        clean_name = f"{batch_code}_{st_usn}_{st_name.replace(' ', '_')}_Report_v{version_num}.pdf"

        res_path = resolve_report_file_path(rep)
        if res_path and res_path.exists() and res_path.stat().st_size > 0:
            valid_files.append((res_path, clean_name))
            manifest_rows.append([str(idx), st_name, st_usn, college_code, batch_code, f"v{version_num}", st_status, gen_date, clean_name, "VERIFIED"])
        else:
            missing_files.append(f"{st_name} ({st_usn})")
            manifest_rows.append([str(idx), st_name, st_usn, college_code, batch_code, f"v{version_num}", st_status, gen_date, clean_name, "MISSING_ON_DISK"])

    if missing_files:
        raise HTTPException(
            status_code=409,
            detail=f"ZIP export blocked: {len(missing_files)} report(s) missing on disk ({', '.join(missing_files[:5])})."
        )

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        # 1. Write all verified PDF reports
        for f_path, arc_name in valid_files:
            zf.write(f_path, arcname=arc_name)

        # 2. Write CSV Manifest
        manifest_buf = io.StringIO()
        csv_writer = csv.writer(manifest_buf)
        csv_writer.writerows(manifest_rows)
        zf.writestr("batch_report_manifest.csv", manifest_buf.getvalue().encode("utf-8"))

    zip_buffer.seek(0)
    
    AuditService.log(
        db=db,
        action="SELECTED_REPORTS_ZIP_DOWNLOADED",
        user=current_user,
        resource="Report",
        details={"requested": len(reports), "packaged": len(valid_files), "missing": len(missing_files)}
    )

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=Selected_Student_Reports.zip"}
    )
