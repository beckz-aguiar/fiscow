/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          primary: 'var(--brand-primary)',
          secondary: 'var(--brand-secondary)',
          accent: 'var(--brand-accent)',
          surface: 'var(--brand-surface)',
          background: 'var(--brand-background)',
          text: 'var(--brand-text-primary)',
          muted: 'var(--brand-text-muted)',
          border: 'var(--brand-border)',
          // Texto sobre botões cheios na cor da marca (ex.: grafite sobre lima)
          'on-primary': 'var(--brand-on-primary)',
        },
        status: {
          approved: 'var(--status-approved)',
          'approved-bg': 'var(--status-approved-bg)',
          excluded: 'var(--status-excluded)',
          'excluded-bg': 'var(--status-excluded-bg)',
          warning: 'var(--status-warning)',
          'warning-bg': 'var(--status-warning-bg)',
        },
      },
      // A cor da marca como texto, borda, anel e contorno usa o token de texto: no tema claro do
      // grafite e lima ela é um lima mais escuro, para o contraste mínimo (AA)
      textColor: { brand: { primary: 'var(--brand-primary-text)' } },
      borderColor: { brand: { primary: 'var(--brand-primary-text)' } },
      ringColor: { brand: { primary: 'var(--brand-primary-text)' } },
      outlineColor: { brand: { primary: 'var(--brand-primary-text)' } },
      boxShadow: {
        card: '0 4px 16px -4px color-mix(in srgb, var(--brand-secondary) 12%, transparent)',
      },
    },
  },
  plugins: [],
};
