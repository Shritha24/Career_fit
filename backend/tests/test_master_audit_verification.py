import os
import io
import pandas as pd
import pytest
from pypdf import PdfReader
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.config.database import SessionLocal
from backend.app.models.models import (
    Student, User, UserRole, College, AssessmentBatch, BatchStudent
)
from backend.app.services.career_library import CAREER_ROLES_CATALOG, CareerLibraryService
from backend.app.reports.pdf_generator import generate_student_pdf_report
from backend.app.services.psychometric_import_service import TRAIT_COLUMNS

client = TestClient(app)

@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()

def test_page_1_diagnostic_evaluation_note_heading(tmp_path):
    """
    Verifies that Page 1 of the PDF report contains 'Genesis Career Diagnostic Evaluation Note'.
    """
    out_pdf = str(tmp_path / "test_report_eval_note.pdf")
    student_data = {
        "name": "Audit Test Student",
        "usn": "1YT21CS999",
        "college": "Test Engineering Institute",
        "department": "Computer Science & Engineering",
        "batch": "2021-2025",
        "assessment_date": "October 2026"
    }
    scores_data = {
        "technical_score": 15.0, "technical_max": 20.0, "technical": 75.0,
        "verbal_score": 16.0, "verbal_max": 20.0, "verbal": 80.0,
        "aptitude_score": 14.0, "aptitude_max": 20.0, "aptitude": 70.0,
        "overall_percentage": 75.0
    }
    psychometric_data = {
        "trait_scores": {t: 75.0 for t in TRAIT_COLUMNS},
        "dominant_traits": ["Communication", "Leadership", "Teamwork", "Problem Solving"],
        "development_traits": ["Work Style", "Risk Orientation", "Time Management"],
        "behavioural_summary": "Demonstrates high professional acumen."
    }

    pdf_path = generate_student_pdf_report(
        student_data=student_data,
        scores_data=scores_data,
        psychometric_data=psychometric_data,
        output_path=out_pdf
    )

    assert os.path.exists(pdf_path)
    reader = PdfReader(pdf_path)
    assert len(reader.pages) == 6, f"Expected exactly 6 pages, got {len(reader.pages)}"

    page1_text = reader.pages[0].extract_text()
    normalized_page1 = " ".join(page1_text.split())

    # Assert exactly the required heading
    assert "Genesis Career Diagnostic Evaluation Note" in normalized_page1
    assert "Dean's Diagnostic Evaluation Note" not in normalized_page1

def test_career_library_250_plus_roles_catalog():
    """
    Verifies that the Career Library contains 250+ distinct, structured roles across 12+ domains.
    """
    assert len(CAREER_ROLES_CATALOG) >= 250, f"Expected >= 250 roles, got {len(CAREER_ROLES_CATALOG)}"

    # Check unique role codes and titles
    codes = set()
    domains = set()
    for role in CAREER_ROLES_CATALOG:
        assert "role_code" in role and role["role_code"], "Each role must have a non-empty role_code"
        assert "title" in role and role["title"], "Each role must have a non-empty title"
        assert "domain" in role and role["domain"], "Each role must have a non-empty domain"
        assert "required_skills" in role and isinstance(role["required_skills"], list)
        assert "psychometric_traits" in role and isinstance(role["psychometric_traits"], list)

        codes.add(role["role_code"])
        domains.add(role["domain"])

    assert len(codes) >= 250, "Role codes must be unique"
    assert len(domains) >= 12, f"Expected >= 12 domains, got {len(domains)}"

def test_student_profile_update_endpoint(db):
    """
    Verifies that PUT /api/v1/students/{student_id} correctly updates student metadata.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    assert login_resp.status_code == 200
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    stu = db.query(Student).first()
    assert stu is not None

    orig_name = stu.name
    updated_name = f"{orig_name} Verified"
    
    update_res = client.put(f"/api/v1/students/{stu.id}", json={
        "name": updated_name,
        "section": "B",
        "semester": 7
    }, headers=headers)
    assert update_res.status_code == 200
    data = update_res.json()["data"]
    assert data["name"] == updated_name
    assert data["section"] == "B"
    assert data["semester"] == 7

    # Restore original name
    client.put(f"/api/v1/students/{stu.id}", json={
        "name": orig_name,
        "section": "A",
        "semester": 6
    }, headers=headers)

def test_student_credentials_export_formula_protection(db):
    """
    Verifies that the credentials export CSV endpoints apply formula injection protection.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    assert login_resp.status_code == 200
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    batch = db.query(AssessmentBatch).first()
    assert batch is not None

    res = client.get(f"/api/v1/batches/{batch.id}/students/credentials/export", headers=headers)
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/csv")
    csv_text = res.text
    assert "USN" in csv_text
    assert "Student Name" in csv_text
    assert "Username / Login ID" in csv_text

    # No formula execution vulnerability in cell data
    for line in csv_text.splitlines()[1:]:
        parts = line.split(",")
        for cell in parts:
            clean_cell = cell.strip('"')
            if clean_cell:
                assert not clean_cell.startswith("="), f"Formula injection detected: {cell}"
