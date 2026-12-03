#!/usr/bin/env python3
"""Бумажная карта на фотокадре стола — фрагмент настоящей топокарты (assets/art/map_region.webp).

Нарисованная моделью «фантазийная» карта заменяется: фрагмент топокарты натягивается на лист
(перспектива по четырём углам рамки), а свет, тени и сгибы берутся с исходного фото.

    python3 tools/desk-map.py <исходный кадр> assets/art/desk_photo.webp
    python3 tools/desk-map.py <ночной исходный кадр> assets/art/desk_photo_night.webp <дневной исходный кадр>

Третий аргумент — дневной кадр для ночного: яркость листа меряется по нему, и ночью карта
остаётся настолько же темнее, насколько темнее сам лист на ночном фото.

Исходный кадр — desk_photo без замены (храните его: повторный прогон по уже заменённому кадру
наложит сгибы второй раз). Углы рамки — QUAD, в пикселях сцены 1600×900.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Углы печатной рамки листа на фото (сцена 1600×900): ЛВ, ПВ, ПН, ЛН.
QUAD = [(56.0, 380.0), (545.0, 364.0), (562.5, 755.0), (74.0, 774.0)]
# Какой кусок топокарты на листе (мили игровой сетки: x, y, ширина, высота).
MILES = (19.0, 7.6, 21.5, 17.0)
VIEW = (5.0, 7.0, 36.0, 22.0)


def main():
    if len(sys.argv) not in (3, 4):
        print(__doc__)
        sys.exit(1)
    photo = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32)
    H, W = photo.shape[:2]
    k = W / 1600.0
    topo = Image.open(os.path.join(ROOT, "assets", "art", "map_region.webp")).convert("RGB")
    s = topo.width / VIEW[2]
    box = ((MILES[0] - VIEW[0]) * s, (MILES[1] - VIEW[1]) * s,
        (MILES[0] + MILES[2] - VIEW[0]) * s, (MILES[1] + MILES[3] - VIEW[1]) * s)
    piece = np.asarray(topo.crop(tuple(int(v) for v in box))).astype(np.float32)
    ph, pw = piece.shape[:2]
    dst = np.float32([[x * k, y * k] for x, y in QUAD])
    src = np.float32([[0, 0], [pw, 0], [pw, ph], [0, ph]])
    m = cv2.getPerspectiveTransform(src, dst)
    warped = cv2.warpPerspective(piece, m, (W, H), flags=cv2.INTER_AREA)
    mask = cv2.warpPerspective(np.ones((ph, pw), np.float32), m, (W, H))
    mask = cv2.GaussianBlur(mask, (0, 0), 1.2 * k)

    # Свет и сгибы с исходного листа: крупный свет — размытая яркость, сгибы и мятость —
    # тёмные тонкие линии (разница яркости с её размытием, только в минус).
    lum = photo.mean(2)
    inside = mask > 0.5
    light = cv2.GaussianBlur(lum, (0, 0), 30 * k)
    if len(sys.argv) == 4:
        day = np.asarray(Image.open(sys.argv[3]).convert("RGB").resize((W, H))).astype(np.float32).mean(2)
        paper = np.median(cv2.GaussianBlur(day, (0, 0), 30 * k)[inside])
    else:
        paper = np.median(light[inside])
    light = light / paper
    fine = lum - cv2.GaussianBlur(lum, (0, 0), 3 * k)
    creases = np.clip(1.0 + np.minimum(fine, 0) / 120.0, 0.55, 1.0)
    shade = np.clip(light, 0.05, 1.25) * creases
    out = warped * shade[..., None]
    res = photo * (1 - mask[..., None]) + out * mask[..., None]
    Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)).save(sys.argv[2], quality=90)
    print("карта на столе заменена:", sys.argv[2])


if __name__ == "__main__":
    main()
