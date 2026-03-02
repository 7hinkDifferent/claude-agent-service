"""Tests for project session creation."""

import shutil
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routes_sessions import active_agent_sessions
from app.routes_users import active_sessions

client = TestClient(app)


@pytest.fixture
def setup_user() -> Any:
    """Setup a test user."""
    # Clear any existing data
    active_sessions.clear()
    active_agent_sessions.clear()

    # Clean up test user directory if it exists
    test_user_dir = Path("users/testuser")
    if test_user_dir.exists():
        shutil.rmtree(test_user_dir)

    # Register and login user
    client.post("/api/users/register", json={"username": "testuser"})
    login_response = client.post("/api/users/login", json={"username": "testuser"})
    token = login_response.json()["session_token"]

    yield token

    # Cleanup
    active_sessions.clear()
    active_agent_sessions.clear()
    if test_user_dir.exists():
        shutil.rmtree(test_user_dir)


def test_create_project_session_success(setup_user: Any) -> None:
    """Test successful project session creation."""
    token = setup_user

    # First create a project
    project_response = client.post(
        "/api/projects/create",
        json={"project_name": "myproject"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert project_response.status_code == 201

    # Now create a project session
    response = client.post(
        "/api/sessions/create",
        json={"type": "project", "project_name": "myproject", "model": "claude-opus-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["type"] == "project"
    assert data["working_dir"] == "users/testuser/projects/myproject"
    assert data["model"] == "claude-opus-4-6"
    assert "session_id" in data
    assert "session_hash" in data
    assert "created_at" in data


def test_create_project_session_without_project_name(setup_user: Any) -> None:
    """Test project session creation without project_name."""
    token = setup_user

    response = client.post(
        "/api/sessions/create",
        json={"type": "project", "model": "claude-opus-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 400
    assert "project_name is required" in response.json()["detail"]


def test_create_project_session_nonexistent_project(setup_user: Any) -> None:
    """Test project session creation for non-existent project."""
    token = setup_user

    response = client.post(
        "/api/sessions/create",
        json={"type": "project", "project_name": "nonexistent", "model": "claude-opus-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404
    assert "does not exist" in response.json()["detail"]


def test_create_main_session_still_works(setup_user: Any) -> None:
    """Test that main session creation still works."""
    token = setup_user

    response = client.post(
        "/api/sessions/create",
        json={"type": "main", "model": "claude-opus-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["type"] == "main"
    assert data["working_dir"] == "users/testuser/workspace"


def test_list_sessions_includes_project_sessions(setup_user: Any) -> None:
    """Test that list endpoint includes project sessions."""
    token = setup_user

    # Create a project
    client.post(
        "/api/projects/create",
        json={"project_name": "testproject"},
        headers={"Authorization": f"Bearer {token}"},
    )

    # Create main session
    client.post(
        "/api/sessions/create",
        json={"type": "main", "model": "claude-opus-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )

    # Create project session
    client.post(
        "/api/sessions/create",
        json={"type": "project", "project_name": "testproject", "model": "claude-sonnet-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )

    # List sessions
    response = client.get(
        "/api/sessions/list",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    sessions = response.json()["sessions"]
    assert len(sessions) == 2

    # Check main session
    main_session = [s for s in sessions if s["type"] == "main"][0]
    assert main_session["model"] == "claude-opus-4-6"
    assert main_session["project_name"] is None

    # Check project session
    project_session = [s for s in sessions if s["type"] == "project"][0]
    assert project_session["model"] == "claude-sonnet-4-6"
    assert project_session["project_name"] == "testproject"
