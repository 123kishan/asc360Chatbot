import os
import sys

sys.path.append(r'e:\ascChatbotDemo\asc360_ai')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'asc360_ai.settings')
import django
django.setup()

from chatbot.ai_engine import ask_ai

tests = [
    ("test-1", "Is this a cashless policy?"),
    ("test-2", "Does medical evacuation include helicopter?"),
    ("test-3", "What packages do you offer?"),
    ("test-4", "How do I contact ASC360?"),
    ("test-5", "What services does ASC360 provide?"),
]

for sid, msg in tests:
    print(f"\n{'='*60}")
    print(f"Q: {msg}")
    print(f"{'='*60}")
    reply = ask_ai(sid, msg)
    print(f"A: {reply[:300]}...")
    print()
