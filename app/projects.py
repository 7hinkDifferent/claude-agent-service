"""Project management utilities."""

import json
import re
from datetime import UTC, datetime
from pathlib import Path


def validate_project_name(project_name: str) -> None:
    """Validate project name to ensure it's safe for filesystem use.

    Args:
        project_name: The project name to validate

    Raises:
        ValueError: If project name contains invalid characters
    """
    if not project_name:
        raise ValueError("Project name cannot be empty")

    # Prevent hidden directories (check before character validation)
    if project_name.startswith("."):
        raise ValueError("Project name cannot start with a dot")

    # Reasonable length limit
    if len(project_name) > 100:
        raise ValueError("Project name cannot exceed 100 characters")

    # Only allow alphanumeric, hyphens, and underscores
    if not re.match(r"^[a-zA-Z0-9_-]+$", project_name):
        raise ValueError(
            "Project name can only contain alphanumeric characters, hyphens, and underscores"
        )


def project_exists(username: str, project_name: str, base_path: Path = Path("users")) -> bool:
    """Check if a project already exists.

    Args:
        username: The username
        project_name: The project name
        base_path: Base path for user directories

    Returns:
        True if project exists, False otherwise
    """
    project_dir = base_path / username / "projects" / project_name
    return project_dir.exists()


def initialize_project_directory(
    username: str, project_name: str, base_path: Path = Path("users")
) -> Path:
    """Initialize a project directory structure.

    Creates the following structure:
    users/{username}/projects/{project_name}/
        project.json
        PROJECT.md
        SESSIONS.md

    Args:
        username: The username
        project_name: The project name
        base_path: Base path for user directories

    Returns:
        Path to the created project directory

    Raises:
        ValueError: If project name is invalid or project already exists
    """
    validate_project_name(project_name)

    if project_exists(username, project_name, base_path):
        raise ValueError(f"Project {project_name} already exists")

    project_dir = base_path / username / "projects" / project_name
    project_dir.mkdir(parents=True, exist_ok=True)

    # Create project.json with metadata
    project_json = project_dir / "project.json"
    if not project_json.exists():
        project_data = {
            "project_name": project_name,
            "username": username,
            "created_at": datetime.now(UTC).isoformat(),
        }
        with open(project_json, "w") as f:
            json.dump(project_data, f, indent=2)

    # Create PROJECT.md
    project_md = project_dir / "PROJECT.md"
    if not project_md.exists():
        project_md.write_text(
            f"# Project: {project_name}\n\n"
            f"## Description\n"
            f"Project workspace for {project_name}\n\n"
            f"## Active Sessions\n"
            f"- None\n\n"
            f"## Notes\n"
            f"- Created for user: {username}\n"
        )

    # Create SESSIONS.md
    sessions_md = project_dir / "SESSIONS.md"
    if not sessions_md.exists():
        sessions_md.write_text(
            f"# Session History - {project_name}\n\n"
            f"This file tracks all sessions for this project.\n\n"
            f"## Active Sessions\n"
            f"- None\n\n"
            f"## Completed Sessions\n"
            f"- None\n"
        )

    return project_dir
