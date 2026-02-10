import { CSSProperties } from 'react';

type Variant = 'default' | 'success' | 'warning' | 'danger' | 'info';

const variantStyles: Record<Variant, CSSProperties> = {
  default: { background: 'var(--color-surface-hover)', color: 'var(--color-text-secondary)' },
  success: { background: '#16a34a22', color: 'var(--color-success)' },
  warning: { background: '#f59e0b22', color: 'var(--color-warning)' },
  danger: { background: '#ef444422', color: 'var(--color-danger)' },
  info: { background: '#3b82f622', color: 'var(--color-info)' },
};

export function Badge({ children, variant = 'default' }: { children: string; variant?: Variant }) {
  return (
    <span
      style={{
        ...variantStyles[variant],
        padding: '2px 8px',
        borderRadius: '9999px',
        fontSize: '0.75rem',
        fontWeight: 600,
      }}
    >
      {children}
    </span>
  );
}
