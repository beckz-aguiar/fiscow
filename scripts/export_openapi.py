"""Exporta o contrato OpenAPI do backend para `frontend/openapi.json` (Spec 0016, B-256).

Os tipos TypeScript do frontend são gerados a partir deste arquivo (`npm run gen:types`), como pede
a Constituição (Art. IV §5). Uso, a partir da pasta backend:

    .venv\\Scripts\\python.exe ..\\scripts\\export_openapi.py          # atualiza o arquivo
    .venv\\Scripts\\python.exe ..\\scripts\\export_openapi.py --check  # falha se estiver defasado

A versão do app é omitida do arquivo para que ele só mude quando o contrato mudar.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "backend"))

from app.main import create_app  # noqa: E402

TARGET = REPO / "frontend" / "openapi.json"


def render() -> str:
    spec = create_app().openapi()
    spec["info"].pop("version", None)
    return json.dumps(spec, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Exporta o OpenAPI do Fiscow.")
    parser.add_argument("--check", action="store_true", help="só confere, sem gravar")
    args = parser.parse_args()
    text = render()
    current = TARGET.read_text(encoding="utf-8") if TARGET.is_file() else ""
    if args.check:
        if current != text:
            print(
                "frontend/openapi.json está defasado. Rode scripts/export_openapi.py e "
                "depois `npm run gen:types` no frontend.",
                file=sys.stderr,
            )
            sys.exit(1)
        print("openapi.json em dia.")
        return
    TARGET.write_text(text, encoding="utf-8", newline="\n")
    print(f"OpenAPI exportado para {TARGET}")


if __name__ == "__main__":
    main()
