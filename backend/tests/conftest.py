"""
Test fixtures and configuration.
Sets up in-memory SQLite for PostgreSQL tests and mocks for MongoDB.
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.core.database import Base, get_db
from app.core.tenant import set_tenant_id, _tenant_id_ctx
from app.core.security import hash_password, create_access_token
from app.models.user import User, Tenant


# ===== SQLite async engine for tests =====
TEST_DB_URL = "sqlite+aiosqlite:///./test.db"

test_engine = create_async_engine(TEST_DB_URL, echo=False)
TestSessionLocal = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for the entire test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(autouse=True)
async def setup_database():
    """Create and drop tables for each test."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def _override_get_db():
    """Override DB dependency to use test SQLite."""
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ===== Mock MongoDB =====

class MockMongoCollection:
    """In-memory mock for MongoDB collection."""

    def __init__(self):
        self._docs = []
        self._id_counter = 0

    async def find_one(self, filter_dict=None, *args, **kwargs):
        filter_dict = filter_dict or {}
        for doc in self._docs:
            if all(doc.get(k) == v for k, v in filter_dict.items() if k != "$or"):
                return doc.copy()
        return None

    def find(self, filter_dict=None, *args, **kwargs):
        filter_dict = filter_dict or {}
        results = []
        for doc in self._docs:
            match = True
            for k, v in filter_dict.items():
                if k == "$or":
                    continue
                if k == "permissions":
                    if isinstance(v, dict) and "$in" in v:
                        if not any(r in doc.get("permissions", []) for r in v["$in"]):
                            match = False
                    continue
                if doc.get(k) != v:
                    match = False
                    break
            if match:
                results.append(doc.copy())
        return MockCursor(results)

    async def insert_one(self, document, *args, **kwargs):
        from bson import ObjectId
        doc = document.copy()
        doc["_id"] = ObjectId()
        self._docs.append(doc)
        return MagicMock(inserted_id=doc["_id"])

    async def update_one(self, filter_dict, update, *args, **kwargs):
        for doc in self._docs:
            if all(doc.get(k) == v for k, v in filter_dict.items()):
                if "$set" in update:
                    doc.update(update["$set"])
                return MagicMock(matched_count=1, modified_count=1)
        return MagicMock(matched_count=0, modified_count=0)

    async def update_many(self, filter_dict, update, *args, **kwargs):
        count = 0
        for doc in self._docs:
            if all(doc.get(k) == v for k, v in filter_dict.items()):
                if "$set" in update:
                    doc.update(update["$set"])
                count += 1
        return MagicMock(matched_count=count, modified_count=count)

    async def delete_one(self, filter_dict, *args, **kwargs):
        for i, doc in enumerate(self._docs):
            if all(doc.get(k) == v for k, v in filter_dict.items()):
                self._docs.pop(i)
                return MagicMock(deleted_count=1)
        return MagicMock(deleted_count=0)

    async def delete_many(self, filter_dict, *args, **kwargs):
        original_len = len(self._docs)
        self._docs = [
            doc for doc in self._docs
            if not all(doc.get(k) == v for k, v in filter_dict.items())
        ]
        return MagicMock(deleted_count=original_len - len(self._docs))

    async def count_documents(self, filter_dict=None, *args, **kwargs):
        if not filter_dict:
            return len(self._docs)
        count = 0
        for doc in self._docs:
            if all(doc.get(k) == v for k, v in filter_dict.items()):
                count += 1
        return count


class MockCursor:
    """Mock async cursor for MongoDB find results."""

    def __init__(self, docs):
        self._docs = docs
        self._sort_field = None
        self._sort_order = 1
        self._skip = 0
        self._limit = None

    def sort(self, field, order=1):
        self._sort_field = field
        self._sort_order = order
        return self

    def skip(self, n):
        self._skip = n
        return self

    def limit(self, n):
        self._limit = n
        return self

    def __aiter__(self):
        docs = self._docs[self._skip:]
        if self._limit:
            docs = docs[:self._limit]
        self._iter = iter(docs)
        return self

    async def __anext__(self):
        try:
            return next(self._iter)
        except StopIteration:
            raise StopAsyncIteration


class MockMongoDB:
    """Mock MongoDB database with dynamic collection access."""

    def __init__(self):
        self._collections = {}

    def __getattr__(self, name):
        if name.startswith("_"):
            return super().__getattribute__(name)
        if name not in self._collections:
            self._collections[name] = MockMongoCollection()
        return self._collections[name]

    def __getitem__(self, name):
        if name not in self._collections:
            self._collections[name] = MockMongoCollection()
        return self._collections[name]


@pytest.fixture
def mock_mongo_db():
    """Provide a fresh mock MongoDB for each test."""
    return MockMongoDB()


@pytest_asyncio.fixture
async def client(mock_mongo_db):
    """Create an async test client with overridden dependencies."""
    from app.main import app
    from app.core import database

    # Override PostgreSQL
    app.dependency_overrides[get_db] = _override_get_db

    # Override MongoDB
    with patch.object(database, "_mongo_db", mock_mongo_db):
        with patch("app.core.database.get_mongo_db", return_value=mock_mongo_db):
            with patch("app.api.menus.get_mongo_db", return_value=mock_mongo_db):
                with patch("app.api.schemas.get_mongo_db", return_value=mock_mongo_db):
                    with patch("app.api.dynamic.get_mongo_db", return_value=mock_mongo_db):
                        with patch("app.api.agents.get_mongo_db", return_value=mock_mongo_db):
                            with patch("app.api.documents.get_mongo_db", return_value=mock_mongo_db):
                                with patch("app.api.chat.get_mongo_db", return_value=mock_mongo_db):
                                    with patch("app.services.storage.upload_to_minio", new_callable=AsyncMock):
                                        with patch("app.services.storage.download_from_minio", new_callable=AsyncMock, return_value=b"mock"):
                                            transport = ASGITransport(app=app)
                                            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                                                yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_headers(client):
    """Register a user and return auth headers."""
    # Reset tenant context
    _tenant_id_ctx.set(None)

    response = await client.post("/api/auth/register", json={
        "name": "Test User",
        "email": "test@scaffold.ai",
        "password": "securepass123",
        "tenant_name": "Test Tenant",
    })
    assert response.status_code == 201
    token = response.json()["access_token"]

    # Set tenant context for subsequent requests
    from app.core.security import decode_token
    payload = decode_token(token)
    set_tenant_id(payload["tenant_id"])

    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def auth_headers_tenant_b(client):
    """Register a SECOND user (Tenant B) for cross-tenant tests."""
    _tenant_id_ctx.set(None)

    response = await client.post("/api/auth/register", json={
        "name": "Other User",
        "email": "other@scaffold.ai",
        "password": "securepass456",
        "tenant_name": "Other Tenant",
    })
    assert response.status_code == 201
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
