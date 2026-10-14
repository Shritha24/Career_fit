import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from backend.app.main import app
from backend.app.models.models import College, User, UserRole, AssessmentBatch, BatchStatus
from backend.app.auth.security import hash_password

client = TestClient(app)

def test_tpo_batches_api_contract_and_isolation(db_session: Session):
    """
    Regression test for TPO batch-list response contract and isolation.
    Ensures GET /colleges/{id}/batches and GET /batches return expected structure
    so frontend extractBatchList can safely parse batches without TypeError.
    """
    # 1. Setup Test College 1
    col1 = College(
        name="Contract Test College A",
        code="CTCA",
        academic_year="2025-2026",
        tpo_name="TPO College A",
        tpo_email="tpo_ctca@example.com"
    )
    db_session.add(col1)
    db_session.flush()

    # Create TPO 1 user
    tpo_user1 = User(
        email="tpo_ctca@example.com",
        username="tpo_ctca_user",
        hashed_password=hash_password("TpoPass123!"),
        role=UserRole.TPO,
        college_id=col1.id,
        is_active=True
    )
    db_session.add(tpo_user1)

    # Setup College 2
    col2 = College(
        name="Contract Test College B",
        code="CTCB",
        academic_year="2025-2026",
        tpo_name="TPO College B",
        tpo_email="tpo_ctcb@example.com"
    )
    db_session.add(col2)
    db_session.flush()

    # Create 2 Batches for College 1
    b1 = AssessmentBatch(
        college_id=col1.id,
        batch_code="CTCA-BATCH-01",
        name="Cohort Alpha 2026",
        assessment_date="2026-10-09",
        assessment_types=["Technical", "Verbal", "Aptitude"],
        status=BatchStatus.PUBLISHED,
        is_published=True,
        stats={}
    )
    b2 = AssessmentBatch(
        college_id=col1.id,
        batch_code="CTCA-BATCH-02",
        name="Cohort Beta 2026",
        assessment_date="2026-10-09",
        assessment_types=["Technical", "Verbal", "Aptitude"],
        status=BatchStatus.DRAFT,
        is_published=False,
        stats={}
    )
    # Batch for College 2
    b3 = AssessmentBatch(
        college_id=col2.id,
        batch_code="CTCB-BATCH-01",
        name="College B Cohort",
        assessment_date="2026-10-09",
        assessment_types=["Technical"],
        status=BatchStatus.DRAFT,
        is_published=False,
        stats={}
    )
    db_session.add_all([b1, b2, b3])
    db_session.commit()

    # 2. Login as TPO 1
    login_res = client.post("/api/v1/auth/login", json={
        "username": "tpo_ctca_user",
        "password": "TpoPass123!"
    })
    assert login_res.status_code == 200
    token = login_res.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Test GET /colleges/{college_id}/batches
    res1 = client.get(f"/api/v1/colleges/{col1.id}/batches", headers=headers)
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["success"] is True
    # Verify contract: data is an object containing "college" and "batches" list
    assert "college" in data1["data"]
    assert "batches" in data1["data"]
    assert isinstance(data1["data"]["batches"], list)
    assert len(data1["data"]["batches"]) == 2
    batch_codes = [b["batch_code"] for b in data1["data"]["batches"]]
    assert "CTCA-BATCH-01" in batch_codes
    assert "CTCA-BATCH-02" in batch_codes
    assert "CTCB-BATCH-01" not in batch_codes  # Strict college isolation

    # 4. Test GET /batches alias and safe extraction
    res2 = client.get("/api/v1/batches", headers=headers)
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["success"] is True
    # Verify extraction from data2["data"]
    extracted = data2["data"] if isinstance(data2["data"], list) else (data2["data"].get("batches") or data2["data"].get("items") or [])
    assert isinstance(extracted, list)
    assert len(extracted) == 2

    # 5. Test Cross-College Isolation: TPO 1 cannot query College 2 batches
    res_cross = client.get(f"/api/v1/colleges/{col2.id}/batches", headers=headers)
    assert res_cross.status_code == 403
