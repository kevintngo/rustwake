#!/usr/bin/env python3
import colorsys
import json
import os
import shutil
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from packlib import bbox, bleed, resize_rgba

try:
    from gradelib import grade
except ImportError:
    def grade(img, *a, **k):
        return img
_grade = grade

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art-src")
OUT = os.path.join(ROOT, "public", "assets")
DATA = os.path.join(ROOT, "src", "data")
PREVIEW = os.path.join(SRC, "preview")
ZONE_IDS = "ABCDE"
BGDIR = os.path.join(OUT, "bg")
JSONPATH = os.path.join(DATA, "bg.json")
FILE_PREFIX = "bg/"
FAST = False
NOGRADE = False
EXT = ".webp"


FIRST_WAVE = ["sun"]
SHORE1 = ["far_wrecks_a", "far_wrecks_b", "far_cranes", "mid_hull_ribs", "mid_hull_bow", "mid_scaffold",
          "mid_workshops", "mid_crane", "mid_gantry", "mid_dockgate", "near_fence", "near_containers", "near_scrap",
          "near_shed", "near_hullwall", "near_deckrail", "ground_deck", "ground_dock", "fg_chain", "fg_bollard",
          "fg_net", "fg_rib", "fg_debris", "fg_cable"]
E_NAMES = ["sky", "clouds_a", "clouds_b", "sea", "sun"]


def spec_paths():
    m = {}
    p = os.path.join(ROOT, "tools", "specs", "env_bg.json")
    if os.path.exists(p):
        for j in json.load(open(p)):
            if j["name"] in FIRST_WAVE:
                m[j["name"]] = os.path.join(ROOT, j["out"])
    for z in "ABCDE":
        p = os.path.join(ROOT, "tools", "specs", f"bg2_{z}.json")
        if os.path.exists(p):
            for j in json.load(open(p)):
                m[j["name"]] = os.path.join(ROOT, j["out"])
    return m


PATHS = spec_paths()


def load_rgba(name):
    p = PATHS.get(name)
    if not p or not os.path.exists(p):
        return None
    im = Image.open(p).convert("RGBA")
    if FAST and max(im.size) > 1280:
        s = 1280 / max(im.size)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    return im


GROUND_UNITS = 3.5
INDIGO = np.array([24, 18, 40], np.float32)
LANE_TOP = 2.6
SHADE = {"A": [34, 62, 66], "B": [30, 62, 76], "C": [58, 58, 76], "D": [60, 52, 82], "E": [70, 50, 92]}
FAR_TINT = {"A": [96, 140, 156], "B": [96, 140, 160], "C": [110, 130, 160], "D": [128, 120, 170]}
FG_RIM = {"A": [255, 206, 140], "B": [236, 236, 220], "C": [255, 206, 150], "D": [255, 196, 120], "E": [255, 150, 112]}
HORIZON = 2.6
PPU_TARGET = {"mid": 128, "near": 140, "far": 110, "fg": 120, "play": 128}
MAX_SIDE = {"sky": 2048, "clouds": 2560, "far": 2560, "mid": 3072, "near": 3072, "ground": 2048, "fg": 1536, "play": 2560,
            "overlay": 1024, "horizon": 3072}


def Z(zones, layer, par, units, base, tile="none", **kw):
    kw.update(zones=list(zones), layer=layer, par=par, units=units, base=base, tile=tile)
    return kw


G = dict(units=GROUND_UNITS, base=-0.8 * GROUND_UNITS, tile="mirror")
PLAYQ = dict(lane=0.08, lane_top=40.0)
BG = {
    "sky_day":        Z("ABC", "sky", 0.0, 13.0, 0.0),
    "clouds_day_a":   Z("ABC", "clouds", 0.03, 4.4, 3.6, "mirror"),
    "clouds_day_b":   Z("ABC", "clouds", 0.03, 2.6, 7.0, "mirror"),
    "far_hills_a":    Z("ABC", "far", 0.1, 3.4, 0.4, "mirror", far=0.10),
    "far_falls":      Z("A", "far", 0.15, 4.6, 0.2, far=0.08),
    "mid_forest_deep": Z("A", "mid", 0.3, 8.5, -0.3, "mirror", lane=0.22),
    "mid_forest_grove": Z("A", "mid", 0.3, 8.0, -0.3, lane=0.22),
    "mid_plane":      Z("A", "mid", 0.42, 8.0, -0.4, lane=0.12),
    "mid_trunk_a":    Z("A", "mid", 0.5, 14.0, -0.3, lane=0.2),
    "mid_trunk_b":    Z("A", "mid", 0.5, 14.0, -0.3, lane=0.2),
    "mid_canopy":     Z("A", "mid", 0.58, 1.7, 4.6, "mirror", anchor="top"),
    "near_trunk":     Z("AB", "near", 0.9, 15.0, -0.4, lane=0.22),
    "near_roots":     Z("AB", "near", 0.86, 2.4, -0.2, "mirror", lane=0.22),
    "ground_path":    Z("A", "ground", 1.0, walk=0.2, **G),
    "fg_leaves_a":    Z("A", "fg", 1.4, 1.7, -1.9, fg=True),
    "fg_root":        Z("A", "fg", 1.35, 1.4, -1.6, fg=True),
    "shafts":         Z("ABC", "overlay", 0.45, 9.0, 0.0),
    "far_gorge":      Z("B", "far", 0.14, 4.4, 0.0, "mirror", far=0.10),
    "mid_cliffs":     Z("B", "mid", 0.3, 11.0, -0.6, "mirror", lane=0.22, ppu=112),
    "mid_waterfall":  Z("B", "mid", 0.34, 7.6, 0.7, lane=0.2),
    "mid_bridge":     Z("B", "mid", 0.5, 8.0, -0.5, lane=0.22),
    "mid_river":      Z("B", "mid", 0.62, 2.4, -0.4, "mirror", lane=0.12, bank=0.3257),
    "near_rocks":     Z("B", "near", 0.86, 1.9, -0.3, lane=0.22),
    "river_back":     Z("B", "ground", 1.0, 1.5, -0.3, river="back"),
    "river_front":    Z("B", "ground", 1.0, 2.7, -3.0, river="front", waterline=-0.3),
    "river_side_a":   Z("B", "mid", 1.0, 1.5, -0.3, river="side"),
    "river_side_b":   Z("B", "mid", 1.0, 1.5, -0.3, river="side"),
    "ground_bank":    Z("B", "ground", 1.0, walk=0.2, **G),
    "fg_rocks":       Z("B", "fg", 1.35, 1.4, -1.65, fg=True),
    "fg_reeds":       Z("B", "fg", 1.5, 1.7, -1.8, fg=True),
    "far_fort":       Z("BC", "far", 0.15, 4.0, 0.3, far=0.08),
    "mid_ruin_wall":  Z("C", "mid", 0.4, 10.0, -0.4, "mirror", lane=0.22),
    "mid_ruin_arch":  Z("C", "mid", 0.5, 11.0, -0.4, lane=0.2),
    "near_columns":   Z("C", "near", 0.86, 2.2, -0.3, lane=0.22),
    "near_rubble":    Z("C", "near", 0.88, 2.0, -0.3, "mirror", lane=0.22),
    "ground_flagstone": Z("C", "ground", 1.0, walk=0.2, **G),
    "fg_rubble":      Z("C", "fg", 1.4, 1.4, -1.6, fg=True),
    "sky_gold":       Z("D", "sky", 0.0, 13.0, 0.0),
    "clouds_gold":    Z("D", "clouds", 0.03, 4.6, 3.4, "mirror"),
    "far_mountains":  Z("D", "far", 0.08, 3.6, 0.6, "mirror", far=0.10),
    "far_camp_hills": Z("D", "far", 0.16, 2.8, 0.0, "mirror", far=0.06),
    "mid_terraces":   Z("D", "mid", 0.34, 8.5, -1.4, "mirror", lane=0.22),
    "mid_depot":      Z("D", "mid", 0.5, 6.6, -0.3, lane=0.24),
    "mid_watchtower": Z("D", "mid", 0.45, 10.0, -0.3, lane=0.2),
    "near_camp":      Z("D", "near", 0.86, 2.3, -0.3, lane=0.22),
    "near_posts":     Z("D", "near", 0.88, 2.0, -0.3, "mirror", lane=0.22),
    "ground_grass":   Z("D", "ground", 1.0, walk=0.2, **G),
    "fg_grass":       Z("D", "fg", 1.5, 1.5, -1.6, fg=True),
    "sky":            Z("E", "sky", 0.0, 13.0, 0.0),
    "clouds_a":       Z("E", "clouds", 0.03, 4.6, 3.0, "mirror", tilew=26.0, max_side=3072),
    "clouds_b":       Z("E", "clouds", 0.03, 2.8, 6.6, "mirror", tilew=30.0, max_side=3072),
    "sea":            Z("E", "horizon", 0.06, None, None, sea=True, wunits=30.0, ext=0.45, max_side=3584),
    "sun":            Z("E", "horizon", 0.06, 3.0, None, sun=True, glitter=False, max_side=640),
    "far_shipyard":   Z("E", "far", 0.12, 1.6, HORIZON - 0.08, far=0.06),
    "far_wrecks":     Z("E", "far", 0.17, 2.6, HORIZON - 0.1, far=0.06),
    "mid_hullwall":   Z("E", "mid", 0.42, 9.0, -0.4, lane=0.3),
    "mid_ribcage":    Z("E", "mid", 0.45, 10.0, -0.4, lane=0.3),
    "mid_bow":        Z("E", "mid", 0.48, 9.0, -0.4, lane=0.28),
    "mid_scrap":      Z("E", "mid", 0.56, 2.6, -0.3, lane=0.3),
    "near_wreckage":  Z("E", "near", 0.86, 2.2, -0.3, lane=0.22),
    "near_pilings":   Z("E", "near", 0.88, 2.6, -0.3, lane=0.22),
    "ground_sand":    Z("E", "ground", 1.0, walk=0.2, **G),
    "fg_anchor":      Z("E", "fg", 1.4, 1.7, -1.85, fg=True),
    "fg_chains":      Z("E", "fg", 1.45, 1.3, -1.6, fg=True),
    "mid_bridge_arch": Z("B", "mid", 0.45, 6.4, 1.0, lane=0.2),
    "mid_stilt_huts": Z("B", "mid", 0.48, 5.6, 1.1, lane=0.2),
    "mid_steamer":    Z("B", "mid", 0.5, 4.2, 1.2, lane=0.2),
    "mid_reeds":      Z("B", "mid", 0.56, 1.9, 1.3, "mirror", lane=0.2),
    "mid_camp":       Z("D", "mid", 0.42, 4.2, -0.3, "mirror", lane=0.34),
    "play_trunk_a":   Z("A", "play", 1.0, None, -0.35, wunits=4.0, vrep=3.2, round=True, **PLAYQ),
    "play_trunk_b":   Z("A", "play", 1.0, None, -0.35, wunits=4.0, vrep=3.2, round=True, **PLAYQ),
    "play_tower":     Z("C", "play", 1.0, None, -0.35, wunits=10.4, windows=True, **PLAYQ),
    "play_wall":      Z("C", "play", 1.0, None, -0.35, wunits=8.4, windows=True, **PLAYQ),
}
TWEAK = {"ground_path": dict(walk=0.16), "ground_bank": dict(walk=0.13), "ground_flagstone": dict(walk=0.12), "ground_grass": dict(walk=0.14),
         "mid_bridge": dict(recede=dict(soft=0.9)),
         "mid_watchtower": dict(recede=dict(soft=0.8)),
         "river_back": dict(q=70), "river_front": dict(q=70), "river_side_a": dict(q=70), "river_side_b": dict(q=70),
         "mid_cliffs": dict(q=70)}

RETIRED = ["mid_tower", "near_river"]

PALE = ["sky_day", "sky_gold", "clouds_day_a", "clouds_day_b", "far_hills_a", "far_hills_b", "mid_trees_mist",
        "mid_trunk_a", "mid_trunk_b", "mid_trunk_c", "mid_canopy", "mid_waterfall", "mid_bank_trees", "mid_ruin_arch",
        "near_ferns", "ground_path", "fg_leaves_a", "shafts"]


V3_DIR = os.path.join(SRC, "bg", "v3")
V3_FRAMES = os.path.join(V3_DIR, "frames")
V3_REPEAT = {
    "clouds_day_a": {}, "clouds_day_b": {}, "clouds_gold": {}, "clouds_a": {}, "clouds_b": {},
    "far_hills_a": {}, "far_gorge": {}, "far_mountains": {}, "far_camp_hills": {},
    "mid_forest_deep": {}, "mid_canopy": dict(units=2.4), "mid_cliffs": {}, "mid_ruin_wall": {}, "mid_terraces": {},
    "mid_camp": {}, "mid_reeds": dict(units=2.2), "mid_river": dict(units=1.9, foot=0.56, lane=0.06),
    "near_roots": {}, "near_rubble": {}, "near_posts": {},
    "ground_path": dict(wide=True, max_side=4096), "ground_bank": dict(wide=True, max_side=4096),
    "ground_flagstone": dict(wide=True, max_side=4096), "ground_grass": dict(wide=True, max_side=4096),
    "ground_sand": dict(wide=True, max_side=4096),
}
V3_SINGLE = ["mid_waterfall", "mid_bridge", "mid_bridge_arch", "mid_stilt_huts", "near_rocks", "mid_ruin_arch", "near_camp",
             "mid_hullwall", "mid_ribcage", "mid_bow", "near_pilings", "near_wreckage"]
V3_WALK = {}
RIVER3_TOP = 1.2
RIVER3 = {
    "river_back": dict(src="river_far", ppu=60, run=(58.5, 149.5), fade=1.5, bands=[
        dict(src="river_near", r0=30, r1=300, units=1.75, y=1.3, drift=0.24, bob=0.0, period=6.1, phase=0.45, fps=8, top=0.0),
        dict(r0=0, r1=205, units=1.0, y=1.5, drift=0.1, bob=0.0, period=7.0, phase=0.0, fps=8, top=0.45, bottom=0.35,
             pin="bank")]),
    "river_front": dict(src="river_near", ppu=52, cap="river_shore", bands=[
        dict(r0=0, r1=416, units=3.1, y=0.2, drift=0.42, bob=0.012, period=5.3, phase=0.7, fps=8, top=0.3)]),
}
RIVER3_GUTTER = 4


def use_v3():
    for n in list(V3_REPEAT) + V3_SINGLE:
        p = os.path.join(V3_DIR, n + ".png")
        if n not in BG or not os.path.exists(p):
            continue
        PATHS[n] = p
        BG[n].pop("src", None)
        if n in V3_REPEAT:
            BG[n]["tile"] = "repeat"
            for k in ("tilew", "bank"):
                BG[n].pop(k, None)
            BG[n].update(V3_REPEAT[n])
    if all(os.path.exists(os.path.join(V3_FRAMES, c["src"], "07.png")) for c in RIVER3.values()):
        BG["river_back"] = Z("B", "ground", 1.0, 1.5, -0.3, bands3="river_back")
        BG["river_front"] = Z("B", "ground", 1.0, 2.7, -3.0, bands3="river_front", waterline=-0.3)
        for n in ("river_side_a", "river_side_b"):
            BG.pop(n, None)
            RETIRED.append(n)


def wavy(w, cycles=(3, 7, 13), seed=5):
    rng = np.random.default_rng(seed)
    x = np.arange(w, dtype=np.float32) / w
    n = sum(np.sin(2 * np.pi * (c * x + rng.random())) / (1 + i) for i, c in enumerate(cycles))
    return n / (np.abs(n).max() + 1e-6)


def river_band_cells(frames, b, ppu):
    out = []
    H = frames[0].shape[0]
    r0, r1 = b["r0"], min(H, b["r1"])
    rows = int(round(b["units"] * ppu))
    rows += rows % 2
    means = []
    cells = []
    for f in frames:
        im = Image.fromarray(np.clip(f[r0:r1], 0, 255).astype(np.uint8))
        g = np.asarray(resize_wrap(im, rows / (r1 - r0), opaque=True)).astype(np.float32)[:rows]
        means.append(g.reshape(-1, 3).mean(0))
        cells.append(g)
    W = cells[0].shape[1]
    target = np.mean(means, 0)
    top = b.get("top", 0.0) * ppu
    wv = wavy(W, seed=int(b["r0"]) + 3) * 0.35 * top
    ys = np.arange(rows, dtype=np.float32)[:, None]
    t = np.clip((ys - (0.15 * top + wv[None, :] * 0.5)) / max(1.0, top), 0, 1) if top > 0 else np.ones((rows, W), np.float32)
    al = t * t * (3 - 2 * t)
    bot = b.get("bottom", 0.0) * ppu
    if bot > 0:
        wb = wavy(W, (2, 6, 11), int(b["r1"]) + 7) * 0.3 * bot
        u = np.clip((rows - ys - wb[None, :] * 0.5) / bot, 0, 1)
        al = al * u * u * (3 - 2 * u)
    for g, m in zip(cells, means):
        g = np.clip(g * (target / np.maximum(m, 1))[None, None, :], 0, 255)
        cell = np.zeros((RIVER3_GUTTER + rows, W, 4), np.float32)
        cell[RIVER3_GUTTER:, :, :3] = g
        cell[RIVER3_GUTTER:, :, 3] = al * 255
        out.append(cell)
    return out, W, rows


def river_bands(name):
    c = RIVER3[name]
    cache = {}

    def load(src):
        if src not in cache:
            fd = os.path.join(V3_FRAMES, src)
            cache[src] = []
            for fn in sorted(os.listdir(fd)):
                if fn.endswith(".png"):
                    im = Image.open(os.path.join(fd, fn)).convert("RGB")
                    im = im if NOGRADE else _grade(im, "bg", "B", "ground", "river")
                    cache[src].append(np.asarray(im).astype(np.float32))
        return cache[src]
    ppu = c["ppu"]
    blocks = []
    metas = []
    y = 0
    for b in c["bands"]:
        cells, W, rows = river_band_cells(load(b.get("src", c["src"])), b, ppu)
        cell = RIVER3_GUTTER + rows
        blocks.append(np.concatenate(cells, 0))
        metas.append(dict(y0=y, cell=cell, frames=len(cells), pw=W, width=round(W / ppu, 4), units=round(cell / ppu, 4),
                          y=round(b["y"] + RIVER3_GUTTER / ppu, 4), drift=b["drift"], bob=b["bob"], period=b["period"],
                          phase=b["phase"], fps=b["fps"], **({"pin": b["pin"]} if b.get("pin") else {})))
        y += cell * len(cells)
    cap = None
    if c.get("cap"):
        p = os.path.join(V3_DIR, c["cap"] + ".png")
        if os.path.exists(p):
            im = clean_cutout(Image.open(p).convert("RGBA"))
            im = im if NOGRADE else _grade(im, "bg", "B", "ground", "ground_bank")
            units = RIVER3_CAP["units"]
            h = int(round(units * ppu * 1.5 / 2)) * 2
            w = int(round(im.width * h / im.height / 2)) * 2
            im = resize_rgba(im, h / im.height)
            a = np.asarray(im).astype(np.float32)[:h, :w]
            hh, ww = a.shape[:2]
            xs = (np.arange(ww, dtype=np.float32) + 0.5) / ww
            ys = (np.arange(hh, dtype=np.float32) + 0.5) / hh
            fl = np.clip(xs / RIVER3_CAP["left"], 0, 1)
            ft = np.clip((ys[:, None] - 0.02 - 0.02 * wavy(ww, (2, 5, 9), 11)[None, :]) / RIVER3_CAP["fade_top"], 0, 1)
            a[..., 3] *= (fl * fl * (3 - 2 * fl))[None, :] * ft * ft * (3 - 2 * ft)
            blocks.append(a)
            cap = dict(y0=y, w=a.shape[1], h=a.shape[0], units=units, top=RIVER3_CAP["top"], at=RIVER3_CAP["at"])
            y += a.shape[0]
    Wmax = max(b.shape[1] for b in blocks)
    Wmax += Wmax % 2
    atlas = np.zeros((y, Wmax, 4), np.float32)
    yy = 0
    for b in blocks:
        atlas[yy:yy + b.shape[0], :b.shape[1]] = b
        yy += b.shape[0]
    im = Image.fromarray(np.clip(atlas, 0, 255).astype(np.uint8))
    return im, metas, cap, c


FLOW3 = dict(name="mid_waterfall_flow", base="mid_waterfall", box=(0.28, 0.16, 0.8, 0.9), frames=6, fps=8, period=0.55,
             scale=0.5, at=112.0)


def waterfall_flow():
    c = FLOW3
    bd = json.load(open(JSONPATH))[c["base"]]
    im = Image.open(os.path.join(BGDIR, c["base"] + EXT)).convert("RGBA")
    W, H = im.size
    x0, y0, x1, y1 = (int(round(c["box"][0] * W)) // 2 * 2, int(round(c["box"][1] * H)) // 2 * 2,
                      int(round(c["box"][2] * W)) // 2 * 2, int(round(c["box"][3] * H)) // 2 * 2)
    a = np.asarray(im.crop((x0, y0, x1, y1))).astype(np.float32)
    rgb = a[..., :3] / 255
    lum = rgb.mean(2)
    water = np.clip((lum - 0.42) / 0.18, 0, 1) * np.clip((rgb[..., 2] - 0.8 * rgb[..., 1] + 0.12) / 0.12, 0, 1)
    water = ndimage.gaussian_filter(water, 3) * (a[..., 3] / 255)
    water = np.clip(water * 1.6, 0, 1)
    hh = a.shape[0]
    P = max(8, int(round(c["period"] / bd["units"] * H)))
    frames = []
    n = c["frames"]
    for k in range(n):
        ph = k / n
        d1 = int(round(ph * P))
        f1 = np.roll(a, d1, axis=0)
        f2 = np.roll(a, d1 - P, axis=0)
        w = 0.5 - 0.5 * np.cos(2 * np.pi * ph)
        flow = f1 * (1 - w) + f2 * w
        m = water[..., None]
        out = a * (1 - m) + flow * m
        out[..., 3] = a[..., 3] * m[..., 0]
        frames.append(out)
    fw = int(round((x1 - x0) * c["scale"] / 2)) * 2
    fh = int(round(hh * c["scale"] / 2)) * 2
    cells = [np.asarray(resize_rgba(Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)), fh / hh)).astype(np.float32)[:fh, :fw] for f in frames]
    atlas = Image.fromarray(np.clip(np.concatenate(cells, 0), 0, 255).astype(np.uint8))
    save_bg(c["name"], atlas, False, 84)
    ppu = H / bd["units"]
    units = (y1 - y0) / ppu
    base = bd["base"] + (H - y1) / ppu
    dxu = ((x0 + x1) / 2 - W / 2) / ppu
    p = bd["parallax"]
    meta = json.load(open(JSONPATH))
    meta[c["name"]] = {"file": f"{FILE_PREFIX}{c['name']}.webp", "w": fw, "h": fh, "layer": bd["layer"], "units": round(units, 4),
                       "base": round(base, 4), "tile": "none", "parallax": p, "zones": bd["zones"], "v2": 1, "graded": 1,
                       "frames": n, "fps": c["fps"],
                       "note": "the waterfall's falling water (SPEC-V3 V3.23): frames stacked top to bottom, over mid_waterfall"}
    json.dump(meta, open(JSONPATH, "w"), indent=1)
    print(f"bg {c['name']}: {fw}x{fh} x{n}, at {c['at'] + dxu / p:.3f}")
    return round(c["at"] + dxu / p, 3)


RIVER3_CAP = dict(units=3.6, top=0.85, at=0.34, left=0.3, fade_top=0.1)
use_v3()


def zone_of(cfg):
    return cfg["zones"][0]


def clean_cutout(im, min_frac=0.004, thr=10):
    a = np.asarray(im).copy()
    al = a[:, :, 3]
    al[al < thr] = 0
    lab, n = ndimage.label(al > 40)
    if n > 1:
        sizes = ndimage.sum(np.ones_like(al), lab, range(1, n + 1))
        big = sizes.max()
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes >= big * min_frac
        grown = ndimage.binary_dilation(keep[lab], iterations=3)
        al[~grown] = 0
    a[:, :, 3] = al
    return Image.fromarray(a)


def trim_rgba(im, pad=2, keep_bottom=True):
    bb = bbox(np.asarray(im), 8)
    if bb is None:
        return im
    x0, y0, x1, y1 = bb
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), y1 if keep_bottom else min(im.height, y1 + pad)))


def lum(rgb):
    return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


def game_y_rows(h, units, base):
    return base + (h - 0.5 - np.arange(h)) / h * units


def rgb_to_hsv(rgb):
    r, g, b = rgb[..., 0] / 255, rgb[..., 1] / 255, rgb[..., 2] / 255
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    rm = m & (mx == r)
    gm = m & (mx == g) & ~rm
    bm = m & ~rm & ~gm
    h[rm] = ((g - b)[rm] / d[rm]) % 6
    h[gm] = (b - r)[gm] / d[gm] + 2
    h[bm] = (r - g)[bm] / d[bm] + 4
    h *= 60
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)
    return h, s, mx


def hue_near(h, c, w):
    d = np.abs(((h - c) + 180) % 360 - 180)
    return np.clip(1 - d / w, 0, 1)


def cast_masks(rgb):
    h, s, v = rgb_to_hsv(rgb)
    mustard = hue_near(h, 38, 16) * np.clip((s - 0.42) / 0.2, 0, 1) * np.clip((v - 0.5) / 0.15, 0, 1)
    coral = hue_near(h, 6, 16) * np.clip((s - 0.45) / 0.2, 0, 1) * np.clip((v - 0.42) / 0.15, 0, 1)
    steel = hue_near(h, 212, 22) * np.clip(1 - np.abs(s - 0.26) / 0.16, 0, 1) * np.clip(1 - np.abs(v - 0.5) / 0.2, 0, 1)
    return mustard, coral, steel


def lane_weight(h, units, base, top=LANE_TOP):
    y = game_y_rows(h, units, base)
    t = np.clip((top + 1.0 - y) / 1.0, 0, 1)
    return t * t * (3 - 2 * t)


def lane_grade(im, cfg, zone):
    tw = TWEAK.get(cfg["_name"], {})
    a = np.asarray(im).astype(np.float32)
    rgb, al = a[:, :, :3], a[:, :, 3:4]
    h = a.shape[0]
    w = lane_weight(h, cfg["units"], cfg["base"], cfg.get("lane_top", LANE_TOP))[:, None, None]
    if w.max() <= 0:
        return im
    k = tw.get("lane", cfg.get("lane", 0.2))
    shade = np.array(SHADE[zone], np.float32)
    sig = tw.get("soft", cfg.get("lane_soft", 1.1))
    pre = rgb * al / 255
    pb = np.stack([ndimage.gaussian_filter(pre[:, :, i], sig) for i in range(3)], axis=2)
    ab = ndimage.gaussian_filter(al[:, :, 0] / 255, sig)[..., None]
    blur = np.where(ab > 1e-3, pb / np.maximum(ab, 1e-3), rgb) if sig > 0 else rgb
    soft = rgb * (1 - 0.75 * w) + blur * (0.75 * w)
    mu, co, st = cast_masks(soft)
    l = lum(soft)[..., None]
    grey = soft * 0.35 + l * 0.65
    m_wc = (np.maximum(mu, co)[..., None]) * w
    soft = soft * (1 - 0.7 * m_wc) + (grey * 0.8 + shade * 0.2) * 0.85 * (0.7 * m_wc)
    soft = soft * (1 - 0.6 * st[..., None] * w) + (soft * np.array([0.9, 1.0, 0.92]) * 0.85) * (0.6 * st[..., None] * w)
    l = lum(soft)[..., None]
    knee = 150.0
    over = np.clip(l - knee, 0, None)
    soft = soft - over * 0.55 * w
    dark = 1 - k * w
    soft = soft * dark
    mix = cfg.get("lane_mix", 0.14)
    soft = soft * (1 - mix * w) + shade * (mix * w) * (1 + k)
    out = np.concatenate([np.clip(soft, 0, 255), al], axis=2)
    return Image.fromarray(out.astype(np.uint8))


def dehaze(im, k, t_min=0.5, win=0.012):
    if not k:
        return im
    a = np.asarray(im).astype(np.float32)
    rgb, al = a[:, :, :3] / 255, a[:, :, 3]
    solid = al > 200
    dark0 = rgb.min(axis=2)
    if solid.sum() < 1000:
        return im
    thr = np.percentile(dark0[solid], 99.0)
    A = np.median(rgb[solid & (dark0 >= thr)], axis=0)
    A = np.clip(A, 0.2, 1.0)
    w = max(3, int(round(max(a.shape[:2]) * win)))
    dk = (rgb / A).min(axis=2)
    dk = np.where(solid, dk, 1.0)
    dk = ndimage.minimum_filter(dk, size=w)
    dk = ndimage.gaussian_filter(dk, w * 1.5)
    t = np.clip(1 - k * dk, t_min, 1)[..., None]
    out = (rgb - A) / t + A
    out = np.where(solid[..., None] | (al[..., None] > 0), out, rgb)
    a[:, :, :3] = np.clip(out, 0, 1) * 255
    return Image.fromarray(a.astype(np.uint8))


def recede_grade(im, cfg, zone):
    r = TWEAK.get(cfg["_name"], {}).get("recede")
    if not r:
        return im
    a = np.asarray(im).astype(np.float32)
    rgb, al = a[:, :, :3], a[:, :, 3:4]
    sig = r.get("soft", 0.7)
    pre = rgb * al / 255
    pb = np.stack([ndimage.gaussian_filter(pre[:, :, i], sig) for i in range(3)], axis=2)
    ab = ndimage.gaussian_filter(al[:, :, 0] / 255, sig)[..., None]
    rgb = np.where(ab > 1e-3, pb / np.maximum(ab, 1e-3), rgb)
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), al], axis=2).astype(np.uint8))


def air_rgb(zone):
    try:
        import gradelib
        p = gradelib.params("bg", zone, "far")
        return np.clip(gradelib.lab_to_rgb8(np.array(p["fog"], np.float64)), 0, 255).astype(np.float32)
    except Exception:
        return np.array([110, 140, 160], np.float32)


def far_foot(im, cfg, zone):
    a = np.asarray(im).astype(np.float32)
    rgb, al = a[:, :, :3], a[:, :, 3:4]
    k = TWEAK.get(cfg["_name"], {}).get("far", cfg["far"])
    tint = air_rgb(zone)
    y = np.linspace(0, 1, a.shape[0])[:, None, None]
    kk = (np.clip((y - 0.6) / 0.4, 0, 1) ** 1.2) * k
    rgb = rgb * (1 - kk) + tint * kk
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), al], axis=2).astype(np.uint8))


FG_TINT = np.array([0.42, 0.42, 0.52], np.float32)


def fg_treat(im, cfg, zone):
    a = np.asarray(im).astype(np.float32)
    rgb, al = a[:, :, :3], a[:, :, 3] / 255.0
    sig = cfg.get("blur_px", 1.5)
    pad = int(4 * sig) + 4
    loop = cfg["tile"] == "repeat"
    sp = 0 if loop else pad
    rgb = np.pad(rgb, ((pad, 0), (sp, sp), (0, 0)), mode="edge")
    al = np.pad(al, ((pad, 0), (sp, sp)))
    h, w = al.shape
    l = lum(rgb) / 255.0
    body = rgb * FG_TINT + INDIGO * 0.3
    d = 3
    sh = np.zeros_like(al)
    sh[d:, :-d] = al[:-d, d:]
    rim = np.clip(al - sh, 0, 1)
    rim = ndimage.gaussian_filter(rim, d * 0.5) * al
    rim = np.clip(rim * 1.8, 0, 1)[..., None]
    warm = np.array(FG_RIM[zone], np.float32) * (0.45 + 0.75 * l[..., None])
    rgb = body * (1 - rim * 0.8) + warm * rim * 0.8
    fw = int(w * 0.14)
    for side in (() if loop else (0, 1)):
        col = al[:, :4] if side == 0 else al[:, -4:]
        if col.max() > 0.3:
            ramp = np.linspace(0, 1, fw) ** 1.5
            if side == 0:
                al[:, :fw] *= ramp[None, :]
            else:
                al[:, -fw:] *= ramp[::-1][None, :]
    if al[-4:].max() > 0.3:
        fb = int(0.35 * h / cfg["units"])
        al[-fb:] *= (np.linspace(1, 0, fb) ** 1.3)[:, None]
    pre = np.concatenate([rgb * al[..., None], al[..., None]], axis=2)
    pre = np.stack([ndimage.gaussian_filter(pre[:, :, i], sig, mode=("nearest", "wrap") if loop else "reflect")
                    for i in range(4)], axis=2)
    alb = np.clip(pre[:, :, 3:4], 0, 1)
    rgb = np.where(alb > 1e-3, pre[:, :, :3] / np.maximum(alb, 1e-3), 0)
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), alb * 255], axis=2).astype(np.uint8))


def side_fade(im, frac=0.08):
    a = np.asarray(im).copy()
    fw = int(a.shape[1] * frac)
    for side in (0, 1):
        col = a[:, :3, 3] if side == 0 else a[:, -3:, 3]
        if (col.max(axis=1) > 128).mean() > 0.15:
            ramp = np.linspace(0, 1, fw) ** 1.4
            if side == 0:
                a[:, :fw, 3] = (a[:, :fw, 3] * ramp[None, :]).astype(np.uint8)
            else:
                a[:, -fw:, 3] = (a[:, -fw:, 3] * ramp[::-1][None, :]).astype(np.uint8)
    return Image.fromarray(a)


