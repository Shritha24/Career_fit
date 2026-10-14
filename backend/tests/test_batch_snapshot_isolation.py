import io
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from backend.app.main import app
from backend.app.models.models import College, User, UserRole, AssessmentBatch, BatchStatus, Student, BatchStudent
from backend.app.auth.security import hash_password

client = TestClient(app)

def test_batch_snapshot_isolation_two_batch_lifecycle(db_session: Session):
    """
    Mandatory Two-Batch Snapshot Isolation Test:
    Verifies that importing or updating a student's roster details in Batch B
    never mutates or corrupts the student's details in Batch A.
    """
    # 1. Setup Test College
    college = College(
        name="Snapshot Verification Institute",
        code="SVI",
        academic_year="2025-2026",
        tpo_name="TPO SVI",
        tpo_email="tpo_svi@example.com"
    )
    db_session.add(college)
    db_session.flush()

    # Create Admin User
    admin_user = User(
        email="admin_svi@example.com",
        username="admin_svi_user",
        hashed_password=hash_password("AdminPass123!"),
        role=UserRole.ADMIN,
        is_active=True
    )
    # Create TPO User
    tpo_user = User(
        email="tpo_svi@example.com",
        username="tpo_svi_user",
        hashed_password=hash_password("TpoPass123!"),
        role=UserRole.TPO,
        college_id=college.id,
        is_active=True
    )
    db_session.add_all([admin_user, tpo_user])

    # 2. Create Batch A and Batch B
    batch_a = AssessmentBatch(
        college_id=college.id,
        batch_code="SVI-2026-BATCH-A",
        name="Semester 6 Assessment",
        assessment_date="2026-03-15",
        assessment_types=["Technical", "Verbal", "Aptitude"],
        status=BatchStatus.DRAFT,
        is_published=False,
        stats={}
    )
    batch_b = AssessmentBatch(
        college_id=college.id,
        batch_code="SVI-2026-BATCH-B",
        name="Semester 7 Assessment",
        assessment_date="2026-09-20",
        assessment_types=["Technical", "Verbal", "Aptitude"],
        status=BatchStatus.DRAFT,
        is_published=False,
        stats={}
    )
    db_session.add_all([batch_a, batch_b])
    db_session.commit()

    # Login as Admin
    admin_login = client.post("/api/v1/auth/login", json={
        "username": "admin_svi_user",
        "password": "AdminPass123!"
    })
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["data"]["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Login as TPO
    tpo_login = client.post("/api/v1/auth/login", json={
        "username": "tpo_svi_user",
        "password": "TpoPass123!"
    })
    assert tpo_login.status_code == 200
    tpo_token = tpo_login.json()["data"]["access_token"]
    tpo_headers = {"Authorization": f"Bearer {tpo_token}"}

    target_usn = "1SVI23CS099"

    # 3. Add Student to Batch A (Rahul A, CSE, Sem 6, Sec A)
    res_add_a = client.post(
        f"/api/v1/batches/{batch_a.id}/students",
        headers=admin_headers,
        json={
            "usn": target_usn,
            "name": "Rahul Sharma A",
            "email": "rahul.a@svi.edu",
            "phone": "9876543210",
            "department": "Computer Science and Engineering",
            "semester": 6,
            "section": "A"
        }
    )
    assert res_add_a.status_code == 200
    assert res_add_a.json()["success"] is True

    # Verify Batch A Student Master
    res_master_a1 = client.get(f"/api/v1/batches/{batch_a.id}/student-master", headers=admin_headers)
    assert res_master_a1.status_code == 200
    students_a1 = res_master_a1.json()["data"]["students"]
    assert len(students_a1) == 1
    assert students_a1[0]["usn"] == target_usn
    assert students_a1[0]["name"] == "Rahul Sharma A"
    assert students_a1[0]["department"] == "Computer Science and Engineering"
    assert students_a1[0]["semester"] == 6
    assert students_a1[0]["section"] == "A"

    # 4. Import/Add Student to Batch B (Rahul B, ECE, Sem 7, Sec B)
    # Using CSV import to test the file import pathway
    csv_data = (
        "usn,student_name,department,semester,section,email,phone\n"
        f"{target_usn},Rahul Sharma B,Electronics and Communication Engineering,7,B,rahul.b@svi.edu,9876543211\n"
    )
    res_import_b = client.post(
        f"/api/v1/batches/{batch_b.id}/student-master/import",
        headers=admin_headers,
        files={"file": ("roster_b.csv", io.BytesIO(csv_data.encode("utf-8")), "text/csv")}
    )
    assert res_import_b.status_code == 200
    assert res_import_b.json()["success"] is True

    # Verify Batch B Student Master
    res_master_b1 = client.get(f"/api/v1/batches/{batch_b.id}/student-master", headers=admin_headers)
    assert res_master_b1.status_code == 200
    students_b1 = res_master_b1.json()["data"]["students"]
    assert len(students_b1) == 1
    assert students_b1[0]["usn"] == target_usn
    assert students_b1[0]["name"] == "Rahul Sharma B"
    assert students_b1[0]["department"] == "Electronics and Communication Engineering"
    assert students_b1[0]["semester"] == 7
    assert students_b1[0]["section"] == "B"

    # 5. CRITICAL CHECK: Verify Batch A REMAINS COMPLETELY UNCHANGED
    res_master_a2 = client.get(f"/api/v1/batches/{batch_a.id}/student-master", headers=admin_headers)
    assert res_master_a2.status_code == 200
    students_a2 = res_master_a2.json()["data"]["students"]
    assert len(students_a2) == 1
    assert students_a2[0]["usn"] == target_usn
    assert students_a2[0]["name"] == "Rahul Sharma A"
    assert students_a2[0]["department"] == "Computer Science and Engineering"
    assert students_a2[0]["semester"] == 6
    assert students_a2[0]["section"] == "A"

    # Also check GET /batches/{batch_id}/ details endpoint
    res_details_a = client.get(f"/api/v1/batches/{batch_a.id}/", headers=admin_headers)
    assert res_details_a.status_code == 200
    details_stu_a = res_details_a.json()["data"]["students"]
    assert len(details_stu_a) == 1
    assert details_stu_a[0]["name"] == "Rahul Sharma A"
    assert details_stu_a[0]["department"] == "Computer Science and Engineering"
    assert details_stu_a[0]["semester"] == 6

    # 6. Update Batch B Student to Rahul C (ISE, Sem 8, Sec C)
    res_update_b = client.post(
        f"/api/v1/batches/{batch_b.id}/students",
        headers=admin_headers,
        json={
            "usn": target_usn,
            "name": "Rahul Sharma C",
            "department": "Information Science and Engineering",
            "semester": 8,
            "section": "C"
        }
    )
    assert res_update_b.status_code == 200

    # Verify Batch B now reflects Rahul C
    res_master_b2 = client.get(f"/api/v1/batches/{batch_b.id}/student-master", headers=admin_headers)
    students_b2 = res_master_b2.json()["data"]["students"]
    assert len(students_b2) == 1
    assert students_b2[0]["name"] == "Rahul Sharma C"
    assert students_b2[0]["department"] == "Information Science and Engineering"
    assert students_b2[0]["semester"] == 8
    assert students_b2[0]["section"] == "C"

    # Verify Batch A STILL has Rahul A
    res_master_a3 = client.get(f"/api/v1/batches/{batch_a.id}/student-master", headers=admin_headers)
    students_a3 = res_master_a3.json()["data"]["students"]
    assert len(students_a3) == 1
    assert students_a3[0]["name"] == "Rahul Sharma A"
    assert students_a3[0]["department"] == "Computer Science and Engineering"
    assert students_a3[0]["semester"] == 6

    # 7. Test Export Student Credentials for Batch A vs Batch B
    res_cred_a = client.get(f"/api/v1/batches/{batch_a.id}/student-credentials/export", headers=tpo_headers)
    assert res_cred_a.status_code == 200
    df_cred_a = pd.read_csv(io.StringIO(res_cred_a.text))
    assert len(df_cred_a) == 1
    assert df_cred_a.iloc[0]["Student Name"] == "Rahul Sharma A"
    assert df_cred_a.iloc[0]["Department / Branch"] == "Computer Science and Engineering"
    assert int(df_cred_a.iloc[0]["Semester"]) == 6

    res_cred_b = client.get(f"/api/v1/batches/{batch_b.id}/student-credentials/export", headers=tpo_headers)
    assert res_cred_b.status_code == 200
    df_cred_b = pd.read_csv(io.StringIO(res_cred_b.text))
    assert len(df_cred_b) == 1
    assert df_cred_b.iloc[0]["Student Name"] == "Rahul Sharma C"
    assert df_cred_b.iloc[0]["Department / Branch"] == "Information Science and Engineering"
    assert int(df_cred_b.iloc[0]["Semester"]) == 8

    # 8. Test TPO Student Directory Scoped by Batch
    res_tpo_dir_a = client.get(f"/api/v1/colleges/{college.id}/students?batch_id={batch_a.id}", headers=tpo_headers)
    assert res_tpo_dir_a.status_code == 200
    tpo_students_a = res_tpo_dir_a.json()["data"]["students"]
    assert len(tpo_students_a) == 1
    assert tpo_students_a[0]["name"] == "Rahul Sharma A"
    assert tpo_students_a[0]["department"] == "Computer Science and Engineering"
    assert tpo_students_a[0]["semester"] == 6

    res_tpo_dir_b = client.get(f"/api/v1/colleges/{college.id}/students?batch_id={batch_b.id}", headers=tpo_headers)
    assert res_tpo_dir_b.status_code == 200
    tpo_students_b = res_tpo_dir_b.json()["data"]["students"]
    assert len(tpo_students_b) == 1
    assert tpo_students_b[0]["name"] == "Rahul Sharma C"
    assert tpo_students_b[0]["department"] == "Information Science and Engineering"
    assert tpo_students_b[0]["semester"] == 8
