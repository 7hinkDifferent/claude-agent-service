"""Pydantic models for API requests and responses."""

from datetime import datetime

from pydantic import BaseModel, Field


class UserRegisterRequest(BaseModel):
    """Request model for user registration."""

    username: str = Field(..., min_length=1, max_length=50)


class UserRegisterResponse(BaseModel):
    """Response model for user registration."""

    user_id: str
    username: str
    created_at: datetime


class UserLoginRequest(BaseModel):
    """Request model for user login."""

    username: str = Field(..., min_length=1, max_length=50)


class UserLoginResponse(BaseModel):
    """Response model for user login."""

    user_id: str
    username: str
    session_token: str
