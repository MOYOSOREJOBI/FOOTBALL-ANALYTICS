"""
Leak-safe feature builder for FPL prediction.

All features for gameweek t are computed using ONLY information available up to t-1.
This is enforced by filtering history records strictly before the target gameweek.
"""
import json
import hashlib
import numpy as np
from typing import Optional


FEATURE_NAMES = [
    # Rolling points windows
    "pts_last_3", "pts_last_5", "pts_last_8",
    # Rolling minutes windows
    "min_last_3", "min_last_5", "min_last_8",
    # Start proxy (games with >= 60 min)
    "starts_last_5",
    # Form & value
    "form", "price", "ownership",
    # Price/ownership deltas (from prior snapshot data)
    "price_trend", "ownership_delta",
    # Fixture context
    "is_home", "opponent_strength", "rest_days",
    # Position encoding (one-hot)
    "pos_gkp", "pos_def", "pos_mid", "pos_fwd",
    # Team prior (strength as a feature)
    "team_strength",
]

FEATURE_SCHEMA_HASH = hashlib.sha256(
    json.dumps(FEATURE_NAMES, sort_keys=False).encode()
).hexdigest()[:16]


def rolling_mean(values: list[float], window: int) -> float:
    """Compute rolling mean over the last `window` values."""
    if not values:
        return 0.0
    recent = values[-window:]
    return float(np.mean(recent)) if recent else 0.0


def rolling_sum(values: list[float], window: int) -> float:
    """Compute rolling sum over the last `window` values."""
    if not values:
        return 0.0
    recent = values[-window:]
    return float(np.sum(recent))


def build_player_features(
    player: dict,
    history: list[dict],
    target_gw: int,
    fixture: Optional[dict] = None,
    team_strength: float = 1000.0,
    opponent_strength: float = 1000.0,
    is_home: bool = True,
    rest_days: float = 7.0,
    prior_price: Optional[float] = None,
    prior_ownership: Optional[float] = None,
) -> dict:
    """
    Build feature vector for a player for target_gw.

    LEAK SAFETY: Only uses history strictly BEFORE target_gw (gw < target_gw).
    """
    # Filter history to only include gameweeks before target
    past_history = sorted(
        [h for h in history if h["gw"] < target_gw],
        key=lambda h: h["gw"],
    )

    points = [h["points"] for h in past_history]
    minutes = [h["minutes"] for h in past_history]

    # Count starts (>= 60 min) in last 5
    recent_5_min = minutes[-5:] if minutes else []
    starts_last_5 = sum(1 for m in recent_5_min if m >= 60)

    price = float(player.get("price", 0))
    ownership = float(player.get("ownership", 0))

    # Price and ownership deltas
    price_trend = price - prior_price if prior_price is not None else 0.0
    ownership_delta = ownership - prior_ownership if prior_ownership is not None else 0.0

    # Position one-hot
    pos = player.get("position", "MID")
    pos_gkp = 1.0 if pos == "GKP" else 0.0
    pos_def = 1.0 if pos == "DEF" else 0.0
    pos_mid = 1.0 if pos == "MID" else 0.0
    pos_fwd = 1.0 if pos == "FWD" else 0.0

    features = {
        "pts_last_3": rolling_mean(points, 3),
        "pts_last_5": rolling_mean(points, 5),
        "pts_last_8": rolling_mean(points, 8),
        "min_last_3": rolling_mean(minutes, 3),
        "min_last_5": rolling_mean(minutes, 5),
        "min_last_8": rolling_mean(minutes, 8),
        "starts_last_5": float(starts_last_5),
        "form": float(player.get("form", 0)),
        "price": price,
        "ownership": ownership,
        "price_trend": price_trend,
        "ownership_delta": ownership_delta,
        "is_home": 1.0 if is_home else 0.0,
        "opponent_strength": opponent_strength,
        "rest_days": rest_days,
        "pos_gkp": pos_gkp,
        "pos_def": pos_def,
        "pos_mid": pos_mid,
        "pos_fwd": pos_fwd,
        "team_strength": team_strength,
    }

    return features


def features_to_vector(features: dict) -> list[float]:
    """Convert feature dict to ordered vector matching FEATURE_NAMES."""
    return [features.get(name, 0.0) for name in FEATURE_NAMES]


def compute_minutes_probability(history: list[dict], target_gw: int, window: int = 5) -> float:
    """Estimate probability of playing based on recent minutes history."""
    past = [h for h in history if h["gw"] < target_gw]
    if not past:
        return 0.5
    recent = past[-window:]
    played = sum(1 for h in recent if h["minutes"] > 0)
    return played / len(recent)


def compute_risk_score(
    minutes_prob: float,
    ownership: float,
    form: float,
    pts_std: float,
) -> float:
    """
    Compute a risk score (0-1) based on:
    - Low minutes probability = higher risk
    - Low form = higher risk
    - High points variance = higher risk
    """
    risk = 0.0
    risk += (1.0 - minutes_prob) * 0.4
    risk += max(0, (5.0 - form) / 5.0) * 0.3
    risk += min(1.0, pts_std / 5.0) * 0.3
    return min(1.0, max(0.0, risk))
