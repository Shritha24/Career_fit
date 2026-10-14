import os
import shutil
import sqlite3
import datetime
from backend.app.config.settings import settings

def main():
    print("=== DATABASE INSPECTION & BACKUP ===")
    db_url = settings.DATABASE_URL
    print(f"DATABASE_URL: {db_url}")
    
    # SQLite file path
    db_file = db_url.replace("sqlite:///", "").replace("sqlite://", "")
    print(f"Database File: {db_file} (Absolute: {os.path.abspath(db_file)})")
    
    if not os.path.exists(db_file):
        print("Database file does not exist!")
        return

    # 1. Create Backup
    backup_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backups")
    os.makedirs(backup_dir, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = os.path.join(backup_dir, f"genesis_backup_{ts}.db")
    shutil.copy2(db_file, backup_file)
    print(f"Created Backup: {backup_file}")
    
    # Verify backup can be opened
    backup_conn = sqlite3.connect(backup_file)
    backup_cur = backup_conn.cursor()
    b_tables = [r[0] for r in backup_cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    print(f"Backup verified! Found {len(b_tables)} tables in backup.")
    backup_conn.close()

    # 2. Inspect active DB
    conn = sqlite3.connect(db_file)
    cur = conn.cursor()
    
    print("\n--- TABLE ROW COUNTS ---")
    for t in b_tables:
        if t.startswith("sqlite_"):
            continue
        count = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t:30s}: {count:5d} rows")
        
    print("\n--- DETECT IDENTITY CONFLICTS ---")
    # Check if any USN has different student names or conflicting details across students
    conflicts = cur.execute("""
        SELECT usn, COUNT(DISTINCT name), GROUP_CONCAT(DISTINCT name)
        FROM students
        GROUP BY usn
        HAVING COUNT(DISTINCT name) > 1
    """).fetchall()
    print(f"Conflicting names in students table by USN: {len(conflicts)}")
    for c in conflicts:
        print(f"  USN: {c[0]} -> Names: {c[1]}")

    # Check BatchStudent snapshots vs Student
    bs_conflicts = cur.execute("""
        SELECT 
            bs.batch_id,
            bs.student_id,
            bs.usn_snapshot,
            bs.name_snapshot,
            s.usn,
            s.name
        FROM batch_students bs
        JOIN students s ON s.id = bs.student_id
        WHERE bs.name_snapshot IS NOT NULL AND bs.name_snapshot != s.name
    """).fetchall()
    print(f"BatchStudent snapshot name != Student name: {len(bs_conflicts)}")
    for c in bs_conflicts:
        print(f"  Batch {c[0]} | Student ID {c[1]}: Snapshot='{c[3]}' (USN={c[2]}) vs Student='{c[5]}' (USN={c[4]})")

    # Check Reports for Abhinav Rao (COL002045) or student 281
    print("\n--- AUDIT STUDENT 281 & USN COL002045 & REPORTS ---")
    rep_cols = [c[1] for c in cur.execute("PRAGMA table_info(reports)").fetchall()]
    print("Reports table columns:", rep_cols)
    target_reports = cur.execute("""
        SELECT r.id, r.batch_id, r.student_id, r.status, r.pdf_path
        FROM reports r
        WHERE r.student_id = 281
    """).fetchall()
    for r in target_reports:
        print(f"  Report ID {r[0]} | Batch {r[1]} | Student ID {r[2]} | Status {r[3]} | Path '{r[4]}'")

    # Check Batches
    print("\n--- ASSESSMENT BATCHES ---")
    batches = cur.execute("SELECT id, college_id, batch_code, name, status, is_published FROM assessment_batches").fetchall()
    for b in batches:
        b_stu_count = cur.execute(f"SELECT COUNT(*) FROM batch_students WHERE batch_id = {b[0]}").fetchone()[0]
        b_rep_count = cur.execute(f"SELECT COUNT(*) FROM reports WHERE batch_id = {b[0]}").fetchone()[0]
        print(f"  Batch {b[0]:2d} | College {b[1]} | Code: {b[2]:20s} | Name: {b[3]:30s} | Status: {b[4]:10s} | Enrolled: {b_stu_count:3d} | Reports: {b_rep_count:3d}")

    conn.close()

if __name__ == "__main__":
    main()
