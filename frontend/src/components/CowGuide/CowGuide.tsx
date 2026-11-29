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
import { useTheme } from '../../theme/ThemeProvider';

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
    id: 'inicio',
    title: 'Primeiros Passos',
    summary: 'Monte e execute sua primeira revisão fiscal em menos de 1 minuto.',
    steps: [
      'O Fiscow já abre com um fluxo didático pronto (5 XMLs de exemplo). Basta clicar em "Executar fluxo" no canto superior direito.',
      'Cada caixa mostra quantos registros entraram, quantos passaram (✓) e quantos foram excluídos (✕).',
      'Dê duplo clique em qualquer caixa ou clique em "Dados" na barra esquerda para abrir a tabela interativa.',
      'Clique em "Dossiê" no topo para visualizar e salvar o relatório executivo em HTML ou Markdown.',
    ],
    tip: 'Use "Menu → Novo fluxo" quando quiser começar um fluxo em branco do zero.',
  },
  {
    id: 'xmls',
    title: 'Onde Colocar seus Arquivos XML',
    summary: 'Importe notas fiscais do seu computador ou de uma pasta de rede.',
    steps: [
      'Clique sobre a caixa "Importar XML NF-e" no canvas para abrir o painel de configuração à direita.',
      'Arraste seus arquivos .xml diretamente para a área pontilhada, clique em "Escolher XMLs" ou use "Abrir Pasta" para apontar uma pasta inteira.',
      'O Fiscow mostra imediatamente quantos arquivos .xml foram encontrados antes mesmo de rodar.',
      'Ao executar, a ingestão verifica automaticamente duplicidade de chaves, notas canceladas, divergência entre cabeçalho e itens e lacunas de numeração.',
    ],
  },
  {
    id: 'caixas',
    title: 'As 8 Caixas do Estúdio',
    summary: 'Conheça o papel de cada bloco na barra vertical à esquerda.',
    steps: [
      'XML: lê arquivos NF-e e gera o check-up de integridade na entrada.',
      'Filtro: aplica condições visuais e grava todos os descartados na Trilha de Exclusões com o motivo exato.',
      'Regra: aplica pacotes YAML com alíquotas e dispositivos legais (ex.: revisão de ICMS).',
      'Agrupar: totaliza valores por CFOP, UF, NCM, CST ou situação fiscal sem precisar de código.',
      'SQL: executa consultas SQL DuckDB somente-leitura sobre a tabela "input" da caixa conectada.',
      'CSV: gera planilha compatível com Excel em Português (separador ; ou ,).',
      'Dossiê: compila o relatório executivo final com oportunidades e memória de cálculo.',
      'Nota: adiciona anotações livres diretamente no canvas para documentar premissas.',
    ],
    tip: 'Arraste uma bolinha da borda direita de uma caixa até a esquerda da próxima para conectá-las.',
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

export const CowGuide: React.FC<CowGuideProps> = ({
  enabled,
  bottomOffsetClass,
  onDisable,
  onOpenProfile,
  onOpenLake,
}) => {
  const { theme } = useTheme();
  const [open, setOpen] = useState(false);
  const [activeTopicId, setActiveTopicId] = useState<string | null>(null);
  const [search, setSearch] = useState('');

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
        <div className="flex max-h-[470px] w-[350px] flex-col overflow-hidden rounded-2xl border border-brand-border bg-brand-surface shadow-2xl">
          {/* Topo da caixa */}
          <div className="flex items-center justify-between border-b border-brand-border bg-brand-background px-3.5 py-2.5">
            <div className="flex items-center gap-2">
              <img
                src={theme.logoCompactUrl}
                alt="Guia Fiscow"
                className="h-6 w-6 object-contain"
              />
              <div>
                <div className="text-xs font-bold text-brand-secondary">Guia do Fiscow</div>
                <div className="text-[10px] text-brand-muted">
                  {activeTopic ? `Tópico ${activeIndex + 1} de ${GUIDE_TOPICS.length}` : 'Ajuda rápida navegável'}
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={() => setOpen(false)}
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
                    placeholder="Buscar dúvida (ex.: XML, filtro, lake)..."
                    className="w-full rounded-lg border border-brand-border bg-brand-background py-1.5 pl-8 pr-3 text-xs text-brand-text placeholder:text-brand-muted focus:border-brand-primary focus:outline-none"
                  />
                </div>
              </div>

              <div className="flex-1 space-y-1.5 overflow-y-auto p-3">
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
                ) : (
                  <p className="p-4 text-center text-xs text-brand-muted">
                    Nenhum tópico encontrado para &ldquo;{search}&rdquo;.
                  </p>
                )}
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
                      setOpen(false);
                    }}
                    className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-brand-primary px-3 py-1.5 text-xs font-bold text-brand-background hover:opacity-95"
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
                setOpen(false);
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

      {/* Botão flutuante da Vaquinha no canto inferior direito */}
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        title="Guia do Fiscow — clique para tirar dúvidas"
        className={`group flex items-center gap-2 rounded-full border bg-brand-surface p-1.5 shadow-xl transition hover:scale-105 ${
          open ? 'border-brand-primary ring-2 ring-brand-primary/30' : 'border-brand-border hover:border-brand-primary'
        }`}
      >
        <img
          src={theme.logoCompactUrl}
          alt="Vaquinha Guia Fiscow"
          className="h-10 w-10 object-contain"
        />
        {!open && (
          <span className="max-w-0 overflow-hidden whitespace-nowrap pr-0 text-xs font-bold text-brand-secondary transition-all duration-200 group-hover:max-w-[110px] group-hover:pr-2.5">
            Precisa de ajuda?
          </span>
        )}
      </button>
    </div>
  );
};
