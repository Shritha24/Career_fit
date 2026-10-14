import pytest
import time
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.config.database import SessionLocal
from backend.app.models.models import (
    User, UserRole, College, Student, AssessmentBatch, BatchStatus, BatchStudent
)
from backend.app.auth.security import (
    validate_password_strength, get_password_hash, ensure_student_user_account
)

client = TestClient(app)

@pytest.fixture(scope="module")
def setup_test_data():
    db = SessionLocal()
    try:
        # Create two test colleges for cross-college isolation testing
        col_a = db.query(College).filter(College.code == "TEST_COL_A").first()
        if not col_a:
            col_a = College(name="Test College Alpha", code="TEST_COL_A", address="Alpha Street, Bangalore", academic_year="2026-2027")
            db.add(col_a)
            db.flush()
            
        col_b = db.query(College).filter(College.code == "TEST_COL_B").first()
        if not col_b:
            col_b = College(name="Test College Beta", code="TEST_COL_B", address="Beta Road, Mysore", academic_year="2026-2027")
            db.add(col_b)
            db.flush()

        # Create TPO for College A
        tpo_a = db.query(User).filter(User.username == "tpo_alpha").first()
        if not tpo_a:
            tpo_a = User(
                username="tpo_alpha",
                email="tpo.alpha@example.com",
                hashed_password=get_password_hash("TpoAlpha@123"),
                full_name="TPO Alpha Officer",
                role=UserRole.TPO,
                college_id=col_a.id,
                is_active=True,
                must_change_password=False
            )
            db.add(tpo_a)
        else:
            tpo_a.hashed_password = get_password_hash("TpoAlpha@123")
            tpo_a.full_name = "TPO Alpha Officer"
            tpo_a.is_active = True
            tpo_a.must_change_password = False
            tpo_a.password_changed_at = None

        # Create TPO for College B
        tpo_b = db.query(User).filter(User.username == "tpo_beta").first()
        if not tpo_b:
            tpo_b = User(
                username="tpo_beta",
                email="tpo.beta@example.com",
                hashed_password=get_password_hash("TpoBeta@123"),
                full_name="TPO Beta Officer",
                role=UserRole.TPO,
                college_id=col_b.id,
                is_active=True,
                must_change_password=False
            )
            db.add(tpo_b)
        else:
            tpo_b.hashed_password = get_password_hash("TpoBeta@123")
            tpo_b.is_active = True
            tpo_b.must_change_password = False
            tpo_b.password_changed_at = None

        # Create Student for College A
        stu_a = db.query(Student).filter(Student.usn == "1TEST_ALPHA_01").first()
        if not stu_a:
            stu_a = Student(
                student_code="STU_ALP_01",
                usn="1TEST_ALPHA_01",
                name="Student Alpha One",
                email="student.alpha1@example.com",
                college_id=col_a.id,
                department="Computer Science",
                branch="CSE",
                semester=6,
                section="A"
            )
            db.add(stu_a)
            db.flush()
        else:
            stu_a.name = "Student Alpha One"
            stu_a.department = "Computer Science"
            stu_a.section = "A"

        stu_a_user = ensure_student_user_account(db, stu_a, initial_password="Genesis@1TEST_ALPHA_01")
        stu_a_user.hashed_password = get_password_hash("Genesis@1TEST_ALPHA_01")
        stu_a_user.must_change_password = True
        stu_a_user.password_changed_at = None
        stu_a_user.is_active = True

        # Create Student for College B
        stu_b = db.query(Student).filter(Student.usn == "1TEST_BETA_01").first()
        if not stu_b:
            stu_b = Student(
                student_code="STU_BET_01",
                usn="1TEST_BETA_01",
                name="Student Beta One",
                email="student.beta1@example.com",
                college_id=col_b.id,
                department="Information Science",
                branch="ISE",
                semester=6,
                section="B"
            )
            db.add(stu_b)
            db.flush()
        else:
            stu_b.name = "Student Beta One"

        stu_b_user = ensure_student_user_account(db, stu_b, initial_password="Genesis@1TEST_BETA_01")
        stu_b_user.hashed_password = get_password_hash("Genesis@1TEST_BETA_01")
        stu_b_user.must_change_password = True
        stu_b_user.password_changed_at = None
        stu_b_user.is_active = True

        # Create Batch for College A
        batch_a = db.query(AssessmentBatch).filter(AssessmentBatch.name == "Batch Alpha 2026").first()
        if not batch_a:
            batch_a = AssessmentBatch(
                batch_code="BATCH_ALP_01",
                name="Batch Alpha 2026",
                college_id=col_a.id,
                status=BatchStatus.DRAFT
            )
            db.add(batch_a)
            db.flush()

        bs_a = db.query(BatchStudent).filter(BatchStudent.batch_id == batch_a.id, BatchStudent.student_id == stu_a.id).first()
        if not bs_a:
            bs_a = BatchStudent(
                batch_id=batch_a.id,
                student_id=stu_a.id,
                status="ACTIVE"
            )
            db.add(bs_a)

        db.commit()
        return {
            "col_a_id": col_a.id,
            "col_b_id": col_b.id,
            "stu_a_id": stu_a.id,
            "stu_b_id": stu_b.id,
            "batch_a_id": batch_a.id
        }
    finally:
        db.close()

