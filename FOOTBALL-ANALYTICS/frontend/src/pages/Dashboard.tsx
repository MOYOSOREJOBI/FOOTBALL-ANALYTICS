import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api, type PlayerCard } from '../api/client';
import { Card } from '../components/Card';
import { Badge } from '../components/Badge';
import { Button } from '../components/Button';
import { CardSkeleton } from '../components/Skeleton';
import { Link } from 'react-router-dom';
import { useState, useEffect } from 'react';

function CountdownTimer({ deadline }: { deadline: string }) {
  const [timeLeft, setTimeLeft] = useState('');

  useEffect(() => {
    const update = () => {
      const now = new Date().getTime();
      const target = new Date(deadline).getTime();
      const diff = target - now;
      if (diff <= 0) {
        setTimeLeft('Deadline passed');
        return;
      }
      const d = Math.floor(diff / 86400000);
      const h = Math.floor((diff % 86400000) / 3600000);
      const m = Math.floor((diff % 3600000) / 60000);
      setTimeLeft(`${d}d ${h}h ${m}m`);
    };
    update();
    const interval = setInterval(update, 60000);
    return () => clearInterval(interval);
  }, [deadline]);

  return <span style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--color-primary)' }}>{timeLeft}</span>;
}

function PlayerPickRow({ player, label }: { player: PlayerCard; label?: string }) {
  return (
    <Link
      to={`/player/${player.player_id}`}
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: 'var(--spacing-sm) var(--spacing-md)',
        borderRadius: 'var(--radius-md)',
        transition: 'background 0.15s',
        color: 'var(--color-text)',
      }}
      onMouseEnter={e => (e.currentTarget.style.background = 'var(--color-surface-hover)')}
      onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--spacing-md)' }}>
        <Badge variant="info">{player.position}</Badge>
        <div>
          <div style={{ fontWeight: 600, fontSize: '0.9rem' }}>{player.web_name}</div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>
            {player.team_name} &middot; {player.price}m
          </div>
        </div>
      </div>
      <div style={{ textAlign: 'right' }}>
        <div style={{ fontWeight: 700, fontSize: '1rem' }}>{player.total_points} pts</div>
        {label && <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)' }}>{label}</div>}
      </div>
    </Link>
  );
}

export default function Dashboard() {
  const queryClient = useQueryClient();

  const { data: snapshot, isLoading: snapLoading } = useQuery({
    queryKey: ['snapshot-latest'],
    queryFn: api.getLatestSnapshot,
    retry: false,
  });

  const { data: topPlayers, isLoading: playersLoading } = useQuery({
    queryKey: ['players-top'],
    queryFn: () => api.listPlayers({ sort: 'total_points', page_size: 10 }),
    retry: false,
  });

  const { data: valuePlayers } = useQuery({
    queryKey: ['players-value'],
    queryFn: () => api.listPlayers({ sort: 'form', page_size: 5 }),
    retry: false,
  });

  const pullMutation = useMutation({
    mutationFn: api.pullSnapshot,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['snapshot-latest'] });
      queryClient.invalidateQueries({ queryKey: ['players-top'] });
    },
  });

  const { data: health } = useQuery({
    queryKey: ['health'],
    queryFn: api.health,
    refetchInterval: 30000,
  });

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--spacing-xl)' }}>
        <div>
          <h2 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 'var(--spacing-xs)' }}>Dashboard</h2>
          <p style={{ color: 'var(--color-text-secondary)', fontSize: '0.85rem' }}>
            {snapshot ? `Snapshot: ${new Date(snapshot.created_at).toLocaleString()}` : 'No snapshot loaded'}
          </p>
        </div>
        <Button
          onClick={() => pullMutation.mutate()}
          loading={pullMutation.isPending}
          variant="primary"
        >
          Pull Latest Data
        </Button>
      </div>

      {/* Status cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 'var(--spacing-md)', marginBottom: 'var(--spacing-xl)' }}>
        <Card>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', marginBottom: 'var(--spacing-xs)' }}>System Status</div>
          <Badge variant={health?.status === 'healthy' ? 'success' : 'warning'}>
            {health?.status || 'checking...'}
          </Badge>
        </Card>
        <Card>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', marginBottom: 'var(--spacing-xs)' }}>Model</div>
          <Badge variant={health?.model_loaded ? 'success' : 'danger'}>
            {health?.model_loaded ? 'Loaded' : 'No model'}
          </Badge>
        </Card>
        <Card>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', marginBottom: 'var(--spacing-xs)' }}>Players Tracked</div>
          <div style={{ fontSize: '1.3rem', fontWeight: 700 }}>{snapshot?.counts?.players ?? '—'}</div>
        </Card>
        <Card>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', marginBottom: 'var(--spacing-xs)' }}>Uptime</div>
          <div style={{ fontSize: '1.3rem', fontWeight: 700 }}>
            {health ? `${Math.floor(health.uptime_seconds / 60)}m` : '—'}
          </div>
        </Card>
      </div>

      {/* Player picks */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 'var(--spacing-lg)' }}>
        <Card title="Best Picks (by Total Points)">
          {playersLoading ? (
            <CardSkeleton />
          ) : topPlayers?.items.length ? (
            topPlayers.items.slice(0, 5).map(p => (
              <PlayerPickRow key={p.player_id} player={p} label="total" />
            ))
          ) : (
            <p style={{ color: 'var(--color-text-muted)', fontSize: '0.85rem' }}>
              No data. Pull a snapshot first.
            </p>
          )}
        </Card>

        <Card title="In-Form Players">
          {valuePlayers?.items.length ? (
            valuePlayers.items.map(p => (
              <PlayerPickRow key={p.player_id} player={p} label={`form: ${p.form}`} />
            ))
          ) : (
            <p style={{ color: 'var(--color-text-muted)', fontSize: '0.85rem' }}>
              No data available.
            </p>
          )}
        </Card>

        {pullMutation.isSuccess && (
          <Card title="Latest Pull Result" style={{ gridColumn: '1 / -1' }}>
            <pre style={{ fontSize: '0.8rem', color: 'var(--color-text-secondary)', overflow: 'auto' }}>
              {JSON.stringify(pullMutation.data, null, 2)}
            </pre>
          </Card>
        )}
      </div>
    </div>
  );
}
