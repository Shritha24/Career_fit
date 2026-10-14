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
from backend.app.schemas.schemas import APIResponse, AISettingsOut
from backend.app.auth.security import require_admin, get_current_user
from backend.app.ai.ai_service import ai_service
from backend.app.services.audit_service import AuditService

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
