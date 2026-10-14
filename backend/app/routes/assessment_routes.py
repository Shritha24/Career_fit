from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from backend.app.config.database import get_db
from backend.app.models.models import (
    Assessment, AssessmentCategory, Question, StudentResponse,
    AssessmentResult, Student, User, UserRole
)
from backend.app.schemas.schemas import (
    AssessmentCreate, AssessmentOut, QuestionCreate,
    AssessmentSubmission, AssessmentResultOut, APIResponse
)
from backend.app.auth.security import (
    get_current_user, require_admin, require_student, verify_student_access
)
from backend.app.services.assessment_engine import AssessmentScoringEngine
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="/assessments", tags=["Assessments"])

@router.post("", response_model=APIResponse)
@router.post("/", response_model=APIResponse, include_in_schema=False)
def create_assessment(
    ass_in: AssessmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    assessment = Assessment(
        title=ass_in.title.strip(),
        description=ass_in.description,
        category=ass_in.category,
        total_marks=ass_in.total_marks,
        duration_minutes=ass_in.duration_minutes,
        college_id=ass_in.college_id,
        is_active=True
    )
    db.add(assessment)
    db.flush()

    if ass_in.questions:
        for q in ass_in.questions:
            q_obj = Question(
                assessment_id=assessment.id,
                section=q.section,
                topic=q.topic,
                question_text=q.question_text,
                options=[opt.dict() for opt in q.options],
                correct_answer=q.correct_answer.strip().upper(),
                marks=q.marks,
                explanation=q.explanation
            )
            db.add(q_obj)

    db.commit()
    db.refresh(assessment)

    AuditService.log(
        db=db,
        action="ASSESSMENT_CREATED",
        user=admin,
        resource="Assessment",
        resource_id=str(assessment.id),
        details={"title": assessment.title, "category": assessment.category.value}
    )

    return APIResponse(success=True, message="Assessment created successfully", data={"id": assessment.id, "title": assessment.title})

@router.get("", response_model=APIResponse)
@router.get("/", response_model=APIResponse, include_in_schema=False)
def list_assessments(
    category: Optional[AssessmentCategory] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Assessment).filter(Assessment.is_active == True)
    if category:
        query = query.filter(Assessment.category == category)
    
    # If student or TPO, filter by their college or global (college_id is None)
    if current_user.role in [UserRole.TPO, UserRole.STUDENT]:
        query = query.filter(
            (Assessment.college_id == None) | (Assessment.college_id == current_user.college_id)
        )

    assessments = query.order_by(Assessment.created_at.desc()).all()
    data = []
    for a in assessments:
        q_count = db.query(Question).filter(Question.assessment_id == a.id).count()
        data.append({
            "id": a.id,
            "title": a.title,
            "description": a.description,
            "category": a.category.value,
            "total_marks": a.total_marks,
            "duration_minutes": a.duration_minutes,
            "question_count": q_count,
            "created_at": a.created_at.isoformat()
        })
    return APIResponse(success=True, data=data)

@router.get("/{assessment_id}", response_model=APIResponse)
def get_assessment(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    questions = db.query(Question).filter(Question.assessment_id == assessment_id).all()
    q_data = []
    for q in questions:
        item = {
            "id": q.id,
            "assessment_id": q.assessment_id,
            "section": q.section,
            "topic": q.topic,
            "question_text": q.question_text,
            "options": q.options,
            "marks": q.marks
        }
        # Hide correct answers from student during test taking
        if current_user.role == UserRole.ADMIN:
            item["correct_answer"] = q.correct_answer
            item["explanation"] = q.explanation
        q_data.append(item)

    data = {
        "id": assessment.id,
        "title": assessment.title,
        "description": assessment.description,
        "category": assessment.category.value,
        "total_marks": assessment.total_marks,
        "duration_minutes": assessment.duration_minutes,
        "questions": q_data
    }
    return APIResponse(success=True, data=data)

@router.post("/submit", response_model=APIResponse)
def submit_assessment(
    submission: AssessmentSubmission,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_student_access(submission.student_id, current_user, db)

    sub_dicts = [
        {"question_id": a.question_id, "selected_answer": a.selected_answer}
        for a in submission.answers
    ]

    try:
        result = AssessmentScoringEngine.calculate_assessment_score(
            db=db,
            student_id=submission.student_id,
            assessment_id=submission.assessment_id,
            submissions=sub_dicts
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Scoring error: {str(e)}")

    AuditService.log(
        db=db,
        action="ASSESSMENT_SUBMITTED",
        user=current_user,
        resource="Assessment",
        resource_id=str(submission.assessment_id),
        details={"student_id": submission.student_id, "score": result.score, "percentage": result.percentage}
    )

    data = {
        "id": result.id,
        "student_id": result.student_id,
        "assessment_id": result.assessment_id,
        "total_questions": result.total_questions,
        "correct_count": result.correct_count,
        "incorrect_count": result.incorrect_count,
        "unattempted_count": result.unattempted_count,
        "score": result.score,
        "max_score": result.max_score,
        "percentage": result.percentage,
        "section_breakdown": result.section_breakdown,
        "topic_breakdown": result.topic_breakdown,
        "created_at": result.created_at.isoformat()
    }
    return APIResponse(success=True, message="Assessment submitted and scored deterministically", data=data)
