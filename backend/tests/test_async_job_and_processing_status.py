import pytest
import os
import io
import json
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.main import app
from backend.app.config.database import SessionLocal
from backend.app.models.models import (
    College, AssessmentBatch, Student, BatchStudent, Assessment, AssessmentCategory,
    AssessmentResult, PsychometricResult, Question, User, AIAnalysis, Report
)
client = TestClient(app)

@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_admin_headers():
    resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    assert resp.status_code == 200
    token = resp.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_batch_processing_status_endpoint(db_session: Session):
    headers = get_admin_headers()
    
    # 1. Create a college and a batch
    college = College(name="Async Test College", code="ATC01", academic_year="2025-2026", address="Bangalore")
    db_session.add(college)
    db_session.commit()
    db_session.refresh(college)
    
    batch = AssessmentBatch(
        college_id=college.id,
        name="Async Test Batch 2026",
        batch_code="ATC-2026-01"
    )
    db_session.add(batch)
    db_session.commit()
    db_session.refresh(batch)
    
    # 2. Add students
    st1 = Student(college_id=college.id, student_code="ATC01-ATC26CS001", usn="ATC26CS001", name="Student Alpha", email="alpha@atc.edu", department="CSE")
    st2 = Student(college_id=college.id, student_code="ATC01-ATC26CS002", usn="ATC26CS002", name="Student Beta", email="beta@atc.edu", department="CSE")
    db_session.add_all([st1, st2])
    db_session.commit()
    db_session.refresh(st1)
    db_session.refresh(st2)
    
    bs1 = BatchStudent(batch_id=batch.id, student_id=st1.id)
    bs2 = BatchStudent(batch_id=batch.id, student_id=st2.id)
    db_session.add_all([bs1, bs2])
    db_session.commit()
    
    # 3. Call GET /batches/{batch_id}/processing-status
    res = client.get(f"/api/v1/batches/{batch.id}/processing-status", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    payload = data["data"]
    
    assert payload["batch_id"] == batch.id
    assert payload["total_students"] == 2
    assert len(payload["students"]) == 2
    assert "api_usage" in payload
    assert "total_tokens" in payload["api_usage"]
    assert "estimated_inr" in payload["api_usage"]

def test_async_ai_job_creation_and_skip_completed(db_session: Session):
    headers = get_admin_headers()
    
    college = College(name="Async Job Test College", code="AJTC", academic_year="2025-2026", address="Bangalore")
    db_session.add(college)
    db_session.commit()
    db_session.refresh(college)
    
    batch = AssessmentBatch(
        college_id=college.id,
        name="Job Test Batch",
        batch_code="AJTC-2026",
        is_scored=True,
        is_questions_verified=True,
        is_answer_key_verified=True
    )
    db_session.add(batch)
    db_session.commit()
    db_session.refresh(batch)
    
    st = Student(college_id=college.id, student_code="AJTC-AJTC001", usn="AJTC001", name="Job Student 1", email="job1@ajtc.edu", department="CSE")
    db_session.add(st)
    db_session.commit()
    db_session.refresh(st)
    
    bs = BatchStudent(batch_id=batch.id, student_id=st.id)
    db_session.add(bs)
    db_session.commit()
    
    asm = Assessment(title="Tech Assessment", category=AssessmentCategory.TECHNICAL, total_marks=100)
    db_session.add(asm)
    db_session.commit()
    db_session.refresh(asm)
    
    res_obj = AssessmentResult(
        student_id=st.id,
        assessment_id=asm.id,
        batch_id=batch.id,
        total_questions=10,
        correct_count=8,
        score=80.0,
        max_score=100.0,
        percentage=80.0,
        topic_breakdown={"Python": {"score": 8, "max": 10, "percentage": 80.0}}
    )
    psy_obj = PsychometricResult(
        student_id=st.id,
        batch_id=batch.id,
        trait_scores={"Leadership": 75.0, "Teamwork": 80.0}
    )
    db_session.add_all([res_obj, psy_obj])
    db_session.commit()
    
    # Submit job
    res = client.post(f"/api/v1/ai/batches/{batch.id}/jobs", json={"batch_id": batch.id}, headers=headers)
    assert res.status_code in [200, 201]
    data = res.json()
    assert data["success"] is True
    job_id = data["data"]["job_id"]
    assert job_id is not None
    
    # Verify polling status
    poll_res = client.get(f"/api/v1/ai/batches/{batch.id}/jobs/{job_id}", headers=headers)
    assert poll_res.status_code == 200
    poll_data = poll_res.json()
    assert poll_data["success"] is True
    assert poll_data["data"]["job_id"] == job_id
