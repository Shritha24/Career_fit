# Genesis Student Career Intelligence Platform
## Production Release v1.0.0

### Executive Summary
Genesis Student Career Intelligence Platform is an enterprise-grade, end-to-end multi-tenant platform designed to assess, analyze, and synthesize actionable career roadmaps and 6-page institutional career intelligence reports for university students.

---

### Release Package Information
- **Package Archive:** `release/Genesis-Student-Career-Intelligence-v1.0.0-source.zip`
- **Package Size:** 6.34 MB
- **SHA-256 Checksum:** `5980069a1ec7d4e94b2841e95ed875a854b8cfc7240ae50db32c7942bc64b074`
- **Verification Command:** `sha256sum release/Genesis-Student-Career-Intelligence-v1.0.0-source.zip` (Linux/macOS) or `Get-FileHash release/Genesis-Student-Career-Intelligence-v1.0.0-source.zip -Algorithm SHA256` (Windows PowerShell)

---

### Key Capabilities & Architecture

#### 1. Deterministic Multi-Category Assessment Engine
- 100% non-AI, mathematically exact scoring engine.
- Dynamic maximum marks summation: $\text{Overall Percentage} = \frac{\sum \text{Module Marks}}{\sum \text{Module Maximum Marks}} \times 100$
- Granular topic diagnostics and category sub-scoring across Technical, Verbal, and Aptitude.

#### 2. Canonical AI Provider Architecture & Fallback
- **Key 1 (Primary):** Google Gemini (`GEMINI_API_KEY_1` -> `gemini-2.5-flash`)
- **Key 2 (Secondary):** Google Gemini (`GEMINI_API_KEY_2` -> `gemini-2.5-flash`)
- **Fallback:** OpenAI (`OPENAI_API_KEY` -> `gpt-4o-mini`)
- **Deterministic Offline Fallback:** Complete rule-based career roadmap and skill gap generator when LLM providers are unreachable.
- Role family diversity enforcement preventing generic or duplicated recommendations across candidates.

#### 3. 6-Page Certified PDF Report Generator (ReportLab)
- **Page 1:** Executive Summary, Candidate Tier & Radar Competency Profile
- **Page 2:** Academic & Cognitive Diagnostics, Granular Topic Breakdown
- **Page 3:** Big Five & RIASEC Psychometric Behavioral Archetype
- **Page 4:** Industry Benchmarking & Competitive Tier Alignment
- **Page 5:** Strategic Career Pathways & Primary/Secondary Role Matching
- **Page 6:** 30-60-90 Day Action Roadmap, Certifications & Learning Resources
- Dynamic database-backed security watermark (`UNDER REVIEW` vs `OFFICIALLY PUBLISHED`).

#### 4. Batch Operations & Exception-Only QA Workflow
- Batch overview summary endpoint: `GET /api/v1/batches/{batch_id}/reports/review-summary`
- Exception review endpoint: `GET /api/v1/batches/{batch_id}/reports/exceptions`
- Safe bulk approval: `POST /api/v1/batches/{batch_id}/reports/bulk-approve`
- Safe bulk publishing: `POST /api/v1/batches/{batch_id}/reports/bulk-publish`
- Authenticated batch and selective ZIP download with auto-generated `batch_report_manifest.csv`.

#### 5. Security, RBAC & Multi-Tenant Isolation
- Complete college data isolation across Admin, TPO, and Student roles.
- Mandatory first-time password reset for student and TPO credentials.
- Point-in-time student snapshot metadata (`BatchStudent`) protecting historical reports against identity drift.
- Sanitized CSV & Excel exports protecting against formula injection (`=`, `+`, `-`, `@`, `\t`, `\r`).

---

### Deployment Instructions

#### Prerequisites
- Python 3.11+ / 3.12+
- Node.js 18+ & npm
- PostgreSQL (Production) or SQLite (Development)

#### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate # or venv\Scripts\activate on Windows
pip install -r requirements.txt
cp ../.env.example ../.env # Add GEMINI_API_KEY_1 / GEMINI_API_KEY_2 / OPENAI_API_KEY
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

#### Frontend Setup
```bash
cd frontend
npm install
npm run build
npm run preview # or serve dist/ via Nginx/Caddy
```

---

### Test Suite Execution
- **Total Tests:** 97
- **Passing:** 96
- **Skipped:** 1 (Live AI provider credential network verification test)
- **Failed:** 0
- **Frontend Build:** `tsc -b && vite build` passed with 0 errors.
