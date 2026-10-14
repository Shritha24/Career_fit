import sqlite3
from pathlib import Path

DB_PATH = Path("database.db")

def migrate():
    if not DB_PATH.exists():
        print("database.db does not exist yet. It will be created on start.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Table columns to ensure exist
    migrations = [
        # assessment_batches
        ("assessment_batches", "psychometric_file_path", "VARCHAR(500)"),
        ("assessment_batches", "psychometric_assessment_id", "INTEGER"),
        
        # psychometric_assessments
        ("psychometric_assessments", "college_id", "INTEGER"),
        ("psychometric_assessments", "batch_id", "INTEGER"),
        
        # psychometric_questions
        ("psychometric_questions", "batch_id", "INTEGER"),
        ("psychometric_questions", "question_number", "INTEGER"),
        ("psychometric_questions", "reverse_scored", "BOOLEAN DEFAULT 0"),
        
        # psychometric_responses
        ("psychometric_responses", "college_id", "INTEGER"),
        ("psychometric_responses", "batch_id", "INTEGER"),
        ("psychometric_responses", "assessment_id", "INTEGER"),
        ("psychometric_responses", "source_row", "INTEGER"),
        ("psychometric_responses", "source_file", "VARCHAR(255)"),
        
        # psychometric_results
        ("psychometric_results", "college_id", "INTEGER"),
        ("psychometric_results", "batch_id", "INTEGER"),
        ("psychometric_results", "assessment_id", "INTEGER"),
        ("psychometric_results", "scoring_version", "VARCHAR(50) DEFAULT '1.0'"),
        ("psychometric_results", "updated_at", "DATETIME"),
        
        # ai_analyses
        ("ai_analyses", "college_id", "INTEGER"),
        ("ai_analyses", "batch_id", "INTEGER"),
        
        # skill_gaps
        ("skill_gaps", "college_id", "INTEGER"),
        ("skill_gaps", "batch_id", "INTEGER"),
        
        # career_analyses
        ("career_analyses", "college_id", "INTEGER"),
        ("career_analyses", "batch_id", "INTEGER"),
    ]

    for table, col, col_type in migrations:
        try:
            # Check if column exists in table
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [info[1] for info in cursor.fetchall()]
            if columns and col not in columns:
                print(f"Adding column '{col}' to table '{table}'...")
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}")
                conn.commit()
                print(f"Successfully added '{col}' to '{table}'.")
        except Exception as e:
            print(f"Error checking/adding {col} in {table}: {e}")

    conn.close()
    print("Database schema migration completed successfully!")

if __name__ == "__main__":
    migrate()
