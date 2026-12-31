"""
AWS S3 storage adapter for EcoCity AI datasets and generated AI reports.

Supports BOTH authentication modes:
1. IAM Instance Role / AWS SSO / AWS CLI profile (recommended on EC2 — zero
   static keys in .env or container images).
2. Explicit AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY env vars (optional).

When AWS_S3_BUCKET is unset (or credentials are unavailable/expired), calls
log a warning and return None so local storage remains fully functional.
"""

from __future__ import annotations

import logging
import os
from typing import Optional

from app.config import settings

logger = logging.getLogger("ecocity.s3")


def is_s3_configured() -> bool:
    """True when an S3 bucket is configured via env (IAM role or static keys)."""
    return bool(settings.AWS_S3_BUCKET)


def _has_explicit_keys() -> bool:
    return bool(settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY)


def get_s3_auth_mode() -> str:
    if not is_s3_configured():
        return "disabled"
    if _has_explicit_keys():
        return "env_access_keys"
    if os.getenv("AWS_PROFILE") or os.getenv("AWS_ROLE_ARN"):
        return "aws_profile_or_role"
    return "default_iam_chain"


def _build_s3_client():
    import boto3

    kwargs = {"region_name": settings.AWS_REGION}
    if _has_explicit_keys():
        kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
        kwargs["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY
    return boto3.client("s3", **kwargs)


def upload_file_to_s3(local_path: str, object_key: str) -> Optional[str]:
    if not is_s3_configured():
        return None
    try:
        s3 = _build_s3_client()
        s3.upload_file(local_path, settings.AWS_S3_BUCKET, object_key)
        uri = f"s3://{settings.AWS_S3_BUCKET}/{object_key}"
        logger.info("Uploaded file to %s (auth=%s)", uri, get_s3_auth_mode())
        return uri
    except Exception as exc:
        logger.warning("S3 file upload skipped/failed for %s: %s", object_key, exc)
        return None


def upload_bytes_to_s3(data: bytes, object_key: str, content_type: str = "text/markdown") -> Optional[str]:
    if not is_s3_configured():
        return None
    try:
        s3 = _build_s3_client()
        s3.put_object(
            Bucket=settings.AWS_S3_BUCKET,
            Key=object_key,
            Body=data,
            ContentType=content_type,
        )
        uri = f"s3://{settings.AWS_S3_BUCKET}/{object_key}"
        logger.info("Uploaded bytes object to %s (auth=%s)", uri, get_s3_auth_mode())
        return uri
    except Exception as exc:
        logger.warning("S3 put_object skipped/failed for %s: %s", object_key, exc)
        return None


def delete_s3_object(object_key: str) -> bool:
    if not is_s3_configured() or not object_key:
        return False
    # Accept either raw key or full s3://bucket/key URI
    prefix = f"s3://{settings.AWS_S3_BUCKET}/"
    key = object_key[len(prefix):] if object_key.startswith(prefix) else object_key
    try:
        s3 = _build_s3_client()
        s3.delete_object(Bucket=settings.AWS_S3_BUCKET, Key=key)
        logger.info("Deleted s3://%s/%s", settings.AWS_S3_BUCKET, key)
        return True
    except Exception as exc:
        logger.warning("S3 delete skipped/failed for %s: %s", key, exc)
        return False
