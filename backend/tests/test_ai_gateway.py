"""
Genesis Student Career Intelligence Platform
AI Gateway Multi-Provider Unit & Fallback Integration Tests
Tests: Gemini (Primary), OpenAI (Fallback), NVIDIA (Optional), Cost Tracking, Schema Validation
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.main import app
from backend.app.config.database import SessionLocal
from backend.app.config.settings import settings
from backend.app.models.models import (
    User, UserRole, College, Student, AssessmentBatch, BatchStatus,
    AssessmentResult, PsychometricResult, AIJob, AIJobItem, AIJobStatus,
    AIJobItemStatus, AIExecution, AIExecutionStatus, Report, ReportStatus, BatchStudent
)
from backend.app.ai.ai_service import ai_service
from backend.app.ai.schemas import (
    StudentAnalysisOutput, PsychometricAnalysisOutput,
    SkillGapOutput, CareerAnalysisOutput, ResumeRoleAnalysisOutput
)
from backend.app.ai.exceptions import (
    AIRateLimitError, AIProviderError, AIInvalidResponseError,
    AIAuthenticationError, AIUnconfiguredError, AITimeoutError
)
from backend.app.ai.pricing import calculate_cost, PROVIDER_PRICING
from backend.app.services.seed_data import seed_database
from backend.app.services.ai_job_service import AIJobService

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    seed_database(force=True)
    yield

def get_admin_token():
    resp = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "Admin@123"})
    assert resp.status_code == 200
    return resp.json()["data"]["access_token"]


def test_ai_provider_status_endpoint():
    """Verify provider status lists Gemini as primary, OpenAI as fallback, NVIDIA as optional."""
    token = get_admin_token()
    headers = {"Authorization": f"Bearer {token}"}
    resp = client.get("/api/v1/ai/provider-status", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["primary_provider"] == "gemini"
    assert data["fallback_provider"] == "openai"
    assert "gemini" in data["providers"]
    assert "openai" in data["providers"]
    assert "nvidia" in data["providers"]
    assert data["providers"]["gemini"]["role"] == "primary"
    assert data["providers"]["openai"]["role"] == "fallback"
    assert data["providers"]["nvidia"]["role"] == "optional"


def test_ai_cost_calculation_usd_and_inr():
    """Verify accurate USD and INR cost calculation based on token usage."""
    # Test Gemini 2.5/3.5 Flash-Lite pricing (e.g. $0.075 / 1M in, $0.30 / 1M out)
    usd, inr = calculate_cost("gemini", "gemini-2.5-flash-lite", input_tokens=1000, output_tokens=500)
    assert usd > 0
    assert inr > 0
    assert inr == round(usd * settings.USD_TO_INR_RATE, 4)

    # Test OpenAI gpt-4o-mini / gpt-5-mini pricing ($0.15 / 1M in, $0.60 / 1M out)
    usd_oa, inr_oa = calculate_cost("openai", "gpt-4o-mini", input_tokens=1000, output_tokens=500)
    assert usd_oa > usd  # OpenAI is slightly higher than Gemini Flash-Lite
    assert inr_oa == round(usd_oa * settings.USD_TO_INR_RATE, 4)


def test_ai_primary_gemini_success():
    """Verify normal execution through primary Gemini provider."""
    mock_student_out = StudentAnalysisOutput(
        executive_summary="Solid algorithmic thinking and rapid comprehension of system designs.",
        academic_standing="High Performer",
        key_strengths=["Algorithms", "Data Structures"],
        critical_development_areas=["Distributed Systems"],
        learning_agility_assessment="High learning agility and adaptability.",
        recommended_focus_areas=["Cloud Architecture"]
    )

    mock_gemini_meta = {
        "provider": "gemini",
        "model": "gemini-2.5-flash-lite",
        "latency_ms": 120.0,
        "input_tokens": 500,
        "output_tokens": 300,
        "total_tokens": 800
    }

    with patch.object(ai_service.gemini_provider, 'is_configured', return_value=True), \
         patch.object(ai_service.gemini_provider, 'analyze_student', new_callable=AsyncMock) as mock_gem:
        mock_gem.return_value = (mock_student_out, mock_gemini_meta)

        res, meta = asyncio.run(ai_service.analyze_student(
            student_info={"name": "Test Student", "usn": "1AB23CS001", "department": "CSE"},
            assessment_summary={"technical_score": 85.0, "verbal_score": 80.0, "aptitude_score": 90.0, "overall_score": 85.0},
            psychometric_traits={"Analytical Thinking": 88.0}
        ))

        assert res.academic_standing == "High Performer"
        assert meta.get("provider") == "gemini"
        assert meta.get("fallback_used") is False
        assert meta.get("estimated_usd_cost") > 0
        assert meta.get("estimated_inr_cost") > 0


def test_ai_fallback_from_gemini_to_openai():
    """Verify seamless fallback from Gemini to OpenAI when Gemini returns 429/503."""
    mock_student_out = StudentAnalysisOutput(
        executive_summary="Excellent technical performance from OpenAI fallback.",
        academic_standing="High Performer",
        key_strengths=["Python", "System Design"],
        critical_development_areas=["Database Optimization"],
        learning_agility_assessment="Rapid learner with strong conceptual clarity.",
        recommended_focus_areas=["Microservices"]
    )

    with patch.object(ai_service.gemini_provider, 'is_configured', return_value=True), \
         patch.object(ai_service.gemini_provider, 'analyze_student', side_effect=AIRateLimitError("Gemini 429 Resource Exhausted")), \
         patch.object(ai_service.openai_provider, 'is_configured', return_value=True), \
         patch.object(ai_service.openai_provider, 'analyze_student', new_callable=AsyncMock) as mock_openai:
        
        mock_openai.return_value = (mock_student_out, {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "latency_ms": 250.0,
            "input_tokens": 500,
            "output_tokens": 300,
            "total_tokens": 800
        })

        res, meta = asyncio.run(ai_service.analyze_student(
            student_info={"name": "Test Student", "usn": "1AB23CS001", "department": "CSE"},
            assessment_summary={"technical_score": 85.0, "verbal_score": 80.0, "aptitude_score": 90.0, "overall_score": 85.0},
            psychometric_traits={"Analytical Thinking": 88.0}
        ))

        assert res.academic_standing == "High Performer"
        assert meta.get("provider") == "openai"
        assert meta.get("fallback_used") is True
        assert meta.get("primary_provider_failed") == "gemini"


def test_ai_all_providers_failing_raises_structured_error():
    """Verify that when both Gemini and OpenAI fail, a clean structured exception is raised."""
    with patch.object(ai_service.gemini_provider, 'is_configured', return_value=True), \
         patch.object(ai_service.gemini_provider, 'analyze_student', side_effect=AIRateLimitError("Gemini 429")), \
         patch.object(ai_service.openai_provider, 'is_configured', return_value=True), \
         patch.object(ai_service.openai_provider, 'analyze_student', side_effect=AIProviderError("OpenAI 503 Server Error")), \
         patch.object(ai_service.nvidia_provider, 'is_configured', return_value=False):

        with pytest.raises(AIProviderError):
            asyncio.run(ai_service.analyze_student(
                student_info={"name": "Test Student", "usn": "1AB23CS001", "department": "CSE"},
                assessment_summary={"technical_score": 85.0, "verbal_score": 80.0, "aptitude_score": 90.0, "overall_score": 85.0},
                psychometric_traits={"Analytical Thinking": 88.0}
            ))


def test_ai_schema_validation_rejection():
    """Verify that invalid schema payloads fail validation cleanly."""
    invalid_payload = 12345
    with pytest.raises(Exception):
        StudentAnalysisOutput.model_validate(invalid_payload)


def test_ai_cost_summary_endpoint():
    """Verify the AI cost summary endpoint calculates and returns telemetry aggregations."""
    token = get_admin_token()
    headers = {"Authorization": f"Bearer {token}"}
    
    # Add a mock AIExecution with cost data to db
    db = SessionLocal()
    exec_rec = AIExecution(
        genesis_execution_id="GEN-EXEC-TEST-001",
        operation="student_analysis",
        provider="gemini",
        model="gemini-2.5-flash-lite",
        status=AIExecutionStatus.SUCCESS,
        input_tokens=1000,
        output_tokens=500,
        total_tokens=1500,
        latency_ms=250.0,
        estimated_usd_cost=0.000225,
        estimated_inr_cost=0.019125
    )
    db.add(exec_rec)
    db.commit()
    db.close()

    resp = client.get("/api/v1/ai/cost-summary", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "total_executions" in data
    assert "total_tokens" in data
    assert "total_cost_usd" in data
    assert "total_cost_inr" in data
    assert data["total_cost_usd"] >= 0.000225
