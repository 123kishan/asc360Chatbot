"""
session_memory.py — Per-Session Conversation Memory
=====================================================
Manages in-memory conversation history for each user session.

KEY DESIGN DECISIONS:
  - Uses a threading.Lock to make all reads/writes thread-safe.
    Django processes multiple HTTP requests concurrently; without a lock,
    two requests could corrupt the same session's history simultaneously.
  - Sliding window of MAX_MEMORY_TURNS * 2 messages (turns × user+assistant).
    Older messages are dropped automatically to keep RAM usage bounded.
  - Future upgrade path: replace SESSION_MEMORIES dict with Redis
    (just swap get/save functions) — no other file needs to change.
"""

import threading
from .config import MAX_MEMORY_TURNS

# ─── In-memory store ──────────────────────────────────────────────────────────
# Structure: { session_id: [ {role: "user", content: "..."}, ... ] }
SESSION_MEMORIES: dict = {}
SESSION_LOCK = threading.Lock()


def get_session_memory(session_id: str) -> list:
    """
    Returns the current conversation history for a session.
    Creates an empty list if the session is new.
    """
    with SESSION_LOCK:
        if session_id not in SESSION_MEMORIES:
            SESSION_MEMORIES[session_id] = []
        return SESSION_MEMORIES[session_id]


def save_to_memory(session_id: str, user_msg: str, ai_reply: str):
    """
    Appends a user message and the AI reply to the session history.
    Automatically trims history to the sliding window size.
    """
    with SESSION_LOCK:
        history = SESSION_MEMORIES.setdefault(session_id, [])
        history.append({"role": "user",      "content": user_msg})
        history.append({"role": "assistant", "content": ai_reply})

        # Sliding window: keep only the most recent N turns
        max_messages = MAX_MEMORY_TURNS * 2
        if len(history) > max_messages:
            SESSION_MEMORIES[session_id] = history[-max_messages:]


def format_history(history: list) -> str:
    """
    Converts the history list into a plain-text block for the LLM prompt.

    Example output:
        USER: Tell me about Everest packages
        ARIA: I'd recommend the Everest Base Camp Safety Rescue Package...
    """
    if not history:
        return "(No previous conversation)"

    lines = []
    for msg in history:
        role = "USER" if msg["role"] == "user" else "ARIA"
        lines.append(f"{role}: {msg['content']}")
    return '\n'.join(lines)
