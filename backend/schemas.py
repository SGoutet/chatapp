from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional
from models import MessageStatus


class UserBase(BaseModel):
    username: str


class UserCreate(UserBase):
    password: str


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(UserBase):
    id: int
    created_at: datetime
    profile_picture: Optional[str] = None
    
    class Config:
        from_attributes = True


class SessionCreate(BaseModel):
    user_id: int
    session_token: str
    expires_at: datetime


class SessionResponse(BaseModel):
    session_token: str
    expires_at: datetime
    
    class Config:
        from_attributes = True


class MessageBase(BaseModel):
    content: str
    recipient_id: int


class MessageCreate(MessageBase):
    pass


class MessageUpdate(BaseModel):
    status: Optional[MessageStatus] = None


class TranscriptionRequest(BaseModel):
    message_id: int


class MessageResponse(BaseModel):
    id: int
    sender_id: int
    recipient_id: int
    content: str
    status: MessageStatus
    created_at: datetime
    updated_at: datetime
    sender_username: Optional[str] = None
    recipient_username: Optional[str] = None
    
    # Audio and transcription fields
    audio_file_path: Optional[str] = None
    transcription: Optional[str] = None
    is_voice_message: bool = False
    transcription_confidence: Optional[str] = None
    
    class Config:
        from_attributes = True


class PasswordReset(BaseModel):
    old_password: str
    new_password: str


class ConversationPartner(BaseModel):
    user_id: int
    username: str
    last_message: Optional[str] = None
    last_message_time: Optional[datetime] = None
    unread_count: int = 0


class ContactCreate(BaseModel):
    contact_id: int


class ContactResponse(BaseModel):
    id: int
    user_id: int
    contact_id: int
    contact_username: str
    created_at: datetime
    
    class Config:
        from_attributes = True

