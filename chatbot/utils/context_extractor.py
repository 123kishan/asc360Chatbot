"""
context_extractor.py — Multi-Turn Conversation Context Extractor
=================================================================
Analyses conversation history + the current message to extract:
  - context_trek:       Which trek the user is talking about (e.g. "everest")
  - context_intent:     What the last AI response was about (packages, contact, etc.)
  - history_text:       Full history joined as a single string (for quick keyword checks)
  - is_repeat:          True if current message is ≥70% word-overlap with previous message
  - last_was_unhelpful: True if the last AI reply was a vague deflection

This context dict is passed to almost every downstream function so they can
personalise their responses (e.g. "for your Everest trek" instead of "for your trek").
"""

import re

# ─── Trek keywords we track across the conversation ───────────────────────────
TREK_KEYS = ['everest', 'ebc', 'annapurna', 'abc', 'manaslu', 'kailash']


def _normalise(text: str) -> str:
    """Strip punctuation and lowercase. Used for repeat-detection."""
    return re.sub(r'[^a-z0-9 ]', '', text.lower()).strip()


def extract_conversation_context(history: list, current_message: str = "") -> dict:
    """
    Returns a dict describing what the conversation is currently about.

    Args:
        history:         List of {role, content} dicts from session memory.
        current_message: The new user message being processed.

    Returns:
        dict with keys: context_trek, context_intent, history_text,
                        is_repeat, last_was_unhelpful
    """
    ctx = {
        "context_trek":       None,
        "context_intent":     None,
        "history_text":       "",
        "is_repeat":          False,
        "last_was_unhelpful": False,
    }

    if not history and not current_message:
        return ctx

    # ── Build history text ────────────────────────────────────────────────────
    if history:
        ctx["history_text"] = ' '.join(m['content'].lower() for m in history)

        # ── Detect most recent trek mentioned (scan in reverse) ───────────────
        for msg in reversed(history):
            found = next((t for t in TREK_KEYS if t in msg['content'].lower()), None)
            if found:
                ctx["context_trek"] = found
                break

        # ── Detect last assistant intent ──────────────────────────────────────
        last_asst = [m for m in history if m['role'] == 'assistant']
        if last_asst:
            last_reply = last_asst[-1]['content'].lower()

            if any(w in last_reply for w in ['package', 'coverage', 'safety rescue']):
                ctx["context_intent"] = "packages"
            elif any(w in last_reply for w in ['contact', 'phone', 'reach us']):
                ctx["context_intent"] = "contact"
            elif any(w in last_reply for w in ['price', 'cost', 'quote', 'pricing']):
                ctx["context_intent"] = "pricing"
            elif any(w in last_reply for w in ['claim', 'file a claim', 'claims']):
                ctx["context_intent"] = "claim"
            elif any(w in last_reply for w in ['helicopter', 'evacuation', 'rescue']):
                ctx["context_intent"] = "safety"

            # Check if the last reply was a vague deflection
            unhelpful_markers = [
                "could you tell me a bit more",
                "i'd be happy to help",
                "just let me know",
                "is there anything specific",
            ]
            ctx["last_was_unhelpful"] = any(m in last_reply for m in unhelpful_markers)

        # ── Detect repeated question ──────────────────────────────────────────
        if current_message:
            norm_current = _normalise(current_message)
            user_msgs    = [m for m in history if m['role'] == 'user']
            if user_msgs:
                norm_last = _normalise(user_msgs[-1]['content'])
                c_words   = set(norm_current.split())
                l_words   = set(norm_last.split())
                if c_words and l_words:
                    overlap = len(c_words & l_words) / max(len(c_words), len(l_words))
                    ctx["is_repeat"] = overlap > 0.7

    # ── Trek in current message overrides if history had none ─────────────────
    if not ctx["context_trek"] and current_message:
        found = next((t for t in TREK_KEYS if t in current_message.lower()), None)
        if found:
            ctx["context_trek"] = found

    return ctx
