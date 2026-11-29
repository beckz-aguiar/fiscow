"""Script determinístico para compilar o executável Windows Fiscow.exe (via PyInstaller)."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"
BUILD_WORK = REPO_ROOT / "build" / "pyinstaller"
DIST_DIR = REPO_ROOT / "dist"
ICON_PATH = BUILD_WORK / "fiscow.ico"


def generate_icon() -> Path:
    """Converte logo_pequeno.png em ícone Windows multirresolução (.ico)."""
    BUILD_WORK.mkdir(parents=True, exist_ok=True)
    source = REPO_ROOT / "logo_pequeno.png"
    with Image.open(source) as img:
        rgba = img.convert("RGBA")
        rgba.save(
            ICON_PATH,
            format="ICO",
            sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
        )
    print(f"[build] Ícone gerado em: {ICON_PATH}")
    return ICON_PATH


def run_pyinstaller(icon_path: Path) -> None:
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
        "--name",
        "Fiscow",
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
        "--hidden-import",
        "app.main",
        "--hidden-import",
        "app.api.routes",
        str(BACKEND_DIR / "launcher.py"),
    ]
    print("[build] Executando PyInstaller...")
    subprocess.run(cmd, check=True)


def copy_editable_assets() -> None:
    """Copia marca, logos, regras YAML e fixtures ao lado de Fiscow.exe (white-label editável)."""
    app_dir = DIST_DIR / "Fiscow"
    for filename in ("brand.config.json", "logo_grande.png", "logo_pequeno.png", "LICENSE"):
        shutil.copy2(REPO_ROOT / filename, app_dir / filename)

    rules_target = app_dir / "rules_packs"
    if rules_target.exists():
        shutil.rmtree(rules_target)
    shutil.copytree(REPO_ROOT / "rules_packs", rules_target)

    fixtures_target = app_dir / "fixtures" / "nfe"
    if fixtures_target.exists():
        shutil.rmtree(fixtures_target)
    shutil.copytree(BACKEND_DIR / "tests" / "fixtures" / "nfe", fixtures_target)

    print(f"[build] Executável pronto em: {app_dir / 'Fiscow.exe'}")


def main() -> None:
    icon = generate_icon()
    run_pyinstaller(icon)
    copy_editable_assets()


if __name__ == "__main__":
    main()
