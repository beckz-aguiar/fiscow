"""Gera o arquivo SPED EFD ICMS/IPI de exemplo do Fiscow (100% fictício e didático).

Problemas plantados de propósito, para o Explorador SPED ensinar a encontrá-los:
1. Um item (C170) solto no início do Bloco C, sem nota (C100) pai.
2. A nota 000104 tem resumos (C190) que somam menos que o valor total (VL_DOC).
3. O 9900 do C170 declara uma linha a menos (não contou o item solto).

Uso: python packaging/make_sped_example.py
"""

from __future__ import annotations

from collections import Counter
from decimal import Decimal
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TARGET = REPO_ROOT / "backend" / "tests" / "fixtures" / "sped" / "efd_icms_ipi_exemplo.txt"

CNPJ = "12345678000195"


def money(value: Decimal) -> str:
    return f"{value:.2f}".replace(".", ",")


def line(*fields: str) -> str:
    return "|" + "|".join(fields) + "|"


def build() -> list[str]:
    out: list[str] = []
    add = out.append

    # ── Bloco 0 ──
    add(line("0000", "019", "0", "01012026", "31012026", "INDUSTRIA EXEMPLO DIDATICO LTDA",
             CNPJ, "", "SP", "111222333444", "3550308", "", "", "A", "0"))
    add(line("0001", "0"))
    add(line("0002", "01"))
    add(line("0005", "EXEMPLO DIDATICO", "01001000", "RUA DAS NOTAS", "100", "", "CENTRO",
             "1130000000", "", "contato@exemplo.invalid"))
    add(line("0100", "CONTADORA FICTICIA", "11122233396", "1SP000000O0", "", "01001000",
             "RUA DOS LIVROS", "200", "", "CENTRO", "1130000001", "",
             "contabil@exemplo.invalid", "3550308"))
    participantes = [
        ("F001", "FORNECEDOR DE ACO FICTICIO SA", "98765432000110", "", "3304557"),
        ("F002", "EMBALAGENS FICTICIAS LTDA", "11222333000181", "", "3106200"),
        ("C001", "DISTRIBUIDORA FICTICIA LTDA", "44555666000172", "", "3550308"),
        ("C002", "COMERCIO FICTICIO DO SUL LTDA", "77888999000163", "", "4106902"),
        ("C003", "CONSUMIDOR PESSOA FISICA FICTICIO", "", "12345678909", "3550308"),
    ]
    for cod, nome, cnpj, cpf, mun in participantes:
        add(line("0150", cod, nome, "1058", cnpj, cpf, "", mun, "", "RUA FICTICIA", "1", "",
                 "CENTRO"))
    add(line("0190", "UN", "UNIDADE"))
    add(line("0190", "KG", "QUILOGRAMA"))
    produtos = [
        ("P001", "CHAPA DE ACO 2MM", "KG", "01", "72085100"),
        ("P002", "CAIXA DE PAPELAO", "UN", "02", "48191000"),
        ("P003", "PARAFUSO SEXTAVADO M6", "UN", "04", "73181500"),
        ("P004", "SUPORTE METALICO", "UN", "04", "73269090"),
    ]
    for cod, descr, unid, tipo, ncm in produtos:
        add(line("0200", cod, descr, "", "", unid, tipo, ncm, "", "", "", "18,00", ""))

    # ── Bloco B (sem dados) ──
    add(line("B001", "1"))
    # ── Bloco C ──
    add(line("C001", "0"))
    # (1) Item solto, sem C100 pai
    add(c170(1, "P003", Decimal("10"), "UN", Decimal("50.00"), "000", "1101", Decimal("18")))

    debitos = Decimal("0")
    creditos = Decimal("0")

    # Entradas de terceiros: C170 + C190
    entradas = [
        ("F001", "000501", "35260198765432000110550010000005011000005010", "05012026",
         [("P001", Decimal("500"), "KG", Decimal("4500.00"), "2101", Decimal("12"))]),
        ("F002", "000777", "31260111222333000181550010000007771000007770", "12012026",
         [("P002", Decimal("200"), "UN", Decimal("600.00"), "2101", Decimal("12")),
          ("P002", Decimal("100"), "UN", Decimal("300.00"), "2101", Decimal("12"))]),
    ]
    for part, num, chave, data, itens in entradas:
        total = sum((i[3] for i in itens), Decimal("0"))
        icms = sum(((i[3] * i[5] / 100).quantize(Decimal("0.01")) for i in itens), Decimal("0"))
        creditos += icms
        add(c100("0", "1", part, "00", num, chave, data, total, total, icms))
        for n, (cod, qtd, unid, valor, cfop, aliq) in enumerate(itens, start=1):
            add(c170(n, cod, qtd, unid, valor, "000", cfop, aliq))
        add(c190("000", "2101", Decimal("12"), total, total, icms))

    # Saídas próprias (NF-e): só C190
    saidas = [
        ("C001", "000101", "35260112345678000195550010000001011000001010", "08012026",
         [("000", "5101", Decimal("18"), Decimal("3200.00"))]),
        ("C002", "000102", "35260112345678000195550010000001021000001020", "15012026",
         [("000", "6101", Decimal("12"), Decimal("5800.00"))]),
        ("C003", "000103", "35260112345678000195550010000001031000001030", "20012026",
         [("000", "5101", Decimal("18"), Decimal("450.00"))]),
        # (2) Nota cujo resumo soma R$ 900,00 a menos que o total
        ("C001", "000104", "35260112345678000195550010000001041000001040", "27012026",
         [("000", "5101", Decimal("18"), Decimal("2100.00")),
          ("000", "6101", Decimal("12"), Decimal("1000.00"))]),
    ]
    for part, num, chave, data, resumos in saidas:
        soma = sum((r[3] for r in resumos), Decimal("0"))
        total = soma + (Decimal("900.00") if num == "000104" else Decimal("0"))
        icms_nota = Decimal("0")
        parts_c190: list[str] = []
        for cst, cfop, aliq, valor in resumos:
            icms = (valor * aliq / 100).quantize(Decimal("0.01"))
            icms_nota += icms
            parts_c190.append(c190(cst, cfop, aliq, valor, valor, icms))
        debitos += icms_nota
        add(c100("1", "0", part, "00", num, chave, data, total, soma, icms_nota))
        out.extend(parts_c190)

    # Nota cancelada: só campos-chave, sem resumos
    add(line("C100", "1", "0", "", "55", "02", "001", "000105",
             "35260112345678000195550010000001051000001050", *([""] * 20)))

    add(line("C990", "__QTD_C__"))
    # ── Bloco D (sem dados) ──
    add(line("D001", "1"))
    add(line("D990", "2"))
    # ── Bloco E ──
    add(line("E001", "0"))
    add(line("E100", "01012026", "31012026"))
    saldo = debitos - creditos
    recolher = saldo if saldo > 0 else Decimal("0")
    credor = -saldo if saldo < 0 else Decimal("0")
    add(line("E110", money(debitos), "0,00", "0,00", "0,00", money(creditos), "0,00", "0,00",
             "0,00", "0,00", money(recolher), "0,00", money(recolher), money(credor), "0,00"))
    if recolher > 0:
        add(line("E116", "000", money(recolher), "10022026", "046-2", "", "", "", "", "012026"))
    add(line("E990", "__QTD_E__"))
    # ── Blocos G, H, K, 1 ──
    add(line("G001", "1"))
    add(line("G990", "2"))
    add(line("H001", "1"))
    add(line("H990", "2"))
    add(line("K001", "1"))
    add(line("K990", "2"))
    add(line("1001", "0"))
    add(line("1010", *(["N"] * 13)))
    add(line("1990", "3"))
    return out


