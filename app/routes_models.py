"""Model API routes."""

from fastapi import APIRouter
from pydantic import BaseModel


class ModelInfo(BaseModel):
    """Model information."""

    id: str
    name: str
    description: str


class ModelsListResponse(BaseModel):
    """Response model for models list."""

    models: list[ModelInfo]


router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("/list", response_model=ModelsListResponse)
async def list_models() -> ModelsListResponse:
    """List available Claude models.

    Returns:
        ModelsListResponse with available models
    """
    models = [
        ModelInfo(
            id="claude-opus-4-6",
            name="Claude Opus 4.6",
            description="Most capable model, best for complex tasks",
        ),
        ModelInfo(
            id="claude-sonnet-4-6",
            name="Claude Sonnet 4.6",
            description="Balanced performance and speed",
        ),
        ModelInfo(
            id="claude-haiku-4-5",
            name="Claude Haiku 4.5",
            description="Fastest model, best for simple tasks",
        ),
    ]

    return ModelsListResponse(models=models)
