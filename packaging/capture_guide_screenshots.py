"""Gera as capturas de tela do Guia do Usuário (docs/img/) com Playwright + Microsoft Edge.

Pré-requisitos (ferramenta de documentação, fora do app):
    pip install playwright          # usa o Edge já instalado, sem baixar navegador
    cd frontend && npm run build
    cd backend && python -m uvicorn app.main:app --host 127.0.0.1 --port 8765

Uso:
    python packaging/capture_guide_screenshots.py docs/img [all|tela|codigos|input|sped|...]
    python packaging/annotate_screenshot.py docs/img/01-tela-principal.png docs/img/01-tela-anotada.png
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

BASE = "http://127.0.0.1:8765"
OUT = Path(sys.argv[1])
MODE = sys.argv[2] if len(sys.argv) > 2 else "all"
OUT.mkdir(parents=True, exist_ok=True)
errors: list[str] = []
#: Tema das capturas: paleta Grafite e lima (claro para o guia; escuro na captura do modo escuro)
TEMA_CLARO = "grafite-lima-claro"
TEMA_ESCURO = "grafite-lima-escuro"


def new_page(browser, dark: bool = False, processo: bool = True) -> Page:
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    # Guia passo a passo já visto, para não cobrir as capturas
    script = "try{localStorage.setItem('fiscow.cow_guide.v1','false');localStorage.setItem('fiscow.tour.v1','visto');"
    script += f"localStorage.setItem('fiscow.color_mode.v1','{TEMA_ESCURO if dark else TEMA_CLARO}');" + "}catch(e){}"
    ctx.add_init_script(script)
    page = ctx.new_page()
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.goto(BASE)
    page.wait_for_selector("text=Executar fluxo")
    # O Fiscow abre na visão Dinheiro; as capturas do canvas usam a visão Processo
    if processo:
        page.get_by_role("radio", name="Processo").click()
        page.wait_for_selector(".react-flow__node")
        page.wait_for_timeout(400)
    return page


#: Pasta neutra para os dados fictícios das capturas: o caminho aparece na tela, então não pode
#: mostrar a pasta do usuário (C:\Users\<nome>\...). Apagada no fim do script.
PASTA_EXEMPLO = Path(Path(__file__).resolve().anchor) / "exemplo_fiscow"


def pasta_exemplo(nome: str) -> Path:
    pasta = PASTA_EXEMPLO / nome
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def dados_ficticios() -> tuple[Path, Path]:
    """CSV e pasta de Parquets fictícios para as capturas do Input (nunca dados reais)."""
    import subprocess

    raiz = pasta_exemplo("input")
    csv = raiz / "vendas_erp.csv"
    csv.write_text(
        """CNPJ;NUM_DOC;CFOP;VL_ITEM;UF
01234567000189;1001;5102;1.500,00;SP
01234567000189;1002;6102;820,50;RJ
01234567000189;1003;5949;90,00;SP
""",
        encoding="cp1252",
    )
    pasta = raiz / "sped_parquet"
    pasta.mkdir(exist_ok=True)
    # Os Parquets são gravados com o Python do backend (Polars), o mesmo que o Fiscow usa para ler
    python_backend = Path(__file__).resolve().parents[1] / "backend" / ".venv" / "Scripts" / "python.exe"
    codigo = """
