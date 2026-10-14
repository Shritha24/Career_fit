import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File, Form, Query, Response
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from backend.app.config.database import get_db
from backend.app.models.models import (
    PsychometricAssessment, PsychometricQuestion,
    PsychometricResult, Student, User
)
from backend.app.schemas.schemas import (
    PsychometricSubmission, PsychometricResultOut, APIResponse
)
from backend.app.auth.security import (
    get_current_user, require_admin, verify_student_access
)
from backend.app.services.psychometric_engine import PsychometricEngine
from backend.app.services.psychometric_import_service import (
    PsychometricImportService, CANONICAL_COLUMNS, TRAIT_COLUMNS
)
from backend.app.ai.ai_service import ai_service
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="/psychometric", tags=["Psychometric Assessments"])

@router.get("/questions", response_model=APIResponse)
def get_psychometric_questions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    questions = db.query(PsychometricQuestion).all()
    data = []
    for q in questions:
        # Format options for student test-taking (strip raw trait points if desired, or provide text)
        clean_opts = []
        for opt in q.options:
            clean_opts.append({
                "key": opt.get("key"),
                "text": opt.get("text")
            })
        data.append({
            "id": q.id,
            "scenario": q.scenario,
            "question_text": q.question_text,
            "options": clean_opts
        })
    return APIResponse(success=True, data=data)

@router.post("/submit", response_model=APIResponse)
async def submit_psychometric_assessment(
    submission: PsychometricSubmission,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_student_access(submission.student_id, current_user, db)
    
    student = db.query(Student).filter(Student.id == submission.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # 1. Deterministic trait scoring engine calculates trait scores (0-100)
    result = PsychometricEngine.calculate_psychometric_profile(
        db=db,
        student_id=submission.student_id,
        submissions=submission.answers
    )

    # 2. AI interprets the structured trait profile
    ai_output_obj, ai_metadata = await ai_service.analyze_psychometric(
        student_name=student.name,
        trait_scores=result.trait_scores
    )

    if ai_output_obj and ai_output_obj.dominant_traits:
        result.dominant_traits = [d.trait for d in ai_output_obj.dominant_traits] or result.dominant_traits
        result.behavioural_summary = ai_output_obj.behavioural_summary or result.behavioural_summary
        db.commit()

    AuditService.log(
        db=db,
        action="PSYCHOMETRIC_SUBMITTED",
        user=current_user,
        resource="Psychometric",
        resource_id=str(result.id),
        details={"student_id": submission.student_id}
    )

    data = {
        "id": result.id,
        "student_id": result.student_id,
        "trait_scores": result.trait_scores,
        "dominant_traits": result.dominant_traits,
        "development_traits": result.development_traits,
        "behavioural_summary": result.behavioural_summary,
        "created_at": result.created_at.isoformat()
    }
    return APIResponse(success=True, message="Psychometric profile evaluated successfully", data=data)


@router.get("/template")
def download_psychometric_template(
    format: str = Query("xlsx", pattern="^(xlsx|csv)$"),
    admin: User = Depends(require_admin)
):
    if format == "csv":
        csv_data = PsychometricImportService.generate_template_csv()
        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=Psychometric_Responses_Standard_Template.csv"}
        )
    else:
        xlsx_bytes = PsychometricImportService.generate_template_xlsx()
        return Response(
            content=xlsx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=Psychometric_Responses_Standard_Template.xlsx"}
        )


@router.post("/preview-import", response_model=APIResponse)
async def preview_psychometric_import(
    batch_id: int = Form(...),
    file: UploadFile = File(...),
    column_mapping: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    contents = await file.read()
    df, sheet_names = PsychometricImportService.parse_uploaded_file(contents, file.filename)
    
    col_map = None
    if column_mapping:
        try:
            col_map = json.loads(column_mapping)
        except Exception:
            pass

    validation = PsychometricImportService.validate_psychometric_data(
        db=db,
        batch_id=batch_id,
        df=df,
        sheet_names=sheet_names,
        column_mapping=col_map
    )
    return APIResponse(success=True, data=validation)


@router.post("/execute-import", response_model=APIResponse)
async def execute_psychometric_import(
    batch_id: int = Form(...),
    file: UploadFile = File(...),
    replace_existing: bool = Form(False),
    column_mapping: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    contents = await file.read()
    df, sheet_names = PsychometricImportService.parse_uploaded_file(contents, file.filename)

    col_map = None
    if column_mapping:
        try:
            col_map = json.loads(column_mapping)
        except Exception:
            pass

    result = PsychometricImportService.execute_psychometric_import(
        db=db,
        batch_id=batch_id,
        df=df,
        sheet_names=sheet_names,
        replace_existing=replace_existing,
        user=admin,
        column_mapping=col_map
    )
    return APIResponse(success=True, message=result["message"], data=result)


@router.post("/export-rejected")
async def export_rejected_psychometric_rows(
    batch_id: int = Form(...),
    file: UploadFile = File(...),
    column_mapping: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    contents = await file.read()
    df, sheet_names = PsychometricImportService.parse_uploaded_file(contents, file.filename)

    col_map = None
    if column_mapping:
        try:
            col_map = json.loads(column_mapping)
        except Exception:
            pass

    validation = PsychometricImportService.validate_psychometric_data(
        db=db,
        batch_id=batch_id,
        df=df,
        sheet_names=sheet_names,
        column_mapping=col_map
    )
    csv_data = PsychometricImportService.generate_rejected_rows_csv(validation["invalid_rows"])
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=Rejected_Psychometric_Rows_Batch_{batch_id}.csv"}
    )
