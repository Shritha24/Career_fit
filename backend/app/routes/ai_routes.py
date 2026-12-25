import asyncio
import logging
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from backend.app.config.database import get_db
from backend.app.models.models import (
    Student, User, UserRole, AssessmentResult, AssessmentCategory,
    PsychometricResult, SkillGap, CareerAnalysis, AIAnalysis, Report, ReportStatus,
    BatchStudent, AssessmentBatch, AIJob, AIJobItem, AIJobStatus, AIJobItemStatus,
    AIExecution, AIExecutionStatus
)
from sqlalchemy import func
from backend.app.schemas.schemas import (
    APIResponse, AIJobCreateRequest, AIJobOut, AIJobProgressOut, AIProviderStatusOut, AICostSummaryOut
)
from backend.app.auth.security import (
    get_current_user, require_admin, verify_student_access
)
from backend.app.ai.ai_service import ai_service
from backend.app.services.ai_job_service import AIJobService
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="/ai", tags=["AI Engine Operations"])

logger = logging.getLogger(__name__)

# Module-level registry so background tasks are never garbage-collected mid-run.
_background_tasks: "set" = set()


def _on_background_task_done(task: "asyncio.Task") -> None:
    """Log unhandled exceptions from fire-and-forget background tasks."""
    _background_tasks.discard(task)
    if task.cancelled():
        return
    exc = task.exception()
    if exc is not None:
        logger.error(f"Background AI job task failed: {exc}", exc_info=task)


@router.get("/provider-status", response_model=APIResponse)
@router.get("/providers", response_model=APIResponse)
def get_ai_provider_status(
    current_user: User = Depends(get_current_user)
):
    """Returns runtime status for all configured AI providers (Gemini, OpenAI, NVIDIA) - Restricted to Admin."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Access denied. AI infrastructure status is restricted to Administrators.")
    status_data = ai_service.get_provider_status()
    return APIResponse(
        success=True,
        message="AI provider status retrieved",
        data=status_data
    )


@router.get("/status", response_model=APIResponse)
def get_ai_status(
    current_user: User = Depends(get_current_user)
):
    """Returns active primary provider configuration and telemetry - Restricted to Admin."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Access denied. AI telemetry is restricted to Administrators.")
    provider = ai_service.get_provider()
    status_data = provider.get_status()
    return APIResponse(
        success=True,
        message="AI settings status retrieved",
        data=status_data
    )


