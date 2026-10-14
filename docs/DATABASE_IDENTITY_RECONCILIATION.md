# DATABASE IDENTITY RECONCILIATION & BATCH SNAPSHOT ISOLATION ARCHITECTURE

## 1. Executive Summary

This document describes the identity rules, snapshot mechanisms, and reconciliation guarantees implemented in the Genesis Student Career Intelligence Platform to eliminate cross-batch identity corruption, ensure multi-tenant security, and preserve historical academic data accurately.

---

## 2. Core Identity Architecture

### 2.1 The Two Levels of Student Representation

1. **Global Student Identity (`Student` Table):**
   - Serves as the global student entity linked to an authentic user account and home college.
   - Primary attributes: `id`, `college_id`, `usn`, `name`, `email`, `phone`, `department`, `semester`, `academic_year`.
   - Unique constraint: `(college_id, usn)` enforces unique USNs within any single college.

2. **Batch Enrollment Snapshot (`BatchStudent` Table):**
   - Represents the point-in-time enrollment of a student in a specific assessment batch.
   - Immutable Snapshot columns:
     - `name_snapshot`: Preserves the exact name under which the student took the assessment.
     - `usn_snapshot`: Preserves the USN at batch test date.
     - `student_code_snapshot`: Preserves the student code.
     - `email_snapshot`: Preserves the communication email.
     - `phone_snapshot`: Preserves the contact number.
     - `department_snapshot`: Preserves the department at test time.
     - `branch_snapshot`: Preserves branch.
     - `semester_snapshot`: Preserves semester at test time.
     - `section_snapshot`: Preserves class section.
     - `academic_year_snapshot`: Preserves the academic year.

---

## 3. Conflict Detection & Rejection Protocol

When uploading or importing student rosters into an existing batch via `/api/batches/{id}/import-student-master` or `/api/batches/{id}/add-student`:

1. **Identity Conflict Rule:**
   - If a student with the given `usn` already exists in the same college, but the imported `name` differs materially (e.g. `Sanjana Shetty` vs existing `Abhinav Rao`), the system **STOPS** and rejects the record with code `IDENTITY_CONFLICT` (HTTP 409).
   - The platform refuses to overwrite the existing student's global profile name with unrelated data.

2. **Re-enrollment (Multi-batch Participation):**
   - If the same student takes a second assessment in another batch with matching identity credentials, the system creates a new `BatchStudent` record snapshotting the student's current details for that new batch without mutating previous batch results.

---

## 4. Report Retrieval and Download Isolation

### 4.1 Resolution Logic (`get_my_own_report` & `get_student_dashboard`)
- When a student requests their default report, the system queries `BatchStudent` to match the authentic batch enrollment where `name_snapshot == student.name`.
- When downloading a report PDF via `/api/reports/{id}/download`, the response filename is constructed from `(report.batch_id, report.student_id)`'s snapshot:
  $$\text{Filename} = \text{USN}_\text{snapshot} + \text{"\_"} + \text{Name}_\text{snapshot} + \text{"\_Report.pdf"}$$

### 4.2 ZIP Packaging Manifest
- In `/api/colleges/{id}/reports/download-zip` and `/api/reports/download-zip`, every packaged PDF and every row in `batch_report_manifest.csv` uses the exact snapshot attributes `bs.name` and `bs.usn`.
- This ensures 100% fidelity between what was evaluated in that batch and what appears in reports and ZIP archives.

---

## 5. Analytics Aggregation: Enrolments vs Unique Students

In `/api/analytics/college/{id}/overview`:
- **Total Enrolments (`total_enrolments`):** Count of all batch enrollment associations across the college (e.g., 100).
- **Unique Students (`unique_students`):** Distinct count of individual student entities enrolled (e.g., 50).
- TPO Dashboards clearly distinguish between total cohort assessments and unique student counts to prevent misleading 100% vs 50% participation metrics.
