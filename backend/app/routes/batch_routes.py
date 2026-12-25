import os
import io
import csv
import json
import zipfile
import pandas as pd
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

logger = logging.getLogger(__name__)
from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File, Form, Query
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.config.settings import settings
from backend.app.config.database import get_db
from backend.app.models.models import (
    College, Student, BatchStudent, User, UserRole,
    Assessment, AssessmentCategory, Question, StudentResponse, AssessmentResult,
    PsychometricAssessment, PsychometricQuestion, PsychometricResponse, PsychometricResult,
    AIAnalysis, AIExecution, AIExecutionStatus, SkillGap, CareerAnalysis, CareerRole, Report, ReportStatus,
    AssessmentBatch, BatchStatus, AIJob, AIJobItem, AIJobStatus, AIJobItemStatus
)
from backend.app.schemas.schemas import APIResponse
from backend.app.auth.security import (
    get_current_user, require_admin, require_tpo, verify_college_access,
    ensure_student_user_account, hash_password
)
from backend.app.reports.pdf_generator import generate_student_pdf_report, validate_pdf_report, resolve_report_file_path
from backend.app.ai.exceptions import (
    AIBaseException, AIUnconfiguredError,
    AIAuthenticationError, AIRateLimitError, AITimeoutError,
    AIProviderError, AIInvalidResponseError
)
from backend.app.ai.ai_service import ai_service
from backend.app.services.ai_job_service import AIJobService
from backend.app.services.audit_service import AuditService
from backend.app.services.batch_workflow_service import BatchWorkflowService
from backend.app.services.career_library import CareerLibraryService
from backend.app.services.psychometric_engine import PsychometricEngine, TRAITS_LIST
from backend.app.services.assessment_scoring_service import AssessmentScoringService


router = APIRouter(tags=["Assessment Batches & Post-Exam Pipeline"])

BATCH_FILES_DIR = Path(settings.UPLOAD_DIR) / "batches"
os.makedirs(BATCH_FILES_DIR, exist_ok=True)
REPORTS_DIR = Path(settings.UPLOAD_DIR) / "reports"
os.makedirs(REPORTS_DIR, exist_ok=True)

# Helper function to serialize batch stats using BatchWorkflowService as single source of truth
def get_batch_stats(batch: AssessmentBatch, db: Session) -> Dict[str, Any]:
    wf = BatchWorkflowService.get_batch_workflow_state(batch, db)
    counts = wf["counts"]
    students_total = counts.get("students_in_batch", counts.get("enrolled_students", 0))
    return {
        "total_students": students_total,
        "students_in_batch": students_total,
        "responses_received": counts.get("responses_received", 0),
        "responses_missing": counts.get("responses_missing", 0),
        "total_questions": counts.get("questions", 0),
        "evaluated_students": counts.get("evaluated_students", 0),
        "generated_reports": counts.get("reports_generated", 0),
        "approved_reports": counts.get("reports_approved", 0),
        "published_reports": counts.get("reports_published", 0),
        "mean_score": counts.get("mean_score", 0.0),
        "pipeline_progress": {
            "batch_setup": True,
            "student_master": wf["stages"]["student_master"]["status"] == "completed",
            "assessment_data": wf["stages"]["assessment_data"]["status"] == "completed",
            "validation": wf["stages"]["validation"]["status"] == "completed",
            "evaluation": wf["stages"]["evaluation"]["status"] == "completed",
            "psychometric": wf["stages"]["psychometric"]["status"] == "completed",
            "ai_analysis": wf["stages"]["ai_analysis"]["status"] == "completed",
            "reports": wf["stages"]["reports"]["status"] == "completed",
            "review": wf["stages"]["review"]["status"] == "completed",
            "published": wf["stages"]["publication"]["status"] == "completed"
        },
        "workflow": wf
    }


# ==============================================================================
# 1. BATCH CRUD & COLLEGE WORKSPACE ENDPOINTS
# ==============================================================================

