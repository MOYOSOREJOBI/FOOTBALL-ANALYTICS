from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.app.db.session import get_db
from api.app.db.models import Job, TrainingRun, ModelVersion
from api.app.ml.registry import ModelRegistry
from api.app.ml.inference import inference_service
from api.app.routes.schemas import (
    TrainRequest, TrainResponse, TrainingRunResponse,
    ModelVersionResponse, PromoteResponse,
)
from api.app.core.errors import NotFoundError

router = APIRouter(prefix="/v1", tags=["training"])


@router.post("/train", response_model=TrainResponse)
async def start_training(
    req: TrainRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create a training run and enqueue the training job."""
    registry = ModelRegistry(db)
    run_id = await registry.create_training_run(
        snapshot_id=req.snapshot_id,
        model_type=req.model_type,
        params=req.params,
    )

    # Enqueue job
    job = Job(
        type="training",
        payload_json={
            "run_id": run_id,
            "snapshot_id": req.snapshot_id,
            "model_type": req.model_type,
            "params": req.params,
        },
    )
    db.add(job)
    await db.commit()

    return TrainResponse(run_id=run_id)


@router.get("/train/{run_id}", response_model=TrainingRunResponse)
async def get_training_run(
    run_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get training run status and metrics."""
    registry = ModelRegistry(db)
    run = await registry.get_run(run_id)
    if not run:
        raise NotFoundError("TrainingRun", run_id)

    return TrainingRunResponse(
        id=str(run.id),
        snapshot_id=str(run.snapshot_id) if run.snapshot_id else None,
        created_at=run.created_at.isoformat() if run.created_at else "",
        status=run.status or "unknown",
        model_type=run.model_type,
        params=run.params_json,
        metrics=run.metrics_json,
        artifact_path=run.artifact_path,
        logs=run.logs_text,
    )


@router.get("/train", response_model=list[TrainingRunResponse])
async def list_training_runs(db: AsyncSession = Depends(get_db)):
    """List all training runs."""
    registry = ModelRegistry(db)
    runs = await registry.get_all_runs()
    return [
        TrainingRunResponse(
            id=str(r.id),
            snapshot_id=str(r.snapshot_id) if r.snapshot_id else None,
            created_at=r.created_at.isoformat() if r.created_at else "",
            status=r.status or "unknown",
            model_type=r.model_type,
            params=r.params_json,
            metrics=r.metrics_json,
            artifact_path=r.artifact_path,
            logs=r.logs_text,
        )
        for r in runs
    ]


@router.get("/models", response_model=list[ModelVersionResponse])
async def list_model_versions(db: AsyncSession = Depends(get_db)):
    """List all model versions."""
    registry = ModelRegistry(db)
    versions = await registry.get_model_versions()
    return [
        ModelVersionResponse(
            id=str(v.id),
            training_run_id=str(v.training_run_id),
            created_at=v.created_at.isoformat() if v.created_at else "",
            schema_hash=v.schema_hash,
            metrics=v.metrics_json,
            artifact_path=v.artifact_path,
            is_production=v.is_production or False,
        )
        for v in versions
    ]


@router.post("/models/{model_id}/promote", response_model=PromoteResponse)
async def promote_model(
    model_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Promote a model version to production."""
    registry = ModelRegistry(db)
    version = await registry.promote_model(model_id)
    if not version:
        raise NotFoundError("ModelVersion", model_id)

    # Load the promoted model into inference service
    if version.artifact_path:
        inference_service.load_model(version.artifact_path, str(version.id))

    return PromoteResponse(
        model_id=str(version.id),
        is_production=True,
        message="Model promoted to production and loaded for inference",
    )
