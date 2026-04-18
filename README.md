# ScaffoldAi — AI-First B2B Development Scaffold

> From idea to a fully configured B2B application in days, not months.

## Overview

ScaffoldAi is a modular, AI-first development scaffold designed for B2B applications. Instead of hard-coding menus, routes, models, and controllers, everything is **dynamically configured via database** — enabling rapid project setup for verticals like Law Firms, Clinics, Consulting, and more.

## Architecture

```
┌─────────────┐     ┌─────────────────┐     ┌──────────────┐
│   React +   │     │   FastAPI        │     │  PostgreSQL  │
│   Vite      │────▶│   (Python 3.12) │────▶│  + pgvector  │
│   TailwindCSS│     │                 │     └──────────────┘
└─────────────┘     │                 │     ┌──────────────┐
                    │                 │────▶│  MongoDB 7   │
                    │                 │     └──────────────┘
                    │                 │     ┌──────────────┐
                    │                 │────▶│  Redis 7     │
                    │                 │     └──────────────┘
                    │                 │     ┌──────────────┐
                    │                 │────▶│  MinIO       │
                    └─────────────────┘     └──────────────┘
```

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.12+ (for local dev)
- Node.js 20+ (for local dev)

### 1. Clone and configure
```bash
cp .env.example .env
# Edit .env with your API keys
```

### 2. Start with Docker
```bash
docker compose up -d
```
- **API**: http://localhost:8000
- **Frontend**: http://localhost:3000
- **MinIO Console**: http://localhost:9001

### 3. Local Development (Backend)
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 4. Local Development (Frontend)
```bash
cd frontend
npm install
npm run dev
```

### 5. Run Tests
```bash
cd backend
pip install aiosqlite  # required for test DB
pytest
```

## Key Features

| Feature | AC | Description |
|---------|-----|-------------|
| **JWT Auth** | AC-001 | Register, login, refresh, role-based access |
| **Dynamic Menus** | AC-002 | Menus stored in MongoDB, rendered dynamically |
| **Dynamic CRUD** | AC-003 | Define entities via JSON-Schema, get instant CRUD |
| **AI Agents** | AC-004 | Configure agents with model, prompt, skills |
| **Agent Hierarchy** | AC-005 | Supervisor → Worker delegation via LangGraph |
| **RAG Pipeline** | AC-006 | Upload → Chunk → Embed → Search |
| **Multi-Tenant** | AC-007 | Complete data isolation per tenant |

## Project Structure

```
oscarfourteen/
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py              # FastAPI app entry
│   │   ├── core/
│   │   │   ├── config.py        # Pydantic Settings
│   │   │   ├── database.py      # PG + MongoDB connections
│   │   │   ├── security.py      # JWT auth utilities
│   │   │   └── tenant.py        # Multi-tenant isolation
│   │   ├── models/
│   │   │   └── user.py          # Tenant + User (SQLAlchemy)
│   │   ├── schemas/
│   │   │   └── auth.py          # Pydantic request/response
│   │   ├── api/
│   │   │   ├── health.py        # /health
│   │   │   ├── auth.py          # /api/auth/*
│   │   │   ├── menus.py         # /api/menus/*
│   │   │   ├── schemas.py       # /api/schemas/*
│   │   │   ├── dynamic.py       # /api/dynamic/{entity}/*
│   │   │   ├── agents.py        # /api/agents/*
│   │   │   ├── chat.py          # /api/chat (SSE)
│   │   │   └── documents.py     # /api/documents/*
│   │   └── services/
│   │       ├── agent_orchestrator.py  # LangGraph supervisor
│   │       ├── rag_pipeline.py        # Chunking + pgvector
│   │       └── storage.py             # MinIO client
│   └── tests/
│       ├── conftest.py           # Fixtures + mocks
│       ├── test_health.py
│       ├── test_auth.py          # 10 tests (AC-001)
│       ├── test_menus.py         # 5 tests (AC-002)
│       ├── test_dynamic_crud.py  # 14 tests (AC-003)
│       ├── test_agents.py        # 10 tests (AC-004, AC-005)
│       ├── test_documents.py     # 7 tests (AC-006)
│       └── test_tenant_isolation.py  # 8 tests (AC-007)
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   └── src/
│       ├── main.tsx
│       ├── App.tsx               # Router
│       ├── lib/api.ts            # Axios + JWT interceptor
│       ├── stores/
│       │   ├── authStore.ts      # Auth state (Zustand)
│       │   └── menuStore.ts      # Menu state (Zustand)
│       ├── components/
│       │   └── AppLayout.tsx     # Shell + dynamic sidebar
│       └── pages/
│           ├── LoginPage.tsx
│           ├── RegisterPage.tsx
│           ├── DashboardPage.tsx
│           ├── EntityPage.tsx    # Dynamic CRUD UI
│           ├── AgentsPage.tsx
│           ├── ChatPage.tsx      # SSE streaming
│           ├── DocumentsPage.tsx
│           ├── MenuAdminPage.tsx
│           └── SchemaAdminPage.tsx
└── infra/
    └── init-scripts/
        ├── postgres/01-extensions.sql
        └── mongo/01-indexes.js
```

## Test Coverage by AC

| AC | Tests | File |
|----|-------|------|
| AC-001 | 10 | `test_auth.py` |
| AC-002 | 5 | `test_menus.py` |
| AC-003 | 14 | `test_dynamic_crud.py` |
| AC-004 | 4 | `test_agents.py` |
| AC-005 | 6 | `test_agents.py` |
| AC-006 | 7 | `test_documents.py` |
| AC-007 | 8 | `test_tenant_isolation.py` |
| Health | 1 | `test_health.py` |
| **Total** | **55** | |

## License

Proprietary — Sophyworks
