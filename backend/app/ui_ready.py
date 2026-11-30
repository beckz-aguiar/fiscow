"""Sinal "interface pronta" (Spec 0008, H4).

A interface avisa pela API local (``POST /api/app/ready``) quando o estúdio terminou de carregar; o
aplicativo desktop espera esse sinal para trocar a tela de inicialização pela janela principal.
Usar a API (e não a ponte JavaScript do pywebview) mantém o sinal confiável com a janela escondida.
"""

from __future__ import annotations

import threading

UI_READY = threading.Event()
