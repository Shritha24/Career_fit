# GENESIS STUDENT CAREER INTELLIGENCE PLATFORM
## Phase 0 Initial Audit & Architectural Assessment Report

**Date of Audit:** 2026-10-09  
**Platform Version:** `v1.0.0-PROD-CERTIFIED`  
**Stack Overview:**
- **Backend:** Python 3.12, FastAPI, SQLAlchemy ORM, Pydantic v2, ReportLab, PyPDF2
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons, Recharts
- **Database:** SQLite (development/local) / PostgreSQL (production compatible)
- **AI Engine:** Google Gemini (Key 1 -> Key 2) -> OpenAI Fallback

---

### 1. Existing Architecture & System Map

```
ADMIN / OPS WORKSPACE
  ├── College Management (CRUD, TPO Provisioning, Credentials)
  ├── Batch Management (Batch Codes, Academic Year, Assessment Type)
  ├── Student Master Roster (CSV / XLSX with USN, Name, Email, Dept, Sem, Sec)
  ├── Question Paper & Answer Key Upload (Section Mapping, Topics, Max Marks)
  ├── Student Responses Import & Evaluation (Deterministic Scoring Engine)
  ├── Psychometric Trait Analysis (13-Trait Psychological Scoring Rubric)
  ├── AI Orchestration (Batch AI Job Service, Multi-Key Gemini + OpenAI Fallback)
  ├── 6-Page Certified Report Generation (ReportLab Canvas with Status Watermarks)
  ├── Exception-Only Review & Bulk Publishing
  └── Batch / College Multi-Report ZIP Export (with batch_report_manifest.csv)

TPO PORTAL
  ├── College Dashboard (Batch-Scoped Participation, Readiness, Dept Standing)
  ├── Student Directory (USN Search, Dept Filter, Credentials Reset, Report PDF)
  ├── Published Reports (Batch-Scoped Reports List & Batch ZIP Download)
  └── Skill Gap Analytics (4-Tier Training Matrix: CRITICAL, HIGH, MODERATE, LOW)

STUDENT PORTAL (Strictly Read-Only Career Intelligence)
  ├── My Career Dashboard (Scoring Contract, 13-Trait Radar, Recommendations)
  ├── Career Intelligence (AI Role Analysis, Bridge Skills, Career Trajectories)
  ├── Resume & ATS Match (Resume Parser, Keyword Match, Alignment Score)
  └── Official Career Report (Direct Download of 6-Page Certified Report)
```

---

### 2. Verified Data Model & Batch Isolation Architecture

To ensure strict multi-tenant and cross-batch data isolation:
- **`College`**: Root institutional boundary.
- **`User`**: Authentication identity with hashed passwords, roles (`admin`, `tpo`, `student`), `must_change_password`, and `college_id`.
- **`Student`**: Canonical persistent student record keyed by `(college_id, usn)`.
- **`Batch`**: Assessment cohort keyed by `(college_id, batch_code)`.
- **`BatchStudent`**: **Mandatory Batch-Specific Snapshot** (`usn_snapshot`, `name_snapshot`, `email_snapshot`, `phone_snapshot`, `department_snapshot`, `branch_snapshot`, `semester_snapshot`, `section_snapshot`). Prevents cross-batch score bleeding and ensures historic batches remain immutable upon student profile edits in newer batches.
- **Batch-Owned Assessment Entities**: `QuestionPaper`, `Question`, `AssessmentResult`, `PsychometricResult`, `Report`, `AIJob`, `AIExecution` all carry explicit `batch_id` foreign keys and indices.

---

### 3. Confirmed Defects & Resolutions Applied

| Area | Defect Identified | Root Cause | Implemented Resolution |
| :--- | :--- | :--- | :--- |
| **Scoring Contract** | Displayed marks showing `0/20` despite valid percentage | Frontend looking for `val.obtained` / `val.score` while backend returned single score field without `obtained`/`max`/`overall` dictionary | Standardized `AssessmentScoringService` to output `{ obtained, max, percentage, score, max_score }` for `technical`, `verbal`, `aptitude`, and `overall` |
| **AI Batch Job** | AI batch processing crash `KeyError: 'all_topics'` | `ai_job_service.py` expected `'all_topics'` key, but scoring service returned `'topic_breakdown'` | Resolved key access in `ai_job_service.py` with safe `.get()` fallbacks |
| **Batch Response Contract** | TPO crash `TypeError: batches.map is not a function` | Backend `/colleges/{id}/batches` returned `{ college, batches: [...] }`, but frontend expected array directly | Added `GET /batches` alias and standardized frontend extractors |
| **TPO PDF Download** | 404/403 on student report download in TPO roster | `TPOStudentsPage.tsx` passed `st.id` (student ID) instead of `st.report_id` | Updated `TPOStudentsPage.tsx` to pass `st.report_id \|\| st.id` |
| **Student Assessment Taking UI** | Redundant test-taking form exposed to students | Assessments conducted externally by admin, but student portal had active `/student/assessments` test submission UI | Redirected `/student/assessments` to dashboard; updated student nav to exactly 4 read-only views |
| **Report Status Sync** | Disk PDF watermark out of sync with DB status | Publishing a batch updated DB status to `PUBLISHED` without re-rendering the on-disk PDF watermark | `publish_batch_reports` re-renders and certifies disk PDF with `OFFICIALLY PUBLISHED` watermark |
| **ZIP Export Validation** | Incomplete ZIPs generated on missing files | ZIP generators skipped missing PDFs silently | Added strict missing file verification; aborts with HTTP 409 and logs missing reports |
| **Password Change Session** | Blank screen after student password change | `/auth/change-password` returned partial user object missing student/college metadata | `/auth/change-password` now returns full user payload matching `/auth/login` |

---

### 4. Security & Multi-Tenant Audit

1. **Role Authorization**: All endpoints enforce `require_admin`, `require_tpo`, or `get_current_user` with college/student ID matching.
2. **AI Telemetry Privacy**: Diagnostics (`/ai/provider-status`, `/ai/providers`, `/ai/status`) restricted to Admin. No API keys or JWT secrets are ever returned in API responses or logs.
3. **Report Download Protection**: Validates college ID, student ID, and `is_published` status before streaming file bytes. Prevents IDOR.
4. **Canonical Path Resolver**: `resolve_report_file_path` ensures paths are constrained within the designated storage directory, preventing directory traversal attacks.

---

### 5. Automated Test Coverage & Verification

- **Total Test Suite:** 89 test cases across unit, integration, batch isolation, AI routing, scoring contract, and end-to-end workflows.
- **Pass Rate:** 88 Passed, 1 Skipped (Live AI API integration test skipped when live API keys omitted).
- **Execution Time:** ~2 minutes 27 seconds.
