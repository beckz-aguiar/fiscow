/**
 * Registros consolidados nos Cadastros SPED (0.3.8, Spec 0023).
 *
 * Depois de trazer os arquivos, a aba "Registros consolidados" mostra os registros que eles têm
 * (com quantas linhas) para a pessoa escolher quais juntar numa **tabela única**, pronta para o
 * Power BI: coluna Base, valores somados por documento + CFOP + CST + alíquota, sem duplicar.
 */
import React, { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Download,
  Layers,
  Loader2,
  Search,
} from "lucide-react";
import { Term } from "../../components/Glossary/Term";
import { fiscowApi } from "../../services/api";
import type {
  CadastrosResumo,
  Consolidacao,
  ConsolidadoPagina,
  RegistroDisponivel,
} from "../../types/fiscow";
import { cnpj } from "./format";

/** O que cada bloco do SPED traz (para agrupar a lista de registros). */
export const BLOCOS: Record<string, string> = {
  "0": "Bloco 0: abertura e cadastros",
  "1": "Bloco 1: outras informações",
  A: "Bloco A: serviços (ISS)",
  B: "Bloco B: ISS (DF)",
  C: "Bloco C: mercadorias (notas fiscais)",
  D: "Bloco D: transporte e comunicação",
  E: "Bloco E: apuração do ICMS e do IPI",
  F: "Bloco F: demais operações",
  G: "Bloco G: crédito do ativo (CIAP)",
  H: "Bloco H: inventário",
  I: "Bloco I: instituições financeiras",
  K: "Bloco K: produção e estoque",
  M: "Bloco M: apuração de PIS e Cofins",
  P: "Bloco P: contribuição previdenciária (CPRB)",
};

/** Os registros da consulta de referência, sugeridos quando os arquivos os têm. */
export const SUGERIDOS = ["C170", "C190", "C590", "D190", "D590", "G110"];

const numero = (n: number) => n.toLocaleString("pt-BR");

