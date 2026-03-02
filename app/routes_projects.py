"""Project API routes."""

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, status

from app.models import ProjectCreateRequest, ProjectCreateResponse
from app.projects import initialize_project_directory, project_exists

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("/create", response_model=ProjectCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_project(request: Request, project_request: ProjectCreateRequest) -> ProjectCreateResponse:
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
        created_at = datetime.now(timezone.utc)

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


@router.get("/list")
async def list_projects(request: Request) -> dict[str, list[str]]:
    """List all projects for the authenticated user.

    Args:
        request: FastAPI request with authenticated user in state

    Returns:
        Dictionary with list of project names
    """
    from pathlib import Path

    username = request.state.current_user
    projects_dir = Path("users") / username / "projects"

    if not projects_dir.exists():
        return {"projects": []}

    # Get all subdirectories in projects/
    projects = [p.name for p in projects_dir.iterdir() if p.is_dir()]

    return {"projects": sorted(projects)}
