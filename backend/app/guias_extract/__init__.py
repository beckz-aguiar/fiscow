"""Extração do catálogo dos Guias/Manuais oficiais do SPED a partir do PDF (Specs 0004 e 0007).

Cada escrituração publica o leiaute num formato de documento diferente:

* ``efd``    — Guias Práticos da EFD ICMS/IPI e da EFD-Contribuições (tabela "Nº Campo Descrição
  Tipo Tam Dec Obrig" e "Observações" por campo);
* ``cofis``  — Manuais de Orientação do Leiaute da ECD e da ECF (tabela com "Valores Válidos",
  "Obrigatório" e regras nomeadas ``REGRA_*``);
* ``eventos`` — leiautes em XML por evento: e-Financeira (tabela "# Campo Pai Ele Tipo Ocor") e
  EFD-Reinf (lista de eventos do Manual de Orientação do Usuário).

A extração é determinística: o mesmo PDF gera sempre o mesmo JSON (exceto ``extraido_em``).
Nenhuma rede é usada aqui; o download fica em ``app.rules.guias_update``.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.guias_extract import cofis, efd, eventos
from app.guias_extract.pdf import read_lines

#: Formato de documento de cada escrituração
FORMATOS: dict[str, str] = {
    "efd_icms_ipi": "efd",
    "efd_contribuicoes": "efd",
    "ecd": "cofis",
    "ecf": "cofis",
    "e_financeira": "eventos_efin",
    "efd_reinf": "eventos_reinf",
}

Progress = Callable[[int, int], None]


def extract(
    pdf: Path | list[Path],
    sped: str,
    versao: str,
    *,
    documento: str | None = None,
    url: str = "",
    progress: Progress | None = None,
) -> dict[str, Any]:
    """Lê o(s) PDF(s) oficial(is) e devolve o catálogo no formato de ``GuiaSped``.

    Algumas escriturações publicam o leiaute em mais de um anexo (e-Financeira): os PDFs são
    lidos na ordem dada e o catálogo junta todos.
    """
    formato = FORMATOS[sped]
    pdfs = pdf if isinstance(pdf, list) else [pdf]
    lines: list[str] = []
    for n, item in enumerate(pdfs):

        def _sub(done: int, total: int, n: int = n) -> None:
            if progress is not None:
                progress(n * 1000 + int(1000 * done / max(total, 1)), len(pdfs) * 1000)

        lines += read_lines(item, progress=_sub)
    blocos: dict[str, str] = {}
    if formato == "efd":
        registros = efd.extract_registers(lines)
    elif formato == "cofis":
        registros = cofis.extract_registers(lines)
        blocos = cofis.extract_blocks(lines)
    elif formato == "eventos_efin":
        registros = eventos.extract_efin(lines)
    else:
        registros = eventos.extract_reinf(lines)
    registros.sort(key=lambda r: r["codigo"])
    return {
        "sped": sped,
        "formato": "eventos" if formato.startswith("eventos") else "registros",
        "fonte": "Portal SPED — gov.br/sped",
        "url_fonte": url,
        "documento": documento or " + ".join(p.name for p in pdfs),
        "versao_guia": versao,
        "sha256_pdf": " ".join(hashlib.sha256(p.read_bytes()).hexdigest() for p in pdfs),
        "extraido_em": datetime.now(UTC).strftime("%Y-%m-%d"),
        "blocos": blocos,
        "registros": registros,
    }
