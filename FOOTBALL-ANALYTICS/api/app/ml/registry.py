"""
Model registry: manages training runs and model version promotion.
"""
import uuid
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from api.app.db.models import TrainingRun, ModelVersion
from api.app.core.logging import logger


class ModelRegistry:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_training_run(
        self,
        snapshot_id: str,
        model_type: str,
        params: dict,
    ) -> str:
        """Create a new training run record."""
        run = TrainingRun(
            snapshot_id=snapshot_id,
            model_type=model_type,
            params_json=params,
            status="pending",
        )
        self.db.add(run)
        await self.db.flush()
        return str(run.id)

    async def update_run_status(
        self,
        run_id: str,
        status: str,
        metrics: dict | None = None,
        artifact_path: str | None = None,
        logs: str | None = None,
        schema_hash: str | None = None,
    ) -> None:
        """Update training run status and optionally create model version."""
        stmt = (
            update(TrainingRun)
            .where(TrainingRun.id == run_id)
            .values(
                status=status,
                metrics_json=metrics,
                artifact_path=artifact_path,
                logs_text=logs,
                finished_at=datetime.utcnow() if status in ("complete", "failed") else None,
            )
        )
        await self.db.execute(stmt)

        if status == "complete" and artifact_path:
            version = ModelVersion(
                training_run_id=run_id,
                schema_hash=schema_hash,
                metrics_json=metrics,
                artifact_path=artifact_path,
                is_production=False,
            )
            self.db.add(version)
            await self.db.flush()
            logger.info(f"Created model version {version.id} for run {run_id}")

        await self.db.commit()

    async def get_run(self, run_id: str) -> TrainingRun | None:
        """Get a training run by ID."""
        result = await self.db.execute(
            select(TrainingRun).where(TrainingRun.id == run_id)
        )
        return result.scalar_one_or_none()

    async def get_all_runs(self) -> list[TrainingRun]:
        """Get all training runs ordered by creation date."""
        result = await self.db.execute(
            select(TrainingRun).order_by(TrainingRun.created_at.desc())
        )
        return result.scalars().all()

    async def get_model_versions(self) -> list[ModelVersion]:
        """Get all model versions."""
        result = await self.db.execute(
            select(ModelVersion).order_by(ModelVersion.created_at.desc())
        )
        return result.scalars().all()

    async def promote_model(self, model_id: str) -> ModelVersion | None:
        """Promote a model version to production (demote all others)."""
        # Demote all current production models
        await self.db.execute(
            update(ModelVersion)
            .where(ModelVersion.is_production == True)
            .values(is_production=False)
        )

        # Promote the specified model
        await self.db.execute(
            update(ModelVersion)
            .where(ModelVersion.id == model_id)
            .values(is_production=True)
        )
        await self.db.commit()

        result = await self.db.execute(
            select(ModelVersion).where(ModelVersion.id == model_id)
        )
        return result.scalar_one_or_none()

    async def get_production_model(self) -> ModelVersion | None:
        """Get the current production model version."""
        result = await self.db.execute(
            select(ModelVersion).where(ModelVersion.is_production == True)
        )
        return result.scalar_one_or_none()
