from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from api.app.db.session import get_db
from api.app.db.models import Player, Snapshot, Team, Fixture, PlayerGameweekHistory
from api.app.routes.schemas import (
    PlayerCard, PlayerListResponse, PlayerDetailResponse,
    GameweekHistoryPoint, FixtureStrip, FeatureContribution,
)
from api.app.features.builder import (
    build_player_features, compute_minutes_probability, compute_risk_score,
)
from api.app.core.errors import NotFoundError
from typing import Optional
import numpy as np

router = APIRouter(prefix="/v1/players", tags=["players"])


async def _get_latest_snapshot_id(db: AsyncSession) -> str:
    result = await db.execute(
        select(Snapshot.id)
        .where(Snapshot.status == "complete")
        .order_by(Snapshot.created_at.desc())
        .limit(1)
    )
    snapshot = result.scalar_one_or_none()
    if not snapshot:
        raise NotFoundError("Snapshot", "latest")
    return snapshot


async def _get_team_map(db: AsyncSession, snapshot_id) -> dict:
    result = await db.execute(
        select(Team).where(Team.snapshot_id == snapshot_id)
    )
    teams = result.scalars().all()
    return {t.team_id: t for t in teams}


async def _get_next_fixtures(
    db: AsyncSession, snapshot_id, team_id: int, team_map: dict, limit: int = 5
) -> list[FixtureStrip]:
    result = await db.execute(
        select(Fixture)
        .where(
            and_(
                Fixture.snapshot_id == snapshot_id,
                Fixture.finished == False,
                (Fixture.team_h == team_id) | (Fixture.team_a == team_id),
            )
        )
        .order_by(Fixture.gameweek.asc())
        .limit(limit)
    )
    fixtures = result.scalars().all()
    strips = []
    for f in fixtures:
        is_home = f.team_h == team_id
        opp_id = f.team_a if is_home else f.team_h
        opp = team_map.get(opp_id)
        strips.append(FixtureStrip(
            gameweek=f.gameweek,
            opponent=opp.short_name if opp else str(opp_id),
            is_home=is_home,
            difficulty=f.difficulty_h if is_home else (f.difficulty_a or 3),
        ))
    return strips


@router.get("", response_model=PlayerListResponse)
async def list_players(
    db: AsyncSession = Depends(get_db),
    q: Optional[str] = Query(None, description="Search by name"),
    position: Optional[str] = Query(None),
    team: Optional[int] = Query(None),
    price_min: Optional[float] = Query(None),
    price_max: Optional[float] = Query(None),
    sort: str = Query("total_points", description="Sort field"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
):
    """List players with filters and pagination."""
    snapshot_id = await _get_latest_snapshot_id(db)
    team_map = await _get_team_map(db, snapshot_id)

    # Build query
    query = select(Player).where(Player.snapshot_id == snapshot_id)

    if q:
        query = query.where(
            Player.web_name.ilike(f"%{q}%")
            | Player.second_name.ilike(f"%{q}%")
        )
    if position:
        query = query.where(Player.position == position.upper())
    if team:
        query = query.where(Player.team_id == team)
    if price_min is not None:
        query = query.where(Player.price >= price_min)
    if price_max is not None:
        query = query.where(Player.price <= price_max)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar()

    # Sort
    sort_map = {
        "total_points": Player.total_points.desc(),
        "price": Player.price.desc(),
        "form": Player.form.desc(),
        "ownership": Player.ownership.desc(),
        "price_asc": Player.price.asc(),
    }
    order = sort_map.get(sort, Player.total_points.desc())
    query = query.order_by(order)

    # Paginate
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    players = result.scalars().all()

    items = []
    for p in players:
        team_obj = team_map.get(p.team_id)
        fixtures = await _get_next_fixtures(db, snapshot_id, p.team_id, team_map, 5)
        items.append(PlayerCard(
            player_id=p.player_id,
            web_name=p.web_name or "",
            team_id=p.team_id,
            team_name=team_obj.name if team_obj else None,
            position=p.position,
            price=float(p.price),
            ownership=float(p.ownership) if p.ownership else 0,
            form=float(p.form) if p.form else 0,
            total_points=p.total_points or 0,
            minutes=p.minutes or 0,
            status=p.status,
            next_fixtures=fixtures,
        ))

    return PlayerListResponse(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get("/{player_id}", response_model=PlayerDetailResponse)
async def get_player(
    player_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get detailed player data including history and predictions."""
    snapshot_id = await _get_latest_snapshot_id(db)
    team_map = await _get_team_map(db, snapshot_id)

    result = await db.execute(
        select(Player).where(
            and_(
                Player.snapshot_id == snapshot_id,
                Player.player_id == player_id,
            )
        )
    )
    player = result.scalar_one_or_none()
    if not player:
        raise NotFoundError("Player", str(player_id))

    # Get history
    hist_result = await db.execute(
        select(PlayerGameweekHistory)
        .where(
            and_(
                PlayerGameweekHistory.snapshot_id == snapshot_id,
                PlayerGameweekHistory.player_id == player_id,
            )
        )
        .order_by(PlayerGameweekHistory.gw.asc())
    )
    history = hist_result.scalars().all()

    history_points = [
        GameweekHistoryPoint(
            gw=h.gw,
            points=h.points,
            minutes=h.minutes,
            goals_scored=h.goals_scored or 0,
            assists=h.assists or 0,
            bonus=h.bonus or 0,
        )
        for h in history
    ]

    # Get fixtures
    fixtures = await _get_next_fixtures(db, snapshot_id, player.team_id, team_map, 5)

    # Compute minutes probability
    hist_dicts = [{"gw": h.gw, "minutes": h.minutes, "points": h.points} for h in history]
    min_prob = compute_minutes_probability(hist_dicts, target_gw=99)

    # Compute risk score
    pts_values = [h.points for h in history]
    pts_std = float(np.std(pts_values)) if pts_values else 0
    risk = compute_risk_score(
        minutes_prob=min_prob,
        ownership=float(player.ownership) if player.ownership else 0,
        form=float(player.form) if player.form else 0,
        pts_std=pts_std,
    )

    return PlayerDetailResponse(
        player_id=player.player_id,
        web_name=player.web_name or "",
        first_name=player.first_name or "",
        second_name=player.second_name or "",
        team_id=player.team_id,
        position=player.position,
        price=float(player.price),
        ownership=float(player.ownership) if player.ownership else 0,
        form=float(player.form) if player.form else 0,
        total_points=player.total_points or 0,
        minutes=player.minutes or 0,
        status=player.status,
        history=history_points,
        next_fixtures=fixtures,
        minutes_probability=round(min_prob, 3),
        risk_score=round(risk, 3),
    )
