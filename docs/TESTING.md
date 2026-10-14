# Testing & Quality Assurance Guide

## 1. Test Suite Architecture

The platform includes an automated pytest suite covering 36 critical end-to-end integration and unit test scenarios:

```
backend/tests/test_platform.py
├── 1. Health & Core Authentication (Tests 1–6)
│   ├── test_01_health_check
│   ├── test_02_admin_login
│   ├── test_03_tpo_login
│   ├── test_04_student_login
│   ├── test_05_auth_me_endpoint
│   └── test_06_unauthenticated_access_rejected
├── 2. Tenant & Cross-College Isolation (Tests 7–8)
│   ├── test_07_college_isolation_tpo_cross_access
│   └── test_08_student_isolation_cross_access
├── 3. Admin Oversight & Settings (Tests 9–11)
│   ├── test_09_admin_stats
│   ├── test_10_admin_ai_settings
│   └── test_11_admin_audit_logs
├── 4. College Roster & Management (Tests 12–14)
│   ├── test_12_colleges_list_admin
│   ├── test_13_college_detail_admin
│   └── test_14_students_in_college
├── 5. Assessments & Deterministic Scoring (Tests 15–17)
│   ├── test_15_assessments_list
│   ├── test_16_assessment_detail
│   └── test_17_deterministic_scoring
├── 6. Psychometrics (Tests 18–19)
│   ├── test_18_psychometric_questions
│   └── test_19_psychometric_profile_calculation
├── 7. Reports & Diagnostic Review (Tests 20–22)
│   ├── test_20_reports_list
│   ├── test_21_report_diagnostic_preview
│   └── test_22_report_status_lifecycle
├── 8. Analytics & PDF/ZIP Engine (Tests 23–25)
│   ├── test_23_college_analytics_overview
│   ├── test_24_pdf_generator_and_zip
│   └── test_25_resume_parser_guard
├── 9. Platform Hardening & Session Persistence (Tests 26–29)
│   ├── test_26_trailing_slash_no_redirect
│   ├── test_27_admin_templates_list_and_download
│   ├── test_28_ai_settings_connectivity_test
│   └── test_29_session_persistence_me_check
└── 10. Operations Batch Lifecycle E2E (Tests 30–36)
    ├── test_30_create_and_list_college_batches
    ├── test_31_batch_details_and_pipeline_status
    ├── test_32_upload_question_paper_and_preview_questions
    ├── test_33_upload_student_responses_and_evaluate
    ├── test_34_batch_ai_analysis_and_report_generation
    ├── test_35_bulk_approve_and_publish_batch
    └── test_36_batch_reports_zip_download
```

---

## 2. Running Tests

### 2.1. Run Backend Test Suite
```bash
python -m pytest backend/tests/ -v
```

### 2.2. Run Frontend Production Build & Type Check
```bash
cd frontend
npm.cmd run build
```

---

## 3. Test Isolation & Database Reset
To ensure predictable test runs without polluting production data:
- The tests run against an in-memory or SQLite database instance.
- Before executing manual verification, operators can run:
  ```bash
  python scripts/reset_dev_database.py
  ```
