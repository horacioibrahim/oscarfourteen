"""
Tests for Health endpoint.
"""

import pytest


@pytest.mark.asyncio
async def test_health_check(client):
    """GET /health returns 200 OK."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "scaffold-ai"
