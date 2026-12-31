# EcoCity AI Testing Suite

Run automated backend API & Generative AI tests from the repository root:

```bash
python -m pytest testing/test_api.py -v
python -m pytest testing/test_ai.py -v
python -m pytest testing/test_pyspark_api.py -v
```

- `test_api.py`: Verifies health check, JWT authentication, password validation, CRUD + RBAC across Waste, Categories, Users, AI Reports, and ETL Jobs, dashboard aggregations, and live ML inference + evaluation metrics.
- `test_ai.py`: Verifies `/ai/status` key safety, rule-based fallback with DB context, mocked OpenAI and Google Gemini provider paths, error propagation (`provider_error` & HTTP `503` strict mode), report persistence CRUD, and estimated vs measured benefit labeling.
- `test_pyspark_api.py`: Verifies real PySpark summary JSON, all 4 exported CSV downloads, Manager RBAC (`403`), and HTTP `503` unavailable runtime error handling.
