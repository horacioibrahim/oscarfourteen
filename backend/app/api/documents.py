"""
Documents API — Upload and manage documents for RAG pipeline.
Covers AC-006: Pipeline RAG Funcional.
"""

from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status, Query

from app.core.database import get_mongo_db
from app.core.security import get_current_user
from app.core.config import settings

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".csv"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


def _serialize(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc


@router.get("")
async def list_documents(
    project_id: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user=Depends(get_current_user),
):
    """List documents for the current tenant, optionally filtered by project."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    query = {"tenant_id": tenant_id}
    if project_id:
        query["project_id"] = project_id

    skip = (page - 1) * limit
    total = await db.documents.count_documents(query)

    cursor = db.documents.find(query).sort("created_at", -1).skip(skip).limit(limit)
    items = []
    async for doc in cursor:
        items.append(_serialize(doc))

    return {"items": items, "total": total, "page": page, "limit": limit}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    project_id: Optional[str] = None,
    current_user=Depends(get_current_user),
):
    """
    Upload a document for RAG indexing.
    Stores file in MinIO, creates metadata in MongoDB,
    triggers async chunking + embedding pipeline.
    """
    tenant_id = current_user.tenant_id

    # Validate file extension
    filename = file.filename or "unknown"
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' not allowed. Allowed: {ALLOWED_EXTENSIONS}",
        )

    # Read file content
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds max size of {MAX_FILE_SIZE // (1024*1024)}MB",
        )

    # Upload to MinIO
    minio_path = f"{tenant_id}/{project_id or 'default'}/{filename}"
    try:
        from app.services.storage import upload_to_minio
        await upload_to_minio(
            bucket=settings.MINIO_BUCKET_DOCUMENTS,
            path=minio_path,
            data=content,
            content_type=file.content_type or "application/octet-stream",
        )
    except ImportError:
        # Dev mode without MinIO — save path anyway
        pass

    # Create document record in MongoDB
    db = get_mongo_db()
    doc = {
        "filename": filename,
        "minio_path": minio_path,
        "file_size": len(content),
        "content_type": file.content_type,
        "project_id": project_id,
        "tenant_id": tenant_id,
        "status": "uploaded",  # uploaded -> processing -> indexed -> error
        "chunk_count": 0,
        "created_by": current_user.id,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }

    result = await db.documents.insert_one(doc)
    doc_id = str(result.inserted_id)

    # Trigger async processing (chunking + embedding)
    try:
        from app.services.rag_pipeline import process_document_task
        process_document_task.delay(doc_id, tenant_id)
    except Exception:
        # Dev/test mode without Celery/Redis — mark as pending
        await db.documents.update_one(
            {"_id": result.inserted_id},
            {"$set": {"status": "pending_processing"}},
        )

    doc["id"] = doc_id
    doc.pop("_id", None)

    return doc


@router.delete("/{doc_id}")
async def delete_document(doc_id: str, current_user=Depends(get_current_user)):
    """Delete a document and its chunks/embeddings."""
    db = get_mongo_db()
    tenant_id = current_user.tenant_id

    result = await db.documents.delete_one(
        {"_id": ObjectId(doc_id), "tenant_id": tenant_id}
    )

    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    # Delete associated chunks
    await db.chunks.delete_many({"document_id": doc_id, "tenant_id": tenant_id})

    return {"ok": True}
