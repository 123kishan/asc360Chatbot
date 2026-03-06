"""
response_builders.py — All Response Builder Functions
=======================================================
Pure string-formatting functions. Each function takes structured data
(from knowledge_loader, recommendation, etc.) and returns a formatted
string ready to send to the user.

NAMING CONVENTION:
  build_*     — builds a response from scratch (no KB dependency)
  build_kb_*  — builds a response by querying raw JSON knowledge base objects

These are called in TWO places:
  1. Fast-path handlers in ai_engine.py (before LLM, deterministic)
  2. Demo fallback in ai_engine.py (when LLM is unavailable/timed out)
"""

from .knowledge_loader import (
    _RAW_FAQ, _RAW_PACKAGES, _RAW_SAFETY, _RAW_SERVICES,
    _RAW_CORPORATE, _RAW_CONTACT,
)
from .recommendation import PACKAGE_MAP


# ══════════════════════════════════════════════════════════════════════════════
# FAST-PATH BUILDERS (used before LLM call)
# ══════════════════════════════════════════════════════════════════════════════

def build_emergency_response() -> str:
    """Returns the full 6-step medical emergency protocol."""
    return (
        "🚨 **EMERGENCY — Please Act Immediately**\n\n"
        "The symptoms you're describing at altitude are serious and require immediate action.\n\n"
        "⚠️ **FIRST AID — RIGHT NOW:**\n"
        "1. **DESCEND immediately** — even 300-500m can be life-saving.\n"
        "2. Do NOT let the person sleep or lose consciousness.\n"
        "3. Give supplemental oxygen if available.\n"
        "4. Administer Dexamethasone (8mg) if available.\n"
        "5. Use a Gamow pressure bag if available.\n"
        "6. Keep warm and hydrated.\n\n"
        "📞 **EMERGENCY CONTACTS — CALL NOW:**\n"
        "• India (24x7): +91-844-876-5102 / +91-7303800101\n"
        "• Nepal (24x7): +977-9810118211\n\n"
        "Our rescue coordination team is on standby. Every second matters."
    )


def build_emotional_response() -> str:
    """Warm, reassuring response for nervous/worried users (no emergency symptoms)."""
    return (
        "It's completely natural to feel this way — high-altitude trekking is a serious "
        "undertaking, and your caution shows good judgment. 🌟\n\n"
        "Here are practical tips that help most trekkers build confidence:\n\n"
        "• **Acclimatize properly** — spend extra nights at intermediate altitudes\n"
        "• **Hydrate consistently** — 3-4 litres of water per day above 3,500m\n"
        "• **Ascend gradually** — follow the 'climb high, sleep low' principle\n"
        "• **Know the warning signs** — AMS starts as a mild headache; early descent resolves it\n"
        "• **Trek with an experienced guide** — local guides dramatically improve safety\n\n"
        "ASC360's safety coverage gives you a complete safety net: 24x7 emergency support, "
        "helicopter evacuation, and on-call mountain doctors — so you can focus on the "
        "experience, not the worry.\n\n"
        "Would you like to know which coverage package fits your planned route?"
    )


def build_recommendation_response(rec: dict, context_trek: str = None) -> str:
    """Formats a trek-specific package recommendation."""
    return (
        f"For your trek, I'd specifically recommend:\n\n"
        f"🏆 **{rec['name']}**\n\n"
        f"This package is {rec['why']}\n\n"
        f"Coverage includes:\n"
        f"• Priority helicopter evacuation\n"
        f"• 24x7 emergency response support\n"
        f"• AMS, HAPE & HACE altitude sickness treatment\n"
        f"• Cashless medical evacuation\n"
        f"• Mountain clinic expense coverage\n\n"
        f"{rec['follow_up']}"
    )


