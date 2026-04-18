"""
Agent Orchestrator — LangGraph-based supervisor pattern execution.
Covers AC-005: Hierarquia de Agentes (Supervisor Pattern).
"""

from typing import AsyncIterator

import litellm


async def execute_agent(
    agent_config: dict,
    workers: list[dict],
    message: str,
    tenant_id: str,
    project_id: str = None,
) -> AsyncIterator[dict]:
    """
    Execute an agent or agent hierarchy using LangGraph.
    If the agent has workers, implements supervisor pattern.
    Yields SSE events for streaming.
    """

    agent_name = agent_config.get("name", "Agent")
    model = agent_config.get("model", "gpt-4o-mini")
    system_prompt = agent_config.get("system_prompt", "You are a helpful assistant.")
    temperature = agent_config.get("temperature", 0.7)
    max_tokens = agent_config.get("max_tokens", 4096)

    yield {"type": "agent_start", "agent": agent_name}

    if workers:
        # === SUPERVISOR MODE ===
        worker_descriptions = "\n".join(
            [f"- {w['name']}: {w.get('system_prompt', 'general assistant')[:100]}" for w in workers]
        )

        supervisor_prompt = f"""{system_prompt}

You are a supervisor agent. Analyze the user's request and decide which worker to delegate to.
Available workers:
{worker_descriptions}

Respond with the worker name to delegate to, followed by instructions.
Format: DELEGATE:<worker_name>|<instructions>
If you can answer directly, just respond normally."""

        # Supervisor decides
        response = await litellm.acompletion(
            model=model,
            messages=[
                {"role": "system", "content": supervisor_prompt},
                {"role": "user", "content": message},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            stream=False,
        )

        sup_response = response.choices[0].message.content

        if sup_response.startswith("DELEGATE:"):
            # Parse delegation
            parts = sup_response[9:].split("|", 1)
            worker_name = parts[0].strip()
            instructions = parts[1].strip() if len(parts) > 1 else message

            # Find the worker
            target_worker = next((w for w in workers if w["name"] == worker_name), None)

            if target_worker:
                yield {
                    "type": "agent_delegate",
                    "from": agent_name,
                    "to": worker_name,
                }

                # Execute worker with streaming
                async for event in _execute_single_agent(
                    target_worker, instructions, tenant_id, project_id
                ):
                    yield event
            else:
                # Worker not found, supervisor answers directly
                yield {"type": "token", "content": sup_response, "agent": agent_name}
        else:
            # Supervisor answers directly
            yield {"type": "token", "content": sup_response, "agent": agent_name}

        total_tokens = response.usage.total_tokens if response.usage else 0
        yield {"type": "done", "total_tokens": total_tokens, "cost": 0}

    else:
        # === SINGLE AGENT MODE ===
        async for event in _execute_single_agent(
            agent_config, message, tenant_id, project_id
        ):
            yield event


async def _execute_single_agent(
    agent_config: dict,
    message: str,
    tenant_id: str,
    project_id: str = None,
) -> AsyncIterator[dict]:
    """Execute a single agent with streaming."""
    agent_name = agent_config.get("name", "Agent")
    model = agent_config.get("model", "gpt-4o-mini")
    system_prompt = agent_config.get("system_prompt", "You are a helpful assistant.")
    temperature = agent_config.get("temperature", 0.7)
    max_tokens = agent_config.get("max_tokens", 4096)

    yield {"type": "agent_start", "agent": agent_name}

    # Check if RAG skill is available
    skills = agent_config.get("skills", [])
    context = ""
    if "document_search" in skills and project_id:
        try:
            from app.services.rag_pipeline import search_documents
            docs = await search_documents(message, tenant_id, project_id, top_k=3)
            if docs:
                context = "\n\n---\nRelevant documents:\n"
                for i, doc in enumerate(docs, 1):
                    context += f"\n[{i}] {doc['content'][:500]}\n(Source: {doc.get('filename', 'unknown')})\n"

                yield {
                    "type": "tool_call",
                    "tool": "document_search",
                    "input": message[:100],
                }
                yield {"type": "tool_result", "tool": "document_search", "docs": len(docs)}
        except ImportError:
            pass

    full_prompt = system_prompt
    if context:
        full_prompt += f"\n\nUse the following context to answer:{context}"

    # Stream response
    response = await litellm.acompletion(
        model=model,
        messages=[
            {"role": "system", "content": full_prompt},
            {"role": "user", "content": message},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
        stream=True,
    )

    total_content = ""
    async for chunk in response:
        delta = chunk.choices[0].delta
        if delta.content:
            total_content += delta.content
            yield {"type": "token", "content": delta.content, "agent": agent_name}

    total_tokens = 0
    yield {"type": "done", "total_tokens": total_tokens, "cost": 0}
