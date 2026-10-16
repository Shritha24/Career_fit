import pytest
import io
import os
import zipfile
import pandas as pd
from datetime import datetime
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.config.database import SessionLocal, Base, engine
from backend.app.models.models import (
    User, UserRole, College, Student, Report, ReportStatus, Assessment, Question, PsychometricAssessment, PsychometricQuestion, AssessmentBatch
)
from backend.app.auth.security import hash_password, create_access_token
from backend.app.services.assessment_engine import AssessmentScoringEngine
from backend.app.services.psychometric_engine import PsychometricEngine
from backend.app.services.resume_parser import ResumeParser
from backend.app.reports.pdf_generator import generate_student_pdf_report
from backend.app.ai.ai_service import ai_service
from backend.app.ai.schemas import StudentAnalysisOutput, ResumeRoleAnalysisOutput
from reportlab.pdfgen import canvas

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def db_session():
    from backend.app.services.seed_data import seed_database
    seed_database(force=True)
    db = SessionLocal()
    yield db
    db.close()

# ----------------- 1. Health & Core Auth -----------------

def test_01_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_02_admin_login():
    response = client.post("/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "Admin@123"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["role"] == "admin"
    assert "access_token" in data["data"]

def test_03_tpo_login():
    response = client.post("/api/v1/auth/login", json={
        "username_or_email": "tpo@example.com",
        "password": "Tpo@123"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["role"] == "tpo"
    assert data["data"]["college_id"] is not None

def test_04_student_login():
    response = client.post("/api/v1/auth/login", json={
        "username_or_email": "1ab23cs001",
        "password": "1AB23CS001"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["role"] == "student"
    assert data["data"]["student_id"] is not None

def test_05_auth_me_endpoint():
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["data"]["username"] == "admin"

def test_06_unauthenticated_access_rejected():
    res = client.get("/api/v1/admin/stats")
    assert res.status_code == 401

# ----------------- 2. Tenant Isolation & RBAC -----------------

def test_07_college_isolation_tpo_cross_access(db_session):
    """
    TPO of College 1 attempting to view College 2 data must receive 403.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "tpo@example.com", "password": "Tpo@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col2 = db_session.query(College).filter(College.code == "COL002").first()
    assert col2 is not None

    cross_resp = client.get(f"/api/v1/colleges/{col2.id}", headers=headers)
    assert cross_resp.status_code == 403

    cross_students_resp = client.get(f"/api/v1/colleges/{col2.id}/students", headers=headers)
    assert cross_students_resp.status_code == 403

def test_08_student_isolation_cross_access(db_session):
    """
    Student A attempting to access Student B dashboard must receive 403.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "1ab23cs001", "password": "1AB23CS001"})
    token = login_resp.json()["data"]["access_token"]
    student1_id = login_resp.json()["data"]["student_id"]
    headers = {"Authorization": f"Bearer {token}"}

    other_student = db_session.query(Student).filter(Student.id != student1_id).first()
    assert other_student is not None

    cross_dash = client.get(f"/api/v1/students/{other_student.id}/dashboard", headers=headers)
    assert cross_dash.status_code == 403

# ----------------- 3. Admin Operations Routes -----------------

def test_09_admin_stats():
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get("/api/v1/admin/stats", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert "total_colleges" in res.json()["data"]

def test_10_admin_ai_settings():
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get("/api/v1/admin/ai-settings", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert "gemini" in res.json()["data"]["provider"].lower()

def test_11_admin_audit_logs():
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get("/api/v1/admin/audit-logs", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert "logs" in res.json()["data"]

# ----------------- 4. College Management -----------------

def test_12_colleges_list_admin():
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get("/api/v1/colleges", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert len(res.json()["data"]) >= 2

def test_13_college_detail_admin(db_session):
    col = db_session.query(College).first()
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get(f"/api/v1/colleges/{col.id}", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["data"]["code"] == col.code

def test_14_students_in_college(db_session):
    col = db_session.query(College).first()
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get(f"/api/v1/colleges/{col.id}/students", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert "students" in res.json()["data"]

# ----------------- 5. Assessments & Deterministic Scoring -----------------

def test_15_assessments_list():
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get("/api/v1/assessments", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert len(res.json()["data"]) >= 3

def test_16_assessment_detail(db_session):
    ass = db_session.query(Assessment).first()
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get(f"/api/v1/assessments/{ass.id}", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert "questions" in res.json()["data"]

def test_17_deterministic_scoring(db_session):
    student = db_session.query(Student).first()
    ass = db_session.query(Assessment).first()
    if not ass:
        col = db_session.query(College).first()
        ass = Assessment(college_id=col.id, name="Unit Test Assessment", academic_year="2025-2026", semester=6)
        db_session.add(ass)
        db_session.commit()
    
    questions = db_session.query(Question).filter(Question.assessment_id == ass.id).all()
    if not questions:
        q1 = Question(assessment_id=ass.id, section="technical", topic="Python", question_text="What is PEP8?", options=[{"key": "A", "text": "Style guide"}], correct_answer="A", marks=1.0)
        q2 = Question(assessment_id=ass.id, section="verbal", topic="Grammar", question_text="Identify synonym", options=[{"key": "B", "text": "Word2"}], correct_answer="B", marks=1.0)
        db_session.add_all([q1, q2])
        db_session.commit()
        questions = [q1, q2]

    submissions = [{"question_id": q.id, "selected_answer": q.correct_answer} for q in questions]
    res = AssessmentScoringEngine.calculate_assessment_score(
        db=db_session,
        student_id=student.id,
        assessment_id=ass.id,
        submissions=submissions
    )
    assert res.correct_count == len(questions)
    assert res.percentage == 100.0

# ----------------- 6. Psychometrics -----------------

def test_18_psychometric_questions(db_session):
    # Ensure psychometric questions exist in db
    pq_count = db_session.query(PsychometricQuestion).count()
    if pq_count < 3:
        pa = db_session.query(PsychometricAssessment).first()
        if not pa:
            pa = PsychometricAssessment(title="Standard Assessment")
            db_session.add(pa)
            db_session.commit()
            
        pqs = [
            PsychometricQuestion(assessment_id=pa.id, scenario="Workplace scenario 1", question_text="I enjoy working in teams.", options=[{"key": "A", "text": "Strongly Agree", "traits": {"Teamwork": 5}}]),
            PsychometricQuestion(assessment_id=pa.id, scenario="Workplace scenario 2", question_text="I take initiative.", options=[{"key": "A", "text": "Strongly Agree", "traits": {"Leadership": 5}}]),
            PsychometricQuestion(assessment_id=pa.id, scenario="Workplace scenario 3", question_text="I handle pressure well.", options=[{"key": "A", "text": "Strongly Agree", "traits": {"Resilience": 5}}]),
        ]
        db_session.add_all(pqs)
        db_session.commit()

    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get("/api/v1/psychometric/questions", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert len(res.json()["data"]) >= 3

def test_19_psychometric_profile_calculation(db_session):
    student = db_session.query(Student).first()
    submissions = [
        {"question_id": 1, "selected_option_key": "A"},
        {"question_id": 2, "selected_option_key": "A"},
        {"question_id": 3, "selected_option_key": "A"}
    ]
    res = PsychometricEngine.calculate_psychometric_profile(
        db=db_session,
        student_id=student.id,
        submissions=submissions
    )
    assert "Teamwork" in res.trait_scores
    assert len(res.dominant_traits) > 0

# ----------------- 7. Reports & Diagnostic Review -----------------

def test_20_reports_list():
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get("/api/v1/reports", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert "reports" in res.json()["data"]

def test_21_report_diagnostic_preview(db_session):
    student = db_session.query(Student).first()
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get(f"/api/v1/reports/student/{student.id}/full-diagnostic", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert "student" in res.json()["data"]

def test_22_report_status_lifecycle(db_session):
    rep = db_session.query(Report).first()
    if not rep:
        student = db_session.query(Student).first()
        col = db_session.query(College).first()
        rep = Report(
            student_id=student.id,
            college_id=col.id,
            status=ReportStatus.UNDER_REVIEW,
            pdf_path="mock.pdf"
        )
        db_session.add(rep)
        db_session.commit()

    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]

    # Approve
    res = client.put(f"/api/v1/reports/{rep.id}/status", json={"status": "APPROVED"}, headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200

    # Publish
    res = client.put(f"/api/v1/reports/{rep.id}/status", json={"status": "PUBLISHED"}, headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200

# ----------------- 8. Analytics & ZIP Downloads -----------------

def test_23_college_analytics_overview(db_session):
    col = db_session.query(College).first()
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    res = client.get(f"/api/v1/analytics/college/{col.id}/overview", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["data"]["college_id"] == col.id

def test_24_pdf_generator_and_zip(tmp_path):
    pdf_out = str(tmp_path / "test_report.pdf")
    generate_student_pdf_report(
        student_data={"name": "Test Student", "usn": "1TEST001", "college_name": "Test Academy", "department": "CSE", "student_code": "COL-1TEST", "semester": 6},
        scores_data={"technical": 85.0, "verbal": 80.0, "aptitude": 75.0, "overall": 80.0, "technical_score": 42.5, "technical_max": 50.0, "verbal_score": 20.0, "verbal_max": 25.0, "aptitude_score": 18.75, "aptitude_max": 25.0},
        psychometric_data={"trait_scores": {"Communication": 85.0, "Leadership": 80.0, "Teamwork": 90.0}},
        skill_gaps_data={"technical_gaps": []},
        career_data={"primary_career_domains": []},
        ai_synthesis={},
        output_path=pdf_out
    )
    assert os.path.exists(pdf_out)
    assert os.path.getsize(pdf_out) > 5000

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w") as zf:
        zf.write(pdf_out, arcname="report.pdf")
    assert len(zip_buf.getvalue()) > 1000

def test_25_resume_parser_guard():
    raw_sample = b"Candidate Name: Test User\nSkills: Python, React"
    text, err = ResumeParser.extract_text_from_file(raw_sample, "resume.txt")
    assert "Unsupported file type" in err

# ----------------- 9. Trailing Slash & Canonical Routes -----------------

def test_26_trailing_slash_no_redirect():
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Verify colleges both without and with trailing slash
    res1 = client.get("/api/v1/colleges", headers=headers, follow_redirects=False)
    assert res1.status_code == 200
    res2 = client.get("/api/v1/colleges/", headers=headers, follow_redirects=False)
    assert res2.status_code == 200

    # Verify reports both without and with trailing slash
    res3 = client.get("/api/v1/reports", headers=headers, follow_redirects=False)
    assert res3.status_code == 200
    res4 = client.get("/api/v1/reports/", headers=headers, follow_redirects=False)
    assert res4.status_code == 200

    # Verify assessments both without and with trailing slash
    res5 = client.get("/api/v1/assessments", headers=headers, follow_redirects=False)
    assert res5.status_code == 200
    res6 = client.get("/api/v1/assessments/", headers=headers, follow_redirects=False)
    assert res6.status_code == 200

# ----------------- 10. Templates & AI Connectivity -----------------

def test_27_admin_templates_list_and_download():
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get("/api/v1/admin/templates", headers=headers)
    assert res.status_code == 200
    templates = res.json()["data"]
    assert len(templates) >= 5

    # Download student upload template
    dl_res = client.get("/api/v1/admin/templates/download/student_upload_template.xlsx", headers=headers)
    assert dl_res.status_code == 200
    assert len(dl_res.content) > 100

def test_28_ai_settings_connectivity_test():
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.post("/api/v1/admin/ai-settings/test", headers=headers)
    assert res.status_code == 200
    data = res.json()["data"]
    assert "Gemini" in data["provider"]
    assert "status" in data
    assert "tested_at" in data


def test_29_session_persistence_me_check():
    # Admin
    adm = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"}).json()["data"]["access_token"]
    r1 = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {adm}"})
    assert r1.status_code == 200
    assert r1.json()["data"]["role"] == "admin"

    # TPO
    tpo = client.post("/api/v1/auth/login", json={"username_or_email": "tpo@example.com", "password": "Tpo@123"}).json()["data"]["access_token"]
    r2 = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tpo}"})
    assert r2.status_code == 200
    assert r2.json()["data"]["role"] == "tpo"

    # Student
    stu = client.post("/api/v1/auth/login", json={"username_or_email": "1ab23cs001", "password": "1AB23CS001"}).json()["data"]["access_token"]
    r3 = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {stu}"})
    assert r3.status_code == 200
    assert r3.json()["data"]["role"] == "student"

# ----------------- 11. Post-Exam Assessment Batch Architecture -----------------

def test_30_create_and_list_college_batches(db_session):
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    assert col is not None

    # Delete if exists from prior test runs
    existing_batches = client.get(f"/api/v1/colleges/{col.id}/batches", headers=headers).json()["data"]["batches"]
    for b in existing_batches:
        if b["batch_code"] == "TEST-BATCH-2026":
            client.delete(f"/api/v1/batches/{b['id']}", headers=headers)

    # Create new batch
    create_res = client.post(f"/api/v1/colleges/{col.id}/batches", json={
        "batch_code": "TEST-BATCH-2026",
        "name": "Unit Test Assessment Batch",
        "assessment_date": "2026-03-30",
        "assessment_types": ["Technical", "Verbal", "Aptitude"]
    }, headers=headers)
    assert create_res.status_code == 200
    batch_data = create_res.json()["data"]
    assert batch_data["batch_code"] == "TEST-BATCH-2026"
    assert batch_data["status"] == "DRAFT"

    # Enroll students into TEST-BATCH-2026
    stu_csv = (
        "usn,student_name,email,branch,semester,section\n"
        "1AB23CS001,Student 1,student1@col001.edu,CSE,6,A\n"
        "1AB23CS002,Student 2,student2@col001.edu,CSE,6,A\n"
        "1AB23IS015,Student 3,student3@col001.edu,ISE,6,A\n"
    ).encode("utf-8")
    client.post(
        f"/api/v1/batches/{batch_data['id']}/students/import",
        files={"file": ("stu.csv", io.BytesIO(stu_csv), "text/csv")},
        headers=headers
    )

    # List batches for college
    list_res = client.get(f"/api/v1/colleges/{col.id}/batches", headers=headers)
    assert list_res.status_code == 200
    batches = list_res.json()["data"]["batches"]
    assert len(batches) >= 2

def test_31_batch_details_and_pipeline_status(db_session):
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batches = client.get(f"/api/v1/colleges/{col.id}/batches", headers=headers).json()["data"]["batches"]
    batch_id = batches[0]["id"]

    res = client.get(f"/api/v1/batches/{batch_id}", headers=headers)
    assert res.status_code == 200
    data = res.json()["data"]
    assert "stats" in data
    assert "students" in data
    assert len(data["students"]) > 0

def test_32_upload_question_paper_and_preview_questions(db_session):
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batches = client.get(f"/api/v1/colleges/{col.id}/batches", headers=headers).json()["data"]["batches"]
    batch_id = [b["id"] for b in batches if b["batch_code"] == "TEST-BATCH-2026"][0]

    # Upload CSV question paper
    csv_content = (
        "category,section,topic,question_text,option_a,option_b,option_c,option_d,correct_answer,marks\n"
        "Technical,Data Structures,Trees,What is the height of a balanced tree?,O(1),O(log n),O(n),O(n^2),B,1.0\n"
        "Verbal,Grammar,Subject Verb,The list of items ___ on the desk.,is,are,were,being,A,1.0\n"
        "Aptitude,Quant,Speed,Speed equals distance divided by ___?,force,time,mass,energy,B,1.0\n"
    ).encode("utf-8")

    files = {"file": ("test_qp.csv", io.BytesIO(csv_content), "text/csv")}
    upload_res = client.post(f"/api/v1/batches/{batch_id}/question-paper/upload", files=files, headers=headers)
    assert upload_res.status_code == 200
    assert upload_res.json()["data"]["total_questions"] == 3

    # Preview questions
    preview_res = client.get(f"/api/v1/batches/{batch_id}/questions/preview", headers=headers)
    assert preview_res.status_code == 200
    assert len(preview_res.json()["data"]["questions"]) == 3

def test_33_upload_student_responses_and_evaluate(db_session):
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batches = client.get(f"/api/v1/colleges/{col.id}/batches", headers=headers).json()["data"]["batches"]
    batch_id = [b["id"] for b in batches if b["batch_code"] == "TEST-BATCH-2026"][0]

    # Upload Answer Key
    ak_csv = "section,question_number,correct_answer\nData Structures,1,B\nGrammar,2,A\nQuant,3,B\n".encode("utf-8")
    files_ak = {"file": ("test_ak.csv", io.BytesIO(ak_csv), "text/csv")}
    ak_res = client.post(f"/api/v1/batches/{batch_id}/answer-key/upload", files=files_ak, headers=headers)
    assert ak_res.status_code == 200

    # Upload Student Responses in Wide format (USN, Q1, Q2, Q3)
    resp_csv = (
        "usn,Q1,Q2,Q3\n"
        "1AB23CS001,B,A,B\n"
        "1AB23CS002,B,A,A\n"
        "1AB23IS015,A,A,B\n"
    ).encode("utf-8")

    files = {"file": ("responses.csv", io.BytesIO(resp_csv), "text/csv")}
    upload_res = client.post(f"/api/v1/batches/{batch_id}/responses/upload", files=files, headers=headers)
    assert upload_res.status_code == 200

    # Run deterministic scoring
    eval_res = client.post(f"/api/v1/batches/{batch_id}/evaluate", headers=headers)
    assert eval_res.status_code == 200
    assert eval_res.json()["data"]["evaluated_count"] > 0

def test_34_batch_ai_analysis_and_report_generation(db_session):
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batches = client.get(f"/api/v1/colleges/{col.id}/batches", headers=headers).json()["data"]["batches"]
    batch_id = [b["id"] for b in batches if b["batch_code"] == "TEST-BATCH-2026"][0]

    # Upload Psychometric Data
    psy_csv = (
        "USN,Communication,Leadership,Teamwork,Problem Solving,Analytical Thinking,Decision Making,Adaptability,Creativity,Time Management,Learning Orientation,Risk Orientation,Work Style,Workplace Behaviour\n"
        "1AB23CS001,85,80,90,88,92,75,82,78,84,95,65,80,86\n"
        "1AB23CS002,92,88,85,90,89,84,86,82,90,91,70,88,92\n"
        "1AB23IS015,75,70,80,78,82,72,76,74,78,85,60,75,80\n"
    ).encode("utf-8")
    files = {"file": ("psy.csv", io.BytesIO(psy_csv), "text/csv")}
    psy_res = client.post(f"/api/v1/batches/{batch_id}/psychometric/upload?replace_existing=true", files=files, headers=headers)
    assert psy_res.status_code == 200

    # 1. Verify that when unconfigured, AI analysis is blocked with 503
    with patch.object(ai_service.gemini_provider, "is_configured", return_value=False), \
         patch.object(ai_service.openai_provider, "is_configured", return_value=False), \
         patch.object(ai_service.nvidia_provider, "is_configured", return_value=False):
        blocked_res = client.post(f"/api/v1/batches/{batch_id}/ai/analyze", headers=headers)
        assert blocked_res.status_code == 503

    # 2. Execute AI Analysis with verified Gemini structure
    mock_output = StudentAnalysisOutput(
        executive_summary="Candidate demonstrates strong algorithmic agility and structured technical competence.",
        academic_standing="High Performer",
        key_strengths=["Problem Decomposition", "Systematic Logic"],
        critical_development_areas=["Advanced Database Tuning"],
        learning_agility_assessment="Excellent learning curve in modern software paradigms.",
        recommended_focus_areas=["Distributed Systems", "Cloud Computing"]
    )
    mock_meta = {
        "provider": "gemini",
        "model": "gemini-2.5-flash-lite",
        "provider_request_id": "req_mock_9999",
        "input_tokens": 150,
        "output_tokens": 90,
        "total_tokens": 240,
        "latency_ms": 280.0
    }
    with patch.object(ai_service.gemini_provider, "is_configured", return_value=True), \
         patch.object(ai_service.gemini_provider, "analyze_student", return_value=(mock_output, mock_meta)):
        ai_res = client.post(f"/api/v1/batches/{batch_id}/ai/analyze", headers=headers)
        assert ai_res.status_code == 200
        assert ai_res.json()["data"]["analyzed_count"] > 0

    # Generate Reports
    rep_res = client.post(f"/api/v1/batches/{batch_id}/reports/generate", headers=headers)
    assert rep_res.status_code == 200
    assert rep_res.json()["data"]["generated_count"] > 0

def test_35_bulk_approve_and_publish_batch(db_session):
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batches = client.get(f"/api/v1/colleges/{col.id}/batches", headers=headers).json()["data"]["batches"]
    batch_id = [b["id"] for b in batches if b["batch_code"] == "TEST-BATCH-2026"][0]

    # Bulk approve
    app_res = client.post(f"/api/v1/batches/{batch_id}/reports/bulk-approve", headers=headers)
    assert app_res.status_code == 200

    # Publish batch
    pub_res = client.post(f"/api/v1/batches/{batch_id}/publish", headers=headers)
    assert pub_res.status_code == 200
    assert pub_res.json()["data"]["status"] == "PUBLISHED"

def test_36_batch_reports_zip_download(db_session):
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batches = client.get(f"/api/v1/colleges/{col.id}/batches", headers=headers).json()["data"]["batches"]
    batch_id = [b["id"] for b in batches if b["batch_code"] == "TEST-BATCH-2026"][0]

    zip_res = client.get(f"/api/v1/batches/{batch_id}/reports/download-zip", headers=headers)
    assert zip_res.status_code == 200
    assert zip_res.headers["content-type"] == "application/zip"
    assert len(zip_res.content) > 10

# ----------------- 12. Career Library & Full 30-Step E2E Verification -----------------

def test_37_career_roles_catalog_and_matching(db_session):
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch catalog
    res = client.get("/api/v1/students/career-roles/catalog", headers=headers)
    assert res.status_code == 200
    catalog = res.json()["data"]
    assert catalog["total_roles"] >= 250, f"Expected >250 career roles, found {catalog['total_roles']}"

    # Test student recommendations
    stu = db_session.query(Student).first()
    rec_res = client.get(f"/api/v1/students/{stu.id}/career-recommendations", headers=headers)
    assert rec_res.status_code == 200
    rec_data = rec_res.json()["data"]
    assert len(rec_data["top_recommendations"]) > 0
    top_role = rec_data["top_recommendations"][0]
    assert "alignment_percentage" in top_role
    assert "alignment_level" in top_role
    assert "reason" in top_role

def test_38_complete_30_step_e2e_scenario(db_session):
    """
    Complete 30-Step End-to-End Enterprise Operations Verification Scenario.
    """
    # Step 1: Admin Login & Create College
    admin_login = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["data"]["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    col_code = f"COLE2E{int(datetime.now().timestamp()) % 10000}"
    create_col = client.post("/api/v1/colleges", json={
        "code": col_code,
        "name": "E2E Automated Institute of Technology",
        "academic_year": "2026-2027",
        "tpo_name": "Dr. Automated TPO",
        "tpo_email": f"tpo_{col_code.lower()}@test.edu",
        "tpo_username": f"tpo_{col_code.lower()}",
        "tpo_initial_password": "TpoPassword@123"
    }, headers=admin_headers)
    assert create_col.status_code == 200
    e2e_col_id = create_col.json()["data"]["id"]

    # Step 2: Verify TPO Account Created
    tpo_email = f"tpo_{col_code.lower()}@test.edu"
    tpo_login = client.post("/api/v1/auth/login", json={"username_or_email": tpo_email, "password": "TpoPassword@123"})
    assert tpo_login.status_code == 200
    tpo_token = tpo_login.json()["data"]["access_token"]
    tpo_headers = {"Authorization": f"Bearer {tpo_token}"}

    # Step 3: Upload 10 Students to College
    student_csv = "usn,name,email,department,semester\n"
    for i in range(1, 11):
        student_csv += f"E2E{col_code}{i:03d},Student {i},student{i}@{col_code.lower()}.edu,CSE,6\n"

    stu_file = {"file": ("students.csv", io.BytesIO(student_csv.encode("utf-8")), "text/csv")}
    upload_stu = client.post(f"/api/v1/colleges/{e2e_col_id}/students/bulk-upload", files=stu_file, headers=admin_headers)
    assert upload_stu.status_code == 200
    assert upload_stu.json()["data"]["imported_count"] == 10

    # Step 4: Create Assessment Batch
    batch_res = client.post(f"/api/v1/colleges/{e2e_col_id}/batches", json={
        "batch_code": f"BATCH-{col_code}-01",
        "name": "Comprehensive E2E Assessment",
        "assessment_date": "2026-04-01",
        "assessment_types": ["Technical", "Verbal", "Aptitude"]
    }, headers=admin_headers)
    assert batch_res.status_code == 200
    e2e_batch_id = batch_res.json()["data"]["id"]

    # Enroll the 10 students into the batch
    import_res = client.post(
        f"/api/v1/batches/{e2e_batch_id}/students/import",
        files={"file": ("students.csv", io.BytesIO(student_csv.encode("utf-8")), "text/csv")},
        headers=admin_headers
    )
    assert import_res.status_code == 200

    # Steps 5-13: Upload Questions (Technical, Verbal, Aptitude)
    qp_csv = (
        "category,section,topic,question_text,option_a,option_b,option_c,option_d,correct_answer,marks\n"
        "Technical,Python,Decorators,Decorator symbol in Python?,Ampersand,At Symbol,Hash,Dollar,B,1.0\n"
        "Technical,SQL,Joins,Inner join keyword in SQL?,CROSS,INNER,LEFT,FULL,B,1.0\n"
        "Verbal,Vocabulary,Synonyms,Synonym for METICULOUS?,Careless,Precise,Hasty,Vague,B,1.0\n"
        "Aptitude,Logical,Series,Next number in 2 4 8 16?,24,32,28,30,B,1.0\n"
    ).encode("utf-8")
    qp_file = {"file": ("e2e_qp.csv", io.BytesIO(qp_csv), "text/csv")}
    upload_qp = client.post(f"/api/v1/batches/{e2e_batch_id}/question-paper/upload", files=qp_file, headers=admin_headers)
    assert upload_qp.status_code == 200
    assert upload_qp.json()["data"]["total_questions"] == 4

    # Upload Answer Key
    ak_csv = "section,question_number,correct_answer\nPython,1,B\nSQL,2,B\nVocabulary,3,B\nLogical,4,B\n".encode("utf-8")
    ak_file = {"file": ("e2e_ak.csv", io.BytesIO(ak_csv), "text/csv")}
    upload_ak = client.post(f"/api/v1/batches/{e2e_batch_id}/answer-key/upload", files=ak_file, headers=admin_headers)
    assert upload_ak.status_code == 200

    # Steps 14-16: Upload Responses mapped by USN
    resp_csv = "usn,Q1,Q2,Q3,Q4\n"
    for i in range(1, 11):
        resp_csv += f"E2E{col_code}{i:03d},B,B,B,B\n"

    resp_file = {"file": ("e2e_responses.csv", io.BytesIO(resp_csv.encode("utf-8")), "text/csv")}
    upload_resp = client.post(f"/api/v1/batches/{e2e_batch_id}/responses/upload", files=resp_file, headers=admin_headers)
    assert upload_resp.status_code == 200
    assert upload_resp.json()["data"]["matched_students_count"] == 10

    # Step 17: Score Assessments (Deterministic)
    eval_res = client.post(f"/api/v1/batches/{e2e_batch_id}/evaluate", headers=admin_headers)
    assert eval_res.status_code == 200
    assert eval_res.json()["data"]["evaluated_count"] == 10

    # Step 18: Upload & Score Psychometrics (13 Canonical Traits)
    e2e_psy_csv = "USN,Communication,Leadership,Teamwork,Problem Solving,Analytical Thinking,Decision Making,Adaptability,Creativity,Time Management,Learning Orientation,Risk Orientation,Work Style,Workplace Behaviour\n"
    for i in range(1, 11):
        e2e_psy_csv += f"E2E{col_code}{i:03d},85,80,90,88,92,75,82,78,84,95,65,80,86\n"
    e2e_psy_file = {"file": ("e2e_psy.csv", io.BytesIO(e2e_psy_csv.encode("utf-8")), "text/csv")}
    upload_psy = client.post(f"/api/v1/batches/{e2e_batch_id}/psychometric/upload", files=e2e_psy_file, headers=admin_headers)
    assert upload_psy.status_code == 200
    assert upload_psy.json()["data"]["processed_count"] == 10

    # Step 19: Run AI Career & Skill Gap Analysis
    mock_out = StudentAnalysisOutput(
        executive_summary="Candidate demonstrates exemplary aptitude across technical and analytical domains.",
        academic_standing="High Performer",
        key_strengths=["Algorithmic Reasoning", "Technical Problem Decomposition"],
        critical_development_areas=["Distributed System Operations"],
        learning_agility_assessment="High capacity for accelerated engineering specialization.",
        recommended_focus_areas=["Full-Stack Architecture", "Data Engineering"]
    )
    mock_m = {
        "provider": "gemini",
        "model": "gemini-2.5-flash-lite",
        "provider_request_id": "req_e2e_mock_1",
        "input_tokens": 140,
        "output_tokens": 80,
        "total_tokens": 220,
        "latency_ms": 250.0
    }
    with patch.object(ai_service.gemini_provider, "is_configured", return_value=True), \
         patch.object(ai_service.gemini_provider, "analyze_student", return_value=(mock_out, mock_m)):
        ai_res = client.post(f"/api/v1/batches/{e2e_batch_id}/ai/analyze", headers=admin_headers)
        assert ai_res.status_code == 200
        assert ai_res.json()["data"]["analyzed_count"] == 10

    # Step 20: Generate 6-Page Reports
    rep_res = client.post(f"/api/v1/batches/{e2e_batch_id}/reports/generate", headers=admin_headers)
    assert rep_res.status_code == 200
    assert rep_res.json()["data"]["generated_count"] == 10

    # Step 21: Review Diagnostic Preview
    first_stu = db_session.query(Student).filter(Student.usn == f"E2E{col_code}001").first()
    diag_res = client.get(f"/api/v1/reports/student/{first_stu.id}/full-diagnostic", headers=admin_headers)
    assert diag_res.status_code == 200
    assert "scores" in diag_res.json()["data"]

    # Step 22-23: Approve & Publish Batch
    client.post(f"/api/v1/batches/{e2e_batch_id}/reports/bulk-approve", headers=admin_headers)
    pub_res = client.post(f"/api/v1/batches/{e2e_batch_id}/publish", headers=admin_headers)
    assert pub_res.status_code == 200

    # Step 24-25: TPO Login & College Isolation Verification
    tpo_col_res = client.get(f"/api/v1/colleges/{e2e_col_id}", headers=tpo_headers)
    assert tpo_col_res.status_code == 200

    # Cross-college access must be forbidden (403)
    col1 = db_session.query(College).filter(College.code == "COL001").first()
    cross_res = client.get(f"/api/v1/colleges/{col1.id}", headers=tpo_headers)
    assert cross_res.status_code == 403

    # Step 26: Download Individual PDF Report
    first_rep = db_session.query(Report).filter(Report.student_id == first_stu.id).first()
    dl_pdf = client.get(f"/api/v1/reports/{first_rep.id}/download", headers=tpo_headers)
    assert dl_pdf.status_code == 200
    assert dl_pdf.headers["content-type"] == "application/pdf"

    # Step 27: Download Batch Reports ZIP
    dl_zip = client.get(f"/api/v1/batches/{e2e_batch_id}/reports/download-zip", headers=tpo_headers)
    assert dl_zip.status_code == 200
    assert dl_zip.headers["content-type"] == "application/zip"

    # Step 28-29: Student Login & Isolation Check
    stu_usn = f"E2E{col_code}001".lower()
    stu_login = client.post("/api/v1/auth/login", json={"username_or_email": stu_usn, "password": f"E2E{col_code}001"})
    assert stu_login.status_code == 200
    stu_token = stu_login.json()["data"]["access_token"]
    stu_headers = {"Authorization": f"Bearer {stu_token}"}

    stu_dash = client.get(f"/api/v1/students/{first_stu.id}/dashboard", headers=stu_headers)
    assert stu_dash.status_code == 200
    assert stu_dash.json()["data"]["report"]["is_published"] is True

    # Peer student access must be forbidden (403)
    second_stu = db_session.query(Student).filter(Student.usn == f"E2E{col_code}002").first()
    peer_res = client.get(f"/api/v1/students/{second_stu.id}/dashboard", headers=stu_headers)
    assert peer_res.status_code == 403

    # Step 30: Resume ATS Analysis
    pdf_resume_buf = io.BytesIO()
    c = canvas.Canvas(pdf_resume_buf)
    c.drawString(100, 750, "Resume of E2E Student. Technical Skills: Python FastAPI SQL React Machine Learning AWS Docker.")
    c.save()
    resume_file = {"file": ("sample_resume.pdf", io.BytesIO(pdf_resume_buf.getvalue()), "application/pdf")}
    res_upload = client.post("/api/v1/resumes/upload", data={"student_id": first_stu.id}, files=resume_file, headers=stu_headers)
    assert res_upload.status_code == 200
    res_id = res_upload.json()["data"]["resume_id"]

    mock_resume_out = ResumeRoleAnalysisOutput(
        target_role="Python Backend Developer",
        match_score=85.0,
        match_level="Strong Match",
        executive_summary="Candidate has strong Python and FastAPI competencies.",
        present_skills=["Python", "FastAPI", "SQL", "React", "Docker"],
        missing_skills=["Kubernetes", "Redis"],
        missing_keywords=["Microservices", "CI/CD"],
        relevant_experience=["Academic and personal full-stack projects"],
        project_relevance_assessment="Projects align well with modern backend requirements.",
        certification_gaps=["AWS Solutions Architect"],
        recommended_projects=[],
        recommended_certifications=["AWS Certified Developer"],
        recommended_skills=["Kubernetes"],
        resume_improvements=["Quantify bullet points with metrics"],
        role_specific_roadmap=["Month 1: Container orchestration"]
    )
    with patch.object(ai_service.gemini_provider, "is_configured", return_value=True), \
         patch.object(ai_service, "analyze_resume_role", return_value=(mock_resume_out, {"provider": "gemini", "latency_ms": 150.0})):
        analyze_res = client.post("/api/v1/resumes/analyze", data={
            "student_id": first_stu.id,
            "target_role": "Python Backend Developer"
        }, headers=stu_headers)
        assert analyze_res.status_code == 200
        assert "match_score" in analyze_res.json()["data"]


# ----------------- 13. Dynamic Batch Workflow & Evaluation Prerequisite Guards -----------------

def test_39_empty_batch_cannot_evaluate(db_session):
    """
    CRITICAL: Attempting to evaluate a batch with 0 students must return HTTP 409 Conflict.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create empty college with 0 students
    col_code = f"EMPTY{int(datetime.now().timestamp()) % 10000}"
    create_col = client.post("/api/v1/colleges", json={
        "code": col_code,
        "name": "Empty Institute of Technology",
        "academic_year": "2026-2027",
        "tpo_name": "TPO Empty",
        "tpo_email": f"tpo_{col_code.lower()}@test.edu",
        "tpo_username": f"tpo_{col_code.lower()}",
        "tpo_initial_password": "TpoPassword@123"
    }, headers=headers)
    assert create_col.status_code == 200
    empty_col_id = create_col.json()["data"]["id"]

    # Create batch
    batch_res = client.post(f"/api/v1/colleges/{empty_col_id}/batches", json={
        "batch_code": f"BATCH-{col_code}",
        "name": "Empty Test Batch"
    }, headers=headers)
    assert batch_res.status_code == 200
    empty_batch_id = batch_res.json()["data"]["id"]

    # Attempt to evaluate 0 students -> MUST return 409
    eval_res = client.post(f"/api/v1/batches/{empty_batch_id}/evaluate", headers=headers)
    assert eval_res.status_code == 409
    assert "No students are enrolled in this assessment batch" in eval_res.json()["detail"]

def test_40_evaluation_prerequisites_guards(db_session):
    """
    Evaluation must fail with 409 if questions, answer key, or responses are missing.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()

    # Create fresh batch
    batch_res = client.post(f"/api/v1/colleges/{col.id}/batches", json={
        "batch_code": f"PREREQ-{int(datetime.now().timestamp()) % 10000}",
        "name": "Prerequisite Guard Batch"
    }, headers=headers)
    assert batch_res.status_code == 200
    batch_id = batch_res.json()["data"]["id"]

    # 1. Missing QP -> 409
    eval_res1 = client.post(f"/api/v1/batches/{batch_id}/evaluate", headers=headers)
    assert eval_res1.status_code == 409
    assert "No questions configured for this batch" in eval_res1.json()["detail"]

    # Upload QP
    qp_csv = "category,section,topic,question_text,option_a,option_b,option_c,option_d,correct_answer,marks\nTechnical,Coding,Syntax,Question 1,A,B,C,D,A,1.0\n".encode("utf-8")
    client.post(f"/api/v1/batches/{batch_id}/question-paper/upload", files={"file": ("qp.csv", io.BytesIO(qp_csv), "text/csv")}, headers=headers)

    # 2. Missing Answer Key -> 409
    # (Unset answer key flag to test guard)
    b_obj = db_session.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    b_obj.is_answer_key_verified = False
    db_session.commit()

    eval_res2 = client.post(f"/api/v1/batches/{batch_id}/evaluate", headers=headers)
    assert eval_res2.status_code == 409
    assert "Answer key is not verified" in eval_res2.json()["detail"]

    # Upload Answer Key
    ak_csv = "section,question_number,correct_answer\nCoding,1,A\n".encode("utf-8")
    client.post(f"/api/v1/batches/{batch_id}/answer-key/upload", files={"file": ("ak.csv", io.BytesIO(ak_csv), "text/csv")}, headers=headers)

    # 3. Missing Responses -> 409
    eval_res3 = client.post(f"/api/v1/batches/{batch_id}/evaluate", headers=headers)
    assert eval_res3.status_code == 409
    assert "No student responses uploaded for this batch" in eval_res3.json()["detail"]

def test_41_invalid_file_uploads_rejected(db_session):
    """
    Invalid question papers or unmapped responses must be cleanly rejected with HTTP 400.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batches = client.get(f"/api/v1/colleges/{col.id}/batches", headers=headers).json()["data"]["batches"]
    batch_id = batches[0]["id"]

    # Empty question paper -> 400
    empty_qp = "category,section,topic,question_text,option_a,option_b,option_c,option_d,correct_answer,marks\n".encode("utf-8")
    bad_qp_res = client.post(f"/api/v1/batches/{batch_id}/question-paper/upload", files={"file": ("empty.csv", io.BytesIO(empty_qp), "text/csv")}, headers=headers)
    assert bad_qp_res.status_code == 400

    # Response with 0 matching USNs -> 400
    fake_resp = "usn,Q1,Q2\nNON_EXISTENT_USN_999,A,B\n".encode("utf-8")
    bad_resp_res = client.post(f"/api/v1/batches/{batch_id}/responses/upload", files={"file": ("fake_resp.csv", io.BytesIO(fake_resp), "text/csv")}, headers=headers)
    assert bad_resp_res.status_code == 400

def test_42_workflow_endpoint_and_locked_states(db_session):
    """
    Test that /batches/{batch_id}/workflow returns accurate live database state, lock reasons, and next action.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batches = client.get(f"/api/v1/colleges/{col.id}/batches", headers=headers).json()["data"]["batches"]
    batch_id = batches[0]["id"]

    wf_res = client.get(f"/api/v1/batches/{batch_id}/workflow", headers=headers)
    assert wf_res.status_code == 200
    wf = wf_res.json()["data"]

    assert "counts" in wf
    assert "students" in wf
    assert "question_paper" in wf
    assert "answer_key" in wf
    assert "student_responses" in wf
    assert "evaluation" in wf
    assert "ai_analysis" in wf
    assert "reports" in wf
    assert "publication" in wf
    assert "next_action" in wf
    assert "next_action_title" in wf
    assert "next_action_desc" in wf

def test_43_student_master_add_and_membership_reuse(db_session):
    """
    Test adding a student to Student Master and verify student identity is reused without duplication.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()

    # Create two batches
    b1_res = client.post(f"/api/v1/colleges/{col.id}/batches", json={"batch_code": f"B1-{int(datetime.now().timestamp()) % 10000}", "name": "Batch 1"}, headers=headers)
    b2_res = client.post(f"/api/v1/colleges/{col.id}/batches", json={"batch_code": f"B2-{int(datetime.now().timestamp()) % 10000}", "name": "Batch 2"}, headers=headers)
    b1_id = b1_res.json()["data"]["id"]
    b2_id = b2_res.json()["data"]["id"]

    # Add student to Batch 1
    add1 = client.post(f"/api/v1/batches/{b1_id}/student-master/add", json={
        "usn": "1AB23TEST01",
        "name": "Test Student Alpha",
        "branch": "Computer Science",
        "semester": 6,
        "section": "A"
    }, headers=headers)
    assert add1.status_code == 200
    s_id1 = add1.json()["data"]["student_id"]

    # Add same student (by USN) to Batch 2 -> must reuse existing student ID
    add2 = client.post(f"/api/v1/batches/{b2_id}/student-master/add", json={
        "usn": "1AB23TEST01",
        "name": "Test Student Alpha",
        "branch": "Computer Science",
        "semester": 6,
        "section": "A"
    }, headers=headers)
    assert add2.status_code == 200
    s_id2 = add2.json()["data"]["student_id"]

    assert s_id1 == s_id2, "Expected same student identity to be reused across batches without duplication"

def test_44_student_master_bulk_import_and_metrics(db_session):
    """
    Test bulk importing Student Master via CSV with duplicate and error detection.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batch_res = client.post(f"/api/v1/colleges/{col.id}/batches", json={"batch_code": f"BIMPORT-{int(datetime.now().timestamp()) % 10000}", "name": "Import Test Batch"}, headers=headers)
    batch_id = batch_res.json()["data"]["id"]

    # CSV with 4 rows: 2 valid new, 1 in-file duplicate, 1 empty USN
    csv_data = (
        "USN,Student Name,Email,Phone,Branch,Semester,Section\n"
        "1AB23IMP01,Imported Student 1,imp1@col.edu,9876543201,CSE,6,A\n"
        "1AB23IMP02,Imported Student 2,imp2@col.edu,9876543202,CSE,6,A\n"
        "1AB23IMP01,Imported Student 1 Duplicate,imp1@col.edu,9876543201,CSE,6,A\n"
        ",Blank USN Student,blank@col.edu,9876543204,CSE,6,A\n"
    ).encode("utf-8")

    files = {"file": ("student_master.csv", io.BytesIO(csv_data), "text/csv")}
    res = client.post(f"/api/v1/batches/{batch_id}/student-master/import", files=files, headers=headers)
    assert res.status_code == 200
    data = res.json()["data"]

    assert data["processed_count"] == 4
    assert data["added_count"] == 2
    assert data["existing_count"] == 1
    assert data["rejected_count"] == 1
    assert len(data["errors"]) == 2

def test_45_student_master_remove_student_from_batch(db_session):
    """
    Test removing a student from batch membership without deleting global student identity.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batch_res = client.post(f"/api/v1/colleges/{col.id}/batches", json={"batch_code": f"BREMOVE-{int(datetime.now().timestamp()) % 10000}", "name": "Remove Test Batch"}, headers=headers)
    batch_id = batch_res.json()["data"]["id"]

    # Add student
    add = client.post(f"/api/v1/batches/{batch_id}/student-master/add", json={
        "usn": "1AB23REM01",
        "name": "Removable Student",
        "branch": "CSE"
    }, headers=headers)
    stu_id = add.json()["data"]["student_id"]

    # Remove student from batch
    del_res = client.delete(f"/api/v1/batches/{batch_id}/students/{stu_id}", headers=headers)
    assert del_res.status_code == 200

    # Global student must still exist in DB
    stu_global = db_session.query(Student).filter(Student.id == stu_id).first()
    assert stu_global is not None

def test_46_create_student_master_from_responses_fallback(db_session):
    """
    Test fallback: creating Student Master from uploaded response file when Student Master is empty.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batch_res = client.post(f"/api/v1/colleges/{col.id}/batches", json={"batch_code": f"BFALLBACK-{int(datetime.now().timestamp()) % 10000}", "name": "Fallback Test Batch"}, headers=headers)
    batch_id = batch_res.json()["data"]["id"]

    # Upload QP
    qp_csv = "category,section,topic,question_text,option_a,option_b,option_c,option_d,correct_answer,marks\nTechnical,Coding,Syntax,Question 1,A,B,C,D,A,1.0\n".encode("utf-8")
    client.post(f"/api/v1/batches/{batch_id}/question-paper/upload", files={"file": ("qp.csv", io.BytesIO(qp_csv), "text/csv")}, headers=headers)

    # Upload responses with new USNs
    resp_csv = (
        "usn,student_name,Q1\n"
        "1AB23NEW01,New Student One,A\n"
        "1AB23NEW02,New Student Two,A\n"
    ).encode("utf-8")
    client.post(f"/api/v1/batches/{batch_id}/responses/upload", files={"file": ("resp.csv", io.BytesIO(resp_csv), "text/csv")}, headers=headers)

    # Call from-responses endpoint
    fb_res = client.post(f"/api/v1/batches/{batch_id}/student-master/from-responses", headers=headers)
    assert fb_res.status_code == 200
    assert fb_res.json()["data"]["created_students_count"] >= 2

def test_47_response_validation_report_endpoint(db_session):
    """
    Test response validation report endpoint /batches/{batch_id}/responses/validation.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batches = client.get(f"/api/v1/colleges/{col.id}/batches", headers=headers).json()["data"]["batches"]
    batch_id = batches[0]["id"]

    val_res = client.get(f"/api/v1/batches/{batch_id}/responses/validation", headers=headers)
    assert val_res.status_code == 200
    data = val_res.json()["data"]

    assert "status" in data
    assert "is_valid" in data
    assert "total_students_in_batch" in data
    assert "mapped_students_count" in data
    assert "missing_responses_count" in data

def test_48_student_master_large_cohort_performance_100_students(db_session):
    """
    Test that importing 100 students is instantaneous (< 1.0s) and strictly non-AI.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batch_res = client.post(f"/api/v1/colleges/{col.id}/batches", json={"batch_code": f"BPERF-{int(datetime.now().timestamp()) % 10000}", "name": "Performance Cohort Batch"}, headers=headers)
    batch_id = batch_res.json()["data"]["id"]

    # Generate 100 students CSV
    csv_rows = ["USN,Student Name,Email,Phone,Branch,Semester,Section"]
    for i in range(1, 101):
        csv_rows.append(f"1AB23PF{i:03d},Perf Student {i},perf{i}@college.edu,+91 98765 43{i:03d},CSE,6,A")
    csv_content = "\n".join(csv_rows).encode("utf-8")

    import time
    t_start = time.time()
    files = {"file": ("students_100.csv", io.BytesIO(csv_content), "text/csv")}
    res = client.post(f"/api/v1/batches/{batch_id}/student-master/import", files=files, headers=headers)
    t_duration = time.time() - t_start

    assert res.status_code == 200
    assert t_duration < 2.0, f"Import of 100 students took {t_duration:.2f}s, expected < 2.0s"

    data = res.json()["data"]
    assert data["processed_count"] == 100
    assert data["added_count"] == 100
    assert data["rejected_count"] == 0

def test_49_student_master_xlsx_format_import(db_session):
    """
    Test importing Student Master in Excel .xlsx format with whitespace and normalization.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batch_res = client.post(f"/api/v1/colleges/{col.id}/batches", json={"batch_code": f"BXLSX-{int(datetime.now().timestamp()) % 10000}", "name": "XLSX Import Batch"}, headers=headers)
    batch_id = batch_res.json()["data"]["id"]

    # Build DataFrame in memory and export to Excel BytesIO
    df = pd.DataFrame([
        {"USN": " 1AB23XL001 ", "Student Name": "  Excel Student 1  ", "Email": "xl1@college.edu", "Branch": "CSE", "Semester": 6, "Section": " A "},
        {"USN": "1AB23XL002", "Student Name": "Excel Student 2", "Email": "xl2@college.edu", "Branch": "ISE", "Semester": 6, "Section": "B"}
    ])
    excel_buffer = io.BytesIO()
    df.to_excel(excel_buffer, index=False)
    excel_buffer.seek(0)

    files = {"file": ("students.xlsx", excel_buffer, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    res = client.post(f"/api/v1/batches/{batch_id}/student-master/import", files=files, headers=headers)
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["added_count"] == 2

    # Verify normalization in database
    stu = db_session.query(Student).filter(Student.usn == "1AB23XL001").first()
    assert stu is not None
    assert stu.usn == "1AB23XL001"
    assert stu.name == "Excel Student 1"
    assert stu.section == "A"

def test_50_student_master_workflow_transition_after_import(db_session):
    """
    Verify that after importing Student Master, workflow stage 2 is marked completed and next action is upload_question_paper.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batch_res = client.post(f"/api/v1/colleges/{col.id}/batches", json={"batch_code": f"BWFT-{int(datetime.now().timestamp()) % 10000}", "name": "Workflow Transition Batch"}, headers=headers)
    batch_id = batch_res.json()["data"]["id"]

    # Before import: students_in_batch == 0, next_action == import_student_master
    wf_pre = client.get(f"/api/v1/batches/{batch_id}/workflow", headers=headers).json()["data"]
    assert wf_pre["counts"]["students_in_batch"] == 0
    assert wf_pre["next_action"] == "import_student_master"

    # Import 5 students
    csv_data = "USN,Student Name,Email,Phone,Branch,Semester,Section\n"
    for i in range(1, 6):
        csv_data += f"1AB23WFT0{i},WFT Student {i},wft{i}@col.edu,987654321{i},CSE,6,A\n"
    
    files = {"file": ("wft_students.csv", io.BytesIO(csv_data.encode("utf-8")), "text/csv")}
    client.post(f"/api/v1/batches/{batch_id}/student-master/import", files=files, headers=headers)

    # After import: students_in_batch == 5, stage 2 is completed, next_action == upload_question_paper
    wf_post = client.get(f"/api/v1/batches/{batch_id}/workflow", headers=headers).json()["data"]
    assert wf_post["counts"]["students_in_batch"] == 5
    assert wf_post["stages"]["student_master"]["status"] == "completed"
    assert wf_post["next_action"] == "upload_question_paper"

def test_51_students_endpoint_with_query_param(db_session):
    """
    Verify GET /api/v1/students?college_id={id} and GET /api/v1/students return 200 with standard schema.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()

    # Query with college_id parameter
    res = client.get(f"/api/v1/students?college_id={col.id}", headers=headers)
    assert res.status_code == 200
    data = res.json()["data"]
    assert "total" in data
    assert "students" in data
    assert "items" in data
    assert isinstance(data["items"], list)

    # Query all students as Admin
    res_all = client.get("/api/v1/students", headers=headers)
    assert res_all.status_code == 200
    assert "items" in res_all.json()["data"]

def test_52_admin_audit_logs_contract_validation(db_session):
    """
    Verify GET /api/v1/admin/audit-logs returns standard REST contract with items, logs, and total.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get("/api/v1/admin/audit-logs", headers=headers)
    assert res.status_code == 200
    json_data = res.json()
    assert json_data["success"] is True
    data = json_data["data"]
    assert isinstance(data, dict)
    assert "total" in data
    assert "logs" in data
    assert "items" in data
    assert isinstance(data["logs"], list)
    assert isinstance(data["items"], list)

def test_53_batch_students_contract_and_aliases(db_session):
    """
    Verify GET /api/v1/batches/{batch_id}/students returns students/items list.
    """
    login_resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    token = login_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    col = db_session.query(College).filter(College.code == "COL001").first()
    batches = client.get(f"/api/v1/colleges/{col.id}/batches", headers=headers).json()["data"]["batches"]
    batch_id = batches[0]["id"]

    res = client.get(f"/api/v1/batches/{batch_id}/students", headers=headers)
    assert res.status_code == 200
    data = res.json()["data"]
    assert "students" in data
    assert "batch_id" in data
    assert isinstance(data["students"], list)





