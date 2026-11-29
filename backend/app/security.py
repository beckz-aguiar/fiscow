"""Proteções da API local do Fiscow (Spec 0001, H2 · Constituição Art. III §3).

Camadas, todas obrigatórias:

1. **Host** — só `127.0.0.1`/`localhost` são aceitos (bloqueia DNS rebinding).
2. **Origin** — quando o navegador informa uma origem, ela precisa ser local (bloqueia CSRF).
3. **Token de sessão** — gerado aleatoriamente a cada inicialização; toda rota `/api/*` exige o
   cabeçalho `X-Fiscow-Token`, exceto as rotas públicas abaixo. O token é obtido em
   `GET /api/session`, cuja resposta só pode ser lida pela própria origem (sem CORS liberado).
"""

from __future__ import annotations

import os
import secrets
from collections.abc import Awaitable, Callable
from urllib.parse import urlsplit

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp

TOKEN_HEADER = "X-Fiscow-Token"
DEFAULT_ALLOWED_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost"})

#: Rotas que não exigem token (sem dados sensíveis e necessárias antes do token existir).
PUBLIC_PATHS: frozenset[str] = frozenset({"/api/health", "/api/session"})
#: Prefixos públicos: imagens de marca carregadas por <img>, que não envia cabeçalhos.
PUBLIC_PREFIXES: tuple[str, ...] = ("/api/brand/assets/",)


def generate_session_token() -> str:
    """Token da sessão: variável de ambiente (testes/dev) ou aleatório criptográfico."""
    return os.environ.get("FISCOW_SESSION_TOKEN") or secrets.token_urlsafe(32)


def allowed_hosts_from_env() -> frozenset[str]:
    extra = {
        host.strip().lower()
        for host in os.environ.get("FISCOW_ALLOWED_HOSTS", "").split(",")
        if host.strip()
    }
    return DEFAULT_ALLOWED_HOSTS | extra


def _hostname(value: str) -> str:
    if not value:
        return ""
    if "//" not in value:
        value = f"//{value}"
    return (urlsplit(value).hostname or "").lower()


def _deny(status: int, detail: str) -> Response:
    return JSONResponse({"detail": detail}, status_code=status)


class LocalApiGuardMiddleware(BaseHTTPMiddleware):
    """Valida Host, Origin e token de sessão em todas as requisições."""

    def __init__(
        self,
        app: ASGIApp,
        session_token: str,
        allowed_hosts: frozenset[str] | None = None,
    ) -> None:
        super().__init__(app)
        self._token = session_token
        self._hosts = allowed_hosts or allowed_hosts_from_env()

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if _hostname(request.headers.get("host", "")) not in self._hosts:
            return _deny(400, "Requisição recusada: host inválido.")

        origin = request.headers.get("origin")
        if origin and origin != "null" and _hostname(origin) not in self._hosts:
            return _deny(403, "Requisição recusada: origem não autorizada.")

        path = request.url.path
        needs_token = (
            path.startswith("/api/")
            and path not in PUBLIC_PATHS
            and not path.startswith(PUBLIC_PREFIXES)
        )
        if needs_token:
            provided = request.headers.get(TOKEN_HEADER, "")
            if not provided or not secrets.compare_digest(provided, self._token):
                return _deny(401, "Sessão inválida. Feche e abra o Fiscow novamente.")

        return await call_next(request)
