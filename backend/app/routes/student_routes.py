from datetime import datetime, timezone
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.config.database import get_db
from backend.app.models.models import (
    Student, User, UserRole, AssessmentResult, AssessmentCategory,
    PsychometricResult, SkillGap, CareerAnalysis, Report, ReportStatus,
    Resume, ResumeAnalysis, AssessmentBatch, BatchStudent
)
from backend.app.schemas.schemas import APIResponse, StudentUpdateRequest, PasswordResetResponse
from backend.app.auth.security import (
    get_current_user, require_admin, require_tpo, require_student,
    verify_student_access, verify_college_access,
    get_password_hash, generate_temporary_password, ensure_student_user_account
)
from backend.app.services.audit_service import AuditService
from backend.app.services.assessment_scoring_service import AssessmentScoringService

router = APIRouter(prefix="/students", tags=["Students"])

@router.get("", response_model=APIResponse)
@router.get("/", response_model=APIResponse, include_in_schema=False)
def list_students(
    college_id: Optional[int] = Query(None),
    search: Optional[str] = None,
    department: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role == UserRole.TPO:
        college_id = current_user.college_id
        
    query = db.query(Student)
    if college_id:
        verify_college_access(college_id, current_user)
        query = query.filter(Student.college_id == college_id)
    elif current_user.role == UserRole.STUDENT:
        if current_user.student_id:
            query = query.filter(Student.id == current_user.student_id)
        else:
            raise HTTPException(status_code=403, detail="Not authorized to list all students")
            
    if search:
        s = f"%{search.strip()}%"
        query = query.filter(
            (Student.name.ilike(s)) | (Student.usn.ilike(s)) | (Student.student_code.ilike(s)) | (Student.email.ilike(s))
        )
    if department:
        query = query.filter(Student.department == department)

    total = query.count()
    students = query.order_by(Student.name.asc()).offset(offset).limit(limit).all()

    data = []
    for st in students:
        has_ass = db.query(AssessmentResult).filter(AssessmentResult.student_id == st.id).first() is not None
        has_psy = db.query(PsychometricResult).filter(PsychometricResult.student_id == st.id).first() is not None
        rep = db.query(Report).filter(Report.student_id == st.id).first()
        stu_user = db.query(User).filter(User.student_id == st.id).first()
        
        data.append({
            "id": st.id,
            "student_id": st.id,
            "college_id": st.college_id,
            "student_code": st.student_code,
            "usn": st.usn,
            "name": st.name,
            "email": st.email,
            "phone": st.phone,
            "department": st.department,
            "branch": st.branch,
            "semester": st.semester,
            "section": st.section,
            "academic_year": st.academic_year,
            "created_at": st.created_at.isoformat(),
            "has_assessment_data": has_ass,
            "has_psychometric_data": has_psy,
            "has_report": rep is not None,
            "report_status": rep.status.value if rep else None,
            "report_id": rep.id if rep else None,
            "user_id": stu_user.id if stu_user else None,
            "username": stu_user.username if stu_user else st.usn.lower(),
            "is_active": stu_user.is_active if stu_user else True,
            "must_change_password": stu_user.must_change_password if stu_user else True,
            "last_login_at": stu_user.last_login_at.isoformat() if stu_user and stu_user.last_login_at else None
        })

    return APIResponse(success=True, data={"total": total, "students": data, "items": data})

@router.get("/{student_id}", response_model=APIResponse)
def get_student_profile(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_student_access(student_id, current_user, db)
    st = db.query(Student).filter(Student.id == student_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student not found")
        
    stu_user = db.query(User).filter(User.student_id == st.id).first()
    if not stu_user:
        stu_user = ensure_student_user_account(db, st)
        db.commit()
        
    rep = db.query(Report).filter(Report.student_id == st.id).first()
    
    return APIResponse(
        success=True,
        data={
            "id": st.id,
            "student_id": st.id,
            "college_id": st.college_id,
            "student_code": st.student_code,
            "usn": st.usn,
            "name": st.name,
            "email": st.email,
            "phone": st.phone,
            "department": st.department,
            "branch": st.branch,
            "semester": st.semester,
            "section": st.section,
            "academic_year": st.academic_year,
            "created_at": st.created_at.isoformat(),
            "has_report": rep is not None,
            "report_status": rep.status.value if rep else None,
            "report_id": rep.id if rep else None,
            "user_id": stu_user.id,
            "username": stu_user.username,
            "is_active": stu_user.is_active,
            "must_change_password": stu_user.must_change_password,
            "last_login_at": stu_user.last_login_at.isoformat() if stu_user.last_login_at else None,
            "password_changed_at": stu_user.password_changed_at.isoformat() if stu_user.password_changed_at else None
        }
    )

@router.put("/{student_id}", response_model=APIResponse)
def update_student(
    student_id: int,
    payload: StudentUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_tpo)
):
    st = db.query(Student).filter(Student.id == student_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student not found")
        
    verify_college_access(st.college_id, current_user)
    
    if payload.name is not None:
        st.name = payload.name.strip()
    if payload.email is not None:
        st.email = str(payload.email).strip().lower()
    if payload.phone is not None:
        st.phone = payload.phone.strip()
    if payload.department is not None:
        st.department = payload.department.strip()
    if payload.branch is not None:
        st.branch = payload.branch.strip()
    if payload.semester is not None:
        st.semester = payload.semester
    if payload.section is not None:
        st.section = payload.section.strip()
        
    stu_user = db.query(User).filter(User.student_id == st.id).first()
    if stu_user:
        if payload.name is not None:
            stu_user.full_name = payload.name.strip()
        if payload.email is not None:
            stu_user.email = str(payload.email).strip().lower()
        if payload.phone is not None:
            stu_user.phone = payload.phone.strip()
    else:
        stu_user = ensure_student_user_account(db, st)
        
    db.commit()
    db.refresh(st)
    
    AuditService.log_action(
        db,
        user_id=current_user.id,
        action="STUDENT_UPDATED",
        target_type="STUDENT",
        target_id=st.id,
        details={"name": st.name, "usn": st.usn, "email": st.email}
    )
    
    return APIResponse(
        success=True,
        message="Student details updated successfully",
        data={
            "id": st.id,
            "student_id": st.id,
            "name": st.name,
            "usn": st.usn,
            "email": st.email,
            "phone": st.phone,
            "department": st.department,
            "branch": st.branch,
            "semester": st.semester,
            "section": st.section
        }
    )

@router.post("/{student_id}/reset-password", response_model=APIResponse)
def reset_student_password(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_tpo)
):
    st = db.query(Student).filter(Student.id == student_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student not found")
        
    verify_college_access(st.college_id, current_user)
    
    stu_user = db.query(User).filter(User.student_id == st.id).first()
    if not stu_user:
        stu_user = ensure_student_user_account(db, st)
        
    temp_password = generate_temporary_password(10)
    stu_user.hashed_password = get_password_hash(temp_password)
    stu_user.must_change_password = True
    stu_user.password_reset_at = datetime.now(timezone.utc)
    stu_user.is_active = True
    db.commit()
    
    AuditService.log_action(
        db,
        user_id=current_user.id,
        action="STUDENT_PASSWORD_RESET",
        target_type="USER",
        target_id=stu_user.id,
        details={"student_id": st.id, "usn": st.usn, "username": stu_user.username}
    )
    
    return APIResponse(
        success=True,
        message="Student password has been reset successfully. Please share the temporary password with the student.",
        data=PasswordResetResponse(
            temporary_password=temp_password,
            must_change_password=True,
            user_id=stu_user.id,
            username=stu_user.username,
            message="Temporary password generated. Student will be prompted to set a new password on first login."
        ).model_dump()
    )

@router.post("/{student_id}/toggle-status", response_model=APIResponse)
def toggle_student_status(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    st = db.query(Student).filter(Student.id == student_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student not found")
        
    stu_user = db.query(User).filter(User.student_id == st.id).first()
    if not stu_user:
        stu_user = ensure_student_user_account(db, st)
        
    stu_user.is_active = not stu_user.is_active
    db.commit()
    
    AuditService.log_action(
        db,
        user_id=current_user.id,
        action="STUDENT_STATUS_TOGGLED",
        target_type="USER",
        target_id=stu_user.id,
        details={"student_id": st.id, "usn": st.usn, "is_active": stu_user.is_active}
    )
    
    status_str = "activated" if stu_user.is_active else "deactivated"
    return APIResponse(
        success=True,
        message=f"Student account has been {status_str} successfully.",
        data={"student_id": st.id, "user_id": stu_user.id, "is_active": stu_user.is_active}
    )

@router.get("/{student_id}/dashboard", response_model=APIResponse)
def get_student_dashboard(
    student_id: int,
    batch_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_student_access(student_id, current_user, db)
    
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # 1. Discover all batches the student is associated with
    batch_ids_enrolled = [
        bs.batch_id for bs in db.query(BatchStudent).filter(BatchStudent.student_id == student_id).all()
    ]
    batch_ids_results = [
        r.batch_id for r in db.query(AssessmentResult.batch_id).filter(AssessmentResult.student_id == student_id, AssessmentResult.batch_id.isnot(None)).distinct().all()
    ]
    batch_ids_reports = [
        rep.batch_id for rep in db.query(Report.batch_id).filter(Report.student_id == student_id, Report.batch_id.isnot(None)).distinct().all()
    ]
    
    all_batch_ids = sorted(list(set(batch_ids_enrolled + batch_ids_results + batch_ids_reports)), reverse=True)
    
    batch_history = []
    if all_batch_ids:
        batches_objs = db.query(AssessmentBatch).filter(AssessmentBatch.id.in_(all_batch_ids)).order_by(AssessmentBatch.created_at.desc()).all()
        for b in batches_objs:
            b_rep = db.query(Report).filter(Report.student_id == student_id, Report.batch_id == b.id).first()
            batch_history.append({
                "id": b.id,
                "batch_id": b.id,
                "batch_code": b.batch_code,
                "name": b.name,
                "assessment_date": b.assessment_date,
                "status": b.status.value if b.status else "DRAFT",
                "has_report": b_rep is not None,
                "report_status": b_rep.status.value if b_rep else None,
                "is_published": (b_rep.status == ReportStatus.PUBLISHED) if b_rep else False
            })

    # 2. Select target batch
    selected_batch = None
    if batch_id:
        selected_batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
        if not selected_batch:
            raise HTTPException(status_code=404, detail="Selected assessment batch not found")
        if selected_batch.college_id != student.college_id and current_user.role != UserRole.ADMIN:
            raise HTTPException(status_code=403, detail="Batch does not belong to student's college")
    else:
        # Default to latest batch matching authentic student snapshot with published report, else latest published batch
        if batch_history:
            matching_batches = []
            for b in batch_history:
                bs_match = db.query(BatchStudent).filter(
                    BatchStudent.batch_id == b["id"],
                    BatchStudent.student_id == student_id,
                    BatchStudent.name_snapshot == student.name
                ).first()
                if bs_match:
                    matching_batches.append(b)
            candidate_pool = matching_batches if matching_batches else batch_history
            published_batches = [b for b in candidate_pool if b["is_published"]]
            target_id = published_batches[0]["id"] if published_batches else candidate_pool[0]["id"]
            selected_batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == target_id).first()

    selected_batch_id = selected_batch.id if selected_batch else (all_batch_ids[0] if all_batch_ids else None)

    # 3. Canonical scores calculation via AssessmentScoringService
    if selected_batch_id:
        scores_payload = AssessmentScoringService.get_student_batch_scores(
            db=db,
            batch_id=selected_batch_id,
            student_id=student_id
        )
    else:
        scores_payload = {
            "student_id": student_id,
            "batch_id": None,
            "technical": {"percentage": 0.0, "obtained": 0.0, "max": 20.0},
            "verbal": {"percentage": 0.0, "obtained": 0.0, "max": 20.0},
            "aptitude": {"percentage": 0.0, "obtained": 0.0, "max": 20.0},
            "overall_score": 0.0,
            "overall_max": 60.0,
            "overall_percentage": 0.0,
            "formatted_overall": "0/60 (0.0%)",
            "has_topic_metadata": False,
            "topic_metadata_notice": "No assessment data available for this batch.",
            "topic_breakdown": {}
        }

    # 4. Fetch Psychometric Result (strictly batch-scoped)
    psy = None
    if selected_batch_id:
        psy = db.query(PsychometricResult).filter(
            PsychometricResult.student_id == student_id,
            PsychometricResult.batch_id == selected_batch_id
        ).first()

    psy_traits = psy.trait_scores if psy else {}
    dominant_traits = psy.dominant_traits if psy else []
    development_traits = psy.development_traits if psy else []

    # 5. Fetch Skill Gaps (strictly batch-scoped)
    sg = None
    if selected_batch_id:
        sg = db.query(SkillGap).filter(
            SkillGap.student_id == student_id,
            SkillGap.batch_id == selected_batch_id
        ).first()

    skill_gaps_data = {
        "technical_gaps": sg.technical_gaps if sg else [],
        "aptitude_gaps": sg.aptitude_gaps if sg else [],
        "verbal_gaps": sg.verbal_gaps if sg else [],
        "behavioural_gaps": sg.behavioural_gaps if sg else [],
        "recommended_skills": sg.recommended_skills if sg else []
    }

    # 6. Fetch Career Analysis (strictly batch-scoped)
    ca = None
    if selected_batch_id:
        ca = db.query(CareerAnalysis).filter(
            CareerAnalysis.student_id == student_id,
            CareerAnalysis.batch_id == selected_batch_id
        ).first()

    career_data = {
        "primary_career_domains": ca.primary_career_domains if ca else [],
        "recommended_target_roles": ca.recommended_target_roles if ca else [],
        "five_year_trajectory": ca.five_year_trajectory if ca else {}
    }

    # 7. Fetch Report Info (strictly batch-scoped)
    rep = None
    if selected_batch_id:
        rep = db.query(Report).filter(
            Report.student_id == student_id,
            Report.batch_id == selected_batch_id
        ).first()

    report_info = None
    if rep:
        is_accessible = (rep.status == ReportStatus.PUBLISHED) or (current_user.role == UserRole.ADMIN) or (current_user.role == UserRole.TPO)
        report_info = {
            "id": rep.id,
            "batch_id": rep.batch_id,
            "status": rep.status.value,
            "is_published": rep.status == ReportStatus.PUBLISHED,
            "has_pdf": bool(rep.pdf_path),
            "is_accessible": is_accessible,
            "generated_at": rep.generated_at.isoformat() if rep.generated_at else None,
            "published_at": rep.published_at.isoformat() if rep.published_at else None
        }

    # 8. Fetch Latest Resume Analysis
    latest_resume = db.query(Resume).filter(Resume.student_id == student_id).order_by(Resume.uploaded_at.desc()).first()
    latest_analysis = None
    if latest_resume:
        ra = db.query(ResumeAnalysis).filter(ResumeAnalysis.resume_id == latest_resume.id).order_by(ResumeAnalysis.created_at.desc()).first()
        if ra:
            latest_analysis = {
                "id": ra.id,
                "target_role": ra.target_role,
                "match_score": ra.match_score,
                "match_level": ra.match_level,
                "analysis_data": ra.analysis_data,
                "created_at": ra.created_at.isoformat()
            }

    dashboard_payload = {
        "student": {
            "id": student.id,
            "name": student.name,
            "usn": student.usn,
            "student_code": student.student_code,
            "email": student.email,
            "department": student.department,
            "semester": student.semester,
            "college_id": student.college_id,
            "college_name": student.college.name if student.college else None
        },
        "selected_batch": {
            "id": selected_batch.id if selected_batch else None,
            "batch_code": selected_batch.batch_code if selected_batch else "N/A",
            "name": selected_batch.name if selected_batch else "Assessment",
            "assessment_date": selected_batch.assessment_date if selected_batch else None,
            "status": selected_batch.status.value if selected_batch and selected_batch.status else "DRAFT"
        } if selected_batch else None,
        "batch_history": batch_history,
        "scores": scores_payload,
        "psychometric": {
            "trait_scores": psy_traits,
            "dominant_traits": dominant_traits,
            "development_traits": development_traits,
            "summary": psy.behavioural_summary if psy else None
        },
        "skill_gaps": skill_gaps_data,
        "career_intelligence": career_data,
        "report": report_info,
        "resume_analysis": latest_analysis,
        "has_uploaded_resume": bool(latest_resume)
    }

    return APIResponse(success=True, data=dashboard_payload)

@router.get("/{student_id}", response_model=APIResponse)
def get_student_profile(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_student_access(student_id, current_user, db)
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    return APIResponse(
        success=True,
        data={
            "id": student.id,
            "college_id": student.college_id,
            "college_name": student.college.name if student.college else None,
            "student_code": student.student_code,
            "usn": student.usn,
            "name": student.name,
            "email": student.email,
            "phone": student.phone,
            "department": student.department,
            "branch": student.branch,
            "semester": student.semester,
            "academic_year": student.academic_year,
            "created_at": student.created_at.isoformat()
        }
    )
@router.get("/career-roles/catalog", response_model=APIResponse)
def get_career_roles_catalog(
    domain: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from backend.app.services.career_library import CareerLibraryService
    CareerLibraryService.seed_roles(db)
    roles = CareerLibraryService.get_all_roles(db, domain=domain, search=search)
    total_count = len(roles)
    paginated = roles[offset:offset + limit]
    
    roles_data = [{
        "id": r.id,
        "role_code": r.role_code,
        "title": r.title,
        "domain": r.domain,
        "description": r.description,
        "required_skills": r.required_skills,
        "preferred_skills": r.preferred_skills,
        "technical_skills": r.technical_skills,
        "soft_skills": r.soft_skills,
        "aptitude_relevance": r.aptitude_relevance,
        "communication_relevance": r.communication_relevance,
        "psychometric_traits": r.psychometric_traits,
        "education_relevance": r.education_relevance,
        "is_entry_level": r.is_entry_level,
        "related_roles": r.related_roles
    } for r in paginated]
    
    return APIResponse(
        success=True,
        data={
            "total_roles": total_count,
            "roles": roles_data
        }
    )

@router.get("/{student_id}/career-recommendations", response_model=APIResponse)
def get_student_career_recommendations(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_student_access(student_id, current_user, db)
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    from backend.app.services.career_library import CareerLibraryService
    CareerLibraryService.seed_roles(db)
    
    # Calculate student scores
    results = db.query(AssessmentResult).filter(AssessmentResult.student_id == student_id).all()
    tech_score = 50.0
    verbal_score = 50.0
    apt_score = 50.0
    for res in results:
        cat = res.assessment.category if res.assessment else None
        if cat == AssessmentCategory.TECHNICAL:
            tech_score = res.percentage
        elif cat == AssessmentCategory.VERBAL:
            verbal_score = res.percentage
        elif cat == AssessmentCategory.APTITUDE:
            apt_score = res.percentage

    scores = {"technical": tech_score, "verbal": verbal_score, "aptitude": apt_score}
    
    psy = db.query(PsychometricResult).filter(PsychometricResult.student_id == student_id).first()
    traits = psy.trait_scores if (psy and psy.trait_scores) else {
        "Analytical Thinking": 75.0, "Problem Solving": 70.0, "Communication": 65.0, "Teamwork": 70.0
    }
    
    all_roles = CareerLibraryService.get_all_roles(db)
    recommendations = []
    for r in all_roles:
        align = CareerLibraryService.calculate_evidence_based_alignment(scores, traits, r)
        recommendations.append(align)
        
    recommendations.sort(key=lambda x: x["alignment_percentage"], reverse=True)
    
    return APIResponse(
        success=True,
        data={
            "student_id": student_id,
            "usn": student.usn,
            "total_evaluated_roles": len(all_roles),
            "top_recommendations": recommendations[:8],
            "all_alignments": recommendations
        }
    )
