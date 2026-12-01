"""Mapa de componentes do valor: NF-e e SPED apontam para campos que existem (Spec 0017, T-005)."""

from __future__ import annotations

import pytest

from app.domain.composicao import COMPONENTES, componente
from app.parsers.nfe_xml import NFE_SCHEMA
from app.parsers.sped_layout import load_layout


def test_ids_are_unique_and_lookup_works() -> None:
    ids = [c.id for c in COMPONENTES]
    assert len(ids) == len(set(ids))
    assert componente("icms").natureza == "por_dentro"
    assert componente("ipi").natureza == "por_fora"
    with pytest.raises(KeyError):
        componente("nao_existe")


def test_every_nfe_column_exists_in_the_reader() -> None:
    for c in COMPONENTES:
        if c.nfe:
            assert c.nfe in NFE_SCHEMA, c.id


@pytest.mark.parametrize("sped", ["efd_icms_ipi", "efd_contribuicoes"])
def test_every_sped_field_exists_in_the_layout(sped: str) -> None:
    layout = load_layout(sped)  # type: ignore[arg-type]
    c170 = {f.nome for f in layout.register("C170").campos}  # type: ignore[union-attr]
    c100 = {f.nome for f in layout.register("C100").campos}  # type: ignore[union-attr]
    for c in COMPONENTES:
        if c.sped_item:
            assert c.sped_item in c170, (sped, c.id)
        if c.sped_doc:
            assert c.sped_doc in c100, (sped, c.id)


def test_por_dentro_are_taxes_and_base_is_unique() -> None:
    assert [c.id for c in COMPONENTES if c.natureza == "base"] == ["mercadoria"]
    assert all(c.tributo for c in COMPONENTES if c.natureza == "por_dentro")