def c100(oper: str, emit: str, part: str, sit: str, num: str, chave: str, data: str,
         total: Decimal, base: Decimal, icms: Decimal) -> str:
    return line("C100", oper, emit, part, "55", sit, "001", num, chave, data, data,
                money(total), "1", "0,00", "0,00", money(total), "0", "0,00", "0,00", "0,00",
                money(base), money(icms), "0,00", "0,00", "0,00", "0,00", "0,00", "0,00", "0,00")


def c170(n: int, cod: str, qtd: Decimal, unid: str, valor: Decimal, cst: str, cfop: str,
         aliq: Decimal) -> str:
    icms = (valor * aliq / 100).quantize(Decimal("0.01"))
    return line("C170", str(n), cod, "", f"{qtd:.5f}".replace(".", ","), unid, money(valor),
                "0,00", "0", cst, cfop, "", money(valor), f"{aliq:.2f}".replace(".", ","),
                money(icms), "0,00", "0,00", "0,00", "0", "", "", "0,00", "0,00", "0,00",
                "", "", "", "", "", "", "", "", "", "", "", "", "")


def c190(cst: str, cfop: str, aliq: Decimal, opr: Decimal, base: Decimal, icms: Decimal) -> str:
    return line("C190", cst, cfop, f"{aliq:.2f}".replace(".", ","), money(opr), money(base),
                money(icms), "0,00", "0,00", "0,00", "0,00", "")


