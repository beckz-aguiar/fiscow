"""Gera o exemplo do Raio-X com XML + SPED (Spec 0019, H4).

Copia as notas de exemplo (``backend/tests/fixtures/nfe``) e escreve uma EFD ICMS/IPI fictícia de
mar/2026 da mesma empresa, com diferenças de propósito para a conciliação mostrar cada situação:

* NF 1001: confere;
* NF 1002: ICMS escriturado R$ 200,00 (no XML, R$ 215,00), com o item 2 diferente no C170;
* NF 1003: não escriturada (só no XML);
* NF 1005: cancelada no XML e escriturada como regular (situação diferente);
* NF 1004: escriturada sem o XML no lote (só no SPED).

Nenhum dado real. Determinístico. Uso: ``python scripts/gerar_exemplo_conciliacao.py``
"""

from __future__ import annotations

import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / "backend" / "tests" / "fixtures"
DESTINO = RAIZ / "raiox"
EMPRESA = "12345678000195"
C1001 = "35260312345678000195550010000010011000010010"
C1002 = "35260312345678000195550010000010021000010021"
C1004 = "35260312345678000195550010000010041000010043"
C1005 = "35260312345678000195550010000010051000010054"


def c100(cod_part: str, cod_sit: str, num: str, chave: str, data: str, total: str, icms: str,
         bc: str) -> str:  # fmt: skip
    if cod_sit == "02":
        return f"|C100|1|0||55|02|001|{num}|{chave}|||||||||||||||||||||"
    return (
        f"|C100|1|0|{cod_part}|55|{cod_sit}|001|{num}|{chave}|{data}||{total}|0|0,00|0,00|{total}|9|"
        f"0,00|0,00|0,00|{bc}|{icms}|0,00|0,00|0,00|0,00|0,00|0,00|0,00|"
    )


def c170(n: int, item: str, descr: str, valor: str, cfop: str, aliq: str, icms: str) -> str:
    return (
        f"|C170|{n}|{item}|{descr}|1,00000|UN|{valor}|0,00|0|000|{cfop}||{valor}|{aliq}|{icms}|"
        "0,00|0,00|0,00|0|||0,00|0,00|0,00|01|0,00|0,0000|||0,00|01|0,00|0,0000|||0,00||0,00|"
    )


def sped() -> str:
    linhas = [
        f"|0000|019|0|01032026|31032026|EMPRESA EXEMPLO DIDATICO LTDA|{EMPRESA}||SP|111222333444|3550308|||A|0|",
        "|0001|0|",
        "|0150|D001|DESTINATARIO FICTICIO SP LTDA|1058|98765432000110|||3550308||RUA FICTICIA|1||CENTRO|",
        "|0150|D002|DESTINATARIO FICTICIO RJ LTDA|1058|44556677000188|||3304557||RUA FICTICIA|1||CENTRO|",
        "|0150|D003|CLIENTE FICTICIO SEM XML LTDA|1058|55667788000199|||3550308||RUA FICTICIA|1||CENTRO|",
        "|0190|UN|UNIDADE|",
        "|0200|SKU-010|PRODUTO FICTICIO 10|||UN|00|84439933||||12,00||",
        "|0200|SKU-011|PRODUTO FICTICIO 11|||UN|00|84439933||||7,00||",
    ]
    linhas.append(f"|0990|{len(linhas) + 1}|")
    bloco_c = [
        "|C001|0|",
        c100("D001", "00", "000001001", C1001, "05032026", "3000,00", "580,00", "3000,00"),
        "|C190|000|5102|18,00|3000,00|3000,00|580,00|0,00|0,00|0,00|0,00||",
        c100("D002", "00", "000001002", C1002, "06032026", "2000,00", "200,00", "2000,00"),
        c170(1, "SKU-010", "PRODUTO FICTICIO 10", "1500,00", "6102", "12,00", "180,00"),
        c170(2, "SKU-011", "PRODUTO FICTICIO 11", "500,00", "6102", "4,00", "20,00"),
        "|C190|000|6102|12,00|1500,00|1500,00|180,00|0,00|0,00|0,00|0,00||",
        "|C190|000|6102|4,00|500,00|500,00|20,00|0,00|0,00|0,00|0,00||",
        c100("D003", "00", "000001004", C1004, "07032026", "950,00", "171,00", "950,00"),
        "|C190|000|5102|18,00|950,00|950,00|171,00|0,00|0,00|0,00|0,00||",
        c100("D001", "00", "000001005", C1005, "08032026", "1500,00", "216,00", "1200,00"),
        "|C190|000|5102|18,00|1500,00|1200,00|216,00|0,00|0,00|0,00|0,00||",
    ]
    bloco_c.append(f"|C990|{len(bloco_c) + 1}|")
    corpo = linhas + bloco_c
    regs = [ln.split("|")[1] for ln in corpo]
    fim = ["9001", "9900", "9990", "9999"]
    tipos = sorted(set(regs)) + fim
    bloco9 = ["|9001|0|"] + [
        f"|9900|{r}|{regs.count(r) if r not in fim else (len(tipos) if r == '9900' else 1)}|"
        for r in tipos
    ]
    bloco9.append(f"|9990|{len(bloco9) + 2}|")
    todas = corpo + bloco9
    todas.append(f"|9999|{len(todas) + 1}|")
    return "\r\n".join(todas) + "\r\n"


def main() -> None:
    if DESTINO.exists():
        shutil.rmtree(DESTINO)
    DESTINO.mkdir(parents=True)
    for xml in sorted((RAIZ / "nfe").glob("*.xml")):
        shutil.copy2(xml, DESTINO / xml.name)
    (DESTINO / "efd_icms_ipi_202603.txt").write_bytes(sped().encode("latin-1"))
    print(f"Exemplo gerado em {DESTINO}")


if __name__ == "__main__":
    main()