export const EscolhaRegistros: React.FC<{
  resumo: CadastrosResumo;
  onConsolidado: (c: Consolidacao | null) => void;
}> = ({ resumo, onConsolidado }) => {
  const disponiveis = useMemo(
    () => resumo.registros_disponiveis ?? [],
    [resumo.registros_disponiveis],
  );
  const atuais = useMemo(
    () => resumo.consolidacao?.registros ?? [],
    [resumo.consolidacao],
  );
  const [marcados, setMarcados] = useState<string[]>(() =>
    atuais.length
      ? atuais
      : SUGERIDOS.filter((s) => disponiveis.some((d) => d.registro === s)),
  );
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  // Com a tabela pronta, a lista recolhe (a tabela fica à vista); "Mudar a escolha" reabre
  const [aberta, setAberta] = useState(atuais.length === 0);

  // A base mudou (arquivos novos ou removidos): mantém só o que ainda existe
  useEffect(() => {
    setMarcados((m) =>
      m.filter((r) => disponiveis.some((d) => d.registro === r)),
    );
  }, [disponiveis]);

  const porBloco = useMemo(() => {
    const mapa = new Map<string, RegistroDisponivel[]>();
    for (const d of disponiveis)
      mapa.set(d.bloco, [...(mapa.get(d.bloco) ?? []), d]);
    // Movimento primeiro; o bloco 0 (cadastros) por último
    return [...mapa.entries()].sort(([a], [b]) =>
      a === "0" ? 1 : b === "0" ? -1 : a.localeCompare(b),
    );
  }, [disponiveis]);

  const alternar = (r: string) =>
    setMarcados((m) =>
      m.includes(r) ? m.filter((x) => x !== r) : [...m, r].sort(),
    );
  const mudou = marcados.join() !== [...atuais].sort().join();

  const consolidar = async (lista: string[]) => {
    setOcupado(true);
    setErro(null);
    try {
      const c = await fiscowApi.consolidarCadastros(lista);
      onConsolidado(c);
      setAberta(!c);
    } catch (e) {
      setErro(e instanceof Error ? e.message : String(e));
    } finally {
      setOcupado(false);
    }
  };

  if (disponiveis.length === 0) {
    return (
      <p className="rounded-xl border border-brand-border bg-brand-surface p-4 text-center text-brand-muted">
        Os arquivos da base ainda não têm registros lidos. Adicione arquivos
        SPED para ver o que dá para consolidar.
      </p>
    );
  }

  return (
    <section
      aria-labelledby="escolha-registros-titulo"
      className="rounded-xl border border-brand-border bg-brand-surface p-3"
    >
      <div className="flex flex-wrap items-center gap-2">
        <h3
          id="escolha-registros-titulo"
          className="flex items-center gap-1.5 text-sm font-semibold text-brand-secondary"
        >
          <Layers className="h-4 w-4 text-brand-primary" aria-hidden />{" "}
          Registros encontrados nos arquivos
        </h3>
        {!aberta && (
          <span className="text-[11px] text-brand-muted">
            {disponiveis.length} registros com conteúdo · consolidados:{" "}
            <span className="font-mono font-semibold text-brand-text">
              {atuais.join(", ")}
            </span>
          </span>
        )}
        {atuais.length > 0 && (
          <button
            type="button"
            aria-expanded={aberta}
            onClick={() => setAberta((a) => !a)}
            className="ml-auto inline-flex items-center gap-1 rounded-lg border border-brand-border px-2.5 py-1 text-xs font-semibold text-brand-secondary hover:border-brand-primary"
          >
            {aberta ? (
              <ChevronUp className="h-3.5 w-3.5" aria-hidden />
            ) : (
              <ChevronDown className="h-3.5 w-3.5" aria-hidden />
            )}
            {aberta ? "Recolher" : "Mudar a escolha"}
          </button>
        )}
      </div>
      {aberta && (
        <>
          <p className="mt-1 text-[11px] text-brand-muted">
            Marque os <Term id="registro">registros</Term> que quer juntar numa{" "}
            <Term id="tabela_consolidada">tabela única</Term>: cada linha diz de
            que registro veio (coluna Base), os valores são somados por
            documento, CFOP, CST e alíquota, e nada é contado duas vezes. Dá
            para analisar a empresa inteira no Power BI com um arquivo só.
          </p>
          {resumo.arquivos_sem_registros > 0 && (
            <p
              role="note"
              className="mt-2 flex items-start gap-1.5 rounded-lg border border-status-warning/40 bg-status-warning-bg px-2.5 py-1.5 text-status-warning"
            >
              <AlertTriangle
                className="mt-0.5 h-3.5 w-3.5 shrink-0"
                aria-hidden
              />
              <span>
                {resumo.arquivos_sem_registros} arquivo(s) entraram na base numa
                versão anterior do Fiscow, que não guardava os registros.
                Adicione-os de novo: o Fiscow lê os registros sem duplicar os
                cadastros.
              </span>
            </p>
          )}
          <div className="mt-2 grid gap-2 md:grid-cols-2">
            {porBloco.map(([bloco, regs]) => (
              <fieldset
                key={bloco}
                className="rounded-lg border border-brand-border p-2"
              >
                <legend className="px-1 text-[11px] font-semibold text-brand-text">
                  {BLOCOS[bloco] ?? `Bloco ${bloco}`}
                </legend>
                <ul className="space-y-0.5">
                  {regs.map((d) => (
                    <li key={d.registro}>
                      <label className="flex cursor-pointer items-start gap-2 rounded px-1 py-0.5 hover:bg-brand-background">
                        <input
                          type="checkbox"
                          checked={marcados.includes(d.registro)}
                          onChange={() => alternar(d.registro)}
                          className="mt-0.5"
                        />
                        <span className="min-w-0 flex-1">
                          <span className="font-mono font-semibold text-brand-secondary">
                            {d.registro}
                          </span>{" "}
                          <span className="text-brand-text">{d.nome}</span>
                          <span className="block text-[10.5px] text-brand-muted">
                            {numero(d.linhas)}{" "}
                            {d.linhas === 1 ? "linha" : "linhas"} em{" "}
                            {d.arquivos} arquivo(s) ·{" "}
                            {d.escrituracoes.join(" e ")}
                          </span>
                        </span>
                      </label>
                    </li>
                  ))}
                </ul>
              </fieldset>
            ))}
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={ocupado || marcados.length === 0 || !mudou}
              onClick={() => void consolidar(marcados)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-primary px-3 py-1.5 text-xs font-semibold text-brand-on-primary hover:opacity-90 disabled:opacity-40"
            >
              {ocupado ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden />
              ) : (
                <Layers className="h-3.5 w-3.5" aria-hidden />
              )}
              {ocupado
                ? "Consolidando..."
                : marcados.length === 0
                  ? "Marque ao menos um registro"
                  : !mudou
                    ? "A tabela já tem esta escolha"
                    : `Consolidar ${marcados.length} ${marcados.length === 1 ? "registro" : "registros"}`}
            </button>
            {marcados.length > 0 && (
              <span className="font-mono text-[11px] text-brand-muted">
                {marcados.join(", ")}
              </span>
            )}
            {atuais.length > 0 && (
              <button
                type="button"
                disabled={ocupado}
                onClick={() => void consolidar([])}
                className="ml-auto rounded-lg border border-brand-border px-2.5 py-1.5 text-xs font-semibold text-brand-secondary hover:border-status-excluded hover:text-status-excluded"
              >
                Desfazer consolidação
              </button>
            )}
            {erro && (
              <span role="alert" className="text-status-excluded">
                {erro}
              </span>
            )}
          </div>
        </>
      )}
    </section>
  );
};

