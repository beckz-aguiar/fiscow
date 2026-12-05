/**
 * Painel da caixa "Input" (Spec 0024).
 *
 * - `OrigemSwitch`: escolhe de onde vêm os dados (XML, SPED, Parquet, CSV ou banco de dados).
 * - `CsvSourcePanel`: um arquivo .csv ou uma pasta de CSVs, com separador e codificação
 *   (automáticos por padrão) e "Conferir".
 */
import React, { useState } from 'react';
import {
  CheckCircle2,
  Database,
  FileSpreadsheet,
  FileStack,
  FileUp,
  FolderOpen,
  FolderTree,
  Loader2,
} from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { CsvConjunto, NodeDefinition } from '../../types/fiscow';
import { tamanho } from '../parquet/ParquetSource';
import { ORIGENS, type IngestType } from './ingest';

const ICONES: Record<IngestType, React.ReactNode> = {
  ingest_nfe_xml: <FileUp className="h-3.5 w-3.5 shrink-0" aria-hidden />,
  ingest_sped: <FolderTree className="h-3.5 w-3.5 shrink-0" aria-hidden />,
  ingest_parquet: <FileStack className="h-3.5 w-3.5 shrink-0" aria-hidden />,
  ingest_csv: <FileSpreadsheet className="h-3.5 w-3.5 shrink-0" aria-hidden />,
  ingest_database: <Database className="h-3.5 w-3.5 shrink-0" aria-hidden />,
};

export const OrigemSwitch: React.FC<{
  value: IngestType;
  onChange: (next: IngestType) => void;
}> = ({ value, onChange }) => (
  <div className="space-y-1.5">
    <span className="block font-bold text-brand-secondary">De onde vêm os dados?</span>
    <div
      role="radiogroup"
      aria-label="Origem dos dados"
      className="grid grid-cols-3 gap-1 rounded-lg border border-brand-border bg-brand-background p-0.5"
    >
      {ORIGENS.map((o) => (
        <button
          key={o.tipo}
          type="button"
          role="radio"
          aria-checked={value === o.tipo}
          title={o.dica}
          onClick={() => value !== o.tipo && onChange(o.tipo)}
          className={`inline-flex items-center justify-center gap-1 whitespace-nowrap rounded-md px-1.5 py-1.5 text-[11px] font-semibold transition ${
            value === o.tipo
              ? 'bg-brand-surface text-brand-primary shadow-sm'
              : 'text-brand-muted hover:text-brand-secondary'
          }`}
        >
          {ICONES[o.tipo]}
          {o.rotulo}
        </button>
      ))}
    </div>
  </div>
);

const int = (n: number) => n.toLocaleString('pt-BR');

interface PanelProps {
  node: NodeDefinition;
  onChangeConfig: (patch: Record<string, unknown>) => void;
}

