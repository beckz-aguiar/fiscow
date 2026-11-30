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
    DOC_NAMES,
    SPED_NAMES,
    GuiaRegistroResumo,
    GuiaRegra,
    GuiaResumo,
    GuiaSped,
    RegraEdicao,
    SpedKind,
)

SPED_KINDS: tuple[SpedKind, ...] = (
    "efd_icms_ipi",
    "efd_contribuicoes",
    "ecd",
    "ecf",
    "efd_reinf",
    "e_financeira",
)
_SAFE_SPED = re.compile(r"^(efd_icms_ipi|efd_contribuicoes|ecd|ecf|efd_reinf|e_financeira)$")

#: Séries de eventos (escriturações em XML): agrupam os eventos como "blocos" na consulta
SERIES_EVENTOS: dict[str, dict[str, str]] = {
    "efd_reinf": {
        "1": "Tabelas (R-1000): dados do contribuinte, entidades ligadas e processos",
        "2": "Contribuição previdenciária (R-2000): retenções sobre serviços e receitas",
        "3": "Espetáculos desportivos (R-3000)",
        "4": "Retenções na fonte (R-4000): IR, CSLL, PIS e COFINS sobre pagamentos",
        "9": "Totalizadores e exclusões (R-9000)",
    },
    "e_financeira": {
        "C": "Cadastros: declarante, intermediários e patrocinados",
        "A": "Abertura e fechamento da e-Financeira",
        "M": "Movimentação: operações financeiras e previdência privada",
        "X": "Exclusões",
    },
}


def guias_atualizados_dir() -> Path:
    """Catálogos baixados pelo botão "Atualizar" ficam aqui; têm prioridade sobre os embutidos."""
    target = USER_DATA_ROOT / "guias_atualizados"
    target.mkdir(parents=True, exist_ok=True)
    return target


def bloco_de(sped: str, codigo: str) -> str:
    """Bloco (registros) ou série (eventos) a que um código pertence."""
    if sped == "efd_reinf":
        return codigo[2:3] if codigo.startswith("R-") else "?"
    if sped == "e_financeira":
        nome = codigo.lower()
        if "exclusao" in nome:
            return "X"
        if "cad" in nome:
            return "C"
        if "abertura" in nome or "fechamento" in nome:
            return "A"
        return "M"
    return codigo[:1]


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


def _read_catalog(kind: SpedKind, base_dir: Path | None) -> GuiaSped:
    if base_dir is None:
        atualizado = guias_atualizados_dir() / f"{kind}.json"
        if atualizado.is_file():
            try:
                guia = GuiaSped.model_validate_json(atualizado.read_text(encoding="utf-8"))
                return guia.model_copy(update={"origem": "atualizado"})
            except ValueError:
                pass  # arquivo corrompido: volta ao catálogo embutido
    path = (base_dir or RULES_PACKS_DIR) / "guias" / f"{kind}.json"
    if not path.is_file():
        raise FileNotFoundError(f"Guia do {SPED_NAMES[kind]} não encontrado.")
    return GuiaSped.model_validate_json(path.read_text(encoding="utf-8"))


def reload_guias() -> None:
    """Esquece os catálogos em memória (após atualizar ou restaurar um Guia)."""
    from app.parsers.sped_layout import load_layout  # import tardio: evita ciclo

    load_guia.cache_clear()
    load_layout.cache_clear()


@lru_cache(maxsize=8)
def load_guia(sped: str, base_dir: Path | None = None) -> GuiaSped:
    """Catálogo oficial (registros, campos e regras reconhecidas) de um SPED.

    Usa o catálogo atualizado pelo usuário (botão "Atualizar") quando existe; senão, o embutido.
    """
    kind = _check_sped(sped)
    guia = _read_catalog(kind, base_dir)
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


def blocos_do_guia(kind: str, layout_blocos: dict[str, str] | None = None) -> list[dict[str, str]]:
    """Blocos (ou séries de eventos) com nome, para a visão geral."""
    guia = load_guia(kind)
    if kind in SERIES_EVENTOS:
        nomes = SERIES_EVENTOS[kind]
    elif layout_blocos:
        nomes = layout_blocos
    else:
        nomes = guia.blocos
    presentes = {bloco_de(kind, r.codigo) for r in guia.registros}
    return [{"bloco": b, "nome": n, "descricao": ""} for b, n in nomes.items() if b in presentes]


def guia_resumos(blocos_por_sped: dict[str, list[dict[str, str]]]) -> list[GuiaResumo]:
    resumos: list[GuiaResumo] = []
    for kind in SPED_KINDS:
        guia = load_guia(kind)
        rules = effective_rules(kind)
        resumos.append(
            GuiaResumo(
                sped=kind,
                nome=SPED_NAMES[kind],
                documento=DOC_NAMES[kind],
                formato=guia.formato,
                versao_guia=guia.versao_guia,
                url_fonte=guia.url_fonte,
                extraido_em=guia.extraido_em,
                origem=guia.origem,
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
                bloco=bloco_de(sped, reg.codigo),
                campos=len(reg.campos),
                regras=len(reg.regras),
            )
        )
    return out


def guia_fingerprint(sped: str) -> str:
    """Muda quando o catálogo em uso muda (atualização ou restauração do Guia)."""
    guia = load_guia(sped)
    return hashlib.sha256(
        f"{guia.versao_guia}|{guia.sha256_pdf}|{guia.origem}".encode()
    ).hexdigest()[:12]
