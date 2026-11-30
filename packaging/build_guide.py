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
LOGO_PATH = REPO_ROOT / "frontend" / "public" / "brand" / "logo_wordmark.png"

CSS = """
:root { --primary:#4F7A1C; --secondary:#432818; --text:#2B1A10; --muted:#6E5849;
        --border:#E6DEC8; --bg-soft:#FCF9F2; }
* { box-sizing:border-box; }
body { margin:0; background:#fff; color:var(--text);
       font:15px/1.6 "Segoe UI", system-ui, -apple-system, sans-serif; }
main { max-width:860px; margin:0 auto; padding:40px 28px 64px; }
header.cover { text-align:center; padding:24px 0 32px; border-bottom:3px solid var(--primary);
               margin-bottom:24px; }
header.cover img { max-width:300px; height:auto; }
header.cover p { color:var(--muted); margin:8px 0 0; }
h1 { color:var(--secondary); font-size:30px; margin:0 0 8px; }
h2 { color:var(--secondary); font-size:22px; margin:40px 0 12px; padding-bottom:6px;
     border-bottom:1px solid var(--border); break-after:avoid; }
h3 { color:var(--primary); font-size:17px; margin:24px 0 8px; break-after:avoid; }
a { color:var(--primary); }
blockquote { margin:16px 0; padding:10px 16px; background:var(--bg-soft);
             border-left:4px solid var(--primary); border-radius:0 8px 8px 0; }
blockquote p { margin:4px 0; }
table { width:100%; border-collapse:collapse; margin:12px 0 20px; font-size:13.5px;
        break-inside:auto; }
th, td { border:1px solid var(--border); padding:7px 10px; text-align:left; vertical-align:top; }
th { background:var(--bg-soft); color:var(--secondary); }
tr { break-inside:avoid; }
code { font-family:Consolas, "Cascadia Mono", monospace; font-size:13px; background:var(--bg-soft);
       padding:1px 5px; border-radius:4px; }
pre { background:var(--bg-soft); border:1px solid var(--border); border-radius:8px; padding:12px;
      overflow-x:auto; font-size:12px; line-height:1.35; break-inside:avoid; }
pre code { background:none; padding:0; }
hr { border:0; border-top:1px solid var(--border); margin:28px 0; }
img { display:block; max-width:100%; height:auto; margin:12px auto 4px; border:1px solid var(--border);
      border-radius:10px; box-shadow:0 4px 16px -6px rgba(67,40,24,.25); break-inside:avoid; }
p:has(> img) + p > em:only-child { display:block; text-align:center; color:var(--muted);
      font-size:12.5px; margin-top:-4px; }
@page { size:A4; margin:16mm 14mm; }
@media print { main { padding:0; max-width:none; } a { text-decoration:none; } }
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
    logo_html = ""
    if LOGO_PATH.is_file():
        encoded = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
        logo_html = f'<img src="data:image/png;base64,{encoded}" alt="Fiscow" />'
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
<header class="cover">{logo_html}<p>Guia do Usuário · versão {version}</p></header>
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
