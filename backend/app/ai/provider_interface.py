from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from backend.app.ai.schemas import (
    StudentAnalysisOutput, PsychometricAnalysisOutput, SkillGapOutput,
    CareerAnalysisOutput, ResumeRoleAnalysisOutput, ReportSynthesisOutput
)
from backend.app.ai.exceptions import (
    AIBaseException, AIUnconfiguredError, AIAuthenticationError,
    AIRateLimitError, AITimeoutError, AIProviderError, AIInvalidResponseError,
    AIModelNotFoundError
)

PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "ai" / "prompts"

def load_prompt_template(filename: str) -> str:
    prompt_file = PROMPTS_DIR / filename
    if prompt_file.exists():
        return prompt_file.read_text(encoding="utf-8")
    return ""

class AIProvider(ABC):
    """Abstract Base Class defining the contract for all AI Providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider identifier: 'gemini', 'openai', 'nvidia'."""
        pass

    @property
    @abstractmethod
    def model(self) -> str:
        """Configured model name."""
        pass

    @abstractmethod
    def is_configured(self) -> bool:
        """Check if required API credentials exist."""
        pass

    @abstractmethod
    def get_status(self) -> Dict[str, Any]:
        """Return provider configuration telemetry without exposing secret keys."""
        pass

    @abstractmethod
    async def test_connection(self) -> Dict[str, Any]:
        """Send live test ping to verify connectivity and authentication."""
        pass

    @abstractmethod
    async def verify_model_availability(self, model_name: Optional[str] = None) -> Dict[str, Any]:
        """Check if target model is available on account."""
        pass

    @abstractmethod
    async def analyze_student(
        self,
        student_info: dict,
        assessment_summary: dict,
        psychometric_traits: dict
    ) -> Tuple[StudentAnalysisOutput, Dict[str, Any]]:
        pass

    @abstractmethod
    async def analyze_psychometric(
        self,
        student_name: str,
        trait_scores: dict
    ) -> Tuple[PsychometricAnalysisOutput, Dict[str, Any]]:
        pass

    @abstractmethod
    async def analyze_skill_gaps(
        self,
        student_info: dict,
        technical_topics: dict,
        verbal_topics: dict,
        aptitude_topics: dict,
        psychometric_summary: dict
    ) -> Tuple[SkillGapOutput, Dict[str, Any]]:
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    async def analyze_resume_role(
        self,
        resume_text: str,
        target_role: str
    ) -> Tuple[ResumeRoleAnalysisOutput, Dict[str, Any]]:
        pass

    @abstractmethod
    async def synthesize_report(
        self,
        full_student_data: dict
    ) -> Tuple[ReportSynthesisOutput, Dict[str, Any]]:
        pass