def get_auth_token(username_or_email, password):
    res = client.post("/api/v1/auth/login", json={
        "username_or_email": username_or_email,
        "password": password
    })
    assert res.status_code == 200, f"Login failed for {username_or_email}: {res.text}"
    return res.json()["data"]["access_token"]

# -------------------------------------------------------------
# 1. Password Strength Validation Unit Tests
# -------------------------------------------------------------
def test_password_strength_validation():
    # Less than 8 characters
    is_valid, msg = validate_password_strength("Short1!")
    assert not is_valid
    assert "at least 8 characters" in msg

    # No uppercase
    is_valid, msg = validate_password_strength("lowercase123!")
    assert not is_valid
    assert "uppercase letter" in msg

    # No lowercase
    is_valid, msg = validate_password_strength("UPPERCASE123!")
    assert not is_valid
    assert "lowercase letter" in msg

    # No digit
    is_valid, msg = validate_password_strength("NoDigitsSpecial!")
    assert not is_valid
    assert "number" in msg

    # No special character
    is_valid, msg = validate_password_strength("NoSpecialChar123")
    assert not is_valid
    assert "special character" in msg

    # Strong valid password
    is_valid, msg = validate_password_strength("StrongPass@2026!")
    assert is_valid
    assert msg == "Password meets complexity requirements."

# -------------------------------------------------------------
# 2. Student Provisioning & First-Login Password Change Flow
# -------------------------------------------------------------
def test_student_first_login_flow(setup_test_data):
    # Student was created with default password Genesis@<usn>
    stu_usn = "1TEST_ALPHA_01"
    initial_pw = f"Genesis@{stu_usn}"

    # 1. Login with initial password
    res = client.post("/api/v1/auth/login", json={
        "username_or_email": stu_usn.lower(),
        "password": initial_pw
    })
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["must_change_password"] is True
    assert data["role"] == "student"
    stu_token = data["access_token"]

    # 2. Change password to a strong new password
    time.sleep(1.05) # ensure integer timestamp difference for token invalidation
    new_pw = "MyNewSecret@2026#"
    res = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {stu_token}"},
        json={
            "current_password": initial_pw,
            "new_password": new_pw,
            "confirm_password": new_pw
        }
    )
    assert res.status_code == 200
    assert res.json()["success"] is True

    # 3. Old token should now be invalidated (token iat < password_changed_at)
    res_me_old = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {stu_token}"})
    assert res_me_old.status_code == 401

    # 4. Old password should fail
    res_old_login = client.post("/api/v1/auth/login", json={
        "username_or_email": stu_usn.lower(),
        "password": initial_pw
    })
    assert res_old_login.status_code == 401

    # 5. New password login succeeds and must_change_password is now False
    res_new_login = client.post("/api/v1/auth/login", json={
        "username_or_email": stu_usn.lower(),
        "password": new_pw
    })
    assert res_new_login.status_code == 200
    new_data = res_new_login.json()["data"]
    assert new_data["must_change_password"] is False

