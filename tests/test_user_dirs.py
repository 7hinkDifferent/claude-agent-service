"""Tests for user directory management."""

import json
from pathlib import Path

import pytest

from app.user_dirs import (
    create_user_json,
    initialize_user_directory,
    validate_username,
)


def test_validate_username_valid() -> None:
    """Test that valid usernames pass validation."""
    validate_username("alice")
    validate_username("bob123")
    validate_username("user_name")


def test_validate_username_empty() -> None:
    """Test that empty username raises ValueError."""
    with pytest.raises(ValueError, match="Username cannot be empty"):
        validate_username("")


def test_validate_username_directory_traversal() -> None:
    """Test that directory traversal attempts are blocked."""
    with pytest.raises(ValueError, match="invalid characters"):
        validate_username("../etc")

    with pytest.raises(ValueError, match="invalid characters"):
        validate_username("user/admin")

    with pytest.raises(ValueError, match="invalid characters"):
        validate_username("user\\admin")


def test_validate_username_hidden() -> None:
    """Test that hidden directory names are blocked."""
    with pytest.raises(ValueError, match="cannot start with a dot"):
        validate_username(".hidden")


def test_initialize_user_directory(tmp_path: Path) -> None:
    """Test user directory initialization."""
    user_dir = initialize_user_directory("testuser", base_path=tmp_path)

    # Check main directory exists
    assert user_dir.exists()
    assert user_dir == tmp_path / "testuser"

    # Check subdirectories
    assert (user_dir / ".claude").is_dir()
    assert (user_dir / "workspace").is_dir()
    assert (user_dir / "projects").is_dir()
    assert (user_dir / "sessions").is_dir()

    # Check AGENTS.md
    agents_md = user_dir / "AGENTS.md"
    assert agents_md.exists()
    content = agents_md.read_text()
    assert "Active Agents" in content
    assert "Main Thread" in content

    # Check SESSIONS.md
    sessions_md = user_dir / "SESSIONS.md"
    assert sessions_md.exists()
    content = sessions_md.read_text()
    assert "Session History" in content
    assert "Active Sessions" in content


def test_initialize_user_directory_idempotent(tmp_path: Path) -> None:
    """Test that initializing the same directory twice is safe."""
    user_dir1 = initialize_user_directory("testuser", base_path=tmp_path)
    user_dir2 = initialize_user_directory("testuser", base_path=tmp_path)

    assert user_dir1 == user_dir2
    assert user_dir1.exists()


def test_create_user_json(tmp_path: Path) -> None:
    """Test user.json creation."""
    user_dir = tmp_path / "testuser"
    user_dir.mkdir()

    create_user_json(user_dir, "user123", "testuser")

    user_json_path = user_dir / "user.json"
    assert user_json_path.exists()

    with open(user_json_path) as f:
        data = json.load(f)

    assert data["user_id"] == "user123"
    assert data["username"] == "testuser"
    assert data["created_at"] is None
    assert data["projects"] == []
    assert data["sessions"] == []
