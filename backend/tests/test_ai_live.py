import pytest
import asyncio
from backend.app.config.settings import settings
from backend.app.ai.ai_service import ai_service
from backend.app.ai.schemas import StudentAnalysisOutput

def test_live_ai_provider_connection_and_inference():
    """
    Live AI API test executed against real provider endpoints (Gemini / OpenAI / NVIDIA).
    Strictly skipped if keys are not configured or live testing flag is disabled.
    """
    if not settings.RUN_LIVE_AI_TEST:
        pytest.skip("Live AI test skipped: RUN_LIVE_AI_TEST is false.")

    provider = ai_service.primary_provider
    if not provider.is_configured:
        pytest.skip(f"Live AI test skipped: Primary provider '{provider.provider_name}' API key not configured in .env.")

    async def _run():
        # 1. Test live connection
        conn_res = await provider.test_connection()
        assert conn_res.get("success") is True, f"Live connection test failed: {conn_res}"

        # 2. Test live single-student analysis
        student_info = {
            "name": "Live Test Student",
            "usn": "1AB23CS999",
            "department": "Computer Science and Engineering"
        }
        assessment_summary = {
            "technical_score": 88.0,
            "verbal_score": 82.0,
            "aptitude_score": 85.0,
            "overall_score": 85.0
        }
        psychometric_traits = {
            "Analytical Thinking": 85.0,
            "Teamwork": 80.0,
            "Learning Agility": 90.0
        }

        result, meta = await provider.analyze_student(
            student_info=student_info,
            assessment_summary=assessment_summary,
            psychometric_traits=psychometric_traits
        )

        assert isinstance(result, StudentAnalysisOutput)
        assert len(result.executive_summary) > 10
        assert len(result.learning_agility_assessment) > 5
        assert meta.get("latency_ms") > 0
        assert meta.get("provider") == provider.provider_name

    asyncio.run(_run())
