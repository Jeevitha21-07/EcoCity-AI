# Machine Learning Module

Run training & evaluation:
```bash
python machine_learning/train_models.py
```

Outputs in `machine_learning/models/`:
- `waste_classifier.joblib` — Random Forest Classifier (7 waste categories)
- `waste_regressor.joblib` — Random Forest Regressor (monthly zone waste prediction)
- `zone_cluster_kmeans.joblib` — K-Means Clustering (k=3 waste zones)
- `evaluation_metrics.json` — Verified held-out test metrics loaded by `GET /ml/evaluation`
