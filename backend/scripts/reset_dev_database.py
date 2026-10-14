"""
Genesis Student Career Intelligence Platform
Development Database Reset & Re-seed Utility
"""

import sys
from backend.app.config.settings import settings
from backend.app.config.database import Base, engine, SessionLocal
from backend.app.services.seed_data import seed_database


def reset_development_database():
    print("=" * 70)
    print(" GENESIS PLATFORM — DATABASE RESET & SEED UTILITY")
    print("=" * 70)

    if settings.ENVIRONMENT == "production":
        print("\n[CRITICAL ERROR] Database reset is strictly prohibited in PRODUCTION environment!")
        print("Set ENVIRONMENT=development in your .env file if you intend to run this in development.")
        print("=" * 70)
        sys.exit(1)

    print(f"Target Environment : {settings.ENVIRONMENT}")
    print(f"Database URL       : {settings.DATABASE_URL}")

    print("\n1. Dropping existing tables...")
    Base.metadata.drop_all(bind=engine)
    print("   [OK] Tables dropped.")

    print("\n2. Recreating database schema...")
    Base.metadata.create_all(bind=engine)
    print("   [OK] Schema created.")

    print("\n3. Seeding base platform dataset...")
    db = SessionLocal()
    try:
        seed_database(db)
        print("   [OK] Database seeded successfully.")
    except Exception as e:
        print(f"   [FAILED] Seeding error: {e}")
        db.rollback()
        raise e
    finally:
        db.close()

    print("\n[RESET COMPLETE] Database is fresh and ready for development/testing.")
    print("=" * 70)


if __name__ == "__main__":
    reset_development_database()
