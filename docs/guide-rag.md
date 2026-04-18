# 📄 Guide: How to Upload Documents and Use RAG

This guide walks you through the full RAG (Retrieval-Augmented Generation) pipeline in ScaffoldAi — from file upload to AI-powered answers with citations.

---

## Overview

The RAG pipeline processes documents through 4 stages:

```
Upload → Extract Text → Chunk → Embed → Vector Search → AI Answer
```

**Supported file types:** `.txt`, `.pdf`, `.docx`, `.md`, `.csv`
**Max file size:** 50MB

---

## Step 1 — Upload a Document

```bash
curl -X POST http://localhost:8000/api/documents/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@/path/to/company-handbook.pdf"
```

**Response:**
```json
{
  "id": "doc_abc123",
  "filename": "company-handbook.pdf",
  "file_size": 2456789,
  "content_type": "application/pdf",
  "status": "pending_processing",
  "minio_path": "tenant-uuid/default/company-handbook.pdf"
}
```

The document is:
1. Stored in **MinIO** (S3-compatible storage)
2. Queued for async processing (chunking + embedding)

---

## Step 2 — Check Processing Status

```bash
curl http://localhost:8000/api/documents \
  -H "Authorization: Bearer $TOKEN"
```

**Response:**
```json
{
  "items": [
    {
      "id": "doc_abc123",
      "filename": "company-handbook.pdf",
      "file_size": 2456789,
      "status": "indexed",
      "chunks_count": 42,
      "created_at": "2026-04-18T15:00:00Z"
    }
  ],
  "total": 1
}
```

Status values:
- `pending_processing` — Queued for chunking
- `processing` — Currently being chunked and embedded
- `indexed` — Ready for search
- `error` — Processing failed

---

## Step 3 — Search with AI Agent

Create an agent with the `document_search` skill (see [Agent Guide](guide-agents.md)):

```bash
curl -X POST http://localhost:8000/api/agents \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Knowledge Base Agent",
    "model": "gpt-4o-mini",
    "system_prompt": "You are a knowledge base assistant. Search through uploaded documents to answer questions. Always cite the specific document and section where you found the information. If you cannot find relevant information, say so clearly.",
    "skills": ["document_search"],
    "temperature": 0.2
  }'
```

---

## Step 4 — Chat with Context

```bash
curl -N -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "agent_id": "{knowledge_base_agent_id}",
    "message": "What is our vacation policy?"
  }'
```

**Behind the scenes:**
1. User query is converted to an embedding
2. Cosine similarity search in **pgvector** finds top-K relevant chunks
3. Chunks are injected into the agent's prompt as context
4. LLM generates answer with citations
5. Response streams via SSE

**Example response:**
```
According to the Company Handbook (Section 3.2, page 15):

- Full-time employees receive 20 days of paid vacation per year
- Vacation days accrue monthly at 1.67 days/month
- Unused days carry over up to a maximum of 30 days

📎 Source: company-handbook.pdf, Section 3.2
```

---

## Pipeline Details

### Text Extraction

| File Type | Extractor |
|-----------|-----------|
| `.txt`, `.md` | Direct read (UTF-8) |
| `.pdf` | PyPDF2 |
| `.docx` | python-docx |
| `.csv` | Row-by-row text conversion |

### Chunking Strategy

Uses `RecursiveCharacterTextSplitter` with:
- **Chunk size:** 1000 characters
- **Overlap:** 200 characters
- **Separators:** `\n\n`, `\n`, `. `, ` `

This ensures each chunk maintains semantic coherence while staying within embedding model limits.

### Embedding & Storage

- **Model:** OpenAI `text-embedding-3-small` (via LiteLLM)
- **Dimensions:** 1536
- **Storage:** pgvector with HNSW index
- **Similarity:** Cosine distance

### Search Parameters

- **Top-K:** 5 chunks (configurable)
- **Similarity threshold:** 0.7 (configurable)
- **Scope:** Filtered by `tenant_id` for isolation

---

## Managing Documents

### List all documents

```bash
curl http://localhost:8000/api/documents \
  -H "Authorization: Bearer $TOKEN"
```

### Delete a document

Deleting removes the MongoDB record, MinIO file, and all associated chunks/embeddings:

```bash
curl -X DELETE http://localhost:8000/api/documents/{document_id} \
  -H "Authorization: Bearer $TOKEN"
```

---

## Frontend UI

1. Navigate to **http://localhost:3000**
2. Click **"Documents"** in the sidebar
3. **Drag and drop** files to upload
4. View processing status for each document
5. Go to **"Chat"** and select a RAG-enabled agent to ask questions

---

## Multi-Tenant Isolation

Documents are isolated per tenant:
- **MinIO path:** `{tenant_id}/{project_id}/{filename}`
- **MongoDB records:** filtered by `tenant_id`
- **pgvector embeddings:** filtered by `tenant_id` during search

**Tenant A's documents are never searchable by Tenant B.**

---

## Troubleshooting

| Issue | Cause | Fix |
|-------|-------|-----|
| Upload returns 400 | Unsupported file type | Check supported extensions |
| Status stuck on `pending_processing` | Celery/Redis not running | Start Redis + Celery worker |
| Empty search results | No embeddings generated | Check `OPENAI_API_KEY` is set |
| Slow search | Missing pgvector index | Run `CREATE INDEX` on embeddings table |

---

## Next Steps

- **[Guide: Dynamic Entities](guide-entities.md)** — Create data structures for your B2B app
- **[Guide: AI Agents](guide-agents.md)** — Set up supervisor hierarchies
