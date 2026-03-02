"""Project API routes."""

import json
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, status

from app.models import (
    ProjectCreateRequest,
    ProjectCreateResponse,
    ProjectInfo,
    ProjectListResponse,
)
from app.projects import initialize_project_directory, project_exists

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("/create", response_model=ProjectCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    request: Request, project_request: ProjectCreateRequest
) -> ProjectCreateResponse:
    """Create a new project.

    Args:
        request: FastAPI request with authenticated user in state
        project_request: Project creation request

    Returns:
        Project creation response with project details

    Raises:
        HTTPException: 409 if project already exists, 400 for invalid project name
    """
    # Get authenticated user from middleware
    username = request.state.current_user

    # Check if project already exists
    if project_exists(username, project_request.project_name):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Project {project_request.project_name} already exists",
        )

    try:
        # Initialize project directory
        project_dir = initialize_project_directory(username, project_request.project_name)
        created_at = datetime.now(UTC)

        return ProjectCreateResponse(
            project_name=project_request.project_name,
            project_dir=str(project_dir),
            created_at=created_at,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get("/list", response_model=ProjectListResponse)
async def list_projects(request: Request) -> ProjectListResponse:
    """List all projects for the authenticated user.

    Args:
        request: FastAPI request with authenticated user in state

    Returns:
        ProjectListResponse with detailed project information
    """
    from app.routes_sessions import active_agent_sessions

    username = request.state.current_user
    projects_dir = Path("users") / username / "projects"

    if not projects_dir.exists():
        return ProjectListResponse(projects=[])

    project_list = []

    # Get all subdirectories in projects/
    for project_path in sorted(projects_dir.iterdir()):
        if not project_path.is_dir():
            continue

        project_name = project_path.name

        # Read project.json for created_at
        project_json_path = project_path / "project.json"
        created_at = None
        if project_json_path.exists():
            try:
                with open(project_json_path) as f:
                    project_data = json.load(f)
                    created_at = project_data.get("created_at")
            except (json.JSONDecodeError, OSError):
                pass

        # If no project.json, use directory creation time
        if not created_at:
            created_at = datetime.fromtimestamp(project_path.stat().st_ctime, tz=UTC).isoformat()

        # Count sessions for this project
        session_count = sum(
            1
            for meta in active_agent_sessions.values()
            if meta.get("project_name") == project_name and meta["username"] == username
        )

        # Read PROJECT.md content if exists
        project_md_path = project_path / "PROJECT.md"
        project_md_content = None
        if project_md_path.exists():
            try:
                project_md_content = project_md_path.read_text()
            except OSError:
                pass

        project_list.append(
            ProjectInfo(
                name=project_name,
                created_at=created_at,
                session_count=session_count,
                project_md_content=project_md_content,
            )
        )

    return ProjectListResponse(projects=project_list)
