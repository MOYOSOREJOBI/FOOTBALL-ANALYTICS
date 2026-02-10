from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from api.app.db.session import get_db
from api.app.db.models import Player, Snapshot, PlayerGameweekHistory
from api.app.ml.inference import inference_service
from api.app.features.builder import (
    build_player_features, compute_minutes_probability,
)
from api.app.routes.schemas import (
    SimulatorRequest, SimulatorResponse, TransferRecommendation,
)
from api.app.core.errors import AppError, ValidationError
import numpy as np

router = APIRouter(prefix="/v1/simulator", tags=["simulator"])

POSITION_SLOTS = {"GKP": 2, "DEF": 5, "MID": 5, "FWD": 3}
MAX_PER_TEAM = 3


@router.post("/optimize", response_model=SimulatorResponse)
async def optimize_squad(
    req: SimulatorRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Simulate transfers and optimize squad for predicted points.

    Strategy:
    1. Score all squad players by predicted points
    2. For each free transfer, find the best swap (out worst, in best available)
    3. Enforce FPL constraints (budget, formation, max 3/team)
    4. Recommend captain/vice-captain and bench order
    """
    # Get latest snapshot
    result = await db.execute(
        select(Snapshot.id)
        .where(Snapshot.status == "complete")
        .order_by(Snapshot.created_at.desc())
        .limit(1)
    )
    snapshot_id = result.scalar_one_or_none()
    if not snapshot_id:
        raise AppError("No snapshot available", status_code=404)

    # Get all players in snapshot
    all_players_result = await db.execute(
        select(Player).where(Player.snapshot_id == snapshot_id)
    )
    all_players = all_players_result.scalars().all()
    all_player_map = {p.player_id: p for p in all_players}

    # Get squad players
    squad_players = [all_player_map.get(pid) for pid in req.squad if pid in all_player_map]
    if len(squad_players) != 15:
        raise ValidationError(f"Could not find all 15 squad players. Found {len(squad_players)}")

    # Get history for scoring
    hist_result = await db.execute(
        select(PlayerGameweekHistory).where(
            PlayerGameweekHistory.snapshot_id == snapshot_id,
        )
    )
    all_history = hist_result.scalars().all()
    history_by_player = {}
    for h in all_history:
        history_by_player.setdefault(h.player_id, []).append({
            "gw": h.gw, "minutes": h.minutes, "points": h.points,
        })

    def score_player(player) -> float:
        """Score a player using model predictions or heuristic."""
        if inference_service.is_loaded:
            hist = history_by_player.get(player.player_id, [])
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
            try:
                preds, _ = inference_service.predict_batch([features])
                return preds[0]["predicted_points_p50"]
            except Exception:
                pass
        # Fallback heuristic
        return float(player.form or 0) * 2 + float(player.total_points or 0) / 38

    # Score all squad players
    squad_scores = [(p, score_player(p)) for p in squad_players]
    squad_scores.sort(key=lambda x: x[1], reverse=True)

    # Find transfer recommendations
    transfers = []
    current_squad_ids = set(req.squad)
    budget = req.bank
    team_counts = {}
    for p in squad_players:
        team_counts[p.team_id] = team_counts.get(p.team_id, 0) + 1

    for _ in range(min(req.free_transfers, 3)):
        # Find worst scoring squad player
        worst = squad_scores[-1]
        worst_player = worst[0]
        worst_score = worst[1]

        # Find best replacement
        best_replacement = None
        best_replacement_score = worst_score

        for candidate in all_players:
            if candidate.player_id in current_squad_ids:
                continue
            if candidate.position != worst_player.position:
                continue
            if float(candidate.price) > float(worst_player.price) + budget:
                continue
            # Max 3 per team check
            if team_counts.get(candidate.team_id, 0) >= MAX_PER_TEAM:
                if candidate.team_id != worst_player.team_id:
                    continue

            candidate_score = score_player(candidate)
            if candidate_score > best_replacement_score:
                best_replacement = candidate
                best_replacement_score = candidate_score

        if best_replacement and best_replacement_score > worst_score + 0.5:
            transfers.append(TransferRecommendation(
                out_player_id=worst_player.player_id,
                out_player_name=worst_player.web_name or "",
                in_player_id=best_replacement.player_id,
                in_player_name=best_replacement.web_name or "",
                predicted_gain=round(best_replacement_score - worst_score, 2),
            ))
            # Update state
            current_squad_ids.remove(worst_player.player_id)
            current_squad_ids.add(best_replacement.player_id)
            budget += float(worst_player.price) - float(best_replacement.price)
            team_counts[worst_player.team_id] = team_counts.get(worst_player.team_id, 1) - 1
            team_counts[best_replacement.team_id] = team_counts.get(best_replacement.team_id, 0) + 1

            # Re-score and re-sort
            squad_scores = [(p, s) for p, s in squad_scores if p.player_id != worst_player.player_id]
            squad_scores.append((best_replacement, best_replacement_score))
            squad_scores.sort(key=lambda x: x[1], reverse=True)
        else:
            break

    # Captain/vice-captain: highest and second-highest predicted scorers
    captain = squad_scores[0][0] if squad_scores else squad_players[0]
    vice_captain = squad_scores[1][0] if len(squad_scores) > 1 else squad_players[1]

    # Bench order: lowest 4 scorers
    bench = [p for p, s in squad_scores[-4:]]
    bench_order = [p.player_id for p in bench]

    net_gain = sum(t.predicted_gain for t in transfers)
    predicted_total = sum(s for _, s in squad_scores[:11])

    return SimulatorResponse(
        transfers=transfers,
        captain_id=captain.player_id,
        captain_name=captain.web_name or "",
        vice_captain_id=vice_captain.player_id,
        vice_captain_name=vice_captain.web_name or "",
        bench_order=bench_order,
        predicted_net_gain=round(net_gain, 2),
        predicted_total=round(predicted_total, 2),
    )
