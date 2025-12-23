import pytest

# Use fixtures from conftest.py - they will set up the test database


def test_websocket_connection(client, logged_in_user):
    """Test WebSocket connection with valid session"""
    with client.websocket_connect(f"/ws/{logged_in_user}") as websocket:
        data = websocket.receive_json()
        assert data["type"] == "connection"
        assert "user_id" in data
        assert "username" in data


def test_websocket_invalid_session(client):
    """Test WebSocket connection with invalid session"""
    with pytest.raises(Exception):
        with client.websocket_connect("/ws/invalid_token") as websocket:
            # Should close immediately with error
            websocket.receive_json()


def test_websocket_ping_pong(client, logged_in_user):
    """Test WebSocket ping/pong"""
    with client.websocket_connect(f"/ws/{logged_in_user}") as websocket:
        # Receive connection message
        websocket.receive_json()
        
        # Send ping
        websocket.send_json({"type": "ping"})
        
        # Receive pong
        data = websocket.receive_json()
        assert data["type"] == "pong"


def test_websocket_disconnect(client, logged_in_user):
    """Test WebSocket disconnection"""
    with client.websocket_connect(f"/ws/{logged_in_user}") as websocket:
        # Receive connection message
        websocket.receive_json()
        
        # Disconnect
        websocket.close()

