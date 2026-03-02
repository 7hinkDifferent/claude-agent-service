"""Tests for user management."""

import json
from pathlib import Path

import pytest

from app.users import (
    generate_session_token,
    generate_user_id,
    get_user_data,
    register_user,
    user_exists,
)


def test_generate_user_id() -> None:
    """Test user ID generation."""
    user_id1 = generate_user_id()
    user_id2 = generate_user_id()

    assert user_id1.startswith("user_")
    assert user_id2.startswith("user_")
    assert user_id1 != user_id2  # Should be unique


def test_generate_session_token() -> None:
    """Test session token generation."""
    token1 = generate_session_token()
    token2 = generate_session_token()

    assert len(token1) > 20  # Should be reasonably long
    assert len(token2) > 20
    assert token1 != token2  # Should be unique


def test_user_exists(tmp_path: Path) -> None:
    """Test user existence check."""
    assert not user_exists("testuser", base_path=tmp_path)

    # Create user directory and user.json
    user_dir = tmp_path / "testuser"
    user_dir.mkdir()
    (user_dir / "user.json").write_text("{}")

    assert user_exists("testuser", base_path=tmp_path)


def test_register_user(tmp_path: Path) -> None:
    """Test user registration."""
    user_data = register_user("testuser", base_path=tmp_path)

    assert user_data["username"] == "testuser"
    assert user_data["user_id"].startswith("user_")
    assert "created_at" in user_data
    assert user_data["projects"] == []
    assert user_data["sessions"] == []

    # Verify user.json was created
    user_json_path = tmp_path / "testuser" / "user.json"
    assert user_json_path.exists()

    with open(user_json_path) as f:
        saved_data = json.load(f)

    assert saved_data["username"] == "testuser"
    assert saved_data["user_id"] == user_data["user_id"]


def test_register_user_duplicate(tmp_path: Path) -> None:
    """Test that registering duplicate user raises error."""
    register_user("testuser", base_path=tmp_path)

    with pytest.raises(ValueError, match="already exists"):
        register_user("testuser", base_path=tmp_path)


def test_get_user_data(tmp_path: Path) -> None:
    """Test loading user data."""
    # Register a user first
    original_data = register_user("testuser", base_path=tmp_path)

    # Load it back
    loaded_data = get_user_data("testuser", base_path=tmp_path)

    assert loaded_data["username"] == original_data["username"]
    assert loaded_data["user_id"] == original_data["user_id"]


def test_get_user_data_not_found(tmp_path: Path) -> None:
    """Test that loading non-existent user raises error."""
    with pytest.raises(FileNotFoundError, match="does not exist"):
        get_user_data("nonexistent", base_path=tmp_path)
