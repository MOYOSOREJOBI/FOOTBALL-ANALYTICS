import time
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text

from api.app.db.session import get_db
from api.app.db.models import ApiRequestLog, InferenceLog, Snapshot, Job
from api.app.ml.inference import inference_service
from api.app.routes.schemas import HealthResponse, LatencyMetrics, ErrorMetrics

router = APIRouter(prefix="/v1", tags=["monitoring"])

_start_time = time.time()


@router.get("/health", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)):
    """Health check endpoint."""
    db_connected = True
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        db_connected = False

    latest_snapshot = None
    try:
        result = await db.execute(
            select(Snapshot.id)
            .where(Snapshot.status == "complete")
            .order_by(Snapshot.created_at.desc())
            .limit(1)
        )
        snap = result.scalar_one_or_none()
        if snap:
            latest_snapshot = str(snap)
    except Exception:
        pass

    return HealthResponse(
        status="healthy" if db_connected else "degraded",
        db_connected=db_connected,
        model_loaded=inference_service.is_loaded,
        latest_snapshot=latest_snapshot,
        uptime_seconds=round(time.time() - _start_time, 2),
    )


@router.get("/metrics/latency", response_model=list[LatencyMetrics])
async def get_latency_metrics(db: AsyncSession = Depends(get_db)):
    """Get API latency metrics grouped by endpoint."""
    result = await db.execute(
        select(
            ApiRequestLog.path,
            func.percentile_cont(0.5).within_group(ApiRequestLog.latency_ms).label("p50"),
            func.percentile_cont(0.95).within_group(ApiRequestLog.latency_ms).label("p95"),
            func.count(ApiRequestLog.id).label("count"),
        )
        .group_by(ApiRequestLog.path)
        .order_by(func.count(ApiRequestLog.id).desc())
        .limit(20)
    )
    rows = result.all()
    return [
        LatencyMetrics(
            endpoint=row.path or "unknown",
            p50_ms=round(float(row.p50 or 0), 2),
            p95_ms=round(float(row.p95 or 0), 2),
            count=row.count,
        )
        for row in rows
    ]


@router.get("/metrics/errors", response_model=ErrorMetrics)
async def get_error_metrics(db: AsyncSession = Depends(get_db)):
    """Get API error metrics."""
    total_result = await db.execute(select(func.count(ApiRequestLog.id)))
    total = total_result.scalar() or 0

    error_result = await db.execute(
        select(func.count(ApiRequestLog.id))
        .where(ApiRequestLog.status_code >= 400)
    )
    errors = error_result.scalar() or 0

    # Recent errors
    recent_result = await db.execute(
        select(ApiRequestLog)
        .where(ApiRequestLog.status_code >= 400)
        .order_by(ApiRequestLog.ts.desc())
        .limit(10)
    )
    recent = recent_result.scalars().all()
    recent_errors = [
        {
            "ts": r.ts.isoformat() if r.ts else "",
            "path": r.path,
            "status_code": r.status_code,
            "latency_ms": float(r.latency_ms) if r.latency_ms else 0,
        }
        for r in recent
    ]

    return ErrorMetrics(
        total_requests=total,
        error_count=errors,
        error_rate=round(errors / total, 4) if total > 0 else 0,
        recent_errors=recent_errors,
    )


@router.get("/metrics/ops")
async def get_ops_metrics(db: AsyncSession = Depends(get_db)):
    """Get operational metrics: snapshot freshness, job status, etc."""
    # Snapshot freshness
    snap_result = await db.execute(
        select(Snapshot)
        .where(Snapshot.status == "complete")
        .order_by(Snapshot.created_at.desc())
        .limit(1)
    )
    latest_snap = snap_result.scalar_one_or_none()

    # Job status counts
    job_result = await db.execute(
        select(Job.status, func.count(Job.id))
        .group_by(Job.status)
    )
    job_counts = {row[0]: row[1] for row in job_result.all()}

    # Inference stats
    inf_result = await db.execute(
        select(
            func.count(InferenceLog.id).label("total"),
            func.avg(InferenceLog.latency_ms).label("avg_latency"),
            func.sum(func.cast(InferenceLog.success == False, func.literal_column("integer"))).label("failures"),
        )
    )
    inf_stats = inf_result.one()

    return {
        "snapshot": {
            "latest_id": str(latest_snap.id) if latest_snap else None,
            "latest_time": latest_snap.created_at.isoformat() if latest_snap and latest_snap.created_at else None,
            "counts": latest_snap.source_meta_json if latest_snap else None,
        },
        "jobs": job_counts,
        "inference": {
            "total_predictions": inf_stats.total or 0,
            "avg_latency_ms": round(float(inf_stats.avg_latency or 0), 2),
            "failures": inf_stats.failures or 0,
        },
    }
