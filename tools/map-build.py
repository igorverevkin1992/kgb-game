#!/usr/bin/env python3
"""Оперативная карта из настоящих топокарт USGS 1983–1986 (общественное достояние).

Сшивает листы 1:100 000 «Washington West» (1986), «Washington East» (1983), «Frederick» (1984)
и «Baltimore» (1984) в сетку игровых миль и сохраняет два листа для модуля карты:
  assets/art/map_region.webp — «Вашингтон и пригороды» (MapCanvas.VIEW),
  assets/art/map_center.webp — «Центр города» (MapCanvas.CENTER).
С ключом --sites пересчитывает pos точек в content/map/sites.json из настоящих координат (GEO ниже).

    pip install rasterio pyproj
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
    render(folder, VIEW, 2400).save(os.path.join(art, "map_region.webp"), quality=86)
    render(folder, CENTER, 2400).save(os.path.join(art, "map_center.webp"), quality=86)
    print("листы карты сохранены")


if __name__ == "__main__":
    main()
