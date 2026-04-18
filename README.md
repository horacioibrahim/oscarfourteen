# ScaffoldAi — AI-First B2B Development Scaffold

> From idea to a fully configured B2B application in days, not months.

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green.svg)](https://fastapi.tiangolo.com)
[![React 18](https://img.shields.io/badge/React-18-61DAFB.svg)](https://reactjs.org)
[![License](https://img.shields.io/badge/license-Proprietary-red.svg)]()

---

## What is ScaffoldAi?

ScaffoldAi is a modular, AI-first development scaffold designed for B2B applications. Instead of hard-coding menus, routes, models, and controllers, everything is **dynamically configured via database** — enabling rapid project setup for verticals like Law Firms, Clinics, Consulting, and more.

### Key Capabilities

- **🔐 Multi-Tenant Auth** — JWT with RBAC, complete data isolation per tenant
- **📋 Dynamic Menus** — Sidebar menus stored in MongoDB, rendered dynamically
- **🗄️ Dynamic CRUD** — Define entities via JSON-Schema, get instant REST API + UI
- **🤖 AI Agents** — Configure agents with model, prompt, and skills
- **🧠 Agent Hierarchy** — Supervisor → Worker delegation via LangGraph
- **📄 RAG Pipeline** — Upload → Chunk → Embed → Vector Search with citations
- **🏢 Multi-Tenant** — Complete data isolation per tenant at every layer

---

## Architecture

```
┌─────────────────┐     ┌─────────────────────┐     ┌──────────────────┐
│   React 18      │     │    FastAPI           │     │  PostgreSQL 16   │
│   Vite 5        │────▶│    (Python 3.12)     │────▶│  + pgvector      │
│   Tailwind CSS  │     │                     │     │  (Users, Vectors)│
│   Zustand       │     │  ┌───────────────┐  │     └──────────────────┘
└─────────────────┘     │  │ JWT + RBAC     │  │     ┌──────────────────┐
                        │  │ Tenant Filter  │  │────▶│  MongoDB 7       │
                        │  │ JSON-Schema    │  │     │  (Menus, Schemas, │
                        │  │ LangGraph      │  │     │   Entities, Docs)│
                        │  └───────────────┘  │     └──────────────────┘
                        │                     │     ┌──────────────────┐
                        │                     │────▶│  Redis 7         │
                        │                     │     │  (Cache, Sessions)│
                        │                     │     └──────────────────┘
                        │                     │     ┌──────────────────┐
                        │                     │────▶│  MinIO            │
                        └─────────────────────┘     │  (File Storage)  │
                                                    └──────────────────┘
```

---

## Quick Start (5 Steps)

### Prerequisites

- **Docker & Docker Compose** (v2.x)
- **Python 3.12+** (for local backend dev)
- **Node.js 20+** (for local frontend dev)

### Step 1 — Clone and Configure

```bash
git clone git@github.com:horacioibrahim/oscarfourteen.git
cd oscarfourteen
cp .env.example .env
```

Edit `.env` with your API keys (optional for basic usage):

```env
# Required for AI features
OPENAI_API_KEY=sk-your-key-here

# Everything else has sensible defaults
```

### Step 2 — Start Infrastructure

```bash
docker compose up -d
```

This starts **6 services**: PostgreSQL+pgvector, MongoDB, Redis, MinIO, Backend API, Frontend.

| Service | URL | Credentials |
|---------|-----|-------------|
| **API (Swagger)** | http://localhost:8000/docs | — |
| **Frontend** | http://localhost:3000 | Register a new account |
| **MinIO Console** | http://localhost:9001 | `scaffold` / `scaffold123` |

### Step 3 — Local Backend Development

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Step 4 — Local Frontend Development

```bash
cd frontend
npm install
npm run dev  # → http://localhost:5173
```

### Step 5 — Run Tests

```bash
cd backend
source venv/bin/activate
pip install aiosqlite  # SQLite adapter for test DB
python -m pytest tests/ -v --tb=short
```

Expected output: **56 passed, 0 failed** ✅

---

## API Reference

All endpoints require JWT authentication (except `/health`, `/api/auth/register`, `/api/auth/login`).

Full interactive docs available at: **http://localhost:8000/docs** (Swagger UI)

### Auth (`/api/auth`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/register` | Register new user + tenant |
| `POST` | `/api/auth/login` | Login, returns access + refresh tokens |
| `POST` | `/api/auth/refresh` | Refresh expired access token |
| `GET` | `/api/auth/me` | Current user profile |

**Example — Register:**
```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Alice",
    "email": "alice@example.com",
    "password": "secure123",
    "tenant_name": "Acme Corp"
  }'
# → {"access_token": "eyJ...", "refresh_token": "eyJ..."}
```

### Menus (`/api/menus`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/menus` | List menu items (filtered by tenant + role) |
| `POST` | `/api/menus` | Create menu item |
| `PUT` | `/api/menus/{id}` | Update menu item |
| `DELETE` | `/api/menus/{id}` | Delete menu item |
| `PUT` | `/api/menus/reorder` | Reorder menu items |

### Schema Registry (`/api/schemas`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/schemas` | List all entity definitions |
| `GET` | `/api/schemas/{name}` | Get schema by name |
| `POST` | `/api/schemas` | Register new entity (JSON-Schema) |
| `PUT` | `/api/schemas/{name}` | Update entity schema |

### Dynamic CRUD (`/api/dynamic/{entity}`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/dynamic/{entity}` | List records (paginated) |
| `GET` | `/api/dynamic/{entity}/{id}` | Get single record |
| `POST` | `/api/dynamic/{entity}` | Create record (validated against schema) |
| `PUT` | `/api/dynamic/{entity}/{id}` | Update record |
| `DELETE` | `/api/dynamic/{entity}/{id}` | Delete record |

**Query params:** `?skip=0&limit=20&search=term&sort_by=field&sort_order=asc`

### Agents (`/api/agents`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/agents` | List all agents |
| `GET` | `/api/agents/{id}` | Get agent details |
| `POST` | `/api/agents` | Create agent |
| `PUT` | `/api/agents/{id}` | Update agent |
| `DELETE` | `/api/agents/{id}` | Delete agent |

### Chat (`/api/chat`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Send message, receive SSE streaming response |

### Documents (`/api/documents`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/documents` | List uploaded documents |
| `POST` | `/api/documents/upload` | Upload file (multipart) |
| `DELETE` | `/api/documents/{id}` | Delete document |

---

## Guides

### 📖 How to Create Your First Dynamic Entity

See **[docs/guide-entities.md](docs/guide-entities.md)** — Step-by-step guide to defining a custom entity via JSON-Schema and getting instant CRUD API + UI.

### 🤖 How to Configure Your First AI Agent

See **[docs/guide-agents.md](docs/guide-agents.md)** — Guide to creating agents, setting system prompts, configuring supervisor hierarchies, and chatting via SSE.

### 📄 How to Upload Documents and Use RAG

See **[docs/guide-rag.md](docs/guide-rag.md)** — End-to-end guide for document upload, chunking, embedding, and vector search with citations.

---

## Project Structure

```
oscarfourteen/
├── docker-compose.yml          # 6 services: API, Web, PG, Mongo, Redis, MinIO
├── .env.example                # All environment variables documented
├── CONTRIBUTING.md             # Contribution guidelines
├── backend/
│   ├── Dockerfile              # Python 3.12, uvicorn
│   ├── requirements.txt        # Pinned dependencies
│   ├── pytest.ini              # Test configuration
│   ├── app/
│   │   ├── main.py             # FastAPI entry + lifespan + CORS
│   │   ├── core/
│   │   │   ├── config.py       # Pydantic Settings (all env vars)
│   │   │   ├── database.py     # PostgreSQL + MongoDB connections
│   │   │   ├── security.py     # JWT creation/validation, RBAC
│   │   │   └── tenant.py       # Multi-tenant isolation layer
│   │   ├── models/
│   │   │   └── user.py         # User + Tenant (SQLAlchemy)
│   │   ├── schemas/
│   │   │   └── auth.py         # Pydantic request/response models
│   │   ├── api/                # 7 API routers
│   │   │   ├── health.py       #   GET /health
│   │   │   ├── auth.py         #   /api/auth/* (register, login, refresh, me)
│   │   │   ├── menus.py        #   /api/menus/* (CRUD + reorder)
│   │   │   ├── schemas.py      #   /api/schemas/* (entity registry)
│   │   │   ├── dynamic.py      #   /api/dynamic/{entity}/* (dynamic CRUD)
│   │   │   ├── agents.py       #   /api/agents/* (AI agent config)
│   │   │   ├── chat.py         #   /api/chat (SSE streaming)
│   │   │   └── documents.py    #   /api/documents/* (upload, RAG)
│   │   └── services/
│   │       ├── agent_orchestrator.py  # LangGraph supervisor pattern
│   │       ├── rag_pipeline.py        # Chunking + embedding + search
│   │       └── storage.py             # MinIO client wrapper
│   └── tests/                  # 56 tests, 68% coverage
│       ├── conftest.py         # Fixtures, mocks (MongoDB, MinIO, Celery)
│       ├── test_health.py      # 1 test
│       ├── test_auth.py        # 4 tests (AC-001)
│       ├── test_menus.py       # 5 tests (AC-002)
│       ├── test_dynamic_crud.py # 19 tests (AC-003)
│       ├── test_agents.py      # 7 tests (AC-004, AC-005)
│       ├── test_documents.py   # 6 tests (AC-006)
│       └── test_tenant_isolation.py  # 9 tests (AC-007)
├── frontend/
│   ├── Dockerfile              # Node 20, Vite HMR
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js      # Slate/Amber design system
│   └── src/
│       ├── main.tsx
│       ├── App.tsx              # React Router
│       ├── index.css            # Tailwind + custom tokens
│       ├── lib/api.ts           # Axios + JWT interceptor
│       ├── stores/
│       │   ├── authStore.ts     # Auth state (Zustand)
│       │   └── menuStore.ts     # Menu state (Zustand)
│       ├── components/
│       │   └── AppLayout.tsx    # Shell + dynamic sidebar
│       └── pages/               # 9 pages
│           ├── LoginPage.tsx
│           ├── RegisterPage.tsx
│           ├── DashboardPage.tsx
│           ├── EntityPage.tsx   # Dynamic CRUD forms + tables
│           ├── AgentsPage.tsx
│           ├── ChatPage.tsx     # SSE streaming chat
│           ├── DocumentsPage.tsx
│           ├── MenuAdminPage.tsx
│           └── SchemaAdminPage.tsx
├── docs/
│   ├── guide-entities.md       # How to create dynamic entities
│   ├── guide-agents.md         # How to configure AI agents
│   └── guide-rag.md            # How to use RAG pipeline
└── infra/
    └── init-scripts/
        ├── postgres/01-extensions.sql  # pgvector + uuid-ossp
        └── mongo/01-indexes.js         # Tenant isolation indexes
```

---

## Test Coverage

| Acceptance Criteria | Tests | Coverage | File |
|---------------------|-------|----------|------|
| AC-001: JWT Auth + RBAC | 4 | ✅ | `test_auth.py` |
| AC-002: Dynamic Menus | 5 | ✅ | `test_menus.py` |
| AC-003: Dynamic CRUD | 19 | ✅ | `test_dynamic_crud.py` |
| AC-004: AI Agent Config | 7 | ✅ | `test_agents.py` |
| AC-005: Agent Hierarchy | 3 | ✅ | `test_agents.py` |
| AC-006: RAG Pipeline | 6 | ✅ | `test_documents.py` |
| AC-007: Tenant Isolation | 9 | ✅ | `test_tenant_isolation.py` |
| Health Check | 1 | ✅ | `test_health.py` |
| **Total** | **56** | **68%** | |

---

## Multi-Tenancy Deep Dive

Every API request is scoped to the authenticated user's tenant:

```
Request → JWT decode → extract tenant_id → inject into all DB queries
```

- **PostgreSQL**: `User.tenant_id` column, filtered via SQLAlchemy
- **MongoDB**: `{"tenant_id": user.tenant_id}` injected into every query
- **MinIO**: Files stored under `{tenant_id}/{project_id}/` prefix

The tenant ID is extracted from `current_user.tenant_id` (not ContextVar) for reliable async behavior.

---

## Environment Variables

See [`.env.example`](.env.example) for all variables. Key ones:

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://...` | PostgreSQL connection |
| `MONGO_URL` | `mongodb://...` | MongoDB connection |
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection |
| `JWT_SECRET_KEY` | `change-me...` | **Must change in production** |
| `OPENAI_API_KEY` | — | Required for AI features |
| `MINIO_ENDPOINT` | `minio:9000` | S3-compatible storage |

---

## Roadmap

- [x] Core infrastructure (Docker, DB, Auth)
- [x] Dynamic menus + CRUD engine
- [x] AI agents with supervisor pattern
- [x] RAG pipeline (upload, chunk, search)
- [x] Multi-tenant isolation with tests
- [ ] Performance tests (locust/k6)
- [ ] Rate limiting per tenant
- [ ] Vertical templates (Legal, Clinical)
- [ ] CI/CD pipeline (GitHub Actions)

---

## License

Proprietary — Sophyworks © 2026
