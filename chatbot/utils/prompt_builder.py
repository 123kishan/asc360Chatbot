"""
prompt_builder.py — LLM Prompt Assembler
=========================================
Assembles the final prompt string sent to the Ollama LLM.

THREE components of the prompt:
  1. INSTRUCTION INJECTION — Appends a hidden instruction to the user message
     that tells the LLM exactly how to respond for this intent.
     (e.g. "give the claims email, list required documents")

  2. KNOWLEDGE BLOCK SELECTION — Chooses which JSON knowledge blocks are most
     relevant for this intent and appends them as context.
     (e.g. "claim" intent → FAQ + contact blocks; "pricing" → packages block)

  3. FINAL ASSEMBLY — Fills in the SYSTEM_PROMPT_HEADER template with:
       {knowledge} = selected KB blocks
       {history}   = formatted conversation history
       {user_message} = enriched user message with instruction appended

WHY SELECTIVE KNOWLEDGE?
  The phi3 model has a small context window (768 tokens). Injecting the ENTIRE
  knowledge base would overflow the context, causing truncation and worse answers.
  Selecting only the relevant 1-3 KB blocks keeps the prompt focused and within limit.
"""

from .config import SYSTEM_PROMPT_HEADER
from .knowledge_loader import KNOWLEDGE_DICT
from .session_memory import format_history


def build_prompt(history: list, user_message: str, intent: str,
                 conv_ctx: dict = None, rec: dict = None) -> str:
    """
    Builds the full LLM prompt for a given conversation turn.

    Args:
        history:      Conversation history list.
        user_message: Raw user message.
        intent:       Detected intent string.
        conv_ctx:     Context dict from context_extractor.
        rec:          Package recommendation dict (if any).

    Returns:
        Complete prompt string ready to send to OllamaLLM.invoke().
    """
    enriched_message = user_message
    ctx_trek         = (conv_ctx or {}).get("context_trek")

    # ── Step 1: Intent-specific instruction injection ──────────────────────────
    intent_instructions = {
        "claim": (
            "\n[INSTRUCTION: User is asking about the claims process. "
            "Give the exact email claims@asc360.com and list required documents: "
            "SBAR report, medical reports, hospital bills, policy copy, ID proof. "
            "Do NOT describe safety coverage features.]"
        ),
        "unclear": (
            "\n[INSTRUCTION: User's request is unclear. Ask ONE polite clarifying question only.]"
        ),
        "clarify": (
            "\n[INSTRUCTION: User wants help choosing. Ask about trek/destination first.]"
        ),
        "emotional": (
            "\n[INSTRUCTION: Respond with warm reassurance and practical tips. "
            "No emergency protocol. No contact numbers.]"
        ),
        "altitude_scenario": (
            "\n[INSTRUCTION: Explain how ASC360 handles altitude sickness: "
            "emergency team alert, on-call doctor, rescue coordination, cashless medevac. "
            "Be informative — this is NOT an active emergency.]"
        ),
        "coverage_scope": (
            "\n[INSTRUCTION: Explain Nepal/India/Tibet coverage. Mention both offices.]"
        ),
        "corporate": (
            "\n[INSTRUCTION: Explain group/corporate safety coverage and team packages.]"
        ),
        "comparative": (
            "\n[INSTRUCTION: Explain risks of trekking without coverage. Be persuasive but factual.]"
        ),
    }

    if intent in intent_instructions:
        enriched_message += intent_instructions[intent]
    elif intent == "pricing":
        trek_hint = f" for the {ctx_trek.title()} trek" if ctx_trek else ""
        enriched_message += (
            f"\n[INSTRUCTION: User asks about pricing{trek_hint}. "
            "Say pricing depends on route, duration, group size. Don't invent numbers.]"
        )
    elif intent == "safety" and ctx_trek:
        enriched_message += (
            f"\n[INSTRUCTION: Answer specifically about the {ctx_trek.title()} package's "
            f"helicopter evacuation and rescue coverage.]"
        )
    elif rec:
        enriched_message += (
            f"\n[INSTRUCTION: Recommend ONLY the {rec['name']}. "
            f"Ask: {rec['follow_up']}. Do NOT list all packages.]"
        )

    # ── Step 2: Select relevant knowledge blocks ───────────────────────────────
    blocks = []

    if intent == "claim":
        if "faq"     in KNOWLEDGE_DICT: blocks.append(KNOWLEDGE_DICT["faq"])
        if "contact" in KNOWLEDGE_DICT: blocks.append(KNOWLEDGE_DICT["contact"])

    elif intent in KNOWLEDGE_DICT and intent not in ["unclear", "greeting"]:
        blocks.append(KNOWLEDGE_DICT[intent])
        if intent == "packages" and "safety"   in KNOWLEDGE_DICT:
            blocks.append(KNOWLEDGE_DICT["safety"])
        if intent == "safety"   and "packages" in KNOWLEDGE_DICT:
            blocks.append(KNOWLEDGE_DICT["packages"])

    elif intent in ["emotional", "clarify"]:
        if "packages" in KNOWLEDGE_DICT: blocks.append(KNOWLEDGE_DICT["packages"])
        if "safety"   in KNOWLEDGE_DICT: blocks.append(KNOWLEDGE_DICT["safety"])

    elif intent == "pricing":
        if "packages" in KNOWLEDGE_DICT: blocks.append(KNOWLEDGE_DICT["packages"])

    elif intent in ["altitude_scenario", "coverage_scope",
                    "target_customer", "corporate", "comparative"]:
        if "corporate" in KNOWLEDGE_DICT: blocks.append(KNOWLEDGE_DICT["corporate"])
        if "services"  in KNOWLEDGE_DICT: blocks.append(KNOWLEDGE_DICT["services"])
        if "safety"    in KNOWLEDGE_DICT: blocks.append(KNOWLEDGE_DICT["safety"])
        if "faq"       in KNOWLEDGE_DICT: blocks.append(KNOWLEDGE_DICT["faq"])

    else:
        if "faq"       in KNOWLEDGE_DICT: blocks.append(KNOWLEDGE_DICT["faq"])
        if "corporate" in KNOWLEDGE_DICT: blocks.append(KNOWLEDGE_DICT["corporate"])
        if "services"  in KNOWLEDGE_DICT: blocks.append(KNOWLEDGE_DICT["services"])

    # Always append contact info
    if "contact" in KNOWLEDGE_DICT:
        blocks.append(KNOWLEDGE_DICT["contact"])

    relevant_context = "\n\n".join(blocks)

    # ── Step 3: Fill in the system prompt template ────────────────────────────
    return SYSTEM_PROMPT_HEADER.format(
        knowledge=relevant_context,
        history=format_history(history),
        user_message=enriched_message,
    )
