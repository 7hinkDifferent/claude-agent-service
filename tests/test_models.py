"""Tests for models API endpoints."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_list_models() -> None:
    """Test listing available models."""
    response = client.get("/api/models/list")

    assert response.status_code == 200
    data = response.json()
    assert "models" in data
    assert len(data["models"]) == 3

    # Check Opus model
    opus = next(m for m in data["models"] if m["id"] == "claude-opus-4-6")
    assert opus["name"] == "Claude Opus 4.6"
    assert "complex tasks" in opus["description"]

    # Check Sonnet model
    sonnet = next(m for m in data["models"] if m["id"] == "claude-sonnet-4-6")
    assert sonnet["name"] == "Claude Sonnet 4.6"
    assert "Balanced" in sonnet["description"]

    # Check Haiku model
    haiku = next(m for m in data["models"] if m["id"] == "claude-haiku-4-5")
    assert haiku["name"] == "Claude Haiku 4.5"
    assert "Fastest" in haiku["description"]


def test_list_models_no_auth_required() -> None:
    """Test that models list doesn't require authentication."""
    # This endpoint should be public
    response = client.get("/api/models/list")
    assert response.status_code == 200
