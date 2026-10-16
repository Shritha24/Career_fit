import sqlite3

conn = sqlite3.connect("database.db")
c = conn.cursor()

tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
print("Tables in database.db:")
for t in sorted(tables):
    count = c.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    print(f"  {t}: {count} rows")

print("\n=== ASSESSMENT BATCHES ===")
cols = [col[1] for col in c.execute("PRAGMA table_info(assessment_batches)").fetchall()]
print("Columns in assessment_batches:", cols)
for row in c.execute("SELECT id, college_id, name, batch_code, is_published, is_answer_key_verified FROM assessment_batches").fetchall():
    print("Batch:", row)

print("\n=== BATCH STUDENT ENROLMENTS ===")
if "batch_students" in tables:
    for row in c.execute("SELECT batch_id, count(*) FROM batch_students GROUP BY batch_id").fetchall():
        print(f"Batch {row[0]}: {row[1]} students enrolled")

print("\n=== QUESTIONS ===")
if "questions" in tables:
    for row in c.execute("SELECT batch_id, count(*), sum(marks) FROM questions GROUP BY batch_id").fetchall():
        print(f"Batch {row[0]}: {row[1]} questions, total marks: {row[2]}")

print("\n=== ASSESSMENT RESULTS ===")
if "assessment_results" in tables:
    for row in c.execute("SELECT batch_id, count(*), min(score), max(score), min(max_score), max(max_score), min(percentage), max(percentage) FROM assessment_results GROUP BY batch_id").fetchall():
        print(f"Batch {row[0]}: {row[1]} results, score: {row[2]}-{row[3]}, max_score: {row[4]}-{row[5]}, pct: {row[6]}-{row[7]}%")

conn.close()
