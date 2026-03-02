"""User management utilities."""

import json
import secrets
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.user_dirs import initialize_user_directory


def generate_user_id() -> str:
    """Generate a unique user ID.

    Returns:
        A unique user ID string
    """
    return f"user_{secrets.token_hex(16)}"


def generate_session_token() -> str:
    """Generate a secure session token.

    Returns:
        A secure session token string
    """
    return secrets.token_urlsafe(32)


def user_exists(username: str, base_path: Path = Path("users")) -> bool:
    """Check if a user already exists.

    Args:
        username: The username to check
        base_path: Base path for user directories

    Returns:
        True if user exists, False otherwise
    """
    user_json_path = base_path / username / "user.json"
    return user_json_path.exists()


def get_user_data(username: str, base_path: Path = Path("users")) -> dict[str, Any]:
    """Load user data from user.json.

    Args:
        username: The username
        base_path: Base path for user directories

    Returns:
        User data dictionary

    Raises:
        FileNotFoundError: If user does not exist
    """
    user_json_path = base_path / username / "user.json"
    if not user_json_path.exists():
        raise FileNotFoundError(f"User {username} does not exist")

    with open(user_json_path) as f:
        data: dict[str, Any] = json.load(f)
        return data


def register_user(username: str, base_path: Path = Path("users")) -> dict[str, Any]:
    """Register a new user.

    Args:
        username: The username to register
        base_path: Base path for user directories

    Returns:
        User data dictionary with user_id, username, and created_at

    Raises:
        ValueError: If user already exists or username is invalid
    """
    if user_exists(username, base_path):
        raise ValueError(f"User {username} already exists")

    # Initialize user directory
    user_dir = initialize_user_directory(username, base_path)

    # Generate user ID and create user.json
    user_id = generate_user_id()
    created_at = datetime.now(UTC)

    user_data: dict[str, Any] = {
        "user_id": user_id,
        "username": username,
        "created_at": created_at.isoformat(),
        "projects": [],
        "sessions": [],
    }

    user_json_path = user_dir / "user.json"
    with open(user_json_path, "w") as f:
        json.dump(user_data, f, indent=2)

    return user_data
