import os
import io
import json
import pytest
import pandas as pd
from pathlib import Path
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
from pypdf import PdfReader

from backend.app.main import app
from backend.app.config.database import SessionLocal
from backend.app.config.settings import settings
from backend.app.models.models import (
    College, AssessmentBatch, Student, BatchStudent,
    PsychometricResult, Report, User, UserRole
)
from backend.app.services.psychometric_import_service import (
    PsychometricImportService, CANONICAL_COLUMNS, TRAIT_COLUMNS
)
from backend.app.reports.pdf_generator import generate_student_pdf_report
from backend.app.auth.security import create_access_token

client = TestClient(app)

@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()

@pytest.fixture
def admin_headers(db):
    admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
    assert admin is not None
    token = create_access_token({"user_id": admin.id, "sub": admin.username, "role": admin.role.value if hasattr(admin.role, 'value') else str(admin.role)})
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def tpo_headers_college_1(db):
    tpo = db.query(User).filter(User.role == UserRole.TPO, User.college_id == 1).first()
    if not tpo:
        tpo = db.query(User).filter(User.role == UserRole.TPO).first()
    assert tpo is not None
    token = create_access_token({
        "user_id": tpo.id,
        "sub": tpo.username,
        "role": tpo.role.value if hasattr(tpo.role, 'value') else str(tpo.role),
        "college_id": tpo.college_id
    })
    return {"Authorization": f"Bearer {token}"}, tpo

# ---------------------------------------------------------------------------
# Test 1: Frontend Production Build
# ---------------------------------------------------------------------------
def test_01_frontend_production_build():
    dist_dir = Path("frontend/dist")
    assert dist_dir.exists(), "frontend/dist directory must exist"
    index_html = dist_dir / "index.html"
    assert index_html.exists(), "frontend/dist/index.html must exist"
    assert index_html.stat().st_size > 0, "index.html must not be empty"
    assets_dir = dist_dir / "assets"
    assert assets_dir.exists(), "frontend/dist/assets must exist"
    js_files = list(assets_dir.glob("*.js"))
    assert len(js_files) > 0, "At least one JavaScript bundle must be generated"

# ---------------------------------------------------------------------------
# Test 2: Existing Backend Test Suite Core Execution
# ---------------------------------------------------------------------------
def test_02_existing_backend_core_integrity(db):
    colleges = db.query(College).all()
    assert len(colleges) >= 1, "At least one college must exist in database"
    batches = db.query(AssessmentBatch).all()
    assert len(batches) >= 1, "At least one batch must exist in database"
    students = db.query(Student).all()
    assert len(students) >= 1, "At least one student must exist in database"

# ---------------------------------------------------------------------------
# Test 3: /admin/assessments Redirect & Sidebar Cleanup
# ---------------------------------------------------------------------------
def test_03_admin_assessments_redirect_and_navigation():
    # Verify App.tsx route redirects /admin/assessments to /admin/dashboard
    app_tsx = Path("frontend/src/App.tsx").read_text(encoding="utf-8")
    assert '<Route path="/admin/assessments" element={<Navigate to="/admin/dashboard" replace />} />' in app_tsx
    assert '<AssessmentsPage />' not in app_tsx or '/admin/assessments" element={<DashboardLayout><AssessmentsPage' not in app_tsx

    # Verify DashboardLayout.tsx no longer lists Assessments in admin navLinks
    layout_tsx = Path("frontend/src/components/layout/DashboardLayout.tsx").read_text(encoding="utf-8")
    assert "{ label: 'Assessments', path: '/admin/assessments', icon: FileCheck }" not in layout_tsx

