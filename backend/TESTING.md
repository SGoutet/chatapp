# Testing Guide

This document describes how to run tests for the Chat App backend.

## Prerequisites

Install test dependencies:

```bash
pip install -r requirements.txt
```

## Running Tests

### Run All Tests

```bash
pytest
```

### Run with Coverage

```bash
pytest --cov=. --cov-report=html
```

Coverage report will be generated in `htmlcov/index.html`

### Run Specific Test File

```bash
pytest tests/test_auth.py
pytest tests/test_messages.py
pytest tests/test_websocket.py
```

### Run with Verbose Output

```bash
pytest -v
```

### Run Only Failed Tests

```bash
pytest --lf
```

## Test Structure

```
tests/
├── conftest.py          # Shared fixtures
├── test_auth.py         # Authentication tests
├── test_messages.py     # Message API tests
└── test_websocket.py    # WebSocket tests
```

## Test Coverage

- **Authentication**: Registration, login, logout, password reset
- **Messages**: Send, receive, update status, conversations
- **WebSocket**: Connection, messaging, ping/pong

## Writing New Tests

1. Create test file in `tests/` directory
2. Import pytest and use fixtures from `conftest.py`
3. Use descriptive test names starting with `test_`
4. Follow AAA pattern: Arrange, Act, Assert

Example:

```python
def test_feature_name(client, logged_in_user):
    """Test description"""
    # Arrange
    data = {"key": "value"}
    
    # Act
    response = client.post("/api/endpoint", json=data)
    
    # Assert
    assert response.status_code == 200
```

## Continuous Integration

Tests should pass before merging to main branch.

