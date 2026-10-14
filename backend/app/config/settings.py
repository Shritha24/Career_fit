import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    PROJECT_NAME: str = "Student Career Intelligence Platform"
    PROJECT_VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    ENVIRONMENT: str = "development" # "development", "test", "production"
    
    # Security / Auth
    JWT_SECRET: str = "genesis-super-secret-jwt-key-change-in-production-2026"
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Database
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'database.db'}"
    
    # AI Engine Provider Configuration
    # Supported providers: gemini (Primary), openai (Fallback), nvidia (Optional), auto
    AI_PROVIDER: str = "gemini"
    AI_PROVIDER_MODE: str = "staggered"
    AI_FALLBACK_ENABLED: bool = True
    
    # Primary: Gemini Settings
    GEMINI_API_KEY: str = ""
    GEMINI_API_KEY_1: str = ""
    GEMINI_API_KEY_2: str = ""
    GEMINI_API_KEY1: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_API_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta"
    
    # Fallback: OpenAI Settings
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-5-mini"
    OPENAI_API_BASE_URL: str = "https://api.openai.com/v1"
    
    # Optional: NVIDIA Settings
    NVIDIA_API_KEY: str = ""
    NVIDIA_MODEL: str = "meta/llama-3.1-70b-instruct"
    NVIDIA_API_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    
    # AI Concurrency, Rate Limiting & Execution
    AI_MAX_CONCURRENT_REQUESTS: int = 2
    MAX_CONCURRENT_AI_REQUESTS: int = 2
    AI_MAX_RETRIES: int = 1
    AI_REQUEST_TIMEOUT_SECONDS: int = 120
    AI_BATCH_MODE: str = "auto"
    AI_BULK_THRESHOLD: int = 20
    AI_MAX_COMPLETION_TOKENS: int = 4000
    AI_ENABLE_PROMPT_CACHING: bool = True
    
    # Cost & Telemetry Tracking
    AI_COST_TRACKING: bool = True
    AI_TELEMETRY_ENABLED: bool = True
    USD_TO_INR_RATE: float = 85.0
    
    # AI Versioning
    AI_PROMPT_VERSION: str = "student_analysis_v2"
    AI_SCHEMA_VERSION: str = "student-analysis-v2"
    
    # Testing Flags
    RUN_LIVE_AI_TEST: bool = False
    
    # Reports
    REPORT_GENERATION_ENABLED: bool = True
    
    # Storage & Uploads
    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 25
    UPLOAD_MAX_MB: int = 25
    
    # CORS
    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000"
    ]
    CORS_ORIGINS: str = ""

settings = Settings()

# JWT Secret Fallback Mapping
if settings.JWT_SECRET_KEY and (not settings.JWT_SECRET or settings.JWT_SECRET == "genesis-super-secret-jwt-key-change-in-production-2026"):
    settings.JWT_SECRET = settings.JWT_SECRET_KEY

# Production Startup Guard
if settings.ENVIRONMENT == "production":
    if not settings.JWT_SECRET or settings.JWT_SECRET == "genesis-super-secret-jwt-key-change-in-production-2026" or len(settings.JWT_SECRET) < 32:
        raise ValueError("FATAL SECURITY ERROR: Insecure or default JWT_SECRET detected in production! You must set a strong, random JWT_SECRET environment variable (min 32 chars).")
    # In production, remove wildcard from CORS origins if present
    settings.BACKEND_CORS_ORIGINS = [orig for orig in settings.BACKEND_CORS_ORIGINS if orig != "*"]
