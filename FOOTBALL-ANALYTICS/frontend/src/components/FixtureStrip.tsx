import type { FixtureStrip as FixtureStripType } from '../api/client';

const difficultyColors: Record<number, string> = {
  1: '#22c55e',
  2: '#86efac',
  3: '#9ca3af',
  4: '#f87171',
  5: '#dc2626',
};

export function FixtureStripDisplay({ fixtures }: { fixtures: FixtureStripType[] }) {
  return (
    <div style={{ display: 'flex', gap: 'var(--spacing-xs)' }} role="list" aria-label="Upcoming fixtures">
      {fixtures.map((f, i) => (
        <div
          key={i}
          role="listitem"
          style={{
            background: difficultyColors[f.difficulty] || '#9ca3af',
            color: f.difficulty >= 4 ? '#fff' : '#000',
            padding: '2px 6px',
            borderRadius: 'var(--radius-sm)',
            fontSize: '0.7rem',
            fontWeight: 600,
            minWidth: 36,
            textAlign: 'center',
            lineHeight: 1.4,
          }}
          title={`GW${f.gameweek}: ${f.is_home ? 'vs' : '@'} ${f.opponent} (difficulty: ${f.difficulty})`}
        >
          {f.opponent}
          <span style={{ fontSize: '0.6rem', display: 'block', opacity: 0.8 }}>
            {f.is_home ? 'H' : 'A'}
          </span>
        </div>
      ))}
    </div>
  );
}
