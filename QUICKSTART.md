# Quick Start Guide

Get the Chat App running in 5 minutes!

## Prerequisites

- Python 3.12+ installed
- Node.js 18+ installed
- SQL Server running locally

## 1. Database Setup (One-time)

Create the database:
```bash
# Using sqlcmd (or use SQL Server Management Studio)
sqlcmd -S localhost -E -i backend/create_database.sql
```

## 2. Backend Setup

```bash
cd backend

# Create virtual environment (Windows)
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file (copy from README.md)
# Or use these settings for local SQL Server:
echo SQL_SERVER_DRIVER=ODBC Driver 17 for SQL Server > .env
echo SQL_SERVER_SERVER=localhost >> .env
echo SQL_SERVER_DATABASE=ChatAppDB >> .env
echo SQL_SERVER_TRUSTED_CONNECTION=true >> .env
echo SECRET_KEY=dev-secret-key >> .env
echo CORS_ORIGINS=http://localhost:5173 >> .env

# Start backend
python main.py
```

Backend running at: http://localhost:8000

## 3. Frontend Setup

Open a NEW terminal window:

```bash
cd frontend

# Install dependencies
npm install

# Start frontend
npm run dev
```

Frontend running at: http://localhost:5173

## 4. Use the App

1. Open http://localhost:5173 in your browser
2. Click "Register" tab
3. Create an account (e.g., "alice", password: "password123")
4. Open another browser/incognito window
5. Create second account (e.g., "bob", password: "password123")
6. Click on the contact to start chatting!

## That's It! 🎉

You now have a working chat application!

### Need Help?

- Backend API docs: http://localhost:8000/docs
- Detailed setup: See SETUP.md
- Troubleshooting: See SETUP.md