@router.post("/test-connection", response_model=APIResponse)
async def test_ai_connection(
    request: Request,
    provider: Optional[str] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Executes a live test request to configured AI API with masked credentials."""
    target_provider = ai_service.get_provider(provider)
    test_result = await target_provider.test_connection()
    AuditService.log(
        db=db,
        user=admin,
        action="AI_CONNECTION_TEST",
        resource="ai_service",
        resource_id=target_provider.name,
        details={"provider": target_provider.name, "status": test_result.get("status"), "success": test_result.get("success")},
        request=request
    )
    return APIResponse(
        success=test_result.get("success", False),
        message=test_result.get("message", f"Connection test executed for {target_provider.name}"),
        data=test_result
    )


@router.get("/models", response_model=APIResponse)
async def list_available_models(
    provider: Optional[str] = None,
    current_user: User = Depends(require_admin)
):
    """Queries model availability for active provider account."""
    target_provider = ai_service.get_provider(provider)
    models_data = await target_provider.verify_model_availability()
    return APIResponse(
        success=models_data.get("available", False),
        message=models_data.get("message", "Model verification complete"),
        data=models_data
    )


@router.get("/cost-summary", response_model=APIResponse)
def get_ai_cost_summary(
    batch_id: Optional[int] = None,
    college_id: Optional[int] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Aggregates real-time AI execution tokens and estimated USD / INR cost."""
    query = db.query(AIExecution)
    if batch_id:
        query = query.filter(AIExecution.batch_id == batch_id)
    if college_id:
        query = query.filter(AIExecution.college_id == college_id)

    total_execs = query.count()
    success_execs = query.filter(AIExecution.status == AIExecutionStatus.SUCCESS).count()
    failed_execs = query.filter(AIExecution.status.in_([AIExecutionStatus.FAILED, AIExecutionStatus.BLOCKED])).count()
    fallback_execs = query.filter(AIExecution.fallback_used == True).count()

    tot_in_toks = query.with_entities(func.sum(AIExecution.input_tokens)).scalar() or 0
    tot_out_toks = query.with_entities(func.sum(AIExecution.output_tokens)).scalar() or 0
    tot_toks = query.with_entities(func.sum(AIExecution.total_tokens)).scalar() or 0
    tot_cost_usd = query.with_entities(func.sum(AIExecution.estimated_usd_cost)).scalar() or 0.0
    tot_cost_inr = query.with_entities(func.sum(AIExecution.estimated_inr_cost)).scalar() or 0.0

    distinct_students = query.with_entities(func.count(func.distinct(AIExecution.student_id))).scalar() or 1
    avg_toks_stu = round(float(tot_toks) / max(1, distinct_students), 1)
    avg_cost_usd_stu = round(float(tot_cost_usd) / max(1, distinct_students), 6)
    avg_cost_inr_stu = round(float(tot_cost_inr) / max(1, distinct_students), 4)

    # Provider breakdown
    prov_breakdown = {}
    for prov in ["gemini", "openai", "nvidia"]:
        p_q = query.filter(AIExecution.provider == prov)
        p_count = p_q.count()
        p_toks = p_q.with_entities(func.sum(AIExecution.total_tokens)).scalar() or 0
        p_usd = p_q.with_entities(func.sum(AIExecution.estimated_usd_cost)).scalar() or 0.0
        p_inr = p_q.with_entities(func.sum(AIExecution.estimated_inr_cost)).scalar() or 0.0
        prov_breakdown[prov] = {
            "executions": p_count,
            "total_tokens": int(p_toks),
            "estimated_cost_usd": round(float(p_usd), 6),
            "estimated_cost_inr": round(float(p_inr), 4)
        }

    return APIResponse(
        success=True,
        message="AI cost summary calculated",
        data={
            "total_executions": total_execs,
            "successful_executions": success_execs,
            "failed_executions": failed_execs,
            "fallback_executions": fallback_execs,
            "total_input_tokens": int(tot_in_toks),
            "total_output_tokens": int(tot_out_toks),
            "total_tokens": int(tot_toks),
            "total_cost_usd": round(float(tot_cost_usd), 6),
            "total_cost_inr": round(float(tot_cost_inr), 4),
            "average_tokens_per_student": avg_toks_stu,
            "average_cost_per_student_usd": avg_cost_usd_stu,
            "average_cost_per_student_inr": avg_cost_inr_stu,
            "provider_breakdown": prov_breakdown
        }
    )


# ==============================================================================
# AI ASYNCHRONOUS JOB SYSTEM ENDPOINTS
# ==============================================================================

@router.post("/jobs", response_model=APIResponse)
@router.post("/batches/{batch_id}/jobs", response_model=APIResponse)
async def create_and_start_ai_job(
    request: Request,
    batch_id: Optional[int] = None,
    job_req: Optional[AIJobCreateRequest] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Creates an asynchronous AI Job for a batch, queues background processing,
    and returns immediately with job_id and status.
    """
    target_batch_id = batch_id or (job_req.batch_id if job_req else None)
    if not target_batch_id:
        raise HTTPException(status_code=400, detail="batch_id is required")

    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == target_batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Assessment batch not found")

    # Verify prerequisites
    evaluated_count = db.query(AssessmentResult).filter(AssessmentResult.batch_id == batch.id).count()
    if evaluated_count == 0 or not batch.is_scored:
        raise HTTPException(
            status_code=409,
            detail="Assessment evaluation must be completed before running AI analysis."
        )

    # Check psychometrics prerequisite
    batch_students = db.query(Student).join(
        BatchStudent, BatchStudent.student_id == Student.id
    ).filter(BatchStudent.batch_id == batch.id).all()
    if not batch_students:
        batch_students = db.query(Student).filter(Student.college_id == batch.college_id).all()

    psy_count = db.query(PsychometricResult).filter(
        PsychometricResult.student_id.in_([s.id for s in batch_students]),
        PsychometricResult.batch_id == batch.id
    ).count()

    if psy_count < len(batch_students):
        missing_count = len(batch_students) - psy_count
        raise HTTPException(
            status_code=409,
            detail=f"Cannot start AI analysis. {missing_count} students are missing psychometric assessment results ({psy_count}/{len(batch_students)} completed)."
        )

    # Verify provider configuration
    provider = ai_service.get_provider()
    if not provider.is_configured():
        raise HTTPException(
            status_code=503,
            detail=f"AI provider '{provider.name}' is not configured. Set API key in .env before running analysis."
        )

    try:
        job = AIJobService.create_batch_job(
            db=db,
            batch=batch,
            user_id=admin.id,
            force_regenerate=job_req.force_regenerate if job_req else False
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))

    # Launch background worker task
    force_regen = job_req.force_regenerate if job_req else False
    asyncio.create_task(AIJobService.run_job_background(job.id, force_regenerate=force_regen))

    AuditService.log(
        db=db,
        user=admin,
        action="START_AI_JOB",
        resource="ai_jobs",
        resource_id=job.job_id,
        details={"batch_id": batch.id, "total_students": job.total_students, "provider": job.provider},
        request=request
    )

    return APIResponse(
        success=True,
        message=f"AI Job {job.job_id} queued for {job.total_students} students.",
        data={
            "job_id": job.job_id,
            "id": job.id,
            "status": job.status.value,
            "total": job.total_students,
            "completed": job.completed_students,
            "failed": job.failed_students,
            "processing": job.processing_students,
            "remaining": job.remaining_students,
            "progress_percent": job.progress_percent
        }
    )


@router.get("/jobs/{job_id}", response_model=APIResponse)
@router.get("/batches/{batch_id}/jobs/{job_id}", response_model=APIResponse)
def get_ai_job_progress(
    job_id: str,
    batch_id: Optional[int] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Retrieves real-time progress and telemetry for an AI Job."""
    job = db.query(AIJob).filter((AIJob.job_id == job_id) | (AIJob.id == (int(job_id) if job_id.isdigit() else -1))).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"AI Job '{job_id}' not found.")

    return APIResponse(
        success=True,
        message=f"AI Job status: {job.status.value}",
        data={
            "job_id": job.job_id,
            "id": job.id,
            "batch_id": job.batch_id,
            "provider": job.provider,
            "model": job.model,
            "status": job.status.value,
            "total": job.total_students,
            "completed": job.completed_students,
            "failed": job.failed_students,
            "processing": job.processing_students,
            "remaining": job.remaining_students,
            "progress_percent": job.progress_percent,
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "error_message": job.error_message
        }
    )


@router.get("/batches/{batch_id}/jobs/latest", response_model=APIResponse)
def get_latest_batch_ai_job(
    batch_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Retrieves the latest AI Job record for an assessment batch."""
    job = db.query(AIJob).filter(AIJob.batch_id == batch_id).order_by(AIJob.id.desc()).first()
    if not job:
        return APIResponse(
            success=True,
            message="No AI Jobs found for this batch.",
            data=None
        )

    return APIResponse(
        success=True,
        message=f"Latest AI Job: {job.job_id}",
        data={
            "job_id": job.job_id,
            "id": job.id,
            "batch_id": job.batch_id,
            "provider": job.provider,
            "model": job.model,
            "status": job.status.value,
            "total": job.total_students,
            "completed": job.completed_students,
            "failed": job.failed_students,
            "processing": job.processing_students,
            "remaining": job.remaining_students,
            "progress_percent": job.progress_percent,
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "error_message": job.error_message
        }
    )


@router.post("/jobs/{job_id}/retry-failed", response_model=APIResponse)
async def retry_failed_ai_job_items(
    job_id: str,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Retries ONLY the failed students within an AI Job."""
    job = db.query(AIJob).filter((AIJob.job_id == job_id) | (AIJob.id == (int(job_id) if job_id.isdigit() else -1))).first()
    if not job:
        raise HTTPException(status_code=404, detail="AI Job not found")

    failed_items = db.query(AIJobItem).filter(
        AIJobItem.job_id == job.id,
        AIJobItem.status == AIJobItemStatus.FAILED
    ).all()

    if not failed_items:
        return APIResponse(
            success=True,
            message="No failed students to retry in this job.",
            data={"retried_count": 0, "job_id": job.job_id}
        )

    for item in failed_items:
        item.status = AIJobItemStatus.RETRYING
        item.error_message = None

    job.status = AIJobStatus.PROCESSING
    job.failed_students = max(0, job.failed_students - len(failed_items))
    job.remaining_students += len(failed_items)
    db.commit()

    # Fire-and-forget background task. Keep a module-level reference so the task
    # is not garbage-collected mid-run, and log any failure instead of silently dropping it.
    _bg_task = asyncio.create_task(AIJobService.run_job_background(job.id))
    _background_tasks.add(_bg_task)
    _bg_task.add_done_callback(_on_background_task_done)

    AuditService.log(
        db=db,
        user=admin,
        action="RETRY_FAILED_AI_JOB",
        resource="ai_jobs",
        resource_id=job.job_id,
        details={"retried_students_count": len(failed_items)},
        request=request
    )

    return APIResponse(
        success=True,
        message=f"Retrying {len(failed_items)} failed student analyses in job {job.job_id}.",
        data={"retried_count": len(failed_items), "job_id": job.job_id, "status": job.status.value}
    )


@router.post("/jobs/{job_id}/cancel", response_model=APIResponse)
async def cancel_ai_job(
    job_id: str,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Cancels a currently running AI Job."""
    job = db.query(AIJob).filter((AIJob.job_id == job_id) | (AIJob.id == (int(job_id) if job_id.isdigit() else -1))).first()
    if not job:
        raise HTTPException(status_code=404, detail="AI Job not found")

    if job.status in [AIJobStatus.COMPLETED, AIJobStatus.FAILED, AIJobStatus.CANCELLED]:
        return APIResponse(
            success=True,
            message=f"Job {job.job_id} is already in terminal state: {job.status.value}",
            data={"job_id": job.job_id, "status": job.status.value}
        )

    job.status = AIJobStatus.CANCELLED
    job.error_message = "Job cancelled by administrator."
    db.commit()

    AuditService.log(
        db=db,
        user=admin,
        action="CANCEL_AI_JOB",
        resource="ai_jobs",
        resource_id=job.job_id,
        request=request
    )

    return APIResponse(
        success=True,
        message=f"AI Job {job.job_id} cancelled.",
        data={"job_id": job.job_id, "status": job.status.value}
    )


# ==============================================================================
# SINGLE STUDENT DIRECT AI ANALYSIS
# ==============================================================================

@router.post("/analyze/student/{student_id}", response_model=APIResponse)
@router.post("/students/{student_id}/ai/analyze", response_model=APIResponse)
async def trigger_full_student_ai_analysis(
    student_id: int,
    request: Request,
    batch_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_student_access(student_id, current_user, db)
    
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    if not batch_id:
        batch_mapping = db.query(BatchStudent).filter(BatchStudent.student_id == student_id).first()
        if batch_mapping:
            batch_id = batch_mapping.batch_id

    # Gather assessment data
    q_results = db.query(AssessmentResult).filter(AssessmentResult.student_id == student_id)
    if batch_id:
        q_results = q_results.filter(AssessmentResult.batch_id == batch_id)
    results = q_results.all()

    if not results:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Assessment evaluation must be completed before running AI analysis."
        )
    
    tech_score = 0.0
    verbal_score = 0.0
    apt_score = 0.0
    tech_topics = {}
    verbal_topics = {}
    apt_topics = {}
    has_tech = False
    has_verbal = False
    has_apt = False

    for res in results:
        cat = res.assessment.category if res.assessment else None
        if cat == AssessmentCategory.TECHNICAL:
            tech_score = res.percentage
            has_tech = True
            tech_topics = {k: v.get("accuracy", 0.0) if isinstance(v, dict) else float(v) for k, v in (res.topic_breakdown or {}).items()}
        elif cat == AssessmentCategory.VERBAL:
            verbal_score = res.percentage
            has_verbal = True
            verbal_topics = {k: v.get("accuracy", 0.0) if isinstance(v, dict) else float(v) for k, v in (res.topic_breakdown or {}).items()}
        elif cat == AssessmentCategory.APTITUDE:
            apt_score = res.percentage
            has_apt = True
            apt_topics = {k: v.get("accuracy", 0.0) if isinstance(v, dict) else float(v) for k, v in (res.topic_breakdown or {}).items()}

    valid_cats = sum([has_tech, has_verbal, has_apt])
    overall_score = round((tech_score + verbal_score + apt_score) / max(1, valid_cats), 1)

    # Gather Psychometric profile
    q_psy = db.query(PsychometricResult).filter(PsychometricResult.student_id == student_id)
    if batch_id:
        q_psy = q_psy.filter(PsychometricResult.batch_id == batch_id)
    psy = q_psy.first()
    if not psy or not psy.trait_scores:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Psychometric assessment must be completed before running AI analysis."
        )

    # Normalize trait scores to 0-100 scale (improved generic detection for any scale)
    raw_traits = psy.trait_scores
    trait_scores = {}
    for trait, score in raw_traits.items():
        if isinstance(score, (int, float)):
            val = float(score)
            trait_scores[trait] = val
        else:
            trait_scores[trait] = 0.0

    # Detect if scores are on raw scale (need percentage conversion)
    # This handles any assessment size: 0-5, 0-10, 0-20, 0-100, etc.
    if trait_scores:
        all_scores = list(trait_scores.values())

        # Common assessment max scores to check against
        possible_maxes = [1.0, 5, 10, 20, 100]

        for possible_max in possible_maxes:
            # Check if all scores are <= possible_max and not all exactly 0 or max
            all_le_max = all(0.0 <= s <= possible_max for s in all_scores)
            not_all_exact = not all(s in (0.0, possible_max) for s in all_scores)

            if all_le_max and not_all_exact:
                # Convert raw score to percentage: (score / possible_max) * 100
                trait_scores = {
                    t: round((s / possible_max) * 100.0, 1)
                    for t, s in trait_scores.items()
                }
                break  # Found the right conversion, exit loop

        # Final clamp to 0-100 (as a safety measure)
        for trait in trait_scores:
            trait_scores[trait] = round(max(0.0, min(100.0, trait_scores[trait])), 1)

    student_info = {
        "student_id": student.student_code,
        "name": student.name,
        "usn": student.usn,
        "college_name": student.college.name if student.college else "Engineering College",
        "department": student.department,
        "semester": student.semester
    }

    # Execute AI via AIService
    student_analysis_obj, sa_meta = await ai_service.analyze_student(
        student_info=student_info,
        assessment_summary={
            "technical_score": tech_score,
            "verbal_score": verbal_score,
            "aptitude_score": apt_score,
            "overall_score": overall_score,
            "topic_breakdown": [{"topic": k, "accuracy": v} for k, v in tech_topics.items()]
        },
        psychometric_traits=trait_scores
    )
    student_analysis_out = student_analysis_obj.model_dump()

    skill_gap_obj, sg_meta = await ai_service.analyze_skill_gaps(
        student_info=student_info,
        technical_topics=tech_topics or {"Core Programming": tech_score, "Databases": max(45, tech_score - 20)},
        verbal_topics=verbal_topics or {"Comprehension": verbal_score, "Grammar": verbal_score - 10},
        aptitude_topics=apt_topics or {"Logical Reasoning": apt_score, "Quantitative": max(50, apt_score - 15)},
        psychometric_summary=trait_scores
    )
    skill_gap_out = skill_gap_obj.model_dump()

    top_topics = [k for k, v in tech_topics.items() if v >= 75] or ["Data Structures", "Algorithmic Logic"]
    weak_topics = [k for k, v in tech_topics.items() if v < 65] or ["Database Indexing", "System Optimization"]
    career_obj, ca_meta = await ai_service.analyze_career(
        student_info=student_info,
        scores={"technical": tech_score, "verbal": verbal_score, "aptitude": apt_score, "overall": overall_score},
        top_topics=top_topics,
        weak_topics=weak_topics,
        psychometric_strengths=psy.dominant_traits if psy else ["Teamwork", "Analytical Thinking"]
    )
    career_out = career_obj.model_dump()

    # Save to Database records
    q_sg = db.query(SkillGap).filter(SkillGap.student_id == student_id)
    if batch_id:
        q_sg = q_sg.filter(SkillGap.batch_id == batch_id)
    sg = q_sg.first()
    if not sg:
        sg = SkillGap(student_id=student_id, batch_id=batch_id, college_id=student.college_id)
        db.add(sg)
    else:
        if batch_id:
            sg.batch_id = batch_id
        sg.college_id = student.college_id

    sg.technical_gaps = skill_gap_out.get("technical_gaps", [])
    sg.aptitude_gaps = skill_gap_out.get("aptitude_gaps", [])
    sg.verbal_gaps = skill_gap_out.get("verbal_and_communication_gaps", [])
    sg.behavioural_gaps = skill_gap_out.get("behavioural_gaps", [])
    sg.recommended_skills = skill_gap_out.get("recommended_skill_curriculum", [])

    q_ca = db.query(CareerAnalysis).filter(CareerAnalysis.student_id == student_id)
    if batch_id:
        q_ca = q_ca.filter(CareerAnalysis.batch_id == batch_id)
    ca = q_ca.first()
    if not ca:
        ca = CareerAnalysis(student_id=student_id, batch_id=batch_id, college_id=student.college_id)
        db.add(ca)
    else:
        if batch_id:
            ca.batch_id = batch_id
        ca.college_id = student.college_id

    ca.primary_career_domains = career_out.get("primary_career_domains", [])
    ca.recommended_target_roles = career_out.get("recommended_target_roles", [])
    ca.emerging_specializations = career_out.get("emerging_specializations", [])
    ca.five_year_trajectory = career_out.get("five_year_trajectory", {})
    ca.higher_education = career_out.get("higher_education", [])
    ca.govt_careers = career_out.get("govt_careers", [])
    ca.score_band = career_out.get("score_band", "")

    ai_record = AIAnalysis(
        student_id=student_id,
        batch_id=batch_id,
        college_id=student.college_id,
        analysis_type="full_synthesis",
        structured_output={
            "student_analysis": student_analysis_out,
            "skill_gaps": skill_gap_out,
            "career_analysis": career_out
        },
        model_used=sa_meta.get("model", settings.GEMINI_MODEL)
    )
    db.add(ai_record)

    q_rep = db.query(Report).filter(Report.student_id == student_id)
    if batch_id:
        q_rep = q_rep.filter(Report.batch_id == batch_id)
    rep = q_rep.first()
    if rep and rep.status in [ReportStatus.UPLOADED, ReportStatus.EVALUATED]:
        rep.status = ReportStatus.AI_ANALYZED

    db.commit()

    AuditService.log(
        db=db,
        action="AI_ANALYSIS_EXECUTED",
        user=current_user,
        resource="Student",
        resource_id=str(student_id),
        details={"model": sa_meta.get("model"), "batch_id": batch_id}
    )

    return APIResponse(
        success=True,
        message="AI-powered multi-dimensional analysis executed successfully",
        data={
            "student_analysis": student_analysis_out,
            "skill_gaps": skill_gap_out,
            "career_analysis": career_out
        }
    )


@router.get("/students/{student_id}", response_model=APIResponse)
@router.get("/student/{student_id}", response_model=APIResponse)
def get_student_ai_analysis(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_student_access(student_id, current_user, db)
    ai_record = db.query(AIAnalysis).filter(AIAnalysis.student_id == student_id).order_by(AIAnalysis.id.desc()).first()
    if not ai_record:
        raise HTTPException(status_code=404, detail="AI analysis not found for student.")

    return APIResponse(
        success=True,
        message="AI analysis retrieved",
        data=ai_record.structured_output
    )
