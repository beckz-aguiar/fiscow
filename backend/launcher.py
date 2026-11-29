"""Launcher desktop do Fiscow.exe — sobe o servidor local e abre a interface no navegador."""

from __future__ import annotations

import argparse
import socket
import threading
import time
import webbrowser

import uvicorn

from app.main import app


def find_available_port(preferred: int = 8000, max_tries: int = 20) -> int:
    """Encontra a primeira porta local livre a partir da porta preferencial."""
    for port in range(preferred, preferred + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return preferred


def _open_browser_when_ready(url: str, port: int) -> None:
    for _ in range(40):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                webbrowser.open(url)
                return
        time.sleep(0.25)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fiscow — Tax Analytics local e determinístico")
    parser.add_argument("--port", type=int, default=8000, help="Porta inicial (padrão: 8000)")
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Não abrir o navegador automaticamente ao iniciar",
    )
    args = parser.parse_args()

    port = find_available_port(args.port)
    url = f"http://127.0.0.1:{port}"

    print("=" * 64)
    print("  FISCOW v0.1 — Tax Analytics Visual, Auditável e 100% Local")
    print("=" * 64)
    print(f"  Interface disponível em: {url}")
    print("  Motor: Polars + DuckDB (zero caixa-preta e zero IA embarcada)")
    print("  Feche esta janela ou pressione Ctrl+C para encerrar.")
    print("=" * 64)

    if not args.no_browser:
        threading.Thread(target=_open_browser_when_ready, args=(url, port), daemon=True).start()

    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
