"""Gera ativos transparentes da logo (flood-fill externo preservando o rosto branco) e ícones Windows."""

from __future__ import annotations

from collections import deque
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_BRAND_DIR = REPO_ROOT / "frontend" / "public" / "brand"
PACKAGING_ASSETS_DIR = REPO_ROOT / "build" / "packaging_assets"


def remove_outer_background(image: Image.Image, tolerance: int = 34) -> Image.Image:
    """Remove apenas o fundo externo conectado às bordas, preservando áreas claras internas da logo."""
    rgba = image.convert("RGBA")
    pixels = rgba.load()
    assert pixels is not None
    width, height = rgba.size

    corners = [
        pixels[0, 0],
        pixels[width - 1, 0],
        pixels[0, height - 1],
        pixels[width - 1, height - 1],
    ]
    bg_r = sum(c[0] for c in corners) // 4
    bg_g = sum(c[1] for c in corners) // 4
    bg_b = sum(c[2] for c in corners) // 4

    def color_dist(x: int, y: int) -> int:
        r, g, b, _a = pixels[x, y]
        return abs(r - bg_r) + abs(g - bg_g) + abs(b - bg_b)

    visited = bytearray(width * height)
    queue: deque[tuple[int, int]] = deque()

    # Sementeia toda a moldura externa da imagem
    for x in range(width):
        for y in (0, height - 1):
            idx = y * width + x
            if not visited[idx] and color_dist(x, y) <= tolerance:
                visited[idx] = 1
                queue.append((x, y))
    for y in range(height):
        for x in (0, width - 1):
            idx = y * width + x
            if not visited[idx] and color_dist(x, y) <= tolerance:
                visited[idx] = 1
                queue.append((x, y))

    # Flood-fill BFS apenas na região de fundo conectada às bordas
    while queue:
        cx, cy = queue.popleft()
        r, g, b, _a = pixels[cx, cy]
        pixels[cx, cy] = (r, g, b, 0)

        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if 0 <= nx < width and 0 <= ny < height:
                nidx = ny * width + nx
                if not visited[nidx] and color_dist(nx, ny) <= tolerance:
                    visited[nidx] = 1
                    queue.append((nx, ny))

    # Suavização de antialiasing na fronteira de 1px adjacente ao fundo transparente
    soft_band = tolerance + 26
    for y in range(1, height - 1):
        for x in range(1, width - 1):
            if pixels[x, y][3] == 0:
                continue
            has_transparent_neighbor = (
                pixels[x + 1, y][3] == 0
                or pixels[x - 1, y][3] == 0
                or pixels[x, y + 1][3] == 0
                or pixels[x, y - 1][3] == 0
            )
            if has_transparent_neighbor:
                dist = color_dist(x, y)
                if dist < soft_band:
                    r, g, b, a = pixels[x, y]
                    factor = max(0.0, (dist - tolerance * 0.5) / (soft_band - tolerance * 0.5))
                    pixels[x, y] = (r, g, b, int(a * min(1.0, factor)))

    bbox = rgba.getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    return rgba


def prepare_logo(image: Image.Image) -> Image.Image:
    """Logos já transparentes (geradas a partir da Vaquinha em SVG) são só recortadas;
    logos antigas em fundo branco passam pela remoção de fundo por flood-fill."""
    if image.mode == "RGBA" and image.getextrema()[3][0] < 255:
        rgba = image.copy()
        bbox = rgba.getbbox()
        return rgba.crop(bbox) if bbox else rgba
    return remove_outer_background(image)


def make_square_icon(image: Image.Image, size: int = 512, padding_ratio: float = 0.06) -> Image.Image:
    """Centraliza a logo recortada em um canvas quadrado transparente."""
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    max_inner = int(size * (1 - 2 * padding_ratio))
    copy_img = image.copy()
    copy_img.thumbnail((max_inner, max_inner), Image.Resampling.LANCZOS)
    offset_x = (size - copy_img.width) // 2
    offset_y = (size - copy_img.height) // 2
    canvas.paste(copy_img, (offset_x, offset_y), copy_img)
    return canvas


def generate_all_brand_assets() -> dict[str, Path]:
    """Gera PNGs transparentes para a UI, .ico multirresolução e BMPs do Inno Setup."""
    FRONTEND_BRAND_DIR.mkdir(parents=True, exist_ok=True)
    PACKAGING_ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    with Image.open(REPO_ROOT / "logo_pequeno.png") as raw_small:
        clean_small = prepare_logo(raw_small)
        square_icon = make_square_icon(clean_small, size=512, padding_ratio=0.06)

        icon_png_path = FRONTEND_BRAND_DIR / "logo_icon.png"
        square_icon.save(icon_png_path, format="PNG")

        ico_path = PACKAGING_ASSETS_DIR / "fiscow.ico"
        square_icon.save(
            ico_path,
            format="ICO",
            sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
        )

        # Wizard small image (55x58) em grafite orgânico para o instalador Inno Setup
        wiz_small = Image.new("RGB", (55, 58), (28, 30, 27))
        thumb = square_icon.copy()
        thumb.thumbnail((46, 46), Image.Resampling.LANCZOS)
        wiz_small.paste(thumb, ((55 - thumb.width) // 2, (58 - thumb.height) // 2), thumb)
        wiz_small_path = PACKAGING_ASSETS_DIR / "wizard-small.bmp"
        wiz_small.save(wiz_small_path, format="BMP")

        # Wizard side image (164x314) em grafite escuro para o instalador Inno Setup
        wiz_large = Image.new("RGB", (164, 314), (20, 21, 19))
        thumb_large = square_icon.copy()
        thumb_large.thumbnail((120, 120), Image.Resampling.LANCZOS)
        wiz_large.paste(thumb_large, ((164 - thumb_large.width) // 2, 82), thumb_large)
        wiz_large_path = PACKAGING_ASSETS_DIR / "wizard-large.bmp"
        wiz_large.save(wiz_large_path, format="BMP")

    with Image.open(REPO_ROOT / "logo_grande.png") as raw_large:
        clean_large = prepare_logo(raw_large)
        wordmark_png_path = FRONTEND_BRAND_DIR / "logo_wordmark.png"
        clean_large.save(wordmark_png_path, format="PNG")

    return {
        "icon_png": icon_png_path,
        "wordmark_png": wordmark_png_path,
        "ico": ico_path,
        "wizard_small": wiz_small_path,
        "wizard_large": wiz_large_path,
    }


if __name__ == "__main__":
    results = generate_all_brand_assets()
    for key, path in results.items():
        print(f"[brand] {key}: {path}")
