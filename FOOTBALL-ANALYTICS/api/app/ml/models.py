"""
PyTorch models for FPL points prediction.

- LinearBaseline: Transparent linear regression equivalent
- PointsMLP: Small MLP for tabular prediction
- QuantileMLP: MLP with quantile heads (p50/p90) for uncertainty estimation
"""
import torch
import torch.nn as nn
from typing import Optional


class LinearBaseline(nn.Module):
    """Linear regression implemented in PyTorch for transparency."""

    def __init__(self, input_dim: int):
        super().__init__()
        self.linear = nn.Linear(input_dim, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.linear(x).squeeze(-1)


class PointsMLP(nn.Module):
    """Small MLP for tabular points prediction."""

    def __init__(self, input_dim: int, hidden_dim: int = 64, dropout: float = 0.1):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x).squeeze(-1)


class QuantileMLP(nn.Module):
    """
    MLP with quantile heads for uncertainty estimation.
    Outputs p50 (median) and p90 predictions.
    """

    def __init__(self, input_dim: int, hidden_dim: int = 64, dropout: float = 0.1):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
        )
        self.head_p50 = nn.Linear(hidden_dim // 2, 1)
        self.head_p90 = nn.Linear(hidden_dim // 2, 1)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        h = self.shared(x)
        p50 = self.head_p50(h).squeeze(-1)
        p90 = self.head_p90(h).squeeze(-1)
        return p50, p90


class QuantileLoss(nn.Module):
    """Pinball / quantile loss."""

    def __init__(self, quantile: float):
        super().__init__()
        self.quantile = quantile

    def forward(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        error = target - pred
        return torch.mean(torch.max(self.quantile * error, (self.quantile - 1) * error))


def get_model(model_type: str, input_dim: int, **kwargs) -> nn.Module:
    """Factory function to create models by type."""
    models = {
        "linear": lambda: LinearBaseline(input_dim),
        "mlp": lambda: PointsMLP(input_dim, **kwargs),
        "quantile_mlp": lambda: QuantileMLP(input_dim, **kwargs),
    }
    if model_type not in models:
        raise ValueError(f"Unknown model type: {model_type}. Available: {list(models.keys())}")
    return models[model_type]()
