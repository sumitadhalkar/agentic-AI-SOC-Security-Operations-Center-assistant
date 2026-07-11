"""
File: app/llm/gemini_client.py
Purpose: Google Gemini implementation of LLMClient, used when
LLM_PROVIDER=gemini and GEMINI_API_KEY is set. Wraps the google-genai SDK.
"""
import json
import re
from typing import List

from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.llm.base import LLMClient

logger = get_logger(__name__)
settings = get_settings()


def _extract_json(raw_text: str) -> dict:
    """Gemini in JSON mode returns clean JSON, but we defensively strip any
    markdown code fences a model might still wrap the payload in."""
    text = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1)
    return json.loads(text)


class GeminiClient(LLMClient):
    def __init__(self) -> None:
        self._client = genai.Client(api_key=settings.gemini_api_key)
        self._model = settings.gemini_model
        self._embedding_model = settings.gemini_embedding_model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def generate_text(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        response = self._client.models.generate_content(
            model=self._model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=temperature,
            ),
        )
        return (response.text or "").strip()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def generate_structured(
        self, system_prompt: str, user_prompt: str, task: str, temperature: float = 0.2
    ) -> dict:
        json_instruction = (
            f"{system_prompt}\n\nRespond with a single valid JSON object only. "
            "No markdown, no prose, no code fences."
        )
        response = self._client.models.generate_content(
            model=self._model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=json_instruction,
                temperature=temperature,
                response_mime_type="application/json",
            ),
        )
        try:
            return _extract_json(response.text or "{}")
        except (json.JSONDecodeError, TypeError) as exc:
            logger.warning("Gemini returned non-JSON for task=%s: %s", task, exc)
            return {"error": "llm_parse_failure", "raw": response.text}

    def embed(self, texts: List[str]) -> List[List[float]]:
        result = self._client.models.embed_content(model=self._embedding_model, contents=texts)
        return [embedding.values for embedding in result.embeddings]
