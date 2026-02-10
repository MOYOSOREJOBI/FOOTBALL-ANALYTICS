import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { api } from '../api/client';
import { Card } from '../components/Card';
import { Badge } from '../components/Badge';
import { FixtureStripDisplay } from '../components/FixtureStrip';
import { Skeleton } from '../components/Skeleton';

export default function PlayerDetail() {
  const { playerId } = useParams<{ playerId: string }>();
  const id = Number(playerId);

  const { data: player, isLoading, error } = useQuery({
    queryKey: ['player', id],
    queryFn: () => api.getPlayer(id),
    enabled: !!id,
  });

  if (isLoading) {
    return (
      <div>
        <Skeleton width={200} height={32} />
        <Skeleton width="100%" height={300} style={{ marginTop: 24 }} />
      </div>
    );
  }

  if (error || !player) {
    return (
      <div>
        <Link to="/explorer" style={{ fontSize: '0.85rem' }}>&larr; Back to Explorer</Link>
        <p style={{ color: 'var(--color-danger)', marginTop: 16 }}>Player not found.</p>
      </div>
    );
  }

  const chartData = player.history.map(h => ({
    gw: `GW${h.gw}`,
    points: h.points,
    minutes: h.minutes,
  }));

  return (
    <div>
      <Link to="/explorer" style={{ fontSize: '0.85rem', color: 'var(--color-text-secondary)' }}>
        &larr; Back to Explorer
      </Link>

      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--spacing-lg)', margin: 'var(--spacing-lg) 0' }}>
        <div>
          <h2 style={{ fontSize: '1.5rem', fontWeight: 700 }}>
            {player.first_name} {player.second_name}
          </h2>
          <div style={{ display: 'flex', gap: 'var(--spacing-sm)', marginTop: 'var(--spacing-xs)' }}>
            <Badge variant="info">{player.position}</Badge>
            <Badge variant="default">{player.price}m</Badge>
            {player.status === 'a' && <Badge variant="success">Available</Badge>}
            {player.status === 'i' && <Badge variant="danger">Injured</Badge>}
            {player.status === 'd' && <Badge variant="warning">Doubtful</Badge>}
          </div>
        </div>
      </div>

      {/* Stats grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: 'var(--spacing-md)', marginBottom: 'var(--spacing-xl)' }}>
        {[
          { label: 'Total Points', value: player.total_points },
          { label: 'Form', value: player.form },
          { label: 'Minutes', value: player.minutes },
          { label: 'Ownership', value: `${player.ownership}%` },
          { label: 'Min Probability', value: player.minutes_probability ? `${(player.minutes_probability * 100).toFixed(0)}%` : '—' },
          { label: 'Risk Score', value: player.risk_score?.toFixed(2) ?? '—' },
        ].map(stat => (
          <Card key={stat.label}>
            <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)', marginBottom: 'var(--spacing-xs)' }}>{stat.label}</div>
            <div style={{ fontSize: '1.3rem', fontWeight: 700 }}>{stat.value}</div>
          </Card>
        ))}
      </div>

      {/* Fixtures */}
      <Card title="Upcoming Fixtures" style={{ marginBottom: 'var(--spacing-lg)' }}>
        <FixtureStripDisplay fixtures={player.next_fixtures} />
      </Card>

      {/* History Chart */}
      <Card title="Gameweek History" style={{ marginBottom: 'var(--spacing-lg)' }}>
        {chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
              <XAxis dataKey="gw" stroke="var(--color-text-muted)" fontSize={11} />
              <YAxis stroke="var(--color-text-muted)" fontSize={11} />
              <Tooltip
                contentStyle={{
                  background: 'var(--color-surface)',
                  border: '1px solid var(--color-border)',
                  borderRadius: 8,
                  color: 'var(--color-text)',
                }}
              />
              <Legend />
              <Line type="monotone" dataKey="points" stroke="var(--color-primary)" strokeWidth={2} dot={{ r: 3 }} name="Points" />
              <Line type="monotone" dataKey="minutes" stroke="var(--color-success)" strokeWidth={1} strokeDasharray="4 4" dot={false} name="Minutes" />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <p style={{ color: 'var(--color-text-muted)', fontSize: '0.85rem' }}>No history data available.</p>
        )}
      </Card>

      {/* Prediction info */}
      {(player.predicted_points_p50 !== null && player.predicted_points_p50 !== undefined) && (
        <Card title="Predictions">
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--spacing-md)' }}>
            <div>
              <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Predicted (p50)</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--color-primary)' }}>
                {player.predicted_points_p50?.toFixed(1)}
              </div>
            </div>
            <div>
              <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Predicted (p90)</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--color-success)' }}>
                {player.predicted_points_p90?.toFixed(1)}
              </div>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
