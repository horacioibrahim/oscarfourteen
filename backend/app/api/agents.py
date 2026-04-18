"""
Agents API — CRUD for AI agents with LLM configuration.
Covers AC-004: Configuracao de Agentes AI via Interface Web.
Covers AC-005: Hierarquia de Agentes (Supervisor Pattern).
"""

from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.database import get_mongo_db
from app.core.security import get_current_user

router = APIRouter()


class AgentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    model: str = Field(default="gpt-4o-mini", max_length=100)
    system_prompt: str = Field(default="You are a helpful assistant.")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096, ge=1, le=128000)
    skills: list[str] = Field(default_factory=list)
    supervisor_id: Optional[str] = None
    project_id: Optional[str] = None


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    model: Optional[str] = None
    system_prompt: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    skills: Optional[list[str]] = None
    supervisor_id: Optional[str] = None


def _serialize(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc


@router.get("")
async def list_agents(
    project_id: Optional[str] = None,
    current_user=Depends(get_current_user),
):
    """List all agents for the current tenant, optionally filtered by project."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    query = {"tenant_id": tenant_id}
    if project_id:
        query["project_id"] = project_id

    cursor = db.agents.find(query).sort("name", 1)
    items = []
    async for doc in cursor:
        items.append(_serialize(doc))

    return {"agents": items}


@router.get("/{agent_id}")
async def get_agent(agent_id: str, current_user=Depends(get_current_user)):
    """Get a specific agent by ID."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    doc = await db.agents.find_one({"_id": ObjectId(agent_id), "tenant_id": tenant_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")

    # Fetch workers if supervisor
    workers = []
    async for w in db.agents.find({"supervisor_id": agent_id, "tenant_id": tenant_id}):
        workers.append(_serialize(w))

    result = _serialize(doc)
    result["workers"] = workers
    return result


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_agent(body: AgentCreate, current_user=Depends(get_current_user)):
    """Create a new AI agent."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    # Validate supervisor exists if provided
    if body.supervisor_id:
        sup = await db.agents.find_one(
            {"_id": ObjectId(body.supervisor_id), "tenant_id": tenant_id}
        )
        if not sup:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Supervisor agent not found",
            )

    doc = {
        **body.model_dump(),
        "tenant_id": tenant_id,
        "created_by": current_user.id,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }

    result = await db.agents.insert_one(doc)
    doc["id"] = str(result.inserted_id)
    doc.pop("_id", None)

    return doc


@router.put("/{agent_id}")
async def update_agent(
    agent_id: str, body: AgentUpdate, current_user=Depends(get_current_user)
):
    """Update an existing agent."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    update_data = {k: v for k, v in body.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc)

    result = await db.agents.update_one(
        {"_id": ObjectId(agent_id), "tenant_id": tenant_id},
        {"$set": update_data},
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")

    return {"ok": True}


@router.delete("/{agent_id}")
async def delete_agent(agent_id: str, current_user=Depends(get_current_user)):
    """Delete an agent and unlink any workers referencing it as supervisor."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    result = await db.agents.delete_one(
        {"_id": ObjectId(agent_id), "tenant_id": tenant_id}
    )

    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")

    # Unlink workers that had this agent as supervisor
    await db.agents.update_many(
        {"supervisor_id": agent_id, "tenant_id": tenant_id},
        {"$set": {"supervisor_id": None}},
    )

    return {"ok": True}


@router.get("/{agent_id}/hierarchy")
async def get_hierarchy(agent_id: str, current_user=Depends(get_current_user)):
    """Get the full hierarchy tree starting from an agent (useful for visualization)."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    async def _build_tree(aid: str) -> dict:
        doc = await db.agents.find_one({"_id": ObjectId(aid), "tenant_id": tenant_id})
        if not doc:
            return None
        node = _serialize(doc)
        node["workers"] = []
        async for w in db.agents.find({"supervisor_id": aid, "tenant_id": tenant_id}):
            child = await _build_tree(str(w["_id"]))
            if child:
                node["workers"].append(child)
        return node

    tree = await _build_tree(agent_id)
    if not tree:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")

    return tree
