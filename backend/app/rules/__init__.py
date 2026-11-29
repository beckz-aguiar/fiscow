"""Carregador declarativo de pacotes de regras tributárias (YAML)."""

from app.rules.loader import list_rule_packs, load_rule_pack

__all__ = ["list_rule_packs", "load_rule_pack"]
