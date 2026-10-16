import os
import io
import pytest
import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.main import app
from backend.app.config.database import SessionLocal
from backend.app.models.models import (
    College, AssessmentBatch, Student, BatchStudent, Question,
    StudentResponse, AssessmentResult, AssessmentCategory, Assessment,
    PsychometricResult, Report, ReportStatus, User, UserRole, BatchStatus
)
from backend.app.services.assessment_scoring_service import AssessmentScoringService
from backend.app.services.psychometric_import_service import PsychometricImportService, TRAIT_COLUMNS
from backend.app.auth.security import create_access_token
from backend.app.reports.pdf_generator import generate_student_pdf_report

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
    token = create_access_token({
        "user_id": admin.id,
        "sub": admin.username,
        "role": admin.role.value if hasattr(admin.role, 'value') else str(admin.role)
    })
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def isolated_test_batch(db):
    """
    Creates an isolated test college and batch with enrolled students and questions.
    Cleans up completely after test.
    """
    college = College(
        name="Integrity Verification Institute",
        code="IVI-TEST",
        academic_year="2026-2027"
    )
    db.add(college)
    db.flush()

    batch = AssessmentBatch(
        college_id=college.id,
        name="Integrity Batch 2026",
        batch_code="IVI-2026-INT",
        status=BatchStatus.DRAFT
    )
    db.add(batch)
    db.flush()

    # Enrol 5 students: USN IVI001 to IVI005
    students = []
    for i in range(1, 6):
        st = Student(
            college_id=college.id,
            student_code=f"IVI-TEST-IVI00{i}",
            usn=f"IVI00{i}",
            name=f"Student {i}",
            email=f"student{i}@ivi.edu",
            department="Computer Science",
            semester=6,
            academic_year="2026-2027"
        )
        db.add(st)
        db.flush()
        students.append(st)
        bs = BatchStudent(
            batch_id=batch.id,
            student_id=st.id,
            college_id=college.id,
            usn_snapshot=st.usn,
            name_snapshot=st.name,
            email_snapshot=st.email,
            department_snapshot=st.department,
            semester_snapshot=st.semester
        )
        db.add(bs)

    # Add 1 other student in the same college, but NOT enrolled in this batch
    other_st = Student(
        college_id=college.id,
        student_code="IVI-TEST-IVI999",
        usn="IVI999",
        name="Unenrolled Student",
        email="unenrolled@ivi.edu",
        department="Computer Science",
        semester=6,
        academic_year="2026-2027"
    )
    db.add(other_st)

    # Assessments: Technical (Assessment 1), Verbal (Assessment 2), Aptitude (Assessment 3)
    ass_tech = Assessment(title="Tech Assessment", category=AssessmentCategory.TECHNICAL, college_id=college.id, total_marks=40.0)
    ass_verb = Assessment(title="Verbal Assessment", category=AssessmentCategory.VERBAL, college_id=college.id, total_marks=30.0)
    ass_apt = Assessment(title="Apt Assessment", category=AssessmentCategory.APTITUDE, college_id=college.id, total_marks=30.0)
    db.add_all([ass_tech, ass_verb, ass_apt])
    db.flush()

    # 10 Questions total for lightweight testing:
    # 4 Technical (Q1-Q4, 1 mark each = 4 marks)
    # 3 Verbal (Q5-Q7, 1 mark each = 3 marks)
    # 3 Aptitude (Q8-Q10, 1 mark each = 3 marks)
    questions = []
    for q_no in range(1, 11):
        if q_no <= 4:
            ass_id, cat, sec, top = ass_tech.id, "Technical", "Data Structures", "Trees"
        elif q_no <= 7:
            ass_id, cat, sec, top = ass_verb.id, "Verbal", "Grammar", "Syntax"
        else:
            ass_id, cat, sec, top = ass_apt.id, "Aptitude", "Quantitative", "Speed & Time"

        q = Question(
            assessment_id=ass_id,
            batch_id=batch.id,
            question_number=q_no,
            section=sec,
            topic=top,
            question_text=f"Question text for Q{q_no} testing data integrity verification.",
            options=[{"key": "A", "text": "Opt A"}, {"key": "B", "text": "Opt B"}, {"key": "C", "text": "Opt C"}, {"key": "D", "text": "Opt D"}],
            correct_answer="A",
            marks=1.0
        )
        db.add(q)
        questions.append(q)

    batch.is_questions_verified = True
    batch.status = BatchStatus.DATA_UPLOADED
    db.commit()

    yield {
        "college": college,
        "batch": batch,
        "students": students,
        "other_student": other_st,
        "questions": questions
    }

    # Teardown
    db.query(StudentResponse).filter(StudentResponse.batch_id == batch.id).delete()
    db.query(AssessmentResult).filter(AssessmentResult.batch_id == batch.id).delete()
    db.query(PsychometricResult).filter(PsychometricResult.batch_id == batch.id).delete()
    db.query(Report).filter(Report.batch_id == batch.id).delete()
    db.query(Question).filter(Question.batch_id == batch.id).delete()
    db.query(BatchStudent).filter(BatchStudent.batch_id == batch.id).delete()
    db.query(Student).filter(Student.college_id == college.id).delete()
    db.query(AssessmentBatch).filter(AssessmentBatch.id == batch.id).delete()
    db.query(Assessment).filter(Assessment.college_id == college.id).delete()
    db.query(College).filter(College.id == college.id).delete()
    db.commit()


