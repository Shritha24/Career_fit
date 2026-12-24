import enum
import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text, Enum as SQLEnum, JSON, UniqueConstraint
)
from sqlalchemy.orm import relationship
from backend.app.config.database import Base

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    TPO = "tpo"
    STUDENT = "student"

class AssessmentCategory(str, enum.Enum):
    TECHNICAL = "Technical"
    VERBAL = "Verbal"
    APTITUDE = "Aptitude"

class ReportStatus(str, enum.Enum):
    UPLOADED = "UPLOADED"
    EVALUATED = "EVALUATED"
    AI_ANALYZED = "AI_ANALYZED"
    REPORT_GENERATED = "REPORT_GENERATED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    PUBLISHED = "PUBLISHED"
    UNPUBLISHED = "UNPUBLISHED"

class BatchStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    DATA_UPLOADED = "DATA_UPLOADED"
    EVALUATED = "EVALUATED"
    AI_ANALYZED = "AI_ANALYZED"
    REPORTS_GENERATED = "REPORTS_GENERATED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    PUBLISHED = "PUBLISHED"

class AIExecutionStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"

class AIJobStatus(str, enum.Enum):
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    PARTIAL = "PARTIAL"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

class AIJobItemStatus(str, enum.Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    RETRYING = "RETRYING"


class College(Base):
    __tablename__ = "colleges"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True, nullable=False) # e.g. COL001
    name = Column(String(255), nullable=False)
    address = Column(Text, nullable=True)
    academic_year = Column(String(50), nullable=False) # e.g. 2026-2027
    
    tpo_name = Column(String(150), nullable=True)
    tpo_email = Column(String(150), nullable=True)
    tpo_phone = Column(String(50), nullable=True)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    students = relationship("Student", back_populates="college", cascade="all, delete-orphan")
    users = relationship("User", back_populates="college", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="college", cascade="all, delete-orphan")
    batches = relationship("AssessmentBatch", back_populates="college", cascade="all, delete-orphan")

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False)
    
    full_name = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True)
    
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="SET NULL"), nullable=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=True)
    
    # Password Lifecycle & Security Attributes
    must_change_password = Column(Boolean, default=False, nullable=False)
    password_changed_at = Column(DateTime, nullable=True)
    password_reset_at = Column(DateTime, nullable=True)
    last_login_at = Column(DateTime, nullable=True)
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    college = relationship("College", back_populates="users")
    student = relationship("Student", back_populates="user_account", foreign_keys=[student_id])

class Student(Base):
    __tablename__ = "students"
    
    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    student_code = Column(String(100), unique=True, index=True, nullable=False) # e.g. COL001-1AB23CS001
    usn = Column(String(100), index=True, nullable=False)
    name = Column(String(255), nullable=False)
    email = Column(String(255), index=True, nullable=False)
    phone = Column(String(50), nullable=True)
    department = Column(String(150), nullable=False) # e.g. Computer Science and Engineering
    branch = Column(String(100), nullable=True)
    semester = Column(Integer, default=6)
    section = Column(String(50), default="A", nullable=True)
    academic_year = Column(String(50), default="2026-2027")
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    college = relationship("College", back_populates="students")
    user_account = relationship("User", back_populates="student", uselist=False, foreign_keys=[User.student_id])
    batch_memberships = relationship("BatchStudent", back_populates="student", cascade="all, delete-orphan")
    assessment_results = relationship("AssessmentResult", back_populates="student", cascade="all, delete-orphan")
    student_responses = relationship("StudentResponse", back_populates="student", cascade="all, delete-orphan")
    psychometric_responses = relationship("PsychometricResponse", back_populates="student", cascade="all, delete-orphan")
    psychometric_results = relationship("PsychometricResult", back_populates="student", cascade="all, delete-orphan")
    ai_analyses = relationship("AIAnalysis", back_populates="student", cascade="all, delete-orphan")
    skill_gaps = relationship("SkillGap", back_populates="student", cascade="all, delete-orphan")
    career_analyses = relationship("CareerAnalysis", back_populates="student", cascade="all, delete-orphan")
    resumes = relationship("Resume", back_populates="student", cascade="all, delete-orphan")
    resume_analyses = relationship("ResumeAnalysis", back_populates="student", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="student", cascade="all, delete-orphan")
    ai_executions = relationship("AIExecution", back_populates="student", cascade="all, delete-orphan")
    job_items = relationship("AIJobItem", back_populates="student", cascade="all, delete-orphan")
    
    __table_args__ = (
        UniqueConstraint('college_id', 'usn', name='uix_college_usn'),
    )

