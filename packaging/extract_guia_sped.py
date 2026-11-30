"""Gera o catálogo de um Guia/Manual oficial do SPED (PDF) em `rules_packs/guias/<sped>.json`.

A extração mora no backend (`app.guias_extract`), porque o botão "Atualizar" da aba Guias SPED
usa o mesmo código dentro do app. Este script é só a linha de comando para manutenção.

Uso:
    python packaging/extract_guia_sped.py <sped> <versao> <url_fonte> <saida.json> <pdf> [<pdf> ...]

    <sped>: efd_icms_ipi | efd_contribuicoes | ecd | ecf | efd_reinf | e_financeira
    Vários PDFs: o catálogo junta todos (e-Financeira publica os leiautes em anexos).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))

from app.domain.guias import GuiaSped  # noqa: E402
from app.guias_extract import extract  # noqa: E402


def main() -> None:
    sped, versao, url, out = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
    pdfs = [Path(p) for p in sys.argv[5:]]
    data = extract(pdfs if len(pdfs) > 1 else pdfs[0], sped, versao, url=url)
    GuiaSped.model_validate(data)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    regs = data["registros"]
    print(
        f"{out.name}: {len(regs)} registros/eventos, {sum(len(r['campos']) for r in regs)} campos, "
        f"{sum(len(r['regras']) for r in regs)} regras executáveis"
    )


if __name__ == "__main__":
    main()
