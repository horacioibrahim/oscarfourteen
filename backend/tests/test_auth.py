"""
Tests for Auth API — Covers AC-001: Autenticacao JWT Completa.
Tests: register, login, refresh, me, duplicate email, wrong password, invalid token.
"""

import pytest


@pytest.mark.asyncio
class TestAuthRegister:
    """AC-001: User registration with JWT."""

    async def test_register_success(self, client):
        """Register a new user returns 201 with tokens."""
        response = await client.post("/api/auth/register", json={
            "name": "John Doe",
            "email": "john@example.com",
            "password": "strongpass123",
            "tenant_name": "John's Company",
        })
        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    async def test_register_duplicate_email(self, client):
        """Cannot register with an existing email."""
        payload = {
            "name": "Jane",
            "email": "jane@example.com",
            "password": "strongpass123",
        }
        await client.post("/api/auth/register", json=payload)
        response = await client.post("/api/auth/register", json=payload)
        assert response.status_code == 409

    async def test_register_weak_password(self, client):
        """Password must be at least 8 characters."""
        response = await client.post("/api/auth/register", json={
            "name": "Test",
            "email": "weak@example.com",
            "password": "short",
        })
        assert response.status_code == 422

    async def test_register_invalid_email(self, client):
        """Email must be valid."""
        response = await client.post("/api/auth/register", json={
            "name": "Test",
            "email": "not-an-email",
            "password": "strongpass123",
        })
        assert response.status_code == 422


@pytest.mark.asyncio
class TestAuthLogin:
    """AC-001: Login with JWT."""

    async def test_login_success(self, client):
        """Login with valid credentials returns tokens."""
        # Register first
        await client.post("/api/auth/register", json={
            "name": "Login User",
            "email": "login@example.com",
            "password": "correctpass123",
        })
        # Login
        response = await client.post("/api/auth/login", json={
            "email": "login@example.com",
            "password": "correctpass123",
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    async def test_login_wrong_password(self, client):
        """Login with wrong password returns 401."""
        await client.post("/api/auth/register", json={
            "name": "Wrong",
            "email": "wrong@example.com",
            "password": "correctpass123",
        })
        response = await client.post("/api/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpassword",
        })
        assert response.status_code == 401

    async def test_login_nonexistent_email(self, client):
        """Login with non-existent email returns 401."""
        response = await client.post("/api/auth/login", json={
            "email": "ghost@example.com",
            "password": "anypass123",
        })
        assert response.status_code == 401


@pytest.mark.asyncio
class TestAuthRefresh:
    """AC-001: Token refresh."""

    async def test_refresh_success(self, client):
        """Refresh with valid refresh token returns new tokens."""
        reg = await client.post("/api/auth/register", json={
            "name": "Refresh User",
            "email": "refresh@example.com",
            "password": "mypassword123",
        })
        refresh_token = reg.json()["refresh_token"]

        response = await client.post("/api/auth/refresh", json={
            "refresh_token": refresh_token,
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    async def test_refresh_with_access_token_fails(self, client):
        """Cannot use access token as refresh token."""
        reg = await client.post("/api/auth/register", json={
            "name": "Bad Refresh",
            "email": "badrefresh@example.com",
            "password": "mypassword123",
        })
        access_token = reg.json()["access_token"]

        response = await client.post("/api/auth/refresh", json={
            "refresh_token": access_token,
        })
        assert response.status_code == 401


@pytest.mark.asyncio
class TestAuthMe:
    """AC-001: Get current user profile."""

    async def test_me_success(self, client, auth_headers):
        """GET /api/auth/me returns current user."""
        response = await client.get("/api/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@scaffold.ai"
        assert data["name"] == "Test User"
        assert data["role"] == "admin"
        assert "tenant_id" in data

    async def test_me_no_token(self, client):
        """GET /api/auth/me without token returns 403."""
        response = await client.get("/api/auth/me")
        assert response.status_code == 403

    async def test_me_invalid_token(self, client):
        """GET /api/auth/me with invalid token returns 401."""
        response = await client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert response.status_code == 401
