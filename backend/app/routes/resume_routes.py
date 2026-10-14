import os
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Request
from sqlalchemy.orm import Session

from backend.app.config.settings import settings
from backend.app.config.database import get_db
from backend.app.models.models import (
    Resume, ResumeAnalysis, Student, User, UserRole,
    AssessmentResult, PsychometricResult, CareerAnalysis, SkillGap
)
from backend.app.schemas.schemas import APIResponse, ResumeAnalysisRequest
from backend.app.auth.security import get_current_user, verify_student_access
from backend.app.services.resume_parser import ResumeParser
from backend.app.ai.ai_service import ai_service
from backend.app.ai.exceptions import (
    AIUnconfiguredError, AIAuthenticationError,
    AIRateLimitError, AITimeoutError, AIInvalidResponseError, AIProviderError
)
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="/resumes", tags=["Resume & ATS Intelligence"])

UPLOAD_RESUME_DIR = Path(settings.UPLOAD_DIR) / "resumes"
os.makedirs(UPLOAD_RESUME_DIR, exist_ok=True)

@router.post("/upload", response_model=APIResponse)
async def upload_resume(
    student_id: int = Form(...),
    file: UploadFile = File(...),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_student_access(student_id, current_user, db)
    
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # Validate file size & extension
    filename = file.filename
    ext = Path(filename).suffix.lower()
    if ext not in [".pdf", ".docx", ".doc"]:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file extension. Please upload a PDF or DOCX file."
        )

    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB}MB."
        )

    # Extract text from resume
    extracted_text, error_msg = ResumeParser.extract_text_from_file(content, filename)
    if error_msg:
        raise HTTPException(status_code=400, detail=error_msg)

    # Save file to disk
    save_path = UPLOAD_RESUME_DIR / f"{student.student_code}_resume_{Path(filename).name}"
    save_path.write_bytes(content)

    # Create Resume record
    new_resume = Resume(
        student_id=student_id,
        file_path=str(save_path),
        original_filename=filename,
        extracted_text=extracted_text
    )
    db.add(new_resume)
    db.commit()
    db.refresh(new_resume)

    AuditService.log(
        db=db,
        action="RESUME_UPLOADED",
        user=current_user,
        resource="Resume",
        resource_id=str(new_resume.id),
        details={"filename": filename, "student_id": student_id}
    )

    data = {
        "resume_id": new_resume.id,
        "original_filename": new_resume.original_filename,
        "extracted_character_count": len(extracted_text),
        "uploaded_at": new_resume.uploaded_at.isoformat()
    }
    return APIResponse(success=True, message="Resume uploaded and processed successfully", data=data)

@router.post("/analyze", response_model=APIResponse)
async def analyze_resume_vs_role(
    student_id: int = Form(...),
    target_role: str = Form("Software Developer"),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_student_access(student_id, current_user, db)

    resume = db.query(Resume).filter(Resume.student_id == student_id).order_by(Resume.uploaded_at.desc()).first()
    if not resume or not resume.extracted_text:
        raise HTTPException(status_code=400, detail="Please upload your resume (PDF/DOCX) before running role analysis.")

    student = db.query(Student).filter(Student.id == student_id).first()

    # Call AI service for Resume vs Target Role matching
    try:
        analysis_obj, meta = await ai_service.analyze_resume_role(
            resume_text=resume.extracted_text,
            target_role=target_role.strip()
        )
        analysis_dict = analysis_obj.model_dump()
        analysis_dict["provenance"] = {
            "provider": meta.get("provider", "gemini"),
            "model": meta.get("model", "gemini-2.5-flash"),
            "latency_ms": meta.get("latency_ms", meta.get("duration_ms", 0)),
            "fallback_used": meta.get("fallback_used", False)
        }
    except AIUnconfiguredError:
        raise HTTPException(status_code=503, detail="AI service is not configured. Please configure an API key (e.g. GEMINI_API_KEY) before running resume analysis.")
    except AIAuthenticationError:
        raise HTTPException(status_code=502, detail="AI authentication failed. Please check your API credentials.")
    except AIRateLimitError:
        raise HTTPException(status_code=502, detail="AI rate limit reached. Please retry in a few moments.")
    except AITimeoutError:
        raise HTTPException(status_code=504, detail="AI request timed out.")
    except AIInvalidResponseError as e:
        raise HTTPException(status_code=422, detail=f"AI returned invalid output: {e.message}")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI provider error: {str(e)}")

    match_score = float(analysis_dict.get("match_score", 70.0))
    match_level = analysis_dict.get("match_level", "Moderate Match")

    ra = ResumeAnalysis(
        student_id=student_id,
        resume_id=resume.id,
        target_role=target_role.strip(),
        match_score=match_score,
        match_level=match_level,
        analysis_data=analysis_dict
    )
    db.add(ra)
    db.commit()
    db.refresh(ra)

    AuditService.log(
        db=db,
        action="RESUME_ROLE_ANALYSIS",
        user=current_user,
        resource="ResumeAnalysis",
        resource_id=str(ra.id),
        details={"target_role": target_role, "match_score": match_score}
    )

    data = {
        "analysis_id": ra.id,
        "target_role": ra.target_role,
        "match_score": ra.match_score,
        "match_level": ra.match_level,
        "analysis_data": ra.analysis_data,
        "created_at": ra.created_at.isoformat()
    }
    return APIResponse(success=True, message=f"Resume vs {target_role} analysis completed", data=data)


@router.get("/history/{student_id}", response_model=APIResponse)
def get_resume_analysis_history(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_student_access(student_id, current_user, db)
    
    analyses = db.query(ResumeAnalysis).filter(ResumeAnalysis.student_id == student_id).order_by(ResumeAnalysis.created_at.desc()).all()
    data = [
        {
            "id": a.id,
            "target_role": a.target_role,
            "match_score": a.match_score,
            "match_level": a.match_level,
            "analysis_data": a.analysis_data,
            "created_at": a.created_at.isoformat()
        }
        for a in analyses
    ]
    return APIResponse(success=True, data=data)
