"""
Dynamic CRUD API — Auto-generates REST endpoints from JSON-Schema definitions.
Covers AC-003: CRUD Dinamico via JSON-Schema (runtime CRUD part).
"""

from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status
import jsonschema

from app.core.database import get_mongo_db
from app.core.security import get_current_user

router = APIRouter()


def _serialize(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc


async def _get_schema(entity: str, tenant_id: str) -> dict:
    """Fetch the JSON-Schema for an entity."""
    db = get_mongo_db()
    schema_doc = await db.schemas.find_one({"name": entity, "tenant_id": tenant_id})
    if not schema_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Entity '{entity}' not found. Register it first via /api/schemas.",
        )
    return schema_doc


@router.get("/{entity}")
async def list_records(
    entity: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    sort: Optional[str] = None,
    search: Optional[str] = None,
    current_user=Depends(get_current_user),
):
    """
    List records of a dynamic entity with pagination, sorting, and search.
    Collection name: data_{entity}
    """
    tenant_id = current_user.tenant_id
    schema_doc = await _get_schema(entity, tenant_id)
    db = get_mongo_db()

    collection_name = f"data_{entity}"
    col = db[collection_name]

    # Build query
    query = {"tenant_id": tenant_id, "deleted_at": None}

    # Search across searchable fields
    if search and schema_doc.get("searchable_fields"):
        search_conditions = [
            {field: {"$regex": search, "$options": "i"}}
            for field in schema_doc["searchable_fields"]
        ]
        query["$or"] = search_conditions

    # Sorting
    sort_field = "created_at"
    sort_order = -1
    if sort:
        if sort.startswith("-"):
            sort_field = sort[1:]
            sort_order = -1
        else:
            sort_field = sort
            sort_order = 1
    elif schema_doc.get("default_sort"):
        sort_field = schema_doc["default_sort"].get("field", "created_at")
        sort_order = -1 if schema_doc["default_sort"].get("order") == "desc" else 1

    # Pagination
    skip = (page - 1) * limit
    total = await col.count_documents(query)

    cursor = col.find(query).sort(sort_field, sort_order).skip(skip).limit(limit)
    items = []
    async for doc in cursor:
        items.append(_serialize(doc))

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit,
        "schema": schema_doc.get("schema"),
        "ui_schema": schema_doc.get("ui_schema"),
        "table_columns": schema_doc.get("table_columns"),
    }


@router.get("/{entity}/{record_id}")
async def get_record(entity: str, record_id: str, current_user=Depends(get_current_user)):
    """Get a single record by ID."""
    tenant_id = current_user.tenant_id
    await _get_schema(entity, tenant_id)  # validate entity exists
    db = get_mongo_db()

    doc = await db[f"data_{entity}"].find_one(
        {"_id": ObjectId(record_id), "tenant_id": tenant_id, "deleted_at": None}
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")

    return _serialize(doc)


@router.post("/{entity}", status_code=status.HTTP_201_CREATED)
async def create_record(entity: str, body: dict, current_user=Depends(get_current_user)):
    """
    Create a record for a dynamic entity.
    Validates the body against the entity's JSON-Schema before inserting.
    """
    tenant_id = current_user.tenant_id
    schema_doc = await _get_schema(entity, tenant_id)
    db = get_mongo_db()

    # Validate data against JSON-Schema
    try:
        jsonschema.validate(instance=body, schema=schema_doc["schema"])
    except jsonschema.ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Validation error: {e.message}",
        )

    # Add metadata
    doc = {
        **body,
        "tenant_id": tenant_id,
        "created_by": current_user.id,
        "updated_by": current_user.id,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
        "deleted_at": None,
    }

    result = await db[f"data_{entity}"].insert_one(doc)
    doc["id"] = str(result.inserted_id)
    doc.pop("_id", None)

    return doc


@router.put("/{entity}/{record_id}")
async def update_record(
    entity: str, record_id: str, body: dict, current_user=Depends(get_current_user)
):
    """Update a record. Validates against JSON-Schema."""
    tenant_id = current_user.tenant_id
    schema_doc = await _get_schema(entity, tenant_id)
    db = get_mongo_db()

    # Validate data
    try:
        jsonschema.validate(instance=body, schema=schema_doc["schema"])
    except jsonschema.ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Validation error: {e.message}",
        )

    update_data = {
        **body,
        "updated_by": current_user.id,
        "updated_at": datetime.now(timezone.utc),
    }

    result = await db[f"data_{entity}"].update_one(
        {"_id": ObjectId(record_id), "tenant_id": tenant_id, "deleted_at": None},
        {"$set": update_data},
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")

    return {"ok": True}


@router.delete("/{entity}/{record_id}")
async def delete_record(entity: str, record_id: str, current_user=Depends(get_current_user)):
    """Soft delete a record (sets deleted_at)."""
    tenant_id = current_user.tenant_id
    await _get_schema(entity, tenant_id)
    db = get_mongo_db()

    result = await db[f"data_{entity}"].update_one(
        {"_id": ObjectId(record_id), "tenant_id": tenant_id, "deleted_at": None},
        {"$set": {"deleted_at": datetime.now(timezone.utc), "updated_by": current_user.id}},
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")

    return {"ok": True}