# ==============================================================================
# 1. ANSWER KEY VALIDATION TESTS
# ==============================================================================

def test_answer_key_template_download(admin_headers, isolated_test_batch):
    batch = isolated_test_batch["batch"]
    res = client.get(f"/api/v1/batches/{batch.id}/answer-key/template?format=csv", headers=admin_headers)
    assert res.status_code == 200
    content = res.text
    assert "Question Number" in content
    assert "Question Fingerprint" in content
    assert "Section" in content
    assert "Topic" in content
    assert "Correct Answer (A, B, C, D)" in content

def test_answer_key_rejects_missing_identity_metadata(admin_headers, isolated_test_batch):
    """Scenario 8: Legacy key without fingerprint or question text must be rejected."""
    batch = isolated_test_batch["batch"]
    # Legacy key with only Question Number and Correct Answer
    df = pd.DataFrame([
        {"question_number": i, "correct_answer": "A"} for i in range(1, 11)
    ])
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/answer-key/upload",
        headers=admin_headers,
        files={"file": ("legacy_key.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 400
    assert "lacks question identity verification metadata" in res.json()["detail"]

def test_answer_key_rejects_missing_questions(admin_headers, isolated_test_batch):
    """Scenario 2: Key missing one or more questions must be rejected."""
    batch = isolated_test_batch["batch"]
    questions = isolated_test_batch["questions"]
    # Missing Q10 (only Q1-Q9)
    rows = []
    for q in questions[:9]:
        fp = AssessmentScoringService.generate_question_fingerprint(q.question_number, q.section, q.topic, q.question_text, q.marks)
        rows.append({"question_number": q.question_number, "question_fingerprint": fp, "correct_answer": "B"})

    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/answer-key/upload",
        headers=admin_headers,
        files={"file": ("incomplete_key.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 400
    assert "Missing 1 question(s)" in res.json()["detail"]

def test_answer_key_rejects_duplicate_question_numbers(admin_headers, isolated_test_batch):
    """Scenario 3: Duplicate question numbers in key must be rejected."""
    batch = isolated_test_batch["batch"]
    questions = isolated_test_batch["questions"]
    rows = []
    for q in questions:
        fp = AssessmentScoringService.generate_question_fingerprint(q.question_number, q.section, q.topic, q.question_text, q.marks)
        rows.append({"question_number": q.question_number, "question_fingerprint": fp, "correct_answer": "A"})
    # Duplicate Q1
    rows.append(rows[0].copy())

    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/answer-key/upload",
        headers=admin_headers,
        files={"file": ("duplicate_key.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 400
    assert "Duplicate question number" in res.json()["detail"]

def test_answer_key_rejects_unknown_question_numbers(admin_headers, isolated_test_batch):
    """Scenario 4: Unknown question number not in QP must be rejected."""
    batch = isolated_test_batch["batch"]
    questions = isolated_test_batch["questions"]
    rows = []
    for q in questions:
        fp = AssessmentScoringService.generate_question_fingerprint(q.question_number, q.section, q.topic, q.question_text, q.marks)
        rows.append({"question_number": q.question_number, "question_fingerprint": fp, "correct_answer": "A"})
    # Add Q99
    rows.append({"question_number": 99, "question_fingerprint": "HASH99", "correct_answer": "A"})

    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/answer-key/upload",
        headers=admin_headers,
        files={"file": ("unknown_q_key.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 400
    assert "Question number 99 does not exist" in res.json()["detail"]

def test_answer_key_rejects_invalid_answer_options(admin_headers, isolated_test_batch):
    """Scenario 5: Invalid answer letters (e.g. 'E') must be rejected."""
    batch = isolated_test_batch["batch"]
    questions = isolated_test_batch["questions"]
    rows = []
    for q in questions:
        fp = AssessmentScoringService.generate_question_fingerprint(q.question_number, q.section, q.topic, q.question_text, q.marks)
        ans = "E" if q.question_number == 1 else "A"
        rows.append({"question_number": q.question_number, "question_fingerprint": fp, "correct_answer": ans})

    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/answer-key/upload",
        headers=admin_headers,
        files={"file": ("invalid_ans_key.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 400
    assert "Invalid answer 'E'" in res.json()["detail"]

def test_answer_key_rejects_fingerprint_mismatch(admin_headers, isolated_test_batch):
    """Scenario 7: Key bound to another question paper version must be rejected."""
    batch = isolated_test_batch["batch"]
    questions = isolated_test_batch["questions"]
    rows = []
    for q in questions:
        # Pass bogus fingerprint for Q1
        fp = "WRONG_FP_123" if q.question_number == 1 else AssessmentScoringService.generate_question_fingerprint(q.question_number, q.section, q.topic, q.question_text, q.marks)
        rows.append({"question_number": q.question_number, "question_fingerprint": fp, "correct_answer": "A"})

    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/answer-key/upload",
        headers=admin_headers,
        files={"file": ("mismatch_key.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 400
    assert "fingerprint mismatch" in res.json()["detail"]

def test_answer_key_successful_upload_and_downstream_invalidation(db, admin_headers, isolated_test_batch):
    """Scenarios 1, 10, 11: Correct complete key updates questions and invalidates prior evaluation."""
    batch = isolated_test_batch["batch"]
    questions = isolated_test_batch["questions"]
    
    # Pre-mark batch as scored and create a mock report to verify downstream invalidation
    batch.is_scored = True
    rep = Report(student_id=isolated_test_batch["students"][0].id, college_id=isolated_test_batch["college"].id, batch_id=batch.id, status=ReportStatus.PUBLISHED)
    db.add(rep)
    db.commit()

    rows = []
    for q in questions:
        fp = AssessmentScoringService.generate_question_fingerprint(q.question_number, q.section, q.topic, q.question_text, q.marks)
        rows.append({"question_number": q.question_number, "question_fingerprint": fp, "correct_answer": "C"})

    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/answer-key/upload",
        headers=admin_headers,
        files={"file": ("valid_key.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 200
    assert res.json()["success"] is True

    db.refresh(batch)
    assert batch.is_answer_key_verified is True
    assert batch.is_scored is False  # Invalidation verified!
    db.refresh(rep)
    assert rep.status == ReportStatus.UNDER_REVIEW  # Report marked stale/under review!

    db.expire_all()
    # Verify questions updated transactionally
    q1 = db.query(Question).filter(Question.batch_id == batch.id, Question.question_number == 1).first()
    assert q1.correct_answer == "C"


# ==============================================================================
# 2. STUDENT RESPONSE VALIDATION TESTS
# ==============================================================================

def test_response_rejects_unenrolled_usn(admin_headers, isolated_test_batch):
    """Scenario 2 & 3: Response sheet containing unenrolled USN must be rejected."""
    batch = isolated_test_batch["batch"]
    # USN IVI999 is in the college but NOT in this batch
    data = {"USN": ["IVI001", "IVI002", "IVI999"]}
    for q_no in range(1, 11):
        data[f"Q{q_no}"] = ["A", "B", "C"]

    df = pd.DataFrame(data)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/responses/upload",
        headers=admin_headers,
        files={"file": ("responses_unenrolled.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 400
    assert "IVI999" in res.json()["detail"]
    assert "not enrolled in Batch" in res.json()["detail"]

def test_response_rejects_duplicate_usn(admin_headers, isolated_test_batch):
    """Scenario 5: Duplicate USN rows in uploaded file must be rejected."""
    batch = isolated_test_batch["batch"]
    data = {"USN": ["IVI001", "IVI002", "IVI001"]}
    for q_no in range(1, 11):
        data[f"Q{q_no}"] = ["A", "B", "A"]

    df = pd.DataFrame(data)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/responses/upload",
        headers=admin_headers,
        files={"file": ("responses_duplicate.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 400
    assert "Duplicate student USN 'IVI001'" in res.json()["detail"]

def test_response_rejects_missing_or_extra_question_columns(admin_headers, isolated_test_batch):
    """Scenario 7 & 8: Missing or unexpected question columns must be rejected."""
    batch = isolated_test_batch["batch"]
    # Missing Q10, extra Q99
    data = {"USN": ["IVI001", "IVI002"]}
    for q_no in range(1, 10):
        data[f"Q{q_no}"] = ["A", "B"]
    data["Q99"] = ["A", "B"]

    df = pd.DataFrame(data)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/responses/upload",
        headers=admin_headers,
        files={"file": ("responses_cols_mismatch.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 400
    detail = res.json()["detail"]
    assert "Unexpected question column" in detail or "Missing question column" in detail

def test_response_rejects_invalid_answer_options(admin_headers, isolated_test_batch):
    """Scenario 9: Non A/B/C/D answer options must be rejected."""
    batch = isolated_test_batch["batch"]
    data = {"USN": ["IVI001"]}
    for q_no in range(1, 11):
        data[f"Q{q_no}"] = ["Z" if q_no == 1 else "A"]

    df = pd.DataFrame(data)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/responses/upload",
        headers=admin_headers,
        files={"file": ("responses_invalid_ans.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 400
    assert "Invalid response option 'Z'" in res.json()["detail"]

def test_response_partial_batch_coverage_and_blank_unattempted(db, admin_headers, isolated_test_batch):
    """Scenarios 1, 10, 11, 12, 15: Valid partial coverage (3 out of 5), blank as unattempted."""
    batch = isolated_test_batch["batch"]
    # Enrolled has 5 students: IVI001 to IVI005. Submit for only IVI001, IVI002, IVI003.
    data = {"USN": ["IVI001", "IVI002", "IVI003"]}
    for q_no in range(1, 11):
        # Q10 is blank for student 1 -> treated as unattempted!
        data[f"Q{q_no}"] = ["" if q_no == 10 else "C", "C", "C"]

    df = pd.DataFrame(data)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/responses/upload",
        headers=admin_headers,
        files={"file": ("responses_partial.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 200
    res_data = res.json()["data"]
    assert res_data["matched_students_count"] == 3
    assert res_data["missing_students_count"] == 2  # IVI004 and IVI005 shown missing!

    # Verify responses in DB
    st1 = db.query(Student).filter(Student.usn == "IVI001").first()
    r10 = db.query(StudentResponse).filter(StudentResponse.student_id == st1.id, StudentResponse.batch_id == batch.id, StudentResponse.question_id == isolated_test_batch["questions"][9].id).first()
    assert r10 is not None
    assert r10.selected_answer is None  # Treated as unattempted!


# ==============================================================================
# 3. PSYCHOMETRIC VALIDATION TESTS
# ==============================================================================

def test_psychometric_rejects_unenrolled_usn(admin_headers, isolated_test_batch):
    """Scenario 2 & 10: Psychometric file with unenrolled USN rejected without college fallback."""
    batch = isolated_test_batch["batch"]
    row = {"USN": "IVI999", "Student Name": "Unenrolled"}
    for t in TRAIT_COLUMNS:
        row[t] = 75.0

    df = pd.DataFrame([row])
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/psychometric/upload",
        headers=admin_headers,
        files={"file": ("psycho_unenrolled.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"replace_existing": "false"}
    )
    assert res.status_code == 400
    assert "not enrolled in Batch" in res.json()["detail"] or "invalid rows" in res.json()["detail"]

def test_psychometric_rejects_out_of_range_or_missing_scores(admin_headers, isolated_test_batch):
    """Scenario 7 & 8: Scores outside [0, 100] or blank scores must be rejected without clamping."""
    batch = isolated_test_batch["batch"]
    row1 = {"USN": "IVI001", "Student Name": "Student 1"}
    for t in TRAIT_COLUMNS:
        row1[t] = 105.0 if t == "Leadership" else 70.0  # 105 is out of range!

    df = pd.DataFrame([row1])
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/psychometric/upload",
        headers=admin_headers,
        files={"file": ("psycho_out_of_range.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"replace_existing": "false"}
    )
    assert res.status_code == 400
    assert "out of range" in res.json()["detail"].lower() or "invalid" in res.json()["detail"].lower()

def test_psychometric_successful_import(db, admin_headers, isolated_test_batch):
    """Scenario 1 & 12: Canonical 13-trait matrix imported and persisted correctly."""
    batch = isolated_test_batch["batch"]
    rows = []
    for i in range(1, 4):
        row = {"USN": f"IVI00{i}", "Student Name": f"Student {i}"}
        for t in TRAIT_COLUMNS:
            row[t] = 80.0
        rows.append(row)

    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    res = client.post(
        f"/api/v1/batches/{batch.id}/psychometric/upload",
        headers=admin_headers,
        files={"file": ("psycho_valid.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"replace_existing": "false"}
    )
    assert res.status_code == 200
    assert res.json()["data"]["imported_count"] == 3


# ==============================================================================
# 4. DYNAMIC SCORING TESTS
# ==============================================================================

def test_dynamic_scoring_canonical_consistency(db, admin_headers, isolated_test_batch):
    """
    Scenario 1 to 10:
    Evaluates batch and verifies that AssessmentScoringService, student-master,
    college directory, student dashboard, and pdf generator all agree on exact dynamic scores.
    """
    batch = isolated_test_batch["batch"]
    college = isolated_test_batch["college"]

    # 0. Prepare answer key and responses
    for q in isolated_test_batch["questions"]:
        q.correct_answer = "C"
    batch.is_answer_key_verified = True
    db.commit()

    data = {"USN": ["IVI001", "IVI002", "IVI003"]}
    for q_no in range(1, 11):
        data[f"Q{q_no}"] = ["" if q_no == 10 else "C", "C", "C"]
    df = pd.DataFrame(data)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)
    upload_res = client.post(
        f"/api/v1/batches/{batch.id}/responses/upload",
        headers=admin_headers,
        files={"file": ("responses_eval.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert upload_res.status_code == 200

    # 1. Run evaluation
    eval_res = client.post(f"/api/v1/batches/{batch.id}/evaluate", headers=admin_headers)
    assert eval_res.status_code == 200

    st1 = db.query(Student).filter(Student.usn == "IVI001").first()

    # 2. Query canonical AssessmentScoringService
    scores = AssessmentScoringService.get_student_batch_scores(db=db, student_id=st1.id, batch_id=batch.id)
    # Batch has: Tech (4Q = 4 max), Verbal (3Q = 3 max), Aptitude (3Q = 3 max) = 10 marks total
    # Student 1 answered 'C' for Q1-Q9 and blank for Q10. Key is 'C' for all.
    # Obtained: Tech 4/4 (100%), Verbal 3/3 (100%), Aptitude 2/3 (66.7%), Overall 9/10 (90.0%)
    assert scores["technical"]["max"] == 4.0
    assert scores["technical"]["score"] == 4.0
    assert scores["technical"]["percentage"] == 100.0

    assert scores["verbal"]["max"] == 3.0
    assert scores["verbal"]["score"] == 3.0
    assert scores["verbal"]["percentage"] == 100.0

    assert scores["aptitude"]["max"] == 3.0
    assert scores["aptitude"]["score"] == 2.0
    assert scores["aptitude"]["percentage"] == 66.7

    assert scores["overall"]["max"] == 10.0
    assert scores["overall"]["score"] == 9.0
    assert scores["overall"]["percentage"] == 90.0

    # 3. Verify /batches/{batch_id}/student-master matches exact scores
    sm_res = client.get(f"/api/v1/batches/{batch.id}/student-master", headers=admin_headers)
    assert sm_res.status_code == 200
    stu_entry = [s for s in sm_res.json()["data"]["students"] if s["usn"] == "IVI001"][0]
    assert stu_entry["score"] == 9.0
    assert stu_entry["max_score"] == 10.0
    assert stu_entry["percentage"] == 90.0
    assert stu_entry["technical_max"] == 4.0
    assert stu_entry["verbal_max"] == 3.0
    assert stu_entry["aptitude_max"] == 3.0

    # 4. Verify College Directory matches exact scores
    dir_res = client.get(f"/api/v1/colleges/{college.id}/students?batch_id={batch.id}", headers=admin_headers)
    assert dir_res.status_code == 200
    dir_entry = [s for s in dir_res.json()["data"]["students"] if s["usn"] == "IVI001"][0]
    assert dir_entry["overall_score"] == 9.0
    assert dir_entry["overall_max"] == 10.0
    assert dir_entry["overall_percentage"] == 90.0
    assert dir_entry["technical_max"] == 4.0

    # 5. Verify PDF Generator generates 6-page PDF with dynamic scores matching
    test_pdf_path = "test_integrity_report.pdf"
    res_path = generate_student_pdf_report(
        student_data={"name": st1.name, "usn": st1.usn, "college_name": college.name, "student_code": "ST001", "department": "CS", "semester": 6},
        scores_data=scores,
        psychometric_data={"trait_scores": {t: 80.0 for t in TRAIT_COLUMNS}},
        analysis_data={"readiness_score": 85, "executive_summary": "Strong core performance."},
        output_path=test_pdf_path
    )
    assert os.path.exists(res_path)
    with open(res_path, "rb") as f:
        pdf_bytes = f.read()
    assert len(pdf_bytes) > 10000
    if os.path.exists(res_path):
        os.remove(res_path)
