# Database Migration & Snapshot Isolation Verification

**Date:** 2026-10-09  
**Database:** SQLite / PostgreSQL Compatible (SQLAlchemy ORM)  
**Migration Strategy:** Automatic Schema Evolution (`auto_migrate_db()`)  

---

## 1. Schema Evolution Overview

To achieve complete student isolation across assessment batches while preserving global student identity across colleges, the `batch_students` junction table was extended with 11 snapshot columns:

```sql
ALTER TABLE batch_students ADD COLUMN college_id INTEGER REFERENCES colleges(id) ON DELETE CASCADE;
ALTER TABLE batch_students ADD COLUMN usn_snapshot VARCHAR(100);
ALTER TABLE batch_students ADD COLUMN name_snapshot VARCHAR(255);
ALTER TABLE batch_students ADD COLUMN email_snapshot VARCHAR(255);
ALTER TABLE batch_students ADD COLUMN phone_snapshot VARCHAR(50);
ALTER TABLE batch_students ADD COLUMN department_snapshot VARCHAR(150);
ALTER TABLE batch_students ADD COLUMN branch_snapshot VARCHAR(100);
ALTER TABLE batch_students ADD COLUMN semester_snapshot INTEGER;
ALTER TABLE batch_students ADD COLUMN section_snapshot VARCHAR(50);
ALTER TABLE batch_students ADD COLUMN academic_year_snapshot VARCHAR(50);
ALTER TABLE batch_students ADD COLUMN student_code_snapshot VARCHAR(100);
```

---

## 2. Automatic Migration & Backfill Engine

In `backend/app/config/database.py`, `auto_migrate_db()` handles schema inspection, column creation, index synchronization, and backward-compatible data backfilling:

```python
def auto_migrate_db():
    inspector = inspect(engine)
    if not inspector.has_table("batch_students"):
        return

    cols = {c["name"] for c in inspector.get_columns("batch_students")}
    with engine.begin() as conn:
        for col_name, col_type in missing_snapshot_cols:
            if col_name not in cols:
                conn.execute(text(f"ALTER TABLE batch_students ADD COLUMN {col_name} {col_type}"))

        # Backfill existing records with canonical student data
        conn.execute(text("""
            UPDATE batch_students
            SET 
                usn_snapshot = COALESCE(batch_students.usn_snapshot, (SELECT usn FROM students WHERE students.id = batch_students.student_id)),
                name_snapshot = COALESCE(batch_students.name_snapshot, (SELECT name FROM students WHERE students.id = batch_students.student_id)),
                email_snapshot = COALESCE(batch_students.email_snapshot, (SELECT email FROM students WHERE students.id = batch_students.student_id)),
                phone_snapshot = COALESCE(batch_students.phone_snapshot, (SELECT phone FROM students WHERE students.id = batch_students.student_id)),
                department_snapshot = COALESCE(batch_students.department_snapshot, (SELECT department FROM students WHERE students.id = batch_students.student_id)),
                branch_snapshot = COALESCE(batch_students.branch_snapshot, (SELECT branch FROM students WHERE students.id = batch_students.student_id)),
                semester_snapshot = COALESCE(batch_students.semester_snapshot, (SELECT semester FROM students WHERE students.id = batch_students.student_id)),
                section_snapshot = COALESCE(batch_students.section_snapshot, (SELECT section FROM students WHERE students.id = batch_students.student_id)),
                academic_year_snapshot = COALESCE(batch_students.academic_year_snapshot, (SELECT academic_year FROM students WHERE students.id = batch_students.student_id)),
                student_code_snapshot = COALESCE(batch_students.student_code_snapshot, (SELECT student_code FROM students WHERE students.id = batch_students.student_id)),
                college_id = COALESCE(batch_students.college_id, (SELECT college_id FROM assessment_batches WHERE assessment_batches.id = batch_students.batch_id))
            WHERE usn_snapshot IS NULL OR name_snapshot IS NULL
        """))
```

---

## 3. Verification Test Evidence

The snapshot isolation was verified via `backend/tests/test_batch_snapshot_isolation.py`:

```
backend/tests/test_batch_snapshot_isolation.py::test_batch_snapshot_isolation_two_batch_lifecycle PASSED [100%]
```

### Test Scenario:
1. Student `1SVI23CS099` added to Batch A as `Rahul Sharma A` (CSE, Sem 6, Sec A).
2. Same student `1SVI23CS099` imported into Batch B as `Rahul Sharma B` (ECE, Sem 7, Sec B).
3. Batch A queried: verified it remained `Rahul Sharma A` (CSE, Sem 6, Sec A).
4. Student in Batch B updated to `Rahul Sharma C` (ISE, Sem 8, Sec C).
5. Batch A queried: verified it still remained `Rahul Sharma A` (CSE, Sem 6, Sec A).
6. Exported credentials for Batch A and Batch B: verified independent roster attributes.
7. TPO student directory queried for Batch A vs Batch B: verified batch-scoped accuracy.
