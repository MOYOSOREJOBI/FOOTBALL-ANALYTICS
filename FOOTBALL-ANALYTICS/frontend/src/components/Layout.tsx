import { ReactNode } from 'react';
import { Link, useLocation } from 'react-router-dom';

const navItems = [
  { path: '/', label: 'Dashboard' },
  { path: '/explorer', label: 'Explorer' },
  { path: '/simulator', label: 'Simulator' },
  { path: '/model-lab', label: 'Model Lab' },
  { path: '/ops', label: 'Ops' },
];

export function Layout({ children }: { children: ReactNode }) {
  const location = useLocation();

  return (
    <div style={{ display: 'flex', minHeight: '100vh' }}>
      <nav
        style={{
          width: 220,
          background: 'var(--color-surface)',
          borderRight: '1px solid var(--color-border)',
          padding: 'var(--spacing-lg) 0',
          flexShrink: 0,
        }}
        aria-label="Main navigation"
      >
        <div
          style={{
            padding: '0 var(--spacing-lg)',
            marginBottom: 'var(--spacing-xl)',
          }}
        >
          <h1
            style={{
              fontSize: '1.1rem',
              fontWeight: 700,
              color: 'var(--color-primary)',
              letterSpacing: '-0.02em',
            }}
          >
            FPL Forecaster
          </h1>
          <p
            style={{
              fontSize: '0.75rem',
              color: 'var(--color-text-muted)',
              marginTop: 'var(--spacing-xs)',
            }}
          >
            ML-Powered Analytics
          </p>
        </div>
        <ul style={{ listStyle: 'none' }}>
          {navItems.map(item => {
            const isActive = location.pathname === item.path;
            return (
              <li key={item.path}>
                <Link
                  to={item.path}
                  style={{
                    display: 'block',
                    padding: 'var(--spacing-sm) var(--spacing-lg)',
                    color: isActive ? 'var(--color-primary)' : 'var(--color-text-secondary)',
                    fontWeight: isActive ? 600 : 400,
                    fontSize: '0.9rem',
                    background: isActive ? 'var(--color-surface-hover)' : 'transparent',
                    borderLeft: isActive ? '3px solid var(--color-primary)' : '3px solid transparent',
                    transition: 'all 0.15s ease',
                  }}
                  aria-current={isActive ? 'page' : undefined}
                >
                  {item.label}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
      <main
        style={{
          flex: 1,
          padding: 'var(--spacing-xl)',
          overflow: 'auto',
          maxWidth: 1200,
        }}
      >
        {children}
      </main>
    </div>
  );
}
