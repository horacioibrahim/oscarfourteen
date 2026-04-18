"""
Tests for Documents/RAG API — Covers AC-006: Pipeline RAG Funcional.
Tests: upload, listing, deletion, file validation.
"""

import pytest
from io import BytesIO


@pytest.mark.asyncio
class TestDocumentsUpload:
    """AC-006: Document upload and management."""

    async def test_upload_txt_document(self, client, auth_headers):
        """Upload a TXT document returns 201."""
        file_content = b"This is a test document for RAG indexing."
        response = await client.post(
            "/api/documents/upload",
            files={"file": ("test.txt", BytesIO(file_content), "text/plain")},
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["filename"] == "test.txt"
        assert data["file_size"] == len(file_content)
        assert data["status"] in ("uploaded", "pending_processing")

    async def test_upload_invalid_extension(self, client, auth_headers):
        """Upload file with invalid extension returns 400."""
        response = await client.post(
            "/api/documents/upload",
            files={"file": ("malware.exe", BytesIO(b"bad"), "application/octet-stream")},
            headers=auth_headers,
        )
        assert response.status_code == 400

    async def test_list_documents(self, client, auth_headers):
        """List documents for the current tenant."""
        # Upload a document first
        await client.post(
            "/api/documents/upload",
            files={"file": ("doc1.txt", BytesIO(b"content"), "text/plain")},
            headers=auth_headers,
        )

        response = await client.get("/api/documents", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

    async def test_delete_document(self, client, auth_headers):
        """Delete a document."""
        upload = await client.post(
            "/api/documents/upload",
            files={"file": ("to_delete.txt", BytesIO(b"content"), "text/plain")},
            headers=auth_headers,
        )
        doc_id = upload.json()["id"]

        response = await client.delete(f"/api/documents/{doc_id}", headers=auth_headers)
        assert response.status_code == 200


@pytest.mark.asyncio
class TestRAGPipeline:
    """AC-006: Chunking and text processing."""

    def test_chunk_text_basic(self):
        """Chunking splits text correctly."""
        from app.services.rag_pipeline import _chunk_text

        text = "Word " * 500  # ~2500 chars
        chunks = _chunk_text(text, chunk_size=1000, overlap=200)

        assert len(chunks) >= 2
        # Each chunk should be <= ~1000 chars (may vary due to boundary seeking)
        for chunk in chunks:
            assert len(chunk) <= 1200  # Allow some tolerance

    def test_chunk_text_short(self):
        """Short text returns single chunk."""
        from app.services.rag_pipeline import _chunk_text

        chunks = _chunk_text("Short text", chunk_size=1000, overlap=200)
        assert len(chunks) == 1
        assert chunks[0] == "Short text"

    def test_chunk_text_empty(self):
        """Empty text returns empty list."""
        from app.services.rag_pipeline import _chunk_text

        chunks = _chunk_text("", chunk_size=1000, overlap=200)
        assert len(chunks) == 0
