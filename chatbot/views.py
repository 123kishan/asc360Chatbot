"""
ASC360 Chat API — views.py
===========================
Minimal update to support session-based memory.

Change from original:
  - Extracts 'session_id' from the POST JSON body
  - Passes session_id to ask_ai() for per-user conversation memory
  - Falls back to "default" session if frontend doesn't send session_id (backward compatible)

CUSTOMIZATION:
  - To use Django's built-in session framework instead, replace session_id logic
    with: session_id = request.session.session_key
  - To log conversations to DB, add a ChatLog.objects.create() call here.
"""

import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .ai_engine import ask_ai


@csrf_exempt
def chat_api(request):
    """
    POST /api/chat/
    ─────────────────────────────────────────────────────
    Request body (JSON):
        {
            "message": "User's chat message",
            "session_id": "unique-session-id-from-frontend"  ← NEW (optional, defaults to "default")
        }

    Response (JSON):
        {
            "reply": "AI-generated response",
            "session_id": "echoed session ID for frontend reference"
        }
    ─────────────────────────────────────────────────────
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)

            # Extract message
            user_message = data.get('message', '').strip()
            if not user_message:
                return JsonResponse({"reply": "Please provide a valid message."}, status=400)

            # Extract session_id — sent by the chat widget to maintain per-user memory.
            # Falls back to "default" for backward compatibility with older widget versions.
            # CUSTOMIZATION: Replace with Django session key if you prefer:
            #   session_id = request.session.session_key or "default"
            session_id = data.get('session_id', 'default').strip() or 'default'

            # Invoke the AI engine with memory context
            ai_reply = ask_ai(session_id=session_id, user_message=user_message)

            return JsonResponse({
                "reply": ai_reply,
                "session_id": session_id   # Echo back so frontend can store/confirm it
            })

        except json.JSONDecodeError:
            return JsonResponse({"reply": "Invalid JSON format in request body."}, status=400)
        except Exception as e:
            print(f"[Chat API] Unhandled error: {e}")
            return JsonResponse(
                {"reply": "An internal error occurred. Please try again shortly."},
                status=500
            )

    return JsonResponse({"reply": "Method not allowed. Please use POST."}, status=405)

def home_view(request):
    """Serve the demo frontend."""
    from django.shortcuts import render
    return render(request, 'index.html')
