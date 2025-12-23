from fastapi import FastAPI, Depends, HTTPException, status, Header, WebSocket, WebSocketDisconnect, UploadFile, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from typing import List, Optional
from contextlib import asynccontextmanager
from datetime import datetime, UTC
import json
import logging
import os
import shutil

import httpx

from config import settings
from database import get_db, init_db
from auth import verify_password
from websocket_manager import manager
from crud import (
    create_user, get_user_by_id, get_user_by_username, authenticate_user,
    create_session, get_session, delete_session,
    create_message, get_message_by_id, get_messages_between_users,
    update_message_status, delete_message, get_conversation_partners, get_all_users,
    update_user_password, create_contact, get_user_contacts, delete_contact,
    get_non_contact_users, get_alex_user
)
from schemas import (
    UserCreate, UserLogin, UserResponse, SessionResponse,
    MessageCreate, MessageUpdate, MessageResponse,
    PasswordReset, ConversationPartner, ContactCreate,
    ContactResponse
)
from models import MessageStatus, Message
from agents.alex_agent import get_alex_agent

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_db()
    yield
    # Shutdown


app = FastAPI(
    title="Chat App API",
    description="A complete chat application with authentication and messaging",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, use settings.CORS_ORIGINS instead
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"]
)

# Mount the pictures directory
app.mount("/pictures", StaticFiles(directory="pictures"), name="pictures")

