#!/usr/bin/env python3
"""Образец раскладки для генерации фотокадра стола (docs/art/desk-layout.png).

Основа — `tools/ui-test.sh look_layout` → build/screens/look-layout.png: стол из SVG без ярлыков,
календаря, лампы, стакана и лотка (в SVG они нарисованы сбоку, а модель копирует ракурс образца).
Скрипт дорисует их строго сверху поверх чистой столешницы — без вырезанных и вставленных кусков
стола: модель принимает границы таких заплаток за стыки досок и переносит их в кадр.

    python3 tools/desk-layout.py [build/screens/look-layout.png] [docs/art/desk-layout.png]

Места — как на нынешнем кадре: лампа справа (центр 1357, 440), стакан левее (1080, 420),
лоток под «Фиалкой» (630–880 × 695–862), координаты сцены 1600×900.
"""
import sys

from PIL import Image, ImageDraw, ImageFilter

src = sys.argv[1] if len(sys.argv) > 1 else "build/screens/look-layout.png"
out = sys.argv[2] if len(sys.argv) > 2 else "docs/art/desk-layout.png"
im = Image.open(src).convert("RGB")


def shadow(box, alpha=120, blur=8):
    global im
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).ellipse(box, fill=alpha)
    im = Image.composite(Image.new("RGB", im.size, (25, 15, 10)), im, m.filter(ImageFilter.GaussianBlur(blur)))


# Лампа сверху: тень, круглый зелёный абажур, латунное навершие, провод к краю стола.
cx, cy, r = 1357, 440, 100
shadow((cx - r + 10, cy - r + 12, cx + r + 10, cy + r + 12), 130, 12)
d = ImageDraw.Draw(im)
d.line((cx + r - 10, cy - 30, 1520, 380, 1585, 300), fill=(25, 25, 25), width=5)
d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(40, 140, 70), outline=(170, 140, 70), width=4)
d.ellipse((cx - r + 22, cy - r + 22, cx + r - 22, cy + r - 22), fill=(55, 165, 85))
d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=(190, 160, 90), outline=(120, 95, 50), width=2)

# Стакан в подстаканнике сверху: ободок, чай, ручка вправо, ложечка.
gx, gy = 1080, 420
shadow((gx - 44, gy - 40, gx + 52, gy + 56), 110, 8)
d = ImageDraw.Draw(im)
d.ellipse((gx - 44, gy - 44, gx + 44, gy + 44), fill=(170, 168, 160), outline=(110, 108, 100), width=3)
d.ellipse((gx - 34, gy - 34, gx + 34, gy + 34), fill=(115, 50, 15))
d.arc((gx + 32, gy - 8, gx + 72, gy + 32), -90, 90, fill=(170, 168, 160), width=6)
d.line((gx - 8, gy + 4, gx + 30, gy - 60), fill=(210, 208, 200), width=5)

# Лоток сверху: деревянная рамка, дно, стопка бумаг.
d.rectangle((636, 701, 886, 868), fill=(30, 20, 14))
d.rectangle((630, 695, 880, 862), fill=(82, 58, 40))
d.rectangle((644, 709, 866, 848), fill=(48, 34, 24))
d.rectangle((662, 722, 852, 834), fill=(200, 198, 190))
d.rectangle((656, 716, 846, 828), fill=(228, 226, 218))

im.save(out)
print("сохранено:", out)
