import { ButtonHTMLAttributes, CSSProperties } from 'react';

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'danger';
  size?: 'sm' | 'md';
  loading?: boolean;
}

const baseStyle: CSSProperties = {
  borderRadius: 'var(--radius-md)',
  fontWeight: 500,
  border: 'none',
  transition: 'all 0.15s ease',
  display: 'inline-flex',
  alignItems: 'center',
  gap: 'var(--spacing-sm)',
};

const variants: Record<string, CSSProperties> = {
  primary: { background: 'var(--color-primary)', color: '#fff' },
  secondary: { background: 'var(--color-surface-hover)', color: 'var(--color-text)', border: '1px solid var(--color-border)' },
  danger: { background: 'var(--color-danger)', color: '#fff' },
};

const sizes: Record<string, CSSProperties> = {
  sm: { padding: '6px 12px', fontSize: '0.8rem' },
  md: { padding: '8px 16px', fontSize: '0.85rem' },
};

export function Button({ variant = 'primary', size = 'md', loading, children, disabled, ...props }: ButtonProps) {
  return (
    <button
      {...props}
      disabled={disabled || loading}
      style={{
        ...baseStyle,
        ...variants[variant],
        ...sizes[size],
        opacity: disabled || loading ? 0.6 : 1,
        cursor: disabled || loading ? 'not-allowed' : 'pointer',
        ...props.style,
      }}
    >
      {loading && <span style={{ animation: 'spin 1s linear infinite', display: 'inline-block' }}>&#8635;</span>}
      {children}
    </button>
  );
}
