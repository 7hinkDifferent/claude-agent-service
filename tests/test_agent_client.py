"""Tests for Claude Agent SDK client wrapper."""

import os
from unittest.mock import MagicMock, patch

import pytest

from app.agent_client import ClaudeSDKClient, get_client


def test_client_init_with_api_key() -> None:
    """Test client initialization with explicit API key."""
    client = ClaudeSDKClient(api_key="test-key", working_dir="/tmp/test")
    assert client.api_key == "test-key"
    assert client.working_dir == "/tmp/test"


def test_client_init_with_env_var() -> None:
    """Test client initialization with environment variable."""
    with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "env-key"}):
        client = ClaudeSDKClient(working_dir="/tmp/test")
        assert client.api_key == "env-key"


def test_client_init_no_api_key() -> None:
    """Test client initialization fails without API key."""
    with patch.dict(os.environ, {}, clear=True):
        with pytest.raises(ValueError, match="API key must be provided"):
            ClaudeSDKClient(working_dir="/tmp/test")


@patch("app.agent_client.Anthropic")
def test_send_message_success(mock_anthropic: MagicMock) -> None:
    """Test successful message sending."""
    # Mock response
    mock_content = MagicMock()
    mock_content.text = "Hello! How can I help you?"

    mock_usage = MagicMock()
    mock_usage.input_tokens = 10
    mock_usage.output_tokens = 20

    mock_response = MagicMock()
    mock_response.content = [mock_content]
    mock_response.model = "claude-opus-4-6"
    mock_response.usage = mock_usage
    mock_response.stop_reason = "end_turn"

    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response
    mock_anthropic.return_value = mock_client

    # Test
    client = ClaudeSDKClient(api_key="test-key")
    result = client.send_message("Hello")

    assert result["text"] == "Hello! How can I help you?"
    assert result["model"] == "claude-opus-4-6"
    assert result["usage"]["input_tokens"] == 10
    assert result["usage"]["output_tokens"] == 20
    assert result["usage"]["total_tokens"] == 30
    assert result["stop_reason"] == "end_turn"

    # Verify API call
    mock_client.messages.create.assert_called_once_with(
        model="claude-opus-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": "Hello"}],
    )


@patch("app.agent_client.Anthropic")
def test_send_message_with_custom_model(mock_anthropic: MagicMock) -> None:
    """Test sending message with custom model."""
    mock_content = MagicMock()
    mock_content.text = "Response"

    mock_usage = MagicMock()
    mock_usage.input_tokens = 5
    mock_usage.output_tokens = 10

    mock_response = MagicMock()
    mock_response.content = [mock_content]
    mock_response.model = "claude-sonnet-4-6"
    mock_response.usage = mock_usage
    mock_response.stop_reason = "end_turn"

    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response
    mock_anthropic.return_value = mock_client

    client = ClaudeSDKClient(api_key="test-key")
    result = client.send_message("Test", model="claude-sonnet-4-6", max_tokens=2000)

    assert result["model"] == "claude-sonnet-4-6"
    mock_client.messages.create.assert_called_once_with(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        messages=[{"role": "user", "content": "Test"}],
    )


@patch("app.agent_client.Anthropic")
def test_send_message_api_error(mock_anthropic: MagicMock) -> None:
    """Test handling of API errors."""
    mock_client = MagicMock()
    mock_client.messages.create.side_effect = Exception("API Error")
    mock_anthropic.return_value = mock_client

    client = ClaudeSDKClient(api_key="test-key")

    with pytest.raises(Exception, match="Failed to send message to Claude"):
        client.send_message("Hello")


def test_get_client() -> None:
    """Test get_client helper function."""
    with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"}):
        client = get_client(working_dir="/tmp/test")
        assert isinstance(client, ClaudeSDKClient)
        assert client.working_dir == "/tmp/test"


def test_get_client_with_api_key() -> None:
    """Test get_client with explicit API key."""
    client = get_client(working_dir="/tmp/test", api_key="explicit-key")
    assert client.api_key == "explicit-key"
