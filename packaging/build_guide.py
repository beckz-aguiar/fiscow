"""Gera o Guia do Usuário do Fiscow em HTML autocontido e PDF a partir de docs/guia-do-usuario.md.

O PDF é impresso pelo Microsoft Edge em modo headless (disponível em todo Windows 10/11),
sem dependências pesadas de renderização. Uso:

    python packaging/build_guide.py [--version 0.1.0] [--out dist]
"""

from __future__ import annotations

import argparse
import base64
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import markdown
from markdown.extensions.toc import slugify_unicode

REPO_ROOT = Path(__file__).resolve().parent.parent
GUIDE_MD = REPO_ROOT / "docs" / "guia-do-usuario.md"
GUIDE_LOGO_RE = re.compile(r'<p align="center"><img src="img/00-logo\.png"[^>]*/></p>\s*')
IMG_SRC_RE = re.compile(r'src="(img/[A-Za-z0-9_.-]+\.png)"')
LOGO_PATH = REPO_ROOT / "frontend" / "public" / "brand" / "logo_icon.png"
H1_RE = re.compile(r"<h1[^>]*>.*?</h1>\s*", re.DOTALL)
VERSION_P_RE = re.compile(r"<p><strong>Versão do guia:</strong>.*?</p>\s*", re.DOTALL)
H2_NUM_RE = re.compile(r'<h2 id="([^"]+)">(\d+)\. (.*?)</h2>')

