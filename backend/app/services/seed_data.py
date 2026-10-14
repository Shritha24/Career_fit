import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.app.config.database import SessionLocal, Base, engine, auto_migrate_db
from backend.app.config.settings import settings
from backend.app.auth.security import hash_password
from backend.app.models.models import (
    User, UserRole, College, Student, BatchStudent, Assessment, AssessmentCategory,
    AssessmentBatch, BatchStatus
)

def seed_database(force: bool = False):
    """
    Seeds initial clean base records for development and testing.
    DOES NOT create fake completed workflow states, fake reports, or fake scores.
    Everything starts in DRAFT / PENDING state so Operations must execute real pipelines.
    """
    Base.metadata.create_all(bind=engine)
    auto_migrate_db()
    if settings.ENVIRONMENT == "production":
        return
    if force or "--force" in sys.argv or "-f" in sys.argv:
        with engine.begin() as conn:
            if "sqlite" in settings.DATABASE_URL:
                conn.execute(text("PRAGMA foreign_keys = OFF;"))
            for table_name in Base.metadata.tables.keys():
                conn.execute(text(f"DELETE FROM {table_name};"))
            if "sqlite" in settings.DATABASE_URL:
                conn.execute(text("PRAGMA foreign_keys = ON;"))
    db: Session = SessionLocal()
    
    try:
        # Check if already initialized
        admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
        if admin and not (force or "--force" in sys.argv):
            return

        print("Seeding database with clean base dataset (No fake completed states)...")

        # 1. Admin Account & Ops Account
        admin_user = User(
            email="admin@example.com",
            username="admin",
            hashed_password=hash_password("Admin@123"),
            role=UserRole.ADMIN,
            full_name="Platform Operations Administrator",
            is_active=True
        )
        db.add(admin_user)

        ops_user = User(
            email="ops@example.com",
            username="ops",
            hashed_password=hash_password("Ops@123"),
            role=UserRole.ADMIN,
            full_name="Operations Lead",
            is_active=True
        )
        db.add(ops_user)
        db.flush()

        # 2. College 1: Genesis Institute of Technology (COL001)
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

        # 3. College 2: Apex Engineering Academy (COL002) - for Isolation Testing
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

        # 4. Global Assessment Modules
        for cat, title, max_m in [
            (AssessmentCategory.TECHNICAL, "Comprehensive Technical Core Assessment", 50.0),
            (AssessmentCategory.VERBAL, "Verbal Ability & Business Communication", 25.0),
            (AssessmentCategory.APTITUDE, "Quantitative Aptitude & Logical Reasoning", 25.0)
        ]:
            ass = Assessment(
                title=title,
                category=cat,
                total_marks=max_m,
                duration_minutes=45
            )
            db.add(ass)

        # 5. Base Assessment Batches (Strictly DRAFT / Not Processed)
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
        db.flush()

        # 6. 100 Students for College 1 Batch 1 Cohort
        departments = [
            "Computer Science and Engineering",
            "Information Science and Engineering",
            "Artificial Intelligence & Data Science",
            "Electronics and Communication"
        ]
        first_names = [
            "Aarav", "Priya", "Rohan", "Ananya", "Sneha", "Karan", "Aditi", "Rahul", "Pooja", "Vikram",
            "Neha", "Amit", "Divya", "Siddharth", "Ishita", "Varun", "Rhea", "Manish", "Tanvi", "Nikhil"
        ]
        last_names = [
            "Sharma", "Patel", "Iyer", "Verma", "Kulkarni", "Gupta", "Deshmukh", "Nair", "Reddy", "Mehta",
            "Joshi", "Bose", "Saxena", "Choudhury", "Bhat", "Rao", "Menon", "Singh", "Pillai", "Das"
        ]

        common_student_hash = hash_password("Genesis@2026")

        for i in range(1, 101):
            fn = first_names[(i - 1) % len(first_names)]
            ln = last_names[((i - 1) // len(first_names)) % len(last_names)]
            name = f"{fn} {ln}"
            usn = f"1AB23CS{i:03d}"
            email = f"student{i:03d}@example.com"
            dept = departments[(i - 1) % len(departments)]
            st_code = f"COL001-{usn}"

            st = Student(
                college_id=col1.id,
                student_code=st_code,
                usn=usn,
                name=name,
                email=email,
                phone=f"+91 98765 {i:05d}",
                department=dept,
                branch=dept,
                semester=6,
                section="A" if i <= 50 else "B",
                academic_year="2026-2027"
            )
            db.add(st)
            db.flush()

            bs1 = BatchStudent(
                batch_id=batch1.id,
                student_id=st.id,
                status="ACTIVE"
            )
            db.add(bs1)

            st_user = User(
                email=email,
                username=usn.lower(),
                hashed_password=common_student_hash,
                role=UserRole.STUDENT,
                full_name=name,
                college_id=col1.id,
                student_id=st.id,
                must_change_password=True,
                is_active=True
            )
            db.add(st_user)

        # 7. Clean Base Students for College 2 (5 students for isolation)
        demo_students_col2 = [
            ("Devraj Bose", "2AP23CS010", "devraj.bose@example.com", "Computer Science and Engineering", 6),
            ("Meera Nair", "2AP23CS011", "meera.nair@example.com", "Computer Science and Engineering", 6),
            ("Rahul Saxena", "2AP23CS012", "rahul.saxena@example.com", "Computer Science and Engineering", 6),
            ("Tanvi Deshmukh", "2AP23IT004", "tanvi.deshmukh@example.com", "Information Technology", 6),
            ("Vikas Reddy", "2AP23EC019", "vikas.reddy@example.com", "Electronics and Communication", 6),
        ]

        for name, usn, email, dept, sem in demo_students_col2:
            st_code = f"COL002-{usn}"
            st2 = Student(
                college_id=col2.id,
                student_code=st_code,
                usn=usn,
                name=name,
                email=email,
                phone="+91 91234 56790",
                department=dept,
                branch=dept,
                semester=sem,
                section="A",
                academic_year="2026-2027"
            )
            db.add(st2)
            db.flush()

            bs2 = BatchStudent(
                batch_id=batch2.id,
                student_id=st2.id,
                status="ACTIVE"
            )
            db.add(bs2)

            st2_user = User(
                email=email,
                username=usn.lower(),
                hashed_password=common_student_hash,
                role=UserRole.STUDENT,
                full_name=name,
                college_id=col2.id,
                student_id=st2.id,
                must_change_password=True,
                is_active=True
            )
            db.add(st2_user)

        db.commit()
        print("Database successfully initialized with 1 Admin, 1 Ops, 2 Colleges, 2 TPOs, and 100 Batch 1 Students.")
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database(force=True)
