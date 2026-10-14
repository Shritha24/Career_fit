import pytest
from backend.app.config.database import SessionLocal, Base, engine
from backend.app.services.seed_data import seed_database

@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    seed_database(force=True)

@pytest.fixture(scope="function")
def db_session():
    db = SessionLocal()
    yield db
    db.close()

