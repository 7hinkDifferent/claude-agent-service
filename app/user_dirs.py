"""User directory management utilities."""

import json
from pathlib import Path
from typing import Any


def validate_username(username: str) -> None:
    """Validate username to prevent directory traversal attacks.

    Args:
        username: The username to validate

    Raises:
        ValueError: If username contains invalid characters
    """
    if not username:
        raise ValueError("Username cannot be empty")

    # Prevent directory traversal
    if "/" in username or "\\" in username or ".." in username:
        raise ValueError("Username contains invalid characters")

    # Prevent hidden directories
    if username.startswith("."):
        raise ValueError("Username cannot start with a dot")


def initialize_user_directory(username: str, base_path: Path = Path("users")) -> Path:
    """Initialize user-specific directory structure.

    Creates the following structure:
    users/{username}/
        .claude/
        workspace/
        projects/
        sessions/
        AGENTS.md
        SESSIONS.md
        user.json

    Args:
        username: The username for the directory
        base_path: Base path for user directories (default: "users")

    Returns:
        Path to the created user directory

    Raises:
        ValueError: If username is invalid
    """
    validate_username(username)

    user_dir = base_path / username
    user_dir.mkdir(parents=True, exist_ok=True)

    # Create subdirectories
    (user_dir / ".claude").mkdir(exist_ok=True)
    (user_dir / "workspace").mkdir(exist_ok=True)
    (user_dir / "projects").mkdir(exist_ok=True)
    (user_dir / "sessions").mkdir(exist_ok=True)

    # Create AGENTS.md
    agents_md = user_dir / "AGENTS.md"
    if not agents_md.exists():
        agents_md.write_text(
            "# Active Agents\n\n"
            "This file tracks active agent sessions.\n\n"
            "## Main Thread\n"
            "- No active session\n\n"
            "## Project Agents\n"
            "- None\n"
        )

    # Create SESSIONS.md
    sessions_md = user_dir / "SESSIONS.md"
    if not sessions_md.exists():
        sessions_md.write_text(
            "# Session History\n\n"
            "This file tracks all user sessions.\n\n"
            "## Active Sessions\n"
            "- None\n\n"
            "## Completed Sessions\n"
            "- None\n"
        )

    return user_dir


def create_user_json(user_dir: Path, user_id: str, username: str) -> None:
    """Create user.json file with user metadata.

    Args:
        user_dir: Path to user directory
        user_id: Unique user identifier
        username: Username
    """
    user_data: dict[str, Any] = {
        "user_id": user_id,
        "username": username,
        "created_at": None,  # Will be set by the API
        "projects": [],
        "sessions": [],
    }

    user_json_path = user_dir / "user.json"
    with open(user_json_path, "w") as f:
        json.dump(user_data, f, indent=2)