# -------------------------------------------------------------
# 3. Admin TPO Management, Update & Password Reset
# -------------------------------------------------------------
def test_admin_tpo_management(setup_test_data):
    admin_token = get_auth_token("admin", "Admin@123")
    col_a_id = setup_test_data["col_a_id"]

    # 1. Get TPO for College A
    res = client.get(f"/api/v1/colleges/{col_a_id}/tpo", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    tpo_data = res.json()["data"]
    assert tpo_data["username"] == "tpo_alpha"

    # 2. Update TPO profile
    res = client.put(
        f"/api/v1/colleges/{col_a_id}/tpo",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "tpo_name": "Chief TPO Officer Updated",
            "tpo_phone": "9876543210"
        }
    )
    assert res.status_code == 200
    assert res.json()["data"]["tpo_name"] == "Chief TPO Officer Updated"

    # 3. Reset TPO Password
    res = client.post(
        f"/api/v1/colleges/{col_a_id}/tpo/reset-password",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res.status_code == 200
    reset_payload = res.json()["data"]
    assert "temporary_password" in reset_payload
    temp_pw = reset_payload["temporary_password"]
    assert reset_payload["must_change_password"] is True

    # 4. TPO logs in with temporary password
    res = client.post("/api/v1/auth/login", json={
        "username_or_email": "tpo_alpha",
        "password": temp_pw
    })
    assert res.status_code == 200
    assert res.json()["data"]["must_change_password"] is True
    tpo_temp_token = res.json()["data"]["access_token"]

    # 5. TPO changes temporary password to permanent password
    time.sleep(1.05)
    new_tpo_pw = "TpoAlphaSecure@2026!"
    res = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {tpo_temp_token}"},
        json={
            "current_password": temp_pw,
            "new_password": new_tpo_pw,
            "confirm_password": new_tpo_pw
        }
    )
    assert res.status_code == 200

    # 6. Admin toggles TPO status to Inactive and then Active
    res = client.post(f"/api/v1/colleges/{col_a_id}/tpo/toggle-status", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert res.json()["data"]["is_active"] is False

    # Inactive TPO cannot login
    res_inactive_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "tpo_alpha",
        "password": new_tpo_pw
    })
    assert res_inactive_login.status_code == 403
    assert "deactivated" in res_inactive_login.json()["detail"].lower()

    # Reactivate TPO
    res_reactivate = client.post(f"/api/v1/colleges/{col_a_id}/tpo/toggle-status", headers={"Authorization": f"Bearer {admin_token}"})
    assert res_reactivate.status_code == 200
    assert res_reactivate.json()["data"]["is_active"] is True

