import React, { useRef, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  Palette,
  RotateCcw,
  Upload,
  X,
} from 'lucide-react';
import { contrastRatio } from '../../theme/contrast';
import { useTheme } from '../../theme/ThemeProvider';
import type { BrandTokens } from '../../types/fiscow';

interface ThemeDrawerProps {
  open: boolean;
  onClose: () => void;
}

const BRAND_TOKEN_LABELS: { key: keyof BrandTokens; label: string }[] = [
  { key: 'primary', label: 'Primária (botões e destaque)' },
  { key: 'secondary', label: 'Secundária (títulos e estrutura)' },
  { key: 'accent', label: 'Acento (conexões e bordas ativas)' },
  { key: 'background', label: 'Fundo geral (canvas)' },
  { key: 'surface', label: 'Superfície (cartões e painéis)' },
  { key: 'textPrimary', label: 'Texto principal' },
  { key: 'textMuted', label: 'Texto secundário' },
  { key: 'border', label: 'Bordas e divisórias' },
];

export const ThemeDrawer: React.FC<ThemeDrawerProps> = ({ open, onClose }) => {
  const {
    theme,
    presets,
    selectPreset,
    updateBrandToken,
    updateIdentity,
    importThemeJson,
    exportThemeJson,
    resetTheme,
  } = useTheme();

  const [feedback, setFeedback] = useState<string | null>(null);
  const jsonInputRef = useRef<HTMLInputElement | null>(null);
  const fullLogoInputRef = useRef<HTMLInputElement | null>(null);
  const compactLogoInputRef = useRef<HTMLInputElement | null>(null);

  if (!open) return null;

  const textOnSurface = contrastRatio(theme.brand.textPrimary, theme.brand.surface);
  const primaryOnSurface = contrastRatio(theme.brand.primary, theme.brand.surface);
  const lowContrast = (textOnSurface ?? 21) < 4.5 || (primaryOnSurface ?? 21) < 3.0;

  const handleExportJson = () => {
    const blob = new Blob([exportThemeJson()], { type: 'application/json;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${theme.appName.toLowerCase().replace(/\s+/g, '-')}-theme.json`;
    link.click();
    URL.revokeObjectURL(url);
    setFeedback('Arquivo JSON de tema exportado com sucesso.');
  };

  const handleImportJson = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    file.text().then((txt) => {
      const res = importThemeJson(txt);
      setFeedback(res.ok ? 'Tema importado e aplicado em tempo real!' : (res.error ?? 'Erro.'));
    });
    event.target.value = '';
  };

  const handleLogoUpload = (
    target: 'logoFullUrl' | 'logoCompactUrl',
    event: React.ChangeEvent<HTMLInputElement>,
  ) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        updateIdentity({ [target]: reader.result });
        setFeedback('Logotipo atualizado e pronto para herança no Dossiê HTML.');
      }
    };
    reader.readAsDataURL(file);
    event.target.value = '';
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-brand-secondary/35 backdrop-blur-[1px]">
      <aside className="flex h-full w-full max-w-md flex-col border-l border-brand-border bg-brand-surface shadow-2xl">
        <div className="flex items-center justify-between border-b border-brand-border px-5 py-4">
          <div className="flex items-center gap-2">
            <Palette className="h-5 w-5 text-brand-primary" />
            <div>
              <h2 className="text-sm font-bold text-brand-secondary">Aparência &amp; Marca</h2>
              <p className="text-xs text-brand-muted">Modo White-Label (CSS Variables ao vivo)</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar painel"
            className="rounded-lg p-1.5 text-brand-muted hover:bg-brand-background hover:text-brand-text"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto p-5">
          {feedback && (
            <div className="rounded-lg border border-brand-border bg-brand-background px-3 py-2 text-xs text-brand-secondary">
              {feedback}
            </div>
          )}

          {/* Presets */}
          <section className="space-y-2.5">
            <h3 className="text-xs font-bold uppercase tracking-wide text-brand-muted">
              Presets Prontos
            </h3>
            <div className="grid grid-cols-1 gap-2">
              {Object.entries(presets).map(([id, preset]) => {
                const active = theme.presetId === id;
                return (
                  <button
                    key={id}
                    type="button"
                    onClick={() => selectPreset(id)}
                    className={`flex items-center justify-between rounded-xl border p-3 text-left transition ${
                      active
                        ? 'border-brand-primary bg-brand-background ring-1 ring-brand-primary'
                        : 'border-brand-border bg-brand-surface hover:bg-brand-background'
                    }`}
                  >
                    <div>
                      <div className="text-xs font-bold text-brand-secondary">{preset.label}</div>
                      <div className="text-[11px] text-brand-muted">{preset.description}</div>
                    </div>
                    <div className="flex shrink-0 items-center gap-1">
                      <span
                        className="h-4 w-4 rounded-full border border-brand-border"
                        style={{ backgroundColor: preset.brand.primary }}
                      />
                      <span
                        className="h-4 w-4 rounded-full border border-brand-border"
                        style={{ backgroundColor: preset.brand.secondary }}
                      />
                      <span
                        className="h-4 w-4 rounded-full border border-brand-border"
                        style={{ backgroundColor: preset.brand.background }}
                      />
                    </div>
                  </button>
                );
              })}
            </div>
          </section>

          {/* Identidade & Logos */}
          <section className="space-y-3">
            <h3 className="text-xs font-bold uppercase tracking-wide text-brand-muted">
              Identidade e Logotipos
            </h3>
            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-muted">
                Nome Exibido
              </label>
              <input
                type="text"
                value={theme.appName}
                onChange={(e) => updateIdentity({ appName: e.target.value })}
                className="w-full rounded-lg border border-brand-border bg-brand-background px-3 py-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-muted">Subtítulo</label>
              <input
                type="text"
                value={theme.subtitle}
                onChange={(e) => updateIdentity({ subtitle: e.target.value })}
                className="w-full rounded-lg border border-brand-border bg-brand-background px-3 py-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-xl border border-brand-border bg-brand-background p-3">
                <div className="mb-2 text-[11px] font-semibold text-brand-muted">
                  Logo Horizontal (Dossiê)
                </div>
                <img
                  src={theme.logoFullUrl}
                  alt={theme.logoAlt}
                  className="mb-2 h-10 w-full object-contain"
                />
                <input
                  ref={fullLogoInputRef}
                  type="file"
                  accept="image/png,image/svg+xml,image/jpeg,image/webp"
                  onChange={(e) => handleLogoUpload('logoFullUrl', e)}
                  className="hidden"
                />
                <button
                  type="button"
                  onClick={() => fullLogoInputRef.current?.click()}
                  className="w-full rounded-lg border border-brand-border bg-brand-surface px-2 py-1 text-[11px] font-semibold text-brand-secondary hover:border-brand-primary"
                >
                  Trocar PNG/SVG
                </button>
              </div>

              <div className="rounded-xl border border-brand-border bg-brand-background p-3">
                <div className="mb-2 text-[11px] font-semibold text-brand-muted">
                  Ícone Compacto
                </div>
                <img
                  src={theme.logoCompactUrl}
                  alt={theme.logoAlt}
                  className="mb-2 h-10 w-full object-contain"
                />
                <input
                  ref={compactLogoInputRef}
                  type="file"
                  accept="image/png,image/svg+xml,image/jpeg,image/webp"
                  onChange={(e) => handleLogoUpload('logoCompactUrl', e)}
                  className="hidden"
                />
                <button
                  type="button"
                  onClick={() => compactLogoInputRef.current?.click()}
                  className="w-full rounded-lg border border-brand-border bg-brand-surface px-2 py-1 text-[11px] font-semibold text-brand-secondary hover:border-brand-primary"
                >
                  Trocar PNG/SVG
                </button>
              </div>
            </div>
          </section>

          {/* Paleta de Tokens de Marca */}
          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-bold uppercase tracking-wide text-brand-muted">
                Tokens de Marca
              </h3>
              <span
                className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                  lowContrast
                    ? 'bg-status-warning-bg text-status-warning'
                    : 'bg-status-approved-bg text-status-approved'
                }`}
              >
                {lowContrast ? (
                  <>
                    <AlertTriangle className="h-3 w-3" /> Contraste baixo
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="h-3 w-3" /> WCAG {textOnSurface}:1
                  </>
                )}
              </span>
            </div>

            <div className="grid grid-cols-1 gap-2">
              {BRAND_TOKEN_LABELS.map(({ key, label }) => (
                <div
                  key={key}
                  className="flex items-center justify-between rounded-lg border border-brand-border bg-brand-background px-3 py-2"
                >
                  <span className="text-xs text-brand-text">{label}</span>
                  <div className="flex items-center gap-2">
                    <code className="text-[11px] text-brand-muted">{theme.brand[key]}</code>
                    <input
                      type="color"
                      value={theme.brand[key]}
                      onChange={(e) => updateBrandToken(key, e.target.value.toUpperCase())}
                      className="h-6 w-8 cursor-pointer rounded border border-brand-border bg-transparent"
                    />
                  </div>
                </div>
              ))}
            </div>

            <p className="text-[11px] leading-relaxed text-brand-muted">
              Os tokens semânticos de auditoria (<strong>Aprovados</strong>,{' '}
              <strong>Excluídos</strong> e <strong>Alertas</strong>) são mantidos desacoplados da
              marca para preservar a clareza das revisões fiscais.
            </p>
          </section>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-brand-border bg-brand-background px-5 py-3">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleExportJson}
              className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border bg-brand-surface px-3 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary"
            >
              <Download className="h-3.5 w-3.5" />
              Exportar JSON
            </button>
            <input
              ref={jsonInputRef}
              type="file"
              accept="application/json"
              onChange={handleImportJson}
              className="hidden"
            />
            <button
              type="button"
              onClick={() => jsonInputRef.current?.click()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border bg-brand-surface px-3 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary"
            >
              <Upload className="h-3.5 w-3.5" />
              Importar
            </button>
          </div>

          <button
            type="button"
            onClick={() => {
              resetTheme();
              setFeedback('Identidade visual padrão do Fiscow restaurada.');
            }}
            className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-brand-muted hover:text-brand-secondary"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Restaurar
          </button>
        </div>
      </aside>
    </div>
  );
};
