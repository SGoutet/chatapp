from passlib.context import CryptContext
from datetime import datetime, timedelta, UTC
import secrets
from config import settings

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a password using Argon2"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash"""
    return pwd_context.verify(plain_password, hashed_password)


def generate_session_token() -> str:
    """Generate a random session token"""
    return secrets.token_urlsafe(32)


def get_session_expiry() -> datetime:
    """Get expiry time for a session"""
    return datetime.now(UTC) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

