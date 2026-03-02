"""Chat API routes with SSE streaming."""

import json
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.agent_client import get_client
from app.routes_sessions import active_agent_sessions
from app.sessions import save_session_file

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatSendRequest(BaseModel):
    """Request model for sending chat messages."""

    session_id: str = Field(..., description="Session ID to send message to")
    message: str = Field(..., min_length=1, description="Message to send")
    model: str | None = Field(None, description="Optional model override")


class ChatHistoryResponse(BaseModel):
    """Response model for chat history."""

    session_id: str
    messages: list[dict[str, Any]]
    total: int
    limit: int
    offset: int
    created_at: str
    message_count: int
    total_tokens: int


async def generate_sse_stream(
    session_id: str,
    message: str,
    model: str,
    working_dir: str,
    session_metadata: dict[str, Any],
) -> Any:
    """Generate SSE stream for chat response.

    Args:
        session_id: Session ID
        message: User message
        model: Claude model to use
        working_dir: Working directory for agent
        session_metadata: Session metadata dict to update

    Yields:
        SSE formatted events
    """
    try:
        # Save user message to session history
        user_message = {
            "role": "user",
            "content": message,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        session_metadata["messages"].append(user_message)

        # Get Claude client
        client = get_client(working_dir=working_dir)

        # Send message and get response
        response = client.send_message(message=message, model=model)

        # Collect full response text for saving
        full_response_text = response["text"]

        # Stream text content
        if full_response_text:
            # Split text into chunks for streaming effect
            chunk_size = 50
            for i in range(0, len(full_response_text), chunk_size):
                chunk = full_response_text[i : i + chunk_size]
                event_data = json.dumps({"type": "text", "content": chunk})
                yield f"data: {event_data}\n\n"

        # Save assistant response to session history
        assistant_message = {
            "role": "assistant",
            "content": full_response_text,
            "timestamp": datetime.now(UTC).isoformat(),
            "model": response["model"],
            "usage": response["usage"],
            "stop_reason": response["stop_reason"],
        }
        session_metadata["messages"].append(assistant_message)

        # Update token usage
        session_metadata["token_usage"]["input_tokens"] += response["usage"]["input_tokens"]
        session_metadata["token_usage"]["output_tokens"] += response["usage"]["output_tokens"]
        session_metadata["token_usage"]["total_tokens"] += response["usage"]["total_tokens"]

        # Persist to disk
        session_hash = session_metadata["session_hash"]
        save_session_file(session_hash, session_metadata)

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
            session_metadata=session_metadata,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/history")
async def get_chat_history(
    request: Request,
    session_id: str = Query(..., description="Session ID to retrieve history from"),
    limit: int = Query(50, ge=1, le=500, description="Maximum number of messages to return"),
    offset: int = Query(0, ge=0, description="Number of messages to skip"),
) -> ChatHistoryResponse:
    """Retrieve chat history for a session.

    Args:
        request: FastAPI request with authenticated user
        session_id: Session ID to retrieve history from
        limit: Maximum number of messages to return (1-500)
        offset: Number of messages to skip

    Returns:
        Chat history response with paginated messages

    Raises:
        HTTPException: 404 if session not found, 403 if not authorized
    """
    username = request.state.current_user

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

    # Get messages from session metadata
    all_messages = session_metadata.get("messages", [])
    total = len(all_messages)

    # Apply pagination
    paginated_messages = all_messages[offset : offset + limit]

    # Calculate total tokens from session metadata
    total_tokens = session_metadata.get("total_tokens", 0)

    return ChatHistoryResponse(
        session_id=session_id,
        messages=paginated_messages,
        total=total,
        limit=limit,
        offset=offset,
        created_at=session_metadata["created_at"],
        message_count=total,
        total_tokens=total_tokens,
    )
