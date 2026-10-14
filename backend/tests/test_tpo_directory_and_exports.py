import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.config.database import get_db, SessionLocal
from backend.app.models.models import (
    User, UserRole, College, AssessmentBatch as Batch, Student,
    BatchStudent, Assessment, AssessmentCategory, AssessmentResult,
    Report, ReportStatus
)
from backend.app.auth.security import hash_password, create_access_token

client = TestClient(app)

@pytest.fixture(scope="module")
def setup_directory_data():
    db = SessionLocal()
    try:
        # Create test college
        college = College(
            name="Apex Institute of Technology",
            code="APEX",
            academic_year="2025-2026",
            tpo_name="Dr. Placement Officer",
            tpo_email="tpo@apex.edu",
            tpo_phone="9876543210"
        )
        db.add(college)
        db.flush()

        # Create TPO user
        tpo_user = User(
            email="tpo@apex.edu",
            username="apex_tpo",
            hashed_password=hash_password("ApexTPO@2026!"),
            full_name="Dr. Placement Officer",
            role=UserRole.TPO,
            college_id=college.id,
            is_active=True
        )
        db.add(tpo_user)

        # Create Batch
        batch = Batch(
            college_id=college.id,
            batch_code="APEX-2026-CS",
            name="CSE 2026 Batch A",
            is_published=True
        )
        db.add(batch)
        db.flush()

        # Create 3 Students
        # Student 1: High scorer, CSE, Sem 6
        s1 = Student(
            college_id=college.id,
            student_code="APEX-1AP21CS001",
            usn="1AP21CS001",
            name="Aarav Sharma",
            email="aarav@apex.edu",
            department="Computer Science and Engineering",
            semester=6,
            section="A",
            academic_year="2025-2026"
        )
        # Student 2: Formula injection test name & medium scorer
        s2 = Student(
            college_id=college.id,
            student_code="APEX-1AP21CS002",
            usn="1AP21CS002",
            name="=SUM(1,2) Injected",
            email="test@apex.edu",
            department="Computer Science and Engineering",
            semester=6,
            section="A",
            academic_year="2025-2026"
        )
        # Student 3: IS Department, Sem 4, Pending
        s3 = Student(
            college_id=college.id,
            student_code="APEX-1AP23IS001",
            usn="1AP23IS001",
            name="Bhavya Patel",
            email="bhavya@apex.edu",
            department="Information Science and Engineering",
            semester=4,
            section="B",
            academic_year="2025-2026"
        )
        db.add_all([s1, s2, s3])
        db.flush()

        # Add to BatchStudent
        bs1 = BatchStudent(batch_id=batch.id, student_id=s1.id, usn_snapshot=s1.usn, name_snapshot=s1.name, email_snapshot=s1.email, department_snapshot=s1.department, semester_snapshot=s1.semester)
        bs2 = BatchStudent(batch_id=batch.id, student_id=s2.id, usn_snapshot=s2.usn, name_snapshot=s2.name, email_snapshot=s2.email, department_snapshot=s2.department, semester_snapshot=s2.semester)
        bs3 = BatchStudent(batch_id=batch.id, student_id=s3.id, usn_snapshot=s3.usn, name_snapshot=s3.name, email_snapshot=s3.email, department_snapshot=s3.department, semester_snapshot=s3.semester)
        db.add_all([bs1, bs2, bs3])

        # Add Assessments & Results for S1 and S2
        a_tech = Assessment(college_id=college.id, title="Technical", category=AssessmentCategory.TECHNICAL, total_marks=20)
        a_verb = Assessment(college_id=college.id, title="Verbal", category=AssessmentCategory.VERBAL, total_marks=20)
        a_apt = Assessment(college_id=college.id, title="Aptitude", category=AssessmentCategory.APTITUDE, total_marks=20)
        db.add_all([a_tech, a_verb, a_apt])
        db.flush()

        # S1: Tech 18, Verb 16, Apt 19 = 53
        r1_t = AssessmentResult(assessment_id=a_tech.id, student_id=s1.id, batch_id=batch.id, score=18.0, max_score=20.0)
        r1_v = AssessmentResult(assessment_id=a_verb.id, student_id=s1.id, batch_id=batch.id, score=16.0, max_score=20.0)
        r1_a = AssessmentResult(assessment_id=a_apt.id, student_id=s1.id, batch_id=batch.id, score=19.0, max_score=20.0)

        # S2: Tech 10, Verb 12, Apt 10 = 32
        r2_t = AssessmentResult(assessment_id=a_tech.id, student_id=s2.id, batch_id=batch.id, score=10.0, max_score=20.0)
        r2_v = AssessmentResult(assessment_id=a_verb.id, student_id=s2.id, batch_id=batch.id, score=12.0, max_score=20.0)
        r2_a = AssessmentResult(assessment_id=a_apt.id, student_id=s2.id, batch_id=batch.id, score=10.0, max_score=20.0)

        db.add_all([r1_t, r1_v, r1_a, r2_t, r2_v, r2_a])

        # Report for S1: Published
        rep1 = Report(college_id=college.id, batch_id=batch.id, student_id=s1.id, status=ReportStatus.PUBLISHED)
        db.add(rep1)

        db.commit()

        token = create_access_token(data={"sub": tpo_user.username, "role": "tpo", "user_id": tpo_user.id, "college_id": college.id})

        yield {
            "college_id": college.id,
            "batch_id": batch.id,
            "tpo_token": token,
            "s1_id": s1.id,
            "s2_id": s2.id,
            "s3_id": s3.id
        }
    finally:
        db.close()

