from backend.app.routes.auth_routes import router as auth_router
from backend.app.routes.admin_routes import router as admin_router
from backend.app.routes.college_routes import router as college_router
from backend.app.routes.batch_routes import router as batch_router
from backend.app.routes.student_routes import router as student_router
from backend.app.routes.assessment_routes import router as assessment_router
from backend.app.routes.psychometric_routes import router as psychometric_router
from backend.app.routes.ai_routes import router as ai_router
from backend.app.routes.resume_routes import router as resume_router
from backend.app.routes.report_routes import router as report_router
from backend.app.routes.analytics_routes import router as analytics_router

__all__ = [
    "auth_router", "admin_router", "college_router", "batch_router", "student_router",
    "assessment_router", "psychometric_router", "ai_router",
    "resume_router", "report_router", "analytics_router"
]
