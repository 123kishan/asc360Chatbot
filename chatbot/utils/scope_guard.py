"""
scope_guard.py — Out-of-Scope & Identity Guardrails
=====================================================
Two separate guardrails that fire EARLY in the pipeline (before the LLM):

  1. OUT-OF-SCOPE guard: Blocks questions about topics unrelated to ASC360's
     adventure safety business (crypto, weather, movies, restaurants, etc.).
     Returns a polite, branded refusal.

  2. IDENTITY guard: Handles "who are you?" / "who am I?" questions directly
     without needing the LLM, ensuring a consistent, branded answer every time.

WHY EARLY (before LLM)?
  These checks are deterministic — there is no value in paying the LLM latency
  cost for them. Fast-pathing them keeps response time under 100ms.
"""

# ─── Out-of-scope detection ────────────────────────────────────────────────────

OUT_OF_SCOPE_SIGNALS = [
    "mars", "moon", "jupiter", "space expedition", "outer space",
    "crypto", "bitcoin", "ethereum", "nft", "stock market", "forex",
    "stock trading", "cryptocurrency", "investment portfolio",
    "europe trip", "backpacking trip", "general travel insurance",
    "recipe", "cricket", "football", "movie", "weather forecast",
    "politics", "election", "homework", "exam", "joke",
    "restaurant", "hotel booking", "flight booking",
    "help me invest",
]

OUT_OF_SCOPE_REPLY = (
    "ASC360 currently does not provide this service.\n\n"
    "I'm here to assist with adventure safety packages, rescue services, "
    "and expedition coverage. Is there anything in this area I can help you with?"
)


def check_out_of_scope(message: str) -> bool:
    """Returns True if the message contains a topic outside ASC360's domain."""
    msg = message.lower()
    return any(sig in msg for sig in OUT_OF_SCOPE_SIGNALS)


# ─── Identity question detection ──────────────────────────────────────────────

IDENTITY_SELF_SIGNALS = [
    "who am i", "what am i", "tell me about myself",
    "do you know me", "what's my name", "what is my name",
]
IDENTITY_ARIA_SIGNALS = [
    "who are you", "what are you", "what is your name",
    "are you a bot", "are you ai", "are you human",
    "what's your name", "introduce yourself",
]


def check_identity_question(message: str) -> str | None:
    """
    Returns a pre-written identity reply if the message is an identity question.
    Returns None if not an identity question.
    """
    msg = message.lower()

    if any(sig in msg for sig in IDENTITY_SELF_SIGNALS):
        return (
            "I'm Aria, ASC360's AI Assistant — I'm here to help you with adventure "
            "safety, expedition coverage, and rescue services. I don't have personal "
            "details about you, but I'd love to help plan your next trek safely! 😊\n\n"
            "Are you planning a Himalayan expedition?"
        )

    if any(sig in msg for sig in IDENTITY_ARIA_SIGNALS):
        return (
            "I'm **Aria**, the official AI Assistant for ASC360 — your adventure safety partner. 🏔️\n\n"
            "I can help you with:\n"
            "• Safety package recommendations for your specific trek\n"
            "• Emergency rescue & helicopter evacuation information\n"
            "• Coverage details, eligibility, and policy documents\n"
            "• How to file a claim (email: claims@asc360.com)\n"
            "• Contacting our 24x7 support team\n\n"
            "Which trek are you planning? I'll point you to the right coverage."
        )

    return None
