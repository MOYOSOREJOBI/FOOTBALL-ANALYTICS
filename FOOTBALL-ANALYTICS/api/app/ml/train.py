"""
Training pipeline for FPL prediction models.

Supports:
- Linear baseline
- MLP
- Quantile MLP (with separate p50/p90 losses)
"""
import json
import os
import uuid
import hashlib
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from typing import Optional
from datetime import datetime

from api.app.ml.models import get_model, QuantileLoss
from api.app.ml.eval import evaluate_predictions
from api.app.features.builder import FEATURE_NAMES, FEATURE_SCHEMA_HASH
from api.app.core.settings import settings
from api.app.core.logging import logger


def prepare_dataset(
    features_list: list[list[float]],
    targets: list[float],
    seed: int = 42,
    val_split: float = 0.2,
) -> tuple[TensorDataset, TensorDataset]:
    """Split features/targets into train/val datasets deterministically."""
    np.random.seed(seed)
    indices = np.random.permutation(len(features_list))
    split = int(len(indices) * (1 - val_split))

    X = np.array(features_list, dtype=np.float32)
    y = np.array(targets, dtype=np.float32)

    X_train, X_val = X[indices[:split]], X[indices[split:]]
    y_train, y_val = y[indices[:split]], y[indices[split:]]

    train_ds = TensorDataset(torch.from_numpy(X_train), torch.from_numpy(y_train))
    val_ds = TensorDataset(torch.from_numpy(X_val), torch.from_numpy(y_val))

    return train_ds, val_ds


def train_model(
    model_type: str,
    features_list: list[list[float]],
    targets: list[float],
    params: Optional[dict] = None,
    seed: int = 42,
) -> dict:
    """
    Train a model and return results including metrics and artifact path.

    Returns:
        dict with keys: model, metrics, artifact_path, config, feature_schema
    """
    params = params or {}
    torch.manual_seed(seed)
    np.random.seed(seed)

    epochs = params.get("epochs", 50)
    lr = params.get("lr", 0.001)
    batch_size = params.get("batch_size", 64)
    hidden_dim = params.get("hidden_dim", 64)
    dropout = params.get("dropout", 0.1)

    input_dim = len(FEATURE_NAMES)
    model = get_model(model_type, input_dim, hidden_dim=hidden_dim, dropout=dropout)

    train_ds, val_ds = prepare_dataset(features_list, targets, seed=seed)
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)

    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    is_quantile = model_type == "quantile_mlp"
    if is_quantile:
        loss_p50 = QuantileLoss(0.5)
        loss_p90 = QuantileLoss(0.9)
    else:
        criterion = nn.MSELoss()

    best_val_loss = float("inf")
    logs = []

    for epoch in range(epochs):
        model.train()
        train_loss = 0.0
        for X_batch, y_batch in train_loader:
            optimizer.zero_grad()
            if is_quantile:
                p50, p90 = model(X_batch)
                loss = loss_p50(p50, y_batch) + loss_p90(p90, y_batch)
            else:
                pred = model(X_batch)
                loss = criterion(pred, y_batch)
            loss.backward()
            optimizer.step()
            train_loss += loss.item()

        # Validation
        model.eval()
        val_loss = 0.0
        all_preds = []
        all_targets = []
        with torch.no_grad():
            for X_batch, y_batch in val_loader:
                if is_quantile:
                    p50, p90 = model(X_batch)
                    loss = loss_p50(p50, y_batch) + loss_p90(p90, y_batch)
                    all_preds.extend(p50.numpy().tolist())
                else:
                    pred = model(X_batch)
                    loss = criterion(pred, y_batch)
                    all_preds.extend(pred.numpy().tolist())
                val_loss += loss.item()
                all_targets.extend(y_batch.numpy().tolist())

        avg_train = train_loss / max(len(train_loader), 1)
        avg_val = val_loss / max(len(val_loader), 1)

        log_line = f"Epoch {epoch+1}/{epochs} - train_loss: {avg_train:.4f}, val_loss: {avg_val:.4f}"
        logs.append(log_line)

        if avg_val < best_val_loss:
            best_val_loss = avg_val

    # Final evaluation on validation set
    metrics = evaluate_predictions(all_preds, all_targets)
    metrics["best_val_loss"] = best_val_loss

    # Save artifacts
    run_id = str(uuid.uuid4())[:8]
    artifact_dir = os.path.join(settings.MODEL_ARTIFACTS_PATH, run_id)
    os.makedirs(artifact_dir, exist_ok=True)

    torch.save(model.state_dict(), os.path.join(artifact_dir, "state_dict.pt"))

    with open(os.path.join(artifact_dir, "feature_schema.json"), "w") as f:
        json.dump(FEATURE_NAMES, f)

    with open(os.path.join(artifact_dir, "metrics.json"), "w") as f:
        json.dump(metrics, f)

    train_config = {
        "model_type": model_type,
        "input_dim": input_dim,
        "hidden_dim": hidden_dim,
        "dropout": dropout,
        "epochs": epochs,
        "lr": lr,
        "batch_size": batch_size,
        "seed": seed,
    }
    with open(os.path.join(artifact_dir, "train_config.json"), "w") as f:
        json.dump(train_config, f)

    return {
        "model": model,
        "metrics": metrics,
        "artifact_path": artifact_dir,
        "config": train_config,
        "feature_schema_hash": FEATURE_SCHEMA_HASH,
        "logs": "\n".join(logs),
    }
