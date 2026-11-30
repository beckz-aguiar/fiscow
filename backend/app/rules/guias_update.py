"""Atualização dos Guias/Manuais do SPED pelo Portal SPED (Spec 0007, H2).

Só roda quando o usuário clica em "Verificar atualizações" / "Atualizar" na aba Guias SPED
(Constituição, Art. II §4): nada é enviado, só documentos públicos são baixados, e o caminho de
cálculo nunca acessa a rede. Garantias:

* domínio fixo (``www.gov.br``), somente HTTPS, inclusive depois de redirecionamentos;
* limite de tamanho e verificação da assinatura ``%PDF-`` antes de ler o arquivo;
* o PDF é lido pelo mesmo extrator do catálogo embutido e validado pelo modelo ``GuiaSped``;
* extrações muito menores que o catálogo atual são recusadas (documento com outro formato);
* o catálogo novo é gravado de forma atômica em ``%LOCALAPPDATA%\\Fiscow\\guias_atualizados`` e
  o embutido nunca é alterado — "Restaurar" volta a ele.
"""

from __future__ import annotations

import json
import re
import shutil
import tempfile
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from app import __version__
from app.domain.guias import DOC_NAMES, SPED_NAMES, GuiaSped
from app.guias_extract import extract
from app.rules import guias
from app.rules.guias import SPED_KINDS, load_guia, reload_guias

PORTAL = "https://www.gov.br/sped/++api++/pt-br/assuntos/escrituracoes-digitais"
ALLOWED_HOSTS = {"www.gov.br"}
MAX_PDF_BYTES = 40 * 1024 * 1024
TIMEOUT_S = 30
USER_AGENT = f"Fiscow/{__version__} (atualizador de Guias SPED)"

MESES = {
    m: i
    for i, m in enumerate(
        (
            "janeiro",
            "fevereiro",
            "março",
            "abril",
            "maio",
            "junho",
            "julho",
            "agosto",
            "setembro",
            "outubro",
            "novembro",
            "dezembro",
        ),
        start=1,
    )
}


# --------------------------------------------------------------------------- versões
def _nums(text: str) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", text))


def _data_rotulo(text: str) -> tuple[int, int, int]:
    """(ano, mês, dia) a partir de "23/07/2026", "maio/2026", "Janeiro 2026" ou "Novembro/2024"."""
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", text)
    if m:
        return (int(m.group(3)), int(m.group(2)), int(m.group(1)))
    m = re.search(r"([A-Za-zçÇ]+)\s*[/ ]\s*(\d{4})", text)
    if m and m.group(1).lower() in MESES:
        return (int(m.group(2)), MESES[m.group(1).lower()], 1)
    return (0, 0, 0)


def version_key(sped: str, rotulo: str) -> tuple[int, ...]:
    """Chave comparável da versão de um documento (maior = mais novo)."""
    if sped in {"ecd", "ecf"}:
        leiaute = re.search(r"Leiaute\s+(\d+)", rotulo, re.I)
        return (int(leiaute.group(1)) if leiaute else 0, *_data_rotulo(rotulo))
    return _nums(rotulo)


@dataclass(frozen=True)
class Documento:
    """Um PDF oficial disponível no Portal SPED."""

    titulo: str
    url: str
    versao: str


@dataclass(frozen=True)
class Fonte:
    pasta: str
    padrao: re.Pattern[str]
    rotulo: Callable[[re.Match[str]], str]


FONTES: dict[str, Fonte] = {
    "efd_icms_ipi": Fonte(
        "efd-icms-ipi/manuais-e-documentos-tecnicos",
        re.compile(r"Guia Pr[áa]tico.*?(\d+\.\d+\.\d+)", re.I),
        lambda m: m.group(1),
    ),
    "efd_contribuicoes": Fonte(
        "efd-contribuicoes/manuais",
        re.compile(r"Guia Pr[áa]tico da EFD.?Contribui\w+\s+(\d+\.\d+)", re.I),
        lambda m: m.group(1),
    ),
    "ecd": Fonte(
        "ecd/manuais-e-documentos-tecnicos",
        re.compile(
            r"Manual da ECD.*?pdf.*?Leiaute\s+(\d+)\s*\(Atualiza\w+\s*[-–:]?\s*([^)]+)\)", re.I
        ),
        lambda m: f"Leiaute {m.group(1)} ({m.group(2).strip().lower()})",
    ),
    "ecf": Fonte(
        "ecf/manuais-e-documentos-tecnicos",
        re.compile(r"Manual da ECF Leiaute\s+(\d+).*?PDF.*?Atualiza\w+:\s*([\d/]+)", re.I),
        lambda m: f"Leiaute {m.group(1)} ({m.group(2)})",
    ),
    "efd_reinf": Fonte(
        "efd-reinf/manuais-e-documentos-tecnicos",
        re.compile(r"Manual da EFD-Reinf vers[ãa]o\s+([\d.]+\d)", re.I),
        lambda m: m.group(1),
    ),
}
#: e-Financeira: uma pasta por versão, com o leiaute dividido em anexos
EFIN_PASTA = "e-financeira/manuais-e-documento-tecnicos/manuais-e-leiautes"
EFIN_VERSAO_RE = re.compile(r"Vers[ãa]o\s+(\d+\.\d+\.\d+)", re.I)
EFIN_ANEXOS_RE = re.compile(r"Anexo\s+(II|III|IV)\b\s*-\s*Leiaute", re.I)


