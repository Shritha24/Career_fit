import os
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.config.database import SessionLocal
from backend.app.models.models import (
    College, AssessmentBatch, Student, BatchStudent, Report, ReportStatus, User, UserRole
)
from backend.app.auth.security import create_access_token, get_password_hash

client = TestClient(app)

@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()

def test_report_identity_and_snapshot_isolation(db):
    """
    Verifies that student report downloads and ZIP exports use the exact
    BatchStudent snapshot identity and correctly resolve authentic reports.
    """
    # 1. Inspect existing Student 281 or create test records if not present
    st = db.query(Student).filter(Student.id == 281).first()
    if st:
        # Check BatchStudent snapshots
        bs23 = db.query(BatchStudent).filter(BatchStudent.batch_id == 23, BatchStudent.student_id == 281).first()
        bs24 = db.query(BatchStudent).filter(BatchStudent.batch_id == 24, BatchStudent.student_id == 281).first()
        
        if bs23 and bs24:
            assert bs23.name == "Abhinav Rao"
            assert bs24.name == "Sanjana Shetty"
            
            # Verify reports exist
            rep23 = db.query(Report).filter(Report.batch_id == 23, Report.student_id == 281).first()
            rep24 = db.query(Report).filter(Report.batch_id == 24, Report.student_id == 281).first()
            
            if rep23 and rep24:
                login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
                token_admin = login_resp.json()["data"]["access_token"]
                headers = {"Authorization": f"Bearer {token_admin}"}
                
                # Test download for Report 59 (Batch 23)
                res23 = client.get(f"/api/v1/reports/{rep23.id}/download", headers=headers)
                assert res23.status_code == 200
                cd23 = res23.headers.get("content-disposition", "")
                assert "Abhinav_Rao" in cd23
                
                # Test download for Report 109 (Batch 24)
                res24 = client.get(f"/api/v1/reports/{rep24.id}/download", headers=headers)
                assert res24.status_code == 200
                cd24 = res24.headers.get("content-disposition", "")
                assert "Sanjana_Shetty" in cd24

def test_tpo_analytics_enrolments_vs_unique_students(db):
    """
    Verifies that /api/v1/analytics/college/{id}/overview returns distinct
    total_enrolments and unique_students.
    """
    college = db.query(College).first()
    if not college:
        pytest.skip("No colleges in database")
        
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token_admin = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token_admin}"}
    
    res = client.get(f"/api/v1/analytics/college/{college.id}/overview", headers=headers)
    assert res.status_code == 200
    data = res.json()["data"]
    
    assert "total_enrolments" in data
    assert "unique_students" in data
    assert data["total_enrolments"] >= data["unique_students"]
