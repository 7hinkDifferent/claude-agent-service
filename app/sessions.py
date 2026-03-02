"""Session management utilities."""

import hashlib
import json
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def generate_session_id() -> str:
    """Generate a unique session ID.

    Returns:
        A unique session ID string
    """
    return f"session_{secrets.token_hex(16)}"


def generate_session_hash(session_id: str) -> str:
    """Generate a hash for the session ID.

    Args:
        session_id: The session ID to hash

    Returns:
        A hash string (first 12 characters of SHA256)
    """
    return hashlib.sha256(session_id.encode()).hexdigest()[:12]


def create_session_metadata(
    session_id: str,
    session_hash: str,
    session_type: str,
    working_dir: str,
    model: str,
    username: str,
    project_name: str | None = None,
) -> dict[str, Any]:
    """Create session metadata dictionary.

    Args:
        session_id: Unique session identifier
        session_hash: Session hash
        session_type: Type of session (main or project)
        working_dir: Working directory path
        model: Claude model name
        username: Username
        project_name: Project name (for project sessions)

    Returns:
        Session metadata dictionary
    """
    created_at = datetime.now(timezone.utc)

    metadata: dict[str, Any] = {
        "session_id": session_id,
        "session_hash": session_hash,
        "type": session_type,
        "working_dir": working_dir,
        "model": model,
        "username": username,
        "project_name": project_name,
        "created_at": created_at.isoformat(),
        "messages": [],
        "token_usage": {
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
        },
    }

    return metadata


def save_session_file(
    session_hash: str,
    metadata: dict[str, Any],
    base_path: Path = Path("users"),
) -> None:
    """Save session metadata to file.

    Args:
        session_hash: Session hash for filename
        metadata: Session metadata dictionary
        base_path: Base path for user directories
    """
    username = metadata["username"]
    sessions_dir = base_path / username / "sessions"
    sessions_dir.mkdir(parents=True, exist_ok=True)

    session_file = sessions_dir / f"{session_hash}.json"
    with open(session_file, "w") as f:
        json.dump(metadata, f, indent=2)
