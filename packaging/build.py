"""Empacotador oficial do Fiscow: gera versão Portable (.exe + .zip) e Instalador Windows (Inno Setup)."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from build_guide import build_guide
from make_icon import generate_all_brand_assets

APP_NAME = "Fiscow"
APP_VERSION = "0.3.6"

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"
PACKAGING_DIR = REPO_ROOT / "packaging"
BUILD_WORK = REPO_ROOT / "build" / "pyinstaller"
DIST_DIR = REPO_ROOT / "dist"


def find_iscc() -> Path | None:
    """Procura o compilador do Inno Setup 6 (ISCC.exe) na máquina."""
    in_path = shutil.which("iscc") or shutil.which("ISCC")
    if in_path:
        return Path(in_path)
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
        Path("C:/Program Files (x86)/Inno Setup 6/ISCC.exe"),
        Path("C:/Program Files/Inno Setup 6/ISCC.exe"),
    ]
    for path in candidates:
        if path.is_file():
            return path
    return None


def run_pyinstaller(icon_path: Path) -> Path:
    if not FRONTEND_DIST.is_dir():
        raise FileNotFoundError(
            f"Build do frontend não encontrado em {FRONTEND_DIST}. "
            "Execute 'npm run build' dentro de frontend/ antes."
        )

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--noconsole",
        "--name",
        APP_NAME,
        "--icon",
        str(icon_path),
        "--distpath",
        str(DIST_DIR),
        "--workpath",
        str(BUILD_WORK / "work"),
        "--specpath",
        str(BUILD_WORK),
        "--paths",
        str(BACKEND_DIR),
        "--add-data",
        f"{FRONTEND_DIST};frontend_dist",
        "--collect-all",
        "polars",
        "--collect-all",
        "duckdb",
        "--collect-all",
        "pyarrow",
        "--collect-all",
        "uvicorn",
        "--collect-all",
        "webview",
        "--collect-all",
        "pythonnet",
        "--collect-all",
        "clr_loader",
        "--hidden-import",
        "app.main",
        "--hidden-import",
        "app.api.routes",
        "--hidden-import",
        "app.desktop",
        "--hidden-import",
        "multipart",
        str(PACKAGING_DIR / "launcher.py"),
    ]
    print("[build] Compilando Fiscow.exe (desktop nativo WebView2, sem console)...")
    subprocess.run(cmd, check=True)
    return DIST_DIR / APP_NAME


def copy_runtime_assets(app_dir: Path) -> None:
    """Copia brand.config.json, logos, regras YAML e fixtures ao lado de Fiscow.exe."""
    for filename in ("brand.config.json", "logo_grande.png", "logo_pequeno.png", "LICENSE"):
        shutil.copy2(REPO_ROOT / filename, app_dir / filename)

    rules_target = app_dir / "rules_packs"
    if rules_target.exists():
        shutil.rmtree(rules_target)
    shutil.copytree(REPO_ROOT / "rules_packs", rules_target)

    layouts_target = app_dir / "layouts"
    if layouts_target.exists():
        shutil.rmtree(layouts_target)
    shutil.copytree(REPO_ROOT / "layouts", layouts_target)

    # Glossário usado pelo Dossiê (o mesmo da interface): app_dir/content/glossario.json
    content_target = app_dir / "content"
    content_target.mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        REPO_ROOT / "frontend" / "src" / "content" / "glossario.json",
        content_target / "glossario.json",
    )

    for kind in ("nfe", "sped", "raiox"):
        fixtures_target = app_dir / "fixtures" / kind
        if fixtures_target.exists():
            shutil.rmtree(fixtures_target)
        shutil.copytree(BACKEND_DIR / "tests" / "fixtures" / kind, fixtures_target)


def build_portable_zip(app_dir: Path) -> Path:
    """Empacota a versão Portable em arquivo .zip pronto para distribuição."""
    zip_path = DIST_DIR / f"{APP_NAME}-{APP_VERSION}-portable.zip"
    if zip_path.exists():
        zip_path.unlink()
    print(f"[build] Gerando pacote portable: {zip_path.name}")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in sorted(app_dir.rglob("*")):
            if file_path.is_file():
                rel = file_path.relative_to(app_dir.parent)
                zf.write(file_path, arcname=str(rel))
    return zip_path


def build_installer(app_dir: Path) -> Path | None:
    """Compila o instalador Windows (Inno Setup 6) se ISCC.exe estiver disponível."""
    iscc = find_iscc()
    if iscc is None:
        print("[build] ISCC.exe (Inno Setup 6) não encontrado; pulando gerador de setup.exe.")
        return None

    iss_path = PACKAGING_DIR / "installer.iss"
    cmd = [
        str(iscc),
        f"/DAppVersion={APP_VERSION}",
        f"/DAppName={APP_NAME}",
        f"/DSourceDir={app_dir}",
        str(iss_path),
    ]
    print(f"[build] Compilando instalador Windows com {iscc}...")
    subprocess.run(cmd, check=True)
    return DIST_DIR / f"{APP_NAME}-{APP_VERSION}-setup.exe"


def bundle_user_guide(app_dir: Path) -> dict[str, Path]:
    """Gera o Guia do Usuário (HTML + PDF) em dist/ e copia o PDF para dentro do aplicativo."""
    outputs = build_guide(DIST_DIR, APP_VERSION)
    guide_pdf = outputs.get("pdf")
    if guide_pdf is not None:
        shutil.copy2(guide_pdf, app_dir / "Guia do Usuario.pdf")
    return outputs


def write_checksums(files: list[Path]) -> Path:
    """Gera SHA256SUMS.txt para conferência de integridade dos artefatos de release."""
    lines = []
    for path in sorted(files, key=lambda p: p.name):
        digest = hashlib.sha256()
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                digest.update(chunk)
        lines.append(f"{digest.hexdigest()}  {path.name}")
    target = DIST_DIR / "SHA256SUMS.txt"
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def main() -> None:
    assets = generate_all_brand_assets()
    app_dir = run_pyinstaller(assets["ico"])
    copy_runtime_assets(app_dir)
    guide_outputs = bundle_user_guide(app_dir)
    portable_zip = build_portable_zip(app_dir)
    setup_exe = build_installer(app_dir)

    release_files = [portable_zip, *guide_outputs.values()]
    if setup_exe and setup_exe.is_file():
        release_files.append(setup_exe)
    checksums = write_checksums(release_files)

    print("=" * 60)
    print(f"  Pasta executável : {app_dir / f'{APP_NAME}.exe'}")
    print(f"  Versão Portable  : {portable_zip}")
    if setup_exe and setup_exe.is_file():
        print(f"  Instalador Setup : {setup_exe}")
    for kind, path in guide_outputs.items():
        print(f"  Guia ({kind.upper():4})      : {path}")
    print(f"  Checksums        : {checksums}")
    print("=" * 60)


if __name__ == "__main__":
    main()
