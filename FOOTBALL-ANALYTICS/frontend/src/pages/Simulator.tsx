import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { api, type SimulatorResponse } from '../api/client';
import { Card } from '../components/Card';
import { Button } from '../components/Button';
import { Badge } from '../components/Badge';

export default function Simulator() {
  const [squadInput, setSquadInput] = useState('');
  const [bank, setBank] = useState(0);
  const [freeTransfers, setFreeTransfers] = useState(1);
  const [horizon, setHorizon] = useState(1);
  const [result, setResult] = useState<SimulatorResponse | null>(null);

  const mutation = useMutation({
    mutationFn: api.simulate,
    onSuccess: (data) => setResult(data),
  });

  const handleSubmit = () => {
    const ids = squadInput
      .split(/[,\s]+/)
      .map(s => parseInt(s.trim()))
      .filter(n => !isNaN(n));

    if (ids.length !== 15) {
      alert('Please enter exactly 15 player IDs');
      return;
    }

    mutation.mutate({
      squad: ids,
      bank,
      free_transfers: freeTransfers,
      horizon,
    });
  };

  const inputStyle = {
    background: 'var(--color-surface)',
    border: '1px solid var(--color-border)',
    borderRadius: 'var(--radius-md)',
    padding: '8px 12px',
    color: 'var(--color-text)',
    fontSize: '0.85rem',
    outline: 'none',
    width: '100%',
  };

  return (
    <div>
      <h2 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 'var(--spacing-lg)' }}>
        Squad Transfer Simulator
      </h2>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--spacing-lg)' }}>
        {/* Input */}
        <Card title="Squad Setup">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--spacing-md)' }}>
            <div>
              <label style={{ fontSize: '0.8rem', color: 'var(--color-text-secondary)', display: 'block', marginBottom: 4 }}>
                Squad Player IDs (15 IDs, comma or space separated)
              </label>
              <textarea
                value={squadInput}
                onChange={e => setSquadInput(e.target.value)}
                placeholder="e.g. 1, 5, 12, 34, 56, 78, 90, 112, 134, 156, 178, 200, 222, 244, 266"
                style={{ ...inputStyle, height: 100, resize: 'vertical', fontFamily: 'var(--font-mono)' }}
                aria-label="Squad player IDs"
              />
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 'var(--spacing-md)' }}>
              <div>
                <label style={{ fontSize: '0.8rem', color: 'var(--color-text-secondary)', display: 'block', marginBottom: 4 }}>
                  Bank (m)
                </label>
                <input
                  type="number"
                  value={bank}
                  onChange={e => setBank(parseFloat(e.target.value) || 0)}
                  style={inputStyle}
                  step={0.1}
                  min={0}
                  aria-label="Bank balance"
                />
              </div>
              <div>
                <label style={{ fontSize: '0.8rem', color: 'var(--color-text-secondary)', display: 'block', marginBottom: 4 }}>
                  Free Transfers
                </label>
                <input
                  type="number"
                  value={freeTransfers}
                  onChange={e => setFreeTransfers(parseInt(e.target.value) || 0)}
                  style={inputStyle}
                  min={0}
                  max={5}
                  aria-label="Free transfers"
                />
              </div>
              <div>
                <label style={{ fontSize: '0.8rem', color: 'var(--color-text-secondary)', display: 'block', marginBottom: 4 }}>
                  Horizon (GWs)
                </label>
                <input
                  type="number"
                  value={horizon}
                  onChange={e => setHorizon(parseInt(e.target.value) || 1)}
                  style={inputStyle}
                  min={1}
                  max={5}
                  aria-label="Planning horizon"
                />
              </div>
            </div>

            <Button
              onClick={handleSubmit}
              loading={mutation.isPending}
              variant="primary"
            >
              Optimize Transfers
            </Button>

            {mutation.isError && (
              <p style={{ color: 'var(--color-danger)', fontSize: '0.85rem' }}>
                {(mutation.error as Error).message}
              </p>
            )}
          </div>
        </Card>

        {/* Results */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--spacing-lg)' }}>
          {result && (
            <>
              <Card title="Recommended Transfers">
                {result.transfers.length > 0 ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--spacing-sm)' }}>
                    {result.transfers.map((t, i) => (
                      <div
                        key={i}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          padding: 'var(--spacing-sm) var(--spacing-md)',
                          background: 'var(--color-surface-hover)',
                          borderRadius: 'var(--radius-md)',
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--spacing-md)' }}>
                          <span style={{ color: 'var(--color-danger)', fontWeight: 600 }}>{t.out_player_name}</span>
                          <span style={{ color: 'var(--color-text-muted)' }}>&rarr;</span>
                          <span style={{ color: 'var(--color-success)', fontWeight: 600 }}>{t.in_player_name}</span>
                        </div>
                        <Badge variant="success">+{t.predicted_gain} pts</Badge>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p style={{ color: 'var(--color-text-muted)', fontSize: '0.85rem' }}>No beneficial transfers found.</p>
                )}
              </Card>

              <Card title="Captain & Bench">
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--spacing-md)', marginBottom: 'var(--spacing-md)' }}>
                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)' }}>Captain</div>
                    <div style={{ fontWeight: 700, fontSize: '1.1rem' }}>{result.captain_name}</div>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)' }}>Vice Captain</div>
                    <div style={{ fontWeight: 600, fontSize: '1.1rem' }}>{result.vice_captain_name}</div>
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)', marginBottom: 4 }}>Bench Order</div>
                  <div style={{ fontSize: '0.85rem', fontFamily: 'var(--font-mono)' }}>
                    {result.bench_order.join(', ')}
                  </div>
                </div>
              </Card>

              <Card title="Predicted Impact">
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--spacing-md)' }}>
                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)' }}>Net Gain from Transfers</div>
                    <div style={{ fontSize: '1.5rem', fontWeight: 700, color: result.predicted_net_gain > 0 ? 'var(--color-success)' : 'var(--color-text)' }}>
                      {result.predicted_net_gain > 0 ? '+' : ''}{result.predicted_net_gain} pts
                    </div>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)' }}>Predicted Squad Total</div>
                    <div style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--color-primary)' }}>
                      {result.predicted_total} pts
                    </div>
                  </div>
                </div>
              </Card>
            </>
          )}

          {!result && !mutation.isPending && (
            <Card>
              <p style={{ color: 'var(--color-text-muted)', fontSize: '0.85rem', textAlign: 'center', padding: 'var(--spacing-xl)' }}>
                Enter your squad and run the optimizer to see transfer recommendations.
              </p>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
