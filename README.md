# Chat App

A complete chat application with authentication and messaging features.

## Features

- **User Authentication**
  - User registration with secure password hashing (Argon2)
  - Login with session management
  - Password reset functionality
  - Session tokens stored in database

- **Messaging**
  - Send messages to one or multiple contacts
  - View conversation history
  - Message status management (read, unread, todo, done)
  - **Real-time messaging with WebSockets**

- **Modern Tech Stack**
  - Backend: FastAPI + SQLAlchemy + SQL Server + WebSockets
  - Frontend: React + TypeScript + Material-UI + Vite
  - Security: Argon2 password hashing, session-based auth
  - Testing: Pytest, Vitest, Black, Bandit

## Project Structure

```
chatapp/
├── backend/          # FastAPI backend
│   ├── main.py      # API endpoints
│   ├── models.py    # Database models
│   ├── schemas.py   # Pydantic schemas
│   ├── crud.py      # Database operations
│   ├── auth.py      # Authentication utilities
│   ├── database.py  # Database configuration
│   ├── config.py    # Configuration settings
│   └── requirements.txt
├── frontend/        # React frontend
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   ├── components/
│   │   ├── contexts/
│   │   └── pages/
│   ├── package.json
│   └── vite.config.ts
└── README.md
```

## Prerequisites

### Backend
- Python 3.12+
- uv (Python package manager)
- SQL Server with ODBC Driver 17+ (optional, SQLite by default)

### Frontend
- Bun (JavaScript runtime and package manager)

## Quick Start

### 1. Set up SQL Server

Create a new database for the application:
```sql
CREATE DATABASE ChatAppDB;
```

### 2. Set up Backend

```bash
cd backend

# Install dependencies with uv
uv sync

# Copy and configure .env
# Edit .env with your configuration (HF_API_TOKEN for chatbot, etc.)

# Run the server
uv run python main.py
```

The backend API will be available at `http://localhost:8000`

### 3. Set up Frontend

```bash
cd frontend

# Install dependencies with bun
bun install

# Start development server
bun run dev
```

The frontend will be available at `http://localhost:5173`

## Configuration

### Backend Configuration

Create a `.env` file in the `backend` directory:

```env
# Hugging Face (required for Alex chatbot)
HF_API_TOKEN=your-huggingface-token

# Database (SQLite by default)
DATABASE_URL=sqlite:///./chatapp.db

# Optional: SQL Server Configuration
SQL_SERVER_ENABLED=false
SQL_SERVER_DRIVER=ODBC Driver 17 for SQL Server
SQL_SERVER_SERVER=localhost
SQL_SERVER_DATABASE=ChatAppDB
SQL_SERVER_TRUSTED_CONNECTION=true

# Security
SECRET_KEY=your-secret-key-change-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# CORS
CORS_ORIGINS=http://localhost:5173

# Optional: Weather API (for chatbot)
WEATHER_API_KEY=your-openweathermap-api-key
```

For production, use environment variables or a secure secrets manager.

## Testing and Code Quality

### Backend

Run all quality checks:

```bash
cd backend

# Format code with Black
uv run black .

# Run security linter (Bandit)
uv run bandit -r .

# Run tests with coverage
uv run pytest --cov=. --cov-report=html
```

Or use the provided scripts:

```bash
cd backend/scripts
./all.sh     # Run all checks
./format.sh  # Format code
./lint.sh    # Run linters
./test.sh    # Run tests
```

### Frontend

```bash
cd frontend

# Run tests
bun test

# Run tests with coverage
bun run test:coverage

# Run tests with UI
bun run test:ui
```

See `backend/TESTING.md` and `frontend/TESTING.md` for detailed testing guides.

## Usage

1. Start by registering a new account at the login page
2. Log in with your credentials
3. Start chatting by selecting contacts and sending messages
4. Mark messages as read, todo, or done by clicking the status icon
5. Select multiple contacts to send group messages

## Alex Chatbot

The application includes an AI-powered chatbot named "Alex" that is automatically available to all users. Alex uses Llama 3.1 Instruct model and can:

- Answer questions and engage in conversations
- Execute Python code to solve problems
- Search the web for information
- Provide weather information (requires Weather API key)
- Maintain conversation context

To chat with Alex:
1. Search for "Alex" in the contacts list
2. Add Alex as a contact
3. Start a conversation - Alex will respond automatically

Alex is implemented as a code agent using the `smolagents` library and runs locally. For production deployments, Alex can be run in a Docker container for better isolation.

## API Documentation

When the backend is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Security

- Passwords are hashed using Argon2 algorithm
- Session tokens stored in database with expiration
- CORS configured for frontend origins
- Input validation with Pydantic schemas
- SQL injection protection via SQLAlchemy ORM

## License

MIT

