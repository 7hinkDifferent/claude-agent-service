"""Tests for project list endpoint."""

import shutil
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routes_sessions import active_agent_sessions
from app.routes_users import active_sessions

client = TestClient(app)


@pytest.fixture
def setup_user() -> Generator[str, None, None]:
    """Setup a test user and clean up after."""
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


def test_list_projects_empty(setup_user: str) -> None:
    """Test listing projects when user has no projects."""
    token = setup_user

    response = client.get(
        "/api/projects/list",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["projects"] == []


def test_list_projects_with_metadata(setup_user: str) -> None:
    """Test listing projects with full metadata."""
    token = setup_user

    # Create two projects
    client.post(
        "/api/projects/create",
        json={"project_name": "project1"},
        headers={"Authorization": f"Bearer {token}"},
    )
    client.post(
        "/api/projects/create",
        json={"project_name": "project2"},
        headers={"Authorization": f"Bearer {token}"},
    )

    # Create a session for project1
    client.post(
        "/api/sessions/create",
        json={"type": "project", "project_name": "project1", "model": "claude-opus-4-6"},
        headers={"Authorization": f"Bearer {token}"},
    )

    # List projects
    response = client.get(
        "/api/projects/list",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["projects"]) == 2

    # Check project1
    project1 = next(p for p in data["projects"] if p["name"] == "project1")
    assert project1["name"] == "project1"
    assert "created_at" in project1
    assert project1["session_count"] == 1
    assert project1["project_md_content"] is not None
    assert "Project: project1" in project1["project_md_content"]

    # Check project2
    project2 = next(p for p in data["projects"] if p["name"] == "project2")
    assert project2["name"] == "project2"
    assert "created_at" in project2
    assert project2["session_count"] == 0
    assert project2["project_md_content"] is not None


def test_list_projects_no_auth(setup_user: str) -> None:
    """Test listing projects without authentication."""
    response = client.get("/api/projects/list")

    assert response.status_code == 401


def test_list_projects_with_custom_project_md(setup_user: str) -> None:
    """Test that custom PROJECT.md content is returned."""
    token = setup_user

    # Create a project
    client.post(
        "/api/projects/create",
        json={"project_name": "myproject"},
        headers={"Authorization": f"Bearer {token}"},
    )

    # Modify PROJECT.md
    project_md_path = Path("users/testuser/projects/myproject/PROJECT.md")
    custom_content = "# My Custom Project\n\nThis is custom content."
    project_md_path.write_text(custom_content)

    # List projects
    response = client.get(
        "/api/projects/list",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["projects"]) == 1
    assert data["projects"][0]["project_md_content"] == custom_content
