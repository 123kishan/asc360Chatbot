"""
intent_detector.py — User Intent Classification
================================================
Maps a free-text user message to ONE of 15 predefined intents.

HOW IT WORKS:
  1. Pre-bias check: If the user sent a short follow-up AND the last AI
     response was about a specific topic, inherit that topic as intent.
     ("Does it cover HAPE?" after an evacuation response → "safety")

  2. Context-aware check: If the last assistant reply discussed a package
     and the user asks "does it / is it / include / cover" → "safety" intent.

  3. Score-based matching: Count how many INTENT_KEYWORDS from each intent
     appear in the message. Pick the intent with the highest score,
     breaking ties by INTENT_PRIORITY order (higher priority = listed first).

INTENT_PRIORITY defines which intents win ties. Critical intents (claim,
emergency scenarios) are ranked higher than generic ones (greeting).
"""

# ─── Keyword lists per intent ──────────────────────────────────────────────────
INTENT_KEYWORDS = {
    "greeting":         ["hi", "hello", "hey", "good morning", "good evening",
                         "good afternoon", "namaste", "howdy", "greetings"],
    "claim":            ["file a claim", "how to claim", "claim process",
                         "claims procedure", "submit a claim", "claim settlement",
                         "how do i claim", "what is the claim", "claim form",
                         "raise a claim", "claims", "claim"],
    "altitude_scenario":["altitude sickness", "gets altitude", "get altitude",
                         "what happens if", "someone gets sick", "fell sick",
                         "get sick during", "ams during", "hape during",
                         "hace during", "medical emergency during",
                         "what if someone", "what do you do if"],
    "packages":         ["package", "plan", "everest", "annapurna", "manaslu",
                         "kailash", "expedition", "trek", "trekking", "ebc",
                         "abc", "recommend", "suggest", "which package",
                         "which plan", "base camp", "safety for", "coverage for",
                         "do you provide", "do you have coverage"],
    "services":         ["service", "what do you offer", "what you do",
                         "what can you do", "offerings", "tell me about asc",
                         "how does asc360 help", "rescue services",
                         "evacuation services", "what services",
                         "tell me about your services"],
    "coverage_scope":   ["where do you operate", "which countries", "only in nepal",
                         "available in", "other locations", "international",
                         "outside nepal", "which regions", "coverage area",
                         "where are your services", "do you operate in"],
    "target_customer":  ["who uses", "who can use", "who usually uses",
                         "target customer", "individual trekker", "for whom",
                         "who is it for", "who are your clients"],
    "corporate":        ["corporate", "group expedition", "team building",
                         "company event", "corporate adventure", "group event",
                         "b2b", "bulk coverage", "team safety", "group safety",
                         "adventure groups"],
    "comparative":      ["why should", "why choose", "without safety",
                         "without coverage", "why do i need", "what if i don't",
                         "benefit of", "advantage", "why not just", "is it worth",
                         "do i really need", "safe without"],
    "safety":           ["coverage", "helicopter", "altitude", "hape", "hace",
                         "medical", "emergency coverage", "does it cover",
                         "is it covered", "does it include", "medical evacuation",
                         "does your package"],
    "contact":          ["contact", "phone", "call", "speak to", "helpline",
                         "address", "office", "reach us", "get in touch",
                         "email", "whatsapp", "how to contact",
                         "where is your office", "offices located"],
    "pricing":          ["price", "cost", "how much", "pricing", "cheap",
                         "expensive", "fee", "charge", "get a quote",
                         "affordable option", "affordable"],
    "mission":          ["mission", "vision", "about", "company", "who are you",
                         "asc360", "what is asc", "differentiate", "why asc",
                         "what does asc360 do"],
    "clarify":          ["not too expensive", "something safer", "good balance",
                         "best value", "not sure", "don't know which",
                         "help me choose", "what's best for me", "tight budget",
                         "budget friendly", "which one should"],
    "emotional":        ["nervous", "scared", "anxious", "afraid", "worried",
                         "fear", "is it safe", "is this safe", "should i be scared",
                         "bit nervous", "a little nervous", "bit scared"],
}

# Higher priority = wins ties. Critical intents come first.
INTENT_PRIORITY = [
    "claim", "altitude_scenario", "clarify", "comparative", "emotional",
    "corporate", "target_customer", "coverage_scope", "contact", "pricing",
    "packages", "safety", "services", "mission", "greeting",
]


def detect_intent(message: str, history: list = None, conv_ctx: dict = None) -> str:
    """
    Classifies the user message into one of the 15 intents (or "unclear").

    Args:
        message:  Raw user message string.
        history:  Conversation history list (for context-aware follow-ups).
        conv_ctx: Context dict from context_extractor (for pre-bias).

    Returns:
        Intent string, e.g. "packages", "claim", "greeting", "unclear".
    """
    msg = message.lower()

    # ── Pre-bias: short follow-up inherits context intent ─────────────────────
    if conv_ctx and conv_ctx.get("context_intent"):
        ctx_intent  = conv_ctx["context_intent"]
        is_short    = len(msg.split()) <= 10
        followup_words = [
            "what about", "and", "also", "does it", "is it",
            "how about", "what if", "tell me more", "more details",
            "does that", "do they", "include", "cover",
        ]
        if is_short and any(w in msg for w in followup_words):
            return ctx_intent

    # ── Context-aware follow-up from history ───────────────────────────────────
    if history and len(history) >= 2:
        has_context_ref = any(w in msg for w in
                              ["does it", "is it", "do they", "what about",
                               "how about", "include", "cover"])
        if has_context_ref:
            last_asst = [m for m in history if m['role'] == 'assistant']
            if last_asst:
                last_reply = last_asst[-1]['content'].lower()
                if any(w in last_reply for w in [
                    'package', 'coverage', 'everest', 'annapurna',
                    'manaslu', 'kailash', 'helicopter', 'evacuation',
                ]):
                    return "safety"

    # ── Score-based matching ───────────────────────────────────────────────────
    scores = {}
    for intent in INTENT_PRIORITY:
        score = sum(1 for kw in INTENT_KEYWORDS.get(intent, []) if kw in msg)
        if score > 0:
            scores[intent] = score

    if scores:
        # Max score wins; ties broken by INTENT_PRIORITY order (index = lower = higher priority)
        best = max(scores, key=lambda i: (scores[i], -INTENT_PRIORITY.index(i)))
        return best

    return "unclear"
