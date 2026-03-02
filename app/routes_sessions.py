"""Session API routes."""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Request, status

from app.models import SessionCreateRequest, SessionCreateResponse
from app.sessions import (
    create_session_metadata,
    generate_session_hash,
    generate_session_id,
    save_session_file,
)

router = APIRouter(prefix="/api/sessions", tags=["sessions"])

# In-memory session storage: {session_id: metadata}
active_agent_sessions: Dict[str, Any] = {}


@router.post("/create", response_model=SessionCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_session(request: Request, session_request: SessionCreateRequest) -> SessionCreateResponse:
    """Create a new agent session.

    Args:
        request: FastAPI request with authenticated user in state
        session_request: Session creation request

    Returns:
        Session creation response with session details

    Raises:
        HTTPException: 400 for invalid requests
    """
    # Get authenticated user from middleware
    username = request.state.current_user

    # Validate project session requirements
    if session_request.type == "project" and not session_request.project_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="project_name is required for project sessions",
        )

    # Check if project exists for project sessions
    if session_request.type == "project":
        project_dir = Path("users") / username / "projects" / session_request.project_name
        if not project_dir.exists() or not project_dir.is_dir():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project '{session_request.project_name}' does not exist",
            )

    # Generate session identifiers
    session_id = generate_session_id()
    session_hash = generate_session_hash(session_id)

    # Determine working directory
    if session_request.type == "main":
        working_dir = f"users/{username}/workspace"
    else:
        working_dir = f"users/{username}/projects/{session_request.project_name}"

    # Create session metadata
    metadata = create_session_metadata(
        session_id=session_id,
        session_hash=session_hash,
        session_type=session_request.type,
        working_dir=working_dir,
        model=session_request.model,
        username=username,
        project_name=session_request.project_name,
    )

    # Store in memory
    active_agent_sessions[session_id] = metadata

    # Save to file
    save_session_file(session_hash, metadata)

    return SessionCreateResponse(
        session_id=session_id,
        session_hash=session_hash,
        type=session_request.type,
        working_dir=working_dir,
        model=session_request.model,
        created_at=datetime.fromisoformat(metadata["created_at"]),
    )


@router.get("/list")
async def list_sessions(request: Request) -> dict[str, list[dict[str, Any]]]:
    """List all active sessions for the authenticated user.

    Args:
        request: FastAPI request with authenticated user in state

    Returns:
        Dictionary with list of active sessions
    """
    username = request.state.current_user

    # Filter sessions by username
    user_sessions = [
        {
            "session_id": sid,
            "session_hash": meta["session_hash"],
            "type": meta["type"],
            "model": meta["model"],
            "project_name": meta.get("project_name"),
            "created_at": meta["created_at"],
        }
        for sid, meta in active_agent_sessions.items()
        if meta["username"] == username
    ]

    return {"sessions": user_sessions}