# Dependency to get current user from session
def get_current_user(
    session_token: str = Header(..., alias="session_token"),
    db: Session = Depends(get_db)
):
    """Get current user from session token"""
    db_session = get_session(db, session_token)
    if not db_session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session"
        )
    
    user = get_user_by_id(db, db_session.user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    return user

# Custom handler for recordings
@app.get("/recordings/{filename}")
async def get_recording(
    filename: str,
    user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Secure endpoint for accessing voice recordings"""
    # Check if the user has access to this recording
    recording_messages = db.query(Message).filter(
        Message.content.contains(f"/recordings/{filename}"),
        (Message.sender_id == user.id) | (Message.recipient_id == user.id)
    ).first()
    
    if not recording_messages:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this recording"
        )
    
    file_path = f"recordings/{filename}"
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recording not found"
        )
    
    return FileResponse(file_path, media_type="audio/webm")


# Import the limits module
from limits import (
    check_ip_user_limit, check_total_user_limit,
    check_daily_message_limit, increment_daily_message_count,
    check_recording_limit, increment_recording_count,
    MAX_MESSAGES_PER_DAY, MAX_TOTAL_RECORDINGS, MAX_TOTAL_USERS, MAX_USERS_PER_IP
)

# Authentication endpoints
@app.post("/api/auth/register", response_model=UserResponse)
def register(
    user: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    x_real_ip: str = Header(None),
    x_forwarded_for: str = Header(None),
    client_host: str = Header(None, alias="Host")
):
    """Register a new user"""
    # Get client IP from various possible headers or fallback to request client host
    client_ip = x_real_ip or x_forwarded_for or request.client.host or "127.0.0.1"
    # Check user limits
    if not check_ip_user_limit(db, client_ip):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum number of users ({MAX_USERS_PER_IP}) reached for this IP address"
        )
    
    if not check_total_user_limit(db):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum number of users ({MAX_TOTAL_USERS}) reached for the system"
        )
    
    # Check if user already exists
    existing_user = get_user_by_username(db, user.username)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    db_user = create_user(db, user, client_ip)
    return db_user


@app.post("/api/auth/login", response_model=SessionResponse)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    """Login and create a session"""
    user = authenticate_user(db, credentials.username, credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    
    session = create_session(db, user.id)
    return session


@app.post("/api/auth/logout")
def logout(
    session_token: str = Header(..., alias="session_token"),
    db: Session = Depends(get_db)
):
    """Logout and invalidate session"""
    delete_session(db, session_token)
    return {"message": "Logged out successfully"}


@app.post("/api/auth/reset-password")
def reset_password(password_reset: PasswordReset, user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Reset user password"""
    # Verify old password
    if not verify_password(password_reset.old_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid old password"
        )
    
    update_user_password(db, user.id, password_reset.new_password)
    return {"message": "Password reset successfully"}


# User endpoints
@app.get("/api/users/me", response_model=UserResponse)
def get_current_user_info(user: UserResponse = Depends(get_current_user)):
    """Get current user information"""
    return user

@app.post("/api/users/profile-picture")
async def upload_profile_picture(
    file: UploadFile,
    user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload a profile picture"""
    # Validate file type
    if not file.content_type.startswith('image/'):
        raise HTTPException(
            status_code=400,
            detail="File must be an image"
        )
    
    # Create a unique filename
    file_ext = file.filename.split('.')[-1].lower()
    if file_ext not in ['jpg', 'jpeg', 'png', 'gif']:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG and GIF files are allowed"
        )
    
    filename = f"user_{user.id}_profile.{file_ext}"
    file_path = f"pictures/{filename}"
    
    try:
        # Ensure pictures directory exists
        os.makedirs("pictures", exist_ok=True)
        
        # Save the file
        contents = await file.read()
        with open(file_path, "wb") as f:
            f.write(contents)
        
        # Update user record
        db_user = get_user_by_id(db, user.id)
        # Delete old profile picture if it exists
        if db_user.profile_picture and os.path.exists(db_user.profile_picture):
            try:
                os.remove(db_user.profile_picture)
            except OSError:
                pass  # Ignore errors when deleting old file
        
        db_user.profile_picture = file_path
        db_user.updated_at = datetime.now(datetime.UTC)
        db.commit()
        db.refresh(db_user)
        
        return {"filename": filename}
    
    except Exception as e:
        # Clean up file if it was created
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass
        raise HTTPException(
            status_code=500,
            detail="Error uploading file"
        )


@app.get("/api/users/all", response_model=List[UserResponse])
def get_all_users_list(user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all users (for contact selection)"""
    users = get_all_users(db, exclude_id=user.id)
    return users


@app.get("/api/users/alex", response_model=UserResponse)
def get_alex_user_info(user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get Alex chatbot user information"""
    alex_user = get_alex_user(db)
    if not alex_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alex chatbot user not found"
        )
    return alex_user


# Feature configuration endpoint
@app.get("/api/config/contacts-messaging-enabled")
def get_contacts_messaging_enabled():
    """Check if contacts messaging feature is enabled"""
    return {"enabled": settings.CONTACTS_MESSAGING_ENABLED}


# Contact endpoints
@app.get("/api/contacts", response_model=List[ContactResponse])
def get_contacts(user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all contacts for the current user"""
    if not settings.CONTACTS_MESSAGING_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Contacts messaging feature is disabled"
        )
    contacts = get_user_contacts(db, user.id)
    result = []
    for contact in contacts:
        contact_user = get_user_by_id(db, contact.contact_id)
        result.append(ContactResponse(
            id=contact.id,
            user_id=contact.user_id,
            contact_id=contact.contact_id,
            contact_username=contact_user.username,
            created_at=contact.created_at
        ))
    return result


@app.post("/api/contacts", response_model=ContactResponse)
def add_contact(contact: ContactCreate, user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Add a new contact"""
    if not settings.CONTACTS_MESSAGING_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Contacts messaging feature is disabled"
        )
    # Check if contact exists
    contact_user = get_user_by_id(db, contact.contact_id)
    if not contact_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact user not found"
        )
    
    if contact.contact_id == user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot add yourself as a contact"
        )
    
    contact_entry = create_contact(db, user.id, contact.contact_id)
    if not contact_entry:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Contact already exists"
        )
    
    return ContactResponse(
        id=contact_entry.id,
        user_id=contact_entry.user_id,
        contact_id=contact_entry.contact_id,
        contact_username=contact_user.username,
        created_at=contact_entry.created_at
    )


@app.delete("/api/contacts/{contact_id}")
def remove_contact(contact_id: int, user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Remove a contact"""
    if not settings.CONTACTS_MESSAGING_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Contacts messaging feature is disabled"
        )
    if delete_contact(db, user.id, contact_id):
        return {"message": "Contact removed successfully"}
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Contact not found"
    )


@app.get("/api/contacts/available", response_model=List[UserResponse])
def get_available_contacts(user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all users that are not contacts yet"""
    if not settings.CONTACTS_MESSAGING_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Contacts messaging feature is disabled"
        )
    users = get_non_contact_users(db, user.id)
    return users


# Conversation endpoints
@app.get("/api/conversations/partners", response_model=List[ConversationPartner])
def get_conversation_partners_list(user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all conversation partners"""
    partners = get_conversation_partners(db, user.id)
    
    # If contacts messaging is disabled, filter out contacts (keep only self and Alex)
    if not settings.CONTACTS_MESSAGING_ENABLED:
        alex_user = get_alex_user(db)
        alex_id = alex_user.id if alex_user else None
        # Filter to only include self and Alex
        filtered_partners = [
            p for p in partners 
            if p.user_id == user.id or (alex_id and p.user_id == alex_id)
        ]
        return filtered_partners
    
    return partners


# Message endpoints
@app.post("/api/messages", response_model=MessageResponse)
async def send_message(message: MessageCreate, user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Send a message to a user"""
    # Check daily message limit
    if not check_daily_message_limit(db, user.id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily message limit ({MAX_MESSAGES_PER_DAY}) reached. Please try again tomorrow."
        )
    # Verify recipient exists
    recipient = get_user_by_id(db, message.recipient_id)
    if not recipient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recipient not found"
        )
    
    # Allow sending messages to self (for personal notes)
    # Allow sending messages to Alex chatbot
    alex_user = get_alex_user(db)
    alex_id = alex_user.id if alex_user else None
    
    # If contacts messaging is disabled, only allow messages to self or Alex
    if not settings.CONTACTS_MESSAGING_ENABLED:
        if message.recipient_id != user.id and message.recipient_id != alex_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Contacts messaging feature is disabled. You can only send messages to yourself (personal notes) or to Alex chatbot."
            )
    
    db_message = create_message(db, message, user.id)
    increment_daily_message_count(db, user.id)
    
    # Enrich response with usernames
    response = MessageResponse.model_validate(db_message)
    response.sender_username = user.username
    response.recipient_username = recipient.username
    
    # Broadcast new message via WebSocket
    message_notification = {
        "type": "new_message",
        "message": {
            "id": response.id,
            "sender_id": response.sender_id,
            "recipient_id": response.recipient_id,
            "content": response.content,
            "status": response.status,
            "created_at": response.created_at.isoformat(),
            "sender_username": response.sender_username,
            "recipient_username": response.recipient_username
        }
    }
    await manager.send_personal_message(message_notification, recipient.id)
    await manager.send_personal_message(message_notification, user.id)
    
    # Check if message is to Alex chatbot (reuse alex_user from earlier check)
    if alex_user and recipient.id == alex_user.id:
        # Get conversation history
        conversation = get_messages_between_users(db, user.id, alex_user.id)
        conversation_history = []
        for msg in conversation[-10:]:  # Last 10 messages
            if msg.sender_id == user.id:
                conversation_history.append({"user": msg.content, "assistant": ""})
            else:
                if conversation_history:
                    conversation_history[-1]["assistant"] = msg.content
        
        # Process message with Alex agent
        try:
            agent = get_alex_agent()
            alex_response = agent.process_message(message.content, conversation_history)
            
            # Create response message from Alex
            alex_message = MessageCreate(
                recipient_id=user.id,
                content=alex_response
            )
            alex_db_message = create_message(db, alex_message, alex_user.id)
            
            # Broadcast Alex's response via WebSocket
            alex_response_notification = {
                "type": "new_message",
                "message": {
                    "id": alex_db_message.id,
                    "sender_id": alex_db_message.sender_id,
                    "recipient_id": alex_db_message.recipient_id,
                    "content": alex_db_message.content,
                    "status": alex_db_message.status,
                    "created_at": alex_db_message.created_at.isoformat(),
                    "sender_username": "Alex",
                    "recipient_username": user.username
                }
            }
            await manager.send_personal_message(alex_response_notification, user.id)
        except Exception as e:
            logging.error(f"Error processing Alex chatbot message: {e}")
            # Send error message to user
            error_message = MessageCreate(
                recipient_id=user.id,
                content="I'm sorry, I encountered an error processing your message. Please try again."
            )
            error_db_message = create_message(db, error_message, alex_user.id)
            error_notification = {
                "type": "new_message",
                "message": {
                    "id": error_db_message.id,
                    "sender_id": error_db_message.sender_id,
                    "recipient_id": error_db_message.recipient_id,
                    "content": error_db_message.content,
                    "status": error_db_message.status,
                    "created_at": error_db_message.created_at.isoformat(),
                    "sender_username": "Alex",
                    "recipient_username": user.username
                }
            }
            await manager.send_personal_message(error_notification, user.id)
    
    return response


@app.get("/api/messages/conversation/{partner_id}", response_model=List[MessageResponse])
def get_conversation(partner_id: int, user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get messages between current user and a partner"""
    messages = get_messages_between_users(db, user.id, partner_id)
    
    # Enrich with usernames
    result = []
    for msg in messages:
        msg_dict = MessageResponse.model_validate(msg)
        msg_dict.sender_username = get_user_by_id(db, msg.sender_id).username
        msg_dict.recipient_username = get_user_by_id(db, msg.recipient_id).username
        result.append(msg_dict)
    
    return result


@app.put("/api/messages/{message_id}/status", response_model=MessageResponse)
def update_message(message_id: int, update: MessageUpdate, user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update message status"""
    message = update_message_status(db, message_id, update.status, user.id)
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found or unauthorized"
        )
    
    response = MessageResponse.model_validate(message)
    response.sender_username = get_user_by_id(db, message.sender_id).username
    response.recipient_username = get_user_by_id(db, message.recipient_id).username
    
    return response


@app.delete("/api/messages/{message_id}")
def delete_message_endpoint(message_id: int, user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete a message (only sender can delete)"""
    success = delete_message(db, message_id, user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found or unauthorized to delete"
        )
    
    return {"message": "Message deleted successfully"}


@app.get("/api/messages", response_model=List[MessageResponse])
def get_user_messages(user = Depends(get_current_user), limit: int = 50, db: Session = Depends(get_db)):
    """Get all messages for current user"""
    # This is a simple implementation - you might want to paginate
    from crud import get_user_messages as get_messages
    messages = get_messages(db, user.id, limit=limit)
    
    result = []
    for msg in messages:
        msg_dict = MessageResponse.model_validate(msg)
        msg_dict.sender_username = get_user_by_id(db, msg.sender_id).username
        msg_dict.recipient_username = get_user_by_id(db, msg.recipient_id).username
        result.append(msg_dict)
    
    return result


# WebSocket endpoints
@app.websocket("/ws/{session_token}")
async def websocket_endpoint(websocket: WebSocket, session_token: str):
    """WebSocket endpoint for real-time messaging"""
    # Authenticate user
    db = next(get_db())
    try:
        db_session = get_session(db, session_token)
        if not db_session:
            await websocket.close(code=1008, reason="Invalid session")
            return
        
        user = get_user_by_id(db, db_session.user_id)
        if not user:
            await websocket.close(code=1008, reason="User not found")
            return
    finally:
        db.close()
    
    # Connect user
    await manager.connect(websocket, user.id)
    
    try:
        # Send user info
        await websocket.send_json({
            "type": "connection",
            "user_id": user.id,
            "username": user.username,
            "message": "Connected successfully"
        })
        
        # Listen for messages
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Handle different message types
            if message_data.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
            elif message_data.get("type") == "typing":
                # Broadcast typing indicator
                await manager.send_personal_message({
                    "type": "typing",
                    "user_id": user.id,
                    "username": user.username
                }, message_data.get("recipient_id"))
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
    except Exception as e:
        logging.error(f"WebSocket error for user {user.id}: {e}")
        await manager.disconnect(websocket)


# Audio recording endpoint
@app.post("/api/messages/recording")
async def upload_recording(
    file: UploadFile,
    user = Depends(get_current_user),
    recipient_id: int = Header(..., convert_underscores=True),
    db: Session = Depends(get_db)
):
    """Upload an audio recording and create a message"""
    if not file.content_type.startswith('audio/'):
        raise HTTPException(
            status_code=400,
            detail="File must be an audio recording"
        )
    
    # Create a unique filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    # Determine file extension based on content type
    extension = "wav" if "wav" in file.content_type else "webm"
    filename = f"voice_{user.id}_{timestamp}.{extension}"
    file_path = f"recordings/{filename}"
    
    try:
        # Check recording limit
        if not check_recording_limit(db):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Maximum number of recordings ({MAX_TOTAL_RECORDINGS}) reached for the system"
            )
        
        # Ensure recordings directory exists
        os.makedirs("recordings", exist_ok=True)
        
        # Save the recording
        contents = await file.read()
        with open(file_path, "wb") as f:
            f.write(contents)
        
        # Create a voice message with audio file reference
        message = MessageCreate(
            recipient_id=recipient_id,
            content=f"🎤 Voice message"  # Generic content, actual audio is in audio_file_path
        )
        db_message = create_message(db, message, user.id)
        
        # Update the message with audio-specific fields
        db_message.audio_file_path = file_path
        db_message.is_voice_message = True
        db.commit()
        db.refresh(db_message)
        increment_daily_message_count(db, user.id)
        increment_recording_count(db)
        
        # Enrich response with usernames for WebSocket
        recipient = get_user_by_id(db, recipient_id)
        response = MessageResponse.model_validate(db_message)
        response.sender_username = user.username
        response.recipient_username = recipient.username
        
        # Broadcast new message via WebSocket
        message_notification = {
            "type": "new_message",
            "message": {
                "id": response.id,
                "sender_id": response.sender_id,
                "recipient_id": response.recipient_id,
                "content": response.content,
                "status": response.status,
                "created_at": response.created_at.isoformat(),
                "sender_username": response.sender_username,
                "recipient_username": response.recipient_username
            }
        }
        await manager.send_personal_message(message_notification, recipient.id)
        
        return response
    
    except Exception as e:
        # Clean up file if it was created
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass
        raise HTTPException(
            status_code=500,
            detail="Error uploading recording"
        )

# Transcription endpoint
@app.post("/api/messages/transcribe")
async def transcribe_recording(
    body: dict,
    user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Transcribe a voice recording using Hugging Face Whisper and save to database"""
    filename = body.get("filename")
    if not filename:
        raise HTTPException(status_code=400, detail="Missing filename in request body")
    
    # Find the message by audio file path
    message = db.query(Message).filter(
        Message.audio_file_path.contains(filename),
        (Message.sender_id == user.id) | (Message.recipient_id == user.id)
    ).first()
    
    if not message:
        raise HTTPException(status_code=403, detail="No access to this recording")
    
    file_path = f"recordings/{filename}"
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Recording not found")

    # Use whisper.py for transcription
    from aimodels.whisper import WhisperTranscriber
    transcriber = WhisperTranscriber.get_instance()
    text = await transcriber.transcribe(file_path)
    
    # Save transcription to database
    message.transcription = text
    message.is_voice_message = True
    message.transcription_confidence = "auto"  # Could be enhanced with actual confidence
    message.updated_at = datetime.now(UTC)
    
    db.commit()
    db.refresh(message)
    
    return {"text": text, "message_id": message.id}


@app.post("/api/messages/{message_id}/retranscribe")
async def retranscribe_message(
    message_id: int,
    user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Request a new transcription for a voice message"""
    message = db.query(Message).filter(
        Message.id == message_id,
        Message.is_voice_message == True,
        (Message.sender_id == user.id) | (Message.recipient_id == user.id)
    ).first()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Voice message not found or unauthorized"
        )
    
    if not message.audio_file_path or not os.path.exists(message.audio_file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audio file not found"
        )

    # Use whisper.py for re-transcription
    from aimodels.whisper import WhisperTranscriber
    transcriber = WhisperTranscriber.get_instance()
    text = await transcriber.transcribe(message.audio_file_path)
    
    # Update transcription in database
    message.transcription = text
    message.transcription_confidence = "manual_request"
    message.updated_at = datetime.now(UTC)
    
    db.commit()
    db.refresh(message)
    
    return {"text": text, "message_id": message.id, "status": "retranscribed"}

# Health check
@app.get("/api/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

