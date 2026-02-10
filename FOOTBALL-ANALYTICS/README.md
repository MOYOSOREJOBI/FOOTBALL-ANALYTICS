# FPL ML Forecaster

A production-grade, ML-powered Fantasy Premier League analytics platform. Ingests real FPL data, trains PyTorch forecasting models, serves predictions through FastAPI, persists everything in PostgreSQL, and delivers a polished React + TypeScript interface — all containerized with Docker.

## Architecture Overview

```
┌─────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│   React + TS    │────>│    FastAPI API    │────>│   PostgreSQL     │
│   Frontend      │     │                  │     │                  │
│   (Port 3000)   │     │  (Port 8000)     │     │  (Port 5432)     │
└─────────────────┘     └────────┬─────────┘     └──────────────────┘
                                 │
                    ┌────────────┼────────────┐
                    │            │            │
              ┌─────▼─────┐ ┌───▼────┐ ┌────▼─────┐
              │ Ingestion │ │   ML   │ │   Job    │
              │ Service   │ │ Engine │ │  Worker  │
              └───────────┘ └────────┘ └──────────┘
```

**Key services:**
- **API** (FastAPI): Handles ingestion, feature generation, inference, training orchestration, and monitoring
- **DB** (PostgreSQL 16): Stores snapshots, normalized data, ML artifacts metadata, and operational logs
- **Frontend** (React 18 + Vite): Product-level UI with 6 pages, virtualized lists, and real-time charts
- **Job Worker**: DB-backed background worker started via FastAPI lifespan for async ingestion/training

## Quick Start (One Command)

```bash
docker compose up --build
```

After startup:
- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **API Health**: http://localhost:8000/v1/health

### First-time workflow:
1. **Pull data**: Click "Pull Latest Data" on the Dashboard (or `POST /v1/snapshots/pull`)
2. **Train a model**: Go to Model Lab, select a snapshot, choose model type, click "Start Training"
3. **Promote model**: Once training completes, click "Promote" on the model version
4. **See predictions**: Players and simulator will now include ML predictions

## Snapshot System

Every ingestion produces a **snapshot** that guarantees reproducibility:

1. **Snapshot ID**: UUID assigned at pull time
2. **Raw JSON preserved**: Complete API responses stored in `raw_payloads` table for replay/debugging
3. **Schema hash**: Computed from bootstrap data structure — guards against upstream API changes
4. **Normalized tables**: Players, teams, fixtures, and gameweek history parsed into indexed tables
5. **Source metadata**: Player count, team count, current gameweek tracked per snapshot

Re-running training on the same snapshot + same random seed produces identical datasets and model weights.

### Data Flow
```
FPL Public API → FPL Client → Raw Payloads (JSONB) → Parsers → Normalized Tables
                                                                       ↓
                                              Feature Builder ← History + Fixtures
                                                      ↓
                                              Training Pipeline → Model Artifacts
```

## ML Approach

### Feature Pipeline (Leak-Safe)

All features for gameweek `t` use **only information available up to `t-1`**. This is enforced by strictly filtering history records where `gw < target_gw`.

**Features (20 dimensions):**
- **Rolling windows**: Points and minutes over last 3/5/8 gameweeks
- **Start proxy**: Games with >= 60 minutes in last 5 GWs
- **Form & value**: Current form, price, ownership percentage
- **Trend signals**: Price change and ownership delta from prior data
- **Fixture context**: Home/away flag, opponent strength proxy, rest days
- **Position encoding**: One-hot (GKP/DEF/MID/FWD)
- **Team strength**: Overall team strength as prior

### Models

| Model | Description | Use Case |
|-------|-------------|----------|
| `linear` | Linear regression in PyTorch | Transparent baseline |
| `mlp` | 2-layer MLP (64→32→1) with dropout | Primary predictor |
| `quantile_mlp` | MLP with dual quantile heads (p50/p90) | Uncertainty estimation |

### Quantile Loss
The quantile MLP uses pinball loss for p50 (median) and p90 predictions, providing calibrated uncertainty bands rather than point estimates.

### Evaluation Metrics

Backtested across contiguous gameweeks:

| Metric | What it measures |
|--------|-----------------|
| **MAE** | Average absolute error in predicted points |
| **RMSE** | Root mean squared error (penalizes large misses) |
| **Spearman** | Rank correlation (are top players ranked correctly?) |
| **Top-K Hit Rate** | Fraction of predicted top-10 that overlap with actual top-10 |

### Artifact Format

Each trained model version saves:
```
model_artifacts/{run_id}/
├── state_dict.pt          # PyTorch model weights
├── feature_schema.json    # Ordered feature names
├── metrics.json           # Evaluation metrics
└── train_config.json      # Hyperparameters + seed
```

## Latency Benchmarks

Target performance on a mid-range laptop running Docker:

| Endpoint | Target p95 | Strategy |
|----------|-----------|----------|
| `GET /v1/players` | < 200ms | Indexed queries, pagination |
| `POST /v1/predict` (15 players) | < 250ms | Warm model in memory, batch tensor ops |
| `POST /v1/simulator/optimize` | < 2s | Greedy search with early termination |

