"""Gera os SPEDs fictícios do exemplo de Cadastros SPED (0.3.1, Spec 0018).

Três competências (jan a mar/2026) de duas filiais de uma empresa fictícia, mais uma
EFD-Contribuições de janeiro. As mudanças são de propósito, para o exemplo mostrar o que a tela
encontra: NCM que muda, tipo do item que muda, participante que muda de nome, uma competência
faltando (a filial do RJ não tem fevereiro) e um NCM diferente entre as duas escriturações.

Desde a 0.3.8 os arquivos também têm notas fiscais (C100, com itens C170 e resumo C190), para o
exemplo mostrar a consolidação de registros escolhidos. Na EFD-Contribuições as notas ficam abaixo
do C010 de cada estabelecimento.

Nenhum dado real: CNPJs, CPF e nomes são fictícios. Determinístico (rodar de novo dá os mesmos
arquivos).

Uso: python scripts/gerar_exemplo_cadastros.py
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

DESTINO = Path(__file__).resolve().parents[1] / "backend" / "tests" / "fixtures" / "sped" / "cadastros"

MATRIZ = ("12345678000195", "INDUSTRIA EXEMPLO DIDATICO LTDA", "SP", "111222333444", "3550308")
FILIAL = ("12345678000276", "INDUSTRIA EXEMPLO DIDATICO LTDA FILIAL RJ", "RJ", "77665544", "3304557")

FIM_MES = {"01": "31", "02": "28", "03": "31"}

# Notas por (estabelecimento, mês): (participante, IND_OPER, itens)
# Item: (código, descrição, quantidade, unidade, valor, CFOP, alíquota de ICMS)
Item = tuple[str, str, int, str, str, str, str]
NOTAS: dict[tuple[str, str], list[tuple[str, str, list[Item]]]] = {
    ("matriz", "01"): [
        ("C001", "1", [("P004", "SUPORTE METALICO", 10, "UN", "1500.00", "5102", "18.00"),
                       ("P003", "PARAFUSO SEXTAVADO M6", 200, "UN", "400.00", "5102", "18.00")]),
        ("F001", "0", [("P001", "CHAPA DE ACO 2MM", 500, "KG", "3000.00", "1101", "12.00")]),
    ],
    ("matriz", "02"): [
        ("C001", "1", [("P004", "SUPORTE METALICO", 12, "UN", "1800.00", "5102", "18.00")]),
        ("F002", "0", [("P002", "CAIXA DE PAPELAO", 300, "UN", "600.00", "1101", "18.00")]),
    ],
    ("matriz", "03"): [
        ("C001", "1", [("P004", "SUPORTE METALICO", 8, "UN", "1200.00", "5102", "18.00"),
                       ("P003", "PARAFUSO SEXTAVADO M6", 100, "UN", "200.00", "5102", "18.00")]),
    ],
    ("filial", "01"): [
        ("C001", "1", [("P004", "SUPORTE METALICO", 5, "UN", "750.00", "6102", "12.00")]),
    ],
}  # fmt: skip


def _br(v: Decimal) -> str:
    return f"{v:.2f}".replace(".", ",")


def _chave(mes: str, cnpj: str, num: int) -> str:
    """Chave de acesso fictícia (44 dígitos, com dígito verificador módulo 11)."""
    base = f"3526{mes}{cnpj}55001{num:09d}1{num:08d}"
    soma = sum(int(c) * (2 + i % 8) for i, c in enumerate(reversed(base)))
    resto = soma % 11
    return base + ("0" if resto < 2 else str(11 - resto))


def notas(estab: tuple[str, str, str, str, str], mes: str, contrib: bool = False) -> list[str]:
    """C100 + C170 + C190 (na Contribuições, sem C190: o resumo dela é outro)."""
    cnpj = estab[0]
    quem = "matriz" if estab == MATRIZ else "filial"
    linhas: list[str] = []
    for k, (part, ind, itens) in enumerate(NOTAS.get((quem, mes), []), start=1):
        num = (1000 if quem == "matriz" else 5000) + int(mes) * 10 + k
        total = sum(Decimal(i[4]) for i in itens)
        icms = sum((Decimal(i[4]) * Decimal(i[6]) / 100).quantize(Decimal("0.01")) for i in itens)
        dia = f"{5 + k:02d}{mes}2026"
        linhas.append(
            f"|C100|{ind}|{'0' if ind == '1' else '1'}|{part}|55|00|001|{num:09d}|"
            f"{_chave(mes, cnpj, num)}|{dia}|{dia}|{_br(total)}|0|0,00|0,00|{_br(total)}|9|0,00|"
            f"0,00|0,00|{_br(total)}|{_br(icms)}|0,00|0,00|0,00|0,00|0,00|0,00|0,00|"
        )
        for n, (cod, desc, qtd, un, val, cfop, aliq) in enumerate(itens, start=1):
            v = Decimal(val)
            vi = (v * Decimal(aliq) / 100).quantize(Decimal("0.01"))
            pis = (v * Decimal("1.65") / 100).quantize(Decimal("0.01"))
            cofins = (v * Decimal("7.60") / 100).quantize(Decimal("0.01"))
            cst_pc = "01" if ind == "1" else "50"
            fim = "|" if contrib else "|0,00|"  # VL_ABAT_NT só na EFD ICMS/IPI
            linhas.append(
                f"|C170|{n}|{cod}|{desc}|{qtd},00000|{un}|{_br(v)}|0,00|0|000|{cfop}||{_br(v)}|"
                f"{_br(Decimal(aliq))}|{_br(vi)}|0,00|0,00|0,00|0|||0,00|0,00|0,00|"
                f"{cst_pc}|{_br(v)}|1,6500|||{_br(pis)}|{cst_pc}|{_br(v)}|7,6000|||{_br(cofins)}|"
                f"{fim}"
            )
        if contrib:
            continue
        por: dict[tuple[str, str], list[Decimal]] = {}
        for _c, _d, _q, _u, val, cfop, aliq in itens:
            acc = por.setdefault((cfop, aliq), [Decimal(0), Decimal(0)])
            acc[0] += Decimal(val)
            acc[1] += (Decimal(val) * Decimal(aliq) / 100).quantize(Decimal("0.01"))
        for (cfop, aliq), (v, vi) in sorted(por.items()):
            linhas.append(
                f"|C190|000|{cfop}|{_br(Decimal(aliq))}|{_br(v)}|{_br(v)}|{_br(vi)}|0,00|0,00|0,00|"
                "0,00||"
            )
    return linhas


def participantes(mes: str) -> list[str]:
    f002 = "EMBALAGENS FICTICIAS LTDA" if mes != "03" else "EMBALAGENS FICTICIAS DO BRASIL LTDA"
    return [
        "|0150|F001|FORNECEDOR DE ACO FICTICIO SA|1058|98765432000110|||3304557||RUA FICTICIA|1||CENTRO|",
        f"|0150|F002|{f002}|1058|11222333000181|||3106200||RUA FICTICIA|1||CENTRO|",
        "|0150|C001|DISTRIBUIDORA FICTICIA LTDA|1058|44555666000172|||3550308||RUA FICTICIA|1||CENTRO|",
        "|0150|C003|CONSUMIDOR PESSOA FISICA FICTICIO|1058||12345678909||3550308||RUA FICTICIA|1||CENTRO|",
    ]


def produtos(mes: str, contrib: bool = False) -> list[str]:
    ncm_caixa = "48191000" if mes == "01" else "48192000"  # reclassificado em fevereiro
    tipo_parafuso = "04" if mes != "03" else "00"  # passou a ser revenda em março
    ncm_suporte = "73269090" if not contrib else "73269000"  # diverge entre escriturações
    cest = "" if contrib else "|"
    linhas = [
        f"|0200|P001|CHAPA DE ACO 2MM|||KG|01|72085100||||18,00{cest}|",
        f"|0200|P002|CAIXA DE PAPELAO|||UN|02|{ncm_caixa}||||18,00{cest}|",
        f"|0200|P003|PARAFUSO SEXTAVADO M6|||UN|{tipo_parafuso}|73181500||||18,00{cest}|",
        f"|0200|P004|SUPORTE METALICO|||UN|04|{ncm_suporte}||||18,00{cest}|",
    ]
    if mes == "03" and not contrib:
        linhas.insert(3, "|0205|PARAFUSO M6 ZINCADO|01012026|28022026||")
    return linhas


def efd_icms(estab: tuple[str, str, str, str, str], mes: str) -> str:
    cnpj, nome, uf, ie, mun = estab
    ini, fim = f"01{mes}2026", f"{FIM_MES[mes]}{mes}2026"
    bloco0 = [
        f"|0000|019|0|{ini}|{fim}|{nome}|{cnpj}||{uf}|{ie}|{mun}|||A|0|",
        "|0001|0|",
        *participantes(mes),
        "|0190|UN|UNIDADE|",
        "|0190|KG|QUILOGRAMA|",
        *produtos(mes),
    ]
    bloco0.append(f"|0990|{len(bloco0) + 1}|")
    return _fechar(bloco0, {"C": notas(estab, mes)})


def efd_contrib(mes: str) -> str:
    cnpj, nome, uf, _ie, mun = MATRIZ
    ini, fim = f"01{mes}2026", f"{FIM_MES[mes]}{mes}2026"
    bloco0 = [f"|0000|006|0|||{ini}|{fim}|{nome}|{cnpj}|{uf}|{mun}||00|0|", "|0001|0|", "|0110|1|1|1||"]
    for c, n, u, ie, m in (MATRIZ, FILIAL):
        bloco0.append(f"|0140|EST{c[-6:-2]}|{n}|{c}|{u}|{ie}|{m}|||")
        bloco0 += participantes(mes)[:2]
        bloco0 += produtos(mes, contrib=True)
    bloco0.append(f"|0990|{len(bloco0) + 1}|")
    bloco_c: list[str] = []
    for estab in (MATRIZ, FILIAL):
        docs = notas(estab, mes, contrib=True)
        if docs:
            bloco_c += [f"|C010|{estab[0]}|1|", *docs]
    return _fechar(bloco0, {"A": [], "C": bloco_c})


def _fechar(bloco0: list[str], blocos: dict[str, list[str]]) -> str:
    linhas = list(bloco0)
    for b, corpo in blocos.items():
        linhas += [f"|{b}001|{0 if corpo else 1}|", *corpo, f"|{b}990|{len(corpo) + 2}|"]
    regs = [ln.split("|")[1] for ln in linhas]
    regs_9 = ["9001", "9900", "9990", "9999"]
    tipos = sorted(set(regs)) + regs_9
    corpo9 = ["|9001|0|"] + [
        f"|9900|{r}|{regs.count(r) if r not in regs_9 else (len(tipos) if r == '9900' else 1)}|"
        for r in tipos
    ]
    corpo9.append(f"|9990|{len(corpo9) + 2}|")
    total = len(linhas) + len(corpo9) + 1
    return "\r\n".join([*linhas, *corpo9, f"|9999|{total}|"]) + "\r\n"


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    for mes in ("01", "02", "03"):
        (DESTINO / f"efd_icms_ipi_matriz_2026{mes}.txt").write_bytes(
            efd_icms(MATRIZ, mes).encode("latin-1")
        )
        if mes != "02":  # a filial não mandou fevereiro: a tela mostra a falta
            (DESTINO / f"efd_icms_ipi_filial_rj_2026{mes}.txt").write_bytes(
                efd_icms(FILIAL, mes).encode("latin-1")
            )
    (DESTINO / "efd_contribuicoes_202601.txt").write_bytes(efd_contrib("01").encode("latin-1"))
    print(f"Exemplo gerado em {DESTINO}")


if __name__ == "__main__":
    main()
