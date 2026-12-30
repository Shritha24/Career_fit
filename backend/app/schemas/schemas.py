from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from backend.app.models.models import UserRole, AssessmentCategory, ReportStatus

# ----------------- Base / Response Wrapper -----------------
class APIResponse(BaseModel):
    success: bool = True
    message: str = "Operation successful"
    data: Optional[Any] = None
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None

# ----------------- Auth Schemas -----------------
class LoginRequest(BaseModel):
    username_or_email: Optional[str] = None
    username: Optional[str] = None
    email: Optional[str] = None
    password: str

    def get_identifier(self) -> str:
        return (self.username_or_email or self.username or self.email or "").strip()

class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8)
    confirm_password: str = Field(..., min_length=8)

class PasswordResetResponse(BaseModel):
    temporary_password: str
    must_change_password: bool = True
    user_id: int
    username: str
    message: str = "Password reset successfully. Please provide this temporary password to the user."

class TPOUpdateRequest(BaseModel):
    tpo_name: Optional[str] = None
    tpo_email: Optional[EmailStr] = None
    tpo_phone: Optional[str] = None
    tpo_username: Optional[str] = None

class AdminCreateRequest(BaseModel):
    """Invite payload for creating a platform administrator.

    The initial password is NOT supplied by the inviter. The system generates a
    compliant temporary password, returns it once in the response, and forces a
    mandatory change on the new admin's first login.
    """
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: Optional[str] = None

class AdminUpdateRequest(BaseModel):
    """Self-service profile edit for a platform administrator.

    Only non-sensitive, self-owned fields may be updated. Password changes go
    through PasswordChangeRequest / POST /auth/change-password so the current
    credential must be verified. The username and role are immutable.
    """
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=50)


class AdminProfileResponse(BaseModel):
    """Admin view model — intentionally excludes any password material."""
    id: int
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    phone: Optional[str] = None
    role: str = "admin"
    is_active: bool = True
    must_change_password: bool = False
    password_changed_at: Optional[datetime] = None
    last_login_at: Optional[datetime] = None
    created_at: datetime


class StudentUpdateRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    department: Optional[str] = None
    branch: Optional[str] = None
    semester: Optional[int] = None
    section: Optional[str] = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: UserRole
    user_id: int
    username: str
    full_name: Optional[str] = None
    college_id: Optional[int] = None
    college_name: Optional[str] = None
    student_id: Optional[int] = None
    student_code: Optional[str] = None
    must_change_password: bool = False

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    email: EmailStr
    username: str
    role: UserRole
    full_name: Optional[str] = None
    phone: Optional[str] = None
    college_id: Optional[int] = None
    student_id: Optional[int] = None
    is_active: bool
    must_change_password: bool = False
    password_changed_at: Optional[datetime] = None
    last_login_at: Optional[datetime] = None
    created_at: datetime

# ----------------- College Schemas -----------------
class CollegeCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    code: str = Field(..., min_length=2, max_length=50, description="Unique College ID e.g. COL001")
    address: Optional[str] = None
    academic_year: str = Field(default="2026-2027")
    
    tpo_name: str = Field(..., min_length=2, max_length=150)
    tpo_email: EmailStr
    tpo_phone: Optional[str] = None
    tpo_username: str = Field(..., min_length=3, max_length=100)
    tpo_initial_password: str = Field(..., min_length=6)

class CollegeUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    academic_year: Optional[str] = None
    tpo_name: Optional[str] = None
    tpo_email: Optional[EmailStr] = None
    tpo_phone: Optional[str] = None

class CollegeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    address: Optional[str] = None
    academic_year: str
    tpo_name: Optional[str] = None
    tpo_email: Optional[str] = None
    tpo_phone: Optional[str] = None
    student_count: Optional[int] = 0
    created_at: datetime

# ----------------- Student Schemas -----------------
class StudentCreate(BaseModel):
    name: str
    usn: str
    email: EmailStr
    phone: Optional[str] = None
    department: str
    branch: Optional[str] = None
    semester: int = 6
    academic_year: str = "2026-2027"

class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    college_id: int
    college_name: Optional[str] = None
    student_code: str
    usn: str
    name: str
    email: str
    phone: Optional[str] = None
    department: str
    branch: Optional[str] = None
    semester: int
    academic_year: str
    created_at: datetime
    has_assessment_data: Optional[bool] = False
    has_psychometric_data: Optional[bool] = False
    has_report: Optional[bool] = False
    report_status: Optional[str] = None

class StudentUploadValidationRow(BaseModel):
    row_number: int
    name: str
    usn: str
    email: str
    phone: Optional[str] = None
    department: str
    branch: Optional[str] = None
    semester: int = 6
    is_valid: bool = True
    errors: List[str] = []

class StudentUploadValidationResult(BaseModel):
    total_rows: int
    valid_rows_count: int
    invalid_rows_count: int
    duplicate_usns: List[str] = []
    rows: List[StudentUploadValidationRow]

# ----------------- Assessment Schemas -----------------
class OptionItem(BaseModel):
    key: str # A, B, C, D
    text: str

class QuestionCreate(BaseModel):
    section: str = "General"
    topic: str
    question_text: str
    options: List[OptionItem]
    correct_answer: str
    marks: float = 1.0
    explanation: Optional[str] = None

class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    assessment_id: int
    section: str
    topic: str
    question_text: str
    options: List[OptionItem]
    marks: float
    # Note: correct_answer is hidden from students during test
    correct_answer: Optional[str] = None
    explanation: Optional[str] = None

