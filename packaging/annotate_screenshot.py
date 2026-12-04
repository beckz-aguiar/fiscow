"""Desenha marcadores numerados sobre a captura da tela principal (Guia do Usuário).

Uso: python packaging/annotate_screenshot.py docs/img/01-tela-principal.png docs/img/01-tela-anotada.png
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

#: Faixa acrescentada acima da captura para os marcadores da barra superior não cobrirem nada.
TOP_BAND = 40

# (número, x, y, aponta_para_y) em pixels da captura 1440×900; y < 0 = dentro da faixa superior
MARKERS: list[tuple[int, int, int, int | None]] = [
    (1, 145, -20, 10),    # Menu
    (2, 330, -20, 10),    # Guias SPED / Regras / Cadastros / Estúdio
    (3, 815, -20, 10),    # Desfazer / Refazer
    (4, 987, -20, 10),    # Essencial / Especialista
    (5, 1112, -20, 10),   # Dados locais (privacidade)
    (6, 1186, -20, 10),   # Tema claro/escuro
    (7, 1273, -20, 10),   # Executar fluxo
    (8, 1387, -20, 10),   # Dossiê
    (9, 150, 815, None),  # Barra Ferramentas
    (10, 700, 260, None),  # Canvas
    (11, 1395, 149, None),  # Painel de configuração
    (12, 650, 617, None),  # Tabela de dados
    (13, 490, 67, None),  # Guias de fluxo (+ novo fluxo)
    (14, 708, -20, 10),   # Processo / Dinheiro
]

# Paleta Grafite e lima: marcador lima com número e borda grafite
LIMA = (132, 204, 22)
GRAFITE = (24, 24, 27)
WHITE = (255, 255, 255)


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def annotate(src: Path, dst: Path) -> None:
    shot = Image.open(src).convert("RGB")
    image = Image.new("RGB", (shot.width, shot.height + TOP_BAND), WHITE)
    image.paste(shot, (0, TOP_BAND))
    draw = ImageDraw.Draw(image)
    font = _font(15)
    radius = 13
    for number, x, y_shot, target in MARKERS:
        y = y_shot + TOP_BAND
        if target is not None:
            draw.line((x, y + radius, x, target + TOP_BAND), fill=GRAFITE, width=3)
        box = (x - radius, y - radius, x + radius, y + radius)
        draw.ellipse(box, fill=LIMA, outline=GRAFITE, width=3)
        text = str(number)
        left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
        draw.text(
            (x - (right - left) / 2 - left, y - (bottom - top) / 2 - top),
            text,
            fill=GRAFITE,
            font=font,
        )
    image.save(dst, optimize=True)


if __name__ == "__main__":
    annotate(Path(sys.argv[1]), Path(sys.argv[2]))