class AssessmentBatch(Base):
    __tablename__ = "assessment_batches"
    
    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_code = Column(String(100), index=True, nullable=False) # e.g. BATCH-2026-001
    name = Column(String(255), nullable=False) # e.g. Technical + Verbal + Aptitude Comprehensive Examination
    assessment_date = Column(String(100), nullable=True) # e.g. 2026-03-15
    assessment_types = Column(JSON, default=lambda: ["Technical", "Verbal", "Aptitude"])
    status = Column(SQLEnum(BatchStatus), default=BatchStatus.DRAFT, index=True)
    
    question_paper_path = Column(String(500), nullable=True)
    answer_key_path = Column(String(500), nullable=True)
    response_file_path = Column(String(500), nullable=True)
    psychometric_file_path = Column(String(500), nullable=True)
    psychometric_assessment_id = Column(Integer, ForeignKey("psychometric_assessments.id", ondelete="SET NULL"), nullable=True)
    
    is_questions_verified = Column(Boolean, default=False)
    is_answer_key_verified = Column(Boolean, default=False)
    is_scored = Column(Boolean, default=False)
    is_ai_analyzed = Column(Boolean, default=False)
    is_reports_generated = Column(Boolean, default=False)
    is_approved = Column(Boolean, default=False)
    is_published = Column(Boolean, default=False)
    
    stats = Column(JSON, default=dict) # {"total_students": 50, "total_questions": 60, "evaluated_students": 50, "mean_score": 68.4}
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    college = relationship("College", back_populates="batches")
    batch_students = relationship("BatchStudent", back_populates="batch", cascade="all, delete-orphan")
    questions = relationship("Question", back_populates="batch", cascade="all, delete-orphan")
    responses = relationship("StudentResponse", back_populates="batch", cascade="all, delete-orphan")
    results = relationship("AssessmentResult", back_populates="batch", cascade="all, delete-orphan")
    psychometric_responses = relationship("PsychometricResponse", back_populates="batch", cascade="all, delete-orphan")
    psychometric_results = relationship("PsychometricResult", back_populates="batch", cascade="all, delete-orphan")
    ai_analyses = relationship("AIAnalysis", back_populates="batch", cascade="all, delete-orphan")
    ai_executions = relationship("AIExecution", back_populates="batch", cascade="all, delete-orphan")
    ai_jobs = relationship("AIJob", back_populates="batch", cascade="all, delete-orphan")
    skill_gaps = relationship("SkillGap", back_populates="batch", cascade="all, delete-orphan")
    career_analyses = relationship("CareerAnalysis", back_populates="batch", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="batch", cascade="all, delete-orphan")
    
    __table_args__ = (
        UniqueConstraint('college_id', 'batch_code', name='uix_college_batch_code'),
    )

class BatchStudent(Base):
    __tablename__ = "batch_students"
    
    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True, index=True)
    
    # Snapshot attributes isolating batch-specific student details
    usn_snapshot = Column(String(100), nullable=True)
    name_snapshot = Column(String(255), nullable=True)
    email_snapshot = Column(String(255), nullable=True)
    phone_snapshot = Column(String(50), nullable=True)
    department_snapshot = Column(String(150), nullable=True)
    branch_snapshot = Column(String(100), nullable=True)
    semester_snapshot = Column(Integer, nullable=True)
    section_snapshot = Column(String(50), nullable=True)
    academic_year_snapshot = Column(String(50), nullable=True)
    student_code_snapshot = Column(String(100), nullable=True)
    
    status = Column(String(50), default="ACTIVE") # ACTIVE, WITHDRAWN
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    batch = relationship("AssessmentBatch", back_populates="batch_students")
    student = relationship("Student", back_populates="batch_memberships")
    
    @property
    def name(self):
        return self.name_snapshot or (self.student.name if self.student else "")
        
    @property
    def usn(self):
        return self.usn_snapshot or (self.student.usn if self.student else "")

    @property
    def email(self):
        return self.email_snapshot or (self.student.email if self.student else "")

    @property
    def department(self):
        return self.department_snapshot or (self.student.department if self.student else "")

    @property
    def branch(self):
        return self.branch_snapshot or (self.student.branch if self.student else "")

    @property
    def semester(self):
        return self.semester_snapshot if self.semester_snapshot is not None else (self.student.semester if self.student else 6)

    @property
    def section(self):
        return self.section_snapshot or (self.student.section if self.student else "A")

    @property
    def phone(self):
        return self.phone_snapshot or (self.student.phone if self.student else "")

    @property
    def academic_year(self):
        return self.academic_year_snapshot or (self.student.academic_year if self.student else "")

    @property
    def student_code(self):
        return self.student_code_snapshot or (self.student.student_code if self.student else "")

    __table_args__ = (
        UniqueConstraint('batch_id', 'student_id', name='uix_batch_student'),
    )

