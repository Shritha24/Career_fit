import asyncio
import json
import logging
import random
import time
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List, Tuple
import httpx
from pydantic import ValidationError

from backend.app.config.settings import settings
from backend.app.ai.provider_interface import AIProvider, load_prompt_template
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

class NvidiaProvider(AIProvider):
    """
    Optional NVIDIA AI Cloud Provider:
    - OpenAI-compatible API interface.
    - Fully optional: when NVIDIA_API_KEY is omitted, the provider is inactive
      and does NOT block application operation or primary/fallback routing.
    - Implements all standard AIProvider diagnostic and analysis methods.
    """

    def __init__(self):
        self._model = settings.NVIDIA_MODEL or "meta/llama-3.1-70b-instruct"
        self._base_url = (settings.NVIDIA_API_BASE_URL or "https://integrate.api.nvidia.com/v1").rstrip("/")
        max_concurrency = settings.AI_MAX_CONCURRENT_REQUESTS or 2
        self._semaphore = asyncio.Semaphore(max_concurrency)

        # Telemetry State
        self.total_calls: int = 0
        self.successful_calls: int = 0
        self.failed_calls: int = 0
        self.total_input_tokens: int = 0
        self.total_output_tokens: int = 0
        self.last_latency_ms: float = 0.0
        self.last_called_at: Optional[str] = None
        self.last_error: Optional[str] = None
        self.last_request_id: Optional[str] = None

    @property
    def name(self) -> str:
        return "nvidia"

    @property
    def model(self) -> str:
        return self._model

    def _get_api_key(self) -> str:
        return (settings.NVIDIA_API_KEY or "").strip()

    @staticmethod
    def mask_key(key: Optional[str]) -> Optional[str]:
        if not key or len(key.strip()) < 8:
            return None
        k = key.strip()
        return f"{k[:4]}****{k[-4:]}"

    def is_configured(self) -> bool:
        return len(self._get_api_key()) > 0

    def get_status(self) -> Dict[str, Any]:
        key = self._get_api_key()
        is_ready = bool(key)
        return {
            "provider": "nvidia",
            "model": self.model,
            "base_url": self._base_url,
            "is_configured": is_ready,
            "is_active": is_ready,
            "api_key_configured": is_ready,
            "api_key_masked": self.mask_key(key),
            "max_concurrent_requests": settings.AI_MAX_CONCURRENT_REQUESTS,
            "telemetry": {
                "total_calls": self.total_calls,
                "successful_calls": self.successful_calls,
                "failed_calls": self.failed_calls,
                "total_input_tokens": self.total_input_tokens,
                "total_output_tokens": self.total_output_tokens,
                "last_latency_ms": self.last_latency_ms,
                "last_called_at": self.last_called_at,
                "last_error": self.last_error,
                "last_request_id": self.last_request_id
            },
            "status_message": f"NVIDIA {self.model} Active" if is_ready else "NVIDIA AI Optional (Not Configured)"
        }

    async def verify_model_availability(self, model_name: Optional[str] = None) -> Dict[str, Any]:
        target_model = model_name or self.model
        key = self._get_api_key()
        if not key:
            return {
                "available": False,
                "status": "UNCONFIGURED",
                "model": target_model,
                "message": "NVIDIA API key not configured.",
                "available_models": []
            }

        headers = {"Authorization": f"Bearer {key}"}
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(f"{self._base_url}/models", headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    models_list = [m["id"] for m in data.get("data", []) if "id" in m]
                    is_available = target_model in models_list
                    return {
                        "available": is_available,
                        "status": "AVAILABLE" if is_available else "MODEL_NOT_FOUND",
                        "model": target_model,
                        "masked_key": self.mask_key(key),
                        "message": f"Model '{target_model}' is available on NVIDIA NIM." if is_available else f"Model '{target_model}' not listed in active NVIDIA models.",
                        "available_models": models_list
                    }
                else:
                    return {
                        "available": False,
                        "status": "API_ERROR",
                        "model": target_model,
                        "message": f"NVIDIA API returned status {resp.status_code}: {resp.text[:200]}",
                        "available_models": []
                    }
        except Exception as e:
            return {
                "available": False,
                "status": "CONNECTION_FAILED",
                "model": target_model,
                "message": f"Failed to connect to NVIDIA API: {str(e)}",
                "available_models": []
            }

    async def test_connection(self) -> Dict[str, Any]:
        key = self._get_api_key()
        if not key:
            return {
                "success": False,
                "provider": "NVIDIA",
                "model": self.model,
                "status": "UNCONFIGURED",
                "message": "NVIDIA API key not configured (Optional Provider).",
                "latency_ms": 0.0,
                "tested_at": datetime.now(timezone.utc).isoformat()
            }

        start_time = time.time()
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": "Reply with exactly: NVIDIA_CONNECTION_OK"}],
            "max_tokens": 10
        }
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                res = await client.post(f"{self._base_url}/chat/completions", json=payload, headers=headers)
                latency = round((time.time() - start_time) * 1000, 2)
                if res.status_code == 200:
                    data = res.json()
                    reply = data["choices"][0]["message"]["content"].strip()
                    return {
                        "success": True,
                        "provider": "NVIDIA",
                        "model": self.model,
                        "status": "CONNECTED",
                        "http_code": 200,
                        "latency_ms": latency,
                        "reply": reply,
                        "message": "NVIDIA API connected successfully.",
                        "tested_at": datetime.now(timezone.utc).isoformat()
                    }
                else:
                    return {
                        "success": False,
                        "provider": "NVIDIA",
                        "model": self.model,
                        "status": "FAILED",
                        "http_code": res.status_code,
                        "latency_ms": latency,
                        "message": f"NVIDIA API returned status {res.status_code}: {res.text[:200]}",
                        "tested_at": datetime.now(timezone.utc).isoformat()
                    }
        except Exception as e:
            latency = round((time.time() - start_time) * 1000, 2)
            return {
                "success": False,
                "provider": "NVIDIA",
                "model": self.model,
                "status": "ERROR",
                "latency_ms": latency,
                "message": f"NVIDIA connection test error: {str(e)}",
                "tested_at": datetime.now(timezone.utc).isoformat()
            }

    async def call_nvidia_api(
        self,
        prompt: str,
        system_prompt: str,
        json_mode: bool = True,
        timeout: Optional[float] = None
    ) -> Tuple[str, Dict[str, Any]]:
        timeout_val = timeout or float(settings.AI_REQUEST_TIMEOUT_SECONDS or 120.0)
        key = self._get_api_key()
        if not key:
            raise AIUnconfiguredError("NVIDIA AI is not configured. Set NVIDIA_API_KEY in .env.")

        start_time = time.time()
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"
        }
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2,
            "max_tokens": settings.AI_MAX_COMPLETION_TOKENS or 4000
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        async with self._semaphore:
            self.total_calls += 1
            max_retries = settings.AI_MAX_RETRIES or 1
            last_exception = None

            for attempt in range(max_retries + 1):
                try:
                    async with httpx.AsyncClient(timeout=timeout_val) as client:
                        response = await client.post(
                            f"{self._base_url}/chat/completions",
                            json=payload,
                            headers=headers
                        )
                        latency = round((time.time() - start_time) * 1000, 2)
                        self.last_latency_ms = latency
                        self.last_called_at = datetime.now(timezone.utc).isoformat()

                        if response.status_code == 200:
                            data = response.json()
                            content = data["choices"][0]["message"]["content"]
                            req_id = data.get("id")
                            usage = data.get("usage", {})
                            in_toks = usage.get("prompt_tokens", 0)
                            out_toks = usage.get("completion_tokens", 0)
                            tot_toks = usage.get("total_tokens", in_toks + out_toks)

                            self.successful_calls += 1
                            self.total_input_tokens += in_toks
                            self.total_output_tokens += out_toks
                            self.last_request_id = req_id
                            self.last_error = None

                            metadata = {
                                "provider": "nvidia",
                                "model": self.model,
                                "provider_request_id": req_id,
                                "input_tokens": in_toks,
                                "output_tokens": out_toks,
                                "total_tokens": tot_toks,
                                "latency_ms": latency,
                                "attempt": attempt + 1
                            }
                            return content, metadata
                        elif response.status_code in [400, 401, 403]:
                            last_exception = AIAuthenticationError(f"NVIDIA API auth error: {response.text[:200]}")
                            break
                        elif response.status_code == 429:
                            last_exception = AIRateLimitError("NVIDIA rate limit reached.")
                            if attempt < max_retries:
                                await asyncio.sleep(2.0)
                                continue
                            break
                        else:
                            last_exception = AIProviderError(f"NVIDIA API error: {response.text[:200]}")
                            break
                except httpx.TimeoutException:
                    last_exception = AITimeoutError("NVIDIA API timed out.")
                    if attempt < max_retries:
                        await asyncio.sleep(1.0)
                        continue
                    break
                except Exception as e:
                    last_exception = AIProviderError(f"NVIDIA API network error: {str(e)}")
                    break

            self.failed_calls += 1
            self.last_error = str(last_exception)
            if last_exception:
                raise last_exception
            raise AIProviderError("NVIDIA API failed to return a response.")

    def _extract_and_validate_json(self, raw_text: str) -> dict:
        if not raw_text:
            raise AIInvalidResponseError("NVIDIA returned empty response body.")
        text = raw_text.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            logger.error(f"NVIDIA response JSON parsing error: {e}")
            raise AIInvalidResponseError(f"Failed to parse JSON response from NVIDIA: {str(e)}", details={"raw_snippet": raw_text[:300]})

    async def analyze_student(
        self,
        student_info: dict,
        assessment_summary: dict,
        psychometric_traits: dict
    ) -> Tuple[StudentAnalysisOutput, Dict[str, Any]]:
        system_template = load_prompt_template("student_analysis.txt")
        user_input = json.dumps({"student": student_info, "assessment_summary": assessment_summary, "psychometric_traits": psychometric_traits}, indent=2)
        raw_response, metadata = await self.call_nvidia_api(
            prompt=f"Analyze student performance:\n{user_input}", system_prompt=system_template, json_mode=True
        )
        parsed_json = self._extract_and_validate_json(raw_response)
        try:
            return StudentAnalysisOutput.model_validate(parsed_json), metadata
        except ValidationError as ve:
            raise AIInvalidResponseError(f"Student analysis schema validation failed: {str(ve)}", details={"raw_json": parsed_json})

    async def analyze_psychometric(self, student_name: str, trait_scores: dict) -> Tuple[PsychometricAnalysisOutput, Dict[str, Any]]:
        system_template = load_prompt_template("psychometric_analysis.txt")
        user_input = json.dumps({"student_name": student_name, "trait_scores": trait_scores}, indent=2)
        raw_response, metadata = await self.call_nvidia_api(
            prompt=f"Perform behavioral interpretation:\n{user_input}", system_prompt=system_template, json_mode=True
        )
        parsed_json = self._extract_and_validate_json(raw_response)
        try:
            return PsychometricAnalysisOutput.model_validate(parsed_json), metadata
        except ValidationError as ve:
            raise AIInvalidResponseError(f"Psychometric analysis validation failed: {str(ve)}", details={"raw_json": parsed_json})

    async def analyze_skill_gaps(self, student_info: dict, technical_topics: dict, verbal_topics: dict, aptitude_topics: dict, psychometric_summary: dict) -> Tuple[SkillGapOutput, Dict[str, Any]]:
        system_template = load_prompt_template("skill_gap_analysis.txt")
        user_input = json.dumps({"student_info": student_info, "technical_topics": technical_topics, "verbal_topics": verbal_topics, "aptitude_topics": aptitude_topics, "psychometric_summary": psychometric_summary}, indent=2)
        raw_response, metadata = await self.call_nvidia_api(
            prompt=f"Identify skill gaps:\n{user_input}", system_prompt=system_template, json_mode=True
        )
        parsed_json = self._extract_and_validate_json(raw_response)
        try:
            return SkillGapOutput.model_validate(parsed_json), metadata
        except ValidationError as ve:
            raise AIInvalidResponseError(f"Skill gap validation failed: {str(ve)}", details={"raw_json": parsed_json})

    async def analyze_career(self, student_info: dict, scores: dict, top_topics: list, weak_topics: list, psychometric_strengths: list, psychometric_scores: Optional[List[float]] = None, section_scores: Optional[Dict[str, Any]] = None) -> Tuple[CareerAnalysisOutput, Dict[str, Any]]:
        system_template = load_prompt_template("career_analysis.txt")
        user_input = json.dumps({"student_info": student_info, "scores": scores, "top_topics": top_topics, "weak_topics": weak_topics, "psychometric_strengths": psychometric_strengths}, indent=2)
        if psychometric_scores is not None:
            user_input += json.dumps({"psychometric_scores": psychometric_scores}, indent=2)
        if section_scores is not None:
            user_input += json.dumps({"section_scores": section_scores}, indent=2)
        raw_response, metadata = await self.call_nvidia_api(
            prompt=f"Generate career trajectory:\n{user_input}", system_prompt=system_template, json_mode=True
        )
        parsed_json = self._extract_and_validate_json(raw_response)
        try:
            return CareerAnalysisOutput.model_validate(parsed_json), metadata
        except ValidationError as ve:
            raise AIInvalidResponseError(f"Career validation failed: {str(ve)}", details={"raw_json": parsed_json})

    async def analyze_resume_role(self, resume_text: str, target_role: str) -> Tuple[ResumeRoleAnalysisOutput, Dict[str, Any]]:
        system_template = load_prompt_template("resume_role_analysis.txt")
        user_input = json.dumps({"target_role": target_role, "resume_text": resume_text[:4000]}, indent=2)
        raw_response, metadata = await self.call_nvidia_api(
            prompt=f"Match resume to role:\n{user_input}", system_prompt=system_template, json_mode=True
        )
        parsed_json = self._extract_and_validate_json(raw_response)
        try:
            return ResumeRoleAnalysisOutput.model_validate(parsed_json), metadata
        except ValidationError as ve:
            raise AIInvalidResponseError(f"Resume validation failed: {str(ve)}", details={"raw_json": parsed_json})

    async def synthesize_report(self, full_student_data: dict) -> Tuple[ReportSynthesisOutput, Dict[str, Any]]:
        system_template = load_prompt_template("report_generation.txt")
        user_input = json.dumps(full_student_data, indent=2)
        raw_response, metadata = await self.call_nvidia_api(
            prompt=f"Synthesize report:\n{user_input}", system_prompt=system_template, json_mode=True
        )
        parsed_json = self._extract_and_validate_json(raw_response)
        try:
            return ReportSynthesisOutput.model_validate(parsed_json), metadata
        except ValidationError as ve:
            raise AIInvalidResponseError(f"Report synthesis validation failed: {str(ve)}", details={"raw_json": parsed_json})