export const CsvSourcePanel: React.FC<PanelProps> = ({ node, onChangeConfig }) => {
  const caminho = String(node.config.source_path ?? '');
  const separador = String(node.config.separador ?? 'auto');
  const codificacao = String(node.config.codificacao ?? 'auto');
  const [info, setInfo] = useState<CsvConjunto | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const api = typeof window !== 'undefined' ? window.pywebview?.api : undefined;

  const conferir = async (path = caminho, sep = separador, cod = codificacao) => {
    if (!path.trim()) {
      setError('Informe o caminho de um arquivo .csv ou de uma pasta com CSVs.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setInfo(await fiscowApi.inspectCsv(path.trim(), sep, cod));
    } catch (err) {
      setInfo(null);
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const escolher = async (tipo: 'arquivo' | 'pasta') => {
    try {
      const res = tipo === 'pasta' ? await api?.select_csv_folder?.() : await api?.select_csv_file?.();
      if (res && !res.cancelled && res.path) {
        onChangeConfig({ source_path: res.path });
        void conferir(res.path);
      }
    } catch (err) {
      setError(`Não foi possível abrir o seletor: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const mudar = (patch: Record<string, string>) => {
    onChangeConfig(patch);
    setInfo(null);
  };

  return (
    <div className="space-y-3">
      <p className="text-brand-muted">
        Um arquivo <b>.csv</b> ou uma <b>pasta</b>: todos os CSVs dela (e das subpastas) viram uma tabela só, em ordem
        de nome. A primeira linha traz o nome das colunas. Nada é alterado nos arquivos.
      </p>
      <label className="block">
        <span className="mb-1 block font-bold text-brand-secondary">Arquivo ou pasta</span>
        <input
          type="text"
          value={caminho}
          onChange={(e) => mudar({ source_path: e.target.value })}
          onKeyDown={(e) => e.key === 'Enter' && void conferir()}
          placeholder="C:\dados\vendas.csv"
          aria-label="Caminho do arquivo ou da pasta CSV"
          className="w-full rounded-lg border border-brand-border bg-brand-background px-2.5 py-1.5 font-mono text-[11px] text-brand-text focus:border-brand-primary focus:outline-none"
        />
      </label>
      <div className="grid grid-cols-2 gap-2">
        <label className="block">
          <span className="mb-1 block font-bold text-brand-secondary">Separador</span>
          <select
            value={separador}
            onChange={(e) => mudar({ separador: e.target.value })}
            className="w-full rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-brand-text focus:border-brand-primary focus:outline-none"
          >
            <option value="auto">Automático</option>
            <option value=";">Ponto e vírgula (;)</option>
            <option value=",">Vírgula (,)</option>
            <option value="tab">Tabulação</option>
            <option value="|">Barra (|)</option>
          </select>
        </label>
        <label className="block">
          <span className="mb-1 block font-bold text-brand-secondary">Codificação</span>
          <select
            value={codificacao}
            onChange={(e) => mudar({ codificacao: e.target.value })}
            className="w-full rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-brand-text focus:border-brand-primary focus:outline-none"
          >
            <option value="auto">Automática</option>
            <option value="utf-8">UTF-8</option>
            <option value="latin-1">Latin-1 (Excel)</option>
          </select>
        </label>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {api?.select_csv_file && (
          <button
            type="button"
            onClick={() => void escolher('arquivo')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border px-2.5 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary"
          >
            <FileSpreadsheet className="h-3.5 w-3.5" aria-hidden /> Escolher arquivo
          </button>
        )}
        {api?.select_csv_folder && (
          <button
            type="button"
            onClick={() => void escolher('pasta')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border px-2.5 py-1.5 font-semibold text-brand-secondary hover:border-brand-primary"
          >
            <FolderOpen className="h-3.5 w-3.5" aria-hidden /> Escolher pasta
          </button>
        )}
        <button
          type="button"
          onClick={() => void conferir()}
          disabled={busy}
          className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-2.5 py-1.5 font-semibold text-brand-on-primary hover:opacity-90 disabled:opacity-50"
        >
          {busy ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden />
          ) : (
            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden />
          )}
          Conferir
        </button>
      </div>
      <p className="rounded-lg border border-brand-border bg-brand-background p-2 text-[11px] text-brand-muted">
        Todas as colunas entram como <b>texto</b>, para o CNPJ, o CFOP e o NCM não perderem os zeros do começo. Para
        fazer contas, troque o tipo em <b>Selecionar colunas</b>.
      </p>
      {error && (
        <p role="alert" className="rounded-lg bg-status-excluded-bg p-2 text-status-excluded">
          {error}
        </p>
      )}
      {info && (
        <section aria-label="Conteúdo do CSV" className="space-y-2 rounded-lg border border-brand-border p-2.5">
          <p className="text-brand-text">
            <b>{int(info.linhas)}</b> linha(s) em <b>{int(info.arquivos)}</b> arquivo(s) · {tamanho(info.bytes)} ·{' '}
            {info.colunas.length} coluna(s)
          </p>
          <p className="text-[11px] text-brand-muted">
            Separador: {info.separador} · codificação: {info.codificacao}
          </p>
          <ul className="flex max-h-48 flex-wrap gap-1 overflow-y-auto">
            {info.colunas.map((c) => (
              <li
                key={c}
                className="rounded border border-brand-border bg-brand-background px-1.5 py-0.5 font-mono text-[10.5px]"
              >
                {c}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
};