/* ------------------------------------------------------------------------------------------ */
/* A tabela consolidada                                                                        */
/* ------------------------------------------------------------------------------------------ */

const POR_PAGINA = 100;

function formatar(valor: unknown, tipo: string, nome: string): string {
  if (valor === null || valor === undefined || valor === "") return "—";
  if (nome === "CNPJ" || nome === "CNPJ_Participante")
    return cnpj(String(valor));
  if (tipo === "dinheiro") {
    const n = Number(valor);
    return Number.isFinite(n)
      ? n.toLocaleString("pt-BR", {
          minimumFractionDigits: 2,
          maximumFractionDigits: 2,
        })
      : String(valor);
  }
  if (tipo === "decimal" || tipo === "percentual") {
    const n = Number(valor);
    return Number.isFinite(n)
      ? n.toLocaleString("pt-BR", { maximumFractionDigits: 6 })
      : String(valor);
  }
  if (tipo === "data" && /^\d{4}-\d{2}-\d{2}$/.test(String(valor))) {
    const [a, m, d] = String(valor).split("-");
    return `${d}/${m}/${a}`;
  }
  return String(valor);
}

const ResumoConsolidacao: React.FC<{ c: Consolidacao }> = ({ c }) => (
  <div
    role="status"
    className="flex items-start gap-2 rounded-lg border border-status-approved/40 bg-brand-surface px-3 py-2 text-[11px]"
  >
    <CheckCircle2
      className="mt-0.5 h-4 w-4 shrink-0 text-status-approved"
      aria-hidden
    />
    <div className="min-w-0">
      <p className="font-semibold text-brand-secondary">
        {numero(c.linhas_origem)} linhas do SPED viraram {numero(c.linhas)}{" "}
        linhas na tabela consolidada ({c.registros.join(", ")}).
      </p>
      <ul className="mt-0.5 flex flex-wrap gap-x-3 text-brand-muted">
        {c.bases.map((b) => (
          <li key={b.registro}>
            <span className="font-mono font-semibold text-brand-text">
              {b.registro}
            </span>
            : {numero(b.linhas_origem)} → {numero(b.linhas)}
            {b.duplicadas > 0 &&
              ` (${numero(b.duplicadas)} da EFD-Contribuições já estavam na EFD ICMS/IPI)`}
          </li>
        ))}
      </ul>
      <p className="mt-0.5 text-brand-muted">
        Valores do cabeçalho da nota (C100, C500, D100...) entram só na 1ª linha
        de cada documento. Novos arquivos refazem a tabela sozinhos.
      </p>
    </div>
  </div>
);

