from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.app.db.session import get_db
from api.app.db.models import Snapshot, Job
from api.app.ingest.service import IngestionService
from api.app.routes.schemas import SnapshotResponse, SnapshotPullResponse
from api.app.core.errors import NotFoundError

router = APIRouter(prefix="/v1/snapshots", tags=["snapshots"])


@router.post("/pull", response_model=SnapshotPullResponse)
async def pull_snapshot(db: AsyncSession = Depends(get_db)):
    """Pull latest FPL data and create a new snapshot."""
    # Create a job for async processing
    job = Job(type="ingestion", payload_json={})
    db.add(job)
    await db.flush()

    # Run synchronously for immediate feedback
    service = IngestionService(db)
    result = await service.pull_snapshot()
    return SnapshotPullResponse(**result)


@router.get("/latest", response_model=SnapshotResponse)
async def get_latest_snapshot(db: AsyncSession = Depends(get_db)):
    """Get the latest snapshot metadata."""
    result = await db.execute(
        select(Snapshot)
        .where(Snapshot.status == "complete")
        .order_by(Snapshot.created_at.desc())
        .limit(1)
    )
    snapshot = result.scalar_one_or_none()
    if not snapshot:
        raise NotFoundError("Snapshot", "latest")

    return SnapshotResponse(
        snapshot_id=str(snapshot.id),
        created_at=snapshot.created_at.isoformat(),
        status=snapshot.status,
        counts=snapshot.source_meta_json,
        schema_hash=snapshot.schema_hash,
    )


@router.get("", response_model=list[SnapshotResponse])
async def list_snapshots(db: AsyncSession = Depends(get_db)):
    """List all snapshots."""
    result = await db.execute(
        select(Snapshot).order_by(Snapshot.created_at.desc()).limit(20)
    )
    snapshots = result.scalars().all()
    return [
        SnapshotResponse(
            snapshot_id=str(s.id),
            created_at=s.created_at.isoformat() if s.created_at else "",
            status=s.status or "unknown",
            counts=s.source_meta_json,
            schema_hash=s.schema_hash,
        )
        for s in snapshots
    ]
