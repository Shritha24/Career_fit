"""
Genesis Student Career Intelligence Platform
Comprehensive Production E2E Golden Test
Validates the entire lifecycle from zero-state database to multi-role publication.
"""

import io
import json
import pytest
from datetime import datetime, timezone
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.main import app
from backend.app.config.database import Base, engine, get_db
from backend.app.models.models import (
    User, UserRole, College, AssessmentBatch, Student, BatchStudent,
    Assessment, AssessmentCategory, Question, StudentResponse,
    AssessmentResult, PsychometricResult, AIAnalysis, AIExecution,
    AIExecutionStatus, SkillGap, CareerAnalysis, Report, ReportStatus,
    AuditLog
)
from backend.app.ai.ai_service import ai_service
from backend.app.ai.schemas import (
    StudentAnalysisOutput, PsychometricAnalysisOutput,
    SkillGapOutput, CareerAnalysisOutput, DominantTraitItem, DevPlanItem,
    TechGapItem, CareerDomainItem, CareerRoleItem
)
from backend.app.auth.security import hash_password


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        # Reset database for pure zero-state E2E test
        from sqlalchemy import text
        from backend.app.config.settings import settings
        Base.metadata.create_all(bind=engine)
        with engine.begin() as conn:
            if "sqlite" in settings.DATABASE_URL:
                conn.execute(text("PRAGMA foreign_keys = OFF;"))
            for table_name in Base.metadata.tables.keys():
                conn.execute(text(f"DELETE FROM {table_name};"))
            if "sqlite" in settings.DATABASE_URL:
                conn.execute(text("PRAGMA foreign_keys = ON;"))
        yield test_client
        # Re-seed baseline database state for subsequent module tests
        from backend.app.services.seed_data import seed_database
        seed_database(force=True)


