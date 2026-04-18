"""
Tests for Agents API — Covers AC-004 and AC-005.
AC-004: Configuracao de Agentes AI via Interface Web.
AC-005: Hierarquia de Agentes (Supervisor Pattern).
"""

import pytest


@pytest.mark.asyncio
class TestAgentsCRUD:
    """AC-004: Agent configuration via API."""

    async def test_create_agent(self, client, auth_headers):
        """Create an AI agent returns 201."""
        response = await client.post("/api/agents", json={
            "name": "Analista Junior",
            "model": "gpt-4o-mini",
            "system_prompt": "Voce e um analista juridico junior.",
            "temperature": 0.3,
            "max_tokens": 2048,
            "skills": ["document_search", "summarize"],
        }, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Analista Junior"
        assert data["model"] == "gpt-4o-mini"
        assert "document_search" in data["skills"]

    async def test_list_agents(self, client, auth_headers):
        """List agents for the current tenant."""
        await client.post("/api/agents", json={
            "name": "Agent A",
            "model": "gpt-4o",
        }, headers=auth_headers)
        await client.post("/api/agents", json={
            "name": "Agent B",
            "model": "claude-3-5-sonnet-20241022",
        }, headers=auth_headers)

        response = await client.get("/api/agents", headers=auth_headers)
        assert response.status_code == 200
        assert len(response.json()["agents"]) >= 2

    async def test_update_agent(self, client, auth_headers):
        """Update agent configuration."""
        create = await client.post("/api/agents", json={
            "name": "Updatable Agent",
            "model": "gpt-4o-mini",
        }, headers=auth_headers)
        agent_id = create.json()["id"]

        response = await client.put(f"/api/agents/{agent_id}", json={
            "name": "Updated Agent",
            "temperature": 0.1,
            "skills": ["code_review"],
        }, headers=auth_headers)
        assert response.status_code == 200

    async def test_delete_agent(self, client, auth_headers):
        """Delete an agent."""
        create = await client.post("/api/agents", json={
            "name": "To Delete",
            "model": "gpt-4o-mini",
        }, headers=auth_headers)
        agent_id = create.json()["id"]

        response = await client.delete(f"/api/agents/{agent_id}", headers=auth_headers)
        assert response.status_code == 200


@pytest.mark.asyncio
class TestAgentHierarchy:
    """AC-005: Supervisor → Worker hierarchy."""

    async def test_create_hierarchy(self, client, auth_headers):
        """Create supervisor with workers."""
        # Create supervisor
        sup = await client.post("/api/agents", json={
            "name": "Supervisor",
            "model": "gpt-4o",
            "system_prompt": "Voce e um supervisor. Delegue tarefas.",
            "skills": ["delegate"],
        }, headers=auth_headers)
        sup_id = sup.json()["id"]

        # Create workers under supervisor
        w1 = await client.post("/api/agents", json={
            "name": "Worker Pesquisa",
            "model": "gpt-4o-mini",
            "supervisor_id": sup_id,
            "skills": ["document_search"],
        }, headers=auth_headers)
        assert w1.status_code == 201
        assert w1.json()["supervisor_id"] == sup_id

        w2 = await client.post("/api/agents", json={
            "name": "Worker Analise",
            "model": "gpt-4o-mini",
            "supervisor_id": sup_id,
            "skills": ["data_analysis"],
        }, headers=auth_headers)
        assert w2.status_code == 201

    async def test_get_agent_with_workers(self, client, auth_headers):
        """Getting a supervisor returns its workers."""
        sup = await client.post("/api/agents", json={
            "name": "Boss",
            "model": "gpt-4o",
        }, headers=auth_headers)
        sup_id = sup.json()["id"]

        await client.post("/api/agents", json={
            "name": "Minion 1",
            "model": "gpt-4o-mini",
            "supervisor_id": sup_id,
        }, headers=auth_headers)
        await client.post("/api/agents", json={
            "name": "Minion 2",
            "model": "gpt-4o-mini",
            "supervisor_id": sup_id,
        }, headers=auth_headers)

        response = await client.get(f"/api/agents/{sup_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["workers"]) == 2

    async def test_get_hierarchy_tree(self, client, auth_headers):
        """Get full hierarchy tree from root agent."""
        sup = await client.post("/api/agents", json={
            "name": "Root",
            "model": "gpt-4o",
        }, headers=auth_headers)
        sup_id = sup.json()["id"]

        await client.post("/api/agents", json={
            "name": "Leaf",
            "model": "gpt-4o-mini",
            "supervisor_id": sup_id,
        }, headers=auth_headers)

        response = await client.get(f"/api/agents/{sup_id}/hierarchy", headers=auth_headers)
        assert response.status_code == 200
        tree = response.json()
        assert tree["name"] == "Root"
        assert len(tree["workers"]) >= 1

    async def test_delete_supervisor_unlinks_workers(self, client, auth_headers):
        """Deleting a supervisor unlinks its workers."""
        sup = await client.post("/api/agents", json={
            "name": "Doomed Boss",
            "model": "gpt-4o",
        }, headers=auth_headers)
        sup_id = sup.json()["id"]

        w = await client.post("/api/agents", json={
            "name": "Orphan Worker",
            "model": "gpt-4o-mini",
            "supervisor_id": sup_id,
        }, headers=auth_headers)
        worker_id = w.json()["id"]

        # Delete supervisor
        await client.delete(f"/api/agents/{sup_id}", headers=auth_headers)

        # Worker should now have no supervisor
        worker = await client.get(f"/api/agents/{worker_id}", headers=auth_headers)
        assert worker.status_code == 200
        assert worker.json()["supervisor_id"] is None

    async def test_invalid_supervisor_id(self, client, auth_headers):
        """Creating agent with non-existent supervisor returns 404."""
        from bson import ObjectId
        fake_id = str(ObjectId())
        response = await client.post("/api/agents", json={
            "name": "Orphan",
            "model": "gpt-4o-mini",
            "supervisor_id": fake_id,
        }, headers=auth_headers)
        assert response.status_code == 404
