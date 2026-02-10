import time
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from api.app.db.session import get_db
from api.app.db.models import Player, Snapshot, PlayerGameweekHistory, InferenceLog, Team, Fixture
from api.app.ml.inference import inference_service
from api.app.features.builder import (
    build_player_features, compute_minutes_probability,
    compute_risk_score, features_to_vector,
)
from api.app.routes.schemas import PredictRequest, PredictResponse, PlayerPrediction
from api.app.core.errors import AppError, NotFoundError
import numpy as np

router = APIRouter(prefix="/v1/predict", tags=["predict"])


@router.post("", response_model=PredictResponse)
async def predict(
    req: PredictRequest,
    db: AsyncSession = Depends(get_db),
):
    """Run predictions for a batch of players."""
    start = time.time()

    if not inference_service.is_loaded:
        raise AppError("No production model loaded. Train and promote a model first.", status_code=503)

    # Get snapshot
    if req.snapshot_id:
        snapshot_id = req.snapshot_id
    else:
        result = await db.execute(
            select(Snapshot.id)
            .where(Snapshot.status == "complete")
            .order_by(Snapshot.created_at.desc())
            .limit(1)
        )
        snapshot_id = result.scalar_one_or_none()
        if not snapshot_id:
            raise NotFoundError("Snapshot", "latest")

    # Get players
    result = await db.execute(
        select(Player).where(
            and_(
                Player.snapshot_id == snapshot_id,
                Player.player_id.in_(req.player_ids),
            )
        )
    )
    players = result.scalars().all()
    player_map = {p.player_id: p for p in players}

    # Get history for these players
    hist_result = await db.execute(
        select(PlayerGameweekHistory).where(
            and_(
                PlayerGameweekHistory.snapshot_id == snapshot_id,
                PlayerGameweekHistory.player_id.in_(req.player_ids),
            )
        )
    )
    all_history = hist_result.scalars().all()
    history_by_player = {}
    for h in all_history:
        history_by_player.setdefault(h.player_id, []).append({
            "gw": h.gw, "minutes": h.minutes, "points": h.points,
        })

    # Build features
    feature_dicts = []
    valid_player_ids = []

    for pid in req.player_ids:
        player = player_map.get(pid)
        if not player:
            continue

        hist = history_by_player.get(pid, [])
        features = build_player_features(
            player={
                "price": float(player.price),
                "ownership": float(player.ownership) if player.ownership else 0,
                "form": float(player.form) if player.form else 0,
                "position": player.position,
            },
            history=hist,
            target_gw=99,
        )
        feature_dicts.append(features)
        valid_player_ids.append(pid)

    if not feature_dicts:
        return PredictResponse(predictions=[], latency_ms=0)

    # Run inference
    predictions_raw, inference_latency = inference_service.predict_batch(feature_dicts)

    # Build response
    predictions = []
    for i, pid in enumerate(valid_player_ids):
        player = player_map[pid]
        hist = history_by_player.get(pid, [])
        min_prob = compute_minutes_probability(hist, target_gw=99)
        pts_values = [h["points"] for h in hist]
        pts_std = float(np.std(pts_values)) if pts_values else 0

        risk = compute_risk_score(
            minutes_prob=min_prob,
            ownership=float(player.ownership) if player.ownership else 0,
            form=float(player.form) if player.form else 0,
            pts_std=pts_std,
        )

        predictions.append(PlayerPrediction(
            player_id=pid,
            web_name=player.web_name or "",
            predicted_points_p50=predictions_raw[i]["predicted_points_p50"],
            predicted_points_p90=predictions_raw[i]["predicted_points_p90"],
            minutes_probability=round(min_prob, 3),
            risk_score=round(risk, 3),
        ))

    total_latency = (time.time() - start) * 1000

    # Log inference
    log = InferenceLog(
        model_version_id=inference_service.model_version_id,
        latency_ms=total_latency,
        success=True,
        player_count=len(predictions),
    )
    db.add(log)
    await db.commit()

    return PredictResponse(
        predictions=predictions,
        model_version_id=inference_service.model_version_id,
        latency_ms=round(total_latency, 2),
    )