# Paleta Grafite e lima (brand.config.json, presets grafite-lima-*). O lima puro (#84CC16/#A3E635)
# só aparece em barras, fundos e no grafite; texto em lima sobre branco usa o tom escuro #4D7C0F.
CSS = """
:root { --grafite:#18181B; --grafite-2:#27272A; --tinta:#18181B; --suave:#52525B; --muted:#71717A;
        --borda:#E4E4E7; --fundo:#FAFAFA; --fundo-2:#F4F4F5; --lima:#84CC16; --lima-claro:#A3E635;
        --lima-texto:#4D7C0F; --lima-bg:#F7FEE7; --lima-borda:#D9F99D; }
* { box-sizing:border-box; }
html { -webkit-print-color-adjust:exact; print-color-adjust:exact; }
body { margin:0; background:#fff; color:var(--tinta);
       font:14.5px/1.65 "Segoe UI Variable Text", "Segoe UI", system-ui, -apple-system, sans-serif; }
main { max-width:880px; margin:0 auto; padding:0 32px 72px; }

/* Capa */
.capa { position:relative; overflow:hidden; background:var(--grafite); color:#FAFAFA;
        padding:96px 56px 56px; margin:0 -32px 40px; min-height:520px;
        display:flex; flex-direction:column; border-radius:0 0 24px 24px; }
.capa::before { content:""; position:absolute; right:-140px; top:-140px; width:460px; height:460px;
                border-radius:50%; background:radial-gradient(circle, rgba(163,230,53,.20), rgba(163,230,53,0) 68%); }
.capa::after { content:""; position:absolute; left:0; right:0; bottom:0; height:8px; background:var(--lima-claro); }
.capa .marca { display:flex; align-items:center; gap:16px; position:relative; }
.capa .marca img { width:72px; height:72px; object-fit:contain; margin:0; border:0; border-radius:16px;
                   box-shadow:none; }
.capa .wordmark { font-size:46px; font-weight:800; letter-spacing:-2px; line-height:1; }
.capa .wordmark .o { color:var(--lima-claro); }
.capa .rotulo { margin-top:auto; position:relative; font-size:12px; font-weight:700; letter-spacing:3px;
                text-transform:uppercase; color:var(--lima-claro); }
.capa h1 { position:relative; margin:10px 0 12px; font-size:52px; line-height:1.05; letter-spacing:-1.5px;
           font-weight:800; color:#FAFAFA; }
.capa .sub { position:relative; max-width:520px; margin:0; font-size:16px; color:#A1A1AA; }
.capa .meta { position:relative; display:flex; gap:10px; flex-wrap:wrap; margin-top:28px; }
.capa .chip { border:1px solid var(--grafite-2); background:rgba(255,255,255,.04); border-radius:999px;
              padding:5px 14px; font-size:12.5px; color:#E4E4E7; }
.capa .chip b { color:var(--lima-claro); font-weight:700; }

/* Títulos */
h2 { display:flex; align-items:center; gap:14px; color:var(--tinta); font-size:25px; line-height:1.2;
     letter-spacing:-.5px; font-weight:800; margin:56px 0 18px; padding-bottom:12px;
     border-bottom:1px solid var(--borda); break-after:avoid; }
h2 .num { flex:none; display:inline-flex; align-items:center; justify-content:center; min-width:44px;
          height:44px; padding:0 8px; border-radius:12px; background:var(--grafite); color:var(--lima-claro);
          font-size:17px; font-weight:800; letter-spacing:0; }
h3 { position:relative; color:var(--tinta); font-size:17.5px; font-weight:700; margin:30px 0 8px;
     padding-left:14px; break-after:avoid; }
h3::before { content:""; position:absolute; left:0; top:.2em; bottom:.2em; width:4px; border-radius:4px;
             background:var(--lima); }
h4 { color:var(--lima-texto); font-size:15px; font-weight:700; margin:22px 0 6px; break-after:avoid; }
p, li { color:var(--tinta); }
strong { font-weight:650; }
a { color:var(--lima-texto); text-decoration:none; border-bottom:1px solid var(--lima-borda); }
ul, ol { padding-left:22px; }
li { margin:3px 0; }
li::marker { color:var(--lima-texto); font-weight:700; }

/* Sumário */
h2#sumário { border:0; margin-bottom:10px; }
h2#sumário + ol { columns:2; column-gap:28px; list-style:none; counter-reset:item; padding:18px 22px;
                  margin:0 0 8px; background:var(--fundo); border:1px solid var(--borda); border-radius:16px; }
h2#sumário + ol li { counter-increment:item; break-inside:avoid; margin:0; padding:6px 0;
                     border-bottom:1px dashed var(--borda); font-size:13.5px; }
h2#sumário + ol li::before { content:counter(item, decimal-leading-zero); display:inline-block; width:30px;
                             color:var(--lima-texto); font-weight:800; font-variant-numeric:tabular-nums; }
h2#sumário + ol a { color:var(--tinta); border:0; }

/* Destaques */
blockquote { margin:18px 0; padding:14px 18px; background:var(--lima-bg); border:1px solid var(--lima-borda);
             border-left:5px solid var(--lima); border-radius:12px; break-inside:avoid; }
blockquote p { margin:5px 0; }

/* Tabelas */
table { width:100%; border-collapse:separate; border-spacing:0; margin:14px 0 22px; font-size:13px;
        border:1px solid var(--borda); border-radius:12px; overflow:hidden; break-inside:auto; }
th, td { padding:8px 12px; text-align:left; vertical-align:top; border-bottom:1px solid var(--borda); }
th { background:var(--grafite); color:#FAFAFA; font-weight:650; font-size:12.5px; letter-spacing:.2px;
     border-bottom:3px solid var(--lima); }
tr:last-child td { border-bottom:0; }
tbody tr:nth-child(even) td { background:var(--fundo); }
tr { break-inside:avoid; }

/* Código */
code { font-family:"Cascadia Mono", Consolas, monospace; font-size:12.5px; background:var(--fundo-2);
       color:var(--tinta); padding:1px 6px; border-radius:6px; border:1px solid var(--borda); }
pre { background:var(--grafite); color:#E4E4E7; border-radius:12px; padding:14px 16px; overflow-x:auto;
      font-size:12px; line-height:1.45; break-inside:avoid; border-left:5px solid var(--lima); }
pre code { background:none; border:0; padding:0; color:inherit; }

hr { border:0; height:1px; background:var(--borda); margin:32px 0; }

/* Imagens e legendas */
img { display:block; max-width:100%; height:auto; margin:16px auto 6px; border:1px solid var(--borda);
      border-radius:14px; box-shadow:0 10px 30px -14px rgba(24,24,27,.35); break-inside:avoid; }
p:has(> img) { break-inside:avoid; }
p:has(> img) + p > em:only-child { display:block; text-align:center; color:var(--muted);
      font-size:12px; margin-top:-2px; }

/* Impressão (PDF): capa ocupa a 1ª página inteira; cada seção começa numa página nova */
@page { size:A4; margin:18mm 16mm 20mm;
        @bottom-left { content:"Fiscow · Guia do Usuário"; font:9pt "Segoe UI", sans-serif; color:#A1A1AA; }
        @bottom-right { content:counter(page); font:700 9pt "Segoe UI", sans-serif; color:#4D7C0F; } }
@page capa { margin:0; @bottom-left { content:none; } @bottom-right { content:none; } }
@media print {
  body { font-size:10.5pt; }
  main { padding:0; max-width:none; }
  .capa { page:capa; margin:0; height:297mm; min-height:0; padding:34mm 22mm 26mm; break-after:page;
          border-radius:0; }
  .capa h1 { font-size:46pt; }
  h2 { break-before:page; margin-top:0; }
  h2#sumário { break-before:auto; }
  img { box-shadow:none; }
}
"""


