import React, { useMemo, useState } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Building2,
  ChevronRight,
  Database,
  EyeOff,
  Search,
  X,
} from 'lucide-react';
import { searchGlossary } from '../../content/glossary';

interface GuideTopic {
  id: string;
  title: string;
  summary: string;
  steps: string[];
  tip?: string;
  action?: { label: string; kind: 'profile' | 'lake' };
}

const GUIDE_TOPICS: GuideTopic[] = [
  {
    id: 'sped',
    title: 'Entender um arquivo SPED',
    summary: 'Veja o SPED Fiscal como uma árvore: blocos, notas, itens e resumos.',
    steps: [
      'Abra "Menu → Explorador SPED (árvore)". Ele começa com um arquivo de exemplo fictício.',
      'No topo, o Mapa do arquivo resume cada bloco em uma frase ("7 notas fiscais, 2 de entrada e 5 de saída").',
      'Clique num bloco ou expanda a árvore: cada nota (C100) mostra seus itens (C170) e resumos (C190).',
      'Selecione uma linha para ver a Ficha: cada campo com nome, explicação e valor já formatado.',
      'Registros com ⚠ têm problema de estrutura (item sem nota, resumo que não soma o total, contagem errada).',
    ],
    tip: 'O exemplo tem 3 problemas plantados de propósito. Tente achar todos!',
  },
  {
    id: 'nomes-e-codigos',
    title: 'Nomes simples e códigos oficiais',
    summary: 'O Fiscow mostra o nome simples e, ao lado, o código que o Fisco usa.',
    steps: [
      'Na tabela de dados, cada coluna tem o nome simples ("Valor do ICMS") e, embaixo, o código oficial (V_ICMS).',
      'No painel de cada ferramenta, "Detalhe técnico" mostra o nome técnico e como ela funciona por dentro.',
      'No Explorador SPED, cada campo traz a explicação e o código; "Linha original do arquivo" mostra o registro como está escrito no SPED.',
    ],
  },
  {
    id: 'privacidade',
    title: 'Privacidade e LGPD',
    summary: 'Seus dados ficam neste computador; CPF aparece mascarado.',
    steps: [
      'Nada é enviado para a internet: o Fiscow roda 100% no seu computador.',
      'CPF de pessoa física aparece como ***.456.789-**. Para ver completo, use o selo "Dados locais" no topo.',
      'Pelo mesmo selo você pode apagar os dados de uma análise. Análises com mais de 30 dias são apagadas sozinhas.',
    ],
  },
  {
    id: 'inicio',
    title: 'Primeiros Passos',
    summary: 'Monte e execute sua primeira revisão fiscal em menos de 1 minuto.',
    steps: [
      'O Fiscow já abre com um fluxo didático pronto (5 XMLs de exemplo). Basta clicar em "Executar fluxo" no canto superior direito.',
      'Cada ferramenta mostra quantos registros entraram, quantos passaram (✓) e quantos foram excluídos (✕).',
      'Dê duplo clique em qualquer ferramenta ou clique em "Dados" na barra esquerda para abrir a tabela interativa.',
      'Clique em "Dossiê" no topo para visualizar e salvar o relatório executivo em HTML ou Markdown.',
    ],
    tip: 'Use "Menu → Novo fluxo" quando quiser começar um fluxo em branco do zero.',
  },
  {
    id: 'xmls',
    title: 'Onde Colocar seus Arquivos XML',
    summary: 'Importe notas fiscais do seu computador ou de uma pasta de rede.',
    steps: [
      'Clique sobre a ferramenta "Importar XML NF-e" no canvas para abrir o painel de configuração à direita.',
      'Arraste seus arquivos .xml diretamente para a área pontilhada, clique em "Escolher XMLs" ou use "Abrir Pasta" para apontar uma pasta inteira.',
      'O Fiscow mostra imediatamente quantos arquivos .xml foram encontrados antes mesmo de rodar.',
      'Ao executar, a ingestão verifica automaticamente duplicidade de chaves, notas canceladas, divergência entre cabeçalho e itens e lacunas de numeração.',
    ],
  },
  {
    id: 'caixas',
    title: 'As Ferramentas do Estúdio',
    summary: 'Conheça o papel de cada bloco na barra vertical à esquerda.',
    steps: [
      'Notas: lê arquivos XML de NF-e e gera o check-up de integridade na entrada.',
      'SPED: lê o SPED Fiscal ou o SPED Contribuições e entrega a tabela de um registro (ex.: C170).',
      'Separar: aplica condições visuais e grava todos os descartados na Trilha de Exclusões com o motivo exato.',
      'Conferir: aplica as regras de alíquota (ICMS, PIS, COFINS) com o dispositivo legal; edite-as na aba Regras tributárias.',
      'Resumir: totaliza valores por CFOP, UF, NCM, CST ou situação fiscal sem precisar de código.',
      'Consulta avançada (SQL): consulta somente-leitura em DuckDB sobre a tabela "input" da ferramenta conectada.',
      'Lake: salva o resultado como tabela tratada no Data Lake, com a rota de tratamento ao lado.',
      'Planilha: gera planilha compatível com Excel em Português (separador ; ou ,).',
      'Relatório: monta o Dossiê com a rota de tratamento, as conferências, a memória de cálculo e um glossário.',
      'Nota: adiciona anotações livres diretamente no canvas para documentar premissas.',
    ],
    tip: 'Arraste uma bolinha da borda direita de uma ferramenta até a esquerda da próxima para conectá-las.',
  },
  {
    id: 'atalhos',
    title: 'Atalhos de teclado',
    summary: 'Desfazer, copiar, colar e excluir ferramentas sem tirar a mão do teclado.',
    steps: [
      'Ctrl+Z desfaz a última mudança no fluxo; Ctrl+Y (ou Ctrl+Shift+Z) refaz.',
      'Com uma ferramenta selecionada: Ctrl+C copia, Ctrl+X recorta, Ctrl+V cola e Ctrl+D duplica.',
      'Delete exclui a ferramenta selecionada. Ou passe o mouse na ferramenta e clique no "x" do canto.',
      'Ctrl+S salva o fluxo e Esc tira a seleção.',
      'Com o painel "Entender esta linha" aberto, Ctrl+C copia a linha inteira para colar no Excel.',
    ],
    tip: 'Dentro de campos de texto, os atalhos funcionam no próprio texto, como em qualquer programa.',
  },
  {
    id: 'tabela',
    title: 'Filtros e Interação na Tabela',
    summary: 'Explore, filtre, ordene e redimensione a tabela inferior.',
    steps: [
      'Passe o mouse sobre o título de qualquer coluna e clique no ícone de funil para filtrar por valores específicos (estilo Excel).',
      'Clique no nome da coluna para ordenar crescente, decrescente ou voltar à ordem original.',
      'Arraste a borda direita de qualquer cabeçalho para ajustar a largura da coluna, ou arraste o topo da gaveta para aumentar a altura.',
      'Clique numa linha para destacar e dê duplo clique em qualquer célula para copiar o valor.',
    ],
  },
  {
    id: 'perfil',
    title: 'Perfil da Empresa & Oportunidades',
    summary: 'Personalize o Dossiê com oportunidades fiscais do setor da empresa.',
    steps: [
      'Acesse "Menu → Perfil Fiscal da Empresa" para informar ramo de atividade, regime tributário e características operacionais.',
      'Clique em "Detectar pelos XMLs" para o programa preencher automaticamente Razão Social, CNPJ, UF e sinais encontrados nas notas.',
      'Marque características internas (como consumo de materiais intermediários, energia industrial ou frete sobre compras) para ativar guias práticos e bases legais no Dossiê.',
    ],
    action: { label: 'Abrir Perfil da Empresa', kind: 'profile' },
  },
  {
    id: 'datalake',
    title: 'Data Lake & Queries Compartilháveis',
    summary: 'Salve tabelas em Parquet e compartilhe consultas SQL com sua equipe.',
    steps: [
      'Após executar um fluxo, clique em "Publicar no Lake" na barra da tabela inferior para salvar o resultado como Apache Parquet.',
      'Abra "Menu → Data Lake & Queries" e aponte a "Pasta do Lake" para uma pasta compartilhada da empresa (rede, OneDrive ou SharePoint).',
      'Escreva e salve consultas SQL DuckDB: elas ficam gravadas em queries/*.query.json e aparecem automaticamente para outros auditores com acesso à mesma pasta.',
    ],
    action: { label: 'Abrir Data Lake', kind: 'lake' },
  },
];

