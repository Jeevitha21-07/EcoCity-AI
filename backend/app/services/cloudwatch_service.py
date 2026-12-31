"""
Structured Logging & Optional AWS CloudWatch Logs Integration.

In production on AWS EC2 with Docker, the recommended path is writing
structured JSON logs to stdout and shipping them via Docker's `awslogs`
logging driver (configured in `docker-compose.prod.yml`).

Additionally, when CLOUDWATCH_DIRECT_LOGGING=true is set in backend env,
this helper attempts to attach a lightweight boto3 CloudWatch Logs emitter
for direct log shipping (never crashing startup if credentials are absent).
"""

from __future__ import annotations

import json
import logging
import os
import time
from datetime import datetime, timezone
from typing import Optional

from app.config import settings

logger = logging.getLogger("ecocity.cloudwatch")


class StructuredJsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON suitable for CloudWatch Logs Insights."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "env": settings.APP_ENV,
        }
        for attr in ("http_method", "http_path", "status_code", "duration_ms", "event"):
            if hasattr(record, attr):
                payload[attr] = getattr(record, attr)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


class DirectCloudWatchHandler(logging.Handler):
    """Best-effort single-event CloudWatch Logs handler (opt-in via env)."""

    def __init__(self, log_group: str, region: str) -> None:
        super().__init__(level=logging.INFO)
        self.log_group = log_group
        self.stream_name = f"ecocity-backend-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"
        self.region = region
        self._client = None
        self._ready = False
        self._init_stream()

    def _init_stream(self) -> None:
        import boto3

        kwargs = {"region_name": self.region}
        if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
            kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
            kwargs["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY
        self._client = boto3.client("logs", **kwargs)
        try:
            self._client.create_log_group(logGroupName=self.log_group)
        except Exception:
            pass  # Already exists or managed by IaC
        self._client.create_log_stream(logGroupName=self.log_group, logStreamName=self.stream_name)
        self._ready = True

    def emit(self, record: logging.LogRecord) -> None:
        if not self._ready or not self._client:
            return
        try:
            self._client.put_log_events(
                logGroupName=self.log_group,
                logStreamName=self.stream_name,
                logEvents=[
                    {
                        "timestamp": int(time.time() * 1000),
                        "message": self.format(record),
                    }
                ],
            )
        except Exception:
            # Never break API responses due to telemetry issues
            pass


def configure_logging() -> Optional[str]:
    """
    Configures root logging. Uses structured JSON format when APP_ENV=production
    or LOG_FORMAT=json. Returns the active CloudWatch log group if direct
    logging was successfully attached.
    """
    use_json = settings.APP_ENV.lower() == "production" or os.getenv("LOG_FORMAT", "").lower() == "json"
    root = logging.getLogger()
    root.setLevel(logging.INFO)

    if use_json:
        for handler in root.handlers:
            handler.setFormatter(StructuredJsonFormatter())

    direct_enabled = os.getenv("CLOUDWATCH_DIRECT_LOGGING", "false").lower() == "true"
    if direct_enabled and settings.CLOUDWATCH_LOG_GROUP:
        try:
            cw = DirectCloudWatchHandler(
                log_group=settings.CLOUDWATCH_LOG_GROUP,
                region=settings.AWS_REGION,
            )
            cw.setFormatter(StructuredJsonFormatter())
            root.addHandler(cw)
            logger.info("Direct CloudWatch logging enabled (group=%s)", settings.CLOUDWATCH_LOG_GROUP)
            return settings.CLOUDWATCH_LOG_GROUP
        except Exception as exc:
            logger.warning("Direct CloudWatch logging skipped/unavailable: %s", exc)
    return None
