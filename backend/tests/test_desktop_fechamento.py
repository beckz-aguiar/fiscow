"""Confirmação ao fechar o Fiscow com alterações não salvas (regra do desktop)."""

from __future__ import annotations

from app.desktop_fechamento import ControleFechamento


class Relogio:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def test_sem_alteracoes_fecha_direto() -> None:
    c = ControleFechamento(Relogio())
    assert c.ao_fechar() == "fechar"


def test_com_alteracoes_pergunta_na_interface_e_fecha_depois_de_confirmar() -> None:
    r = Relogio()
    c = ControleFechamento(r)
    c.definir_alteracoes(True)
    assert c.ao_fechar() == "perguntar_interface"
    c.confirmacao_aberta()
    r.t = 5
    # Caixa aberta: clicar em fechar de novo só reabre o pedido na interface
    assert c.ao_fechar() == "perguntar_interface"
    c.liberar()  # "Fechar sem salvar"
    assert c.ao_fechar() == "fechar"


def test_salvar_tudo_libera_o_fechamento() -> None:
    c = ControleFechamento(Relogio())
    c.definir_alteracoes(True)
    assert c.ao_fechar() == "perguntar_interface"
    c.definir_alteracoes(False)
    assert c.ao_fechar() == "fechar"


def test_interface_que_nao_responde_cai_na_caixa_nativa() -> None:
    """Ninguém fica preso numa janela que não fecha."""
    r = Relogio()
    c = ControleFechamento(r, espera_s=2.5)
    c.definir_alteracoes(True)
    assert c.ao_fechar() == "perguntar_interface"
    r.t = 1.0
    assert c.ao_fechar() == "aguardar"  # ainda dentro do prazo da interface
    r.t = 3.0
    assert c.ao_fechar() == "perguntar_nativo"
