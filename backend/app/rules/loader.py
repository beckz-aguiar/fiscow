"""Carregamento e validação Pydantic v2 de pacotes YAML em rules_packs/."""

from __future__ import annotations

from pathlib import Path

import yaml

from app.config import RULES_PACKS_DIR
from app.domain.models import LegalRulePack


def _resolve_pack_file(pack_id_or_path: str, base_dir: Path | None = None) -> Path:
    root = (base_dir or RULES_PACKS_DIR).resolve()
    cleaned = pack_id_or_path.strip()
    if not cleaned:
        raise ValueError("Identificador do pacote de regras não pode ser vazio.")

    candidate = Path(cleaned)
    if candidate.suffix.lower() not in {".yaml", ".yml"}:
        candidate = root / f"{cleaned}.yaml"
    elif not candidate.is_absolute():
        candidate = root / candidate

    resolved = candidate.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(
            f"Caminho de pacote de regras fora do diretório permitido: '{pack_id_or_path}'."
        ) from exc

    if not resolved.is_file():
        raise FileNotFoundError(f"Pacote de regras não encontrado: {resolved.name}")
    return resolved


def load_rule_pack(pack_id_or_path: str, base_dir: Path | None = None) -> LegalRulePack:
    """Carrega e valida um pacote declarativo de regras fiscais em YAML."""
    pack_path = _resolve_pack_file(pack_id_or_path, base_dir=base_dir)
    with pack_path.open("r", encoding="utf-8") as fh:
        raw_data = yaml.safe_load(fh)
    return LegalRulePack.model_validate(raw_data)


def list_rule_packs(base_dir: Path | None = None) -> list[LegalRulePack]:
    """Lista deterministicamente todos os pacotes YAML válidos disponíveis."""
    root = (base_dir or RULES_PACKS_DIR).resolve()
    if not root.exists():
        return []

    packs: list[LegalRulePack] = []
    for path in sorted(list(root.glob("*.yaml")) + list(root.glob("*.yml")), key=lambda p: p.name):
        with path.open("r", encoding="utf-8") as fh:
            raw_data = yaml.safe_load(fh)
        if not isinstance(raw_data, dict) or "regras" not in raw_data:
            continue
        packs.append(LegalRulePack.model_validate(raw_data))
    return packs
