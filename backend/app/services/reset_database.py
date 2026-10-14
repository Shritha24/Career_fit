import sys
from backend.app.services.seed_data import seed_database

def reset_database():
    """
    Drops all database tables, recreates schema, and seeds clean base data.
    """
    print("Executing complete Genesis database reset and clean re-seed...")
    seed_database(force=True)
    print("Database reset completed successfully.")

if __name__ == "__main__":
    reset_database()