def build_claim_response() -> str:
    """
    Returns the claim filing process.
    Prefers FAQ data if available; falls back to hardcoded if not.
    """
    if _RAW_FAQ:
        for q, a in _RAW_FAQ.items():
            if "file a claim" in q.lower() or "how do i file" in q.lower():
                return (
                    f"{a}\n\n"
                    "📧 **claims@asc360.com**\n\n"
                    "📞 For immediate assistance:\n"
                    "• India (24x7): +91-844-876-5102\n"
                    "• Nepal (24x7): +977-9810118211"
                )
    return (
        "To file a claim with ASC360:\n\n"
        "1️⃣ **Email:** claims@asc360.com with the following documents:\n"
        "   • SBAR report (from your guide/operator)\n"
        "   • Medical reports and prescriptions\n"
        "   • Hospital and evacuation bills\n"
        "   • Policy copy and ID proof\n\n"
        "2️⃣ **Contact our team directly** — they'll guide you through the full process.\n\n"
        "3️⃣ **Cashless evacuation** — if medically necessary and pre-approved, helicopter "
        "evacuations may be arranged directly on a cashless basis.\n\n"
        "📞 Emergency / Claims Support (24x7):\n"
        "• India: +91-844-876-5102 / +91-7303800101\n"
        "• Nepal: +977-9810118211\n"
        "• Email: info@asc360.com"
    )


def build_greeting_response() -> str:
    """Initial greeting — lists what Aria can help with."""
    return (
        "Hello! I'm **Aria**, ASC360's AI Assistant. 😊\n\n"
        "ASC360 is a world-class **adventure safety, rescue & risk management** company "
        "specialising in high-altitude Himalayan expeditions.\n\n"
        "Here's what I can help you with:\n"
        "🏔️ **Safety packages** — Trek-specific coverage for Everest, Annapurna, Manaslu, Kailash & more\n"
        "🚁 **Rescue services** — Helicopter evacuation, ground rescue & 24x7 emergency response\n"
        "💊 **Medical support** — AMS, HAPE & HACE treatment, mountain clinic coverage\n"
        "📋 **Policy questions** — Cashless coverage, eligibility, documents, claims\n"
        "👥 **Corporate groups** — Team expedition safety solutions\n\n"
        "Which trek or destination are you planning? I'll recommend the right coverage for you!"
    )


def build_repeat_escalation_response(conv_ctx: dict) -> str:
    """Escalates to human support when user repeats a question after an unhelpful answer."""
    trek      = conv_ctx.get("context_trek")
    trek_hint = f" about your {trek.title()} expedition" if trek else ""
    return (
        f"I want to make sure you get the right answer{trek_hint}. "
        "Let me connect you directly with our team:\n\n"
        "📞 **ASC360 Support (24x7):**\n"
        "• India: +91-844-876-5102 / +91-7303800101\n"
        "• Nepal: +977-9810118211\n"
        "• Email: info@asc360.com\n"
        "• Website: https://asc360.com\n\n"
        "Could you also rephrase what you're looking for? I'll do my best to help."
    )


# ══════════════════════════════════════════════════════════════════════════════
# KB BUILDERS (used in demo fallback — build from raw JSON data)
# ══════════════════════════════════════════════════════════════════════════════

def build_kb_services_response() -> str:
    """Lists services from _RAW_SERVICES JSON if available."""
    if _RAW_SERVICES:
        lines = ["ASC360 provides a comprehensive suite of adventure safety services:\n"]
        for svc in _RAW_SERVICES:
            lines.append(f"• **{svc['service_name']}** — {svc.get('description', '')}")
        lines.append("\nWould you like to know more about any of these services?")
        return "\n".join(lines)
    return (
        "ASC360 provides a comprehensive suite of adventure safety services:\n\n"
        "• **Emergency Rescue Coordination** — helicopter, ground team & foot rescue\n"
        "• **Medical Evacuation (Medevac)** — cashless evacuation to nearest hospital\n"
        "• **24x7 Emergency Response** — round-the-clock support via India & Nepal lines\n"
        "• **Altitude Sickness Management** — AMS, HAPE & HACE treatment\n"
        "• **Search & Rescue (SAR)** — specialist teams for remote mountain terrain\n"
        "• **Wilderness Medicine Support** — on-call mountain doctors\n"
        "• **Corporate Expedition Safety** — group and team coverage packages\n\n"
        "For full details, visit https://asc360.com"
    )


