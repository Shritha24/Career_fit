import os
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.config.database import get_db
from datetime import datetime, timezone
from backend.app.models.models import (
    User, UserRole, College, Student, Assessment, Report, ReportStatus, AuditLog, AIExecution, AIExecutionStatus
)
from backend.app.schemas.schemas import (
    APIResponse, AISettingsOut, AdminCreateRequest, AdminUpdateRequest, AdminProfileResponse
)
from backend.app.auth.security import (
    require_admin, get_current_user, hash_password, generate_temporary_password
)
from backend.app.ai.ai_service import ai_service
from backend.app.services.audit_service import AuditService
from datetime import datetime, timezone

router = APIRouter(prefix="/admin", tags=["Admin Operations"])

@router.get("/stats", response_model=APIResponse)
def get_admin_dashboard_stats(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    total_colleges = db.query(func.count(College.id)).scalar() or 0
    total_students = db.query(func.count(Student.id)).scalar() or 0
    total_assessments = db.query(func.count(Assessment.id)).scalar() or 0
    
    total_reports = db.query(func.count(Report.id)).scalar() or 0
    published_reports = db.query(func.count(Report.id)).filter(Report.status == ReportStatus.PUBLISHED).scalar() or 0
    under_review_reports = db.query(func.count(Report.id)).filter(
        Report.status.in_([ReportStatus.REPORT_GENERATED, ReportStatus.UNDER_REVIEW])
    ).scalar() or 0
    
    ai_status = ai_service.get_provider_status()

    stats = {
        "total_colleges": total_colleges,
        "total_students": total_students,
        "total_assessments": total_assessments,
        "total_reports": total_reports,
        "published_reports": published_reports,
        "under_review_reports": under_review_reports,
        "ai_status": ai_status
    }
    return APIResponse(success=True, data=stats)

@router.get("/ai/status", response_model=APIResponse)
@router.get("/ai-settings", response_model=APIResponse)
def get_ai_settings(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    provider = ai_service.get_provider()
    status_data = provider.get_status()
    all_provider_status = ai_service.get_provider_status()
    
    # Enrich with database-grounded telemetry from AIExecution records
    db_total_calls = db.query(func.count(AIExecution.id)).scalar() or 0
    db_successful_calls = db.query(func.count(AIExecution.id)).filter(AIExecution.status == AIExecutionStatus.SUCCESS).scalar() or 0
    db_failed_calls = db.query(func.count(AIExecution.id)).filter(AIExecution.status.in_([AIExecutionStatus.FAILED, AIExecutionStatus.BLOCKED])).scalar() or 0
    db_total_tokens = db.query(func.sum(AIExecution.total_tokens)).scalar() or 0
    db_input_tokens = db.query(func.sum(AIExecution.input_tokens)).scalar() or 0
    db_output_tokens = db.query(func.sum(AIExecution.output_tokens)).scalar() or 0
    db_avg_latency = db.query(func.avg(AIExecution.latency_ms)).filter(AIExecution.status == AIExecutionStatus.SUCCESS).scalar() or 0.0
    last_exec = db.query(AIExecution).order_by(AIExecution.created_at.desc()).first()

    status_data["telemetry"] = {
        "total_calls": db_total_calls,
        "successful_calls": db_successful_calls,
        "failed_calls": db_failed_calls,
        "total_input_tokens": int(db_input_tokens),
        "total_output_tokens": int(db_output_tokens),
        "total_tokens": int(db_total_tokens),
        "average_latency_ms": round(float(db_avg_latency), 2),
        "last_latency_ms": last_exec.latency_ms if last_exec else status_data.get("telemetry", {}).get("last_latency_ms", 0.0),
        "last_called_at": last_exec.created_at.isoformat() if last_exec and last_exec.created_at else None,
        "last_key_slot": last_exec.key_slot if last_exec else status_data.get("telemetry", {}).get("last_key_slot", "primary"),
        "last_error": last_exec.error_message if last_exec and last_exec.error_message else None,
        "last_provider_request_id": last_exec.provider_request_id if last_exec else None
    }
    status_data["configured"] = status_data.get("is_configured", False)
    status_data["key_configured"] = status_data.get("api_key_configured", False)
    status_data["key_slot"] = last_exec.key_slot if last_exec else "primary"
    status_data["connection_status"] = "CONNECTED" if status_data.get("is_configured") else "UNCONFIGURED"
    status_data["providers"] = all_provider_status.get("providers", {})
    status_data["provider_details"] = {
        "gemini": all_provider_status.get("gemini", {}),
        "openai": all_provider_status.get("openai", {}),
        "nvidia": all_provider_status.get("nvidia", {})
    }
    status_data["primary_provider"] = all_provider_status.get("primary_provider", "gemini")
    status_data["fallback_provider"] = all_provider_status.get("fallback_provider", "openai")
    status_data["fallback_enabled"] = all_provider_status.get("fallback_enabled", True)

    return APIResponse(success=True, data=status_data)

@router.post("/ai/test-connection", response_model=APIResponse)
@router.post("/ai-settings/test", response_model=APIResponse)
@router.get("/ai-settings/test", response_model=APIResponse, include_in_schema=False)
async def test_ai_connection(
    request: Request,
    provider: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    target_provider = ai_service.get_provider(provider) if provider else ai_service.get_provider()
    test_result = await target_provider.test_connection()
    is_success = test_result.get("success", False)

    # Persist audit execution record for connection test
    exec_rec = AIExecution(
        provider=target_provider.name,
        model=target_provider.model,
        operation="connection_test",
        status=AIExecutionStatus.SUCCESS if is_success else (AIExecutionStatus.BLOCKED if test_result.get("status") == "UNCONFIGURED" else AIExecutionStatus.FAILED),
        key_slot="primary",
        http_status=test_result.get("http_code", 200 if is_success else 500),
        provider_request_id=test_result.get("provider_request_id"),
        input_tokens=test_result.get("tokens_used", {}).get("input_tokens", 10 if is_success else 0),
        output_tokens=test_result.get("tokens_used", {}).get("output_tokens", 5 if is_success else 0),
        total_tokens=test_result.get("tokens_used", {}).get("total_tokens", 15 if is_success else 0),
        latency_ms=test_result.get("latency_ms", 0.0),
        error_code=None if is_success else test_result.get("status"),
        error_message=None if is_success else test_result.get("message"),
        completed_at=datetime.now(timezone.utc)
    )
    db.add(exec_rec)
    db.commit()

    AuditService.log(
        db=db,
        user=admin,
        action="TEST_AI_CONNECTION",
        resource=f"{target_provider.name}_ai",
        resource_id=exec_rec.genesis_execution_id or str(exec_rec.id),
        details=test_result,
        request=request
    )
    test_result["genesis_execution_id"] = exec_rec.genesis_execution_id
    return APIResponse(success=is_success, message=test_result.get("message", "AI Connection Test Complete"), data=test_result)

@router.get("/ai/executions", response_model=APIResponse)
def list_ai_executions(
    batch_id: Optional[int] = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    query = db.query(AIExecution)
    if batch_id:
        query = query.filter(AIExecution.batch_id == batch_id)
    
    total = query.count()
    items = query.order_by(AIExecution.created_at.desc()).limit(limit).all()
    
    data = [
        {
            "id": ex.id,
            "college_id": ex.college_id,
            "batch_id": ex.batch_id,
            "student_id": ex.student_id,
            "provider": ex.provider,
            "model": ex.model,
            "operation": ex.operation,
            "status": ex.status.value if hasattr(ex.status, 'value') else str(ex.status),
            "provider_request_id": ex.provider_request_id,
            "input_tokens": ex.input_tokens,
            "output_tokens": ex.output_tokens,
            "total_tokens": ex.total_tokens,
            "latency_ms": ex.latency_ms,
            "error_code": ex.error_code,
            "error_message": ex.error_message,
            "created_at": ex.created_at.isoformat() if ex.created_at else None,
            "completed_at": ex.completed_at.isoformat() if ex.completed_at else None
        }
        for ex in items
    ]
    return APIResponse(success=True, data={"total": total, "items": data})


@router.get("/audit-logs", response_model=APIResponse)
def get_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    action: Optional[str] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)

    total = query.count()
    logs = query.order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()

    data = [
        {
            "id": log.id,
            "user_id": log.user_id,
            "role": log.role,
            "action": log.action,
            "resource": log.resource,
            "resource_id": log.resource_id,
            "details": log.details,
            "ip_address": log.ip_address,
            "timestamp": log.timestamp.isoformat()
        }
        for log in logs
    ]
    return APIResponse(success=True, data={"total": total, "logs": data, "items": data})

@router.get("/users", response_model=APIResponse)
def list_admins(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    admins = db.query(User).filter(User.role == UserRole.ADMIN).all()
    data = [
        {
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "full_name": u.full_name,
            "phone": u.phone,
            "is_active": u.is_active,
            "must_change_password": u.must_change_password,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None
        }
        for u in admins
    ]
    return APIResponse(success=True, data=data)

@router.post("/users", response_model=APIResponse)
def create_admin(
    req: AdminCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Invite a new platform administrator.

    The inviter supplies only non-sensitive profile details (name, username,
    phone, email). The system generates the initial password, returns it exactly
    once in this response, and forces a password change on the new admin's first
    login.
    """
    existing = db.query(User).filter((User.username == req.username.lower()) | (User.email == req.email.lower())).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already exists.")

    temp_password = generate_temporary_password()
    new_admin = User(
        username=req.username.lower(),
        email=req.email.lower(),
        full_name=req.full_name,
        phone=req.phone,
        hashed_password=hash_password(temp_password),
        role=UserRole.ADMIN,
        must_change_password=True,
        is_active=True
    )
    db.add(new_admin)
    db.commit()

    AuditService.log(
        db=db,
        action="ADMIN_CREATED",
        user=admin,
        resource="User",
        resource_id=str(new_admin.id),
        details={"username": req.username, "email": req.email},
        ip_address=request.client.host if request.client else None
    )

    return APIResponse(
        success=True,
        message="Admin account created. Share the temporary password with the new admin; they must change it on first login.",
        data={
            "user": AdminProfileResponse.model_validate({
                "id": new_admin.id,
                "username": new_admin.username,
                "email": new_admin.email,
                "full_name": new_admin.full_name,
                "phone": new_admin.phone,
                "role": new_admin.role.value if hasattr(new_admin.role, "value") else str(new_admin.role),
                "is_active": new_admin.is_active,
                "must_change_password": new_admin.must_change_password,
                "password_changed_at": new_admin.password_changed_at.isoformat() if new_admin.password_changed_at else None,
                "last_login_at": new_admin.last_login_at.isoformat() if new_admin.last_login_at else None,
                "created_at": new_admin.created_at.isoformat() if new_admin.created_at else None,
            }),
            "temporary_password": temp_password,
        }
    )

@router.get("/me", response_model=APIResponse)
def get_my_admin_profile(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Current administrator's own profile. Never includes password material."""
    return APIResponse(success=True, data=AdminProfileResponse.model_validate({
        "id": admin.id,
        "username": admin.username,
        "email": admin.email,
        "full_name": admin.full_name,
        "phone": admin.phone,
        "role": admin.role.value if hasattr(admin.role, "value") else str(admin.role),
        "is_active": admin.is_active,
        "must_change_password": admin.must_change_password,
        "password_changed_at": admin.password_changed_at.isoformat() if admin.password_changed_at else None,
        "last_login_at": admin.last_login_at.isoformat() if admin.last_login_at else None,
        "created_at": admin.created_at.isoformat() if admin.created_at else None,
    }))

@router.put("/me", response_model=APIResponse)
def update_my_admin_profile(
    req: AdminUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Update the caller's own profile details (name, email, phone).

    The username and role are immutable, and the password is only changeable via
    POST /auth/change-password (which verifies the current password). No password
    material is ever included in this response.
    """
    updates = req.model_dump(exclude_unset=True, exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update.")

    if "email" in updates:
        email = updates["email"].lower()
        clash = db.query(User).filter(
            User.email == email, User.id != admin.id
        ).first()
        if clash:
            raise HTTPException(status_code=400, detail="Email already in use.")

    if "full_name" in updates and updates["full_name"]:
        admin.full_name = updates["full_name"]
    if "email" in updates:
        admin.email = updates["email"].lower()
    if "phone" in updates:
        admin.phone = updates["phone"]

    db.commit()
    db.refresh(admin)

    AuditService.log(
        db=db,
        action="ADMIN_PROFILE_UPDATED",
        user=admin,
        resource="User",
        resource_id=str(admin.id),
        details={"fields": list(updates.keys())},
        ip_address=request.client.host if request.client else None
    )

    return APIResponse(success=True, message="Profile updated successfully.", data=AdminProfileResponse.model_validate({
        "id": admin.id,
        "username": admin.username,
        "email": admin.email,
        "full_name": admin.full_name,
        "phone": admin.phone,
        "role": admin.role.value if hasattr(admin.role, "value") else str(admin.role),
        "is_active": admin.is_active,
        "must_change_password": admin.must_change_password,
        "password_changed_at": admin.password_changed_at.isoformat() if admin.password_changed_at else None,
        "last_login_at": admin.last_login_at.isoformat() if admin.last_login_at else None,
        "created_at": admin.created_at.isoformat() if admin.created_at else None,
    }))

@router.get("/users/{user_id}", response_model=APIResponse)
def get_admin_details(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Read a single administrator's non-sensitive details.

    Deliberately exposes no password material — passwords are never retrievable
    through any API surface; the credential is verified or reset only by the owner.
    """
    target = db.query(User).filter(User.id == user_id, User.role == UserRole.ADMIN).first()
    if not target:
        raise HTTPException(status_code=404, detail="Admin user not found.")

    return APIResponse(success=True, data=AdminProfileResponse.model_validate({
        "id": target.id,
        "username": target.username,
        "email": target.email,
        "full_name": target.full_name,
        "phone": target.phone,
        "role": target.role.value if hasattr(target.role, "value") else str(target.role),
        "is_active": target.is_active,
        "must_change_password": target.must_change_password,
        "password_changed_at": target.password_changed_at.isoformat() if target.password_changed_at else None,
        "last_login_at": target.last_login_at.isoformat() if target.last_login_at else None,
        "created_at": target.created_at.isoformat() if target.created_at else None,
    }))

@router.delete("/users/{user_id}", response_model=APIResponse)
def delete_admin(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Delete another administrator. Self-deletion and last-admin deletion are blocked."""
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account.")

    target = db.query(User).filter(User.id == user_id, User.role == UserRole.ADMIN).first()
    if not target:
        raise HTTPException(status_code=404, detail="Admin user not found.")

    remaining = db.query(User).filter(
        User.role == UserRole.ADMIN, User.id != admin.id
    ).count()
    if remaining <= 1:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete the last remaining platform administrator."
        )

    target_id, target_username = target.id, target.username
    db.delete(target)
    db.commit()

    AuditService.log(
        db=db,
        action="ADMIN_DELETED",
        user=admin,
        resource="User",
        resource_id=str(target_id),
        details={"username": target_username},
        ip_address=request.client.host if request.client else None
    )

    return APIResponse(success=True, message="Admin account deleted successfully.")

@router.post("/users/{user_id}/reset-password", response_model=APIResponse)
def reset_own_admin_password(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Reset the *caller's own* administrator password.

    Admins may never reset or view another administrator's credentials. Any
    reset must be initiated by the account owner through
    POST /auth/change-password, which verifies the current password and never
    issues a temporary password to a third party.
    """
    if user_id != admin.id:
        raise HTTPException(
            status_code=403,
            detail="You may only reset your own password. "
                   "Administrators cannot view or reset other administrators' passwords."
        )

    raise HTTPException(
        status_code=405,
        detail="Use POST /auth/change-password to change your own password; "
               "it requires your current password and never issues a temporary password."
        )

@router.post("/users/{user_id}/toggle-status", response_model=APIResponse)
def toggle_admin_status(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    target = db.query(User).filter(User.id == user_id, User.role == UserRole.ADMIN).first()
    if not target:
        raise HTTPException(status_code=404, detail="Admin user not found.")

    # Prevent deactivating self
    if target.id == admin.id:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account.")

    target.is_active = not target.is_active
    db.commit()

    AuditService.log(
        db=db,
        action="ADMIN_STATUS_TOGGLED",
        user=admin,
        resource="User",
        resource_id=str(target.id),
        details={"is_active": target.is_active},
        ip_address=request.client.host if request.client else None
    )

    return APIResponse(success=True, message="Status updated.")

@router.get("/templates", response_model=APIResponse)
def list_available_templates(
    current_user: User = Depends(get_current_user)
):
    templates = [
        {
            "id": "student_data",
            "category": "Student Data",
            "name": "Student Master Roster",
            "description": "Upload student records for college cohort (USN, Student Name, Email, Phone, Branch, Semester, Section).",
            "template_file_excel": "student_master_template.xlsx",
            "template_file_csv": "student_master_template.csv",
            "sample_file_excel": "student_master_sample.xlsx",
            "sample_file_csv": "student_master_sample.csv",
            "required_columns": ["usn", "student_name", "email", "phone", "branch", "semester", "section"]
        },
        {
            "id": "assessment_questions",
            "category": "Assessment",
            "name": "Objective Assessment Questions",
            "description": "Technical, Verbal & Aptitude question bank with multiple choices and correct answers.",
            "template_file_excel": "assessment_question_template.xlsx",
            "template_file_csv": "assessment_question_template.csv",
            "sample_file_excel": "assessment_question_sample.xlsx",
            "sample_file_csv": "assessment_question_sample.csv",
            "required_columns": ["section", "question_id", "question", "option_a", "option_b", "option_c", "option_d", "correct_answer", "marks", "topic"]
        },
        {
            "id": "answer_key",
            "category": "Answer Key",
            "name": "Standard Answer Key",
            "description": "Scoring key for batch objective test evaluation.",
            "template_file_excel": "answer_key_template.xlsx",
            "template_file_csv": "answer_key_template.csv",
            "sample_file_excel": "answer_key_sample.xlsx",
            "sample_file_csv": "answer_key_sample.csv",
            "required_columns": ["question_id", "correct_answer", "marks", "section", "topic"]
        },
        {
            "id": "student_responses",
            "category": "Responses",
            "name": "Student Assessment Responses",
            "description": "Student candidate answers mapped by USN and Question ID (Wide or Long format).",
            "template_file_excel": "student_response_template.xlsx",
            "template_file_csv": "student_response_template.csv",
            "sample_file_excel": "student_response_sample.xlsx",
            "sample_file_csv": "student_response_sample.csv",
            "required_columns": ["usn", "question_id", "answer"]
        },
        {
            "id": "psychometric_responses",
            "category": "Psychometric",
            "name": "Psychometric Survey Responses",
            "description": "Student 13-trait situational judgment test responses or trait scores mapped by USN.",
            "template_file_excel": "psychometric_response_template.xlsx",
            "template_file_csv": "psychometric_response_template.csv",
            "sample_file_excel": "psychometric_response_sample.xlsx",
            "sample_file_csv": "psychometric_response_sample.csv",
            "required_columns": ["usn", "question_id", "response"]
        },
        {
            "id": "ai_analysis_input",
            "category": "AI",
            "name": "AI Analysis Input Package",
            "description": "Structured evidence payload specification supplied to the Gemini/OpenAI AI engine (Blank & Sample JSON).",
            "template_file_json": "ai_analysis_input_template.json",
            "sample_file_json": "ai_analysis_input_sample.json",
            "format": "JSON",
            "required_columns": ["student", "assessment", "psychometric", "skill_evidence", "career_library", "constraints"]
        },
        {
            "id": "ai_analysis_output",
            "category": "AI",
            "name": "AI Analysis Output Schema & Sample",
            "description": "Validated Pydantic/JSON Schema and sample structured output for AI Career & Skill Gap analysis.",
            "template_file_json": "ai_analysis_output_schema.json",
            "sample_file_json": "ai_analysis_output_sample.json",
            "format": "JSON",
            "required_columns": ["executive_summary", "academic_standing", "key_strengths", "development_areas", "skill_gaps", "recommended_target_roles", "action_roadmap"]
        },
        {
            "id": "ai_prompt_pack",
            "category": "AI",
            "name": "AI Career Intelligence System Prompts",
            "description": "Production prompt engineering pack for Gemini & Multi-Provider AI (Student, Psychometrics, Skills, Career, Report).",
            "prompt_files": [
                "student_analysis.txt",
                "psychometric_analysis.txt",
                "skill_gap_analysis.txt",
                "career_analysis.txt",
                "report_generation.txt",
                "resume_role_analysis.txt"
            ],
            "format": "TXT"
        }
    ]
    return APIResponse(success=True, data=templates)

@router.get("/templates/download/{filename}")
def download_template_file(
    filename: str,
    current_user: User = Depends(get_current_user)
):
    from pathlib import Path
    from backend.app.config.settings import BASE_DIR, settings
    clean_filename = os.path.basename(filename)
    candidates = [
        Path.cwd() / "templates" / clean_filename,
        BASE_DIR / "templates" / clean_filename,
        BASE_DIR.parent / "templates" / clean_filename,
        BASE_DIR.parent.parent / "templates" / clean_filename,
        BASE_DIR / "ai" / "prompts" / clean_filename,
        BASE_DIR.parent / "ai" / "prompts" / clean_filename,
        Path.cwd() / "backend" / "app" / "ai" / "prompts" / clean_filename
    ]

    target_path = None
    for p in candidates:
        if p.exists():
            target_path = p
            break

    if not target_path:
        raise HTTPException(status_code=404, detail=f"Requested template file '{clean_filename}' not found")

    if clean_filename.endswith(".xlsx"):
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    elif clean_filename.endswith(".json"):
        media_type = "application/json"
    elif clean_filename.endswith(".txt"):
        media_type = "text/plain; charset=utf-8"
    else:
        media_type = "text/csv; charset=utf-8"

    return FileResponse(path=str(target_path), media_type=media_type, filename=clean_filename)
