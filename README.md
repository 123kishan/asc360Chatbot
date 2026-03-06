# ASC360 Lightweight AI Chatbot

A production-ready AI customer support chatbot for ASC360.
Optimized for 4GB RAM deployments (Windows/Linux) using Ollama `phi3` and a lightweight Django API backend.

## Tech Stack
- Django (API & Backend Routing)
- LangChain (AI Orchestration)
- Ollama (Local AI Runtime)
- Model: `phi3`
- Vanilla JS (Frontend Floating Chat Widget)

## Local Development Setup (Windows / 4GB RAM)

1. **Install Prerequisites**:
   - Python 3.9+
   - [Ollama](https://ollama.com/download)

2. **Pull Required Model**:
   Open a terminal and run the following command to download the phi3 model:
   ```bash
   ollama pull phi3
   ```
   > *Note: By using the 3.8B parameter phi3, RAM usage remains well within the 2-3GB limit, leaving system resources for the OS and Django process.*

3. **Install Dependencies**:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

4. **Run Server**:
   ```powershell
   python manage.py runserver 0.0.0.0:8000
   ```
   
5. **Test the Widget**:
   Include the widget script in any basic HTML file:
   ```html
   <!DOCTYPE html>
   <html>
     <body>
       <h1>ASC360 Home Interface</h1>
       <script src="./chat-widget.js"></script>
     </body>
   </html>
   ```
   Open the HTML file in your browser to interact safely via standard endpoints.

---

## Production Deployment Guide (Ubuntu/Linux Server)

This stack is optimal for a 4GB RAM cloud instance like DigitalOcean Droplet or AWS t3.small.

### 1. Install Dependencies
```bash
sudo apt update
sudo apt install python3-pip python3-venv nginx curl
```

### 2. Install & Run Ollama as a Service
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull phi3
```
Ensure Ollama is running in the background as a system service.

### 3. Setup Django and Gunicorn
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn

# Collect static if needed (no static files required explicitly for just API, but best practice)
python manage.py collectstatic
```

Create a systemd unit file for Gunicorn `/etc/systemd/system/gunicorn.service`:
```ini
[Unit]
Description=gunicorn daemon for ASC360 Bot
After=network.target

[Service]
User=ubuntu
Group=www-data
WorkingDirectory=/var/www/asc360_ai
ExecStart=/var/www/asc360_ai/venv/bin/gunicorn --access-logfile - --workers 2 --bind unix:/var/www/asc360_ai/asc360_ai.sock asc360_ai.wsgi:application

[Install]
WantedBy=multi-user.target
```

Restart and enable Gunicorn:
```bash
sudo systemctl daemon-reload
sudo systemctl start gunicorn
sudo systemctl enable gunicorn
```

### 4. Nginx Reverse Proxy
Edit `/etc/nginx/sites-available/asc360_ai`:
```nginx
server {
    listen 80;
    server_name api.asc360.com;

    location = /favicon.ico { access_log off; log_not_found off; }
    
    location / {
        include proxy_params;
        proxy_pass http://unix:/var/www/asc360_ai/asc360_ai.sock;
        
        # Performance tuning for endpoints
        proxy_read_timeout 60s;
        proxy_connect_timeout 60s;
    }
}
```

Enable and restart Nginx:
```bash
sudo ln -s /etc/nginx/sites-available/asc360_ai /etc/nginx/sites-enabled
sudo systemctl restart nginx
```

### 5. Final Configuration
Ensure `chat-widget.js` points to your production URL (`https://api.asc360.com/api/chat/`) instead of localhost. Add the chat-widget.js file to your frontend server/CDN and simply add `<script src="chat-widget.js"></script>` to your company website.

---

## Future Extensibility
To swap the AI model or integrate a third party without rewriting:
- Edit `chatbot/ai_engine.py` to replace `llm = Ollama(model="phi3")`.
- Langchain supports `ChatOpenAI`, `ChatAnthropic`, etc.
- No other logic in the `views.py` or frontend requires modification.