# -------------------------------------------------------------
# 4. TPO & Admin Student Management & Password Reset
# -------------------------------------------------------------
def test_tpo_and_admin_student_management(setup_test_data):
    # Setup TPO Alpha password
    tpo_a_token = get_auth_token("tpo_alpha", "TpoAlphaSecure@2026!")
    stu_a_id = setup_test_data["stu_a_id"]

    # 1. TPO gets student profile
    res = client.get(f"/api/v1/students/{stu_a_id}", headers={"Authorization": f"Bearer {tpo_a_token}"})
    assert res.status_code == 200
    assert res.json()["data"]["name"] == "Student Alpha One"

    # 2. TPO updates student details
    res = client.put(
        f"/api/v1/students/{stu_a_id}",
        headers={"Authorization": f"Bearer {tpo_a_token}"},
        json={
            "name": "Student Alpha One Modified",
            "department": "Computer Science & Engg",
            "section": "B"
        }
    )
    assert res.status_code == 200
    assert res.json()["data"]["name"] == "Student Alpha One Modified"

    # 3. TPO resets student password
    res = client.post(
        f"/api/v1/students/{stu_a_id}/reset-password",
        headers={"Authorization": f"Bearer {tpo_a_token}"}
    )
    assert res.status_code == 200
    temp_data = res.json()["data"]
    assert "temporary_password" in temp_data
    assert temp_data["must_change_password"] is True
    temp_pw = temp_data["temporary_password"]

    # 4. Student logs in with temporary password
    res = client.post("/api/v1/auth/login", json={
        "username_or_email": "1test_alpha_01",
        "password": temp_pw
    })
    assert res.status_code == 200
    assert res.json()["data"]["must_change_password"] is True

# -------------------------------------------------------------
# 5. Cross-College Access Isolation (403 Forbidden)
# -------------------------------------------------------------
def test_cross_college_access_isolation(setup_test_data):
    tpo_a_token = get_auth_token("tpo_alpha", "TpoAlphaSecure@2026!")
    tpo_b_token = get_auth_token("tpo_beta", "TpoBeta@123")
    col_a_id = setup_test_data["col_a_id"]
    col_b_id = setup_test_data["col_b_id"]
    stu_a_id = setup_test_data["stu_a_id"]
    stu_b_id = setup_test_data["stu_b_id"]

    # 1. TPO Alpha attempts to access College Beta students list -> 403
    res = client.get(f"/api/v1/colleges/{col_b_id}/students", headers={"Authorization": f"Bearer {tpo_a_token}"})
    assert res.status_code == 403

    # 2. TPO Alpha attempts to access Student Beta profile -> 403
    res = client.get(f"/api/v1/students/{stu_b_id}", headers={"Authorization": f"Bearer {tpo_a_token}"})
    assert res.status_code == 403

    # 3. TPO Alpha attempts to update Student Beta -> 403
    res = client.put(
        f"/api/v1/students/{stu_b_id}",
        headers={"Authorization": f"Bearer {tpo_a_token}"},
        json={"name": "Hacked Beta Student"}
    )
    assert res.status_code == 403

    # 4. TPO Alpha attempts to reset Student Beta password -> 403
    res = client.post(
        f"/api/v1/students/{stu_b_id}/reset-password",
        headers={"Authorization": f"Bearer {tpo_a_token}"}
    )
    assert res.status_code == 403

    # 5. TPO Beta attempts to access College Alpha TPO management -> 403
    res = client.get(f"/api/v1/colleges/{col_a_id}/tpo", headers={"Authorization": f"Bearer {tpo_b_token}"})
    assert res.status_code == 403

# -------------------------------------------------------------
# 6. Batch Student Credentials Export (.csv)
# -------------------------------------------------------------
def test_batch_student_credentials_export(setup_test_data):
    admin_token = get_auth_token("admin", "Admin@123")
    batch_a_id = setup_test_data["batch_a_id"]

    res = client.get(
        f"/api/v1/batches/{batch_a_id}/students/credentials/export",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert "attachment; filename=" in res.headers["content-disposition"]
    csv_content = res.text
    assert "Student Name" in csv_content
    assert "USN" in csv_content
    assert "Initial / Temp Password" in csv_content
    assert "Must Change Password" in csv_content

# -------------------------------------------------------------
# 7. Template Downloads
# -------------------------------------------------------------
def test_template_downloads_available():
    admin_token = get_auth_token("admin", "Admin@123")

    # List templates
    res = client.get("/api/v1/admin/templates", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    templates = res.json()["data"]
    assert len(templates) > 0

    # Download student master xlsx template
    res_dl = client.get(
        "/api/v1/admin/templates/download/student_master_template.xlsx",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res_dl.status_code == 200
    assert len(res_dl.content) > 0
