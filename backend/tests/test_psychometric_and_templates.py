import io
import pytest
import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.main import app
from backend.app.config.database import Base, engine, get_db
from backend.app.models.models import (
    User, UserRole, College, Student, BatchStudent, AssessmentBatch,
    Assessment, AssessmentCategory, Question, StudentResponse, AssessmentResult,
    PsychometricResult, PsychometricResponse, PsychometricQuestion, PsychometricAssessment
)
from backend.app.auth.security import hash_password, create_access_token
from backend.app.services.psychometric_engine import TRAITS_LIST

client = TestClient(app)

@pytest.fixture(scope="module")
def setup_db():
    Base.metadata.create_all(bind=engine)
    db = next(get_db())
    
    # Create test admin
    admin = db.query(User).filter(User.email == "test_psy_admin@genesis.com").first()
    if not admin:
        admin = User(
            email="test_psy_admin@genesis.com",
            username="test_psy_admin",
            hashed_password=hash_password("AdminPass123!"),
            full_name="Psychometric Test Admin",
            role=UserRole.ADMIN,
            is_active=True
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        
    token = create_access_token({"sub": admin.email, "role": admin.role.value, "user_id": admin.id, "id": admin.id})
    headers = {"Authorization": f"Bearer {token}"}
    
    # Create test college & batch
    college = db.query(College).filter(College.code == "PSY_COLLEGE").first()
    if not college:
        college = College(name="Psychometric Test College", code="PSY_COLLEGE", academic_year="2025-2026")
        db.add(college)
        db.commit()
        db.refresh(college)
        
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.batch_code == "BATCH-PSY-001").first()
    if not batch:
        batch = AssessmentBatch(
            college_id=college.id,
            batch_code="BATCH-PSY-001",
            name="Psychometric Batch Test",
            assessment_date="2026-10-01"
        )
        db.add(batch)
        db.commit()
        db.refresh(batch)

    # Seed 3 students
    students = []
    for i in range(1, 4):
        usn = f"1PSY21CS{i:03d}"
        st = db.query(Student).filter(Student.usn == usn).first()
        if not st:
            st = Student(
                college_id=college.id,
                student_code=f"PSY-STU-{i}",
                usn=usn,
                name=f"Psy Student {i}",
                email=f"psy{i}@college.edu",
                department="Computer Science",
                semester=6,
                section="A"
            )
            db.add(st)
            db.commit()
            db.refresh(st)
        students.append(st)
        
        # Link BatchStudent
        bs = db.query(BatchStudent).filter(BatchStudent.batch_id == batch.id, BatchStudent.student_id == st.id).first()
        if not bs:
            db.add(BatchStudent(batch_id=batch.id, student_id=st.id, status="ACTIVE"))
            db.commit()
            
    yield {"headers": headers, "college": college, "batch": batch, "students": students}

def test_template_downloads(setup_db):
    headers = setup_db["headers"]
    templates = [
        "student_master_template.csv",
        "student_master_template.xlsx",
        "student_master_sample.csv",
        "assessment_question_template.csv",
        "assessment_question_sample.csv",
        "answer_key_template.csv",
        "answer_key_sample.csv",
        "student_response_template.csv",
        "student_response_sample.csv",
        "psychometric_response_template.csv",
        "psychometric_response_template.xlsx",
        "psychometric_response_sample.csv",
        "psychometric_question_template.csv",
        "psychometric_question_sample.csv",
        "psychometric_mapping_template.csv",
        "psychometric_mapping_sample.csv"
    ]
    for tpl in templates:
        res = client.get(f"/api/v1/admin/templates/download/{tpl}", headers=headers)
        if res.status_code == 404:
            res = client.get(f"/admin/templates/download/{tpl}", headers=headers)
        assert res.status_code == 200, f"Template {tpl} returned {res.status_code}"
        assert len(res.content) > 0, f"Template {tpl} is empty"

def test_psychometric_trait_matrix_upload(setup_db):
    headers = setup_db["headers"]
    batch = setup_db["batch"]
    students = setup_db["students"]
    
    # Construct Format C (13 canonical traits matrix)
    data = []
    for st in students:
        row = {"USN": st.usn, "Student Name": st.name}
        for idx, trait in enumerate(TRAITS_LIST):
            row[trait] = 70.0 + (idx * 2)
        data.append(row)
        
    df = pd.DataFrame(data)
    csv_bytes = df.to_csv(index=False).encode('utf-8')
    
    files = {"file": ("psychometric_matrix.csv", io.BytesIO(csv_bytes), "text/csv")}
    res = client.post(f"/api/v1/batches/{batch.id}/psychometric/upload", headers=headers, files=files)
    if res.status_code == 404:
        res = client.post(f"/batches/{batch.id}/psychometric/upload", headers=headers, files=files)
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["format_type"] == "TRAIT_MATRIX"
    assert data["matched_students_count"] == 3
    assert data["processed_count"] == 3

def test_psychometric_results_retrieval(setup_db):
    headers = setup_db["headers"]
    batch = setup_db["batch"]
    
    res = client.get(f"/api/v1/batches/{batch.id}/psychometric/results", headers=headers)
    if res.status_code == 404:
        res = client.get(f"/batches/{batch.id}/psychometric/results", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["total_students"] == 3
    assert data["scored_count"] == 3
    assert len(data["traits_list"]) == 13
    
    # Check each student has all 13 canonical traits scored
    for st in data["students"]:
        assert st["is_scored"] is True
        assert len(st["trait_scores"]) == 13
        assert len(st["dominant_traits"]) == 4
        assert len(st["development_traits"]) == 3
        assert "pronounced strengths" in st["behavioural_summary"]

def test_psychometric_status_endpoint(setup_db):
    headers = setup_db["headers"]
    batch = setup_db["batch"]
    
    res = client.get(f"/api/v1/batches/{batch.id}/psychometric/status", headers=headers)
    if res.status_code == 404:
        res = client.get(f"/batches/{batch.id}/psychometric/status", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["status"] == "SCORED"
    assert data["total_students"] == 3
    assert data["scored_count"] == 3