def read_app_version() -> str:
    for line in (REPO_ROOT / "packaging" / "build.py").read_text(encoding="utf-8").splitlines():
        if line.startswith("APP_VERSION"):
            return line.split("=", 1)[1].strip().strip('"')
    return "0.0.0"


def render_html(version: str) -> str:
    md_text = GUIDE_MD.read_text(encoding="utf-8")
    # O logotipo do topo do Markdown (para o GitHub) já aparece na capa do HTML/PDF
    md_text = GUIDE_LOGO_RE.sub("", md_text, count=1)
    body = markdown.markdown(
        md_text,
        extensions=["tables", "fenced_code", "toc", "sane_lists"],
        extension_configs={"toc": {"slugify": slugify_unicode}},
        output_format="html",
    )
    # Imagens viram data URIs: o HTML/PDF do guia funciona sozinho, sem pasta img/ ao lado
    def _inline(match: re.Match[str]) -> str:
        image_path = GUIDE_MD.parent / match.group(1)
        if not image_path.is_file():
            raise FileNotFoundError(f"Imagem do guia não encontrada: {image_path}")
        encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
        return f'src="data:image/png;base64,{encoded}"'

    body = IMG_SRC_RE.sub(_inline, body)
    # O título e a linha de versão do Markdown viram a capa
    body = H1_RE.sub("", body, count=1)
    body = VERSION_P_RE.sub("", body, count=1)
    body = H2_NUM_RE.sub(
        lambda m: f'<h2 id="{m.group(1)}"><span class="num">{int(m.group(2)):02d}</span>'
        f"<span>{m.group(3)}</span></h2>",
        body,
    )
    icone = ""
    if LOGO_PATH.is_file():
        encoded = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
        icone = f'<img src="data:image/png;base64,{encoded}" alt="" />'
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Guia do Usuário: Fiscow {version}</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header class="capa">
  <div class="marca" aria-label="Fiscow">{icone}<div class="wordmark">fisc<span class="o">o</span>w</div></div>
  <div class="rotulo">Guia do Usuário</div>
  <h1>Revisão fiscal visual, passo a passo</h1>
  <p class="sub">Notas fiscais eletrônicas e SPED explicados com clareza, no seu computador e sem
  enviar nada para a internet.</p>
  <div class="meta">
    <span class="chip">Versão <b>{version}</b></span>
    <span class="chip">Windows 10 e 11</span>
    <span class="chip">Nomes simples e códigos oficiais</span>
  </div>
</header>
{body}
</main>
</body>
</html>
"""


def find_edge() -> Path | None:
    candidates = [
        shutil.which("msedge"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate)
    return None


def print_pdf(html_path: Path, pdf_path: Path) -> bool:
    edge = find_edge()
    if edge is None:
        print("[guia] Microsoft Edge não encontrado; PDF não gerado (HTML disponível).")
        return False
    with tempfile.TemporaryDirectory(prefix="fiscow_edge_") as profile_dir:
        cmd = [
            str(edge),
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            f"--user-data-dir={profile_dir}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ]
        if pdf_path.exists():
            pdf_path.unlink()
        subprocess.run(cmd, check=True, timeout=120, capture_output=True)
        # O Edge pode delegar a impressão a um processo filho e retornar antes do arquivo existir.
        last_size = -1
        for _ in range(120):
            if pdf_path.is_file():
                size = pdf_path.stat().st_size
                if size > 0 and size == last_size:
                    break
                last_size = size
            time.sleep(0.5)
    return pdf_path.is_file() and pdf_path.stat().st_size > 0


def build_guide(out_dir: Path, version: str) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    base_name = f"Fiscow-{version}-guia-do-usuario"
    html_path = out_dir / f"{base_name}.html"
    pdf_path = out_dir / f"{base_name}.pdf"
    html_path.write_text(render_html(version), encoding="utf-8")
    print(f"[guia] HTML gerado: {html_path}")
    outputs = {"html": html_path}
    if print_pdf(html_path, pdf_path):
        print(f"[guia] PDF gerado:  {pdf_path}")
        outputs["pdf"] = pdf_path
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default=read_app_version())
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "dist")
    args = parser.parse_args()
    build_guide(args.out, args.version)


if __name__ == "__main__":
    main()
