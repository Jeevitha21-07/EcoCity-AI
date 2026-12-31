"""
EcoCity AI - Dedicated Generative AI Test Suite
===============================================
Tests all three Generative AI features across:
- Rule-based fallback mode (when no API keys are configured)
- Mocked OpenAI provider path (without exposing/requiring real keys)
- Mocked Google Gemini provider path (without exposing/requiring real keys)
- Error propagation (`provider_error` with allow_fallback=True, HTTP 503 with allow_fallback=False)
- DB persistence lifecycle for AI sustainability reports
- Verified-measurement vs estimated-benefit labeling on recommendations

Run:
    python -m pytest testing/test_ai.py -v
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(BACKEND))

from app.config import settings  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _auth_header(client: TestClient) -> dict:
    r = client.post("/auth/login", json={"email": "admin@ecocity.ai", "password": "Password123"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_ai_status_never_leaks_keys(client: TestClient):
    h = _auth_header(client)
    with patch.object(settings, "OPENAI_API_KEY", "sk-secret-test-key"), patch.object(
        settings, "GEMINI_API_KEY", ""
    ):
        r = client.get("/ai/status", headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["openai_configured"] is True
    assert body["gemini_configured"] is False
    assert body["active_mode"] == "live_llm"
    assert "sk-secret-test-key" not in r.text


def test_chatbot_fallback_and_db_context(client: TestClient):
    h = _auth_header(client)
    with patch.object(settings, "OPENAI_API_KEY", ""), patch.object(settings, "GEMINI_API_KEY", ""):
        r = client.post(
            "/ai/chat",
            headers=h,
            json={
                "message": "How should plastic waste be recycled?",
                "history": [{"role": "user", "content": "Hello"}, {"role": "assistant", "content": "Hi!"}],
            },
        )
    assert r.status_code == 200
    data = r.json()
    assert data["is_fallback"] is True
    assert "Fallback" in data["provider"]
    assert data["context_summary"]["total_records"] > 0
    assert "Plastic" in data["reply"]


def test_chatbot_mocked_openai_provider(client: TestClient):
    h = _auth_header(client)
    fake_resp = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="Live OpenAI advice based on your DB."))]
    )
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = fake_resp

    with patch.object(settings, "OPENAI_API_KEY", "sk-mock"), patch.object(
        settings, "GEMINI_API_KEY", ""
    ), patch("openai.OpenAI", return_value=mock_client) as mock_cls:
        r = client.post(
            "/ai/chat",
            headers=h,
            json={
                "message": "Summarize pending waste priorities.",
                "history": [{"role": "user", "content": "Previous question"}],
                "provider": "openai",
            },
        )
    assert r.status_code == 200
    data = r.json()
    assert data["is_fallback"] is False
    assert data["provider"].startswith("OpenAI")
    assert data["provider_error"] is None
    assert "Live OpenAI advice" in data["reply"]
    mock_cls.assert_called_once_with(api_key="sk-mock")
    # Ensure conversation history was forwarded to OpenAI
    sent_messages = mock_client.chat.completions.create.call_args.kwargs["messages"]
    assert any(m["content"] == "Previous question" for m in sent_messages)


def test_chatbot_provider_error_and_strict_mode(client: TestClient):
    h = _auth_header(client)
    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = RuntimeError("Rate limit exceeded")

    # allow_fallback=True surfaces error clearly while returning fallback
    with patch.object(settings, "OPENAI_API_KEY", "sk-mock"), patch.object(
        settings, "GEMINI_API_KEY", ""
    ), patch("openai.OpenAI", return_value=mock_client):
        r_fb = client.post(
            "/ai/chat",
            headers=h,
            json={"message": "How to compost?", "provider": "openai", "allow_fallback": True},
        )
    assert r_fb.status_code == 200
    assert r_fb.json()["is_fallback"] is True
    assert "Rate limit exceeded" in (r_fb.json()["provider_error"] or "")

    # allow_fallback=False returns HTTP 503 with clear error detail
    with patch.object(settings, "OPENAI_API_KEY", "sk-mock"), patch.object(
        settings, "GEMINI_API_KEY", ""
    ), patch("openai.OpenAI", return_value=mock_client):
        r_err = client.post(
            "/ai/chat",
            headers=h,
            json={"message": "How to compost?", "provider": "openai", "allow_fallback": False},
        )
    assert r_err.status_code == 503
    assert "Rate limit exceeded" in r_err.json()["detail"]


def test_report_generator_mocked_openai_and_crud(client: TestClient):
    h = _auth_header(client)
    fake_resp = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="# Executive Waste Report\n\n## Summary\nMocked LLM report grounded in live DB stats."
                )
            )
        ]
    )
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = fake_resp

    with patch.object(settings, "OPENAI_API_KEY", "sk-mock"), patch.object(
        settings, "GEMINI_API_KEY", ""
    ), patch("openai.OpenAI", return_value=mock_client):
        gen = client.post(
            "/ai/generate-report",
            headers=h,
            json={
                "report_title": "AI Suite Test Report",
                "report_type": "Executive Waste Audit",
                "provider": "openai",
            },
        )
    assert gen.status_code == 200, gen.text
    rep = gen.json()
    assert rep["is_fallback"] is False
    assert rep["provider_used"].startswith("OpenAI")
    assert "Mocked LLM report" in rep["content_markdown"]

    # Edit & verify persistence, then delete cleanly
    rid = rep["id"]
    upd = client.put(f"/ai/reports/{rid}", headers=h, json={"report_title": "AI Suite Test Report (Edited)"})
    assert upd.status_code == 200
    assert upd.json()["report_title"] == "AI Suite Test Report (Edited)"
    assert client.delete(f"/ai/reports/{rid}", headers=h).status_code == 200


def test_recommendations_mocked_gemini_and_estimate_basis(client: TestClient):
    h = _auth_header(client)
    fake_gemini_resp = SimpleNamespace(text="Gemini advises immediate resin sorting and hot washing.")
    mock_genai_client = MagicMock()
    mock_genai_client.models.generate_content.return_value = fake_gemini_resp

    with patch.object(settings, "OPENAI_API_KEY", ""), patch.object(
        settings, "GEMINI_API_KEY", "gem-mock"
    ), patch("google.genai.Client", return_value=mock_genai_client):
        r = client.post(
            "/ai/recommendations",
            headers=h,
            json={
                "category": "Plastic",
                "quantity_kg": 300,
                "contamination_pct": 10,
                "location_type": "Commercial",
                "provider": "gemini",
            },
        )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["is_fallback"] is False
    assert data["provider"].startswith("Gemini")
    assert data["is_estimate_only"] is True
    assert "Estimated (not directly measured)" in data["environmental_benefit_basis"]
    assert "Gemini advises" in data["ai_narrative"]
