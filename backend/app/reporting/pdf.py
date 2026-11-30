"""Dossiê em PDF (Spec 0007, H5): o mesmo HTML impresso pelo Microsoft Edge em modo headless.

O Edge já vem em todo Windows 10/11, então não há dependência nova. Cuidados:

* o HTML é o do próprio Dossiê, regenerado no backend a partir da execução (nunca HTML vindo da
  interface);
* perfil temporário e descartável; resolução de nomes bloqueada (``--host-resolver-rules``), de modo
  que a impressão não consegue acessar a rede nem por engano (o Dossiê é autocontido);
* arquivos temporários apagados ao final.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


class PdfUnavailableError(RuntimeError):
    """Não há navegador compatível para gerar o PDF neste computador."""


def find_browser() -> Path | None:
    candidates = [
        shutil.which("msedge"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        shutil.which("chrome"),
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate)
    return None


def html_to_pdf(html_doc: str, timeout_s: int = 120) -> bytes:
    browser = find_browser()
    if browser is None:
        raise PdfUnavailableError(
            "Microsoft Edge não encontrado. Salve o Dossiê em HTML e use "
            "Imprimir > Salvar como PDF."
        )
    with tempfile.TemporaryDirectory(prefix="fiscow_pdf_") as tmp:
        work = Path(tmp)
        html_path = work / "dossie.html"
        pdf_path = work / "dossie.pdf"
        html_path.write_text(html_doc, encoding="utf-8")
        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--disable-extensions",
            "--disable-background-networking",
            "--host-resolver-rules=MAP * ~NOTFOUND",
            f"--user-data-dir={work / 'perfil'}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
        subprocess.run(
            cmd, check=False, timeout=timeout_s, capture_output=True, creationflags=flags
        )
        # O navegador pode delegar a impressão a um processo filho e voltar antes do arquivo
        last = -1
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if pdf_path.is_file():
                size = pdf_path.stat().st_size
                if size > 0 and size == last:
                    break
                last = size
            time.sleep(0.3)
        if not pdf_path.is_file() or pdf_path.stat().st_size == 0:
            raise PdfUnavailableError("Não foi possível gerar o PDF do Dossiê.")
        data = pdf_path.read_bytes()
    if not data.startswith(b"%PDF-"):
        raise PdfUnavailableError("O arquivo gerado não é um PDF.")
    return data
