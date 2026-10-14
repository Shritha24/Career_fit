# Operations Batch Workflow Guide

This document defines the step-by-step operational procedure for conducting post-examination assessment processing in the Student Career Intelligence Platform.

---

## The 6-Stage Batch Lifecycle

```
[1. DRAFT / DATA UPLOAD] 
       ↓ 
[2. EVALUATED] 
       ↓ 
[3. AI ANALYZED] 
       ↓ 
[4. REPORTS GENERATED] 
       ↓ 
[5. UNDER REVIEW / APPROVED] 
       ↓ 
[6. PUBLISHED]
```

---

## Step-by-Step Operator Guide

### Step 1: Create Assessment Batch
1. Log in to the platform with Administrator credentials (`admin` / `Admin@123`).
2. Navigate to **Colleges** in the sidebar.
3. Click **"Open Workspace"** on the target college card.
4. Click **"+ New Assessment Batch"**.
5. Fill in Batch Name (e.g., `2026 Batch Comprehensive Examination`), Batch Code (`BATCH-2026-001`), Assessment Date, and assessment types (Technical, Verbal, Aptitude).
6. Click **"Create Batch"**. The new batch appears in `DRAFT` status.

---

### Step 2: Ingest Examination Data
Open the Batch Workspace by clicking on the created batch card.

#### 2.1. Upload & Verify Question Paper
- Click **Upload Question Paper** (Supports `.xlsx`, `.csv`, `.docx`, `.txt`).
- The parser extracts questions, options (A, B, C, D), section categorization, and domains.
- Click **"Review & Verify Extracted Questions"** in the Question Paper card.
- Inspect the questions and click **"Approve & Lock Questions"**.

#### 2.2. Upload Answer Key
- Click **Upload Answer Key** (CSV/Excel format with columns `question_number, correct_answer`).
- The backend matches answer keys to question IDs and validates complete coverage.

#### 2.3. Upload Student Responses
- Click **Upload Student Responses** (Supports Wide grid `USN, Q1, Q2, Q3...` or Long format `USN, question_number, selected_option`).
- Backend validates that all USNs exist in the college's student roster.

#### 2.4. Upload Psychometric Responses
- Click **Upload Psychometrics** (CSV/Excel with `USN, PQ1, PQ2...` or situational scores).

---

### Step 3: Run Deterministic Evaluation
- Once Question Paper, Answer Key, and Student Responses are uploaded and verified, the **"Run Deterministic Evaluation"** button becomes active.
- Click **"Run Deterministic Evaluation"**.
- The scoring engine calculates:
  - Exact marks per student
  - Percentage & accuracy
  - Section breakdown (Technical, Verbal, Aptitude)
  - Domain-level performance
- Batch status advances to **`EVALUATED`**.

---

### Step 4: Run AI Skill Gap & Career Synthesis
- Click **"Start AI Analysis"**.
- The Multi-Provider AI Engine (Gemini with OpenAI fallback) interprets student domain scores, identifies weak competencies, predicts fit for top industry roles, and generates personalized 30/60/90-day roadmaps with real-time per-student incremental report generation.
- Batch status advances to **`AI_ANALYZED`**.

---

### Step 5: Generate 6-Page Certified PDF Reports
- Click **"Generate Certified Reports"**.
- ReportLab compiles high-resolution, vector-graphed 6-page PDF diagnostics for every evaluated student in the batch.
- Batch status advances to **`REPORTS_GENERATED`**.

---

### Step 6: QA Review & Approval
- Click **"Review Generated Reports"**.
- Operators can preview individual student diagnostic data and inspect generated PDFs.
- Click **"Approve All Reports"**.
- Batch status advances to **`APPROVED`**.

---

### Step 7: Publish & Export
- Click **"Publish Batch to Portals"**.
- Batch status advances to **`PUBLISHED`**.
- **Results are immediately available**:
  - College TPO sees batch analytics and can download the complete ZIP archive (`USN_StudentName.pdf`).
  - Enrolled students can log in to view their scores, radar charts, and download their official 6-page report.
