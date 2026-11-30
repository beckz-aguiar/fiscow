"""Diálogos nativos do desktop (regressão do botão "Escolher XMLs" da 0.2.0)."""

from __future__ import annotations

import pytest

webview_util = pytest.importorskip("webview.util")

from app.desktop import FILE_FILTERS  # noqa: E402


@pytest.mark.parametrize("kind", sorted(FILE_FILTERS))
def test_filtros_de_arquivo_sao_aceitos_pelo_pywebview(kind: str) -> None:
    # Um filtro inválido faz o pywebview lançar erro e o diálogo nunca abre
    for file_type in FILE_FILTERS[kind]:
        description, extensions = webview_util.parse_file_type(file_type)
        assert description and extensions.startswith("*")