def build_kb_safety_response() -> str:
    """Lists safety features from _RAW_SAFETY JSON if available."""
    if _RAW_SAFETY:
        lines = ["ASC360's safety coverage includes:\n"]
        for feat in _RAW_SAFETY:
            lines.append(f"• **{feat['feature']}** — {feat.get('detail', '')}")
        lines.append("\nIs there a specific coverage feature you'd like to know more about?")
        return "\n".join(lines)
    return (
        "ASC360's safety coverage includes:\n\n"
        "• **Priority helicopter evacuation** from high-altitude zones\n"
        "• **24x7 emergency response** — India & Nepal hotlines\n"
        "• **AMS, HAPE & HACE treatment** — all altitude sickness covered\n"
        "• **Cashless medical evacuation** — no upfront costs in emergencies\n"
        "• **Mountain clinic expense coverage**\n"
        "• **Ground rescue team deployment** for remote terrain\n"
        "• **Personal accident cover** and repatriation of mortal remains\n\n"
        "Is there a specific coverage feature you'd like to know more about?"
    )


def build_kb_contact_response() -> str:
    """Returns contact information from _RAW_CONTACT JSON if available."""
    c = _RAW_CONTACT
    if c:
        lines = ["You can reach ASC360 through:\n"]
        if c.get('india_office'):
            lines.append(f"• **India Office:** {c['india_office'].get('address', '')}")
            lines.append(f"  📞 {c['india_office'].get('phone', '')}\n")
        if c.get('nepal_office'):
            lines.append(f"• **Nepal Office:** {c['nepal_office'].get('address', '')}")
            lines.append(f"  📞 {c['nepal_office'].get('phone', '')}\n")
        if c.get('website'):
            lines.append(f"• **Website:** {c['website']}")
        lines.append("\nOur team is available 24x7!")
        return "\n".join(lines)
    return (
        "You can reach ASC360 through:\n\n"
        "• **India Office** — 📞 +91-844-876-5102 / +91-7303800101 (24x7)\n"
        "• **Nepal Office** — 📞 +977-9810118211 (24x7)\n"
        "• **Email:** info@asc360.com\n"
        "• **For Tibet travelers:** Use VPN-enabled WhatsApp or Gmail\n"
        "• **Website:** https://asc360.com\n\n"
        "Our team is available 24x7 and happy to help!"
    )


def build_kb_packages_response(trek_filter: str = None) -> str | None:
    """
    Returns package info from _RAW_PACKAGES JSON.
    If trek_filter given, returns the specific package for that trek.
    Otherwise lists all packages.
    """
    if _RAW_PACKAGES:
        if trek_filter:
            for pkg in _RAW_PACKAGES:
                if (trek_filter in pkg.get('trek', '').lower() or
                        trek_filter in pkg.get('package_name', '').lower()):
                    lines = [
                        f"For your trek, I'd specifically recommend:\n",
                        f"🏆 **{pkg['package_name']}**\n",
                        f"{pkg.get('description', '')}\n",
                    ]
                    if pkg.get('coverage_includes'):
                        lines.append("Coverage includes:")
                        for item in pkg['coverage_includes']:
                            lines.append(f"• {item}")
                    return "\n".join(lines)
        # All packages
        lines = ["ASC360 offers the following Safety Rescue Packages:\n"]
        for pkg in _RAW_PACKAGES:
            lines.append(f"• **{pkg['package_name']}** — {pkg.get('description', '')}")
        lines.append("\nWhich destination are you planning? I'll recommend the right package.")
        return "\n".join(lines)

    # Final fallback: use PACKAGE_MAP
    if trek_filter and trek_filter in PACKAGE_MAP:
        rec = PACKAGE_MAP[trek_filter]
        return build_recommendation_response(rec)
    return None


