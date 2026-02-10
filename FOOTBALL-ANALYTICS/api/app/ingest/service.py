import uuid
import asyncio
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from api.app.core.logging import logger
from api.app.core.errors import IngestionError
from api.app.db.models import (
    Snapshot, RawPayload, Team, Player, Fixture, PlayerGameweekHistory
)
from api.app.ingest.fpl_client import FPLClient
from api.app.ingest.parsers import (
    parse_teams, parse_players, parse_fixtures,
    parse_player_history, compute_schema_hash, get_current_gameweek,
)


class IngestionService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.client = FPLClient()

    async def pull_snapshot(self) -> dict:
        """Pull a full snapshot from the FPL API and store it."""
        snapshot_id = uuid.uuid4()
        snapshot = Snapshot(id=snapshot_id, status="in_progress")
        self.db.add(snapshot)
        await self.db.flush()

        try:
            # Fetch bootstrap and fixtures in parallel
            bootstrap_data, fixtures_data = await asyncio.gather(
                self.client.get_bootstrap(),
                self.client.get_fixtures(),
            )

            # Store raw payloads
            self.db.add(RawPayload(
                snapshot_id=snapshot_id,
                name="bootstrap-static",
                payload=bootstrap_data,
            ))
            self.db.add(RawPayload(
                snapshot_id=snapshot_id,
                name="fixtures",
                payload=fixtures_data,
            ))
            await self.db.flush()

            # Parse and store teams
            teams = parse_teams(bootstrap_data)
            for t in teams:
                self.db.add(Team(snapshot_id=snapshot_id, **t))

            # Parse and store players
            players = parse_players(bootstrap_data)
            for p in players:
                self.db.add(Player(snapshot_id=snapshot_id, **p))
            await self.db.flush()

            # Parse and store fixtures
            fixtures = parse_fixtures(fixtures_data)
            for f in fixtures:
                self.db.add(Fixture(snapshot_id=snapshot_id, **f))
            await self.db.flush()

            # Fetch player details (batch with concurrency limit)
            player_ids = [p["player_id"] for p in players]
            history_count = await self._fetch_player_histories(snapshot_id, player_ids)

            # Compute schema hash
            schema_hash = compute_schema_hash(bootstrap_data)
            snapshot.schema_hash = schema_hash
            snapshot.status = "complete"
            snapshot.source_meta_json = {
                "current_gw": get_current_gameweek(bootstrap_data),
                "player_count": len(players),
                "team_count": len(teams),
                "fixture_count": len(fixtures),
                "history_count": history_count,
            }

            await self.db.commit()

            logger.info(f"Snapshot {snapshot_id} completed", extra={
                "snapshot_id": str(snapshot_id),
                "players": len(players),
                "teams": len(teams),
            })

            return {
                "snapshot_id": str(snapshot_id),
                "created_at": snapshot.created_at.isoformat() if snapshot.created_at else datetime.utcnow().isoformat(),
                "status": "complete",
                "counts": {
                    "players": len(players),
                    "teams": len(teams),
                    "fixtures": len(fixtures),
                    "history_records": history_count,
                },
            }

        except Exception as e:
            snapshot.status = "failed"
            await self.db.commit()
            logger.error(f"Snapshot {snapshot_id} failed: {e}")
            raise IngestionError(
                message="Failed to pull FPL data",
                detail=str(e),
            )

    async def _fetch_player_histories(
        self, snapshot_id: uuid.UUID, player_ids: list[int], concurrency: int = 10
    ) -> int:
        """Fetch player detail histories with concurrency limit."""
        semaphore = asyncio.Semaphore(concurrency)
        total_records = 0

        async def fetch_one(pid: int) -> int:
            async with semaphore:
                try:
                    detail = await self.client.get_player_detail(pid)
                    histories = parse_player_history(pid, detail)

                    # Store raw payload
                    self.db.add(RawPayload(
                        snapshot_id=snapshot_id,
                        name=f"element-summary-{pid}",
                        payload=detail,
                    ))

                    for h in histories:
                        self.db.add(PlayerGameweekHistory(snapshot_id=snapshot_id, **h))

                    return len(histories)
                except Exception as e:
                    logger.warning(f"Failed to fetch detail for player {pid}: {e}")
                    return 0

        tasks = [fetch_one(pid) for pid in player_ids]
        results = await asyncio.gather(*tasks)
        total_records = sum(results)

        await self.db.flush()
        return total_records
