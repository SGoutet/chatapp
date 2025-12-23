# Quick Test Guide

Run tests quickly with these commands:

## Backend Tests

### Quick Start
```bash
cd backend
pytest
```

### With Coverage
```bash
cd backend
pytest --cov=. --cov-report=html
open htmlcov/index.html  # View coverage report
```

### Run Specific Tests
```bash
cd backend

# Auth tests only
pytest tests/test_auth.py -v

# Message tests only
pytest tests/test_messages.py -v

# WebSocket tests only
pytest tests/test_websocket.py -v
```

## Frontend Tests

### Quick Start
```bash
cd frontend
npm test
```

### Watch Mode
```bash
cd frontend
npm test -- --watch
```

### With UI
```bash
cd frontend
npm run test:ui
```

## Code Quality

### Format Code
```bash
cd backend
black .
```

### Security Scan
```bash
cd backend
bandit -r .
```

### Run All Checks
```bash
cd backend/scripts
chmod +x *.sh
./all.sh
```

## Expected Results

### Backend Tests
- ✅ All authentication tests pass
- ✅ All message tests pass
- ✅ All WebSocket tests pass
- ✅ Coverage > 90%

### Frontend Tests
- ✅ Auth context tests pass
- ✅ Component rendering works

### Security Scan
- ✅ No high-severity issues
- ⚠️ Low-severity warnings acceptable

## Troubleshooting

### Tests Fail Due to Database
```bash
# Backend uses SQLite for testing
# If issues occur, delete test databases
rm test.db test_ws.db
```

### Import Errors
```bash
# Install dependencies
cd backend
pip install -r requirements.txt

cd frontend
npm install
```

### WebSocket Tests Fail
- Ensure no other instance running
- Check for port conflicts
- Verify WebSocket support

## CI/CD Integration

These commands work in CI/CD pipelines:

```bash
# Backend
pytest --cov=. --cov-report=xml

# Frontend
npm test -- --coverage --reporter=json
```

