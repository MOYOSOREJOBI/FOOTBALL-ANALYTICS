"""
Background job worker using DB-backed job queue.

Started via FastAPI lifespan, polls for pending jobs and processes them.
"""
import asyncio
import traceback
from datetime import datetime
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from api.app.db.session import AsyncSessionLocal
from api.app.db.models import Job, Snapshot, PlayerGameweekHistory, Player
from api.app.ingest.service import IngestionService
from api.app.features.builder import build_player_features, features_to_vector
from api.app.ml.train import train_model
from api.app.ml.registry import ModelRegistry
from api.app.core.settings import settings
from api.app.core.logging import logger


class JobWorker:
    def __init__(self):
        self._running = False
        self._task: asyncio.Task | None = None

    async def start(self):
        """Start the worker loop."""
        self._running = True
        self._task = asyncio.create_task(self._poll_loop())
        logger.info("Job worker started")

    async def stop(self):
        """Stop the worker loop gracefully."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Job worker stopped")

    async def _poll_loop(self):
        """Main polling loop."""
        while self._running:
            try:
                async with AsyncSessionLocal() as db:
                    # Find the next pending job
                    result = await db.execute(
                        select(Job)
                        .where(Job.status == "pending")
                        .order_by(Job.created_at.asc())
                        .limit(1)
                    )
                    job = result.scalar_one_or_none()

                    if job:
                        await self._process_job(db, job)
            except Exception as e:
                logger.error(f"Worker poll error: {e}")

            await asyncio.sleep(settings.WORKER_POLL_INTERVAL)

    async def _process_job(self, db: AsyncSession, job: Job):
        """Process a single job."""
        logger.info(f"Processing job {job.id} (type={job.type})")

        # Mark as running
        job.status = "running"
        job.started_at = datetime.utcnow()
        await db.commit()

        try:
            if job.type == "ingestion":
                await self._run_ingestion(db, job)
            elif job.type == "training":
                await self._run_training(db, job)
            else:
                raise ValueError(f"Unknown job type: {job.type}")

            job.status = "complete"
            job.finished_at = datetime.utcnow()
            await db.commit()

        except Exception as e:
            logger.error(f"Job {job.id} failed: {e}")
            job.status = "failed"
            job.error_text = traceback.format_exc()
            job.finished_at = datetime.utcnow()
            await db.commit()

    async def _run_ingestion(self, db: AsyncSession, job: Job):
        """Run an ingestion job."""
        service = IngestionService(db)
        result = await service.pull_snapshot()
        job.payload_json = {**(job.payload_json or {}), "result": result}

    async def _run_training(self, db: AsyncSession, job: Job):
        """Run a training job."""
        payload = job.payload_json or {}
        snapshot_id = payload.get("snapshot_id")
        model_type = payload.get("model_type", "mlp")
        params = payload.get("params", {})
        run_id = payload.get("run_id")

        registry = ModelRegistry(db)

        try:
            await registry.update_run_status(run_id, "running")

            # Build training dataset from snapshot
            features_list, targets = await self._build_training_data(db, snapshot_id)

            if not features_list:
                raise ValueError("No training data available for this snapshot")

            # Train model
            result = train_model(
                model_type=model_type,
                features_list=features_list,
                targets=targets,
                params=params,
            )

            await registry.update_run_status(
                run_id=run_id,
                status="complete",
                metrics=result["metrics"],
                artifact_path=result["artifact_path"],
                logs=result["logs"],
                schema_hash=result["feature_schema_hash"],
            )

        except Exception as e:
            await registry.update_run_status(
                run_id=run_id,
                status="failed",
                logs=traceback.format_exc(),
            )
            raise

    async def _build_training_data(
        self, db: AsyncSession, snapshot_id: str
    ) -> tuple[list[list[float]], list[float]]:
        """Build training features and targets from a snapshot."""
        # Get all players
        players_result = await db.execute(
            select(Player).where(Player.snapshot_id == snapshot_id)
        )
        players = players_result.scalars().all()

        # Get all history
        history_result = await db.execute(
            select(PlayerGameweekHistory).where(
                PlayerGameweekHistory.snapshot_id == snapshot_id
            )
        )
        all_history = history_result.scalars().all()

        # Group history by player_id
        history_by_player = {}
        for h in all_history:
            if h.player_id not in history_by_player:
                history_by_player[h.player_id] = []
            history_by_player[h.player_id].append({
                "gw": h.gw,
                "minutes": h.minutes,
                "points": h.points,
                "goals_scored": h.goals_scored,
                "assists": h.assists,
                "clean_sheets": h.clean_sheets,
            })

        features_list = []
        targets = []

        for player in players:
            player_history = history_by_player.get(player.player_id, [])
            if len(player_history) < 3:
                continue

            # Sort by gameweek
            player_history.sort(key=lambda h: h["gw"])

            # Create training examples: for each gw > 3, predict points at gw using features up to gw-1
            for i, h in enumerate(player_history):
                if i < 3:
                    continue  # Need at least 3 GWs of history

                target_gw = h["gw"]
                player_dict = {
                    "price": float(player.price),
                    "ownership": float(player.ownership) if player.ownership else 0,
                    "form": float(player.form) if player.form else 0,
                    "position": player.position,
                }

                features = build_player_features(
                    player=player_dict,
                    history=player_history,
                    target_gw=target_gw,
                )
                feature_vec = features_to_vector(features)
                features_list.append(feature_vec)
                targets.append(float(h["points"]))

        return features_list, targets


# Global worker instance
job_worker = JobWorker()
