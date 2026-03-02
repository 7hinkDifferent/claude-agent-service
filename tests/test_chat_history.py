"""Tests for chat history endpoint."""

from fastapi.testclient import TestClient

from app.main import app
from app.routes_sessions import active_agent_sessions

client = TestClient(app)


def test_get_chat_history_success() -> None:
    """Test successful chat history retrieval."""
    # Register and login
    client.post("/api/users/register", json={"username": "testuser"})
    login_response = client.post("/api/users/login", json={"username": "testuser"})
    token = login_response.json()["session_token"]

    # Create a session
    session_response = client.post(
        "/api/sessions/create",
        json={"type": "main", "model": "claude-opus-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )
    session_id = session_response.json()["session_id"]

    # Add some mock messages to the session
    active_agent_sessions[session_id]["messages"] = [
        {"role": "user", "content": "Hello", "timestamp": "2026-03-02T10:00:00Z"},
        {"role": "assistant", "content": "Hi there!", "timestamp": "2026-03-02T10:00:01Z"},
        {"role": "user", "content": "How are you?", "timestamp": "2026-03-02T10:00:02Z"},
        {"role": "assistant", "content": "I'm doing well!", "timestamp": "2026-03-02T10:00:03Z"},
    ]
    active_agent_sessions[session_id]["total_tokens"] = 150

    # Get chat history
    response = client.get(
        "/api/chat/history",
        params={"session_id": session_id},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session_id
    assert data["total"] == 4
    assert len(data["messages"]) == 4
    assert data["limit"] == 50
    assert data["offset"] == 0
    assert data["messages"][0]["content"] == "Hello"
    assert data["messages"][1]["content"] == "Hi there!"
    assert data["message_count"] == 4
    assert data["total_tokens"] == 150
    assert "created_at" in data


def test_get_chat_history_with_pagination() -> None:
    """Test chat history with pagination."""
    # Register and login
    client.post("/api/users/register", json={"username": "testuser2"})
    login_response = client.post("/api/users/login", json={"username": "testuser2"})
    token = login_response.json()["session_token"]

    # Create a session
    session_response = client.post(
        "/api/sessions/create",
        json={"type": "main", "model": "claude-opus-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )
    session_id = session_response.json()["session_id"]

    # Add 10 mock messages
    messages = []
    for i in range(10):
        messages.append(
            {
                "role": "user" if i % 2 == 0 else "assistant",
                "content": f"Message {i}",
                "timestamp": f"2026-03-02T10:00:{i:02d}Z",
            }
        )
    active_agent_sessions[session_id]["messages"] = messages

    # Get first 3 messages
    response = client.get(
        "/api/chat/history",
        params={"session_id": session_id, "limit": 3, "offset": 0},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 10
    assert len(data["messages"]) == 3
    assert data["limit"] == 3
    assert data["offset"] == 0
    assert data["messages"][0]["content"] == "Message 0"
    assert data["messages"][2]["content"] == "Message 2"

    # Get next 3 messages
    response = client.get(
        "/api/chat/history",
        params={"session_id": session_id, "limit": 3, "offset": 3},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 10
    assert len(data["messages"]) == 3
    assert data["limit"] == 3
    assert data["offset"] == 3
    assert data["messages"][0]["content"] == "Message 3"
    assert data["messages"][2]["content"] == "Message 5"


def test_get_chat_history_empty() -> None:
    """Test chat history for session with no messages."""
    # Register and login
    client.post("/api/users/register", json={"username": "testuser3"})
    login_response = client.post("/api/users/login", json={"username": "testuser3"})
    token = login_response.json()["session_token"]

    # Create a session
    session_response = client.post(
        "/api/sessions/create",
        json={"type": "main", "model": "claude-opus-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )
    session_id = session_response.json()["session_id"]

    # Get chat history (should be empty)
    response = client.get(
        "/api/chat/history",
        params={"session_id": session_id},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session_id
    assert data["total"] == 0
    assert len(data["messages"]) == 0


def test_get_chat_history_session_not_found() -> None:
    """Test chat history for non-existent session."""
    # Register and login
    client.post("/api/users/register", json={"username": "testuser4"})
    login_response = client.post("/api/users/login", json={"username": "testuser4"})
    token = login_response.json()["session_token"]

    # Try to get history for non-existent session
    response = client.get(
        "/api/chat/history",
        params={"session_id": "nonexistent_session"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_get_chat_history_unauthorized() -> None:
    """Test chat history access by different user."""
    # Register and login first user
    client.post("/api/users/register", json={"username": "user1"})
    login_response1 = client.post("/api/users/login", json={"username": "user1"})
    token1 = login_response1.json()["session_token"]

    # Create a session for user1
    session_response = client.post(
        "/api/sessions/create",
        json={"type": "main", "model": "claude-opus-4-6"},
        headers={"Authorization": f"Bearer {token1}"},
    )
    session_id = session_response.json()["session_id"]

    # Register and login second user
    client.post("/api/users/register", json={"username": "user2"})
    login_response2 = client.post("/api/users/login", json={"username": "user2"})
    token2 = login_response2.json()["session_token"]

    # Try to access user1's session with user2's token
    response = client.get(
        "/api/chat/history",
        params={"session_id": session_id},
        headers={"Authorization": f"Bearer {token2}"},
    )

    assert response.status_code == 403
    assert "not authorized" in response.json()["detail"].lower()


def test_get_chat_history_no_auth() -> None:
    """Test chat history without authentication."""
    response = client.get(
        "/api/chat/history",
        params={"session_id": "some_session"},
    )

    assert response.status_code == 401


def test_get_chat_history_invalid_limit() -> None:
    """Test chat history with invalid limit values."""
    # Register and login
    client.post("/api/users/register", json={"username": "testuser5"})
    login_response = client.post("/api/users/login", json={"username": "testuser5"})
    token = login_response.json()["session_token"]

    # Create a session
    session_response = client.post(
        "/api/sessions/create",
        json={"type": "main", "model": "claude-opus-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )
    session_id = session_response.json()["session_id"]

    # Try with limit = 0 (should fail)
    response = client.get(
        "/api/chat/history",
        params={"session_id": session_id, "limit": 0},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422

    # Try with limit > 500 (should fail)
    response = client.get(
        "/api/chat/history",
        params={"session_id": session_id, "limit": 501},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422

    # Try with negative offset (should fail)
    response = client.get(
        "/api/chat/history",
        params={"session_id": session_id, "offset": -1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422
