"""
Evaluation metrics for FPL prediction models.
"""
import numpy as np
from scipy import stats


def evaluate_predictions(predictions: list[float], actuals: list[float]) -> dict:
    """
    Compute evaluation metrics.

    Returns:
        dict with MAE, RMSE, Spearman rank correlation, top-K hit rate
    """
    if not predictions or not actuals or len(predictions) != len(actuals):
        return {"mae": 0, "rmse": 0, "spearman": 0, "top_k_hit_rate": 0}

    preds = np.array(predictions)
    acts = np.array(actuals)

    mae = float(np.mean(np.abs(preds - acts)))
    rmse = float(np.sqrt(np.mean((preds - acts) ** 2)))

    # Spearman rank correlation
    if len(preds) > 1:
        spearman_corr, _ = stats.spearmanr(preds, acts)
        spearman_corr = float(spearman_corr) if not np.isnan(spearman_corr) else 0.0
    else:
        spearman_corr = 0.0

    # Top-K hit rate: fraction of predicted top-10 that are in actual top-10
    k = min(10, len(preds))
    pred_top_k = set(np.argsort(preds)[-k:])
    actual_top_k = set(np.argsort(acts)[-k:])
    top_k_hit_rate = len(pred_top_k & actual_top_k) / k if k > 0 else 0.0

    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "spearman": round(spearman_corr, 4),
        "top_k_hit_rate": round(top_k_hit_rate, 4),
    }
