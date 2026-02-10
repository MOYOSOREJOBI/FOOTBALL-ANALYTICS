"""
FPL Analytics API - Main application entry point.

Production-grade FastAPI application with:
- Async database sessions with connection pooling
- Background job worker for ingestion/training
- Request logging middleware
- CORS support
- Health checks
"""
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from api.app.core.settings import settings
from api.app.core.errors import AppError, app_error_handler, generic_error_handler
from api.app.core.logging import logger
from api.app.db.session import engine, AsyncSessionLocal
from api.app.db.models import Base, ApiRequestLog, ModelVersion
from api.app.jobs.worker import job_worker
from api.app.ml.inference import inference_service

from api.app.routes import snapshots, players, predict, simulator, training, monitoring


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    logger.info("Starting FPL Analytics API")

    # Create tables if they don't exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables ensured")

    # Load production model if available
    try:
        async with AsyncSessionLocal() as db:
            from sqlalchemy import select
            result = await db.execute(
                select(ModelVersion)
                .where(ModelVersion.is_production == True)
                .limit(1)
            )
            prod_model = result.scalar_one_or_none()
            if prod_model and prod_model.artifact_path:
                inference_service.load_model(prod_model.artifact_path, str(prod_model.id))
                logger.info(f"Loaded production model: {prod_model.id}")
    except Exception as e:
        logger.warning(f"Could not load production model: {e}")

    # Start background worker
    await job_worker.start()

    yield

    # Shutdown
    await job_worker.stop()
    await engine.dispose()
    logger.info("FPL Analytics API shutdown complete")


app = FastAPI(
    title="FPL ML Forecaster",
    description="ML-powered Fantasy Premier League prediction and transfer optimization platform",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Error handlers
app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(Exception, generic_error_handler)


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    latency_ms = (time.time() - start) * 1000

    # Log to database asynchronously
    try:
        async with AsyncSessionLocal() as db:
            log = ApiRequestLog(
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                latency_ms=round(latency_ms, 2),
            )
            db.add(log)
            await db.commit()
    except Exception:
        pass  # Don't fail requests due to logging

    return response


# Register routers
app.include_router(snapshots.router)
app.include_router(players.router)
app.include_router(predict.router)
app.include_router(simulator.router)
app.include_router(training.router)
app.include_router(monitoring.router)


@app.get("/")
async def root():
    return {
        "name": "FPL ML Forecaster",
        "version": "1.0.0",
        "docs": "/docs",
    }
