# GENESIS STUDENT CAREER INTELLIGENCE PLATFORM
## Release Notes — v1.0.0 Production Certified

**Release Date:** 2026-10-09  
**Build Status:** Production Ready  
**Release Package:** `release/Genesis-Student-Career-Intelligence-v1.0.0-source.zip`  
**Package Checksum (SHA-256):** `87cdbf46b3b5315b786b6463638d8194dc4eef23434798d2ad36c1c6d3e9f2a6`  
**Package Size:** `4.80 MB`

---

### Highlights & Production Hardening

1. **Strict Batch-Specific Data Isolation & Snapshot Model**
   - Implemented `BatchStudent` snapshot architecture (`usn_snapshot`, `name_snapshot`, `department_snapshot`, `semester_snapshot`) to ensure historical assessments and published reports remain immutable even when students are updated in subsequent cohorts.
   - Removed all cross-batch fallbacks in `student_routes.py` to prevent any data leakage between cohorts.

2. **Deterministic 60-Question Scoring & Canonical Contract**
   - Canonical score contract returning `{ obtained, max, percentage, score, max_score }` for Technical, Verbal, Aptitude, and Overall scores.
   - Verified that zero-score defaults are eliminated and accurate marks (e.g., `42.0/60.0 (70.0%)`) render consistently across database, APIs, student dashboard, and PDFs.
   - Topic-level diagnostics strictly present genuine question topics or clearly indicate that section-level diagnostics are active (no synthetic `Core Concepts` or `General` topics).

3. **Multi-Key AI Routing & Resilient Fallback Chain**
   - Primary: `GEMINI_KEY_1` (`GEMINI_API_KEY_1` / `GEMINI_API_KEY`)
   - Secondary: `GEMINI_KEY_2` (`GEMINI_API_KEY_2`)
   - Fallback: `OPENAI_FALLBACK` (`OPENAI_API_KEY`)
   - Detailed execution telemetry records active `key_slot`, token counts, and latency in database `AIExecution` logs.

4. **Certified Exactly 6-Page PDF Reports & Synchronized Watermarks**
   - Standardized 6-page layout using ReportLab with numbered footer (`Page X of 6`).
   - Dynamic status watermark (`OFFICIALLY PUBLISHED` vs `UNDER REVIEW`) synchronized directly during batch publishing (`POST /batches/{id}/publish-reports`).
   - Strict ZIP export aborts with HTTP 409 if any student report in the cohort is missing on disk.

5. **Student Portal Read-Only Redesign**
   - Simplified student navigation to strictly 4 intelligence views:
     - My Career Dashboard (`/student/dashboard`)
     - Career Intelligence (`/student/career-analysis`)
     - Resume & ATS Match (`/student/resume-analysis`)
     - Official Career Report (`/student/reports`)
   - Legacy test-taking forms and routes have been redirected and hidden.

6. **TPO Intelligence & Dashboard Enhancements**
   - Corrected batch array loading across all TPO pages (`TPODashboard`, `TPOStudentsPage`, `TPOReportsPage`, `TPOSkillGapsPage`).
   - Defaulted views to the latest published batch.
   - Fixed student PDF download bug by correctly passing `st.report_id`.
   - Eliminated infinite loading spinner on empty batches.

7. **Automated Verification & Zero-Error Build**
   - Backend: 90 of 90 automated test suites passing (1 skipped live network test).
   - Frontend: `tsc -b && vite build` completed with 0 type errors.
