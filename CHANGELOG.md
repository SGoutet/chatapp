# Changelog

All notable changes to the Chat App project will be documented in this file.

## [2.0.0] - 2024

### Added
- **WebSocket Support**: Real-time bidirectional communication
  - Connection manager for WebSocket handling
  - Real-time message broadcasting
  - Ping/pong keep-alive mechanism
  - Typing indicators support
  - Auto-reconnection on disconnect
  
- **Testing Infrastructure**
  - Pytest setup for backend
  - Vitest setup for frontend
  - Test fixtures and utilities
  - Coverage reporting
  
- **Backend Tests**
  - Authentication tests (register, login, logout, password reset)
  - Message API tests (send, receive, update status)
  - WebSocket tests (connection, messaging)
  
- **Frontend Tests**
  - AuthContext tests
  - WebSocket mocking setup
  
- **Code Quality Tools**
  - Black code formatter (Python)
  - Bandit security linter
  - Flake8 style checker
  - Automated scripts for checks
  
- **Documentation**
  - Testing guides (backend and frontend)
  - Updates summary
  - Changelog

### Changed
- Frontend: Real-time message updates without refresh
- Backend: Message sending now broadcasts via WebSocket
- UI: Added connection status indicator

### Security
- Enhanced security scanning with Bandit
- Automated security checks in test suite

## [1.0.0] - 2024

### Added
- User authentication with Argon2 password hashing
- Session management
- Password reset functionality
- RESTful API with FastAPI
- SQL Server database integration
- React frontend with Material-UI
- Multi-contact messaging
- Message status management (read, unread, todo, done)
- Real-time UI updates

### Security
- Argon2 password hashing
- Session-based authentication
- CORS protection
- SQL injection prevention
- Input validation

### Documentation
- README
- Setup guide
- Quick start guide
- Project summary
- Implementation notes

