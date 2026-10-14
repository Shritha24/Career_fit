# GENESIS STUDENT CAREER INTELLIGENCE PLATFORM
## Database Schema & Multi-Tenant Data Isolation Specification

The platform utilizes SQLAlchemy ORM with SQLite for local execution and full PostgreSQL production compatibility.

---

### Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    College ||--o{ User : "provisions"
    College ||--o{ Student : "enrolls"
    College ||--o{ Batch : "hosts"
    
    Batch ||--o{ BatchStudent : "contains membership"
    Student ||--o{ BatchStudent : "participates as"
    
    Batch ||--o{ QuestionPaper : "defines"
    QuestionPaper ||--o{ Question : "contains"
    
    Batch ||--o{ AssessmentResult : "records"
    Student ||--o{ AssessmentResult : "receives"
    
    Batch ||--o{ PsychometricResult : "records"
    Student ||--o{ PsychometricResult : "undergoes"
    
    Batch ||--o{ CareerAnalysis : "generates"
    Student ||--o{ CareerAnalysis : "receives"
    
    Batch ||--o{ Report : "issues"
    Student ||--o{ Report : "owns"
    
    Batch ||--o{ AIJob : "schedules"
    AIJob ||--o{ AIExecution : "logs"
```

---

### Core Entity Definitions

#### 1. `colleges`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key, Auto-increment | Unique college ID |
| `name` | String(255) | Not Null | Full college name |
| `code` | String(50) | Not Null, Unique, Index | Short college code (e.g., `RVCE`) |
| `academic_year` | String(20) | Default '2025-2026' | Default academic cycle |
| `tpo_name` | String(150) | Nullable | Primary TPO contact name |
| `tpo_email` | String(150) | Nullable | Primary TPO email address |
| `tpo_phone` | String(50) | Nullable | Primary TPO contact phone |
| `is_active` | Boolean | Default True | College activation status |
| `created_at` | DateTime | Default UTC now | Registration timestamp |

#### 2. `users`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key, Auto-increment | Unique user identity |
| `username` | String(100) | Not Null, Unique, Index | Login identifier |
| `email` | String(255) | Not Null, Unique, Index | User contact email |
| `hashed_password` | String(255) | Not Null | Bcrypt / PBKDF2 hashed password |
| `role` | Enum | `ADMIN`, `TPO`, `STUDENT` | Authorization role |
| `college_id` | Integer | Foreign Key (`colleges.id`), Nullable | College tenancy boundary |
| `student_id` | Integer | Foreign Key (`students.id`), Nullable | Linked canonical student profile |
| `must_change_password` | Boolean | Default False | Requires password change on initial login |
| `is_active` | Boolean | Default True | User account active state |

#### 3. `students` (Canonical Persistent Identity)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key, Auto-increment | Unique student entity ID |
| `college_id` | Integer | Foreign Key (`colleges.id`), Index | Enrolling institution |
| `student_code` | String(100) | Unique, Index | Institutional identifier (`RVCE-1RV22CS001`) |
| `usn` | String(100) | Not Null, Index | University Seat Number |
| `name` | String(150) | Not Null | Student legal name |
| `email` | String(150) | Nullable, Index | Canonical student email |
| `department` | String(100) | Not Null | Academic department |
| `branch` | String(100) | Nullable | Engineering branch |
| `semester` | Integer | Default 6 | Academic semester |

#### 4. `batches` (Assessment Cohort Boundary)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key, Auto-increment | Unique batch ID |
| `college_id` | Integer | Foreign Key (`colleges.id`), Index | Hosting college |
| `batch_code` | String(100) | Not Null, Index | Unique batch identifier |
| `name` | String(150) | Not Null | Batch human-readable title |
| `academic_year` | String(50) | Not Null | Academic year of assessment |
| `assessment_type` | String(100) | Default 'CAMPUS_READINESS' | Type of evaluation |
| `status` | Enum | `DRAFT`, `READY`, `EVALUATED`, `PUBLISHED` | Batch lifecycle status |
| `is_published` | Boolean | Default False | Publication lock flag |

#### 5. `batch_students` (Mandatory Snapshot Isolation)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key, Auto-increment | Membership record ID |
| `batch_id` | Integer | Foreign Key (`batches.id`), Index | Batch association |
| `student_id` | Integer | Foreign Key (`students.id`), Index | Canonical student |
| `college_id` | Integer | Foreign Key (`colleges.id`), Index | Tenant verification |
| `usn_snapshot` | String(100) | Not Null | USN at time of batch creation |
| `name_snapshot` | String(150) | Not Null | Student name snapshot |
| `email_snapshot` | String(150) | Nullable | Email snapshot |
| `department_snapshot` | String(100) | Not Null | Department snapshot |
| `branch_snapshot` | String(100) | Nullable | Branch snapshot |
| `semester_snapshot` | Integer | Not Null | Semester snapshot |
| `section_snapshot` | String(10) | Nullable | Section snapshot |
| `academic_year_snapshot` | String(50) | Nullable | Academic year snapshot |

*Unique Index:* `(batch_id, student_id)` prevents duplicate student enrolment in the same batch.

#### 6. `assessment_results`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key, Auto-increment | Result ID |
| `batch_id` | Integer | Foreign Key (`batches.id`), Index | Batch context |
| `student_id` | Integer | Foreign Key (`students.id`), Index | Student ID |
| `college_id` | Integer | Foreign Key (`colleges.id`), Index | College context |
| `technical_score` | Float | Not Null | Technical section marks |
| `verbal_score` | Float | Not Null | Verbal communication marks |
| `aptitude_score` | Float | Not Null | Aptitude & logic marks |
| `overall_score` | Float | Not Null | Total marks obtained (sum) |
| `overall_percentage` | Float | Not Null | Weighted overall percentage |
| `has_topic_metadata` | Boolean | Default False | Genuine topic metadata indicator |
| `topic_scores` | JSON | Nullable | Verified topic breakdowns |

#### 7. `reports`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key, Auto-increment | Report ID |
| `batch_id` | Integer | Foreign Key (`batches.id`), Index | Batch context |
| `student_id` | Integer | Foreign Key (`students.id`), Index | Student ID |
| `college_id` | Integer | Foreign Key (`colleges.id`), Index | College tenancy |
| `report_file_path` | String(500) | Not Null | Relative filesystem path to PDF |
| `status` | Enum | `GENERATED`, `UNDER_REVIEW`, `APPROVED`, `PUBLISHED` | Publication lifecycle |
| `page_count` | Integer | Default 6 | Certified page count |
| `version` | Integer | Default 1 | Report versioning counter |
| `is_published` | Boolean | Default False | Public visibility flag |
