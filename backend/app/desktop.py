"""Aplicativo Desktop Nativo do Fiscow (FastAPI local + janela WebView2 via pywebview)."""

from __future__ import annotations

import argparse
import logging
import os
import shutil
import socket
import sys
import threading
import time
import urllib.request
import uuid
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from app import __version__
from app.config import (
    FRONTEND_DIST_DIR,
    REPO_ROOT,
    RUNS_DIR,
    UPLOADS_DIR,
    ensure_uploads_dir,
    load_raw_brand_config,
    user_data_dir,
)

PREFERRED_PORT = 47615
APP_VERSION = __version__
log = logging.getLogger("fiscow.desktop")


def _setup_logging(data_dir: Path) -> Path:
    logs_dir = data_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "fiscow.log"
    handler = RotatingFileHandler(log_file, maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)

    # Em executável sem console (--noconsole), stdout/stderr podem ser None.
    if sys.stdout is None:
        sys.stdout = Path(os.devnull).open("w", encoding="utf-8")  # noqa: SIM115
    if sys.stderr is None:
        sys.stderr = Path(os.devnull).open("w", encoding="utf-8")  # noqa: SIM115
    return log_file


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def choose_port(preferred: int = PREFERRED_PORT) -> int:
    """Usa sempre a porta preferida (preservando localStorage da janela) ou sorteia livre."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind(("127.0.0.1", preferred))
        except OSError:
            return _free_port()
    return preferred


def _wait_until_ready(url: str, server_thread: threading.Thread, timeout: float = 25.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not server_thread.is_alive():
            raise RuntimeError("O servidor interno do Fiscow encerrou durante a inicialização.")
        try:
            with urllib.request.urlopen(f"{url}/api/health", timeout=1) as res:  # noqa: S310
                if res.status == 200:
                    return
        except OSError:
            time.sleep(0.12)
    raise RuntimeError(f"O servidor interno não respondeu em {timeout:.0f} segundos.")


def _error_box(title: str, message: str) -> None:
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, message, title, 0x10)
    else:
        print(f"[{title}] {message}", file=sys.stderr)


#: Filtros dos diálogos nativos. O pywebview só aceita "Descrição (*.ext;*.ext2)" com letras,
#: números e espaços na descrição: hífen ou parênteses extras fazem o diálogo falhar em silêncio.
FILE_FILTERS: dict[str, tuple[str, ...]] = {
    "xml": ("Notas fiscais em XML (*.xml)",),
    "html": ("Dossiê HTML (*.html)",),
    "md": ("Dossiê Markdown (*.md)",),
    "pdf": ("Dossiê PDF (*.pdf)",),
    "csv": ("Planilha CSV (*.csv)",),
    "json": ("Fluxo Fiscow (*.fiscow.json;*.json)",),
    "sqlite": ("Banco SQLite (*.db;*.sqlite;*.sqlite3)",),
    "sped": ("Arquivos SPED (*.txt)",),
    "parquet": ("Arquivos Parquet (*.parquet)",),
    "query": ("Consulta Data Lake (*.query.json;*.json)",),
    "todos": ("Todos os arquivos (*.*)",),
}


class DesktopApi:
    """Ponte nativa segura exposta ao frontend em window.pywebview.api."""

    def __init__(self) -> None:
        from app.desktop_fechamento import ControleFechamento

        self._window: Any = None
        #: Confirmação ao fechar com alterações não salvas
        self.fechamento = ControleFechamento()

    def attach_window(self, window: Any) -> None:
        self._window = window

    def definir_alteracoes_pendentes(self, valor: bool) -> dict[str, bool]:
        """A interface avisa se há fluxos com alterações não salvas."""
        self.fechamento.definir_alteracoes(bool(valor))
        return {"ok": True}

    def confirmacao_aberta(self) -> dict[str, bool]:
        """A interface mostrou a caixa "Fechar sem salvar?"."""
        self.fechamento.confirmacao_aberta()
        return {"ok": True}

    def fechar_sem_salvar(self) -> dict[str, bool]:
        """O usuário confirmou: fecha o Fiscow mesmo com alterações não salvas."""
        self.fechamento.liberar()
        if self._window is not None:
            self._window.destroy()
        return {"ok": True}

    def get_app_info(self) -> dict[str, Any]:
        cfg = load_raw_brand_config()
        return {
            "desktop": True,
            "appName": cfg.get("appName", "Fiscow"),
            "version": APP_VERSION,
        }

    def select_xml_folder(self) -> dict[str, Any]:
        """Abre o seletor nativo de pastas do Windows para apontar XMLs de NF-e."""
        if self._window is None:
            return {"cancelled": True}
        import webview

        result = self._window.create_file_dialog(webview.FileDialog.FOLDER)
        if not result:
            return {"cancelled": True}
        folder = str(result[0])
        xml_count = len(list(Path(folder).glob("*.xml")))
        return {"cancelled": False, "path": folder, "xml_count": xml_count}

    def select_xml_files(self) -> dict[str, Any]:
        """Seleciona múltiplos arquivos XML no Windows e copia para um lote local gerenciado."""
        if self._window is None:
            return {"cancelled": True}
        import webview

        result = self._window.create_file_dialog(
            webview.FileDialog.OPEN,
            allow_multiple=True,
            file_types=FILE_FILTERS["xml"],
        )
        if not result:
            return {"cancelled": True}

        batch_id = f"lote_{uuid.uuid4().hex[:10]}"
        batch_dir = ensure_uploads_dir() / batch_id
        batch_dir.mkdir(parents=True, exist_ok=True)

        saved: list[str] = []
        for idx, src_str in enumerate(result, start=1):
            src = Path(src_str)
            if not src.is_file() or src.suffix.lower() != ".xml":
                continue
            target = batch_dir / src.name
            if target.exists():
                target = batch_dir / f"{idx:03d}_{src.name}"
            shutil.copy2(src, target)
            saved.append(target.name)

        if not saved:
            return {"cancelled": True, "error": "Nenhum arquivo .xml válido selecionado."}

        return {
            "cancelled": False,
            "batch_id": batch_id,
            "source_dir": f"uploads/{batch_id}",
            "files_count": len(saved),
            "files": sorted(saved, key=str.lower),
        }

    def select_sped_files(self) -> dict[str, Any]:
        """Escolhe vários arquivos SPED para os Cadastros (0.3.1). Só devolve os caminhos: os
        arquivos são lidos no lugar, sem cópia."""
        if self._window is None:
            return {"cancelled": True}
        import webview

        result = self._window.create_file_dialog(
            webview.FileDialog.OPEN,
            allow_multiple=True,
            file_types=(*FILE_FILTERS["sped"], *FILE_FILTERS["todos"]),
        )
        if not result:
            return {"cancelled": True}
        return {"cancelled": False, "paths": [str(p) for p in result]}

    def select_sped_folder(self) -> dict[str, Any]:
        """Escolhe uma pasta com arquivos SPED (lida com as subpastas) para os Cadastros."""
        if self._window is None:
            return {"cancelled": True}
        import webview

        result = self._window.create_file_dialog(webview.FileDialog.FOLDER)
        if not result:
            return {"cancelled": True}
        folder = Path(str(result[0]))
        total = sum(1 for p in folder.rglob("*.txt") if p.is_file())
        return {"cancelled": False, "path": str(folder), "txt_count": total}

    def select_parquet_files(self, multiplos: bool = True) -> dict[str, Any]:
        """Escolhe um ou vários arquivos Parquet (Spec 0024). Lidos no lugar, sem cópia."""
        if self._window is None:
            return {"cancelled": True}
        import webview

        result = self._window.create_file_dialog(
            webview.FileDialog.OPEN,
            allow_multiple=bool(multiplos),
            file_types=(*FILE_FILTERS["parquet"], *FILE_FILTERS["todos"]),
        )
        if not result:
            return {"cancelled": True}
        return {"cancelled": False, "paths": [str(p) for p in result]}

    def select_parquet_folder(self) -> dict[str, Any]:
        """Escolhe uma pasta com arquivos Parquet (Spec 0024)."""
        if self._window is None:
            return {"cancelled": True}
        import webview

        result = self._window.create_file_dialog(webview.FileDialog.FOLDER)
        if not result:
            return {"cancelled": True}
        return {"cancelled": False, "path": str(result[0])}

    def select_csv_file(self) -> dict[str, Any]:
        """Escolhe um arquivo CSV de entrada (Spec 0024). Lido no lugar, sem cópia."""
        if self._window is None:
            return {"cancelled": True}
        import webview

        result = self._window.create_file_dialog(
            webview.FileDialog.OPEN,
            allow_multiple=False,
            file_types=(*FILE_FILTERS["csv"], *FILE_FILTERS["todos"]),
        )
        if not result:
            return {"cancelled": True}
        return {"cancelled": False, "path": str(result[0])}

    def select_csv_folder(self) -> dict[str, Any]:
        """Escolhe uma pasta com arquivos CSV (Spec 0024)."""
        return self.select_parquet_folder()

    def select_database_file(self) -> dict[str, Any]:
        """Escolhe um arquivo de banco SQLite com o diálogo nativo (Spec 0008, H8)."""
        if self._window is None:
            return {"cancelled": True}
        import webview

        result = self._window.create_file_dialog(
            webview.FileDialog.OPEN,
            allow_multiple=False,
            file_types=(*FILE_FILTERS["sqlite"], *FILE_FILTERS["todos"]),
        )
        if not result:
            return {"cancelled": True}
        return {"cancelled": False, "path": str(result[0])}

    def save_text_file(
        self,
        default_filename: str,
        content: str,
        kind: str = "json",
    ) -> dict[str, Any]:
        """Salva Dossiê HTML/MD ou fluxo JSON usando o diálogo nativo do Windows."""
        if self._window is None:
            return {"saved": False}
        import webview

        result = self._window.create_file_dialog(
            webview.FileDialog.SAVE,
            save_filename=default_filename,
            file_types=FILE_FILTERS.get(kind, FILE_FILTERS["todos"]),
        )
        if not result:
            return {"saved": False}
        target_path = Path(result[0] if isinstance(result, (list, tuple)) else str(result))
        target_path.write_text(content, encoding="utf-8")
        return {"saved": True, "path": str(target_path)}

    def save_binary_file(
        self, default_filename: str, base64_content: str, kind: str = "pdf"
    ) -> dict[str, Any]:
        """Salva um arquivo binário (Dossiê em PDF) com o diálogo nativo do Windows."""
        if self._window is None:
            return {"saved": False}
        import base64

        import webview

        data = base64.b64decode(base64_content, validate=True)
        if kind == "pdf" and not data.startswith(b"%PDF-"):
            return {"saved": False}
        result = self._window.create_file_dialog(
            webview.FileDialog.SAVE,
            save_filename=default_filename,
            file_types=FILE_FILTERS.get(kind, FILE_FILTERS["todos"]),
        )
        if not result:
            return {"saved": False}
        target_path = Path(result[0] if isinstance(result, (list, tuple)) else str(result))
        target_path.write_bytes(data)
        return {"saved": True, "path": str(target_path)}

    def open_flow_file(self) -> dict[str, Any]:
        """Abre um arquivo de fluxo JSON salvo localmente."""
        if self._window is None:
            return {"cancelled": True}
        import webview

        result = self._window.create_file_dialog(
            webview.FileDialog.OPEN,
            allow_multiple=False,
            file_types=FILE_FILTERS["json"],
        )
        if not result:
            return {"cancelled": True}
        target_path = Path(str(result[0]))
        return {
            "cancelled": False,
            "path": str(target_path),
            "content": target_path.read_text(encoding="utf-8"),
        }


def run_desktop(port_override: int | None = None, headless: bool = False) -> None:
    """Inicia servidor FastAPI em thread + janela nativa pywebview (ou modo headless para teste)."""
    data_dir = user_data_dir()
    _setup_logging(data_dir)
    cfg = load_raw_brand_config()
    app_name = str(cfg.get("appName", "Fiscow"))

    port = choose_port(port_override or PREFERRED_PORT)
    url = f"http://127.0.0.1:{port}"

    if headless:
        # Modo usado para testes automatizados de fumaça do executável
        try:
            server, server_thread = _start_server(port, url)
        except Exception as exc:  # noqa: BLE001
            log.exception("Falha ao inicializar servidor interno.")
            _error_box(app_name, f"Não foi possível iniciar o {app_name}:\n\n{exc}")
            return
        try:
            while server_thread.is_alive():
                time.sleep(0.2)
        except KeyboardInterrupt:
            server.should_exit = True
        return

    import webview

    from app.desktop_splash import FUNDO_SPLASH, SPLASH_SIZE, posicao_central, splash_html

    def _tela_principal() -> tuple[int, int, int, int] | None:
        try:
            tela = webview.screens[0]
            return (tela.x, tela.y, tela.width, tela.height)
        except Exception:  # noqa: BLE001 - sem tela conhecida, o sistema posiciona
            return None

    tela = _tela_principal()
    pos_splash = posicao_central(tela, *SPLASH_SIZE)
    pos_janela = posicao_central(tela, 1380, 860)

    # 1. Tela de inicialização: aparece já, enquanto o restante carrega (Spec 0008, H4)
    splash = webview.create_window(
        title=app_name,
        html=splash_html(app_name, APP_VERSION, _splash_logo()),
        width=SPLASH_SIZE[0],
        height=SPLASH_SIZE[1],
        x=pos_splash[0] if pos_splash else None,
        y=pos_splash[1] if pos_splash else None,
        frameless=True,
        resizable=False,
        on_top=True,
        background_color=FUNDO_SPLASH,
    )
    assert splash is not None
    api = DesktopApi()
    running: dict[str, Any] = {}

    def _boot() -> None:
        """Sobe o servidor e abre a janela principal escondida; ao carregar, a splash fecha."""
        try:
            server, server_thread = _start_server(port, url)
        except Exception as exc:  # noqa: BLE001
            log.exception("Falha ao inicializar servidor interno.")
            _error_box(app_name, f"Não foi possível iniciar o {app_name}:\n\n{exc}")
            splash.destroy()
            return
        running.update(server=server, thread=server_thread)
        window = webview.create_window(
            title=f"{app_name} {APP_VERSION}",
            url=url,
            js_api=api,
            width=1380,
            height=860,
            x=pos_janela[0] if pos_janela else None,
            y=pos_janela[1] if pos_janela else None,
            min_size=(1060, 680),
            background_color="#09090B",
            text_select=True,
            hidden=True,
        )
        assert window is not None
        api.attach_window(window)
        shown = threading.Event()

        from app.desktop_fechamento import MENSAGEM_NATIVA

        def _ao_fechar() -> bool:
            """Com alterações não salvas, pergunta antes de fechar (False cancela o fechamento)."""
            decisao = api.fechamento.ao_fechar()
            log.info("Pedido para fechar a janela: %s.", decisao)
            if decisao == "fechar":
                return True
            if decisao == "perguntar_nativo":
                if window.create_confirmation_dialog(app_name, MENSAGEM_NATIVA):
                    api.fechamento.liberar()
                    return True
                return False
            if decisao == "perguntar_interface":
                # run_js espera a interface: fora da thread da janela, para não travar o fechamento
                threading.Thread(
                    target=lambda: window.run_js(
                        "window.dispatchEvent(new CustomEvent('fiscow:pedido-fechar'))"
                    ),
                    daemon=True,
                    name="fiscow-pedido-fechar",
                ).start()
            return False

        window.events.closing += _ao_fechar

        def _reveal() -> None:
            if shown.is_set():
                return
            shown.set()
            window.show()
            # A splash (sempre por cima) cobre a primeira pintura da janela e sai em seguida
            _temporizador(0.7, splash.destroy)

        # A interface avisa pela API local quando o estúdio está pronto; a splash fica até lá.
        from app.ui_ready import UI_READY

        def _wait_ui() -> None:
            if UI_READY.wait(timeout=30.0):
                log.info("Interface pronta: a janela principal substitui a splash.")
                _reveal()

        threading.Thread(target=_wait_ui, daemon=True, name="fiscow-ui-ready").start()

        def _fallback() -> None:
            # Garantia: se o aviso não vier (ex.: erro na interface), mostra a janela mesmo assim
            log.info("Página principal carregada; aguardando o aviso da interface.")
            _temporizador(8.0, _reveal_fallback)

        def _reveal_fallback() -> None:
            if not shown.is_set():
                log.warning("Aviso da interface não chegou: exibindo a janela pela garantia.")
            _reveal()

        window.events.loaded += _fallback
        _temporizador(30.0, _reveal)

    storage_dir = data_dir / "webview_profile"
    storage_dir.mkdir(parents=True, exist_ok=True)
    try:
        webview.start(
            _boot,
            gui="edgechromium",
            private_mode=False,
            storage_path=str(storage_dir),
        )
    finally:
        server = running.get("server")
        if server is not None:
            server.should_exit = True
            running["thread"].join(timeout=3.0)


def _temporizador(segundos: float, funcao: Any) -> None:
    """Agenda uma tarefa da abertura sem prender o processo: fechada a janela, o Fiscow sai na hora
    (antes, um temporizador de 30 s mantinha o processo vivo depois de fechar)."""
    t = threading.Timer(segundos, funcao)
    t.daemon = True
    t.start()


def _splash_logo() -> Path | None:
    for candidate in (
        FRONTEND_DIST_DIR / "brand" / "logo_icon.png",
        REPO_ROOT / "frontend" / "public" / "brand" / "logo_icon.png",
    ):
        if candidate.is_file():
            return candidate
    return None


def _apply_retention() -> None:
    """Política de retenção (Constituição Art. II §4); roda enquanto a splash está na tela."""
    from app.engine.retention import purge_expired_data, retention_days_from_env

    try:
        purge = purge_expired_data(RUNS_DIR, UPLOADS_DIR, retention_days_from_env())
        if purge.runs_removed or purge.uploads_removed:
            # Apenas contagens: logs nunca recebem conteúdo fiscal (Constituição Art. II §5)
            log.info(
                "Retenção: %d execução(ões) e %d lote(s) antigos removidos.",
                purge.runs_removed,
                purge.uploads_removed,
            )
    except OSError:
        log.warning("Não foi possível aplicar a política de retenção nesta inicialização.")


def _start_server(port: int, url: str) -> tuple[Any, threading.Thread]:
    """Importa a aplicação (parte pesada), sobe o uvicorn numa thread e espera responder."""
    _apply_retention()
    import uvicorn

    from app.main import app

    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        access_log=False,
    )
    server = uvicorn.Server(config)
    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()
    _wait_until_ready(url, server_thread)
    return server, server_thread


def main() -> None:
    parser = argparse.ArgumentParser(description="Fiscow Desktop — Tax Analytics local")
    parser.add_argument("--port", type=int, default=None, help="Porta fixa opcional")
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Sobe apenas o servidor sem abrir a janela nativa (uso em testes)",
    )
    args = parser.parse_args()
    run_desktop(port_override=args.port, headless=args.headless)


if __name__ == "__main__":
    main()
