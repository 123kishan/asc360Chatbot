"""
recommendation.py — Package Recommendation & Clarification
===========================================================
Handles TWO closely related responsibilities:

  1. TREK RECOMMENDATION — Maps the user's mentioned trek (everest, annapurna,
     manaslu, kailash, abc, ebc) to the specific ASC360 safety package.
     Uses INTENT SIGNALS to distinguish "I'm planning Everest" (recommendation)
     from "I did Everest last year" (informational — no recommendation needed).

  2. CLARIFICATION — If the user expresses vague intent ("help me choose",
     "best value", "something safer"), asks for trek + group details before
     recommending. Falls back to asking for trek if not yet known.

DESIGN NOTE: require_intent=True (default) prevents the recommender from
triggering on informational queries like "the Everest ecosystem" or
"I've done ABC before". require_intent=False is used in demo fallback mode.
"""

from .context_extractor import TREK_KEYS

# ─── Package definitions ───────────────────────────────────────────────────────
# Each entry has: name (full product name), why (recommendation reason),
# follow_up (context-appropriate question to ask after recommending).
PACKAGE_MAP = {
    "everest": {
        "name":      "Everest Base Camp Safety Rescue Package",
        "why":       "purpose-built for the EBC route with priority helicopter evacuation "
                     "from high-altitude zones, 24x7 emergency support, and cashless medical evacuation.",
        "follow_up": "Are you planning to trek solo or with a group?",
    },
    "ebc": {
        "name":      "Everest Base Camp Safety Rescue Package",
        "why":       "specifically designed for EBC trekkers — covering altitude sickness "
                     "(AMS, HAPE, HACE), helicopter evacuation, and mountain clinic expenses.",
        "follow_up": "When are you planning your trek?",
    },
    "manaslu": {
        "name":      "Manaslu Expedition Safety Package",
        "why":       "built for Manaslu's remote terrain — offering specialised search & rescue, "
                     "ground team deployment, and medical support in off-grid zones.",
        "follow_up": "Will you be attempting the summit or trekking the circuit?",
    },
    "annapurna": {
        "name":      "Annapurna Base Camp Safety Package",
        "why":       "crafted for ABC trekkers with comprehensive coverage for all route-specific "
                     "risks, including helicopter evacuation from the sanctuary area.",
        "follow_up": "Are you doing the full circuit or just the base camp?",
    },
    "kailash": {
        "name":      "Kailash Mansarovar Safety Package",
        "why":       "designed for the Yatra route — covering high-altitude rescue, medical support, "
                     "and evacuation in the challenging Lipulekh/Tibet corridor.",
        "follow_up": "Are you travelling via the Indian or Nepalese route?",
    },
    "abc": {
        "name":      "Annapurna Base Camp Safety Package",
        "why":       "tailored for the ABC route with full evacuation and medical coverage "
                     "across the Annapurna sanctuary area.",
        "follow_up": "Will you be trekking with a guide or independently?",
    },
}

# ─── Intent signals (words that show the user WANTS a recommendation) ──────────
_REC_SIGNALS = [
    "planning", "going to", "trekking to", "doing the", "want to do",
    "thinking of", "recommend", "suggest", "which package", "safety for",
    "coverage for", "support for", "do you provide", "do you cover",
    "help me", "should i", "i need", "looking for", "interested in",
    "want safety", "want coverage", "enrolling", "book", "sign up",
    "organizing", "organising",
]

# ─── Informational signals (user is talking ABOUT a trek, not planning one) ────
_INFORMATIONAL_SIGNALS = [
    "what is the altitude", "i already did", "i did", "i've done",
    "i have done", "last year", "how high is", "how far is",
    "ecosystem", "history of", "weather in", "geography",
    "region of", "facts about",
]

# ─── Clarification triggers ───────────────────────────────────────────────────
CLARIFICATION_TRIGGERS = [
    "not too expensive", "something safer", "good balance", "best value",
    "not sure", "don't know which", "help me choose", "what's best for me",
    "affordable but", "safe but", "budget friendly", "which one should",
    "any recommendation", "what would you suggest", "compare",
]


def get_trek_recommendation(message: str, require_intent: bool = True):
    """
    Returns a PACKAGE_MAP entry if the message mentions a known trek AND
    (when require_intent=True) contains a recommendation intent signal.

    Returns:
        dict (package info) or None
    """
    msg          = message.lower()
    matched_trek = next((k for k in PACKAGE_MAP if k in msg), None)

    if not matched_trek:
        return None

    if require_intent:
        if any(sig in msg for sig in _INFORMATIONAL_SIGNALS):
            return None
        if not any(sig in msg for sig in _REC_SIGNALS):
            return None

    return PACKAGE_MAP[matched_trek]


def needs_clarification(message: str, history: list, conv_ctx: dict = None) -> str | None:
    """
    Returns a clarifying question if the user expresses vague purchase intent.
    Returns None if no clarification is needed.

    If current trek is already known (from conv_ctx or history), asks for
    group size and duration. Otherwise asks for trek first.
    """
    msg = message.lower()
    if not any(trigger in msg for trigger in CLARIFICATION_TRIGGERS):
        return None

    trek = (conv_ctx or {}).get("context_trek")
    if not trek and history:
        trek = next(
            (t for m in reversed(history) for t in TREK_KEYS
             if t in m['content'].lower()), None
        )

    if trek:
        return (
            f"To help you find the right balance for your {trek.title()} expedition, "
            "could you tell me:\n"
            "• How many people will be in your group?\n"
            "• What's your approximate trek duration?\n\n"
            "This will help our team provide a more accurate coverage recommendation."
        )

    return (
        "I'd love to help you find the right package! To point you in the right direction:\n\n"
        "• Which trek or destination are you planning? "
        "(e.g., Everest Base Camp, Annapurna Circuit, Manaslu, Kailash?)\n\n"
        "Once I know your route, I can recommend the best-fit safety coverage for you."
    )
