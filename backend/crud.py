from sqlalchemy.orm import Session
from sqlalchemy import func, or_, and_
from datetime import datetime, date, UTC
from typing import List, Optional, Tuple
import os
import logging
from models import User, Session, Message, Contact, MessageStatus, DailyMessageCount, GlobalLimits
from schemas import UserCreate, SessionCreate, MessageCreate, MessageUpdate, ConversationPartner
from auth import hash_password, verify_password, generate_session_token, get_session_expiry


# User CRUD
def create_user(db: Session, user: UserCreate, ip_address: str) -> User:
    """Create a new user"""
    hashed_password = hash_password(user.password)
    db_user = User(
        username=user.username,
        password_hash=hashed_password,
        registration_ip=ip_address
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    """Get user by ID"""
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """Get user by username"""
    return db.query(User).filter(User.username == username).first()


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    """Authenticate a user"""
    user = get_user_by_username(db, username)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def update_user_password(db: Session, user_id: int, new_password: str) -> User:
    """Update user password"""
    user = get_user_by_id(db, user_id)
    if user:
        user.password_hash = hash_password(new_password)
        user.updated_at = datetime.now(UTC)
        db.commit()
        db.refresh(user)
    return user


def get_alex_user(db: Session) -> Optional[User]:
    """Get the Alex chatbot user"""
    return db.query(User).filter(User.username == "Alex").first()


# Session CRUD
def create_session(db: Session, user_id: int) -> Session:
    """Create a new session"""
    # Invalidate old sessions for this user
    db.query(Session).filter(Session.user_id == user_id).delete()
    
    session_token = generate_session_token()
    expires_at = get_session_expiry()
    
    db_session = Session(
        user_id=user_id,
        session_token=session_token,
        expires_at=expires_at
    )
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session


def get_session(db: Session, session_token: str) -> Optional[Session]:
    """Get session by token"""
    return db.query(Session).filter(Session.session_token == session_token).first()


def delete_session(db: Session, session_token: str):
    """Delete a session"""
    db.query(Session).filter(Session.session_token == session_token).delete()
    db.commit()


def clean_expired_sessions(db: Session):
    """Clean up expired sessions"""
    now = datetime.now(UTC)
    db.query(Session).filter(Session.expires_at < now).delete()
    db.commit()


# Message CRUD
def create_message(db: Session, message: MessageCreate, sender_id: int) -> Message:
    """Create a new message"""
    db_message = Message(
        sender_id=sender_id,
        recipient_id=message.recipient_id,
        content=message.content
    )
    db.add(db_message)
    db.commit()
    db.refresh(db_message)
    return db_message


def get_message_by_id(db: Session, message_id: int) -> Optional[Message]:
    """Get message by ID"""
    return db.query(Message).filter(Message.id == message_id).first()


def get_messages_between_users(db: Session, user1_id: int, user2_id: int, limit: int = 100) -> List[Message]:
    """Get messages between two users"""
    return db.query(Message).filter(
        or_(
            and_(Message.sender_id == user1_id, Message.recipient_id == user2_id),
            and_(Message.sender_id == user2_id, Message.recipient_id == user1_id)
        )
    ).order_by(Message.created_at.desc()).limit(limit).all()


def get_user_messages(db: Session, user_id: int, limit: int = 50) -> List[Message]:
    """Get all messages for a user (sent and received)"""
    return db.query(Message).filter(
        or_(Message.sender_id == user_id, Message.recipient_id == user_id)
    ).order_by(Message.created_at.desc()).limit(limit).all()


def update_message_status(db: Session, message_id: int, status: MessageStatus, user_id: int) -> Optional[Message]:
    """Update message status"""
    message = db.query(Message).filter(Message.id == message_id).first()
    if message and message.recipient_id == user_id:
        message.status = status
        message.updated_at = datetime.now(UTC)
        db.commit()
        db.refresh(message)
        return message
    return None


def delete_message(db: Session, message_id: int, user_id: int) -> bool:
    """Delete a message if user is the sender"""
    message = db.query(Message).filter(Message.id == message_id).first()
    if message and message.sender_id == user_id:
        # Delete associated audio file if exists
        if message.audio_file_path and os.path.exists(message.audio_file_path):
            try:
                os.remove(message.audio_file_path)
            except Exception as e:
                logging.warning(f"Could not delete audio file {message.audio_file_path}: {e}")
        
        db.delete(message)
        db.commit()
        return True
    return False


def get_conversation_partners(db: Session, user_id: int) -> List[ConversationPartner]:
    """Get all conversation partners for a user"""
    # Get all unique partner IDs from sent messages
    sent_rows = db.query(Message.recipient_id).filter(Message.sender_id == user_id).distinct().all()
    sent_ids = [row[0] for row in sent_rows if row[0]]
    
    # Get all unique partner IDs from received messages
    received_rows = db.query(Message.sender_id).filter(Message.recipient_id == user_id).distinct().all()
    received_ids = [row[0] for row in received_rows if row[0]]
    
    # Combine unique IDs
    all_partner_ids = list(set(sent_ids + received_ids))
    
    if not all_partner_ids:
        return []
    
    partners = db.query(User).filter(User.id.in_(all_partner_ids)).all()
    
    result = []
    for partner in partners:
        # Get last message
        last_message = db.query(Message).filter(
            or_(
                and_(Message.sender_id == user_id, Message.recipient_id == partner.id),
                and_(Message.sender_id == partner.id, Message.recipient_id == user_id)
            )
        ).order_by(Message.created_at.desc()).first()
        
        # Get unread count
        unread_count = db.query(func.count(Message.id)).filter(
            Message.sender_id == partner.id,
            Message.recipient_id == user_id,
            Message.status == MessageStatus.UNREAD
        ).scalar() or 0
        
        result.append(ConversationPartner(
            user_id=partner.id,
            username=partner.username,
            last_message=last_message.content if last_message else None,
            last_message_time=last_message.created_at if last_message else None,
            unread_count=unread_count
        ))
    
    return result


def get_all_users(db: Session, exclude_id: Optional[int] = None) -> List[User]:
    """Get all users"""
    query = db.query(User)
    if exclude_id:
        query = query.filter(User.id != exclude_id)
    return query.all()


# Contact CRUD
def create_contact(db: Session, user_id: int, contact_id: int) -> Optional[Contact]:
    """Add a new contact"""
    # Check if contact already exists
    existing = db.query(Contact).filter(
        Contact.user_id == user_id,
        Contact.contact_id == contact_id
    ).first()
    
    if existing:
        return None
        
    contact = Contact(user_id=user_id, contact_id=contact_id)
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


def get_user_contacts(db: Session, user_id: int) -> List[Contact]:
    """Get all contacts for a user"""
    return db.query(Contact).filter(Contact.user_id == user_id).all()


def delete_contact(db: Session, user_id: int, contact_id: int) -> bool:
    """Delete a contact"""
    result = db.query(Contact).filter(
        Contact.user_id == user_id,
        Contact.contact_id == contact_id
    ).delete()
    db.commit()
    return result > 0


def get_non_contact_users(db: Session, user_id: int) -> List[User]:
    """Get all users that are not contacts of the given user"""
    contact_ids = db.query(Contact.contact_id).filter(Contact.user_id == user_id).all()
    contact_ids = [id[0] for id in contact_ids]
    contact_ids.append(user_id)  # Also exclude the user themselves
    
    return db.query(User).filter(User.id.notin_(contact_ids)).all()

