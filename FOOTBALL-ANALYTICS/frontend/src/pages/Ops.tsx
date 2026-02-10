import { useQuery } from '@tanstack/react-query';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { api } from '../api/client';
import { Card } from '../components/Card';
import { Badge } from '../components/Badge';
import { CardSkeleton, TableSkeleton } from '../components/Skeleton';

export default function Ops() {
  const { data: health, isLoading: healthLoading } = useQuery({
    queryKey: ['health'],
    queryFn: api.health,
    refetchInterval: 10000,
  });

  const { data: latency, isLoading: latencyLoading } = useQuery({
    queryKey: ['latency-metrics'],
    queryFn: api.latencyMetrics,
    refetchInterval: 15000,
  });

  const { data: errors } = useQuery({
    queryKey: ['error-metrics'],
    queryFn: api.errorMetrics,
    refetchInterval: 15000,
  });

  const { data: ops } = useQuery({
    queryKey: ['ops-metrics'],
    queryFn: api.opsMetrics,
    refetchInterval: 15000,
  });

  const latencyChartData = (latency || []).map(l => ({
    name: l.endpoint.replace('/v1/', ''),
    p50: l.p50_ms,
    p95: l.p95_ms,
  }));

  return (
    <div>
      <h2 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 'var(--spacing-lg)' }}>
        Ops & Monitoring
      </h2>

      {/* Health Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 'var(--spacing-md)', marginBottom: 'var(--spacing-xl)' }}>
        {healthLoading ? (
          <>
            <CardSkeleton />
            <CardSkeleton />
            <CardSkeleton />
            <CardSkeleton />
          </>
        ) : (
          <>
            <Card>
              <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)', marginBottom: 4 }}>System Status</div>
              <Badge variant={health?.status === 'healthy' ? 'success' : 'warning'}>
                {health?.status || 'unknown'}
              </Badge>
            </Card>
            <Card>
              <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)', marginBottom: 4 }}>Database</div>
              <Badge variant={health?.db_connected ? 'success' : 'danger'}>
                {health?.db_connected ? 'Connected' : 'Disconnected'}
              </Badge>
            </Card>
            <Card>
              <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)', marginBottom: 4 }}>Model</div>
              <Badge variant={health?.model_loaded ? 'success' : 'warning'}>
                {health?.model_loaded ? 'Loaded' : 'Not loaded'}
              </Badge>
            </Card>
            <Card>
              <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)', marginBottom: 4 }}>Uptime</div>
              <div style={{ fontSize: '1.2rem', fontWeight: 700 }}>
                {health ? `${Math.floor(health.uptime_seconds / 3600)}h ${Math.floor((health.uptime_seconds % 3600) / 60)}m` : '—'}
              </div>
            </Card>
          </>
        )}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--spacing-lg)', marginBottom: 'var(--spacing-lg)' }}>
        {/* Data Freshness */}
        <Card title="Data Freshness">
          {ops ? (
            <div>
              <div style={{ marginBottom: 'var(--spacing-md)' }}>
                <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Latest Snapshot</div>
                <div style={{ fontSize: '0.9rem', fontWeight: 600 }}>
                  {(ops as any).snapshot?.latest_time
                    ? new Date((ops as any).snapshot.latest_time).toLocaleString()
                    : 'No snapshots'}
                </div>
              </div>
              <div style={{ marginBottom: 'var(--spacing-md)' }}>
                <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Row Counts</div>
                {(ops as any).snapshot?.counts ? (
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 4, fontSize: '0.85rem' }}>
                    {Object.entries((ops as any).snapshot.counts).map(([k, v]) => (
                      <div key={k}>
                        <span style={{ color: 'var(--color-text-muted)' }}>{k}: </span>
                        <span style={{ fontWeight: 600 }}>{String(v)}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <span style={{ color: 'var(--color-text-muted)' }}>—</span>
                )}
              </div>
              <div>
                <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Jobs</div>
                <div style={{ display: 'flex', gap: 'var(--spacing-sm)', marginTop: 4 }}>
                  {Object.entries((ops as any).jobs || {}).map(([status, count]) => (
                    <Badge
                      key={status}
                      variant={
                        status === 'complete' ? 'success' :
                        status === 'failed' ? 'danger' :
                        status === 'running' ? 'warning' : 'default'
                      }
                    >
                      {status}: {String(count)}
                    </Badge>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <CardSkeleton />
          )}
        </Card>

        {/* Error Rate */}
        <Card title="Error Rate">
          {errors ? (
            <div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 'var(--spacing-md)', marginBottom: 'var(--spacing-lg)' }}>
                <div>
                  <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)' }}>Total Requests</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 700 }}>{errors.total_requests}</div>
                </div>
                <div>
                  <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)' }}>Errors</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 700, color: errors.error_count > 0 ? 'var(--color-danger)' : 'var(--color-text)' }}>
                    {errors.error_count}
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)' }}>Error Rate</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 700 }}>
                    {(errors.error_rate * 100).toFixed(2)}%
                  </div>
                </div>
              </div>
              {errors.recent_errors.length > 0 && (
                <div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', marginBottom: 4 }}>Recent Errors</div>
                  <div style={{ maxHeight: 150, overflow: 'auto', fontSize: '0.8rem' }}>
                    {errors.recent_errors.map((e, i) => (
                      <div key={i} style={{ display: 'flex', gap: 'var(--spacing-sm)', padding: '2px 0', color: 'var(--color-text-secondary)' }}>
                        <Badge variant="danger">{String(e.status_code)}</Badge>
                        <span>{e.path}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <CardSkeleton />
          )}
        </Card>
      </div>

      {/* Latency Chart */}
      <Card title="API Latency (p50/p95 ms)">
        {latencyLoading ? (
          <TableSkeleton rows={3} cols={3} />
        ) : latencyChartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={latencyChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
              <XAxis dataKey="name" stroke="var(--color-text-muted)" fontSize={11} />
              <YAxis stroke="var(--color-text-muted)" fontSize={11} unit="ms" />
              <Tooltip
                contentStyle={{
                  background: 'var(--color-surface)',
                  border: '1px solid var(--color-border)',
                  borderRadius: 8,
                  color: 'var(--color-text)',
                }}
              />
              <Bar dataKey="p50" fill="var(--color-primary)" name="p50" radius={[4, 4, 0, 0]} />
              <Bar dataKey="p95" fill="var(--color-warning)" name="p95" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <p style={{ color: 'var(--color-text-muted)', fontSize: '0.85rem', textAlign: 'center', padding: 'var(--spacing-xl)' }}>
            No latency data yet. Make some API requests first.
          </p>
        )}
      </Card>
    </div>
  );
}
