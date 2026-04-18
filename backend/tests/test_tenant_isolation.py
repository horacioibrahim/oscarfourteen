"""
Tests for Tenant Isolation — Covers AC-007: Isolamento Multi-Tenant de Dados.
Cross-tenant penetration tests: user from Tenant A cannot access Tenant B data.
"""

import pytest
from app.core.tenant import set_tenant_id, _tenant_id_ctx


@pytest.mark.asyncio
class TestTenantIsolationMenus:
    """AC-007: Tenant A menus are NOT visible to Tenant B."""

    async def test_menus_isolated_between_tenants(self, client, auth_headers, auth_headers_tenant_b):
        """Menus created by Tenant A are not visible to Tenant B."""
        # Tenant A creates a menu
        await client.post("/api/menus", json={
            "label": "Secret Menu A",
            "icon": "Lock",
            "route": "/secret-a",
            "order": 0,
        }, headers=auth_headers)

        # Tenant B should NOT see Tenant A's menus
        response = await client.get("/api/menus", headers=auth_headers_tenant_b)
        assert response.status_code == 200
        labels = [item["label"] for item in response.json()["items"]]
        assert "Secret Menu A" not in labels


@pytest.mark.asyncio
class TestTenantIsolationSchemas:
    """AC-007: Tenant A schemas are NOT visible to Tenant B."""

    async def test_schemas_isolated_between_tenants(self, client, auth_headers, auth_headers_tenant_b):
        """Schemas created by Tenant A are not visible to Tenant B."""
        # Tenant A creates a schema
        await client.post("/api/schemas", json={
            "name": "secret_entity",
            "display_name": "Secret Entity",
            "schema": {
                "type": "object",
                "properties": {"data": {"type": "string"}},
            },
        }, headers=auth_headers)

        # Tenant B should NOT see Tenant A's schemas
        response_b = await client.get("/api/schemas", headers=auth_headers_tenant_b)
        names = [s["name"] for s in response_b.json()["schemas"]]
        assert "secret_entity" not in names

    async def test_tenant_b_cannot_get_tenant_a_schema(self, client, auth_headers, auth_headers_tenant_b):
        """Tenant B cannot access Tenant A's schema by name."""
        # Tenant A creates
        await client.post("/api/schemas", json={
            "name": "private_model",
            "display_name": "Private",
            "schema": {"type": "object", "properties": {"x": {"type": "string"}}},
        }, headers=auth_headers)

        # Tenant B tries to access
        response = await client.get("/api/schemas/private_model", headers=auth_headers_tenant_b)
        assert response.status_code == 404


@pytest.mark.asyncio
class TestTenantIsolationAgents:
    """AC-007: Tenant A agents are NOT visible to Tenant B."""

    async def test_agents_isolated_between_tenants(self, client, auth_headers, auth_headers_tenant_b):
        """Agents created by Tenant A are not visible to Tenant B."""
        # Tenant A creates an agent
        await client.post("/api/agents", json={
            "name": "Secret Agent A",
            "model": "gpt-4o",
            "system_prompt": "Top secret.",
        }, headers=auth_headers)

        # Tenant B should NOT see Tenant A's agents
        response_b = await client.get("/api/agents", headers=auth_headers_tenant_b)
        names = [a["name"] for a in response_b.json()["agents"]]
        assert "Secret Agent A" not in names


@pytest.mark.asyncio
class TestTenantIsolationDocuments:
    """AC-007: Tenant A documents are NOT visible to Tenant B."""

    async def test_documents_isolated_between_tenants(self, client, auth_headers, auth_headers_tenant_b):
        """Documents uploaded by Tenant A are not visible to Tenant B."""
        from io import BytesIO

        # Tenant A uploads a document
        await client.post(
            "/api/documents/upload",
            files={"file": ("secret.txt", BytesIO(b"classified data"), "text/plain")},
            headers=auth_headers,
        )

        # Tenant B should NOT see Tenant A's documents
        response_b = await client.get("/api/documents", headers=auth_headers_tenant_b)
        filenames = [d["filename"] for d in response_b.json()["items"]]
        assert "secret.txt" not in filenames


@pytest.mark.asyncio
class TestTenantIsolationDynamicData:
    """AC-007: Tenant A dynamic records are NOT accessible to Tenant B."""

    async def test_dynamic_records_isolated(self, client, auth_headers, auth_headers_tenant_b):
        """Dynamic records from Tenant A are not visible to Tenant B."""
        # Tenant A creates schema + record
        await client.post("/api/schemas", json={
            "name": "confidential",
            "display_name": "Confidential",
            "schema": {
                "type": "object",
                "required": ["data"],
                "properties": {"data": {"type": "string"}},
            },
        }, headers=auth_headers)

        await client.post("/api/dynamic/confidential", json={
            "data": "secret info from tenant A",
        }, headers=auth_headers)

        # Tenant B tries to access — entity won't exist for them
        response = await client.get("/api/dynamic/confidential", headers=auth_headers_tenant_b)
        # Schema doesn't exist for Tenant B, so 404
        assert response.status_code == 404


@pytest.mark.asyncio
class TestTenantContextMiddleware:
    """AC-007: Tenant context and middleware behavior."""

    def test_tenant_context_isolation(self):
        """Tenant context does not leak between requests."""
        set_tenant_id("tenant-1")
        from app.core.tenant import get_tenant_id
        assert get_tenant_id() == "tenant-1"

        # Reset
        _tenant_id_ctx.set(None)

        # Should raise after reset
        with pytest.raises(Exception):
            get_tenant_id()

    def test_tenant_filter_injects_id(self):
        """tenant_filter() injects tenant_id into queries."""
        set_tenant_id("tenant-xyz")
        from app.core.tenant import tenant_filter

        query = {"name": "test"}
        result = tenant_filter(query)
        assert result["tenant_id"] == "tenant-xyz"
        assert result["name"] == "test"

        _tenant_id_ctx.set(None)
