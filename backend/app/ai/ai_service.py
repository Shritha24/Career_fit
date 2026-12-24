import logging
from typing import Dict, Any, Optional, Tuple, List
from backend.app.config.settings import settings
from backend.app.ai.provider_interface import AIProvider
from backend.app.ai.gemini_provider import GeminiProvider
from backend.app.ai.openai_provider import OpenAIProvider
from backend.app.ai.nvidia_provider import NvidiaProvider
from backend.app.ai.pricing import calculate_ai_cost
from backend.app.ai.schemas import (
    StudentAnalysisOutput, PsychometricAnalysisOutput, SkillGapOutput,
    CareerAnalysisOutput, ResumeRoleAnalysisOutput, ReportSynthesisOutput
)
from backend.app.ai.exceptions import (
    AIBaseException, AIUnconfiguredError, AIAuthenticationError,
    AIRateLimitError, AITimeoutError, AIProviderError, AIInvalidResponseError,
    AIModelNotFoundError
)

logger = logging.getLogger(__name__)

class AIService:
    """
    Central AI Provider Gateway orchestrating:
    - Primary Provider: Gemini 3.5 Flash-Lite / 2.5 Flash-Lite
    - Fallback Provider: OpenAI GPT-5 Mini
    - Optional Provider: NVIDIA NIM
    - Automated Staggered Fallback on transient errors (429, 5xx, timeout)
    - Real-time token tracking and USD/INR cost calculation
    - Zero fake fallback text
    """

    def __init__(self):
        self.gemini_provider = GeminiProvider()
        self.openai_provider = OpenAIProvider()
        self.nvidia_provider = NvidiaProvider()

    @property
    def primary_provider(self) -> AIProvider:
        return self.get_provider("gemini")

    @property
    def fallback_provider(self) -> AIProvider:
        return self.openai_provider

    def get_provider(self, provider_name: Optional[str] = None) -> AIProvider:
        target = (provider_name or settings.AI_PROVIDER or "gemini").lower().strip()
        if target == "gemini":
            return self.gemini_provider
        elif target == "openai":
            return self.openai_provider
        elif target == "nvidia":
            return self.nvidia_provider
        elif target == "auto":
            if self.gemini_provider.is_configured():
                return self.gemini_provider
            elif self.openai_provider.is_configured():
                return self.openai_provider
            elif self.nvidia_provider.is_configured():
                return self.nvidia_provider
            return self.gemini_provider
        return self.gemini_provider

    def get_fallback_provider(self, primary_provider: AIProvider) -> Optional[AIProvider]:
        if not settings.AI_FALLBACK_ENABLED:
            return None
        if primary_provider.name == "gemini":
            if self.openai_provider.is_configured():
                return self.openai_provider
            elif self.nvidia_provider.is_configured():
                return self.nvidia_provider
        elif primary_provider.name == "openai":
            if self.gemini_provider.is_configured():
                return self.gemini_provider
            elif self.nvidia_provider.is_configured():
                return self.nvidia_provider
        elif primary_provider.name == "nvidia":
            if self.gemini_provider.is_configured():
                return self.gemini_provider
            elif self.openai_provider.is_configured():
                return self.openai_provider
        return None

    def get_provider_status(self) -> Dict[str, Any]:
        return {
            "active_provider": settings.AI_PROVIDER,
            "primary_provider": "gemini",
            "fallback_provider": "openai",
            "fallback_enabled": settings.AI_FALLBACK_ENABLED,
            "gemini": {
                "configured": self.gemini_provider.is_configured(),
                "model": self.gemini_provider.model,
                "reachable": self.gemini_provider.is_configured(),
                "status": "CONFIGURED" if self.gemini_provider.is_configured() else "NOT_CONFIGURED",
                "masked_key": self.gemini_provider.mask_key(self.gemini_provider._get_api_key())
            },
            "openai": {
                "configured": self.openai_provider.is_configured(),
                "model": self.openai_provider.model,
                "reachable": self.openai_provider.is_configured(),
                "status": "CONFIGURED" if self.openai_provider.is_configured() else "NOT_CONFIGURED",
                "masked_key": self.openai_provider.mask_key(self.openai_provider._get_api_key())
            },
            "nvidia": {
                "configured": self.nvidia_provider.is_configured(),
                "model": self.nvidia_provider.model,
                "reachable": self.nvidia_provider.is_configured(),
                "status": "CONFIGURED" if self.nvidia_provider.is_configured() else "NOT_CONFIGURED",
                "masked_key": self.nvidia_provider.mask_key(self.nvidia_provider._get_api_key())
            },
            "providers": {
                "gemini": {
                    "role": "primary",
                    "configured": self.gemini_provider.is_configured(),
                    "model": self.gemini_provider.model
                },
                "openai": {
                    "role": "fallback",
                    "configured": self.openai_provider.is_configured(),
                    "model": self.openai_provider.model
                },
                "nvidia": {
                    "role": "optional",
                    "configured": self.nvidia_provider.is_configured(),
                    "model": self.nvidia_provider.model
                }
            }
        }

    async def execute_with_fallback(self, method_name: str, *args, **kwargs) -> Tuple[Any, Dict[str, Any]]:
        primary = self.get_provider()
        fallback_used = False
        primary_failed_name = None
        primary_error_msg = None

        try:
            method = getattr(primary, method_name)
            res, meta = await method(*args, **kwargs)
        except (AIRateLimitError, AITimeoutError, AIProviderError, AIAuthenticationError, AIModelNotFoundError, AIInvalidResponseError) as e:
            fallback = self.get_fallback_provider(primary)
            if fallback:
                logger.warning(f"Primary provider '{primary.name}' failed with {type(e).__name__}: {str(e)}. Attempting fallback to '{fallback.name}'.")
                fallback_used = True
                primary_failed_name = primary.name
                primary_error_msg = str(e)
                try:
                    fallback_method = getattr(fallback, method_name)
                    res, meta = await fallback_method(*args, **kwargs)
                except Exception as fallback_err:
                    logger.error(f"Fallback provider '{fallback.name}' also failed: {fallback_err}")
                    raise fallback_err
            else:
                raise e

        # Attach telemetry, pricing and fallback metadata
        in_toks = meta.get("input_tokens", 0)
        out_toks = meta.get("output_tokens", 0)
        used_prov = meta.get("provider", primary.name)
        used_model = meta.get("model", primary.model)
        
        usd_cost, inr_cost = calculate_ai_cost(
            provider=used_prov,
            model=used_model,
            input_tokens=in_toks,
            output_tokens=out_toks,
            usd_to_inr_rate=settings.USD_TO_INR_RATE if hasattr(settings, "USD_TO_INR_RATE") else 85.0
        )
        meta["usd_cost"] = usd_cost
        meta["inr_cost"] = inr_cost
        meta["estimated_usd_cost"] = usd_cost
        meta["estimated_inr_cost"] = inr_cost
        meta["fallback_used"] = fallback_used
        if fallback_used:
            meta["primary_provider_failed"] = primary_failed_name
            meta["primary_error"] = primary_error_msg
            if "key_slot" not in meta:
                meta["key_slot"] = "OPENAI_FALLBACK" if used_prov == "openai" else f"{used_prov.upper()}_FALLBACK"
        elif "key_slot" not in meta:
            meta["key_slot"] = "GEMINI_KEY_1" if used_prov == "gemini" else "PRIMARY"

        return res, meta

    async def analyze_student(
        self,
        student_info: dict,
        assessment_summary: dict,
        psychometric_traits: dict
    ) -> Tuple[StudentAnalysisOutput, Dict[str, Any]]:
        return await self.execute_with_fallback(
            "analyze_student",
            student_info=student_info,
            assessment_summary=assessment_summary,
            psychometric_traits=psychometric_traits
        )

    async def analyze_psychometric(
        self,
        student_name: str,
        trait_scores: dict
    ) -> Tuple[PsychometricAnalysisOutput, Dict[str, Any]]:
        return await self.execute_with_fallback(
            "analyze_psychometric",
            student_name=student_name,
            trait_scores=trait_scores
        )

    async def analyze_skill_gaps(
        self,
        student_info: dict,
        technical_topics: dict,
        verbal_topics: dict,
        aptitude_topics: dict,
        psychometric_summary: dict
    ) -> Tuple[SkillGapOutput, Dict[str, Any]]:
        return await self.execute_with_fallback(
            "analyze_skill_gaps",
            student_info=student_info,
            technical_topics=technical_topics,
            verbal_topics=verbal_topics,
            aptitude_topics=aptitude_topics,
            psychometric_summary=psychometric_summary
        )

    async def analyze_career(
        self,
        student_info: dict,
        scores: dict,
        top_topics: list,
        weak_topics: list,
        psychometric_strengths: list,
        psychometric_scores: Optional[List[float]] = None,
        section_scores: Optional[Dict[str, Any]] = None
    ) -> Tuple[CareerAnalysisOutput, Dict[str, Any]]:
        return await self.execute_with_fallback(
            "analyze_career",
            student_info=student_info,
            scores=scores,
            top_topics=top_topics,
            weak_topics=weak_topics,
            psychometric_strengths=psychometric_strengths,
            psychometric_scores=psychometric_scores,
            section_scores=section_scores
        )

    async def analyze_resume_role(
        self,
        resume_text: str,
        target_role: str
    ) -> Tuple[ResumeRoleAnalysisOutput, Dict[str, Any]]:
        return await self.execute_with_fallback(
            "analyze_resume_role",
            resume_text=resume_text,
            target_role=target_role
        )

    async def synthesize_report(
        self,
        full_student_data: dict
    ) -> Tuple[ReportSynthesisOutput, Dict[str, Any]]:
        return await self.execute_with_fallback(
            "synthesize_report",
            full_student_data=full_student_data
        )

    async def test_connection(self, provider_name: Optional[str] = None) -> Dict[str, Any]:
        prov = self.get_provider(provider_name)
        return await prov.test_connection()

    async def verify_model_availability(self, provider_name: Optional[str] = None, model_name: Optional[str] = None) -> Dict[str, Any]:
        prov = self.get_provider(provider_name)
        return await prov.verify_model_availability(model_name)

ai_service = AIService()