def make_ground(im, cfg):
    tw = TWEAK.get(cfg["_name"], {})
    src = im.convert("RGB")
    W, H = src.size
    xa, xb = tw.get("xr", (0, W))
    walk = tw.get("walk", cfg["walk"]) * H
    ch = min((xb - xa) * 640 / 2048, walk / 0.2, (H - walk) / 0.8)
    cw = ch * 2048 / 640
    x0 = xa + (xb - xa - cw) / 2
    y0 = walk - 0.2 * ch
    crop = src.crop((int(round(x0)), int(round(y0)), int(round(x0 + cw)), int(round(y0 + ch)))).resize((2048, 640), Image.LANCZOS)
    a = np.asarray(crop).astype(np.float32)
    ppu = 640 / cfg["units"]
    wl = 128.0
    ys = np.arange(640, dtype=np.float32)
    lift = tw.get("lift", 0.08)
    if lift:
        kl = (np.clip(1 - (ys - wl) / (0.6 * ppu), 0, 1) * (ys >= wl - 4))[:, None, None] * lift
        a = 255 - (255 - a) * (1 - kl) + np.array([6, 3, -4], np.float32) * kl
    k = (np.clip((ys / 640 - 0.55) / 0.45, 0, 1) ** 1.5 * 0.5)[:, None, None]
    a = a * (1 - k) + INDIGO * k
    above = tw.get("above", 0.3)
    rng = np.random.default_rng(3)
    n = ndimage.gaussian_filter1d(rng.normal(size=2048), 22, mode="reflect")
    n = n / (np.abs(n).max() + 1e-6) * 0.05 * ppu
    top = wl - above * ppu + n
    solid = wl - 0.06 * ppu
    t = np.clip((ys[:, None] - top[None, :]) / np.maximum(solid - top[None, :], 1), 0, 1)
    al = t * t * (3 - 2 * t)
    return Image.fromarray(np.concatenate([np.clip(a, 0, 255), al[..., None] * 255], axis=2).astype(np.uint8))


def make_ground_wide(im, cfg):
    src = im.convert("RGBA")
    W, H = src.size
    cover = np.asarray(src)[..., 3].mean(1) / 255
    walk = V3_WALK.get(cfg["_name"], float(np.argmax(cover > 0.98)) / H) * H
    ch = min(walk / 0.2, (H - walk) / 0.8)
    y0 = walk - 0.2 * ch
    crop = src.crop((0, int(round(y0)), W, int(round(y0 + ch))))
    OH = 512
    crop = resize_wrap(crop, OH / crop.height)
    a = np.asarray(crop).astype(np.float32)[:OH]
    OH, OW = a.shape[:2]
    ppu = OH / cfg["units"]
    wl = 0.2 * OH
    ys = np.arange(OH, dtype=np.float32)
    rgb = a[..., :3]
    lift = TWEAK.get(cfg["_name"], {}).get("lift", 0.08)
    if lift:
        kl = (np.clip(1 - (ys - wl) / (0.6 * ppu), 0, 1) * (ys >= wl - 4))[:, None, None] * lift
        rgb = 255 - (255 - rgb) * (1 - kl) + np.array([6, 3, -4], np.float32) * kl
    k = (np.clip((ys / OH - 0.55) / 0.45, 0, 1) ** 1.5 * 0.5)[:, None, None]
    rgb = rgb * (1 - k) + INDIGO * k
    top = wl - 0.5 * ppu + wavy(OW, (4, 9, 17), 3) * 0.06 * ppu
    t = np.clip((ys[:, None] - top[None, :]) / (0.12 * ppu), 0, 1)
    al = a[..., 3] / 255 * (t * t * (3 - 2 * t))
    al = np.maximum(al, (ys[:, None] > wl + 0.1 * ppu).astype(np.float32))
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), al[..., None] * 255], axis=2).astype(np.uint8))


RIVER_TILES = ["river_a", "river_b", "river_c"]
RIVER_SEQ = [(0, 0.0), (1, 0.0), (2, 0.0), (0, 0.5), (1, 0.5), (2, 0.5), (0, 0.25), (1, 0.75), (2, 0.0)]
RIVER_PPU = 120
RIVER_TOP = 1.2
RIVER_LINE = -0.3
RIVER_DEPTH = 4.2
RIVER_W = (58.5, 149.5)
RIVER_SPAN = (66.0, 130.4)
RIVER_SIDES = {"river_side_a": (58.5, 66.6, (1.5, 0.0), (0.0, 0.6)),
               "river_side_b": (129.0, 149.5, (0.6, 0.0), (1.5, 0.0))}
RIVER_CROP = 24
_river = {}


