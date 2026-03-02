"""Statistics API routes."""

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.models import TokenStatsResponse

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/tokens")
async def get_token_stats(
    request: Request,
    session_id: str | None = None,
    project_name: str | None = None,
) -> TokenStatsResponse:
    """Get token usage statistics.

    Args:
        request: FastAPI request object
        session_id: Optional session ID to filter by
        project_name: Optional project name to filter by

    Returns:
        Token usage statistics

    Raises:
        HTTPException: If session not found
    """
    from app.routes_sessions import active_agent_sessions

    current_user = request.state.current_user

    # Filter sessions by user
    user_sessions = {
        sid: meta
        for sid, meta in active_agent_sessions.items()
        if meta.get("username") == current_user
    }

    # Apply filters
    if session_id:
        if session_id not in user_sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        filtered_sessions = {session_id: user_sessions[session_id]}
    elif project_name:
        filtered_sessions = {
            sid: meta
            for sid, meta in user_sessions.items()
            if meta.get("project_name") == project_name
        }
    else:
        filtered_sessions = user_sessions

    # Aggregate token usage
    total_input = 0
    total_output = 0
    total_tokens = 0
    model_breakdown: dict[str, dict[str, int]] = {}

    for meta in filtered_sessions.values():
        token_usage = meta.get("token_usage", {})
        input_tokens = token_usage.get("input_tokens", 0)
        output_tokens = token_usage.get("output_tokens", 0)
        tokens = token_usage.get("total_tokens", 0)

        total_input += input_tokens
        total_output += output_tokens
        total_tokens += tokens

        # Track by model
        model = meta.get("model", "unknown")
        if model not in model_breakdown:
            model_breakdown[model] = {
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
            }
        model_breakdown[model]["input_tokens"] += input_tokens
        model_breakdown[model]["output_tokens"] += output_tokens
        model_breakdown[model]["total_tokens"] += tokens

    return TokenStatsResponse(
        input_tokens=total_input,
        output_tokens=total_output,
        total_tokens=total_tokens,
        session_count=len(filtered_sessions),
        model_breakdown=model_breakdown if model_breakdown else None,
    )
