import os
import sys

# Add the project directory to sys.path
sys.path.append(r'e:\ascChatbotDemo\asc360_ai')

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'asc360_ai.settings')
import django
django.setup()

from chatbot.ai_engine import ask_ai

session_id = "test-session"
user_message = "tell me about company"

print(f"Testing ask_ai with message: '{user_message}'")
try:
    response = ask_ai(session_id, user_message)
    print(f"AI Response: {response}")
except Exception as e:
    print(f"Error: {e}")
