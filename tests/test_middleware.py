"""Tests for authentication middleware."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app.middleware import SessionAuthMiddleware


@pytest.fixture
def active_sessions() -> dict[str, str]:
    """Create a test active sessions dictionary."""
    return {
        "valid_token_123": "testuser",
        "another_token_456": "anotheruser",
    }


@pytest.fixture
def app_with_middleware(active_sessions: dict[str, str]) -> FastAPI:
    """Create a FastAPI app with the middleware."""
    app = FastAPI()

    app.add_middleware(
        SessionAuthMiddleware,
        active_sessions=active_sessions,
        protected_prefixes=["/api/sessions", "/api/projects"],
    )

    @app.get("/api/sessions/test")
    async def protected_endpoint(request: Request) -> dict[str, str]:
        return {
            "message": "success",
            "user": request.state.current_user,
        }

    @app.get("/public")
    async def public_endpoint() -> dict[str, str]:
        return {"message": "public"}

    return app


def test_public_endpoint_no_auth_required(app_with_middleware: FastAPI) -> None:
    """Test that public endpoints don't require authentication."""
    client = TestClient(app_with_middleware)
    response = client.get("/public")

    assert response.status_code == 200
    assert response.json() == {"message": "public"}


def test_protected_endpoint_missing_auth_header(app_with_middleware: FastAPI) -> None:
    """Test that protected endpoints return 401 without auth header."""
    client = TestClient(app_with_middleware)
    response = client.get("/api/sessions/test")

    assert response.status_code == 401
    assert "Missing Authorization header" in response.json()["detail"]


def test_protected_endpoint_invalid_auth_format(app_with_middleware: FastAPI) -> None:
    """Test that invalid auth header format returns 401."""
    client = TestClient(app_with_middleware)
    response = client.get(
        "/api/sessions/test",
        headers={"Authorization": "InvalidFormat"},
    )

    assert response.status_code == 401
    assert "Invalid Authorization header format" in response.json()["detail"]


def test_protected_endpoint_invalid_token(app_with_middleware: FastAPI) -> None:
    """Test that invalid session token returns 401."""
    client = TestClient(app_with_middleware)
    response = client.get(
        "/api/sessions/test",
        headers={"Authorization": "Bearer invalid_token"},
    )

    assert response.status_code == 401
    assert "Invalid or expired session token" in response.json()["detail"]


def test_protected_endpoint_valid_token(app_with_middleware: FastAPI) -> None:
    """Test that valid session token allows access."""
    client = TestClient(app_with_middleware)
    response = client.get(
        "/api/sessions/test",
        headers={"Authorization": "Bearer valid_token_123"},
    )

    assert response.status_code == 200
    assert response.json() == {"message": "success", "user": "testuser"}


def test_protected_endpoint_case_insensitive_bearer(app_with_middleware: FastAPI) -> None:
    """Test that Bearer keyword is case-insensitive."""
    client = TestClient(app_with_middleware)
    response = client.get(
        "/api/sessions/test",
        headers={"Authorization": "bearer valid_token_123"},
    )

    assert response.status_code == 200
    assert response.json()["user"] == "testuser"
