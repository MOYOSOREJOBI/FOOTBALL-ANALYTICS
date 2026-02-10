import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { api, type TrainingRun, type ModelVersion } from '../api/client';
import { Card } from '../components/Card';
import { Button } from '../components/Button';
import { Badge } from '../components/Badge';
import { TableSkeleton } from '../components/Skeleton';

export default function ModelLab() {
  const queryClient = useQueryClient();
  const [snapshotId, setSnapshotId] = useState('');
  const [modelType, setModelType] = useState('mlp');

  const { data: runs, isLoading: runsLoading } = useQuery({
    queryKey: ['training-runs'],
    queryFn: api.listTrainingRuns,
    refetchInterval: 5000,
  });

  const { data: versions, isLoading: versionsLoading } = useQuery({
    queryKey: ['model-versions'],
    queryFn: api.listModelVersions,
    refetchInterval: 5000,
  });

  const { data: snapshots } = useQuery({
    queryKey: ['snapshots'],
    queryFn: api.listSnapshots,
  });

  const trainMutation = useMutation({
    mutationFn: api.startTraining,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['training-runs'] }),
  });

  const promoteMutation = useMutation({
    mutationFn: api.promoteModel,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['model-versions'] });
      queryClient.invalidateQueries({ queryKey: ['health'] });
    },
  });

  const inputStyle = {
    background: 'var(--color-surface)',
    border: '1px solid var(--color-border)',
    borderRadius: 'var(--radius-md)',
    padding: '8px 12px',
    color: 'var(--color-text)',
    fontSize: '0.85rem',
    outline: 'none',
  };

  // Chart data from completed runs with metrics
  const chartData = (runs || [])
    .filter(r => r.metrics && r.status === 'complete')
    .map(r => ({
      name: r.model_type || 'unknown',
      MAE: r.metrics?.mae || 0,
      RMSE: r.metrics?.rmse || 0,
      Spearman: r.metrics?.spearman || 0,
      'Top-K Hit': r.metrics?.top_k_hit_rate || 0,
    }));

  return (
    <div>
      <h2 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 'var(--spacing-lg)' }}>Model Lab</h2>

      {/* Train new model */}
      <Card title="Train New Model" style={{ marginBottom: 'var(--spacing-lg)' }}>
        <div style={{ display: 'flex', gap: 'var(--spacing-md)', alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div>
            <label style={{ fontSize: '0.8rem', color: 'var(--color-text-secondary)', display: 'block', marginBottom: 4 }}>
              Snapshot
            </label>
            <select
              value={snapshotId}
              onChange={e => setSnapshotId(e.target.value)}
              style={{ ...inputStyle, width: 280 }}
              aria-label="Select snapshot"
            >
              <option value="">Select a snapshot...</option>
              {(snapshots || []).filter(s => s.status === 'complete').map(s => (
                <option key={s.snapshot_id} value={s.snapshot_id}>
                  {new Date(s.created_at).toLocaleString()} ({s.counts?.players ?? '?'} players)
                </option>
              ))}
            </select>
          </div>
          <div>
            <label style={{ fontSize: '0.8rem', color: 'var(--color-text-secondary)', display: 'block', marginBottom: 4 }}>
              Model Type
            </label>
            <select
              value={modelType}
              onChange={e => setModelType(e.target.value)}
              style={inputStyle}
              aria-label="Select model type"
            >
              <option value="linear">Linear Baseline</option>
              <option value="mlp">MLP</option>
              <option value="quantile_mlp">Quantile MLP</option>
            </select>
          </div>
          <Button
            onClick={() => {
              if (!snapshotId) return alert('Select a snapshot first');
              trainMutation.mutate({ snapshot_id: snapshotId, model_type: modelType });
            }}
            loading={trainMutation.isPending}
          >
            Start Training
          </Button>
        </div>
        {trainMutation.isSuccess && (
          <p style={{ color: 'var(--color-success)', fontSize: '0.85rem', marginTop: 'var(--spacing-sm)' }}>
            Training job created: {trainMutation.data.run_id}
          </p>
        )}
      </Card>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--spacing-lg)', marginBottom: 'var(--spacing-lg)' }}>
        {/* Training Runs */}
        <Card title="Training Runs">
          {runsLoading ? (
            <TableSkeleton rows={5} cols={4} />
          ) : (
            <div style={{ maxHeight: 400, overflow: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid var(--color-border)' }}>
                    <th style={{ textAlign: 'left', padding: '8px 4px', color: 'var(--color-text-muted)', fontWeight: 600 }}>Type</th>
                    <th style={{ textAlign: 'left', padding: '8px 4px', color: 'var(--color-text-muted)', fontWeight: 600 }}>Status</th>
                    <th style={{ textAlign: 'left', padding: '8px 4px', color: 'var(--color-text-muted)', fontWeight: 600 }}>MAE</th>
                    <th style={{ textAlign: 'left', padding: '8px 4px', color: 'var(--color-text-muted)', fontWeight: 600 }}>Created</th>
                  </tr>
                </thead>
                <tbody>
                  {(runs || []).map((run: TrainingRun) => (
                    <tr key={run.id} style={{ borderBottom: '1px solid var(--color-border)' }}>
                      <td style={{ padding: '8px 4px' }}>{run.model_type}</td>
                      <td style={{ padding: '8px 4px' }}>
                        <Badge
                          variant={
                            run.status === 'complete' ? 'success' :
                            run.status === 'failed' ? 'danger' :
                            run.status === 'running' ? 'warning' : 'default'
                          }
                        >
                          {run.status}
                        </Badge>
                      </td>
                      <td style={{ padding: '8px 4px' }}>{run.metrics?.mae?.toFixed(3) ?? '—'}</td>
                      <td style={{ padding: '8px 4px', color: 'var(--color-text-muted)' }}>
                        {new Date(run.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        {/* Model Versions */}
        <Card title="Model Versions">
          {versionsLoading ? (
            <TableSkeleton rows={5} cols={4} />
          ) : (
            <div style={{ maxHeight: 400, overflow: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid var(--color-border)' }}>
                    <th style={{ textAlign: 'left', padding: '8px 4px', color: 'var(--color-text-muted)', fontWeight: 600 }}>ID</th>
                    <th style={{ textAlign: 'left', padding: '8px 4px', color: 'var(--color-text-muted)', fontWeight: 600 }}>Metrics</th>
                    <th style={{ textAlign: 'left', padding: '8px 4px', color: 'var(--color-text-muted)', fontWeight: 600 }}>Status</th>
                    <th style={{ textAlign: 'left', padding: '8px 4px', color: 'var(--color-text-muted)', fontWeight: 600 }}>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {(versions || []).map((v: ModelVersion) => (
                    <tr key={v.id} style={{ borderBottom: '1px solid var(--color-border)' }}>
                      <td style={{ padding: '8px 4px', fontFamily: 'var(--font-mono)', fontSize: '0.75rem' }}>
                        {v.id.substring(0, 8)}
                      </td>
                      <td style={{ padding: '8px 4px' }}>
                        {v.metrics ? `MAE: ${v.metrics.mae?.toFixed(3)}` : '—'}
                      </td>
                      <td style={{ padding: '8px 4px' }}>
                        {v.is_production ? (
                          <Badge variant="success">Production</Badge>
                        ) : (
                          <Badge variant="default">Candidate</Badge>
                        )}
                      </td>
                      <td style={{ padding: '8px 4px' }}>
                        {!v.is_production && (
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => promoteMutation.mutate(v.id)}
                            loading={promoteMutation.isPending}
                          >
                            Promote
                          </Button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      {/* Metrics Comparison Chart */}
      {chartData.length > 0 && (
        <Card title="Backtest Metrics Comparison">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
              <XAxis dataKey="name" stroke="var(--color-text-muted)" fontSize={12} />
              <YAxis stroke="var(--color-text-muted)" fontSize={12} />
              <Tooltip
                contentStyle={{
                  background: 'var(--color-surface)',
                  border: '1px solid var(--color-border)',
                  borderRadius: 8,
                  color: 'var(--color-text)',
                }}
              />
              <Legend />
              <Bar dataKey="MAE" fill="var(--color-primary)" radius={[4, 4, 0, 0]} />
              <Bar dataKey="RMSE" fill="var(--color-info)" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Spearman" fill="var(--color-success)" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Top-K Hit" fill="var(--color-warning)" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      )}
    </div>
  );
}
