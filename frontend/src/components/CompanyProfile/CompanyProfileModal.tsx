import React, { useState } from 'react';
import {
  Briefcase,
  CheckSquare,
  Factory,
  Sparkles,
  Sprout,
  Square,
  Store,
  Truck,
  Warehouse,
  X,
} from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { CompanyProfile, CompanySector, TaxRegime } from '../../types/fiscow';

interface CompanyProfileModalProps {
  open: boolean;
  profile: CompanyProfile;
  xmlSourceDir: string;
  onChange: (next: CompanyProfile) => void;
  onClose: () => void;
}

export const SECTOR_OPTIONS: {
  value: CompanySector;
  label: string;
  shortLabel: string;
  icon: React.ComponentType<{ className?: string }>;
}[] = [
  { value: 'industria', label: 'Indústria / Manufatura', shortLabel: 'Indústria', icon: Factory },
  {
    value: 'comercio_atacadista',
    label: 'Atacado / Distribuição',
    shortLabel: 'Atacado',
    icon: Warehouse,
  },
  { value: 'comercio_varejista', label: 'Comércio Varejista', shortLabel: 'Varejo', icon: Store },
  {
    value: 'transporte_logistica',
    label: 'Transporte e Logística',
    shortLabel: 'Logística',
    icon: Truck,
  },
  { value: 'agronegocio', label: 'Agronegócio', shortLabel: 'Agro', icon: Sprout },
  { value: 'servicos', label: 'Prestação de Serviços', shortLabel: 'Serviços', icon: Briefcase },
];

const REGIMES: { value: TaxRegime; label: string }[] = [
  { value: 'lucro_real', label: 'Lucro Real (Não Cumulativo)' },
  { value: 'lucro_presumido', label: 'Lucro Presumido' },
  { value: 'simples_nacional', label: 'Simples Nacional' },
];

const UFS = [
  'AC', 'AL', 'AM', 'AP', 'BA', 'CE', 'DF', 'ES', 'GO',
  'MA', 'MG', 'MS', 'MT', 'PA', 'PB', 'PE', 'PI', 'PR',
  'RJ', 'RN', 'RO', 'RR', 'RS', 'SC', 'SE', 'SP', 'TO',
];

const OPERATIONAL_FEATURES: { id: string; title: string; hint: string }[] = [
  {
    id: 'usa_materiais_intermediarios',
    title: 'Consome materiais intermediários / embalagens no processo produtivo',
    hint: 'Ativa guia de crédito de ICMS (DN CAT 01/2001, LC 87/96) e insumos PIS/COFINS (Tema 779 STJ).',
  },
  {
    id: 'opera_interestadual',
    title: 'Realiza operações interestaduais frequentes',
    hint: 'Ativa checagens de alíquotas 4%/7%/12% (Res. SF 13/2012 e 22/1989) e DIFAL.',
  },
  {
    id: 'possui_frete_insumos',
    title: 'Arca com frete (FOB) na compra de insumos ou mercadorias',
    hint: 'Ativa oportunidade de crédito de ICMS e PIS/COFINS sobre CT-es de entrada.',
  },
  {
    id: 'consome_energia_eletrica_producao',
    title: 'Alto consumo de energia elétrica na produção / operação',
    hint: 'Ativa guia de laudo técnico de rateio industrial para crédito de ICMS e PIS/COFINS.',
  },
  {
    id: 'vende_produtos_st_monofasico',
    title: 'Comercializa itens com ICMS-ST ou PIS/COFINS monofásico',
    hint: 'Ativa revisão de segregação monofásica e ressarcimento de ICMS-ST.',
  },
  {
    id: 'exporta_mercadorias',
    title: 'Realiza exportação direta ou equiparada',
    hint: 'Ativa guia de manutenção e monetização de créditos acumulados na exportação.',
  },
];