class Assessment(Base):
    __tablename__ = "assessments"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(SQLEnum(AssessmentCategory), nullable=False, index=True)
    total_marks = Column(Float, default=100.0)
    duration_minutes = Column(Integer, default=60)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True) # Null = global
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    questions = relationship("Question", back_populates="assessment", cascade="all, delete-orphan")
    results = relationship("AssessmentResult", back_populates="assessment", cascade="all, delete-orphan")

class Question(Base):
    __tablename__ = "questions"
    
    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=True, index=True)
    question_number = Column(Integer, nullable=True) # e.g. Q1 -> 1
    section = Column(String(100), default="General") # e.g. Data Structures, Quantitative
    topic = Column(String(150), nullable=False) # e.g. Binary Trees, Speed Distance Time
    question_text = Column(Text, nullable=False)
    options = Column(JSON, nullable=False) # [{"key": "A", "text": "..."}, {"key": "B", "text": "..."}]
    correct_answer = Column(String(10), nullable=False) # "A", "B", "C", "D"
    marks = Column(Float, default=1.0)
    explanation = Column(Text, nullable=True)
    
    assessment = relationship("Assessment", back_populates="questions")
    batch = relationship("AssessmentBatch", back_populates="questions")
    responses = relationship("StudentResponse", back_populates="question", cascade="all, delete-orphan")

class StudentResponse(Base):
    __tablename__ = "student_responses"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    
    selected_answer = Column(String(10), nullable=True) # None = Unattempted
    is_correct = Column(Boolean, default=False)
    marks_awarded = Column(Float, default=0.0)
    submitted_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    student = relationship("Student", back_populates="student_responses")
    batch = relationship("AssessmentBatch", back_populates="responses")
    question = relationship("Question", back_populates="responses")

class AssessmentResult(Base):
    __tablename__ = "assessment_results"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=True, index=True)
    
    total_questions = Column(Integer, default=0)
    correct_count = Column(Integer, default=0)
    incorrect_count = Column(Integer, default=0)
    unattempted_count = Column(Integer, default=0)
    score = Column(Float, default=0.0)
    max_score = Column(Float, default=0.0)
    percentage = Column(Float, default=0.0)
    
    section_breakdown = Column(JSON, default=dict) # {"Data Structures": {"score": 10, "max": 12, "accuracy": 83.3}}
    topic_breakdown = Column(JSON, default=dict)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    student = relationship("Student", back_populates="assessment_results")
    assessment = relationship("Assessment", back_populates="results")
    batch = relationship("AssessmentBatch", back_populates="results")

class PsychometricAssessment(Base):
    __tablename__ = "psychometric_assessments"
    
    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=True)
    title = Column(String(255), default="Standard Situational Psychometric & Behavioural Assessment")
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    questions = relationship("PsychometricQuestion", back_populates="assessment", cascade="all, delete-orphan")

class PsychometricQuestion(Base):
    __tablename__ = "psychometric_questions"
    
    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("psychometric_assessments.id", ondelete="CASCADE"), nullable=False)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=True)
    question_number = Column(Integer, nullable=True)
    scenario = Column(Text, nullable=False)
    question_text = Column(Text, nullable=False)
    # Options contains list of {"key": "A", "text": "...", "traits": {"Communication": 4, "Leadership": 2}}
    options = Column(JSON, nullable=False)
    reverse_scored = Column(Boolean, default=False)
    
    assessment = relationship("PsychometricAssessment", back_populates="questions")
    responses = relationship("PsychometricResponse", back_populates="question", cascade="all, delete-orphan")

class PsychometricResponse(Base):
    __tablename__ = "psychometric_responses"
    
    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("psychometric_assessments.id", ondelete="CASCADE"), nullable=True, index=True)
    question_id = Column(Integer, ForeignKey("psychometric_questions.id", ondelete="CASCADE"), nullable=False)
    selected_option_key = Column(String(10), nullable=False)
    source_row = Column(Integer, nullable=True)
    source_file = Column(String(255), nullable=True)
    submitted_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    student = relationship("Student", back_populates="psychometric_responses")
    batch = relationship("AssessmentBatch", back_populates="psychometric_responses")
    question = relationship("PsychometricQuestion", back_populates="responses")
    
    __table_args__ = (
        UniqueConstraint('batch_id', 'student_id', 'question_id', name='uix_batch_student_question_resp'),
    )