# --------------------------------------------------------------------------- rede
def _check_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"Endereço fora do Portal SPED oficial: {url}")


def _open(url: str) -> Any:
    _check_url(url)
    resp = urlopen(
        Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}),
        timeout=TIMEOUT_S,
    )
    _check_url(resp.geturl())  # redirecionamentos também precisam ficar no domínio oficial
    return resp


def fetch_json(url: str) -> dict[str, Any]:
    with _open(url) as resp:
        data: dict[str, Any] = json.loads(resp.read(5 * 1024 * 1024).decode("utf-8"))
        return data


def download_pdf(url: str, target: Path, progress: Callable[[int, int], None]) -> None:
    with _open(url) as resp:
        total = int(resp.headers.get("Content-Length") or 0)
        if total > MAX_PDF_BYTES:
            raise ValueError("Documento maior que o limite de 40 MB.")
        done = 0
        with target.open("wb") as fh:
            while chunk := resp.read(256 * 1024):
                done += len(chunk)
                if done > MAX_PDF_BYTES:
                    raise ValueError("Documento maior que o limite de 40 MB.")
                fh.write(chunk)
                progress(done, total or done)
    with target.open("rb") as fh:
        if fh.read(5) != b"%PDF-":
            raise ValueError("O arquivo baixado não é um PDF.")


# --------------------------------------------------------------------------- descoberta
def _itens(pasta: str) -> list[dict[str, Any]]:
    itens: list[dict[str, Any]] = fetch_json(f"{PORTAL}/{pasta}").get("items", [])
    return itens


def _download_url(item: dict[str, Any]) -> str:
    base = str(item.get("@id", "")).replace("/++api++", "")
    return f"{base}/@@download/file"


def latest_documents(sped: str) -> list[Documento]:
    """Documento(s) da versão mais recente publicada no Portal SPED."""
    if sped == "e_financeira":
        pastas = [(EFIN_VERSAO_RE.search(str(i.get("title", ""))), i) for i in _itens(EFIN_PASTA)]
        validas = [(m.group(1), i) for m, i in pastas if m]
        if not validas:
            return []
        versao, pasta = max(validas, key=lambda v: _nums(v[0]))
        pasta_id = str(pasta.get("@id", ""))
        if "escrituracoes-digitais/" not in pasta_id:
            return []
        sub = pasta_id.split("escrituracoes-digitais/", 1)[1]
        anexos = []
        for item in _itens(sub):
            m = EFIN_ANEXOS_RE.search(str(item.get("title", "")))
            if m:
                anexos.append((["II", "III", "IV"].index(m.group(1).upper()), item))
        return [
            Documento(str(i["title"]), _download_url(i), versao)
            for _, i in sorted(anexos, key=lambda a: a[0])
        ]
    fonte = FONTES[sped]
    candidatos: list[Documento] = []
    for item in _itens(fonte.pasta):
        titulo = str(item.get("title", ""))
        m = fonte.padrao.search(titulo)
        if m and str(item.get("@type")) == "File":
            candidatos.append(Documento(titulo, _download_url(item), fonte.rotulo(m)))
    if not candidatos:
        return []
    melhor = max(candidatos, key=lambda d: version_key(sped, d.versao))
    return [melhor]


def check_updates() -> list[dict[str, Any]]:
    """Compara a versão em uso com a publicada (uma consulta por escrituração)."""
    out: list[dict[str, Any]] = []
    for sped in SPED_KINDS:
        guia = load_guia(sped)
        item: dict[str, Any] = {
            "sped": sped,
            "nome": SPED_NAMES[sped],
            "documento": DOC_NAMES[sped],
            "versao_atual": guia.versao_guia,
            "origem": guia.origem,
            "versao_disponivel": None,
            "atualizar": False,
            "erro": None,
        }
        try:
            docs = latest_documents(sped)
            if docs:
                item["versao_disponivel"] = docs[0].versao
                item["atualizar"] = version_key(sped, docs[0].versao) > version_key(
                    sped, guia.versao_guia
                )
            else:
                item["erro"] = "Nenhum documento reconhecido na página oficial."
        except (OSError, ValueError, KeyError, TypeError) as exc:
            item["erro"] = f"Não foi possível consultar o Portal SPED: {exc}"
        out.append(item)
    return out


