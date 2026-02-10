import { useQuery } from '@tanstack/react-query';
import { useCallback, useRef } from 'react';
import { useVirtualizer } from '@tanstack/react-virtual';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import { Card } from '../components/Card';
import { Badge } from '../components/Badge';
import { FixtureStripDisplay } from '../components/FixtureStrip';
import { TableSkeleton } from '../components/Skeleton';
import { usePlayerFilters } from '../state/filters';

const positions = ['', 'GKP', 'DEF', 'MID', 'FWD'];
const sortOptions = [
  { value: 'total_points', label: 'Total Points' },
  { value: 'form', label: 'Form' },
  { value: 'price', label: 'Price (High)' },
  { value: 'price_asc', label: 'Price (Low)' },
  { value: 'ownership', label: 'Ownership' },
];

const inputStyle = {
  background: 'var(--color-surface)',
  border: '1px solid var(--color-border)',
  borderRadius: 'var(--radius-md)',
  padding: '6px 10px',
  color: 'var(--color-text)',
  fontSize: '0.85rem',
  outline: 'none',
};

export default function Explorer() {
  const { filters, updateFilter, filtersAsParams } = usePlayerFilters();
  const parentRef = useRef<HTMLDivElement>(null);

  const { data, isLoading, error } = useQuery({
    queryKey: ['players', filtersAsParams()],
    queryFn: () => api.listPlayers(filtersAsParams()),
    retry: false,
  });

  const virtualizer = useVirtualizer({
    count: data?.items.length ?? 0,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 60,
    overscan: 10,
  });

  return (
    <div>
      <h2 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 'var(--spacing-lg)' }}>Player Explorer</h2>

      {/* Filters */}
      <Card style={{ marginBottom: 'var(--spacing-lg)' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--spacing-md)', alignItems: 'center' }}>
          <input
            type="text"
            placeholder="Search player..."
            value={filters.q}
            onChange={e => updateFilter('q', e.target.value)}
            style={{ ...inputStyle, width: 200 }}
            aria-label="Search players"
          />
          <select
            value={filters.position}
            onChange={e => updateFilter('position', e.target.value)}
            style={inputStyle}
            aria-label="Filter by position"
          >
            <option value="">All Positions</option>
            {positions.filter(Boolean).map(p => (
              <option key={p} value={p}>{p}</option>
            ))}
          </select>
          <input
            type="number"
            placeholder="Min price"
            value={filters.price_min}
            onChange={e => updateFilter('price_min', e.target.value)}
            style={{ ...inputStyle, width: 100 }}
            aria-label="Minimum price"
          />
          <input
            type="number"
            placeholder="Max price"
            value={filters.price_max}
            onChange={e => updateFilter('price_max', e.target.value)}
            style={{ ...inputStyle, width: 100 }}
            aria-label="Maximum price"
          />
          <select
            value={filters.sort}
            onChange={e => updateFilter('sort', e.target.value)}
            style={inputStyle}
            aria-label="Sort by"
          >
            {sortOptions.map(o => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
        </div>
      </Card>

      {/* Results */}
      {isLoading ? (
        <Card><TableSkeleton rows={10} /></Card>
      ) : error ? (
        <Card>
          <p style={{ color: 'var(--color-danger)' }}>Error loading players. Pull a snapshot first.</p>
        </Card>
      ) : (
        <Card>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 'var(--spacing-md)' }}>
            <span style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>
              {data?.total ?? 0} players found
            </span>
            <div style={{ display: 'flex', gap: 'var(--spacing-sm)' }}>
              <button
                onClick={() => updateFilter('page', Math.max(1, filters.page - 1))}
                disabled={filters.page <= 1}
                style={{ ...inputStyle, cursor: filters.page <= 1 ? 'not-allowed' : 'pointer', opacity: filters.page <= 1 ? 0.5 : 1 }}
              >
                Prev
              </button>
              <span style={{ padding: '6px 10px', fontSize: '0.85rem', color: 'var(--color-text-secondary)' }}>
                Page {filters.page} of {Math.ceil((data?.total ?? 0) / filters.page_size)}
              </span>
              <button
                onClick={() => updateFilter('page', filters.page + 1)}
                disabled={!data || filters.page * filters.page_size >= data.total}
                style={{ ...inputStyle, cursor: 'pointer' }}
              >
                Next
              </button>
            </div>
          </div>

          {/* Table header */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: '1.5fr 0.5fr 0.7fr 0.7fr 0.7fr 0.5fr 2fr',
              gap: 'var(--spacing-sm)',
              padding: 'var(--spacing-sm) var(--spacing-md)',
              fontSize: '0.7rem',
              fontWeight: 600,
              color: 'var(--color-text-muted)',
              textTransform: 'uppercase',
              letterSpacing: '0.05em',
              borderBottom: '1px solid var(--color-border)',
            }}
          >
            <span>Player</span>
            <span>Pos</span>
            <span>Price</span>
            <span>Points</span>
            <span>Form</span>
            <span>Own%</span>
            <span>Next Fixtures</span>
          </div>

          {/* Virtualized list */}
          <div ref={parentRef} style={{ height: 500, overflow: 'auto' }}>
            <div style={{ height: virtualizer.getTotalSize(), position: 'relative' }}>
              {virtualizer.getVirtualItems().map(vRow => {
                const player = data!.items[vRow.index];
                return (
                  <Link
                    key={player.player_id}
                    to={`/player/${player.player_id}`}
                    style={{
                      position: 'absolute',
                      top: 0,
                      left: 0,
                      width: '100%',
                      height: vRow.size,
                      transform: `translateY(${vRow.start}px)`,
                      display: 'grid',
                      gridTemplateColumns: '1.5fr 0.5fr 0.7fr 0.7fr 0.7fr 0.5fr 2fr',
                      gap: 'var(--spacing-sm)',
                      alignItems: 'center',
                      padding: '0 var(--spacing-md)',
                      borderBottom: '1px solid var(--color-border)',
                      color: 'var(--color-text)',
                      transition: 'background 0.1s',
                      fontSize: '0.85rem',
                    }}
                    onMouseEnter={e => (e.currentTarget.style.background = 'var(--color-surface-hover)')}
                    onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}
                  >
                    <span style={{ fontWeight: 600 }}>
                      {player.web_name}
                      <span style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)', marginLeft: 6 }}>
                        {player.team_name}
                      </span>
                    </span>
                    <Badge variant="info">{player.position}</Badge>
                    <span>{player.price}m</span>
                    <span style={{ fontWeight: 600 }}>{player.total_points}</span>
                    <span style={{ color: player.form >= 5 ? 'var(--color-success)' : 'var(--color-text-secondary)' }}>
                      {player.form}
                    </span>
                    <span>{player.ownership}%</span>
                    <FixtureStripDisplay fixtures={player.next_fixtures} />
                  </Link>
                );
              })}
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
