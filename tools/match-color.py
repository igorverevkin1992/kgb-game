#!/usr/bin/env python3
"""Подгонка цвета кадра под эталон и сохранение для игры.

Генеративная правка кадра (OpenArt) от прохода к проходу «уводит» цвет — чаще в розовое.
Скрипт выравнивает среднее и разброс каждого канала (в пространстве Lab) под эталонный кадр
и сохраняет результат в WebP 3840×2160 — в том виде, в каком его берёт игра.

    python3 tools/match-color.py <новый.png> <эталон.png> assets/art/desk_photo.webp [--mask x0,y0,x1,y1]

--mask — прямоугольник в координатах сцены 1600×900, который не участвует в подсчёте
(например, место, где эталон и новый кадр отличаются по задумке: лампа).
"""
import argparse

from PIL import Image, ImageCms
import numpy as np

SIZE = (3840, 2160)


def to_lab(im: Image.Image) -> np.ndarray:
    srgb = ImageCms.createProfile("sRGB")
    lab = ImageCms.createProfile("LAB")
    t = ImageCms.buildTransformFromOpenProfiles(srgb, lab, "RGB", "LAB")
    a = np.asarray(ImageCms.applyTransform(im, t)).astype(np.float64)
    # Pillow хранит a и b со знаком в байте (дополнительный код): 200 — это −56.
    a[..., 1:] = np.where(a[..., 1:] > 127, a[..., 1:] - 256, a[..., 1:])
    return a


def from_lab(a: np.ndarray) -> Image.Image:
    srgb = ImageCms.createProfile("sRGB")
    lab = ImageCms.createProfile("LAB")
    t = ImageCms.buildTransformFromOpenProfiles(lab, srgb, "LAB", "RGB")
    b = np.empty(a.shape, np.uint8)
    b[..., 0] = np.clip(np.rint(a[..., 0]), 0, 255)
    b[..., 1:] = (np.clip(np.rint(a[..., 1:]), -128, 127).astype(np.int16) % 256).astype(np.uint8)
    return ImageCms.applyTransform(Image.fromarray(b, "LAB"), t)


def main() -> None:
    p = argparse.ArgumentParser(description="Подгонка цвета кадра под эталон")
    p.add_argument("src")
    p.add_argument("ref")
    p.add_argument("out")
    p.add_argument("--mask", help="x0,y0,x1,y1 в координатах сцены 1600×900 — не учитывать")
    o = p.parse_args()
    src = Image.open(o.src).convert("RGB").resize(SIZE, Image.LANCZOS)
    ref = Image.open(o.ref).convert("RGB").resize(SIZE, Image.LANCZOS)
    a, b = to_lab(src), to_lab(ref)
    keep = np.ones(SIZE[::-1], bool)
    if o.mask:
        k = SIZE[0] / 1600
        x0, y0, x1, y1 = [int(int(v) * k) for v in o.mask.split(",")]
        keep[y0:y1, x0:x1] = False
    out = a.copy()
    for c in range(3):
        sa, sb = a[..., c][keep], b[..., c][keep]
        out[..., c] = (a[..., c] - sa.mean()) * (sb.std() / max(sa.std(), 1e-6)) + sb.mean()
    from_lab(out).save(o.out, quality=90)
    print("сохранено:", o.out)


if __name__ == "__main__":
    main()
