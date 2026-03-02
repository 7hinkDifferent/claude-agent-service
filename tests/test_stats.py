"""Tests for token statistics endpoints."""

from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routes_sessions import active_agent_sessions

client = TestClient(app)


@pytest.fixture
def test_user() -> Generator[dict[str, str], None, None]:
    """Create a test user and return credentials."""
    username = "testuser_stats"

    # Cleanup first if user exists
    user_dir = Path(f"users/{username}")
    if user_dir.exists():
        import shutil
        shutil.rmtree(user_dir)

    response = client.post("/api/users/register", json={"username": username})
    assert response.status_code == 201

    login_response = client.post("/api/users/login", json={"username": username})
    assert login_response.status_code == 200
    token = login_response.json()["session_token"]

    yield {"username": username, "token": token}

    # Cleanup
    if user_dir.exists():
        import shutil

        shutil.rmtree(user_dir)


def test_get_token_stats_no_sessions(test_user: dict[str, str]) -> None:
    """Test getting token stats when user has no sessions."""
    headers = {"Authorization": f"Bearer {test_user['token']}"}
    response = client.get("/api/stats/tokens", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert data["input_tokens"] == 0
    assert data["output_tokens"] == 0
    assert data["total_tokens"] == 0
    assert data["session_count"] == 0


def test_get_token_stats_with_sessions(test_user: dict[str, str]) -> None:
    """Test getting token stats with active sessions."""
    headers = {"Authorization": f"Bearer {test_user['token']}"}

    # Create a main session
    response = client.post(
        "/api/sessions/create",
        json={"type": "main", "model": "claude-opus-4-6"},
        headers=headers,
    )
    assert response.status_code == 201
    session1_id = response.json()["session_id"]

    # Manually add token usage to session metadata
    active_agent_sessions[session1_id]["token_usage"] = {
        "input_tokens": 100,
        "output_tokens": 200,
        "total_tokens": 300,
    }

    # Create another session
    response = client.post(
        "/api/sessions/create",
        json={"type": "main", "model": "claude-sonnet-4-6"},
        headers=headers,
    )
    assert response.status_code == 201
    session2_id = response.json()["session_id"]

    active_agent_sessions[session2_id]["token_usage"] = {
        "input_tokens": 50,
        "output_tokens": 75,
        "total_tokens": 125,
    }

    # Get overall stats
    response = client.get("/api/stats/tokens", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["input_tokens"] == 150
    assert data["output_tokens"] == 275
    assert data["total_tokens"] == 425
    assert data["session_count"] == 2
    assert data["model_breakdown"] is not None
    assert "claude-opus-4-6" in data["model_breakdown"]
    assert "claude-sonnet-4-6" in data["model_breakdown"]


def test_get_token_stats_by_session_id(test_user: dict[str, str]) -> None:
    """Test getting token stats filtered by session_id."""
    headers = {"Authorization": f"Bearer {test_user['token']}"}

    # Create a session
    response = client.post(
        "/api/sessions/create",
        json={"type": "main", "model": "claude-opus-4-6"},
        headers=headers,
    )
    assert response.status_code == 201
    session_id = response.json()["session_id"]

    # Add token usage
    active_agent_sessions[session_id]["token_usage"] = {
        "input_tokens": 100,
        "output_tokens": 200,
        "total_tokens": 300,
    }

    # Get stats for specific session
    response = client.get(f"/api/stats/tokens?session_id={session_id}", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["input_tokens"] == 100
    assert data["output_tokens"] == 200
    assert data["total_tokens"] == 300
    assert data["session_count"] == 1


def test_get_token_stats_by_project_name(test_user: dict[str, str]) -> None:
    """Test getting token stats filtered by project_name."""
    headers = {"Authorization": f"Bearer {test_user['token']}"}

    # Create a project
    project_name = "test_project"
    response = client.post(
        "/api/projects/create",
        json={"project_name": project_name},
        headers=headers,
    )
    assert response.status_code == 201

    # Create project sessions
    response = client.post(
        "/api/sessions/create",
        json={"type": "project", "project_name": project_name, "model": "claude-opus-4-6"},
        headers=headers,
    )
    assert response.status_code == 201
    session1_id = response.json()["session_id"]

    active_agent_sessions[session1_id]["token_usage"] = {
        "input_tokens": 100,
        "output_tokens": 200,
        "total_tokens": 300,
    }

    response = client.post(
        "/api/sessions/create",
        json={"type": "project", "project_name": project_name, "model": "claude-opus-4-6"},
        headers=headers,
    )
    assert response.status_code == 201
    session2_id = response.json()["session_id"]

    active_agent_sessions[session2_id]["token_usage"] = {
        "input_tokens": 50,
        "output_tokens": 100,
        "total_tokens": 150,
    }

    # Create a main session (should not be included)
    response = client.post(
        "/api/sessions/create",
        json={"type": "main", "model": "claude-opus-4-6"},
        headers=headers,
    )
    assert response.status_code == 201
    session3_id = response.json()["session_id"]

    active_agent_sessions[session3_id]["token_usage"] = {
        "input_tokens": 1000,
        "output_tokens": 2000,
        "total_tokens": 3000,
    }

    # Get stats for project
    response = client.get(f"/api/stats/tokens?project_name={project_name}", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["input_tokens"] == 150
    assert data["output_tokens"] == 300
    assert data["total_tokens"] == 450
    assert data["session_count"] == 2


def test_get_token_stats_session_not_found(test_user: dict[str, str]) -> None:
    """Test getting token stats for non-existent session."""
    headers = {"Authorization": f"Bearer {test_user['token']}"}
    response = client.get("/api/stats/tokens?session_id=nonexistent", headers=headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Session not found"


def test_get_token_stats_unauthorized() -> None:
    """Test getting token stats without authentication."""
    response = client.get("/api/stats/tokens")
    assert response.status_code == 401
