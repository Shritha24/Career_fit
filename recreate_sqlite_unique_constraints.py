import sqlite3

def fix_table_constraints():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # In SQLite, to change table constraints like UNIQUE(student_id) -> UNIQUE(batch_id, student_id),
    # we copy data to a temp table and recreate.
    tables_to_migrate = [
        "psychometric_results",
        "psychometric_responses",
        "ai_analyses",
        "skill_gaps",
        "career_analyses"
    ]

    for tbl in tables_to_migrate:
        cursor.execute(f"SELECT sql FROM sqlite_master WHERE type='table' AND name='{tbl}'")
        row = cursor.fetchone()
        if not row:
            continue
        sql = row[0]
        # Check if sql contains UNIQUE (student_id) or student_id UNIQUE
        if "UNIQUE (student_id)" in sql or "student_id INTEGER UNIQUE" in sql:
            print(f"Migrating table {tbl} to remove single-column UNIQUE(student_id)...")
            cursor.execute(f"ALTER TABLE {tbl} RENAME TO {tbl}_old")
            
            # Remove UNIQUE constraint from sql
            new_sql = sql.replace("UNIQUE (student_id)", "").replace("student_id INTEGER UNIQUE", "student_id INTEGER")
            cursor.execute(new_sql)
            
            # Copy data back
            cursor.execute(f"PRAGMA table_info({tbl})")
            cols = [c[1] for c in cursor.fetchall()]
            cols_str = ", ".join(cols)
            cursor.execute(f"INSERT INTO {tbl} ({cols_str}) SELECT {cols_str} FROM {tbl}_old")
            cursor.execute(f"DROP TABLE {tbl}_old")
            conn.commit()
            print(f"Successfully migrated {tbl}!")

    conn.close()
    print("Constraint migration complete.")

if __name__ == "__main__":
    fix_table_constraints()
