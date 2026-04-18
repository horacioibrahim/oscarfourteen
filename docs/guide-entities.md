# 📖 Guide: How to Create Your First Dynamic Entity

This guide walks you through creating a custom data entity in ScaffoldAi — from schema definition to a fully working CRUD API and UI.

---

## Overview

ScaffoldAi uses **JSON-Schema** to define data entities. Once you register a schema, you automatically get:

- ✅ REST API endpoints (`GET`, `POST`, `PUT`, `DELETE`)
- ✅ Input validation against your schema
- ✅ MongoDB storage with tenant isolation
- ✅ Frontend UI with dynamic form + data table
- ✅ Sidebar menu item (auto-created)

---

## Step 1 — Authenticate

First, get a JWT token:

```bash
# Register (first time)
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Admin",
    "email": "admin@example.com",
    "password": "admin123",
    "tenant_name": "My Company"
  }' | jq -r .access_token)

# Or login (if already registered)
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "admin123"}' \
  | jq -r .access_token)

echo $TOKEN
```

---

## Step 2 — Define Your Entity Schema

Create a JSON-Schema that describes your entity. Here's an example for a **Contact** entity:

```bash
curl -X POST http://localhost:8000/api/schemas \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "contacts",
    "display_name": "Contacts",
    "schema": {
      "type": "object",
      "required": ["name", "email"],
      "properties": {
        "name": {
          "type": "string",
          "title": "Full Name",
          "minLength": 2,
          "maxLength": 100
        },
        "email": {
          "type": "string",
          "title": "Email",
          "format": "email"
        },
        "phone": {
          "type": "string",
          "title": "Phone"
        },
        "company": {
          "type": "string",
          "title": "Company"
        },
        "role": {
          "type": "string",
          "title": "Role",
          "enum": ["Lead", "Customer", "Partner", "Other"]
        },
        "notes": {
          "type": "string",
          "title": "Notes",
          "maxLength": 500
        }
      }
    }
  }'
```

**Response:**
```json
{
  "name": "contacts",
  "display_name": "Contacts",
  "schema": { ... },
  "id": "6812a..."
}
```

---

## Step 3 — Use the Auto-Generated CRUD API

Your entity now has full REST endpoints at `/api/dynamic/contacts`:

### Create a record

```bash
curl -X POST http://localhost:8000/api/dynamic/contacts \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Alice Johnson",
    "email": "alice@acme.com",
    "phone": "+1-555-0101",
    "company": "Acme Corp",
    "role": "Customer"
  }'
```

### List records (paginated)

```bash
# List all contacts
curl http://localhost:8000/api/dynamic/contacts \
  -H "Authorization: Bearer $TOKEN"

# With pagination and search
curl "http://localhost:8000/api/dynamic/contacts?skip=0&limit=10&search=alice" \
  -H "Authorization: Bearer $TOKEN"

# With sorting
curl "http://localhost:8000/api/dynamic/contacts?sort_by=name&sort_order=asc" \
  -H "Authorization: Bearer $TOKEN"
```

### Get a single record

```bash
curl http://localhost:8000/api/dynamic/contacts/{record_id} \
  -H "Authorization: Bearer $TOKEN"
```

### Update a record

```bash
curl -X PUT http://localhost:8000/api/dynamic/contacts/{record_id} \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"role": "Partner", "notes": "Upgraded to partner tier"}'
```

### Delete a record

```bash
curl -X DELETE http://localhost:8000/api/dynamic/contacts/{record_id} \
  -H "Authorization: Bearer $TOKEN"
```

---

## Step 4 — Use the Frontend UI

1. Navigate to **http://localhost:3000**
2. Log in with your credentials
3. The **"Contacts"** item appears in the sidebar automatically
4. Click it to see the dynamic form + data table

The frontend uses `react-jsonschema-form` to auto-generate forms from your JSON-Schema.

---

## Schema Types Reference

| JSON-Schema Type | UI Component | Example |
|-----------------|-------------|---------|
| `string` | Text input | `{"type": "string"}` |
| `string` + `enum` | Select dropdown | `{"type": "string", "enum": ["A", "B"]}` |
| `string` + `format: date` | Date picker | `{"type": "string", "format": "date"}` |
| `string` + `format: email` | Email input | `{"type": "string", "format": "email"}` |
| `number` | Number input | `{"type": "number"}` |
| `integer` | Integer input | `{"type": "integer"}` |
| `boolean` | Checkbox | `{"type": "boolean"}` |
| `array` of strings | Tag list | `{"type": "array", "items": {"type": "string"}}` |

---

## Validation

All data is validated against the JSON-Schema before saving. Invalid data returns `400`:

```bash
# Missing required field "name"
curl -X POST http://localhost:8000/api/dynamic/contacts \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"email": "bob@acme.com"}'
# → 400: {"detail": "'name' is a required property"}
```

---

## Multi-Tenant Isolation

Every entity record is automatically scoped to the authenticated user's tenant. **Tenant A's contacts are completely invisible to Tenant B.**

This is enforced at the database query level — no application code can bypass it.

---

## Next Steps

- **[Guide: AI Agents](guide-agents.md)** — Create agents that can query your entities
- **[Guide: RAG Pipeline](guide-rag.md)** — Upload documents for context-aware AI
