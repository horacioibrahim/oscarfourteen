"""
MinIO storage service — upload/download files.
"""

from io import BytesIO
from minio import Minio

from app.core.config import settings


def _get_client() -> Minio:
    return Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_USER,
        secret_key=settings.MINIO_PASSWORD,
        secure=settings.MINIO_USE_SSL,
    )


async def upload_to_minio(bucket: str, path: str, data: bytes, content_type: str):
    """Upload a file to MinIO."""
    client = _get_client()
    client.put_object(
        bucket_name=bucket,
        object_name=path,
        data=BytesIO(data),
        length=len(data),
        content_type=content_type,
    )


async def download_from_minio(bucket: str, path: str) -> bytes:
    """Download a file from MinIO."""
    client = _get_client()
    response = client.get_object(bucket_name=bucket, object_name=path)
    data = response.read()
    response.close()
    response.release_conn()
    return data