export const ConsolidadoView: React.FC<{
  consolidacao: Consolidacao;
  revelar: boolean;
}> = ({ consolidacao, revelar }) => {
  const [base, setBase] = useState("");
  const [busca, setBusca] = useState("");
  const [buscaAplicada, setBuscaAplicada] = useState("");
  const [pagina, setPagina] = useState(0);
  const [dados, setDados] = useState<ConsolidadoPagina | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  useEffect(() => {
    const t = setTimeout(() => setBuscaAplicada(busca), 250);
    return () => clearTimeout(t);
  }, [busca]);
  useEffect(() => setPagina(0), [base, buscaAplicada, consolidacao]);
  useEffect(() => {
    if (base && !consolidacao.registros.includes(base)) setBase("");
  }, [base, consolidacao]);

  useEffect(() => {
    let cancelado = false;
    setDados(null);
    fiscowApi
      .listarConsolidado(
        buscaAplicada,
        base,
        pagina * POR_PAGINA,
        POR_PAGINA,
        revelar,
      )
      .then((p) => !cancelado && setDados(p))
      .catch(
        (e: unknown) =>
          !cancelado && setAviso(e instanceof Error ? e.message : String(e)),
      );
    return () => {
      cancelado = true;
    };
  }, [buscaAplicada, base, pagina, revelar, consolidacao]);

  const exportar = async () => {
    try {
      const csv = await fiscowApi.exportarConsolidadoCsv(revelar);
      const nome = "sped_consolidado.csv";
      const desktop = window.pywebview?.api;
      if (desktop) {
        const r = await desktop.save_text_file(nome, csv, "csv");
        if (r.saved) setAviso(`Planilha salva em ${r.path}.`);
        return;
      }
      const url = URL.createObjectURL(
        new Blob([csv], { type: "text/csv;charset=utf-8" }),
      );
      const a = document.createElement("a");
      a.href = url;
      a.download = nome;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setAviso(e instanceof Error ? e.message : String(e));
    }
  };

  const total = dados?.total ?? 0;
  return (
    <div className="space-y-2">
      <ResumoConsolidacao c={consolidacao} />
      <div className="flex flex-wrap items-center gap-2">
        <label className="inline-flex items-center gap-1 text-brand-text">
          Base
          <select
            value={base}
            onChange={(e) => setBase(e.target.value)}
            className="rounded-lg border border-brand-border bg-brand-background px-2 py-1.5 text-xs"
          >
            <option value="">Todas</option>
            {consolidacao.bases.map((b) => (
              <option key={b.registro} value={b.registro}>
                {b.registro} · {b.nome}
              </option>
            ))}
          </select>
        </label>
        <label className="relative">
          <span className="sr-only">Buscar na tabela consolidada</span>
          <Search
            className="pointer-events-none absolute left-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-brand-muted"
            aria-hidden
          />
          <input
            value={busca}
            onChange={(e) => setBusca(e.target.value)}
            placeholder="Item, participante, CFOP, nota..."
            className="w-64 rounded-lg border border-brand-border bg-brand-background py-1.5 pl-7 pr-2 text-xs"
          />
        </label>
        <span className="ml-auto text-brand-muted">
          {numero(total)} {total === 1 ? "linha" : "linhas"}
        </span>
        <button
          type="button"
          onClick={() => void exportar()}
          className="inline-flex items-center gap-1 rounded-lg border border-brand-border px-2.5 py-1.5 text-xs font-semibold text-brand-secondary hover:border-brand-primary"
        >
          <Download className="h-3.5 w-3.5" aria-hidden /> Exportar CSV
        </button>
      </div>
      {aviso && (
        <p role="status" className="text-[11px] text-brand-muted">
          {aviso}
        </p>
      )}
      <div className="overflow-x-auto rounded-xl border border-brand-border bg-brand-surface">
        <table className="w-full border-collapse text-left">
          <caption className="sr-only">
            Tabela consolidada: os registros escolhidos de todos os arquivos
            vigentes, uma Base por registro
          </caption>
          <thead>
            <tr className="text-[10.5px] text-brand-muted">
              {dados?.colunas.map((c) => (
                <th
                  key={c.nome}
                  scope="col"
                  title={`${c.titulo} — coluna ${c.nome}`}
                  className="whitespace-nowrap border-b border-brand-border px-2 py-2 font-semibold"
                >
                  <span className="font-mono">{c.nome}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {dados?.itens.map((l, i) => (
              <tr key={i} className="hover:bg-brand-background">
                {dados.colunas.map((c) => (
                  <td
                    key={c.nome}
                    className={`whitespace-nowrap border-b border-brand-border px-2 py-1 ${
                      c.tipo === "dinheiro" ||
                      c.tipo === "decimal" ||
                      c.tipo === "percentual" ||
                      c.tipo === "inteiro"
                        ? "text-right tabular-nums"
                        : ""
                    } ${c.nome.includes("CHV_") ? "font-mono text-[10.5px]" : ""}`}
                  >
                    {formatar(l[c.nome], c.tipo, c.nome)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {dados && dados.itens.length === 0 && (
          <p className="p-4 text-center text-brand-muted">
            Nenhuma linha com essa busca.
          </p>
        )}
        {!dados && (
          <p className="p-4 text-center text-brand-muted">Carregando...</p>
        )}
      </div>
      {total > POR_PAGINA && (
        <div className="flex items-center justify-end gap-2 text-brand-muted">
          <button
            type="button"
            disabled={pagina === 0}
            onClick={() => setPagina((p) => p - 1)}
            className="rounded border border-brand-border px-2 py-1 disabled:opacity-40"
          >
            Anterior
          </button>
          Página {pagina + 1} de {Math.ceil(total / POR_PAGINA)}
          <button
            type="button"
            disabled={(pagina + 1) * POR_PAGINA >= total}
            onClick={() => setPagina((p) => p + 1)}
            className="rounded border border-brand-border px-2 py-1 disabled:opacity-40"
          >
            Próxima
          </button>
        </div>
      )}
    </div>
  );
};

/** A aba inteira: a escolha dos registros em cima e a tabela consolidada embaixo. */
export const RegistrosView: React.FC<{
  resumo: CadastrosResumo;
  revelar: boolean;
  onConsolidado: (c: Consolidacao | null) => void;
}> = ({ resumo, revelar, onConsolidado }) => (
  <div className="space-y-3">
    <EscolhaRegistros
      key={(resumo.registros_disponiveis ?? []).map((d) => d.registro).join()}
      resumo={resumo}
      onConsolidado={onConsolidado}
    />
    {resumo.consolidacao && (
      <ConsolidadoView consolidacao={resumo.consolidacao} revelar={revelar} />
    )}
  </div>
);
