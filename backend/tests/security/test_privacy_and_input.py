"""Regressão: XML não confiável (H3), CPF como dado pessoal (H4) e retenção (H5)."""

from __future__ import annotations

import os
import shutil
import time
from pathlib import Path

import polars as pl

from app.domain.privacy import mask_cpf
from app.engine.privacy import mask_personal_columns, to_display_row
from app.engine.retention import purge_expired_data
from app.parsers.nfe_xml import parse_nfe_directory

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "nfe"

BILLION_LAUGHS = """<?xml version="1.0"?>
<!DOCTYPE lolz [
 <!ENTITY lol "lol">
 <!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">
 <!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">
]>
<nfeProc><NFe><infNFe Id="NFe1">&lol3;</infNFe></NFe></nfeProc>
"""

XXE = """<?xml version="1.0"?>
<!DOCTYPE x [<!ENTITY xxe SYSTEM "file:///C:/Windows/win.ini">]>
<nfeProc><NFe><infNFe Id="NFe2">&xxe;</infNFe></NFe></nfeProc>
"""


def _copy_fixtures(target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for xml in FIXTURES.glob("*.xml"):
        shutil.copy2(xml, target / xml.name)


def test_malicious_xml_is_isolated_and_batch_continues(tmp_path: Path) -> None:
    _copy_fixtures(tmp_path)
    (tmp_path / "zz_bomb.xml").write_text(BILLION_LAUGHS, encoding="utf-8")
    (tmp_path / "zz_xxe.xml").write_text(XXE, encoding="utf-8")

    output = parse_nfe_directory(tmp_path)

    unsafe = [i for i in output.data_quality.issues if i.codigo == "XML_UNSAFE"]
    assert {i.arquivo for i in unsafe} == {"zz_bomb.xml", "zz_xxe.xml"}
    assert output.approved_df.height > 0  # notas legítimas seguem normalmente
    assert "fonts" not in output.approved_df.write_csv()


def test_mask_cpf_patterns() -> None:
    assert mask_cpf("12345678901") == "***.456.789-**"
    assert mask_cpf("123.456.789-01") == "***.456.789-**"
    assert mask_cpf("") == ""
    assert mask_cpf(None) is None
    assert mask_cpf("123") == "***"


def test_cpf_is_split_from_cnpj_and_masked_on_output(tmp_path: Path) -> None:
    source = (FIXTURES / "nfe_001_venda_interna_valida.xml").read_text(encoding="utf-8")
    start = source.index("<dest>")
    end = source.index("</dest>")
    dest_block = source[start:end]
    cnpj_start = dest_block.index("<CNPJ>")
    cnpj_end = dest_block.index("</CNPJ>") + len("</CNPJ>")
    new_dest = dest_block[:cnpj_start] + "<CPF>12345678901</CPF>" + dest_block[cnpj_end:]
    (tmp_path / "pf.xml").write_text(source[:start] + new_dest + source[end:], encoding="utf-8")

    df = parse_nfe_directory(tmp_path).approved_df
    assert df["cpf_dest"].to_list()[0] == "12345678901"
    assert df["cnpj_dest"].to_list()[0] == ""

    masked = mask_personal_columns(df)
    assert masked["cpf_dest"].to_list()[0] == "***.456.789-**"
    assert "12345678901" not in masked.write_csv()

    row = to_display_row(["cpf_dest", "v_prod"], ["12345678901", 1])
    assert row["cpf_dest"] == "***.456.789-**"
    revealed = to_display_row(["cpf_dest"], ["12345678901"], reveal_personal=True)
    assert revealed["cpf_dest"] == "12345678901"


def test_mask_keeps_null_and_empty() -> None:
    df = pl.DataFrame({"cpf_emit": [None, "", "999"]}, schema={"cpf_emit": pl.Utf8})
    assert mask_personal_columns(df)["cpf_emit"].to_list() == [None, "", "***"]


def test_retention_purges_only_old_data(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    uploads = tmp_path / "uploads"
    runs.mkdir()
    (uploads / "lote_velho").mkdir(parents=True)
    (uploads / "lote_novo").mkdir(parents=True)
    old = runs / "run_old.duckdb"
    new = runs / "run_new.duckdb"
    old.write_bytes(b"x")
    new.write_bytes(b"x")

    forty_days_ago = time.time() - 40 * 86_400
    os.utime(old, (forty_days_ago, forty_days_ago))
    os.utime(uploads / "lote_velho", (forty_days_ago, forty_days_ago))

    (runs / "sped").mkdir()
    old_sped = runs / "sped" / "sped_0123456789abcdef.duckdb"
    old_sped.write_bytes(b"x")
    os.utime(old_sped, (forty_days_ago, forty_days_ago))

    report = purge_expired_data(runs, uploads, max_age_days=30)

    assert (report.runs_removed, report.uploads_removed) == (2, 1)
    assert not old_sped.exists()
    assert not old.exists() and new.exists()
    assert not (uploads / "lote_velho").exists() and (uploads / "lote_novo").exists()
    assert purge_expired_data(runs, uploads, max_age_days=0).runs_removed == 0
