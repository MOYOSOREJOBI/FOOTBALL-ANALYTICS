const API_BASE = import.meta.env.VITE_API_URL || '';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.error || `Request failed: ${res.status}`);
  }
  return res.json();
}

// -- Types --
export interface Snapshot {
  snapshot_id: string;
  created_at: string;
  status: string;
  counts?: Record<string, number>;
  schema_hash?: string;
}

export interface FixtureStrip {
  gameweek: number | null;
  opponent: string;
  is_home: boolean;
  difficulty: number;
}

export interface PlayerCard {
  player_id: number;
  web_name: string;
  team_id: number;
  team_name?: string;
  position: string;
  price: number;
  ownership: number;
  form: number;
  total_points: number;
  minutes: number;
  status?: string;
  predicted_points_p50?: number;
  predicted_points_p90?: number;
  minutes_probability?: number;
  risk_score?: number;
  next_fixtures: FixtureStrip[];
}

export interface PlayerListResponse {
  items: PlayerCard[];
  page: number;
  page_size: number;
  total: number;
}

export interface GameweekHistory {
  gw: number;
  points: number;
  minutes: number;
  goals_scored: number;
  assists: number;
  bonus: number;
}

export interface FeatureContribution {
  feature: string;
  value: number;
  contribution: number;
}

export interface PlayerDetail {
  player_id: number;
  web_name: string;
  first_name: string;
  second_name: string;
  team_id: number;
  position: string;
  price: number;
  ownership: number;
  form: number;
  total_points: number;
  minutes: number;
  status?: string;
  history: GameweekHistory[];
  next_fixtures: FixtureStrip[];
  predicted_points_p50?: number;
  predicted_points_p90?: number;
  minutes_probability?: number;
  risk_score?: number;
  feature_contributions: FeatureContribution[];
}

export interface TrainingRun {
  id: string;
  snapshot_id?: string;
  created_at: string;
  status: string;
  model_type?: string;
  params?: Record<string, unknown>;
  metrics?: Record<string, number>;
  artifact_path?: string;
  logs?: string;
}

export interface ModelVersion {
  id: string;
  training_run_id: string;
  created_at: string;
  schema_hash?: string;
  metrics?: Record<string, number>;
  artifact_path?: string;
  is_production: boolean;
}

export interface HealthResponse {
  status: string;
  db_connected: boolean;
  model_loaded: boolean;
  latest_snapshot?: string;
  uptime_seconds: number;
}

export interface PredictResponse {
  predictions: Array<{
    player_id: number;
    web_name: string;
    predicted_points_p50: number;
    predicted_points_p90: number;
    minutes_probability: number;
    risk_score: number;
  }>;
  model_version_id?: string;
  latency_ms: number;
}

export interface SimulatorResponse {
  transfers: Array<{
    out_player_id: number;
    out_player_name: string;
    in_player_id: number;
    in_player_name: string;
    predicted_gain: number;
  }>;
  captain_id: number;
  captain_name: string;
  vice_captain_id: number;
  vice_captain_name: string;
  bench_order: number[];
  predicted_net_gain: number;
  predicted_total: number;
}

export interface LatencyMetrics {
  endpoint: string;
  p50_ms: number;
  p95_ms: number;
  count: number;
}

export interface ErrorMetrics {
  total_requests: number;
  error_count: number;
  error_rate: number;
  recent_errors: Array<{
    ts: string;
    path: string;
    status_code: number;
  }>;
}

// -- API Functions --
export const api = {
  // Snapshots
  pullSnapshot: () => request<Snapshot>('/v1/snapshots/pull', { method: 'POST' }),
  getLatestSnapshot: () => request<Snapshot>('/v1/snapshots/latest'),
  listSnapshots: () => request<Snapshot[]>('/v1/snapshots'),

  // Players
  listPlayers: (params: Record<string, string | number>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== '' && v !== undefined && v !== null) qs.set(k, String(v));
    });
    return request<PlayerListResponse>(`/v1/players?${qs.toString()}`);
  },
  getPlayer: (id: number) => request<PlayerDetail>(`/v1/players/${id}`),

  // Predictions
  predict: (body: { player_ids: number[]; horizon_gw?: number; snapshot_id?: string }) =>
    request<PredictResponse>('/v1/predict', { method: 'POST', body: JSON.stringify(body) }),

  // Simulator
  simulate: (body: { squad: number[]; bank: number; free_transfers: number; horizon?: number }) =>
    request<SimulatorResponse>('/v1/simulator/optimize', { method: 'POST', body: JSON.stringify(body) }),

  // Training
  startTraining: (body: { snapshot_id: string; model_type?: string; params?: Record<string, unknown> }) =>
    request<{ run_id: string }>('/v1/train', { method: 'POST', body: JSON.stringify(body) }),
  getTrainingRun: (id: string) => request<TrainingRun>(`/v1/train/${id}`),
  listTrainingRuns: () => request<TrainingRun[]>('/v1/train'),
  listModelVersions: () => request<ModelVersion[]>('/v1/models'),
  promoteModel: (id: string) =>
    request<{ model_id: string; is_production: boolean; message: string }>(`/v1/models/${id}/promote`, { method: 'POST' }),

  // Monitoring
  health: () => request<HealthResponse>('/v1/health'),
  latencyMetrics: () => request<LatencyMetrics[]>('/v1/metrics/latency'),
  errorMetrics: () => request<ErrorMetrics>('/v1/metrics/errors'),
  opsMetrics: () => request<Record<string, unknown>>('/v1/metrics/ops'),
};
