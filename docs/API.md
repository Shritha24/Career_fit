# REST API Specification — Student Career Intelligence Platform

Base URL: `http://localhost:8000/api/v1`

---

## 1. Authentication & Session (`/auth`)

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/login` | Public | Authenticates user; returns JWT token, user info, role, and permissions. |
| `GET` | `/auth/me` | Authenticated | Returns current active user profile, college mapping, and role. |
| `POST` | `/auth/logout` | Authenticated | Logs out current session. |

---

## 2. Batch Workspace Pipeline (`/batches` & `/colleges/{id}/batches`)

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/colleges/{college_id}/batches` | Admin / TPO | Lists all assessment batches for a college with real-time stats. |
| `POST` | `/colleges/{college_id}/batches` | Admin | Creates a new assessment batch (`DRAFT` status). |
| `GET` | `/batches/{batch_id}` | Admin / TPO | Retrieves full batch details, stage checks, and progress metrics. |
| `POST` | `/batches/{batch_id}/question-paper/upload` | Admin | Uploads and parses question paper (`.xlsx`, `.csv`, `.docx`, `.txt`). |
| `GET` | `/batches/{batch_id}/questions/preview` | Admin | Returns list of extracted questions with options and domains. |
| `POST` | `/batches/{batch_id}/questions/verify` | Admin | Approves and locks extracted questions. |
| `POST` | `/batches/{batch_id}/answer-key/upload` | Admin | Ingests answer key mapping (`question_number, correct_answer`). |
| `POST` | `/batches/{batch_id}/responses/upload` | Admin | Uploads candidate response sheet (Wide or Long format). |
| `POST` | `/batches/{batch_id}/psychometric/upload` | Admin | Uploads situational psychometric test data. |
| `POST` | `/batches/{batch_id}/evaluate` | Admin | Executes deterministic scoring engine; generates `AssessmentResult`s. |
| `POST` | `/ai/batches/{batch_id}/jobs` | Admin | Creates async AI job with Gemini/OpenAI multi-provider routing and real-time PDF generation. |
| `GET` | `/batches/{batch_id}/processing-status` | Admin / TPO | Real-time polling endpoint for batch AI progress, report status, and token/cost telemetry. |
| `POST` | `/batches/{batch_id}/reports/generate` | Admin | Compiles 6-page certified ReportLab PDF reports for all students. |
| `GET` | `/batches/{batch_id}/reports` | Admin / TPO | Lists generated reports with diagnostic status. |
| `POST` | `/batches/{batch_id}/reports/bulk-approve` | Admin | Bulk approves batch reports for publication. |
| `POST` | `/batches/{batch_id}/publish` | Admin | Publishes batch; unlocks student portal and TPO downloads. |
| `GET` | `/batches/{batch_id}/reports/download-zip` | Admin / TPO | Streams complete ZIP archive of student PDF reports. |

---

## 3. College & Student Administration (`/colleges` & `/admin`)

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/admin/stats` | Admin | Returns global counts of colleges, students, batches, reports, and AI usage. |
| `GET` | `/admin/audit-logs` | Admin | Retrieves paginated system audit logs. |
| `GET` | `/ai/provider-status` | Admin | Fetches AI model config, provider health, token limits, and masked API key status. |
| `POST` | `/ai/test-connection` | Admin | Tests live connection to configured Gemini/OpenAI inference endpoints. |
| `GET` | `/admin/templates` | Admin | Lists downloadable data upload templates. |
| `GET` | `/admin/templates/download/{filename}` | Admin | Authenticated download of data templates (.xlsx/.csv). |
| `GET` | `/colleges` | Admin | Lists all registered colleges. |
| `POST` | `/colleges` | Admin | Registers a new college and provisions TPO user account. |
| `GET` | `/colleges/{college_id}` | Admin / TPO | Retrieves college details, student count, and batch roster. |
| `GET` | `/colleges/{college_id}/students` | Admin / TPO | Lists enrolled students with pagination and search. |
| `POST` | `/colleges/{college_id}/students/bulk-upload` | Admin / TPO | Ingests CSV student roster. |

---

## 4. Analytics & Reports (`/analytics` & `/reports`)

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/analytics/college/{college_id}/overview` | Admin / TPO | Returns cohort performance distribution, section averages, and top domains. |
| `GET` | `/analytics/college/{college_id}/top-performers` | Admin / TPO | Returns top-ranked students across technical and cognitive domains. |
| `GET` | `/reports` | Admin / TPO | Lists published/reviewed reports filtered by college. |
| `GET` | `/reports/{report_id}/download` | Admin / TPO / Student | Downloads single student PDF report. |
| `GET` | `/reports/student/{student_id}/full-diagnostic` | Admin / TPO / Student | Returns full JSON diagnostic data for web visualization. |

---

## 5. Student Portal (`/student`)

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/student/profile` | Student | Returns student profile and enrollment details. |
| `GET` | `/student/assessment-results` | Student | Returns list of published assessment results and scores. |
| `GET` | `/student/psychometric-profile` | Student | Returns psychometric competency breakdown and radar data. |
| `GET` | `/student/career-analysis` | Student | Returns AI career fit analysis and 30/60/90-day roadmap. |
| `POST` | `/student/resume/analyze` | Student | Analyzes student uploaded PDF/DOCX resume for ATS readiness. |
