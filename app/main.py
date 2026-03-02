"""FastAPI application entry point."""

from fastapi import FastAPI

from app.middleware import SessionAuthMiddleware
from app.routes_chat import router as chat_router
from app.routes_models import router as models_router
from app.routes_projects import router as projects_router
from app.routes_sessions import router as sessions_router
from app.routes_stats import router as stats_router
from app.routes_users import active_sessions
from app.routes_users import router as users_router

app = FastAPI(
    title="Claude Agent Service",
    description="Multi-tenant Claude Agent service with FastAPI",
    version="0.1.0",
)

# Add session authentication middleware
app.add_middleware(
    SessionAuthMiddleware,
    active_sessions=active_sessions,
    protected_prefixes=["/api/sessions", "/api/projects", "/api/chat", "/api/stats"],
)

# Include routers
app.include_router(users_router)
app.include_router(sessions_router)
app.include_router(projects_router)
app.include_router(chat_router)
app.include_router(models_router)
app.include_router(stats_router)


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
