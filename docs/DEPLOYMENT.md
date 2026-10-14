# Production Deployment & Environment Guide

This guide details the deployment steps, environment variables, security checklist, and reverse-proxy configurations for hosting the Student Career Intelligence Platform.

---

## 1. Environment Configuration

Create a `.env` file in the project root:

```ini
# Environment
ENVIRONMENT=production
DEBUG=False

# Security & Secrets
SECRET_KEY=change-to-a-super-secret-random-key-in-production-64-characters
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# Database
# For SQLite (default development):
DATABASE_URL=sqlite:///./database.db
# For PostgreSQL (recommended production):
# DATABASE_URL=postgresql://dbuser:secure_password@localhost:5432/career_intelligence_db

# AI Provider Configuration
AI_PROVIDER=gemini
AI_FALLBACK_ENABLED=true

# Primary Provider: Google Gemini
GEMINI_API_KEY=""
GEMINI_MODEL=gemini-3.5-flash-lite

# Fallback Provider: OpenAI
OPENAI_API_KEY=""
OPENAI_MODEL=gpt-5-mini

# Optional Provider: NVIDIA NIM
NVIDIA_API_KEY=""
NVIDIA_MODEL=meta/llama-3.1-70b-instruct

# Storage Paths
UPLOAD_DIR=./uploads
REPORTS_DIR=./generated_reports
TEMPLATES_DIR=./templates
```

---

## 2. Production Build & Serving

### 2.1. Frontend Build
```bash
cd frontend
npm install --production=false
npm.cmd run build
```
The static bundle will be built in `frontend/dist`.

### 2.2. Backend Production Run (Gunicorn / Uvicorn Workers)
```bash
# In production Linux/Unix container:
gunicorn backend.app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

---

## 3. Nginx Reverse Proxy Configuration Example

```nginx
server {
    listen 80;
    server_name career-intelligence.yourdomain.edu;

    # Static Frontend
    location / {
        root /var/www/career-platform/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # Backend API & Docs
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

---

## 4. Production Security Checklist

- [x] Set `ENVIRONMENT=production` to disable `reset_dev_database.py` execution.
- [x] Configure a strong, unpredictable `SECRET_KEY` (minimum 64 characters).
- [x] Ensure file upload size limits (15 MB maximum enforced in FastAPI router).
- [x] Enforce TLS / HTTPS across all HTTP traffic.
- [x] Restrict database file permissions or switch to managed PostgreSQL.