def build_kb_mission_response() -> str:
    """Returns ASC360's mission/vision from _RAW_CORPORATE JSON if available."""
    c = _RAW_CORPORATE
    if c:
        lines = [f"{c.get('company_name', 'ASC360')} is {c.get('about', 'an adventure safety company.')}"]
        if c.get('tagline'):
            lines.append(f"\n🎯 **Tagline:** \"{c['tagline']}\"")
        if c.get('mission'):
            lines.append(f"\n📌 **Mission:** {c['mission']}")
        if c.get('vision'):
            lines.append(f"\n🔍 **Vision:** {c['vision']}")
        if c.get('why_choose_us'):
            lines.append("\n**Why Choose ASC360?**")
            for item in c['why_choose_us']:
                lines.append(f"• {item}")
        lines.append("\nIs there anything specific about ASC360 you'd like to explore?")
        return "\n".join(lines)
    return (
        "**ASC360** is a world-class adventure safety, rescue & risk management company "
        "specialising in high-altitude expeditions across the Himalayas.\n\n"
        "🎯 Our mission: Ensure every trekker and mountaineer has access to world-class "
        "safety coverage, emergency rescue, and medical support — wherever they are.\n\n"
        "• Trusted by individual trekkers, tour operators, and corporate groups\n"
        "• Operating across Nepal, India, Tibet, and Himalayan corridors\n"
        "• 24x7 emergency response with dedicated mountain doctors\n\n"
        "Visit https://asc360.com for more information."
    )


def build_kb_corporate_response(intent: str) -> str:
    """
    Handles coverage_scope, corporate, and comparative intents.
    Each uses _RAW_CORPORATE JSON if available, otherwise falls back to hardcoded.
    """
    c = _RAW_CORPORATE

    if intent == "coverage_scope":
        if c and c.get('coverage_scope'):
            scope = c['coverage_scope']
            lines = ["ASC360's rescue and safety services primarily cover:\n"]
            for region in scope.get('primary_regions', []):
                lines.append(f"• {region}")
            if scope.get('coverage_note'):
                lines.append(f"\n{scope['coverage_note']}")
            lines.append("\nWhich region are you planning to trek in?")
            return "\n".join(lines)
        return (
            "ASC360 primarily operates across the **Himalayan region**, including:\n\n"
            "• 🇳🇵 **Nepal** — Everest, Annapurna, Manaslu, and all major trekking routes\n"
            "• 🇮🇳 **India** — Kailash Mansarovar, Ladakh, Spiti, and Himalayan corridors\n"
            "• 🏔️ **Tibet** — Kailash Yatra and border crossing routes\n\n"
            "Custom safety planning is available for other high-altitude destinations worldwide. "
            "ASC360 has served adventurers from India, Nepal, Europe, and across the globe.\n\n"
            "Which region are you planning to trek in?"
        )

    if intent == "corporate":
        if c and c.get('corporate_services'):
            corp  = c['corporate_services']
            lines = [f"{corp.get('description', '')}\n", "Corporate service offerings:"]
            for offering in corp.get('offerings', []):
                lines.append(f"• {offering}")
            lines.append("\nWould you like to discuss coverage for your team or event?")
            return "\n".join(lines)
        return (
            "ASC360 provides tailored safety solutions for **corporate adventure groups**:\n\n"
            "• Custom group safety packages for team expeditions\n"
            "• Dedicated emergency coordinator for corporate events\n"
            "• Bulk coverage options for large groups\n"
            "• Pre-expedition safety briefings and risk assessments\n"
            "• 24x7 emergency response dedicated to your group\n\n"
            "Would you like to discuss coverage for your team or event?\n"
            "📞 India: +91-844-876-5102 | Nepal: +977-9810118211"
        )

    if intent == "comparative":
        if c and c.get('why_choose_us'):
            lines = ["Here's why adventure safety coverage matters:\n\n✅ **With ASC360 coverage:**"]
            for r in c['why_choose_us']:
                lines.append(f"• {r}")
            lines.append("\nWould you like to explore which package fits your planned trek?")
            return "\n".join(lines)
        return (
            "Trekking without safety coverage at high altitude is a significant risk. Here's why:\n\n"
            "⚠️ **Without coverage:**\n"
            "• Helicopter evacuation costs $3,000–$10,000+ out of pocket\n"
            "• No coordinated rescue — you rely on local emergency services\n"
            "• No 24x7 expert guidance during a medical crisis\n\n"
            "✅ **With ASC360 coverage:**\n"
            "• Cashless helicopter evacuation — no upfront payment\n"
            "• 24x7 emergency response with trained mountain doctors\n"
            "• AMS, HAPE & HACE treatment fully covered\n"
            "• Peace of mind to focus on your trek\n\n"
            "Would you like to know about our packages for your specific route?"
        )

    return ""
