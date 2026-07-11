"""
File: app/schemas/knowledge.py
Purpose: Pydantic models for the RAG-backed Knowledge Search API.
"""
from pydantic import BaseModel, Field


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)


class KnowledgeChunk(BaseModel):
    text: str
    source: str
    score: float
    metadata: dict = Field(default_factory=dict)


class KnowledgeSearchResponse(BaseModel):
    query: str
    results: list[KnowledgeChunk]
