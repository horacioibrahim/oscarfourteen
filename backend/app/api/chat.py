"""
Chat API — Streaming chat with AI agents via LangGraph.
Covers AC-005: Hierarquia de Agentes (chat execution).
"""

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from bson import ObjectId

from app.core.database import get_mongo_db
from app.core.security import get_current_user

router = APIRouter()


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=10000)
    agent_id: str
    project_id: Optional[str] = None
    conversation_id: Optional[str] = None


@router.post("")
async def chat(body: ChatRequest, current_user=Depends(get_current_user)):
    """
    Send a message to an AI agent and receive a streamed response (SSE).
    If the agent is a supervisor, it will delegate to workers via LangGraph.
    """
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    # Fetch agent config
    agent_doc = await db.agents.find_one(
        {"_id": ObjectId(body.agent_id), "tenant_id": tenant_id}
    )
    if not agent_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")

    # Fetch workers if supervisor
    workers = []
    async for w in db.agents.find(
        {"supervisor_id": body.agent_id, "tenant_id": tenant_id}
    ):
        w["id"] = str(w.pop("_id"))
        workers.append(w)

    async def _stream():
        """SSE stream generator."""
        try:
            # Import here to keep module lightweight if AI deps not installed
            from app.services.agent_orchestrator import execute_agent

            async for event in execute_agent(
                agent_config=agent_doc,
                workers=workers,
                message=body.message,
                tenant_id=tenant_id,
                project_id=body.project_id,
            ):
                yield f"data: {json.dumps(event)}\n\n"

            yield "data: [DONE]\n\n"

        except ImportError:
            # Fallback: echo response for development without AI deps
            yield f'data: {json.dumps({"type": "agent_start", "agent": agent_doc["name"]})}\n\n'
            yield f'data: {json.dumps({"type": "token", "content": f"[Dev mode] Echo: {body.message}", "agent": agent_doc["name"]})}\n\n'
            yield f'data: {json.dumps({"type": "done", "total_tokens": 0, "cost": 0})}\n\n'
            yield "data: [DONE]\n\n"

        except Exception as e:
            yield f'data: {json.dumps({"type": "error", "message": str(e)})}\n\n'
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        _stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
