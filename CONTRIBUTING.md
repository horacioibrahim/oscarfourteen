# Contributing to ScaffoldAi

Thank you for your interest in contributing to ScaffoldAi! This document provides guidelines for contributing to the project.

---

## Getting Started

### 1. Fork and Clone

```bash
git clone git@github.com:your-username/oscarfourteen.git
cd oscarfourteen
```

### 2. Set Up Development Environment

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Frontend:**
```bash
cd frontend
npm install
```

### 3. Start Infrastructure

```bash
cp .env.example .env
docker compose up -d postgres mongo redis minio minio-init
```

### 4. Run Locally

```bash
# Terminal 1: Backend
cd backend && source venv/bin/activate
uvicorn app.main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend
npm run dev
```

---

## Development Workflow

### Branch Naming

| Type | Pattern | Example |
|------|---------|---------|
| Feature | `feat/description` | `feat/agent-tool-support` |
| Bug fix | `fix/description` | `fix/tenant-leak-menus` |
| Docs | `docs/description` | `docs/api-examples` |
| Refactor | `refactor/description` | `refactor/auth-middleware` |

### Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add rate limiting per tenant
fix: prevent cross-tenant document access
docs: add RAG pipeline guide
test: add 5 more tenant isolation scenarios
refactor: extract JSON-Schema validation to service
```

---

## Code Standards

### Backend (Python)

- **Python 3.12+** with type hints
- **Async/await** for all I/O operations
- **Docstrings** on all public functions
- **Pydantic** for request/response validation
- **Tenant isolation**: Always use `current_user.tenant_id`, never ContextVar

```python
# ✅ Correct — tenant from authenticated user
@router.get("/items")
async def list_items(current_user: User = Depends(get_current_user)):
    tenant_id = current_user.tenant_id
    db = get_mongo_db()
    items = await db.items.find({"tenant_id": tenant_id}).to_list(100)
    return items

# ❌ Wrong — never use ContextVar for tenant
from app.core.tenant import get_tenant_id
tenant_id = get_tenant_id()  # Breaks in async tests
```

### Frontend (TypeScript + React)

- **TypeScript** with strict mode
- **Functional components** with hooks
- **Zustand** for state management
- **Tailwind CSS** for styling (no inline styles)

---

## Testing

### Running Tests

```bash
cd backend
source venv/bin/activate
python -m pytest tests/ -v --tb=short
```

### Writing Tests

All tests use:
- `pytest` + `pytest-asyncio`
- `httpx.AsyncClient` with `ASGITransport`
- In-memory SQLite for PostgreSQL
- `mongomock` for MongoDB
- Mocked MinIO storage

**Example test:**
```python
@pytest.mark.asyncio
class TestMyFeature:
    async def test_creates_item(self, client, auth_headers):
        response = await client.post("/api/items", json={
            "name": "Test Item"
        }, headers=auth_headers)
        assert response.status_code == 201
        assert response.json()["name"] == "Test Item"

    async def test_tenant_isolation(self, client, auth_headers, auth_headers_tenant_b):
        # Create with Tenant A
        await client.post("/api/items", json={"name": "Secret"},
                          headers=auth_headers)

        # Tenant B should NOT see it
        response = await client.get("/api/items",
                                    headers=auth_headers_tenant_b)
        names = [i["name"] for i in response.json()["items"]]
        assert "Secret" not in names
```

### Test Coverage Target

- **Minimum:** 65% overall coverage
- **Critical paths:** 90%+ (auth, tenant isolation, dynamic CRUD)
- Run with coverage: `pytest --cov=app --cov-report=term-missing`

---

## Adding a New API Module

1. Create `app/api/your_module.py`
2. Always inject `current_user` via `Depends(get_current_user)`
3. Always filter by `current_user.tenant_id`
4. Register in `app/main.py`:
   ```python
   app.include_router(your_router, prefix="/api/your-module", tags=["Your Module"])
   ```
5. Add mock to `tests/conftest.py`:
   ```python
   with patch("app.api.your_module.get_mongo_db", return_value=mock_mongo_db):
   ```
6. Write tests in `tests/test_your_module.py`

---

## Pull Request Checklist

- [ ] All tests pass (`pytest` shows 0 failures)
- [ ] New features have tests
- [ ] Tenant isolation enforced (cross-tenant test included)
- [ ] Docstrings added to public functions
- [ ] No hardcoded tenant IDs or secrets
- [ ] README updated if adding new features

---

## Questions?

Open an issue on GitHub or reach out to the maintainers.