def test_tpo_directory_retrieval_and_filtering(setup_directory_data):
    data = setup_directory_data
    headers = {"Authorization": f"Bearer {data['tpo_token']}"}

    # 1. Fetch all students for college
    res = client.get(f"/api/v1/colleges/{data['college_id']}/students", headers=headers)
    assert res.status_code == 200
    res_data = res.json()["data"]
    assert len(res_data["students"]) == 3

    # 2. Filter by department
    res_dept = client.get(f"/api/v1/colleges/{data['college_id']}/students?department=Computer Science and Engineering", headers=headers)
    assert res_dept.status_code == 200
    st_list = res_dept.json()["data"]["students"]
    assert len(st_list) == 2
    assert all(s["department"] == "Computer Science and Engineering" for s in st_list)

    # 3. Filter by semester
    res_sem = client.get(f"/api/v1/colleges/{data['college_id']}/students?semester=4", headers=headers)
    assert res_sem.status_code == 200
    st_list_sem = res_sem.json()["data"]["students"]
    assert len(st_list_sem) == 1
    assert st_list_sem[0]["usn"] == "1AP23IS001"

    # 4. Filter by assessment_status
    res_ass = client.get(f"/api/v1/colleges/{data['college_id']}/students?assessment_status=COMPLETED", headers=headers)
    assert res_ass.status_code == 200
    assert len(res_ass.json()["data"]["students"]) == 2

    res_pend = client.get(f"/api/v1/colleges/{data['college_id']}/students?assessment_status=PENDING", headers=headers)
    assert res_pend.status_code == 200
    assert len(res_pend.json()["data"]["students"]) == 1

def test_tpo_directory_sorting(setup_directory_data):
    data = setup_directory_data
    headers = {"Authorization": f"Bearer {data['tpo_token']}"}

    # Sort by overall_score desc
    res_sort = client.get(f"/api/v1/colleges/{data['college_id']}/students?sort_by=overall_score&sort_order=desc", headers=headers)
    assert res_sort.status_code == 200
    students = res_sort.json()["data"]["students"]
    assert len(students) == 3
    # Top should be Aarav (53), then Injected (32), then Bhavya (0)
    assert students[0]["overall_score"] == 53.0
    assert students[1]["overall_score"] == 32.0
    assert students[2]["overall_score"] == 0.0

def test_tpo_directory_csv_export_and_formula_injection_protection(setup_directory_data):
    data = setup_directory_data
    headers = {"Authorization": f"Bearer {data['tpo_token']}"}

    res_csv = client.get(f"/api/v1/colleges/{data['college_id']}/students/export-csv", headers=headers)
    assert res_csv.status_code == 200
    assert "text/csv" in res_csv.headers["content-type"]
    csv_text = res_csv.text

    # Check headers
    assert "Student Name,USN,Email,Department,Semester" in csv_text
    assert "Technical Score,Technical Max,Technical %,Verbal Score" in csv_text

    # Check formula injection escaping: =SUM(1,2) Injected must start with '=
    assert "'=SUM(1,2) Injected" in csv_text

def test_tpo_directory_xlsx_export(setup_directory_data):
    data = setup_directory_data
    headers = {"Authorization": f"Bearer {data['tpo_token']}"}

    res_xlsx = client.get(f"/api/v1/colleges/{data['college_id']}/students/export-xlsx", headers=headers)
    assert res_xlsx.status_code == 200
    assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in res_xlsx.headers["content-type"]
    assert len(res_xlsx.content) > 1000  # Valid binary Excel file