**Optimizations applied:**
- **Model caching**: Production model loaded once into memory at startup, reused across requests
- **Batch prediction**: All player features assembled into a single tensor for one forward pass
- **Connection pooling**: SQLAlchemy async engine with pool_size=10, max_overflow=20
- **DB indexes**: Composite indexes on (snapshot_id, player_id), (snapshot_id, position), (player_id, gw)

## API Contract (v1)

### Ingestion
- `POST /v1/snapshots/pull` — Pull latest FPL data
- `GET /v1/snapshots/latest` — Latest snapshot metadata
- `GET /v1/snapshots` — List all snapshots

### Players
- `GET /v1/players?q=&position=&team=&price_min=&price_max=&sort=&page=&page_size=` — Filtered, paginated player list
- `GET /v1/players/{player_id}` — Full player detail with history and fixtures

### Prediction
- `POST /v1/predict` — Batch predictions with p50/p90 + minutes probability + risk score

### Simulator
- `POST /v1/simulator/optimize` — Transfer optimization with captain/bench recommendations

### Training & Registry
- `POST /v1/train` — Start training job
- `GET /v1/train/{run_id}` — Training run status
- `GET /v1/train` — List all runs
- `GET /v1/models` — List model versions
- `POST /v1/models/{model_id}/promote` — Promote to production

### Monitoring
- `GET /v1/health` — Health check
- `GET /v1/metrics/latency` — p50/p95 latency by endpoint
- `GET /v1/metrics/errors` — Error rate and recent errors
- `GET /v1/metrics/ops` — Operational dashboard data

## Database Schema

### Core Tables
- `snapshots` — Snapshot metadata and schema hash
- `raw_payloads` — Raw JSON from FPL API (for replay)
- `players` — Normalized player data per snapshot
- `teams` — Team strength data per snapshot
- `fixtures` — Season fixtures per snapshot
- `player_gameweek_history` — Per-GW stats per player per snapshot

### ML Tables
- `training_runs` — Training job records with params and metrics
- `model_versions` — Versioned models with promotion flag

### Ops Tables
- `inference_logs` — Per-prediction latency and success tracking
- `api_request_logs` — Per-request method, path, status, latency
- `jobs` — Background job queue (ingestion, training)

## Repository Structure

```
/frontend
  /src
    /api          — Typed API client (fetch-based, fully typed)
    /components   — Card, Badge, Button, FixtureStrip, Skeleton, Layout
    /pages        — Dashboard, Explorer, PlayerDetail, Simulator, ModelLab, Ops
    /state        — Filter state management hooks
    /styles       — CSS tokens and global styles
  Dockerfile

/api
  /app
    /core         — Settings, structured logging, error classes
    /db           — SQLAlchemy models, async session factory
    /ingest       — FPL API client, parsers, ingestion service
    /features     — Leak-safe feature builder
    /ml           — PyTorch models, training, evaluation, inference, registry
    /jobs         — DB-backed job queue + background worker
    /routes       — v1 endpoint routers + Pydantic schemas
  Dockerfile

/docker
  init.sql        — Database initialization script
  compose.env.example

docker-compose.yml
README.md
```

## UI Pages

1. **Dashboard** — System status, top picks, in-form players, data pull trigger
2. **Player Explorer** — Search/filter with virtualized list, fixture strips, pagination
3. **Player Detail** — History chart (points + minutes), stats grid, fixture context, predictions
4. **Squad Simulator** — 15-player squad input, transfer optimizer, captain/bench recommendations
5. **Model Lab** — Train models, view runs, compare metrics, promote to production
6. **Ops & Monitoring** — Health checks, data freshness, latency charts, error tracking

## What I Would Do Next in Production

- **Authentication & Authorization**: JWT-based auth with role-based access (admin vs read-only)
- **Rate Limiting**: Token bucket per user/IP to protect API from abuse
- **External Job Runner**: Replace in-process worker with Celery + Redis for horizontal scaling
- **Model A/B Testing**: Shadow mode to compare new models against production before promotion
- **Alerting**: Prometheus metrics export + Grafana dashboards + PagerDuty integration
- **CI/CD**: GitHub Actions with automated testing, linting, and Docker image builds
- **CDN & Caching**: Redis cache layer for hot player queries, CDN for frontend static assets
- **Data Validation**: Great Expectations or similar for automated data quality checks
- **PgBouncer**: Connection pooler in transaction mode for higher connection concurrency
- **Feature Store**: Centralized feature computation with versioning and lineage tracking

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, TypeScript, Vite, Recharts, TanStack Query, TanStack Virtual |
| Backend | Python 3.11, FastAPI, SQLAlchemy (async), Pydantic |
| ML | PyTorch 2.5, NumPy, SciPy |
| Database | PostgreSQL 16 |
| Infrastructure | Docker Compose, Nginx |