import sys
import polars as pl
p = sys.argv[1]
pl.DataFrame({"COD_PART": ["P001", "P002"], "NOME": ["CLIENTE EXEMPLO A", "FORNECEDOR EXEMPLO B"]}).write_parquet(p + "/0150.parquet")
pl.DataFrame({"NUM_DOC": ["1001", "1002"], "VL_DOC": [1500.0, 820.5]}).write_parquet(p + "/C100.parquet")
pl.DataFrame({"NUM_DOC": ["1001", "1002", "1002"], "CFOP": ["5102", "6102", "6102"], "VL_ITEM": [1500.0, 500.0, 320.5]}).write_parquet(p + "/C170.parquet")
pl.DataFrame({"CST_ICMS": ["000", "000"], "CFOP": ["5102", "6102"], "VL_OPR": [1500.0, 820.5]}).write_parquet(p + "/C190.parquet")
"""
    subprocess.run([str(python_backend), "-c", codigo, str(pasta)], check=True)
    return csv, pasta


def run_flow(page: Page) -> None:
    page.get_by_role("button", name="Executar fluxo").click()
    page.wait_for_selector("text=Fluxo concluído", timeout=30000)
    page.wait_for_timeout(600)


def shot(page: Page, name: str) -> None:
    path = OUT / f"{name}.png"
    page.screenshot(path=str(path))
    print("saved", path.name)


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)

    if MODE in {"all", "tela"}:
        page = new_page(browser)
        run_flow(page)
        page.get_by_text("Conferência ICMS (YAML)").first.click()
        page.wait_for_timeout(800)
        shot(page, "01-tela-principal")
        page.context.close()

    if MODE in {"all", "codigos"}:
        # Uma experiência só (Spec 0025): nome simples e código oficial em cada coluna
        page = new_page(browser)
        run_flow(page)
        page.get_by_text("Conferência ICMS (YAML)").first.click()
        page.wait_for_timeout(800)
        page.get_by_text("Detalhe técnico").first.click()
        page.wait_for_timeout(300)
        shot(page, "03-nomes-e-codigos")
        page.context.close()

    if MODE in {"all", "input"}:
        csv, pasta = dados_ficticios()
        page = new_page(browser)
        page.get_by_role("button", name="Adicionar ferramenta: Input").click()
        page.wait_for_timeout(600)
        page.get_by_role("radio", name="CSV").click()
        page.get_by_label("Caminho do arquivo ou da pasta CSV").fill(str(csv))
        page.get_by_role("button", name="Conferir", exact=True).click()
        page.wait_for_selector("section[aria-label='Conteúdo do CSV']", timeout=20000)
        page.wait_for_timeout(400)
        shot(page, "37-input-csv")
        page.get_by_role("button", name="Trazer vários de uma vez...").click()
        page.get_by_label("Caminho da pasta com os Parquets").fill(str(pasta))
        page.get_by_role("button", name="Ler pasta").click()
        page.wait_for_selector("text=entrada(s) em", timeout=20000)
        page.wait_for_timeout(400)
        shot(page, "38-varios-de-uma-vez")
        page.context.close()

    if MODE in {"all", "tabela"}:
        page = new_page(browser)
        run_flow(page)
        page.get_by_text("Filtro Vendas Autorizadas").first.click()
        page.wait_for_timeout(800)
        shot(page, "04-funil-e-tabela")
        # "Entender esta linha": clique na linha excluída da nota cancelada
        page.get_by_role("button", name="Excluídos").first.click()
        page.wait_for_timeout(700)
        page.locator("tbody tr").first.click()
        page.get_by_role("tab", name="De onde veio?").click()
        page.wait_for_selector("text=Separado aqui")
        page.wait_for_timeout(500)
        shot(page, "05-de-onde-veio")
        page.context.close()

    if MODE in {"all", "calculo"}:
        page = new_page(browser)
        run_flow(page)
        page.get_by_text("Conferência ICMS (YAML)").first.click()
        page.wait_for_timeout(800)
        rows = page.locator("tbody tr")
        for i in range(rows.count()):
            if "a mais" in rows.nth(i).inner_text().lower() or "a menos" in rows.nth(i).inner_text().lower():
                rows.nth(i).click()
                break
        else:
            rows.nth(1).click()
        page.get_by_role("tab", name="Como foi calculado").click()
        page.wait_for_timeout(500)
        shot(page, "06-entender-o-calculo")
        page.context.close()

    if MODE in {"all", "guias"}:
        page = new_page(browser)
        page.get_by_role("tab", name="Guias SPED").click()
        page.wait_for_selector("text=Como o arquivo se organiza")
        page.wait_for_timeout(500)
        shot(page, "12-guias-visao-geral")
        page.get_by_role("button", name=re.compile("Regras de validação")).click()
        page.wait_for_timeout(1200)
        shot(page, "13-guias-regras")
        # Alíquotas, cobertura e Reforma ficam na aba Regras tributárias
        page.get_by_role("tab", name="Regras tributárias").click()
        page.wait_for_selector("text=O que o Fiscow confere")
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / "32-regras-cobertura.png"), full_page=True)
        print("saved 32-regras-cobertura.png")
        page.get_by_role("button", name=re.compile("Alíquotas e conferências")).click()
        page.wait_for_timeout(1200)
        shot(page, "14-guias-aliquotas")
        page.context.close()

    if MODE in {"all", "reforma"}:
        page = new_page(browser)
        page.get_by_role("tab", name="Regras tributárias").click()
        page.wait_for_selector("text=O que o Fiscow confere")
        page.get_by_role("button", name=re.compile("Reforma Tributária")).click()
        page.wait_for_selector("text=Linha do tempo")
        page.wait_for_timeout(500)
        shot(page, "27-guias-reforma")
        page.context.close()

    if MODE in {"all", "rota"}:
        page = new_page(browser)
        run_flow(page)
        page.get_by_role("button", name="Menu").click()
        page.get_by_role("button", name=re.compile("Data Lake")).click()
        page.get_by_role("button", name="Ver rota de tratamento").first.click()
        page.wait_for_selector("section[aria-label^='Rota de tratamento']")
        page.wait_for_timeout(500)
        shot(page, "15-rota-de-tratamento")
        page.context.close()

    if MODE in {"all", "vaquinha"}:
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        ctx.add_init_script(
            "try{localStorage.setItem('fiscow.cow_guide.v1','true');localStorage.setItem('fiscow.tour.v1','visto');"
            f"localStorage.setItem('fiscow.color_mode.v1','{TEMA_CLARO}');}}catch(e){{}}"
        )
        page = ctx.new_page()
        page.goto(BASE)
        page.wait_for_selector("text=Executar fluxo")
        page.wait_for_timeout(600)
        # Ao passar o mouse, o balão "Precisa de ajuda?" aparece
        page.get_by_role("button", name=re.compile("Vaquinha Guia")).hover()
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / "16-vaquinha-sentada.png"), clip={"x": 1090, "y": 640, "width": 350, "height": 260})
        page.get_by_role("button", name=re.compile("Vaquinha Guia")).click()
        page.wait_for_timeout(900)
        shot(page, "17-vaquinha-ajuda")
        ctx.close()

    if MODE in {"all", "versoes"}:
        page = new_page(browser)
        page.get_by_role("tab", name="Guias SPED").click()
        page.get_by_role("button", name=re.compile("Versões e atualizações")).click()
        page.get_by_role("button", name="Verificar atualizações").click()
        page.wait_for_selector("text=em dia", timeout=60000)
        page.wait_for_timeout(500)
        shot(page, "18-guias-versoes")
        page.get_by_role("combobox").first.select_option("ecf")
        page.get_by_role("button", name=re.compile("Visão geral")).click()
        page.wait_for_timeout(800)
        shot(page, "19-guias-ecf")
        page.context.close()

    if MODE in {"all", "dossie"}:
        page = new_page(browser)
        run_flow(page)
        page.get_by_role("button", name="Dossiê", exact=True).click()
        page.wait_for_selector("iframe[title='Prévia do Dossiê Fiscal']")
        page.wait_for_timeout(1500)
        frame = page.frame_locator("iframe[title='Prévia do Dossiê Fiscal']")
        frame.locator("text=Resultado das conferências").scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        shot(page, "20-dossie-graficos")
        page.context.close()

    if MODE in {"all", "atalhos"}:
        page = new_page(browser)
        node = page.locator(".react-flow__node").nth(1)
        node.hover()
        page.wait_for_timeout(300)
        box = node.bounding_box()
        page.screenshot(
            path=str(OUT / "21-excluir-caixa.png"),
            clip={"x": box["x"] - 40, "y": box["y"] - 40, "width": box["width"] + 80, "height": box["height"] + 70},
        )
        page.context.close()

    if MODE in {"all", "abas"}:
        page = new_page(browser)
        run_flow(page)
        page.get_by_role("button", name="Novo fluxo").click()
        page.get_by_label("Nome do fluxo atual").fill("Conferência PIS e COFINS")
        page.get_by_role("button", name="Adicionar ferramenta: Filtro").click()
        page.wait_for_timeout(500)
        shot(page, "22-varios-fluxos")
        page.context.close()

    if MODE in {"all", "banco"}:
        import sqlite3

        db_path = pasta_exemplo("banco") / "erp_exemplo.db"
        db_path.unlink(missing_ok=True)
        with sqlite3.connect(db_path) as conn:  # dados fictícios, só para a captura
            conn.execute("CREATE TABLE notas_emitidas (numero INTEGER, cfop TEXT, valor REAL)")
            conn.executemany(
                "INSERT INTO notas_emitidas VALUES (?, ?, ?)",
                [(1001, "5102", 1500.0), (1002, "6102", 820.5), (1003, "5949", 90.0)],
            )
        page = new_page(browser)
        page.locator(".react-flow__node").first.click()
        page.get_by_role("radio", name="Banco de dados").click()
        page.get_by_label("Caminho do arquivo do banco SQLite").fill(str(db_path))
        page.get_by_role("button", name="Conectar").click()
        page.wait_for_selector("text=Conectado a")
        page.wait_for_timeout(400)
        shot(page, "23-banco-de-dados")
        page.context.close()

    if MODE in {"all", "ferramentas"}:
        # Barra Ferramentas com uma busca em andamento (recorte da barra)
        page = new_page(browser)
        barra = page.get_by_role("complementary", name="Ferramentas")
        page.get_by_placeholder("Buscar ferramenta...").fill("rank")
        page.wait_for_timeout(300)
        page.get_by_placeholder("Buscar ferramenta...").fill("")
        page.get_by_role("button", name="Adicionar ferramenta: Ranking").hover()
        page.wait_for_timeout(300)
        box = barra.bounding_box()
        page.screenshot(
            path=str(OUT / "25-barra-ferramentas.png"),
            clip={"x": box["x"], "y": box["y"], "width": box["width"], "height": min(box["height"], 760)},
        )
        print("saved 25-barra-ferramentas.png")

        # Painel padrão: Ranking ligado ao Filtro, colunas carregadas e rascunho não aplicado
        run_flow(page)
        antes = set(page.eval_on_selector_all(".react-flow__node", "els => els.map(e => e.dataset.id)"))
        page.get_by_role("button", name="Adicionar ferramenta: Ranking").click()
        page.wait_for_timeout(300)
        novo = [i for i in page.eval_on_selector_all(".react-flow__node", "els => els.map(e => e.dataset.id)") if i not in antes][0]
        alvo = page.locator(f'.react-flow__node[data-id="{novo}"]')
        canvas = page.locator(".react-flow").bounding_box()
        nb = alvo.bounding_box()
        page.mouse.move(nb["x"] + 30, nb["y"] + 12)
        page.mouse.down()
        page.mouse.move(canvas["x"] + 560, canvas["y"] + 120, steps=10)
        page.mouse.up()
        a = page.locator('.react-flow__node[data-id="filtro_vendas_autorizadas"] .react-flow__handle.source').bounding_box()
        b = alvo.locator(".react-flow__handle.target").bounding_box()
        page.mouse.move(a["x"] + 4, a["y"] + 4)
        page.mouse.down()
        page.mouse.move(b["x"] + 4, b["y"] + 4, steps=12)
        page.mouse.up()
        alvo.click(position={"x": 60, "y": 30})
        page.get_by_role("button", name="Carregar colunas").click()
        page.wait_for_selector("text=Lidas agora das etapas anteriores", timeout=30000)
        page.get_by_label("Coluna de classificação").select_option("v_prod")
        page.wait_for_timeout(400)
        shot(page, "26-painel-ferramenta")
        page.context.close()

    if MODE in {"all", "conteudo"}:
        page = new_page(browser)
        run_flow(page)
        page.get_by_role("button", name="Dossiê", exact=True).click()
        page.wait_for_selector("iframe[title='Prévia do Dossiê Fiscal']")
        page.get_by_role("button", name="Conteúdo").click()
        page.wait_for_timeout(500)
        shot(page, "24-dossie-conteudo")
        page.context.close()

    if MODE in {"all", "sped"}:
        page = new_page(browser)
        page.get_by_role("button", name="Menu").click()
        page.get_by_role("button", name="Explorador SPED (árvore)").click()
        page.wait_for_selector("text=Notas fiscais de mercadorias")
        page.wait_for_timeout(500)
        shot(page, "07-explorador-sped-mapa")
        page.get_by_role("searchbox", name="Buscar no arquivo SPED").fill("000104")
        page.keyboard.press("Enter")
        page.wait_for_selector("article[aria-label=\"Ficha do registro C100\"]")
        page.wait_for_timeout(600)
        shot(page, "08-explorador-sped-arvore-ficha")
        page.context.close()

    if MODE in {"all", "trilhas"}:
        page = new_page(browser)
        page.get_by_role("button", name="Menu").click()
        page.get_by_role("button", name="Trilhas prontas...").click()
        page.wait_for_selector("text=Explorar meu SPED")
        page.wait_for_timeout(300)
        shot(page, "09-trilhas-prontas")
        page.context.close()

    if MODE in {"all", "privacidade"}:
        page = new_page(browser)
        run_flow(page)
        page.get_by_role("button", name="Dados locais").click()
        page.wait_for_timeout(300)
        shot(page, "10-privacidade")
        page.context.close()

    if MODE in {"all", "escuro"}:
        page = new_page(browser, dark=True)
        run_flow(page)
        page.get_by_text("Conferência ICMS (YAML)").first.click()
        page.wait_for_timeout(800)
        shot(page, "11-modo-escuro")
        page.context.close()

    if MODE in {"all", "dinheiro"}:
        # Visão Dinheiro com o exemplo (notas + SPED): perguntas, gráfico, Comparar, zoom e conciliação
        page = new_page(browser, processo=False)
        page.wait_for_selector("text=Para onde vai cada real")
        page.get_by_role("button", name=re.compile("Usar o exemplo")).click()
        # As perguntas só aparecem se a empresa do exemplo ainda não tem respostas salvas
        # (backend/empresas/12345678000195.json); sem elas, o gráfico abre direto.
        try:
            page.wait_for_selector("text=Gerar o gráfico", timeout=8000)
            page.wait_for_timeout(400)
            shot(page, "29-raiox-perguntas")
            page.get_by_role("radio", name="Lucro Real").check()
            page.get_by_role("button", name="Gerar o gráfico").click()
        except Exception:
            print("aviso: 29-raiox-perguntas não capturada (empresa do exemplo já tem respostas salvas)")
        page.wait_for_selector("svg[role=group]", timeout=30000)
        page.wait_for_timeout(900)
        page.screenshot(path=str(OUT / "28-raiox-dinheiro.png"), full_page=True)
        print("saved 28-raiox-dinheiro.png")
        for _ in range(3):
            page.get_by_role("button", name="Aumentar o zoom").click()
        page.wait_for_timeout(500)
        shot(page, "31-raiox-zoom")
        page.get_by_role("button", name=re.compile("Ajustar")).first.click()
        page.get_by_role("radio", name="Comparar").click()
        page.wait_for_timeout(900)
        page.screenshot(path=str(OUT / "30-raiox-comparar.png"), full_page=True)
        print("saved 30-raiox-comparar.png")
        page.get_by_role("tab", name="Conciliação XML × SPED").click()
        page.wait_for_timeout(800)
        notas = page.get_by_role("list", name="Notas conciliadas").get_by_role("button")
        notas.filter(has_text="1002").first.click()
        page.wait_for_timeout(800)
        page.screenshot(path=str(OUT / "35-conciliacao-xml-sped.png"), full_page=True)
        print("saved 35-conciliacao-xml-sped.png")
        page.context.close()

    if MODE in {"all", "cadastros"}:
        # ATENÇÃO: esvazia a base local de Cadastros SPED para usar o exemplo fictício
        page = new_page(browser, processo=False)
        page.on("dialog", lambda d: d.accept())
        page.get_by_role("tab", name="Cadastros SPED").click()
        page.wait_for_timeout(800)
        if page.get_by_role("button", name="Arquivos na base").count():
            page.get_by_role("button", name="Arquivos na base").click()
            page.get_by_role("button", name="Esvaziar a base").click()
            page.wait_for_timeout(600)
        page.get_by_role("button", name="Experimentar com o exemplo").click()
        page.wait_for_selector("text=Competências por", timeout=15000)
        page.get_by_role("tab", name="Produtos").click()
        page.wait_for_timeout(600)
        page.screenshot(path=str(OUT / "33-cadastros-sped.png"), full_page=True)
        print("saved 33-cadastros-sped.png")
        page.get_by_role("row", name="Abrir o histórico de CAIXA DE PAPELAO").first.click()
        page.wait_for_selector("text=Histórico por competência", timeout=10000)
        page.wait_for_timeout(500)
        shot(page, "34-cadastros-historico")
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        page.get_by_role("button", name="Enviar para o Data Lake").first.click()
        dialogo = page.get_by_role("dialog", name="Enviar para o Data Lake")
        dialogo.get_by_role("button", name="Enviar para o Data Lake").click()
        page.wait_for_selector("text=Consultas prontas no Data Lake", timeout=20000)
        page.wait_for_timeout(400)
        shot(page, "36-cadastros-data-lake")
        page.context.close()

    browser.close()

import shutil  # noqa: E402

shutil.rmtree(PASTA_EXEMPLO, ignore_errors=True)

print("ERROS:", *errors, sep="\n  ") if errors else print("sem erros de console")
