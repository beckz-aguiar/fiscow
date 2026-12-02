"""Confirmação ao fechar o Fiscow com alterações não salvas (aplicativo desktop).

A interface avisa a ponte nativa sempre que passa a ter (ou deixa de ter) alterações não salvas.
Ao fechar a janela:

* sem alterações, ou depois de "Fechar sem salvar", fecha na hora;
* com alterações, o fechamento é cancelado e a interface mostra a caixa de confirmação (com
  "Voltar e salvar" e "Fechar sem salvar");
* se a interface não confirmar que abriu a caixa (ex.: travou), o próximo clique em fechar mostra a
  caixa nativa do Windows: ninguém fica preso numa janela que não fecha.

Sem dependência do pywebview: a regra é testável isoladamente.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Literal

Decisao = Literal["fechar", "perguntar_interface", "perguntar_nativo", "aguardar"]

#: Tempo para a interface confirmar que abriu a caixa antes de valer a caixa nativa
ESPERA_INTERFACE_S = 2.5


class ControleFechamento:
    def __init__(self, relogio: Callable[[], float] = time.monotonic,
                 espera_s: float = ESPERA_INTERFACE_S) -> None:  # fmt: skip
        self._relogio = relogio
        self._espera = espera_s
        self._trava = threading.Lock()
        self.alteracoes = False
        self.liberado = False
        self._pedido_em: float | None = None
        self._confirmado_em: float | None = None

    def definir_alteracoes(self, valor: bool) -> None:
        with self._trava:
            self.alteracoes = bool(valor)

    def confirmacao_aberta(self) -> None:
        """A interface mostrou a caixa de confirmação."""
        with self._trava:
            self._confirmado_em = self._relogio()

    def liberar(self) -> None:
        """O usuário escolheu fechar sem salvar."""
        with self._trava:
            self.liberado = True

    def ao_fechar(self) -> Decisao:
        with self._trava:
            if self.liberado or not self.alteracoes:
                return "fechar"
            agora = self._relogio()
            sem_resposta = self._pedido_em is not None and (
                self._confirmado_em is None or self._confirmado_em < self._pedido_em
            )
            if sem_resposta:
                assert self._pedido_em is not None
                if agora - self._pedido_em >= self._espera:
                    return "perguntar_nativo"
                return "aguardar"
            self._pedido_em = agora
            return "perguntar_interface"


MENSAGEM_NATIVA = (
    "Há fluxos com alterações que não foram salvas.\n\n"
    "Se fechar agora, essas alterações se perdem. Para guardar, use Menu → Salvar fluxo.\n\n"
    "Fechar o Fiscow sem salvar?"
)
