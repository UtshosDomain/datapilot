"""Pytest configuration.

Note: ``app.main`` triggers ``Base.metadata.create_all`` at import time, which
requires a reachable database. We therefore import it lazily inside the
fixtures that need the FastAPI app, so pure-schema / orchestrator tests can
run with ``docker-compose`` down.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.database import Base, get_db


@pytest.fixture(scope="session")
def test_db():
    """Create test database"""
    SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test.db"
    engine = create_engine(
        SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    yield engine


@pytest.fixture
def db(test_db):
    """Database session for tests"""
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_db)
    db = TestingSessionLocal()
    yield db
    db.close()


@pytest.fixture
def client(db):
    """Test client. Imports ``app.main`` lazily so non-API tests don't need DB."""
    from app.main import app  # lazy: triggers Base.metadata.create_all

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    from fastapi.testclient import TestClient

    return TestClient(app)