def finalize(body: list[str]) -> list[str]:
    def count_block(prefix: str) -> int:
        return sum(1 for item in body if item[1] == prefix)

    body = [
        item.replace("__QTD_C__", str(count_block("C"))).replace(
            "__QTD_E__", str(count_block("E"))
        )
        for item in body
    ]
    # Encerramentos dos blocos 0 e B são inseridos depois que o bloco está completo
    idx_b001 = next(i for i, item in enumerate(body) if item.startswith("|B001|"))
    body.insert(idx_b001, line("0990", str(count_block("0") + 1)))
    idx_c001 = next(i for i, item in enumerate(body) if item.startswith("|C001|"))
    body.insert(idx_c001, line("B990", "2"))

    regs = Counter(item.split("|")[1] for item in body)
    # (3) O gerador "esquece" o C170 solto ao declarar a contagem
    regs_declared = dict(regs)
    regs_declared["C170"] = regs["C170"] - 1
    block9: list[str] = [line("9001", "0")]
    all_regs = sorted(set(regs) | {"9001", "9900", "9990", "9999"})
    n_9900 = len(all_regs)
    for reg in all_regs:
        if reg == "9001":
            qtd = 1
        elif reg == "9900":
            qtd = n_9900
        elif reg in {"9990", "9999"}:
            qtd = 1
        else:
            qtd = regs_declared[reg]
        block9.append(line("9900", reg, str(qtd)))
    block9.append(line("9990", str(len(block9) + 2)))
    total = len(body) + len(block9) + 1
    block9.append(line("9999", str(total)))
    return body + block9


def main() -> None:
    lines = finalize(build())
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(("\r\n".join(lines) + "\r\n").encode("latin-1"))
    print(f"Gerado {TARGET} ({len(lines)} linhas)")




# ── EFD-Contribuições (PIS/COFINS) ──────────────────────────────────────────
TARGET_CONTRIB = REPO_ROOT / "backend" / "tests" / "fixtures" / "sped" / "efd_contribuicoes_exemplo.txt"


def _pct(value: Decimal) -> str:
    return f"{value:.4f}".replace(".", ",")


