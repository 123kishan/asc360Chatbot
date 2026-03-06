# ASC360 AI Chatbot — Manager's Technical Guide

**Project:** ASC360 Aria — AI Customer Support Assistant  
**Version:** v6 (Enterprise Production)  
**Technology:** Python / Django / Ollama (phi3) / LangChain  
**Prepared by:** Development Team  
**Date:** March 2026

---

## 1. What the System Does

**Aria** is an AI-powered chat assistant embedded in the ASC360 website. When a visitor asks a question, Aria answers instantly — without a human agent — using:

1. ASC360's own knowledge base (JSON files)
2. A 17-step decision pipeline (pure Python logic)
3. A local AI language model (phi3 via Ollama, runs on-premises — **no external API, no data leaves the server**)

**Key business capabilities:**
- Recommends the right safety package for any trek (Everest, Annapurna, Manaslu, Kailash, etc.)
- Explains coverage, claims process, eligibility, and contact info
- Detects altitude medical emergencies and gives immediate first-aid instructions
- Handles corporate / group enquiries
- Falls back to pre-written KB answers if the AI model is slow or unavailable

---

## 2. Code Structure (After Refactoring)

```
asc360_ai/
└── chatbot/
    ├── ai_engine.py          ← MAIN ORCHESTRATOR (the 17-step pipeline)
    ├── knowledge/            ← JSON knowledge files (editable by staff)
    │   ├── faq.json
    │   ├── packages.json
    │   ├── services.json
    │   ├── safety.json
    │   ├── corporate.json
    │   └── contact.json
    ├── utils/                ← MODULAR COMPONENTS (one concern per file)
    │   ├── config.py         ← Constants, LLM settings, system prompt
    │   ├── knowledge_loader.py   ← Loads JSON files into memory
    │   ├── session_memory.py     ← Per-user conversation history
    │   ├── context_extractor.py  ← Detects trek/topic across conversation turns
    │   ├── faq_engine.py         ← Semantic FAQ search (main answer source)
    │   ├── intent_detector.py    ← Classifies user question into 15 intents
    │   ├── emergency.py          ← Detects real medical emergencies
    │   ├── scope_guard.py        ← Blocks off-topic questions
    │   ├── recommendation.py     ← Maps trek → correct safety package
    │   ├── response_builders.py  ← All pre-written response strings
    │   └── prompt_builder.py     ← Assembles the LLM prompt
    ├── views.py              ← Django HTTP endpoint (receives chat requests)
    └── urls.py               ← URL routing
```

**Before refactoring:** 1,471 lines in one file  
**After refactoring:** ~230 lines in ai_engine.py + 11 focused modules (avg. 100 lines each)

---

## 3. Module-by-Module Explanation

| Module | Lines | What It Does | When to Edit |
|--------|-------|--------------|--------------|
| `config.py` | ~60 | LLM settings, system prompt text, directory paths | Change Aria's persona, add system prompt rules, adjust LLM timeout |
| `knowledge_loader.py` | ~80 | Reads all JSON files, prepares text for LLM + raw objects for builders | Never (auto-adapts to new JSON files) |
| `session_memory.py` | ~60 | Stores last 5 conversation turns per user (thread-safe) | Increase memory window, swap to Redis for production scale |
| `context_extractor.py` | ~90 | Detects which trek the user is talking about across messages | Add new trek names (e.g. "Langtang") |
| `faq_engine.py` | ~140 | Semantic FAQ matching — finds best answer by topic + word overlap | Add new topic keywords when adding FAQ entries |
| `intent_detector.py` | ~100 | Classifies question into 15 categories (greeting, claim, packages, etc.) | Add more keywords for existing intents |
| `emergency.py` | ~70 | Two-tier detection of real medical emergencies | Add more emergency symptom phrases |
| `scope_guard.py` | ~70 | Blocks off-topic questions; handles "who are you?" | Add more off-topic signals |
| `recommendation.py` | ~100 | Maps trek name to correct package + clarification flow | Add new treks / update package descriptions |
| `response_builders.py` | ~230 | All pre-written response strings (emergency, claim, greeting, etc.) | Update contact numbers, change response wording |
| `prompt_builder.py` | ~100 | Selects relevant KB blocks + builds final LLM prompt | Adjust which KB blocks go to which intent |

---

## 4. The 17-Step Response Pipeline

When a user sends a message, `ask_ai()` in `ai_engine.py` runs these steps **in order**:

