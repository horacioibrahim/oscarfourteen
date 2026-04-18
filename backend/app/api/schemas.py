"""
Schema Registry API — Define dynamic entities via JSON-Schema.
Covers AC-003: CRUD Dinamico via JSON-Schema (schema definition part).
"""

from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
import jsonschema

from app.core.database import get_mongo_db
from app.core.security import get_current_user

router = APIRouter()


class SchemaCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-z][a-z0-9_]*$")
    display_name: str = Field(..., min_length=1, max_length=200)
    icon: str = Field(default="Database", max_length=50)
    schema_def: dict = Field(..., alias="schema", description="JSON-Schema object definition")
    ui_schema: dict = Field(default_factory=dict)
    table_columns: list[str] = Field(default_factory=list)
    searchable_fields: list[str] = Field(default_factory=list)
    default_sort: dict = Field(default_factory=lambda: {"field": "created_at", "order": "desc"})

    class Config:
        populate_by_name = True


class SchemaUpdate(BaseModel):
    display_name: Optional[str] = None
    icon: Optional[str] = None
    schema_def: Optional[dict] = Field(default=None, alias="schema")
    ui_schema: Optional[dict] = None
    table_columns: Optional[list[str]] = None
    searchable_fields: Optional[list[str]] = None
    default_sort: Optional[dict] = None

    class Config:
        populate_by_name = True


def _serialize(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc


@router.get("")
async def list_schemas(current_user=Depends(get_current_user)):
    """List all entity schemas for the current tenant."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    cursor = db.schemas.find({"tenant_id": tenant_id}).sort("name", 1)
    items = []
    async for doc in cursor:
        items.append(_serialize(doc))

    return {"schemas": items}


@router.get("/{name}")
async def get_schema(name: str, current_user=Depends(get_current_user)):
    """Get a specific entity schema by name."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    doc = await db.schemas.find_one({"name": name, "tenant_id": tenant_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Schema '{name}' not found")

    return _serialize(doc)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_schema(body: SchemaCreate, current_user=Depends(get_current_user)):
    """
    Create a new entity schema. Validates the JSON-Schema before saving.
    Also creates a default menu item for the new entity.
    """
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    # Check name uniqueness within tenant
    existing = await db.schemas.find_one({"name": body.name, "tenant_id": tenant_id})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Schema '{body.name}' already exists",
        )

    # Validate the JSON-Schema itself
    try:
        jsonschema.Draft7Validator.check_schema(body.schema_def)
    except jsonschema.SchemaError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid JSON-Schema: {str(e.message)}",
        )

    # Auto-detect table columns from schema properties if not provided
    table_columns = body.table_columns
    if not table_columns and "properties" in body.schema_def:
        table_columns = list(body.schema_def["properties"].keys())[:6]  # first 6 fields

    doc = {
        "name": body.name,
        "display_name": body.display_name,
        "icon": body.icon,
        "schema": body.schema_def,
        "ui_schema": body.ui_schema,
        "table_columns": table_columns,
        "searchable_fields": body.searchable_fields,
        "default_sort": body.default_sort,
        "tenant_id": tenant_id,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }

    result = await db.schemas.insert_one(doc)

    # Auto-create menu item for this entity
    menu_count = await db.menu_items.count_documents({"tenant_id": tenant_id})
    await db.menu_items.insert_one({
        "label": body.display_name,
        "icon": body.icon,
        "route": f"/entities/{body.name}",
        "order": menu_count + 1,
        "parent_id": None,
        "permissions": ["admin", "member"],
        "tenant_id": tenant_id,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    })

    doc["id"] = str(result.inserted_id)
    doc.pop("_id", None)

    return doc


@router.put("/{name}")
async def update_schema(name: str, body: SchemaUpdate, current_user=Depends(get_current_user)):
    """Update an existing entity schema."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    update_data = {}
    for k, v in body.model_dump(by_alias=True).items():
        if v is not None:
            update_data[k] = v
    update_data["updated_at"] = datetime.now(timezone.utc)

    # Validate new schema if provided
    if "schema" in update_data:
        try:
            jsonschema.Draft7Validator.check_schema(update_data["schema"])
        except jsonschema.SchemaError as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid JSON-Schema: {str(e.message)}",
            )

    result = await db.schemas.update_one(
        {"name": name, "tenant_id": tenant_id},
        {"$set": update_data},
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Schema '{name}' not found")

    return {"ok": True}
