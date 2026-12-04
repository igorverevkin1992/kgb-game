#!/usr/bin/env python3
"""Оперативная карта из настоящих топокарт USGS 1983–1986 (общественное достояние).

Сшивает листы 1:100 000 «Washington West» (1986), «Washington East» (1983), «Frederick» (1984)
и «Baltimore» (1984) в сетку игровых миль и сохраняет два листа для модуля карты:
  assets/art/map_region.webp — «Вашингтон и пригороды» (MapCanvas.VIEW),
  assets/art/map_center.webp — «Центр города» (MapCanvas.CENTER).
Английские подписи листов заменяются русскими по разметке tools/map-labels.json.
С ключом --sites пересчитывает pos точек в content/map/sites.json из настоящих координат (GEO ниже).

    pip install rasterio pyproj opencv-python-headless fonttools brotli
    python3 tools/map-build.py <папка с листами .tif> [--sites]

Листы: prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/GeoTIFF/ (имена — в SHEETS).
Сетка миль: посольство на Маунт-Алто — (32, 16); x — на восток, y — на юг, мили настоящие.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Посольство (Маунт-Алто, 2650 Висконсин-авеню) — начало отсчёта.
LAT0, LON0, X0, Y0 = 38.9230, -77.0748, 32.0, 16.0
MI_LAT = 69.05
MI_LON = 69.17 * np.cos(np.radians(LAT0))

# Листы и их рамки (широта и долгота NAD27): за рамкой — поля с легендой, их не берём.
SHEETS = [
    ("DC_Washington West_255913_1986_100000_geo.tif", 38.5, 39.0, -78.0, -77.0),
    ("DC_Washington East_257714_1983_100000_geo.tif", 38.5, 39.0, -77.0, -76.0),
    ("MD_Frederick_257708_1984_100000_geo.tif", 39.0, 39.5, -78.0, -77.0),
    ("MD_Baltimore_257704_1984_100000_geo.tif", 39.0, 39.5, -77.0, -76.0),
]

# Должны совпадать с MapCanvas.VIEW и MapCanvas.CENTER (мили: x, y, ширина, высота).
VIEW = (5.0, 7.0, 36.0, 22.0)
CENTER = (28.6, 15.1, 7.2, 4.4)

# Настоящие координаты точек (WGS84): адрес или место, о котором говорит игра. Вымышленные
# заведения Джорджтауна разнесены по М-стрит, каналу и 31-й улице — чтобы булавки в центре не слипались.
GEO = {
    "site_mount_alto": (38.9230, -77.0748),
    "site_fbi_post_wisconsin": (38.9212, -77.0745),
    "site_cia_langley": (38.9517, -77.1467),
    "site_first_virginia_wilson": (38.8905, -77.0870),
    "site_potomac_cellar": (38.9054, -77.0690),
    "site_foxstone_park": (38.9105, -77.2565),
    "site_peoples_drug_connecticut": (38.9245, -77.0530),
    "site_georgetown_post_office": (38.9068, -77.0605),
    "site_wisconsin_bookshop": (38.9125, -77.0665),
    "site_m_street_tobacconist": (38.9051, -77.0565),
    "site_lee_highway_cleaners": (38.8975, -77.1100),
    "site_safeway_clarendon": (38.8868, -77.0955),
    "site_exxon_glebe_road": (38.8800, -77.1140),
    "site_bethesda_hardware": (38.9840, -77.0950),
    "site_mclean_bank": (38.9340, -77.1770),
    "site_vienna_cleaners": (38.9010, -77.2650),
    "site_alexandria_market": (38.8048, -77.0430),
    "site_leesburg_antiques": (39.1157, -77.5636),
    "site_fbi_cafeteria": (38.8942, -77.0245),
    "site_lafayette_square": (38.8995, -77.0366),
    "site_mclean_diner": (38.9325, -77.1835),
    "site_canal_house": (38.9043, -77.0638),
    "site_tysons_motors": (38.9180, -77.2250),
    "site_pan_american_hall": (38.8930, -77.0400),
    "site_bethesda_tearoom": (38.9890, -77.0960),
    "site_nottoway_park": (38.8810, -77.2590),
    "site_great_falls": (38.9985, -77.2553),
    "site_old_town_antiques": (38.8045, -77.0460),
    "site_clarendon_cafe": (38.8878, -77.0935),
    "site_dupont_cafe": (38.91, -77.0437),
    "site_national_gallery": (38.8913, -77.0199),
    "site_alexandria_waterfront": (38.8055, -77.0385),
    "site_tysons_corner_mall": (38.9172, -77.2205),
    "site_georgetown_church": (38.9098, -77.0678),
    "site_lincoln_memorial": (38.8893, -77.0502),
    "site_lee_highway_motel": (38.864, -77.285),
}


def to_miles(lat, lon):
    return X0 + (lon - LON0) * MI_LON, Y0 + (LAT0 - lat) * MI_LAT


def to_geo(x, y):
    return LAT0 - (y - Y0) / MI_LAT, LON0 + (x - X0) / MI_LON


def render(folder, rect, width):
    import rasterio
    from pyproj import Transformer
    x0, y0, w, h = rect
    height = int(round(width * h / w))
    xs = x0 + (np.arange(width) + 0.5) * w / width
    ys = y0 + (np.arange(height) + 0.5) * h / height
    gx, gy = np.meshgrid(xs, ys)
    lat, lon = to_geo(gx, gy)
    out = np.full((height, width, 3), 236, np.uint8)
    for name, la0, la1, lo0, lo1 in SHEETS:
        inside = (lat >= la0) & (lat < la1) & (lon >= lo0) & (lon < lo1)
        if not inside.any():
            continue
        with rasterio.open(os.path.join(folder, name)) as r:
            t = Transformer.from_crs("EPSG:4326", r.crs, always_xy=True)
            ex, ny = t.transform(lon[inside], lat[inside])
            inv = ~r.transform
            col, row = inv * (ex, ny)
            col = np.clip(col.astype(int), 0, r.width - 1)
            row = np.clip(row.astype(int), 0, r.height - 1)
            data = r.read()
            out[inside] = np.stack([data[b][row, col] for b in range(3)], -1)
    img = Image.fromarray(out)
    # Бумага, пролежавшая в столе: белый скан умножен на тёплый тон бумаги, краски чуть приглушены.
    img = ImageEnhance.Color(img).enhance(0.85)
    return ImageChops.multiply(img, Image.new("RGB", img.size, (240, 230, 204)))


FONTS = {"b": "700-normal", "r": "400-normal", "c": "400-normal", "i": "400-italic"}
_CMAP = {}


def _font_files(style):
    """Кириллический файл PT Serif и латинский запасной (в нём дефис, точка, цифры)."""
    base = os.path.join(ROOT, "assets", "fonts", "pt-serif-%s-" + FONTS[style] + ".woff2")
    return base % "cyrillic", base % "latin"


def _has(path, ch):
    if path not in _CMAP:
        from fontTools.ttLib import TTFont
        _CMAP[path] = set(TTFont(path).getBestCmap().keys())
    return ord(ch) in _CMAP[path]


class _Font:
    """Шрифт с запасным файлом: символа нет в кириллическом — берём из латинского."""
    def __init__(self, style, size):
        from PIL import ImageFont
        cyr, lat = _font_files(style)
        self.cyr, self.size = cyr, size
        self.f = (ImageFont.truetype(cyr, size), ImageFont.truetype(lat, size))

    def pick(self, ch):
        return self.f[0] if _has(self.cyr, ch) else self.f[1]

    def getlength(self, text):
        return sum(self.pick(ch).getlength(ch) for ch in text)

    def draw(self, d, xy, text, **kw):
        x, y = xy
        for ch in text:
            f = self.pick(ch)
            d.text((x, y), ch, font=f, **kw)
            x += f.getlength(ch)
INK = {"b": (28, 24, 20), "r": (34, 30, 26), "c": (34, 30, 26), "i": (40, 110, 150)}


def _lines_options(text):
    """Варианты разбивки подписи: в одну строку или в две по пробелу/дефису."""
    opts = [[text]]
    words = text.split(" ")
    for i in range(1, len(words)):
        opts.append([" ".join(words[:i]), " ".join(words[i:])])
    for i, ch in enumerate(text):
        if ch == "-":
            opts.append([text[:i + 1], text[i + 1:]])
    return opts


def _fit(text, style, w, h):
    best = None
    for lines in _lines_options(text.upper() if style == "c" else text):
        lo, hi = 4, 400
        while lo < hi:
            mid = (lo + hi + 1) // 2
            f = _Font(style, mid)
            lw = max(f.getlength(l) for l in lines)
            lh = mid * 1.08 * len(lines)
            if lw <= w * 0.98 and lh <= h * 0.95:
                lo = mid
            else:
                hi = mid - 1
        if best is None or lo > best[0]:
            best = (lo, lines)
    size, lines = best
    return _Font(style, size), lines, size


def relabel(img, labels, scale):
    """Стирает английскую подпись в повёрнутом прямоугольнике и пишет русскую.
    labels — [текст, cx, cy, w, h, угол, стиль] в пикселях листа шириной 2400; scale — во сколько
    раз этот рендер больше листа разметки."""
    import cv2
    from PIL import ImageDraw
    a = np.asarray(img).copy()
    for text, cx, cy, w, h, ang, style in labels:
        cx, cy, w, h = cx * scale, cy * scale, w * scale, h * scale
        box = cv2.boxPoints(((cx, cy), (w, h), ang)).astype(np.int32)
        area = np.zeros(a.shape[:2], np.uint8)
        cv2.fillPoly(area, [box], 255)
        f = a.astype(int)
        lum = f.mean(2)
        # Краска надписи: тёмные серо-чёрные пиксели (и края букв), у воды — синие.
        ink = (lum < 155) & ((f.max(2) - f.min(2)) < 75)
        if style == "i":
            ink |= (f[..., 2] > f[..., 0] + 15) & (lum < 190)
        mask = ((ink & (area > 0)) * 255).astype(np.uint8)
        # Узкая маска (буквы и их сглаженные края) и заливка по ближайшим пикселям: улицы под
        # подписью продолжаются, мутных пятен меньше, чем от широкой маски.
        mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=max(1, int(round(scale))))
        a = cv2.inpaint(a, mask, max(3, int(3 * scale)), cv2.INPAINT_NS)
    out = Image.fromarray(a)
    for text, cx, cy, w, h, ang, style in labels:
        cx, cy, w, h = cx * scale, cy * scale, w * scale, h * scale
        if text == "":
            continue
        font, lines, size = _fit(text, style, w, h)
        if size < 5:
            continue
        layer = Image.new("RGBA", (int(w) + 40, int(h) + 40), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        lh = size * 1.08
        top = (layer.height - lh * len(lines)) / 2
        for i, line in enumerate(lines):
            lw = font.getlength(line)
            font.draw(d, ((layer.width - lw) / 2, top + i * lh), line, fill=INK[style] + (255,),
                stroke_width=max(1, size // 9), stroke_fill=(236, 226, 200, 170))
        layer = layer.rotate(-ang, resample=Image.BICUBIC, expand=True)
        out.paste(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)), layer)
    return out


def labels_for(rect):
    """Подписи из tools/map-labels.json, пересчитанные в пиксели листа rect шириной 2400."""
    data = json.load(open(os.path.join(ROOT, "tools", "map-labels.json"), encoding="utf-8"))
    out = []
    for sheet, srect in (("center", CENTER), ("region", VIEW)):
        k_src = 2400 / srect[2]
        k_dst = 2400 / rect[2]
        for text, cx, cy, w, h, ang, style in data.get(sheet, []):
            mx, my = srect[0] + cx / k_src, srect[1] + cy / k_src
            px, py = (mx - rect[0]) * k_dst, (my - rect[1]) * k_dst
            sw, sh = w / k_src * k_dst, h / k_src * k_dst
            if (sheet != "region" and rect != CENTER and sh < 18) or sh < 6 or not (-sw < px < 2400 + sw and -sh < py < 2400 * rect[3] / rect[2] + sh):
                continue
            out.append([text, px, py, sw, sh, ang, style])
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    folder = sys.argv[1]
    if "--sites" in sys.argv:
        p = os.path.join(ROOT, "content", "map", "sites.json")
        data = json.load(open(p, encoding="utf-8"))
        for s in data["sites"]:
            if s["site_id"] in GEO:
                x, y = to_miles(*GEO[s["site_id"]])
                s["pos"] = {"x": round(float(x), 2), "y": round(float(y), 2)}
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print("точки пересчитаны:", p)
    art = os.path.join(ROOT, "assets", "art")
    # Рендер вдвое крупнее листа: подписи стираются и пишутся чище, потом уменьшаем.
    for name, rect in (("map_region", VIEW), ("map_center", CENTER)):
        img = render(folder, rect, 4800)
        img = relabel(img, labels_for(rect), 2.0)
        img.resize((2400, int(round(2400 * rect[3] / rect[2]))), Image.LANCZOS).save(os.path.join(art, name + ".webp"), quality=86)
    print("листы карты сохранены")


if __name__ == "__main__":
    main()