```
User Message
     │
     ▼
Step 1:  Extract context (which trek? which topic? is this a repeated question?)
     │
     ▼
Step 2:  Repeat escalation → if user is looping unanswered, give contact details
     │
     ▼
Step 3:  Identity check → "who are you?" handled instantly (no LLM needed)
     │
     ▼
Step 4:  Out-of-scope guard → block crypto, cricket, weather, etc.
     │
     ▼
Step 5:  Emergency detection → give first-aid + call numbers IMMEDIATELY
     │
     ▼
Step 6:  Travel insurance boundary → clarify ASC360 ≠ general travel insurance
     │
     ▼
Step 7:  Trek recommendation → "I'm planning Everest" → Everest package card
     │
     ▼
Step 8:  Pricing guard → no made-up prices → direct to contact for quote
     │
     ▼
Step 9:  Claim fast-path → give exact email + document list
     │
     ▼
Step 10: ★ SEMANTIC FAQ SEARCH ★ — primary answer source
         Scores every FAQ entry by topic + word overlap
         Returns best match if score ≥ threshold
     │
     ▼
Step 11: Intent detection → classify remaining questions into 15 intents
     │
     ▼
Steps 12-15: Intent-specific handlers (claim fallback, emotional, clarify, recommendation)
     │
     ▼
Step 16: LLM call → Ollama phi3 with enriched prompt + relevant KB context
         (timeout: 12 seconds)
     │
     ▼
Step 17: Demo fallback → pre-written KB responses (if LLM unavailable/timed out)
     │
     ▼
   Reply saved to memory → sent to user
```

**Steps 1–9** and **12–15** execute in **< 10 ms** (pure Python).  
**Step 10** (FAQ search) executes in **< 50 ms**.  
**Step 16** (LLM) takes **3–12 seconds** depending on hardware.

---

## 5. How the Knowledge Base Works

**All business knowledge is stored in `/chatbot/knowledge/*.json` files.**  
Staff can update answers by editing these files — no code changes needed.

| File | What It Contains | Who Should Edit |
|------|-----------------|-----------------|
| `faq.json` | Question-answer pairs (main answer source) | Content team |
| `packages.json` | Safety package details and coverage | Product team |
| `services.json` | List of ASC360 services | Marketing |
| `safety.json` | Safety features list | Product team |
| `corporate.json` | Company info, mission, corporate services | Leadership |
| `contact.json` | Office addresses and phone numbers | Admin |

**To add a new FAQ answer:** Add a `"question": "answer"` entry to `faq.json` → restart server → done.

---

## 6. How to Run the System

```bash
# Navigate to project
cd e:\ascChatbotDemo\asc360_ai

# Start the server
python manage.py runserver 0.0.0.0:8000

# Access locally
http://localhost:8000/
```

**Requirements before running:**
- Python 3.10+ installed
- Ollama installed and running (`ollama serve`)
- phi3 model pulled (`ollama pull phi3`)
- Django and dependencies installed (`pip install -r requirements.txt`)

---

## 7. Website Integration Guide — asc360.com

### Step 1: Allow Cross-Origin Requests (CORS)

Your Django server needs to accept requests from your asc360.com domain.

```bash
pip install django-cors-headers
```

In `asc360_ai/settings.py`:
```python
INSTALLED_APPS = [
    ...
    'corsheaders',
    ...
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',   # Must be FIRST
    'django.middleware.common.CommonMiddleware',
    ...
]

# Allow requests from your website domain
CORS_ALLOWED_ORIGINS = [
    "https://www.asc360.com",
    "https://asc360.com",
]
```

---

### Step 2: Expose the Chat API Endpoint

Check your `chatbot/urls.py` already has (or add):
```python
from django.urls import path
from . import views

urlpatterns = [
    path('chat/', views.chat, name='chat'),
]
```

And in `asc360_ai/urls.py`:
```python
path('api/', include('chatbot.urls')),
```

Your API endpoint will be: `https://your-server.com/api/chat/`

---

### Step 3: Deploy the Django Server

**Option A — Simple VPS (recommended for start)**
```bash
# Install gunicorn
pip install gunicorn

# Run production server (replace 8000 with your desired port)
gunicorn asc360_ai.wsgi:application --bind 0.0.0.0:8000 --workers 2
```

Configure Nginx to proxy `/api/` requests to `localhost:8000`.

