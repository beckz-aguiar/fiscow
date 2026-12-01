"""Gera os SPEDs fictícios do exemplo de Cadastros SPED (0.3.1, Spec 0018).

Três competências (jan a mar/2026) de duas filiais de uma empresa fictícia, mais uma
EFD-Contribuições de janeiro. As mudanças são de propósito, para o exemplo mostrar o que a tela
encontra: NCM que muda, tipo do item que muda, participante que muda de nome, uma competência
faltando (a filial do RJ não tem fevereiro) e um NCM diferente entre as duas escriturações.

Nenhum dado real: CNPJs, CPF e nomes são fictícios. Determinístico (rodar de novo dá os mesmos
arquivos).

Uso: python scripts/gerar_exemplo_cadastros.py
"""

from __future__ import annotations

from pathlib import Path

DESTINO = Path(__file__).resolve().parents[1] / "backend" / "tests" / "fixtures" / "sped" / "cadastros"

MATRIZ = ("12345678000195", "INDUSTRIA EXEMPLO DIDATICO LTDA", "SP", "111222333444", "3550308")
FILIAL = ("12345678000276", "INDUSTRIA EXEMPLO DIDATICO LTDA FILIAL RJ", "RJ", "77665544", "3304557")

FIM_MES = {"01": "31", "02": "28", "03": "31"}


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
    return _fechar(bloco0, ["C"])


def efd_contrib(mes: str) -> str:
    cnpj, nome, uf, _ie, mun = MATRIZ
    ini, fim = f"01{mes}2026", f"{FIM_MES[mes]}{mes}2026"
    bloco0 = [f"|0000|006|0|||{ini}|{fim}|{nome}|{cnpj}|{uf}|{mun}||00|0|", "|0001|0|", "|0110|1|1|1||"]
    for c, n, u, ie, m in (MATRIZ, FILIAL):
        bloco0.append(f"|0140|EST{c[-6:-2]}|{n}|{c}|{u}|{ie}|{m}|||")
        bloco0 += participantes(mes)[:2]
        bloco0 += produtos(mes, contrib=True)
    bloco0.append(f"|0990|{len(bloco0) + 1}|")
    return _fechar(bloco0, ["A", "C"])


def _fechar(bloco0: list[str], blocos: list[str]) -> str:
    linhas = list(bloco0)
    for b in blocos:
        linhas += [f"|{b}001|1|", f"|{b}990|2|"]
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
