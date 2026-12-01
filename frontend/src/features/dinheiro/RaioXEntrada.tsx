/**
 * Subiu, viu (Spec 0017, H1 e H2): arraste as notas, responda no máximo duas perguntas (só na
 * primeira vez por empresa) e veja o caminho do dinheiro. Nada é suposto sem confirmação: as
 * sugestões aparecem marcadas, com o motivo.
 */
import React, { useState } from 'react';
import { FolderOpen, Sparkles, Upload } from 'lucide-react';
import { fiscowApi } from '../../services/api';
import type { AnaliseLote, RaioXResponse, RegimeRaioX } from '../../types/fiscow';

interface Props {
  onPronto: (resultado: RaioXResponse) => void;
}

const REGIMES: { id: RegimeRaioX; rotulo: string; explica: string }[] = [
  {
    id: 'nao_cumulativo',
    rotulo: 'Lucro Real (não cumulativo)',
    explica: 'PIS de 1,65% e COFINS de 7,6%, com direito a crédito nas compras.',
  },
  {
    id: 'cumulativo',
    rotulo: 'Lucro Presumido (cumulativo)',
    explica: 'PIS de 0,65% e COFINS de 3%, sem crédito.',
  },
  {
    id: 'simples',
    rotulo: 'Simples Nacional',
    explica: 'PIS e COFINS são pagos na guia única (DAS), não destacados na nota.',
  },
  {
    id: 'nao_sei',
    rotulo: 'Não sei',
    explica: 'Confiro o que não depende do regime (ICMS, IPI, ST). Dica: pergunte ao seu contador ou veja a última declaração.',
  },
];

