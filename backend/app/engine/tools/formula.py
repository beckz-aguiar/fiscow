"""Ferramenta Fórmula: cria ou recalcula colunas com expressões no estilo Excel em português.

Sintaxe (Spec 0009, H2):

* colunas entre colchetes: ``[Valor Total]``
* números com vírgula ou ponto (``1,5`` ou ``1.5``), textos entre aspas (``"SP"``), VERDADEIRO/FALSO
* operadores: ``+ - * / ^``, ``&`` (junta textos), ``= <> > < >= <=``
* funções separadas por ``;``: ``SE(cond; se_verdadeiro; se_falso)``, ``E(...)``, ``OU(...)``,
  ``NAO(x)``, ``CONCATENAR(...)``, ``MAIUSCULA(t)``, ``MINUSCULA(t)``, ``ARRUMAR(t)``,
  ``ESQUERDA(t; n)``, ``DIREITA(t; n)``, ``TAMANHO(t)``, ``CONTEM(t; trecho)``,
  ``SUBSTITUIR(t; de; para)``, ``TEXTO(x)``, ``NUMERO(x)``, ``ARRED(x; casas)``, ``ABS(x)``,
  ``VAZIO(x)``, ``NULO()``

A expressão é lida por um analisador próprio e vira uma expressão do Polars: nada é executado como
código. Não há funções de data/hora atuais (o resultado precisa ser reproduzível).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

import polars as pl

from app.engine.tools import TIPOS, cast_checked

# --------------------------------------------------------------------------- análise léxica
TOKEN_RE = re.compile(
    r"""
    (?P<ws>\s+)
  | (?P<col>\[[^\]]+\])
  | (?P<str>"(?:[^"]|"")*")
  | (?P<num>\d+(?:[.,]\d+)?)
  | (?P<op><=|>=|<>|[-+*/^&=<>();])
  | (?P<name>[A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ0-9_.]*)
    """,
    re.VERBOSE,
)


class FormulaError(ValueError):
    """Erro de escrita ou de tipos na fórmula, com mensagem para o usuário."""


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    pos: int


def _tokens(texto: str) -> list[Token]:
    out: list[Token] = []
    pos = 0
    while pos < len(texto):
        m = TOKEN_RE.match(texto, pos)
        if not m:
            raise FormulaError(f"Caractere inesperado '{texto[pos]}' na posição {pos + 1}.")
        kind = m.lastgroup or ""
        if kind != "ws":
            out.append(Token(kind, m.group(), pos))
        pos = m.end()
    return out


def _fold(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return sem_acento.upper().replace(".", "")


# --------------------------------------------------------------------------- análise sintática
class _Parser:
    def __init__(self, texto: str, colunas: set[str]) -> None:
        self.tokens = _tokens(texto)
        self.i = 0
        self.colunas = colunas
        self.usadas: list[str] = []

    def _peek(self) -> Token | None:
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def _take(self, value: str | None = None) -> Token:
        tok = self._peek()
        if tok is None:
            raise FormulaError("A fórmula terminou antes do esperado.")
        if value is not None and tok.value != value:
            raise FormulaError(
                f"Esperava '{value}' na posição {tok.pos + 1}, encontrei '{tok.value}'."
            )
        self.i += 1
        return tok

    def parse(self) -> pl.Expr:
        if not self.tokens:
            raise FormulaError("Escreva uma fórmula.")
        expr = self._comparacao()
        sobra = self._peek()
        if sobra is not None:
            raise FormulaError(f"Trecho inesperado '{sobra.value}' na posição {sobra.pos + 1}.")
        return expr

    def _comparacao(self) -> pl.Expr:
        left = self._concat()
        tok = self._peek()
        if tok and tok.value in {"=", "<>", ">", "<", ">=", "<="}:
            self._take()
            right = self._concat()
            return {
                "=": left.eq(right),
                "<>": left.ne(right),
                ">": left.gt(right),
                "<": left.lt(right),
                ">=": left.ge(right),
                "<=": left.le(right),
            }[tok.value]
        return left

    def _concat(self) -> pl.Expr:
        parts = [self._soma()]
        while (tok := self._peek()) and tok.value == "&":
            self._take()
            parts.append(self._soma())
        if len(parts) == 1:
            return parts[0]
        return pl.concat_str([p.cast(pl.Utf8) for p in parts], ignore_nulls=True)

    def _soma(self) -> pl.Expr:
        expr = self._termo()
        while (tok := self._peek()) and tok.value in {"+", "-"}:
            self._take()
            right = self._termo()
            expr = expr + right if tok.value == "+" else expr - right
        return expr

    def _termo(self) -> pl.Expr:
        expr = self._potencia()
        while (tok := self._peek()) and tok.value in {"*", "/"}:
            self._take()
            right = self._potencia()
            if tok.value == "*":
                expr = expr * right
            else:
                # Divisão por zero resulta em vazio (e não em infinito)
                expr = pl.when(right == 0).then(None).otherwise(expr.cast(pl.Float64) / right)
        return expr

    def _potencia(self) -> pl.Expr:
        base = self._unario()
        if (tok := self._peek()) and tok.value == "^":
            self._take()
            return base.cast(pl.Float64).pow(self._unario())
        return base

    def _unario(self) -> pl.Expr:
        if (tok := self._peek()) and tok.value == "-":
            self._take()
            return -self._unario()
        return self._primario()

    def _primario(self) -> pl.Expr:
        tok = self._take()
        if tok.kind == "num":
            texto = tok.value.replace(",", ".")
            return pl.lit(float(texto)) if "." in texto else pl.lit(int(texto))
        if tok.kind == "str":
            return pl.lit(tok.value[1:-1].replace('""', '"'), dtype=pl.Utf8)
        if tok.kind == "col":
            nome = tok.value[1:-1].strip()
            if nome not in self.colunas:
                raise FormulaError(
                    f"A coluna [{nome}] não existe nos dados que chegam a esta ferramenta."
                )
            self.usadas.append(nome)
            return pl.col(nome)
        if tok.value == "(":
            expr = self._comparacao()
            self._take(")")
            return expr
        if tok.kind == "name":
            nome = _fold(tok.value)
            if nome in {"VERDADEIRO", "FALSO"}:
                return pl.lit(nome == "VERDADEIRO")
            if (nxt := self._peek()) and nxt.value == "(":
                return self._funcao(nome, tok)
            raise FormulaError(
                f"'{tok.value}' não é uma função nem uma coluna. Colunas vão entre colchetes: [{tok.value}]."
            )
        raise FormulaError(f"Trecho inesperado '{tok.value}' na posição {tok.pos + 1}.")

    def _argumentos(self) -> list[pl.Expr]:
        self._take("(")
        args: list[pl.Expr] = []
        if (tok := self._peek()) and tok.value == ")":
            self._take()
            return args
        while True:
            args.append(self._comparacao())
            tok = self._take()
            if tok.value == ")":
                return args
            if tok.value != ";":
                raise FormulaError(f"Separe os argumentos com ';' (posição {tok.pos + 1}).")

    def _funcao(self, nome: str, tok: Token) -> pl.Expr:
        args = self._argumentos()
        spec = FUNCOES.get(nome)
        if spec is None:
            raise FormulaError(
                f"Função desconhecida: {tok.value}. Veja a lista de funções disponíveis."
            )
        minimo, maximo, fn = spec
        if not (minimo <= len(args) <= maximo):
            esperado = str(minimo) if minimo == maximo else f"de {minimo} a {maximo}"
            raise FormulaError(f"{nome} espera {esperado} argumento(s); recebeu {len(args)}.")
        result: pl.Expr = fn(args)
        return result


def _texto(e: pl.Expr) -> pl.Expr:
    return e.cast(pl.Utf8)


def _numero(e: pl.Expr) -> pl.Expr:
    return e.cast(pl.Float64, strict=False)


def _e(args: list[pl.Expr]) -> pl.Expr:
    out = args[0]
    for a in args[1:]:
        out = out & a
    return out


def _ou(args: list[pl.Expr]) -> pl.Expr:
    out = args[0]
    for a in args[1:]:
        out = out | a
    return out


MUITOS = 64
FUNCOES: dict[str, tuple[int, int, Any]] = {
    "SE": (2, 3, lambda a: pl.when(a[0]).then(a[1]).otherwise(a[2] if len(a) > 2 else None)),
    "E": (1, MUITOS, _e),
    "OU": (1, MUITOS, _ou),
    "NAO": (1, 1, lambda a: ~a[0]),
    "CONCATENAR": (1, MUITOS, lambda a: pl.concat_str([_texto(x) for x in a], ignore_nulls=True)),
    "MAIUSCULA": (1, 1, lambda a: _texto(a[0]).str.to_uppercase()),
    "MINUSCULA": (1, 1, lambda a: _texto(a[0]).str.to_lowercase()),
    "ARRUMAR": (1, 1, lambda a: _texto(a[0]).str.strip_chars().str.replace_all(r"\s+", " ")),
    "ESQUERDA": (2, 2, lambda a: _texto(a[0]).str.slice(0, a[1].cast(pl.Int64))),
    "DIREITA": (2, 2, lambda a: _texto(a[0]).str.slice(-a[1].cast(pl.Int64))),
    "TAMANHO": (1, 1, lambda a: _texto(a[0]).str.len_chars()),
    "CONTEM": (2, 2, lambda a: _texto(a[0]).str.contains(a[1], literal=True)),
    "SUBSTITUIR": (3, 3, lambda a: _texto(a[0]).str.replace_all(a[1], a[2], literal=True)),
    "TEXTO": (1, 1, lambda a: _texto(a[0])),
    "NUMERO": (1, 1, lambda a: _numero(_texto(a[0]).str.replace(",", "."))),
    "ARRED": (1, 2, lambda a: _numero(a[0]).round(0 if len(a) == 1 else _inteiro_literal(a[1]))),
    "ABS": (1, 1, lambda a: a[0].abs()),
    "VAZIO": (1, 1, lambda a: a[0].is_null() | (_texto(a[0]).str.strip_chars() == "")),
    "NULO": (0, 0, lambda a: pl.lit(None)),
}


def _inteiro_literal(e: pl.Expr) -> int:
    """ARRED precisa de casas decimais fixas (ex.: ARRED([v]; 2))."""
    try:
        valor = pl.select(e).item()
    except Exception as exc:  # noqa: BLE001
        raise FormulaError(
            "Em ARRED, informe as casas decimais como número fixo (ex.: 2)."
        ) from exc
    if not isinstance(valor, int | float) or int(valor) != valor or not 0 <= valor <= 10:
        raise FormulaError("Em ARRED, as casas decimais devem ser um número inteiro de 0 a 10.")
    return int(valor)


# --------------------------------------------------------------------------- uso
def compile_formula(expressao: str, schema: dict[str, pl.DataType]) -> tuple[pl.Expr, list[str]]:
    """Expressão do Polars e as colunas usadas. Confere tipos com uma tabela vazia do mesmo esquema."""
    parser = _Parser(expressao, set(schema))
    expr = parser.parse()
    try:
        pl.DataFrame(schema=schema).select(expr.alias("_teste"))
    except FormulaError:
        raise
    except Exception as exc:  # noqa: BLE001 — erro de tipos do Polars vira mensagem simples
        raise FormulaError(
            "Os tipos não combinam na fórmula (ex.: conta com texto ou comparação de texto com número). "
            "Use TEXTO(...) ou NUMERO(...) para converter."
        ) from exc
    return expr, parser.usadas


def validate_formulas(config: dict[str, Any], schema: dict[str, pl.DataType]) -> list[str]:
    erros: list[str] = []
    formulas = config.get("formulas") or []
    if not formulas:
        return ["Adicione pelo menos uma fórmula."]
    disponiveis = dict(schema)
    nomes: set[str] = set()
    for i, f in enumerate(formulas, start=1):
        nome = str(f.get("coluna") or "").strip()
        if not nome:
            erros.append(f"Fórmula {i}: informe o nome da coluna.")
            continue
        if nome in nomes:
            erros.append(f"Fórmula {i}: a coluna '{nome}' aparece em mais de uma fórmula.")
        nomes.add(nome)
        tipo = str(f.get("tipo") or "automatico")
        if tipo != "automatico" and tipo not in TIPOS:
            erros.append(f"Fórmula {i} ({nome}): tipo '{tipo}' desconhecido.")
        try:
            expr, _ = compile_formula(str(f.get("expressao") or ""), disponiveis)
            dtype = pl.DataFrame(schema=disponiveis).select(expr.alias(nome)).schema[nome]
            disponiveis[nome] = dtype  # fórmulas seguintes podem usar a coluna criada
        except FormulaError as exc:
            erros.append(f"Fórmula {i} ({nome}): {exc}")
    return erros


def apply_formulas(df: pl.DataFrame, config: dict[str, Any]) -> pl.DataFrame:
    """Aplica as fórmulas na ordem: cada uma pode usar as colunas criadas pelas anteriores."""
    for f in config.get("formulas") or []:
        nome = str(f["coluna"]).strip()
        expr, _ = compile_formula(str(f["expressao"]), dict(df.schema))
        df = df.with_columns(expr.alias(nome))
        tipo = str(f.get("tipo") or "automatico")
        if tipo != "automatico":
            df = cast_checked(df, nome, tipo)
    return df


#: Funções da Fórmula, para o editor do Estúdio
FUNCOES_DOC: list[dict[str, str]] = [
    {"nome": "SE", "modelo": "SE(condição; se verdadeiro; se falso)", "descricao": "Escolhe um valor conforme a condição."},
    {"nome": "E", "modelo": "E(condição1; condição2)", "descricao": "Verdadeiro quando todas são verdadeiras."},
    {"nome": "OU", "modelo": "OU(condição1; condição2)", "descricao": "Verdadeiro quando pelo menos uma é verdadeira."},
    {"nome": "NAO", "modelo": "NAO(condição)", "descricao": "Inverte verdadeiro e falso."},
    {"nome": "CONCATENAR", "modelo": "CONCATENAR([A]; \" - \"; [B])", "descricao": "Junta textos (o mesmo que &)."},
    {"nome": "MAIUSCULA", "modelo": "MAIUSCULA([Texto])", "descricao": "Texto em letras maiúsculas."},
    {"nome": "MINUSCULA", "modelo": "MINUSCULA([Texto])", "descricao": "Texto em letras minúsculas."},
    {"nome": "ARRUMAR", "modelo": "ARRUMAR([Texto])", "descricao": "Tira espaços do início, do fim e repetidos."},
    {"nome": "ESQUERDA", "modelo": "ESQUERDA([Texto]; 2)", "descricao": "Primeiros caracteres do texto."},
    {"nome": "DIREITA", "modelo": "DIREITA([Texto]; 2)", "descricao": "Últimos caracteres do texto."},
    {"nome": "TAMANHO", "modelo": "TAMANHO([Texto])", "descricao": "Quantidade de caracteres."},
    {"nome": "CONTEM", "modelo": "CONTEM([Texto]; \"trecho\")", "descricao": "Verdadeiro se o texto contém o trecho."},
    {"nome": "SUBSTITUIR", "modelo": "SUBSTITUIR([Texto]; \"de\"; \"para\")", "descricao": "Troca um trecho por outro."},
    {"nome": "TEXTO", "modelo": "TEXTO([Valor])", "descricao": "Converte para texto."},
    {"nome": "NUMERO", "modelo": "NUMERO([Texto])", "descricao": "Converte texto em número (aceita vírgula)."},
    {"nome": "ARRED", "modelo": "ARRED([Valor]; 2)", "descricao": "Arredonda para o número de casas informado."},
    {"nome": "ABS", "modelo": "ABS([Valor])", "descricao": "Valor sem sinal."},
    {"nome": "VAZIO", "modelo": "VAZIO([Coluna])", "descricao": "Verdadeiro se estiver vazio."},
    {"nome": "NULO", "modelo": "NULO()", "descricao": "Valor vazio."},
]
