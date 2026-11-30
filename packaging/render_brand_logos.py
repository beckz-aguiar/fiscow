"""Gera logo_pequeno.png (ícone) e logo_grande.png (logotipo) a partir da Vaquinha em SVG.

Fonte única do desenho: frontend/src/features/mascot/Vaquinha.tsx, exportada para
frontend/public/brand/*.svg por `node frontend/scripts/export-mascot.mjs`.
Os PNGs saem com fundo transparente; `make_icon.py` (chamado pelo build) gera o .ico e as
imagens do instalador a partir deles.

Uso (ferramenta de manutenção; requer `pip install playwright` e o Microsoft Edge):
    python packaging/render_brand_logos.py
"""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
BRAND_DIR = REPO_ROOT / "frontend" / "public" / "brand"

ICON_HTML = """<html><body style="margin:0;background:transparent">
<img src="{icone}" style="width:1254px;height:1254px;display:block">
</body></html>"""

WORDMARK_HTML = """<html><body style="margin:0;background:transparent">
<div style="display:flex;align-items:flex-end;gap:36px;padding:40px 60px;width:1654px;height:807px;box-sizing:border-box">
  <img src="{sentada}" style="height:700px;display:block">
  <div style="font-family:'Segoe UI Variable Display','Segoe UI',sans-serif;font-weight:800;
              font-size:300px;letter-spacing:-12px;color:#3A2214;line-height:1;padding-bottom:70px">
    fisc<span style="color:#4F7A1C">o</span>w
  </div>
</div></body></html>"""


def render(html: str, out: Path, width: int, height: int) -> None:
    tmp = out.with_suffix(".tmp.html")
    tmp.write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge")
            page = browser.new_page(viewport={"width": width, "height": height})
            page.goto(tmp.resolve().as_uri())
            page.wait_for_timeout(300)
            page.screenshot(path=str(out), omit_background=True)
            browser.close()
    finally:
        tmp.unlink(missing_ok=True)
    print(f"[logo] {out.relative_to(REPO_ROOT)}")


def main() -> None:
    icone = (BRAND_DIR / "vaquinha_icone.svg").resolve().as_uri()
    sentada = (BRAND_DIR / "vaquinha_sentada.svg").resolve().as_uri()
    render(ICON_HTML.format(icone=icone), REPO_ROOT / "logo_pequeno.png", 1254, 1254)
    render(WORDMARK_HTML.format(sentada=sentada), REPO_ROOT / "logo_grande.png", 1774, 887)


if __name__ == "__main__":
    main()
