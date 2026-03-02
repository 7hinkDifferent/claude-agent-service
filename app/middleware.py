"""Authentication middleware for FastAPI."""

from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class SessionAuthMiddleware(BaseHTTPMiddleware):
    """Middleware to validate session tokens for protected endpoints."""

    def __init__(
        self,
        app: Any,
        active_sessions: dict[str, str],
        protected_prefixes: list[str] | None = None,
    ) -> None:
        """Initialize the middleware.

        Args:
            app: The FastAPI application
            active_sessions: Dictionary mapping session tokens to usernames
            protected_prefixes: List of URL prefixes that require authentication
        """
        super().__init__(app)
        self.active_sessions = active_sessions
        self.protected_prefixes = protected_prefixes or ["/api/sessions", "/api/projects"]

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Process the request and validate session token if needed.

        Args:
            request: The incoming request
            call_next: The next middleware or route handler

        Returns:
            The response from the next handler or 401 error
        """
        # Check if this endpoint requires authentication
        path = request.url.path
        requires_auth = any(path.startswith(prefix) for prefix in self.protected_prefixes)

        if not requires_auth:
            return await call_next(request)

        # Extract session token from Authorization header
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Missing Authorization header"},
            )

        # Expect format: "Bearer <token>"
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid Authorization header format. Expected: Bearer <token>"},
            )

        session_token = parts[1]

        # Validate session token
        username = self.active_sessions.get(session_token)
        if not username:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid or expired session token"},
            )

        # Add current user to request state
        request.state.current_user = username
        request.state.session_token = session_token

        return await call_next(request)
