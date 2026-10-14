# Platform Requirements Specification

## 1. Functional Scope

The **Student Career Intelligence Platform** fulfills the following strictly bounded requirements:

### A. Public Landing Page & Portals
- Professional, AI-powered design presenting platform capabilities, diagnostic methodology, and institutional value.
- Dedicated login routes:
  - Public & Student Login: `/student/login`
  - College / TPO Login: `/tpo/login`
  - Operations / Admin Login (Separate Protected URL): `/admin/login`

### B. Admin / Operations Module
- **College Creation**: Automatic provisioning of College Record (`COL001`) and initial TPO credentials.
- **Student Data Ingestion**: CSV/XLSX parser with pre-import validation (duplicate USN check, missing fields, email format check) and mapping to `college_id`.
- **Assessment Management**: Technical, Verbal, Aptitude tests with deterministic scoring.
- **Psychometric Profiling**: Situational judgment scenarios with weighted 13-trait evaluation.
- **AI Operations**: Multi-provider AI Gateway (Google Gemini 3.5 Flash-Lite primary, OpenAI GPT-5 Mini fallback, optional NVIDIA) with persistent database jobs, token tracking, and cost accounting.
- **Report Review & Publishing**: State machine governance (`UPLOADED` → `EVALUATED` → `AI_ANALYZED` → `REPORT_GENERATED` → `UNDER_REVIEW` → `APPROVED` → `PUBLISHED`).
- **AI Configuration Dashboard**: Masked API key monitor, model diagnostics, and connection tester.
- **Audit Logging**: Immutable transactional logging of administrative and student actions.

### C. College TPO Module
- **Institutional Overview**: College KPI aggregates, average scores, student participation counters.
- **Student Search & Roster**: Real-time filtering by USN, Student ID, Name, and Department.
- **Published Report Access**: View, print, and download single 6-page PDF reports.
- **Batch Export**: Multi-select ZIP download and full college report ZIP archive download.
- **College Skill Gap Analytics**: Radar charts, topic accuracy distribution, and department benchmarks.

### D. Student Career Intelligence Module
- **Personal Dashboard**: Real-time competency cards across Technical, Verbal, Aptitude, and Overall Score.
- **Psychometric Profile**: 13-trait distribution, dominant strengths, and developmental coaching points.
- **Skill Gap Matrix**: Categorized gaps (Technical, Aptitude, Verbal, Behavioural) with bridging recommendations.
- **Career Intelligence**: Primary career domains, target job roles, fit percentages, and 5-year trajectory.
- **ATS Resume vs Target Role Matching**: Upload PDF/DOCX resume, select target role (e.g. Data Analyst, Software Developer), extract text, and receive actionable keyword, project, and certification recommendations.
- **Official Report Access**: Direct download of published 6-page PDF report.

---

## 2. Non-Functional & Security Requirements

1. **Multi-Tenant Isolation**: Zero cross-college data leaks. TPO queries are filtered by `WHERE college_id = :id`.
2. **Student Isolation**: Students can access only their own records.
3. **Deterministic Scoring**: Objective assessment marks and psychometric raw scores are computed mathematically without LLM hallucination.
4. **Credential Security**: Passwords hashed with bcrypt; JWT tokens signed with HS256; API keys never exposed to client.

---

## 3. Explicitly Excluded Features (Future Scope Only)

The following capabilities are reserved for future versions:
- Recruiter hiring marketplace
- Payment and subscription systems
- Student certificate generation
- LMS (Canvas, Moodle) integrations
- Third-party forms (Google/Microsoft Forms)
- Automated email broadcast campaigns
- Cross-college public benchmarking
