from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date
from models import User, DailyMessageCount, GlobalLimits

# Constants
MAX_USERS_PER_IP = 3
MAX_TOTAL_USERS = 100
MAX_MESSAGES_PER_DAY = 100
MAX_TOTAL_RECORDINGS = 100

def check_ip_user_limit(db: Session, ip_address: str) -> bool:
    """Check if an IP address has reached its user creation limit"""
    count = db.query(func.count(User.id)).filter(User.registration_ip == ip_address).scalar()
    return count < MAX_USERS_PER_IP

def check_total_user_limit(db: Session) -> bool:
    """Check if total user limit has been reached"""
    count = db.query(func.count(User.id)).scalar()
    return count < MAX_TOTAL_USERS

def check_daily_message_limit(db: Session, user_id: int) -> bool:
    """Check if a user has reached their daily message limit"""
    today = date.today()
    
    # Get or create today's count
    daily_count = db.query(DailyMessageCount).filter(
        DailyMessageCount.user_id == user_id,
        DailyMessageCount.date == today
    ).first()
    
    if not daily_count:
        return True  # No messages sent today yet
    
    return daily_count.count < MAX_MESSAGES_PER_DAY

def increment_daily_message_count(db: Session, user_id: int) -> bool:
    """Increment the daily message count for a user"""
    today = date.today()
    
    daily_count = db.query(DailyMessageCount).filter(
        DailyMessageCount.user_id == user_id,
        DailyMessageCount.date == today
    ).first()
    
    if not daily_count:
        daily_count = DailyMessageCount(user_id=user_id, date=today, count=1)
        db.add(daily_count)
    else:
        if daily_count.count >= MAX_MESSAGES_PER_DAY:
            return False
        daily_count.count += 1
    
    db.commit()
    return True

def check_recording_limit(db: Session) -> bool:
    """Check if total recording limit has been reached"""
    limits = db.query(GlobalLimits).first()
    if not limits:
        limits = GlobalLimits()
        db.add(limits)
        db.commit()
    
    return limits.total_recordings < MAX_TOTAL_RECORDINGS

def increment_recording_count(db: Session) -> bool:
    """Increment the total recording count"""
    limits = db.query(GlobalLimits).first()
    if not limits:
        limits = GlobalLimits(total_recordings=1)
        db.add(limits)
    else:
        if limits.total_recordings >= MAX_TOTAL_RECORDINGS:
            return False
        limits.total_recordings += 1
    
    db.commit()
    return True