class AssessmentCreate(BaseModel):
    title: str
    description: Optional[str] = None
    category: AssessmentCategory
    total_marks: float = 100.0
    duration_minutes: int = 60
    college_id: Optional[int] = None
    questions: Optional[List[QuestionCreate]] = None

class AssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: Optional[str] = None
    category: AssessmentCategory
    total_marks: float
    duration_minutes: int
    college_id: Optional[int] = None
    is_active: bool
    question_count: Optional[int] = 0
    created_at: datetime

class StudentAnswerSubmission(BaseModel):
    question_id: int
    selected_answer: Optional[str] = None # "A", "B", "C", "D" or None

class AssessmentSubmission(BaseModel):
    assessment_id: int
    student_id: int
    answers: List[StudentAnswerSubmission]

class AssessmentResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    assessment_id: int
    assessment_title: Optional[str] = None
    category: Optional[str] = None
    total_questions: int
    correct_count: int
    incorrect_count: int
    unattempted_count: int
    score: float
    max_score: float
    percentage: float
    section_breakdown: Dict[str, Any]
    topic_breakdown: Dict[str, Any]
    created_at: datetime

# ----------------- Psychometric Schemas -----------------
class PsychometricOptionItem(BaseModel):
    key: str # A, B, C, D
    text: str
    traits: Dict[str, int] # e.g. {"Communication": 4, "Leadership": 2}

class PsychometricQuestionCreate(BaseModel):
    scenario: str
    question_text: str
    options: List[PsychometricOptionItem]

class PsychometricQuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scenario: str
    question_text: str
    options: List[Dict[str, Any]]

class PsychometricSubmission(BaseModel):
    student_id: int
    answers: List[Dict[str, Any]] # [{"question_id": 1, "selected_option_key": "A"}]

class PsychometricResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    trait_scores: Dict[str, float]
    dominant_traits: List[str]
    development_traits: List[str]
    behavioural_summary: Optional[str] = None
    created_at: datetime

# ----------------- Resume Analysis Schemas -----------------
class ResumeAnalysisRequest(BaseModel):
    target_role: str = "Software Developer"

class ResumeAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    target_role: str
    match_score: float
    match_level: str
    analysis_data: Dict[str, Any]
    created_at: datetime

# ----------------- Report Schemas -----------------
class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    student_name: Optional[str] = None
    student_code: Optional[str] = None
    usn: Optional[str] = None
    department: Optional[str] = None
    college_id: int
    college_name: Optional[str] = None
    report_version: int
    status: ReportStatus
    has_pdf: bool = False
    generated_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    published_at: Optional[datetime] = None
    created_at: datetime

class ReportStatusUpdate(BaseModel):
    status: ReportStatus

class ZipDownloadRequest(BaseModel):
    report_ids: List[int]

# ----------------- AI Settings Schemas -----------------
class AISettingsOut(BaseModel):
    provider: str = "Gemini"
    model: str
    base_url: str
    primary_key_configured: bool
    fallback_key_configured: bool
    primary_key_masked: str
    fallback_key_masked: str
    is_active: bool
    status_message: str

# ----------------- Analytics Schemas -----------------
class CollegeOverviewAnalytics(BaseModel):
    college_id: int
    college_name: str
    total_students: int
    students_assessed: int
    average_technical_score: float
    average_verbal_score: float
    average_aptitude_score: float
    average_overall_score: float
    top_career_domains: List[Dict[str, Any]]
    common_skill_gaps: List[Dict[str, Any]]
    psychometric_distribution: Dict[str, float]
    department_performance: List[Dict[str, Any]]

# ----------------- AI Job Schemas -----------------
class AIJobCreateRequest(BaseModel):
    batch_id: int
    force_regenerate: bool = False

class AIJobItemOut(BaseModel):
    id: int
    student_id: int
    status: str
    attempt: int
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

class AIJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: str
    college_id: int
    batch_id: int
    provider: str
    model: str
    status: str
    total_students: int
    completed_students: int
    failed_students: int
    processing_students: int
    remaining_students: int
    progress_percent: float
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime

class AIJobProgressOut(BaseModel):
    job_id: str
    status: str
    total: int
    completed: int
    failed: int
    processing: int
    remaining: int
    progress_percent: float
    error_message: Optional[str] = None

class AIProviderDetail(BaseModel):
    configured: bool = False
    model: str = ""
    reachable: Optional[bool] = None
    status: Optional[str] = "NOT_CONFIGURED"
    masked_key: Optional[str] = None
    last_error: Optional[str] = None

class AIProviderStatusOut(BaseModel):
    active_provider: str = "gemini"
    primary_provider: str = "gemini"
    fallback_provider: str = "openai"
    fallback_enabled: bool = True
    gemini: AIProviderDetail
    openai: AIProviderDetail
    nvidia: AIProviderDetail
    providers: Optional[Dict[str, Any]] = None

class AICostSummaryOut(BaseModel):
    total_executions: int = 0
    successful_executions: int = 0
    failed_executions: int = 0
    fallback_executions: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    total_cost_inr: float = 0.0
    average_tokens_per_student: float = 0.0
    average_cost_per_student_usd: float = 0.0
    average_cost_per_student_inr: float = 0.0
    provider_breakdown: Dict[str, Any] = Field(default_factory=dict)


