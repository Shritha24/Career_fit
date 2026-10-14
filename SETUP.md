# Genesis — Student Career Intelligence Platform
## Production Setup & Developer Guide

### 1. Overview
The **Genesis Student Career Intelligence Platform** is an enterprise post-examination diagnostic and AI-driven career analytics suite designed for educational institutions, Training & Placement Officers (TPOs), and students.

---

### 2. Multi-Provider AI Architecture
The platform incorporates a resilient multi-provider AI gateway:
- **Primary Provider**: **Google Gemini** (`gemini-3.5-flash-lite` / `gemini-2.5-flash-lite` / `gemini-2.0-flash`)
- **Fallback Provider**: **OpenAI** (`gpt-5-mini` / `gpt-4o-mini`)
- **Optional Future Provider**: **NVIDIA NIM** (`meta/llama-3.1-70b-instruct`) - non-blocking when unconfigured
- **Zero Fake AI**: When provider credentials are unconfigured or fail after retries, operations fail transparently with structured errors.
- **Cost & Token Telemetry**: Precise token tracking and real-time USD/INR cost calculation per inference.

---

### 3. Quick Local Start (Windows / Linux / macOS)

#### Prerequisites:
- Python 3.10+ (Python 3.12 recommended)
- Node.js 18+ and npm
- Valid AI API Key (`GEMINI_API_KEY`, optional `OPENAI_API_KEY`, `NVIDIA_API_KEY`)

#### Step 1: Clone & Configure Environment
```bash
cp .env.example .env
```
Edit `.env` and configure provider credentials:
```env
JWT_SECRET=your_super_secret_jwt_key_min_32_characters
AI_PROVIDER=gemini
AI_FALLBACK_ENABLED=true
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-5-mini
```

#### Step 2: Install Backend Dependencies
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

#### Step 3: Install Frontend Dependencies
```bash
cd frontend
npm install
cd ..
```

#### Step 4: Run Application
##### Option A: Using Windows One-Click Launcher
```cmd
start_all.bat
```

##### Option B: Manual CLI Execution (From Project Root)
**Terminal 1 (Backend API):**
```bash
python -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 (Frontend Client):**
```bash
cd frontend
npm run dev
```

- **Frontend UI:** `http://localhost:5173`
- **Backend Swagger Docs:** `http://localhost:8000/docs`
- **Health Check:** `http://localhost:8000/health`
- **AI Live Verification Script:** `python -m backend.scripts.test_ai_live`

---

### 4. Default Seed Credentials (Development)

| Role | Username / Identifier | Password | Access Level |
| :--- | :--- | :--- | :--- |
| **System Administrator** | `admin` | `Admin@123` | Global Administration & Operations |
| **Operations Lead** | `ops` | `Ops@123` | Global Operations & System Config |
| **TPO (College 1 - COL001)** | `tpo_col001` or `tpo@example.com` | `Tpo@123` | Genesis Institute of Technology |
| **TPO (College 2 - COL002)** | `tpo_col002` or `tpo2@example.com` | `Tpo2@123` | Apex Engineering Academy |
| **Student 1 (COL001)** | `1ab23cs001` | `1AB23CS001` | Student Dashboard & Own Reports |

---

### 5. Running Automated Tests
```bash
# Run all automated test suites (71 tests)
python -m pytest backend/tests/ -v

# Run AI Gateway specific tests
python -m pytest backend/tests/test_ai_gateway.py -v

# Run 100-student full cohort E2E pipeline
python -m pytest backend/tests/test_100_students_e2e.py -v

# Run Golden E2E Production verification
python -m pytest backend/tests/test_golden_e2e_production.py -v
```
