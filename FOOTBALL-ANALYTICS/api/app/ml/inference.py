"""
Model inference service.

Handles loading the production model, caching, and batch prediction.
"""
import os
import json
import time
import torch
import numpy as np
from typing import Optional

from api.app.ml.models import get_model
from api.app.features.builder import FEATURE_NAMES, features_to_vector
from api.app.core.settings import settings
from api.app.core.logging import logger


class InferenceService:
    """Manages model loading, caching, and inference."""

    def __init__(self):
        self._model: Optional[torch.nn.Module] = None
        self._model_config: Optional[dict] = None
        self._model_version_id: Optional[str] = None

    def load_model(self, artifact_path: str, model_version_id: str) -> None:
        """Load a model from artifact path."""
        config_path = os.path.join(artifact_path, "train_config.json")
        state_path = os.path.join(artifact_path, "state_dict.pt")

        with open(config_path) as f:
            config = json.load(f)

        model = get_model(
            config["model_type"],
            config["input_dim"],
            hidden_dim=config.get("hidden_dim", 64),
            dropout=config.get("dropout", 0.1),
        )
        model.load_state_dict(torch.load(state_path, map_location="cpu", weights_only=True))
        model.eval()

        self._model = model
        self._model_config = config
        self._model_version_id = model_version_id
        logger.info(f"Loaded model version {model_version_id} from {artifact_path}")

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    @property
    def model_version_id(self) -> Optional[str]:
        return self._model_version_id

    def predict_batch(self, feature_dicts: list[dict]) -> list[dict]:
        """
        Run batch prediction on a list of feature dictionaries.

        Returns list of prediction dicts with p50, p90, and raw prediction.
        """
        if not self.is_loaded:
            raise RuntimeError("No model loaded. Promote a model to production first.")

        start = time.time()

        # Convert features to tensor
        vectors = [features_to_vector(fd) for fd in feature_dicts]
        X = torch.tensor(vectors, dtype=torch.float32)

        with torch.no_grad():
            is_quantile = self._model_config.get("model_type") == "quantile_mlp"
            if is_quantile:
                p50, p90 = self._model(X)
                p50 = p50.numpy()
                p90 = p90.numpy()
            else:
                pred = self._model(X).numpy()
                # For non-quantile models, estimate p90 as pred + 1 std
                p50 = pred
                p90 = pred * 1.3 + 1.0  # Simple heuristic for non-quantile

        latency_ms = (time.time() - start) * 1000

        results = []
        for i in range(len(feature_dicts)):
            results.append({
                "predicted_points_p50": round(float(p50[i]), 2),
                "predicted_points_p90": round(float(p90[i]), 2),
            })

        logger.info(f"Batch prediction: {len(feature_dicts)} players in {latency_ms:.1f}ms")
        return results, latency_ms


# Global inference service singleton
inference_service = InferenceService()
