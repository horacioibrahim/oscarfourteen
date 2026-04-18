# 🤖 Guide: How to Configure Your First AI Agent

This guide walks you through creating AI agents in ScaffoldAi, setting up supervisor hierarchies, and chatting via streaming SSE.

---

## Overview

ScaffoldAi agents are configured via the API and stored in MongoDB. Each agent has:

- **Name** — Human-readable identifier
- **Model** — LLM model via LiteLLM (supports OpenAI, Anthropic, Gemini, Ollama)
- **System Prompt** — Instructions that define the agent's behavior
- **Skills** — Capabilities like `document_search` (RAG)
- **Supervisor** — Optional parent agent for hierarchical delegation

---

## Step 1 — Create a Worker Agent

```bash
curl -X POST http://localhost:8000/api/agents \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Research Assistant",
    "model": "gpt-4o-mini",
    "system_prompt": "You are a research assistant. When asked a question, search through available documents and provide detailed, well-sourced answers. Always cite the document and section where you found the information.",
    "skills": ["document_search"],
    "temperature": 0.3,
    "max_tokens": 2000
  }'
```

Save the returned `id` — you'll need it to build the hierarchy.

---

## Step 2 — Create Another Worker

```bash
curl -X POST http://localhost:8000/api/agents \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Summarizer",
    "model": "gpt-4o-mini",
    "system_prompt": "You are a summarization expert. Take any input text and produce a clear, concise summary with bullet points. Highlight key decisions, action items, and deadlines.",
    "skills": [],
    "temperature": 0.2,
    "max_tokens": 1000
  }'
```

---

## Step 3 — Create a Supervisor Agent

The supervisor decides which worker to delegate to based on the user's query:

```bash
curl -X POST http://localhost:8000/api/agents \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Project Manager",
    "model": "gpt-4o",
    "system_prompt": "You are a project manager AI. Analyze the user request and delegate to the appropriate team member:\n- For research questions or document lookup: delegate to Research Assistant\n- For summarization tasks: delegate to Summarizer\n\nAlways explain which team member you are delegating to and why.",
    "skills": [],
    "temperature": 0.1,
    "max_tokens": 500
  }'
```

---

## Step 4 — Link Workers to Supervisor

Update each worker to set `supervisor_id`:

```bash
# Update Research Assistant
curl -X PUT http://localhost:8000/api/agents/{research_assistant_id} \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"supervisor_id": "{project_manager_id}"}'

# Update Summarizer
curl -X PUT http://localhost:8000/api/agents/{summarizer_id} \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"supervisor_id": "{project_manager_id}"}'
```

---

## Step 5 — Chat with Your Agent Team

Send a message to the supervisor. The response streams via **Server-Sent Events (SSE)**:

```bash
curl -N -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "agent_id": "{project_manager_id}",
    "message": "Find everything about the Q4 budget in our documents"
  }'
```

**SSE Response Stream:**
```
data: {"agent": "Project Manager", "content": "Delegating to Research Assistant..."}
data: {"agent": "Research Assistant", "content": "I found 3 relevant sections..."}
data: {"agent": "Research Assistant", "content": "According to document 'Budget_Q4.pdf'..."}
data: [DONE]
```

---

## Agent Configuration Reference

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | ✅ | Agent display name |
| `model` | string | ✅ | LLM model identifier |
| `system_prompt` | string | ✅ | Behavior instructions |
| `skills` | string[] | — | `["document_search"]` |
| `temperature` | float | — | 0.0–2.0 (default: 0.7) |
| `max_tokens` | int | — | Max response length |
| `supervisor_id` | string | — | Parent agent ID |

---

## Supported Models

ScaffoldAi uses **LiteLLM** as a model gateway, supporting:

| Provider | Models | Config |
|----------|--------|--------|
| **OpenAI** | `gpt-4o`, `gpt-4o-mini`, `gpt-3.5-turbo` | `OPENAI_API_KEY` |
| **Anthropic** | `claude-3-5-sonnet`, `claude-3-haiku` | `ANTHROPIC_API_KEY` |
| **Google** | `gemini-pro`, `gemini-1.5-flash` | `GOOGLE_API_KEY` |
| **Ollama** | `llama3`, `mistral`, `codellama` | Local, no key needed |

---

## Frontend UI

1. Navigate to **http://localhost:3000**
2. Click **"Agents"** in the sidebar
3. Use the form to create/edit agents visually
4. Click **"Chat"** to start a conversation with any agent

The chat interface shows:
- Real-time streaming responses
- Which agent is currently responding (badge)
- Full conversation history

---

## Execution Flow (LangGraph)

```
User Message
    │
    ▼
┌───────────────┐
│  Supervisor   │  ← Analyzes intent
│  (Router)     │
└───────┬───────┘
        │ delegates to
   ┌────┴────┐
   ▼         ▼
┌──────┐  ┌──────────┐
│Worker│  │  Worker   │
│  A   │  │    B      │
└──┬───┘  └────┬─────┘
   │           │
   └─────┬─────┘
         ▼
   Final Response
   (streamed via SSE)
```

---

## Next Steps

- **[Guide: RAG Pipeline](guide-rag.md)** — Give agents access to your documents
- **[Guide: Dynamic Entities](guide-entities.md)** — Create data structures agents can query
