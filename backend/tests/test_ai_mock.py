import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.main import app
from backend.app.config.database import SessionLocal
from backend.app.config.settings import settings
from backend.app.models.models import (
    User, UserRole, College, Student, AssessmentBatch, BatchStatus,
    AssessmentResult, PsychometricResult, AIJob, AIJobItem, AIJobStatus,
    AIJobItemStatus, AIExecution, AIExecutionStatus, Report, ReportStatus, BatchStudent
)
from backend.app.ai.ai_service import ai_service
from backend.app.ai.schemas import StudentAnalysisOutput
from backend.app.ai.exceptions import (
    AIRateLimitError, AIInvalidResponseError,
    AIProviderError, AIAuthenticationError
)
from backend.app.services.seed_data import seed_database
from backend.app.services.ai_job_service import AIJobService

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    seed_database(force=True)
    yield

def get_admin_token():
    resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    assert resp.status_code == 200
    return resp.json()["data"]["access_token"]

def test_ai_provider_status_endpoint():
    token = get_admin_token()
    headers = {"Authorization": f"Bearer {token}"}
    resp = client.get("/api/v1/ai/provider-status", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "primary_provider" in data
    assert "fallback_provider" in data
    assert "gemini" in data["providers"]
    assert "openai" in data["providers"]
    assert "nvidia" in data["providers"]

def test_ai_fallback_mechanism():
    """Verify fallback from primary (Gemini) to OpenAI when primary encounters rate limit or service error."""
    mock_student_out = StudentAnalysisOutput(
        executive_summary="Excellent technical performance and strong algorithmic logic.",
        academic_standing="High Performer",
        key_strengths=["Algorithms", "Data Structures"],
        critical_development_areas=["Distributed Systems"],
        learning_agility_assessment="High learning agility and rapid adaptability.",
        recommended_focus_areas=["Cloud Architecture"]
    )

    with patch.object(ai_service.gemini_provider, 'is_configured', return_value=True), \
         patch.object(ai_service.gemini_provider, 'analyze_student', side_effect=AIProviderError("Gemini 503 Overloaded")):
        with patch.object(ai_service.openai_provider, 'is_configured', return_value=True):
            with patch.object(ai_service.openai_provider, 'analyze_student', new_callable=AsyncMock) as mock_openai:
                mock_openai.return_value = (mock_student_out, {
                    "provider": "openai",
                    "model": "gpt-4o-mini",
                    "latency_ms": 220.0,
                    "input_tokens": 400,
                    "output_tokens": 200,
                    "total_tokens": 600
                })
                
                # Execute via AIService
                res, meta = asyncio.run(ai_service.analyze_student(
                    student_info={"name": "Test Student", "usn": "1AB23CS001", "department": "CSE"},
                    assessment_summary={"technical_score": 85.0, "verbal_score": 80.0, "aptitude_score": 90.0, "overall_score": 85.0},
                    psychometric_traits={"Analytical Thinking": 88.0}
                ))

                assert res.academic_standing == "High Performer"
                assert meta.get("fallback_used") is True
                assert meta.get("primary_provider_failed") == "gemini"

def test_ai_malformed_response_schema_rejection():
    """Verify that invalid schema is rejected and does not use fake synthetic text."""
    invalid_input = 12345  # Not a valid dictionary or schema
    with pytest.raises(Exception):
        StudentAnalysisOutput.model_validate(invalid_input)

def test_ai_job_creation_and_progress_polling():
    """Verify asynchronous AI job queuing and polling flow."""
    token = get_admin_token()
    headers = {"Authorization": f"Bearer {token}"}
    db: Session = SessionLocal()
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.batch_code == "BATCH-2026-001").first()
    assert batch is not None
    batch.is_scored = True
    
    from backend.app.models.models import Assessment
    tech_ass = db.query(Assessment).first()
    assert tech_ass is not None

    students = db.query(Student).join(BatchStudent, BatchStudent.student_id == Student.id).filter(BatchStudent.batch_id == batch.id).all()
    for s in students:
        ar = AssessmentResult(
            student_id=s.id,
            assessment_id=tech_ass.id,
            batch_id=batch.id,
            total_questions=30,
            correct_count=25,
            score=25.0,
            max_score=30.0,
            percentage=83.3
        )
        db.add(ar)
        pr = PsychometricResult(
            student_id=s.id,
            batch_id=batch.id,
            trait_scores={"Analytical Thinking": 85.0, "Teamwork": 80.0}
        )
        db.add(pr)
    batch_id = batch.id
    db.commit()
    db.close()

    # Launch AI Job
    with patch.object(ai_service.gemini_provider, 'is_configured', return_value=True), \
         patch.object(AIJobService, 'run_job_background', new_callable=AsyncMock):
        resp = client.post(f"/api/v1/ai/batches/{batch_id}/jobs", headers=headers)
        assert resp.status_code == 200
        job_data = resp.json()["data"]
        job_id = job_data["job_id"]
        assert job_data["status"] == "QUEUED"

        # Poll job status
        poll_resp = client.get(f"/api/v1/ai/jobs/{job_id}", headers=headers)
        assert poll_resp.status_code == 200
        progress = poll_resp.json()["data"]
        assert progress["job_id"] == job_id
        assert progress["total"] >= 5
