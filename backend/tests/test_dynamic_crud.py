"""
Tests for Schema Registry + Dynamic CRUD — Covers AC-003: CRUD Dinamico via JSON-Schema.
Tests: schema creation, validation, dynamic CRUD operations, pagination, search.
"""

import pytest

PROCESS_SCHEMA = {
    "type": "object",
    "required": ["titulo", "numero"],
    "properties": {
        "titulo": {"type": "string", "title": "Titulo", "maxLength": 200},
        "numero": {"type": "string", "title": "Numero"},
        "status": {
            "type": "string",
            "title": "Status",
            "enum": ["ativo", "arquivado", "suspenso"],
            "default": "ativo",
        },
        "valor": {"type": "number", "title": "Valor da Causa", "minimum": 0},
    },
}


@pytest.mark.asyncio
class TestSchemaRegistry:
    """AC-003: Schema definition and validation."""

    async def test_create_schema(self, client, auth_headers):
        """Create an entity schema returns 201."""
        response = await client.post("/api/schemas", json={
            "name": "processo",
            "display_name": "Processo Judicial",
            "icon": "Scale",
            "schema": PROCESS_SCHEMA,
            "table_columns": ["numero", "titulo", "status"],
            "searchable_fields": ["titulo", "numero"],
        }, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "processo"
        assert data["display_name"] == "Processo Judicial"

    async def test_create_duplicate_schema(self, client, auth_headers):
        """Cannot create schema with same name in same tenant."""
        payload = {
            "name": "duplicado",
            "display_name": "Dup",
            "schema": PROCESS_SCHEMA,
        }
        await client.post("/api/schemas", json=payload, headers=auth_headers)
        response = await client.post("/api/schemas", json=payload, headers=auth_headers)
        assert response.status_code == 409

    async def test_create_invalid_schema(self, client, auth_headers):
        """Invalid JSON-Schema is rejected."""
        response = await client.post("/api/schemas", json={
            "name": "bad_schema",
            "display_name": "Bad",
            "schema": {"type": "invalid_type"},
        }, headers=auth_headers)
        assert response.status_code == 422

    async def test_list_schemas(self, client, auth_headers):
        """List schemas for the current tenant."""
        await client.post("/api/schemas", json={
            "name": "entity_a",
            "display_name": "Entity A",
            "schema": PROCESS_SCHEMA,
        }, headers=auth_headers)

        response = await client.get("/api/schemas", headers=auth_headers)
        assert response.status_code == 200
        assert len(response.json()["schemas"]) >= 1

    async def test_get_schema_by_name(self, client, auth_headers):
        """Get a specific schema by name."""
        await client.post("/api/schemas", json={
            "name": "specific",
            "display_name": "Specific Entity",
            "schema": PROCESS_SCHEMA,
        }, headers=auth_headers)

        response = await client.get("/api/schemas/specific", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["name"] == "specific"

    async def test_get_nonexistent_schema(self, client, auth_headers):
        """Getting a non-existent schema returns 404."""
        response = await client.get("/api/schemas/nonexistent", headers=auth_headers)
        assert response.status_code == 404

    async def test_schema_name_validation(self, client, auth_headers):
        """Schema name must be lowercase alphanumeric with underscores."""
        response = await client.post("/api/schemas", json={
            "name": "Invalid Name!",
            "display_name": "Bad Name",
            "schema": PROCESS_SCHEMA,
        }, headers=auth_headers)
        assert response.status_code == 422


@pytest.mark.asyncio
class TestDynamicCRUD:
    """AC-003: Dynamic CRUD endpoints generated from JSON-Schema."""

    async def _create_schema(self, client, auth_headers):
        """Helper to create a schema for dynamic CRUD tests."""
        await client.post("/api/schemas", json={
            "name": "tarefa",
            "display_name": "Tarefa",
            "schema": {
                "type": "object",
                "required": ["titulo"],
                "properties": {
                    "titulo": {"type": "string", "maxLength": 200},
                    "descricao": {"type": "string"},
                    "prioridade": {"type": "integer", "minimum": 1, "maximum": 5},
                },
            },
            "searchable_fields": ["titulo", "descricao"],
        }, headers=auth_headers)

    async def test_create_record(self, client, auth_headers):
        """Create a dynamic record returns 201."""
        await self._create_schema(client, auth_headers)

        response = await client.post("/api/dynamic/tarefa", json={
            "titulo": "Implementar login",
            "descricao": "Criar tela de login com JWT",
            "prioridade": 3,
        }, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["titulo"] == "Implementar login"
        assert "id" in data

    async def test_create_record_validation_error(self, client, auth_headers):
        """Record that violates JSON-Schema is rejected."""
        await self._create_schema(client, auth_headers)

        response = await client.post("/api/dynamic/tarefa", json={
            "descricao": "Missing required titulo field",
        }, headers=auth_headers)
        assert response.status_code == 422

    async def test_create_record_nonexistent_entity(self, client, auth_headers):
        """Creating a record for non-existent entity returns 404."""
        response = await client.post("/api/dynamic/nonexistent", json={
            "field": "value",
        }, headers=auth_headers)
        assert response.status_code == 404

    async def test_list_records_with_pagination(self, client, auth_headers):
        """List records with pagination."""
        await self._create_schema(client, auth_headers)

        # Create 3 records
        for i in range(3):
            await client.post("/api/dynamic/tarefa", json={
                "titulo": f"Tarefa {i}",
                "prioridade": i + 1,
            }, headers=auth_headers)

        response = await client.get(
            "/api/dynamic/tarefa?page=1&limit=2",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 2
        assert data["total"] == 3
        assert "schema" in data

    async def test_get_record_by_id(self, client, auth_headers):
        """Get a specific record by ID."""
        await self._create_schema(client, auth_headers)

        create = await client.post("/api/dynamic/tarefa", json={
            "titulo": "Get by ID",
        }, headers=auth_headers)
        record_id = create.json()["id"]

        response = await client.get(
            f"/api/dynamic/tarefa/{record_id}",
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["titulo"] == "Get by ID"

    async def test_update_record(self, client, auth_headers):
        """Update a dynamic record."""
        await self._create_schema(client, auth_headers)

        create = await client.post("/api/dynamic/tarefa", json={
            "titulo": "Original",
            "prioridade": 1,
        }, headers=auth_headers)
        record_id = create.json()["id"]

        response = await client.put(
            f"/api/dynamic/tarefa/{record_id}",
            json={"titulo": "Updated", "prioridade": 5},
            headers=auth_headers,
        )
        assert response.status_code == 200

    async def test_delete_record_soft(self, client, auth_headers):
        """Delete performs soft delete."""
        await self._create_schema(client, auth_headers)

        create = await client.post("/api/dynamic/tarefa", json={
            "titulo": "To Delete",
        }, headers=auth_headers)
        record_id = create.json()["id"]

        response = await client.delete(
            f"/api/dynamic/tarefa/{record_id}",
            headers=auth_headers,
        )
        assert response.status_code == 200

        # Record should not appear in list
        listing = await client.get("/api/dynamic/tarefa", headers=auth_headers)
        ids = [item["id"] for item in listing.json()["items"]]
        assert record_id not in ids
