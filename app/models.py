"""Pydantic models for API requests and responses."""

from datetime import datetime
from typing import Literal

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


class SessionCreateRequest(BaseModel):
    """Request model for session creation."""

    type: Literal["main", "project"] = Field(..., description="Session type: main or project")
    project_name: str | None = Field(
        None, description="Project name (required for project sessions)"
    )
    model: str = Field("claude-opus-4-6", description="Claude model to use")


class SessionCreateResponse(BaseModel):
    """Response model for session creation."""

    session_id: str
    session_hash: str
    type: str
    working_dir: str
    model: str
    created_at: datetime


class ProjectCreateRequest(BaseModel):
    """Request model for project creation."""

    project_name: str = Field(..., min_length=1, max_length=100)


class ProjectCreateResponse(BaseModel):
    """Response model for project creation."""

    project_name: str
    project_dir: str
    created_at: datetime


class ProjectInfo(BaseModel):
    """Model for project information."""

    name: str
    created_at: str
    session_count: int
    project_md_content: str | None = None


class ProjectListResponse(BaseModel):
    """Response model for project list."""

    projects: list[ProjectInfo]


class ModelInfo(BaseModel):
    """Model information."""

    id: str
    name: str
    description: str


class ModelListResponse(BaseModel):
    """Response model for model list."""

    models: list[ModelInfo]


class TokenStatsResponse(BaseModel):
    """Response model for token usage statistics."""

    input_tokens: int
    output_tokens: int
    total_tokens: int
    session_count: int
    model_breakdown: dict[str, dict[str, int]] | None = None

