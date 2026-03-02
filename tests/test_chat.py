"""Tests for chat API with SSE streaming."""

import json
from collections.abc import Generator
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routes_sessions import active_agent_sessions
from app.routes_users import active_sessions


@pytest.fixture
def client() -> TestClient:
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def test_user_with_session(client: TestClient) -> Generator[dict[str, str], None, None]:
    """Register user, login, and create a session."""
    username = "testuser_chat"

    # Register
    client.post("/api/users/register", json={"username": username})

    # Login
    response = client.post("/api/users/login", json={"username": username})
    token = response.json()["session_token"]

    # Create session
    session_response = client.post(
        "/api/sessions/create",
        json={"type": "main", "model": "claude-opus-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )
    session_id = session_response.json()["session_id"]

    yield {"username": username, "token": token, "session_id": session_id}

    # Cleanup
    user_dir = Path("users") / username
    if user_dir.exists():
        import shutil

        shutil.rmtree(user_dir)

    # Clear sessions
    active_sessions.clear()
    active_agent_sessions.clear()


@patch("app.routes_chat.get_client")
def test_send_message_success(
    mock_get_client: MagicMock, client: TestClient, test_user_with_session: dict[str, str]
) -> None:
    """Test successful message sending with SSE stream."""
    token = test_user_with_session["token"]
    session_id = test_user_with_session["session_id"]

    # Mock Claude client
    mock_client = MagicMock()
    mock_client.send_message.return_value = {
        "text": "Hello! How can I help you?",
        "model": "claude-opus-4-6",
        "usage": {"input_tokens": 10, "output_tokens": 20, "total_tokens": 30},
        "stop_reason": "end_turn",
    }
    mock_get_client.return_value = mock_client

    # Send message
    response = client.post(
        "/api/chat/send",
        json={"session_id": session_id, "message": "Hello"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/event-stream; charset=utf-8"

    # Parse SSE events
    events = []
    for line in response.text.strip().split("\n\n"):
        if line.startswith("data: "):
            data = json.loads(line[6:])
            events.append(data)

    # Check events
    assert len(events) > 0
    assert events[-1]["type"] == "done"
    assert events[-1]["usage"]["total_tokens"] == 30
    assert events[-1]["model"] == "claude-opus-4-6"

    # Check text events
    text_events = [e for e in events if e["type"] == "text"]
    assert len(text_events) > 0
    full_text = "".join(e["content"] for e in text_events)
    assert full_text == "Hello! How can I help you?"

    # Verify messages were saved to session metadata
    username = test_user_with_session["username"]
    session_metadata = active_agent_sessions[session_id]
    assert len(session_metadata["messages"]) == 2
    assert session_metadata["messages"][0]["role"] == "user"
    assert session_metadata["messages"][0]["content"] == "Hello"
    assert session_metadata["messages"][1]["role"] == "assistant"
    assert session_metadata["messages"][1]["content"] == "Hello! How can I help you?"

    # Verify token usage was updated
    assert session_metadata["token_usage"]["input_tokens"] == 10
    assert session_metadata["token_usage"]["output_tokens"] == 20
    assert session_metadata["token_usage"]["total_tokens"] == 30

    # Verify session file was saved to disk
    session_hash = session_metadata["session_hash"]
    session_file = Path("users") / username / "sessions" / f"{session_hash}.json"
    assert session_file.exists()

    # Verify file contents
    with open(session_file) as f:
        saved_data = json.load(f)
    assert len(saved_data["messages"]) == 2
    assert saved_data["token_usage"]["total_tokens"] == 30


def test_send_message_session_not_found(
    client: TestClient, test_user_with_session: dict[str, str]
) -> None:
    """Test sending message to non-existent session."""
    token = test_user_with_session["token"]

    response = client.post(
        "/api/chat/send",
        json={"session_id": "session_nonexistent", "message": "Hello"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_send_message_unauthorized(
    client: TestClient, test_user_with_session: dict[str, str]
) -> None:
    """Test sending message to another user's session."""
    session_id = test_user_with_session["session_id"]

    # Register another user
    client.post("/api/users/register", json={"username": "otheruser"})
    login_response = client.post("/api/users/login", json={"username": "otheruser"})
    other_token = login_response.json()["session_token"]

    # Try to send message with different user
    response = client.post(
        "/api/chat/send",
        json={"session_id": session_id, "message": "Hello"},
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert response.status_code == 403
    assert "not authorized" in response.json()["detail"].lower()

    # Cleanup other user
    other_user_dir = Path("users") / "otheruser"
    if other_user_dir.exists():
        import shutil

        shutil.rmtree(other_user_dir)


def test_send_message_no_auth(client: TestClient) -> None:
    """Test sending message without authentication."""
    response = client.post(
        "/api/chat/send",
        json={"session_id": "session_123", "message": "Hello"},
    )

    assert response.status_code == 401


@patch("app.routes_chat.get_client")
def test_send_message_with_model_override(
    mock_get_client: MagicMock, client: TestClient, test_user_with_session: dict[str, str]
) -> None:
    """Test sending message with model override."""
    token = test_user_with_session["token"]
    session_id = test_user_with_session["session_id"]

    # Mock Claude client
    mock_client = MagicMock()
    mock_client.send_message.return_value = {
        "text": "Response",
        "model": "claude-sonnet-4-6",
        "usage": {"input_tokens": 5, "output_tokens": 10, "total_tokens": 15},
        "stop_reason": "end_turn",
    }
    mock_get_client.return_value = mock_client

    # Send message with model override
    response = client.post(
        "/api/chat/send",
        json={"session_id": session_id, "message": "Test", "model": "claude-sonnet-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    # Verify model was used
    mock_client.send_message.assert_called_once()
    call_args = mock_client.send_message.call_args
    assert call_args.kwargs["model"] == "claude-sonnet-4-6"


@patch("app.routes_chat.get_client")
def test_send_message_api_error(
    mock_get_client: MagicMock, client: TestClient, test_user_with_session: dict[str, str]
) -> None:
    """Test handling of API errors."""
    token = test_user_with_session["token"]
    session_id = test_user_with_session["session_id"]

    # Mock Claude client to raise error
    mock_client = MagicMock()
    mock_client.send_message.side_effect = Exception("API Error")
    mock_get_client.return_value = mock_client

    # Send message
    response = client.post(
        "/api/chat/send",
        json={"session_id": session_id, "message": "Hello"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200  # SSE always returns 200

    # Parse SSE events
    events = []
    for line in response.text.strip().split("\n\n"):
        if line.startswith("data: "):
            data = json.loads(line[6:])
            events.append(data)

    # Check for error event
    assert len(events) > 0
    assert events[-1]["type"] == "error"
    assert "API Error" in events[-1]["message"]
