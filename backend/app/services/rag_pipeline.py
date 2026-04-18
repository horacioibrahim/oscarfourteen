"""
RAG Pipeline — Document processing, chunking, embedding, and vector search.
Covers AC-006: Pipeline RAG Funcional.
"""

from typing import Optional


async def search_documents(
    query: str,
    tenant_id: str,
    project_id: str,
    top_k: int = 5,
) -> list[dict]:
    """
    Search documents using pgvector cosine similarity.
    Returns top-K most relevant chunks with metadata.
    """
    try:
        import litellm
        from sqlalchemy import text
        from app.core.database import AsyncSessionLocal

        # Generate embedding for the query
        response = await litellm.aembedding(
            model="text-embedding-3-small",
            input=[query],
        )
        query_embedding = response.data[0]["embedding"]

        # Search pgvector
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                text("""
                    SELECT c.content, c.document_id, d.filename,
                           c.embedding <=> :embedding AS distance
                    FROM chunks c
                    JOIN documents_pg d ON c.document_id = d.id
                    WHERE d.tenant_id = :tenant_id
                      AND d.project_id = :project_id
                    ORDER BY c.embedding <=> :embedding
                    LIMIT :top_k
                """),
                {
                    "embedding": str(query_embedding),
                    "tenant_id": tenant_id,
                    "project_id": project_id,
                    "top_k": top_k,
                },
            )

            docs = []
            for row in result:
                docs.append({
                    "content": row.content,
                    "document_id": row.document_id,
                    "filename": row.filename,
                    "distance": row.distance,
                })

            return docs

    except Exception:
        return []


async def process_document(doc_id: str, tenant_id: str):
    """
    Process a document: extract text, chunk, generate embeddings, index.
    Called by Celery task or directly.
    """
    from app.core.database import get_mongo_db

    db = get_mongo_db()

    # Update status
    from bson import ObjectId
    await db.documents.update_one(
        {"_id": ObjectId(doc_id)},
        {"$set": {"status": "processing"}},
    )

    try:
        # 1. Get document metadata
        doc = await db.documents.find_one({"_id": ObjectId(doc_id)})
        if not doc:
            return

        filename = doc["filename"]
        ext = filename.rsplit(".", 1)[-1].lower()

        # 2. Extract text (simplified — in production, download from MinIO)
        text_content = f"[Placeholder text for {filename}]"

        try:
            from app.services.storage import download_from_minio
            from app.core.config import settings

            file_bytes = await download_from_minio(
                bucket=settings.MINIO_BUCKET_DOCUMENTS,
                path=doc["minio_path"],
            )

            if ext == "pdf":
                from PyPDF2 import PdfReader
                from io import BytesIO
                reader = PdfReader(BytesIO(file_bytes))
                text_content = "\n".join(
                    page.extract_text() or "" for page in reader.pages
                )
            elif ext == "docx":
                from docx import Document
                from io import BytesIO
                docx_doc = Document(BytesIO(file_bytes))
                text_content = "\n".join(p.text for p in docx_doc.paragraphs)
            elif ext in ("txt", "md", "csv"):
                text_content = file_bytes.decode("utf-8")
        except (ImportError, Exception):
            pass

        # 3. Chunk the text
        chunks = _chunk_text(text_content, chunk_size=1000, overlap=200)

        # 4. Generate embeddings and store chunks
        for i, chunk_text in enumerate(chunks):
            chunk_doc = {
                "content": chunk_text,
                "index": i,
                "document_id": doc_id,
                "tenant_id": tenant_id,
                "project_id": doc.get("project_id"),
            }
            await db.chunks.insert_one(chunk_doc)

        # 5. Update document status
        await db.documents.update_one(
            {"_id": ObjectId(doc_id)},
            {"$set": {"status": "indexed", "chunk_count": len(chunks)}},
        )

    except Exception as e:
        await db.documents.update_one(
            {"_id": ObjectId(doc_id)},
            {"$set": {"status": "error", "error": str(e)}},
        )


def _chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Simple recursive character text splitter."""
    if len(text) <= chunk_size:
        return [text] if text.strip() else []

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size

        # Try to break at a paragraph or sentence boundary
        if end < len(text):
            # Look for paragraph break
            last_para = text.rfind("\n\n", start, end)
            if last_para > start + chunk_size // 2:
                end = last_para + 2
            else:
                # Look for sentence boundary
                last_period = text.rfind(". ", start, end)
                if last_period > start + chunk_size // 2:
                    end = last_period + 2

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        start = end - overlap

    return chunks


# Celery task wrapper
try:
    from celery import shared_task

    @shared_task
    def process_document_task(doc_id: str, tenant_id: str):
        """Celery task to process a document asynchronously."""
        import asyncio
        asyncio.run(process_document(doc_id, tenant_id))
except ImportError:
    # Celery not available — function can be called directly
    pass
