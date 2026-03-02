"""Tests for session management."""

import json
from pathlib import Path

import pytest

from app.sessions import (
    create_session_metadata,
    generate_session_hash,
    generate_session_id,
    save_session_file,
)


def test_generate_session_id() -> None:
    """Test session ID generation."""
    session_id1 = generate_session_id()
    session_id2 = generate_session_id()

    assert session_id1.startswith("session_")
    assert session_id2.startswith("session_")
    assert session_id1 != session_id2  # Should be unique


def test_generate_session_hash() -> None:
    """Test session hash generation."""
    session_id = "session_test123"
    hash1 = generate_session_hash(session_id)
    hash2 = generate_session_hash(session_id)

    assert len(hash1) == 12  # First 12 characters of SHA256
    assert hash1 == hash2  # Same input should produce same hash

    # Different input should produce different hash
    hash3 = generate_session_hash("session_different")
    assert hash1 != hash3


def test_create_session_metadata() -> None:
    """Test session metadata creation."""
    metadata = create_session_metadata(
        session_id="session_123",
        session_hash="abc123",
        session_type="main",
        working_dir="users/testuser/workspace",
        model="claude-opus-4-6",
        username="testuser",
        project_name=None,
    )

    assert metadata["session_id"] == "session_123"
    assert metadata["session_hash"] == "abc123"
    assert metadata["type"] == "main"
    assert metadata["working_dir"] == "users/testuser/workspace"
    assert metadata["model"] == "claude-opus-4-6"
    assert metadata["username"] == "testuser"
    assert metadata["project_name"] is None
    assert "created_at" in metadata
    assert metadata["messages"] == []
    assert metadata["token_usage"]["input_tokens"] == 0
    assert metadata["token_usage"]["output_tokens"] == 0
    assert metadata["token_usage"]["total_tokens"] == 0


def test_create_session_metadata_with_project() -> None:
    """Test session metadata creation for project session."""
    metadata = create_session_metadata(
        session_id="session_456",
        session_hash="def456",
        session_type="project",
        working_dir="users/testuser/projects/myproject",
        model="claude-sonnet-4-6",
        username="testuser",
        project_name="myproject",
    )

    assert metadata["type"] == "project"
    assert metadata["project_name"] == "myproject"
    assert metadata["working_dir"] == "users/testuser/projects/myproject"


def test_save_session_file(tmp_path: Path) -> None:
    """Test saving session metadata to file."""
    metadata = create_session_metadata(
        session_id="session_789",
        session_hash="ghi789",
        session_type="main",
        working_dir="users/testuser/workspace",
        model="claude-opus-4-6",
        username="testuser",
        project_name=None,
    )

    save_session_file("ghi789", metadata, base_path=tmp_path)

    # Verify file was created
    session_file = tmp_path / "testuser" / "sessions" / "ghi789.json"
    assert session_file.exists()

    # Verify content
    with open(session_file) as f:
        saved_data = json.load(f)

    assert saved_data["session_id"] == "session_789"
    assert saved_data["session_hash"] == "ghi789"
    assert saved_data["username"] == "testuser"