export const CompanyProfileModal: React.FC<CompanyProfileModalProps> = ({
  open,
  profile,
  xmlSourceDir,
  onChange,
  onClose,
}) => {
  const [detecting, setDetecting] = useState(false);
  const [signals, setSignals] = useState<string[]>([]);
  const [detectErr, setDetectErr] = useState<string | null>(null);

  if (!open) return null;

  const activeSector =
    SECTOR_OPTIONS.find((s) => s.value === profile.ramo_atividade) ?? SECTOR_OPTIONS[0];
  const HeaderIcon = activeSector.icon;

  const toggleFeature = (featureId: string) => {
    const exists = profile.caracteristicas.includes(featureId);
    const next = exists
      ? profile.caracteristicas.filter((f) => f !== featureId)
      : [...profile.caracteristicas, featureId];
    onChange({ ...profile, caracteristicas: next });
  };

  const handleAutoDetect = async () => {
    setDetecting(true);
    setDetectErr(null);
    try {
      const res = await fiscowApi.detectProfileFromXmls(xmlSourceDir || 'fixtures/nfe');
      onChange({
        ...res.profile,
        // preserva regime escolhido pelo auditor caso já tenha ajustado
        regime_tributario: profile.regime_tributario,
      });
      setSignals(res.detected_signals);
    } catch (err) {
      setDetectErr(err instanceof Error ? err.message : 'Não foi possível analisar os XMLs.');
    } finally {
      setDetecting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-brand-background/75 p-4 backdrop-blur-xs">
      <div className="flex max-h-[92vh] w-full max-w-2xl flex-col overflow-hidden rounded-xl border border-brand-border bg-brand-surface shadow-2xl">
        <div className="flex items-center justify-between border-b border-brand-border px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-brand-border bg-brand-background text-brand-primary">
              <HeaderIcon className="h-4 w-4" />
            </span>
            <div>
              <h2 className="text-sm font-bold text-brand-secondary">
                Perfil Fiscal da Empresa Auditada
              </h2>
              <p className="text-[11px] text-brand-muted">
                O programa pode pré-preencher dados objetivos pelos XMLs e você complementa o
                regime e características internas.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1 text-brand-muted hover:bg-brand-background hover:text-brand-text"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-5 text-xs">
          {/* Barra de detecção automática pelos XMLs */}
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-brand-border bg-brand-background p-3">
            <div>
              <div className="font-semibold text-brand-secondary">
                Preenchimento assistido pelos XMLs
              </div>
              <div className="text-[11px] text-brand-muted">
                Extrai Razão Social, CNPJ, UF, operações interestaduais e indícios de ramo
                diretamente das notas fiscais.
              </div>
            </div>
            <button
              type="button"
              onClick={() => void handleAutoDetect()}
              disabled={detecting}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-brand-primary/60 bg-brand-surface px-3 py-1.5 text-xs font-semibold text-brand-primary transition hover:bg-brand-primary hover:text-brand-on-primary disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {detecting ? 'Analisando XMLs...' : 'Detectar pelos XMLs'}
            </button>
          </div>

          {detectErr && (
            <div className="rounded-lg bg-status-excluded-bg px-3 py-2 text-xs text-status-excluded">
              {detectErr}
            </div>
          )}

          {signals.length > 0 && (
            <div className="rounded-xl border border-brand-primary/30 bg-brand-background px-3.5 py-2.5 text-[11px] text-brand-text">
              <div className="mb-1 font-bold text-brand-primary">Detectado nos XMLs:</div>
              <ul className="space-y-0.5 text-brand-muted">
                {signals.map((s, idx) => (
                  <li key={idx}>• {s}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="sm:col-span-2">
              <label className="mb-1 block font-semibold text-brand-muted">Razão Social</label>
              <input
                type="text"
                value={profile.razao_social}
                onChange={(e) => onChange({ ...profile, razao_social: e.target.value })}
                placeholder="Ex.: Indústria Metalúrgica Exemplo Ltda"
                className="w-full rounded-lg border border-brand-border bg-brand-background px-3 py-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block font-semibold text-brand-muted">CNPJ</label>
              <input
                type="text"
                value={profile.cnpj}
                onChange={(e) => onChange({ ...profile, cnpj: e.target.value })}
                placeholder="00.000.000/0001-00"
                className="w-full rounded-lg border border-brand-border bg-brand-background px-3 py-2 font-mono text-xs text-brand-text focus:border-brand-primary focus:outline-none"
              />
            </div>
          </div>

          {/* Seletor visual de Ramo com ícones individuais */}
          <div className="space-y-2">
            <label className="block font-bold text-brand-secondary">Ramo de Atividade</label>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
              {SECTOR_OPTIONS.map((sector) => {
                const IconComp = sector.icon;
                const active = profile.ramo_atividade === sector.value;
                return (
                  <button
                    key={sector.value}
                    type="button"
                    onClick={() => onChange({ ...profile, ramo_atividade: sector.value })}
                    className={`flex items-center gap-2 rounded-xl border px-3 py-2.5 text-left transition ${
                      active
                        ? 'border-brand-primary bg-brand-background text-brand-secondary ring-1 ring-brand-primary/40'
                        : 'border-brand-border bg-brand-surface text-brand-muted hover:bg-brand-background/70 hover:text-brand-text'
                    }`}
                  >
                    <IconComp
                      className={`h-4 w-4 shrink-0 ${
                        active ? 'text-brand-primary' : 'text-brand-muted'
                      }`}
                    />
                    <span className="truncate text-xs font-semibold">{sector.label}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="sm:col-span-2">
              <label className="mb-1 block font-semibold text-brand-muted">Regime Tributário</label>
              <select
                value={profile.regime_tributario}
                onChange={(e) =>
                  onChange({ ...profile, regime_tributario: e.target.value as TaxRegime })
                }
                className="w-full rounded-lg border border-brand-border bg-brand-background px-2.5 py-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
              >
                {REGIMES.map((r) => (
                  <option key={r.value} value={r.value}>
                    {r.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block font-semibold text-brand-muted">UF Sede</label>
              <select
                value={profile.uf_sede}
                onChange={(e) => onChange({ ...profile, uf_sede: e.target.value })}
                className="w-full rounded-lg border border-brand-border bg-brand-background px-2.5 py-2 text-xs text-brand-text focus:border-brand-primary focus:outline-none"
              >
                {UFS.map((uf) => (
                  <option key={uf} value={uf}>
                    {uf}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="space-y-2 pt-1">
            <div className="font-bold text-brand-secondary">
              Características Operacionais (Oportunidades no Dossiê)
            </div>
            <div className="grid grid-cols-1 gap-2">
              {OPERATIONAL_FEATURES.map((feat) => {
                const checked = profile.caracteristicas.includes(feat.id);
                return (
                  <button
                    key={feat.id}
                    type="button"
                    onClick={() => toggleFeature(feat.id)}
                    className={`flex items-start gap-2.5 rounded-xl border p-3 text-left transition ${
                      checked
                        ? 'border-brand-primary bg-brand-background'
                        : 'border-brand-border bg-brand-surface hover:bg-brand-background/60'
                    }`}
                  >
                    {checked ? (
                      <CheckSquare className="mt-0.5 h-4 w-4 shrink-0 text-brand-primary" />
                    ) : (
                      <Square className="mt-0.5 h-4 w-4 shrink-0 text-brand-muted" />
                    )}
                    <div>
                      <div className="font-semibold text-brand-secondary">{feat.title}</div>
                      <div className="mt-0.5 text-[11px] text-brand-muted">{feat.hint}</div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        <div className="flex items-center justify-between border-t border-brand-border bg-brand-background px-5 py-3">
          <span className="text-[11px] text-brand-muted">
            O perfil é salvo junto com o fluxo e refletido no Dossiê executivo.
          </span>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg bg-brand-primary px-4 py-1.5 text-xs font-bold text-brand-on-primary hover:opacity-95"
          >
            Aplicar Perfil
          </button>
        </div>
      </div>
    </div>
  );
};
