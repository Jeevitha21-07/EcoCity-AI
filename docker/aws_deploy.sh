#!/usr/bin/env bash
# ==============================================================================
# EcoCity AI - AWS EC2 Production Deployment Script
# Run ON the Ubuntu EC2 instance (with Docker + IAM Instance Role attached).
# Uses docker-compose.yml + docker-compose.prod.yml so ONLY port 80 is exposed
# and logs ship to AWS CloudWatch Logs via the Docker awslogs driver.
# NEVER hardcode AWS credentials, DB passwords, or API keys in this script.
# ==============================================================================

set -euo pipefail

APP_DIR="${APP_DIR:-/opt/ecocity-ai}"
cd "$APP_DIR"

echo "[1/6] Checking Docker & Docker Compose..."
docker --version
docker compose version

echo "[2/6] Verifying production .env exists (never commit .env to GitHub)..."
if [ ! -f ".env" ]; then
  echo "ERROR: $APP_DIR/.env not found."
  echo "       Run: cp .env.prod.example .env && nano .env"
  exit 1
fi

# Safely source non-comment vars needed for preflight checks
AWS_REGION_VAL="$(grep -E '^AWS_REGION=' .env | cut -d= -f2- || echo ap-south-1)"
AWS_S3_BUCKET_VAL="$(grep -E '^AWS_S3_BUCKET=' .env | cut -d= -f2- || echo '')"

# Verify Docker daemon is active and check required env placeholders were replaced
if grep -q 'REPLACE_WITH_' .env; then
  echo "ERROR: Unreplaced placeholder(s) found in $APP_DIR/.env:"
  grep -n 'REPLACE_WITH_' .env | cut -d= -f1
  exit 1
fi

echo "[3/6] Validating merged Docker Compose configuration..."
docker compose -f docker-compose.yml -f docker-compose.prod.yml config --quiet

echo "[4/6] Checking AWS S3 bucket reachability via EC2 IAM Instance Role..."
if [ -n "$AWS_S3_BUCKET_VAL" ] && command -v aws >/dev/null 2>&1; then
  aws s3 ls "s3://$AWS_S3_BUCKET_VAL" --region "$AWS_REGION_VAL" \
    || echo "WARN: S3 bucket not reachable yet. Verify bucket name and attached IAM role."
else
  echo "INFO: AWS_S3_BUCKET unset or AWS CLI absent; skipping S3 preflight."
fi

echo "[5/6] Building and starting production containers..."
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build

echo "[6/6] Verifying stack health through Nginx reverse proxy (/api/health)..."
sleep 12
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
curl -fsS http://127.0.0.1/api/health && echo ""
echo "EcoCity AI production stack is live on port 80."
echo "Next: Configure HTTPS (Certbot/ACM + ALB) and verify logs in CloudWatch (/ecocity-ai/backend)."
