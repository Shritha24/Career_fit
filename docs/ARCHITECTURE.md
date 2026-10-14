# Architecture Document — Student Career Intelligence Platform

## 1. System Overview & Core Mental Model

The platform operates as a **Post-Examination Assessment & Career Intelligence Pipeline**. 

```mermaid
flowchart TD
    A[External Examination Conducted] --> B[Operations Data Ingestion]
    B --> C[Question Paper & Answer Key Parsing]
    B --> D[Student Response Grid Upload]
    B --> E[Psychometric Scenarios Upload]
    
    C & D --> F[Deterministic Scoring Engine]
    E --> G[Situational Psychometrics Engine]
    
    F & G --> H[Dual-LLM AI Engine]
    H --> I[Certified 6-Page ReportLab PDF Generator]
    
    I --> J[Admin QA & Diagnostic Review]
    J -->|Approve & Publish| K[TPO & Student Portals Access]
```

### Core Tenet: Real Data-Driven State
- **Zero Static Faking**: Completion states, progress bars, and analytics reflect real database records.
- **Strict Pipeline Enforcement**: Downstream steps (Deterministic Scoring, AI Analysis, Report Generation, Publishing) are locked until prerequisites are satisfied and verified.

---

## 2. Multi-Tenant Architecture & Data Isolation

### Tenants
- **System Level**: Root Operations Administrator (`admin`) manages all colleges, batches, templates, global AI credentials, and audit trails.
- **College Tenant**: TPO (Training & Placement Officer) is strictly bound to `college_id`. All queries filter by `college_id`. Cross-tenant access is rejected with `403 Forbidden`.
- **Student Tenant**: Student account is bound to `student_id` and `college_id`. Access to peer records or unpublished reports is strictly rejected.

```mermaid
classDiagram
    class College {
        +int id
        +string code
        +string name
        +string contact_email
    }
    class User {
        +int id
        +string email
        +string role
        +int college_id
        +int student_id
    }
    class AssessmentBatch {
        +int id
        +int college_id
        +string batch_code
        +BatchStatus status
    }
    class Student {
        +int id
        +int college_id
        +string usn
        +string name
    }
    class AssessmentResult {
        +int id
        +int batch_id
        +int student_id
        +float score
        +float percentage
    }
    class Report {
        +int id
        +int batch_id
        +int student_id
        +string report_code
        +ReportStatus status
        +string file_path
    }
    College "1" --> "*" AssessmentBatch
    College "1" --> "*" Student
    College "1" --> "*" User
    AssessmentBatch "1" --> "*" AssessmentResult
    AssessmentBatch "1" --> "*" Report
    Student "1" --> "*" AssessmentResult
    Student "1" --> "*" Report
```

---

## 3. Core Processing Engines

### 3.1. Deterministic Scoring Engine (`AssessmentScoringEngine`)
- **Input**: Question key mapping, Student Response Grid (Wide `USN, Q1, Q2...` or Long `USN, Question_Number, Answer` format).
- **Processing**: Pure algorithmic grading ($1 \text{ mark per correct answer}$, configurable negative marking).
- **Output**: `AssessmentResult` with exact numerical score, percentage, section breakdown (Technical, Verbal, Aptitude), and topic accuracy.

### 3.2. Situational Psychometrics Engine (`PsychometricEngine`)
- **Input**: Likert-scale / situational choice matrix.
- **Processing**: Normalized weighted summation across 6 key workplace competencies:
  1. *Communication & Expression*
  2. *Problem Solving & Analytical Agility*
  3. *Team Collaboration & Adaptability*
  4. *Leadership & Ownership*
  5. *Stress Resilience & Composure*
  6. *Learning Agility & Continuous Growth*
- **Output**: 0–100 trait scores, dominant strengths, and radar chart mapping.

### 3.3. AI Intelligence & Career Synthesis Engine (`AIEngine`)
- **Multi-Provider AI Architecture**: Google Gemini 3.5 Flash-Lite (Primary) with automatic fallback to OpenAI GPT-5 Mini and optional NVIDIA NIM.
- **Synthesizes**:
  - Personal Strengths & Weaknesses (SWOT).
  - Skill Gaps against 250+ Industry Roles (Software Engineering, Data Science, AI/ML, Cloud/DevOps).
  - Career Trajectory Fit Percentages & Match Rationales.
  - Actionable 30 / 60 / 90 Day Development Milestones.
- **Durable Job System**: Database-backed asynchronous jobs with live telemetry, token tracking, and cost calculation.

### 3.4. Certified 6-Page PDF Generator (`ReportLab`)
- **Page 1**: Executive Cover Page, Candidate Demographics, Overall Score Summary.
- **Page 2**: Comprehensive Assessment Performance (Technical, Verbal, Aptitude Sectional Breakdown & Visual Charts).
- **Page 3**: Domain Knowledge & Topic-Level Diagnostic Heatmaps.
- **Page 4**: Situational Psychometric Radar Matrix & Workplace Trait Diagnostics.
- **Page 5**: AI Career Fit Analysis & Role Compatibility Matching.
- **Page 6**: Personalized 30/60/90-Day Learning Roadmap & Skill Acceleration Plan.

---

## 4. Security & Compliance
- **JWT Authentication**: HS256 algorithm with configurable token expiration (`ACCESS_TOKEN_EXPIRE_MINUTES`).
- **Password Hashing**: PBKDF2 with SHA-256 and automatic salt generation.
- **Audit Logging**: Automatic tracking of all batch state transitions, uploads, AI triggers, and publish events in `AuditLog`.
- **Database Safety Guard**: `reset_dev_database.py` blocks execution if `ENVIRONMENT=production`.