class PsychometricResult(Base):
    __tablename__ = "psychometric_results"
    
    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("psychometric_assessments.id", ondelete="CASCADE"), nullable=True, index=True)
    
    # 13 Canonical Trait scores normalized (0-100)
    trait_scores = Column(JSON, default=dict)
    dominant_traits = Column(JSON, default=list)
    development_traits = Column(JSON, default=list)
    behavioural_summary = Column(Text, nullable=True)
    scoring_version = Column(String(50), default="1.0")
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    student = relationship("Student", back_populates="psychometric_results")
    batch = relationship("AssessmentBatch", back_populates="psychometric_results")
    
    __table_args__ = (
        UniqueConstraint('batch_id', 'student_id', name='uix_batch_student_psychometric_result'),
    )

class AIAnalysis(Base):
    __tablename__ = "ai_analyses"
    
    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    analysis_type = Column(String(100), nullable=False) # student_analysis, psychometric, career, skill_gap, report_synthesis
    structured_output = Column(JSON, nullable=False)
    provider = Column(String(50), nullable=True)
    model_used = Column(String(100), nullable=True)
    provider_request_id = Column(String(100), nullable=True)
    provider_model_version = Column(String(100), nullable=True)
    is_reused = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    student = relationship("Student", back_populates="ai_analyses")
    batch = relationship("AssessmentBatch", back_populates="ai_analyses")

def generate_genesis_job_id() -> str:
    today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    short_uuid = uuid.uuid4().hex[:6].upper()
    return f"GEN-JOB-{today_str}-{short_uuid}"

class AIJob(Base):
    __tablename__ = "ai_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(100), default=generate_genesis_job_id, unique=True, nullable=False, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=False, index=True)
    
    provider = Column(String(50), default="gemini")
    model = Column(String(100), nullable=False)
    status = Column(SQLEnum(AIJobStatus), default=AIJobStatus.QUEUED, nullable=False, index=True)
    
    total_students = Column(Integer, default=0)
    completed_students = Column(Integer, default=0)
    failed_students = Column(Integer, default=0)
    processing_students = Column(Integer, default=0)
    remaining_students = Column(Integer, default=0)
    progress_percent = Column(Float, default=0.0)
    
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    batch = relationship("AssessmentBatch", back_populates="ai_jobs")
    college = relationship("College")
    items = relationship("AIJobItem", back_populates="job", cascade="all, delete-orphan")
    executions = relationship("AIExecution", back_populates="job", cascade="all, delete-orphan")