export const RaioXEntrada: React.FC<Props> = ({ onPronto }) => {
  const [pasta, setPasta] = useState<string | null>(null);
  const [analise, setAnalise] = useState<AnaliseLote | null>(null);
  const [empresa, setEmpresa] = useState<string>('');
  const [regime, setRegime] = useState<RegimeRaioX | null>(null);
  const [ocupado, setOcupado] = useState<string | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [arrastando, setArrastando] = useState(false);

  const gerar = async (dir: string, cnpj: string, reg: RegimeRaioX, nome = '') => {
    setOcupado('Conferindo as notas e montando o gráfico...');
    try {
      onPronto(await fiscowApi.executarRaioX(dir, cnpj, reg, nome));
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Não foi possível gerar o Raio-X.');
    } finally {
      setOcupado(null);
    }
  };

  const analisar = async (dir: string) => {
    setErro(null);
    setPasta(dir);
    setOcupado('Lendo as notas...');
    try {
      const a = await fiscowApi.analisarLote(dir);
      setAnalise(a);
      const cnpj = a.empresa_sugerida ?? '';
      setEmpresa(cnpj);
      const salvo = a.respostas_salvas?.regime ?? null;
      setRegime(salvo ?? (a.regime_sugerido === 'simples' ? 'simples' : null));
      setOcupado(null);
      if (!a.notas) {
        setErro('Nenhuma nota válida encontrada nesses arquivos.');
        return;
      }
      // Nada a perguntar: vai direto para o gráfico (da segunda vez em diante)
      const reg = salvo ?? (a.regime_sugerido === 'simples' ? 'simples' : null);
      if (a.perguntas.length === 0 && cnpj && reg) {
        const nome = a.empresas.find((e) => e.cnpj === cnpj)?.razao_social ?? '';
        await gerar(dir, cnpj, reg, nome);
      }
    } catch (e) {
      setOcupado(null);
      setErro(e instanceof Error ? e.message : 'Não foi possível ler as notas.');
    }
  };

  const enviar = async (files: FileList | File[]) => {
    const xmls = Array.from(files).filter((f) => f.name.toLowerCase().endsWith('.xml'));
    if (!xmls.length) {
      setErro('Arraste arquivos XML de nota fiscal (NF-e).');
      return;
    }
    setOcupado('Enviando as notas...');
    try {
      const up = await fiscowApi.uploadNfeXmls(xmls);
      await analisar(up.source_dir);
    } catch (e) {
      setOcupado(null);
      setErro(e instanceof Error ? e.message : 'Falha ao enviar as notas.');
    }
  };

  const escolherPasta = async () => {
    const api = window.pywebview?.api;
    if (!api) return;
    const res = await api.select_xml_folder();
    if (!res.cancelled && res.path) await analisar(res.path);
  };

  const perguntaEmpresa = analise?.perguntas.includes('empresa');
  const perguntaRegime = analise?.perguntas.includes('regime');
  const podeGerar = !!pasta && !!empresa && !!regime && !ocupado;

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-4 p-6 text-xs">
      <header>
        <h2 className="text-lg font-extrabold text-brand-secondary">Para onde vai cada real das suas notas?</h2>
        <p className="mt-1 text-sm text-brand-text">
          Arraste as notas fiscais (XML). O Fiscow mostra o valor se dividindo entre a mercadoria e os
          impostos, qual regra foi aplicada em cada um e se a cobrança está certa.
        </p>
      </header>

      {!analise && (
        <div
          role="region"
          aria-label="Área para arrastar as notas fiscais"
          onDragOver={(e) => {
            e.preventDefault();
            setArrastando(true);
          }}
          onDragLeave={() => setArrastando(false)}
          onDrop={(e) => {
            e.preventDefault();
            setArrastando(false);
            void enviar(e.dataTransfer.files);
          }}
          className={`flex flex-col items-center gap-3 rounded-2xl border-2 border-dashed p-10 text-center transition ${
            arrastando ? 'border-brand-primary bg-brand-primary/5' : 'border-brand-border bg-brand-surface'
          }`}
        >
          <Upload className="h-8 w-8 text-brand-primary" aria-hidden />
          <p className="text-sm font-semibold text-brand-secondary">Arraste aqui os XMLs das notas</p>
          <div className="flex flex-wrap justify-center gap-2">
            <label className="cursor-pointer rounded-lg bg-brand-primary px-3 py-1.5 font-bold text-brand-background">
              Escolher arquivos
              <input type="file" accept=".xml" multiple className="sr-only" onChange={(e) => e.target.files && void enviar(e.target.files)} />
            </label>
            {window.pywebview?.api && (
              <button type="button" onClick={() => void escolherPasta()} className="inline-flex items-center gap-1 rounded-lg border border-brand-border px-3 py-1.5 font-semibold text-brand-secondary">
                <FolderOpen className="h-3.5 w-3.5" aria-hidden /> Escolher pasta
              </button>
            )}
            <button type="button" onClick={() => void analisar('fixtures/nfe')} className="inline-flex items-center gap-1 rounded-lg border border-brand-border px-3 py-1.5 font-semibold text-brand-secondary">
              <Sparkles className="h-3.5 w-3.5" aria-hidden /> Usar notas de exemplo
            </button>
          </div>
          <p className="text-[11px] text-brand-muted">As notas ficam só no seu computador.</p>
        </div>
      )}

      {analise && (perguntaEmpresa || perguntaRegime || !regime) && (
        <section aria-label="Perguntas antes de gerar o gráfico" className="space-y-4 rounded-2xl border border-brand-border bg-brand-surface p-5">
          <p className="text-sm text-brand-text">
            Li <b>{analise.notas}</b> nota(s) e <b>{analise.itens}</b> item(ns). Antes de conferir,{' '}
            {perguntaEmpresa && perguntaRegime ? 'duas perguntas' : 'uma pergunta'} sobre a sua empresa (feitas só desta vez):
          </p>

          {perguntaEmpresa && (
            <fieldset className="space-y-2">
              <legend className="font-bold text-brand-secondary">Qual destas empresas é a sua?</legend>
              <p className="text-brand-muted">Isso define o que é imposto das suas vendas e o que é crédito das suas compras.</p>
              {analise.empresas.map((e) => (
                <label key={e.cnpj} className="flex cursor-pointer items-start gap-2 rounded-lg border border-brand-border p-2.5 hover:border-brand-primary/60">
                  <input type="radio" name="empresa" checked={empresa === e.cnpj} onChange={() => setEmpresa(e.cnpj)} className="mt-0.5" />
                  <span>
                    <span className="font-semibold text-brand-secondary">{e.razao_social || e.cnpj}</span>{' '}
                    <span className="text-brand-muted">
                      · {e.cnpj} · emitente em {e.como_emitente}, destinatária em {e.como_destinatario} nota(s)
                    </span>
                    {e.cnpj === analise.empresa_sugerida && (
                      <span className="mt-0.5 block text-brand-primary">★ Sugestão: {analise.motivo_empresa}</span>
                    )}
                  </span>
                </label>
              ))}
            </fieldset>
          )}

          {(perguntaRegime || !regime) && (
            <fieldset className="space-y-2">
              <legend className="font-bold text-brand-secondary">Qual é o regime de tributação da empresa?</legend>
              <p className="text-brand-muted">Ele define as alíquotas de PIS e COFINS usadas na conferência.</p>
              {REGIMES.map((r) => (
                <label key={r.id} className="flex cursor-pointer items-start gap-2 rounded-lg border border-brand-border p-2.5 hover:border-brand-primary/60">
                  <input type="radio" name="regime" checked={regime === r.id} onChange={() => setRegime(r.id)} className="mt-0.5" />
                  <span>
                    <span className="font-semibold text-brand-secondary">{r.rotulo}</span>
                    <span className="block text-brand-muted">{r.explica}</span>
                    {r.id === analise.regime_sugerido && (
                      <span className="mt-0.5 block text-brand-primary">★ Sugestão: {analise.motivo_regime}</span>
                    )}
                  </span>
                </label>
              ))}
            </fieldset>
          )}

          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setAnalise(null)} className="rounded-lg border border-brand-border px-3 py-1.5 font-semibold text-brand-secondary">
              Trocar as notas
            </button>
            <button
              type="button"
              disabled={!podeGerar}
              onClick={() =>
                pasta && regime && void gerar(pasta, empresa, regime, analise.empresas.find((e) => e.cnpj === empresa)?.razao_social ?? '')
              }
              className="rounded-lg bg-brand-primary px-4 py-1.5 font-bold text-brand-background disabled:opacity-40"
            >
              Gerar o gráfico
            </button>
          </div>
        </section>
      )}

      {ocupado && <p role="status" className="text-center text-brand-muted">{ocupado}</p>}
      {erro && <p role="alert" className="rounded-lg bg-status-excluded-bg p-3 text-status-excluded">{erro}</p>}
    </div>
  );
};
