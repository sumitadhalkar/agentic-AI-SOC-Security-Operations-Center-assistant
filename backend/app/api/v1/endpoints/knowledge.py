"""
File: app/api/v1/endpoints/knowledge.py
Purpose: RAG-backed Knowledge Search API - lets an analyst query the local
MITRE ATT&CK + threat intel knowledge base directly. User input here is
untrusted text, screened the same way alert data is before ever reaching
an LLM.
"""
from fastapi import APIRouter, Depends

from app.auth.deps import get_current_user
from app.memory.conversation_memory import get_recent_turns, remember_turn
from app.models.user import User
from app.rag.vectorstore import get_vectorstore
from app.schemas.knowledge import KnowledgeChunk, KnowledgeSearchRequest, KnowledgeSearchResponse
from app.security.input_validation import clamp_text_length
from app.security.prompt_injection_guard import screen_for_prompt_injection

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.post("/search", response_model=KnowledgeSearchResponse)
def search_knowledge(
    payload: KnowledgeSearchRequest, current_user: User = Depends(get_current_user)
) -> KnowledgeSearchResponse:
    query = clamp_text_length(payload.query, max_length=1000)
    is_suspicious, _matches = screen_for_prompt_injection(query)

    store = get_vectorstore()
    raw_results = store.query(query, top_k=payload.top_k)
    results = [KnowledgeChunk(**chunk) for chunk in raw_results]

    remember_turn(
        session_id=str(current_user.id),
        query=query,
        answer_summary=f"{len(results)} result(s) returned"
        + (" [flagged: injection-like query text]" if is_suspicious else ""),
    )

    return KnowledgeSearchResponse(query=query, results=results)


@router.get("/search/recent")
def recent_searches(current_user: User = Depends(get_current_user)) -> list[dict]:
    return get_recent_turns(session_id=str(current_user.id))
