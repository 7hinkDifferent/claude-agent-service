"""FastAPI application entry point."""

from fastapi import FastAPI

from app.routes_users import router as users_router

app = FastAPI(
    title="Claude Agent Service",
    description="Multi-tenant Claude Agent service with FastAPI",
    version="0.1.0",
)

# Include routers
app.include_router(users_router)


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint.

    Returns:
        Welcome message
    """
    return {"message": "Claude Agent Service API"}


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check endpoint.

    Returns:
        Health status
    """
    return {"status": "healthy"}
