from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Hugging Face
    HF_API_TOKEN: str
    
    # Database
    DATABASE_URL: str = "sqlite:///./chatapp.db"
    # Legacy SQL Server settings (kept for reference)
    SQL_SERVER_ENABLED: bool = False
    SQL_SERVER_DRIVER: Optional[str] = None
    SQL_SERVER_SERVER: Optional[str] = None
    SQL_SERVER_DATABASE: Optional[str] = None
    SQL_SERVER_USERNAME: Optional[str] = None
    SQL_SERVER_PASSWORD: Optional[str] = None
    SQL_SERVER_TRUSTED_CONNECTION: bool = True
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-this-in-production-use-env-vars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
    
    # CORS
    CORS_ORIGINS: list = ["http://localhost:5173", "http://localhost:3000"]
    
    # Features
    CONTACTS_MESSAGING_ENABLED: bool = False
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"


settings = Settings()