def build_contribuicoes() -> list[str]:
    """Empresa no Lucro Real (não cumulativo). Problema plantado: o item 2 da nota 000202 usa as
    alíquotas do regime cumulativo (0,65% e 3%) — a conferência de PIS/COFINS deve apontar."""
    out: list[str] = []
    add = out.append
    add(line("0000", "006", "0", "", "", "01012026", "31012026", "INDUSTRIA EXEMPLO DIDATICO LTDA",
             CNPJ, "SP", "3550308", "", "00", "0"))
    add(line("0001", "0"))
    add(line("0110", "1", "1", "1", ""))
    add(line("0140", "EST01", "INDUSTRIA EXEMPLO DIDATICO LTDA", CNPJ, "SP", "111222333444",
             "3550308", "", ""))
    add(line("0150", "C001", "DISTRIBUIDORA FICTICIA LTDA", "1058", "44555666000172", "", "",
             "3550308", "", "RUA FICTICIA", "1", "", "CENTRO"))
    add(line("0150", "C002", "COMERCIO FICTICIO DO SUL LTDA", "1058", "77888999000163", "", "",
             "4106902", "", "RUA FICTICIA", "1", "", "CENTRO"))
    add(line("0200", "P003", "PARAFUSO SEXTAVADO M6", "", "", "UN", "04", "73181500", "", "", "", "18,00"))
    add(line("0200", "P004", "SUPORTE METALICO", "", "", "UN", "04", "73269090", "", "", "", "18,00"))
    add(line("A001", "1"))
    add(line("C001", "0"))
    add(line("C010", CNPJ, "2"))
    notas = [
        ("C001", "000201", "08012026", [("P003", Decimal("2000.00"), Decimal("1.65"), Decimal("7.6"))]),
        ("C002", "000202", "15012026", [("P004", Decimal("3000.00"), Decimal("1.65"), Decimal("7.6")),
                                         ("P003", Decimal("1000.00"), Decimal("0.65"), Decimal("3.0"))]),
    ]
    base_total = Decimal("0")
    pis_total = Decimal("0")
    cofins_total = Decimal("0")
    for part, num, data, itens in notas:
        total = sum((i[1] for i in itens), Decimal("0"))
        pis_nota = sum(((i[1] * i[2] / 100).quantize(Decimal("0.01")) for i in itens), Decimal("0"))
        cof_nota = sum(((i[1] * i[3] / 100).quantize(Decimal("0.01")) for i in itens), Decimal("0"))
        add(line("C100", "1", "0", part, "55", "00", "001", num, f"3526011234567800019555001{num.zfill(9)}1{num.zfill(9)}",
                 data, data, money(total), "1", "0,00", "0,00", money(total), "9", "0,00", "0,00",
                 "0,00", money(total), money(total * Decimal("0.18")), "0,00", "0,00", "0,00",
                 money(pis_nota), money(cof_nota), "0,00", "0,00"))
        for n, (cod, valor, aliq_pis, aliq_cof) in enumerate(itens, start=1):
            pis = (valor * aliq_pis / 100).quantize(Decimal("0.01"))
            cof = (valor * aliq_cof / 100).quantize(Decimal("0.01"))
            base_total += valor
            pis_total += pis
            cofins_total += cof
            add(line("C170", str(n), cod, "", "10,00000", "UN", money(valor), "0,00", "0", "000", "5101",
                     "", money(valor), "18,00", money(valor * Decimal("0.18")), "0,00", "0,00", "0,00",
                     "0", "", "", "0,00", "0,00", "0,00", "01", money(valor), _pct(aliq_pis), "", "",
                     money(pis), "01", money(valor), _pct(aliq_cof), "", "", money(cof), ""))
    add(line("D001", "1"))
    add(line("F001", "1"))
    add(line("I001", "1"))
    add(line("M001", "0"))
    add(line("M200", money(pis_total), "0,00", "0,00", money(pis_total), "0,00", "0,00",
             money(pis_total), "0,00", "0,00", "0,00", "0,00", money(pis_total)))
    add(line("M210", "01", money(base_total), money(base_total), _pct(Decimal("1.65")), "", "",
             money(pis_total), "0,00", "0,00", "0,00", "0,00", money(pis_total)))
    add(line("M600", money(cofins_total), "0,00", "0,00", money(cofins_total), "0,00", "0,00",
             money(cofins_total), "0,00", "0,00", "0,00", "0,00", money(cofins_total)))
    add(line("M610", "01", money(base_total), money(base_total), _pct(Decimal("7.6")), "", "",
             money(cofins_total), "0,00", "0,00", "0,00", "0,00", money(cofins_total)))
    add(line("P001", "1"))
    add(line("1001", "1"))
    return out


def finalize_generic(body: list[str]) -> list[str]:
    """Insere os encerramentos X990 e o bloco 9 com contagens corretas."""
    blocks: list[str] = []
    for item in body:
        b = item.split("|")[1][0]
        if b not in blocks:
            blocks.append(b)
    result: list[str] = []
    for b in blocks:
        lines_b = [item for item in body if item.split("|")[1][0] == b]
        result.extend(lines_b)
        result.append(line(f"{b}990", str(len(lines_b) + 1)))
    regs = Counter(item.split("|")[1] for item in result)
    all_regs = sorted(set(regs) | {"9001", "9900", "9990", "9999"})
    block9 = [line("9001", "0")]
    for reg in all_regs:
        qtd = len(all_regs) if reg == "9900" else regs.get(reg, 1)
        block9.append(line("9900", reg, str(qtd)))
    block9.append(line("9990", str(len(block9) + 2)))
    block9.append(line("9999", str(len(result) + len(block9) + 1)))
    return result + block9


def main_contribuicoes() -> None:
    lines = finalize_generic(build_contribuicoes())
    TARGET_CONTRIB.write_bytes(("\r\n".join(lines) + "\r\n").encode("latin-1"))
    print(f"Gerado {TARGET_CONTRIB} ({len(lines)} linhas)")


if __name__ == "__main__":
    main()
    main_contribuicoes()
