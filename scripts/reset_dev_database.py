import os
import sys
import shutil
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.config.settings import settings
from backend.app.config.database import Base, engine, SessionLocal
from backend.app.models.models import (
    User, UserRole, College, Student, Assessment, AssessmentCategory,
    AssessmentBatch, BatchStatus
)
from backend.app.auth.security import hash_password

def safe_reset_development_database(seed_base: bool = True):
    """
    CRITICAL SAFETY CHECK:
    Only allow reset in development or testing environments.
    Production reset is strictly prevented.
    """
    env = os.environ.get("ENVIRONMENT", "development").strip().lower()
    if env == "production":
        print("\n[CRITICAL ERROR] Database reset is strictly prohibited in PRODUCTION environment.")
        print("Set ENVIRONMENT=development in your environment or configuration file to proceed.\n")
        sys.exit(1)

    print(f"\n========================================================")
    print(f" SAFE DEVELOPMENT DATABASE RESET (ENV: {env.upper()})")
    print(f"========================================================")

    # 1. Clean uploaded files if in uploads directory
    uploads_dir = Path(settings.UPLOAD_DIR)
    if uploads_dir.exists():
        for subfolder in ["reports", "batches", "resumes", "question_papers", "answer_keys", "student_responses"]:
            folder_path = uploads_dir / subfolder
            if folder_path.exists():
                for f in folder_path.glob("*.*"):
                    try:
                        f.unlink()
                    except Exception:
                        pass
        print("[OK] Cleaned uploaded temporary files and reports.")

    # 2. Reset database tables
    print("Dropping all database tables...")
    Base.metadata.drop_all(bind=engine)
    print("Creating clean database schema...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # 3. Create Root Operations Administrator
        admin_user = User(
            email="admin@example.com",
            username="admin",
            hashed_password=hash_password("Admin@123"),
            role=UserRole.ADMIN,
            full_name="Operations Administrator",
            is_active=True
        )
        db.add(admin_user)
        db.flush()
        print("[OK] Created Administrator account (username: admin / password: Admin@123)")

        if seed_base:
            print("\nSeeding clean BASE records (NO pre-completed workflow states)...")

            # College 1: Genesis Institute of Technology (COL001)
            col1 = College(
                name="Genesis Institute of Technology",
                code="COL001",
                address="Tech Corridor, Electronic City, Bangalore",
                academic_year="2026-2027",
                tpo_name="Dr. Vikram Sen",
                tpo_email="tpo@example.com",
                tpo_phone="+91 98765 43210"
            )
            db.add(col1)
            db.flush()

            tpo1 = User(
                email="tpo@example.com",
                username="tpo_col001",
                hashed_password=hash_password("Tpo@123"),
                role=UserRole.TPO,
                full_name="Dr. Vikram Sen (TPO)",
                college_id=col1.id,
                is_active=True
            )
            db.add(tpo1)

            # 5 Clean Base Students for College 1
            students_col1 = [
                ("Aarav Sharma", "1AB23CS001", "aarav.sharma@example.com", "Computer Science and Engineering", 6),
                ("Priya Patel", "1AB23CS002", "priya.patel@example.com", "Computer Science and Engineering", 6),
                ("Rohan Iyer", "1AB23IS015", "rohan.iyer@example.com", "Information Science and Engineering", 6),
                ("Ananya Verma", "1AB23EC008", "ananya.verma@example.com", "Electronics and Communication", 6),
                ("Sneha Kulkarni", "1AB23AI022", "sneha.kulkarni@example.com", "Artificial Intelligence & Data Science", 6),
            ]
            for name, usn, email, dept, sem in students_col1:
                st = Student(
                    college_id=col1.id,
                    student_code=f"COL001-{usn}",
                    usn=usn,
                    name=name,
                    email=email,
                    phone="+91 91234 56789",
                    department=dept,
                    branch=dept,
                    semester=sem,
                    academic_year="2026-2027"
                )
                db.add(st)
                db.flush()

                st_user = User(
                    email=email,
                    username=usn.lower(),
                    hashed_password=hash_password(usn),
                    role=UserRole.STUDENT,
                    full_name=name,
                    college_id=col1.id,
                    student_id=st.id,
                    is_active=True
                )
                db.add(st_user)

            # Assessment Batch for College 1 (STRICTLY IN DRAFT STATE — NO FAKE SCORING OR REPORTS)
            batch1 = AssessmentBatch(
                college_id=col1.id,
                batch_code="BATCH-2026-001",
                name="Comprehensive Technical + Verbal + Aptitude Examination",
                assessment_date="2026-09-29",
                assessment_types=["Technical", "Verbal", "Aptitude"],
                status=BatchStatus.DRAFT,
                is_questions_verified=False,
                is_answer_key_verified=False,
                is_scored=False,
                is_ai_analyzed=False,
                is_reports_generated=False,
                is_approved=False,
                is_published=False,
                stats={}
            )
            db.add(batch1)

            # College 2: Apex Engineering Academy (COL002)
            col2 = College(
                name="Apex Engineering Academy",
                code="COL002",
                address="Knowledge Park III, Greater Noida",
                academic_year="2026-2027",
                tpo_name="Prof. Sunita Rao",
                tpo_email="tpo2@example.com",
                tpo_phone="+91 98765 43211"
            )
            db.add(col2)
            db.flush()

            tpo2 = User(
                email="tpo2@example.com",
                username="tpo_col002",
                hashed_password=hash_password("Tpo2@123"),
                role=UserRole.TPO,
                full_name="Prof. Sunita Rao (TPO)",
                college_id=col2.id,
                is_active=True
            )
            db.add(tpo2)

            students_col2 = [
                ("Devraj Bose", "2AP23CS010", "devraj.bose@example.com", "Computer Science and Engineering", 6),
                ("Meera Nair", "2AP23CS011", "meera.nair@example.com", "Computer Science and Engineering", 6),
                ("Rahul Saxena", "2AP23CS012", "rahul.saxena@example.com", "Computer Science and Engineering", 6),
                ("Tanvi Deshmukh", "2AP23IT004", "tanvi.deshmukh@example.com", "Information Technology", 6),
                ("Vikas Reddy", "2AP23EC019", "vikas.reddy@example.com", "Electronics and Communication", 6),
            ]
            for name, usn, email, dept, sem in students_col2:
                st2 = Student(
                    college_id=col2.id,
                    student_code=f"COL002-{usn}",
                    usn=usn,
                    name=name,
                    email=email,
                    phone="+91 91234 56790",
                    department=dept,
                    branch=dept,
                    semester=sem,
                    academic_year="2026-2027"
                )
                db.add(st2)
                db.flush()

                st2_user = User(
                    email=email,
                    username=usn.lower(),
                    hashed_password=hash_password(usn),
                    role=UserRole.STUDENT,
                    full_name=name,
                    college_id=col2.id,
                    student_id=st2.id,
                    is_active=True
                )
                db.add(st2_user)

            batch2 = AssessmentBatch(
                college_id=col2.id,
                batch_code="BATCH-2026-001",
                name="Core Technical & Cognitive Assessment",
                assessment_date="2026-09-29",
                assessment_types=["Technical", "Verbal", "Aptitude"],
                status=BatchStatus.DRAFT,
                is_questions_verified=False,
                is_answer_key_verified=False,
                is_scored=False,
                is_ai_analyzed=False,
                is_reports_generated=False,
                is_approved=False,
                is_published=False,
                stats={}
            )
            db.add(batch2)

            # Global Assessment definition headers
            for cat, title, max_m in [
                (AssessmentCategory.TECHNICAL, "Technical Assessment", 50.0),
                (AssessmentCategory.VERBAL, "Verbal Assessment", 25.0),
                (AssessmentCategory.APTITUDE, "Aptitude Assessment", 25.0)
            ]:
                ass = Assessment(
                    title=title,
                    category=cat,
                    total_marks=max_m,
                    duration_minutes=45
                )
                db.add(ass)

        db.commit()
        print("[OK] Database successfully reset to clean, un-evaluated base state.")
        print("  - Colleges: 2 (COL001, COL002)")
        print("  - Students: 10 (5 per college)")
        print("  - Batches: 2 (both in DRAFT state, 0 evaluations, 0 reports)")
        print("  - Workflow Progress: 0% evaluated, 0% AI analyzed, 0 reports published")
        print("========================================================\n")
    except Exception as e:
        db.rollback()
        print(f"[ERROR] Failed during reset: {e}")
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    seed = True
    if "--empty" in sys.argv:
        seed = False
    safe_reset_development_database(seed_base=seed)
