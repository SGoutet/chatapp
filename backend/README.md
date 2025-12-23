# Chat App Backend

A FastAPI backend for the Chat App with SQL Server integration.

## Prerequisites

- Python 3.12+
- SQL Server with ODBC Driver 17 or later
- pip or poetry

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure your database in `.env` file (copy from `.env.example`):
```bash
cp .env.example .env
```

3. Edit `.env` with your SQL Server credentials:
```
SQL_SERVER_SERVER=localhost
SQL_SERVER_DATABASE=ChatAppDB
SQL_SERVER_TRUSTED_CONNECTION=true
```

4. Run the server:
```bash
uv run main.py
```

Or with uvicorn:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Endpoints

### Authentication
- `POST /api/auth/register` - Register a new user
- `POST /api/auth/login` - Login and get session token
- `POST /api/auth/logout` - Logout and invalidate session
- `POST /api/auth/reset-password` - Reset password

### Users
- `GET /api/users/me` - Get current user info
- `GET /api/users/all` - Get all users (for contacts)

### Conversations
- `GET /api/conversations/partners` - Get conversation partners

### Messages
- `POST /api/messages` - Send a message
- `GET /api/messages/conversation/{partner_id}` - Get messages with a partner
- `PUT /api/messages/{message_id}/status` - Update message status
- `GET /api/messages` - Get all user messages

## Database Schema

The app creates the following tables:
- `users` - User accounts with hashed passwords
- `sessions` - User sessions with tokens
- `messages` - Chat messages with status flags

