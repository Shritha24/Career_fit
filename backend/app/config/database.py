from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.app.config.settings import settings

connect_args = {"check_same_thread": False, "timeout": 30} if "sqlite" in settings.DATABASE_URL else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    echo=False
)

if "sqlite" in settings.DATABASE_URL:
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def auto_migrate_db():
    """Ensures newly added model columns exist in database tables and backfills batch student snapshots."""
    from sqlalchemy import inspect, text
    try:
        inspector = inspect(engine)
        with engine.begin() as conn:
            for table_name, table in Base.metadata.tables.items():
                if inspector.has_table(table_name):
                    existing_cols = {c["name"] for c in inspector.get_columns(table_name)}
                    for col in table.columns:
                        if col.name not in existing_cols:
                            col_type = col.type.compile(engine.dialect)
                            conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col.name} {col_type};"))
            
            # Backfill batch_students snapshots if NULL
            if inspector.has_table("batch_students") and inspector.has_table("students"):
                conn.execute(text("""
                    UPDATE batch_students
                    SET
                        usn_snapshot = COALESCE(usn_snapshot, (SELECT usn FROM students WHERE students.id = batch_students.student_id)),
                        name_snapshot = COALESCE(name_snapshot, (SELECT name FROM students WHERE students.id = batch_students.student_id)),
                        email_snapshot = COALESCE(email_snapshot, (SELECT email FROM students WHERE students.id = batch_students.student_id)),
                        phone_snapshot = COALESCE(phone_snapshot, (SELECT phone FROM students WHERE students.id = batch_students.student_id)),
                        department_snapshot = COALESCE(department_snapshot, (SELECT department FROM students WHERE students.id = batch_students.student_id)),
                        branch_snapshot = COALESCE(branch_snapshot, (SELECT branch FROM students WHERE students.id = batch_students.student_id)),
                        semester_snapshot = COALESCE(semester_snapshot, (SELECT semester FROM students WHERE students.id = batch_students.student_id)),
                        section_snapshot = COALESCE(section_snapshot, (SELECT section FROM students WHERE students.id = batch_students.student_id)),
                        academic_year_snapshot = COALESCE(academic_year_snapshot, (SELECT academic_year FROM students WHERE students.id = batch_students.student_id)),
                        student_code_snapshot = COALESCE(student_code_snapshot, (SELECT student_code FROM students WHERE students.id = batch_students.student_id)),
                        college_id = COALESCE(college_id, (SELECT college_id FROM students WHERE students.id = batch_students.student_id))
                    WHERE usn_snapshot IS NULL OR name_snapshot IS NULL OR department_snapshot IS NULL;
                """))
    except Exception as e:
        pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

