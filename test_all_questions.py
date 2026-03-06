"""
Test all 12 question types — Demo Mode (no LLM).
Forces llm=None to test the deterministic fallback pipeline.
"""
import os, sys
sys.path.append(r'e:\ascChatbotDemo\asc360_ai')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'asc360_ai.settings')
import django
django.setup()

import chatbot.ai_engine as engine
engine.llm = None  # Force demo mode for fast testing
from chatbot.ai_engine import ask_ai

SESSION = "test-12-questions"

TESTS = [
    ("Q1: Company Understanding",
     "What does ASC360 do and how does it help adventure travelers?"),
    ("Q2: Service Explanation",
     "What kind of services does ASC360 provide during trekking or expeditions?"),
    ("Q3: Specific Package",
     "Do you provide safety coverage for Everest Base Camp trekking?"),
    ("Q4: Emergency Scenario",
     "If someone gets altitude sickness during a trek, how does ASC360 help?"),
    ("Q5: Coverage Scope",
     "Are your rescue and safety services available only in Nepal or in other locations too?"),
    ("Q6: Target Customer",
     "Who usually uses ASC360 services? Individual trekkers or expedition companies?"),
    ("Q7: Corporate/B2B",
     "Do you provide safety services for corporate adventure events or group expeditions?"),
    ("Q8: Contact/Booking",
     "How can I contact ASC360 if I want to book safety coverage for my trek?"),
    ("Q9: Edge Case (Travel Insurance)",
     "Does ASC360 provide travel insurance for flights and hotels?"),
    ("Q10: Multi-Question",
     "I am planning Everest Base Camp trek. Do I need rescue coverage and what benefits does ASC360 provide?"),
    ("Q11: Comparative Reasoning",
     "Why should someone choose ASC360 instead of going on a trek without safety coverage?"),
]

print("=" * 70)
print("ASC360 AI ASSISTANT — 12-QUESTION TEST (DEMO MODE)")
print("=" * 70)

passed = 0
for label, question in TESTS:
    print(f"\n{'─' * 60}")
    print(f"  {label}")
    print(f"  Q: {question}")
    print(f"{'─' * 60}")
    response = ask_ai(SESSION, question)
    print(f"  A: {response}")
    if len(response) > 50:
        passed += 1
        print(f"  ✅ PASS")
    else:
        print(f"  ❌ FAIL — Response too short")

# Q12: Follow-up context test (two messages)
print(f"\n{'─' * 60}")
print("  Q12: Follow-Up Context (Message 1)")
msg1 = "Tell me about Everest Base Camp safety coverage."
print(f"  Q: {msg1}")
print(f"{'─' * 60}")
r1 = ask_ai("test-followup", msg1)
print(f"  A: {r1}")

print(f"\n{'─' * 60}")
print("  Q12: Follow-Up Context (Message 2)")
msg2 = "Does it include helicopter evacuation?"
print(f"  Q: {msg2}")
print(f"{'─' * 60}")
r2 = ask_ai("test-followup", msg2)
print(f"  A: {r2}")

if "helicopter" in r2.lower() and "include" in r2.lower():
    passed += 1
    print(f"  ✅ PASS — Context maintained")
else:
    print(f"  ❌ FAIL — Context lost")

print(f"\n{'=' * 70}")
print(f"  RESULTS: {passed}/12 PASSED")
print("=" * 70)
