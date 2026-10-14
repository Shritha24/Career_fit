import logging
import os
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.config.settings import settings
from backend.app.config.database import Base, engine
from backend.app.services.seed_data import seed_database
from backend.app.routes import (
    auth_router, admin_router, college_router, batch_router, student_router,
    assessment_router, psychometric_router, ai_router,
    resume_router, report_router, analytics_router
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("student_career_intelligence")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Ensure directories exist and initialize database & demo seed data
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(Path(settings.UPLOAD_DIR) / "resumes", exist_ok=True)
    os.makedirs(Path(settings.UPLOAD_DIR) / "reports", exist_ok=True)
    os.makedirs(Path(settings.UPLOAD_DIR) / "question_papers", exist_ok=True)
    os.makedirs(Path(settings.UPLOAD_DIR) / "answer_keys", exist_ok=True)
    os.makedirs(Path(settings.UPLOAD_DIR) / "student_responses", exist_ok=True)
    
    logger.info("Initializing database tables and seed dataset...")
    seed_database()
    
    from backend.app.services.ai_job_service import AIJobService
    AIJobService.recover_stale_jobs()
    
    logger.info("System ready.")
    yield
    logger.info("Shutting down Student Career Intelligence Platform backend.")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description="AI-Based Student Assessment, Psychometric Analysis & Career Intelligence Platform API",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom Error Handling for Consistent JSON Responses
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.detail if isinstance(exc.detail, str) else "Request failed",
            "detail": exc.detail,
            "error_code": f"HTTP_{exc.status_code}",
            "details": exc.detail if isinstance(exc.detail, dict) else {}
        }
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled server error: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": "An internal server error occurred. Please try again later.",
            "error_code": "INTERNAL_SERVER_ERROR",
            "details": {"error": str(exc)}
        }
    )

# Static Files for Uploads
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Mount Routers under API_V1_STR (/api/v1)
api_prefix = settings.API_V1_STR
app.include_router(auth_router, prefix=api_prefix)
app.include_router(admin_router, prefix=api_prefix)
app.include_router(college_router, prefix=api_prefix)
app.include_router(batch_router, prefix=api_prefix)
app.include_router(student_router, prefix=api_prefix)
app.include_router(assessment_router, prefix=api_prefix)
app.include_router(psychometric_router, prefix=api_prefix)
app.include_router(ai_router, prefix=api_prefix)
app.include_router(resume_router, prefix=api_prefix)
app.include_router(report_router, prefix=api_prefix)
app.include_router(analytics_router, prefix=api_prefix)

@app.get("/api/health")
@app.get("/api/v1/health")
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.PROJECT_VERSION
    }

@app.get("/")
def root():
    return {
        "service": settings.PROJECT_NAME,
        "version": settings.PROJECT_VERSION,
        "api_docs": "/docs",
        "status": "active"
    }
