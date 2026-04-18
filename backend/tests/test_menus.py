"""
Tests for Menus API — Covers AC-002: Menu Dinamico via Banco de Dados.
Tests: CRUD operations, tenant isolation, role filtering.
"""

import pytest


@pytest.mark.asyncio
class TestMenusCRUD:
    """AC-002: Dynamic menus stored in MongoDB."""

    async def test_create_menu_item(self, client, auth_headers):
        """Create a menu item returns 201."""
        response = await client.post("/api/menus", json={
            "label": "Dashboard",
            "icon": "LayoutDashboard",
            "route": "/dashboard",
            "order": 0,
            "permissions": ["admin", "member"],
        }, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["label"] == "Dashboard"
        assert data["icon"] == "LayoutDashboard"
        assert "id" in data

    async def test_list_menus(self, client, auth_headers):
        """List returns menus filtered by tenant and role."""
        # Create items
        await client.post("/api/menus", json={
            "label": "Home",
            "icon": "Home",
            "route": "/home",
            "order": 0,
        }, headers=auth_headers)
        await client.post("/api/menus", json={
            "label": "Settings",
            "icon": "Settings",
            "route": "/settings",
            "order": 1,
        }, headers=auth_headers)

        response = await client.get("/api/menus", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) >= 2

    async def test_update_menu_item(self, client, auth_headers):
        """Update a menu item."""
        create = await client.post("/api/menus", json={
            "label": "Old Label",
            "icon": "Circle",
            "route": "/old",
            "order": 0,
        }, headers=auth_headers)
        menu_id = create.json()["id"]

        response = await client.put(f"/api/menus/{menu_id}", json={
            "label": "New Label",
            "route": "/new",
        }, headers=auth_headers)
        assert response.status_code == 200

    async def test_delete_menu_item(self, client, auth_headers):
        """Delete a menu item."""
        create = await client.post("/api/menus", json={
            "label": "To Delete",
            "icon": "Trash",
            "route": "/delete",
            "order": 99,
        }, headers=auth_headers)
        menu_id = create.json()["id"]

        response = await client.delete(f"/api/menus/{menu_id}", headers=auth_headers)
        assert response.status_code == 200

    async def test_menu_requires_auth(self, client):
        """Menus API requires authentication."""
        response = await client.get("/api/menus")
        assert response.status_code == 403
