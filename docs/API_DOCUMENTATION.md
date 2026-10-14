# REST API Documentation

Base URL: `/api/v1`

All responses follow the standardized JSON structure:
```json
{
  "success": true,
  "message": "Operation successful",
  "data": { ... },
  "error_code": null,
  "details": null
}
```

---

## 1. Authentication (`/api/v1/auth`)

### `POST /api/v1/auth/login`
Authenticates Admin, College TPO, or Student.
- **Request Body:**
  ```json
  {
    "username_or_email": "admin",
    "password": "Admin@123"
  }
  ```
- **Response:**
  ```json
  {
    "success": true,
    "data": {
      "access_token": "eyJhbGciOiJIUzI1NiIs...",
      "token_type": "bearer",
      "role": "admin",
      "user_id": 1,
      "username": "admin"
    }
  }
  ```

### `GET /api/v1/auth/me`
Returns details of the currently authenticated user based on JWT Bearer token.

---

## 2. Colleges & Students (`/api/v1/colleges`)

- `POST /api/v1/colleges`: Create new college and automatically provision TPO user credentials. (Admin only)
- `GET /api/v1/colleges`: List all registered colleges. (Admin only)
- `GET /api/v1/colleges/{college_id}`: Retrieve college details. (Admin or TPO of this college)
- `POST /api/v1/colleges/{college_id}/students/upload`: Upload CSV/XLSX of students with pre-validation mode (`preview_only=true`).
- `GET /api/v1/colleges/{college_id}/students`: List students for college with search and filters.
- `POST /api/v1/colleges/{college_id}/reports/download-zip`: Download all published reports for the college as a ZIP archive.

---

## 3. Assessments & Scoring (`/api/v1/assessments`)

- `POST /api/v1/assessments`: Create an assessment with question list.
- `GET /api/v1/assessments`: List available assessments.
- `GET /api/v1/assessments/{assessment_id}`: Get assessment question paper (answers hidden for students).
- `POST /api/v1/assessments/submit`: Submit answers for deterministic mathematical scoring.

---

## 4. Psychometrics (`/api/v1/psychometric`)

- `GET /api/v1/psychometric/questions`: Get situational psychometric scenarios.
- `POST /api/v1/psychometric/submit`: Submit answers, compute 13 normalized trait scores deterministically, and invoke AI behavioral synthesis.

---

## 5. AI Intelligence Engine (`/api/v1/ai`)

- `POST /api/v1/ai/batches/{batch_id}/jobs`: Run multi-provider AI analysis & incremental report generation pipeline (Google Gemini 3.5 Flash-Lite primary, OpenAI GPT-5 Mini fallback).
- `GET /api/v1/ai/provider-status`: Check health and masked credentials across configured AI providers.
- `POST /api/v1/ai/test-connection`: Execute live single-request provider connection test.
- `GET /api/v1/ai/cost-summary`: Aggregated token usage and cost accounting in USD & INR.

---

## 6. Resume & ATS Matching (`/api/v1/resumes`)

- `POST /api/v1/resumes/upload`: Upload student resume (`.pdf` or `.docx`), extract text.
- `POST /api/v1/resumes/analyze`: Run ATS skill-gap matching against a selected Target Job Role.
- `GET /api/v1/resumes/history/{student_id}`: Get prior ATS analyses.

---

## 7. Reports & Publishing (`/api/v1/reports`)

- `POST /api/v1/reports/generate/{student_id}`: Generate publication-grade 6-page PDF report.
- `GET /api/v1/reports`: List reports with role-based filtering.
- `GET /api/v1/reports/{report_id}`: View report data snapshot.
- `PUT /api/v1/reports/{report_id}/status`: Admin state transition (`APPROVED`, `PUBLISHED`, `UNPUBLISHED`).
- `GET /api/v1/reports/{report_id}/download`: Download single student PDF report.
- `POST /api/v1/reports/download-zip`: Download multiple selected student reports as ZIP.

---

## 8. College Analytics (`/api/v1/analytics`)

- `GET /api/v1/analytics/college/{college_id}/overview`: College KPI averages, common skill gaps, 13-trait distributions, and department performance.
