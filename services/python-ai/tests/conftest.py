import os
import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app

# Create a temporary SQLite database for testing
TEST_DB_PATH = Path(__file__).resolve().parent / "test_findoc.db"
TEST_DATABASE_URL = f"sqlite:///{TEST_DB_PATH}"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    import app.database as db_mod
    import app.agents.nodes as nodes_mod
    import app.agents.workflow as workflow_mod

    orig_db_session = db_mod.SessionLocal
    orig_nodes_session = nodes_mod.SessionLocal
    orig_wf_session = workflow_mod.SessionLocal

    db_mod.SessionLocal = TestingSessionLocal
    nodes_mod.SessionLocal = TestingSessionLocal
    workflow_mod.SessionLocal = TestingSessionLocal

    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)

    db_mod.SessionLocal = orig_db_session
    nodes_mod.SessionLocal = orig_nodes_session
    workflow_mod.SessionLocal = orig_wf_session

    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except Exception:
            pass

@pytest.fixture
def db_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()

@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
