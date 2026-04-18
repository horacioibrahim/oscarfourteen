"""Health check endpoint."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check — returns OK if the API is running."""
    return {"status": "ok", "service": "scaffold-ai"}
