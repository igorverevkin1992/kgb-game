#!/usr/bin/env python3
"""Заглушка значка игры (exe, окно, ярлык): диск шифратора «Фиалка» в палитре стола, без надписей.

    python3 tools/icon-build.py

Результат — assets/icon/icon.png (512×512, значок окна Godot) и assets/icon/icon.ico (16–256, значок
exe в пресетах Windows). Релизный значок — авторский; этот только заменяет значок Godot.
"""
import math
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "icon")
INK = (43, 33, 26)
PAPER = (232, 220, 196)
RED = (164, 38, 30)
S = 1024  # рисуем крупно, потом уменьшаем — края гладкие


def draw() -> Image.Image:
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([24, 24, S - 24, S - 24], radius=170, fill=INK)
    c = S / 2
    # Внешнее кольцо с зубцами — диск ротора.
    r_out, r_in = 420, 330
    d.ellipse([c - r_out, c - r_out, c + r_out, c + r_out], fill=PAPER)
    teeth = 30
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        x0, y0 = c + math.cos(a) * (r_in + 18), c + math.sin(a) * (r_in + 18)
        x1, y1 = c + math.cos(a) * (r_out - 26), c + math.sin(a) * (r_out - 26)
        d.line([x0, y0, x1, y1], fill=INK, width=14)
    d.ellipse([c - r_in, c - r_in, c + r_in, c + r_in], fill=INK)
    # Красная метка и ступица.
    d.ellipse([c - 210, c - 210, c + 210, c + 210], outline=PAPER, width=26)
    d.pieslice([c - 150, c - 150, c + 150, c + 150], -120, -60, fill=RED)
    d.ellipse([c - 70, c - 70, c + 70, c + 70], fill=RED)
    d.ellipse([c - 26, c - 26, c + 26, c + 26], fill=INK)
    return im


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    im = draw()
    im.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, "icon.png"))
    im.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, "icon.ico"),
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("assets/icon/icon.png, assets/icon/icon.ico")


if __name__ == "__main__":
    main()
