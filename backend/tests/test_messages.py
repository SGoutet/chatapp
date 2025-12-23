import pytest
from fastapi import status


@pytest.fixture
def second_user(client, logged_in_user):
    """Create a second user for messaging tests"""
    response = client.post("/api/auth/register", json={
        "username": "user2",
        "password": "password123"
    })
    assert response.status_code == status.HTTP_200_OK
    return response.json()


def test_send_message(client, logged_in_user, second_user):
    """Test sending a message"""
    response = client.post(
        "/api/messages",
        json={
            "recipient_id": second_user["id"],
            "content": "Hello, test message!"
        },
        headers={"session_token": logged_in_user}
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["content"] == "Hello, test message!"
    assert data["recipient_id"] == second_user["id"]
    assert "id" in data
    assert "created_at" in data


def test_send_message_nonexistent_recipient(client, logged_in_user):
    """Test sending a message to nonexistent user"""
    response = client.post(
        "/api/messages",
        json={
            "recipient_id": 99999,
            "content": "Hello!"
        },
        headers={"session_token": logged_in_user}
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_send_message_to_self(client, logged_in_user, registered_user):
    """Test that user cannot send message to self"""
    response = client.post(
        "/api/messages",
        json={
            "recipient_id": registered_user["id"],
            "content": "Hello myself!"
        },
        headers={"session_token": logged_in_user}
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST


def test_get_conversation(client, logged_in_user, second_user):
    """Test getting conversation between users"""
    # Send a message first
    client.post(
        "/api/messages",
        json={
            "recipient_id": second_user["id"],
            "content": "Test message"
        },
        headers={"session_token": logged_in_user}
    )
    
    # Get conversation
    response = client.get(
        f"/api/messages/conversation/{second_user['id']}",
        headers={"session_token": logged_in_user}
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


def test_get_conversation_partners(client, logged_in_user, second_user):
    """Test getting conversation partners"""
    # Send a message first
    client.post(
        "/api/messages",
        json={
            "recipient_id": second_user["id"],
            "content": "Test message"
        },
        headers={"session_token": logged_in_user}
    )
    
    # Get partners
    response = client.get(
        "/api/conversations/partners",
        headers={"session_token": logged_in_user}
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["user_id"] == second_user["id"]


def test_update_message_status(client, logged_in_user, second_user):
    """Test updating message status"""
    # Get the ID of the logged-in user (who will be the recipient)
    current_user_response = client.get(
        "/api/users/me",
        headers={"session_token": logged_in_user}
    )
    recipient_id = current_user_response.json()["id"]
    
    # Log in as second_user to send a message
    login_response = client.post("/api/auth/login", json={
        "username": second_user["username"],
        "password": "password123"
    })
    second_user_token = login_response.json()["session_token"]
    
    # Send message from second_user to logged_in_user
    # (logged_in_user will be the recipient and can update status)
    msg_response = client.post(
        "/api/messages",
        json={
            "recipient_id": recipient_id,
            "content": "Test message"
        },
        headers={"session_token": second_user_token}
    )
    message_id = msg_response.json()["id"]
    
    # Update status as the recipient (logged_in_user)
    response = client.put(
        f"/api/messages/{message_id}/status",
        json={"status": "read"},
        headers={"session_token": logged_in_user}
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "read"


def test_update_message_status_unauthorized(client, logged_in_user, second_user):
    """Test that user cannot update status of message they didn't receive"""
    # Send a message from logged_in_user to second_user
    msg_response = client.post(
        "/api/messages",
        json={
            "recipient_id": second_user["id"],
            "content": "Test message"
        },
        headers={"session_token": logged_in_user}
    )
    message_id = msg_response.json()["id"]
    
    # Try to update status as the sender (should fail)
    response = client.put(
        f"/api/messages/{message_id}/status",
        json={"status": "read"},
        headers={"session_token": logged_in_user}
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND

