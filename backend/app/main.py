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


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-First B2B Development Scaffold",
    version="0.1.0",
    lifespan=lifespan,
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
