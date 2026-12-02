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
    # O nome aparece por extenso, com o "o" em lima (como a folha da logo), mesmo sem o ícone
    sem_logo = splash_html("Fiscow", "0.2.2", None)
    assert 'fisc<span class="o">o</span>w' in sem_logo and "<img" not in sem_logo


def test_splash_usa_a_paleta_grafite_e_lima() -> None:
    """0.3.7: a tela de abertura segue o tema padrão (grafite e lima), não mais o creme e marrom."""
    from app.desktop_splash import FUNDO_SPLASH

    page = splash_html("Fiscow", "0.3.7", None)
    assert FUNDO_SPLASH == "#18181B" and f"background: {FUNDO_SPLASH}" in page
    assert "#A3E635" in page  # barra de carregamento e o "o" em lima
    assert "#F7F4EC" not in page and "#3A2214" not in page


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


def test_splash_centralizada_na_tela() -> None:
    """0.3.1: a tela de inicialização abre no centro do monitor, não no canto superior esquerdo."""
    from app.desktop_splash import posicao_central

    assert posicao_central((0, 0, 1920, 1080), 460, 300) == (730, 390)
    assert posicao_central((1920, 0, 2560, 1440), 460, 300) == (1920 + 1050, 570)
    # janela maior que a tela: encosta no canto, nunca fica com coordenada negativa
    assert posicao_central((0, 0, 1280, 720), 1380, 860) == (0, 0)
    assert posicao_central(None, 460, 300) is None
