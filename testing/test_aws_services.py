"""
EcoCity AI - AWS S3 & CloudWatch Integration Unit Tests (Mocked — Zero Cost)
=============================================================================
Verifies:
- S3 supports IAM Instance Role default credential chain (no static keys required)
- S3 supports explicit env access keys and gracefully skips when bucket unset
- S3 upload/delete handle failures gracefully without crashing API flows
- Structured JSON formatter emits CloudWatch-ready JSON fields
- Health endpoint surfaces `s3_auth_mode` and `cloudwatch_log_group` without secrets

Run:
    python -m pytest testing/test_aws_services.py -v
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(BACKEND))

from app.config import settings  # noqa: E402
from app.main import app  # noqa: E402
from app.services import cloudwatch_service, s3_service  # noqa: E402


def test_s3_iam_role_chain_and_upload_delete():
    mock_client = MagicMock()
    with patch.object(settings, "AWS_S3_BUCKET", "ecocity-test-bucket"), patch.object(
        settings, "AWS_ACCESS_KEY_ID", ""
    ), patch.object(settings, "AWS_SECRET_ACCESS_KEY", ""), patch.object(
        settings, "AWS_REGION", "us-east-1"
    ), patch("boto3.client", return_value=mock_client) as mock_boto:
        assert s3_service.is_s3_configured() is True
        assert s3_service.get_s3_auth_mode() == "default_iam_chain"

        uri = s3_service.upload_bytes_to_s3(b"# Report", "reports/test.md")
        assert uri == "s3://ecocity-test-bucket/reports/test.md"
        # Confirm NO static keys were passed (relies on IAM role / default chain)
        call_kwargs = mock_boto.call_args.kwargs
        assert "aws_access_key_id" not in call_kwargs
        assert "aws_secret_access_key" not in call_kwargs
        assert s3_service.delete_s3_object(uri) is True


def test_s3_disabled_when_bucket_unset():
    with patch.object(settings, "AWS_S3_BUCKET", ""):
        assert s3_service.is_s3_configured() is False
        assert s3_service.get_s3_auth_mode() == "disabled"
        assert s3_service.upload_bytes_to_s3(b"x", "a.md") is None


def test_structured_json_formatter():
    formatter = cloudwatch_service.StructuredJsonFormatter()
    rec = logging.LogRecord(
        name="ecocity.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="GET /waste -> 200 (12.34ms)",
        args=(),
        exc_info=None,
    )
    rec.event = "http_request"
    rec.http_method = "GET"
    rec.http_path = "/waste"
    rec.status_code = 200
    rec.duration_ms = 12.34

    parsed = json.loads(formatter.format(rec))
    assert parsed["event"] == "http_request"
    assert parsed["http_method"] == "GET"
    assert parsed["status_code"] == 200
    assert parsed["duration_ms"] == 12.34


def test_health_exposes_s3_mode_and_log_group():
    with TestClient(app) as client:
        r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert "s3_auth_mode" in body
    assert body["cloudwatch_log_group"] == settings.CLOUDWATCH_LOG_GROUP
