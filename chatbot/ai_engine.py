"""
ASC360 AI Engine — Orchestrator  (v6)
======================================
This file is now a THIN ORCHESTRATOR.

All logic lives in chatbot/utils/ modules. This file only:
  1. Runs one-time startup tasks (DB sync, pydantic patch)
  2. Initialises the LLM and thread executor
  3. Imports helpers from utils/
  4. Runs the 17-step pipeline in ask_ai()

To change any logic, go to the relevant utils/ module:
  ┌─────────────────────────┬──────────────────────────────────────┐
  │ What to change           │ File to edit                         │
  ├─────────────────────────┼──────────────────────────────────────┤
  │ Constants / prompt text  │ utils/config.py                      │
  │ Knowledge loading        │ utils/knowledge_loader.py            │
  │ Session memory           │ utils/session_memory.py              │
  │ Trek/context tracking    │ utils/context_extractor.py           │
  │ FAQ search & topics      │ utils/faq_engine.py                  │
  │ Intent classification    │ utils/intent_detector.py             │
  │ Emergency detection      │ utils/emergency.py                   │
  │ Out-of-scope / identity  │ utils/scope_guard.py                 │
  │ Package recommendation   │ utils/recommendation.py              │
  │ Response strings         │ utils/response_builders.py           │
  │ LLM prompt assembly      │ utils/prompt_builder.py              │
  └─────────────────────────┴──────────────────────────────────────┘
"""

import os
import subprocess
import concurrent.futures

# ── Database → JSON Sync (run only once on first boot) ───────────────────────
script_path = os.path.join(os.path.dirname(__file__), "db_to_json.py")
sync_flag   = os.path.join(os.path.dirname(__file__), ".db_synced")

if os.path.exists(script_path) and not os.path.exists(sync_flag):
    try:
        subprocess.run(["python", script_path], timeout=15)
        with open(sync_flag, "w") as f:
            f.write("synced")
        print("[ASC360 AI] Database knowledge synced.")
    except Exception as e:
        print(f"[ASC360 AI] DB sync skipped: {e}")

# ── Pydantic V1 / Python 3.12+ Compatibility Patch ───────────────────────────
try:
    import pydantic.v1.fields
    import typing
    _old_set = pydantic.v1.fields.ModelField._set_default_and_type
    def _patched_set(self):
        try:
            _old_set(self)
        except Exception:
            self.type_ = typing.Any
            self.outer_type_ = typing.Any
            self.annotation = typing.Any
            self.required = False
            self.allow_none = True
    pydantic.v1.fields.ModelField._set_default_and_type = _patched_set
except ImportError:
    pass

from langchain_ollama import OllamaLLM

# ── Import all helpers from utils/ ────────────────────────────────────────────
from .utils.config           import LLM_MODEL, LLM_TIMEOUT_SEC, LLM_NUM_CTX, LLM_TEMPERATURE, LLM_NUM_THREAD, LLM_KEEP_ALIVE
from .utils.knowledge_loader import KNOWLEDGE_DICT, _RAW_FAQ
from .utils.session_memory   import get_session_memory, save_to_memory
from .utils.context_extractor import extract_conversation_context, TREK_KEYS
from .utils.faq_engine       import semantic_faq_search, build_faq_topic_map
from .utils.intent_detector  import detect_intent
from .utils.emergency        import check_emergency
from .utils.scope_guard      import check_out_of_scope, check_identity_question, OUT_OF_SCOPE_REPLY
from .utils.recommendation   import get_trek_recommendation, needs_clarification, PACKAGE_MAP
from .utils.response_builders import (
    build_emergency_response, build_emotional_response,
    build_recommendation_response, build_claim_response,
    build_greeting_response, build_repeat_escalation_response,
    build_kb_services_response, build_kb_safety_response,
    build_kb_contact_response, build_kb_packages_response,
    build_kb_mission_response, build_kb_corporate_response,
)
from .utils.prompt_builder   import build_prompt

# ── Build semantic FAQ index at startup ───────────────────────────────────────
build_faq_topic_map(_RAW_FAQ)

