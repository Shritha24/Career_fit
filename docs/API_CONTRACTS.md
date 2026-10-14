# GENESIS STUDENT CAREER INTELLIGENCE PLATFORM
## Canonical API Contracts & Endpoint Specification

**Base URL:** `/api/v1`  
**Authentication:** Bearer JWT in `Authorization: Bearer <token>` header  
**Standard Response Envelope:**
```json
{
  "success": true,
  "data": { ... },
  "message": "Optional human-readable message",
  "error": null
}
```

---

### 1. Authentication & Identity Endpoints

#### `POST /auth/login`
- **Request:**
  ```json
  {
    "username": "admin / tpo_rvce / RVCE-2026-001",
    "password": "Password123!"
  }
  ```
- **Response:**
  ```json
  {
    "success": true,
    "data": {
      "access_token": "eyJhbGciOiJIUzI1NiIs...",
      "token_type": "bearer",
      "user": {
        "id": 1,
        "username": "admin",
        "email": "admin@genesis.ai",
        "full_name": "Genesis Administrator",
        "role": "admin",
        "college_id": null,
        "college_name": null,
        "student_id": null,
        "student_code": null,
        "must_change_password": false
      }
    }
  }
  ```

#### `POST /auth/change-password`
- **Request:**
  ```json
  {
    "current_password": "InitialPassword123!",
    "new_password": "NewSecurePassword456!"
  }
  ```
- **Response:** Returns the identical full user payload as `/auth/login` with `must_change_password: false`.

#### `GET /auth/me`
- **Response:** Current authenticated session user payload.

---

### 2. Colleges & Batch Management

#### `GET /colleges` (Admin Only)
- **Response:** List of all registered colleges with student and batch counts.

#### `GET /colleges/{college_id}/batches` (Admin, TPO)
- **Response:**
  ```json
  {
    "success": true,
    "data": [
      {
        "id": 10,
        "college_id": 1,
        "batch_code": "BATCH-2026-CSE",
        "name": "CSE 2026 Cohort",
        "academic_year": "2025-2026",
        "assessment_type": "CAMPUS_READINESS",
        "status": "PUBLISHED",
        "is_published": true,
        "student_count": 50,
        "evaluated_count": 50,
        "report_count": 50,
        "created_at": "2026-10-08T10:00:00Z"
      }
    ]
  }
  ```

#### `GET /batches` (Role-Filtered Alias)
- Returns college-scoped batches for TPOs and all batches for Admins.

---

### 3. Student Assessment & Intelligence Endpoints

#### `GET /students/{student_id}/dashboard`
- **Query Params:** `batch_id: Optional[int]`
- **Response Contract:**
  ```json
  {
    "success": true,
    "data": {
      "student": {
        "id": 101,
        "usn": "1RV22CS001",
        "name": "Rahul Sharma",
        "email": "rahul.sharma@rvce.edu.in",
        "department": "Computer Science & Engineering",
        "semester": 6,
        "college_name": "R.V. College of Engineering"
      },
      "selected_batch": {
        "id": 10,
        "batch_code": "BATCH-2026-CSE",
        "is_published": true
      },
      "batch_history": [ ... ],
      "scores": {
        "technical": { "obtained": 14.0, "max": 20.0, "percentage": 70.0, "score": 14.0, "max_score": 20.0 },
        "verbal": { "obtained": 16.0, "max": 20.0, "percentage": 80.0, "score": 16.0, "max_score": 20.0 },
        "aptitude": { "obtained": 12.0, "max": 20.0, "percentage": 60.0, "score": 12.0, "max_score": 20.0 },
        "overall": { "obtained": 42.0, "max": 60.0, "percentage": 70.0, "score": 42.0, "max_score": 60.0 },
        "overall_score": 42.0,
        "overall_max": 60.0,
        "overall_percentage": 70.0,
        "has_topic_metadata": false,
        "topic_breakdown": {}
      },
      "psychometric": {
        "trait_scores": { "Analytical Thinking": 82.0, "Leadership Potential": 74.0, ... },
        "dominant_traits": ["Analytical Thinking", "Resilience"],
        "development_traits": ["Stress Tolerance"]
      },
      "career_intelligence": {
        "primary_career_domains": [
          { "domain_name": "Software Engineering & Architecture", "alignment_score": 88, "rationale": "..." }
        ],
        "recommended_roles": [ ... ]
      },
      "report": {
        "id": 501,
        "status": "PUBLISHED",
        "is_published": true,
        "page_count": 6
      }
    }
  }
  ```

---

### 4. TPO Analytics & Intelligence

#### `GET /analytics/college/{college_id}/overview`
- **Query Params:** `batch_id: Optional[int]`
- **Response:** Key metrics (`students_assessed`, `average_technical_score`, `average_verbal_score`, `average_aptitude_score`, `average_overall_score`, `department_performance`, `psychometric_distribution`).

#### `GET /analytics/batches/{batch_id}/training-intelligence`
- **Response:**
  ```json
  {
    "success": true,
    "data": {
      "batch_id": 10,
      "total_students": 50,
      "assessed_students": 50,
      "cohort_readiness_score": 68.4,
      "remediation_priorities": [
        {
          "domain": "Data Structures & Algorithms",
          "section": "Technical Core",
          "average_score": 44.5,
          "priority": "CRITICAL",
          "students_impacted": 32,
          "recommended_action": "4-week hands-on coding boot camp focused on graph traversals, dynamic programming, and space-time optimization."
        },
        {
          "domain": "Verbal Reasoning & Professional Communication",
          "section": "Verbal Communication",
          "average_score": 72.0,
          "priority": "MODERATE",
          "students_impacted": 14,
          "recommended_action": "Targeted corporate mock interview series and executive presentation workshops."
        }
      ]
    }
  }
  ```

---

### 5. Report Publication & Downloads

#### `POST /batches/{batch_id}/publish-reports` (Admin Only)
- Updates all generated reports in the batch to `status = "PUBLISHED"`.
- Re-renders PDF documents on disk to certify with `OFFICIALLY PUBLISHED` status watermark.

#### `GET /reports/{report_id}/download`
- Streams the certified 6-page individual student PDF (`application/pdf`).

#### `POST /batches/{batch_id}/reports/download-zip`
- Generates and streams `COL{name}_BATCH-{code}_REPORTS.zip` containing all verified student PDFs and `batch_report_manifest.csv`.
- Aborts with HTTP 409 if any expected student report is missing.

#### `POST /colleges/{college_id}/reports/download-zip`
- Generates and streams full college archive ZIP scoped to optional `batch_id`.

---

### 6. AI Settings & Diagnostics (Admin Only)

#### `GET /ai/provider-status`
- Returns health, latency, key slots (`GEMINI_KEY_1`, `GEMINI_KEY_2`, `OPENAI_FALLBACK`), and configuration status without exposing API secrets.

#### `POST /ai/test-connection`
- Executes a low-cost, non-sensitive prompt against configured providers and returns structured diagnostic latency and response tokens.
