"""
Tenant isolation middleware and utilities.
Extracts tenant_id from JWT and injects into all database queries.
"""

from contextvars import ContextVar
from typing import Optional

from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings

# Context variable holding the current tenant_id for async request context
_tenant_id_ctx: ContextVar[Optional[str]] = ContextVar("tenant_id", default=None)


def get_tenant_id() -> str:
    """Get the current tenant_id from context. Raises if not set."""
    tid = _tenant_id_ctx.get()
    if tid is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tenant context not established",
        )
    return tid


def set_tenant_id(tenant_id: str) -> None:
    """Set the tenant_id in async context."""
    _tenant_id_ctx.set(tenant_id)


class TenantMiddleware(BaseHTTPMiddleware):
    """
    Middleware that extracts tenant_id from the JWT payload
    and sets it in the request context for downstream use.

    Skips tenant enforcement for public routes (health, auth).
    """

    SKIP_PATHS = {"/health", "/api/auth/login", "/api/auth/register", "/docs", "/openapi.json"}

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # Skip tenant enforcement for public endpoints
        if any(path.startswith(p) for p in self.SKIP_PATHS):
            return await call_next(request)

        # Extract token from Authorization header
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            from app.core.security import decode_token
            try:
                payload = decode_token(auth_header[7:])
                tenant_id = payload.get("tenant_id")
                if tenant_id:
                    set_tenant_id(tenant_id)
            except Exception:
                pass  # Let the route-level security handle auth errors

        response = await call_next(request)
        # Reset context after request
        _tenant_id_ctx.set(None)
        return response


def tenant_filter(query: dict) -> dict:
    """
    Inject tenant_id into a MongoDB query dict.
    Ensures all queries are scoped to the current tenant.
    """
    tid = _tenant_id_ctx.get()
    if tid:
        query["tenant_id"] = tid
    return query


class TenantMongoCollection:
    """
    Wrapper around Motor collection that auto-injects tenant_id
    in all queries and inserts.
    """

    def __init__(self, collection):
        self._col = collection

    async def find(self, filter_dict: dict = None, *args, **kwargs):
        filter_dict = tenant_filter(filter_dict or {})
        return self._col.find(filter_dict, *args, **kwargs)

    async def find_one(self, filter_dict: dict = None, *args, **kwargs):
        filter_dict = tenant_filter(filter_dict or {})
        return await self._col.find_one(filter_dict, *args, **kwargs)

    async def insert_one(self, document: dict, *args, **kwargs):
        tid = _tenant_id_ctx.get()
        if tid:
            document["tenant_id"] = tid
        return await self._col.insert_one(document, *args, **kwargs)

    async def update_one(self, filter_dict: dict, update: dict, *args, **kwargs):
        filter_dict = tenant_filter(filter_dict)
        return await self._col.update_one(filter_dict, update, *args, **kwargs)

    async def delete_one(self, filter_dict: dict, *args, **kwargs):
        filter_dict = tenant_filter(filter_dict)
        return await self._col.delete_one(filter_dict, *args, **kwargs)

    async def count_documents(self, filter_dict: dict = None, *args, **kwargs):
        filter_dict = tenant_filter(filter_dict or {})
        return await self._col.count_documents(filter_dict, *args, **kwargs)
