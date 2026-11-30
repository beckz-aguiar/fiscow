"""Benchmark com dados sintéticos (Spec 0016, B-255; capítulo 51 do PRODUCT_SPECIFICATION).

Gera um banco SQLite **fictício e determinístico** (sem sorteio: os valores saem de fórmulas sobre o
número da linha) e executa a cadeia de ferramentas do Estúdio, medindo o tempo de cada etapa e o
pico de memória do processo. Nenhum dado real é usado.

Uso (a partir da pasta backend, com o ambiente virtual do projeto):

    .venv\\Scripts\\python.exe ..\\scripts\\benchmark_sintetico.py --linhas 1000000

Saída: tabela com o tempo por etapa, o total e o pico de memória. Use ``--json`` para gravar o
resultado (ex.: para comparar versões).
"""

from __future__ import annotations

import argparse
import json
import platform
import sqlite3
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

from app import __version__  # noqa: E402
from app.domain.models import GraphDefinition  # noqa: E402
from app.engine.executor import execute_graph  # noqa: E402

UFS = ["SP", " rj", "MG ", "pr", "SC", "RS", "BA", "PE", "GO", "DF"]
EMPRESAS = [f"Empresa Ficticia {i:02d}" for i in range(40)]


def gerar_banco(path: Path, linhas: int, lote: int = 200_000) -> None:
    with sqlite3.connect(path) as conn:
        conn.execute(
            "CREATE TABLE vendas (empresa TEXT, fornecedor TEXT, valor REAL, qtd INTEGER, uf TEXT,"
            " cfop TEXT, descricao TEXT)"
        )
        for inicio in range(0, linhas, lote):
            fim = min(inicio + lote, linhas)
            conn.executemany(
                "INSERT INTO vendas VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    (
                        EMPRESAS[i % len(EMPRESAS)],
                        f"Fornecedor {i % 997:03d}",
                        round(((i * 7919) % 100_000) / 100, 2),
                        1 + (i * 31) % 50,
                        UFS[i % len(UFS)],
                        "5102" if i % 3 else "6102",
                        f"Produto {i % 5000} lote {i % 13}",
                    )
                    for i in range(inicio, fim)
                ),
            )


def _no(nid: str, tipo: str, config: dict[str, Any]) -> dict[str, Any]:
    return {"id": nid, "type": tipo, "label": nid, "config": config}


def cadeia(db: Path) -> GraphDefinition:
    nos = [
        _no(
            "entrada",
            "ingest_database",
            {"engine": "sqlite", "db_path": str(db), "table": "vendas"},
        ),
        _no(
            "limpeza",
            "data_cleaning",
            {
                "operacoes": [
                    {"tipo": "aparar_espacos", "colunas": ["uf"]},
                    {"tipo": "caixa", "colunas": ["uf"], "modo": "maiusculas"},
                ]
            },
        ),
        _no(
            "formula",
            "formula",
            {"formulas": [{"coluna": "total", "tipo": "decimal", "expressao": "[valor] * [qtd]"}]},
        ),
        _no(
            "filtro",
            "audit_filter",
            {
                "logica": "ou",
                "conditions": [
                    {"campo": "uf", "operador": "eq", "valor": "SP"},
                    {"campo": "total", "operador": "gte", "valor": 2500},
                ],
            },
        ),
        _no("ordenar", "sort_rows", {"ordenacao": [{"coluna": "total", "direcao": "desc"}]}),
        _no(
            "ranking",
            "rank_rows",
            {
                "coluna": "total",
                "direcao": "desc",
                "nome_coluna": "posicao",
                "empate": "competicao",
            },
        ),
        _no(
            "colunas",
            "select_columns",
            {
                "colunas": [{"nome": "posicao"}, {"nome": "empresa"}, {"nome": "total"}],
                "manter_novas": False,
            },
        ),
        _no(
            "resumo",
            "group_aggregate",
            {
                "group_by": ["empresa"],
                "agregacoes": [
                    {"coluna": "total", "operacao": "soma", "nome": "soma_total"},
                    {"coluna": "", "operacao": "contagem", "nome": "linhas"},
                ],
            },
        ),
    ]
    ids = [n["id"] for n in nos]
    arestas = [
        {"id": f"e{i}", "source": a, "target": b}
        for i, (a, b) in enumerate(zip(ids, ids[1:], strict=False))
    ]
    return GraphDefinition.model_validate(
        {"graph_id": "benchmark", "name": "Benchmark sintético", "nodes": nos, "edges": arestas}
    )


def pico_memoria_mb() -> float | None:
    """Pico do conjunto de trabalho do processo (Windows) ou maxrss (Linux/macOS)."""
    if platform.system() == "Windows":
        import ctypes
        from ctypes import wintypes

        class Contadores(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        psapi = ctypes.WinDLL("psapi")
        kernel32 = ctypes.WinDLL("kernel32")
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(Contadores),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        c = Contadores()
        c.cb = ctypes.sizeof(Contadores)
        if psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(c), c.cb):
            return c.PeakWorkingSetSize / 1024 / 1024
        return None
    try:
        import resource

        maxrss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return maxrss / 1024 / 1024 if platform.system() == "Darwin" else maxrss / 1024
    except ImportError:
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--linhas", type=int, default=200_000, help="linhas do banco sintético")
    parser.add_argument("--json", type=Path, help="grava o resultado neste arquivo JSON")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="fiscow_bench_") as tmp:
        pasta = Path(tmp)
        db = pasta / "sintetico.db"
        t0 = time.perf_counter()
        gerar_banco(db, args.linhas)
        geracao = time.perf_counter() - t0
        tamanho_mb = db.stat().st_size / 1024 / 1024

        t0 = time.perf_counter()
        run = execute_graph(cadeia(db), runs_dir=pasta / "runs")
        total = time.perf_counter() - t0

    etapas = [
        {
            "etapa": nid,
            "entrada": run.nodes[nid].input_count,
            "saida": run.nodes[nid].approved_count,
            "ms": run.nodes[nid].duration_ms,
        }
        for nid in run.execution_order
    ]
    resultado = {
        "fiscow": __version__,
        "linhas": args.linhas,
        "banco_mb": round(tamanho_mb, 1),
        "geracao_s": round(geracao, 2),
        "total_s": round(total, 2),
        "pico_memoria_mb": round(pico_memoria_mb() or 0, 0),
        "python": platform.python_version(),
        "sistema": f"{platform.system()} {platform.release()}",
        "etapas": etapas,
    }

    print(f"Fiscow {__version__} · {args.linhas:,} linhas · banco de {tamanho_mb:.1f} MB")
    print(f"{'Etapa':<10} {'Entrada':>12} {'Saída':>12} {'Tempo (s)':>10}")
    for e in etapas:
        print(f"{e['etapa']:<10} {e['entrada']:>12,} {e['saida']:>12,} {e['ms'] / 1000:>10.2f}")
    pico = resultado["pico_memoria_mb"]
    print(f"Total da execução: {total:.2f} s · pico de memória: {pico:.0f} MB")
    if args.json:
        args.json.write_text(json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
