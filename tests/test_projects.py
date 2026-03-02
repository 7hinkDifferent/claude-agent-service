"""Tests for project management."""

from pathlib import Path

import pytest

from app.projects import (
    initialize_project_directory,
    project_exists,
    validate_project_name,
)


def test_validate_project_name_valid() -> None:
    """Test that valid project names pass validation."""
    validate_project_name("my-project")
    validate_project_name("project_123")
    validate_project_name("ProjectName")
    validate_project_name("test-project-2024")


def test_validate_project_name_empty() -> None:
    """Test that empty project name raises ValueError."""
    with pytest.raises(ValueError, match="cannot be empty"):
        validate_project_name("")


def test_validate_project_name_invalid_characters() -> None:
    """Test that invalid characters raise ValueError."""
    with pytest.raises(ValueError, match="alphanumeric"):
        validate_project_name("project name")  # space

    with pytest.raises(ValueError, match="alphanumeric"):
        validate_project_name("project/name")  # slash

    with pytest.raises(ValueError, match="alphanumeric"):
        validate_project_name("project@name")  # special char


def test_validate_project_name_hidden() -> None:
    """Test that hidden directory names are blocked."""
    with pytest.raises(ValueError, match="cannot start with a dot"):
        validate_project_name(".hidden")


def test_validate_project_name_too_long() -> None:
    """Test that overly long project names are rejected."""
    long_name = "a" * 101
    with pytest.raises(ValueError, match="cannot exceed 100 characters"):
        validate_project_name(long_name)


def test_project_exists(tmp_path: Path) -> None:
    """Test project existence check."""
    assert not project_exists("testuser", "myproject", base_path=tmp_path)

    # Create project directory
    project_dir = tmp_path / "testuser" / "projects" / "myproject"
    project_dir.mkdir(parents=True)

    assert project_exists("testuser", "myproject", base_path=tmp_path)


def test_initialize_project_directory(tmp_path: Path) -> None:
    """Test project directory initialization."""
    # Create user directory first
    user_dir = tmp_path / "testuser"
    user_dir.mkdir()

    project_dir = initialize_project_directory("testuser", "myproject", base_path=tmp_path)

    # Check main directory exists
    assert project_dir.exists()
    assert project_dir == tmp_path / "testuser" / "projects" / "myproject"

    # Check PROJECT.md
    project_md = project_dir / "PROJECT.md"
    assert project_md.exists()
    content = project_md.read_text()
    assert "Project: myproject" in content
    assert "testuser" in content

    # Check SESSIONS.md
    sessions_md = project_dir / "SESSIONS.md"
    assert sessions_md.exists()
    content = sessions_md.read_text()
    assert "Session History - myproject" in content
    assert "Active Sessions" in content


def test_initialize_project_directory_duplicate(tmp_path: Path) -> None:
    """Test that creating duplicate project raises error."""
    user_dir = tmp_path / "testuser"
    user_dir.mkdir()

    initialize_project_directory("testuser", "myproject", base_path=tmp_path)

    with pytest.raises(ValueError, match="already exists"):
        initialize_project_directory("testuser", "myproject", base_path=tmp_path)


def test_initialize_project_directory_invalid_name(tmp_path: Path) -> None:
    """Test that invalid project name raises error."""
    user_dir = tmp_path / "testuser"
    user_dir.mkdir()

    with pytest.raises(ValueError, match="alphanumeric"):
        initialize_project_directory("testuser", "invalid name", base_path=tmp_path)
