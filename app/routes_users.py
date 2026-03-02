"""User API routes."""

from datetime import datetime
from typing import Dict

from fastapi import APIRouter, HTTPException, status

from app.models import (
    UserLoginRequest,
    UserLoginResponse,
    UserRegisterRequest,
    UserRegisterResponse,
)
from app.users import generate_session_token, get_user_data, register_user, user_exists

router = APIRouter(prefix="/api/users", tags=["users"])

# In-memory session storage: {session_token: username}
active_sessions: Dict[str, str] = {}


@router.post("/register", response_model=UserRegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(request: UserRegisterRequest) -> UserRegisterResponse:
    """Register a new user.

    Args:
        request: User registration request with username

    Returns:
        User registration response with user_id, username, and created_at

    Raises:
        HTTPException: 409 if username already exists, 400 for invalid username
    """
    try:
        user_data = register_user(request.username)
        return UserRegisterResponse(
            user_id=user_data["user_id"],
            username=user_data["username"],
            created_at=datetime.fromisoformat(user_data["created_at"]),
        )
    except ValueError as e:
        if "already exists" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Username {request.username} already exists",
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/login", response_model=UserLoginResponse)
async def login(request: UserLoginRequest) -> UserLoginResponse:
    """Login an existing user.

    Args:
        request: User login request with username

    Returns:
        User login response with user_id, username, and session_token

    Raises:
        HTTPException: 404 if user does not exist
    """
    if not user_exists(request.username):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {request.username} not found",
        )

    try:
        user_data = get_user_data(request.username)
        session_token = generate_session_token()

        # Store session
        active_sessions[session_token] = request.username

        return UserLoginResponse(
            user_id=user_data["user_id"],
            username=user_data["username"],
            session_token=session_token,
        )
    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {request.username} not found",
        )
