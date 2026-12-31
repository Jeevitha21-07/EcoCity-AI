"""
Live ML Model Loading & Inference Service.
Loads Joblib-serialized models trained by machine_learning/train_models.py:
- waste_classifier.joblib (Random Forest Classifier)
- waste_regressor.joblib  (Random Forest Regressor)
- zone_cluster_kmeans.joblib (K-Means Clustering)
- evaluation_metrics.json (Real evaluation metrics; never fabricated)
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict

import joblib
import pandas as pd

from app.config import settings

logger = logging.getLogger("ecocity.ml")

CATEGORY_DISPOSAL_GUIDE = {
    "Plastic": (
        True,
        "High (70–85% for clean PET/HDPE)",
        "Sort by resin code (#1 PET, #2 HDPE), rinse residue, bale, and send to a mechanical plastic recovery facility.",
    ),
    "Paper": (
        True,
        "Very High (80–90% if dry & uncontaminated)",
        "Keep dry and separate from food waste; flatten cardboard and route to a paper pulping mill.",
    ),
    "Metal": (
        True,
        "Very High (85–95% infinitely recyclable)",
        "Separate ferrous and aluminum scrap magnetically; compact and deliver to a certified metal smelter.",
    ),
    "Glass": (
        True,
        "High (80–90% closed-loop remelting)",
        "Sort by color (clear, green, amber), avoid ceramics/mirrors, and transfer to a cullet glass recycler.",
    ),
    "Organic": (
        True,
        "High via Composting / Biogas (75–90%)",
        "Separate biodegradable food and yard waste for aerobic windrow composting or anaerobic digestion.",
    ),
    "Electronic": (
        True,
        "Moderate–High for precious metals (60–75%)",
        "Isolate batteries first; route strictly to an authorized e-waste dismantling and recovery facility.",
    ),
    "General Waste": (
        False,
        "Low (10–20% recoverable via sorting)",
        "Screen for missed recyclables; send residual non-recyclable waste to waste-to-energy or engineered landfill.",
    ),
}


class MLService:
    def __init__(self) -> None:
        self.classifier = None
        self.regressor = None
        self.clustering = None
        self.metrics: Dict[str, Any] = {}
        self.loaded = False

    def load_models(self) -> None:
        models_dir = settings.ML_MODELS_DIR
        clf_path = models_dir / "waste_classifier.joblib"
        reg_path = models_dir / "waste_regressor.joblib"
        clu_path = models_dir / "zone_cluster_kmeans.joblib"
        metrics_path = models_dir / "evaluation_metrics.json"

        try:
            if clf_path.exists():
                self.classifier = joblib.load(clf_path)
            if reg_path.exists():
                self.regressor = joblib.load(reg_path)
            if clu_path.exists():
                self.clustering = joblib.load(clu_path)
            if metrics_path.exists():
                with open(metrics_path, "r", encoding="utf-8") as f:
                    self.metrics = json.load(f)
            self.loaded = self.classifier is not None and self.regressor is not None
            logger.info("ML models loaded successfully (loaded=%s)", self.loaded)
        except Exception as exc:
            logger.error("Failed to load ML models: %s", exc)
            self.loaded = False

    def classify(self, features: Dict[str, Any]) -> Dict[str, Any]:
        if self.classifier is None:
            self.load_models()
        if self.classifier is None:
            raise RuntimeError(
                "Waste classification model artifact is missing. Run: python machine_learning/train_models.py"
            )

        df = pd.DataFrame([features])
        pred = str(self.classifier.predict(df)[0])
        probs = self.classifier.predict_proba(df)[0]
        classes = [str(c) for c in self.classifier.classes_]
        prob_map = {cls: round(float(p), 4) for cls, p in sorted(zip(classes, probs), key=lambda x: x[1], reverse=True)}
        confidence = float(prob_map.get(pred, max(probs)))

        is_rec, rec_possibility, disposal = CATEGORY_DISPOSAL_GUIDE.get(
            pred,
            (False, "Uncertain", "Perform manual sorting inspection before disposal."),
        )

        return {
            "predicted_category": pred,
            "confidence_score": round(confidence, 4),
            "class_probabilities": prob_map,
            "is_recyclable": is_rec,
            "recycling_possibility": rec_possibility,
            "recommended_disposal_method": disposal,
            "model_name": "Random Forest Classifier (Joblib)",
        }

    def predict_waste_generation(self, features: Dict[str, Any]) -> Dict[str, Any]:
        if self.regressor is None:
            self.load_models()
        if self.regressor is None:
            raise RuntimeError(
                "Waste regression model artifact is missing. Run: python machine_learning/train_models.py"
            )

        df = pd.DataFrame([features])
        pred_kg = float(max(0.0, self.regressor.predict(df)[0]))
        awareness = float(features.get("recycling_awareness_idx", 0.6))
        comm_ratio = float(features.get("commercial_ratio", 0.4))
        est_rate = min(0.82, max(0.22, 0.34 + awareness * 0.40 - comm_ratio * 0.08))
        est_recyclable = pred_kg * est_rate

        if pred_kg >= 3800:
            zone_tier = "High Waste Zone"
        elif pred_kg >= 2700:
            zone_tier = "Medium Waste Zone"
        else:
            zone_tier = "Low Waste Zone"

        return {
            "predicted_waste_kg": round(pred_kg, 2),
            "predicted_waste_tons": round(pred_kg / 1000.0, 2),
            "estimated_recyclable_kg": round(est_recyclable, 2),
            "zone_tier": zone_tier,
            "model_name": "Random Forest Regressor (Joblib)",
            "inputs": features,
        }

    def get_evaluation(self) -> Dict[str, Any]:
        if not self.metrics:
            self.load_models()
        if not self.metrics:
            raise RuntimeError("Evaluation metrics file missing. Run: python machine_learning/train_models.py")
        return self.metrics

    def cluster_zone(self, features: Dict[str, Any]) -> Dict[str, Any]:
        if self.clustering is None:
            self.load_models()
        if self.clustering is None:
            raise RuntimeError(
                "Zone clustering model artifact is missing. Run: python machine_learning/train_models.py"
            )

        ordered_cols = self.clustering["features"]
        vec = [[float(features[c]) for c in ordered_cols]]
        scaled = self.clustering["scaler"].transform(vec)
        raw_cluster = int(self.clustering["kmeans"].predict(scaled)[0])
        label = str(self.clustering["label_map"].get(raw_cluster, "Medium Waste Zone"))
        color_map = {
            "Low Waste Zone": "#16a34a",
            "Medium Waste Zone": "#f59e0b",
            "High Waste Zone": "#dc2626",
        }
        return {
            "cluster_id": raw_cluster,
            "cluster_label": label,
            "cluster_color": color_map.get(label, "#16a34a"),
            "model_name": "K-Means Clustering (k=3, Joblib)",
            "inputs": features,
        }


ml_service = MLService()