class AIJobItem(Base):
    __tablename__ = "ai_job_items"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("ai_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(SQLEnum(AIJobItemStatus), default=AIJobItemStatus.PENDING, nullable=False, index=True)
    attempt = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    execution_id = Column(Integer, ForeignKey("ai_executions.id", ondelete="SET NULL"), nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    job = relationship("AIJob", back_populates="items")
    student = relationship("Student", back_populates="job_items")
    
    __table_args__ = (
        UniqueConstraint('job_id', 'student_id', name='uix_job_student'),
    )

def generate_genesis_execution_id() -> str:
    today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    short_uuid = uuid.uuid4().hex[:6].upper()
    return f"GEN-EXEC-{today_str}-{short_uuid}"

class AIExecution(Base):
    __tablename__ = "ai_executions"
    
    id = Column(Integer, primary_key=True, index=True)
    genesis_execution_id = Column(String(100), default=generate_genesis_execution_id, unique=True, nullable=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True, index=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=True, index=True)
    job_id = Column(Integer, ForeignKey("ai_jobs.id", ondelete="SET NULL"), nullable=True, index=True)
    
    provider = Column(String(50), default="gemini")
    model = Column(String(100), nullable=False)
    operation = Column(String(100), nullable=False) # "student_analysis", "psychometric_analysis", "skill_gap_analysis", "career_analysis", "report_synthesis", "connection_test"
    status = Column(SQLEnum(AIExecutionStatus), default=AIExecutionStatus.RUNNING, nullable=False, index=True)
    
    attempt = Column(Integer, default=1)
    prompt_version = Column(String(50), default="student_analysis_v2")
    schema_version = Column(String(50), default="student-analysis-v2")
    
    key_slot = Column(String(50), default="primary")
    http_status = Column(Integer, default=200)
    provider_request_id = Column(String(100), nullable=True)
    provider_model_version = Column(String(100), nullable=True)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    latency_ms = Column(Float, default=0.0)
    estimated_usd_cost = Column(Float, default=0.0)
    estimated_inr_cost = Column(Float, default=0.0)
    fallback_used = Column(Boolean, default=False)
    
    error_code = Column(String(100), nullable=True)
    error_message = Column(Text, nullable=True)
    meta_info = Column(JSON, default=dict)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)
    
    batch = relationship("AssessmentBatch", back_populates="ai_executions")
    student = relationship("Student", back_populates="ai_executions")
    job = relationship("AIJob", back_populates="executions")

class SkillGap(Base):
    __tablename__ = "skill_gaps"
    
    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    technical_gaps = Column(JSON, default=list)
    aptitude_gaps = Column(JSON, default=list)
    verbal_gaps = Column(JSON, default=list)
    behavioural_gaps = Column(JSON, default=list)
    recommended_skills = Column(JSON, default=list)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    student = relationship("Student", back_populates="skill_gaps")
    batch = relationship("AssessmentBatch", back_populates="skill_gaps")

class CareerAnalysis(Base):
    __tablename__ = "career_analyses"
    
    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="CASCADE"), nullable=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    primary_career_domains = Column(JSON, default=list)
    recommended_target_roles = Column(JSON, default=list)
    emerging_specializations = Column(JSON, default=list)
    five_year_trajectory = Column(JSON, default=dict)
    higher_education = Column(JSON, default=list)
    govt_careers = Column(JSON, default=list)
    score_band = Column(String(20), default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    student = relationship("Student", back_populates="career_analyses")
    batch = relationship("AssessmentBatch", back_populates="career_analyses")

class Resume(Base):
    __tablename__ = "resumes"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    file_path = Column(String(500), nullable=False)
    original_filename = Column(String(255), nullable=False)
    extracted_text = Column(Text, nullable=True)
    uploaded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    student = relationship("Student", back_populates="resumes")
    analyses = relationship("ResumeAnalysis", back_populates="resume", cascade="all, delete-orphan")

class ResumeAnalysis(Base):
    __tablename__ = "resume_analyses"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False)
    target_role = Column(String(150), nullable=False)
    match_score = Column(Float, default=0.0)
    match_level = Column(String(50), default="Moderate")
    analysis_data = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    student = relationship("Student", back_populates="resume_analyses")
    resume = relationship("Resume", back_populates="analyses")

class Report(Base):
    __tablename__ = "reports"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_id = Column(Integer, ForeignKey("assessment_batches.id", ondelete="SET NULL"), nullable=True, index=True)
    report_version = Column(Integer, default=1)
    status = Column(SQLEnum(ReportStatus), default=ReportStatus.UPLOADED, index=True)
    
    pdf_path = Column(String(500), nullable=True)
    report_data = Column(JSON, nullable=True)
    
    generated_at = Column(DateTime, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    published_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    student = relationship("Student", back_populates="reports")
    college = relationship("College", back_populates="reports")
    batch = relationship("AssessmentBatch", back_populates="reports")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    role = Column(String(50), nullable=True)
    action = Column(String(100), nullable=False, index=True)
    resource = Column(String(100), nullable=True)
    resource_id = Column(String(100), nullable=True)
    details = Column(JSON, nullable=True)
    ip_address = Column(String(100), nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

class CareerRole(Base):
    __tablename__ = "career_roles"
    
    id = Column(Integer, primary_key=True, index=True)
    role_code = Column(String(100), unique=True, index=True, nullable=False) # e.g. ROLE_DATA_ANALYST
    title = Column(String(200), index=True, nullable=False) # e.g. Data Analyst
    domain = Column(String(100), index=True, nullable=False) # e.g. Data & Analytics
    description = Column(Text, nullable=False)
    
    required_skills = Column(JSON, default=list) # ["SQL", "Python", "Excel"]
    preferred_skills = Column(JSON, default=list) # ["Power BI", "Tableau", "Statistics"]
    technical_skills = Column(JSON, default=list)
    soft_skills = Column(JSON, default=list)
    
    aptitude_relevance = Column(String(50), default="High") # High, Medium, Low
    communication_relevance = Column(String(50), default="Medium")
    psychometric_traits = Column(JSON, default=list) # ["Analytical Thinking", "Problem Solving"]
    education_relevance = Column(String(150), default="B.E./B.Tech in CSE/IT/ECE/Data Science or MCA/BCA/B.Sc")
    is_entry_level = Column(Boolean, default=True)
    related_roles = Column(JSON, default=list) # ["Business Analyst", "BI Developer"]
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
