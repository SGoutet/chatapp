import os
from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import settings
import secrets

Base = declarative_base()
metadata = MetaData()

# Check if we're in test mode (when TESTING environment variable is set)
TESTING = os.getenv("TESTING", "false").lower() == "true"

# Initialize engine and SessionLocal lazily to avoid connection issues in tests
engine = None
SessionLocal = None

def get_engine():
    """Get or create the database engine"""
    global engine, SessionLocal
    
    if engine is not None:
        return engine
    
    if TESTING:
        # Use in-memory SQLite for testing
        SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
    else:
        # Use SQLite by default
        SQLALCHEMY_DATABASE_URL = settings.DATABASE_URL

        # If SQL Server is explicitly enabled, use it instead
        if settings.SQL_SERVER_ENABLED:
            if settings.SQL_SERVER_TRUSTED_CONNECTION:
                conn_str = (
                    f"mssql+pyodbc://{settings.SQL_SERVER_SERVER}/"
                    f"{settings.SQL_SERVER_DATABASE}?"
                    f"driver={settings.SQL_SERVER_DRIVER.replace(' ', '+')}&"
                    f"trusted_connection=yes"
                )
            else:
                conn_str = (
                    f"mssql+pyodbc://{settings.SQL_SERVER_USERNAME}:{settings.SQL_SERVER_PASSWORD}@"
                    f"{settings.SQL_SERVER_SERVER}/{settings.SQL_SERVER_DATABASE}?"
                    f"driver={settings.SQL_SERVER_DRIVER.replace(' ', '+')}"
                )
            SQLALCHEMY_DATABASE_URL = conn_str
    
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False} if SQLALCHEMY_DATABASE_URL.startswith("sqlite") else {})
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return engine


def get_db():
    """Dependency for getting database session"""
    # Ensure engine is initialized
    if SessionLocal is None:
        get_engine()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initialize database tables and create Alex chatbot user"""
    get_engine()  # Ensure engine is initialized
    Base.metadata.create_all(bind=engine)
    
    # Create Alex chatbot user if it doesn't exist
    from sqlalchemy.orm import Session
    from models import User
    from auth import hash_password
    
    db = SessionLocal()
    try:
        # Check if Alex user exists
        alex_user = db.query(User).filter(User.username == "Alex").first()
        if not alex_user:
            # Create Alex chatbot user
            # Use a special password hash that can't be used for login
            # (chatbot doesn't need password-based auth)
            alex_password_hash = hash_password("chatbot_internal_only_" + secrets.token_urlsafe(32))
            alex_user = User(
                username="Alex",
                password_hash=alex_password_hash,
                registration_ip="127.0.0.1"  # Internal system user
            )
            db.add(alex_user)
            db.commit()
            db.refresh(alex_user)
            print(f"Created Alex chatbot user with ID: {alex_user.id}")
        else:
            print(f"Alex chatbot user already exists with ID: {alex_user.id}")
    except Exception as e:
        print(f"Error creating Alex user: {e}")
        db.rollback()
    finally:
        db.close()
