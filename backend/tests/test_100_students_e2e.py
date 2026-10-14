import pytest
import asyncio
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.main import app
from backend.app.config.database import SessionLocal
from backend.app.models.models import (
    User, UserRole, College, Student, Assessment, AssessmentBatch, BatchStatus,
    AssessmentResult, AssessmentCategory, PsychometricResult, AIJob, AIJobItem,
    AIJobStatus, AIJobItemStatus, AIAnalysis, Report, ReportStatus, BatchStudent
)
from backend.app.ai.schemas import StudentAnalysisOutput
from backend.app.services.seed_data import seed_database
from backend.app.services.ai_job_service import AIJobService
from backend.app.ai.ai_service import ai_service
from backend.app.reports.pdf_generator import generate_student_pdf_report

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    seed_database(force=True)
    yield

def test_100_students_end_to_end_batch_workflow():
    """
    Comprehensive 100-student cohort pipeline test:
    1. 100 students in Batch 1
    2. Populate technical, verbal, aptitude assessment evaluations
    3. Populate psychometric results for 100 students
    4. Run AI Job with 97 successes and 3 simulated failures -> status PARTIAL
    5. Retry Failed -> only 3 retried -> status transitions to COMPLETED
    6. Generate 6-page reports for all 100 students
    7. Review, Approve, and Publish batch reports
    8. Verify TPO sees published reports and Student sees only their own report.
    """
    # 1. Login as Admin
    admin_res = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    assert admin_res.status_code == 200
    admin_token = admin_res.json()["data"]["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    db: Session = SessionLocal()
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.batch_code == "BATCH-2026-001").first()
    assert batch is not None
    batch_id = batch.id
    college_id = batch.college_id

    # 2. Verify 100 students exist in batch
    students = db.query(Student).join(BatchStudent).filter(BatchStudent.batch_id == batch_id).all()
    assert len(students) == 100
    tech_ass = db.query(Assessment).filter(Assessment.category == AssessmentCategory.TECHNICAL).first()
    assert tech_ass is not None

    # 3. Populate assessment evaluations for 100 students
    for st in students:
        db.add(AssessmentResult(
            student_id=st.id,
            assessment_id=tech_ass.id,
            batch_id=batch_id,
            total_questions=50,
            correct_count=40,
            score=40.0,
            max_score=50.0,
            percentage=80.0
        ))
        db.add(PsychometricResult(
            student_id=st.id, batch_id=batch_id,
            trait_scores={"Analytical Thinking": 85.0, "Teamwork": 78.0, "Learning Agility": 88.0, "Adaptability": 82.0}
        ))
    batch.is_scored = True
    db.commit()
    db.close()

    # 4. Create AI Job for 100 students (with background worker mock)
    with patch.object(ai_service.gemini_provider, 'is_configured', return_value=True), \
         patch.object(AIJobService, 'run_job_background', new_callable=AsyncMock):
        job_create_res = client.post(f"/api/v1/ai/batches/{batch_id}/jobs", headers=admin_headers)
        assert job_create_res.status_code == 200
        job_id = job_create_res.json()["data"]["job_id"]
        job_db_id = job_create_res.json()["data"]["id"]

    mock_analysis_out = StudentAnalysisOutput(
        executive_summary="Solid foundation in computer science and problem solving.",
        academic_standing="High Performer",
        key_strengths=["Algorithms", "Data Structures"],
        critical_development_areas=["System Design"],
        learning_agility_assessment="High capacity for absorbing new engineering concepts.",
        recommended_focus_areas=["Full Stack Architecture"]
    )

    # 5. Simulate execution where 97 succeed and 3 fail
    db = SessionLocal()
    job = db.query(AIJob).filter(AIJob.id == job_db_id).first()
    items = db.query(AIJobItem).filter(AIJobItem.job_id == job.id).all()
    assert len(items) == 100

    for idx, item in enumerate(items):
        if idx < 97:
            item.status = AIJobItemStatus.SUCCESS
            job.completed_students += 1
            # Add AIAnalysis record
            db.add(AIAnalysis(
                student_id=item.student_id,
                batch_id=batch_id,
                college_id=college_id,
                analysis_type="career_and_skill_gap",
                structured_output={"ai_synthesis": mock_analysis_out.model_dump(), "target_roles": []}
            ))
        else:
            item.status = AIJobItemStatus.FAILED
            item.error_message = "Simulated temporary timeout"
            job.failed_students += 1

    job.status = AIJobStatus.PARTIAL
    job.remaining_students = 0
    job.progress_percent = 97.0
    db.commit()
    db.close()

    # Poll status: should be PARTIAL
    poll_res = client.get(f"/api/v1/ai/jobs/{job_id}", headers=admin_headers)
    assert poll_res.status_code == 200
    assert poll_res.json()["data"]["status"] == "PARTIAL"
    assert poll_res.json()["data"]["completed"] == 97
    assert poll_res.json()["data"]["failed"] == 3

    # 6. Click 'Retry Failed' -> only 3 retried
    with patch.object(AIJobService, 'run_job_background', new_callable=AsyncMock):
        retry_res = client.post(f"/api/v1/ai/jobs/{job_id}/retry-failed", headers=admin_headers)
        assert retry_res.status_code == 200
        assert retry_res.json()["data"]["retried_count"] == 3

    # Simulate success for the 3 retried items
    db = SessionLocal()
    job = db.query(AIJob).filter(AIJob.id == job_db_id).first()
    failed_items = db.query(AIJobItem).filter(AIJobItem.job_id == job.id, AIJobItem.status == AIJobItemStatus.RETRYING).all()
    assert len(failed_items) == 3
    for it in failed_items:
        it.status = AIJobItemStatus.SUCCESS
        job.completed_students += 1
        db.add(AIAnalysis(
            student_id=it.student_id,
            batch_id=batch_id,
            college_id=college_id,
            analysis_type="career_and_skill_gap",
            structured_output={"ai_synthesis": mock_analysis_out.model_dump(), "target_roles": []}
        ))
    job.failed_students = 0
    job.status = AIJobStatus.COMPLETED
    job.progress_percent = 100.0
    batch_obj = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if batch_obj:
        batch_obj.is_ai_analyzed = True
        batch_obj.status = BatchStatus.AI_ANALYZED
    db.commit()
    db.close()

    # 7. Generate 6-Page Reports for 100 Students
    gen_res = client.post(f"/api/v1/batches/{batch_id}/reports/generate", headers=admin_headers)
    assert gen_res.status_code == 200
    assert gen_res.json()["data"]["generated_count"] == 100

    # 8. Approve and Publish
    app_res = client.post(f"/api/v1/batches/{batch_id}/reports/bulk-approve", headers=admin_headers)
    assert app_res.status_code == 200

    pub_res = client.post(f"/api/v1/batches/{batch_id}/reports/publish", headers=admin_headers)
    assert pub_res.status_code == 200

    # 9. TPO Portal Verification (College 1 TPO sees all 100 published reports)
    tpo_res = client.post("/api/v1/auth/login", json={"username_or_email": "tpo_col001", "password": "Tpo@123"})
    assert tpo_res.status_code == 200
    tpo_token = tpo_res.json()["data"]["access_token"]
    tpo_headers = {"Authorization": f"Bearer {tpo_token}"}

    tpo_rep_res = client.get("/api/v1/reports", headers=tpo_headers)
    assert tpo_rep_res.status_code == 200
    assert len(tpo_rep_res.json()["data"]["reports"]) == 100

    # 10. Student Portal Verification (Student 1 sees only their own report)
    stu_res = client.post("/api/v1/auth/login", json={"username_or_email": "1ab23cs001", "password": "1AB23CS001"})
    assert stu_res.status_code == 200
    stu_token = stu_res.json()["data"]["access_token"]
    stu_headers = {"Authorization": f"Bearer {stu_token}"}

    stu_rep_res = client.get("/api/v1/reports/my-report", headers=stu_headers)
    assert stu_rep_res.status_code == 200
    assert stu_rep_res.json()["data"]["usn"] == "1AB23CS001"
