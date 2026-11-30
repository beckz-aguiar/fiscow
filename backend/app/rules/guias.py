"""Guias SPED: catálogo oficial extraído dos PDFs + regras de validação editáveis (Spec 0004).

Camadas de regra, da mais baixa para a mais alta prioridade:
1. regras reconhecidas automaticamente no texto do Guia Prático (`rules_packs/guias/*.json`);
2. regras curadas pelo Fiscow (`rules_packs/validacoes_fiscow.yaml`);
3. edições do usuário (`%LOCALAPPDATA%\\Fiscow\\rules_overrides\\validacoes_<sped>.json`), que só
   alteram ativa/severidade/tolerância de regras existentes.
"""

from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

import yaml

from app.config import RULES_PACKS_DIR, USER_DATA_ROOT
from app.domain.guias import (
    SPED_NAMES,
    GuiaRegistroResumo,
    GuiaRegra,
    GuiaResumo,
    GuiaSped,
    RegraEdicao,
    SpedKind,
)

SPED_KINDS: tuple[SpedKind, ...] = ("efd_icms_ipi", "efd_contribuicoes")
_SAFE_SPED = re.compile(r"^efd_(icms_ipi|contribuicoes)$")


def overrides_dir() -> Path:
    target = USER_DATA_ROOT / "rules_overrides"
    target.mkdir(parents=True, exist_ok=True)
    return target


def _check_sped(sped: str) -> SpedKind:
    if not _SAFE_SPED.match(sped):
        raise ValueError("Tipo de SPED desconhecido.")
    return sped  # type: ignore[return-value]


def _describe(rule: GuiaRegra) -> tuple[str, str]:
    """Título e explicação em linguagem simples para regras extraídas do Guia."""
    campo = f"{rule.registro}.{rule.campo}"
    if rule.tipo == "valores_validos":
        lista = ", ".join(rule.valores)
        return (
            f"{campo}: só valores da tabela do Guia",
            f"O campo {rule.campo} do registro {rule.registro} aceita apenas: {lista}.",
        )
    if rule.tipo == "soma_filhos":
        return (
            f"{campo} = soma de {rule.campo_filho} dos {rule.filho}",
            f"O valor de {rule.campo} no {rule.registro} deve ser igual à soma de "
            f"{rule.campo_filho} dos registros {rule.filho} logo abaixo dele.",
        )
    if rule.tipo == "referencia":
        return (
            f"{campo} precisa existir no {rule.registro_ref}",
            f"O código informado em {rule.campo} deve estar cadastrado no registro "
            f"{rule.registro_ref} (campo {rule.campo_ref}).",
        )
    if rule.tipo == "maior_que_zero":
        return (f"{campo} maior que zero", f"O campo {rule.campo} deve ser maior que zero.")
    if rule.tipo == "ate_fim_periodo":
        return (
            f"{campo} dentro do período",
            f"A data em {rule.campo} não pode ser posterior ao fim do período (DT_FIN do 0000).",
        )
    return (rule.id, "")


@lru_cache(maxsize=4)
def load_guia(sped: str, base_dir: Path | None = None) -> GuiaSped:
    """Catálogo oficial (registros, campos e regras reconhecidas) de um SPED."""
    kind = _check_sped(sped)
    path = (base_dir or RULES_PACKS_DIR) / "guias" / f"{kind}.json"
    if not path.is_file():
        raise FileNotFoundError(f"Guia do {SPED_NAMES[kind]} não encontrado.")
    guia = GuiaSped.model_validate_json(path.read_text(encoding="utf-8"))
    for registro in guia.registros:
        for rule in registro.regras:
            textos = {c.nome: c.regras_texto for c in registro.campos}
            rule.texto_oficial = textos.get(rule.campo, "")
            rule.titulo, rule.explicacao = _describe(rule)
            # REG sempre tem o valor fixo do próprio registro: regra sem utilidade prática
            if rule.campo == "REG":
                rule.ativa = False
    return guia


