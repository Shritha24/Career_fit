# Genesis — Student Career Intelligence Platform for Students and 

> **"Understand. Assess. Accelerate."**
> A Data-Driven Post-Examination Assessment, Psychometric Analysis & Career Intelligence Platform connecting Colleges, Students, Operations, and AI-Powered Career Advisory.

---

## 🏛️ Executive Summary

The **Genesis Student Career Intelligence Platform** is a production-grade web application engineered for the end-to-end post-examination assessment lifecycle. The external operations team conducts standardized multi-domain assessments (Technical, Verbal, Aptitude) and situational psychometrics (13 psychometric dimensions). The platform ingests examination responses, performs rigorous deterministic scoring, executes multi-provider AI skill gap and career path synthesis, generates certified 6-page comprehensive diagnostic PDF reports, and provides dedicated portals for Operations Admins, College TPOs, and Students.

---

## 🚀 Key Features

1. **Operations Batch Workspace**:
   - Multi-stage pipeline tracker (**Data Uploaded → Evaluated → AI Analyzed → Reports Generated → Under Review → Approved → Published**).
   - "What Do I Need To Do Next?" intelligent action guidance.
   - Dynamic stage prerequisites guarding scoring, AI analysis, and publication.

2. **Deterministic Scoring Engine**:
   - Zero hallucinations for quantitative scoring. Exact section breakdown (Technical, Verbal, Aptitude) and domain accuracy calculations.

3. **Multi-Provider AI Gateway**:
   - **Primary Provider**: Google Gemini (`gemini-3.5-flash-lite`, `gemini-2.5-flash-lite`, `gemini-2.0-flash`).
   - **Fallback Provider**: OpenAI (`gpt-5-mini`, `gpt-4o-mini`).
   - **Optional Future Provider**: NVIDIA NIM (`meta/llama-3.1-70b-instruct`).
   - Automated staggered fallback on transient errors (HTTP 429, timeouts, 5xx).
   - Strict Pydantic JSON Schema validation with `schema_version="2.0"`.
   - Real-time token tracking and estimated USD & INR cost calculation per request, batch, and college.
   - Zero synthetic/fake fallback text when unconfigured.

4. **Certified 6-Page PDF Report Generator**:
   - Powered by ReportLab. Generates vector radar charts, psychometric matrices, skill gap analysis, and tailored 5-year career trajectories.
   - Bulk ZIP archive export with standardized naming (`USN_StudentName.pdf`).

5. **Role-Based Access Control & Strict Tenant Isolation**:
   - **Root Administrator**: Full system oversight, batch processing, college management, audit logs, and AI settings.
   - **TPO (Training & Placement Officer)**: College-scoped cohort analytics, batch status tracking, student report access, and bulk ZIP downloads.
   - **Student**: Individual dashboard, score breakdowns, psychometric trait radar, and official report download.

---

## 🔐 Default Credentials (Development)

| Portal / Role | Username / Identifier | Password | Scope |
| :--- | :--- | :--- | :--- |
| **System Administrator** | `admin` | `Admin@123` | Global Operations & System Config |
| **Operations Lead** | `ops` | `Ops@123` | Global Operations & System Config |
| **College TPO (COL001)** | `tpo_col001` (or `tpo@example.com`) | `Tpo@123` | Genesis Institute of Technology |
| **College TPO (COL002)** | `tpo_col002` (or `tpo2@example.com`) | `Tpo2@123` | Apex Engineering Academy |
| **Student 1 (COL001)** | `1ab23cs001` | `1AB23CS001` | Computer Science & Engineering |

---

## 🛠️ Architecture & Tech Stack

```
genesis-assessment-and-analysis/
├── backend/                  # FastAPI Application
│   ├── app/
│   │   ├── ai/              # Multi-Provider AI Gateway (Gemini, OpenAI, NVIDIA, Schemas, Pricing)
│   │   ├── auth/            # JWT & RBAC & College Isolation Guards
│   │   ├── config/          # Settings & Database Config & Auto-Migrations
│   │   ├── models/          # SQLAlchemy ORM Models
│   │   ├── reports/         # ReportLab 6-Page PDF Generator
│   │   ├── routes/          # Batch, Admin, College, Auth, Reports, Analytics APIs
│   │   └── services/        # Scoring, Psychometric, Resume, Seed Data Engines
│   └── tests/               # 71 Automated Test Scenarios (100% Pass)
├── frontend/                 # React 18 + Vite + Tailwind CSS + Lucide Icons
│   ├── src/
│   │   ├── pages/admin/     # Batch Workspace, College Workspace, Analytics, AI Config
│   │   ├── pages/tpo/       # TPO Portal, Batch Status & College Analytics
│   │   ├── pages/student/   # Student Portal, Score Cards & PDF Download
│   │   └── context/         # AuthContext with persistent session management
└── docs/                     # Architecture & API Documentation
```

---

## ⚡ Quickstart Guide

### 1. Backend Setup
```bash
# Activate virtual environment
.venv\Scripts\activate

# Install backend requirements
pip install -r backend/requirements.txt

# Run AI connection test
python -m backend.scripts.test_ai_live

# Start FastAPI backend server
python -m uvicorn backend.app.main:app --reload --port 8000
```
Backend will run at `http://localhost:8000` with Swagger docs at `http://localhost:8000/docs`.

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Frontend will run at `http://localhost:5173`.

### 3. Run Automated Tests
```bash
python -m pytest backend/tests/ -v
```
