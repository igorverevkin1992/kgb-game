#!/usr/bin/env python3
"""Заплатка-вариант на фотокадр стола: пустой лоток, пульт под чехлом.

Модель правит вырезанный кусок кадра (PATCHES — его рамка в пикселях сцены 1600×900). Скрипт
подгоняет цвет правки под исходный кадр по краевой полосе (там ничего не менялось), растушёвывает
края и сохраняет WebP с прозрачностью — игра кладёт его поверх фото в той же рамке.

    python3 tools/desk-patch.py <имя> <день|ночь> <правка.png> [<кадр>]
    имя: inbox_empty | console_covered; кадр по умолчанию — assets/art/desk_photo[_night].webp
"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATCHES = {"inbox_empty": (600, 640, 910, 890), "console_covered": (1095, 18, 1375, 298)}
FEATHER = 0.07  # доля стороны, на которой заплатка плавно уходит в прозрачность


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(1)
    name, tod, edit = sys.argv[1], sys.argv[2], sys.argv[3]
    night = tod in ("night", "ночь")
    frame = sys.argv[4] if len(sys.argv) > 4 else os.path.join(
        ROOT, "assets", "art", "desk_photo_night.webp" if night else "desk_photo.webp")
    im = Image.open(frame).convert("RGB")
    k = im.width / 1600
    box = tuple(int(v * k) for v in PATCHES[name])
    orig = np.asarray(im.crop(box)).astype(np.float64)
    h, w = orig.shape[:2]
    new = np.asarray(Image.open(edit).convert("RGB").resize((w, h), Image.LANCZOS)).astype(np.float64)
    # Краевая полоса — ориентир цвета: правка меняла только середину.
    ring = np.zeros((h, w), bool)
    b = int(min(w, h) * 0.12)
    ring[:b], ring[-b:], ring[:, :b], ring[:, -b:] = True, True, True, True
    for c in range(3):
        o, n = orig[..., c][ring], new[..., c][ring]
        new[..., c] = (new[..., c] - n.mean()) * (o.std() / max(n.std(), 1e-6)) + o.mean()
    yy, xx = np.mgrid[0:h, 0:w]
    f = FEATHER * min(w, h)
    d = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]) / f
    alpha = np.clip(d, 0, 1) ** 1.5
    rgba = np.dstack([np.clip(new, 0, 255), alpha * 255]).astype(np.uint8)
    out = os.path.join(ROOT, "assets", "art", "desk_patch_%s%s.webp" % (name, "_night" if night else ""))
    Image.fromarray(rgba, "RGBA").save(out, quality=90)
    print("заплатка:", out)


if __name__ == "__main__":
    main()
