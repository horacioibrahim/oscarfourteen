"""
ScaffoldAi — AI-First B2B Development Scaffold
Main FastAPI application entry point.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import init_postgres, close_postgres, init_mongo, close_mongo
from app.api.health import router as health_router
from app.api.auth import router as auth_router
from app.api.menus import router as menus_router
from app.api.schemas import router as schemas_router
from app.api.dynamic import router as dynamic_router
from app.api.agents import router as agents_router
from app.api.chat import router as chat_router
from app.api.documents import router as documents_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown lifecycle."""
    await init_postgres()
    await init_mongo()
    yield
    await close_postgres()
    await close_mongo()


DESCRIPTION = """
## ScaffoldAi — AI-First B2B Development Scaffold

Build multi-tenant B2B applications with dynamic CRUD, AI agents, and RAG — all configured via database.

### Key Features
- **Dynamic CRUD** — Define entities via JSON-Schema, get instant REST API
- **AI Agents** — Configure LLM agents with supervisor/worker hierarchies
- **RAG Pipeline** — Upload documents, chunk, embed, and search with citations
- **Multi-Tenant** — Complete data isolation per tenant at every layer

### Authentication
All endpoints (except `/health`, register, login) require a JWT Bearer token.
Pass it in the `Authorization: Bearer <token>` header.

### Guides
- [Dynamic Entities](https://github.com/horacioibrahim/oscarfourteen/blob/main/docs/guide-entities.md)
- [AI Agents](https://github.com/horacioibrahim/oscarfourteen/blob/main/docs/guide-agents.md)
- [RAG Pipeline](https://github.com/horacioibrahim/oscarfourteen/blob/main/docs/guide-rag.md)
"""

TAGS_METADATA = [
    {"name": "Health", "description": "Health check and readiness probes"},
    {"name": "Auth", "description": "User registration, login, token refresh, and profile"},
    {"name": "Menus", "description": "Dynamic sidebar menu items — CRUD + reorder"},
    {"name": "Schemas", "description": "Schema Registry — define entities via JSON-Schema"},
    {"name": "Dynamic CRUD", "description": "Auto-generated CRUD for registered entities"},
    {"name": "Agents", "description": "AI agent configuration — model, prompt, skills, hierarchy"},
    {"name": "Chat", "description": "Chat with agents via Server-Sent Events (SSE) streaming"},
    {"name": "Documents", "description": "Document upload and management for RAG pipeline"},
]

app = FastAPI(
    title=settings.APP_NAME,
    description=DESCRIPTION,
    version="1.0.0",
    lifespan=lifespan,
    openapi_tags=TAGS_METADATA,
    contact={
        "name": "ScaffoldAi Team",
        "url": "https://github.com/horacioibrahim/oscarfourteen",
    },
    license_info={
        "name": "Proprietary",
    },
    docs_url="/docs",
    redoc_url="/redoc",
)

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Routers ---
app.include_router(health_router, tags=["Health"])
app.include_router(auth_router, prefix="/api/auth", tags=["Auth"])
app.include_router(menus_router, prefix="/api/menus", tags=["Menus"])
app.include_router(schemas_router, prefix="/api/schemas", tags=["Schemas"])
app.include_router(dynamic_router, prefix="/api/dynamic", tags=["Dynamic CRUD"])
app.include_router(agents_router, prefix="/api/agents", tags=["Agents"])
app.include_router(chat_router, prefix="/api/chat", tags=["Chat"])
app.include_router(documents_router, prefix="/api/documents", tags=["Documents"])
