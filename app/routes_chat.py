"""Chat API routes with SSE streaming."""

import json
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.agent_client import get_client
from app.routes_sessions import active_agent_sessions

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatSendRequest(BaseModel):
    """Request model for sending chat messages."""

    session_id: str = Field(..., description="Session ID to send message to")
    message: str = Field(..., min_length=1, description="Message to send")
    model: str | None = Field(None, description="Optional model override")


async def generate_sse_stream(
    session_id: str,
    message: str,
    model: str,
    working_dir: str,
) -> Any:
    """Generate SSE stream for chat response.

    Args:
        session_id: Session ID
        message: User message
        model: Claude model to use
        working_dir: Working directory for agent

    Yields:
        SSE formatted events
    """
    try:
        # Get Claude client
        client = get_client(working_dir=working_dir)

        # Send message and get response
        response = client.send_message(message=message, model=model)

        # Stream text content
        if response["text"]:
            # Split text into chunks for streaming effect
            text = response["text"]
            chunk_size = 50
            for i in range(0, len(text), chunk_size):
                chunk = text[i : i + chunk_size]
                event_data = json.dumps({"type": "text", "content": chunk})
                yield f"data: {event_data}\n\n"

        # Send final done event with token stats
        done_data = json.dumps(
            {
                "type": "done",
                "usage": response["usage"],
                "model": response["model"],
                "stop_reason": response["stop_reason"],
            }
        )
        yield f"data: {done_data}\n\n"

    except Exception as e:
        error_data = json.dumps({"type": "error", "message": str(e)})
        yield f"data: {error_data}\n\n"


@router.post("/send")
async def send_message(request: Request, chat_request: ChatSendRequest) -> StreamingResponse:
    """Send a chat message and receive streaming response.

    Args:
        request: FastAPI request with authenticated user
        chat_request: Chat message request

    Returns:
        SSE streaming response

    Raises:
        HTTPException: 404 if session not found, 403 if not authorized
    """
    username = request.state.current_user
    session_id = chat_request.session_id

    # Check if session exists
    if session_id not in active_agent_sessions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found",
        )

    # Check if user owns the session
    session_metadata = active_agent_sessions[session_id]
    if session_metadata["username"] != username:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access this session",
        )

    # Use session's model or override
    model = chat_request.model or session_metadata["model"]
    working_dir = session_metadata["working_dir"]

    # Return SSE stream
    return StreamingResponse(
        generate_sse_stream(
            session_id=session_id,
            message=chat_request.message,
            model=model,
            working_dir=working_dir,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
