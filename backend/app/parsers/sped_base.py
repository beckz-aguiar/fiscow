"""Base estrutural para futuros parsers determinísticos de arquivos SPED TXT (EFD)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import polars as pl


@dataclass(frozen=True)
class SpedLineRecord:
    """Representa uma linha estruturada de um arquivo SPED delimitado por pipe (`|`)."""

    line_number: int
    register_code: str
    fields: tuple[str, ...]


class BaseSpedParser(ABC):
    """Contrato base para implementação incremental de parsers EFD ICMS/IPI e Contribuições."""

    encoding: str = "latin-1"

    def iter_records(self, file_path: Path) -> list[SpedLineRecord]:
        """Faz a leitura determinística de linhas SPED no padrão `|REG|campo1|...|`."""
        records: list[SpedLineRecord] = []
        with file_path.open("r", encoding=self.encoding, errors="replace") as fh:
            for idx, raw_line in enumerate(fh, start=1):
                stripped = raw_line.strip()
                if not stripped.startswith("|") or not stripped.endswith("|"):
                    continue
                parts = stripped.strip("|").split("|")
                if not parts:
                    continue
                records.append(
                    SpedLineRecord(
                        line_number=idx,
                        register_code=parts[0],
                        fields=tuple(parts[1:]),
                    )
                )
        return records

    @abstractmethod
    def parse_to_polars(self, file_path: Path) -> dict[str, pl.DataFrame]:
        """Converte registros SPED selecionados (ex.: C100, C170, C190) em DataFrames Polars."""