@lru_cache(maxsize=4)
def _fiscow_rules(sped: str, base_dir: Path | None = None) -> tuple[GuiaRegra, ...]:
    path = (base_dir or RULES_PACKS_DIR) / "validacoes_fiscow.yaml"
    if not path.is_file():
        return ()
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return tuple(GuiaRegra.model_validate({**r, "origem": "fiscow"}) for r in data.get(sped, []))


def _overrides_path(sped: SpedKind) -> Path:
    return overrides_dir() / f"validacoes_{sped}.json"


def load_overrides(sped: str) -> dict[str, RegraEdicao]:
    path = _overrides_path(_check_sped(sped))
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return {k: RegraEdicao.model_validate(v) for k, v in raw.items()}
    except (ValueError, TypeError):
        return {}


def effective_rules(sped: str) -> list[GuiaRegra]:
    """Todas as regras do SPED com as edições do usuário aplicadas (ordem determinística)."""
    guia = load_guia(sped)
    overrides = load_overrides(sped)
    rules = [r.model_copy() for r in _fiscow_rules(sped)]
    rules += [r.model_copy() for reg in guia.registros for r in reg.regras]
    for rule in rules:
        edit = overrides.get(rule.id)
        if edit is None:
            continue
        if edit.ativa is not None:
            rule.ativa = edit.ativa
        if edit.severidade is not None:
            rule.severidade = edit.severidade
        if edit.tolerancia is not None:
            rule.tolerancia = edit.tolerancia
        rule.editada = True
    return rules


def rules_fingerprint(sped: str) -> str:
    """Impressão digital das regras efetivas: muda quando o usuário edita alguma regra."""
    payload = json.dumps(
        [(r.id, r.ativa, r.severidade, r.tolerancia) for r in effective_rules(sped) if r.ativa],
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def save_overrides(sped: str, edicoes: dict[str, RegraEdicao]) -> list[GuiaRegra]:
    """Mescla edições do usuário (somente para regras existentes) e grava de forma atômica."""
    kind = _check_sped(sped)
    known = {r.id for r in effective_rules(kind)}
    unknown = sorted(set(edicoes) - known)
    if unknown:
        raise ValueError(f"Regras desconhecidas: {', '.join(unknown[:5])}.")
    current = load_overrides(kind)
    current.update(edicoes)
    clean = {
        k: v.model_dump(exclude_none=True)
        for k, v in sorted(current.items())
        if v.model_dump(exclude_none=True)
    }
    path = _overrides_path(kind)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(clean, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    return effective_rules(kind)


def reset_overrides(sped: str) -> None:
    _overrides_path(_check_sped(sped)).unlink(missing_ok=True)


def guia_resumos(blocos_por_sped: dict[str, list[dict[str, str]]]) -> list[GuiaResumo]:
    resumos: list[GuiaResumo] = []
    for kind in SPED_KINDS:
        guia = load_guia(kind)
        rules = effective_rules(kind)
        resumos.append(
            GuiaResumo(
                sped=kind,
                nome=SPED_NAMES[kind],
                versao_guia=guia.versao_guia,
                fonte=guia.fonte,
                total_registros=len(guia.registros),
                total_campos=sum(len(r.campos) for r in guia.registros),
                total_regras=len(rules),
                regras_editadas=sum(1 for r in rules if r.editada),
                blocos=blocos_por_sped.get(kind, []),
            )
        )
    return resumos


def registro_resumos(sped: str, query: str = "") -> list[GuiaRegistroResumo]:
    guia = load_guia(sped)
    q = query.strip().lower()
    out: list[GuiaRegistroResumo] = []
    for reg in guia.registros:
        if (
            q
            and q not in reg.codigo.lower()
            and q not in reg.titulo.lower()
            and not any(q in c.nome.lower() for c in reg.campos)
        ):
            continue
        out.append(
            GuiaRegistroResumo(
                codigo=reg.codigo,
                titulo=reg.titulo,
                nivel=reg.nivel,
                bloco=reg.codigo[:1],
                campos=len(reg.campos),
                regras=len(reg.regras),
            )
        )
    return out