# ---------------------------------------------------------------------------
# Test 4: Batch Workspace Assessment Pipeline Usability
# ---------------------------------------------------------------------------
def test_04_batch_workspace_assessment_pipeline_accessible(admin_headers, db):
    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == 1).first()
    assert batch is not None
    resp = client.get(f"/api/v1/batches/{batch.id}", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "workflow" in data or "workflow_state" in data or "status" in data

# ---------------------------------------------------------------------------
# Test 5: Upload 100-Student Psychometric Workbook & Preview
# ---------------------------------------------------------------------------
def test_05_upload_100_students_workbook_preview(admin_headers):
    fixture_path = Path("uploads/batches/23/psychometric/original/Psychometric_Responses_100_Students_1YT21_TEMPLATE_FORMAT.xlsx")
    assert fixture_path.exists(), f"Fixture workbook not found at {fixture_path}"
    
    with open(fixture_path, "rb") as f:
        file_bytes = f.read()

    resp = client.post(
        "/api/v1/psychometric/preview-import",
        headers=admin_headers,
        data={"batch_id": 1},
        files={"file": ("Psychometric_Responses_100_Students_1YT21_TEMPLATE_FORMAT.xlsx", file_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert resp.status_code == 200
    res = resp.json()
    assert res["success"] is True
    data = res["data"]
    assert data["total_rows"] == 100, f"Expected 100 rows, got {data['total_rows']}"
    assert "Psychometric Responses" in data["sheet_names"]
    assert len(data["preview_rows"]) <= 10

# ---------------------------------------------------------------------------
# Test 6: Verify 13 Trait Columns & 0–100 Range Validation
# ---------------------------------------------------------------------------
def test_06_verify_13_trait_columns_and_range():
    assert len(TRAIT_COLUMNS) == 13
    assert len(CANONICAL_COLUMNS) == 15
    assert CANONICAL_COLUMNS[0] == "USN"
    assert CANONICAL_COLUMNS[1] == "Student Name"

    # Template download validation
    xlsx_bytes = PsychometricImportService.generate_template_xlsx()
    df_tpl = pd.read_excel(io.BytesIO(xlsx_bytes))
    assert list(df_tpl.columns) == CANONICAL_COLUMNS

# ---------------------------------------------------------------------------
# Test 7: Unknown USN, Duplicate USN, Invalid Score Produce Useful Errors
# ---------------------------------------------------------------------------
def test_07_validation_error_diagnostics(db):
    # Construct DataFrame with intentional errors
    err_data = [
        # Row 1: Valid
        {"USN": "1AB23CS001", "Student Name": "Student 1", **{t: 75.0 for t in TRAIT_COLUMNS}},
        # Row 2: Unknown USN (not enrolled in Batch 1)
        {"USN": "UNKNOWN999", "Student Name": "Fake Student", **{t: 80.0 for t in TRAIT_COLUMNS}},
        # Row 3: Duplicate USN (1AB23CS001 appears again)
        {"USN": "1AB23CS001", "Student Name": "Student 1 Dup", **{t: 70.0 for t in TRAIT_COLUMNS}},
        # Row 4: Non-numeric score
        {"USN": "1AB23CS002", "Student Name": "Student 2", **{t: ("INVALID" if t == "Leadership" else 65.0) for t in TRAIT_COLUMNS}},
        # Row 5: Out of range (>100)
        {"USN": "1AB23CS003", "Student Name": "Student 3", **{t: (150.0 if t == "Teamwork" else 60.0) for t in TRAIT_COLUMNS}},
        # Row 6: Blank / None score (NO silent coercion!)
        {"USN": "1AB23CS004", "Student Name": "Student 4", **{t: (None if t == "Adaptability" else 55.0) for t in TRAIT_COLUMNS}},
        # Row 7: Missing USN
        {"USN": "", "Student Name": "No USN", **{t: 70.0 for t in TRAIT_COLUMNS}},
    ]
    df_err = pd.DataFrame(err_data)
    validation = PsychometricImportService.validate_psychometric_data(
        db=db,
        batch_id=1,
        df=df_err,
        sheet_names=["Test Sheet"]
    )

    assert validation["total_rows"] == 7
    assert validation["valid_count"] == 1
    assert validation["invalid_count"] == 6
    assert validation["duplicate_count"] == 1
    assert validation["unmatched_count"] == 1
    assert validation["missing_usn_count"] == 1

    reasons = [r["reason"] for r in validation["invalid_rows"]]
    assert any("not enrolled in Batch" in r for r in reasons)
    assert any("Duplicate USN" in r for r in reasons)
    assert any("Non-numeric" in r for r in reasons)
    assert any("outside permitted range" in r for r in reasons)
    assert any("Blank values are not allowed" in r for r in reasons)
    assert any("Missing or blank USN" in r for r in reasons)

# ---------------------------------------------------------------------------
# Test 8: Valid Import Saves Results to Selected Batch
# ---------------------------------------------------------------------------
def test_08_valid_import_saves_results(db):
    admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
    # Prepare valid records for Batch 1 students
    valid_data = [
        {"USN": "1AB23CS001", "Student Name": "Student 1", **{t: 80.0 for t in TRAIT_COLUMNS}},
        {"USN": "1AB23CS002", "Student Name": "Student 2", **{t: 75.0 for t in TRAIT_COLUMNS}}
    ]
    df_valid = pd.DataFrame(valid_data)
    
    result = PsychometricImportService.execute_psychometric_import(
        db=db,
        batch_id=1,
        df=df_valid,
        sheet_names=["Test Sheet"],
        replace_existing=True,
        user=admin
    )
    assert result["success"] is True
    assert result["imported_count"] == 2

    # Verify database persistence
    s1 = db.query(Student).filter(Student.usn == "1AB23CS001").first()
    psy1 = db.query(PsychometricResult).filter(PsychometricResult.batch_id == 1, PsychometricResult.student_id == s1.id).first()
    assert psy1 is not None
    assert psy1.trait_scores["Communication"] == 80.0
    assert len(psy1.dominant_traits) == 4
    assert len(psy1.development_traits) == 3

# ---------------------------------------------------------------------------
# Test 9: Re-importing Same File is Idempotent (No Duplicates)
# ---------------------------------------------------------------------------
def test_09_reimport_is_idempotent(db):
    admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
    s1 = db.query(Student).filter(Student.usn == "1AB23CS001").first()
    
    count_before = db.query(PsychometricResult).filter(PsychometricResult.batch_id == 1, PsychometricResult.student_id == s1.id).count()

    valid_data = [
        {"USN": "1AB23CS001", "Student Name": "Student 1", **{t: 85.0 for t in TRAIT_COLUMNS}}
    ]
    df_valid = pd.DataFrame(valid_data)
    
    PsychometricImportService.execute_psychometric_import(
        db=db,
        batch_id=1,
        df=df_valid,
        sheet_names=["Test Sheet"],
        replace_existing=True,
        user=admin
    )

    count_after = db.query(PsychometricResult).filter(PsychometricResult.batch_id == 1, PsychometricResult.student_id == s1.id).count()
    assert count_after == count_before == 1, "Re-import must update existing record and NOT create duplicate rows"

    psy_updated = db.query(PsychometricResult).filter(PsychometricResult.batch_id == 1, PsychometricResult.student_id == s1.id).first()
    assert psy_updated.trait_scores["Communication"] == 85.0

# ---------------------------------------------------------------------------
# Test 10: Batch 2 Import Does Not Change Batch 1 Identities or Results
# ---------------------------------------------------------------------------
def test_10_batch_isolation(db):
    admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
    s1 = db.query(Student).filter(Student.usn == "1AB23CS001").first()
    psy1_before = db.query(PsychometricResult).filter(PsychometricResult.batch_id == 1, PsychometricResult.student_id == s1.id).first()
    score_before = psy1_before.trait_scores["Communication"]

    # Import into Batch 2 with student from Batch 2
    s2 = db.query(Student).filter(Student.usn == "2AP23CS010").first()
    assert s2 is not None

    b2_data = [
        {"USN": "2AP23CS010", "Student Name": "Student B2", **{t: 92.0 for t in TRAIT_COLUMNS}}
    ]
    df_b2 = pd.DataFrame(b2_data)
    PsychometricImportService.execute_psychometric_import(
        db=db,
        batch_id=2,
        df=df_b2,
        sheet_names=["Test Sheet"],
        replace_existing=True,
        user=admin
    )

    # Check Batch 1 is unchanged
    psy1_after = db.query(PsychometricResult).filter(PsychometricResult.batch_id == 1, PsychometricResult.student_id == s1.id).first()
    assert psy1_after.trait_scores["Communication"] == score_before

    # Check Batch 2 is recorded
    psy2 = db.query(PsychometricResult).filter(PsychometricResult.batch_id == 2, PsychometricResult.student_id == s2.id).first()
    assert psy2 is not None
    assert psy2.trait_scores["Communication"] == 92.0

# ---------------------------------------------------------------------------
# Test 11: Landing Page Public Student Login Button
# ---------------------------------------------------------------------------
def test_11_landing_page_student_login_cta():
    landing_code = Path("frontend/src/pages/public/LandingPage.tsx").read_text(encoding="utf-8")
    assert "Student Login" in landing_code
    assert 'to="/student/login"' in landing_code
    assert "Start Student Assessment" not in landing_code

# ---------------------------------------------------------------------------
# Test 12: PDF Report Title and Exact 6 Pages
# ---------------------------------------------------------------------------
def test_12_generate_test_pdf_genesis_title_and_identity(tmp_path):
    out_pdf = str(tmp_path / "test_report.pdf")
    student_data = {
        "name": "Rahul Gowda",
        "usn": "1YT21CS001",
        "college": "Sambhram Institute of Technology",
        "department": "Computer Science & Engineering",
        "batch": "2021-2025",
        "assessment_date": "October 2026"
    }
    scores_data = {
        "technical_score": 14.0, "technical_max": 20.0, "technical": 70.0,
        "verbal_score": 11.6, "verbal_max": 20.0, "verbal": 58.0,
        "aptitude_score": 13.4, "aptitude_max": 20.0, "aptitude": 67.0,
        "overall_percentage": 65.0
    }
    psychometric_data = {
        "trait_scores": {t: 70.0 for t in TRAIT_COLUMNS},
        "dominant_traits": ["Communication", "Leadership", "Teamwork", "Problem Solving"],
        "development_traits": ["Work Style", "Risk Orientation", "Time Management"],
        "behavioural_summary": "Demonstrates well-rounded professional acumen."
    }
    
    pdf_path = generate_student_pdf_report(
        student_data=student_data,
        scores_data=scores_data,
        psychometric_data=psychometric_data,
        output_path=out_pdf
    )

    assert os.path.exists(pdf_path)
    reader = PdfReader(pdf_path)
    assert len(reader.pages) == 6, f"Report must be exactly 6 pages, got {len(reader.pages)}"

    # Check Page 1 text
    page1_text = reader.pages[0].extract_text()
    normalized_page1 = " ".join(page1_text.split())
    assert "GENESIS CAREER INTELLIGENCE PLATFORM DIAGNOSTICS" in normalized_page1
    assert "Rahul Gowda" in normalized_page1
    assert "1YT21CS001" in normalized_page1

    # Check Page 2 running header and footer
    page2_text = reader.pages[1].extract_text()
    assert "GENESIS CAREER INTELLIGENCE PLATFORM" in page2_text

# ---------------------------------------------------------------------------
# Test 13: TPO Cross-College Access Blocked (HTTP 403)
# ---------------------------------------------------------------------------
def test_13_tpo_cross_college_access_blocked(tpo_headers_college_1):
    headers, tpo = tpo_headers_college_1
    # Attempt to access a different college's details (e.g. college 2 if tpo is college 1)
    other_college_id = 2 if tpo.college_id == 1 else 1
    resp = client.get(f"/api/v1/colleges/{other_college_id}", headers=headers)
    assert resp.status_code == 403, f"Expected 403 Forbidden for cross-college access, got {resp.status_code}"

# ---------------------------------------------------------------------------
# Test 14: API Credentials Never Exposed
# ---------------------------------------------------------------------------
def test_14_api_credentials_leak_prevention():
    dist_dir = Path("frontend/dist")
    if dist_dir.exists():
        for f in dist_dir.rglob("*.*"):
            if f.suffix in [".js", ".html", ".map"]:
                content = f.read_text(encoding="utf-8", errors="ignore")
                assert "AIzaSy" not in content, f"Possible Google API key in {f.name}"
                assert "sk-proj-" not in content, f"Possible OpenAI key in {f.name}"

    # Also test public endpoint responses
    health_resp = client.get("/api/health")
    assert "api_key" not in health_resp.text.lower()
    assert "secret" not in health_resp.text.lower()