**Option B — On the same server as asc360.com**  
Add a location block in your Nginx config for asc360.com:
```nginx
location /api/ {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

---

### Step 4: Add the Chat Widget to asc360.com

Copy this complete, self-contained chat widget into your HTML pages (just before `</body>`):

```html
<!-- ASC360 Aria Chat Widget -->
<style>
  #aria-bubble {
    position: fixed; bottom: 28px; right: 28px; z-index: 9999;
    width: 56px; height: 56px; border-radius: 50%;
    background: linear-gradient(135deg, #1a73e8, #0d47a1);
    box-shadow: 0 4px 16px rgba(0,0,0,0.25);
    cursor: pointer; display: flex; align-items: center; justify-content: center;
    transition: transform 0.2s;
  }
  #aria-bubble:hover { transform: scale(1.08); }
  #aria-bubble svg { width: 28px; height: 28px; fill: white; }
  #aria-window {
    position: fixed; bottom: 96px; right: 28px; z-index: 9999;
    width: 370px; max-height: 520px;
    background: #fff; border-radius: 16px;
    box-shadow: 0 8px 32px rgba(0,0,0,0.18);
    display: none; flex-direction: column; overflow: hidden;
    font-family: 'Inter', sans-serif;
  }
  #aria-header {
    background: linear-gradient(135deg, #1a73e8, #0d47a1);
    color: white; padding: 14px 18px; font-weight: 600; font-size: 15px;
    display: flex; align-items: center; gap: 10px;
  }
  #aria-messages {
    flex: 1; overflow-y: auto; padding: 14px; display: flex;
    flex-direction: column; gap: 10px; max-height: 350px;
  }
  .aria-msg { max-width: 82%; padding: 10px 14px; border-radius: 12px; font-size: 14px; line-height: 1.5; }
  .aria-msg.bot { background: #f0f4ff; color: #1a1a2e; align-self: flex-start; border-bottom-left-radius: 4px; }
  .aria-msg.user { background: #1a73e8; color: white; align-self: flex-end; border-bottom-right-radius: 4px; }
  #aria-input-row {
    display: flex; padding: 10px 12px; border-top: 1px solid #e8eaf6; gap: 8px;
  }
  #aria-input {
    flex: 1; border: 1px solid #c5cae9; border-radius: 20px;
    padding: 8px 14px; font-size: 14px; outline: none;
  }
  #aria-input:focus { border-color: #1a73e8; }
  #aria-send {
    background: #1a73e8; color: white; border: none;
    border-radius: 50%; width: 36px; height: 36px;
    cursor: pointer; font-size: 16px; font-weight: bold;
    display: flex; align-items: center; justify-content: center;
  }
  #aria-send:hover { background: #0d47a1; }
  .aria-typing { font-size: 12px; color: #888; padding: 4px 14px; }
</style>

<!-- Chat bubble button -->
<div id="aria-bubble" onclick="toggleAria()" title="Chat with Aria">
  <svg viewBox="0 0 24 24"><path d="M20 2H4a2 2 0 0 0-2 2v18l4-4h14a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2z"/></svg>
</div>

<!-- Chat window -->
<div id="aria-window">
  <div id="aria-header">
    <svg width="20" height="20" fill="white" viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 3c1.66 0 3 1.34 3 3s-1.34 3-3 3-3-1.34-3-3 1.34-3 3-3zm0 14.2c-2.5 0-4.71-1.28-6-3.22.03-1.99 4-3.08 6-3.08 1.99 0 5.97 1.09 6 3.08-1.29 1.94-3.5 3.22-6 3.22z"/></svg>
    Aria — ASC360 AI Assistant
  </div>
  <div id="aria-messages">
    <div class="aria-msg bot">👋 Hi! I'm <strong>Aria</strong>, ASC360's AI assistant.<br>Ask me about safety packages, rescue services, claims, or your planned trek!</div>
  </div>
  <div id="aria-input-row">
    <input id="aria-input" type="text" placeholder="Ask me anything..." onkeydown="if(event.key==='Enter') sendAria()">
    <button id="aria-send" onclick="sendAria()">➤</button>
  </div>
</div>

<script>
  // ── CONFIGURATION — change this URL to your deployed server ──
  const ARIA_API_URL = 'https://your-server.com/api/chat/';
  // ── Generate a unique session ID per browser tab ─────────────
  const ARIA_SESSION = 'sess_' + Math.random().toString(36).substr(2, 9);

  function toggleAria() {
    const w = document.getElementById('aria-window');
    w.style.display = w.style.display === 'flex' ? 'none' : 'flex';
  }

  function appendMessage(text, role) {
    const box = document.getElementById('aria-messages');
    const div = document.createElement('div');
    div.className = 'aria-msg ' + role;
    // Convert markdown bold **text** to <strong>
    div.innerHTML = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br>');
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
  }

  function showTyping() {
    const box = document.getElementById('aria-messages');
    const div = document.createElement('div');
    div.className = 'aria-typing'; div.id = 'aria-typing'; div.textContent = 'Aria is typing...';
    box.appendChild(div); box.scrollTop = box.scrollHeight;
  }

  function hideTyping() {
    const t = document.getElementById('aria-typing');
    if (t) t.remove();
  }

  async function sendAria() {
    const input = document.getElementById('aria-input');
    const msg   = input.value.trim();
    if (!msg) return;
    input.value = '';
    appendMessage(msg, 'user');
    showTyping();
    try {
      const res = await fetch(ARIA_API_URL, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ message: msg, session_id: ARIA_SESSION }),
      });
      const data = await res.json();
      hideTyping();
      appendMessage(data.response || 'Sorry, something went wrong. Please try again.', 'bot');
    } catch (e) {
      hideTyping();
      appendMessage('Unable to connect. Please try again later.', 'bot');
    }
  }
