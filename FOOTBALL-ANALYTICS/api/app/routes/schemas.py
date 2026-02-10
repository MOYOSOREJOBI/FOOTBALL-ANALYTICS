"""Pydantic schemas for API request/response contracts."""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# -- Pagination --
class PaginatedResponse(BaseModel):
    page: int
    page_size: int
    total: int


# -- Snapshots --
class SnapshotResponse(BaseModel):
    snapshot_id: str
    created_at: str
    status: str
    counts: Optional[dict] = None
    schema_hash: Optional[str] = None


class SnapshotPullResponse(BaseModel):
    snapshot_id: str
    created_at: str
    status: str
    counts: dict


# -- Players --
class FixtureStrip(BaseModel):
    gameweek: Optional[int]
    opponent: str
    is_home: bool
    difficulty: int


class PlayerCard(BaseModel):
    player_id: int
    web_name: str
    team_id: int
    team_name: Optional[str] = None
    position: str
    price: float
    ownership: float
    form: float
    total_points: int
    minutes: int
    status: Optional[str] = None
    predicted_points_p50: Optional[float] = None
    predicted_points_p90: Optional[float] = None
    minutes_probability: Optional[float] = None
    risk_score: Optional[float] = None
    next_fixtures: list[FixtureStrip] = []


class PlayerListResponse(PaginatedResponse):
    items: list[PlayerCard]


class GameweekHistoryPoint(BaseModel):
    gw: int
    points: int
    minutes: int
    goals_scored: int = 0
    assists: int = 0
    bonus: int = 0


class FeatureContribution(BaseModel):
    feature: str
    value: float
    contribution: float


class PlayerDetailResponse(BaseModel):
    player_id: int
    web_name: str
    first_name: str
    second_name: str
    team_id: int
    position: str
    price: float
    ownership: float
    form: float
    total_points: int
    minutes: int
    status: Optional[str] = None
    history: list[GameweekHistoryPoint] = []
    next_fixtures: list[FixtureStrip] = []
    predicted_points_p50: Optional[float] = None
    predicted_points_p90: Optional[float] = None
    minutes_probability: Optional[float] = None
    risk_score: Optional[float] = None
    feature_contributions: list[FeatureContribution] = []


# -- Predictions --
class PredictRequest(BaseModel):
    snapshot_id: Optional[str] = None
    player_ids: list[int]
    horizon_gw: int = Field(default=1, ge=1, le=5)


class PlayerPrediction(BaseModel):
    player_id: int
    web_name: str
    predicted_points_p50: float
    predicted_points_p90: float
    minutes_probability: float
    risk_score: float


class PredictResponse(BaseModel):
    predictions: list[PlayerPrediction]
    model_version_id: Optional[str] = None
    latency_ms: float


# -- Simulator --
class SimulatorRequest(BaseModel):
    squad: list[int] = Field(..., min_length=15, max_length=15)
    bank: float = Field(default=0.0, ge=0)
    free_transfers: int = Field(default=1, ge=0, le=5)
    horizon: int = Field(default=1, ge=1, le=5)
    chip: Optional[str] = None


class TransferRecommendation(BaseModel):
    out_player_id: int
    out_player_name: str
    in_player_id: int
    in_player_name: str
    predicted_gain: float


class SimulatorResponse(BaseModel):
    transfers: list[TransferRecommendation]
    captain_id: int
    captain_name: str
    vice_captain_id: int
    vice_captain_name: str
    bench_order: list[int]
    predicted_net_gain: float
    predicted_total: float
    horizon_gains: list[float] = []


# -- Training --
class TrainRequest(BaseModel):
    snapshot_id: str
    model_type: str = "mlp"
    params: dict = {}


class TrainResponse(BaseModel):
    run_id: str


class TrainingRunResponse(BaseModel):
    id: str
    snapshot_id: Optional[str]
    created_at: str
    status: str
    model_type: Optional[str]
    params: Optional[dict]
    metrics: Optional[dict]
    artifact_path: Optional[str]
    logs: Optional[str]


class ModelVersionResponse(BaseModel):
    id: str
    training_run_id: str
    created_at: str
    schema_hash: Optional[str]
    metrics: Optional[dict]
    artifact_path: Optional[str]
    is_production: bool


class PromoteResponse(BaseModel):
    model_id: str
    is_production: bool
    message: str


# -- Monitoring --
class HealthResponse(BaseModel):
    status: str
    db_connected: bool
    model_loaded: bool
    latest_snapshot: Optional[str] = None
    uptime_seconds: float


class LatencyMetrics(BaseModel):
    endpoint: str
    p50_ms: float
    p95_ms: float
    count: int


class ErrorMetrics(BaseModel):
    total_requests: int
    error_count: int
    error_rate: float
    recent_errors: list[dict] = []
