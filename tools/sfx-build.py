#!/usr/bin/env python3
"""Звуки стола из записей Freesound (лицензия CC0): скачать, нарезать, выровнять, сохранить.

    python3 tools/sfx-build.py [--candidates <папка>]

Для каждого звука игры (SOUNDS) скачивается превью высокого качества с Freesound, из записи
берётся самый «плотный» кусок нужной длины, звук сводится в моно, фильтруется (фон и гул — без
верхов), выравнивается по громкости, края плавно гасятся. Результат — assets/sfx/<имя>.ogg; игра
берёт его вместо синтезированной заглушки (ui/sound_bank.gd). С --candidates в указанную папку
кладутся все варианты (по одному файлу на кандидата) — для прослушивания и выбора; номер выбранного
варианта — поле pick. Нужны curl и ffmpeg. Источники и лицензия — docs/assets.md, раздел «Звук».
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RATE = 44100

# Кандидаты: id звука на Freesound, автор, файл превью. len — длина куска (с), db — громкость
# (RMS, дБ), hp/lp — срез низов и верхов (Гц), loop — петля без щелчка на стыке.
SOUNDS = {
    "click": {"len": 0.35, "db": -24, "hp": 200, "lp": 6000, "pick": 2, "cands": [
        (423957, "pillwave", "423/423957_6164481"), (690300, "Ralph0o7", "690/690300_13580458"),
        (842480, "Moulaythami", "842/842480_10196790")]},
    "paper": {"len": 0.7, "db": -26, "hp": 300, "lp": 6000, "pick": 0, "cands": [
        (450043, "kyles", "450/450043_612689"), (406239, "_stubb", "406/406239_6068748"),
        (265020, "sethlind", "265/265020_4101863")]},
    "pencil": {"len": 0.6, "db": -28, "hp": 400, "lp": 7000, "pick": 1, "cands": [
        (257518, "waldram", "257/257518_114036"), (761665, "JellyDaisies", "761/761665_11794886"),
        (742623, "WaltzOfTheWifi", "742/742623_13724895")]},
    "stamp": {"len": 0.6, "db": -20, "hp": 60, "lp": 7000, "pick": 1, "cands": [
        (470710, "I.fekry", "470/470710_9906084"), (448474, "eddies2000", "448/448474_9090982"),
        (683031, "mpuffenbarger", "683/683031_4257513")]},
    "rotor": {"len": 0.9, "db": -24, "hp": 150, "lp": 5000, "pick": 0, "cands": [
        (637737, "kyles", "637/637737_612689"), (774259, "loganzsound", "774/774259_16682330"),
        (495238, "CallFlan", "495/495238_10683427")]},
    "teletype": {"len": 1.6, "db": -27, "hp": 150, "lp": 8000, "pick": 0, "cands": [
        (483336, "craigsmith", "483/483336_2524442"), (675940, "craigsmith", "675/675940_2524442")]},
    "reel": {"len": 1.4, "db": -27, "hp": 60, "lp": 7000, "pick": 1, "cands": [
        (635712, "kyles", "635/635712_612689"), (331385, "soundjoao", "331/331385_5606411")]},
    "room": {"len": 20.0, "db": -40, "hp": 40, "lp": 2500, "loop": True, "pick": 2, "cands": [
        (135097, "mzui", "135/135097_658546"), (456207, "richwise", "456/456207_1481531"),
        (750799, "simonjeffery13", "750/750799_1326393")]},
    "tunnel": {"len": 12.0, "db": -34, "hp": 25, "lp": 300, "loop": True, "pick": 0, "cands": [
        (744562, "khenshom", "744/744562_6652872"), (583297, "Profispiesser", "583/583297_6667441")]},
}


def fetch(preview, folder):
    path = os.path.join(folder, preview.split("/")[-1] + ".ogg")
    if not os.path.exists(path):
        url = "https://cdn.freesound.org/previews/%s-hq.ogg" % preview
        subprocess.run(["curl", "-sSf", "-m", "120", "-o", path, url], check=True)
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
        capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32).astype(np.float64)


def bandpass(x, hp, lp):
    f = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / RATE)
    g = np.clip((fr - hp * 0.7) / (hp * 0.3), 0, 1) * np.clip((lp * 1.3 - fr) / (lp * 0.3), 0, 1)
    return np.fft.irfft(f * g, len(x))


def best_window(x, n):
    """Кусок длины n с наибольшей энергией (для коротких звуков — сам удар/шорох)."""
    if len(x) <= n:
        return np.pad(x, (0, n - len(x)))
    e = np.convolve(x ** 2, np.ones(n), "valid")
    i = int(np.argmax(e))
    # Начать чуть раньше атаки, чтобы не срезать начало удара.
    i = max(0, i - int(0.02 * RATE))
    return x[i:i + n]


def process(x, spec):
    n = int(spec["len"] * RATE)
    if spec.get("loop"):
        # Петля: спокойный кусок из середины записи (без громких событий), стык — перекрёстно.
        mid = len(x) // 2
        seg = x[max(0, mid - n // 2): max(0, mid - n // 2) + n + int(RATE)]
    else:
        seg = best_window(x, n)
    seg = bandpass(seg, spec["hp"], spec["lp"])
    if spec.get("loop"):
        f = int(RATE)
        body, tail = seg[:-f], seg[-f:]
        ramp = np.linspace(0, 1, f)
        body[:f] = body[:f] * ramp + tail * (1 - ramp)
        seg = body
    else:
        f_in, f_out = int(0.004 * RATE), int(min(0.08, spec["len"] * 0.3) * RATE)
        seg[:f_in] *= np.linspace(0, 1, f_in)
        seg[-f_out:] *= np.linspace(1, 0, f_out) ** 2
    rms = np.sqrt(np.mean(seg ** 2)) + 1e-9
    seg *= 10 ** (spec["db"] / 20) / rms
    peak = np.max(np.abs(seg))
    if peak > 0.89:
        seg *= 0.89 / peak
    return seg


def save(x, path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-",
        "-c:a", "libvorbis", "-q:a", "5", path], input=x.astype(np.float32).tobytes(), check=True)


def main():
    cand_dir = sys.argv[sys.argv.index("--candidates") + 1] if "--candidates" in sys.argv else None
    cache = os.path.join(tempfile.gettempdir(), "kgb-sfx-cache")
    os.makedirs(cache, exist_ok=True)
    out_dir = os.path.join(ROOT, "assets", "sfx")
    os.makedirs(out_dir, exist_ok=True)
    report = {}
    for name, spec in SOUNDS.items():
        for i, (sid, user, preview) in enumerate(spec["cands"]):
            if cand_dir is None and i != spec["pick"]:
                continue
            y = process(fetch(preview, cache), spec)
            if cand_dir:
                os.makedirs(cand_dir, exist_ok=True)
                save(y, os.path.join(cand_dir, "%s_%d_%s.ogg" % (name, i + 1, sid)))
            if i == spec["pick"]:
                save(y, os.path.join(out_dir, name + ".ogg"))
                report[name] = {"id": sid, "author": user,
                    "url": "https://freesound.org/people/%s/sounds/%d/" % (user, sid), "license": "CC0"}
        print(name, "— готово")
    json.dump(report, open(os.path.join(out_dir, "SOURCES.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
