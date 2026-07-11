"""
File: app/memory/conversation_memory.py
Purpose: Short-term (in-process) conversational memory for the Knowledge
Search page, so a follow-up query can reference what was just discussed
in the same browser session without re-sending full history from the UI.
Bounded per session so memory usage can't grow unbounded.
"""
from collections import defaultdict, deque
from typing import Deque, Dict

_MAX_TURNS_PER_SESSION = 10

_session_memory: Dict[str, Deque[dict]] = defaultdict(lambda: deque(maxlen=_MAX_TURNS_PER_SESSION))


def remember_turn(session_id: str, query: str, answer_summary: str) -> None:
    _session_memory[session_id].append({"query": query, "answer_summary": answer_summary})


def get_recent_turns(session_id: str) -> list[dict]:
    return list(_session_memory[session_id])


def clear_session(session_id: str) -> None:
    _session_memory.pop(session_id, None)
