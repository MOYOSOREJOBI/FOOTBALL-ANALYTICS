import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Boolean, Numeric, Text, ForeignKey,
    DateTime, Index, text
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Snapshot(Base):
    __tablename__ = "snapshots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("NOW()"))
    source_meta_json = Column(JSONB)
    schema_hash = Column(String(64))
    status = Column(String(20), default="pending")

    raw_payloads = relationship("RawPayload", back_populates="snapshot", cascade="all, delete-orphan")
    players = relationship("Player", back_populates="snapshot", cascade="all, delete-orphan")
    teams = relationship("Team", back_populates="snapshot", cascade="all, delete-orphan")
    fixtures = relationship("Fixture", back_populates="snapshot", cascade="all, delete-orphan")
    history = relationship("PlayerGameweekHistory", back_populates="snapshot", cascade="all, delete-orphan")


class RawPayload(Base):
    __tablename__ = "raw_payloads"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    snapshot_id = Column(UUID(as_uuid=True), ForeignKey("snapshots.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    payload = Column(JSONB, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("NOW()"))

    snapshot = relationship("Snapshot", back_populates="raw_payloads")


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_id = Column(UUID(as_uuid=True), ForeignKey("snapshots.id", ondelete="CASCADE"), nullable=False)
    team_id = Column(Integer, nullable=False)
    name = Column(String(100), nullable=False)
    short_name = Column(String(10))
    strength_overall_home = Column(Integer)
    strength_overall_away = Column(Integer)
    strength_attack_home = Column(Integer)
    strength_attack_away = Column(Integer)
    strength_defence_home = Column(Integer)
    strength_defence_away = Column(Integer)
    raw_json = Column(JSONB)

    snapshot = relationship("Snapshot", back_populates="teams")

    __table_args__ = (
        Index("idx_teams_snapshot", "snapshot_id"),
        Index("idx_teams_team_id", "snapshot_id", "team_id"),
    )


class Player(Base):
    __tablename__ = "players"

    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_id = Column(UUID(as_uuid=True), ForeignKey("snapshots.id", ondelete="CASCADE"), nullable=False)
    player_id = Column(Integer, nullable=False)
    team_id = Column(Integer, nullable=False)
    position = Column(String(5), nullable=False)
    first_name = Column(String(100))
    second_name = Column(String(100))
    web_name = Column(String(100))
    price = Column(Numeric(5, 1), nullable=False)
    ownership = Column(Numeric(5, 1))
    form = Column(Numeric(5, 2))
    total_points = Column(Integer, default=0)
    minutes = Column(Integer, default=0)
    goals_scored = Column(Integer, default=0)
    assists = Column(Integer, default=0)
    clean_sheets = Column(Integer, default=0)
    status = Column(String(5))
    chance_of_playing_next_round = Column(Integer)
    raw_json = Column(JSONB)

    snapshot = relationship("Snapshot", back_populates="players")

    __table_args__ = (
        Index("idx_players_snapshot", "snapshot_id"),
        Index("idx_players_player_id", "snapshot_id", "player_id"),
        Index("idx_players_position", "snapshot_id", "position"),
        Index("idx_players_team", "snapshot_id", "team_id"),
        Index("idx_players_price", "snapshot_id", "price"),
    )


class Fixture(Base):
    __tablename__ = "fixtures"

    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_id = Column(UUID(as_uuid=True), ForeignKey("snapshots.id", ondelete="CASCADE"), nullable=False)
    fixture_id = Column(Integer, nullable=False)
    gameweek = Column(Integer)
    kickoff_time = Column(DateTime(timezone=True))
    team_h = Column(Integer, nullable=False)
    team_a = Column(Integer, nullable=False)
    team_h_score = Column(Integer)
    team_a_score = Column(Integer)
    finished = Column(Boolean, default=False)
    difficulty_h = Column(Integer)
    difficulty_a = Column(Integer)
    raw_json = Column(JSONB)

    snapshot = relationship("Snapshot", back_populates="fixtures")

    __table_args__ = (
        Index("idx_fixtures_snapshot", "snapshot_id"),
        Index("idx_fixtures_gw", "snapshot_id", "gameweek"),
    )


class PlayerGameweekHistory(Base):
    __tablename__ = "player_gameweek_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_id = Column(UUID(as_uuid=True), ForeignKey("snapshots.id", ondelete="CASCADE"), nullable=False)
    player_id = Column(Integer, nullable=False)
    gw = Column(Integer, nullable=False)
    minutes = Column(Integer, default=0)
    points = Column(Integer, default=0)
    goals_scored = Column(Integer, default=0)
    assists = Column(Integer, default=0)
    clean_sheets = Column(Integer, default=0)
    goals_conceded = Column(Integer, default=0)
    bonus = Column(Integer, default=0)
    influence = Column(Numeric(6, 1), default=0)
    creativity = Column(Numeric(6, 1), default=0)
    threat = Column(Numeric(6, 1), default=0)
    ict_index = Column(Numeric(6, 1), default=0)
    value = Column(Numeric(5, 1))
    selected = Column(Integer, default=0)
    stats_json = Column(JSONB)

    snapshot = relationship("Snapshot", back_populates="history")

    __table_args__ = (
        Index("idx_player_gw_history_snapshot", "snapshot_id"),
        Index("idx_player_gw_history_player_gw", "player_id", "gw"),
        Index("idx_player_gw_history_snapshot_player", "snapshot_id", "player_id"),
    )


class TrainingRun(Base):
    __tablename__ = "training_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    snapshot_id = Column(UUID(as_uuid=True), ForeignKey("snapshots.id"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("NOW()"))
    status = Column(String(20), default="pending")
    model_type = Column(String(50))
    params_json = Column(JSONB)
    metrics_json = Column(JSONB)
    artifact_path = Column(Text)
    logs_text = Column(Text)
    finished_at = Column(DateTime(timezone=True))

    model_versions = relationship("ModelVersion", back_populates="training_run", cascade="all, delete-orphan")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    training_run_id = Column(UUID(as_uuid=True), ForeignKey("training_runs.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("NOW()"))
    schema_hash = Column(String(64))
    metrics_json = Column(JSONB)
    artifact_path = Column(Text)
    is_production = Column(Boolean, default=False)

    training_run = relationship("TrainingRun", back_populates="model_versions")


class InferenceLog(Base):
    __tablename__ = "inference_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ts = Column(DateTime(timezone=True), nullable=False, server_default=text("NOW()"))
    model_version_id = Column(UUID(as_uuid=True), ForeignKey("model_versions.id"))
    latency_ms = Column(Numeric(8, 2))
    success = Column(Boolean, default=True)
    error_text = Column(Text)
    player_count = Column(Integer)


class ApiRequestLog(Base):
    __tablename__ = "api_request_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ts = Column(DateTime(timezone=True), nullable=False, server_default=text("NOW()"))
    method = Column(String(10))
    path = Column(String(255))
    status_code = Column(Integer)
    latency_ms = Column(Numeric(8, 2))


class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type = Column(String(50), nullable=False)
    status = Column(String(20), default="pending")
    payload_json = Column(JSONB)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("NOW()"))
    started_at = Column(DateTime(timezone=True))
    finished_at = Column(DateTime(timezone=True))
    error_text = Column(Text)
