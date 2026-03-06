"""
faq_engine.py — Semantic FAQ Search Engine
==========================================
This is the most sophisticated module in the system. It answers user questions
by matching them against the FAQ knowledge base using TOPIC fingerprinting +
word-overlap scoring — NOT simple keyword matching.

HOW IT WORKS (3 steps):
  1. TOPIC DETECTION   — Every FAQ question and every user query is tagged with
                         a set of "topics" (e.g. {"claim", "helicopter"}).
                         Topics are detected via TOPIC_FINGERPRINTS (phrase lists).

  2. SCORING           — Each FAQ entry is scored against the user query:
                           score = (shared_topics × 3) + normalised_word_overlap
                         Topic matches are weighted 3× more than raw word overlap
                         because topics capture MEANING better than individual words.

  3. ENRICHMENT        — The best-matching FAQ answer is wrapped with a helpful
                         follow-up tip/question to make it feel human-written.

WHY THIS APPROACH?
  - Handles paraphrasing: "how do I submit a claim" → matches "How do I file a claim?"
  - Handles synonyms: "heli" → "helicopter" via TOPIC_FINGERPRINTS
  - No external library needed (no BERT, no HuggingFace, etc.)
  - Fully explainable — every match can be traced to topic + word overlap scores
"""

import re

# ─── Topic fingerprints ───────────────────────────────────────────────────────
# Maps topic name → list of trigger phrases that indicate this topic.
# Used for BOTH FAQ questions (at startup) and user queries (at runtime).
TOPIC_FINGERPRINTS = {
    "cashless":         ["cashless", "pay upfront", "pay first", "out of pocket",
                         "no payment", "without paying", "direct payment"],
    "claim":            ["claim", "file", "submit", "raise", "claims", "settlement",
                         "claimant", "how do i", "procedure", "process", "email claims"],
    "helicopter":       ["helicopter", "air evacuation", "heli", "airlifted", "fly", "chopper"],
    "evacuation":       ["evacuation", "evacuate", "medevac", "medical evacuation",
                         "air rescue", "ground rescue", "road ambulance"],
    "ams":              ["ams", "altitude sickness", "acute mountain sickness",
                         "altitude", "hape", "hace", "sick", "sickness"],
    "coverage":         ["cover", "coverage", "include", "included", "covered",
                         "policy cover", "what is covered", "insured", "benefit"],
    "eligibility":      ["eligible", "who can", "who is", "age limit", "age",
                         "nationality", "indian national", "foreign national", "citizen"],
    "documents":        ["document", "documents", "paperwork", "id proof", "pan card",
                         "passport", "required", "need to buy", "purchase"],
    "cancellation":     ["cancel", "cancellation", "refund", "money back", "get a refund"],
    "contact":          ["contact", "phone", "number", "call", "reach", "email",
                         "helpline", "address", "whatsapp"],
    "pricing":          ["price", "cost", "how much", "fee", "charge", "rate",
                         "affordable", "quote"],
    "ebc_package":      ["everest base camp safety", "ebc package", "ebc safety",
                         "everest package", "everest safety package"],
    "abc_package":      ["annapurna base camp safety", "abc package", "abc safety",
                         "annapurna package", "annapurna safety"],
    "kailash":          ["kailash", "mansarovar", "yatra", "tibet", "kailash route", "lipulekh"],
    "best_time":        ["best time", "best month", "when to go", "when should",
                         "season", "monsoon", "pre-monsoon"],
    "trek_duration":    ["how long", "duration", "days", "how many days", "trek length"],
    "permits":          ["permit", "tims", "national park", "sagarmatha", "permission"],
    "comparison":       ["harder", "easier", "difference", "compare", "vs",
                         "versus", "difficult"],
    "ebc_by_heli":      ["helicopter to", "go by helicopter", "reach by helicopter",
                         "heli tour", "helicopter tour"],
    "delay":            ["delay", "cancellation", "flight", "weather delay", "trip delay"],
    "mandatory":        ["mandatory", "compulsory", "required", "must have",
                         "do i need", "is it necessary"],
    "medication":       ["medication", "medicine", "drugs", "medical kit",
                         "prescription", "suggested"],
    "purchase":         ["buy", "purchase", "get this", "enroll", "sign up",
                         "register", "when to buy", "before departure"],
    "validity":         ["valid", "validity", "how long is", "duration of policy",
                         "policy period"],
    "cover_docs":       ["receive", "documents sent", "policy documents",
                         "cover documents", "how will i receive"],
    "tour_operator":    ["tour operator", "guide", "operator", "agent"],
    "ignore_ams":       ["ignore", "continue trekking", "keep trekking",
                         "symptoms ignored", "against medical advice"],
    "rescue_procedure": ["procedure", "launch", "how do you", "process for rescue",
                         "steps", "what happens when"],
}

# ─── Stop words (excluded from word-overlap scoring) ──────────────────────────
_STOP_WORDS = {
    'the', 'is', 'a', 'an', 'to', 'for', 'of', 'in', 'and', 'or',
    'it', 'do', 'my', 'me', 'i', 'we', 'our', 'can', 'how', 'what',
    'this', 'that', 'if', 'on', 'at', 'by', 'be', 'are', 'was', 'has',
    'you', 'your', 'does', 'will', 'with', 'about', 'tell', 'give',
    'which', 'where', 'when', 'why', 'who', 'would', 'could', 'should',
    'get', 'got', 'any', 'all', 'its', 'also', 'more', 'there',
}

# ─── Pre-built FAQ topic map (populated at startup by build_faq_topic_map) ────
_FAQ_TOPIC_MAP: list = []   # list of (question, answer, matched_topics: set)


def _get_question_topics(question: str) -> set:
    """Return set of topic names that match a given text string."""
    q       = question.lower()
    matched = set()
    for topic, phrases in TOPIC_FINGERPRINTS.items():
        if any(p in q for p in phrases):
            matched.add(topic)
    return matched


def build_faq_topic_map(faq: dict):
    """
    Pre-processes the FAQ dict at startup.
    Assigns topics to every FAQ question and stores in _FAQ_TOPIC_MAP.
    Call this once after loading _RAW_FAQ.
    """
    global _FAQ_TOPIC_MAP
    _FAQ_TOPIC_MAP = []
    for question, answer in faq.items():
        topics = _get_question_topics(question)
        _FAQ_TOPIC_MAP.append((question, answer, topics))
    print(f"[Knowledge] FAQ topic map built: {len(_FAQ_TOPIC_MAP)} entries.")


def semantic_faq_search(query: str, conv_ctx: dict = None) -> str | None:
    """
    Main entry point. Finds the best FAQ answer for a user query.

    Scoring formula per FAQ entry:
        score = (shared_topic_count × 3) + (word_overlap_ratio × 2) + trek_bonus

    Returns:
        Enriched answer string if score >= 3, else None.
    """
    if not _FAQ_TOPIC_MAP:
        return None

    q        = query.lower()
    ctx_trek = (conv_ctx or {}).get("context_trek", "")
    q_topics = _get_question_topics(q)

    # Word-level tokens with stop-words removed
    q_words = set(
        w for w in re.sub(r'[^a-z0-9 ]', '', q).split()
        if len(w) > 2 and w not in _STOP_WORDS
    )

    best_question = None
    best_answer   = None
    best_score    = 0.0

    for (faq_q, faq_a, faq_topics) in _FAQ_TOPIC_MAP:
        score = 0.0

        # 1. Topic overlap (each shared topic = 3 pts)
        topic_overlap = len(q_topics & faq_topics)
        score += topic_overlap * 3

        # 2. Word overlap — normalised ratio
        faq_words = set(
            w for w in re.sub(r'[^a-z0-9 ]', '', faq_q.lower()).split()
            if len(w) > 2 and w not in _STOP_WORDS
        )
        if faq_words and q_words:
            word_overlap = len(q_words & faq_words)
            score += word_overlap / max(len(q_words), len(faq_words)) * 2

        # 3. Trek boost (user's current trek matches FAQ question = +2)
        if ctx_trek and ctx_trek in faq_q.lower():
            score += 2

        if score > best_score:
            best_score    = score
            best_question = faq_q
            best_answer   = faq_a

    # Minimum score of 3 = at least 1 topic match required
    if best_score >= 3 and best_answer:
        return _enrich_faq_answer(best_question, best_answer, conv_ctx)

    return None


def _enrich_faq_answer(question: str, answer: str, conv_ctx: dict = None) -> str:
    """
    Wraps a raw FAQ answer with a contextual follow-up tip or question.
    Makes the response feel like a human support agent wrote it.
    """
    q_lower  = question.lower()
    ctx_trek = (conv_ctx or {}).get("context_trek")
    formatted = answer.strip()
    followup  = ""

    if any(w in q_lower for w in ["claim", "file", "submit"]):
        followup = "\n\n💡 **Tip:** Save the emergency number in your phone before your trek — our team can guide you through the claim process in real time."
    elif any(w in q_lower for w in ["cashless", "pay"]):
        followup = "\n\n💡 This is especially important at high altitudes where carrying large amounts of cash isn't practical."
    elif any(w in q_lower for w in ["helicopter", "evacuation", "medevac"]):
        followup = "\n\n🏔️ Would you like to know which specific package covers helicopter evacuation for your planned trek?"
    elif any(w in q_lower for w in ["ams", "altitude sickness", "sickness"]):
        followup = "\n\n⚠️ If you're currently experiencing symptoms, please call our emergency line immediately: India +91-844-876-5102 | Nepal +977-9810118211"
    elif any(w in q_lower for w in ["eligible", "who can", "age"]):
        followup = "\n\n📋 Would you like to know what documents you need to purchase a policy?"
    elif any(w in q_lower for w in ["best time", "month", "season"]):
        trek_hint = f" for {ctx_trek.title()}" if ctx_trek else ""
        followup  = f"\n\n🗓️ Are you planning your trek{trek_hint}? I can recommend the right safety package for your route."
    elif any(w in q_lower for w in ["contact", "phone", "reach"]):
        followup = "\n\n📞 Our team is available 24x7 — don't hesitate to reach out before, during, or after your trek."

    return formatted + followup