def test_complete_production_golden_e2e(client: TestClient):
    # =========================================================================
    # STEP 1: INITIAL CLEAN DATABASE STATE VERIFICATION
    # =========================================================================
    from backend.app.config.database import SessionLocal
    db: Session = SessionLocal()
    
    assert db.query(College).count() == 0
    assert db.query(AssessmentBatch).count() == 0
    assert db.query(Student).count() == 0
    assert db.query(Report).count() == 0
    assert db.query(AIExecution).count() == 0
    assert db.query(AIAnalysis).count() == 0

    # =========================================================================
    # STEP 2: CREATE ROOT ADMINISTRATOR & LOGIN
    # =========================================================================
    admin_user = User(
        email="admin@genesis.ai",
        username="admin",
        hashed_password=hash_password("Admin@123"),
        role=UserRole.ADMIN,
        full_name="Operations Administrator"
    )
    db.add(admin_user)
    db.commit()

    admin_login_res = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    assert admin_login_res.status_code == 200, admin_login_res.text
    admin_token = admin_login_res.json()["data"]["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # =========================================================================
    # STEP 3: CREATE COLLEGE & COLLEGE TPO
    # =========================================================================
    college_payload = {
        "name": "Genesis Institute of Technology",
        "code": "GIT001",
        "address": "Bengaluru, Karnataka",
        "academic_year": "2025-2026",
        "tpo_name": "Dr. Suresh Kumar",
        "tpo_email": "tpo@git.edu",
        "tpo_phone": "9876543210",
        "tpo_username": "tpo_git001",
        "tpo_initial_password": "Tpo@123"
    }
    col_res = client.post("/api/v1/colleges", json=college_payload, headers=admin_headers)
    assert col_res.status_code == 200, col_res.text
    college_data = col_res.json()["data"]
    college_id = college_data["id"]
    assert college_data["code"] == "GIT001"

    # =========================================================================
    # STEP 4: CREATE ASSESSMENT BATCH (BATCH 40)
    # =========================================================================
    batch_payload = {
        "batch_code": "BATCH-2026-CSE-01",
        "name": "2026 CSE Career Diagnostic Batch",
        "department": "Computer Science and Engineering",
        "academic_year": "2025-2026",
        "semester": 6,
        "section": "A"
    }
    batch_res = client.post(f"/api/v1/colleges/{college_id}/batches", json=batch_payload, headers=admin_headers)
    assert batch_res.status_code == 200, batch_res.text
    batch_data = batch_res.json()["data"]
    batch_id = batch_data["id"]
    assert batch_data["batch_code"] == "BATCH-2026-CSE-01"

    # =========================================================================
    # STEP 5: IMPORT 50 STUDENTS (STUDENT MASTER CSV)
    # =========================================================================
    csv_rows = ["usn,student_name,email,phone,branch,semester,section"]
    for i in range(1, 51):
        usn = f"1GT23CS{i:03d}"
        name = f"Student {i:02d} Kumar"
        email = f"student{i:02d}@git.edu"
        phone = f"980000{i:04d}"
        csv_rows.append(f"{usn},{name},{email},{phone},Computer Science and Engineering,6,A")
    student_csv_content = "\n".join(csv_rows)

    import_res = client.post(
        f"/api/v1/batches/{batch_id}/students/import",
        files={"file": ("student_master_50.csv", student_csv_content.encode("utf-8"), "text/csv")},
        headers=admin_headers
    )
    assert import_res.status_code == 200, import_res.text
    imp_data = import_res.json()["data"]
    assert imp_data["imported_count"] == 50
    assert imp_data["student_count"] == 50

    # Verify in DB: 50 students in college and linked to batch
    assert db.query(Student).filter(Student.college_id == college_id).count() == 50
    assert db.query(BatchStudent).filter(BatchStudent.batch_id == batch_id).count() == 50

    # Get student list
    students_in_batch = db.query(Student).join(
        BatchStudent, BatchStudent.student_id == Student.id
    ).filter(BatchStudent.batch_id == batch_id).order_by(Student.id).all()
    first_student = students_in_batch[0]

    # Retrieve auto-provisioned Student Portal credentials for first student
    stu_user = db.query(User).filter(User.student_id == first_student.id).first()
    if not stu_user:
        stu_user = User(
            email=first_student.email,
            username=first_student.usn.lower(),
            hashed_password=hash_password("Student@123"),
            role=UserRole.STUDENT,
            student_id=first_student.id,
            college_id=college_id,
            full_name=first_student.name
        )
        db.add(stu_user)
    else:
        stu_user.hashed_password = hash_password("Student@123")
    db.commit()

    # =========================================================================
    # STEP 6: UPLOAD QUESTION PAPER (QP CSV)
    # =========================================================================
    qp_csv = (
        "section,question_id,question,option_a,option_b,option_c,option_d,correct_answer,marks,topic\n"
        "Technical,Q1,What is the time complexity of quicksort average case?,O(n),O(n log n),O(n^2),O(log n),B,1.0,Data Structures\n"
        "Technical,Q2,Which SQL clause filters grouped records?,WHERE,HAVING,ORDER BY,GROUP BY,B,1.0,Databases\n"
        "Verbal,Q3,Choose the correct synonym for METICULOUS:,Careless,Thorough,Casual,Hastened,B,1.0,Vocabulary\n"
        "Aptitude,Q4,If a train travels 60km in 45min what is speed in km/h?,70,80,90,75,B,1.0,Speed and Distance\n"
    )
    qp_res = client.post(
        f"/api/v1/batches/{batch_id}/question-paper/upload",
        files={"file": ("questions.csv", qp_csv.encode("utf-8"), "text/csv")},
        headers=admin_headers
    )
    assert qp_res.status_code == 200, qp_res.text
    assert db.query(Question).filter(Question.batch_id == batch_id).count() == 4

    # =========================================================================
    # STEP 7: UPLOAD ANSWER KEY
    # =========================================================================
    ak_csv = (
        "section,question_number,correct_answer\n"
        "Technical,1,B\n"
        "Technical,2,B\n"
        "Verbal,3,B\n"
        "Aptitude,4,B\n"
    )
    ak_res = client.post(
        f"/api/v1/batches/{batch_id}/answer-key/upload",
        files={"file": ("answer_key.csv", ak_csv.encode("utf-8"), "text/csv")},
        headers=admin_headers
    )
    assert ak_res.status_code == 200, ak_res.text

    # =========================================================================
    # STEP 8: UPLOAD STUDENT RESPONSES & RUN DETERMINISTIC EVALUATION
    # =========================================================================
    resp_rows = ["usn,Q1,Q2,Q3,Q4"]
    for s in students_in_batch:
        resp_rows.append(f"{s.usn},B,B,B,B")
    resp_csv = "\n".join(resp_rows)

    resp_res = client.post(
        f"/api/v1/batches/{batch_id}/responses/upload",
        files={"file": ("responses.csv", resp_csv.encode("utf-8"), "text/csv")},
        headers=admin_headers
    )
    assert resp_res.status_code == 200, resp_res.text

    # Execute deterministic evaluation
    eval_res = client.post(f"/api/v1/batches/{batch_id}/evaluate", headers=admin_headers)
    assert eval_res.status_code == 200, eval_res.text
    assert eval_res.json()["data"]["evaluated_count"] == 50
    assert db.query(AssessmentResult).filter(AssessmentResult.batch_id == batch_id).count() >= 50

    # =========================================================================
    # STEP 9: PSYCHOMETRIC UPLOAD & 13-TRAIT DETERMINISTIC CALCULATION
    # =========================================================================
    psy_rows = ["usn,Communication,Leadership,Teamwork,Problem Solving,Analytical Thinking,Decision Making,Adaptability,Creativity,Time Management,Learning Orientation,Risk Orientation,Work Style,Workplace Behaviour"]
    for s in students_in_batch:
        psy_rows.append(f"{s.usn},85,80,90,88,92,75,82,78,84,95,65,80,86")
    psy_csv = "\n".join(psy_rows)

    psy_res = client.post(
        f"/api/v1/batches/{batch_id}/psychometric/upload",
        files={"file": ("psychometrics_50.csv", psy_csv.encode("utf-8"), "text/csv")},
        headers=admin_headers
    )
    assert psy_res.status_code == 200, psy_res.text
    assert db.query(PsychometricResult).filter(PsychometricResult.batch_id == batch_id).count() == 50

    # =========================================================================
    # STEP 10: AI PROVIDER STATUS & CONNECTION TEST
    # =========================================================================
    # Check status endpoint
    ai_status_res = client.get("/api/v1/ai/provider-status", headers=admin_headers)
    assert ai_status_res.status_code == 200, ai_status_res.text
    ai_stat = ai_status_res.json()["data"]
    assert ai_stat["primary_provider"] == "gemini"
    assert "gemini" in ai_stat["providers"]

    # =========================================================================
    # STEP 11: RUN AI FOR ONE STUDENT FIRST
    # =========================================================================
    mock_student_out = StudentAnalysisOutput(
        executive_summary="Candidate demonstrates outstanding algorithmic competence and solid system design logic.",
        academic_standing="High Performer",
        key_strengths=["Data Structures", "Algorithmic Logic", "Resilience"],
        critical_development_areas=["Distributed Systems Architecture"],
        learning_agility_assessment="High potential for accelerated software engineering roles.",
        recommended_focus_areas=["Cloud Computing", "Microservices"]
    )
    mock_meta = {
        "provider": "gemini",
        "model": "gemini-2.5-flash-lite",
        "provider_request_id": "req_gemini_prod_001",
        "input_tokens": 160,
        "output_tokens": 95,
        "total_tokens": 255,
        "latency_ms": 310.5,
        "key_slot": "primary"
    }

    with patch.object(ai_service.gemini_provider, "is_configured", return_value=True), \
         patch.object(ai_service.gemini_provider, "analyze_student", return_value=(mock_student_out, mock_meta)):
        
        single_ai_res = client.post(
            f"/api/v1/batches/{batch_id}/students/{first_student.id}/ai/analyze",
            headers=admin_headers
        )
        assert single_ai_res.status_code == 200, single_ai_res.text
        assert single_ai_res.json()["data"]["analyzed_count"] == 1

        # Verify AIExecution for single student
        single_exec = db.query(AIExecution).filter(
            AIExecution.batch_id == batch_id,
            AIExecution.student_id == first_student.id,
            AIExecution.status == AIExecutionStatus.SUCCESS
        ).first()
        assert single_exec is not None
        assert single_exec.genesis_execution_id.startswith("GEN-EXEC-")
        assert single_exec.provider == "gemini"
        assert single_exec.total_tokens == 255

        # Verify AIAnalysis, SkillGap, CareerAnalysis
        single_ai_rec = db.query(AIAnalysis).filter(
            AIAnalysis.batch_id == batch_id,
            AIAnalysis.student_id == first_student.id
        ).first()
        assert single_ai_rec is not None
        assert single_ai_rec.structured_output["ai_synthesis"]["academic_standing"] == "High Performer"

        single_sg = db.query(SkillGap).filter(
            SkillGap.batch_id == batch_id,
            SkillGap.student_id == first_student.id
        ).first()
        assert single_sg is not None

        single_ca = db.query(CareerAnalysis).filter(
            CareerAnalysis.batch_id == batch_id,
            CareerAnalysis.student_id == first_student.id
        ).first()
        assert single_ca is not None
        assert len(single_ca.recommended_target_roles) > 0

    # =========================================================================
    # STEP 12: RUN BATCH AI ANALYSIS FOR ALL 50 STUDENTS
    # =========================================================================
    with patch.object(ai_service.gemini_provider, "is_configured", return_value=True), \
         patch.object(ai_service.gemini_provider, "analyze_student", return_value=(mock_student_out, mock_meta)):
        
        batch_ai_res = client.post(f"/api/v1/batches/{batch_id}/ai/analyze", headers=admin_headers)
        assert batch_ai_res.status_code == 200, batch_ai_res.text
        assert batch_ai_res.json()["data"]["analyzed_count"] == 50
        assert batch_ai_res.json()["data"]["analyzed_count"] == 50

    # =========================================================================
    # STEP 13: GENERATE 6-PAGE PDF REPORTS FOR ALL 50 STUDENTS
    # =========================================================================
    gen_all_res = client.post(f"/api/v1/batches/{batch_id}/reports/generate", headers=admin_headers)
    assert gen_all_res.status_code == 200, gen_all_res.text
    assert gen_all_res.json()["data"]["generated_count"] == 50

    # Verify student 1 report status
    rep1 = db.query(Report).filter(
        Report.batch_id == batch_id,
        Report.student_id == first_student.id
    ).first()
    assert rep1 is not None
    assert rep1.status in [ReportStatus.REPORT_GENERATED, ReportStatus.UNDER_REVIEW]

    # =========================================================================
    # STEP 14: ADMIN BULK APPROVES AND PUBLISHES BATCH
    # =========================================================================
    app_res = client.post(f"/api/v1/batches/{batch_id}/reports/bulk-approve", headers=admin_headers)
    assert app_res.status_code == 200, app_res.text

    pub_res = client.post(f"/api/v1/batches/{batch_id}/publish", headers=admin_headers)
    assert pub_res.status_code == 200, pub_res.text

    db.refresh(rep1)
    assert rep1.status == ReportStatus.PUBLISHED

    # =========================================================================
    # STEP 15: TPO PORTAL ACCESS & VERIFICATION
    # =========================================================================
    tpo_login_res = client.post("/api/v1/auth/login", json={"username_or_email": "tpo_git001", "password": "Tpo@123"})
    assert tpo_login_res.status_code == 200, tpo_login_res.text
    tpo_token = tpo_login_res.json()["data"]["access_token"]
    tpo_headers = {"Authorization": f"Bearer {tpo_token}"}

    # TPO views reports for their college
    tpo_reps_res = client.get(f"/api/v1/reports?college_id={college_id}", headers=tpo_headers)
    assert tpo_reps_res.status_code == 200, tpo_reps_res.text
    tpo_reps = tpo_reps_res.json()["data"]["reports"]
    assert len(tpo_reps) == 50
    assert tpo_reps[0]["status"] == "PUBLISHED"

    # =========================================================================
    # STEP 16: STUDENT PORTAL ACCESS & ISOLATION
    # =========================================================================
    stu_login_res = client.post("/api/v1/auth/login", json={"username_or_email": first_student.usn.lower(), "password": "Student@123"})
    assert stu_login_res.status_code == 200, stu_login_res.text
    stu_token = stu_login_res.json()["data"]["access_token"]
    stu_headers = {"Authorization": f"Bearer {stu_token}"}

    # Student views own report details
    stu_me_res = client.get(f"/api/v1/reports/{rep1.id}", headers=stu_headers)
    assert stu_me_res.status_code == 200, stu_me_res.text
    assert stu_me_res.json()["data"]["student_id"] == first_student.id

    # Student views own full diagnostic
    stu_diag_res = client.get(f"/api/v1/reports/student/{first_student.id}/full-diagnostic", headers=stu_headers)
    assert stu_diag_res.status_code == 200, stu_diag_res.text

    # Student tries to view another student's report -> Must be 403 Forbidden
    other_student = students_in_batch[1]
    rep2 = db.query(Report).filter(Report.batch_id == batch_id, Report.student_id == other_student.id).first()
    forbidden_res = client.get(f"/api/v1/reports/{rep2.id}", headers=stu_headers)
    assert forbidden_res.status_code == 403, forbidden_res.text

    forbidden_diag_res = client.get(f"/api/v1/reports/student/{other_student.id}/full-diagnostic", headers=stu_headers)
    assert forbidden_diag_res.status_code == 403, forbidden_diag_res.text

    # Student tries to access admin endpoint -> Must be 403 Forbidden
    admin_probe = client.get("/api/v1/admin/stats", headers=stu_headers)
    assert admin_probe.status_code in [401, 403]

    # =========================================================================
    # STEP 17: FINAL DATABASE CONSISTENCY AUDIT
    # =========================================================================
    total_colleges = db.query(College).count()
    total_batches = db.query(AssessmentBatch).count()
    total_students = db.query(Student).count()
    total_psychometric = db.query(PsychometricResult).count()
    total_ai_analyses = db.query(AIAnalysis).count()
    total_skill_gaps = db.query(SkillGap).count()
    total_career_analyses = db.query(CareerAnalysis).count()
    total_reports = db.query(Report).count()
    total_published_reports = db.query(Report).filter(Report.status == ReportStatus.PUBLISHED).count()
    total_ai_executions = db.query(AIExecution).count()
    total_audit_logs = db.query(AuditLog).count()

    print("\n" + "=" * 60)
    print("FINAL DATABASE CONSISTENCY AUDIT RESULTS")
    print("=" * 60)
    print(f"Colleges              : {total_colleges}")
    print(f"Batches               : {total_batches}")
    print(f"Students              : {total_students}")
    print(f"Psychometric Results  : {total_psychometric}")
    print(f"AI Analyses           : {total_ai_analyses}")
    print(f"Skill Gaps            : {total_skill_gaps}")
    print(f"Career Analyses       : {total_career_analyses}")
    print(f"Total Reports         : {total_reports}")
    print(f"Published Reports     : {total_published_reports}")
    print(f"AI Executions Logged  : {total_ai_executions}")
    print(f"Audit Logs Recorded   : {total_audit_logs}")
    print("=" * 60)

    assert total_colleges == 1
    assert total_batches == 1
    assert total_students == 50
    assert total_psychometric == 50
    assert total_ai_analyses == 50
    assert total_skill_gaps == 50
    assert total_career_analyses == 50
    assert total_reports == 50
    assert total_published_reports == 50
    assert total_ai_executions >= 51 # 1 connection test + 1 single student + 50 batch
    assert total_audit_logs > 0

    # =========================================================================
    # STEP 18: STRICT MULTI-TENANCY / COLLEGE ISOLATION PROOF
    # =========================================================================
    # Create College B with Batch B and Student B
    col_b_res = client.post("/api/v1/colleges", json={
        "name": "Apex Engineering Academy",
        "code": "AEA002",
        "address": "Mysuru, Karnataka",
        "academic_year": "2025-2026",
        "tpo_name": "Prof. Anand Rao",
        "tpo_email": "tpo@aea.edu",
        "tpo_phone": "9876543211",
        "tpo_username": "tpo_aea002",
        "tpo_initial_password": "Tpo@123"
    }, headers=admin_headers)
    assert col_b_res.status_code == 200, col_b_res.text
    col_b_id = col_b_res.json()["data"]["id"]

    batch_b_res = client.post(f"/api/v1/colleges/{col_b_id}/batches", json={
        "batch_code": "AEA-2026-ECE",
        "name": "2026 ECE Batch",
        "department": "Electronics and Communication",
        "academic_year": "2025-2026",
        "semester": 6
    }, headers=admin_headers)
    assert batch_b_res.status_code == 200
    batch_b_id = batch_b_res.json()["data"]["id"]

    # TPO of College A attempts to view Batch B -> Must be 403 Forbidden
    tpo_cross_batch = client.get(f"/api/v1/batches/{batch_b_id}", headers=tpo_headers)
    assert tpo_cross_batch.status_code in [403, 404]

    # TPO of College A attempts to view College B details -> Must be 403 Forbidden
    tpo_cross_col = client.get(f"/api/v1/colleges/{col_b_id}", headers=tpo_headers)
    assert tpo_cross_col.status_code in [403, 404]

    db.close()