</script>
<!-- End ASC360 Aria Chat Widget -->
```

> **Important:** Change `ARIA_API_URL` to your actual deployed API URL before going live.

---

### Step 5: Test the Integration

1. Open `https://www.asc360.com` in a browser
2. Click the blue chat bubble (bottom right)
3. Send: `"Tell me about Everest Base Camp safety"`
4. Aria should reply with the Everest package recommendation within 3–12 seconds

---

## 8. Maintenance Guide

### How to Update a FAQ Answer
1. Open `chatbot/knowledge/faq.json`
2. Find the question key and update its value
3. Restart the server: `python manage.py runserver`
4. The new answer is live immediately

### How to Add a New Trek
1. Open `chatbot/utils/recommendation.py`
2. Add an entry to `PACKAGE_MAP` with `name`, `why`, and `follow_up`
3. Open `chatbot/utils/context_extractor.py`
4. Add the trek keyword to `TREK_KEYS`
5. Restart the server

### How to Change Contact Numbers
1. Open `chatbot/knowledge/contact.json` — update phone numbers there
2. Also update `chatbot/utils/response_builders.py` (hardcoded fallbacks)
3. Also update `chatbot/utils/config.py` (SYSTEM_PROMPT_HEADER contact line)

### Monitoring
- All pipeline decisions are logged to the Django console (stdout)
- Look for `[ASC360 AI]` prefixed lines for system events
- Look for `[Knowledge]` prefixed lines for data loading events

---

## 9. System Architecture Diagram

```
              ┌─────────────────────────────────┐
              │        asc360.com Website        │
              │  (HTML + Bootstrap + JavaScript)  │
              └────────────┬────────────────────-┘
                           │ POST /api/chat/
                           │ { message, session_id }
                           ▼
              ┌─────────────────────────────────┐
              │       Django Web Server          │
              │        (views.py)                │
              └────────────┬────────────────────-┘
                           │
                           ▼
              ┌─────────────────────────────────┐
              │    ai_engine.py — ask_ai()       │
              │    17-Step Pipeline              │
              │                                  │
              │  ┌─────────┐  ┌──────────────┐  │
              │  │ utils/  │  │  knowledge/  │  │
              │  │  11     │  │  6 JSON files│  │
              │  │ modules │  │              │  │
              │  └─────────┘  └──────────────┘  │
              │         │                        │
              │         ▼                        │
              │  ┌─────────────────────┐         │
              │  │   Ollama (phi3)     │         │
              │  │   Local LLM        │         │
              │  │   No external API  │         │
              │  └─────────────────────┘         │
              └────────────┬────────────────────-┘
                           │
                           ▼
              { response: "Aria's answer" }
                           │
                           ▼
              ┌─────────────────────────────────┐
              │         Chat Widget              │
              │    Displayed to website visitor  │
              └─────────────────────────────────┘
```

**Data privacy:** All user messages are processed on-premises. No data is sent to OpenAI, Google, or any external API. The phi3 model runs entirely on your server.

---

*Guide prepared for ASC360 management review — March 2026*
