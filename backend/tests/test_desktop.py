"""Diálogos nativos do desktop (regressão do botão "Escolher XMLs" da 0.2.0)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

webview_util = pytest.importorskip("webview.util")

from app.desktop import FILE_FILTERS  # noqa: E402
from app.desktop_splash import splash_html  # noqa: E402


@pytest.mark.parametrize("kind", sorted(FILE_FILTERS))
def test_filtros_de_arquivo_sao_aceitos_pelo_pywebview(kind: str) -> None:
    # Um filtro inválido faz o pywebview lançar erro e o diálogo nunca abre
    for file_type in FILE_FILTERS[kind]:
        description, extensions = webview_util.parse_file_type(file_type)
        assert description and extensions.startswith("*")


def test_splash_shows_logo_and_version_without_network(tmp_path: Path) -> None:
    logo = tmp_path / "logo.png"
    logo.write_bytes(b"\x89PNG\r\n\x1a\nfake")
    page = splash_html("Fiscow", "0.2.2", logo)
    assert "Versão 0.2.2" in page
    assert "data:image/png;base64," in page
    assert "http://" not in page and "https://" not in page and "<script" not in page
    # Sem o arquivo do logo, mostra o nome por extenso
    assert "fiscow" in splash_html("Fiscow", "0.2.2", None)


def test_desktop_module_defers_the_heavy_app_import() -> None:
    """A splash só aparece cedo se importar app.desktop não carregar a aplicação inteira."""
    code = "import sys, app.desktop; print('app.main' in sys.modules, 'polars' in sys.modules)"
    out = subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path(__file__).resolve().parent.parent,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert out == "False False"


def test_app_ready_signal_from_the_interface() -> None:
    """A tela de inicialização espera este sinal da interface para mostrar a janela principal."""
    from app.ui_ready import UI_READY
    from tests.conftest import make_client

    UI_READY.clear()
    assert make_client().post("/api/app/ready").json() == {"ok": True}
    assert UI_READY.is_set()
