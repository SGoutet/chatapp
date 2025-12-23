# Chat App Setup Guide

This guide will help you set up the Chat App on your local machine.

## Prerequisites

### Required Software

1. **Python 3.12+**
   - Download from [python.org](https://www.python.org/downloads/)
   - Verify installation: `python --version`

2. **Node.js 18+**
   - Download from [nodejs.org](https://nodejs.org/)
   - Verify installation: `node --version`

3. **SQL Server**
   - Download SQL Server Express (free) from Microsoft
   - Or use SQL Server Developer Edition
   - Install SQL Server Management Studio (SSMS) for database management

4. **ODBC Driver**
   - Install "ODBC Driver 17 for SQL Server" or later
   - Download from Microsoft's ODBC drivers page

## Database Setup

### 1. Create the Database

Option A: Using SQL Server Management Studio (SSMS)
1. Open SSMS and connect to your SQL Server instance
2. Create a new query
3. Run the script in `backend/create_database.sql`

Option B: Using sqlcmd
```bash
sqlcmd -S localhost -E -i backend/create_database.sql
```

### 2. Verify Database

```sql
USE ChatAppDB;
GO
```

The tables will be created automatically when you first run the backend application.

## Backend Setup

### 1. Navigate to Backend Directory

```bash
cd backend
```

### 2. Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
# Install uv if not already installed
# Windows: powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
# macOS/Linux: curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync
```

### 4. Configure Environment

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

**Important:** 
- Get your Hugging Face token from https://huggingface.co/settings/tokens (required for Alex chatbot)
- If using SQL Server authentication instead of Windows authentication, set:
  ```
  SQL_SERVER_ENABLED=true
  SQL_SERVER_TRUSTED_CONNECTION=false
  SQL_SERVER_USERNAME=your_username
  SQL_SERVER_PASSWORD=your_password
  ```

### 5. Run the Backend

```bash
uv run python main.py
```

Or with uvicorn directly:
```bash
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

### 6. Verify Backend

- Open browser: `http://localhost:8000/docs` (Swagger UI)
- Or: `http://localhost:8000/redoc` (ReDoc)

## Frontend Setup

### 1. Navigate to Frontend Directory

Open a new terminal window:
```bash
cd frontend
```

### 2. Install Dependencies

```bash
# Install bun if not already installed
# Visit https://bun.sh/docs/installation

# Install dependencies
bun install
```

### 3. Start Development Server

```bash
bun run dev
```

The frontend will be available at `http://localhost:5173`

## Usage

1. Open your browser and go to `http://localhost:5173`
2. Click on "Register" tab
3. Create a new account
4. You'll be automatically logged in
5. Start chatting!

### Create a Conversation

Since you're the first user:
1. Open another browser window in incognito mode or use a different browser
2. Register a second user
3. You should see each other in the contacts list
4. Click on a contact to start chatting

## Troubleshooting

### Backend Issues

**Database Connection Error:**
- Verify SQL Server is running
- Check your `.env` configuration
- Ensure ODBC Driver is installed
- Test connection with SSMS

**Module Not Found:**
- Run `uv sync` to install dependencies
- Make sure you're using `uv run` to execute Python scripts

**Port Already in Use:**
- Change port in `main.py`: `uvicorn.run(app, host="0.0.0.0", port=8001)`

### Frontend Issues

**Cannot Connect to Backend:**
- Verify backend is running on port 8000
- Check CORS configuration in `backend/config.py`
- Check browser console for errors

**Module Not Found:**
- Delete `node_modules` and `bun.lockb`
- Run `bun install` again

**Port Already in Use:**
- Change port in `frontend/vite.config.ts`

## Production Deployment

For production deployment:

1. Set environment variables securely (use Azure Key Vault, AWS Secrets Manager, etc.)
2. Use a production-grade web server (Nginx, IIS)
3. Enable HTTPS
4. Use environment-specific configurations
5. Set up database backups
6. Monitor logs and errors
7. Use a reverse proxy for API
8. Implement rate limiting
9. Add authentication tokens to requests
10. Use a CDN for frontend assets

## Security Notes

- Never commit `.env` files to version control
- Use strong SECRET_KEY in production
- Implement rate limiting
- Use HTTPS in production
- Regularly update dependencies
- Keep SQL Server patched

## Support

For issues or questions:
1. Check the logs in backend terminal
2. Check browser console for frontend errors
3. Review the README files in backend and frontend directories

