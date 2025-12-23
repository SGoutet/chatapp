import pytest
from fastapi import status


def test_register_new_user(client, sample_user_data):
    """Test registering a new user"""
    response = client.post("/api/auth/register", json=sample_user_data)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["username"] == sample_user_data["username"]
    assert "id" in data
    assert "created_at" in data


def test_register_duplicate_username(client, registered_user):
    """Test that registering with duplicate username fails"""
    response = client.post("/api/auth/register", json={
        "username": registered_user["username"],
        "password": "different_password"
    })
    assert response.status_code == status.HTTP_400_BAD_REQUEST


def test_login_success(client, registered_user, sample_user_data):
    """Test successful login"""
    response = client.post("/api/auth/login", json=sample_user_data)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "session_token" in data
    assert "expires_at" in data


def test_login_wrong_password(client, registered_user):
    """Test login with wrong password"""
    response = client.post("/api/auth/login", json={
        "username": registered_user["username"],
        "password": "wrong_password"
    })
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_login_nonexistent_user(client):
    """Test login with nonexistent user"""
    response = client.post("/api/auth/login", json={
        "username": "nonexistent",
        "password": "password123"
    })
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_get_current_user(client, logged_in_user):
    """Test getting current user info"""
    response = client.get(
        "/api/users/me",
        headers={"session_token": logged_in_user}
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "id" in data
    assert "username" in data


def test_get_current_user_invalid_token(client):
    """Test getting current user with invalid token"""
    response = client.get(
        "/api/users/me",
        headers={"session_token": "invalid_token"}
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_logout(client, logged_in_user):
    """Test logout"""
    response = client.post(
        "/api/auth/logout",
        headers={"session_token": logged_in_user}
    )
    assert response.status_code == status.HTTP_200_OK
    
    # Verify session is invalidated
    response = client.get(
        "/api/users/me",
        headers={"session_token": logged_in_user}
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_reset_password(client, logged_in_user, sample_user_data):
    """Test password reset"""
    response = client.post(
        "/api/auth/reset-password",
        json={
            "old_password": sample_user_data["password"],
            "new_password": "newpassword123"
        },
        headers={"session_token": logged_in_user}
    )
    assert response.status_code == status.HTTP_200_OK
    
    # Verify old password no longer works
    response = client.post("/api/auth/login", json={
        "username": sample_user_data["username"],
        "password": sample_user_data["password"]
    })
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    # Verify new password works
    response = client.post("/api/auth/login", json={
        "username": sample_user_data["username"],
        "password": "newpassword123"
    })
    assert response.status_code == status.HTTP_200_OK

