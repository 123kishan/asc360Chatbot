"""
emergency.py — Emergency Detection
====================================
Detects genuine medical emergencies from user messages.

TWO TIERS of detection:
  TIER 1 — Direct emergency words (SOS, mayday, dying, etc.)
            → Immediate emergency response, no further checks needed.

  TIER 2 — Symptom + altitude context combination
            → "I have a severe headache at base camp" = emergency
            → "I have a headache" alone (no altitude context) = NOT emergency
            → "I'm worried about altitude sickness" (future concern) = NOT emergency

WHY STRICT DETECTION?
  False positives (treating non-emergencies as emergencies) erode user trust
  and make the bot feel alarmist. False negatives (missing real emergencies)
  are dangerous. The two-tier approach minimises both.
"""

# ─── Tier 1: Direct distress signals ──────────────────────────────────────────
ACTIVE_EMERGENCY_WORDS = [
    "sos", "mayday", "dying", "send help",
    "need rescue now", "stranded", "collapsed", "fell down the mountain",
]

# ─── Tier 2a: Medical symptoms that are dangerous at altitude ─────────────────
EMERGENCY_SYMPTOMS = [
    "severe headache", "loss of coordination", "can't coordinate",
    "losing balance", "confusion", "confused", "unconscious", "passed out",
    "not breathing", "fluid in lungs", "lungs filling", "extreme breathlessness",
    "can't breathe", "cannot breathe", "difficulty breathing",
    "chest pain", "vomiting blood", "collapsed", "can't breathe properly",
    "not breathing properly",
]

# ─── Tier 2b: Altitude context words (needed alongside mild symptoms) ──────────
ALTITUDE_CONTEXT = [
    "altitude", "mountain", "summit", "base camp", "trek", "high altitude", "above 4000"
]


def check_emergency(message: str) -> bool:
    """
    Returns True if the message appears to describe an active medical emergency.

    Decision logic:
      1. Any ACTIVE_EMERGENCY_WORDS present? → True
      2. Any EMERGENCY_SYMPTOMS present? → True
      3. Altitude context + first-person description + mild symptom? → True
      4. Otherwise → False
    """
    msg = message.lower()

    # Tier 1: distress words
    if any(sig in msg for sig in ACTIVE_EMERGENCY_WORDS):
        return True

    # Clear medical symptoms (dangerous at any altitude)
    if any(symptom in msg for symptom in EMERGENCY_SYMPTOMS):
        return True

    # Tier 2: altitude + present-tense reporting + mild symptoms
    altitude_present = any(c in msg for c in ALTITUDE_CONTEXT)
    describing_now   = any(w in msg for w in [
        "i have", "i'm having", "i feel", "feeling",
        "she has", "he has", "friend has", "my friend",
        "he is", "she is", "someone is",
    ])
    mild_symptoms    = any(s in msg for s in [
        "ams", "hape", "hace", "headache", "vomiting",
        "dizzy", "breathe", "breathing", "unconscious",
    ])

    if altitude_present and describing_now and mild_symptoms:
        return True

    return False