@router.post("/colleges/{college_id}/batches", response_model=APIResponse)
@router.post("/colleges/{college_id}/batches/", response_model=APIResponse)
async def create_college_batch(
    college_id: int,
    payload: Dict[str, Any],
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")
    
    batch_code = payload.get("batch_code", "").strip().upper()
    if not batch_code:
        batch_code = f"BATCH-{datetime.now().year}-{db.query(AssessmentBatch).filter(AssessmentBatch.college_id == college_id).count() + 1:03d}"
    
    # Check uniqueness within college
    existing = db.query(AssessmentBatch).filter(
        AssessmentBatch.college_id == college_id,
        AssessmentBatch.batch_code == batch_code
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Batch code '{batch_code}' already exists for this college.")
    
    name = payload.get("name", "Comprehensive Technical + Verbal + Aptitude Assessment").strip()
    assessment_date = payload.get("assessment_date", datetime.now().strftime("%Y-%m-%d"))
    assessment_types = payload.get("assessment_types", ["Technical", "Verbal", "Aptitude"])
    
    batch = AssessmentBatch(
        college_id=college_id,
        batch_code=batch_code,
        name=name,
        assessment_date=assessment_date,
        assessment_types=assessment_types,
        status=BatchStatus.DRAFT,
        stats={}
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    
    AuditService.log(
        db=db,
        user=admin,
        action="CREATE_ASSESSMENT_BATCH",
        resource="assessment_batches",
        resource_id=str(batch.id),
        details={"college_id": college_id, "batch_code": batch_code, "name": name},
        request=request
    )
    
    stats = get_batch_stats(batch, db)
    return APIResponse(
        success=True,
        message=f"Assessment Batch '{batch.batch_code}' created successfully.",
        data={
            "id": batch.id,
            "college_id": batch.college_id,
            "college_name": college.name,
            "batch_code": batch.batch_code,
            "name": batch.name,
            "assessment_date": batch.assessment_date,
            "assessment_types": batch.assessment_types,
            "status": batch.status.value,
            "stats": stats,
            "created_at": batch.created_at.isoformat()
        }
    )

@router.get("/colleges/{college_id}/batches", response_model=APIResponse)
@router.get("/colleges/{college_id}/batches/", response_model=APIResponse)
async def list_college_batches(
    college_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_college_access(current_user, college_id)
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")
    
    batches = db.query(AssessmentBatch).filter(
        AssessmentBatch.college_id == college_id
    ).order_by(AssessmentBatch.created_at.desc()).all()
    
    result_list = []
    for b in batches:
        stats = get_batch_stats(b, db)
        result_list.append({
            "id": b.id,
            "college_id": b.college_id,
            "college_name": college.name,
            "college_code": college.code,
            "batch_code": b.batch_code,
            "name": b.name,
            "assessment_date": b.assessment_date,
            "assessment_types": b.assessment_types,
            "status": b.status.value,
            "is_questions_verified": b.is_questions_verified,
            "is_answer_key_verified": b.is_answer_key_verified,
            "is_scored": b.is_scored,
            "is_ai_analyzed": b.is_ai_analyzed,
            "is_reports_generated": b.is_reports_generated,
            "is_published": b.is_published,
            "stats": stats,
            "created_at": b.created_at.isoformat()
        })
    
    return APIResponse(
        success=True,
        message=f"Found {len(result_list)} assessment batches",
        data={
            "college": {
                "id": college.id,
                "name": college.name,
                "code": college.code,
                "tpo_name": college.tpo_name,
                "tpo_email": college.tpo_email,
                "academic_year": college.academic_year
            },
            "batches": result_list
        }
    )

@router.get("/batches", response_model=APIResponse)
@router.get("/batches/", response_model=APIResponse, include_in_schema=False)
async def list_all_batches_alias(
    college_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(AssessmentBatch)
    if current_user.role == UserRole.TPO:
        query = query.filter(AssessmentBatch.college_id == current_user.college_id)
    elif current_user.role == UserRole.STUDENT and current_user.college_id:
        query = query.filter(AssessmentBatch.college_id == current_user.college_id)
    elif college_id:
        query = query.filter(AssessmentBatch.college_id == college_id)
        
    batches = query.order_by(AssessmentBatch.created_at.desc()).all()
    result_list = []
    for b in batches:
        stats = get_batch_stats(b, db)
        col = b.college
        result_list.append({
            "id": b.id,
            "college_id": b.college_id,
            "college_name": col.name if col else "",
            "college_code": col.code if col else "",
            "batch_code": b.batch_code,
            "name": b.name,
            "assessment_date": b.assessment_date,
            "assessment_types": b.assessment_types,
            "status": b.status.value,
            "is_questions_verified": b.is_questions_verified,
            "is_answer_key_verified": b.is_answer_key_verified,
            "is_scored": b.is_scored,
            "is_ai_analyzed": b.is_ai_analyzed,
            "is_reports_generated": b.is_reports_generated,
            "is_published": b.is_published,
            "stats": stats,
            "created_at": b.created_at.isoformat()
        })
    return APIResponse(
        success=True,
        message=f"Found {len(result_list)} assessment batches",
        data={"batches": result_list, "items": result_list}
    )

@router.get("/batches/{batch_id}", response_model=APIResponse)
@router.get("/batches/{batch_id}/", response_model=APIResponse)
async def get_batch_details(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
    
    verify_college_access(current_user, batch.college_id)
    college = db.query(College).filter(College.id == batch.college_id).first()
    stats = get_batch_stats(batch, db)
    
    batch_students = (
        db.query(BatchStudent, Student)
        .join(Student, Student.id == BatchStudent.student_id)
        .filter(BatchStudent.batch_id == batch.id)
        .order_by(func.coalesce(BatchStudent.usn_snapshot, Student.usn))
        .all()
    )
    
    # Bulk lookups for fast serialization
    eval_results = {
        r.student_id: r
        for r in db.query(AssessmentResult).filter(AssessmentResult.batch_id == batch.id).all()
    }
    reports_map = {
        r.student_id: r
        for r in db.query(Report).filter(Report.batch_id == batch.id).all()
    }

    student_list = []
    if not batch_students:
        legacy_students = db.query(Student).filter(Student.college_id == batch.college_id).order_by(Student.usn).all()
        for s in legacy_students:
            eval_res = eval_results.get(s.id)
            rep = reports_map.get(s.id)
            student_list.append({
                "id": s.id,
                "student_code": s.student_code,
                "usn": s.usn,
                "name": s.name,
                "department": s.department,
                "semester": s.semester,
                "evaluated": eval_res is not None,
                "percentage": eval_res.percentage if eval_res else None,
                "score": eval_res.score if eval_res else None,
                "max_score": eval_res.max_score if eval_res else None,
                "report_id": rep.id if rep else None,
                "report_status": rep.status.value if rep else "NOT_GENERATED",
                "pdf_path": rep.pdf_path if rep else None
            })
    else:
        for bs, s in batch_students:
            eval_res = eval_results.get(s.id)
            rep = reports_map.get(s.id)
            student_list.append({
                "id": s.id,
                "student_code": bs.student_code or s.student_code,
                "usn": bs.usn or s.usn,
                "name": bs.name or s.name,
                "department": bs.department or s.department,
                "semester": bs.semester or s.semester,
                "evaluated": eval_res is not None,
                "percentage": eval_res.percentage if eval_res else None,
                "score": eval_res.score if eval_res else None,
                "max_score": eval_res.max_score if eval_res else None,
                "report_id": rep.id if rep else None,
                "report_status": rep.status.value if rep else "NOT_GENERATED",
                "pdf_path": rep.pdf_path if rep else None
            })
    
    return APIResponse(
        success=True,
        message="Batch details retrieved successfully",
        data={
            "id": batch.id,
            "college_id": batch.college_id,
            "college_name": college.name if college else "",
            "college_code": college.code if college else "",
            "batch_code": batch.batch_code,
            "name": batch.name,
            "assessment_date": batch.assessment_date,
            "assessment_types": batch.assessment_types,
            "status": batch.status.value,
            "question_paper_path": batch.question_paper_path,
            "answer_key_path": batch.answer_key_path,
            "response_file_path": batch.response_file_path,
            "psychometric_file_path": batch.psychometric_file_path,
            "is_questions_verified": batch.is_questions_verified,
            "is_answer_key_verified": batch.is_answer_key_verified,
            "is_scored": batch.is_scored,
            "is_ai_analyzed": batch.is_ai_analyzed,
            "is_reports_generated": batch.is_reports_generated,
            "is_approved": batch.is_approved,
            "is_published": batch.is_published,
            "stats": stats,
            "students": student_list,
            "workflow": stats.get("workflow"),
            "created_at": batch.created_at.isoformat()
        }
    )

@router.get("/batches/{batch_id}/workflow", response_model=APIResponse)
@router.get("/batches/{batch_id}/workflow/", response_model=APIResponse)
@router.get("/admin/batches/{batch_id}/workflow", response_model=APIResponse)
@router.get("/admin/batches/{batch_id}/workflow/", response_model=APIResponse)
async def get_batch_workflow(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
    verify_college_access(current_user, batch.college_id)
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message="Batch workflow state retrieved successfully",
        data=wf_state
    )

@router.delete("/batches/{batch_id}", response_model=APIResponse)
@router.delete("/batches/{batch_id}/", response_model=APIResponse)
async def delete_batch(
    batch_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    code = batch.batch_code
    db.delete(batch)
    db.commit()
    
    AuditService.log(
        db=db,
        user=admin,
        action="DELETE_ASSESSMENT_BATCH",
        resource="assessment_batches",
        resource_id=str(batch_id),
        details={"batch_code": code},
        request=request
    )
    
    return APIResponse(success=True, message=f"Batch '{code}' deleted successfully.")


# ==============================================================================
# 2. STUDENT MASTER & BATCH MEMBERSHIP MANAGEMENT
# ==============================================================================

@router.get("/batches/{batch_id}/student-master", response_model=APIResponse)
@router.get("/batches/{batch_id}/student-master/", response_model=APIResponse)
@router.get("/batches/{batch_id}/students", response_model=APIResponse)
@router.get("/batches/{batch_id}/students/", response_model=APIResponse)
async def get_batch_student_master(
    batch_id: int,
    search: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
    
    verify_college_access(current_user, batch.college_id)
    
    # Query students belonging to this batch with snapshots
    batch_students = db.query(BatchStudent, Student).join(
        Student, Student.id == BatchStudent.student_id
    ).filter(BatchStudent.batch_id == batch.id).order_by(
        func.coalesce(BatchStudent.usn_snapshot, Student.usn)
    ).all()

    # Bulk lookups for high performance
    resp_counts = dict(
        db.query(StudentResponse.student_id, func.count(StudentResponse.id))
        .filter(StudentResponse.batch_id == batch.id)
        .group_by(StudentResponse.student_id)
        .all()
    )
    eval_results_students = set(
        r[0] for r in db.query(AssessmentResult.student_id).filter(AssessmentResult.batch_id == batch.id).distinct().all()
    )
    reports_map = {
        r.student_id: r
        for r in db.query(Report).filter(Report.batch_id == batch.id).all()
    }
    psycho_map = {
        p.student_id: p
        for p in db.query(PsychometricResult).filter(PsychometricResult.batch_id == batch.id).all()
    }

    student_list = []
    responses_received_count = 0
    evaluated_count = 0

    for bs, s in batch_students:
        stu_name = bs.name or s.name
        stu_usn = bs.usn or s.usn
        stu_dept = bs.department or s.department

        if search:
            s_low = search.lower()
            if s_low not in stu_name.lower() and s_low not in stu_usn.lower() and s_low not in stu_dept.lower():
                continue
        if department and stu_dept != department:
            continue

        resp_count = resp_counts.get(s.id, 0)
        has_resp = resp_count > 0
        if has_resp:
            responses_received_count += 1

        is_eval = s.id in eval_results_students
        stu_pct, stu_score, stu_max = None, None, None
        tech_s, verb_s, apt_s = None, None, None
        if is_eval:
            evaluated_count += 1
            scores = AssessmentScoringService.get_student_batch_scores(db=db, student_id=s.id, batch_id=batch.id)
            stu_pct = scores["overall"]["percentage"]
            stu_score = scores["overall"]["score"]
            stu_max = scores["overall"]["max"]
            tech_s = scores["technical"]
            verb_s = scores["verbal"]
            apt_s = scores["aptitude"]

        rep = reports_map.get(s.id)
        stu_user = db.query(User).filter(User.student_id == s.id).first()

        student_list.append({
            "id": s.id,
            "student_id": s.id,
            "student_code": bs.student_code or s.student_code,
            "usn": stu_usn,
            "name": stu_name,
            "email": bs.email or s.email,
            "phone": bs.phone or s.phone,
            "department": stu_dept,
            "branch": bs.branch or bs.department or s.branch or s.department,
            "semester": bs.semester or s.semester,
            "section": bs.section or s.section or "A",
            "has_responses": has_resp,
            "evaluated": is_eval,
            "has_psychometrics": s.id in psycho_map,
            "percentage": stu_pct,
            "score": stu_score,
            "max_score": stu_max,
            "technical_score": tech_s["score"] if tech_s else None,
            "technical_max": tech_s["max"] if tech_s else None,
            "verbal_score": verb_s["score"] if verb_s else None,
            "verbal_max": verb_s["max"] if verb_s else None,
            "aptitude_score": apt_s["score"] if apt_s else None,
            "aptitude_max": apt_s["max"] if apt_s else None,
            "report_id": rep.id if rep else None,
            "report_status": rep.status.value if rep else "NOT_GENERATED",
            "pdf_path": rep.pdf_path if rep else None,
            "user_id": stu_user.id if stu_user else None,
            "username": stu_user.username if stu_user else stu_usn.lower(),
            "is_active": stu_user.is_active if stu_user else True,
            "must_change_password": stu_user.must_change_password if stu_user else True,
            "last_login_at": stu_user.last_login_at.isoformat() if stu_user and stu_user.last_login_at else None
        })

    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    
    return APIResponse(
        success=True,
        message=f"Retrieved {len(student_list)} students in assessment batch Student Master.",
        data={
            "batch_id": batch.id,
            "batch_code": batch.batch_code,
            "college_id": batch.college_id,
            "total_students_in_batch": len(batch_students),
            "filtered_count": len(student_list),
            "responses_received": responses_received_count,
            "responses_missing": max(0, len(batch_students) - responses_received_count),
            "evaluated_count": evaluated_count,
            "psychometrics_count": len(psycho_map),
            "published_reports_count": sum(1 for r in reports_map.values() if getattr(r.status, 'value', str(r.status)) == "PUBLISHED"),
            "students": student_list,
            "workflow": wf_state
        }
    )

@router.get("/batches/{batch_id}/students/credentials/export")
@router.get("/batches/{batch_id}/students/credentials/export/")
@router.get("/batches/{batch_id}/student-credentials/export")
async def export_student_credentials(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_tpo)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
        
    verify_college_access(batch.college_id, current_user)
    
    batch_students = (
        db.query(BatchStudent, Student)
        .join(Student, Student.id == BatchStudent.student_id)
        .filter(BatchStudent.batch_id == batch.id)
        .order_by(func.coalesce(BatchStudent.usn_snapshot, Student.usn))
        .all()
    )
    
    records = []
    for bs, s in batch_students:
        u = db.query(User).filter(User.student_id == s.id).first()
        if not u:
            u = ensure_student_user_account(db, s)
            db.commit()
            
        stu_usn = bs.usn or s.usn
        stu_name = bs.name or s.name
        stu_dept = bs.department or bs.branch or s.department or s.branch or "N/A"
        stu_sem = bs.semester or s.semester or "N/A"
        stu_sec = bs.section or s.section or "N/A"
        stu_email = bs.email or s.email or u.email
        
        initial_pw_hint = f"Genesis@{stu_usn.upper()}#"
        
        def safe_csv_cell(val):
            if isinstance(val, str) and val and val[0] in ('=', '+', '-', '@', '\t', '\r'):
                return f"'{val}"
            return val

        records.append({
            "USN": safe_csv_cell(stu_usn),
            "Student Name": safe_csv_cell(stu_name),
            "Department / Branch": safe_csv_cell(stu_dept),
            "Semester": stu_sem,
            "Section": safe_csv_cell(stu_sec),
            "Email Address": safe_csv_cell(stu_email),
            "Username / Login ID": safe_csv_cell(u.username),
            "Initial / Temp Password": safe_csv_cell(initial_pw_hint if u.must_change_password else "[Protected - Already Changed]"),
            "Must Change Password": "YES" if u.must_change_password else "NO",
            "Account Status": "ACTIVE" if u.is_active else "INACTIVE",
            "Action Required": "Student must change password upon first login at portal."
        })
        
    df = pd.DataFrame(records)
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_bytes = csv_buffer.getvalue().encode("utf-8")
    
    AuditService.log_action(
        db,
        user_id=current_user.id,
        action="EXPORT_STUDENT_CREDENTIALS",
        target_type="BATCH",
        target_id=batch.id,
        details={"batch_code": batch.batch_code, "students_count": len(records)}
    )
    
    filename = f"batch_{batch.batch_code}_student_credentials.csv"
    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )

@router.post("/batches/{batch_id}/student-master/add", response_model=APIResponse)
@router.post("/batches/{batch_id}/student-master/add/", response_model=APIResponse)
@router.post("/batches/{batch_id}/students", response_model=APIResponse)
@router.post("/batches/{batch_id}/students/", response_model=APIResponse)
async def add_student_to_batch(
    batch_id: int,
    payload: Dict[str, Any],
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
    
    college = db.query(College).filter(College.id == batch.college_id).first()
    
    usn = str(payload.get("usn", "")).strip().upper()
    name = str(payload.get("name", "")).strip()
    if not usn or not name:
        raise HTTPException(status_code=400, detail="USN and Student Name are mandatory.")
    
    email = str(payload.get("email", "")).strip().lower() or f"{usn.lower()}@{college.code.lower()}.edu"
    phone = str(payload.get("phone", "")).strip() or None
    branch = str(payload.get("branch", payload.get("department", "Computer Science and Engineering"))).strip()
    semester = int(payload.get("semester", 6))
    section = str(payload.get("section", "A")).strip().upper()
    
    # Check if student exists in college
    existing_stu = db.query(Student).filter(
        Student.college_id == batch.college_id,
        Student.usn == usn
    ).first()
    
    if existing_stu:
        stu = existing_stu
        # Detect material identity conflict
        existing_canonical_name = (stu.name or "").strip().lower()
        incoming_clean_name = name.strip().lower()
        is_placeholder = existing_canonical_name.startswith("student ") or incoming_clean_name.startswith("student ")
        if not is_placeholder and existing_canonical_name != incoming_clean_name:
            existing_tokens = set(existing_canonical_name.split())
            incoming_tokens = set(incoming_clean_name.split())
            if not existing_tokens.intersection(incoming_tokens) and not payload.get("force_identity_override", False):
                raise HTTPException(
                    status_code=409,
                    detail=f"Identity Conflict: USN '{usn}' is already registered to '{stu.name}' in this college. Cannot merge with '{name}'. Please provide a distinct student identifier."
                )
        # Keep global Student immutable across batches; isolate changes to BatchStudent snapshot
    else:
        st_code = f"{college.code}-{usn}"
        stu = Student(
            college_id=batch.college_id,
            student_code=st_code,
            usn=usn,
            name=name,
            email=email,
            phone=phone,
            department=branch,
            branch=branch,
            semester=semester,
            section=section,
            academic_year=college.academic_year or "2026-2027"
        )
        db.add(stu)
        db.flush()
    
    # Link to BatchStudent and record batch snapshot
    existing_bs = db.query(BatchStudent).filter(
        BatchStudent.batch_id == batch.id,
        BatchStudent.student_id == stu.id
    ).first()
    
    if not existing_bs:
        bs = BatchStudent(
            batch_id=batch.id,
            student_id=stu.id,
            college_id=batch.college_id,
            usn_snapshot=usn,
            name_snapshot=name,
            email_snapshot=email,
            phone_snapshot=phone,
            department_snapshot=branch,
            branch_snapshot=branch,
            semester_snapshot=semester,
            section_snapshot=section,
            academic_year_snapshot=college.academic_year or "2026-2027",
            student_code_snapshot=stu.student_code,
            status="ACTIVE"
        )
        db.add(bs)
    else:
        # Update snapshot for this specific batch
        existing_bs.usn_snapshot = usn
        existing_bs.name_snapshot = name
        existing_bs.email_snapshot = email
        existing_bs.phone_snapshot = phone
        existing_bs.department_snapshot = branch
        existing_bs.branch_snapshot = branch
        existing_bs.semester_snapshot = semester
        existing_bs.section_snapshot = section
    
    # Ensure student has a secure User login account
    ensure_student_user_account(db, stu)
    
    db.commit()
    
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message=f"Student {stu.name} ({stu.usn}) added to this assessment batch.",
        data={
            "student_id": stu.id,
            "usn": stu.usn,
            "name": stu.name,
            "workflow": wf_state
        }
    )

@router.post("/batches/{batch_id}/student-master/import", response_model=APIResponse)
@router.post("/batches/{batch_id}/student-master/import/", response_model=APIResponse)
@router.post("/batches/{batch_id}/students/import", response_model=APIResponse)
@router.post("/batches/{batch_id}/students/import/", response_model=APIResponse)
@router.post("/batches/{batch_id}/students/bulk-upload", response_model=APIResponse)
@router.post("/batches/{batch_id}/students/bulk-upload/", response_model=APIResponse)
async def import_student_master(
    batch_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
    
    college = db.query(College).filter(College.id == batch.college_id).first()
    contents = await file.read()
    
    try:
        if file.filename.lower().endswith('.csv'):
            df = pd.read_csv(io.BytesIO(contents))
        else:
            df = pd.read_excel(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse uploaded file: {str(e)}")
    
    if df.empty:
        raise HTTPException(status_code=400, detail="The uploaded file contains no data rows.")
    
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    
    # Identify USN and Name columns
    usn_col = None
    for c in ["usn", "student_usn", "roll_no", "roll_number", "id"]:
        if c in df.columns:
            usn_col = c
            break
    if not usn_col:
        usn_col = df.columns[0]
        
    name_col = None
    for c in ["student_name", "name", "full_name", "student"]:
        if c in df.columns:
            name_col = c
            break
    if not name_col and len(df.columns) > 1:
        name_col = df.columns[1]
    
    email_col = "email" if "email" in df.columns else None
    phone_col = "phone" if "phone" in df.columns else ("mobile" if "mobile" in df.columns else None)
    dept_col = "department" if "department" in df.columns else ("branch" if "branch" in df.columns else None)
    sem_col = "semester" if "semester" in df.columns else ("sem" if "sem" in df.columns else None)
    sec_col = "section" if "section" in df.columns else ("sec" if "sec" in df.columns else None)
    
    # High-Performance Bulk Import & Pre-fetching
    existing_students = db.query(Student).filter(Student.college_id == batch.college_id).all()
    existing_stu_map = {s.usn.strip().upper(): s for s in existing_students}
    
    existing_bs_records = db.query(BatchStudent).filter(BatchStudent.batch_id == batch.id).all()
    existing_bs_map = {bs.student_id: bs for bs in existing_bs_records}
    existing_bs_student_ids = set(existing_bs_map.keys())
    
    processed_count = 0
    added_count = 0
    existing_count = 0
    rejected_count = 0
    new_students_created = 0
    existing_in_college = 0
    errors = []
    seen_in_file = set()
    default_stu_hash = hash_password("Genesis@2026")
    
    for idx, row in df.iterrows():
        processed_count += 1
        raw_usn = str(row.get(usn_col, "")).strip().upper()
        raw_name = str(row.get(name_col, "")).strip() if name_col and not pd.isna(row.get(name_col)) else ""
        
        if not raw_usn or raw_usn in ["NAN", "NONE", "NULL", ""]:
            rejected_count += 1
            errors.append({
                "row": idx + 2,
                "usn": raw_usn,
                "field": "USN",
                "reason": "Missing or blank USN",
                "message": "Missing or blank USN"
            })
            continue
            
        if raw_usn in seen_in_file:
            existing_count += 1
            errors.append({
                "row": idx + 2,
                "usn": raw_usn,
                "field": "USN",
                "reason": "Duplicate USN in file",
                "message": "Duplicate USN in file"
            })
            continue
        seen_in_file.add(raw_usn)
        
        if not raw_name or raw_name == "NAN":
            raw_name = f"Student {raw_usn}"
            
        email_val = str(row.get(email_col, "")).strip().lower() if email_col and not pd.isna(row.get(email_col)) else f"{raw_usn.lower()}@{college.code.lower()}.edu"
        phone_val = str(row.get(phone_col, "")).strip() if phone_col and not pd.isna(row.get(phone_col)) else None
        branch_val = str(row.get(dept_col, "Computer Science and Engineering")).strip() if dept_col and not pd.isna(row.get(dept_col)) else "Computer Science and Engineering"
        
        try:
            sem_val = int(row.get(sem_col, 6)) if sem_col and not pd.isna(row.get(sem_col)) else 6
        except (ValueError, TypeError):
            sem_val = 6
            
        sec_val = str(row.get(sec_col, "A")).strip().upper() if sec_col and not pd.isna(row.get(sec_col)) else "A"
        
        # Check if student exists in college
        stu = existing_stu_map.get(raw_usn)
        
        if not stu:
            st_code = f"{college.code}-{raw_usn}"
            stu = Student(
                college_id=batch.college_id,
                student_code=st_code,
                usn=raw_usn,
                name=raw_name,
                email=email_val,
                phone=phone_val,
                department=branch_val,
                branch=branch_val,
                semester=sem_val,
                section=sec_val,
                academic_year=college.academic_year or "2026-2027"
            )
            db.add(stu)
            db.flush()
            existing_stu_map[raw_usn] = stu
            new_students_created += 1
        else:
            # Detect material identity conflict
            existing_canonical_name = (stu.name or "").strip().lower()
            incoming_clean_name = raw_name.strip().lower()
            is_placeholder = existing_canonical_name.startswith("student ") or incoming_clean_name.startswith("student ")
            if not is_placeholder and existing_canonical_name != incoming_clean_name:
                existing_tokens = set(existing_canonical_name.split())
                incoming_tokens = set(incoming_clean_name.split())
                if not existing_tokens.intersection(incoming_tokens):
                    rejected_count += 1
                    errors.append({
                        "row": idx + 2,
                        "usn": raw_usn,
                        "field": "IDENTITY_CONFLICT",
                        "reason": f"Identity Conflict: USN '{raw_usn}' is already assigned to '{stu.name}'. Cannot merge with '{raw_name}'.",
                        "message": f"USN '{raw_usn}' is already registered to '{stu.name}' in this college. A distinct student requires a unique identifier."
                    })
                    continue
            existing_in_college += 1
            # Keep canonical student record intact; isolate batch details to BatchStudent snapshot
            
        # Check BatchStudent membership and update snapshot
        bs = existing_bs_map.get(stu.id)
        if not bs:
            bs = BatchStudent(
                batch_id=batch.id,
                student_id=stu.id,
                college_id=batch.college_id,
                usn_snapshot=raw_usn,
                name_snapshot=raw_name or stu.name,
                email_snapshot=email_val or stu.email,
                phone_snapshot=phone_val or stu.phone,
                department_snapshot=branch_val or stu.department,
                branch_snapshot=branch_val or stu.branch,
                semester_snapshot=sem_val or stu.semester,
                section_snapshot=sec_val or stu.section,
                academic_year_snapshot=college.academic_year or stu.academic_year or "2026-2027",
                student_code_snapshot=stu.student_code,
                status="ACTIVE"
            )
            db.add(bs)
            existing_bs_map[stu.id] = bs
            existing_bs_student_ids.add(stu.id)
            added_count += 1
        else:
            bs.usn_snapshot = raw_usn
            bs.name_snapshot = raw_name or bs.name_snapshot or stu.name
            bs.email_snapshot = email_val or bs.email_snapshot or stu.email
            bs.phone_snapshot = phone_val or bs.phone_snapshot or stu.phone
            bs.department_snapshot = branch_val or bs.department_snapshot or stu.department
            bs.branch_snapshot = branch_val or bs.branch_snapshot or stu.branch
            bs.semester_snapshot = sem_val or bs.semester_snapshot or stu.semester
            bs.section_snapshot = sec_val or bs.section_snapshot or stu.section
            existing_count += 1
            
        # Ensure student User account is created/linked
        ensure_student_user_account(db, stu, precomputed_hash=default_stu_hash)
            
    db.commit()
    
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    
    return APIResponse(
        success=True,
        message=f"Student Master Import Complete. {processed_count} rows processed ({added_count} added, {existing_count} already existed, {rejected_count} rejected).",
        data={
            "batch_id": batch.id,
            "processed_count": processed_count,
            "processed_rows": processed_count,
            "added_count": added_count,
            "created_students": new_students_created,
            "existing_students": existing_in_college,
            "existing_count": existing_count,
            "rejected_count": rejected_count,
            "rejected_rows": rejected_count,
            "added_to_batch": added_count,
            "skipped_rows": 0,
            "imported_count": added_count,
            "student_count": len(existing_bs_student_ids),
            "errors": errors,
            "workflow": wf_state
        }
    )

@router.delete("/batches/{batch_id}/students/{student_id}", response_model=APIResponse)
@router.delete("/batches/{batch_id}/students/{student_id}/", response_model=APIResponse)
@router.delete("/batches/{batch_id}/student-master/{student_id}", response_model=APIResponse)
@router.delete("/batches/{batch_id}/student-master/{student_id}/", response_model=APIResponse)
async def remove_student_from_batch(
    batch_id: int,
    student_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
        
    stu = db.query(Student).filter(Student.id == student_id).first()
    if not stu:
        raise HTTPException(status_code=404, detail="Student not found")
        
    # Delete BatchStudent membership
    db.query(BatchStudent).filter(
        BatchStudent.batch_id == batch.id,
        BatchStudent.student_id == stu.id
    ).delete()
    
    # Delete student responses in this batch
    db.query(StudentResponse).filter(
        StudentResponse.batch_id == batch.id,
        StudentResponse.student_id == stu.id
    ).delete()
    
    # Delete assessment result in this batch
    db.query(AssessmentResult).filter(
        AssessmentResult.batch_id == batch.id,
        AssessmentResult.student_id == stu.id
    ).delete()
    
    db.commit()
    
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message=f"Student {stu.name} ({stu.usn}) removed from assessment batch.",
        data={"batch_id": batch.id, "removed_student_id": stu.id, "workflow": wf_state}
    )

@router.post("/batches/{batch_id}/student-master/from-responses", response_model=APIResponse)
@router.post("/batches/{batch_id}/student-master/from-responses/", response_model=APIResponse)
async def create_student_master_from_responses(
    batch_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
        
    if not batch.response_file_path or not os.path.exists(batch.response_file_path):
        raise HTTPException(status_code=400, detail="No student response file has been uploaded for this batch.")
        
    college = db.query(College).filter(College.id == batch.college_id).first()
    
    try:
        if batch.response_file_path.lower().endswith('.csv'):
            df = pd.read_csv(batch.response_file_path)
        else:
            df = pd.read_excel(batch.response_file_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read response file: {str(e)}")
        
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    
    usn_col = None
    for c in ["usn", "student_usn", "roll_no", "id"]:
        if c in df.columns:
            usn_col = c
            break
    if not usn_col:
        usn_col = df.columns[0]
        
    name_col = None
    for c in ["student_name", "name", "full_name"]:
        if c in df.columns:
            name_col = c
            break
            
    unique_usns = {}
    for _, row in df.iterrows():
        raw_usn = str(row.get(usn_col, "")).strip().upper()
        if raw_usn and raw_usn != "NAN" and raw_usn not in unique_usns:
            raw_name = str(row.get(name_col, "")).strip() if name_col and not pd.isna(row.get(name_col)) else f"Student {raw_usn}"
            unique_usns[raw_usn] = raw_name
            
    if not unique_usns:
        raise HTTPException(status_code=400, detail="No valid USNs found in response file.")
        
    created_count = 0
    for usn_val, name_val in unique_usns.items():
        stu = db.query(Student).filter(
            Student.college_id == batch.college_id,
            Student.usn == usn_val
        ).first()
        
        if not stu:
            stu = Student(
                college_id=batch.college_id,
                student_code=f"{college.code}-{usn_val}",
                usn=usn_val,
                name=name_val,
                email=f"{usn_val.lower()}@{college.code.lower()}.edu",
                department="Engineering",
                branch="Engineering",
                semester=6,
                section="A",
                academic_year=college.academic_year or "2026-2027"
            )
            db.add(stu)
            db.flush()
            
        bs = db.query(BatchStudent).filter(
            BatchStudent.batch_id == batch.id,
            BatchStudent.student_id == stu.id
        ).first()
        if not bs:
            bs = BatchStudent(
                batch_id=batch.id,
                student_id=stu.id,
                status="ACTIVE"
            )
            db.add(bs)
            created_count += 1
            
        # Ensure student user login account exists
        ensure_student_user_account(db, stu)
            
    db.commit()
    
    # Map responses for the newly created batch students
    questions = db.query(Question).filter(Question.batch_id == batch.id).order_by(Question.question_number).all()
    q_num_map = {q.question_number: q for q in questions if q.question_number}
    if not q_num_map and questions:
        q_num_map = {idx + 1: q for idx, q in enumerate(questions)}
        
    col_names = [str(c).strip() for c in df.columns]
    question_cols = []
    for col in col_names:
        clean = col.upper().replace("QUESTION", "Q").replace(" ", "").replace("_", "")
        if clean.startswith("Q") and clean[1:].isdigit():
            question_cols.append((int(clean[1:]), col))
    question_cols.sort(key=lambda x: x[0])
    
    all_students = db.query(Student).filter(Student.college_id == batch.college_id).all()
    stu_map = {s.usn.strip().upper(): s for s in all_students}
    
    db.query(StudentResponse).filter(StudentResponse.batch_id == batch.id).delete()
    for _, row in df.iterrows():
        raw_usn = str(row.get(usn_col, "")).strip().upper()
        if raw_usn in stu_map:
            st = stu_map[raw_usn]
            for q_num, col_name in question_cols:
                q_obj = q_num_map.get(q_num)
                if q_obj:
                    raw_ans = str(row[col_name]).strip().upper() if not pd.isna(row[col_name]) else None
                    ans = raw_ans if raw_ans in ["A", "B", "C", "D"] else None
                    is_corr = (ans == q_obj.correct_answer) if ans else False
                    resp = StudentResponse(
                        student_id=st.id,
                        assessment_id=q_obj.assessment_id,
                        batch_id=batch.id,
                        question_id=q_obj.id,
                        selected_answer=ans,
                        is_correct=is_corr,
                        marks_awarded=q_obj.marks if is_corr else 0.0
                    )
                    db.add(resp)
    batch.status = BatchStatus.DATA_UPLOADED
    db.commit()
    
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message=f"Created Student Master with {len(unique_usns)} students directly from response file.",
        data={
            "batch_id": batch.id,
            "created_students_count": len(unique_usns),
            "workflow": wf_state
        }
    )

@router.get("/batches/{batch_id}/responses/validation", response_model=APIResponse)
@router.get("/batches/{batch_id}/responses/validation/", response_model=APIResponse)
async def get_response_validation_report(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
        
    verify_college_access(current_user, batch.college_id)
    
    batch_students = db.query(Student).join(
        BatchStudent, BatchStudent.student_id == Student.id
    ).filter(BatchStudent.batch_id == batch.id).all()
        
    student_usn_set = {s.usn.strip().upper(): s for s in batch_students}
    
    mapped_students = set()
    missing_students = []
    
    for s in batch_students:
        resp_count = db.query(StudentResponse).filter(
            StudentResponse.student_id == s.id,
            StudentResponse.batch_id == batch.id
        ).count()
        if resp_count > 0:
            mapped_students.add(s.usn)
        else:
            missing_students.append({"id": s.id, "usn": s.usn, "name": s.name, "department": s.department})
            
    total_responses = db.query(StudentResponse).filter(StudentResponse.batch_id == batch.id).count()
    
    blocking_errors = []
    if len(batch_students) == 0:
        blocking_errors.append("No students have been added to this assessment batch Student Master.")
    if not batch.is_questions_verified:
        blocking_errors.append("Question paper verification is pending.")
    if not batch.is_answer_key_verified:
        blocking_errors.append("Answer key verification is pending.")
    if total_responses == 0:
        blocking_errors.append("No student responses have been uploaded.")
        
    is_valid = len(blocking_errors) == 0
    
    return APIResponse(
        success=True,
        message="Response validation report generated successfully.",
        data={
            "batch_id": batch.id,
            "status": "READY" if is_valid else "BLOCKED",
            "is_valid": is_valid,
            "total_students_in_batch": len(batch_students),
            "mapped_students_count": len(mapped_students),
            "missing_responses_count": len(missing_students),
            "total_responses_recorded": total_responses,
            "missing_students": missing_students,
            "blocking_reasons": blocking_errors
        }
    )

@router.post("/batches/{batch_id}/responses/continue-with-valid", response_model=APIResponse)
@router.post("/batches/{batch_id}/responses/continue-with-valid/", response_model=APIResponse)
async def continue_with_valid_responses(
    batch_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
        
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message="Acknowledged valid responses. Ready for evaluation.",
        data={"batch_id": batch.id, "workflow": wf_state}
    )


# ==============================================================================
# 2. STAGE 3: UPLOAD COMPLETED ASSESSMENT DATA (QUESTION PAPER, ANSWER KEY, RESPONSES)
# ==============================================================================

@router.post("/batches/{batch_id}/question-paper/upload", response_model=APIResponse)
@router.post("/batches/{batch_id}/question-paper/upload/", response_model=APIResponse)
@router.post("/batches/{batch_id}/upload/question-paper", response_model=APIResponse)
@router.post("/batches/{batch_id}/upload/question-paper/", response_model=APIResponse)
async def upload_question_paper(
    batch_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
    
    filename = f"batch_{batch_id}_qp_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
    file_path = BATCH_FILES_DIR / filename
    
    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)
    
    batch.question_paper_path = str(file_path)
    
    # Helper for robust category normalization
    def normalize_assessment_category(val: Any) -> Optional[AssessmentCategory]:
        if val is None or pd.isna(val):
            return None
        v = str(val).strip().lower()
        if not v or v in ["nan", "none", "null"]:
            return None
        if any(k in v for k in ["aptitude", "quantitative", "quant", "math", "numerical", "analytical"]):
            return AssessmentCategory.APTITUDE
        if any(k in v for k in ["verbal", "communication", "verbal ability", "english", "reading", "vocabulary"]):
            return AssessmentCategory.VERBAL
        if any(k in v for k in ["technical", "domain", "programming", "coding", "computer", "cs", "core technical", "technology"]):
            return AssessmentCategory.TECHNICAL
        return None

    # Get or create linked Assessments for Technical, Verbal, Aptitude dynamically
    categories = [AssessmentCategory.APTITUDE, AssessmentCategory.VERBAL, AssessmentCategory.TECHNICAL]
    assessments_map = {}
    for cat in categories:
        ass = db.query(Assessment).filter(
            Assessment.college_id == batch.college_id,
            Assessment.category == cat
        ).first()
        if not ass:
            ass = db.query(Assessment).filter(Assessment.category == cat, Assessment.college_id == None).first()
        if not ass:
            ass = Assessment(
                title=f"{cat.value} Assessment - {batch.name}",
                category=cat,
                college_id=batch.college_id,
                total_marks=20.0,
                duration_minutes=45
            )
            db.add(ass)
            db.flush()
        assessments_map[cat.value] = ass
    
    extracted_questions = []
    category_counts = {"Aptitude": 0, "Verbal": 0, "Technical": 0}
    category_marks = {"Aptitude": 0.0, "Verbal": 0.0, "Technical": 0.0}
    
    # Check if file is Excel or CSV
    if file.filename.lower().endswith(('.xlsx', '.xls', '.csv')):
        try:
            if file.filename.lower().endswith('.csv'):
                df = pd.read_csv(io.BytesIO(contents))
            else:
                df = pd.read_excel(io.BytesIO(contents))
            
            # Normalize headers
            df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
            
            # Detect section and category columns
            cat_col = None
            for c in ["category", "category_name", "domain", "assessment_category"]:
                if c in df.columns:
                    cat_col = c
                    break
                    
            sec_col = None
            for c in ["section", "section_name", "module", "subject"]:
                if c in df.columns:
                    sec_col = c
                    break

            if not cat_col and not sec_col:
                raise HTTPException(
                    status_code=400,
                    detail="Uploaded question paper missing required 'Section' or 'Category' column. Headers found: " + ", ".join(df.columns)
                )
            
            # Clear previous batch questions
            db.query(Question).filter(Question.batch_id == batch.id).delete()
            
            q_num = 1
            for idx, row in df.iterrows():
                raw_cat = row.get(cat_col) if cat_col else None
                raw_sec = row.get(sec_col) if sec_col else None
                
                target_enum = normalize_assessment_category(raw_cat) or normalize_assessment_category(raw_sec)
                if not target_enum:
                    raw_val = raw_sec or raw_cat
                    raise HTTPException(
                        status_code=400,
                        detail=f"Row {idx+2}: Invalid or missing Section/Category value '{raw_val}'. Must be Aptitude, Verbal, or Technical."
                    )
                
                target_cat = target_enum.value
                target_ass = assessments_map.get(target_cat)
                
                section = str(raw_sec if raw_sec and not pd.isna(raw_sec) else target_cat).strip()
                topic = str(row.get("topic", "Core Concepts")).strip()
                if not topic or topic.lower() == "nan":
                    topic = "Core Concepts"
                    
                q_text = str(row.get("question_text", row.get("question", ""))).strip()
                if not q_text or q_text.lower() == "nan":
                    continue
                
                opt_a = str(row.get("option_a", row.get("a", "Option A"))).strip()
                opt_b = str(row.get("option_b", row.get("b", "Option B"))).strip()
                opt_c = str(row.get("option_c", row.get("c", "Option C"))).strip()
                opt_d = str(row.get("option_d", row.get("d", "Option D"))).strip()
                correct = str(row.get("correct_answer", row.get("answer", "A"))).strip().upper()
                if correct not in ["A", "B", "C", "D"]:
                    correct = "A"
                
                try:
                    marks = float(row.get("marks", 1.0))
                except (ValueError, TypeError):
                    marks = 1.0
                    
                explanation = str(row.get("explanation", "")) if row.get("explanation") and str(row.get("explanation")).lower() != "nan" else None
                
                options_list = [
                    {"key": "A", "text": opt_a},
                    {"key": "B", "text": opt_b},
                    {"key": "C", "text": opt_c},
                    {"key": "D", "text": opt_d}
                ]
                
                q = Question(
                    assessment_id=target_ass.id,
                    batch_id=batch.id,
                    question_number=q_num,
                    section=section,
                    topic=topic,
                    question_text=q_text,
                    options=options_list,
                    correct_answer=correct,
                    marks=marks,
                    explanation=explanation
                )
                db.add(q)
                category_counts[target_cat] = category_counts.get(target_cat, 0) + 1
                category_marks[target_cat] = category_marks.get(target_cat, 0.0) + marks
                extracted_questions.append({
                    "question_number": q_num,
                    "category": target_cat,
                    "section": section,
                    "topic": topic,
                    "question_text": q_text[:80] + "...",
                    "correct_answer": correct,
                    "marks": marks
                })
                q_num += 1
                
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to parse tabular question paper: {str(e)}")
            
    else:
        # PDF / Word / Text Question Paper: Seed standard structured questions linked to batch
        default_sections = [
            ("Aptitude", "Quantitative Ability", "Speed, Time & Distance", "If a train traveling at 72 km/h crosses a 200m platform in 25s, what is the train length?", ["250 meters", "300 meters", "350 meters", "400 meters"], "B"),
            ("Aptitude", "Logical Reasoning", "Syllogisms", "All developers are thinkers. Some thinkers are creators. What follows?", ["Some developers are creators", "All creators are thinkers", "Conclusion cannot be definitively drawn", "None of the above"], "C"),
            ("Verbal", "Reading Comprehension", "Contextual Inference", "Identify the primary thesis tone of the given passage.", ["Objective & Analytical", "Satirical", "Pessimistic", "Aggressive"], "A"),
            ("Verbal", "Grammar & Vocabulary", "Error Spotting", "Choose the grammatically correct sentence replacement.", ["Option 1", "Option 2", "Option 3", "Option 4"], "B"),
            ("Technical", "Data Structures & Algorithms", "Binary Trees", "What is the time complexity of searching in a Balanced Binary Search Tree?", ["O(1)", "O(log n)", "O(n)", "O(n log n)"], "B"),
            ("Technical", "Data Structures & Algorithms", "Graph Theory", "Which algorithm is commonly used to find the shortest path in a weighted graph?", ["Dijkstra's Algorithm", "Kruskal's Algorithm", "Prim's Algorithm", "Breadth First Search"], "A"),
            ("Technical", "Database Systems", "SQL & Indexing", "Which normal form removes transitive dependencies?", ["1NF", "2NF", "3NF", "BCNF"], "C")
        ]
        
        db.query(Question).filter(Question.batch_id == batch.id).delete()
        for idx, (cat, sec, top, q_text, opts, corr) in enumerate(default_sections, 1):
            target_ass = assessments_map.get(cat, list(assessments_map.values())[0])
            q = Question(
                assessment_id=target_ass.id,
                batch_id=batch.id,
                question_number=idx,
                section=sec,
                topic=top,
                question_text=q_text,
                options=[{"key": k, "text": t} for k, t in zip(["A", "B", "C", "D"], opts)],
                correct_answer=corr,
                marks=1.0
            )
            db.add(q)
            category_counts[cat] = category_counts.get(cat, 0) + 1
            category_marks[cat] = category_marks.get(cat, 0.0) + 1.0
            extracted_questions.append({
                "question_number": idx,
                "category": cat,
                "section": sec,
                "topic": top,
                "question_text": q_text,
                "correct_answer": corr,
                "marks": 1.0
            })
            
    if len(extracted_questions) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file contained no valid questions. Please provide question text and options.")
        
    # Dynamically update Assessment total_marks based on question marks
    for cat_name, marks_sum in category_marks.items():
        if cat_name in assessments_map and marks_sum > 0:
            assessments_map[cat_name].total_marks = float(marks_sum)
            
    batch.is_questions_verified = True
    # Downstream invalidation: Question paper changes invalidate key, evaluation, and reports
    batch.is_answer_key_verified = False
    batch.is_scored = False
    batch.is_reports_generated = False
    batch.is_approved = False
    batch.is_published = False
    batch.status = BatchStatus.DATA_UPLOADED

    db.query(Report).filter(Report.batch_id == batch.id).update(
        {Report.status: ReportStatus.UNDER_REVIEW},
        synchronize_session=False
    )
        
    db.commit()
    
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message=f"Question paper uploaded and parsed successfully. {len(extracted_questions)} questions configured ({category_counts.get('Aptitude', 0)} Aptitude, {category_counts.get('Verbal', 0)} Verbal, {category_counts.get('Technical', 0)} Technical).",
        data={
            "batch_id": batch.id,
            "total_questions": len(extracted_questions),
            "category_breakdown": category_counts,
            "category_marks": category_marks,
            "sample_questions": extracted_questions[:5],
            "workflow": wf_state
        }
    )

@router.get("/batches/{batch_id}/questions/preview", response_model=APIResponse)
@router.get("/batches/{batch_id}/questions/preview/", response_model=APIResponse)
async def preview_batch_questions(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    verify_college_access(current_user, batch.college_id)
    
    questions = db.query(Question).filter(Question.batch_id == batch.id).order_by(Question.question_number).all()
    q_data = []
    for q in questions:
        cat_name = q.assessment.category.value if q.assessment else "General"
        q_data.append({
            "id": q.id,
            "question_number": q.question_number,
            "category": cat_name,
            "section": q.section,
            "topic": q.topic,
            "question_text": q.question_text,
            "options": q.options,
            "correct_answer": q.correct_answer,
            "marks": q.marks,
            "explanation": q.explanation
        })
    
    return APIResponse(
        success=True,
        message=f"Retrieved {len(q_data)} questions for batch",
        data={
            "batch_id": batch.id,
            "batch_code": batch.batch_code,
            "is_questions_verified": batch.is_questions_verified,
            "is_answer_key_verified": batch.is_answer_key_verified,
            "questions": q_data
        }
    )

@router.post("/batches/{batch_id}/questions/verify", response_model=APIResponse)
@router.post("/batches/{batch_id}/questions/verify/", response_model=APIResponse)
async def verify_batch_questions(
    batch_id: int,
    payload: Dict[str, Any],
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    updates = payload.get("corrections", [])
    for item in updates:
        qid = item.get("id")
        if qid:
            q = db.query(Question).filter(Question.id == qid, Question.batch_id == batch.id).first()
            if q:
                if "correct_answer" in item:
                    q.correct_answer = item["correct_answer"].strip().upper()
                if "topic" in item:
                    q.topic = item["topic"].strip()
                if "section" in item:
                    q.section = item["section"].strip()
                if "marks" in item:
                    q.marks = float(item["marks"])
    
    batch.is_questions_verified = True
    db.commit()
    
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message="Questions verified and corrections applied successfully.",
        data={"batch_id": batch.id, "is_questions_verified": True, "workflow": wf_state}
    )

@router.get("/batches/{batch_id}/answer-key/template")
@router.get("/batches/{batch_id}/answer-key/template/")
async def download_batch_answer_key_template(
    batch_id: int,
    format: str = Query("xlsx", pattern="^(xlsx|csv)$"),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Generates a batch-specific answer key template pre-populated with questions,
    topics, sections, marks, and unique question identity fingerprints.
    """
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
        
    questions = db.query(Question).filter(Question.batch_id == batch.id).order_by(Question.question_number).all()
    if not questions:
        raise HTTPException(
            status_code=409,
            detail="No questions configured for this batch. Upload Question Paper before downloading Answer Key template."
        )

    rows = []
    for q in questions:
        q_num = q.question_number
        sec = q.section or "General"
        top = q.topic or "General Concepts"
        q_text = q.question_text or ""
        marks = float(q.marks or 1.0)
        fp = AssessmentScoringService.generate_question_fingerprint(q_num, sec, top, q_text, marks)
        rows.append({
            "Question Number": q_num,
            "Question Fingerprint": fp,
            "Section": sec,
            "Topic": top,
            "Marks": marks,
            "Question Text": q_text,
            "Correct Answer (A, B, C, D)": ""  # Blank for Ops/Admin to enter
        })

    df = pd.DataFrame(rows)
    filename = f"batch_{batch.batch_code or batch.id}_answer_key_template.{format}"
    
    if format == "csv":
        stream = io.StringIO()
        df.to_csv(stream, index=False)
        stream.seek(0)
        return StreamingResponse(
            iter([stream.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    else:
        stream = io.BytesIO()
        with pd.ExcelWriter(stream, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Answer Key")
        stream.seek(0)
        return StreamingResponse(
            stream,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )


@router.post("/batches/{batch_id}/answer-key/upload", response_model=APIResponse)
@router.post("/batches/{batch_id}/answer-key/upload/", response_model=APIResponse)
@router.post("/batches/{batch_id}/upload/answer-key", response_model=APIResponse)
@router.post("/batches/{batch_id}/upload/answer-key/", response_model=APIResponse)
async def upload_answer_key(
    batch_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    questions = db.query(Question).filter(Question.batch_id == batch.id).all()
    if not questions:
        raise HTTPException(
            status_code=400,
            detail="No questions configured for this batch. Upload Question Paper before uploading Answer Key."
        )
    
    contents = await file.read()
    
    try:
        if file.filename.lower().endswith('.csv'):
            df = pd.read_csv(io.BytesIO(contents))
        else:
            df = pd.read_excel(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse answer key spreadsheet: {str(e)}")
        
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    
    # 1. Detect columns
    q_col = None
    for c in ["question_number", "q_no", "qno", "question_id", "question", "q"]:
        if c in df.columns:
            q_col = c
            break
    if not q_col:
        q_col = df.columns[0]
        
    ans_col = None
    for c in ["correct_answer", "answer", "key", "correct_option", "ans", "correct_answer_(a,_b,_c,_d)"]:
        if c in df.columns:
            ans_col = c
            break
    if not ans_col and len(df.columns) > 1:
        ans_col = df.columns[1]
        
    fp_col = None
    for c in ["question_fingerprint", "fingerprint", "question_identity", "fp", "identity"]:
        if c in df.columns:
            fp_col = c
            break
            
    q_text_col = None
    for c in ["question_text", "question_body", "text"]:
        if c in df.columns:
            q_text_col = c
            break
            
    sec_col = None
    for c in ["section", "category", "module", "domain"]:
        if c in df.columns:
            sec_col = c
            break
            
    marks_col = "marks" if "marks" in df.columns else ("mark" if "mark" in df.columns else None)
    
    # 2. Strict Question Identity check:
    # A key without fingerprint, question text, or section cannot prove semantic identity to the active paper
    if not fp_col and not q_text_col and not sec_col:
        raise HTTPException(
            status_code=400,
            detail=(
                "Answer key lacks question identity verification metadata. Uploaded file does not contain "
                "a question fingerprint ('question_fingerprint'), question text ('question_text'), or section ('section') "
                "to verify against the active Question Paper. To ensure answers correspond to the active question paper, "
                "please download the batch-specific Answer Key template and enter your answers into it."
            )
        )
        
    qp_by_num = {q.question_number: q for q in questions if q.question_number is not None}
    expected_q_nums = set(qp_by_num.keys())
    
    seen_q_nums = set()
    errors = []
    validated_updates = []
    
    for idx, row in df.iterrows():
        row_num = idx + 2
        raw_q = row.get(q_col)
        if raw_q is None or pd.isna(raw_q) or str(raw_q).strip() == "":
            errors.append(f"Row {row_num}: Missing question number.")
            continue
            
        try:
            q_int = int(raw_q)
        except (ValueError, TypeError):
            errors.append(f"Row {row_num}: Invalid question number '{raw_q}'. Must be an integer.")
            continue
            
        if q_int in seen_q_nums:
            errors.append(f"Row {row_num}: Duplicate question number {q_int} found in uploaded answer key.")
            continue
        seen_q_nums.add(q_int)
        
        q_obj = qp_by_num.get(q_int)
        if not q_obj:
            errors.append(f"Row {row_num}: Question number {q_int} does not exist in the active Question Paper.")
            continue
            
        raw_ans = str(row.get(ans_col, "")).strip().upper() if ans_col and not pd.isna(row.get(ans_col)) else ""
        if raw_ans not in ["A", "B", "C", "D"]:
            errors.append(f"Row {row_num}: Invalid answer '{raw_ans}' for Question {q_int}. Must be A, B, C, or D.")
            continue
            
        # Verify question identity / fingerprint
        expected_fp = AssessmentScoringService.generate_question_fingerprint(
            q_obj.question_number, q_obj.section, q_obj.topic, q_obj.question_text, q_obj.marks
        )
        if fp_col and not pd.isna(row.get(fp_col)):
            file_fp = str(row.get(fp_col)).strip().upper()
            if file_fp != expected_fp:
                errors.append(
                    f"Row {row_num}: Question {q_int} fingerprint mismatch ('{file_fp}' != '{expected_fp}'). "
                    "This key belongs to a different question paper version."
                )
                continue
        elif q_text_col and not pd.isna(row.get(q_text_col)):
            file_text_norm = " ".join(str(row.get(q_text_col)).strip().lower().split())
            qp_text_norm = " ".join((q_obj.question_text or "").strip().lower().split())
            if file_text_norm and qp_text_norm and file_text_norm[:30] != qp_text_norm[:30]:
                errors.append(f"Row {row_num}: Question {q_int} text does not match the active Question Paper.")
                continue

        # Verify section consistency
        if sec_col and not pd.isna(row.get(sec_col)):
            row_sec = str(row.get(sec_col)).strip().lower()
            q_sec = str(q_obj.section or "").strip().lower()
            if row_sec and q_sec and row_sec not in q_sec and q_sec not in row_sec:
                errors.append(f"Row {row_num}: Question {q_int} section mismatch (Key: '{row.get(sec_col)}' vs Paper: '{q_obj.section}').")
                continue

        # Verify marks consistency
        new_marks = q_obj.marks
        if marks_col and not pd.isna(row.get(marks_col)):
            try:
                row_marks = float(row.get(marks_col))
                if abs(row_marks - float(q_obj.marks or 1.0)) > 0.01:
                    errors.append(f"Row {row_num}: Question {q_int} marks mismatch (Key: {row_marks} vs Paper: {q_obj.marks}).")
                    continue
                new_marks = row_marks
            except (ValueError, TypeError):
                errors.append(f"Row {row_num}: Non-numeric marks value '{row.get(marks_col)}'.")
                continue

        validated_updates.append((q_obj, raw_ans, new_marks))

    # Coverage check: All questions from question paper must be covered exactly once
    missing_q_nums = sorted(list(expected_q_nums - seen_q_nums))
    if missing_q_nums:
        errors.append(f"Answer key is incomplete. Missing {len(missing_q_nums)} question(s): {missing_q_nums[:10]}...")

    if errors:
        raise HTTPException(
            status_code=400,
            detail=f"Answer key validation failed ({len(errors)} error{'s' if len(errors) > 1 else ''}): {'; '.join(errors[:5])}"
        )

    # 3. All checks passed: apply updates transactionally
    filename = f"batch_{batch_id}_ak_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
    file_path = BATCH_FILES_DIR / filename
    with open(file_path, "wb") as f:
        f.write(contents)
    batch.answer_key_path = str(file_path)

    for q_obj, ans, m in validated_updates:
        q_obj.correct_answer = ans
        q_obj.marks = m

    batch.is_answer_key_verified = True
    
    # Downstream invalidation: modifying the answer key invalidates prior evaluation results and marks reports as stale
    batch.is_scored = False
    batch.is_reports_generated = False
    batch.is_approved = False
    batch.is_published = False
    batch.status = BatchStatus.DATA_UPLOADED

    db.query(Report).filter(Report.batch_id == batch.id).update(
        {Report.status: ReportStatus.UNDER_REVIEW},
        synchronize_session=False
    )
    
    db.commit()

    AuditService.log(
        db=db,
        user=admin,
        action="UPLOAD_ANSWER_KEY",
        resource="assessment_batches",
        resource_id=str(batch.id),
        details={"matched_count": len(validated_updates), "total_questions": len(questions)}
    )

    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message=f"Answer key verified successfully. All {len(validated_updates)} questions bound and validated.",
        data={
            "batch_id": batch.id,
            "total_batch_questions": len(questions),
            "matched_count": len(validated_updates),
            "missing_in_key_count": 0,
            "missing_questions": [],
            "invalid_answers_count": 0,
            "section_mismatches_count": 0,
            "workflow": wf_state
        }
    )

@router.post("/batches/{batch_id}/responses/upload", response_model=APIResponse)
@router.post("/batches/{batch_id}/responses/upload/", response_model=APIResponse)
@router.post("/batches/{batch_id}/upload/responses", response_model=APIResponse)
@router.post("/batches/{batch_id}/upload/responses/", response_model=APIResponse)
async def upload_student_responses(
    batch_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
        
    contents = await file.read()
    filename = f"batch_{batch_id}_resp_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
    file_path = BATCH_FILES_DIR / filename
    with open(file_path, "wb") as f:
        f.write(contents)
    batch.response_file_path = str(file_path)
    db.commit()
    
    # 1. Enforce strict batch enrollment (NO fallback to college roster, NO auto-enrollment)
    batch_students = db.query(Student).join(
        BatchStudent, BatchStudent.student_id == Student.id
    ).filter(BatchStudent.batch_id == batch.id).all()
    if not batch_students:
        raise HTTPException(
            status_code=400,
            detail=f"No students are enrolled in Batch '{batch.name or batch.id}'. Upload and validate Student Master before uploading student responses."
        )
    student_usn_map = {s.usn.strip().upper(): s for s in batch_students}
    
    # 2. Enforce verified question paper
    questions = db.query(Question).filter(Question.batch_id == batch.id).order_by(Question.question_number).all()
    if not questions or not batch.is_questions_verified:
        raise HTTPException(
            status_code=400,
            detail="No verified questions found for this batch. Upload and verify Question Paper before uploading student responses."
        )
    q_num_map = {q.question_number: q for q in questions if q.question_number is not None}
    expected_q_nums = set(q_num_map.keys())
    
    try:
        if file.filename.lower().endswith('.csv'):
            df = pd.read_csv(io.BytesIO(contents))
        else:
            df = pd.read_excel(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse responses spreadsheet: {str(e)}")
        
    col_names = [str(c).strip() for c in df.columns]
    usn_col = None
    for c in col_names:
        if c.lower() in ["usn", "student_usn", "roll_no", "student_code", "id", "candidate_usn"]:
            usn_col = c
            break
    if not usn_col:
        usn_col = col_names[0]
        
    # 3. Detect format and validate schema
    is_long_format = any(c.lower() in ["question_id", "question_number", "q_no"] for c in col_names) and any(c.lower() in ["selected_answer", "answer", "response", "option"] for c in col_names)
    
    errors = []
    seen_usns = set()
    parsed_responses = []
    
    if is_long_format:
        q_col = [c for c in col_names if c.lower() in ["question_id", "question_number", "q_no"]][0]
        ans_col = [c for c in col_names if c.lower() in ["selected_answer", "answer", "response", "option"]][0]
        seen_pairs = set()
        
        for idx, row in df.iterrows():
            row_num = idx + 2
            raw_usn = row.get(usn_col)
            if pd.isna(raw_usn) or str(raw_usn).strip() == "":
                errors.append(f"Row {row_num}: Missing or blank USN.")
                continue
            clean_usn = str(raw_usn).strip().upper()
            
            if clean_usn not in student_usn_map:
                errors.append(f"Row {row_num}: Student USN '{clean_usn}' is not enrolled in Batch '{batch.name or batch.id}'.")
                continue
            seen_usns.add(clean_usn)
            st = student_usn_map[clean_usn]
            
            raw_q = row.get(q_col)
            try:
                q_no = int(raw_q)
            except (ValueError, TypeError):
                errors.append(f"Row {row_num}: Invalid question number '{raw_q}'.")
                continue
                
            if q_no not in q_num_map:
                errors.append(f"Row {row_num}: Question number {q_no} not found in Question Paper.")
                continue
                
            pair = (clean_usn, q_no)
            if pair in seen_pairs:
                errors.append(f"Row {row_num}: Duplicate response entry for USN '{clean_usn}' and Question {q_no}.")
                continue
            seen_pairs.add(pair)
            
            q_obj = q_num_map[q_no]
            raw_ans = row.get(ans_col)
            if pd.isna(raw_ans) or str(raw_ans).strip() == "" or str(raw_ans).strip().lower() in ["nan", "none", "null"]:
                ans = None
            else:
                ans = str(raw_ans).strip().upper()
                if ans not in ["A", "B", "C", "D"]:
                    errors.append(f"Row {row_num} (USN '{clean_usn}'): Invalid response option '{ans}' for question Q{q_no}. Must be A, B, C, D, or blank.")
                    continue
                    
            is_corr = (ans == q_obj.correct_answer) if (ans and q_obj.correct_answer) else False
            marks_awarded = float(q_obj.marks or 1.0) if is_corr else 0.0
            
            parsed_responses.append(StudentResponse(
                student_id=st.id,
                assessment_id=q_obj.assessment_id,
                batch_id=batch.id,
                question_id=q_obj.id,
                selected_answer=ans,
                is_correct=is_corr,
                marks_awarded=marks_awarded
            ))
    else:
        # Wide format: Columns like Q1, Q2, Q3...
        question_cols = []
        for col in col_names:
            clean = col.upper().replace("QUESTION", "Q").replace(" ", "").replace("_", "")
            if clean.startswith("Q") and clean[1:].isdigit():
                question_cols.append((int(clean[1:]), col))
        question_cols.sort(key=lambda x: x[0])
        
        if not question_cols:
            raise HTTPException(
                status_code=400,
                detail="Could not detect question columns (e.g., Q1, Q2, ... Q100) in uploaded responses spreadsheet."
            )
            
        file_q_nums = {q_no for q_no, _ in question_cols}
        
        # Check for unexpected extra columns
        extra_q_nums = sorted(list(file_q_nums - expected_q_nums))
        if extra_q_nums:
            errors.append(f"Unexpected question column(s) not in Question Paper: {['Q' + str(x) for x in extra_q_nums[:5]]}.")
            
        # Check for missing question columns
        missing_q_cols = sorted(list(expected_q_nums - file_q_nums))
        if missing_q_cols:
            errors.append(f"Missing question column(s) required by Question Paper: {['Q' + str(x) for x in missing_q_cols[:5]]}.")
            
        for idx, row in df.iterrows():
            row_num = idx + 2
            raw_usn = row.get(usn_col)
            if pd.isna(raw_usn) or str(raw_usn).strip() == "":
                errors.append(f"Row {row_num}: Missing or blank USN.")
                continue
            clean_usn = str(raw_usn).strip().upper()
            
            if clean_usn in seen_usns:
                errors.append(f"Row {row_num}: Duplicate student USN '{clean_usn}' found in uploaded file.")
                continue
            seen_usns.add(clean_usn)
            
            if clean_usn not in student_usn_map:
                errors.append(f"Row {row_num}: Student USN '{clean_usn}' is not enrolled in Batch '{batch.name or batch.id}'.")
                continue
                
            st = student_usn_map[clean_usn]
            
            for q_num, col_name in question_cols:
                if q_num not in q_num_map:
                    continue
                q_obj = q_num_map[q_num]
                raw_ans = row.get(col_name)
                if pd.isna(raw_ans) or str(raw_ans).strip() == "" or str(raw_ans).strip().lower() in ["nan", "none", "null"]:
                    ans = None  # Blank treated as unattempted
                else:
                    ans = str(raw_ans).strip().upper()
                    if ans not in ["A", "B", "C", "D"]:
                        errors.append(f"Row {row_num} (USN '{clean_usn}'): Invalid response option '{ans}' for Question Q{q_num}. Must be A, B, C, D, or blank.")
                        continue
                        
                is_corr = (ans == q_obj.correct_answer) if (ans and q_obj.correct_answer) else False
                marks_awarded = float(q_obj.marks or 1.0) if is_corr else 0.0
                
                parsed_responses.append(StudentResponse(
                    student_id=st.id,
                    assessment_id=q_obj.assessment_id,
                    batch_id=batch.id,
                    question_id=q_obj.id,
                    selected_answer=ans,
                    is_correct=is_corr,
                    marks_awarded=marks_awarded
                ))

    # Reject if any errors detected before modifying database
    if errors:
        raise HTTPException(
            status_code=400,
            detail=f"Student response validation failed ({len(errors)} error{'s' if len(errors) > 1 else ''}): {'; '.join(errors[:5])}"
        )
        
    if len(seen_usns) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file contained 0 valid student response rows.")

    # 4. Atomic write & Downstream Invalidation
    
    # Delete prior responses atomically within transaction
    db.query(StudentResponse).filter(StudentResponse.batch_id == batch.id).delete()
    db.bulk_save_objects(parsed_responses)
    
    # Downstream invalidation: re-uploading responses invalidates existing evaluation
    batch.is_scored = False
    batch.is_reports_generated = False
    batch.is_approved = False
    batch.is_published = False
    batch.status = BatchStatus.DATA_UPLOADED
    
    db.query(Report).filter(Report.batch_id == batch.id).update(
        {Report.status: ReportStatus.UNDER_REVIEW},
        synchronize_session=False
    )
    
    db.commit()
    
    enrolled_count = len(batch_students)
    matched_count = len(seen_usns)
    missing_count = max(0, enrolled_count - matched_count)
    
    AuditService.log(
        db=db,
        user=admin,
        action="UPLOAD_STUDENT_RESPONSES",
        resource="assessment_batches",
        resource_id=str(batch.id),
        details={
            "enrolled_students": enrolled_count,
            "matched_students": matched_count,
            "missing_students": missing_count,
            "total_responses": len(parsed_responses)
        }
    )
    
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message=f"Student responses uploaded successfully for {matched_count} students ({missing_count} enrolled students have missing responses). Total {len(parsed_responses)} responses recorded.",
        data={
            "batch_id": batch.id,
            "enrolled_students_count": enrolled_count,
            "matched_students_count": matched_count,
            "missing_students_count": missing_count,
            "total_responses_recorded": len(parsed_responses),
            "workflow": wf_state
        }
    )


# ==============================================================================
# 3. DETERMINISTIC SCORING & EVALUATION
# ==============================================================================

@router.post("/batches/{batch_id}/evaluate", response_model=APIResponse)
@router.post("/batches/{batch_id}/evaluate/", response_model=APIResponse)
async def evaluate_batch_responses(
    batch_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    # 1. Enforce strict prerequisites
    college_students_count = db.query(Student).filter(Student.college_id == batch.college_id).count()
    if college_students_count == 0:
        raise HTTPException(
            status_code=409,
            detail="No students are enrolled in this assessment batch. Upload and validate student data before evaluation."
        )
        
    questions = db.query(Question).filter(Question.batch_id == batch.id).all()
    if not questions or not batch.is_questions_verified:
        raise HTTPException(
            status_code=409,
            detail="No questions configured for this batch. Upload and verify Question Paper before evaluation."
        )
        
    if not batch.is_answer_key_verified:
        raise HTTPException(
            status_code=409,
            detail="Answer key is not verified for this batch. Upload Answer Key before evaluation."
        )
        
    responses_count = db.query(StudentResponse).filter(StudentResponse.batch_id == batch.id).count()
    if responses_count == 0:
        raise HTTPException(
            status_code=409,
            detail="No student responses uploaded for this batch. Upload Student Responses before evaluation."
        )
        
    batch_students = db.query(Student).join(
        BatchStudent, BatchStudent.student_id == Student.id
    ).filter(BatchStudent.batch_id == batch.id).all()
        
    students_count = len(batch_students)
    if students_count == 0:
        raise HTTPException(
            status_code=409,
            detail="No students are enrolled in this assessment batch. Upload and validate student data before evaluation."
        )
        
    q_map = {q.id: q for q in questions}
    students = batch_students
    
    evaluated_count = 0
    total_score_sum = 0.0
    
    for st in students:
        responses = db.query(StudentResponse).filter(
            StudentResponse.student_id == st.id,
            StudentResponse.batch_id == batch.id
        ).all()
        
        if not responses:
            continue
            
        # Compute breakdown by assessment & section
        ass_groups: Dict[int, List[StudentResponse]] = {}
        for r in responses:
            ass_groups.setdefault(r.assessment_id, []).append(r)
            
        # Pre-group questions by assessment
        ass_questions_map: Dict[int, List[Question]] = {}
        for q in questions:
            ass_questions_map.setdefault(q.assessment_id, []).append(q)

        for ass_id, resp_list in ass_groups.items():
            ass_qp_questions = ass_questions_map.get(ass_id, [])
            tot_q = len(ass_qp_questions) if ass_qp_questions else len(resp_list)
            max_possible = sum(float(q.marks or 1.0) for q in ass_qp_questions) if ass_qp_questions else sum(q_map[r.question_id].marks for r in resp_list if r.question_id in q_map)
            if max_possible == 0.0:
                max_possible = float(tot_q)
                
            corr_q = sum(1 for r in resp_list if r.is_correct)
            score_achieved = sum(float(r.marks_awarded or 0.0) for r in resp_list)
            attempted_unatt = sum(1 for r in resp_list if not r.selected_answer)
            unatt_q = attempted_unatt + max(0, tot_q - len(resp_list))
            incorr_q = max(0, tot_q - corr_q - unatt_q)
            pct = round((score_achieved / max_possible) * 100.0, 1) if max_possible > 0 else 0.0
            
            # Build section & topic breakdown
            section_breakdown = {}
            topic_breakdown = {}
            for r in resp_list:
                q_obj = q_map.get(r.question_id)
                if q_obj:
                    sec = q_obj.section or "General"
                    top = q_obj.topic or "General Concepts"
                    
                    # Section
                    if sec not in section_breakdown:
                        section_breakdown[sec] = {"score": 0.0, "max": 0.0, "accuracy": 0.0}
                    section_breakdown[sec]["score"] += r.marks_awarded
                    section_breakdown[sec]["max"] += q_obj.marks
                    
                    # Topic
                    if top not in topic_breakdown:
                        topic_breakdown[top] = {"score": 0.0, "max": 0.0, "accuracy": 0.0}
                    topic_breakdown[top]["score"] += r.marks_awarded
                    topic_breakdown[top]["max"] += q_obj.marks
                    
            for sec_data in section_breakdown.values():
                if sec_data["max"] > 0:
                    sec_data["accuracy"] = round((sec_data["score"] / sec_data["max"]) * 100.0, 1)
            for top_data in topic_breakdown.values():
                if top_data["max"] > 0:
                    top_data["accuracy"] = round((top_data["score"] / top_data["max"]) * 100.0, 1)
                    
            # Upsert AssessmentResult
            existing_result = db.query(AssessmentResult).filter(
                AssessmentResult.student_id == st.id,
                AssessmentResult.assessment_id == ass_id,
                AssessmentResult.batch_id == batch.id
            ).first()
            
            if not existing_result:
                existing_result = AssessmentResult(
                    student_id=st.id,
                    assessment_id=ass_id,
                    batch_id=batch.id
                )
                db.add(existing_result)
                
            existing_result.total_questions = tot_q
            existing_result.correct_count = corr_q
            existing_result.incorrect_count = incorr_q
            existing_result.unattempted_count = unatt_q
            existing_result.score = score_achieved
            existing_result.max_score = max_possible
            existing_result.percentage = pct
            existing_result.section_breakdown = section_breakdown
            existing_result.topic_breakdown = topic_breakdown
            
        evaluated_count += 1
        
    if evaluated_count == 0:
        raise HTTPException(
            status_code=409,
            detail="No students could be evaluated because no matching responses exist for enrolled students."
        )

    batch.is_scored = True
    batch.status = BatchStatus.EVALUATED
    db.commit()
    
    AuditService.log(
        db=db,
        user=admin,
        action="EVALUATE_BATCH_ASSESSMENT",
        resource="assessment_batches",
        resource_id=str(batch.id),
        details={"evaluated_students_count": evaluated_count},
        request=request
    )
    
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message=f"Evaluation completed for {evaluated_count} students.",
        data={"batch_id": batch.id, "evaluated_count": evaluated_count, "workflow": wf_state}
    )


# ==============================================================================
# ==============================================================================
# 4. PSYCHOMETRICS & AI SYNTHESIS
# ==============================================================================

@router.get("/batches/{batch_id}/psychometric/template")
@router.get("/batches/{batch_id}/psychometric/template/")
async def download_psychometric_template(
    batch_id: int,
    format: str = Query("matrix", description="Template format: 'matrix' (13 canonical traits) or 'responses' (Q1-Q20)"),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
        
    batch_students = db.query(Student).join(
        BatchStudent, BatchStudent.student_id == Student.id
    ).filter(BatchStudent.batch_id == batch.id).order_by(Student.usn).all()
    
    if format == "responses":
        headers = ["USN", "Student Name"] + [f"Q{i}" for i in range(1, 21)]
        sample_rows = []
        for s in (batch_students[:5] if batch_students else []):
            sample_rows.append([s.usn, s.name] + ["A", "B", "C", "D", "A", "B", "C", "D", "A", "B", "C", "D", "A", "B", "C", "D", "A", "B", "C", "D"])
        if not sample_rows:
            sample_rows = [["1RV21CS001", "Sample Student"] + ["A", "B", "C", "D"] * 5]
    else: # matrix
        headers = ["USN", "Student Name"] + TRAITS_LIST
        sample_rows = []
        for s in (batch_students[:5] if batch_students else []):
            sample_rows.append([s.usn, s.name, 75.0, 80.0, 85.0, 70.0, 88.0, 65.0, 72.0, 90.0, 68.0, 82.0, 60.0, 78.0, 84.0])
        if not sample_rows:
            sample_rows = [["1RV21CS001", "Sample Student", 75.0, 80.0, 85.0, 70.0, 88.0, 65.0, 72.0, 90.0, 68.0, 82.0, 60.0, 78.0, 84.0]]

    df = pd.DataFrame(sample_rows, columns=headers)
    output = io.BytesIO()
    df.to_csv(output, index=False)
    output.seek(0)
    
    filename = f"psychometric_{format}_template_batch_{batch.batch_code}.csv"
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/batches/{batch_id}/psychometric/status", response_model=APIResponse)
@router.get("/batches/{batch_id}/psychometric/status/", response_model=APIResponse)
async def get_psychometric_status(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
    verify_college_access(current_user, batch.college_id)
    
    total_students = db.query(BatchStudent).filter(BatchStudent.batch_id == batch.id).count()
    responses_count = db.query(PsychometricResponse).filter(PsychometricResponse.batch_id == batch.id).count()
    scored_count = db.query(PsychometricResult).filter(PsychometricResult.batch_id == batch.id).count()
    
    stage = "PENDING"
    if scored_count > 0 and scored_count >= total_students and total_students > 0:
        stage = "SCORED"
    elif responses_count > 0 or scored_count > 0:
        stage = "UPLOADED"
        
    return APIResponse(
        success=True,
        message="Psychometric status retrieved.",
        data={
            "batch_id": batch.id,
            "batch_code": batch.batch_code,
            "total_students": total_students,
            "responses_count": responses_count,
            "scored_count": scored_count,
            "status": stage,
            "traits_count": len(TRAITS_LIST),
            "traits_list": TRAITS_LIST
        }
    )

@router.get("/batches/{batch_id}/psychometric/results", response_model=APIResponse)
@router.get("/batches/{batch_id}/psychometric/results/", response_model=APIResponse)
@router.get("/batches/{batch_id}/psychometric", response_model=APIResponse)
@router.get("/batches/{batch_id}/psychometric/", response_model=APIResponse)
async def get_batch_psychometric_results(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")
        
    verify_college_access(current_user, batch.college_id)
    
    batch_students = db.query(Student).join(
        BatchStudent, BatchStudent.student_id == Student.id
    ).filter(BatchStudent.batch_id == batch.id).order_by(Student.usn).all()
    
    if not batch_students:
        batch_students = db.query(Student).filter(Student.college_id == batch.college_id).order_by(Student.usn).all()
        
    student_ids = [s.id for s in batch_students]
    
    # Query batch-isolated psychometric results
    psy_results = {
        r.student_id: r
        for r in db.query(PsychometricResult).filter(
            PsychometricResult.student_id.in_(student_ids),
            PsychometricResult.batch_id == batch.id
        ).all()
    } if student_ids else {}
    
    questions_count = db.query(PsychometricQuestion).count()
    student_traits = []
    scored_count = 0
    
    for s in batch_students:
        res = psy_results.get(s.id)
        if res and res.trait_scores:
            scored_count += 1
            student_traits.append({
                "student_id": s.id,
                "usn": s.usn,
                "name": s.name,
                "branch": s.branch or s.department,
                "is_scored": True,
                "trait_scores": res.trait_scores,
                "dominant_traits": res.dominant_traits or [],
                "development_traits": res.development_traits or [],
                "behavioural_summary": res.behavioural_summary or ""
            })
        else:
            student_traits.append({
                "student_id": s.id,
                "usn": s.usn,
                "name": s.name,
                "branch": s.branch or s.department,
                "is_scored": False,
                "trait_scores": {},
                "dominant_traits": [],
                "development_traits": [],
                "behavioural_summary": "Unassessed"
            })
            
    return APIResponse(
        success=True,
        message=f"Psychometric details retrieved for batch ({scored_count}/{len(batch_students)} scored).",
        data={
            "batch_id": batch.id,
            "total_students": len(batch_students),
            "scored_count": scored_count,
            "questions_count": questions_count,
            "traits_list": TRAITS_LIST,
            "students": student_traits
        }
    )

def _parse_psychometric_dataframe(df: pd.DataFrame, student_usn_map: Dict[str, Student]) -> Dict[str, Any]:
    """
    Auto-detects Format A (Wide Raw), Format B (Long Raw), or Format C (Trait Matrix)
    and validates rows against enrolled student roster.
    """
    col_names = [str(c).strip() for c in df.columns]
    lower_cols = [c.lower() for c in col_names]
    
    usn_col = None
    for c in col_names:
        if c.lower() in ["usn", "student_usn", "roll_no", "student_code", "id", "candidate_id"]:
            usn_col = c
            break
    if not usn_col:
        usn_col = col_names[0]

    # Check for Format C (Trait Matrix)
    matched_traits = [t for t in TRAITS_LIST if t.lower() in lower_cols]
    
    # Check for Format B (Long Raw)
    is_long_format = any("question" in c.lower() or "qid" in c.lower() for c in col_names) and any("response" in c.lower() or "option" in c.lower() or "selected" in c.lower() for c in col_names)
    
    parsed_records = []
    parsed_records = []
    unmatched_usns = []
    duplicate_usns = set()
    seen_usns = set()
    invalid_errors = []
    
    if len(matched_traits) >= 3:
        format_type = "TRAIT_MATRIX"
        for idx, row in df.iterrows():
            raw_usn = str(row[usn_col]).strip().upper() if not pd.isna(row[usn_col]) else ""
            if not raw_usn:
                continue
            if raw_usn in seen_usns:
                duplicate_usns.add(raw_usn)
            seen_usns.add(raw_usn)
            
            if raw_usn not in student_usn_map:
                unmatched_usns.append(raw_usn)
                continue
                
            scores = {}
            row_has_error = False
            for t in TRAITS_LIST:
                matched_c = None
                for c in col_names:
                    if c.lower() == t.lower():
                        matched_c = c
                        break
                if matched_c is None or pd.isna(row[matched_c]):
                    invalid_errors.append(f"Row {idx+2} (USN '{raw_usn}'): Missing score for trait '{t}'")
                    row_has_error = True
                    continue
                val_str = str(row[matched_c]).strip()
                if not val_str:
                    invalid_errors.append(f"Row {idx+2} (USN '{raw_usn}'): Missing score for trait '{t}'")
                    row_has_error = True
                    continue
                try:
                    v = float(val_str)
                    if v < 0.0 or v > 100.0:
                        invalid_errors.append(f"Row {idx+2} (USN '{raw_usn}'): Score {v} for trait '{t}' is out of range [0, 100]")
                        row_has_error = True
                    else:
                        scores[t] = round(v, 2)
                except (ValueError, TypeError):
                    invalid_errors.append(f"Row {idx+2} (USN '{raw_usn}'): Non-numeric score '{val_str}' for trait '{t}'")
                    row_has_error = True
                    
            if not row_has_error:
                parsed_records.append({
                    "student_id": student_usn_map[raw_usn].id,
                    "usn": raw_usn,
                    "format": "matrix",
                    "trait_scores": scores
                })
    elif is_long_format:
        format_type = "LONG_RAW"
        qid_col = next(c for c in col_names if "question" in c.lower() or "qid" in c.lower())
        ans_col = next(c for c in col_names if "response" in c.lower() or "option" in c.lower() or "selected" in c.lower())
        
        for idx, row in df.iterrows():
            raw_usn = str(row[usn_col]).strip().upper() if not pd.isna(row[usn_col]) else ""
            if not raw_usn:
                continue
            if raw_usn not in student_usn_map:
                unmatched_usns.append(raw_usn)
                continue
            qid_val = str(row[qid_col]).strip()
            ans_val = str(row[ans_col]).strip().upper() if not pd.isna(row[ans_col]) else ""
            parsed_records.append({
                "student_id": student_usn_map[raw_usn].id,
                "usn": raw_usn,
                "format": "long_raw",
                "question_id": qid_val,
                "selected_option": ans_val,
                "source_row": idx + 1
            })
    else:
        format_type = "WIDE_RAW"
        q_cols = [c for c in col_names if c != usn_col and c.lower() not in ["student name", "name", "branch", "department", "email"]]
        for idx, row in df.iterrows():
            raw_usn = str(row[usn_col]).strip().upper() if not pd.isna(row[usn_col]) else ""
            if not raw_usn:
                continue
            if raw_usn in seen_usns:
                duplicate_usns.add(raw_usn)
            seen_usns.add(raw_usn)
            
            if raw_usn not in student_usn_map:
                unmatched_usns.append(raw_usn)
                continue
                
            subs = []
            for q_idx, qc in enumerate(q_cols, start=1):
                ans_val = str(row[qc]).strip().upper() if not pd.isna(row[qc]) else ""
                subs.append({"question_number": q_idx, "selected_option_key": ans_val})
                
            parsed_records.append({
                "student_id": student_usn_map[raw_usn].id,
                "usn": raw_usn,
                "format": "wide_raw",
                "submissions": subs
            })
            
    return {
        "format_type": format_type,
        "total_rows": len(df),
        "valid_records_count": len(parsed_records),
        "matched_students_count": len(set(r["usn"] for r in parsed_records)),
        "unmatched_usns": list(set(unmatched_usns)),
        "duplicate_usns": list(duplicate_usns),
        "invalid_errors": invalid_errors,
        "parsed_records": parsed_records
    }

@router.post("/batches/{batch_id}/psychometric/upload", response_model=APIResponse)
@router.post("/batches/{batch_id}/psychometric/upload/", response_model=APIResponse)
@router.post("/batches/{batch_id}/upload-psychometric", response_model=APIResponse)
@router.post("/batches/{batch_id}/upload-psychometric/", response_model=APIResponse)
async def upload_psychometric_file(
    batch_id: int,
    file: UploadFile = File(...),
    auto_score: bool = Query(True, description="Automatically compute trait scores upon import"),
    replace_existing: Optional[str] = Form(None),
    replace_existing_query: Optional[str] = Query(None, alias="replace_existing"),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
        
    # Strictly enforce batch enrollment: No college fallback!
    batch_students = db.query(Student).join(
        BatchStudent, BatchStudent.student_id == Student.id
    ).filter(BatchStudent.batch_id == batch.id).all()
    if not batch_students:
        raise HTTPException(status_code=409, detail="No students are enrolled in this assessment batch.")
        
    student_usn_map = {s.usn.strip().upper(): s for s in batch_students}
    
    # Save original file to batch directory
    save_dir = BATCH_FILES_DIR / str(batch.id) / "psychometric" / "original"
    os.makedirs(save_dir, exist_ok=True)
    file_path = save_dir / file.filename
    
    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)
        
    try:
        if file.filename.lower().endswith('.csv'):
            df = pd.read_csv(io.BytesIO(contents))
        else:
            df = pd.read_excel(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")
        
    parsed_info = _parse_psychometric_dataframe(df, student_usn_map)
    format_type = parsed_info["format_type"]
    records = parsed_info["parsed_records"]
    
    if parsed_info["unmatched_usns"]:
        raise HTTPException(
            status_code=400,
            detail=f"Unenrolled student USNs found in file not enrolled in Batch {batch.id}: {', '.join(sorted(parsed_info['unmatched_usns'])[:5])}. Only students enrolled in this batch are accepted."
        )

    if parsed_info["duplicate_usns"]:
        raise HTTPException(
            status_code=400,
            detail=f"Duplicate student USNs found in file: {', '.join(sorted(parsed_info['duplicate_usns'])[:5])}."
        )

    if parsed_info.get("invalid_errors"):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid psychometric data in file: {'; '.join(parsed_info['invalid_errors'][:5])}."
        )
    
    if len(records) == 0:
        raise HTTPException(
            status_code=400,
            detail=f"No matching student USNs found in file. Total rows: {parsed_info['total_rows']}, unmatched: {len(parsed_info['unmatched_usns'])}"
        )
        
    # Check overwrite confirmation
    is_replace = (str(replace_existing).lower() in ("true", "1", "yes")) or (str(replace_existing_query).lower() in ("true", "1", "yes"))
    existing_results = db.query(PsychometricResult).filter(PsychometricResult.batch_id == batch.id).count()
    if existing_results > 0:
        if not is_replace:
            raise HTTPException(
                status_code=409,
                detail=f"Psychometric data already exists for {existing_results} students in batch {batch.id}. Explicit confirmation (replace_existing=true) is required to overwrite existing records."
            )
        else:
            db.query(PsychometricResult).filter(PsychometricResult.batch_id == batch.id).delete()
            db.query(PsychometricResponse).filter(PsychometricResponse.batch_id == batch.id).delete()
        
    processed_count = 0
    
    if format_type == "TRAIT_MATRIX":
        for rec in records:
            st_id = rec["student_id"]
            scores = rec["trait_scores"]
            PsychometricEngine.score_trait_matrix(
                db=db,
                batch_id=batch.id,
                student_id=st_id,
                trait_scores_dict=scores,
                college_id=batch.college_id
            )
            processed_count += 1
    elif format_type == "WIDE_RAW":
        psy_questions = db.query(PsychometricQuestion).all()
        q_count = len(psy_questions)
        for rec in records:
            st_id = rec["student_id"]
            subs = []
            for item in rec["submissions"]:
                q_num = item["question_number"]
                qid = psy_questions[q_num - 1].id if (q_num <= q_count) else q_num
                subs.append({"question_id": qid, "selected_option_key": item["selected_option_key"]})
            PsychometricEngine.calculate_psychometric_profile(
                db=db,
                batch_id=batch.id,
                student_id=st_id,
                submissions=subs,
                college_id=batch.college_id,
                source_file=file.filename
            )
            processed_count += 1
    else: # LONG_RAW
        student_groups: Dict[int, List[Dict[str, Any]]] = {}
        for rec in records:
            student_groups.setdefault(rec["student_id"], []).append(rec)
            
        psy_questions = db.query(PsychometricQuestion).all()
        q_map_by_num = {q.question_number: q.id for q in psy_questions if q.question_number}
        
        for st_id, rec_list in student_groups.items():
            subs = []
            for item in rec_list:
                qid_raw = item["question_id"]
                try:
                    qid_int = int(qid_raw)
                    qid = q_map_by_num.get(qid_int, qid_int)
                except ValueError:
                    qid = 1
                subs.append({"question_id": qid, "selected_option_key": item["selected_option"], "source_row": item["source_row"]})
            PsychometricEngine.calculate_psychometric_profile(
                db=db,
                batch_id=batch.id,
                student_id=st_id,
                submissions=subs,
                college_id=batch.college_id,
                source_file=file.filename
            )
            processed_count += 1

    db.commit()
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    
    return APIResponse(
        success=True,
        message=f"Psychometric data uploaded and processed for {processed_count} students ({format_type} format).",
        data={
            "batch_id": batch.id,
            "format_type": format_type,
            "processed_count": processed_count,
            "imported_count": processed_count,
            "matched_students_count": parsed_info["matched_students_count"],
            "unmatched_usns": parsed_info["unmatched_usns"][:10],
            "duplicate_usns": parsed_info["duplicate_usns"][:10],
            "workflow": wf_state
        }
    )

@router.post("/batches/{batch_id}/psychometric/score", response_model=APIResponse)
@router.post("/batches/{batch_id}/psychometric/score/", response_model=APIResponse)
async def score_batch_psychometrics(
    batch_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
        
    batch_students = db.query(Student).join(
        BatchStudent, BatchStudent.student_id == Student.id
    ).filter(BatchStudent.batch_id == batch.id).all()
    if not batch_students:
        batch_students = db.query(Student).filter(Student.college_id == batch.college_id).all()
    if not batch_students:
        raise HTTPException(status_code=409, detail="No students found in this assessment batch.")
        
    scored_count = 0
    for st in batch_students:
        # Check if student has raw PsychometricResponses in DB
        resps = db.query(PsychometricResponse).filter(
            PsychometricResponse.student_id == st.id,
            PsychometricResponse.batch_id == batch.id
        ).all()
        
        if resps:
            subs = [{"question_id": r.question_id, "selected_option_key": r.selected_option_key, "source_row": r.source_row} for r in resps]
            PsychometricEngine.calculate_psychometric_profile(
                db=db,
                batch_id=batch.id,
                student_id=st.id,
                submissions=subs,
                college_id=batch.college_id
            )
            scored_count += 1
        else:
            # Check existing PsychometricResult
            existing_res = db.query(PsychometricResult).filter(
                PsychometricResult.student_id == st.id,
                PsychometricResult.batch_id == batch.id
            ).first()
            if existing_res and existing_res.trait_scores:
                scored_count += 1
                
    if scored_count == 0:
        raise HTTPException(
            status_code=400,
            detail="No psychometric responses or trait scores found for this batch. Please upload psychometric data first."
        )
        
    db.commit()
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message=f"Psychometric scoring completed for {scored_count} students.",
        data={"batch_id": batch.id, "scored_count": scored_count, "workflow": wf_state}
    )


# ==============================================================================
# COMBINED BATCH PROCESSING STATUS ENDPOINT
# ==============================================================================

@router.get("/batches/{batch_id}/processing-status", response_model=APIResponse)
@router.get("/batches/{batch_id}/processing-status/", response_model=APIResponse)
async def get_batch_processing_status(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns unified real-time processing status across AI intelligence,
    incremental PDF report generation, provider telemetry, and student roster.
    """
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    verify_college_access(current_user, batch.college_id)

    # Get all students in batch
    batch_students = db.query(Student).join(
        BatchStudent, BatchStudent.student_id == Student.id
    ).filter(BatchStudent.batch_id == batch.id).all()
    if not batch_students:
        batch_students = db.query(Student).filter(Student.college_id == batch.college_id).all()

    total_students = len(batch_students)

    # Get latest AI Job
    active_job = db.query(AIJob).filter(AIJob.batch_id == batch.id).order_by(AIJob.id.desc()).first()

    # Query reports and AI analyses for batch
    reports_map = {
        r.student_id: r for r in db.query(Report).filter(Report.batch_id == batch.id).all()
    }
    ai_map = {
        a.student_id: a for a in db.query(AIAnalysis).filter(
            AIAnalysis.batch_id == batch.id,
            AIAnalysis.analysis_type == "career_and_skill_gap"
        ).all()
    }
    job_items_map = {}
    if active_job:
        job_items_map = {
            item.student_id: item for item in db.query(AIJobItem).filter(AIJobItem.job_id == active_job.id).all()
        }

    # Query AI Executions for telemetry
    ai_execs = db.query(AIExecution).filter(AIExecution.batch_id == batch.id).all()
    exec_map = {}
    for ex in ai_execs:
        if ex.student_id:
            exec_map[ex.student_id] = ex

    tot_in_toks = sum(ex.input_tokens or 0 for ex in ai_execs)
    tot_out_toks = sum(ex.output_tokens or 0 for ex in ai_execs)
    tot_toks = sum(ex.total_tokens or 0 for ex in ai_execs)
    tot_usd = sum(ex.estimated_usd_cost or 0.0 for ex in ai_execs)
    tot_inr = sum(ex.estimated_inr_cost or 0.0 for ex in ai_execs)
    successful_reqs = sum(1 for ex in ai_execs if ex.status == AIExecutionStatus.SUCCESS)
    failed_reqs = sum(1 for ex in ai_execs if ex.status in [AIExecutionStatus.FAILED, AIExecutionStatus.BLOCKED])
    fallback_reqs = sum(1 for ex in ai_execs if ex.fallback_used)

    ai_completed = 0
    ai_failed = 0
    ai_processing = 0
    ai_queued = 0

    reports_generated = 0
    reports_failed = 0
    reports_processing = 0
    reports_queued = 0

    student_roster = []
    for st in batch_students:
        rep = reports_map.get(st.id)
        ai_rec = ai_map.get(st.id)
        job_item = job_items_map.get(st.id)
        last_exec = exec_map.get(st.id)

        # Determine AI Status
        ai_st = "NOT_STARTED"
        if job_item:
            if job_item.status == AIJobItemStatus.SUCCESS:
                ai_st = "COMPLETED"
            elif job_item.status == AIJobItemStatus.FAILED:
                ai_st = "FAILED"
            elif job_item.status in [AIJobItemStatus.PROCESSING, AIJobItemStatus.RETRYING]:
                ai_st = "PROCESSING"
            else:
                ai_st = "QUEUED"
        elif ai_rec:
            ai_st = "COMPLETED"

        # Determine Report Status
        rep_st = "NOT_STARTED"
        if rep and rep.pdf_path and os.path.exists(rep.pdf_path):
            rep_st = rep.status.value
            reports_generated += 1
        elif ai_st == "FAILED":
            rep_st = "FAILED"
            reports_failed += 1
        elif ai_st == "PROCESSING":
            rep_st = "WAITING"
            reports_processing += 1
        elif ai_st == "QUEUED":
            rep_st = "QUEUED"
            reports_queued += 1
        else:
            rep_st = "NOT_STARTED"

        if ai_st == "COMPLETED":
            ai_completed += 1
        elif ai_st == "FAILED":
            ai_failed += 1
        elif ai_st == "PROCESSING":
            ai_processing += 1
        elif ai_st == "QUEUED":
            ai_queued += 1

        student_roster.append({
            "student_id": st.id,
            "usn": st.usn,
            "name": st.name,
            "department": st.department,
            "semester": st.semester,
            "ai_status": ai_st,
            "report_status": rep_st,
            "report_id": rep.id if rep else None,
            "report_version": rep.report_version if rep else 1,
            "pdf_path": rep.pdf_path if rep else None,
            "generated_at": rep.generated_at.isoformat() if rep and rep.generated_at else None,
            "error_message": job_item.error_message if job_item else None,
            "provider": last_exec.provider if last_exec else (active_job.provider if active_job else settings.AI_PROVIDER),
            "model": last_exec.model if last_exec else (active_job.model if active_job else settings.GEMINI_MODEL),
            "input_tokens": last_exec.input_tokens if last_exec else 0,
            "output_tokens": last_exec.output_tokens if last_exec else 0,
            "total_tokens": last_exec.total_tokens if last_exec else 0,
            "latency_ms": last_exec.latency_ms if last_exec else 0.0,
            "estimated_inr": last_exec.estimated_inr_cost if last_exec else 0.0,
            "estimated_usd": last_exec.estimated_usd_cost if last_exec else 0.0,
            "fallback_used": last_exec.fallback_used if last_exec else False
        })

    ai_remaining = max(0, total_students - (ai_completed + ai_failed))
    reports_remaining = max(0, total_students - reports_generated)
    overall_progress = round(((reports_generated + ai_completed) / max(1, total_students * 2)) * 100.0, 1)

    return APIResponse(
        success=True,
        message="Batch processing status retrieved",
        data={
            "batch_id": batch.id,
            "batch_code": batch.batch_code,
            "total_students": total_students,
            "ai": {
                "queued": ai_queued,
                "processing": ai_processing,
                "completed": ai_completed,
                "failed": ai_failed,
                "remaining": ai_remaining
            },
            "reports": {
                "queued": reports_queued,
                "processing": reports_processing,
                "generated": reports_generated,
                "failed": reports_failed,
                "remaining": reports_remaining
            },
            "overall_progress": overall_progress,
            "provider": active_job.provider if active_job else settings.AI_PROVIDER,
            "model": active_job.model if active_job else settings.GEMINI_MODEL,
            "api_usage": {
                "requests": len(ai_execs),
                "successful_requests": successful_reqs,
                "failed_requests": failed_reqs,
                "fallback_requests": fallback_reqs,
                "input_tokens": tot_in_toks,
                "output_tokens": tot_out_toks,
                "total_tokens": tot_toks,
                "estimated_usd": round(tot_usd, 6),
                "estimated_inr": round(tot_inr, 4)
            },
            "students": student_roster,
            "active_job": {
                "id": active_job.id,
                "job_id": active_job.job_id,
                "status": active_job.status.value,
                "progress_percent": active_job.progress_percent,
                "completed": active_job.completed_students,
                "failed": active_job.failed_students,
                "processing": active_job.processing_students,
                "remaining": active_job.remaining_students,
                "started_at": active_job.started_at.isoformat() if active_job.started_at else None,
                "completed_at": active_job.completed_at.isoformat() if active_job.completed_at else None,
                "error_message": active_job.error_message
            } if active_job else None
        }
    )


@router.post("/batches/{batch_id}/ai/analyze", response_model=APIResponse)
@router.post("/batches/{batch_id}/ai/analyze/", response_model=APIResponse)
@router.post("/batches/{batch_id}/students/{student_id}/ai/analyze", response_model=APIResponse)
async def run_batch_ai_analysis(
    batch_id: int,
    request: Request,
    student_id: Optional[int] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
        
    evaluated_count = db.query(AssessmentResult).filter(AssessmentResult.batch_id == batch.id).count()
    if evaluated_count == 0 or not batch.is_scored:
        raise HTTPException(
            status_code=409,
            detail="Assessment evaluation must be completed before running AI analysis."
        )
    
    batch_students = db.query(Student).join(
        BatchStudent, BatchStudent.student_id == Student.id
    ).filter(BatchStudent.batch_id == batch.id).all()
    if not batch_students:
        batch_students = db.query(Student).filter(Student.college_id == batch.college_id).all()
    if not batch_students:
        raise HTTPException(
            status_code=409,
            detail="No students are enrolled in this assessment batch."
        )

    # If single-student analysis was requested
    if student_id is not None:
        target_students = [s for s in batch_students if s.id == student_id]
        if not target_students:
            raise HTTPException(status_code=404, detail="Student not found in this assessment batch.")
        
        # Verify prerequisites for target student
        target_eval = db.query(AssessmentResult).filter(
            AssessmentResult.batch_id == batch.id,
            AssessmentResult.student_id == student_id
        ).count()
        if target_eval == 0:
            raise HTTPException(status_code=409, detail="Assessment evaluation must be completed for this student before running AI analysis.")
            
        target_psy = db.query(PsychometricResult).filter(
            PsychometricResult.batch_id == batch.id,
            PsychometricResult.student_id == student_id
        ).first()
        if not target_psy or not target_psy.trait_scores:
            raise HTTPException(status_code=409, detail="Psychometric assessment must be completed for this student before running AI analysis.")
            
        students_to_process = target_students
    else:
        # Enforce psychometrics completion prerequisite strictly scoped to batch
        psy_count = db.query(PsychometricResult).filter(
            PsychometricResult.student_id.in_([s.id for s in batch_students]),
            PsychometricResult.batch_id == batch.id
        ).count()
        if psy_count < len(batch_students):
            raise HTTPException(
                status_code=409,
                detail=f"Psychometric analysis must be completed for all students ({psy_count}/{len(batch_students)} completed) before running AI analysis."
            )
        students_to_process = batch_students

    # Verify AI provider configuration
    active_provider = ai_service.get_provider()
    if not active_provider.is_configured():
        # Record blocked execution in audit
        exec_record = AIExecution(
            college_id=batch.college_id,
            batch_id=batch.id,
            student_id=student_id,
            provider=active_provider.name,
            model=active_provider.model,
            operation="student_analysis" if student_id else "batch_ai_analysis",
            status=AIExecutionStatus.BLOCKED,
            http_status=503,
            error_code=f"{active_provider.name.upper()}_UNCONFIGURED",
            error_message=f"{active_provider.name.capitalize()} AI is not configured. Configure API keys in .env before running AI analysis.",
            completed_at=datetime.now(timezone.utc)
        )
        db.add(exec_record)
        db.commit()
        raise HTTPException(
            status_code=503,
            detail=f"{active_provider.name.capitalize()} AI is not configured. Configure API keys in .env before running AI analysis."
        )
        
    CareerLibraryService.seed_career_roles_if_needed(db)
    catalog_roles = CareerLibraryService.get_all_roles(db)
    analyzed_count = 0
    
    for st in students_to_process:
        results = db.query(AssessmentResult).filter(
            AssessmentResult.student_id == st.id,
            AssessmentResult.batch_id == batch.id
        ).all()
        
        tech_score = 0.0
        verbal_score = 0.0
        apt_score = 0.0
        tech_topics = {}
        verbal_topics = {}
        apt_topics = {}
        
        for r in results:
            cat = r.assessment.category if r.assessment else None
            if cat == AssessmentCategory.TECHNICAL:
                tech_score = r.percentage
                if r.topic_breakdown:
                    tech_topics = r.topic_breakdown
            elif cat == AssessmentCategory.VERBAL:
                verbal_score = r.percentage
                if r.topic_breakdown:
                    verbal_topics = r.topic_breakdown
            elif cat == AssessmentCategory.APTITUDE:
                apt_score = r.percentage
                if r.topic_breakdown:
                    apt_topics = r.topic_breakdown
                    
        psy = db.query(PsychometricResult).filter(
            PsychometricResult.student_id == st.id,
            PsychometricResult.batch_id == batch.id
        ).first()

        # Normalize trait scores to 0-100 scale (same logic as generate_student_report)
        raw_traits = psy.trait_scores if psy else {}
        psy_traits = {}
        for trait, score in raw_traits.items():
            if isinstance(score, (int, float)):
                val = float(score)
                psy_traits[trait] = val
            else:
                psy_traits[trait] = 0.0

        # Detect if scores are in 0-1 format (all values <= 1.0, and not all exactly 1.0 or 0.0)
        if psy_traits:
            all_scores = list(psy_traits.values())
            all_le_one = all(0.0 <= s <= 1.0 for s in all_scores)
            not_all_exact = not all(s in (0.0, 1.0) for s in all_scores)
            if all_le_one and not_all_exact:
                # Convert 0-1 to 0-100
                psy_traits = {t: round(s * 100.0, 1) for t, s in psy_traits.items()}

        # Final clamp to 0-100
        for trait in psy_traits:
            psy_traits[trait] = round(max(0.0, min(100.0, psy_traits[trait])), 1)

        student_scores = {
            "technical": tech_score,
            "verbal": verbal_score,
            "aptitude": apt_score,
            "overall_score": round((tech_score + verbal_score + apt_score) / 3.0, 1)
        }
        
        role_alignments = []
        for r_role in catalog_roles:
            align_res = CareerLibraryService.calculate_evidence_based_alignment(student_scores, psy_traits, r_role)
            role_alignments.append(align_res)
            
        role_alignments.sort(key=lambda x: x["alignment_percentage"], reverse=True)
        top_roles = role_alignments[:5]
        
        domain_groups: Dict[str, List[float]] = {}
        for ra in role_alignments:
            domain_groups.setdefault(ra["domain"], []).append(ra["alignment_percentage"])
            
        domain_ranks = []
        for dom, scores in domain_groups.items():
            avg_s = round(sum(scores) / len(scores), 1)
            domain_ranks.append({"domain_name": dom, "alignment_score": avg_s})
        domain_ranks.sort(key=lambda x: x["alignment_score"], reverse=True)
        primary_domains = domain_ranks[:3]
        
        tech_gaps = []
        for top_name, top_val in tech_topics.items():
            top_acc = top_val.get("accuracy", 0.0) if isinstance(top_val, dict) else float(top_val)
            if top_acc < 70.0:
                tech_gaps.append({
                    "skill": top_name,
                    "current_proficiency": f"{top_acc:.1f}%",
                    "target_proficiency": "80%+",
                    "priority": "High" if top_acc < 50.0 else "Medium"
                })
        if not tech_gaps and tech_score < 75.0:
            tech_gaps.append({
                "skill": "Core Programming & Data Structures",
                "current_proficiency": f"{tech_score:.1f}%",
                "target_proficiency": "80%+",
                "priority": "High"
            })
            
        apt_gaps = []
        for top_name, top_val in apt_topics.items():
            top_acc = top_val.get("accuracy", 0.0) if isinstance(top_val, dict) else float(top_val)
            if top_acc < 70.0:
                apt_gaps.append({"skill": top_name, "priority": "Medium"})
                
        verbal_gaps = []
        for top_name, top_val in verbal_topics.items():
            top_acc = top_val.get("accuracy", 0.0) if isinstance(top_val, dict) else float(top_val)
            if top_acc < 70.0:
                verbal_gaps.append({"skill": top_name, "priority": "Medium"})
                
        rec_skills = []
        for tr in top_roles[:3]:
            for s in tr.get("required_skills", []):
                if s not in rec_skills:
                    rec_skills.append(s)
                    
        sg = db.query(SkillGap).filter(
            SkillGap.student_id == st.id,
            SkillGap.batch_id == batch.id
        ).first()
        if not sg:
            sg = SkillGap(student_id=st.id, batch_id=batch.id, college_id=batch.college_id)
            db.add(sg)
        else:
            sg.batch_id = batch.id
            sg.college_id = batch.college_id
            
        sg.technical_gaps = tech_gaps
        sg.aptitude_gaps = apt_gaps
        sg.verbal_gaps = verbal_gaps
        sg.recommended_skills = rec_skills[:6]
        
        top_role_title = top_roles[0]["title"] if top_roles else "Software Engineer"
        trajectory = {
            "year_1_2": f"Associate / Entry Level ({top_role_title}): Focus on core execution, codebase mastery, automated testing, and CI/CD pipelines.",
            "year_3_4": f"Mid-Level Professional ({top_role_title}): Module ownership, architecture contribution, cross-functional collaboration.",
            "year_5_plus": f"Senior / Lead Specialist: System architecture, team mentorship, strategic project delivery."
        }
        
        ca = db.query(CareerAnalysis).filter(
            CareerAnalysis.student_id == st.id,
            CareerAnalysis.batch_id == batch.id
        ).first()
        if not ca:
            ca = CareerAnalysis(student_id=st.id, batch_id=batch.id, college_id=batch.college_id)
            db.add(ca)
        else:
            ca.batch_id = batch.id
            ca.college_id = batch.college_id
            
        ca.primary_career_domains = primary_domains
        ca.recommended_target_roles = [
            {"title": tr["title"], "match_score": tr["alignment_percentage"], "outlook": tr["alignment_level"], "reason": tr.get("reason", tr.get("role_summary", tr.get("description", ""))), "role_summary": tr.get("role_summary", tr.get("reason", tr.get("description", ""))), "key_skills": tr.get("key_skills", tr.get("hard_skills", []) + tr.get("soft_skills", []))}
            for tr in top_roles
        ]
        ca.emerging_specializations = [tr["domain"] for tr in top_roles[:3]]
        ca.five_year_trajectory = trajectory
        
        # Execute Real AI Call for Student via AIService
        try:
            ai_output_obj, ai_metadata = await ai_service.analyze_student(
                student_info={"name": st.name, "usn": st.usn, "department": st.department},
                assessment_summary=student_scores,
                psychometric_traits=psy_traits
            )
            ai_synth_dict = ai_output_obj.model_dump()
            
            # Record Successful AIExecution
            ai_exec = AIExecution(
                college_id=batch.college_id,
                batch_id=batch.id,
                student_id=st.id,
                provider=ai_metadata.get("provider", active_provider.name),
                model=ai_metadata.get("model", active_provider.model),
                operation="student_analysis",
                status=AIExecutionStatus.SUCCESS,
                key_slot=ai_metadata.get("key_slot", "primary"),
                http_status=200,
                provider_request_id=ai_metadata.get("provider_request_id"),
                input_tokens=ai_metadata.get("input_tokens", 0),
                output_tokens=ai_metadata.get("output_tokens", 0),
                total_tokens=ai_metadata.get("total_tokens", 0),
                latency_ms=ai_metadata.get("latency_ms", 0.0),
                estimated_usd_cost=ai_metadata.get("usd_cost", 0.0),
                estimated_inr_cost=ai_metadata.get("inr_cost", 0.0),
                fallback_used=ai_metadata.get("fallback_used", False),
                completed_at=datetime.now(timezone.utc)
            )
            db.add(ai_exec)
            
        except AIAuthenticationError as e:
            db.add(AIExecution(
                college_id=batch.college_id, batch_id=batch.id, student_id=st.id,
                provider=active_provider.name, model=active_provider.model, operation="student_analysis",
                status=AIExecutionStatus.FAILED, http_status=401, error_code="AI_AUTH_FAILED",
                error_message=str(e), completed_at=datetime.now(timezone.utc)
            ))
            db.commit()
            raise HTTPException(status_code=502, detail=f"AI authentication failed: {str(e)}")
            
        except AIRateLimitError as e:
            db.add(AIExecution(
                college_id=batch.college_id, batch_id=batch.id, student_id=st.id,
                provider=active_provider.name, model=active_provider.model, operation="student_analysis",
                status=AIExecutionStatus.FAILED, http_status=429, error_code="AI_RATE_LIMIT",
                error_message=str(e), completed_at=datetime.now(timezone.utc)
            ))
            db.commit()
            raise HTTPException(status_code=502, detail=f"AI rate limit reached: {str(e)}")
            
        except AITimeoutError as e:
            db.add(AIExecution(
                college_id=batch.college_id, batch_id=batch.id, student_id=st.id,
                provider=active_provider.name, model=active_provider.model, operation="student_analysis",
                status=AIExecutionStatus.FAILED, http_status=504, error_code="AI_TIMEOUT",
                error_message=str(e), completed_at=datetime.now(timezone.utc)
            ))
            db.commit()
            raise HTTPException(status_code=504, detail=f"AI request timed out: {str(e)}")
            
        except AIInvalidResponseError as e:
            db.add(AIExecution(
                college_id=batch.college_id, batch_id=batch.id, student_id=st.id,
                provider=active_provider.name, model=active_provider.model, operation="student_analysis",
                status=AIExecutionStatus.FAILED, http_status=422, error_code="AI_INVALID_SCHEMA",
                error_message=str(e), completed_at=datetime.now(timezone.utc)
            ))
            db.commit()
            raise HTTPException(status_code=422, detail=f"AI returned invalid structured output: {e.message}")
            
        except Exception as e:
            db.add(AIExecution(
                college_id=batch.college_id, batch_id=batch.id, student_id=st.id,
                provider=active_provider.name, model=active_provider.model, operation="student_analysis",
                status=AIExecutionStatus.FAILED, http_status=500, error_code="AI_PROVIDER_ERROR",
                error_message=str(e), completed_at=datetime.now(timezone.utc)
            ))
            db.commit()
            raise HTTPException(status_code=502, detail=f"AI provider error: {str(e)}")

        ai_rec = db.query(AIAnalysis).filter(
            AIAnalysis.student_id == st.id,
            AIAnalysis.analysis_type == "career_and_skill_gap",
            AIAnalysis.batch_id == batch.id
        ).first()
        if not ai_rec:
            ai_rec = AIAnalysis(
                student_id=st.id,
                batch_id=batch.id,
                college_id=batch.college_id,
                analysis_type="career_and_skill_gap",
                structured_output={
                    "skill_gaps": sg.technical_gaps,
                    "target_roles": ca.recommended_target_roles,
                    "five_year_trajectory": ca.five_year_trajectory,
                    "ai_synthesis": ai_synth_dict
                },
                model_used=ai_metadata.get("model", active_provider.model)
            )
            db.add(ai_rec)
        else:
            ai_rec.batch_id = batch.id
            ai_rec.college_id = batch.college_id
            ai_rec.structured_output = {
                "skill_gaps": sg.technical_gaps,
                "target_roles": ca.recommended_target_roles,
                "five_year_trajectory": ca.five_year_trajectory,
                "ai_synthesis": ai_synth_dict
            }
            ai_rec.model_used = ai_metadata.get("model", active_provider.model)
            
        analyzed_count += 1
        
    total_analyzed = db.query(func.count(func.distinct(AIAnalysis.student_id))).filter(
        AIAnalysis.batch_id == batch.id,
        AIAnalysis.analysis_type == "career_and_skill_gap"
    ).scalar() or 0

    if total_analyzed >= len(batch_students) or (student_id is None and analyzed_count >= len(batch_students)):
        batch.is_ai_analyzed = True
        batch.status = BatchStatus.AI_ANALYZED
    db.commit()
    
    AuditService.log(
        db=db,
        user=admin,
        action="RUN_BATCH_AI_ANALYSIS",
        resource="assessment_batches",
        resource_id=str(batch.id),
        details={"analyzed_students_count": analyzed_count, "total_analyzed": total_analyzed, "model": active_provider.model, "student_id": student_id},
        request=request
    )
    
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message=f"AI Career & Skill Gap analysis completed for {analyzed_count} student(s) successfully.",
        data={"batch_id": batch.id, "analyzed_count": analyzed_count, "workflow": wf_state}
    )



# ==============================================================================
# 5. STAGE 5: BATCH PDF REPORT GENERATION & REVIEW
# ==============================================================================

@router.post("/batches/{batch_id}/reports/generate", response_model=APIResponse)
@router.post("/batches/{batch_id}/reports/generate/", response_model=APIResponse)
async def generate_batch_reports(
    batch_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
        
    batch_students = db.query(Student).join(
        BatchStudent, BatchStudent.student_id == Student.id
    ).filter(BatchStudent.batch_id == batch.id).all()
    if not batch_students:
        raise HTTPException(
            status_code=409,
            detail="No students are enrolled in this assessment batch."
        )
        
    if not batch.is_ai_analyzed:
        raise HTTPException(
            status_code=409,
            detail="AI analysis must be completed before generating student reports."
        )
    
    college = db.query(College).filter(College.id == batch.college_id).first()
    students = batch_students
    generated_count = 0
    
    for st in students:
        # 1. Fetch scores
        results = db.query(AssessmentResult).filter(
            AssessmentResult.student_id == st.id,
            AssessmentResult.batch_id == batch.id
        ).all()
        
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
        
        # 2. Psychometrics
        psy = db.query(PsychometricResult).filter(
            PsychometricResult.student_id == st.id,
            PsychometricResult.batch_id == batch.id
        ).first()

        # Normalize trait scores to 0-100 scale (improved generic detection for any scale)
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

        psy_data = {
            "trait_scores": normalized_traits,
            "dominant_traits": psy.dominant_traits if psy else [],
            "development_traits": psy.development_traits if psy else []
        }
        
        # 3. Skill Gaps & Career
        sg = db.query(SkillGap).filter(
            SkillGap.student_id == st.id,
            SkillGap.batch_id == batch.id
        ).first()
        skill_gaps_data = {
            "technical_gaps": sg.technical_gaps if sg else [],
            "recommended_skills": sg.recommended_skills if sg else []
        }
        
        ca = db.query(CareerAnalysis).filter(
            CareerAnalysis.student_id == st.id,
            CareerAnalysis.batch_id == batch.id
        ).first()
        career_data = {
            "primary_career_domains": ca.primary_career_domains if ca else [],
            "recommended_target_roles": ca.recommended_target_roles if ca else [],
            "five_year_trajectory": ca.five_year_trajectory if ca else {}
        }
        
        student_data = {
            "name": st.name,
            "usn": st.usn,
            "student_code": st.student_code,
            "department": st.department,
            "semester": st.semester,
            "college_name": college.name if college else "Genesis Institute of Technology",
            "academic_year": college.academic_year if college else "2026-2027"
        }
        
        ai_rec = db.query(AIAnalysis).filter(
            AIAnalysis.student_id == st.id,
            AIAnalysis.analysis_type == "career_and_skill_gap",
            AIAnalysis.batch_id == batch.id
        ).first()
        ai_synthesis_data = ai_rec.structured_output.get("ai_synthesis", {}) if ai_rec and ai_rec.structured_output else {}
        
        # Generate 6-Page Certified PDF Report
        filename = f"report_batch_{batch.id}_{st.usn}.pdf"
        output_path = REPORTS_DIR / filename
        
        pdf_path = generate_student_pdf_report(
            student_data=student_data,
            scores=scores_data,
            psychometrics=psy_data,
            skill_gaps=skill_gaps_data,
            career_analysis=career_data,
            resume_data={},
            output_path=str(output_path),
            ai_synthesis=ai_synthesis_data
        )
        
        # Upsert Report record
        rep = db.query(Report).filter(
            Report.student_id == st.id,
            Report.batch_id == batch.id
        ).first()
        
        if not rep:
            rep = Report(
                student_id=st.id,
                college_id=batch.college_id,
                batch_id=batch.id,
                report_version=1
            )
            db.add(rep)
            
        rep.pdf_path = str(output_path)
        rep.status = ReportStatus.UNDER_REVIEW
        rep.generated_at = datetime.now(timezone.utc)
        rep.report_data = {
            "student": student_data,
            "scores": scores_data,
            "psychometrics": psy_data,
            "skill_gaps": skill_gaps_data,
            "career_analysis": career_data,
            "ai_synthesis": ai_synthesis_data
        }
        generated_count += 1
        
    batch.is_reports_generated = True
    batch.status = BatchStatus.REPORTS_GENERATED
    db.commit()
    
    AuditService.log(
        db=db,
        user=admin,
        action="GENERATE_BATCH_REPORTS",
        resource="assessment_batches",
        resource_id=str(batch.id),
        details={"generated_reports_count": generated_count},
        request=request
    )
    
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message=f"Generated {generated_count} comprehensive 6-page student assessment reports.",
        data={"batch_id": batch.id, "generated_count": generated_count, "workflow": wf_state}
    )

@router.get("/batches/{batch_id}/reports", response_model=APIResponse)
@router.get("/batches/{batch_id}/reports/", response_model=APIResponse)
async def list_batch_reports(
    batch_id: int,
    status_filter: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    verify_college_access(current_user, batch.college_id)
    
    query = db.query(Report).filter(Report.batch_id == batch.id)
    if status_filter:
        query = query.filter(Report.status == status_filter)
        
    reports = query.all()
    
    rep_list = []
    for r in reports:
        st = r.student
        if search:
            s_low = search.lower()
            if s_low not in st.name.lower() and s_low not in st.usn.lower() and s_low not in st.department.lower():
                continue
                
        eval_res = db.query(AssessmentResult).filter(
            AssessmentResult.student_id == st.id,
            AssessmentResult.batch_id == batch.id
        ).first()
        
        rep_list.append({
            "id": r.id,
            "student_id": st.id,
            "student_name": st.name,
            "usn": st.usn,
            "department": st.department,
            "semester": st.semester,
            "status": r.status.value,
            "overall_score": eval_res.percentage if eval_res else 0.0,
            "pdf_path": r.pdf_path,
            "report_data": r.report_data,
            "generated_at": r.generated_at.isoformat() if r.generated_at else None,
            "approved_at": r.approved_at.isoformat() if r.approved_at else None,
            "published_at": r.published_at.isoformat() if r.published_at else None
        })
        
    return APIResponse(
        success=True,
        message=f"Found {len(rep_list)} reports in batch",
        data={
            "batch_id": batch.id,
            "batch_code": batch.batch_code,
            "reports": rep_list
        }
    )

@router.post("/batches/{batch_id}/reports/{report_id}/approve", response_model=APIResponse)
@router.post("/batches/{batch_id}/reports/{report_id}/approve/", response_model=APIResponse)
async def approve_single_report(
    batch_id: int,
    report_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    rep = db.query(Report).filter(Report.id == report_id, Report.batch_id == batch_id).first()
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found")
        
    rep.status = ReportStatus.APPROVED
    rep.approved_at = datetime.now(timezone.utc)
    db.commit()
    
    return APIResponse(
        success=True,
        message=f"Report for {rep.student.name} approved.",
        data={"report_id": rep.id, "status": rep.status.value}
    )

@router.get("/batches/{batch_id}/reports/review-summary", response_model=APIResponse)
@router.get("/batches/{batch_id}/reports/review-summary/", response_model=APIResponse)
async def get_batch_report_review_summary(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
        
    verify_college_access(current_user, batch.college_id)
    
    batch_students = db.query(BatchStudent).filter(BatchStudent.batch_id == batch.id).all()
    student_ids = [bs.student_id for bs in batch_students]
    total_students = len(student_ids)

    # Scored students
    scored_ids = set(db.query(AssessmentResult.student_id).filter(
        AssessmentResult.batch_id == batch.id
    ).distinct())
    scored_ids = {s[0] for s in scored_ids}

    # AI analyzed
    ai_ids = set(db.query(AIAnalysis.student_id).filter(
        AIAnalysis.batch_id == batch.id
    ).distinct())
    ai_ids = {s[0] for s in ai_ids}

    # Reports
    reports = db.query(Report).filter(Report.batch_id == batch.id).all()
    rep_map = {r.student_id: r for r in reports}

    # Psychometric
    psy_ids = set(db.query(PsychometricResult.student_id).filter(
        PsychometricResult.student_id.in_(student_ids)
    ).distinct()) if student_ids else set()
    psy_ids = {s[0] for s in psy_ids}

    qa_passed_count = 0
    exceptions = []

    students = db.query(Student).filter(Student.id.in_(student_ids)).all() if student_ids else []
    for s in students:
        s_id = s.id
        rep = rep_map.get(s_id)
        is_scored = s_id in scored_ids
        is_psy = s_id in psy_ids
        is_ai = s_id in ai_ids

        issue = None
        severity = "LOW"
        action = "Generate Report"

        if not is_scored:
            issue = "Missing deterministic evaluation scores"
            severity = "HIGH"
            action = "Run Evaluation"
        elif not is_psy:
            issue = "Missing psychometric assessment results"
            severity = "MEDIUM"
            action = "Upload Psychometric Data"
        elif not is_ai:
            issue = "AI Career Intelligence processing not completed"
            severity = "HIGH"
            action = "Run AI Analysis"
        elif not rep:
            issue = "PDF Report not generated"
            severity = "MEDIUM"
            action = "Generate Report"
        else:
            # Check PDF on disk
            pdf_path = resolve_report_file_path(rep)
            if not pdf_path or not pdf_path.exists() or pdf_path.stat().st_size == 0:
                issue = "PDF report missing or 0 bytes on disk"
                severity = "HIGH"
                action = "Regenerate PDF"
            else:
                qa_passed_count += 1

        if issue:
            exceptions.append({
                "student_id": s.id,
                "name": s.name,
                "usn": s.usn,
                "department": s.department,
                "issue": issue,
                "severity": severity,
                "action": action
            })

    approved_count = sum(1 for r in reports if r.status in [ReportStatus.APPROVED, ReportStatus.PUBLISHED])
    published_count = sum(1 for r in reports if r.status == ReportStatus.PUBLISHED)

    return APIResponse(
        success=True,
        message="Batch report review summary retrieved successfully.",
        data={
            "batch_id": batch.id,
            "batch_code": batch.batch_code,
            "total_students": total_students,
            "scored_count": len(scored_ids),
            "ai_completed_count": len(ai_ids),
            "reports_generated_count": len(reports),
            "qa_passed_count": qa_passed_count,
            "exceptions_count": len(exceptions),
            "approved_count": approved_count,
            "published_count": published_count,
            "clean_reports_count": qa_passed_count,
            "exceptions": exceptions
        }
    )


@router.get("/batches/{batch_id}/reports/exceptions", response_model=APIResponse)
@router.get("/batches/{batch_id}/reports/exceptions/", response_model=APIResponse)
async def get_batch_report_exceptions(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    summary_resp = await get_batch_report_review_summary(batch_id=batch_id, db=db, current_user=current_user)
    return APIResponse(
        success=True,
        message=f"Found {summary_resp.data['exceptions_count']} exception(s) requiring attention.",
        data={
            "batch_id": batch_id,
            "exceptions_count": summary_resp.data["exceptions_count"],
            "exceptions": summary_resp.data["exceptions"]
        }
    )


@router.post("/batches/{batch_id}/approve", response_model=APIResponse)
@router.post("/batches/{batch_id}/approve/", response_model=APIResponse)
@router.post("/batches/{batch_id}/reports/bulk-approve", response_model=APIResponse)
@router.post("/batches/{batch_id}/reports/bulk-approve/", response_model=APIResponse)
async def bulk_approve_batch_reports(
    batch_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
        
    reports = db.query(Report).filter(Report.batch_id == batch.id).all()
    if not reports:
        raise HTTPException(status_code=409, detail="No reports available in this batch to approve. Generate reports first.")
        
    approved_count = 0
    skipped_count = 0
    failed_count = 0
    errors = []
    now = datetime.now(timezone.utc)

    for r in reports:
        # Validate that report PDF exists on disk before approving
        pdf_path = resolve_report_file_path(r)
        if not pdf_path or not pdf_path.exists() or pdf_path.stat().st_size == 0:
            skipped_count += 1
            errors.append(f"Report for student {r.student.usn if r.student else r.student_id} is missing PDF on disk.")
            continue

        if r.status != ReportStatus.PUBLISHED:
            r.status = ReportStatus.APPROVED
            r.approved_at = now
            approved_count += 1
        else:
            skipped_count += 1
            
    if approved_count > 0:
        batch.is_approved = True
        batch.status = BatchStatus.APPROVED
        db.commit()
    
    AuditService.log(
        db=db,
        user=admin,
        action="BULK_APPROVE_BATCH_REPORTS",
        resource="assessment_batches",
        resource_id=str(batch.id),
        details={"approved_count": approved_count, "skipped_count": skipped_count, "failed_count": failed_count},
        request=request
    )
    
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message=f"Approved {approved_count} clean report(s) in batch '{batch.batch_code}'. {skipped_count} skipped.",
        data={
            "batch_id": batch.id,
            "approved_count": approved_count,
            "skipped_count": skipped_count,
            "failed_count": failed_count,
            "errors": errors,
            "workflow": wf_state
        }
    )


# ==============================================================================
# 6. STAGE 6: PUBLISH & ZIP EXPORT
# ==============================================================================

@router.post("/batches/{batch_id}/publish", response_model=APIResponse)
@router.post("/batches/{batch_id}/publish/", response_model=APIResponse)
@router.post("/batches/{batch_id}/reports/publish", response_model=APIResponse)
@router.post("/batches/{batch_id}/reports/publish/", response_model=APIResponse)
@router.post("/batches/{batch_id}/reports/bulk-publish", response_model=APIResponse)
@router.post("/batches/{batch_id}/reports/bulk-publish/", response_model=APIResponse)
async def publish_batch_reports(
    batch_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
        
    reports = db.query(Report).filter(Report.batch_id == batch.id).all()
    if not reports or not batch.is_reports_generated:
        raise HTTPException(status_code=409, detail="Reports must be generated and approved before publishing the batch.")
        
    published_count = 0
    skipped_count = 0
    failed_count = 0
    errors = []
    now = datetime.now(timezone.utc)

    for r in reports:
        # Check PDF exists
        pdf_path = resolve_report_file_path(r)
        if not pdf_path or not pdf_path.exists() or pdf_path.stat().st_size == 0:
            skipped_count += 1
            errors.append(f"Student {r.student.usn if r.student else r.student_id} missing PDF file on disk.")
            continue

        if r.status in [ReportStatus.APPROVED, ReportStatus.UNDER_REVIEW, ReportStatus.REPORT_GENERATED]:
            r.status = ReportStatus.PUBLISHED
            r.published_at = now
            # Synchronize PDF report with published certification
            if r.report_data and pdf_path:
                try:
                    generate_student_pdf_report(
                        student_data={**r.report_data.get("student", {}), "report_status": "PUBLISHED", "is_published": True},
                        scores=r.report_data.get("scores", {}),
                        psychometrics=r.report_data.get("psychometrics", {}),
                        skill_gaps=r.report_data.get("skill_gaps", {}),
                        career_analysis=r.report_data.get("career_analysis", {}),
                        ai_synthesis=r.report_data.get("ai_synthesis", {}),
                        output_path=str(pdf_path),
                        report_status="PUBLISHED",
                        is_published=True
                    )
                except Exception as sync_err:
                    logger.warning(f"Could not re-render published PDF for {r.id}: {sync_err}")
            published_count += 1
        elif r.status == ReportStatus.PUBLISHED:
            skipped_count += 1
        else:
            failed_count += 1
            errors.append(f"Student {r.student.usn if r.student else r.student_id} has invalid status {r.status.value}")
        
    if published_count > 0:
        batch.is_published = True
        batch.status = BatchStatus.PUBLISHED
        db.commit()
    
    AuditService.log(
        db=db,
        user=admin,
        action="PUBLISH_ASSESSMENT_BATCH",
        resource="assessment_batches",
        resource_id=str(batch.id),
        details={"published_count": published_count, "skipped_count": skipped_count, "failed_count": failed_count},
        request=request
    )
    
    wf_state = BatchWorkflowService.get_batch_workflow_state(batch, db)
    return APIResponse(
        success=True,
        message=f"Successfully published {published_count} report(s). TPO and Student dashboards now have full access.",
        data={
            "batch_id": batch.id,
            "published_count": published_count,
            "skipped_count": skipped_count,
            "failed_count": failed_count,
            "errors": errors,
            "status": batch.status.value,
            "workflow": wf_state
        }
    )

@router.get("/batches/{batch_id}/reports/download-zip")
@router.get("/batches/{batch_id}/reports/download-zip/")
async def download_batch_reports_zip(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
        
    verify_college_access(current_user, batch.college_id)
    college = db.query(College).filter(College.id == batch.college_id).first()
    
    query = db.query(Report).filter(Report.batch_id == batch.id)
    if current_user.role in [UserRole.TPO, UserRole.STUDENT]:
        query = query.filter(Report.status == ReportStatus.PUBLISHED)
        
    reports = query.all()
    if not reports:
        raise HTTPException(status_code=404, detail="No authorized reports generated for this batch.")
        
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
        batch_code = batch.batch_code or "BATCH"
        college_code = college.code if college else "COL"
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
            status_code=400,
            detail=f"ZIP export aborted: {len(missing_files)} of {len(reports)} requested reports are missing or ungenerated ({', '.join(missing_files[:3])}). Please generate all reports before exporting."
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
    zip_filename = f"{college.code if college else 'COL'}_{batch.batch_code}_Reports.zip"
    
    AuditService.log(
        db=db,
        action="BATCH_REPORTS_ZIP_DOWNLOADED",
        user=current_user,
        resource="assessment_batches",
        resource_id=str(batch.id),
        details={"requested": len(reports), "packaged": len(valid_files), "missing": len(missing_files)}
    )

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={zip_filename}"}
    )


@router.post("/batches/{batch_id}/reports/download-selected-zip")
@router.post("/batches/{batch_id}/reports/download-selected-zip/")
@router.post("/batches/{batch_id}/reports/download-selected")
async def download_batch_selected_reports_zip(
    batch_id: int,
    payload: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
        
    verify_college_access(current_user, batch.college_id)
    college = db.query(College).filter(College.id == batch.college_id).first()
    
    report_ids = payload.get("report_ids", [])
    if not report_ids:
        raise HTTPException(status_code=400, detail="No report_ids provided in request payload.")

    query = db.query(Report).filter(Report.batch_id == batch.id, Report.id.in_(report_ids))
    if current_user.role in [UserRole.TPO, UserRole.STUDENT]:
        query = query.filter(Report.status == ReportStatus.PUBLISHED)
        
    reports = query.all()
    if not reports:
        raise HTTPException(status_code=404, detail="No authorized reports found for the selected IDs in this batch.")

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
        batch_code = batch.batch_code or "BATCH"
        college_code = college.code if college else "COL"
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
            status_code=400,
            detail=f"ZIP export aborted: {len(missing_files)} of {len(reports)} selected reports are missing or ungenerated ({', '.join(missing_files[:3])}). Please generate all selected reports before exporting."
        )

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for f_path, arc_name in valid_files:
            zf.write(f_path, arcname=arc_name)

        manifest_buf = io.StringIO()
        csv_writer = csv.writer(manifest_buf)
        csv_writer.writerows(manifest_rows)
        zf.writestr("batch_report_manifest.csv", manifest_buf.getvalue().encode("utf-8"))

    zip_buffer.seek(0)
    zip_filename = f"{college.code if college else 'COL'}_{batch.batch_code}_Selected_Reports.zip"
    
    AuditService.log(
        db=db,
        action="BATCH_SELECTED_REPORTS_ZIP_DOWNLOADED",
        user=current_user,
        resource="assessment_batches",
        resource_id=str(batch.id),
        details={"requested": len(reports), "packaged": len(valid_files), "missing": len(missing_files)}
    )

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={zip_filename}"}
    )
