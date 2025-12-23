import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

# Set TESTING environment variable before importing database module
os.environ["TESTING"] = "true"

from database import Base, get_db, get_engine
from main import app

# Use a file-based SQLite database for testing that can be shared across connections
# SQLite :memory: databases are connection-specific, so we use a file-based one
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

# Initialize the database module's engine with test database
# This ensures WebSocket endpoints use the same database as tests
test_engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# Override the database module's engine and SessionLocal
import database
database.engine = test_engine
database.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

TestingSessionLocal = database.SessionLocal


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database for each test"""
    # Create tables
    Base.metadata.create_all(bind=test_engine)
    
    # Create session
    session = TestingSessionLocal()
    
    yield session
    
    # Cleanup
    session.close()
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with database session dependency override"""
    
    def override_get_db():
        try:
            yield db_session
        finally:
            pass  # Don't close in tests
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture
def sample_user_data():
    """Sample user data for testing"""
    return {
        "username": "testuser",
        "password": "testpassword123"
    }


@pytest.fixture
def registered_user(client, sample_user_data):
    """Register and return a user"""
    response = client.post("/api/auth/register", json=sample_user_data)
    assert response.status_code == 200
    return response.json()


@pytest.fixture
def logged_in_user(client, registered_user):
    """Log in a user and return session token"""
    response = client.post("/api/auth/login", json={
        "username": registered_user["username"],
        "password": "testpassword123"
    })
    assert response.status_code == 200
    return response.json()["session_token"]

