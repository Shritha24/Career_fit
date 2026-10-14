# Setup & Installation Guide

## 1. Prerequisites
- **Python**: 3.10+ (Python 3.12 recommended)
- **Node.js**: 18+ (Node 20 / 22 recommended) with `npm`
- **AI Providers**: Google Gemini (Primary), OpenAI (Fallback), NVIDIA (Optional)

---

## 2. Quick Start (Local Development)

### A. Clone & Prepare Environment
```bash
git clone <repository_url>
cd student-career-intelligence-platform
cp .env.example .env
```

### B. Configure `.env`
Edit `.env` to supply your AI API credentials:
```env
AI_PROVIDER=gemini
AI_FALLBACK_ENABLED=true

GEMINI_API_KEY="your_gemini_api_key_here"
GEMINI_MODEL=gemini-3.5-flash-lite

OPENAI_API_KEY="your_openai_api_key_here"
OPENAI_MODEL=gpt-5-mini
```

### C. Backend Setup
```bash
# 1. Install dependencies
pip install -r backend/requirements.txt

# 2. Seed database with initial dataset
python -m backend.app.services.seed_data

# 3. Start FastAPI server
uvicorn backend.app.main:app --reload --port 8000
```
Backend will be live at `http://localhost:8000` (API Docs: `http://localhost:8000/docs`).

### D. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Frontend will be live at `http://localhost:5173`.

---

## 3. Demo Credentials

| Role | Login URL | Username / Email | Password |
|---|---|---|---|
| **Admin / Operations** | `/admin/login` | `admin` (or `admin@example.com`) | `Admin@123` |
| **College TPO (COL001)** | `/tpo/login` | `tpo@example.com` (or `tpo_col001`) | `Tpo@123` |
| **College TPO (COL002)** | `/tpo/login` | `tpo2@example.com` (or `tpo_col002`)| `Tpo2@123` |
| **Student (Aarav Sharma)** | `/student/login` | `1ab23cs001` | `1AB23CS001` |
| **Student (Priya Patel)** | `/student/login` | `1ab23cs002` | `1AB23CS002` |

---

## 4. Running Automated Tests

```bash
pytest backend/tests/test_platform.py -v
```
