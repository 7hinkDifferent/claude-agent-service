"""Claude Agent SDK client wrapper."""

import os
from typing import Any

from anthropic import Anthropic


class ClaudeSDKClient:
    """Wrapper for Claude Agent SDK client."""

    def __init__(self, api_key: str | None = None, working_dir: str | None = None) -> None:
        """Initialize Claude SDK client.

        Args:
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
            working_dir: Working directory for agent operations

        Raises:
            ValueError: If API key is not provided and not in environment
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError(
                "API key must be provided or set in ANTHROPIC_API_KEY environment variable"
            )

        self.working_dir = working_dir
        self.client = Anthropic(api_key=self.api_key)

    def send_message(
        self,
        message: str,
        model: str = "claude-opus-4-6",
        max_tokens: int = 4096,
    ) -> dict[str, Any]:
        """Send a message to Claude and get a response.

        Args:
            message: The message to send
            model: Claude model to use
            max_tokens: Maximum tokens in response

        Returns:
            Dictionary with response text and metadata

        Raises:
            Exception: If API call fails
        """
        try:
            response = self.client.messages.create(
                model=model,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": message}],
            )

            # Extract text content from response
            text_content = ""
            for block in response.content:
                if hasattr(block, "text"):
                    text_content += block.text

            return {
                "text": text_content,
                "model": response.model,
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.input_tokens + response.usage.output_tokens,
                },
                "stop_reason": response.stop_reason,
            }
        except Exception as e:
            raise Exception(f"Failed to send message to Claude: {str(e)}") from e


def get_client(working_dir: str, api_key: str | None = None) -> ClaudeSDKClient:
    """Get or create a Claude SDK client.

    Args:
        working_dir: Working directory for agent operations
        api_key: Optional API key (defaults to environment variable)

    Returns:
        ClaudeSDKClient instance

    Raises:
        ValueError: If API key is not available
    """
    return ClaudeSDKClient(api_key=api_key, working_dir=working_dir)
