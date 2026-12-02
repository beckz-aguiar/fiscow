"""Tela de inicialização do aplicativo desktop (Spec 0008, H4).

Uma janela pequena, sem moldura, aparece no instante em que o Fiscow é aberto e some sozinha quando
a interface principal termina de carregar. O conteúdo é HTML autocontido (logo embutido em Base64,
sem rede, sem scripts) e as cores seguem a paleta da marca.
"""

from __future__ import annotations

import base64
import html
from pathlib import Path

#: Tamanho da janela de inicialização (px)
SPLASH_SIZE = (460, 300)


def posicao_central(
    tela: tuple[int, int, int, int] | None, largura: int, altura: int
) -> tuple[int, int] | None:
    """Canto superior esquerdo (px lógicos) que centraliza a janela na tela ``(x, y, larg, alt)``.

    O ``CenterScreen`` do WinForms erra a posição de janelas sem moldura quando a tela usa escala
    (ex.: 125%), e a tela de inicialização aparecia no canto superior esquerdo. Passar ``x``/``y``
    explícitos evita isso. Sem tela conhecida, devolve ``None`` (o sistema decide).
    """
    if tela is None:
        return None
    x, y, w, h = tela
    return x + max(0, (w - largura) // 2), y + max(0, (h - altura) // 2)


def _logo_data_uri(logo_path: Path | None) -> str | None:
    if logo_path is None or not logo_path.is_file():
        return None
    encoded = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


#: Cores da tela de inicialização: tema Grafite e lima (escuro), o padrão do Fiscow
FUNDO_SPLASH = "#18181B"


def splash_html(app_name: str, version: str, logo_path: Path | None) -> str:
    """HTML da tela de inicialização: vaquinha, nome, versão e indicação discreta de carregamento.

    Fundo grafite com a marca em lima (tema Grafite e lima). O nome é texto claro, com o "o" em
    lima, como a folha da logo; ``logo_path`` é o ícone da vaquinha (o logo por extenso tem o
    nome em marrom, que não aparece no grafite).
    """
    logo = _logo_data_uri(logo_path)
    name = html.escape(app_name)
    minusculo = name.lower()
    # "fiscow" → "fisc" + "o" em lima + "w"
    nome_html = (
        f'{minusculo[:4]}<span class="o">{minusculo[4]}</span>{minusculo[5:]}'
        if minusculo == "fiscow"
        else minusculo
    )
    icone = f'<img class="icone" src="{logo}" alt="">' if logo else ""
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>{name}</title>
<style>
  html, body {{ margin: 0; height: 100%; overflow: hidden; user-select: none; cursor: default; }}
  body {{ background: {FUNDO_SPLASH}; color: #FAFAFA;
          font-family: "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif;
          display: flex; flex-direction: column; align-items: center; justify-content: center;
          border: 1px solid #27272A; box-sizing: border-box; }}
  .marca {{ display: flex; align-items: center; gap: 14px; }}
  .icone {{ width: 76px; height: 76px; object-fit: contain; }}
  .wordmark {{ font-size: 52px; font-weight: 800; letter-spacing: -2px; line-height: 1; }}
  .wordmark .o {{ color: #A3E635; }}
  .tagline {{ margin-top: 12px; font-size: 12.5px; color: #A1A1AA; }}
  .bar {{ position: relative; width: 168px; height: 3px; margin-top: 26px; overflow: hidden;
          border-radius: 999px; background: #27272A; }}
  .bar::after {{ content: ""; position: absolute; top: 0; left: -40%; width: 40%; height: 100%;
                 border-radius: 999px; background: #A3E635;
                 animation: carregando 1.1s ease-in-out infinite; }}
  @keyframes carregando {{ to {{ left: 100%; }} }}
  @media (prefers-reduced-motion: reduce) {{
    .bar::after {{ animation: none; left: 0; width: 100%; }}
  }}
  .status {{ margin-top: 10px; font-size: 11.5px; color: #A1A1AA; }}
  .version {{ position: absolute; bottom: 14px; font-size: 11px; color: #71717A;
              letter-spacing: .2px; }}
</style></head>
<body>
  <div class="marca" aria-label="{name}">{icone}<div class="wordmark">{nome_html}</div></div>
  <div class="tagline">Tax Analytics visual e auditável</div>
  <div class="bar" role="progressbar" aria-label="Carregando"></div>
  <div class="status">Preparando o estúdio…</div>
  <div class="version">Versão {html.escape(version)}</div>
</body></html>"""
