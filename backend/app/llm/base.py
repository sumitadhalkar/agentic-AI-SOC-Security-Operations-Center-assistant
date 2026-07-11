"""
File: app/llm/base.py
Purpose: Provider-agnostic LLM interface every agent codes against. Agents
never import google.genai or any provider SDK directly - they call
`LLMClient.generate_structured(...)` so swapping providers (or falling back
to the deterministic mock when no API key is configured) is a config change,
not a rewrite.
"""
from abc import ABC, abstractmethod
from typing import List


class LLMClient(ABC):
    @abstractmethod
    def generate_text(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        """Free-form text generation, used for narrative report sections."""

    @abstractmethod
    def generate_structured(
        self, system_prompt: str, user_prompt: str, task: str, temperature: float = 0.2
    ) -> dict:
        """
        Structured (JSON) generation. `task` identifies which agent step is
        calling (e.g. "triage", "risk_scoring") so the mock implementation
        can return a shape-correct, heuristically reasonable response.
        """

    @abstractmethod
    def embed(self, texts: List[str]) -> List[List[float]]:
        """Embed a batch of texts for RAG indexing/querying."""