def even_tile(a, ppu):
    from gradelib import rgb8_to_lab, lab_to_rgb8
    H, W = a.shape[:2]
    yy = (np.arange(H)[:, None] + 0.5) / H
    xx = np.arange(W)[None, :]
    top = np.clip(1 - (yy - 0.25) / 0.3, 0, 1)
    lum = a.mean(axis=2)
    Lc = ndimage.gaussian_filter(lum, (0.1 * ppu, 0.07 * ppu), mode="reflect")
    ex = np.clip(Lc - np.median(Lc, axis=1, keepdims=True) - 3.0, 0, None) * top
    prof = ndimage.gaussian_filter1d(ex[: int(0.45 * H)].sum(axis=0), 0.1 * ppu)
    xc = int(np.argmax(prof[W // 2:])) + W // 2
    dx = int(round(4.0 * ppu))
    t = np.clip((0.6 * ppu - np.abs(xx - xc)) / (0.25 * ppu), 0, 1) * np.clip(1 - (yy - 0.4) / 0.2, 0, 1)
    m = (t * t * (3 - 2 * t))[..., None]
    a = a * (1 - m) + np.roll(a, dx, axis=1) * m
    lab = rgb8_to_lab(a)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    Lw = ndimage.gaussian_filter(L, (0.12 * ppu, 1.0 * ppu), mode="reflect")
    L = L - 0.85 * (Lw - Lw.mean(axis=1, keepdims=True))
    Lc = ndimage.gaussian_filter(L, (0.1 * ppu, 0.07 * ppu), mode="reflect")
    L = L - 0.8 * np.clip(Lc - np.median(Lc, axis=1, keepdims=True) - 2.0, 0, None) * top
    C = np.hypot(A, B)
    hue = (np.degrees(np.arctan2(B, A)) + 360) % 360
    warm = np.clip((C - 8) / 16, 0, 1) * np.clip(1 - np.abs(((hue - 55 + 180) % 360) - 180) / 45, 0, 1)
    k = ndimage.gaussian_filter(0.55 * warm * np.clip(1 - (yy - 0.3) / 0.25, 0, 1), 2)
    A, B = A * (1 - k), B * (1 - k)
    C = np.hypot(A, B)
    hue = (np.degrees(np.arctan2(B, A)) + 360) % 360
    lime = np.clip((C - 15) / 15, 0, 1) * np.clip(1 - np.abs(hue - 122) / 22, 0, 1) * np.clip(1 - (yy - 0.3) / 0.2, 0, 1)
    lime = ndimage.gaussian_filter(lime, 1.5)
    h2 = np.radians(hue + 12 * lime)
    A, B = C * np.cos(h2), C * np.sin(h2)
    L = L - 4 * lime
    out = np.stack([L, A, B], axis=-1)
    return np.clip(lab_to_rgb8(out), 0, 255).astype(np.float32)


def quilt(L, R, ov):
    s = max(2.0, ov / 10)
    pad = int(3 * s)
    la = ndimage.gaussian_filter(L[:, -(ov + pad):], (s, s, 0), mode="nearest")[:, pad:]
    lb = ndimage.gaussian_filter(R[:, :ov + pad], (s, s, 0), mode="nearest")[:, :ov]
    a, b = L[:, -ov:], R[:, :ov]
    err = ((a - la - (b - lb)) ** 2).sum(axis=2) + 0.3 * ((a - b) ** 2).sum(axis=2)
    err = ndimage.gaussian_filter(err, 1.5)
    err[:, :ov // 6] += 1e9
    err[:, -(ov // 6):] += 1e9
    H = err.shape[0]
    cost = err.copy()
    st = 2
    for y in range(1, H):
        prev = cost[y - 1]
        best = prev.copy()
        for k in range(1, st + 1):
            best = np.minimum(best, np.minimum(np.r_[[np.inf] * k, prev[:-k]], np.r_[prev[k:], [np.inf] * k]))
        cost[y] += best
    path = np.zeros(H, int)
    path[-1] = int(np.argmin(cost[-1]))
    for y in range(H - 2, -1, -1):
        x = path[y + 1]
        lo, hi = max(0, x - st), min(ov, x + st + 1)
        path[y] = lo + int(np.argmin(cost[y, lo:hi]))
    xs = np.arange(ov)[None, :]
    m = (xs < path[:, None]).astype(np.float32)
    m = ndimage.gaussian_filter(m, (1.5, 3.0))[..., None]
    t = (np.arange(ov) + 0.5) / ov
    r = (1 - t * t * (3 - 2 * t))[None, :, None]
    mid = (la * r + lb * (1 - r)) + ((a - la) * m + (b - lb) * (1 - m))
    return np.concatenate([L[:, :-ov], mid, R[:, ov:]], axis=1)


def river_tiles():
    if "tiles" in _river:
        return _river["tiles"]
    tiles = []
    for n in RIVER_TILES:
        im = load_rgba(n)
        if im is None:
            raise RuntimeError("river tile missing: " + n)
        im = im.convert("RGB")
        im = im if NOGRADE else _grade(im, "bg", "B", "ground", "river")
        crop = int(round(RIVER_CROP * im.height / 1280))
        t = np.asarray(im).astype(np.float32)[crop:]
        tiles.append(even_tile(t, t.shape[0] / RIVER_DEPTH))
    _river["tiles"] = tiles
    return tiles


def river_parts():
    if "parts" in _river:
        return _river["parts"]
    tiles = river_tiles()
    H = tiles[0].shape[0]
    ppu_src = H / RIVER_DEPTH
    ov = int(round(1.0 * ppu_src))
    wins = []
    for t, r in RIVER_SEQ:
        W = tiles[t].shape[1]
        c = int(round(r * W))
        wins += [tiles[t][:, c:]] + ([tiles[t][:, :c]] if c > 0 else [])
    strip = wins[0]
    for w in wins[1:]:
        strip = quilt(strip, w, ov)
    need = (RIVER_W[1] - RIVER_W[0]) * ppu_src
    if strip.shape[1] < need:
        raise RuntimeError(f"river strip too short: {strip.shape[1] / ppu_src:.1f} of {need / ppu_src:.1f} units")
    strip = strip[:, : int(np.ceil(need)) + 2]
    s = RIVER_PPU / ppu_src
    im = Image.fromarray(np.clip(strip, 0, 255).astype(np.uint8)).resize(
        (int(round(strip.shape[1] * s)), int(round(H * s))), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    _river["strip"] = a
    line = int(round((RIVER_TOP - RIVER_LINE) * RIVER_PPU))
    col = lambda x: int(round((x - RIVER_W[0]) * RIVER_PPU))
    soft = np.clip((np.arange(line) + 0.5) / 4.0, 0, 1)[:, None]

    def rgba(rgb, al):
        return Image.fromarray(np.clip(np.concatenate([rgb, al[..., None] * 255], axis=2), 0, 255).astype(np.uint8))

    parts = {}
    c0, c1 = col(RIVER_SPAN[0]), col(RIVER_SPAN[1])
    parts["river_back"] = rgba(a[:line, c0:c1], np.ones((line, c1 - c0), np.float32) * soft)
    parts["river_front"] = rgba(a[line:, c0:c1], np.ones((a.shape[0] - line, c1 - c0), np.float32))
    for n, (x0, x1, (fi, fi_at), (fo, fo_at)) in RIVER_SIDES.items():
        c0, c1 = col(x0), col(x1)
        xs = RIVER_W[0] + (np.arange(c0, c1) + 0.5) / RIVER_PPU
        ss = lambda t: t * t * (3 - 2 * t)
        al = np.ones(c1 - c0, np.float32)
        if fi:
            al *= ss(np.clip((xs - x0 - fi_at) / fi, 0, 1))
        if fo:
            al *= ss(np.clip((x1 - fo_at - xs) / fo, 0, 1))
        parts[n] = rgba(a[:line, c0:c1], al[None, :] * soft)
    _river["parts"] = parts
    print(f"  river: {len(wins)} windows quilted from {len(RIVER_TILES)} tiles, "
          + ", ".join(f"{k} {v.size[0]}x{v.size[1]}" for k, v in parts.items()))
    return parts


def bank_water(im, units, keep=0.3):
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    H, W = a.shape[:2]
    ppu = H / units
    n = int(round(keep * ppu))
    t = river_tiles()[0]
    k = ppu / (t.shape[0] / RIVER_DEPTH)
    band = Image.fromarray(np.clip(t[: int(np.ceil(n / k)) + 2], 0, 255).astype(np.uint8))
    band = band.resize((max(1, int(round(band.width * k))), max(1, int(round(band.height * k)))), Image.LANCZOS)
    band = np.asarray(band).astype(np.float32)
    band = np.concatenate([band] * int(np.ceil(W / band.shape[1])), axis=1)[:n, :W]
    out = np.zeros((H + n, W, 4), np.float32)
    out[:H] = a
    out[H:, :, :3] = band
    y = (np.arange(n) + 0.5) / n
    out[H:, :, 3] = (1 - y * y * (3 - 2 * y))[:, None] * 255
    for i in range(1, 4):
        w = 0.5 * (1 - i / 4)
        out[H - i, :, :3] = out[H - i, :, :3] * (1 - w) + band[0] * w
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), units * (H + n) / H


def make_shafts(w=1024, h=1024, seed=11):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ang = np.radians(24)
    u = xx + (h - yy) * np.tan(ang)
    a = np.zeros((h, w), np.float32)
    for _ in range(7):
        c = rng.uniform(0.05, 1.4) * w
        width = rng.uniform(0.02, 0.06) * w
        a += rng.uniform(0.45, 1.0) * np.exp(-0.5 * ((u - c) / width) ** 2)
    n = ndimage.gaussian_filter(rng.normal(size=(h // 8, w // 8)), 5)
    n = np.asarray(Image.fromarray(((n - n.min()) / (np.ptp(n) + 1e-6) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                   np.float32) / 255
    fall = np.clip(1 - yy / (h * 0.78), 0, 1) ** 1.1 * np.clip(yy / (h * 0.18), 0, 1) ** 1.2
    a = a * (0.6 + 0.8 * n) * fall
    a = ndimage.gaussian_filter(a, w * 0.005)
    a = np.clip(a / max(a.max(), 1e-6), 0, 1) * 0.7
    rgb = np.empty((h, w, 3), np.float32)
    rgb[:] = SHAFT_GOLD
    return Image.fromarray(np.dstack([rgb, a * 255]).astype(np.uint8))


SHAFT_GOLD = [255, 220, 156]


def find_horizon(im):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    rows = a.mean(axis=1)
    top = a.shape[0] // 3
    diff = np.abs(np.diff(rows[:top], axis=0)).sum(axis=1)
    diff[:8] = 0
    return int(np.argmax(diff)) + 1


def make_sea(im, ext=0.0):
    hz = find_horizon(im) + 2
    im = im.convert("RGB").crop((0, hz, im.width, im.height))
    k = int(round(im.width * ext))
    if k > 0:
        out = Image.new("RGB", (im.width + k, im.height))
        out.paste(im.crop((0, 0, k, im.height)).transpose(Image.FLIP_LEFT_RIGHT), (0, 0))
        out.paste(im, (k, 0))
        im = out
    return im


def sun_path_x(im):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    top = a[: max(4, a.shape[0] // 2)]
    col = lum(top).mean(axis=0)
    col = ndimage.gaussian_filter1d(col, max(2, a.shape[1] // 120))
    return float(np.argmax(col)) / a.shape[1]


def sun_at(meta, p=None, sea_at=None):
    m = meta.get("sea")
    if not m:
        return 0.0
    p = p or m["parallax"]
    wu = m["units"] * m["w"] / m["h"]
    if m["tile"] == "none":
        X = (sea_at or 0) * m["parallax"] + (m.get("sunx", 0.5) - 0.5) * wu
    else:
        X = m.get("sunx", 0.5) * wu
    return round(X / p, 2)


def sea_at(pieces):
    for it in pieces:
        if it[0] == "sea" and isinstance(it[1], (int, float)):
            return it[1]
    return None


SUN_GLOW = (255, 220, 168)


def make_sun(im, glitter=True):
    im = trim_rgba(clean_cutout(im), 0)
    D = im.width
    W = int(D * 3.0)
    H = int(D * 3.0)
    cx = W // 2
    cut_y = int(H * 0.56)
    disc_top = cut_y - int(D * 0.72)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cy = disc_top + D / 2
    r = np.sqrt((xx - cx) ** 2 + ((yy - cy) * np.where(yy > cut_y, 2.2, 1.0)) ** 2) / (D / 2)
    glow = np.clip(np.exp(-((r - 0.9) / 0.9) ** 2) * 0.55 + np.exp(-((r - 0.9) / 0.35) ** 2) * 0.35, 0, 1)
    glow[r < 0.9] = 0.9
    col = np.zeros((H, W, 3), np.float32)
    col[:] = np.array(SUN_GLOW, np.float32)
    canvas = np.concatenate([col, glow[..., None] * 255], axis=2)
    rng = np.random.default_rng(7)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(g)
    for i in range(260 if glitter else 0):
        t = rng.random() ** 1.4
        y = cut_y + 4 + t * (H - cut_y - 10)
        spread = D * (0.55 - 0.25 * t) * (rng.normal() * 0.55)
        L = D * (0.04 + 0.18 * rng.random()) * (1 - 0.6 * t)
        th = max(2, int(D * 0.012 * (1 - 0.5 * t)))
        c = (255, 238, 196, int(255 * (0.95 - 0.6 * t)))
        dr.rounded_rectangle([cx + spread - L / 2, y, cx + spread + L / 2, y + th], radius=th // 2, fill=c)
    g = g.filter(ImageFilter.GaussianBlur(0.6))
    base = Image.alpha_composite(Image.fromarray(canvas.astype(np.uint8)), g)
    da = np.asarray(im).copy()
    da[cut_y - disc_top:, :, 3] = 0
    base.alpha_composite(Image.fromarray(da), (cx - D // 2, disc_top))
    return base, (H - cut_y) / H


def target_size(im, cfg):
    layer = cfg["layer"]
    m = cfg.get("max_side", MAX_SIDE[layer])
    s = 1.0
    ppu = cfg.get("ppu", PPU_TARGET.get(layer))
    if ppu:
        s = min(1.0, ppu * cfg["units"] / im.height)
    s = min(s, m / max(im.size))
    return s


def save_bg(name, im, opaque, q=84):
    d = BGDIR
    os.makedirs(d, exist_ok=True)
    full = os.path.join(d, name + EXT)
    half = os.path.join(d, name + "@half" + EXT)
    meth = 0 if FAST else 6
    if opaque:
        im = im.convert("RGB")
        im.save(full, quality=q, method=meth)
        if not FAST:
            im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(half, quality=q, method=meth)
    else:
        im = bleed(im, 4)
        im.save(full, quality=q, alpha_quality=88, method=meth, exact=True)
        if not FAST:
            bleed(resize_rgba(im, 0.5), 3).save(half, quality=q, alpha_quality=88, method=meth, exact=True)
    return full


def archive_pale():
    d = os.path.join(OUT, "bg")
    if os.path.abspath(BGDIR) != os.path.abspath(d):
        return
    ad = os.path.join(SRC, "bg", "archive-pale", "packed")
    os.makedirs(ad, exist_ok=True)
    moved = 0
    for n in PALE:
        for suf in (".webp", "@half.webp"):
            p = os.path.join(d, n + suf)
            if not os.path.exists(p):
                continue
            if n not in BG:
                shutil.move(p, os.path.join(ad, n + suf))
                moved += 1
            elif not os.path.exists(os.path.join(ad, n + suf)) and not json.load(open(JSONPATH)).get(n, {}).get("v2"):
                shutil.copy2(p, os.path.join(ad, n + suf))
    if moved:
        print(f"archived {moved} pale packed files -> {ad}")


def archive_retired():
    if os.path.abspath(BGDIR) != os.path.abspath(os.path.join(OUT, "bg")):
        return
    moved = 0
    for names, sub in ((SHORE1, "archive-shore1"), (RETIRED, "archive-v2")):
        ad = os.path.join(SRC, "bg", sub, "packed")
        for n in names:
            if n in BG:
                continue
            for suf in (".webp", "@half.webp"):
                p = os.path.join(BGDIR, n + suf)
                if os.path.exists(p):
                    os.makedirs(ad, exist_ok=True)
                    shutil.move(p, os.path.join(ad, n + suf))
                    moved += 1
    if moved:
        print(f"archived {moved} packed files of retired pieces")


def open_windows(im, reveal_u=0.14, units=None, min_area=0.0015):
    from gradelib import rgb8_to_lab
    W0, H0 = im.size
    sm = im.resize((max(8, W0 // 3), max(8, H0 // 3)), Image.LANCZOS)
    a = np.asarray(sm.convert("RGBA")).astype(np.float32)
    H, W = a.shape[:2]
    lab = rgb8_to_lab(a[..., :3])
    L, C = lab[..., 0], np.hypot(lab[..., 1], lab[..., 2])
    hue = (np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) + 360) % 360
    solid = a[..., 3] > 128
    sky = ndimage.binary_opening(solid & (L > 50) & (C > 18) & ~((hue > 85) & (hue < 170)), iterations=2)
    stone = solid & (C < 14)
    lab_, n = ndimage.label(sky)
    mask = np.zeros((H, W), bool)
    found = 0
    for i, sl in enumerate(ndimage.find_objects(lab_), 1):
        comp = lab_[sl] == i
        if comp.sum() < min_area * H * W:
            continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        w = x1 - x0
        cx0, cx1 = x0 + int(w * 0.15), x1 - int(w * 0.15)
        sill = min(H, y1 + int(w * 1.2))
        for y in range(y1, min(H, y1 + int(w * 2.5))):
            if stone[y, cx0:cx1].mean() > 0.55:
                sill = y
                break
        cols = comp.any(axis=0)
        tops = comp.argmax(axis=0) + y0
        for j in range(w):
            if cols[j]:
                mask[tops[j]:sill, x0 + j] = True
        found += 1
    mask = ndimage.binary_fill_holes(ndimage.binary_closing(mask, iterations=3))
    m = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).resize((W0, H0), Image.BILINEAR)).astype(np.float32) / 255
    m = ndimage.gaussian_filter(m, 1.0)
    full = np.asarray(im.convert("RGBA")).astype(np.float32)
    ppu = H0 / units if units else W0 / 10.0
    r = max(2.0, reveal_u * ppu)
    ring = np.clip(ndimage.gaussian_filter((m > 0.5).astype(np.float32), r * 0.5) * 2.2, 0, 1) * (1 - m)
    full[..., :3] *= (1 - 0.45 * ring)[..., None]
    full[..., 3] *= np.clip(1 - m * 1.15, 0, 1)
    print(f"  {found} window openings cut through")
    return Image.fromarray(np.clip(full, 0, 255).astype(np.uint8))


def trunk_round(im, root_from=0.72):
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    H, W = a.shape[:2]
    al = ndimage.uniform_filter1d(a[..., 3], size=max(3, H // 60), axis=0)
    solid = al > 128
    xs = np.arange(W, dtype=np.float32)[None, :]
    anyr = solid.any(axis=1)
    xl = np.where(anyr, solid.argmax(axis=1), 0).astype(np.float32)
    xr = np.where(anyr, W - 1 - solid[:, ::-1].argmax(axis=1), W - 1).astype(np.float32)
    xl = ndimage.uniform_filter1d(xl, size=max(3, H // 40))[:, None]
    xr = ndimage.uniform_filter1d(xr, size=max(3, H // 40))[:, None]
    half = np.maximum((xr - xl) / 2, 1)
    u = np.clip(np.minimum(xs - xl, xr - xs) / half, 0, 1)
    t = np.clip(u / 0.7, 0, 1)
    shade = 0.58 + 0.42 * (t * t * (3 - 2 * t))
    a[..., :3] *= shade[..., None]
    y = np.linspace(0, 1, H)[:, None]
    rw = np.clip((y - root_from) / (1 - root_from) * 3, 0, 1)
    edge = np.minimum(xs, W - 1 - xs) / (0.16 * W)
    side = np.clip(edge, 0, 1)
    side = side * side * (3 - 2 * side)
    a[..., 3] *= 1 - rw * (1 - side)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def vperiodic(im, rep_px, blend=0.4):
    a = np.asarray(im).astype(np.float32)
    P = int(rep_px)
    o = int(round(P * blend))
    if P + o > a.shape[0]:
        return im
    y = np.arange(o, dtype=np.float32)
    w = (y / max(1, o - 1))
    w = (w * w * (3 - 2 * w))[:, None, None]
    pre = a.copy()
    pre[..., :3] *= pre[..., 3:4] / 255
    mix = pre[P:P + o] * (1 - w) + pre[0:o] * w
    al = mix[..., 3:4]
    mix[..., :3] = np.where(al > 0.5, mix[..., :3] / np.maximum(al, 1e-3) * 255, a[0:o, :, :3])
    a[0:o] = mix
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def pack_bg(only=None, zones=None):
    jpath = JSONPATH
    old = json.load(open(jpath)) if os.path.exists(jpath) else {}
    archive_pale()
    archive_retired()
    out = {}
    for name, cfg in BG.items():
        cfg = dict(cfg, _name=name)
        want = (not only or name in only) and (not zones or set(cfg["zones"]) & set(zones))
        if not want:
            if name in old:
                out[name] = old[name]
            continue
        layer = cfg["layer"]
        zone = zone_of(cfg)
        bands3 = river_bands(cfg["bands3"]) if cfg.get("bands3") else None
        im = (bands3[0] if bands3 else l3_sea_parts().get(name) if cfg.get("sea3") else l3_strip(cfg) if cfg.get("strip3")
              else make_shafts() if name == "shafts"
              else river_parts()[name] if cfg.get("river")
              else l2_loop(cfg) if cfg.get("loop") else l2_sheet_part(cfg) if cfg.get("sheet")
              else l2_compose(cfg) if cfg.get("compose")
              else l2_mirror_end(load_rgba(cfg.get("src", name)), cfg) if cfg.get("mirror_end")
              else load_rgba(cfg.get("src", name)))
        if im is None:
            print("bg: no painting yet for", name)
            if name in old:
                out[name] = old[name]
            continue
        opaque = False

        def graded(x):
            return x if NOGRADE else _grade(x, "bg", zone, layer, name)

        if name == "shafts":
            pass
        elif bands3:
            cfg["max_side"] = 8192
        elif cfg.get("river"):
            opaque = cfg["river"] == "front"
            cfg["max_side"] = 8192
            if opaque:
                im = im.convert("RGB")
        elif cfg.get("strip3"):
            pass
        elif cfg.get("sea3"):
            opaque = cfg["sea3"] == "front"
            cfg.update(units=BG[name]["units"], base=BG[name]["base"])
            if opaque:
                im = im.convert("RGB")
        elif layer == "sky":
            im = graded(im.convert("RGB")).resize((2048, 2048), Image.LANCZOS)
            if cfg.get("band") is not None:
                im = l3_band(im.convert("RGBA"), cfg).convert("RGB")
            if LEVEL == 3:
                im = l3_sky_tone(im, cfg)
            opaque = True
        elif cfg.get("sea"):
            im = make_sea(graded(im.convert("RGB")), cfg.get("ext", 0.0))
            opaque = True
            if cfg.get("wunits"):
                cfg["units"] = round(cfg["wunits"] * im.height / im.width, 3)
                cfg["base"] = round(HORIZON - cfg["units"], 3)
            cfg["sunx"] = round(sun_path_x(im), 4)
        elif cfg.get("sun"):
            im, below = make_sun(graded(im), cfg.get("glitter", True))
            cfg["base"] = round(HORIZON - cfg["units"] * below, 3)
        elif layer == "ground" and cfg.get("l2ground"):
            im = make_ground_l2(graded(im), cfg)
            if cfg.get("lab_fit"):
                im = l2_lab_fit(im, cfg)
        elif layer == "ground" and cfg.get("wide"):
            im = make_ground_wide(graded(im), cfg)
        elif layer == "ground":
            im = make_ground(graded(im), cfg)
        else:
            if LEVEL == 3:
                im = l3_prep(im, cfg)
            im = clean_cutout(im)
            tw = TWEAK.get(name, {})
            if tw.get("crop"):
                x0, y0, x1, y1 = tw["crop"]
                W, H = im.size
                im = im.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)))
            if cfg["tile"] == "repeat":
                bb = bbox(np.asarray(im), 8)
                if bb:
                    h0 = im.height
                    im = im.crop((0, max(0, bb[1] - 2), im.width, min(im.height, bb[3] + 2)))
                    if cfg.get("compose"):
                        cfg["units"] = round(cfg["units"] * im.height / h0, 3)
            else:
                im = trim_rgba(im, 2, keep_bottom=not (cfg.get("anchor") or cfg.get("anchor_line")))
            if cfg.get("bank"):
                top = cfg["base"] + cfg["units"]
                r0 = int(round(cfg["bank"] * im.height))
                cfg["units"] = cfg["units"] * r0 / im.height
                im = im.crop((0, 0, im.width, r0))
                cfg["base"] = top - cfg["units"]
            if cfg.get("foot") is not None:
                top = RIVER3_TOP + cfg["foot"] * cfg["units"]
                cfg["base"] = top - cfg["units"]
            if cfg.get("wunits"):
                cfg["units"] = round(cfg["wunits"] * im.height / im.width, 3)
            if cfg.get("windows"):
                im = open_windows(im, units=cfg["units"])
            if cfg.get("round"):
                im = trunk_round(im)
            im = dehaze(im, cfg.get("dehaze", 0))
            im = graded(im)
            s = target_size(im, cfg)
            if s < 1:
                im = resize_wrap(im, s) if cfg["tile"] == "repeat" else resize_rgba(im, s)

            if cfg.get("far") is not None:
                im = far_foot(im, cfg, zone)
            im = recede_grade(im, cfg, zone)
            if cfg.get("sun_line") is not None:
                im = l2_sun_line(im, cfg)
            if cfg.get("value"):
                im = l2_value(im, cfg)
            if cfg.get("lane"):
                im = lane_grade(im, cfg, zone)
            if cfg.get("band") is not None:
                im = l3_band(im, cfg)
            if cfg.get("foot_fade"):
                im = l3_foot_fade(im, cfg)
            if cfg.get("fg"):
                h0 = im.height
                im = fg_treat(im, cfg, zone)
                if cfg["tile"] != "repeat":
                    im = trim_rgba(im, 2, keep_bottom=True)
                else:
                    cfg["units"] = round(cfg["units"] * im.height / h0, 3)
            if LEVEL == 2 and cfg["tile"] == "none":
                im = ragged_ends(im, cfg)
            elif layer in ("mid", "near", "far") and cfg["tile"] == "none" and not cfg.get("e"):
                im = side_fade(im, TWEAK.get(name, {}).get("side_fade", 0.08))
            if cfg.get("bank"):
                im, u = bank_water(im, cfg["units"])
                cfg["base"] -= u - cfg["units"]
                cfg["units"] = u
            if cfg.get("tilew"):
                W2 = int(round(cfg["tilew"] / cfg["units"] * im.height))
                if W2 > im.width:
                    padded = Image.new("RGBA", (W2, im.height), (0, 0, 0, 0))
                    padded.paste(im, ((W2 - im.width) // 2, 0))
                    im = padded
            if cfg.get("vrep"):
                rep_px = int(round(cfg["vrep"] * im.height / cfg["units"]))
                im = vperiodic(im, rep_px)
                cfg["vrep"] = round(rep_px * cfg["units"] / im.height, 4)
        m = cfg.get("max_side", MAX_SIDE[layer])
        if max(im.size) > m:
            s = m / max(im.size)
            if cfg["tile"] == "repeat":
                im = resize_wrap(im, s, opaque)
            else:
                im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS) if opaque else resize_rgba(im, s)
        if cfg.get("measure"):
            l2_measure(im, cfg)
        if cfg.get("measure3"):
            cfg["_src_scale"] = im.height / cfg["_src_h"]
            l3_measure(im, cfg)
        if cfg.get("rail3"):
            l3_rail(im, cfg)
        if cfg.get("chip") and cfg.get("underside"):
            im = l2_chip_under(im, cfg)
        save_bg(name, im, opaque, TWEAK.get(name, {}).get("q", 84))
        e = {"file": f"{FILE_PREFIX}{name}.webp", "w": im.width, "h": im.height, "layer": layer, "units": round(cfg["units"], 3),
             "base": round(cfg["base"], 3), "tile": cfg["tile"], "parallax": cfg["par"], "zones": cfg["zones"]}
        if not cfg.get("e"):
            e["v2"] = 1
        if cfg.get("anchor"):
            e["anchor"] = cfg["anchor"]
        if cfg.get("vrep"):
            e["vrep"] = cfg["vrep"]
        if name == "shafts":
            e["blend"] = "add"
        if cfg.get("sunx") is not None:
            e["sunx"] = cfg["sunx"]
        if "water" in cfg:
            e["kind"] = "water"
            e["waterline"] = cfg["waterline"]
        if bands3:
            c3 = bands3[3]
            e.update(kind="water" if name == "river_front" else "water_back", x0=RIVER_SPAN[0], bands=bands3[1])
            if name == "river_front":
                e.update(waterline=cfg["waterline"], back="river_back")
            if bands3[2]:
                e["cap"] = bands3[2]
            if c3.get("run"):
                e.update(run=list(c3["run"]), fade=c3["fade"])
            e["note"] = "level 1 river (SPEC-V3 V3.23): frame-animated bands stacked top to bottom, drawn by src/view/swell.ts from src/view/geo.ts"
        elif cfg.get("river") == "front":
            e.update(kind="water", waterline=cfg["waterline"], back="river_back", x0=RIVER_SPAN[0])
        elif cfg.get("river") == "back":
            e.update(kind="water_back", x0=RIVER_SPAN[0])
        if cfg.get("sea3") == "front":
            e.update(kind="water", waterline=0.0, back="l3_sea_back", lines={"3A": -L3_DROP, "3B": 0.0,
                                                                             "3C": -L3_FREEBOARD, "3D": -L3_FREEBOARD},
                     back_lines={"3C": L3_BACK_LINE, "3D": L3_BACK_LINE})
        elif cfg.get("sea3") == "back":
            e.update(kind="water_back")
        if cfg.get("sea3") == "slot":
            e.update(kind="water_slot")
        for k in ("deck", "walk_line", "states", "underside", "note", "open", "anchor_line", "gap", "portal", "jib",
                  "masts", "hull", "corner", "after_deck", "crane_jib", "rail", "bow", "tops", "stern", "turret",
                  "funnel", "mast", "head", "foot", "rail_gaps"):
            if cfg.get(k) is not None:
                e[k] = cfg[k]
        if not NOGRADE and name != "shafts":
            e["graded"] = 1
        out[name] = e
        fs = os.path.getsize(os.path.join(BGDIR, name + EXT))
        print(f"bg {name:18s} {im.width}x{im.height}  {fs // 1024} KB", flush=True)
    order = E_NAMES + [n for n in BG if n not in E_NAMES]
    out = {k: out[k] for k in order if k in out}
    json.dump(out, open(jpath, "w"), indent=1)
    if LEVEL == 1 and FLOW3["base"] in out and os.path.exists(os.path.join(BGDIR, FLOW3["base"] + EXT)):
        waterfall_flow()
    return out


def payload():
    meta = json.load(open(JSONPATH))
    d = BGDIR
    print("payload per zone (files the game loads for that zone):")
    res = {}
    for z in ZONE_IDS:
        names = {r["name"] for r in place_rows(z, meta)} if z in SCENES else set()
        sc = SCENES.get(z, {})
        names |= {sc.get("ground")}
        if sc.get("water"):
            names |= {n for n, m in meta.items() if m.get("kind") in ("water", "water_back")}
        names |= {n for n, m in meta.items() if z in m.get("zones", []) and m["layer"] == "ground" and not m.get("kind")}
        names = sorted(n for n in names if n in meta)
        full = sum(os.path.getsize(os.path.join(d, n + ".webp")) for n in names if os.path.exists(os.path.join(d, n + ".webp")))
        half = sum(os.path.getsize(os.path.join(d, n + "@half.webp")) for n in names if os.path.exists(os.path.join(d, n + "@half.webp")))
        res[z] = (len(names), full, half)
        print(f"  {z}: {len(names):2d} pieces  full {full / 1e6:5.2f} MB   @half {half / 1e6:5.2f} MB")
    files = [f for f in os.listdir(d) if f.endswith(".webp")]
    tot = sum(os.path.getsize(os.path.join(d, f)) for f in files)
    print(f"  public/assets/bg: {len(files)} files, {tot / 1e6:.1f} MB in all")
    return res


def ground_mirror_check():
    meta = json.load(open(JSONPATH))
    for g, m in meta.items():
        if m.get("kind") == "water" and m.get("back") in meta:
            fr = Image.open(os.path.join(BGDIR, os.path.basename(m["file"]))).convert("RGBA")
            bk = Image.open(os.path.join(BGDIR, os.path.basename(meta[m["back"]]["file"]))).convert("RGBA")
            if bk.width != fr.width:
                print("  river: back and front differ in width", bk.size, fr.size)
            both = Image.new("RGBA", (fr.width, bk.height + fr.height), (255, 0, 255, 255))
            both.alpha_composite(bk, (0, 0))
            both.alpha_composite(fr, (0, bk.height))
            ppu = fr.height / m["units"]
            x0 = m.get("x0", RIVER[0])
            c = int((100 - x0) * ppu)
            both.crop((c, 0, c + int(10 * ppu), both.height)).convert("RGB").save(os.path.join(PREVIEW, "bg2_check_river_cut.png"))
            k = 55.7 / ppu
            t = both.resize((round(both.width * k), round(both.height * k)), Image.LANCZOS).convert("RGB")
            t.save(os.path.join(PREVIEW, "bg2_check_river_whole.png"))
            continue
        if m["layer"] != "ground" or not m.get("v2") or m.get("kind"):
            continue
        im = Image.open(os.path.join(BGDIR, os.path.basename(m["file"]))).convert("RGBA")
        pair = Image.new("RGBA", (im.width * 2, im.height), (40, 30, 60, 255))
        pair.alpha_composite(im, (0, 0))
        pair.alpha_composite(im.transpose(Image.FLIP_LEFT_RIGHT), (im.width, 0))
        d = ImageDraw.Draw(pair)
        d.line([(0, 128), (pair.width, 128)], fill=(0, 255, 255, 160), width=2)
        pair.convert("RGB").resize((pair.width // 2, pair.height // 2), Image.LANCZOS).save(
            os.path.join(PREVIEW, f"bg2_check_{g}_mirror.png"))


def lane_report():
    meta = json.load(open(JSONPATH))
    print("lane band (walk line to 2.6 units, at rest): % of pixels near mustard / coral / steel, mean value, mean sat")
    for n, m in meta.items():
        if m["layer"] not in ("mid", "near") or not m.get("v2") or m.get("anchor"):
            continue
        a = np.asarray(Image.open(os.path.join(BGDIR, os.path.basename(m["file"]))).convert("RGBA")).astype(np.float32)
        y = game_y_rows(a.shape[0], m["units"], m["base"])
        band = a[(y >= 0) & (y <= LANE_TOP)]
        band = band[band[..., 3] > 200]
        if not len(band):
            continue
        mu, co, st = cast_masks(band[:, :3])
        _, s, v = rgb_to_hsv(band[:, :3])
        print(f"  {n:18s} mustard {100 * (mu > 0.5).mean():4.1f}%  coral {100 * (co > 0.5).mean():4.1f}%  "
              f"steel {100 * (st > 0.5).mean():4.1f}%   value {v.mean():.2f}  sat {s.mean():.2f}")


def _font(sz):
    for p in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def kit_sheet(out="bg2_kit.png", W=2600):
    meta = json.load(open(JSONPATH))
    order = {"sky": 0, "clouds": 1, "far": 2, "overlay": 3, "mid": 4, "near": 5, "ground": 6, "fg": 7}
    f = _font(20)
    rows = []
    for z in "ABCD":
        names = [n for n, m in meta.items() if m.get("v2") and zone_of(dict(zones=m["zones"])) == z and
                 (z in m["zones"])]
        names = [n for n in names if (len([q for q in meta[n]["zones"] if q in "ABCD"]) == 1 or z == "A")]
        names.sort(key=lambda n: (order.get(meta[n]["layer"], 9), n))
        rows.append((z, names))
    cells = []
    for z, names in rows:
        cells.append(("zone", z, None))
        for n in names:
            m = meta[n]
            im = Image.open(os.path.join(BGDIR, os.path.basename(m["file"]))).convert("RGBA")
            H = {"sky": 300, "clouds": 170, "far": 170, "overlay": 260, "mid": 460, "near": 200, "ground": 220,
                 "fg": 170}[m["layer"]]
            s = min(H / im.height, (W - 20) / im.width)
            im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
            bgc = (36, 40, 46, 255) if m["layer"] == "overlay" else (120, 124, 120, 255)
            bg = Image.new("RGBA", (im.width, im.height + 26), (24, 24, 28, 255))
            ck = np.indices((im.height, im.width)).sum(axis=0) // 16 % 2
            arr = np.zeros((im.height, im.width, 4), np.uint8)
            arr[:] = bgc
            if m["layer"] != "overlay":
                arr[ck == 1, :3] = (140, 144, 140)
            cb = Image.fromarray(arr)
            if m.get("blend") == "add":
                aa = np.asarray(im).astype(np.float32)
                bb = np.asarray(cb).astype(np.float32)
                bb[..., :3] = np.clip(bb[..., :3] + aa[..., :3] * aa[..., 3:4] / 255, 0, 255)
                cb = Image.fromarray(bb.astype(np.uint8))
            else:
                cb.alpha_composite(im)
            bg.paste(cb, (0, 26))
            ImageDraw.Draw(bg).text((4, 2), f"{n}  {m['layer']} p{m['parallax']}  {m['units']}u  {'/'.join(m['zones'])}",
                                     fill=(235, 230, 220), font=f)
            cells.append(("img", n, bg))
    x = y = rowh = 0
    pos = []
    for kind, n, c in cells:
        if kind == "zone":
            if x:
                y += rowh + 14
            x, rowh = 0, 0
            pos.append((kind, n, None, 0, y))
            y += 40
            continue
        if x and x + c.width > W:
            x, y, rowh = 0, y + rowh + 12, 0
        pos.append((kind, n, c, x, y))
        x += c.width + 12
        rowh = max(rowh, c.height)
    sheet = Image.new("RGB", (W, y + rowh + 10), (16, 16, 20))
    d = ImageDraw.Draw(sheet)
    big = _font(30)
    for kind, n, c, x, y in pos:
        if kind == "zone":
            d.rectangle([0, y + 2, W, y + 36], fill=(60, 50, 80))
            d.text((10, y + 3), {"A": "A  forest", "B": "B  river", "C": "C  fort ruins", "D": "D  hillside camp"}[n],
                   fill=(255, 236, 200), font=big)
        else:
            sheet.paste(c.convert("RGB"), (x, y))
    p = os.path.join(PREVIEW, out)
    sheet.save(p)
    print("kit sheet:", p)
    return p


VIEWS = {
    "844x390": (844, 390, False, 12, 5.6, 0.38),
    "390x844": (390, 844, True, 9.6, 5.6, 0.30),
    "1920x1080": (1920, 1080, False, 14, 6.6, 0.38),
}

SCENES = {
    "A": dict(hero=27.0, sky="sky_day",
              pieces=[("clouds_day_a", None), ("clouds_day_b", None), ("far_hills_a", None),
                      ("far_falls", 40), ("mid_forest_deep", (-30, 10)), ("mid_forest_grove", 13, None, True),
                      ("mid_forest_grove", 60), ("mid_plane", 31), ("mid_trunk_a", 17), ("mid_trunk_b", 48, None, True),
                      ("mid_canopy", None), ("shafts", 10), ("shafts", 24), ("shafts", 50, None, True),
                      ("near_trunk", 2), ("near_roots", (-14, 59.5)), ("near_trunk", 58, 0.86, True),
                      ("fg_leaves_a", 6), ("fg_root", 14), ("fg_leaves_a", 26, None, True), ("fg_root", 40, None, True),
                      ("fg_leaves_a", 54)],
              ground="ground_path", span=(0, 60),
              cast=[("hero", 27.0, 0), ("rifleman", 30.4, 2.0), ("shield", 31.8, 0), ("rusher", 34.2, 0)],
              plats=[(28.6, 33.0, 2.0, "plat.walkway")]),
    "B": dict(hero=73.0, sky="sky_day", span=(58, 148),
              pieces=[("clouds_day_a", None), ("clouds_day_b", None), ("far_hills_a", None), ("far_gorge", None),
                      ("far_fort", 154), ("mid_cliffs", None), ("mid_waterfall", 112),
                      ("mid_bridge", 74), ("mid_bridge_arch", 92), ("mid_stilt_huts", 108), ("mid_steamer", 124), ("mid_reeds", (90, 134)),
                      ("river_side_a", 62.55), ("river_side_b", 139.25), ("mid_river", None), ("shafts", 86), ("shafts", 112, None, True), ("near_rocks", 68),
                      ("near_trunk", 89), ("near_trunk", 131, None, True),
                      ("near_rocks", 133, None, True), ("near_rocks", 139.5), ("near_rocks", 146, None, True),
                      ("fg_rocks", 64), ("fg_reeds", 71), ("fg_reeds", 135, None, True), ("fg_rocks", 137, None, True)],
              ground="ground_bank", water=(66, 129.6), ground_spans=[(40, 66), (129.6, 166)],
              cast=[("hero", 69.0, 0), ("rifleman", 74.5, 3.7), ("grenadier", 74.9, 0), ("rusher", 76.4, 0)],
              plats=[(67.0, 71.0, 2.0, "plat.walkway"), (72.0, 76.0, 3.7, "plat.walkway"), (70.6, 73.4, 0.0, "plat.raft")],
              blocks=[(66, 70, 0, "block.stub"), (74, 77, 0, "block.pier")]),
    "C": dict(hero=160.0, sky="sky_day", span=(148, 206),
              pieces=[("clouds_day_a", None), ("clouds_day_b", None), ("far_hills_a", None), ("far_fort", 154),
                      ("mid_ruin_wall", None), ("mid_ruin_arch", 187), ("mid_ruin_arch", 204, None, True),
                      ("mid_tower", 163), ("shafts", 161), ("shafts", 188, None, True),
                      ("near_rubble", (147, 157)), ("near_columns", 147.5, 0.88), ("near_columns", 156.5, 0.88, True),
                      ("near_rubble", (172, 205)), ("near_columns", 172.5, 0.88), ("near_columns", 183, None, True),
                      ("near_columns", 199), ("fg_rubble", 155),
                      ("fg_rubble", 192, None, True)],
              ground="ground_flagstone", ground_spans=[(136, 216)],
              cast=[("hero", 160.0, 2.0), ("shield", 159.0, 0), ("grenadier", 163.5, 3.7), ("rifleman", 165.0, 0)],
              plats=[(158.0, 161.5, 2.0, "plat.stair"), (162.0, 165.5, 3.7, "plat.scaffold"),
                     (158.0, 161.5, 5.4, "plat.slab"), (160.0, 170.0, 7.0, "plat.gantry"), (158.5, 161.0, 8.7, "plat.ledge")],
              blocks=[(166, 168, 7.0, "block.fortwall", 7.0), (157, 158.5, 1.0, "block.step", 1.0),
                      (154, 156, 1.2, "block.wall_low", 1.2)]),
    "D": dict(hero=222.0, sky="sky_gold", span=(206, 251),
              pieces=[("clouds_gold", None), ("far_mountains", None), ("far_camp_hills", None),
                      ("mid_terraces", None), ("mid_camp", None), ("mid_watchtower", 214), ("mid_depot", 227),
                      ("mid_watchtower", 243, None, True), ("near_posts", (207, 232)),
                      ("near_columns", 206, 0.88, True), ("near_camp", 217),
                      ("near_posts", (238, 256)), ("near_camp", 235, 0.88, True), ("fg_grass", 212),
                      ("fg_grass", 233, None, True)],
              ground="ground_grass", ground_spans=[(196, 266)],
              cast=[("hero", 220.0, 1.2), ("rifleman", 216.2, 4.2), ("grenadier", 229.2, 5.4), ("rusher", 225.0, 1.2),
                    ("shield", 218.0, 1.2)],
              plats=[(215.0, 217.5, 4.2, "plat.watchtower"), (228.0, 230.5, 5.4, "plat.watchtower")],
              blocks=[(214, 226, 1.2, "block.terrace", 1.2), (226, 238, 2.4, "block.terrace", 2.4)]),
    "E": dict(hero=261.0, sky="sky", span=(251, 286),
              pieces=[("clouds_a", None), ("clouds_b", None, None, True), ("sea", 274.3), ("sun", "sea"),
                      ("far_shipyard", 224), ("far_wrecks", 265),
                      ("mid_hullwall", 250), ("mid_ribcage", 258), ("mid_bow", 300), ("mid_scrap", 283),
                      ("near_pilings", 256), ("near_wreckage", 275, None, True),
                      ("fg_chains", 266.6), ("fg_anchor", 273.9, None, True)],
              ground="ground_sand", ground_spans=[(251, 290)],
              cast=[("hero", 261.0, 0), ("rifleman", 264.6, 2.0), ("rusher", 266.6, 0), ("boss", 270.6, 0)],
              plats=[(262.0, 267.0, 2.0, "plat.deck")],
              by_view={"844x390": dict(cam=266.0),
                       "390x844": dict(cam=264.4, cast=[("hero", 260.6, 0), ("rifleman", 264.2, 2.0),
                                                        ("rusher", 262.6, 0), ("boss", 268.2, 0)])}),
}
ZONES = {"A": (0, 60), "B": (60, 148), "C": (148, 206), "D": (206, 251), "E": (251, 286)}
RIVER = (66, 129.6)
LAYOUT_VERSION = 2

CAST_POSE = {"hero": ("hero", "hero.run", 2, False), "rifleman": ("enemies", "rifleman.shoot", 3, True),
             "boss": ("boss", "boss.drive", 0, True),
             "rusher": ("enemies", "rusher.run", 3, True), "shield": ("enemies", "shield.walk", 1, True),
             "grenadier": ("enemies", "grenadier.throw", 2, True)}
CHAR_CACHE = os.path.join(PREVIEW, "bg2_chars")
SCRATCH = os.path.join(PREVIEW, "bg2_tmp")
_cache = {}
_atlas = {}


ATLAS_JSON = os.path.join(DATA, "atlas")
ATLAS_IMG = os.path.join(OUT, "atlas")
UI_DIR = os.path.join(OUT, "ui")


def atlas_frame(group, key, fi=0):
    if group not in _atlas:
        p = os.path.join(ATLAS_JSON, group + ".json")
        try:
            _atlas[group] = json.load(open(p))
        except Exception:
            _atlas[group] = {"anims": {}}
    a = _atlas[group].get("anims", {}).get(key)
    if not a:
        return None
    sk = ("sheet", ATLAS_IMG, a["sheet"])
    if sk not in _cache:
        p = os.path.join(ATLAS_IMG, a["sheet"] + ".webp")
        if not os.path.exists(p):
            return None
        _cache[sk] = Image.open(p).convert("RGBA")
    x, y, w, h, ox, oy = a["frames"][min(fi, len(a["frames"]) - 1)]
    return _cache[sk].crop((x, y, x + w, y + h)), ox, oy, a["ppm"]


def cast_frame(kind):
    group, anim, fi, flip = CAST_POSE[kind]
    os.makedirs(CHAR_CACHE, exist_ok=True)
    cp = os.path.join(CHAR_CACHE, kind + ".png")
    cj = cp[:-4] + ".json"
    fr = None
    try:
        fr = atlas_frame(group, anim, fi)
    except Exception:
        fr = None
    if fr:
        im, ox, oy, ppm = fr
        if not os.path.exists(cp):
            im.save(cp)
            json.dump([ox, oy, ppm], open(cj, "w"))
    elif os.path.exists(cp):
        im = Image.open(cp).convert("RGBA")
        ox, oy, ppm = json.load(open(cj))
    else:
        return None
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        ox = im.width - ox
    return im, ox, oy, ppm


def kit_piece(key, x0, x1, y, h=None):
    try:
        d = json.load(open(os.path.join(ATLAS_JSON, "props.json")))
        a = d["anims"].get(key)
        if not a:
            return None
        fr = atlas_frame("props", key)
        if not fr:
            return None
    except Exception:
        return None
    im, ox, oy, ppm = fr
    L, R = a.get("slice", [0, 0])
    ins = a.get("inset", [0, 0])
    want = int(round((x1 - x0) * ppm)) + ins[0] + ins[1]
    W, H = im.size
    if want <= L + R:
        out = im.resize((max(2, want), H), Image.LANCZOS)
    else:
        mid = im.crop((L, 0, W - R, H))
        n = want - L - R
        if a.get("mid") == "tile" and a.get("tile"):
            t = min(a["tile"], mid.width)
            seg = mid.crop((0, 0, t, H))
            body = Image.new("RGBA", (n, H), (0, 0, 0, 0))
            for k in range(0, n, t):
                body.alpha_composite(seg if (k // t) % 2 == 0 else seg.transpose(Image.FLIP_LEFT_RIGHT), (k, 0))
        else:
            body = mid.resize((n, H), Image.LANCZOS)
        out = Image.new("RGBA", (want, H), (0, 0, 0, 0))
        out.alpha_composite(im.crop((0, 0, L, H)), (0, 0))
        out.alpha_composite(body, (L, 0))
        out.alpha_composite(im.crop((W - R, 0, W, H)), (L + n, 0))
    top = a.get("top", 0)
    if h and a.get("vslice"):
        T, B = a["vslice"]
        hp = int(round(h * ppm + top))
        if hp > T + B:
            o2 = Image.new("RGBA", (out.width, hp), (0, 0, 0, 0))
            o2.alpha_composite(out.crop((0, 0, out.width, T)), (0, 0))
            o2.alpha_composite(out.crop((0, T, out.width, out.height - B)).resize((out.width, hp - T - B), Image.LANCZOS), (0, T))
            o2.alpha_composite(out.crop((0, out.height - B, out.width, out.height)), (0, hp - B))
            out = o2
    return out, ins[0] / ppm, top / ppm, ppm


def outline(im, px, col=(30, 22, 48), rim=None, rim_alpha=0.35):
    a = np.asarray(im).astype(np.float32)
    al = a[:, :, 3] / 255
    pad = int(px * 2 + 4)
    big = np.zeros((al.shape[0] + 2 * pad, al.shape[1] + 2 * pad), np.float32)
    big[pad:-pad, pad:-pad] = al
    rgb = np.zeros(big.shape + (3,), np.float32)
    rgb[pad:-pad, pad:-pad] = a[:, :, :3]
    out = np.zeros(big.shape + (4,), np.float32)
    layers = []
    if rim:
        r2 = ndimage.grey_dilation(big, size=(int(px * 2 * 2 + 1),) * 2) * rim_alpha
        layers.append((r2, rim))
    r1 = ndimage.grey_dilation(big, size=(int(px * 2 + 1),) * 2)
    layers.append((r1, col))
    for m, c in layers:
        out[:, :, :3] = out[:, :, :3] * (1 - m[..., None]) + np.array(c, np.float32) * m[..., None]
        out[:, :, 3] = np.maximum(out[:, :, 3], m)
    out[:, :, :3] = out[:, :, :3] * (1 - big[..., None]) + rgb * big[..., None]
    out[:, :, 3] = np.maximum(out[:, :, 3], big)
    out[:, :, 3] *= 255
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), pad


def piece_scaled(name, wpx, hpx):
    key = (BGDIR, name, int(wpx), int(hpx))
    if key not in _cache:
        p = os.path.join(BGDIR, name + EXT)
        _cache[key] = Image.open(p).convert("RGBA").resize((max(1, round(wpx)), max(1, round(hpx))), Image.LANCZOS) \
            if os.path.exists(p) else None
    return _cache[key]


def _hex(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) if isinstance(c, str) else np.array(c, np.float32)


def look_fog(im, look, layer):
    f = (look or {}).get("fog", {}).get(layer)
    if not f or f.get("k", 0) <= 0:
        return im
    a = np.asarray(im).astype(np.float32)
    a[..., :3] *= 1 + (_hex(f["color"]) / 255 - 1) * f["k"]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def look_ambient(im, look):
    am = (look or {}).get("ambient")
    if not am:
        return im
    t = 255 + (_hex(am["color"]) - 255) * am["k"]
    a = np.asarray(im).astype(np.float32)
    a[..., :3] *= t / 255
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def look_screen(canvas, look, lane):
    if not look:
        return canvas
    a = np.asarray(canvas.convert("RGB")).astype(np.float32) / 255
    g = look.get("grade", {})
    lift, gam, gain, sat = g.get("lift", 0.0), g.get("gamma", 1.0), g.get("gain", 1.0), g.get("sat", 1.0)
    a = np.clip(a * gain + lift * (1 - a), 0, 1) ** (1 / gam)
    l = (a * np.array([0.299, 0.587, 0.114], np.float32)).sum(-1, keepdims=True)
    a = l + (a - l) * sat
    v = look.get("vignette")
    if isinstance(v, (int, float)):
        v = {"k": float(v)}
    if v:
        H, W = a.shape[:2]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.stack([(xx / W - 0.5) * 1.2, yy / H - 0.5], -1)
        r = np.sqrt((d ** 2).sum(-1))
        t = np.clip((r - 0.42) / 0.48, 0, 1)
        vv = t * t * (3 - 2 * t)
        u = yy / H
        lt, lb = lane
        t1 = np.clip((u - (lt - 0.08)) / 0.08, 0, 1)
        t2 = np.clip((u - lb) / 0.05, 0, 1)
        band = (t1 * t1 * (3 - 2 * t1)) * (1 - t2 * t2 * (3 - 2 * t2))
        vv = vv * (1 - band) * v["k"]
        col = _hex(v.get("color", "#000000")) / 255
        a = a * (1 - vv[..., None]) + col * vv[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).convert("RGBA")


LAYER_ORDER = ["clouds", "horizon", "far", "mid", "overlay", "near", "play"]
RUN_FADE = 1.5


def geo_hash(s):
    h = 2166136261
    for ch in s:
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return h / 4294967296


def geo_item(it):
    if isinstance(it, dict):
        return dict(it)
    d = dict(x0=it[0], x1=it[1], y=it[2], art=it[3] if len(it) > 3 else "plat.walkway", h=it[4] if len(it) > 4 else None)
    return d


def mock(zone, view, meta, out, rise=0.0, hero_x=None, cast=None, plats=None, cam=None, look=None, cast_fn=None,
         kit_fn=None, scene=None, boat=None):
    W, Hwin, portrait, minW, minAbove, heroFrac = VIEWS[view]
    viewH = round(Hwin * 0.66) if portrait else Hwin
    ppu = min(W / minW, viewH * 0.8 / minAbove)
    gy = viewH * 0.8
    sc = scene or SCENES[zone]
    bv = sc.get("by_view", {}).get(view, {})
    hx = hero_x if hero_x is not None else sc["hero"]
    camC = cam if cam is not None else bv.get("cam", hx + (0.5 - heroFrac) * W / ppu)
    cast = bv.get("cast", sc["cast"]) if cast is None else cast
    plats = sc.get("plats", []) if plats is None else plats
    cx = W / 2
    canvas = Image.new("RGBA", (W, viewH), (30, 24, 50, 255))

    def blit(im, x, y, add=False):
        if add:
            layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            layer.alpha_composite(im, (int(round(x)), int(round(y))))
            la = np.asarray(layer).astype(np.float32)
            ca = np.asarray(canvas).astype(np.float32)
            ca[..., :3] = np.clip(ca[..., :3] + la[..., :3] * la[..., 3:4] / 255 * 0.45, 0, 255)
            canvas.paste(Image.fromarray(ca.astype(np.uint8)))
        else:
            canvas.alpha_composite(im, (int(round(x)), int(round(y))))

    def vrise(m, p):
        return rise * (1.0 if m["layer"] in ("ground", "play") else p * 0.5) * ppu

    def place(item):
        name, where = item[0], item[1]
        m = meta.get(name)
        if not m:
            return
        p = item[2] if len(item) > 2 and item[2] is not None else m["parallax"]
        if where == "sea":
            where = sun_at(meta, p, sea_at(sc["pieces"]))
        flip = len(item) > 3 and item[3]
        extra = item[4] if len(item) > 4 and item[4] else {}
        units = extra.get("h", m["units"])
        base = extra.get("base", m["base"])
        hpx = units * ppu
        wpx = hpx * m["w"] / m["h"]
        im = piece_scaled(name, wpx, hpx)
        if im is None:
            return
        orig = look_fog(im, look, m["layer"])
        mir = orig.transpose(Image.FLIP_LEFT_RIGHT)
        im = mir if flip else orig
        dy = vrise(m, p)
        top = (0 if m.get("anchor") == "top" else gy - (base + units) * ppu + dy)
        add = m.get("blend") == "add"
        if where is None:
            step = im.width
            originX = cx - camC * p * ppu
            i0 = int(np.floor(-originX / step))
            for i in range(i0, i0 + int(W / step) + 2):
                blit(mir if (i % 2 == 1) != bool(flip) else orig, originX + i * step, top, add)
        elif isinstance(where, tuple):
            x0, x1 = where
            step = im.width
            runL = cx + (x0 * p - camC * p) * ppu
            runR = cx + (x1 * p - camC * p) * ppu
            if runR < 0 or runL > W:
                return
            lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            i = max(0, int(np.floor((-step - runL) / step)))
            while runL + i * step < min(runR, W):
                lay.alpha_composite(mir if (i % 2 == 1) != bool(flip) else orig, (int(round(runL + i * step)), int(round(top))))
                i += 1
            a = np.asarray(lay).copy()
            xs = np.arange(W, dtype=np.float32)
            F = min(RUN_FADE * ppu, (runR - runL) / 3)
            ramp = np.clip(np.minimum(xs - runL, runR - xs) / max(1.0, F), 0, 1)
            a[..., 3] = (a[..., 3] * ramp[None, :]).astype(np.uint8)
            if add:
                blit(Image.fromarray(a), 0, 0, True)
            else:
                canvas.alpha_composite(Image.fromarray(a))
        else:
            x = cx + (where * p - camC * p) * ppu - wpx / 2
            if x + wpx < 0 or x > W:
                return
            blit(im, x, top, add)
            rep = m.get("vrep")
            if rep and top > 0:
                bp = int(round(rep / units * im.height))
                band = im.crop((0, 0, im.width, bp))
                t = top
                while t > 0:
                    t -= band.height
                    blit(band, x, t, add)

    sk = meta.get(sc["sky"])
    if sk:
        S = max(W, 13 * ppu, gy + 40)
        im = look_fog(piece_scaled(sc["sky"], S, S), look, "sky")
        canvas.alpha_composite(im, (int((W - im.width) / 2), int(round(gy + 30 - S))))
    items = [it for it in sc["pieces"] if it[0] in meta]
    for layer in LAYER_ORDER:
        for it in items:
            if meta[it[0]]["layer"] == layer or (layer == "overlay" and meta[it[0]]["layer"] not in LAYER_ORDER + ["fg", "ground", "sky"]):
                place(it)
    fgs = [it for it in items if meta[it[0]]["layer"] == "fg"]
    hb = np.zeros((viewH, W, 4), np.float32)
    yu = (gy + rise * ppu - np.arange(viewH)) / ppu
    mist = (look or {}).get("mist", {"color": "#ffe2c4", "k": 0.12})
    k = np.clip(1 - yu / 1.2, 0, 1) ** 1.5 * mist["k"]
    k[yu < 0] = 0
    hb[:, :, :3] = _hex(mist["color"])
    hb[:, :, 3] = k[:, None] * 255
    canvas.alpha_composite(Image.fromarray(hb.astype(np.uint8)))
    gm = meta.get(sc["ground"])
    spans = sc.get("ground_spans", [(camC - 30, camC + 30)])
    if gm:
        for x0, x1 in spans:
            hpx = gm["units"] * ppu
            wpx = hpx * gm["w"] / gm["h"]
            im = piece_scaled(sc["ground"], wpx, hpx)
            fl = im.transpose(Image.FLIP_LEFT_RIGHT)
            top = gy - (gm["base"] + gm["units"]) * ppu + rise * ppu
            sx0, sx1 = cx + (x0 - camC) * ppu, cx + (x1 - camC) * ppu
            strip = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            i = 0
            x = sx0
            while x < min(sx1, W):
                if x + wpx > 0:
                    strip.alpha_composite(fl if i % 2 else im, (int(round(x)), int(round(top))))
                x += im.width
                i += 1
            a = np.asarray(strip).copy()
            a[:, :max(0, int(sx0))] = 0
            a[:, max(0, min(W, int(sx1))):] = 0
            canvas.alpha_composite(Image.fromarray(a))
    art_bottom = gy + 2.8 * ppu * 0.92 + rise * ppu
    if art_bottom < viewH:
        dd = ImageDraw.Draw(canvas)
        dd.rectangle([0, art_bottom, W, viewH], fill=(29, 20, 48, 255))
    water = sc.get("water")
    front_n = next((n for n, m in meta.items() if m.get("kind") == "water"), None)
    back_n = meta.get(front_n, {}).get("back") if front_n else None
    wl = meta.get(front_n, {}).get("waterline", -0.3)

    def lay_river(name):
        m = meta.get(name)
        if not m or not water:
            return
        hpx = m["units"] * ppu
        wpx = hpx * m["w"] / m["h"]
        im = piece_scaled(name, wpx, hpx)
        if im is None:
            return
        orig = look_fog(im, look, "ground")
        mir = orig.transpose(Image.FLIP_LEFT_RIGHT)
        top = gy - (m["base"] + m["units"]) * ppu + rise * ppu
        x0w, x1w = water
        gs = sc.get("ground_spans", [])
        F = 0.6
        L = x0w - (F if any(abs(g1 - x0w) < 0.05 for g0, g1 in gs) else 0)
        R = x1w + (F if any(abs(g0 - x1w) < 0.05 for g0, g1 in gs) else 0)
        wU = m["units"] * m["w"] / m["h"]
        lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        for i in range(int(np.floor((L - x0w) / wU)), int(np.ceil((R - x0w) / wU))):
            sx = cx + (x0w + i * wU - camC) * ppu
            if sx > W or sx + im.width < 0:
                continue
            lay.alpha_composite(mir if i % 2 else orig, (int(round(sx)), int(round(top))))
        a = np.asarray(lay).copy()
        xw = camC + (np.arange(W, dtype=np.float32) + 0.5 - cx) / ppu
        ramp = np.where(xw < x0w, np.clip((xw - L) / F, 0, 1) if L < x0w else 0.0,
                        np.where(xw > x1w, np.clip((R - xw) / F, 0, 1) if R > x1w else 0.0, 1.0))
        a[..., 3] = (a[..., 3] * ramp[None, :]).astype(np.uint8)
        canvas.alpha_composite(Image.fromarray(a))

    if water:
        wx0, wx1 = cx + (water[0] - camC) * ppu, cx + (water[1] - camC) * ppu
        wy = gy - wl * ppu + rise * ppu
        if wy < viewH:
            ImageDraw.Draw(canvas).rectangle([wx0, wy, wx1, viewH], fill=(16, 52, 60, 255))
    if back_n:
        lay_river(back_n)
    dr = ImageDraw.Draw(canvas)
    for it in list(sc.get("blocks", [])) + list(plats):
        g = geo_item(it)
        x0, x1, y, key = g["x0"], g["x1"], g["y"], g["art"]
        kp = kit_piece(key, x0, x1, y, h=g.get("h"))
        if g.get("support") == "bracket":
            stone = "ledge" in key or "slab" in key
            for lx, fl in ((x0 + 0.35, False), (x1 - 0.35, True)):
                fr = atlas_frame("props", "sup.bracket_stone" if stone else "sup.bracket_wood")
                if fr:
                    bim, box, boy, bppm = fr
                    s2 = ppu / bppm
                    bsm = bim.resize((max(1, round(bim.width * s2)), max(1, round(bim.height * s2))), Image.LANCZOS)
                    if fl:
                        bsm = bsm.transpose(Image.FLIP_LEFT_RIGHT)
                    bx = cx + (lx - camC) * ppu - (bsm.width if fl else 0)
                    blit(look_ambient(kit_fn(key, bsm) if kit_fn else bsm, look), bx, gy - (y - 0.04) * ppu + rise * ppu)
        if kp:
            im, lx, ty_u, ppm = kp
            if kit_fn:
                im = kit_fn(key, im)
            im = look_ambient(im, look)
            s = ppu / ppm
            small = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
            if g.get("flip"):
                small = small.transpose(Image.FLIP_LEFT_RIGHT)
                lx = small.width / ppu - (x1 - x0) - lx
            blit(small, cx + (x0 - lx - camC) * ppu, gy - y * ppu + rise * ppu - ty_u * ppu)
        else:
            sx0, sx1 = cx + (x0 - camC) * ppu, cx + (x1 - camC) * ppu
            ty = gy - y * ppu + rise * ppu
            dr.rectangle([sx0, ty, sx1, ty + 0.25 * ppu], fill=(140, 100, 60, 255), outline=(40, 28, 30, 255))
    boat_deck = None
    if boat:
        fr = atlas_frame("vehicles", "boat.hull", 0)
        if fr:
            bim, box, boy, bppm = fr
            s2 = ppu / bppm
            bsm = bim.resize((max(1, round(bim.width * s2)), max(1, round(bim.height * s2))), Image.LANCZOS)
            bsm = look_ambient(kit_fn("boat.hull", bsm) if kit_fn else bsm, look)
            bxs = cx + (boat[0] - camC) * ppu
            blit(bsm, bxs - box * s2, gy - wl * ppu + rise * ppu - boy * s2 + 0.06 * ppu)
            boat_deck = wl - 0.06 + 0.533
    if front_n:
        lay_river(front_n)
    for kind, x, y in cast:
        if y == "deck" and boat_deck is not None:
            y = boat_deck
        fr = cast_frame(kind)
        if not fr:
            continue
        im, ox, oy, ppm = fr
        if cast_fn:
            im = cast_fn(kind, im)
        im = look_ambient(im, look)
        s = ppu / ppm
        small = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
        rim = (look or {}).get("rim")
        small, pad = outline(small, 1.5, rim=(tuple(_hex(rim["color"])) if rim else (250, 236, 200)) if kind == "hero" else None,
                             rim_alpha=rim["alpha"] if rim else 0.35)
        sxp = cx + (x - camC) * ppu
        foot = gy - y * ppu + rise * ppu
        sw = 0.38 * ppu
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        shc = (look or {}).get("shadow", {"color": "#1e1432", "alpha": 0.43})
        ImageDraw.Draw(sh).ellipse([sxp - sw, foot - 0.07 * ppu, sxp + sw, foot + 0.07 * ppu],
                                   fill=tuple(int(v) for v in _hex(shc["color"])) + (int(255 * shc["alpha"]),))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2)))
        canvas.alpha_composite(small, (int(round(sxp - ox * s - pad)), int(round(foot - oy * s - pad))))
    for key, dx, y in (("proj.enemy_bullet", 2.2, 1.0), ("proj.bullet", 1.2, 1.05)):
        fr = atlas_frame("props", key)
        if fr and cast and not isinstance(cast[0][2], str):
            im, ox, oy, ppm = fr
            if kit_fn:
                im = kit_fn(key, im)
            s = ppu / ppm
            small = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
            hxs = cx + (cast[0][1] - camC) * ppu
            blit(small, hxs + dx * ppu - ox * s, gy - (y + cast[0][2]) * ppu + rise * ppu - oy * s)
    for it in fgs:
        place(it)
    canvas = look_screen(canvas, look, ((gy - 2.9 * ppu + rise * ppu) / viewH, (gy + 0.3 * ppu + rise * ppu) / viewH))
    final = canvas
    if portrait:
        full = Image.new("RGBA", (W, Hwin), (24, 26, 34, 255))
        full.alpha_composite(canvas, (0, 0))
        deck = os.path.join(UI_DIR, "deck_panel.webp")
        if os.path.exists(deck):
            dp = Image.open(deck).convert("RGBA")
            s = (Hwin - viewH) / dp.height
            dp = dp.resize((max(1, round(dp.width * s)), Hwin - viewH), Image.LANCZOS)
            for x in range(0, W, dp.width):
                full.alpha_composite(dp, (x, viewH))
        final = full
    final.convert("RGB").save(out)
    return out


LEVEL_TS = os.path.join(DATA, "level1.ts")


def read_level():
    import re
    txt = open(LEVEL_TS).read()

    def objs(key):
        i = txt.find(key + ": [")
        if i < 0:
            return []
        j, depth = txt.index("[", i), 0
        for k in range(j, len(txt)):
            depth += txt[k] == "["
            depth -= txt[k] == "]"
            if depth == 0:
                break
        body = txt[j + 1:k]
        out = []
        for m in re.finditer(r"\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}", body):
            d = {}
            for f in re.finditer(r"(\w+):\s*('([^']*)'|-?[\d.]+|true|false|\{[^}]*\})", m.group(1)):
                v = f.group(2)
                d[f.group(1)] = f.group(3) if v.startswith("'") else (v == "true" if v in ("true", "false") else
                                                                       (v if v.startswith("{") else float(v)))
            out.append(d)
        return out

    zones = {d["id"]: (d["x0"], d["x1"]) for d in objs("zones")}
    geo = objs("geo")
    water = [(d["x0"], d["x1"]) for d in objs("water")]
    shifted = zones.get("B", (0, 148))[1] >= 147
    if not shifted:
        def sh(x):
            return x + 36 if x >= 96 else x
        for d in geo:
            if d.get("x0", 0) >= 96:
                d["x0"], d["x1"] = sh(d["x0"]), sh(d["x1"])
        water = [(a, sh(b)) for a, b in water]
        zones = dict(ZONES)
    return dict(zones=zones, geo=geo, water=water, shifted=shifted)


def play_layout(level=None):
    level = level or read_level()
    meta = json.load(open(JSONPATH))
    zones = level["zones"]

    def zone_at(x):
        for z, (a, b) in zones.items():
            if a <= x < b:
                return z
        return "A"

    trunk_half = 1.15
    rows, report = {}, []
    need = [d for d in level["geo"] if d.get("support") in ("bracket", "trunk")]
    forest, ruins = [], []
    for d in need:
        z = zone_at((d["x0"] + d["x1"]) / 2)
        (forest if z in "AB" else ruins).append((z, d))
    spots = []
    for z, d in forest:
        flipped = geo_hash(d["id"] + ":flip") >= 0.5 and d.get("art") in ("plat.bough", "plat.fungus")
        root_right = flipped
        xr = d["x1"] if root_right else d["x0"]
        c = xr + trunk_half * 0.55 if root_right else xr - trunk_half * 0.55
        spots.append([c, z, [d["id"]]])
    spots.sort()
    merged = []
    for sp in spots:
        if merged and sp[0] - merged[-1][0] < 1.6 and sp[1] == merged[-1][1]:
            m = merged[-1]
            m[0] = (m[0] * len(m[2]) + sp[0]) / (len(m[2]) + 1)
            m[2] += sp[2]
        else:
            merged.append(sp)
    for i, (c, z, ids) in enumerate(merged):
        name = "play_trunk_a" if i % 2 == 0 else "play_trunk_b"
        if name not in meta:
            continue
        rows.setdefault(z, []).append((name, round(c, 2), 1.0, i % 4 >= 2))
        report.append(f"  {name} at {c:.2f} ({z}) behind {', '.join(ids)}")
    if ruins and "play_tower" in meta:
        m = meta["play_tower"]
        tw = m["units"] * m["w"] / m["h"]
        z0 = ruins[0][0]
        left = min(d["x0"] for z, d in ruins if z == z0) - 0.8
        c = left + tw / 2
        rows.setdefault(z0, []).append(("play_tower", round(c, 2), 1.0))
        covered = (left + 0.25, left + tw - 0.25)
        inside = [d["id"] for z, d in ruins if covered[0] <= d["x0"] and d["x1"] <= covered[1]]
        report.append(f"  play_tower at {c:.2f} ({z0}) covers {covered[0]:.2f}-{covered[1]:.2f}: {', '.join(inside)}")
        if "play_wall" in meta:
            mw = meta["play_wall"]
            ww = mw["units"] * mw["w"] / mw["h"]
            wc = left + 0.6 - ww / 2
            rows[z0].insert(0, ("play_wall", round(wc, 2), 1.0))
            report.append(f"  play_wall at {wc:.2f} ({z0}) runs from the tower's left side ({wc - ww / 2:.2f}-{left + 0.6:.2f})")
        for z, d in ruins:
            if d["id"] in inside or "play_wall" not in meta:
                continue
            mw = meta["play_wall"]
            ww = mw["units"] * mw["w"] / mw["h"]
            wc = (d["x0"] + d["x1"]) / 2
            rows.setdefault(z, []).insert(0, ("play_wall", round(wc, 2), 1.0))
            report.append(f"  play_wall at {wc:.2f} ({z}) behind {d['id']} ({ww:.1f} wide)")
    return rows, report


def apply_play(verbose=True):
    level = read_level()
    rows, report = play_layout(level)
    for z, sc in SCENES.items():
        sc["pieces"] = [it for it in sc["pieces"] if not it[0].startswith("play_")] + rows.get(z, [])
    if verbose:
        print(f"play layer (level1.ts {'in the V3.12 layout' if level['shifted'] else 'still in the old layout: shifted here'}):")
        print("\n".join(report) or "  (no bracket or trunk pieces, or no play art yet)")
    return level


def level_geo(level, x0, x1, kinds=("oneway", "crumble", "moving", "bouncer", "solid")):
    out = []
    for d in level["geo"]:
        if d.get("kind") not in kinds or d["x1"] < x0 or d["x0"] > x1:
            continue
        g = dict(x0=d["x0"], x1=d["x1"], y=d.get("y", 0.0), art=d.get("art", "plat.walkway"), support=d.get("support"),
                 flip=geo_hash(d["id"] + ":flip") >= 0.5 and d.get("art") in ("plat.bough", "plat.fungus", "block.stub", "block.log"))
        if d.get("kind") == "solid":
            g["h"] = d.get("h", d.get("y", 0.0)) or None
        out.append(g)
    return out


def make_mocks(zones=None, views=None):
    meta = json.load(open(JSONPATH))
    level = apply_play(verbose=False)
    done = []
    for zone in zones or SCENES:
        for view in views or ("844x390", "390x844"):
            o = os.path.join(PREVIEW, f"bg2_mock_{zone}_{view}.png")
            done.append(mock(zone, view, meta, o))
        if zone == "C":
            sc = SCENES["C"]
            keep = sc["cast"]
            sc["cast"] = [("hero", 159.5, 5.4), ("grenadier", 163.5, 3.7), ("rifleman", 164.5, 7.0), ("shield", 159.0, 2.0)]
            done.append(mock("C", "390x844", meta, os.path.join(PREVIEW, "bg2_mock_C_390x844_up5.png"), rise=5.0))
            done.append(mock("C", "844x390", meta, os.path.join(PREVIEW, "bg2_mock_C_844x390_up5.png"), rise=5.0))
            sc["cast"] = keep
    done += extra_mocks(meta, level, zones)
    if not zones or "A" in zones:
        compare_A()
    print("mocks:", len(done))
    return done


def extra_mocks(meta, level, zones=None):
    done = []
    want = set(zones or "ABCDE")
    if "B" in want:
        sc = dict(SCENES["B"], cast=[("hero", 104.6, "deck"), ("rifleman", 110.6, 4.2)],
                  plats=level_geo(level, 95, 118), blocks=[])
        done.append(mock("B", "844x390", meta, os.path.join(PREVIEW, "bg2_mock_run_844x390.png"), scene=sc,
                         hero_x=104.0, boat=(104.2, 0)))
        done.append(mock("B", "390x844", meta, os.path.join(PREVIEW, "bg2_mock_run_390x844.png"), scene=sc,
                         hero_x=104.0, boat=(104.2, 0)))
        sc = dict(SCENES["B"], cast=[("hero", 71.0, 0.0), ("rifleman", 75.6, 0.0), ("rusher", 78.6, 0.0)],
                  plats=level_geo(level, 58, 96), blocks=[])
        done.append(mock("B", "844x390", meta, os.path.join(PREVIEW, "bg2_mock_crossing_844x390.png"), scene=sc,
                         cam=76.0))
        os.makedirs(SCRATCH, exist_ok=True)
        frames = []
        for i, c in enumerate((97.0, 112.15, 127.3)):
            o = os.path.join(SCRATCH, f"run_strip_{i}.png")
            sc = dict(SCENES["B"], cast=[], plats=level_geo(level, c - 10, c + 10), blocks=[])
            mock("B", "844x390", meta, o, scene=sc, cam=c, boat=(104.2, 0) if i == 0 else None)
            frames.append(Image.open(o).convert("RGB"))
        sheet = Image.new("RGB", (844 * 3, 390))
        for i, f in enumerate(frames):
            sheet.paste(f, (844 * i, 0))
        o = os.path.join(PREVIEW, "bg2_mock_run_strip_3x844.png")
        sheet.save(o)
        done.append(o)
    if "C" in want:
        g = level_geo(level, 150, 172)
        sc = dict(SCENES["C"], plats=g, blocks=[],
                  cast=[("hero", 159.6, 5.4), ("grenadier", 163.8, 3.7), ("rifleman", 165.0, 7.0), ("shield", 159.4, 2.0)])
        done.append(mock("C", "390x844", meta, os.path.join(PREVIEW, "bg2_mock_tower_390x844.png"), scene=sc,
                         rise=4.2, cam=163.2))
        done.append(mock("C", "844x390", meta, os.path.join(PREVIEW, "bg2_mock_tower_844x390.png"), scene=sc,
                         rise=4.0, cam=163.5))
    if "A" in want:
        panels = []
        for cam, cast in ((18.5, [("hero", 16.0, 2.0), ("rifleman", 19.0, 2.0), ("rusher", 22.0, 0.0)]),
                          (32.8, [("hero", 31.0, 3.7), ("grenadier", 35.2, 5.4), ("rusher", 28.0, 0.0)])):
            sc = dict(SCENES["A"], plats=level_geo(level, cam - 9, cam + 9), blocks=[], cast=cast)
            o = os.path.join(SCRATCH, f"shelves_{cam:.0f}.png")
            os.makedirs(SCRATCH, exist_ok=True)
            mock("A", "844x390", meta, o, scene=sc, cam=cam, rise=1.2 if cam > 30 else 0.0)
            panels.append(Image.open(o).convert("RGB"))
        sheet = Image.new("RGB", (844, 390 * 2 + 6), (16, 16, 20))
        for i, pn in enumerate(panels):
            sheet.paste(pn, (0, i * 396))
        o = os.path.join(PREVIEW, "bg2_mock_A_shelves_844x390.png")
        sheet.save(o)
        done.append(o)
    return done


def strip_all(ppu_out=12, frame_u=14.0, x_end=None, rows=3):
    meta = json.load(open(JSONPATH))
    level = apply_play(verbose=False)
    x_end = x_end or max(b for a, b in ZONES.values())
    k = 2
    W = int(frame_u * ppu_out * k)
    H = int(round(W * 13.0 / frame_u / 1.0 * 0.92))
    VIEWS["strip"] = (W, H, False, frame_u, H * 0.8 / (ppu_out * k), 0.5)
    frames = []
    c = frame_u / 2
    os.makedirs(SCRATCH, exist_ok=True)
    while c - frame_u / 2 < x_end:
        z = next((zz for zz, (a, b) in ZONES.items() if a <= c < b), "E" if c >= 251 else "A")
        sc = dict(SCENES[z], cast=[], plats=level_geo(level, c - frame_u, c + frame_u), blocks=[])
        if z != "B":
            sc.pop("water", None)
        o = os.path.join(SCRATCH, f"strip_{c:.0f}.png")
        mock(z, "strip", meta, o, scene=sc, cam=c)
        frames.append(Image.open(o).convert("RGB").resize((int(frame_u * ppu_out), int(H / k)), Image.LANCZOS))
        c += frame_u
    per = (len(frames) + rows - 1) // rows
    fw, fh = frames[0].size
    lab = 18
    sheet = Image.new("RGB", (per * fw, rows * (fh + lab + 8)), (16, 16, 20))
    d = ImageDraw.Draw(sheet)
    f = _font(13)
    for i, fr in enumerate(frames):
        r, q = divmod(i, per)
        x0, y0 = q * fw, r * (fh + lab + 8) + lab
        sheet.paste(fr, (x0, y0))
        u0 = i * frame_u
        for u in range(int(u0), int(u0 + frame_u) + 1):
            if u % 10 == 0 and u0 <= u < u0 + frame_u:
                xx = x0 + (u - u0) * ppu_out
                d.line([(xx, y0 - 5), (xx, y0 - 1)], fill=(150, 150, 160))
                d.text((xx + 2, y0 - lab + 1), str(u), fill=(170, 170, 180), font=f)
        for zz, (a, b) in ZONES.items():
            if u0 <= a < u0 + frame_u:
                xx = x0 + (a - u0) * ppu_out
                d.line([(xx, y0 - lab), (xx, y0 + fh)], fill=(255, 220, 90), width=2)
                d.text((xx + 4, y0 + 2), zz, fill=(255, 230, 120), font=_font(16))
        for a, b in [RIVER]:
            for xw in (a, b):
                if u0 <= xw < u0 + frame_u:
                    xx = x0 + (xw - u0) * ppu_out
                    d.line([(xx, y0 + fh - 30), (xx, y0 + fh)], fill=(90, 220, 255), width=2)
    o = os.path.join(PREVIEW, "bg2_strip_all.png")
    sheet.save(o)
    print("strip:", o, sheet.size)
    return o


def film(zones=None, step=6.0, view="844x390"):
    meta = json.load(open(JSONPATH))
    W, Hwin, portrait, minW, minAbove, heroFrac = VIEWS[view]
    ppu = min(W / minW, Hwin * 0.8 / minAbove)
    for zone in zones or "ABCD":
        sc = SCENES[zone]
        x0, x1 = sc.get("span", (sc["hero"] - 12, sc["hero"] + 12))
        frames = []
        c = x0 + 2
        while c <= x1 - 2 + 1e-6:
            hero = c - (0.5 - heroFrac) * W / ppu
            o = os.path.join(SCRATCH, f"film_{zone}_{c:.0f}.png")
            mock(zone, view, meta, o, cast=[("hero", hero, 0)], plats=[], cam=c)
            frames.append(Image.open(o).convert("RGB").resize((W // 2, Hwin // 2), Image.LANCZOS))
            c += step
        cols = 2
        rows = (len(frames) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (W // 2) + 6, rows * (Hwin // 2 + 6)), (16, 16, 20))
        for i, f in enumerate(frames):
            sheet.paste(f, ((i % cols) * (W // 2 + 6), (i // cols) * (Hwin // 2 + 6)))
        p = os.path.join(PREVIEW, f"bg2_film_{zone}.png")
        sheet.save(p)
        print("film:", p, len(frames), "frames")


def place_rows(zone, meta):
    sc = SCENES[zone]
    rows = [{"name": sc["sky"], "at": 0, "zones": [zone]}]
    for it in sc["pieces"]:
        name, where = it[0], it[1]
        if name not in meta:
            continue
        r = {"name": name}
        if where == "sea":
            where = sun_at(meta, it[2] if len(it) > 2 and it[2] else meta[name]["parallax"], sea_at(sc["pieces"]))
        if where is None:
            r["at"] = 0
        elif isinstance(where, tuple):
            r.update(at=0, x0=where[0], x1=where[1])
        else:
            r["at"] = where
        if len(it) > 2 and it[2] is not None:
            r["p"] = it[2]
        if len(it) > 3 and it[3]:
            r["flip"] = True
        if len(it) > 4 and it[4]:
            r.update(it[4])
        r["zones"] = [zone]
        rows.append(r)
    return rows


def placements():
    meta = json.load(open(JSONPATH))
    res = {z: place_rows(z, meta) for z in SCENES}
    p = os.path.join(SRC, "bg", "v2", "placements.json")
    json.dump(res, open(p, "w"), indent=1)
    lay = {"version": LAYOUT_VERSION,
           "zones": {z: {"x0": a, "x1": b} for z, (a, b) in ZONES.items()}}
    lay.update(res)
    lp = os.path.join(DATA, "bg_layout.json")
    if os.path.abspath(os.path.dirname(JSONPATH)) == os.path.abspath(DATA):
        json.dump(lay, open(lp, "w"), indent=1)
    else:
        lp = os.path.join(os.path.dirname(JSONPATH), "bg_layout.json")
        json.dump(lay, open(lp, "w"), indent=1)
    print("placements:", p, "+", lp)


def compare_A():
    m = Image.open(os.path.join(PREVIEW, "bg2_mock_A_844x390.png")).convert("RGB")
    k = Image.open(os.path.join(ROOT, "concept", "07-forest-v2-keyframe.png")).convert("RGB")
    k = k.resize((round(k.width * m.height / k.height), m.height), Image.LANCZOS)
    pair = Image.new("RGB", (m.width + k.width + 12, m.height), (16, 16, 20))
    pair.paste(m, (0, 0))
    pair.paste(k, (m.width + 12, 0))
    pair.save(os.path.join(PREVIEW, "bg2_compare_A.png"))


L2_ZONES = {"2A": (0, 70), "2B": (70, 430), "2C": (430, 520), "2D": (520, 600)}
L2_ALL = ["2A", "2B", "2C", "2D"]
L2_SPEED = 9.0
L2_PPU = 312 / 5.6
L2_LANE = 3.5
L2_ROOF_LANE = 6.2
SHADE.update({z: [100, 90, 110] for z in L2_ALL})
FAR_TINT.update({z: [150, 160, 196] for z in L2_ALL})
FG_RIM.update({z: [255, 224, 180] for z in L2_ALL})
L2_OV = 1.0


def spec_paths_l2():
    m = {}
    for z in "ABCD":
        p = os.path.join(ROOT, "tools", "specs", f"l2_bg_{z}.json")
        if os.path.exists(p):
            for j in json.load(open(p)):
                m[j["name"]] = os.path.join(ROOT, j["out"])
    return m


def l2_align(a_end, b, ov, T, ppu, name, max_u=0.7):
    def prof(x):
        rgb, al = x[..., :3], x[..., 3] / 255 if x.shape[2] == 4 else np.ones(x.shape[:2])
        l = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
        w = (al > 0.5).astype(np.float32)
        p = (l * w).sum(1) / np.maximum(w.sum(1), 1)
        p = p - ndimage.gaussian_filter1d(p, 0.6 * ppu)
        return p, w.mean(1) > 0.8
    pa, ma = prof(a_end)
    pb, mb = prof(b[:, :ov])
    best, dy = None, 0
    m = int(max_u * ppu)
    for d in range(-m, m + 1):
        sb = np.roll(pb, d)
        mm = ma & np.roll(mb, d)
        if d > 0:
            mm[:d] = False
        elif d < 0:
            mm[d:] = False
        if mm.sum() < 0.2 * len(pa):
            continue
        e = ((pa[mm] - sb[mm]) ** 2).mean()
        if best is None or e < best:
            best, dy = e, d
    if dy == 0:
        return b
    xs = np.arange(b.shape[1], dtype=np.float32)
    t = np.clip((xs - ov) / max(1, T - ov), 0, 1)
    s = dy * (1 - t * t * (3 - 2 * t))
    out = b.copy()
    H = b.shape[0]
    ys = np.arange(H, dtype=np.float32)
    for x in range(min(T, b.shape[1])):
        if abs(s[x]) < 0.25:
            continue
        for c in range(b.shape[2]):
            out[:, x, c] = np.interp(ys - s[x], ys, b[:, x, c])
    print(f"  {name}: joint strata aligned, {dy / ppu:+.2f} units over {T / ppu:.1f}")
    return out


def l2_join(a, b):
    ov = a.shape[1]
    rgba = a.shape[2] == 4
    if rgba:
        pa = a[..., :3] * a[..., 3:4] / 255
        pb = b[..., :3] * b[..., 3:4] / 255
        err = ((pa - pb) ** 2).sum(axis=2) + 3 * (a[..., 3] - b[..., 3]) ** 2
    else:
        sg = max(2.0, ov / 10)
        la = ndimage.gaussian_filter(a, (sg, sg, 0), mode="nearest")
        lb = ndimage.gaussian_filter(b, (sg, sg, 0), mode="nearest")
        err = ((a - la - (b - lb)) ** 2).sum(axis=2) + 0.3 * ((a - b) ** 2).sum(axis=2)
    err = ndimage.gaussian_filter(err, 1.5)
    e6 = max(1, ov // 6)
    err[:, :e6] += 1e9
    err[:, -e6:] += 1e9
    H = err.shape[0]
    cost = err.copy()
    st = 2
    for y in range(1, H):
        prev = cost[y - 1]
        best = prev.copy()
        for k in range(1, st + 1):
            best = np.minimum(best, np.minimum(np.r_[[np.inf] * k, prev[:-k]], np.r_[prev[k:], [np.inf] * k]))
        cost[y] += best
    path = np.zeros(H, int)
    path[-1] = int(np.argmin(cost[-1]))
    for y in range(H - 2, -1, -1):
        x = path[y + 1]
        lo, hi = max(0, x - st), min(ov, x + st + 1)
        path[y] = lo + int(np.argmin(cost[y, lo:hi]))
    m = (np.arange(ov)[None, :] < path[:, None]).astype(np.float32)
    m = ndimage.gaussian_filter(m, (1.5, 3.0))[..., None]
    if rgba:
        al = a[..., 3:4] * m + b[..., 3:4] * (1 - m)
        pre = pa * m + pb * (1 - m)
        rgb = np.where(al > 0.5, pre / np.maximum(al, 1e-3) * 255, a[..., :3] * m + b[..., :3] * (1 - m))
        return np.concatenate([rgb, al], axis=2)
    t = (np.arange(ov) + 0.5) / ov
    r = (1 - t * t * (3 - 2 * t))[None, :, None]
    return (la * r + lb * (1 - r)) + ((a - la) * m + (b - lb) * (1 - m))


def l2_loop(cfg):
    srcs = []
    for n in cfg["loop"]:
        im = load_rgba(n.split(":")[0])
        if im is None:
            continue
        if n.endswith(":flip"):
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        srcs.append(np.asarray(im.convert("RGBA")).astype(np.float32))
    if not srcs:
        return None
    H = min(a.shape[0] for a in srcs)
    srcs = [a[:H] if a.shape[0] == H else np.asarray(Image.fromarray(a.astype(np.uint8)).resize(
        (round(a.shape[1] * H / a.shape[0]), H), Image.LANCZOS)).astype(np.float32) for a in srcs]
    opaque = cfg["layer"] in ("ground", "sky")
    if opaque:
        srcs = [a[..., :3] for a in srcs]
    ov = int(round(cfg.get("ov", L2_OV) * H / cfg.get("src_units", cfg["units"])))
    ppu_s = H / cfg.get("src_units", cfg["units"])
    al_u = cfg.get("align")
    strip = srcs[0]
    for a in srcs[1:]:
        if al_u:
            a = l2_align(strip[:, -ov:], a, ov, int(al_u * ppu_s), ppu_s, cfg["_name"])
        strip = np.concatenate([strip[:, :-ov], l2_join(strip[:, -ov:], a[:, :ov]), a[:, ov:]], axis=1)
    if al_u:
        strip = l2_align(strip[:, -ov:], strip, ov, int(al_u * ppu_s), ppu_s, cfg["_name"])
    loop = np.concatenate([l2_join(strip[:, -ov:], strip[:, :ov]), strip[:, ov:-ov]], axis=1)
    if loop.shape[1] % 2:
        loop = loop[:, :-1]
    out = Image.fromarray(np.clip(loop, 0, 255).astype(np.uint8))
    print(f"  loop {cfg['_name']}: {len(srcs)} paintings -> {out.size[0]}x{out.size[1]}")
    return out if opaque else out.convert("RGBA")


def resize_wrap(im, s, opaque=False):
    a = np.asarray(im).astype(np.float32)
    pad = 32
    w, h = a.shape[1], a.shape[0]
    big = np.concatenate([a[:, -pad:], a, a[:, :pad]], axis=1)
    nw = max(2, int(round(w * s / 2)) * 2)
    k = nw / w
    tw = int(round(big.shape[1] * k))
    th = max(2, int(round(h * s)))
    rgba = big.shape[2] == 4 and not opaque
    if rgba:
        big[..., :3] *= big[..., 3:4] / 255
    ch = [np.asarray(Image.fromarray(big[..., i]).resize((tw, th), Image.LANCZOS if s < 1 else Image.BICUBIC))
          for i in range(big.shape[2])]
    r = np.stack(ch, axis=2)
    if rgba:
        al = np.clip(r[..., 3:4], 0, 255)
        r[..., :3] = np.where(al > 0.05, r[..., :3] / np.maximum(al, 0.05) * 255, 0)
        r[..., 3:4] = al
    if opaque and r.shape[2] == 4:
        r = r[..., :3]
    x0 = int(round(pad * k))
    r = np.clip(r[:, x0:x0 + nw], 0, 255).astype(np.uint8)
    return Image.fromarray(r)


def l2_crack_opening(crop, ppu):
    from gradelib import rgb8_to_lab
    a = np.asarray(crop.convert("RGB"))
    H, W = a.shape[:2]
    wl = 0.2 * H
    y0, y1 = int(wl + 0.05 * ppu), int(wl + 0.3 * ppu)
    lab = rgb8_to_lab(a[y0:y1].reshape(-1, 3)).reshape(y1 - y0, W, 3)
    b = ndimage.uniform_filter1d(np.median(lab[..., 2], axis=0), 9)
    xs = np.nonzero(b[W // 4:3 * W // 4] < 2.0)[0] + W // 4
    runs = np.split(xs, np.nonzero(np.diff(xs) > 6)[0] + 1)
    r = max(runs, key=len)
    return int(r[0]), int(r[-1]) + 1


def l2_fit_crack(crop, cfg):
    tx0, tx1 = cfg["crack_fit"]
    ppu = crop.height / cfg["units"]
    g0, g1 = l2_crack_opening(crop, ppu)
    k = (tx1 - tx0) * ppu / (g1 - g0)
    crop = crop.resize((int(round(crop.width * k / 2)) * 2, crop.height), Image.LANCZOS)
    W = crop.width
    c = (g0 + g1) / 2 * k - W / 2
    d = int(round(2 * (c - (tx0 + tx1) / 2 * ppu)))
    crop = crop.crop((d, 0, W, crop.height)) if d > 0 else crop.crop((0, 0, W + d, crop.height))
    if crop.width % 2:
        crop = crop.crop((0, 0, crop.width - 1, crop.height))
    h0, h1 = l2_crack_opening(crop, ppu)
    got = [round((h0 - crop.width / 2) / ppu, 2), round((h1 - crop.width / 2) / ppu, 2)]
    print(f"  crack: opening {(g1 - g0) / ppu:.2f} units painted, stretched x{k:.2f}; now {got} (target {[tx0, tx1]})")
    cfg["gap"] = [tx0, tx1]
    cfg["gap_measured"] = got
    return crop


def make_ground_l2(im, cfg):
    tw = TWEAK.get(cfg["_name"], {})
    src = np.asarray(im.convert("RGB")).astype(np.float32)
    H, W = src.shape[:2]
    walk = tw.get("walk", cfg["walk"]) * H
    ch = min(walk / 0.2, (H - walk) / 0.8)
    y0 = int(round(walk - 0.2 * ch))
    crop = Image.fromarray(src[y0:y0 + int(round(ch))].astype(np.uint8))
    R = int(round(cfg["units"] * cfg.get("ppu", 128)))
    crop = resize_wrap(crop, R / crop.height, opaque=True)
    if cfg.get("crack_fit"):
        crop = l2_fit_crack(crop, cfg)
    elif cfg.get("xstretch"):
        crop = crop.resize((int(round(crop.width * cfg["xstretch"] / 2)) * 2, crop.height), Image.LANCZOS)
    a = np.asarray(crop).astype(np.float32)
    Hh, Ww = a.shape[:2]
    ppu = Hh / cfg["units"]
    wl = 0.2 * Hh
    ys = np.arange(Hh, dtype=np.float32)
    k = (np.clip((ys / Hh - cfg.get("deep_from", 0.55)) / (1 - cfg.get("deep_from", 0.55)), 0, 1) ** 1.5
         * tw.get("deep", cfg.get("deep", 0.5)))[:, None, None]
    a = a * (1 - k) + INDIGO * k
    sh = cfg.get("shadow")
    if sh:
        lin = np.where(a / 255 <= 0.04045, a / 255 / 12.92, ((a / 255 + 0.055) / 1.055) ** 2.4) * np.array(sh, np.float32)
        a = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.maximum(lin, 0) ** (1 / 2.4) - 0.055) * 255
    above = tw.get("above", 0.3)
    rng = np.random.default_rng(3)
    n = np.real(np.fft.ifft(np.fft.fft(rng.normal(size=Ww)) * np.exp(-(np.fft.fftfreq(Ww) * Ww / 40) ** 2)))
    n = n / (np.abs(n).max() + 1e-6) * 0.05 * ppu
    top = wl - above * ppu + n
    solid = wl - 0.06 * ppu
    t = np.clip((ys[:, None] - top[None, :]) / np.maximum(solid - top[None, :], 1), 0, 1)
    al = t * t * (3 - 2 * t)
    if cfg.get("crack"):
        xs = np.arange(Ww, dtype=np.float32)
        F = 1.2 * ppu
        r = np.clip(np.minimum(xs, Ww - 1 - xs) / F, 0, 1)
        al = al * (r * r * (3 - 2 * r))[None, :]
        g = cfg["gap"]
        cfg["note"] = (f"the crack: open from {g[0]} to {g[1]} units about the piece's centre at the walk line "
                       f"({g[1] - g[0]:.2f} wide), wider toward the viewer")
        print(f"  crack gap {g} units ({g[1] - g[0]:.2f} wide)")
    return Image.fromarray(np.concatenate([np.clip(a, 0, 255), al[..., None] * 255], axis=2).astype(np.uint8))


L2_ABCD, L2_AB, L2_BCD, L2_CD = L2_ALL, ["2A", "2B"], ["2B", "2C", "2D"], ["2C", "2D"]
BG_L2 = {
    "l2_sky":        Z(L2_ABCD, "sky", 0.0, 13.0, 0.0),
    "l2_clouds_a":   Z(L2_ABCD, "clouds", 0.03, 4.0, 4.4, "repeat", tilew=30.0, max_side=4096),
    "l2_clouds_b":   Z(L2_ABCD, "clouds", 0.05, 2.2, 6.6, "repeat", tilew=24.0, max_side=4096),
    "l2_far_mesas":  Z(L2_ABCD, "far", 0.05, 2.6, 3.1, "repeat", loop=["l2_far_mesas"], far=0.06, max_side=8192),
    "l2_far_rim":    Z(L2_ABCD, "far", 0.12, 4.6, 0.4, "repeat", loop=["l2_far_rim"], far=0.08, max_side=8192),
    "l2_wall":       Z(L2_AB, "mid", 0.3, 11.0, -0.8, "repeat", loop=["l2_wall_a", "l2_wall_b"], lane=-0.1, lane_mix=0.36,
                       lane_top=L2_LANE, max_side=8192, ppu=104),
    "l2_wall_shade": Z(L2_CD, "mid", 0.3, 11.0, -0.8, "repeat", loop=["l2_wall_shade"], lane=0.12,
                       lane_top=L2_ROOF_LANE, max_side=8192, ppu=104),
    "l2_road":       Z(L2_BCD, "ground", 1.0, 3.5, -2.8, "repeat", loop=["l2_road", "l2_road_b"], l2ground=True,
                       walk=0.16, ppu=128, max_side=8192, shadow=[0.25, 0.31, 0.62]),
}
BG_L2["l2_wall"]["src_units"] = BG_L2["l2_wall_shade"]["src_units"] = 11.0
BG_L2["l2_road"]["src_units"] = 3.5 / 0.8


def ragged_ends(im, cfg, depth_u=0.9):
    a = np.asarray(im).astype(np.float32)
    H, W = a.shape[:2]
    ppu = H / cfg["units"]
    d = max(4, int(depth_u * ppu))
    rng = np.random.default_rng(zlib.crc32(cfg["_name"].encode()) + cfg.get("rag_seed", 0))
    out = a.copy()
    for side in (0, 1):
        col = a[:, 0 if side == 0 else -1, 3] > 128
        if col.mean() < 0.2:
            continue
        n1 = ndimage.gaussian_filter1d(rng.normal(size=H), max(2.0, 0.7 * ppu))
        n2 = ndimage.gaussian_filter1d(rng.normal(size=H), max(1.0, 0.08 * ppu))
        n1 = (n1 - n1.min()) / max(1e-6, n1.max() - n1.min())
        n2 = (n2 - n2.min()) / max(1e-6, n2.max() - n2.min())
        cut = 2 + (0.8 * n1 + 0.2 * n2) * (d - 2)
        xs = np.arange(W, dtype=np.float32)
        dist = (xs[None, :] if side == 0 else (W - 1 - xs)[None, :]) - cut[:, None]
        al = np.clip(dist / 1.5, 0, 1)
        sh = 1 - 0.4 * np.clip(1 - dist / (0.5 * ppu), 0, 1) ** 1.5
        sh = np.where(col[:, None], sh, 1.0)
        out[..., 3] = out[..., 3] * al
        out[..., :3] = out[..., :3] * sh[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def l2_sun_line(im, cfg):
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    H, W = a.shape[:2]
    ppu = H / cfg["units"]
    xs = np.arange(W, dtype=np.float64) / W
    rng = np.random.default_rng(11)
    n = np.zeros(W)
    for k in range(1, 11):
        n += rng.normal() / k ** 0.8 * np.cos(2 * np.pi * k * xs * max(1, round(W / ppu / 30)) + rng.uniform(0, 2 * np.pi))
    n = (n - n.min()) / max(1e-6, n.max() - n.min()) * 2 - 1
    q = n * 2.5
    steps = (np.floor(q) + _ss_np(0.75, 1.0, q - np.floor(q))) / 2.5
    rag = np.zeros(W)
    for k in range(24, 90, 7):
        rag += rng.normal() * np.cos(2 * np.pi * k * xs * max(1, round(W / ppu / 30)) + rng.uniform(0, 2 * np.pi))
    rag = rag / max(1e-6, np.abs(rag).max()) * 0.05
    yl = cfg["sun_line"] + cfg.get("sun_amp", 0.4) * steps + rag
    row = H * (1 - (yl - cfg["base"]) / cfg["units"])
    ys = np.arange(H, dtype=np.float64)[:, None]
    m = np.clip((ys - row[None, :]) / max(1.0, 0.03 * ppu) + 0.5, 0, 1)
    rgb = a[..., :3] / 255
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    Y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    L = np.where(Y > 0.008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)
    w = (m * _ss_np(26.0, 55.0, L))[..., None]
    lin = lin * (1 - w + w * np.array(cfg.get("sun_shade", [0.34, 0.36, 0.52])))
    out = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.maximum(lin, 0) ** (1 / 2.4) - 0.055) * 255
    a[..., :3] = out
    print(f"  {cfg['_name']}: the rim's shadow line at {cfg['sun_line']} +- {cfg.get('sun_amp', 0.4)} units")
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _ss_np(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def l2_value(im, cfg):
    lift, deep = cfg["value"]
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    H = a.shape[0]
    keep = 1 - lane_weight(H, cfg["units"], cfg["base"], cfg.get("value_top", cfg.get("lane_top", LANE_TOP)))[:, None]
    rgb = a[..., :3] / 255
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    Y = np.maximum(0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2], 1e-6)
    L = np.where(Y > 0.008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)
    hi = _ss_np(48.0, 78.0, L) * keep
    lo = (1 - _ss_np(12.0, 36.0, L)) * keep
    Lt = L + lift * hi * (96.0 - L) - deep * lo * L
    Yt = np.where(Lt > 8.0, ((Lt + 16) / 116) ** 3, Lt / 903.3)
    k = (Yt / Y)[..., None]
    cream = np.array([1.0, 0.93, 0.80], np.float32)
    tint = 1 + (cream - 1) * (hi * lift)[..., None] + (np.array([0.9, 0.92, 1.0], np.float32) - 1) * (lo * deep)[..., None]
    lin = np.clip(lin * k * tint, 0, 1)
    a[..., :3] = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055) * 255
    print(f"  {cfg['_name']}: value range: sunlit lifted {lift}, darkest deepened {deep} (above the lane)")
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def l2_mirror_end(im, cfg):
    if im is None:
        return None
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    al = a[..., 3] > 128
    cols = np.nonzero(al.any(0))[0]
    x0, x1 = int(cols[0]), int(cols[-1]) + 1
    flip = al[:, x0].mean() < al[:, x1 - 1].mean()
    if flip:
        a = a[:, ::-1].copy()
        x0, x1 = a.shape[1] - x1, a.shape[1] - x0
    span = x1 - x0
    E = int(cfg["mirror_end"] * span)
    ov = max(8, int(0.06 * span))
    fe = a[:, x1 - E - ov:x1][:, ::-1]
    out = a.copy()
    out[:, x0:x0 + E] = fe[:, :E]
    out[:, x0 + E:x0 + E + ov] = l2_join(fe[:, E:E + ov], a[:, x0 + E:x0 + E + ov])
    if flip:
        out = out[:, ::-1]
    print(f"  {cfg['_name']}: the cut end replaced by the painted far end ({E} px, joined over {ov} px)")
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def l2_sheet_parts(src, min_frac=0.01):
    key = ("sheet", src, FAST)
    if key in _l2sheet:
        return _l2sheet[key]
    im = load_rgba(src)
    if im is None:
        return []
    im = clean_cutout(im)
    a = np.asarray(im)
    if src in L2_TIGHT_SHEETS:
        m = ndimage.binary_closing(a[..., 3] > 40, iterations=2)
        lab, n = ndimage.label(m)
    else:
        m = ndimage.binary_closing(a[..., 3] > 40, iterations=6)
        lab, n = ndimage.label(ndimage.binary_dilation(m, iterations=10))
    tot = m.sum()
    parts = []
    for i, sl in enumerate(ndimage.find_objects(lab)):
        if sl is None:
            continue
        reg = (lab[sl] == i + 1) & m[sl]
        if reg.sum() < min_frac * tot:
            continue
        sub = a[sl].copy()
        sub[..., 3] = (sub[..., 3] * ndimage.binary_dilation(reg, iterations=3)).astype(np.uint8)
        parts.append((sl[0].start, sl[1].start, Image.fromarray(sub)))
    H = a.shape[0]
    parts.sort(key=lambda t: (int(t[0] > H * 0.45), t[1]))
    _l2sheet[key] = [p[2] for p in parts]
    print(f"  sheet {src}: {len(parts)} parts")
    return _l2sheet[key]


_l2sheet = {}
L2_TIGHT_SHEETS = {"l2_fg_kit2", "l3_fg_kit"}


def l2_sheet_part(cfg):
    src, i = cfg["sheet"]
    parts = l2_sheet_parts(src)
    if i >= len(parts):
        return None
    im = trim_rgba(parts[i], 2)
    if cfg.get("sheet_ppu"):
        k = cfg["sheet_ppu"] * (load_rgba(src).height / 1536 if FAST else 1.0)
        cfg["units"] = round(im.height / k, 3)
    return im


def l2_compose(cfg):
    c = cfg["compose"]
    ppu = c.get("ppu", 100)
    Hu = cfg["units"]
    W = int(round(c["period"] * ppu / 2)) * 2
    Hp = int(round(Hu * ppu))
    canvas = np.zeros((Hp, W, 4), np.float32)
    for src, i, x, h, flip in c["parts"]:
        parts = l2_sheet_parts(src)
        if i >= len(parts):
            continue
        im = trim_rgba(parts[i], 2)
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        s = h * ppu / im.height
        im = resize_rgba(im, s)
        b = np.asarray(im).astype(np.float32)
        x0 = int(round(x * ppu - b.shape[1] / 2))
        for dx in (0, -W, W):
            xa, xb = max(0, x0 + dx), min(W, x0 + dx + b.shape[1])
            if xa >= xb:
                continue
            seg = b[:, xa - (x0 + dx):xb - (x0 + dx)]
            y0 = Hp - seg.shape[0]
            dst = canvas[y0:, xa:xb]
            al = seg[..., 3:4] / 255
            dst[..., :3] = seg[..., :3] * al + dst[..., :3] * (1 - al)
            dst[..., 3:4] = 255 * (al + dst[..., 3:4] / 255 * (1 - al))
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def kind_of_rock(cfg):
    return cfg["measure"] in ("crown", "steps", "brackets")


def l2_lab_fit(im, cfg):
    from gradelib import rgb8_to_lab, lab_to_rgb8
    kL, ka, kb = cfg["lab_fit"]
    a = np.asarray(im)
    rgb = a[..., :3].reshape(-1, 3)
    lab = rgb8_to_lab(rgb)
    lab[:, 0] *= kL
    lab[:, 1] *= ka
    lab[:, 2] *= kb
    out = a.copy()
    out[..., :3] = np.clip(np.round(lab_to_rgb8(lab)), 0, 255).astype(np.uint8).reshape(a.shape[:2] + (3,))
    print(f"  {cfg['_name']}: lab fit L x{kL} a x{ka} b x{kb}")
    return Image.fromarray(out, im.mode)


def l2_chip_under(im, cfg):
    a = np.asarray(im.convert("RGBA")).astype(np.float32) / 255.0
    H, W = a.shape[:2]
    ppu = H / cfg["units"]
    u = cfg["underside"]
    x0 = int(round(W / 2 + u["x0"] * ppu))
    x1 = int(round(W / 2 + u["x1"] * ppu))
    dmax = cfg["chip"] * ppu
    rng = np.random.default_rng(zlib.crc32(cfg["_name"].encode()) + 11)
    d = np.zeros(W)
    x = x0 + rng.uniform(0.2, 0.7) * ppu
    while x < x1 - 0.5 * ppu:
        ln = rng.uniform(0.6, 1.6) * ppu
        if rng.random() < 0.55:
            h = rng.uniform(0.25, 0.55) * dmax
            xs = np.arange(int(x), int(min(x + ln, x1)))
            rl, rr = h * rng.uniform(0.8, 2.5), h * rng.uniform(0.8, 2.5)
            prof = h * np.clip(np.minimum((xs - x) / rl, (x + ln - xs) / rr), 0, 1)
            d[xs] = np.maximum(d[xs], prof)
        x += ln + rng.uniform(0.3, 1.2) * ppu
    for _ in range(int((x1 - x0) / ppu * 1.1)):
        c = rng.uniform(x0 + 0.15 * ppu, x1 - 0.15 * ppu)
        w = rng.uniform(0.08, 0.32) * ppu
        h = rng.uniform(0.55, 1.0) * dmax
        xs = np.arange(int(c - w / 2), int(c + w / 2) + 1)
        xs = xs[(xs >= 0) & (xs < W)]
        prof = h * np.clip(1 - np.abs((xs - c) / (w / 2)) ** rng.uniform(1.1, 2.2), 0, 1)
        d[xs] = np.maximum(d[xs], prof)
    rough = ndimage.gaussian_filter1d(rng.uniform(0, 0.18 * dmax, W), 1.2)
    d = np.minimum(dmax, d + rough)
    d = ndimage.gaussian_filter1d(d, 1.0)
    ramp = np.clip(np.minimum(np.arange(W) - x0, x1 - np.arange(W)) / (0.15 * ppu), 0, 1)
    d *= ramp
    B = 0.3 * ppu
    nb = int(np.ceil(B)) + 1
    ys = np.arange(H - nb, H, dtype=np.float32)
    sn = (H - 1) - ys[:, None]
    so = (sn - d[None, :]) / np.maximum(1e-3, 1 - d[None, :] / B)
    yo = np.where(sn <= B, (H - 1) - so, ys[:, None])
    xo = np.broadcast_to(np.arange(W, dtype=np.float32)[None, :], yo.shape)
    pre = a.copy()
    pre[..., :3] *= pre[..., 3:4]
    out = a.copy()
    band = np.zeros((nb, W, 4), np.float32)
    for c in range(4):
        band[..., c] = ndimage.map_coordinates(pre[..., c], [yo, xo], order=1, mode="constant", cval=0.0)
    al = band[..., 3:4]
    band[..., :3] = np.where(al > 1e-4, band[..., :3] / np.maximum(al, 1e-4), 0)
    out[H - nb:] = band
    print(f"  chip {cfg['_name']}: edge broken over {(d > 0.5).mean() * 100:.0f}% of the width, "
          f"at most {d.max() / ppu:.3f} u above the line")
    return Image.fromarray(np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8), "RGBA")


def l2_measure(im, cfg):
    arr = np.asarray(im)
    a = arr[..., 3] > 128
    if kind_of_rock(cfg):
        a &= arr[..., 0].astype(np.int16) >= arr[..., 1].astype(np.int16) - 4
        a = ndimage.binary_opening(a, iterations=2)
    H, W = a.shape
    ppu = H / cfg["units"]
    kind = cfg["measure"]
    cols = a.any(axis=0)
    top = np.where(cols, a.argmax(axis=0), H)
    bot = np.where(cols, H - 1 - a[::-1].argmax(axis=0), -1)
    def ux(c):
        return round(float((c - W / 2) / ppu), 3)
    def uy(r):
        return round(float(cfg["base"] + cfg["units"] * (1 - r / H)), 3)
    if kind == "crown":
        mid = top[int(W * 0.3):int(W * 0.7)]
        y0 = np.median(mid)
        ok = np.abs(ndimage.median_filter(top, int(0.4 * ppu) | 1) - y0) <= 0.16 * ppu
        xs = np.nonzero(ok)[0]
        lab, n = ndimage.label(ok)
        big = max(range(1, n + 1), key=lambda k: (lab == k).sum())
        xs = np.nonzero(lab == big)[0]
        cfg["deck"] = [[ux(xs[0]), ux(xs[-1] + 1), uy(y0)]]
    elif kind == "steps":
        big = ndimage.binary_opening(a, structure=np.ones((int(0.5 * ppu), int(0.5 * ppu)), bool))
        top = np.where(big.any(axis=0), big.argmax(axis=0), H)
        t = ndimage.median_filter(top.astype(np.float32), int(0.4 * ppu) | 1)
        k = max(2, int(0.15 * ppu))
        slope = np.abs(np.r_[t[k:], [t[-1]] * k] - np.r_[[t[0]] * k, t[:-k]])
        flat = (slope < 0.08 * ppu) & (t < H - 2)
        lab, n = ndimage.label(flat)
        decks = []
        for g in range(1, n + 1):
            xs = np.nonzero(lab == g)[0]
            if len(xs) < 1.2 * ppu:
                continue
            decks.append([ux(xs[0]), ux(xs[-1] + 1), uy(np.median(t[xs]))])
        merged = []
        for d in sorted(decks, key=lambda d: d[2]):
            if merged and abs(d[2] - merged[-1][2]) < 0.15:
                m = merged[-1]
                merged[-1] = [min(m[0], d[0]), max(m[1], d[1]), round((m[2] + d[2]) / 2, 3)]
            else:
                merged.append(d)
        raw = np.where(a.any(axis=0), a.argmax(axis=0), H)
        for d in merged:
            ty = H * (1 - (d[2] - cfg["base"]) / cfg["units"])
            ok = (raw >= ty - 1.1 * ppu) & (raw <= ty + 0.25 * ppu)
            c0 = int(round(d[0] * ppu + W / 2))
            c1 = int(round(d[1] * ppu + W / 2)) - 1
            while c0 > 0 and ok[c0 - 1]:
                c0 -= 1
            while c1 < W - 1 and ok[c1 + 1]:
                c1 += 1
            d[0], d[1] = ux(c0), ux(c1 + 1)
        byx = sorted(merged, key=lambda d: d[0])
        for lo, hi in zip(byx, byx[1:]):
            if lo[1] > hi[0] and hi[2] > lo[2]:
                lo[1] = hi[0]
        cfg["deck"] = merged
    elif kind == "brackets":
        x_from = int(W * 0.45)
        starts = np.zeros((H, W), bool)
        for x in range(x_from, W):
            col = a[:, x]
            st = np.nonzero(col[1:] & ~col[:-1])[0] + 1
            if col[0]:
                st = np.r_[0, st]
            starts[st, x] = True
        cnt = ndimage.uniform_filter1d(starts.sum(axis=1).astype(np.float32), max(1, int(0.1 * ppu)) | 1) \
            * (max(1, int(0.1 * ppu)) | 1)
        peaks = [y for y in range(1, H - 1) if cnt[y] >= 0.45 * ppu and cnt[y] >= cnt[y - 1] and cnt[y] > cnt[y + 1]]
        decks = []
        for y in peaks:
            if decks and abs(y - decks[-1][3]) < 0.3 * ppu:
                if cnt[y] > cnt[decks[-1][3]]:
                    decks.pop()
                else:
                    continue
            band = starts[max(0, y - int(0.08 * ppu)):y + int(0.08 * ppu) + 1].any(axis=0)
            band = ndimage.binary_closing(band, iterations=max(1, int(0.06 * ppu)))
            lab, n = ndimage.label(band)
            if not n:
                continue
            big = max(range(1, n + 1), key=lambda k: (lab == k).sum())
            xs = np.nonzero(lab == big)[0]
            if len(xs) < 0.5 * ppu:
                continue
            rows = np.arange(max(0, y - int(0.08 * ppu)), y + int(0.08 * ppu) + 1)
            wy = float((starts[rows][:, xs].sum(axis=1) * rows).sum() / max(1, starts[rows][:, xs].sum()))
            r = max(0, y - int(0.2 * ppu))
            free = np.nonzero(~a[r, x_from:xs[0] + 1])[0]
            x0 = x_from + int(free[0]) if len(free) else xs[0]
            decks.append([ux(min(x0, xs[0])), ux(xs[-1] + 1), uy(wy), y])
        cfg["deck"] = sorted([d[:3] for d in decks], key=lambda d: d[2])
    elif kind == "underside":
        yb = bot.max()
        ok = (bot >= yb - 0.05 * ppu) & cols
        lab, n = ndimage.label(ok)
        big = max(range(1, n + 1), key=lambda k: (lab == k).sum())
        xs = np.nonzero(lab == big)[0]
        cfg["underside"] = {"y": round(float((H - 1 - yb) / ppu), 3), "x0": ux(xs[0]), "x1": ux(xs[-1] + 1),
                            "width": round(float((xs[-1] + 1 - xs[0]) / ppu), 2), "piece_w": round(float(W / ppu), 2)}
    print(f"  measure {cfg['_name']}: deck {cfg.get('deck')} underside {cfg.get('underside')}")


_N = dict(near=True)
BG_L2.update({
    "l2_road":       Z(L2_BCD, "ground", 1.0, 3.5, -2.8, "repeat",
                       loop=["l2_road", "l2_road_b", "l2_road:flip", "l2_road_b:flip"], l2ground=True, walk=0.16,
                       ppu=128, max_side=8192, shadow=[0.25, 0.31, 0.62], src_units=3.5 / 0.8),
    "l2_ground_quarry": Z(["2A"], "ground", 1.0, 3.5, -2.8, "repeat", loop=["l2_ground_quarry", "l2_ground_quarry:flip"],
                          l2ground=True, walk=0.16, ppu=128, max_side=8192, shadow=[0.32, 0.37, 0.66], src_units=3.5 / 0.8),
    "l2_ground_crack": Z(["2B"], "ground", 1.0, 3.5, -2.8, "none", src="l2_ground_crack", l2ground=True, walk=0.16,
                         ppu=128, max_side=4096, shadow=[0.25, 0.31, 0.62], crack=True, xstretch=1.62),
    "l2_mid_arch":   Z(L2_BCD, "mid", 0.42, 7.8, -0.6, lane=0.0, lane_top=L2_LANE),
    "l2_mid_bridge": Z(L2_BCD, "mid", 0.3, 9.4, -2.9, lane=0.0, lane_top=L2_LANE),
    "l2_mid_hoodoos": Z(L2_BCD, "mid", 0.5, 6.4, -0.4, lane=0.0, lane_top=L2_LANE),
    "l2_mid_slot":   Z(L2_AB, "mid", 0.3, 10.0, -0.8, lane=0.0, lane_top=L2_LANE),
    "l2_mid_slope":  Z(L2_AB, "mid", 0.3, 6.6, -0.5, lane=0.0, lane_top=L2_LANE),
    "l2_mid_ledge_1": Z(L2_AB, "mid", 0.3, 2.6, 3.6, sheet=("l2_mid_ledges", 0)),
    "l2_mid_ledge_2": Z(L2_AB, "mid", 0.3, 2.2, 4.4, sheet=("l2_mid_ledges", 1)),
    "l2_mid_ledge_3": Z(L2_AB, "mid", 0.3, 2.4, 3.0, sheet=("l2_mid_ledges", 2)),
    "l2_mid_quarry": Z(["2A"], "mid", 0.4, 9.0, -0.8, lane=0.0, lane_top=L2_LANE),
    "l2_mid_crusher": Z(["2A"], "mid", 0.5, 7.0, -0.5, lane=0.0, lane_top=L2_LANE),
    "l2_mid_crane":  Z(["2A"], "mid", 0.5, 7.6, -0.5, lane=0.0, lane_top=L2_LANE),
    "l2_play_bench": Z(["2A"], "play", 1.0, 7.88, -0.56, measure="steps", **PLAYQ),
    "l2_play_cliff": Z(["2A"], "play", 1.0, 7.0, -0.25, measure="brackets", **PLAYQ),
    "l2_play_arch":  Z(["2B"], "play", 1.0, 5.5, -0.25, wunits=11.0, measure="crown", **PLAYQ),
    "l2_play_ramp":  Z(["2B"], "play", 1.0, 1.9, -0.15, sheet=("l2_mid_ramps", 0), wunits=6.5,
                       note="background only (no collision): the kit's ramp stands in front of it", **PLAYQ),
    "l2_play_ramp_stone": Z(["2B"], "play", 1.0, 2.3, -0.15, sheet=("l2_mid_ramps", 1), wunits=6.5,
                            note="background only (no collision): the kit's stone ramp stands in front of it", **PLAYQ),
    "l2_play_overhang_a": Z(L2_CD, "play", 1.0, 6.0, 0.0, wunits=7.6, measure="underside", anchor_line="underside",
                            vrep=1.6, **PLAYQ),
    "l2_play_overhang_b": Z(L2_CD, "play", 1.0, 6.0, 0.0, wunits=7.6, measure="underside", anchor_line="underside",
                            vrep=1.6, **PLAYQ),
    "l2_mid_gate":   Z(["2D"], "mid", 0.6, 9.5, -0.6, lane=0.0, lane_top=L2_ROOF_LANE, open="l2_mid_gate_open"),
    "l2_mid_gate_open": Z(["2D"], "mid", 0.6, 9.5, -0.6, lane=0.0, lane_top=L2_ROOF_LANE),
})
for _i in range(9):
    BG_L2[f"l2_near_{_i + 1}"] = Z(L2_AB, "near", 0.8, 1.4, -0.25, sheet=("l2_near_kit", _i), sheet_ppu=430.0,
                                   lane=0.06, lane_top=L2_LANE)
for _i in range(6):
    BG_L2[f"l2_fg_{_i + 1}"] = Z(L2_AB, "fg", 1.35, 1.6, -2.1, sheet=("l2_fg_kit", _i), sheet_ppu=380.0, fg=True)
for _n in ("l2_near_8", "l2_near_9"):
    BG_L2.pop(_n, None)
BG_L2["l2_near_stream"] = Z(L2_CD, "near", 0.8, 1.6, -0.25, "repeat", lane=0.06, lane_top=L2_ROOF_LANE,
                            compose=dict(period=64.0, ppu=110, parts=[("l2_near_kit", 0, 3.0, 1.4, False),
                                ("l2_near_kit", 3, 12.0, 0.75, False), ("l2_near_kit", 6, 20.5, 0.95, False),
                                ("l2_near_kit", 1, 30.0, 1.2, True), ("l2_near_kit", 4, 38.0, 0.7, False),
                                ("l2_near_kit", 2, 47.0, 0.85, False), ("l2_near_kit", 5, 55.5, 1.05, False),
                                ("l2_near_kit", 3, 60.0, 0.7, True)]), max_side=8192)
BG_L2["l2_fg_stream"] = Z(L2_CD, "fg", 1.35, 1.6, -1.75, "repeat", fg=True,
                          compose=dict(period=96.0, ppu=80, parts=[("l2_fg_kit", 1, 8.0, 1.1, False),
                              ("l2_fg_kit", 5, 9.9, 0.8, False), ("l2_fg_kit", 4, 33.0, 0.75, False),
                              ("l2_fg_kit", 3, 57.0, 0.7, True), ("l2_fg_kit", 2, 58.6, 0.75, True),
                              ("l2_fg_kit", 5, 81.0, 0.7, True)]), max_side=8192)
BG_L2["l2_wall_shade"].update(units=10.0, base=-2.6)
BG_L2["l2_far_rim"]["loop"] = ["l2_far_rim", "l2_far_rim_b"]
BG_L2["l2_wall"].update(lane=0.04, lane_mix=0.08, lane_soft=0.0, sun_line=4.35, sun_amp=0.5)
BG_L2["l2_wall_shade"].update(lane=0.04, lane_mix=0.08, lane_soft=0.0, sun_line=5.4)
for _n in ("l2_road", "l2_ground_crack"):
    BG_L2[_n].update(shadow=[0.86, 0.85, 0.92], deep=0.7, deep_from=0.45)
BG_L2["l2_ground_quarry"].update(shadow=[0.76, 0.75, 0.87], deep=0.7, deep_from=0.45)
for _n in ("l2_road", "l2_ground_crack"):
    BG_L2[_n]["lab_fit"] = (0.945, 0.89, 0.85)
BG_L2["l2_ground_crack"].pop("xstretch", None)
BG_L2["l2_ground_crack"].update(walk=0.37, crack_fit=[-1.39, 1.57])
BG_L2["l2_mid_quarry"].update(units=6.4)
BG_L2["l2_play_bench"].update(units=7.975, base=-0.468)
for _n in ("l2_play_bench", "l2_play_cliff", "l2_play_overhang_a", "l2_play_overhang_b", "l2_play_arch",
           "l2_mid_hoodoos"):
    BG_L2[_n].update(lane_soft=0.0)
for _n in ("l2_play_overhang_a", "l2_play_overhang_b"):
    BG_L2[_n].update(mirror_end=0.22)
BG_L2["l2_wall"]["loop"] = ["l2_wall_c", "l2_wall_b"]
BG_L2["l2_wall"]["align"] = 3.0
BG_L2["l2_play_overhang_b"]["rag_seed"] = 4
for _n in ("l2_play_overhang_a", "l2_play_overhang_b"):
    BG_L2[_n]["chip"] = 0.08
for _n in ("l2_mid_slope", "l2_mid_slot", "l2_mid_ledge_1", "l2_mid_ledge_2", "l2_mid_ledge_3"):
    BG_L2[_n].update(lane_soft=0.0)
for _n in ("l2_wall", "l2_wall_shade", "l2_mid_slope", "l2_mid_slot", "l2_mid_ledge_1", "l2_mid_ledge_2",
           "l2_mid_ledge_3", "l2_mid_hoodoos", "l2_mid_arch", "l2_mid_bridge", "l2_mid_gate", "l2_mid_gate_open",
           "l2_play_bench", "l2_play_cliff", "l2_play_arch", "l2_play_overhang_a", "l2_play_overhang_b"):
    BG_L2[_n]["value"] = (0.55, 0.55)
for _i, (_u, _z) in enumerate([(6.5, ["2A"]), (2.3, L2_AB), (2.4, ["2A"]), (1.8, ["2B"]), (2.2, ["2B"]),
                               (2.1, ["2B"])]):
    BG_L2[f"l2_fg2_{_i + 1}"] = Z(_z, "fg", 1.35, _u, -2.7, sheet=("l2_fg_kit2", _i), fg=True)
BG_L2["l2_fg2_2"]["base"] = -2.0
BG_L2["l2_fg2_4"]["zones"] = BG_L2["l2_fg2_6"]["zones"] = list(L2_AB)
BG_L2["l2_fg_stream"]["compose"]["parts"][0] = ("l2_fg_kit", 1, 8.0, 1.5, False)
BG_L2["l2_fg_stream"]["compose"]["parts"] += [("l2_fg_kit2", 3, 20.5, 1.35, False), ("l2_fg_kit2", 5, 45.0, 1.25, False),
                                              ("l2_fg_kit2", 3, 69.5, 1.25, True), ("l2_fg_kit2", 5, 90.5, 1.2, True)]
_SH = dict(lane=0.34, lane_mix=0.32, lane_top=L2_ROOF_LANE)
BG_L2.update({
    "l2_mid_arch_s":    dict(BG_L2["l2_mid_arch"], zones=L2_CD, src="l2_mid_arch", **_SH),
    "l2_mid_bridge_s":  dict(BG_L2["l2_mid_bridge"], zones=L2_CD, src="l2_mid_bridge", **_SH),
    "l2_mid_hoodoos_s": dict(BG_L2["l2_mid_hoodoos"], zones=L2_CD, src="l2_mid_hoodoos", **_SH),
    "l2_mid_ledge_s":   dict(BG_L2["l2_mid_ledge_2"], zones=L2_CD, **_SH),
})
for _n in ("l2_mid_arch", "l2_mid_bridge", "l2_mid_hoodoos"):
    BG_L2[_n]["zones"] = L2_AB
BG_L2["l2_mid_gate"].update(**_SH)
BG_L2["l2_mid_gate_open"].update(**_SH)
for _n in ("l2_wall_shade", "l2_mid_arch_s", "l2_mid_bridge_s", "l2_mid_hoodoos_s", "l2_mid_ledge_s", "l2_mid_gate",
           "l2_mid_gate_open"):
    BG_L2[_n]["value_top"] = L2_ROOF_LANE - 1.0


def set_level(n):
    global BG, PATHS, BGDIR, JSONPATH, FILE_PREFIX, LEVEL
    LEVEL = n
    if n == 2:
        BG = BG_L2
        PATHS = spec_paths_l2()
        BGDIR = os.path.join(OUT, "bg", "l2")
        JSONPATH = os.path.join(DATA, "l2", "bg.json")
        FILE_PREFIX = "bg/l2/"
        os.makedirs(BGDIR, exist_ok=True)
        os.makedirs(os.path.dirname(JSONPATH), exist_ok=True)


LEVEL = 1


L2_DOC = (
    "Level 2 (CANYON CONVOY) background layout. Same schema as src/data/bg_layout.json: per zone a list of BgPlace "
    "rows {name, at, x0?, x1?, p?, flip?, zones}, drawn in this order inside each layer. `at` is the camera-centre x at "
    "which the piece is centred; rows with no x0/x1 and tile 'repeat' or 'mirror' cover for ever. NEW tile mode "
    "'repeat' (bg.json): the picture's right edge runs on into its left edge; draw copies side by side, never "
    "mirrored; on a repeat row `at` sets the phase: copy 0's left edge is at the screen centre when camX = at (layer x "
    "of the tiles = (k * width) + at * p), so pieces at the same parallax can be set on chosen spots of the tile. STREAM (zones 2C and 2D, where the trucks hold still and the canyon streams past at 9 u/s): "
    "`stream: true` = the row scrolls with the stream: use camX + S in place of camX for it, S = the distance the "
    "stream has run (9 u/s while the convoy rolls, easing to 0 at the end); a repeat tile then tiles for ever, and a "
    "single piece with `every: D` comes round again every D units of S (first at camX + S = at). `stream: false` (the "
    "sky) = it does not stream. `arrive: {run, dx}` = THE GATE: not drawn until the stream starts to slow for the "
    "end; it then rides in with the stream and comes to rest, centred dx units right of the camera centre in its "
    "layer, exactly when the stream stops after its last `run` units. `state: 'open'` rows swap to the named open "
    "picture when the gate opens. Play pieces (layer 'play', p 1) stand in the lane; their walkable tops are in "
    "bg.json `deck` ([[x0, x1, y], ...], units from the piece's centre / the road).")

S_ = dict(stream=True)
L2_WALL_AT = 71.8
L2_BRIDGE_AT = 310.0
L2_WALL_AT_2B = L2_WALL_AT + (L2_BRIDGE_AT - 238.0)
L2_WALL_AT = L2_WALL_AT_2B - 64.0 / 0.3
L2_SHADE_PERIOD = 29.346 / 0.3
L2_ROWS = {
    "2A": [
        ("l2_clouds_a", None), ("l2_clouds_b", None), ("l2_far_mesas", None), ("l2_far_rim", None),
        ("l2_wall", L2_WALL_AT), ("l2_mid_ledge_2", 51.8), ("l2_mid_quarry", 21.0), ("l2_mid_crusher", 42.0),
        ("l2_mid_crane", 58.0),
        ("l2_near_1", 13.0), ("l2_near_6", 47.5), ("l2_near_4", 52.0), ("l2_near_3", 68.5),
        ("l2_play_cliff", 6.5), ("l2_play_bench", 30.0),
        ("l2_fg2_4", 17.0), ("l2_fg_4", 37.0), ("l2_fg_2", 55.0, None, True),
        ("l2_fg2_1", 3.0), ("l2_fg2_2", 23.9), ("l2_fg2_3", 35.85), ("l2_fg2_6", 46.0, None, True),
        ("l2_fg2_3", 67.0, None, True),
    ],
    "2B": [
        ("l2_clouds_a", None), ("l2_clouds_b", None), ("l2_far_mesas", None), ("l2_far_rim", None),
        ("l2_wall", L2_WALL_AT_2B),
        ("l2_mid_ledge_3", 120.0), ("l2_mid_slope", 171.0), ("l2_mid_ledge_1", 204.0), ("l2_mid_bridge", L2_BRIDGE_AT),
        ("l2_mid_ledge_2", 360.0, None, True), ("l2_mid_slot", 375.1),
        ("l2_mid_arch", 98.0), ("l2_mid_hoodoos", 150.0, None, True), ("l2_mid_hoodoos", 268.0),
        ("l2_mid_arch", 350.0, None, True), ("l2_mid_hoodoos", 404.0, None, True),
        ("l2_near_2", 84.0), ("l2_near_4", 118.0), ("l2_near_1", 141.0, None, True), ("l2_near_5", 176.0),
        ("l2_near_3", 210.0), ("l2_near_6", 262.0, None, True), ("l2_near_2", 296.0, None, True), ("l2_near_5", 331.0),
        ("l2_near_7", 352.0), ("l2_near_1", 366.0), ("l2_near_4", 398.0, None, True), ("l2_near_5", 414.0),
        ("l2_play_ramp", 123.0), ("l2_play_arch", 252.0), ("l2_play_ramp_stone", 422.5),
        ("l2_ground_crack", 228.0),
        ("l2_fg_4", 84.0), ("l2_fg2_6", 95.0), ("l2_fg_2", 106.0), ("l2_fg2_4", 118.0), ("l2_fg_6", 131.0, None, True),
        ("l2_fg2_6", 145.0), ("l2_fg_5", 158.0), ("l2_fg2_4", 172.0, None, True), ("l2_fg_2", 186.0),
        ("l2_fg_4", 200.0), ("l2_fg2_6", 214.0, None, True), ("l2_fg2_4", 226.0, None, True),
        ("l2_fg_4", 238.0, None, True), ("l2_fg2_6", 248.0), ("l2_fg_6", 258.5), ("l2_fg2_4", 274.0),
        ("l2_fg_5", 290.0, None, True), ("l2_fg_6", 304.0), ("l2_fg_2", 318.0, None, True),
        ("l2_fg2_4", 332.0, None, True), ("l2_fg_6", 346.0), ("l2_fg2_6", 359.0, None, True), ("l2_fg_4", 372.0),
        ("l2_fg_5", 388.0, None, True), ("l2_fg_2", 404.0, None, True), ("l2_fg2_4", 417.0),
    ],
    "2C": [
        ("l2_clouds_a", None, None, False, S_), ("l2_clouds_b", None, None, False, S_),
        ("l2_far_mesas", None, None, False, S_), ("l2_far_rim", None, None, False, S_),
        ("l2_wall_shade", 0.0, None, False, S_),
        ("l2_mid_bridge_s", 48.83 + 6 * L2_SHADE_PERIOD, None, False, dict(stream=True, every=3 * L2_SHADE_PERIOD)),
        ("l2_mid_ledge_s", 16.67 + 5 * L2_SHADE_PERIOD, None, False, dict(stream=True, every=L2_SHADE_PERIOD)),
        ("l2_mid_arch_s", 470.0, None, False, dict(stream=True, every=262.0)),
        ("l2_mid_hoodoos_s", 540.0, None, False, dict(stream=True, every=334.0)),
        ("l2_near_stream", None, None, False, S_),
        ("l2_fg_stream", None, None, False, S_),
    ],
}
L2_ROWS["2D"] = list(L2_ROWS["2C"]) + [("l2_mid_gate", 600.0, None, False, dict(arrive=dict(run=40.0, dx=2.5)))]
L2_ROAD = {"2A": "l2_ground_quarry", "2B": "l2_road", "2C": "l2_road", "2D": "l2_road"}


def l2_place_rows(zone, meta):
    rows = [{"name": "l2_sky", "at": 0, "zones": [zone]}]
    if zone in ("2C", "2D"):
        rows[0]["stream"] = False
    road = (L2_ROAD[zone], None, None, False, dict(stream=True) if zone in ("2C", "2D") else None)
    for it in [road] + L2_ROWS[zone]:
        name, where = it[0], it[1]
        if name not in meta:
            continue
        r = {"name": name}
        if where is None:
            r["at"] = 0
        elif isinstance(where, tuple):
            r.update(at=0, x0=where[0], x1=where[1])
        else:
            r["at"] = round(float(where), 3)
        if len(it) > 2 and it[2] is not None:
            r["p"] = it[2]
        if len(it) > 3 and it[3]:
            r["flip"] = True
        if len(it) > 4 and it[4]:
            r.update({k: (round(v, 3) if isinstance(v, float) else v) for k, v in it[4].items()})
        r["zones"] = [zone]
        rows.append(r)
    return rows


def l2_placements():
    meta = json.load(open(JSONPATH))
    lay = {"_doc": L2_DOC, "version": 1, "level": 2,
           "zones": {z: {"x0": a, "x1": b} for z, (a, b) in L2_ZONES.items()},
           "stream": {"zones": ["2C", "2D"], "speed": L2_SPEED}}
    lay.update({z: l2_place_rows(z, meta) for z in L2_ALL})
    lp = os.path.join(os.path.dirname(JSONPATH), "bg_layout.json")
    json.dump(lay, open(lp, "w"), indent=1)
    print("level-2 layout:", lp)
    return lay


L2_PREVIEW = os.path.join(PREVIEW, "l2")
L2_VIEW = {"844x390": (844, 390, 312, 312 / 5.6), "390x844": (390, 557, 446, 40.625)}
L2_ROOF = 3.0
L2_RISE = {"2A": 0.0, "2B": 0.0, "2C": L2_ROOF - 0.2 * 7.0 + 1.4, "2D": L2_ROOF - 0.2 * 7.0 + 1.4}
L2_VERT = 0.5
L2_BACKDROP = (0x24, 0x1c, 0x30)
L2_ORDER = ["clouds", "horizon", "far", "mid", "overlay", "near", "play"]
TRUCK = (9.0, 2.7)
_l2c = {}


def l2_scaled(name, meta, ppu, flip=False):
    k = (name, ppu, flip)
    if k in _l2c:
        return _l2c[k]
    m = meta[name]
    p = os.path.join(OUT, m["file"])
    if not os.path.exists(p):
        _l2c[k] = None
        return None
    im = Image.open(p).convert("RGBA")
    s = m["units"] * ppu / im.height
    im = resize_wrap(im, s) if m["tile"] == "repeat" else resize_rgba(im, s)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    _l2c[k] = im
    return im


def l2_frame(zone, view, cam, S=0.0, cast=(), jeep=None, trucks=(), rows=None, meta=None, gate=None, wheel_a=0.0,
             rise=None, extra=(), subpix=False):
    meta = meta or json.load(open(JSONPATH))
    rows = (rows or l2_place_rows(zone, meta)) + [dict(r) for r in extra]
    H = 390 if view == "844x390" else 844
    W, viewH, g0, ppu = L2_VIEW[view]
    portrait = H > W
    rise = rise if rise is not None else (0.0 if portrait else L2_RISE[zone])
    gy = g0 + rise * ppu
    cx = W / 2
    canvas = Image.new("RGBA", (W, viewH), (40, 60, 110, 255))

    def rp(r):
        m = meta[r["name"]]
        return r.get("p", m["parallax"]), r.get("base", m["base"]), m["layer"]

    grounded = [rp(r) for r in rows if r["name"] in meta and rp(r)[2] in ("mid", "near") and rp(r)[1] <= 0.05]

    def layer_ground(r):
        p, base, lay = rp(r)
        if lay in ("play", "ground", "fg"):
            return gy
        lg = g0 + (gy - g0) * min(1.0, p) * L2_VERT
        if lay in ("mid", "near"):
            feet = [b for (q, b, _) in grounded if abs(q - p) <= 0.005]
            if feet:
                lg = max(lg, gy + (max(feet) + 0.05) * ppu)
        return lg

    def put(im, x, y):
        if im is None or not (x > -im.width and x < W and y < viewH):
            return
        ix, fx = int(np.floor(x)), x - np.floor(x)
        if fx > 0.02 and subpix:
            x0 = max(0, -ix - 1)
            x1 = min(im.width, W - ix + 1)
            if x1 <= x0:
                return
            part = im.crop((x0, 0, x1, im.height))
            part = part.transform((part.width + 1, part.height), Image.AFFINE, (1, 0, -fx, 0, 1, 0),
                                  resample=Image.BILINEAR)
            canvas.alpha_composite(part, (ix + x0, int(round(y))))
        else:
            canvas.alpha_composite(im, (int(round(x)), int(round(y))))

    def draw_row(r):
        m = meta.get(r["name"])
        if not m:
            return
        p = r.get("p", m["parallax"])
        cc = cam + (S if r.get("stream") else 0.0)
        top = layer_ground(r) - (r.get("base", m["base"]) + m["units"]) * ppu
        if m["layer"] == "sky":
            bottom = max(g0 + 30, viewH + 6)
            hpx = max(bottom + 10, 13 * ppu, W * m["h"] / m["w"])
            im = l2_scaled(r["name"], meta, hpx / m["units"])
            canvas.alpha_composite(im, (int((W - im.width) / 2), int(round(bottom - im.height))))
            return
        im = l2_scaled(r["name"], meta, ppu, bool(r.get("flip")))
        if im is None:
            return
        if r.get("arrive"):
            if gate is None:
                return
            x = cx + r["arrive"]["dx"] * ppu + gate * p * ppu - im.width / 2
            put(im, x, top)
            return
        if "x0" not in r and m["tile"] in ("repeat", "mirror"):
            step = im.width
            originX = cx - (cc - r.get("at", 0.0)) * p * ppu
            i0 = int(np.floor(-originX / step))
            mir = im.transpose(Image.FLIP_LEFT_RIGHT) if m["tile"] == "mirror" else im
            for i in range(i0, i0 + int(W / step) + 2):
                put(mir if (m["tile"] == "mirror" and i % 2) else im, originX + i * step, top)
            return
        if "x0" in r:
            x0, x1 = r["x0"], r["x1"]
            runL = cx + (x0 * p - cc * p) * ppu
            runR = cx + (x1 * p - cc * p) * ppu
            if runR < 0 or runL > W:
                return
            lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            i = max(0, int(np.floor((-im.width - runL) / im.width)))
            while runL + i * im.width < min(runR, W):
                lay.alpha_composite(im, (int(round(runL + i * im.width)), int(round(top))))
                i += 1
            a = np.asarray(lay).copy()
            xs = np.arange(W, dtype=np.float32)
            F = min(RUN_FADE * ppu, (runR - runL) / 3)
            ramp = np.clip(np.minimum(xs - runL, runR - xs) / max(1.0, F), 0, 1)
            a[..., 3] = (a[..., 3] * ramp[None, :]).astype(np.uint8)
            canvas.alpha_composite(Image.fromarray(a))
            return
        at = r["at"]
        if r.get("every"):
            ev = r["every"]
            k = np.round((cc - at) / ev)
            at = at + k * ev
        x = cx + (at - cc) * p * ppu - im.width / 2
        put(im, x, top)

    sky = [r for r in rows if meta.get(r["name"], {}).get("layer") == "sky"]
    for r in sky:
        draw_row(r)
    bd_top = g0 + (gy - g0) * 0.15 * L2_VERT + 0.25 * ppu
    if bd_top < viewH:
        ImageDraw.Draw(canvas).rectangle([0, bd_top, W, viewH], fill=L2_BACKDROP + (255,))
    for layer in L2_ORDER:
        for r in rows:
            if meta.get(r["name"], {}).get("layer") == layer:
                draw_row(r)
    for r in rows:
        if meta.get(r["name"], {}).get("layer") == "ground":
            draw_row(r)
    dr = ImageDraw.Draw(canvas)
    for t in trucks:
        if isinstance(t[0], str):
            if l2_truck(canvas, t[0], cx + (t[1] - cam) * ppu, gy, ppu, wheel_a=S):
                continue
            t = (t[1] - TRUCK[0] / 2, t[1] + TRUCK[0] / 2)
        x0, x1 = t
        sx0, sx1 = cx + (x0 - cam) * ppu, cx + (x1 - cam) * ppu
        dr.rectangle([sx0, gy - TRUCK[1] * ppu, sx1, gy - 0.35 * ppu], fill=(112, 112, 118, 255), outline=(40, 40, 46, 255))
        for wx in (x0 + 1.4, x1 - 1.6, x1 - 3.0):
            wsx = cx + (wx - cam) * ppu
            dr.ellipse([wsx - 0.5 * ppu, gy - 1.0 * ppu, wsx + 0.5 * ppu, gy], fill=(52, 50, 56, 255))
    if jeep is not None:
        l2_jeep(canvas, cx + (jeep - cam) * ppu, gy, ppu, wheel_a)
    for kind, x, y in cast:
        fr = cast_frame(kind)
        if not fr:
            continue
        im, ox, oy, pm = fr
        sc = ppu / pm
        small = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.LANCZOS)
        small, pad = outline(small, 1.5, rim=(250, 236, 200) if kind == "hero" else None)
        sxp = cx + (x - cam) * ppu
        foot = gy - y * ppu
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([sxp - 0.38 * ppu, foot - 0.07 * ppu, sxp + 0.38 * ppu, foot + 0.07 * ppu],
                                   fill=(30, 20, 50, 110))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2)))
        canvas.alpha_composite(small, (int(round(sxp - ox * sc - pad)), int(round(foot - oy * sc - pad))))
    for r in rows:
        if meta.get(r["name"], {}).get("layer") == "fg":
            draw_row(r)
    if portrait:
        full = Image.new("RGBA", (W, H), (24, 26, 34, 255))
        full.alpha_composite(canvas, (0, 0))
        deck = os.path.join(UI_DIR, "deck_panel.webp")
        if os.path.exists(deck):
            dp = Image.open(deck).convert("RGBA")
            s2 = (H - viewH) / dp.height
            dp = dp.resize((max(1, round(dp.width * s2)), H - viewH), Image.LANCZOS)
            for x in range(0, W, dp.width):
                full.alpha_composite(dp, (x, viewH))
        canvas = full
    return canvas.convert("RGB")


def l2_jeep(canvas, sx, gy, ppu, wheel_a=0.0):
    fr = atlas_frame("vehicles", "jeep.body", 0)
    if not fr:
        return
    a = _atlas["vehicles"]["anims"]["jeep.body"]
    bim, ox, oy, pm = fr
    s = ppu / pm
    wf = atlas_frame("vehicles", "jeep.wheel", 0)
    if wf:
        wim, wox, woy, wpm = wf
        for wx, wy, wr in a["wheels"]:
            w2 = wim.rotate(-np.degrees(wheel_a / wr), resample=Image.BICUBIC)
            d = max(2, round(2 * wr * ppu))
            w2 = w2.resize((d, d), Image.LANCZOS)
            canvas.alpha_composite(w2, (int(round(sx + wx * ppu - d / 2)), int(round(gy - wy * ppu - d / 2))))
    bsm = bim.resize((max(1, round(bim.width * s)), max(1, round(bim.height * s))), Image.LANCZOS)
    canvas.alpha_composite(bsm, (int(round(sx - ox * s)), int(round(gy - oy * s))))
    hf = atlas_frame("hero", "hero.mount.fire", 1)
    if hf:
        him, hox, hoy, hpm = hf
        hs = ppu / hpm
        hsm = him.resize((max(1, round(him.width * hs)), max(1, round(him.height * hs))), Image.LANCZOS)
        mx, my = a["mount"]
        canvas.alpha_composite(hsm, (int(round(sx + mx * ppu - hox * hs)), int(round(gy - my * ppu - hoy * hs))))


def l2_truck(canvas, kind, sx, gy, ppu, wheel_a=0.0):
    fr = atlas_frame("l2/vehicles", kind, 0)
    if not fr:
        return False
    a = _atlas["l2/vehicles"]["anims"][kind]
    bim, ox, oy, pm = fr
    s = ppu / pm
    w, _ = a["size"]
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([sx - 0.5 * w * ppu, gy - 0.12 * ppu, sx + 0.5 * w * ppu, gy + 0.12 * ppu],
                               fill=(20, 14, 36, 120))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)))
    wf = atlas_frame("l2/vehicles", "truck.wheel", 0)
    if wf:
        wim = wf[0]
        for wx, wy, wr in a.get("wheels", []):
            w2 = wim.rotate(-np.degrees(wheel_a / wr), resample=Image.BICUBIC)
            d = max(2, round(2 * wr * ppu))
            w2 = w2.resize((d, d), Image.LANCZOS)
            canvas.alpha_composite(w2, (int(round(sx + wx * ppu - d / 2)), int(round(gy - wy * ppu - d / 2))))
    bsm = bim.resize((max(1, round(bim.width * s)), max(1, round(bim.height * s))), Image.LANCZOS)
    canvas.alpha_composite(bsm, (int(round(sx - ox * s)), int(round(gy - oy * s))))
    if a.get("canvas"):
        cf = atlas_frame("l2/vehicles", a["canvas"], 0)
        if cf:
            cim, cox, coy, cpm = cf
            cs = ppu / cpm
            csm = cim.resize((max(1, round(cim.width * cs)), max(1, round(cim.height * cs))), Image.LANCZOS)
            canvas.alpha_composite(csm, (int(round(sx - cox * cs)), int(round(gy - coy * cs))))
    return True


def l2_truck_deck(trucks, x, default=2.7):
    try:
        anims = json.load(open(os.path.join(ATLAS_JSON, "l2", "vehicles.json")))["anims"]
    except Exception:
        return default
    for t in trucks:
        if not isinstance(t[0], str) or t[0] not in anims:
            continue
        hs = [y for x0, x1, y in anims[t[0]].get("deck", []) if t[1] + x0 <= x <= t[1] + x1]
        if hs:
            return max(hs)
    return default


def l2_overhang(name, x, roof=2.7, stream=False, every=None):
    try:
        m = json.load(open(JSONPATH))[name]
        u = m.get("underside", {}).get("y", 0.0)
    except Exception:
        u = 0.0
    r = dict(name=name, at=x, base=round(roof + 1.1 - u, 3))
    if stream:
        r.update(stream=True)
    if every:
        r.update(every=every)
    return r


L2_TRUCKS_C = [("truck.3", 465.5), ("truck.1", 476.0), ("truck.4", 486.3)]
L2_TRUCKS_D = [("truck.2", 548.1), ("truck.1", 558.6)]
L2_STILLS = {
    "2A": dict(cam=30.0, cast=[("hero", 23.4, 0.0), ("rifleman", 24.6, "bench0"), ("grenadier", 29.6, "bench1"),
                               ("shield", 34.6, 0.0), ("rusher", 36.4, 0.0)]),
    "2B": dict(cam=252.6, jeep=247.6, cast=[("rifleman", 253.2, "arch"), ("rusher", 256.6, 0.0),
                                            ("shield", 258.9, 0.0)]),
    "2C": dict(cam=472.0, S=146.0, trucks=L2_TRUCKS_C,
               cast=[("hero", 466.0, "deck"), ("rifleman", 472.4, "deck"), ("grenadier", 474.6, "deck")],
               extra=lambda: [l2_overhang("l2_play_overhang_a", 480.0, roof=3.0)]),
    "2D": dict(cam=555.0, S=160.0, gate=0.0, trucks=L2_TRUCKS_D,
               cast=[("hero", 549.4, "deck"), ("rifleman", 556.5, "deck"), ("shield", 560.5, "deck")]),
}


def l2_cast(zone, cast, meta, trucks=()):
    out = []
    for k, x, y in cast:
        if y == "deck":
            y = l2_truck_deck(trucks, x)
        elif y == "arch":
            d = meta.get("l2_play_arch", {}).get("deck")
            y = d[0][2] if d else 0.0
        elif isinstance(y, str) and y.startswith("bench"):
            d = sorted(meta.get("l2_play_bench", {}).get("deck", []), key=lambda t: t[2])
            i = int(y[5:])
            y = d[i][2] if i < len(d) else 2.0 + 1.7 * i
        out.append((k, x, y))
    return out


def l2_mocks(zones=None):
    os.makedirs(L2_PREVIEW, exist_ok=True)
    meta = json.load(open(JSONPATH))
    K = Image.open(os.path.join(ROOT, "concept", "12-canyon-convoy-keyframe.png")).convert("RGB")
    for z in zones or L2_ALL:
        st = L2_STILLS[z]
        cast = l2_cast(z, st.get("cast", []), meta, st.get("trucks", ()))
        views = ["844x390", "390x844"] if z in ("2A", "2B") else ["844x390"]
        for v in views:
            cam = st["cam"]
            jeep = st.get("jeep")
            c2 = cast
            if v == "390x844":
                cam = (jeep if jeep is not None else cast[0][1]) + 0.2 * 9.6
            im = l2_frame(z, v, cam, st.get("S", 0.0), c2, jeep, st.get("trucks", ()), meta=meta, gate=st.get("gate"),
                          extra=st["extra"]() if st.get("extra") else ())
            out = os.path.join(L2_PREVIEW, f"l2_mock_{z}_{v}.png")
            im.save(out)
            print("mock", out)
            if v == "844x390":
                kk = K.resize((round(K.width * 390 / K.height), 390), Image.LANCZOS)
                sbs = Image.new("RGB", (844 + 12 + kk.width, 390), (255, 255, 255))
                sbs.paste(im, (0, 0))
                sbs.paste(kk, (856, 0))
                sbs.save(os.path.join(L2_PREVIEW, f"l2_vs_keyframe_{z}.png"))


def l2_films(which=("chase", "convoy")):
    import subprocess
    meta = json.load(open(JSONPATH))
    ff = "/Users/kevin/.local/bin/ffmpeg"
    for w in which:
        d = os.path.join(L2_PREVIEW, f"frames_{w}")
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        if w == "chase":
            st = L2_FILM_CHASE
            for i in range(90):
                t = i / 30
                cam = st["cam"] + L2_SPEED * t
                jx = cam - st["jeep_dx"]
                cast = [(k, x, y) for k, x, y in l2_cast("2B", st["cast"], meta)]
                im = l2_frame("2B", "844x390", cam, 0.0, cast, jx, (), meta=meta, wheel_a=L2_SPEED * t, subpix=True)
                im.save(os.path.join(d, f"f{i:03d}.png"))
        else:
            st = L2_FILM_CONVOY
            ex = st["extra"]()
            cast = l2_cast(st["zone"], st["cast"], meta, st["trucks"])
            for i in range(90):
                t = i / 30
                im = l2_frame(st["zone"], "844x390", st["cam"], st["S"] + L2_SPEED * t, cast, None, st["trucks"],
                              meta=meta, extra=ex, subpix=True)
                im.save(os.path.join(d, f"f{i:03d}.png"))
        out = os.path.join(L2_PREVIEW, f"l2_film_{w}.mp4")
        subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(d, "f%03d.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", out], check=True)
        print("film", out)


L2_FILM_CHASE = dict(cam=232.0, jeep_dx=5.0, cast=[("rifleman", 253.2, "arch"), ("rusher", 262.0, 0.0)])
L2_FILM_CONVOY = dict(zone="2C", cam=472.0, S=128.0, trucks=L2_TRUCKS_C, cast=L2_STILLS["2C"]["cast"],
                      extra=lambda: [l2_overhang("l2_play_overhang_b", 474.0 + 128.0 + 22.0, roof=3.0, stream=True,
                                                 every=72.0)])


def l2_payload():
    meta = json.load(open(JSONPATH))
    lay = json.load(open(os.path.join(os.path.dirname(JSONPATH), "bg_layout.json")))
    print("level-2 payload per zone:")
    for z in L2_ALL:
        names = sorted({r["name"] for r in lay.get(z, [])} | {r["open"] for r in lay.get(z, []) if r.get("open")})
        names = [n for n in names if n in meta]
        full = sum(os.path.getsize(os.path.join(BGDIR, n + ".webp")) for n in names if os.path.exists(os.path.join(BGDIR, n + ".webp")))
        half = sum(os.path.getsize(os.path.join(BGDIR, n + "@half.webp")) for n in names if os.path.exists(os.path.join(BGDIR, n + "@half.webp")))
        print(f"  {z}: {len(names):2d} pieces  full {full / 1e6:5.2f} MB   @half {half / 1e6:5.2f} MB")
    files = [f for f in os.listdir(BGDIR) if f.endswith(".webp")]
    print(f"  public/assets/bg/l2: {len(files)} files, {sum(os.path.getsize(os.path.join(BGDIR, f)) for f in files) / 1e6:.1f} MB")


def main_l2(todo, only, zones, opts):
    if "bg" in todo:
        pack_bg(only, zones)
    if "place" in todo or "mock" in todo:
        l2_placements()
    if "mock" in todo:
        l2_mocks(zones)
    if "film" in todo:
        l2_films(opts.get("films", "chase,convoy").split(","))
    if "pay" in todo:
        l2_payload()


L3_ZONES = {"3A": (0, 110), "3B": (110, 400), "3C": (400, 470), "3D": (470, 520)}
L3_ALL = ["3A", "3B", "3C", "3D"]
L3_SPEED = 7.6
L3_DROP = 0.9
L3_SEA_TOP = 1.5
L3_SEA_UNITS = 4.4
L3_LANE = 4.8
L3_BLUE = 35.8
SHADE.update({z: [26, 38, 46] for z in L3_ALL})
FAR_TINT.update({z: [52, 70, 96] for z in L3_ALL})
FG_RIM.update({z: [255, 196, 128] for z in L3_ALL})
L3_A, L3_AB = ["3A"], ["3A", "3B"]


def spec_paths_l3():
    m = {}
    for z in "ABCD":
        p = os.path.join(ROOT, "tools", "specs", f"l3_bg_{z}.json")
        if os.path.exists(p):
            for j in json.load(open(p)):
                m[j["name"]] = os.path.join(ROOT, j["out"])
    return m


def l3_cut(im, polys, feather=2.0):
    if not polys:
        return im
    m = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(m)
    for p in polys:
        d.polygon([tuple(v) for v in p], fill=255)
    k = ndimage.gaussian_filter(np.asarray(m).astype(np.float32) / 255, feather)
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    a[..., 3] *= 1 - np.clip(k * 1.5, 0, 1)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def l3_band(im, cfg):
    from gradelib import rgb8_to_lab, lab_to_rgb8
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    H = a.shape[0]
    w = lane_weight(H, cfg["units"], cfg["base"], cfg["band"])[:, None]
    lab = rgb8_to_lab(a[..., :3])
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    solid = a[..., 3] > 128
    band = solid & (w > 0.99)
    if not band.any():
        return im
    med = float(np.median(L[band]))
    s = min(1.0, cfg.get("band_L", 14.0) / max(med, 1.0))
    lo, hi = cfg.get("band_light", (58.0, 76.0))
    light = _ss_np(lo, hi, L) * cfg.get("band_keep", 0.85)
    Ln = L * (s + (1 - s) * light)
    h = np.degrees(np.arctan2(B, A)) % 360
    blue = _ss_np(190.0, 230.0, h) * (1 - _ss_np(320.0, 345.0, h))
    warm = _ss_np(15.0, 30.0, h) * (1 - _ss_np(95.0, 110.0, h)) * (1 - light)
    kc = 1 - blue * (1 - cfg.get("blue_c", 0.5)) * (1 - 0.6 * light) - warm * (1 - cfg.get("warm_c", 0.75))
    kc = kc * (Ln / np.maximum(L, 1e-3)) ** 0.5
    wl = w
    L2 = L + (Ln - L) * wl
    A2 = A + (A * kc - A) * wl
    B2 = B + (B * kc - B) * wl
    a[..., :3] = np.clip(lab_to_rgb8(np.stack([L2, A2, B2], axis=-1)), 0, 255)
    after = L2[band]
    print(f"  {cfg['_name']}: band under {cfg['band']} u: L* median {med:.1f} -> {np.median(after):.1f} "
          f"(p90 {np.percentile(after, 90):.1f}); lamps kept")
    return Image.fromarray(a.astype(np.uint8))


def l3_rows_crop(a, rows, top_u, bottom_u, drop, ppu):
    k = a.shape[0] / 1280.0
    walk, water = rows["walk"] * k, rows["water"] * k
    ppu_s = (water - walk) / drop
    y0, y1 = int(round(walk - top_u * ppu_s)), int(round(walk + bottom_u * ppu_s))
    idx = np.clip(np.arange(y0, y1), 0, a.shape[0] - 1)
    crop = a[idx]
    R = int(round((top_u + bottom_u) * ppu))
    xk = ppu_s / (rows["xppu"] * k) if rows.get("xppu") else 1.0
    W = int(round(crop.shape[1] * R / crop.shape[0] * xk))
    ch = crop.shape[2]
    im = Image.fromarray(np.clip(crop, 0, 255).astype(np.uint8), "RGBA" if ch == 4 else "RGB")
    return np.asarray(im.resize((W, R), Image.LANCZOS)).astype(np.float32), ppu_s / k


def l3_hull_extend(a, from_row, n):
    out = a.copy()
    band = ndimage.zoom(a[from_row - n:from_row], (4, 1, 1), order=1)
    if a.shape[2] == 4:
        band[..., 3] = a[from_row - 1, :, 3][None, :]
    r, flip = from_row, True
    while r < a.shape[0]:
        piece = band[::-1] if flip else band
        m = min(len(piece), a.shape[0] - r)
        out[r:r + m] = piece[:m]
        r += m
        flip = not flip
    out[from_row:, :, :3] *= np.linspace(1.0, 0.82, a.shape[0] - from_row)[:, None, None]
    return out


def l3_join_loop(arrs, ov):
    strip = arrs[0]
    for b in arrs[1:]:
        strip = np.concatenate([strip[:, :-ov], l2_join(strip[:, -ov:], b[:, :ov]), b[:, ov:]], axis=1)
    loop = np.concatenate([l2_join(strip[:, -ov:], strip[:, :ov]), strip[:, ov:-ov]], axis=1)
    return loop[:, :loop.shape[1] - loop.shape[1] % 2]


def l3_strip(cfg):
    name, kind = cfg["_name"], cfg["strip3"]
    zone, layer = zone_of(cfg), cfg["layer"]
    ppu, drop, top_u = cfg.get("ppu", 128), cfg["drop"], cfg["top_u"]
    bottom = cfg.get("bottom", drop + L3_SHIP_SPARE)
    srcs = cfg.get("loop") or [cfg.get("src", name)]
    arrs = []
    for n in srcs:
        base_n = n.split(":")[0]
        im = load_rgba(base_n)
        if im is None:
            return None
        im = im if NOGRADE else _grade(im if kind in ("bow",) else im.convert("RGB"), "bg", zone, layer, name)
        if cfg.get("hole"):
            im = l3_cut(im.convert("RGBA"), [cfg["hole"]], feather=1.0)
        a = np.asarray(im).astype(np.float32)
        if n.endswith(":flip"):
            a = a[:, ::-1]
        rows = L3_QUAY_ROWS.get(base_n) or cfg.get("rows") or L3_HULL_ROWS.get(base_n)
        c, ppu_s = l3_rows_crop(a, rows, top_u, bottom, drop, ppu)
        if kind in ("hull", "bow"):
            c = l3_hull_extend(c, int(round((top_u + 0.84) * ppu)), int(round(0.09 * ppu)))
        arrs.append(c)
        cfg["_ppu_s"], cfg["_src_w"] = ppu_s, a.shape[1]
    ov = int(round(0.6 * ppu))
    b = l3_join_loop(arrs, ov) if len(arrs) > 1 else arrs[0]
    Hh, Wd = b.shape[:2]
    ys = (np.arange(Hh) + 0.5) / ppu
    t_top = np.clip(ys / 0.05, 0, 1)
    al = np.repeat((t_top * t_top * (3 - 2 * t_top))[:, None], Wd, axis=1)
    if kind == "quay":
        t_bot = np.clip((ys[-1] - ys) / 0.22, 0, 1)
        al = al * (t_bot * t_bot * (3 - 2 * t_bot))[:, None]
    if b.shape[2] == 4:
        al = al * b[..., 3] / 255
    if kind == "end":
        sx = Wd / cfg["_src_w"]
        cx = cfg["corner_px"] * sx
        wpx = L3_END_U * ppu
        x0, x1 = (cx - wpx, cx + 2) if cfg["end"] == "l" else (cx - 2, cx + wpx)
        x0, x1 = int(max(0, round(x0))), int(min(Wd, round(x1)))
        b, al = b[:, x0:x1], al[:, x0:x1]
        xs = np.arange(b.shape[1], dtype=np.float32)
        F = 0.5 * ppu
        r = np.clip((xs if cfg["end"] == "l" else (b.shape[1] - 1 - xs)) / F, 0, 1)
        al = al * (r * r * (3 - 2 * r))[None, :]
        cpx = (cx - x0)
        cfg["corner"] = round(float((cpx - b.shape[1] / 2) / ppu), 3)
        cfg["note"] = (f"a quay END: the quay {'comes from the left and ends' if cfg['end'] == 'l' else 'begins and runs right'}"
                       f" at its finished corner, `corner` units from the piece's centre; lay two ends `slot` apart with "
                       f"l3_sea_slot between; the strip's runs stop at least 0.6 inside the piece")
    if kind == "bow":
        xs = np.arange(Wd, dtype=np.float32)
        r = np.clip(xs / (0.5 * ppu), 0, 1)
        al = al * (r * r * (3 - 2 * r))[None, :]
        wy = int(round(top_u * ppu))
        rowsel = al[max(0, wy - int(0.5 * ppu)):wy + int(0.5 * ppu)] > 0.5
        colany = np.nonzero(rowsel.any(axis=0))[0]
        tip = int(colany[-1]) + 1 if len(colany) else Wd
        cfg["bow"] = round(float((tip - Wd / 2) / ppu), 3)
        tops = np.nonzero((al > 0.5).any(axis=1))[0]
        cfg["head"] = round(float(top_u - tops[0] / ppu), 3) if len(tops) else None
        cfg["note"] = ("the bow: the hull strip ends in the stem; `bow` = x of the stem's front at the deck (units from the "
                       "piece's centre), `head` = the top of the bow rail over the walk line. Lay it over the end of the "
                       "l3_deck run (its left 0.5 units fade over the strip)")
    cfg["units"] = round(Hh / ppu, 3)
    cfg["base"] = round(-bottom, 3)
    rgb = b[..., :3]
    print(f"  {name}: {b.shape[1]}x{Hh}, {cfg['units']} units from {cfg['base']}, {b.shape[1] / ppu:.2f} units wide"
          + (f", corner {cfg['corner']}" if cfg.get("corner") is not None else ""))
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), al[..., None] * 255], axis=2).astype(np.uint8))


def l3_sky_tone(im, cfg):
    from gradelib import rgb8_to_lab, lab_to_rgb8
    if not (cfg.get("rows_L") or cfg.get("lift") or cfg.get("dawn")):
        return im
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    lab = rgb8_to_lab(a)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    H = a.shape[0]
    fy = (np.arange(H) + 0.5) / H
    Ln, kc = L.copy(), np.ones_like(L)
    if cfg.get("rows_L"):
        f0, f1, tgt = cfg["rows_L"]
        fe = 0.1
        w = np.clip(np.minimum((fy - (f0 - fe)) / fe, ((f1 + fe) - fy) / fe), 0, 1)
        w = (w * w * (3 - 2 * w))[:, None]
        sel = (fy >= f0) & (fy <= f1)
        med = float(np.median(L[sel]))
        s = tgt / max(med, 1.0)
        Ln = L * (1 + (s - 1) * w)
        h = np.degrees(np.arctan2(B, A)) % 360
        blue = _ss_np(190.0, 230.0, h) * (1 - _ss_np(330.0, 350.0, h))
        kc = 1 - blue * (1 - cfg.get("rows_c", 0.6)) * w
        print(f"  {cfg['_name']}: rows {f0}..{f1}: L* median {med:.1f} -> {np.median(Ln[sel]):.1f}")
    if cfg.get("lift"):
        l0, l1, amt = cfg["lift"]
        Ln = Ln + amt * _ss_np(l0, l1, Ln)
    if cfg.get("dawn"):
        kc = kc * 0.82
    out = lab_to_rgb8(np.stack([Ln, A * kc, B * kc], axis=-1))
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def l3_foot_fade(im, cfg):
    a = np.asarray(im).astype(np.float32)
    H = a.shape[0]
    n = max(1, int(round(cfg["foot_fade"] / cfg["units"] * H)))
    r = np.clip((H - 1 - np.arange(H)) / n, 0, 1)
    a[..., 3] *= (r * r * (3 - 2 * r))[:, None]
    return Image.fromarray(a.astype(np.uint8))


_l3sea = {}


def l3_sea_parts():
    if "parts" in _l3sea:
        return _l3sea["parts"]
    cfg = dict(BG["l3_sea"], _name="l3_sea", loop=["l3_sea", "l3_sea:flip"], layer="ground")
    cfg["units"] = cfg["src_units"] = L3_SEA_UNITS
    im = l2_loop(cfg)
    if im is None:
        return {}
    im = im if NOGRADE else _grade(im, "bg", "3B", "ground", "l3_sea")
    ppu = BG["l3_sea"].get("ppu", 110)
    s = ppu * L3_SEA_UNITS / im.height
    im = resize_wrap(im, s, opaque=True)
    a = np.asarray(im).astype(np.float32)
    line = int(round(L3_SEA_TOP / L3_SEA_UNITS * a.shape[0]))
    soft = np.clip((np.arange(line) + 0.5) / 3.0, 0, 1)[:, None]

    def rgba(rgb, al):
        return Image.fromarray(np.clip(np.concatenate([rgb, al[..., None] * 255], axis=2), 0, 255).astype(np.uint8))

    parts = {"l3_sea_back": rgba(a[:line], np.ones(a[:line].shape[:2], np.float32) * soft),
             "l3_sea": rgba(a[line:], np.ones(a[line:].shape[:2], np.float32))}
    ns = int(round(L3_SLOT_U / L3_SEA_UNITS * a.shape[0]))
    ss = np.clip((np.arange(ns) + 0.5) / (0.12 * ppu), 0, 1)[:, None]
    parts["l3_sea_slot"] = rgba(a[line - ns:line], np.ones((ns, a.shape[1]), np.float32) * ss * ss * (3 - 2 * ss))
    BG["l3_sea_slot"].update(units=round(ns / a.shape[0] * L3_SEA_UNITS, 3), base=-L3_DROP)
    hb, hf = parts["l3_sea_back"].height, parts["l3_sea"].height
    BG["l3_sea_back"].update(units=round(hb / a.shape[0] * L3_SEA_UNITS, 3), base=0.0)
    BG["l3_sea"].update(units=round(hf / a.shape[0] * L3_SEA_UNITS, 3),
                        base=round(-hf / a.shape[0] * L3_SEA_UNITS, 3))
    print(f"  sea: {im.width}x{im.height}, {im.width / ppu:.1f} units a loop; back {hb} rows, front {hf} rows")
    _l3sea["parts"] = parts
    return parts


_CRANE_BEAM = [[(768, 258), (1268, 462), (1262, 478), (952, 616), (950, 506), (870, 452), (722, 405), (726, 358),
                (764, 342)]]
_FR_BEAMS = [[(788, 138), (802, 186), (778, 196), (772, 322), (722, 538), (270, 538), (270, 360), (700, 120)]]
BG_L3 = {
    "l3_sky":        Z(L3_ALL, "sky", 0.0, 13.0, 0.0, band=99.0, band_L=14.0, blue_c=0.45, band_light=(40.0, 66.0)),
    "l3_clouds":     Z(L3_ALL, "clouds", 0.04, 3.2, 3.0, "repeat", loop=["l3_clouds", "l3_clouds:flip"], max_side=4096,
                       band=99.0, band_L=13.0, blue_c=0.45, band_light=(42.0, 68.0)),
    "l3_sea":        Z(L3_ALL, "ground", 1.0, 2.9, -2.9, "repeat", sea3="front", ppu=110, max_side=8192),
    "l3_sea_back":   Z(L3_ALL, "ground", 1.0, 1.5, 0.0, "repeat", sea3="back", ppu=110, max_side=8192),
    "l3_far_harbour": Z(L3_AB, "far", 0.12, 1.6, 0.0, "repeat", loop=["l3_far_harbour", "l3_far_harbour:flip"],
                        far=0.0, max_side=8192),
    "l3_mid_docks":  Z(L3_A, "mid", 0.45, 5.2, -0.05, "repeat", loop=["l3_mid_docks"], band=L3_LANE, band_L=12.0,
                       max_side=8192, ppu=104),
}
L3_FREEBOARD = 1.0
L3_SHIP_SPARE = 1.25
L3_TILT = 5.0
L3_BACK_LINE = -0.3
L3_SLOT_U = 0.9
L3_END_U = 2.0
L3_QUAY_ROWS = {"l3_quay": dict(top=320, walk=410, water=1066), "l3_quay_b": dict(top=320, walk=410, water=1066)}
L3_SKIES = ["3A", "3C", "3D"]
L3_HULL_ROWS = {"l3_deck": dict(walk=384, water=1040), "l3_bow": dict(walk=470, water=1016, xppu=629)}
BG_L3.update({
    "l3_sky":        Z(L3_SKIES, "sky", 0.0, 13.0, 0.0, band=99.0, band_L=16.0, blue_c=0.5, band_light=(36.0, 62.0),
                       lift=(30.0, 62.0, 14.0)),
    "l3_sky_cell":   Z(["3B"], "sky", 0.0, 13.0, 0.0, src="l3_sky", band=99.0, band_L=13.0, blue_c=0.45,
                       band_light=(40.0, 66.0)),
    "l3_sky_flight": Z(["3B"], "sky", 0.0, 13.0, 0.0, rows_L=(0.40, 0.82, 27.0), rows_c=0.55, lift=(34.0, 60.0, 8.0)),
    "l3_sky_dawn":   Z(["3D"], "sky", 0.0, 13.0, 0.0, dawn=True),
    "l3_mid_docks":  Z(L3_A, "mid", 0.45, 5.2, -0.05, "repeat", loop=["l3_mid_docks", "l3_mid_docks_b"], band=L3_LANE,
                       band_L=12.0, max_side=8192, ppu=104),
    "l3_quay":       Z(L3_AB, "ground", 1.0, 1.36, -1.2, "repeat", strip3="quay",
                       loop=["l3_quay", "l3_quay_b", "l3_quay:flip", "l3_quay_b:flip"], top_u=0.16, bottom=1.2, ppu=128,
                       max_side=8192, drop=L3_DROP),
    "l3_quay_end_l": Z(L3_AB, "ground", 1.0, 1.36, -1.2, "none", strip3="end", src="l3_quay_ends", end="l",
                       rows=dict(top=320, walk=410, water=1066), top_u=0.16, bottom=1.2, ppu=128, drop=L3_DROP,
                       corner_px=1671, hole=[(1671, 0), (3840, 0), (3840, 1280), (1671, 1280), (1671, 905), (1699, 905),
                                             (1699, 668), (1671, 668)]),
    "l3_quay_end_r": Z(L3_AB, "ground", 1.0, 1.36, -1.2, "none", strip3="end", src="l3_quay_ends", end="r",
                       rows=dict(top=320, walk=410, water=1066), top_u=0.16, bottom=1.2, ppu=128, drop=L3_DROP,
                       corner_px=2317, hole=[(0, 0), (2317, 0), (2317, 1280), (0, 1280)]),
    "l3_sea_slot":   Z(L3_AB, "ground", 1.0, L3_SLOT_U, -L3_DROP, "repeat", sea3="slot", ppu=110, max_side=8192),
    "l3_crane":      Z(L3_AB, "play", 1.0, 5.6, -0.05, band=L3_LANE, band_L=13.0, measure3="crane",
                       crane=dict(deck=(545, 1128, 864), tip=(1900, 168), hook=(1903, 380))),
    "l3_crane_b":    Z(L3_AB, "play", 1.0, 5.6, -0.05, band=L3_LANE, band_L=13.0, measure3="crane",
                       crane=dict(deck=(747, 1230, 1050), tip=(2030, 440), hook=(1839, 652)),
                       decks_px=[(122, 1527, 1092)]),
    "l3_freighter":  Z(["3B"], "play", 1.0, 3.1, -0.3, wunits=9.5, band=6.0, band_L=15.0, measure3="ship",
                       mast_x=[779, 2443]),
    "l3_freighter_b": Z(["3B"], "play", 1.0, 3.1, -0.3, wunits=9.5, band=6.0, band_L=15.0, measure3="ship",
                        mast_x=[455, 3072],
                        cut=[[(325, 214), (416, 214), (416, 248), (325, 248)], [(494, 214), (568, 214), (568, 248), (494, 248)],
                             [(2938, 261), (3041, 261), (3041, 297), (2938, 297)],
                             [(3104, 261), (3192, 261), (3192, 297), (3104, 297)]]),
    "l3_breakwater": Z(["3B"], "mid", 0.55, 2.6, 0.35, foot_fade=0.4, band=99.0, band_L=20.0, blue_c=0.6,
                       band_light=(50.0, 75.0)),
    "l3_warship":    Z(["3B"], "play", 1.0, 8.2, -0.42, measure3="warship", insert=(210, 470),
                       rows=dict(deck=1046, water=1200), band=3.4, band_L=16.0,
                       cut=[[(2800, 25), (2886, 25), (2886, 60), (2800, 60)], [(2947, 25), (3035, 25), (3035, 60), (2947, 60)]],
                       pts=dict(after_deck=(60, 815, 1046), jib_tip=(487, 742), jib_under=[(540, 782), (700, 815), (860, 860)],
                                stern=(28, 1100))),
    "l3_deck":       Z(["3C", "3D"], "ground", 1.0, 2.6, -2.3, "repeat", strip3="hull", loop=["l3_deck", "l3_deck:flip"],
                       top_u=0.26, ppu=128, max_side=8192, drop=L3_FREEBOARD),
    "l3_midships":   Z(["3C", "3D"], "near", 1.0, 7.2, 0.2, "repeat", loop=["l3_midships", "l3_midships:flip"],
                       band=L3_LANE, band_L=13.0, max_side=8192, ppu=112, rail3=True),
    "l3_bridge":     Z(["3D"], "near", 1.0, 8.0, 0.2, band=4.0, band_L=14.0, ppu=112, measure3="top",
                       cut=[[(1255, 55), (1458, 55), (1458, 128), (1255, 128)], [(1614, 55), (1812, 55), (1812, 128), (1614, 128)]]),
    "l3_bow":        Z(["3D"], "ground", 1.0, 3.6, -2.3, "none", strip3="bow", top_u=0.6, ppu=128, drop=L3_FREEBOARD),
})
for _i in range(6):
    BG_L3[f"l3_fg_{_i + 1}"] = Z(["3A", "3C", "3D"], "fg", 1.35, 1.6, -1.6, sheet=("l3_fg_kit", _i), sheet_ppu=330.0,
                                 fg=True)


def l3_measure(im, cfg):
    a = np.asarray(im)[..., 3] > 128
    H, W = a.shape
    ppu = H / cfg["units"]

    def ux(c):
        return round(float((c - W / 2) / ppu), 3)

    def uy(r):
        return round(float(cfg["base"] + cfg["units"] * (1 - r / H)), 3)
    cols = a.any(axis=0)
    if cfg["measure3"] == "crane":
        foot = int(np.nonzero(a.any(axis=1))[0][-1])
        r = foot - int(0.15 * ppu)
        edges = np.nonzero(np.diff(a[r].astype(np.int8)))[0]
        mid = W // 2
        li = [e for e in edges if e < mid * 0.95]
        runs = [(edges[i] + 1, edges[i + 1] + 1) for i in range(len(edges) - 1) if not a[r, edges[i] + 1]]
        g0, g1 = max(runs, key=lambda t: t[1] - t[0])
        cx = (g0 + g1) // 2
        col = a[:foot, cx]
        under = int(np.nonzero(col)[0][-1]) if col.any() else 0
        sx, sy = cfg["_src_scale"], cfg["_src_off"]
        def src(x, y):
            return (x - sy[0]) * sx, (y - sy[1]) * sx
        d0, d1, dy = cfg["crane"]["deck"]
        x0, y = src(d0, dy)
        x1, _ = src(d1, dy)
        tx, ty = src(*cfg["crane"]["tip"])
        hx, hy = src(*cfg["crane"]["hook"])
        jx0, jx1 = int(x1 + 0.1 * ppu), int(hx - 0.25 * ppu)
        bottoms = []
        filled = ndimage.binary_fill_holes(a)
        for c in range(jx0, jx1, max(1, int(0.25 * ppu))):
            col = filled[:, c]
            if not col.any():
                continue
            y0 = int(np.argmax(col))
            gap = np.nonzero(~col[y0:])[0]
            bottoms.append([ux(c), uy(y0 + (int(gap[0]) if len(gap) else 0))])
        cfg["portal"] = {"x0": ux(g0), "x1": ux(g1), "underside": uy(under + 1), "foot": uy(foot + 1)}
        cfg["deck"] = [[ux(x0), ux(x1), uy(y)]]
        for a0, a1, ay in cfg.get("decks_px", []):
            p0, py_ = src(a0, ay)
            p1, _ = src(a1, ay)
            cfg["deck"].append([ux(p0), ux(p1), uy(py_)])
        cfg["jib"] = {"tip": [ux(tx), uy(ty)], "hook": [ux(hx), uy(hy)], "underside": bottoms[::2] + ([bottoms[-1]] if (len(bottoms) - 1) % 2 else [])}
        cfg["note"] = ("a play landmark: walk between the legs (portal x0..x1 at the foot, its girder's underside); the cab "
                       "deck is where the sniper stands; jib.tip is the highest metal (the pulley's top: lightning); "
                       "loads hang from jib.hook; jib.underside: points along the jib's lower edge")
        print(f"  measure {cfg['_name']}: portal {cfg['portal']} deck {cfg['deck']} jib tip {cfg['jib']['tip']} "
              f"hook {cfg['jib']['hook']}")
    elif cfg["measure3"] == "ship":
        top = np.where(cols, a.argmax(axis=0), H)
        sx, so = cfg["_src_scale"], cfg["_src_off"]
        masts = []
        for mx in cfg["mast_x"]:
            c = int(round((mx - so[0]) * sx))
            r = int(0.25 * ppu)
            seg = top[max(0, c - r):c + r]
            cc = max(0, c - r) + int(np.argmin(seg))
            masts.append([ux(cc), uy(int(seg.min()))])
        mid = top[int(W * 0.25):int(W * 0.6)]
        cfg["masts"] = masts
        cfg["hull"] = {"x0": ux(int(np.nonzero(cols)[0][0])), "x1": ux(int(np.nonzero(cols)[0][-1]) + 1),
                       "deck": uy(int(np.percentile(mid, 85)))}
        cfg["note"] = ("a play landmark on the sea (base under the waterline 0; the sea front covers its foot): `masts` are "
                       "the two mast tops (plain caps; the view's mooring cables run between them, left to right); "
                       "hull.deck is the main deck's rail line")
        print(f"  measure {cfg['_name']}: masts {masts} hull {cfg['hull']}")
    elif cfg["measure3"] == "warship":
        sx, so = cfg["_src_scale"], cfg["_src_off"]
        ins = cfg.get("insert")

        def P(x, y):
            if ins and x >= ins[1]:
                x += cfg["_ins_shift"]
            return (x - so[0]) * sx, (y - so[1]) * sx
        pt = cfg["pts"]
        ax0, ay = P(pt["after_deck"][0], pt["after_deck"][2])
        ax1, _ = P(pt["after_deck"][1], pt["after_deck"][2])
        tx, ty = P(*pt["jib_tip"])
        und = [P(*q) for q in pt["jib_under"]]
        stx, _ = P(*pt["stern"])
        top = np.where(cols, a.argmax(axis=0), H)
        hi = int(np.argmin(top))
        cfg["after_deck"] = [ux(ax0), ux(ax1), uy(ay)]
        cfg["crane_jib"] = {"tip": [ux(tx), uy(ty)], "underside": [[ux(x), uy(y)] for x, y in und]}
        cfg["stern"] = ux(stx)
        cfg["bow"] = ux(int(np.nonzero(cols)[0][-1]) + 1)
        cfg["mast"] = [ux(hi), uy(int(top[hi]))]
        cfg["note"] = ("the warship side-on (3B's last landmark: rides in and stops, `arrive` in the layout). x from the "
                       "piece's centre, y from the waterline. after_deck [x0, x1, y]: where the plane puts down (EMPTY "
                       "steel, 1.0 over the water, as the 3C deck); crane_jib: the deck crane the plane wedges under "
                       "(tip, underside points); stern and bow: the hull's ends; mast: the highest point")
        print(f"  measure {cfg['_name']}: after deck {cfg['after_deck']} jib {cfg['crane_jib']} stern {cfg['stern']} "
              f"bow {cfg['bow']} mast {cfg['mast']}")
    elif cfg["measure3"] == "top":
        top = np.where(cols, a.argmax(axis=0), H)
        hi = int(np.argmin(top))
        cs = np.nonzero(cols)[0]
        cfg["tops"] = {"x0": ux(int(cs[0])), "x1": ux(int(cs[-1]) + 1), "top": [ux(hi), uy(int(top[hi]))]}
        print(f"  measure {cfg['_name']}: {cfg['tops']}")


def l3_rail(im, cfg):
    a = np.asarray(im)[..., 3] > 128
    H = a.shape[0]
    top = np.where(a.any(axis=0), a.argmax(axis=0), H)
    hy = cfg["base"] + cfg["units"] * (1 - top / H)
    low = hy[(hy > 0.25) & (hy < 1.8)]
    if not len(low):
        return
    hist, edges = np.histogram(low, bins=np.arange(0.25, 1.81, 0.02))
    r = float(edges[np.argmax(hist)] + 0.01)
    cfg["rail"] = round(r, 3)
    cfg["rail_gaps"] = f"{100 * np.mean(hy < r + 0.15):.0f}% of the loop's width"
    print(f"  {cfg['_name']}: rail top {cfg['rail']} over the walk line, {cfg['rail_gaps']}")


def l3_insert(im, x0, x1):
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    ov = 24
    left, mid, right = a[:, :x1], a[:, x0:x1], a[:, x1:]
    s1 = np.concatenate([left[:, :-ov], l2_join(left[:, -ov:], mid[:, :ov]), mid[:, ov:]], axis=1)
    s2 = np.concatenate([s1, right], axis=1)
    print(f"  {im.size[0]} px -> {s2.shape[1]} px (columns {x0}..{x1} again)")
    return Image.fromarray(np.clip(s2, 0, 255).astype(np.uint8)), x1 - x0 - ov


def l3_prep(im, cfg):
    im = l3_cut(im, cfg.get("cut"))
    if cfg.get("insert"):
        im, cfg["_ins_shift"] = l3_insert(im, *cfg["insert"])
    im = clean_cutout(im)
    bb = bbox(np.asarray(im), 8)
    if bb and cfg.get("measure3"):
        x0, y0, x1, y1 = bb
        im = im.crop((max(0, x0 - 2), max(0, y0 - 2), min(im.width, x1 + 2), y1))
        cfg["_src_off"] = (max(0, x0 - 2), max(0, y0 - 2))
        cfg["_src_h"] = im.height
        if cfg.get("rows") and cfg["measure3"] == "warship":
            ppu_s = (cfg["rows"]["water"] - cfg["rows"]["deck"]) / L3_FREEBOARD
            cfg["units"] = round(im.height / ppu_s, 3)
            cfg["base"] = round(-(y1 - cfg["rows"]["water"]) / ppu_s, 3)
    return im


def set_level3():
    global BG, PATHS, BGDIR, JSONPATH, FILE_PREFIX, LEVEL
    LEVEL = 3
    BG = BG_L3
    PATHS = spec_paths_l3()
    BGDIR = os.path.join(OUT, "bg", "l3")
    JSONPATH = os.path.join(DATA, "l3", "bg.json")
    FILE_PREFIX = "bg/l3/"
    os.makedirs(BGDIR, exist_ok=True)
    os.makedirs(os.path.dirname(JSONPATH), exist_ok=True)


L3_DOC = (
    "Level 3 (STORM HARBOUR) background layout, stage 2. Rows per zone as level 2's (name, at, p, flip, stream, x0/x1 "
    "runs phased at x0 and fading over 1.5 units unless `hard`, arrive, state); `base` on a row overrides the piece's "
    "base (units over the walk line; in 3B over the waterline). THE SEA is a `water` pair as the river's: l3_sea "
    "(front, kind water) and l3_sea_back (kind water_back); the row's `waterline`: 3A -0.9 (the quay's face drops 0.9 "
    "to it; the front runs under the WHOLE quay), 3B 0 (the flight: the sea at the walk line's height), 3C/3D -1.0 "
    "(the warship's freeboard); `back_line` (3C/3D -0.3): the back is laid with its foot there, so its far horizon "
    "stands 1.2 over the deck. Sea and sky never tilt. In 3A the back is NOT drawn whole: the quay's SLOTS show it, as "
    "l3_sea_slot (kind water_slot: the back's bottom 0.9 rows, soft-topped) laid in runs at base -0.9, drawn after the "
    "front and before the quay strip. QUAY ENDS l3_quay_end_l / _r: bg.json `corner` is the finished corner (units "
    "from the piece's centre); a slot is two ends with l3_sea_slot between; the strip's runs (hard) stop 0.6 inside "
    "each end, whose far 0.5 fades over the strip. `slots` lists 3A's slots corner to corner; the quay's last corner "
    "is `quay_end` (the float-plane moors beyond it). 3B STREAMS at 7.6 u/s: rows marked `stream` run at camX + S; "
    "the pier (`pier`: corners and height) is the quay strip and two ends raised 0.9 (row `base`), and its cranes "
    "stand on it (row `base`). A SKY row with `cross` {x0, x1, fade} (3B l3_sky_cell, the storm cell) is drawn over "
    "the zone's sky with alpha 1 while camX + S is inside [x0, x1], easing to 0 over `fade` units either side. "
    "`state: 'dawn'` (3D l3_sky_dawn): hidden until the boss dies, then cross-faded in over l3_sky in about 3 s, the "
    "clouds fading to 0.3 with it. `cables` (3B): mooring cables between two freighters' mast tops, from/to [x, y] in "
    "camX + S units and units over the waterline, `sag` units at mid-span; a dark line about 0.05 thick. The warship "
    "(`arrive`) rides in with the stream and rests centred `dx` right of the camera centre when the stream stops; its "
    "after deck then spans that centre + bg.json after_deck[0..1] at after_deck[2] over the water. `ship: true` "
    "(3C/3D): the piece belongs to the warship and TILTS with the deck (+-5 degrees; the mocks pivot on the walk line "
    "at the camera centre; kit on the deck tilts with it, the cast stands upright on it). Every ship piece carries 0.5 "
    "units of spare art at its ends and 1.25 under the waterline. `turret`: the boss's spot on the foredeck and what "
    "is painted behind it.")
L3_SLOTS = [(44.0, 2.6), (76.0, 3.2)]
L3_QUAY_END = 106.0
L3_END_IN = 0.6
L3_PIER = (168.0, 232.0)
L3_PIER_Y = 0.4
L3_CLOUDS_3B = 4.8
L3_FAR_BASE = {"3A": 0.3, "3B": L3_SEA_TOP - 0.4}
L3_CRANES = {"3A": [("l3_crane", 33.0, False), ("l3_crane_b", 59.0, False), ("l3_crane", 91.0, True)],
             "3B": [("l3_crane", 177.0, False), ("l3_crane_b", 194.0, False), ("l3_crane", 211.0, True),
                    ("l3_crane_b", 225.0, True)]}
L3_SHIPS = [("l3_freighter", 126.0, False), ("l3_freighter_b", 140.0, False), ("l3_freighter_b", 322.0, True),
            ("l3_freighter", 338.0, True)]
L3_BREAKWATER = 152.0
L3_HARBOUR_END = 185.0
L3_CELL = dict(x0=230.0, x1=300.0, fade=8.0)
L3_ARRIVE = dict(run=40.0, dx=9.0)
L3_STREAM_END = 400.0
L3_BOW_STEM = 519.6
L3_BRIDGE_AT = 509.0
L3_TURRET = (500.0, 507.0, 3.2)
L3_FG = {"3A": [("l3_fg_4", 25.6, False), ("l3_fg_1", 38.6, False), ("l3_fg_2", 50.0, False), ("l3_fg_6", 64.0, True),
                ("l3_fg_3", 84.0, False), ("l3_fg_5", 99.0, False)],
         "3C": [("l3_fg_1", 409.0, False), ("l3_fg_6", 428.0, True), ("l3_fg_2", 447.0, False), ("l3_fg_5", 463.0, False)],
         "3D": [("l3_fg_6", 476.0, False), ("l3_fg_1", 489.0, True)]}


def l3_halfw(m):
    return m["w"] / m["h"] * m["units"] / 2


def l3_tilew(m):
    return m["w"] / m["h"] * m["units"]


def l3_quay_rows(zone, meta, x0, segs, base=None, stream=False):
    el, er = meta.get("l3_quay_end_l"), meta.get("l3_quay_end_r")
    ex = {"zones": [zone]}
    if base is not None:
        ex["base"] = base
    if stream:
        ex["stream"] = True
    runs, ends = [], []
    for s0, s1 in segs:
        a = x0 if s0 is None else s0 - er["corner"] + l3_halfw(er) - L3_END_IN
        b = s1 - el["corner"] - l3_halfw(el) + L3_END_IN
        runs.append(dict({"name": "l3_quay", "at": 0, "x0": round(a, 3), "x1": round(b, 3), "hard": True}, **ex))
        if s0 is not None:
            ends.append(dict({"name": "l3_quay_end_r", "at": round(s0 - er["corner"], 3)}, **ex))
        ends.append(dict({"name": "l3_quay_end_l", "at": round(s1 - el["corner"], 3)}, **ex))
    return runs + ends


def l3_cables(meta):
    out = []
    for (n0, a0, f0), (n1, a1, f1) in zip(L3_SHIPS[0::2], L3_SHIPS[1::2]):
        m0 = [[a0 + (-x if f0 else x), y] for x, y in meta[n0]["masts"]]
        m1 = [[a1 + (-x if f1 else x), y] for x, y in meta[n1]["masts"]]
        p, q = max(m0), min(m1)
        out.append({"zone": "3B", "stream": True, "from": [round(p[0], 3), p[1]], "to": [round(q[0], 3), q[1]],
                    "sag": round(0.045 * (q[0] - p[0]), 2)})
    return out


def l3_place_rows(zone, meta):
    rows = []
    Z = [zone]
    if zone == "3A":
        rows += [{"name": "l3_sky", "at": 0, "zones": Z}, {"name": "l3_clouds", "at": 0, "zones": Z},
                 {"name": "l3_far_harbour", "at": 0, "base": L3_FAR_BASE["3A"], "zones": Z},
                 {"name": "l3_mid_docks", "at": 0, "zones": Z}]
        rows += [dict({"name": n, "at": a, "zones": Z}, **({"flip": True} if f else {})) for n, a, f in L3_CRANES["3A"]]
        rows.append({"name": "l3_sea", "at": 0, "waterline": -L3_DROP, "zones": Z})
        corners = [(c - w / 2, c + w / 2) for c, w in L3_SLOTS]
        for xl, xr in corners:
            rows.append({"name": "l3_sea_slot", "at": 0, "x0": round(xl - 0.3, 3), "x1": round(xr + 0.3, 3), "hard": True,
                         "zones": Z})
        rows.append({"name": "l3_sea_slot", "at": 0, "x0": L3_QUAY_END - 0.3, "x1": 125.0, "hard": True, "zones": Z})
        segs, s0 = [], None
        for xl, xr in corners:
            segs.append((s0, xl))
            s0 = xr
        segs.append((s0, L3_QUAY_END))
        rows += l3_quay_rows(zone, meta, -10.0, segs)
    elif zone == "3B":
        S = {"stream": True}
        rows += [{"name": "l3_sky_flight", "at": 0, "stream": False, "zones": Z},
                 {"name": "l3_sky_cell", "at": 0, "stream": False, "cross": dict(L3_CELL), "zones": Z},
                 dict({"name": "l3_clouds", "at": 0, "base": L3_CLOUDS_3B, "zones": Z}, **S),
                 dict({"name": "l3_far_harbour", "at": 0, "x0": -400.0, "x1": L3_HARBOUR_END, "base": L3_FAR_BASE["3B"],
                       "zones": Z}, **S),
                 dict({"name": "l3_breakwater", "at": L3_BREAKWATER, "zones": Z}, **S)]
        rows += [dict({"name": n, "at": a, "zones": Z}, **S, **({"flip": True} if f else {})) for n, a, f in L3_SHIPS]
        cb = round(meta["l3_crane"]["base"] + L3_PIER_Y, 3)
        rows += [dict({"name": n, "at": a, "base": cb, "zones": Z}, **S, **({"flip": True} if f else {}))
                 for n, a, f in L3_CRANES["3B"]]
        rows += l3_quay_rows(zone, meta, 0.0, [L3_PIER], base=round(meta["l3_quay"]["base"] + L3_PIER_Y, 3), stream=True)
        rows.append({"name": "l3_warship", "at": 0, "arrive": dict(L3_ARRIVE), "zones": Z})
        rows.append(dict({"name": "l3_sea", "at": 0, "waterline": 0.0, "zones": Z}, **S))
    else:
        SH = {"ship": True}
        rows += [{"name": "l3_sky", "at": 0, "zones": Z}]
        if zone == "3D":
            rows.append({"name": "l3_sky_dawn", "at": 0, "state": "dawn", "zones": Z})
        rows += [{"name": "l3_clouds", "at": 0, "zones": Z},
                 {"name": "l3_sea", "at": 0, "waterline": -L3_FREEBOARD, "back_line": L3_BACK_LINE, "zones": Z}]
        if zone == "3C":
            rows += [dict({"name": "l3_midships", "at": 0, "zones": Z}, **SH),
                     dict({"name": "l3_deck", "at": 0, "zones": Z}, **SH)]
        else:
            bow = meta["l3_bow"]
            bow_at = round(L3_BOW_STEM - bow["bow"], 3)
            tm, td = l3_tilew(meta["l3_midships"]), l3_tilew(meta["l3_deck"])
            rows += [dict({"name": "l3_midships", "at": 0, "x0": round(np.floor(380 / tm) * tm, 3),
                           "x1": round(L3_BRIDGE_AT - 3.5, 3), "hard": True, "zones": Z}, **SH),
                     dict({"name": "l3_bridge", "at": L3_BRIDGE_AT, "zones": Z}, **SH),
                     dict({"name": "l3_deck", "at": 0, "x0": round(np.floor(380 / td) * td, 3),
                           "x1": round(bow_at - l3_halfw(bow) + L3_END_IN, 3), "hard": True, "zones": Z}, **SH),
                     dict({"name": "l3_bow", "at": bow_at, "zones": Z}, **SH)]
    for n, a, f in L3_FG.get(zone, []):
        r = {"name": n, "at": a, "zones": Z}
        if f:
            r["flip"] = True
        if zone in ("3C", "3D"):
            r["ship"] = True
        rows.append(r)
    return [r for r in rows if r["name"] in meta]


_l3lay = {}


def l3_placements():
    meta = json.load(open(JSONPATH))
    lay = {"_doc": L3_DOC, "version": 2, "level": 3, "stage": 2,
           "zones": {z: {"x0": a, "x1": b} for z, (a, b) in L3_ZONES.items()},
           "stream": {"zones": ["3B"], "speed": L3_SPEED, "end": L3_STREAM_END},
           "slots": [[round(c - w / 2, 3), round(c + w / 2, 3)] for c, w in L3_SLOTS], "quay_end": L3_QUAY_END,
           "pier": {"x0": L3_PIER[0], "x1": L3_PIER[1], "y": L3_PIER_Y},
           "cables": l3_cables(meta),
           "turret": {"x0": L3_TURRET[0], "x1": L3_TURRET[1], "behind": l3_turret_behind(meta)}}
    lay.update({z: l3_place_rows(z, meta) for z in L3_ALL})
    lp = os.path.join(os.path.dirname(JSONPATH), "bg_layout.json")
    json.dump(lay, open(lp, "w"), indent=1)
    _l3lay["lay"] = lay
    print("level-3 layout:", lp)
    return lay


def l3_turret_behind(meta):
    b = meta.get("l3_bridge")
    if not b:
        return ""
    x0 = L3_BRIDGE_AT + b["tops"]["x0"]
    return (f"{L3_TURRET[0]:g} to {x0:.1f}: the midships run's last stretch (deckhouse wall, rail and vents, 1 to 4 "
            f"units high, stopping hard at {L3_BRIDGE_AT - 3.5:g} behind the bridge); {x0:.1f} to {L3_TURRET[1]:g}: the "
            f"bridge front's left end (the lower deckhouse wall with a side floodlight, its rail at about 3, the wheelhouse "
            f"windows lit above 4); the bridge rises to {L3_BRIDGE_AT + b['tops']['top'][0]:.1f}, {b['tops']['top'][1]} "
            f"(its mast cap) over the turret's right half; sky and storm over the left")


def l3_layout():
    if "lay" not in _l3lay:
        p = os.path.join(os.path.dirname(JSONPATH), "bg_layout.json")
        _l3lay["lay"] = json.load(open(p)) if os.path.exists(p) else l3_placements()
    return _l3lay["lay"]


L3_PREVIEW = os.path.join(PREVIEW, "l3")
L3_BACKDROP = {"3A": (0x0c, 0x18, 0x20), "3B": (0x0a, 0x16, 0x1e), "3C": (0x0c, 0x18, 0x20), "3D": (0x0c, 0x18, 0x20)}
L3_ORDER = ["clouds", "horizon", "far"]
LOOK3 = os.path.join(DATA, "l3", "look.json")


def l3_look(zone):
    try:
        d = json.load(open(LOOK3))
        return d.get("zones", d)[zone]
    except Exception:
        return {}


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def l3_blue(im):
    from gradelib import rgb8_to_lab, lab_to_rgb8
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    lab = rgb8_to_lab(a[..., :3])
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    C = np.hypot(A, B)
    h = np.degrees(np.arctan2(B, A)) % 360
    kit = _ss_np(215.0, 240.0, h) * (1 - _ss_np(300.0, 320.0, h)) * _ss_np(3.0, 7.0, C) * _ss_np(14.0, 24.0, L)
    kit *= 1 - _ss_np(26.0, 34.0, C)
    Ln = L * 0.78
    tgt = np.array([6.77, -37.33]) / np.hypot(6.77, -37.33)
    Cn = 40.0 * _ss_np(8.0, 36.0, Ln) * (1 - 0.45 * _ss_np(45.0, 80.0, Ln))
    lab2 = np.stack([L + (Ln - L) * kit, A + (tgt[0] * Cn - A) * kit, B + (tgt[1] * Cn - B) * kit], axis=-1)
    a[..., :3] = np.clip(lab_to_rgb8(lab2), 0, 255)
    return Image.fromarray(a.astype(np.uint8))


L3_POSES = {"hero": ("hero", "hero.run", 2, False, False), "hero_jump": ("hero", "hero.jump", 3, False, False),
            "rifleman": ("enemies", "rifleman.shoot", 3, True, True),
            "jetpack": ("cast2", "jetpack.hover", 1, True, True),
            "diver": ("l3/cast", "diver.aim", 1, True, False)}


def l3_cast_im(kind, ppu, rim, rim_a, amb=None):
    g, key, fi, flip, blue = L3_POSES[kind]
    fr = atlas_frame(g, key, fi)
    if not fr:
        return None
    im, ox, oy, pm = fr
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        ox = im.width - ox
    if blue:
        im = l3_blue(im)
    sc = ppu / pm
    im = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    if amb:
        col, k = amb
        a[..., :3] = a[..., :3] * (1 - k) + a[..., :3] * (np.array(col, np.float32) / 255) * k
    pad = 6
    al = np.pad(a[..., 3] / 255, pad)
    rgb = np.pad(a[..., :3], ((pad, pad), (pad, pad), (0, 0)))
    c1 = ndimage.grey_dilation(al, size=(3, 3))
    c2 = ndimage.grey_dilation(al, footprint=ndimage.generate_binary_structure(2, 1), size=(6, 6)) * 0.85
    c2 = np.maximum(c1, c2)
    ink = np.array([30, 22, 48], np.float32)
    rimc = np.array(rim, np.float32)
    ua = c1 * 0.8 + c2 * (1 - c1) * rim_a
    urgb = (ink * (c1 * 0.8)[..., None] + rimc * (c2 * (1 - c1) * rim_a)[..., None]) / np.maximum(ua, 1e-4)[..., None]
    out_a = al + ua * (1 - al)
    out_rgb = (rgb * al[..., None] + urgb * (ua * (1 - al))[..., None]) / np.maximum(out_a, 1e-4)[..., None]
    out = Image.fromarray(np.concatenate([np.clip(out_rgb, 0, 255), out_a[..., None] * 255], axis=2).astype(np.uint8))
    return out, (ox * sc + pad), (oy * sc + pad)


def l3_kit_im(key, ppu, fi=0, flip=False):
    g = "l3/vehicles" if key.startswith("plane") else "l3/hazards"
    k = ("l3kit", key, ppu, fi, flip)
    if k not in _cache:
        fr = atlas_frame(g, key, fi)
        if not fr:
            _cache[k] = None
        else:
            im, ox, oy, pm = fr
            if flip:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
                ox = im.width - ox
            sc = ppu / pm
            _cache[k] = (im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.LANCZOS),
                         ox * sc, oy * sc)
    return _cache[k]


def l3_frame(zone, view, cam, S=0.0, cast=(), meta=None, kit=(), plane=None, flak=(), pool=None, flash=None,
             tilt=0.0, dawn=0.0, turret=None, warship_at=None, rows=None):
    meta = meta or json.load(open(JSONPATH))
    rows = rows or l3_layout()[zone]
    H = 390 if view == "844x390" else 844
    W, viewH, g0, ppu = L2_VIEW[view]
    portrait = H > W
    gy = g0
    cx = W / 2
    look = l3_look(zone)
    canvas = Image.new("RGBA", (W, viewH), (20, 30, 40, 255))
    fog = {k: (_hex(v["color"]), v.get("k", 0.0)) for k, v in look.get("fog", {}).items()}
    world = cam + S
    PX, PY = int(2.5 * ppu), int(2.0 * ppu)
    th = np.radians(tilt)

    def tinted(im, lay):
        if lay not in fog or im is None:
            return im
        c, k = fog[lay]
        a = np.asarray(im).astype(np.float32)
        a[..., :3] = a[..., :3] * (1 - k) + a[..., :3] * np.array(c, np.float32) / 255 * k
        return Image.fromarray(a.astype(np.uint8))

    def faded(im, k):
        if k >= 0.999:
            return im
        a = np.asarray(im).copy()
        a[..., 3] = (a[..., 3].astype(np.float32) * max(0.0, k)).astype(np.uint8)
        return Image.fromarray(a)

    def draw_row(r, tgt=None, ox=0, oy=0, alpha=1.0):
        tgt = canvas if tgt is None else tgt
        m = meta.get(r["name"])
        if not m or alpha <= 0.001:
            return
        p = r.get("p", m["parallax"])
        cc = cam + (S if r.get("stream") else 0.0)
        lay = m["layer"]
        if lay == "sky":
            bottom = max(g0 + 30, viewH + 6)
            hpx = max(bottom + 10, 13 * ppu, W * m["h"] / m["w"])
            im = faded(l2_scaled(r["name"], meta, hpx / m["units"]), alpha)
            tgt.alpha_composite(im, (int((W - im.width) / 2), int(round(bottom - im.height))))
            return
        base = r.get("base", m["base"])
        if m.get("kind") == "water":
            base = r.get("waterline", 0.0) - m["units"]
        elif m.get("kind") == "water_back":
            base = r.get("back_line", r.get("waterline", 0.0))
        top = gy + oy - (base + m["units"]) * ppu
        im = tinted(l2_scaled(r["name"], meta, ppu, bool(r.get("flip"))), lay)
        if im is None:
            return
        im = faded(im, alpha)
        TW = tgt.width
        if "x0" in r:
            runL = cx + ox + (r["x0"] - cc) * p * ppu
            runR = cx + ox + (r["x1"] - cc) * p * ppu
            if runR < 0 or runL > TW:
                return
            lay_im = Image.new("RGBA", tgt.size, (0, 0, 0, 0))
            i = max(0, int(np.floor((-im.width - runL) / im.width)))
            while runL + i * im.width < min(runR, TW):
                lay_im.alpha_composite(im, (int(round(runL + i * im.width)), int(round(top))))
                i += 1
            a = np.asarray(lay_im).copy()
            xs = np.arange(TW, dtype=np.float32)
            if r.get("hard"):
                ramp = ((xs >= runL) & (xs < runR)).astype(np.float32)
            else:
                F = min(1.5 * ppu, (runR - runL) / 3)
                ramp = np.clip(np.minimum(xs - runL, runR - xs) / max(1.0, F), 0, 1)
            a[..., 3] = (a[..., 3] * ramp[None, :]).astype(np.uint8)
            tgt.alpha_composite(Image.fromarray(a))
            return
        if m["tile"] in ("repeat", "mirror"):
            step = im.width
            originX = cx + ox - (cc - r.get("at", 0.0)) * p * ppu
            for i in range(int(np.floor(-originX / step)), int(np.floor(-originX / step)) + int(TW / step) + 2):
                tgt.alpha_composite(im, (int(round(originX + i * step)), int(round(top))))
            return
        at = r["at"]
        if r.get("arrive"):
            if warship_at is None:
                return
            at, cc = warship_at, cam + S
        x = cx + ox + (at - cc) * p * ppu - im.width / 2
        if -im.width < x < TW:
            tgt.alpha_composite(im, (int(round(x)), int(round(top))))

    def sky_alpha(r):
        if r.get("cross"):
            c = r["cross"]
            d = max(c["x0"] - world, world - c["x1"], 0.0)
            return float(np.clip(1 - d / max(c["fade"], 1e-3), 0, 1))
        if r.get("state") == "dawn":
            return dawn
        return 1.0

    def foot(x, y):
        dx, dy = (x - cam) * ppu, -y * ppu
        return cx + dx * np.cos(th) + dy * np.sin(th), gy - dx * np.sin(th) + dy * np.cos(th)

    def put_kit(tgt, ox, oy):
        for key, x, y in kit:
            r = l3_kit_im(key, ppu)
            if not r:
                continue
            im, ax, ay = r
            tgt.alpha_composite(im, (int(round(cx + ox + (x - cam) * ppu - ax)), int(round(gy + oy - y * ppu - ay))))
        if turret:
            x0, x1, h = turret
            d = ImageDraw.Draw(tgt)
            d.rectangle([cx + ox + (x0 - cam) * ppu, gy + oy - h * ppu, cx + ox + (x1 - cam) * ppu, gy + oy],
                        fill=(118, 118, 124, 255), outline=(52, 52, 58, 255), width=2)

    def ship_layer():
        return Image.new("RGBA", (W + 2 * PX, viewH + 2 * PY), (0, 0, 0, 0))

    def lay_ship(im):
        if tilt:
            im = im.rotate(tilt, resample=Image.BICUBIC, center=(cx + PX, gy + PY))
        canvas.alpha_composite(im.crop((PX, PY, PX + W, PY + viewH)))

    by = lambda lay: [r for r in rows if meta.get(r["name"], {}).get("layer") == lay]
    for r in by("sky"):
        draw_row(r, alpha=sky_alpha(r))
    bd_top = g0 + 0.25 * ppu
    if bd_top < viewH:
        bd = look.get("backdrop")
        ImageDraw.Draw(canvas).rectangle([0, bd_top, W, viewH], fill=(_hex(bd) if bd else L3_BACKDROP[zone]) + (255,))
    for lay in L3_ORDER:
        for r in by(lay):
            draw_row(r, alpha=(1 - 0.7 * dawn) if lay == "clouds" else 1.0)
    water = [r for r in rows if meta.get(r["name"], {}).get("kind") == "water"]
    if zone != "3A":
        for r in water:
            back = meta[r["name"]].get("back")
            if back:
                draw_row(dict(r, name=back))
    ship = zone in ("3C", "3D")
    if ship:
        sl = ship_layer()
        for lay in ("mid", "near", "play", "ground"):
            for r in by(lay):
                if r.get("ship") and not meta[r["name"]].get("kind"):
                    draw_row(r, sl, PX, PY)
        put_kit(sl, PX, PY)
        lay_ship(sl)
    else:
        for lay in ("mid", "near", "play"):
            for r in by(lay):
                draw_row(r)
        if zone == "3A":
            for r in water:
                draw_row(r)
            for r in rows:
                if meta.get(r["name"], {}).get("kind") == "water_slot":
                    draw_row(r)
        for r in by("ground"):
            if not meta[r["name"]].get("kind"):
                draw_row(r)
        dr = ImageDraw.Draw(canvas)
        for c in l3_layout().get("cables", []) if zone == "3B" else []:
            (x0, y0), (x1, y1), sag = c["from"], c["to"], c["sag"]
            ts = np.linspace(0, 1, 40)
            pts = [(cx + (x0 + (x1 - x0) * t - world) * ppu, gy - (y0 + (y1 - y0) * t - sag * 4 * t * (1 - t)) * ppu)
                   for t in ts]
            dr.line(pts, fill=(26, 24, 30, 255), width=max(2, int(round(0.05 * ppu))))
        put_kit(canvas, 0, 0)
    if plane:
        x, y = plane
        r = l3_kit_im("plane.body", ppu)
        if r:
            im, ax, ay = r
            canvas.alpha_composite(im, (int(round(cx + (x - cam) * ppu - ax)), int(round(gy - y * ppu - ay))))
    for x, y, fi in flak:
        r = l3_kit_im("fx.flak", ppu, fi)
        if r:
            im, ax, ay = r
            canvas.alpha_composite(im, (int(round(cx + (x - cam) * ppu - ax)), int(round(gy - y * ppu - ay))))
    rim = _hex(look.get("rim", {}).get("color", "#fff1d6"))
    rim_a = min(0.6, look.get("rim", {}).get("alpha", 0.35) * 1.4)
    amb = look.get("ambient")
    amb = (_hex(amb["color"]), amb.get("k", 0.0)) if amb else None
    shadow = look.get("shadow", {})
    for kind, x, y in cast:
        r = l3_cast_im(kind, ppu, rim, rim_a, amb)
        if not r:
            continue
        im, ox, oy = r
        sxp, fy = foot(x, y) if ship else (cx + (x - cam) * ppu, gy - y * ppu)
        if zone != "3B" and y >= 0 and kind != "hero_jump":
            sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse([sxp - 0.38 * ppu, fy - 0.07 * ppu, sxp + 0.38 * ppu, fy + 0.07 * ppu],
                                       fill=_hex(shadow.get("color", "#0a0e18")) + (int(255 * shadow.get("alpha", 0.5)),))
            canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2)))
        canvas.alpha_composite(im, (int(round(sxp - ox)), int(round(fy - oy))))
    if zone != "3A":
        for r in water:
            draw_row(r)
    if ship:
        sl = ship_layer()
        for r in by("fg"):
            draw_row(r, sl, PX, PY)
        lay_ship(sl)
    else:
        for r in by("fg"):
            draw_row(r)
    out = np.asarray(canvas.convert("RGB")).astype(np.float32)
    if pool:
        px, py, rad, k = pool
        sx, sy = cx + (px - cam) * ppu, gy - py * ppu
        yy, xx = np.mgrid[0:viewH, 0:W].astype(np.float32)
        d2 = ((xx - sx) / (rad * ppu)) ** 2 + ((yy - sy) / (rad * 0.75 * ppu)) ** 2
        f = np.exp(-d2 * 1.4)[..., None] * k
        warm = np.array([255, 170, 84], np.float32)
        out = out * (1 + 1.6 * f * warm / 255) + warm * f * 0.06
        gl = np.exp(-(((xx - sx) / (rad * 1.1 * ppu)) ** 2) * 1.4 - ((yy - gy - 0.05 * ppu) / (0.1 * ppu)) ** 2)
        out = out + warm * (gl[..., None] * k * 0.35)
    if flash:
        c, k = flash
        out = out * (1 - k) + np.array(c, np.float32) * k
    canvas = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if portrait:
        full = Image.new("RGB", (W, H), (24, 26, 34))
        full.paste(canvas, (0, 0))
        deck = os.path.join(UI_DIR, "deck_panel.webp")
        if os.path.exists(deck):
            dp = Image.open(deck).convert("RGBA")
            s2 = (H - viewH) / dp.height
            dp = dp.resize((max(1, round(dp.width * s2)), H - viewH), Image.LANCZOS)
            for x in range(0, W, dp.width):
                full.paste(dp, (x, viewH), dp)
        canvas = full
    return canvas


L3_POOL_K = 0.55
_A_KIT = [("l3.plate", 23.3, 0.0), ("l3.plank", 27.0, 0.0), ("l3.plate", 30.0, 0.0), ("l3.container.a", 36.4, 0.0)]
L3_STILLS = {
    "a": dict(zone="3A", cam=31.0, focus=28.8, cast=[("hero", 28.8, 0.0), ("rifleman", 36.7, 1.66)], kit=_A_KIT,
              pool=(29.0, 2.2, 3.0, L3_POOL_K)),
    "b": dict(zone="3A", cam=31.0, focus=28.8, cast=[("hero", 28.8, 0.0), ("rifleman", 36.7, 1.66)], kit=_A_KIT),
    "slot": dict(zone="3A", cam=76.3, focus=75.6, cast=[("hero_jump", 75.3, 1.5), ("diver", 76.9, -0.9)],
                 kit=[("l3.plate", 70.6, 0.0), ("l3.plank", 77.8, 0.0), ("l3.plate", 80.8, 0.0)]),
    "f150": dict(zone="3B", cam=150.0, focus=147.5, plane=(147.5, 2.6), flak=[(153.5, 4.4, 4), (143.0, 4.9, 5)]),
    "f200": dict(zone="3B", cam=206.0, focus=208.3, plane=(208.3, 1.9), flak=[(201.5, 3.4, 4)]),
    "f265": dict(zone="3B", cam=265.0, focus=264.0, plane=(264.0, 3.0), flak=[(268.5, 1.4, 4), (258.5, 4.7, 5)]),
    "f330": dict(zone="3B", cam=331.0, focus=330.0, plane=(330.0, 4.3)),
    "f395": dict(zone="3B", cam=L3_STREAM_END, focus=L3_STREAM_END - 0.4, plane=(L3_STREAM_END - 0.4, 2.5),
                 warship=True),
    "deck": dict(zone="3C", cam=435.0, focus=433.0, cast=[("hero", 433.0, 0.0), ("rifleman", 438.8, 0.0)],
                 kit=[("l3.plate", 427.6, 0.0), ("l3.plank", 431.3, 0.0), ("l3.locker", 436.0, 0.0),
                      ("l3.plate", 437.4, 0.0)]),
    "turret": dict(zone="3D", cam=502.0, focus=496.3, cast=[("hero", 496.3, 0.0)], turret=L3_TURRET,
                   kit=[("l3.plank", 494.6, 0.0), ("l3.plate", 490.9, 0.0)], pcam=499.6),
    "bow": dict(zone="3D", cam=512.45, focus=509.0, cast=[("hero", 509.0, 0.0)], turret=L3_TURRET,
                kit=[("l3.plate", 508.0, 0.0)]),
}
L3_STILLS["d"] = dict(L3_STILLS["a"], flash=((236, 240, 255), 0.6))
L3_STILLS["deck_up5"] = dict(L3_STILLS["deck"], tilt=5.0)
L3_STILLS["deck_down5"] = dict(L3_STILLS["deck"], tilt=-5.0)
L3_STILLS["turret_dawn"] = dict(L3_STILLS["turret"], dawn=1.0)
L3_STILLS["f265_flash"] = dict(L3_STILLS["f265"], flash=((236, 240, 255), 0.6))


def l3_lab(arr):
    from gradelib import rgb8_to_lab
    return rgb8_to_lab(np.asarray(arr)[..., :3])


def l3_band_stats(im, st, view, cam):
    W, viewH, g0, ppu = L2_VIEW[view]
    a = np.asarray(im)[:viewH]
    y0, y1 = (max(0, g0 - 5.2 * ppu), g0 - 0.6 * ppu) if st["zone"] == "3B" else (g0 - 2.6 * ppu, g0)
    cxp = W / 2 + (st["focus"] - cam) * ppu
    x0, x1 = int(max(0, cxp - 3.5 * ppu)), int(min(W, cxp + 3.5 * ppu))
    return l3_lab(a[int(y0):int(y1), x0:x1]).reshape(-1, 3)


def l3_still(key, st, view, meta, warship_at=None):
    cam = st["cam"]
    if view == "390x844":
        cam = st.get("pcam", st["focus"] + 0.2 * 9.6)
    wat = (cam + L3_ARRIVE["dx"]) if st.get("warship") else None
    kw = dict(cast=st.get("cast", ()), meta=meta, kit=st.get("kit", ()), plane=st.get("plane"), flak=st.get("flak", ()),
              pool=st.get("pool"), flash=st.get("flash"), tilt=st.get("tilt", 0.0), dawn=st.get("dawn", 0.0),
              turret=st.get("turret"), warship_at=wat)
    im = l3_frame(st["zone"], view, cam, **kw)
    bare = l3_frame(st["zone"], view, cam, **dict(kw, cast=(), kit=(), plane=None, flak=(), turret=None))
    return im, bare, cam


def l3_mocks(only=None):
    os.makedirs(L3_PREVIEW, exist_ok=True)
    meta = json.load(open(JSONPATH))
    K = Image.open(os.path.join(ROOT, "concept", "13-storm-harbour-keyframe.png")).convert("RGB")
    kl = l3_lab(np.asarray(K.resize((640, 360), Image.LANCZOS)))[..., 0]
    ha = np.asarray(atlas_frame("hero", "hero.run", 2)[0])
    hl = l3_lab(ha[ha[..., 3] > 200][None])[0]
    hC = np.hypot(hl[:, 1], hl[:, 2])
    hh = np.degrees(np.arctan2(hl[:, 2], hl[:, 1])) % 360
    hero_L = float(hl[(hC > 25) & (hh > 20) & (hh < 100), 0].mean())
    font = _font(15)
    vp = os.path.join(L3_PREVIEW, "l3_values.txt")
    old = {}
    if os.path.exists(vp):
        for ln in open(vp):
            if ln.strip():
                old[ln.split(":")[0]] = ln.rstrip("\n")
    for key, st in L3_STILLS.items():
        if only and key not in only:
            continue
        for view in ("844x390", "390x844"):
            im, bare, cam = l3_still(key, st, view, meta)
            out = os.path.join(L3_PREVIEW, f"l3_mock_{key}_{view}.png")
            im.save(out)
            band = l3_band_stats(bare, st, view, cam)
            vl = l3_lab(np.asarray(im)[:L2_VIEW[view][1]])[..., 0]
            bL = band[:, 0]
            bC = np.hypot(band[:, 1], band[:, 2])
            txt = (f"{key} {view}: frame L* sd {vl.std():.1f} p10 {np.percentile(vl, 10):.1f} p90 {np.percentile(vl, 90):.1f}"
                   f" | band behind cast L* {np.median(bL):.1f} (p10 {np.percentile(bL, 10):.1f} p90 {np.percentile(bL, 90):.1f})"
                   f" C* {np.median(bC):.1f}: {L3_BLUE - np.median(bL):+.1f} under the blue, "
                   f"{hero_L - np.median(bL):+.1f} under her mustard/coral")
            old[f"{key} {view}"] = txt
            print(" ", txt)
            if view == "844x390":
                kk = K.resize((round(K.width * 390 / K.height), 390), Image.LANCZOS)
                sbs = Image.new("RGB", (844 + 12 + kk.width, 390 + 58), (255, 255, 255))
                sbs.paste(im, (0, 0))
                sbs.paste(kk, (856, 0))
                d = ImageDraw.Draw(sbs)
                d.text((6, 394), txt, fill=(0, 0, 0), font=font)
                d.text((6, 414), f"keyframe 13: L* sd {kl.std():.1f} p10 {np.percentile(kl, 10):.1f} p90 "
                       f"{np.percentile(kl, 90):.1f}   (the army's blue L* {L3_BLUE}, her mustard/coral L* {hero_L:.1f})",
                       fill=(0, 0, 0), font=font)
                sbs.save(os.path.join(L3_PREVIEW, f"l3_vs_keyframe_{key}.png"))
    open(vp, "w").write("\n".join(old[k] for k in sorted(old)) + "\n")


def l3_films(which=("flight", "arrival")):
    import subprocess
    meta = json.load(open(JSONPATH))
    ff = "/Users/kevin/.local/bin/ffmpeg"
    for w in which:
        d = os.path.join(L3_PREVIEW, f"frames_{w}")
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        n = 180 if w == "flight" else 240
        for i in range(n):
            t = i / 30
            flash = None
            if w == "flight":
                cam = 196.0 + L3_SPEED * t
                px, py = cam - 2.2 + 1.2 * np.sin(t * 0.9), 2.8 + 1.9 * np.sin(t * 1.3)
                for tf in (4.1, 5.2):
                    if tf <= t < tf + 0.12:
                        flash = ((236, 240, 255), 0.55 * (1 - (t - tf) / 0.12))
                wat = None
            else:
                D, T = 28.0, 2 * 28.0 / L3_SPEED
                tt = min(t, T)
                cam = L3_STREAM_END - D + L3_SPEED * tt - L3_SPEED * tt * tt / (2 * T)
                k = min(1.0, t / T)
                px = cam - 2.6 + 2.2 * k
                py = 3.6 + 0.6 * np.sin(t * 1.1) * (1 - k) - 1.1 * k
                wat = L3_STREAM_END + L3_ARRIVE["dx"]
            im = l3_frame("3B", "844x390", cam, meta=meta, plane=(px, py), flash=flash, warship_at=wat)
            im.save(os.path.join(d, f"f{i:03d}.png"))
        out = os.path.join(L3_PREVIEW, f"l3_film_{w}.mp4")
        subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(d, "f%03d.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", out], check=True)
        print("film", out)


def l3_contract():
    meta = json.load(open(JSONPATH))
    lay = l3_layout()
    L = []

    def wx(at, x, flip):
        return round(at + (-x if flip else x), 3)

    for z in ("3A", "3B"):
        for r in lay[z]:
            m = meta[r["name"]]
            if r["name"] not in ("l3_crane", "l3_crane_b"):
                continue
            f, at, dy = bool(r.get("flip")), r["at"], round(r.get("base", m["base"]) - m["base"], 3)
            po = m["portal"]
            xs = sorted([wx(at, po["x0"], f), wx(at, po["x1"], f)])
            decks = [[*sorted([wx(at, a, f), wx(at, b, f)]), round(y + dy, 3)] for a, b, y in m["deck"]]
            j = m["jib"]
            L.append(f"{z} {r['name']}{' (flipped)' if f else ''} at {at}{' on the pier, +' + str(dy) if dy else ''}: "
                     f"portal x {xs[0]}..{xs[1]} under {round(po['underside'] + dy, 3)}; cab decks {decks}; jib tip "
                     f"[{wx(at, j['tip'][0], f)}, {round(j['tip'][1] + dy, 3)}], hook [{wx(at, j['hook'][0], f)}, "
                     f"{round(j['hook'][1] + dy, 3)}], underside {[[wx(at, a, f), round(b + dy, 3)] for a, b in j['underside']]}")
    for r in lay["3B"]:
        m = meta[r["name"]]
        if "masts" in m:
            f, at = bool(r.get("flip")), r["at"]
            L.append(f"3B {r['name']}{' (flipped)' if f else ''} at {at}: mast tops "
                     f"{sorted([[wx(at, x, f), y] for x, y in m['masts']])}; hull x {sorted([wx(at, m['hull']['x0'], f), wx(at, m['hull']['x1'], f)])}, "
                     f"main deck {m['hull']['deck']} over the waterline")
    for c in lay.get("cables", []):
        L.append(f"3B cable from {c['from']} to {c['to']}, sag {c['sag']} (lowest {round(min(c['from'][1], c['to'][1]) - c['sag'], 2)} at mid-span)")
    w = meta["l3_warship"]
    at = L3_STREAM_END + L3_ARRIVE["dx"]
    L.append(f"3B l3_warship at rest (stream end {L3_STREAM_END}, dx {L3_ARRIVE['dx']}: centred at {at}): after deck "
             f"x {wx(at, w['after_deck'][0], False)}..{wx(at, w['after_deck'][1], False)} at y {w['after_deck'][2]} "
             f"({round(w['after_deck'][1] - w['after_deck'][0], 2)} long); deck crane jib tip "
             f"[{wx(at, w['crane_jib']['tip'][0], False)}, {w['crane_jib']['tip'][1]}], underside "
             f"{[[wx(at, a, False), b] for a, b in w['crane_jib']['underside']]}; stern {wx(at, w['stern'], False)}, bow "
             f"{wx(at, w['bow'], False)}; mast top [{wx(at, w['mast'][0], False)}, {w['mast'][1]}]")
    ms = meta.get("l3_midships", {})
    L.append(f"3C/3D l3_deck: the walk line is the deck (y 0); the hull drops {L3_FREEBOARD} to the waterline; the deck's "
             f"far band shows {meta['l3_deck']['units'] + meta['l3_deck']['base']:.2f} over the walk line; loop "
             f"{l3_tilew(meta['l3_deck']):.2f} wide")
    if ms.get("rail") is not None:
        L.append(f"3C/3D l3_midships: the far rail's top at {ms['rail']} over the walk line where no deckhouse stands "
                 f"({ms.get('rail_gaps', '')}); deckhouses to about {round(ms['units'] + ms['base'], 2)}; loop "
                 f"{l3_tilew(ms):.2f} wide")
    for r in lay["3D"]:
        m = meta[r["name"]]
        if r["name"] == "l3_bridge":
            t = m["tops"]
            L.append(f"3D l3_bridge at {r['at']}: x {r['at'] + t['x0']:.2f}..{r['at'] + t['x1']:.2f}, highest point "
                     f"[{r['at'] + t['top'][0]:.2f}, {t['top'][1]}] (the mast's cap)")
        if r["name"] == "l3_bow":
            L.append(f"3D l3_bow at {r['at']}: the stem's front at the deck x {r['at'] + m['bow']:.2f}; the bow rail's "
                     f"top {m['head']} over the walk line; the deck run stops hard under it at "
                     f"{[q for q in lay['3D'] if q['name'] == 'l3_deck'][0]['x1']}")
    L.append(f"3D turret spot {L3_TURRET[0]:g}..{L3_TURRET[1]:g}: behind it {lay['turret']['behind']}")
    p = os.path.join(L3_PREVIEW, "l3_contract.txt")
    open(p, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def l3_payload():
    meta = json.load(open(JSONPATH))
    files = [f for f in os.listdir(BGDIR) if f.endswith(".webp")]
    print(f"  public/assets/bg/l3: {len(files)} files, {sum(os.path.getsize(os.path.join(BGDIR, f)) for f in files) / 1e6:.1f} MB"
          f" ({len(meta)} pieces)")


def main_l3(todo, only, zones, opts):
    if "bg" in todo:
        pack_bg(only, zones)
    if "place" in todo or "mock" in todo or "film" in todo or "contract" in todo:
        l3_placements()
    if "contract" in todo:
        l3_contract()
    if "mock" in todo:
        l3_mocks(set(opts["stills"].split(",")) if "stills" in opts else None)
    if "film" in todo:
        l3_films(tuple(opts["films"].split(",")) if "films" in opts else ("flight", "arrival"))
    if "pay" in todo:
        l3_payload()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in sys.argv[1:] if a.startswith("--"))
    zones = opts["zone"].split(",") if "zone" in opts else None
    only = set(opts["only"].split(",")) if "only" in opts else None
    global BGDIR, JSONPATH, FAST, NOGRADE
    if opts.get("level", "1") == "3":
        FAST = "fast" in opts
        NOGRADE = "nograde" in opts
        set_level3()
        return main_l3(args or ["bg", "place", "mock", "pay"], only, zones, opts)
    if opts.get("level", "1") == "2":
        FAST = "fast" in opts
        NOGRADE = "nograde" in opts
        set_level(2)
        return main_l2(args or ["bg", "place", "mock", "pay"], only, zones, opts)
    todo = args or ["bg", "mock", "strip", "kit", "check", "pay"]
    if "out" in opts:
        BGDIR = os.path.join(opts["out"], "bg")
        JSONPATH = os.path.join(opts["out"], "bg.json")
        os.makedirs(BGDIR, exist_ok=True)
    FAST = "fast" in opts
    NOGRADE = "nograde" in opts
    if "bg" in todo:
        pack_bg(only, zones)
    if "place" in todo or "mock" in todo or "strip" in todo:
        apply_play()
    if "mock" in todo:
        make_mocks(zones)
    if "place" in todo or "mock" in todo:
        placements()
    if "strip" in todo:
        strip_all()
    if "film" in todo:
        os.makedirs(SCRATCH, exist_ok=True)
        film(zones)
    if "kit" in todo:
        kit_sheet()
    if "check" in todo:
        ground_mirror_check()
        lane_report()
    if "pay" in todo:
        payload()


if __name__ == "__main__":
    main()
