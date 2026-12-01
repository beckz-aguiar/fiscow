"""Benchmark do Raio-X do imposto (Spec 0017, T-020; metas RNF-001).

Gera notas fiscais (XML) **fictícias e determinísticas** e mede o tempo até o primeiro gráfico
("Como está"): leitura + conferências (fluxo automático) + fatias + layout do Sankey.
Nenhum dado real é usado.

Uso (a partir da pasta backend):

    .venv\\Scripts\\python.exe ..\\scripts\\benchmark_raiox.py --notas 1 1000 --itens 5
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

from app.engine.executor import execute_graph  # noqa: E402
from app.engine.raiox.fluxo import montar_fluxo_raiox  # noqa: E402
from app.engine.raiox.layout import calcular_layout  # noqa: E402
from app.engine.raiox.servico import fatias_da_execucao  # noqa: E402

NS = "http://www.portalfiscal.inf.br/nfe"
UFS = ["SP", "SP", "RJ", "MG", "PR", "BA", "PE", "GO"]


def _item(n: int, i: int) -> tuple[str, int]:
    """(XML do item, valor em centavos). ICMS 18% (às vezes 17%, para ter divergências)."""
    valor = 1000 + ((n * 31 + i * 17) % 9000)
    aliq = 17 if (n + i) % 11 == 0 else 18
    v = valor / 100
    icms = round(v * aliq / 100, 2)
    pis, cofins = round(v * 0.0165, 2), round(v * 0.076, 2)
    xml = (
        f"<prod><cProd>P{(n * 7 + i) % 300:03d}</cProd><xProd>Produto fictício {i}</xProd>"
        f"<NCM>8443993{i % 10}</NCM><CFOP>{'5102' if (n % 3) else '6102'}</CFOP>"
        f"<vProd>{v:.2f}</vProd></prod><imposto>"
        f"<ICMS><ICMS00><orig>0</orig><CST>00</CST><vBC>{v:.2f}</vBC><pICMS>{aliq}.00</pICMS>"
        f"<vICMS>{icms:.2f}</vICMS></ICMS00></ICMS>"
        f"<PIS><PISAliq><CST>01</CST><vBC>{v:.2f}</vBC><pPIS>1.65</pPIS><vPIS>{pis:.2f}</vPIS>"
        f"</PISAliq></PIS><COFINS><COFINSAliq><CST>01</CST><vBC>{v:.2f}</vBC>"
        f"<pCOFINS>7.60</pCOFINS><vCOFINS>{cofins:.2f}</vCOFINS></COFINSAliq></COFINS>"
        "</imposto>"
    )
    return xml, valor


def gerar_lote(pasta: Path, notas: int, itens: int) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    for n in range(notas):
        dets, total = [], 0
        for i in range(1, itens + 1):
            xml, valor = _item(n, i)
            dets.append(f'<det nItem="{i}">{xml}</det>')
            total += valor
        chave = f"35260312345678000195550010{n:09d}1{n:08d}"[:44].ljust(44, "0")
        uf = "SP" if n % 3 else UFS[n % len(UFS)]
        doc = (
            f'<?xml version="1.0" encoding="UTF-8"?><nfeProc xmlns="{NS}" versao="4.00"><NFe>'
            f'<infNFe Id="NFe{chave}" versao="4.00"><ide><serie>1</serie><nNF>{n + 1}</nNF>'
            "<dhEmi>2026-03-10T10:00:00-03:00</dhEmi><tpNF>1</tpNF><finNFe>1</finNFe></ide>"
            "<emit><CNPJ>12345678000195</CNPJ><xNome>EMPRESA FICTICIA</xNome>"
            "<enderEmit><UF>SP</UF></enderEmit><CRT>3</CRT></emit>"
            f"<dest><CNPJ>98765432{n % 50:04d}10</CNPJ><xNome>CLIENTE FICTICIO {n % 50}</xNome>"
            f"<enderDest><UF>{uf}</UF></enderDest></dest>{''.join(dets)}"
            f"<total><ICMSTot><vProd>{total / 100:.2f}</vProd><vNF>{total / 100:.2f}</vNF>"
            "</ICMSTot></total></infNFe></NFe><protNFe versao=\"4.00\"><infProt>"
            f"<chNFe>{chave}</chNFe><cStat>100</cStat></infProt></protNFe></nfeProc>"
        )
        (pasta / f"nfe_{n:06d}.xml").write_text(doc, encoding="utf-8")


def medir(notas: int, itens: int) -> dict[str, float]:
    with tempfile.TemporaryDirectory(prefix="fiscow_raiox_") as tmp:
        base = Path(tmp)
        gerar_lote(base / "lote", notas, itens)
        t0 = time.perf_counter()
        run = execute_graph(
            montar_fluxo_raiox(str(base / "lote"), "12345678000195", "nao_cumulativo"),
            runs_dir=base / "runs",
        )
        t1 = time.perf_counter()
        df, _ = fatias_da_execucao(base / "runs" / f"{run.run_id}.duckdb")
        t2 = time.perf_counter()
        layout = calcular_layout(df, "operacao", "declarado")
        t3 = time.perf_counter()
        assert layout.nos, "o gráfico não pode sair vazio"
    return {
        "execucao": t1 - t0,
        "fatias": t2 - t1,
        "layout": t3 - t2,
        "total": t3 - t0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--notas", type=int, nargs="+", default=[1, 1000])
    parser.add_argument("--itens", type=int, default=5)
    args = parser.parse_args()
    print(f"{'Notas':>7} {'Itens':>7} {'Execução':>9} {'Fatias':>8} {'Layout':>8} {'Total':>8}")
    for n in args.notas:
        r = medir(n, args.itens)
        print(
            f"{n:>7} {n * args.itens:>7} {r['execucao']:>8.2f}s {r['fatias']:>7.2f}s "
            f"{r['layout']:>7.2f}s {r['total']:>7.2f}s"
        )


if __name__ == "__main__":
    main()
