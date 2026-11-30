"""Pacotes de conferência (alíquotas) em YAML, com edição pelo usuário (Spec 0004, H3).

O pacote original (`rules_packs/*.yaml`, versionado) nunca é sobrescrito. Edições e pacotes novos
ficam em `%LOCALAPPDATA%\\Fiscow\\rules_packs_usuario\\<pack_id>.yaml` e têm prioridade na leitura.
"Restaurar padrão" apaga o arquivo do usuário.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import yaml

from app.config import RULES_PACKS_DIR, USER_DATA_ROOT
from app.domain.models import LegalRulePack


def user_packs_dir() -> Path:
    target = USER_DATA_ROOT / "rules_packs_usuario"
    target.mkdir(parents=True, exist_ok=True)
    return target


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


def _require_fonte(pack: LegalRulePack, path: Path) -> LegalRulePack:
    """Pacotes que acompanham o Fiscow precisam citar a fonte de cada regra (Constituição V §1)."""
    sem_fonte = [r.rule_id for r in pack.regras if not (r.fonte or "").strip()]
    if sem_fonte:
        raise ValueError(
            f"Pacote '{path.name}': regra(s) sem fonte: {', '.join(sem_fonte)}. "
            "Toda regra distribuída com o Fiscow precisa de dispositivo legal, vigência e fonte."
        )
    return pack


def _read_pack(path: Path, origem: str) -> LegalRulePack:
    with path.open("r", encoding="utf-8") as fh:
        raw_data = yaml.safe_load(fh)
    pack = LegalRulePack.model_validate(raw_data).model_copy(update={"origem": origem})
    return _require_fonte(pack, path) if origem == "padrao" else pack


def _user_file(pack_id: str) -> Path | None:
    try:
        return _resolve_pack_file(pack_id, base_dir=user_packs_dir())
    except (FileNotFoundError, ValueError):
        return None


def load_rule_pack(pack_id_or_path: str, base_dir: Path | None = None) -> LegalRulePack:
    """Carrega o pacote: versão editada pelo usuário (se existir) ou a original."""
    if base_dir is None:
        user = _user_file(pack_id_or_path)
        if user is not None:
            return _read_pack(user, "editado")
    return _read_pack(_resolve_pack_file(pack_id_or_path, base_dir=base_dir), "padrao")


def _bundled_packs(root: Path) -> dict[str, LegalRulePack]:
    packs: dict[str, LegalRulePack] = {}
    if not root.exists():
        return packs
    for path in sorted(list(root.glob("*.yaml")) + list(root.glob("*.yml")), key=lambda p: p.name):
        with path.open("r", encoding="utf-8") as fh:
            raw_data = yaml.safe_load(fh)
        if not isinstance(raw_data, dict) or "regras" not in raw_data:
            continue
        pack = _require_fonte(LegalRulePack.model_validate(raw_data), path)
        packs[pack.pack_id] = pack
    return packs


def list_rule_packs(base_dir: Path | None = None) -> list[LegalRulePack]:
    """Pacotes disponíveis (originais + editados/novos do usuário), em ordem de id."""
    packs = _bundled_packs((base_dir or RULES_PACKS_DIR).resolve())
    if base_dir is None:
        for path in sorted(user_packs_dir().glob("*.yaml")):
            try:
                user_pack = _read_pack(path, "editado")
            except (ValueError, yaml.YAMLError):
                continue  # arquivo do usuário inválido nunca derruba a listagem
            origem = "editado" if user_pack.pack_id in packs else "novo"
            packs[user_pack.pack_id] = user_pack.model_copy(update={"origem": origem})
    return [packs[k] for k in sorted(packs)]


def save_user_pack(pack: LegalRulePack) -> LegalRulePack:
    """Valida e grava a versão do usuário (escrita atômica). O original não é tocado."""
    bundled = _bundled_packs(RULES_PACKS_DIR.resolve())
    stamped = pack.model_copy(
        update={
            "editado_em": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "origem": "editado" if pack.pack_id in bundled else "novo",
        }
    )
    # Revalida o conteúdo completo antes de gravar
    LegalRulePack.model_validate(stamped.model_dump())
    target = user_packs_dir() / f"{stamped.pack_id}.yaml"
    tmp = target.with_suffix(".tmp")
    payload = stamped.model_dump(mode="json", exclude={"origem"}, exclude_none=True)
    tmp.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8")
    tmp.replace(target)
    return stamped


def reset_user_pack(pack_id: str) -> bool:
    """Apaga a edição do usuário; devolve True se havia algo para apagar."""
    path = _user_file(pack_id)
    if path is None:
        return False
    path.unlink()
    return True