interface CowGuideProps {
  enabled: boolean;
  bottomOffsetClass: string;
  onDisable: () => void;
  onOpenProfile: () => void;
  onOpenLake: () => void;
}

/** Estados da Vaquinha Guia (artes oficiais em public/brand, derivadas por packaging/make_icon.py). */
export const VAQUINHA_IMG = {
  aguardando: '/brand/vaquinha_sentada.png',
  ajudando: '/brand/vaquinha_ajudando.png',
} as const;

export const CowGuide: React.FC<CowGuideProps> = ({
  enabled,
  bottomOffsetClass,
  onDisable,
  onOpenProfile,
  onOpenLake,
}) => {
  const [open, setOpen] = useState(false);
  const [standing, setStanding] = useState(false);
  const closeGuide = () => {
    setOpen(false);
    setStanding(false);
  };
  const reducedMotion =
    typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  const [activeTopicId, setActiveTopicId] = useState<string | null>(null);
  const [search, setSearch] = useState('');

  const glossaryHits = useMemo(() => searchGlossary(search, 5), [search]);

  const filteredTopics = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return GUIDE_TOPICS;
    return GUIDE_TOPICS.filter(
      (t) =>
        t.title.toLowerCase().includes(q) ||
        t.summary.toLowerCase().includes(q) ||
        t.steps.some((s) => s.toLowerCase().includes(q)),
    );
  }, [search]);

  if (!enabled) return null;

  const activeIndex = activeTopicId
    ? GUIDE_TOPICS.findIndex((t) => t.id === activeTopicId)
    : -1;
  const activeTopic = activeIndex >= 0 ? GUIDE_TOPICS[activeIndex] : null;

  const goPrev = () => {
    if (activeIndex > 0) setActiveTopicId(GUIDE_TOPICS[activeIndex - 1].id);
  };

  const goNext = () => {
    if (activeIndex >= 0 && activeIndex < GUIDE_TOPICS.length - 1) {
      setActiveTopicId(GUIDE_TOPICS[activeIndex + 1].id);
    }
  };

  return (
    <div className={`fixed right-4 z-40 flex flex-col items-end gap-2.5 ${bottomOffsetClass}`}>
      {/* Caixinha de diálogo navegável */}
      {open && (
        <div className="flex max-h-[min(470px,calc(100vh-11rem))] w-[min(350px,calc(100vw-2rem))] flex-col overflow-hidden rounded-2xl border border-brand-border bg-brand-surface shadow-2xl">
          {/* Topo da caixa */}
          <div className="flex items-center justify-between border-b border-brand-border bg-brand-background px-3.5 py-2.5">
            <div className="flex items-center gap-2">
              <img src="/brand/logo_icon.png" alt="" aria-hidden width={28} height={28} className="h-7 w-7 object-contain" />
              <div>
                <div className="text-xs font-bold text-brand-secondary">Guia do Fiscow</div>
                <div className="text-[10px] text-brand-muted">
                  {activeTopic ? `Tópico ${activeIndex + 1} de ${GUIDE_TOPICS.length}` : 'Ajuda rápida navegável'}
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={closeGuide}
              title="Fechar diálogo"
              className="rounded-md p-1 text-brand-muted hover:bg-brand-surface hover:text-brand-text"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>

          {/* Conteúdo */}
          {!activeTopic ? (
            <div className="flex min-h-0 flex-1 flex-col">
              <div className="border-b border-brand-border px-3 py-2">
                <div className="relative">
                  <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-brand-muted" />
                  <input
                    type="text"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Buscar dúvida ou termo (ex.: CFOP, SPED, filtro)..."
                    className="w-full rounded-lg border border-brand-border bg-brand-background py-1.5 pl-8 pr-3 text-xs text-brand-text placeholder:text-brand-muted focus:border-brand-primary focus:outline-none"
                  />
                </div>
              </div>

              <div className="flex-1 space-y-1.5 overflow-y-auto p-3">
                {glossaryHits.length > 0 && (
                  <div className="space-y-1.5 rounded-xl border border-brand-primary/30 bg-brand-background p-2.5">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-brand-primary">
                      Glossário
                    </div>
                    {glossaryHits.map((entry) => (
                      <div key={entry.id} className="text-[11px] leading-snug">
                        <strong className="text-brand-secondary">{entry.termo}:</strong>{' '}
                        <span className="text-brand-text">{entry.simples}</span>
                      </div>
                    ))}
                  </div>
                )}
                {filteredTopics.length > 0 ? (
                  filteredTopics.map((topic) => (
                    <button
                      key={topic.id}
                      type="button"
                      onClick={() => setActiveTopicId(topic.id)}
                      className="flex w-full items-center justify-between gap-2 rounded-xl border border-brand-border bg-brand-background px-3 py-2 text-left transition hover:border-brand-primary"
                    >
                      <div className="min-w-0">
                        <div className="text-xs font-bold text-brand-secondary">{topic.title}</div>
                        <div className="truncate text-[11px] text-brand-muted">{topic.summary}</div>
                      </div>
                      <ChevronRight className="h-4 w-4 shrink-0 text-brand-primary" />
                    </button>
                  ))
                ) : glossaryHits.length === 0 ? (
                  <p className="p-4 text-center text-xs text-brand-muted">
                    Nenhum tópico encontrado para &ldquo;{search}&rdquo;.
                  </p>
                ) : null}
              </div>
            </div>
          ) : (
            <div className="flex min-h-0 flex-1 flex-col">
              <div className="flex items-center gap-1.5 border-b border-brand-border px-3.5 py-2 text-[11px]">
                <button
                  type="button"
                  onClick={() => setActiveTopicId(null)}
                  className="inline-flex items-center gap-1 font-semibold text-brand-primary hover:underline"
                >
                  <BookOpen className="h-3 w-3" />
                  Índice
                </button>
                <span className="text-brand-muted">/</span>
                <span className="truncate font-semibold text-brand-secondary">
                  {activeTopic.title}
                </span>
              </div>

              <div className="flex-1 space-y-3 overflow-y-auto p-3.5 text-xs">
                <p className="font-medium text-brand-secondary">{activeTopic.summary}</p>
                <ol className="space-y-2 text-[11.5px] leading-relaxed text-brand-text">
                  {activeTopic.steps.map((step, idx) => (
                    <li
                      key={idx}
                      className="flex items-start gap-2 rounded-lg border border-brand-border/80 bg-brand-background px-2.5 py-2"
                    >
                      <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-brand-primary/20 text-[10px] font-bold text-brand-primary">
                        {idx + 1}
                      </span>
                      <span>{step}</span>
                    </li>
                  ))}
                </ol>

                {activeTopic.tip && (
                  <div className="rounded-lg border border-brand-primary/30 bg-brand-background px-3 py-2 text-[11px] text-brand-muted">
                    <strong className="text-brand-primary">Dica:</strong> {activeTopic.tip}
                  </div>
                )}

                {activeTopic.action && (
                  <button
                    type="button"
                    onClick={() => {
                      if (activeTopic.action?.kind === 'profile') onOpenProfile();
                      if (activeTopic.action?.kind === 'lake') onOpenLake();
                      closeGuide();
                    }}
                    className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-brand-primary px-3 py-1.5 text-xs font-bold text-brand-on-primary hover:opacity-95"
                  >
                    {activeTopic.action.kind === 'profile' ? (
                      <Building2 className="h-3.5 w-3.5" />
                    ) : (
                      <Database className="h-3.5 w-3.5" />
                    )}
                    {activeTopic.action.label}
                  </button>
                )}
              </div>

              <div className="flex items-center justify-between border-t border-brand-border bg-brand-background px-3 py-2 text-[11px]">
                <button
                  type="button"
                  onClick={goPrev}
                  disabled={activeIndex <= 0}
                  className="inline-flex items-center gap-1 rounded px-2 py-1 font-semibold text-brand-secondary hover:bg-brand-surface disabled:opacity-35"
                >
                  <ArrowLeft className="h-3 w-3" />
                  Anterior
                </button>
                <button
                  type="button"
                  onClick={goNext}
                  disabled={activeIndex >= GUIDE_TOPICS.length - 1}
                  className="inline-flex items-center gap-1 rounded px-2 py-1 font-semibold text-brand-secondary hover:bg-brand-surface disabled:opacity-35"
                >
                  Próximo
                  <ArrowRight className="h-3 w-3" />
                </button>
              </div>
            </div>
          )}

          {/* Rodapé com opção rápida de desabilitar a vaquinha */}
          <div className="flex items-center justify-between border-t border-brand-border bg-brand-surface px-3.5 py-1.5 text-[10.5px] text-brand-muted">
            <span>Reative quando quiser em Menu</span>
            <button
              type="button"
              onClick={() => {
                closeGuide();
                onDisable();
              }}
              className="inline-flex items-center gap-1 font-semibold text-brand-muted hover:text-status-excluded"
            >
              <EyeOff className="h-3 w-3" />
              Ocultar vaquinha
            </button>
          </div>
        </div>
      )}

      {/* Vaquinha de corpo inteiro: sentada esperando; ao clicar, levanta e abre a ajuda */}
      <button
        type="button"
        onClick={() => {
          if (open) {
            closeGuide();
            return;
          }
          setStanding(true);
          // A ajuda abre logo depois que ela termina de levantar
          window.setTimeout(() => setOpen(true), reducedMotion ? 0 : 260);
        }}
        aria-expanded={open}
        aria-label={open ? 'Fechar o Guia do Fiscow' : 'Vaquinha Guia: clique para tirar dúvidas'}
        className="group relative flex flex-col items-end rounded-2xl focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary/50"
      >
        {!open && (
          /* Balão de fala (Spec 0008, H2): superfície limpa, borda fina, sombra suave no marrom da marca */
          <span
            aria-hidden
            className="pointer-events-none absolute bottom-[74%] right-[70%] origin-bottom-right translate-y-1 scale-95 opacity-0 transition duration-200 ease-out group-hover:translate-y-0 group-hover:scale-100 group-hover:opacity-100 group-focus-visible:translate-y-0 group-focus-visible:scale-100 group-focus-visible:opacity-100 motion-reduce:transition-none"
          >
            <span className="relative flex items-center gap-2 whitespace-nowrap rounded-2xl border border-brand-border bg-brand-surface py-2 pl-2.5 pr-3 text-left sm:gap-2.5 sm:py-2.5 sm:pl-3 sm:pr-4 shadow-[0_10px_28px_-10px_rgba(58,34,20,0.45)]">
              <span className="h-2 w-2 shrink-0 rounded-full bg-brand-primary shadow-[0_0_0_4px_color-mix(in_srgb,var(--brand-primary)_18%,transparent)]" />
              <span>
                <span className="block text-[13px] font-bold leading-tight tracking-tight text-brand-secondary">
                  Precisa de ajuda?
                </span>
                <span className="mt-0.5 block text-[11px] leading-tight text-brand-muted">
                  Clique na vaquinha
                </span>
              </span>
              {/* Ponta do balão, apontando para a vaquinha */}
              <span className="absolute -bottom-[5px] right-5 h-2.5 w-2.5 rotate-45 border-b border-r border-brand-border bg-brand-surface" />
            </span>
          </span>
        )}
        <span
          key={standing ? 'em_pe' : 'sentada'}
          className="block origin-bottom drop-shadow-md motion-safe:animate-[vaquinha-levanta_260ms_ease-out]"
        >
          <img
            src={standing ? VAQUINHA_IMG.ajudando : VAQUINHA_IMG.aguardando}
            alt=""
            aria-hidden
            data-estado={standing ? 'ajudando' : 'aguardando'}
            draggable={false}
            // Proporcional à janela (Spec 0024): entre 48 e 96 px (em pé, um pouco maior)
            className={
              standing
                ? 'h-[clamp(52px,min(11vh,7.5vw),104px)] w-auto select-none'
                : 'h-[clamp(48px,min(10vh,7vw),96px)] w-auto select-none'
            }
          />
        </span>
      </button>
    </div>
  );
};