# --------------------------------------------------------------------------- tarefas
@dataclass
class UpdateJob:
    job_id: str
    speds: list[str]
    etapa: str = "na_fila"
    progresso: float = 0.0
    mensagem: str = "Aguardando..."
    atual: str | None = None
    concluidos: list[str] = field(default_factory=list)
    erros: dict[str, str] = field(default_factory=dict)
    terminado: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "speds": self.speds,
            "etapa": self.etapa,
            "progresso": round(self.progresso, 1),
            "mensagem": self.mensagem,
            "atual": self.atual,
            "concluidos": self.concluidos,
            "erros": self.erros,
            "terminado": self.terminado,
        }


_JOBS: dict[str, UpdateJob] = {}
_LOCK = threading.Lock()


def _set(job: UpdateJob, **kw: Any) -> None:
    with _LOCK:
        for k, v in kw.items():
            setattr(job, k, v)


def _update_one(job: UpdateJob, idx: int, sped: str) -> None:
    n = len(job.speds)
    base = 100.0 * idx / n
    fatia = 100.0 / n
    nome = SPED_NAMES[sped]
    _set(
        job,
        atual=sped,
        etapa="verificando",
        mensagem=f"{nome}: consultando o Portal SPED...",
        progresso=base,
    )
    docs = latest_documents(sped)
    if not docs:
        raise ValueError("Nenhum documento reconhecido na página oficial.")
    atual = load_guia(sped)
    tmp = Path(tempfile.mkdtemp(prefix="fiscow_guia_"))
    try:
        pdfs: list[Path] = []
        for d_idx, doc in enumerate(docs):
            destino = tmp / f"{sped}_{d_idx}.pdf"

            def _dl(done: int, total: int, d_idx: int = d_idx, titulo: str = doc.titulo) -> None:
                frac = (d_idx + done / max(total, 1)) / len(docs)
                _set(
                    job,
                    etapa="baixando",
                    progresso=base + fatia * 0.35 * frac,
                    mensagem=f"{nome}: baixando {titulo} ({done // 1024} KB)",
                )

            download_pdf(doc.url, destino, _dl)
            pdfs.append(destino)

        def _ler(done: int, total: int) -> None:
            _set(
                job,
                etapa="lendo",
                progresso=base + fatia * (0.35 + 0.6 * done / max(total, 1)),
                mensagem=f"{nome}: lendo o documento ({100 * done // max(total, 1)}%)",
            )

        data = extract(
            pdfs if len(pdfs) > 1 else pdfs[0],
            sped,
            docs[0].versao,
            documento=" + ".join(d.titulo for d in docs),
            url=docs[0].url.removesuffix("/@@download/file"),
            progress=_ler,
        )
        _set(job, etapa="validando", mensagem=f"{nome}: conferindo o catálogo extraído...")
        guia = GuiaSped.model_validate(data)
        if len(guia.registros) < 0.6 * len(atual.registros):
            raise ValueError(
                f"O documento novo gerou só {len(guia.registros)} registros "
                f"(hoje são {len(atual.registros)}); a atualização foi recusada por segurança."
            )
        destino_json = guias.guias_atualizados_dir() / f"{sped}.json"
        parcial = destino_json.with_suffix(".tmp")
        parcial.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        parcial.replace(destino_json)
        reload_guias()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _run(job: UpdateJob) -> None:
    for idx, sped in enumerate(job.speds):
        try:
            _update_one(job, idx, sped)
            with _LOCK:
                job.concluidos.append(sped)
        except Exception as exc:  # qualquer falha vira mensagem para o usuário
            with _LOCK:
                job.erros[sped] = str(exc) or exc.__class__.__name__
    ok = len(job.concluidos)
    _set(
        job,
        etapa="concluido" if not job.erros else ("parcial" if ok else "erro"),
        progresso=100.0,
        atual=None,
        terminado=True,
        mensagem=(
            f"{ok} guia(s) atualizado(s)." + (f" {len(job.erros)} com erro." if job.erros else "")
        ),
    )


def start_update(speds: list[str], *, run_async: bool = True) -> UpdateJob:
    invalid = [s for s in speds if s not in SPED_KINDS]
    if invalid or not speds:
        raise ValueError("Escolha ao menos um SPED válido.")
    with _LOCK:
        if any(not j.terminado for j in _JOBS.values()):
            raise RuntimeError("Já existe uma atualização em andamento.")
        job = UpdateJob(job_id=uuid.uuid4().hex[:12], speds=list(dict.fromkeys(speds)))
        _JOBS[job.job_id] = job
    if run_async:
        threading.Thread(target=_run, args=(job,), daemon=True, name="fiscow-guias").start()
    else:
        _run(job)
    return job


def get_job(job_id: str) -> UpdateJob | None:
    with _LOCK:
        return _JOBS.get(job_id)


def restore_bundled(sped: str) -> bool:
    """Volta ao catálogo que veio com o Fiscow."""
    if sped not in SPED_KINDS:
        raise ValueError("SPED desconhecido.")
    path = guias.guias_atualizados_dir() / f"{sped}.json"
    existed = path.is_file()
    path.unlink(missing_ok=True)
    reload_guias()
    return existed
