"""
Menus API — Dynamic menu items stored in MongoDB.
Covers AC-002: Menu Dinamico via Banco de Dados.
"""

from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.database import get_mongo_db
from app.core.security import get_current_user

router = APIRouter()


class MenuItemCreate(BaseModel):
    label: str = Field(..., min_length=1, max_length=100)
    icon: str = Field(default="Circle", max_length=50)
    route: str = Field(..., min_length=1, max_length=200)
    order: int = Field(default=0)
    parent_id: Optional[str] = None
    permissions: list[str] = Field(default_factory=lambda: ["admin", "member"])


class MenuItemUpdate(BaseModel):
    label: Optional[str] = None
    icon: Optional[str] = None
    route: Optional[str] = None
    order: Optional[int] = None
    parent_id: Optional[str] = None
    permissions: Optional[list[str]] = None


class ReorderRequest(BaseModel):
    items: list[dict]  # [{"id": "...", "order": 0}, ...]


def _serialize_menu(doc: dict) -> dict:
    """Convert MongoDB document to JSON-safe dict."""
    doc["id"] = str(doc.pop("_id"))
    return doc


@router.get("")
async def list_menus(current_user=Depends(get_current_user)):
    """
    Get all menu items for the current tenant, filtered by user's role.
    Returns a flat list — frontend builds the tree.
    """
    db = get_mongo_db()
    tenant_id = current_user.tenant_id
    cursor = db.menu_items.find(
        {"tenant_id": tenant_id, "permissions": {"$in": [current_user.role]}}
    ).sort("order", 1)

    items = []
    async for doc in cursor:
        items.append(_serialize_menu(doc))

    return {"items": items}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_menu(body: MenuItemCreate, current_user=Depends(get_current_user)):
    """Create a new menu item."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    doc = {
        **body.model_dump(),
        "tenant_id": tenant_id,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }

    result = await db.menu_items.insert_one(doc)
    doc["id"] = str(result.inserted_id)
    doc.pop("_id", None)

    return doc


@router.put("/{menu_id}")
async def update_menu(menu_id: str, body: MenuItemUpdate, current_user=Depends(get_current_user)):
    """Update an existing menu item."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    update_data = {k: v for k, v in body.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc)

    result = await db.menu_items.update_one(
        {"_id": ObjectId(menu_id), "tenant_id": tenant_id},
        {"$set": update_data},
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")

    return {"ok": True}


@router.delete("/{menu_id}")
async def delete_menu(menu_id: str, current_user=Depends(get_current_user)):
    """Delete a menu item."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    result = await db.menu_items.delete_one(
        {"_id": ObjectId(menu_id), "tenant_id": tenant_id}
    )

    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")

    return {"ok": True}


@router.put("/reorder")
async def reorder_menus(body: ReorderRequest, current_user=Depends(get_current_user)):
    """Reorder menu items via list of {id, order}."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    for item in body.items:
        await db.menu_items.update_one(
            {"_id": ObjectId(item["id"]), "tenant_id": tenant_id},
            {"$set": {"order": item["order"], "updated_at": datetime.now(timezone.utc)}},
        )

    return {"ok": True}