# ── LLM Initialization ────────────────────────────────────────────────────────
llm = None
try:
    llm = OllamaLLM(
        model=LLM_MODEL,
        num_ctx=LLM_NUM_CTX,
        keep_alive=LLM_KEEP_ALIVE,
        temperature=LLM_TEMPERATURE,
        num_thread=LLM_NUM_THREAD,
    )
    print("[ASC360 AI] Ollama phi3 initialized successfully.")
except Exception as e:
    print(f"[ASC360 AI] WARNING: Ollama failed: {e} — running in Demo Mode.")

LLM_EXECUTOR = concurrent.futures.ThreadPoolExecutor(max_workers=1)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN RESPONSE GENERATOR — 17-Step Pipeline
# ─────────────────────────────────────────────────────────────────────────────

def ask_ai(session_id: str, user_message: str) -> str:
    """
    Main entry point. Takes a session ID and user message, returns Aria's reply.

    Pipeline steps (in order):
      1.  Extract conversation context (trek, intent, repeats)
      2.  Repeat escalation — escalate to human if user is looping
      3.  Identity check — "who are you?" handled directly
      4.  Out-of-scope — block unrelated topics
      5.  Emergency detection — immediate medical protocol
      6.  Travel insurance boundary — clarify what ASC360 does NOT cover
      7.  Trek recommendation (intent-gated) — match trek + planning signal
      8.  Pricing guard — direct to contact for custom quote
      9.  Claim fast-path — exact email + document list
      10. Semantic FAQ search — MAIN answer source (topic + word overlap)
      11. Intent detection — classify remaining queries
      12. Claim intent handler — secondary claim check
      13. Emotional handler — nervous/scared users
      14. Clarification — vague intent resolution
      15. Secondary recommendation — packages/safety/unclear intents
      16. LLM call — Ollama phi3 with enriched prompt
      17. Demo fallback — KB synthesis if LLM unavailable/timed out
    """

    # ── STEP 1: Context ────────────────────────────────────────────────────────
    history   = get_session_memory(session_id)
    msg_lower = user_message.lower()
    conv_ctx  = extract_conversation_context(history, current_message=user_message)

    # ── STEP 2: Repeat escalation ──────────────────────────────────────────────
    if conv_ctx.get("is_repeat") and conv_ctx.get("last_was_unhelpful"):
        reply = build_repeat_escalation_response(conv_ctx)
        save_to_memory(session_id, user_message, reply)
        return reply

    # ── STEP 3: Identity check ─────────────────────────────────────────────────
    identity_reply = check_identity_question(msg_lower)
    if identity_reply:
        save_to_memory(session_id, user_message, identity_reply)
        return identity_reply

    # ── STEP 4: Out-of-scope ───────────────────────────────────────────────────
    if check_out_of_scope(msg_lower):
        reply = OUT_OF_SCOPE_REPLY
        save_to_memory(session_id, user_message, reply)
        return reply

    # ── STEP 5: Emergency ──────────────────────────────────────────────────────
    if check_emergency(msg_lower):
        reply = build_emergency_response()
        save_to_memory(session_id, user_message, reply)
        return reply

    # ── STEP 6: Travel insurance boundary ─────────────────────────────────────
    if any(phrase in msg_lower for phrase in [
        "travel insurance", "flight insurance", "hotel insurance",
        "baggage insurance", "flight cancellation", "trip cancellation", "luggage cover",
    ]):
        reply = (
            "ASC360 does **not** provide general travel insurance for flights, hotels, or baggage.\n\n"
            "Our services are specifically focused on **adventure safety** during treks and expeditions:\n\n"
            "• Emergency rescue coordination (helicopter, ground, foot)\n"
            "• Medical evacuation and altitude sickness treatment\n"
            "• 24x7 on-call emergency response\n"
            "• Mountain clinic expense coverage\n\n"
            "Think of us as your **adventure safety partner**, not a travel insurance provider.\n\n"
            "Would you like to know about our safety packages for a specific trek?"
        )
        save_to_memory(session_id, user_message, reply)
        return reply

    # ── STEP 7: Trek recommendation (intent-gated) ────────────────────────────
    rec = get_trek_recommendation(msg_lower, require_intent=True)
    if rec:
        reply = build_recommendation_response(rec, conv_ctx.get("context_trek"))
        save_to_memory(session_id, user_message, reply)
        return reply

    # ── STEP 8: Pricing guard ──────────────────────────────────────────────────
    if any(w in msg_lower for w in [
        "price", "cost", "how much", "pricing",
        "what is the fee", "what is the charge",
        "get a quote", "request quote", "affordable option",
    ]):
        ctx_trek  = conv_ctx.get("context_trek")
        trek_hint = f" for the {ctx_trek.title()} trek" if ctx_trek else ""
        reply = (
            f"ASC360 package pricing{trek_hint} depends on the trek route, "
            "expedition duration, and group size — there is no fixed public price.\n\n"
            "To get a customised quote, our team will need:\n"
            "• Your planned trek / destination\n"
            "• Approximate trek duration\n"
            "• Number of people\n\n"
            "📞 Reach us directly:\n"
            "• India: +91-844-876-5102 / +91-7303800101\n"
            "• Nepal: +977-9810118211\n"
            "• Website: https://asc360.com"
        )
        save_to_memory(session_id, user_message, reply)
        return reply

    # ── STEP 9: Claim fast-path ────────────────────────────────────────────────
    if any(k in msg_lower for k in [
        "file a claim", "how to claim", "claim process",
        "claims procedure", "submit a claim", "claim settlement",
        "raise a claim", "how do i claim", "what is the claim", "email claims",
    ]):
        reply = build_claim_response()
        save_to_memory(session_id, user_message, reply)
        return reply

    # ── STEP 10: Semantic FAQ search (CORE v6 upgrade) ─────────────────────────
    faq_hit = semantic_faq_search(user_message, conv_ctx)
    if faq_hit:
        save_to_memory(session_id, user_message, faq_hit)
        return faq_hit

    # ── STEP 11: Intent detection ──────────────────────────────────────────────
    intent = detect_intent(user_message, history, conv_ctx)

    # ── STEP 12: Claim intent ──────────────────────────────────────────────────
    if intent == "claim":
        reply = build_claim_response()
        save_to_memory(session_id, user_message, reply)
        return reply

    # ── STEP 13: Emotional ─────────────────────────────────────────────────────
    if intent == "emotional" and not check_emergency(user_message):
        reply = build_emotional_response()
        save_to_memory(session_id, user_message, reply)
        return reply

    # ── STEP 14: Clarification ─────────────────────────────────────────────────
    clarification = needs_clarification(user_message, history, conv_ctx)
    if clarification:
        save_to_memory(session_id, user_message, clarification)
        return clarification

    # ── STEP 15: Secondary recommendation ─────────────────────────────────────
    if intent in ("packages", "unclear", "safety"):
        rec = get_trek_recommendation(user_message, require_intent=True)
        if rec:
            reply = build_recommendation_response(rec, conv_ctx.get("context_trek"))
            save_to_memory(session_id, user_message, reply)
            return reply

    # ── STEP 16: LLM call ──────────────────────────────────────────────────────
    if llm:
        try:
            prompt = build_prompt(history, user_message, intent,
                                  conv_ctx=conv_ctx, rec=None)
            future = LLM_EXECUTOR.submit(llm.invoke, prompt)
            try:
                response = future.result(timeout=LLM_TIMEOUT_SEC)
                reply    = response.strip()
                save_to_memory(session_id, user_message, reply)
                return reply
            except concurrent.futures.TimeoutError:
                print(f"[ASC360 AI] LLM Timeout — session {session_id}")
        except Exception as e:
            print(f"[ASC360 AI] LLM Error: {e}")

    # ── STEP 17: Demo fallback (KB synthesis) ──────────────────────────────────
    print("[ASC360 AI] Demo Mode — KB synthesis fallback.")
    ctx_trek = conv_ctx.get("context_trek")

    if intent == "greeting":
        reply = build_greeting_response()

    elif intent == "claim":
        reply = build_claim_response()

    elif intent == "packages":
        trek_key = next((tk for tk in TREK_KEYS if tk in msg_lower), None)
        reply    = build_kb_packages_response(trek_key) or (
            "ASC360 offers trek-specific adventure safety packages. "
            "Which destination are you planning?"
        )

    elif intent == "services":
        reply = build_kb_services_response()

    elif intent == "altitude_scenario":
        reply = (
            "If a trekker develops altitude sickness during an ASC360-covered expedition, "
            "here's exactly what happens:\n\n"
            "1️⃣ **Immediate 24x7 alert** — our emergency response team is notified instantly\n"
            "2️⃣ **On-call mountain doctor** — provides remote medical guidance to your team\n"
            "3️⃣ **Rescue coordination** — ground teams deployed and/or helicopter evacuation arranged\n"
            "4️⃣ **Cashless medevac** — evacuated to nearest hospital or mountain clinic at no upfront cost\n"
            "5️⃣ **Full coverage** — AMS, HAPE & HACE treatment costs covered under all packages\n\n"
            "📋 **Important:** The evacuation procedure starts with a call to our emergency numbers:\n"
            "• India (24x7): +91-844-876-5102\n"
            "• Nepal (24x7): +977-9810118211\n\n"
            "Which trek are you planning? I'll show you the specific package that covers this."
        )

    elif intent == "coverage_scope":
        reply = build_kb_corporate_response("coverage_scope")

    elif intent == "corporate":
        reply = build_kb_corporate_response("corporate")

    elif intent == "comparative":
        reply = build_kb_corporate_response("comparative")

    elif intent == "safety":
        if ctx_trek and any(w in msg_lower for w in
                            ['include', 'does it', 'is it', 'helicopter', 'cover', 'evacuation']):
            pkg_name = PACKAGE_MAP.get(ctx_trek, {}).get('name', ctx_trek.title() + ' Package')
            reply = (
                f"Yes! The **{pkg_name}** includes:\n\n"
                "• ✅ Priority helicopter evacuation from high-altitude zones\n"
                "• ✅ 24x7 emergency response support\n"
                "• ✅ AMS, HAPE & HACE altitude sickness treatment\n"
                "• ✅ Cashless medical evacuation\n"
                "• ✅ Mountain clinic expense coverage\n\n"
                "Is there anything else you'd like to know about this package?"
            )
        else:
            reply = build_kb_safety_response()

    elif intent == "contact":
        reply = build_kb_contact_response()

    elif intent == "pricing":
        trek_hint = f" for the {ctx_trek.title()} trek" if ctx_trek else ""
        reply = (
            f"ASC360 packages{trek_hint} are priced based on route, trek duration, "
            "and group size — no fixed public rate.\n\n"
            "📞 To get an accurate quote:\n"
            "• India: +91-844-876-5102 / +91-7303800101\n"
            "• Nepal: +977-9810118211\n"
            "• Website: https://asc360.com"
        )

    elif intent == "mission":
        reply = build_kb_mission_response()

    elif intent == "clarify":
        reply = needs_clarification(user_message, history, conv_ctx) or (
            "I'd love to help you find the right coverage! "
            "Which trek or destination are you planning?"
        )

    elif intent == "target_customer":
        from .utils.knowledge_loader import _RAW_CORPORATE
        if _RAW_CORPORATE and _RAW_CORPORATE.get('target_customers'):
            customers = _RAW_CORPORATE['target_customers']
            lines = ["ASC360 serves a diverse range of adventure enthusiasts:\n"]
            for cust in customers:
                lines.append(f"• {cust}")
            lines.append("\nAre you looking for individual or group coverage?")
            reply = "\n".join(lines)
        else:
            reply = (
                "ASC360 serves:\n\n"
                "• 🧗 **Individual trekkers** — solo adventurers on Himalayan routes\n"
                "• 🏔️ **Mountaineers** — summit attempt coverage\n"
                "• 🗺️ **Tour operators** — group and expedition safety packages\n"
                "• 🏢 **Corporate groups** — team adventure event coverage\n"
                "• 🌍 **International trekkers** — foreign nationals on Himalayan treks\n\n"
                "Are you looking for individual or group coverage?"
            )

    else:
        reply = (
            "That's a great question! For the most comprehensive and up-to-date "
            "information, you can explore ASC360's full range of services at "
            "**https://asc360.com**.\n\n"
            "Alternatively, I can help you right now with:\n"
            "• A specific trek recommendation (Everest, Manaslu, Annapurna, Kailash?)\n"
            "• Safety coverage and policy details\n"
            "• How to file a claim (email: claims@asc360.com)\n"
            "• Corporate or group expedition coverage\n\n"
            "📞 Or reach our team directly:\n"
            "• India: +91-844-876-5102  |  Nepal: +977-9810118211"
        )

    save_to_memory(session_id, user_message, reply)
    return reply