#!/usr/bin/env python3
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from packlib import Sheet, bbox, bleed, cut, gif_frames, resize_rgba

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art-src")
OUT = os.path.join(ROOT, "public", "assets")
DATA = os.path.join(ROOT, "src", "data")
PREVIEW = os.path.join(SRC, "preview")


def spec_paths():
    m = {}
    for fn in ("env_bg", "env_fx", "env_props", "env_ui"):
        p = os.path.join(ROOT, "tools", "specs", fn + ".json")
        if os.path.exists(p):
            for j in json.load(open(p)):
                m[j["name"]] = os.path.join(ROOT, j["out"])
    return m


PATHS = spec_paths()


def load_rgba(name):
    p = PATHS.get(name)
    if not p or not os.path.exists(p):
        return None
    return Image.open(p).convert("RGBA")


HORIZON = 2.6
GROUND_UNITS = 3.5
HAZE = np.array([246, 206, 178], np.float32)
FAR_HAZE = np.array([172, 166, 212], np.float32)
INDIGO = np.array([24, 18, 40], np.float32)

BG = {
    "sky":            dict(layer="sky", par=0.0, units=13.0, base=0.0, tile="none"),
    "clouds_a":       dict(layer="clouds", par=0.03, units=4.6, base=2.3, tile="mirror"),
    "clouds_b":       dict(layer="clouds", par=0.03, units=3.2, base=6.2, tile="mirror"),
    "sea":            dict(layer="horizon", par=0.06, units=3.2, base=HORIZON - 3.2, tile="mirror"),
    "sun":            dict(layer="horizon", par=0.06, units=3.0, base=None, tile="none"),
    "far_wrecks_a":   dict(layer="far", par=0.14, units=1.2, base=HORIZON - 0.05, tile="none", far=0.3),
    "far_wrecks_b":   dict(layer="far", par=0.16, units=1.4, base=HORIZON - 0.06, tile="none", far=0.3),
    "far_cranes":     dict(layer="far", par=0.2, units=3.0, base=HORIZON - 0.12, tile="none", far=0.3),
    "mid_hull_ribs":  dict(layer="mid", par=0.45, units=10.5, base=0.35, tile="none", mid=0.10),
    "mid_hull_bow":   dict(layer="mid", par=0.45, units=10.0, base=0.35, tile="none", mid=0.10),
    "mid_scaffold":   dict(layer="mid", par=0.5, units=8.5, base=0.35, tile="none", mid=0.10),
    "mid_workshops":  dict(layer="mid", par=0.5, units=6.5, base=0.35, tile="none", mid=0.10),
    "mid_crane":      dict(layer="mid", par=0.4, units=9.0, base=0.35, tile="none", mid=0.12),
    "mid_gantry":     dict(layer="mid", par=0.4, units=8.0, base=0.35, tile="none", mid=0.12),
    "mid_dockgate":   dict(layer="mid", par=0.5, units=8.0, base=0.35, tile="none", mid=0.10),
    "near_fence":     dict(layer="near", par=0.85, units=2.2, base=0.45, tile="mirror", near=True),
    "near_containers": dict(layer="near", par=0.85, units=4.6, base=0.45, tile="none", near=True),
    "near_scrap":     dict(layer="near", par=0.88, units=2.2, base=0.45, tile="none", near=True),
    "near_shed":      dict(layer="near", par=0.85, units=4.0, base=0.45, tile="none", near=True),
    "near_hullwall":  dict(layer="near", par=0.9, units=9.5, base=0.4, tile="mirror", near=True),
    "near_deckrail":  dict(layer="near", par=0.92, units=1.8, base=0.45, tile="mirror", near=True),
    "ground_sand":    dict(layer="ground", par=1.0, units=GROUND_UNITS, base=-0.8 * GROUND_UNITS, tile="mirror", walk=0.44, xr=(0, 2650), lift=0.12),
    "ground_deck":    dict(layer="ground", par=1.0, units=GROUND_UNITS, base=-0.8 * GROUND_UNITS, tile="mirror", walk=0.48, xr=(0, 2700), lift=0.12),
    "ground_dock":    dict(layer="ground", par=1.0, units=GROUND_UNITS, base=-0.8 * GROUND_UNITS, tile="mirror", walk=0.254, lift=0.08),
    "fg_chain":       dict(layer="fg", par=1.4, units=1.3, base=-1.95, tile="none", fg=True),
    "fg_bollard":     dict(layer="fg", par=1.3, units=1.9, base=-1.95, tile="none", fg=True),
    "fg_net":         dict(layer="fg", par=1.45, units=1.4, base=-1.6, tile="none", fg=True),
    "fg_rib":         dict(layer="fg", par=1.6, units=9.0, base=-1.8, tile="none", fg=True),
    "fg_debris":      dict(layer="fg", par=1.35, units=1.3, base=-1.55, tile="none", fg=True),
    "fg_cable":       dict(layer="fg", par=1.5, units=1.2, base=-1.5, tile="none", fg=True),
}
for _cfg in BG.values():
    _cfg["zones"] = ["E"]

ZONE_HAZE = {"A": [214, 214, 186], "B": [206, 222, 218], "C": [218, 215, 207], "D": [236, 214, 180],
             "E": [246, 206, 178], "AD": [214, 218, 206]}
FAR_HAZE_F = [192, 206, 204]
FG_RIM_F = [255, 206, 140]


def _z(zones, **kw):
    kw["zones"] = list(zones)
    key = zones if zones in ZONE_HAZE else ("AD" if len(zones) > 1 else zones)
    kw.setdefault("haze", ZONE_HAZE[key])
    return kw


BG.update({
    "sky_day":        _z("ABC", layer="sky", par=0.0, units=13.0, base=0.0, tile="none"),
    "sky_gold":       _z("D", layer="sky", par=0.0, units=13.0, base=0.0, tile="none"),
    "clouds_day_a":   _z("ABCD", layer="clouds", par=0.03, units=3.4, base=3.4, tile="mirror"),
    "clouds_day_b":   _z("ABCD", layer="clouds", par=0.03, units=2.4, base=6.4, tile="mirror"),
    "far_hills_a":    _z("ABCD", layer="far", par=0.1, units=2.6, base=1.3, tile="mirror", far=0.30, farhaze=FAR_HAZE_F),
    "far_hills_b":    _z("ABCD", layer="far", par=0.18, units=1.9, base=0.8, tile="mirror", far=0.22, farhaze=FAR_HAZE_F),
    "mid_trees_mist": _z("A", layer="mid", par=0.3, units=9.5, base=0.3, tile="mirror", mid=0.22, topfade=0.3),
    "mid_trunk_a":    _z("A", layer="mid", par=0.5, units=12.0, base=0.25, tile="none", mid=0.08),
    "mid_trunk_b":    _z("A", layer="mid", par=0.5, units=12.0, base=0.25, tile="none", mid=0.08),
    "mid_trunk_c":    _z("A", layer="mid", par=0.45, units=12.0, base=0.25, tile="none", mid=0.10),
    "mid_canopy":     _z("A", layer="mid", par=0.55, units=3.2, base=4.4, tile="mirror", mid=0.06, anchor="top"),
    "mid_waterfall":  _z("B", layer="mid", par=0.3, units=9.0, base=0.3, tile="none", mid=0.16),
    "mid_bank_trees": _z("B", layer="mid", par=0.45, units=6.0, base=0.3, tile="mirror", mid=0.10),
    "mid_ruin_arch":  _z("C", layer="mid", par=0.5, units=8.5, base=0.3, tile="none", mid=0.08),
    "mid_ruin_tower": _z("C", layer="mid", par=0.4, units=8.0, base=0.3, tile="none", mid=0.14),
    "mid_ruin_wall":  _z("C", layer="mid", par=0.45, units=5.5, base=0.3, tile="none", mid=0.10),
    "mid_hillside":   _z("D", layer="mid", par=0.3, units=6.0, base=0.3, tile="none", mid=0.14),
    "mid_watchtower": _z("D", layer="mid", par=0.5, units=6.5, base=0.3, tile="none", mid=0.08),
    "mid_tents":      _z("D", layer="mid", par=0.5, units=3.8, base=0.3, tile="none", mid=0.08),
    "near_ferns":     _z("A", layer="near", par=0.85, units=1.8, base=0.4, tile="mirror", near=True),
    "near_log":       _z("A", layer="near", par=0.85, units=1.4, base=0.4, tile="none", near=True),
    "near_marker":    _z("A", layer="near", par=0.88, units=1.6, base=0.4, tile="none", near=True),
    "near_river":     _z("B", layer="near", par=0.85, units=1.4, base=0.2, tile="mirror", near=True),
    "near_boulders":  _z("B", layer="near", par=0.88, units=1.6, base=0.4, tile="none", near=True),
    "near_ruinwall":  _z("C", layer="near", par=0.85, units=2.4, base=0.4, tile="mirror", near=True),
    "near_rubble":    _z("C", layer="near", par=0.88, units=1.4, base=0.4, tile="none", near=True),
    "near_camp":      _z("D", layer="near", par=0.85, units=2.0, base=0.4, tile="none", near=True),
    "near_posts":     _z("D", layer="near", par=0.9, units=1.5, base=0.4, tile="mirror", near=True),
    "ground_path":    _z("A", layer="ground", par=1.0, units=GROUND_UNITS, base=-0.8 * GROUND_UNITS, tile="mirror", walk=0.13, lift=0.0),
    "ground_bank":    _z("B", layer="ground", par=1.0, units=GROUND_UNITS, base=-0.8 * GROUND_UNITS, tile="mirror", walk=0.15, lift=0.0),
    "ground_bridge":  _z("B", layer="ground", par=1.0, units=GROUND_UNITS, base=-0.8 * GROUND_UNITS, tile="mirror", walk=0.26, lift=0.0, above=0.22),
    "ground_flagstone": _z("C", layer="ground", par=1.0, units=GROUND_UNITS, base=-0.8 * GROUND_UNITS, tile="mirror", walk=0.12, lift=0.0),
    "ground_grass":   _z("D", layer="ground", par=1.0, units=GROUND_UNITS, base=-0.8 * GROUND_UNITS, tile="mirror", walk=0.25, lift=0.0),
    "fg_leaves_a":    _z("A", layer="fg", par=1.4, units=1.6, base=-1.8, tile="none", fg=True, rim=FG_RIM_F),
    "fg_leaves_b":    _z("A", layer="fg", par=1.45, units=1.2, base=-1.5, tile="none", fg=True, rim=FG_RIM_F),
    "fg_root":        _z("A", layer="fg", par=1.35, units=1.4, base=-1.6, tile="none", fg=True, rim=FG_RIM_F),
    "fg_rocks":       _z("B", layer="fg", par=1.35, units=1.3, base=-1.55, tile="none", fg=True, rim=FG_RIM_F),
    "fg_reeds":       _z("B", layer="fg", par=1.5, units=1.6, base=-1.75, tile="none", fg=True, rim=FG_RIM_F),
    "fg_rubble":      _z("C", layer="fg", par=1.35, units=1.3, base=-1.55, tile="none", fg=True, rim=FG_RIM_F),
    "fg_grass":       _z("D", layer="fg", par=1.5, units=1.3, base=-1.5, tile="none", fg=True, rim=FG_RIM_F),
    "shafts":         _z("ABC", layer="overlay", par=0.45, units=12.0, base=0.0, tile="none"),
})

BG_MAX = {"sky": 2048, "clouds": 3072, "horizon": 3072, "far": 2048, "mid": 3072, "near": 3072, "ground": 2048, "fg": 2048,
          "overlay": 1536}
BG_TWEAK = {}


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


def treat(name, im, cfg):
    a = np.asarray(im).astype(np.float32)
    rgb, al = a[:, :, :3], a[:, :, 3:4]
    h = a.shape[0]
    tw = BG_TWEAK.get(name, {})
    haze = np.array(cfg.get("haze", HAZE), np.float32)
    if "far" in cfg:
        k = tw.get("far", cfg["far"])
        l = lum(rgb)[..., None]
        flat = rgb * 0.7 + l * 0.3
        flat = (flat - 150) * tw.get("contrast", 0.85) + 150
        rgb = flat * (1 - k) + np.array(cfg.get("farhaze", FAR_HAZE), np.float32) * k
        y = game_y_rows(h, cfg["units"], cfg["base"]) - cfg["base"]
        kk = np.clip(1 - y / (cfg["units"] * 0.5), 0, 1)[:, None, None] * 0.14
        rgb = rgb * (1 - kk) + haze * kk
    elif "mid" in cfg or "near" in cfg:
        if "near" in cfg:
            l = lum(rgb)[..., None]
            rgb = rgb * 0.82 + l * 0.18
            rgb = (rgb - 128) * tw.get("contrast", 0.88) + 128 - tw.get("darken", 8)
            k0, top = tw.get("foot", 0.42), tw.get("foot_top", 2.9)
        else:
            k = tw.get("mid", cfg["mid"])
            rgb = rgb * (1 - k) + haze * k
            rgb = (rgb - 128) * tw.get("contrast", 0.92) + 128
            k0, top = tw.get("foot", 0.5), tw.get("foot_top", 3.0)
        y = game_y_rows(h, cfg["units"], cfg["base"])
        kk = (np.clip(1 - y / top, 0, 1) ** 1.3 * k0)[:, None, None]
        rgb = rgb * (1 - kk) + haze * kk
    elif "fg" in cfg:
        return fg_treat(im, cfg)
    out = np.concatenate([np.clip(rgb, 0, 255), al], axis=2)
    return Image.fromarray(out.astype(np.uint8))


FG_TINT = np.array([0.43, 0.40, 0.56], np.float32)
FG_RIM = np.array([255, 150, 102], np.float32)


def fg_treat(im, cfg):
    a = np.asarray(im).astype(np.float32)
    rgb, al = a[:, :, :3], a[:, :, 3] / 255.0
    s = min(1.0, BG_MAX["fg"] / max(al.shape))
    sig = cfg.get("blur_px", 1.6) / s
    pad = int(4 * sig) + 4
    rgb = np.pad(rgb, ((pad, 0), (pad, pad), (0, 0)), mode="edge")
    al = np.pad(al, ((pad, 0), (pad, pad)))
    h, w = al.shape
    l = lum(rgb) / 255.0
    body = rgb * FG_TINT + INDIGO * 0.3
    d = max(2, int(round(3.0 / s)))
    sh = np.zeros_like(al)
    sh[d:, :-d] = al[:-d, d:]
    rim = np.clip(al - sh, 0, 1)
    rim = ndimage.gaussian_filter(rim, d * 0.5) * al
    rim = np.clip(rim * 1.8, 0, 1)[..., None]
    warm = np.array(cfg.get("rim", FG_RIM), np.float32) * (0.45 + 0.75 * l[..., None])
    rgb = body * (1 - rim * 0.8) + warm * rim * 0.8
    fw = int(w * 0.14)
    for side in (0, 1):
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
    pre = np.stack([ndimage.gaussian_filter(pre[:, :, i], sig) for i in range(4)], axis=2)
    alb = np.clip(pre[:, :, 3:4], 0, 1)
    rgb = np.where(alb > 1e-3, pre[:, :, :3] / np.maximum(alb, 1e-3), 0)
    out = np.concatenate([np.clip(rgb, 0, 255), alb * 255], axis=2)
    return Image.fromarray(out.astype(np.uint8))


def find_horizon(im):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    rows = a.mean(axis=1)
    top = a.shape[0] // 3
    diff = np.abs(np.diff(rows[:top], axis=0)).sum(axis=1)
    diff[:8] = 0
    return int(np.argmax(diff)) + 1


def make_sea(im):
    hz = find_horizon(im) + 2
    sea = im.convert("RGB").crop((0, hz, im.width, im.height))
    a = np.asarray(sea).astype(np.float32)
    print("  sea horizon at row", hz - 2)
    return Image.fromarray(a.astype(np.uint8))


def make_sun(im):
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
    col[:] = np.array([255, 214, 150], np.float32)
    canvas = np.concatenate([col, glow[..., None] * 255], axis=2)
    rng = np.random.default_rng(7)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(g)
    for i in range(260):
        t = rng.random() ** 1.4
        y = cut_y + 4 + t * (H - cut_y - 10)
        spread = D * (0.55 - 0.25 * t) * (rng.normal() * 0.55)
        L = D * (0.04 + 0.18 * rng.random()) * (1 - 0.6 * t)
        th = max(2, int(D * 0.012 * (1 - 0.5 * t)))
        c = (255, 236, 180, int(255 * (0.95 - 0.6 * t)))
        dr.rounded_rectangle([cx + spread - L / 2, y, cx + spread + L / 2, y + th], radius=th // 2, fill=c)
    g = g.filter(ImageFilter.GaussianBlur(0.6))
    base = Image.fromarray(canvas.astype(np.uint8))
    base = Image.alpha_composite(base, g)
    disc = im.copy()
    da = np.asarray(disc).copy()
    keep = cut_y - disc_top
    da[keep:, :, 3] = 0
    base.alpha_composite(Image.fromarray(da), (cx - D // 2, disc_top))
    return base, (H - cut_y) / H


def make_ground(im, cfg, name):
    src = im.convert("RGB")
    W, H = src.size
    xa, xb = cfg.get("xr", (0, W))
    walk = cfg["walk"] * H
    ch = min((xb - xa) * 640 / 2048, walk / 0.2, (H - walk) / 0.8)
    cw = ch * 2048 / 640
    x0 = xa + (xb - xa - cw) / 2
    y0 = walk - 0.2 * ch
    crop = src.crop((int(round(x0)), int(round(y0)), int(round(x0 + cw)), int(round(y0 + ch)))).resize((2048, 640), Image.LANCZOS)
    a = np.asarray(crop).astype(np.float32)
    ppu = 640 / cfg["units"]
    wl = 128.0
    ys = np.arange(640, dtype=np.float32)
    lift = cfg.get("lift", 0.0)
    if lift:
        kl = (np.clip(1 - (ys - wl) / (0.7 * ppu), 0, 1) ** 1.2 * lift)[:, None, None]
        a = a * (1 - kl) + np.array(cfg.get("haze", HAZE), np.float32) * kl
    k = (np.clip((ys / 640 - 0.55) / 0.45, 0, 1) ** 1.5 * 0.55)[:, None, None]
    a = a * (1 - k) + INDIGO * k
    above = cfg.get("above", 0.4)
    rng = np.random.default_rng(3)
    n = ndimage.gaussian_filter1d(rng.normal(size=2048), 22, mode="reflect")
    n = n / (np.abs(n).max() + 1e-6) * 0.06 * ppu
    top = wl - above * ppu + n
    solid = wl - 0.1 * ppu
    t = np.clip((ys[:, None] - top[None, :]) / np.maximum(solid - top[None, :], 1), 0, 1)
    al = t * t * (3 - 2 * t)
    out = np.concatenate([np.clip(a, 0, 255), al[..., None] * 255], axis=2).astype(np.uint8)
    return Image.fromarray(out)


def make_shafts(w=1536, h=1536, seed=7):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ang = np.radians(26)
    u = xx + (h - yy) * np.tan(ang)
    a = np.zeros((h, w), np.float32)
    for _ in range(9):
        c = rng.uniform(0.0, 1.45) * w
        width = rng.uniform(0.018, 0.05) * w
        strength = rng.uniform(0.35, 1.0)
        a += strength * np.exp(-0.5 * ((u - c) / width) ** 2)
    n = ndimage.gaussian_filter(rng.normal(size=(h // 8, w // 8)), 6)
    n = np.asarray(Image.fromarray(((n - n.min()) / (np.ptp(n) + 1e-6) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                   np.float32) / 255
    fall = np.clip(1 - yy / (h * 0.92), 0, 1) ** 1.2 * np.clip(yy / (h * 0.3), 0, 1) ** 1.5
    a = a * (0.65 + 0.7 * n) * fall
    a = ndimage.gaussian_filter(a, w * 0.006)
    a = np.clip(a / max(a.max(), 1e-6), 0, 1) * 0.6
    rgb = np.empty((h, w, 3), np.float32)
    rgb[:] = [255, 226, 160]
    return Image.fromarray(np.dstack([rgb, a * 255]).astype(np.uint8))


def save_bg(name, im, opaque):
    d = os.path.join(OUT, "bg")
    os.makedirs(d, exist_ok=True)
    full = os.path.join(d, name + ".webp")
    half = os.path.join(d, name + "@half.webp")
    if opaque:
        im = im.convert("RGB")
        im.save(full, quality=88, method=6)
        im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(half, quality=86, method=6)
    else:
        im = bleed(im, 4)
        im.save(full, quality=88, alpha_quality=92, method=6, exact=True)
        h = bleed(resize_rgba(im, 0.5), 3)
        h.save(half, quality=86, alpha_quality=92, method=6, exact=True)
    return full


def pack_bg(only=None):
    out = {}
    jpath = os.path.join(DATA, "bg.json")
    old = json.load(open(jpath)) if os.path.exists(jpath) else {}
    for name, cfg in BG.items():
        if only and name not in only:
            if name in old:
                out[name] = dict(old[name], zones=cfg["zones"])
            continue
        cfg = dict(cfg)
        layer = cfg["layer"]
        im = make_shafts() if name == "shafts" else load_rgba(name)
        if im is None:
            print("bg: no painting yet for", name)
            continue
        opaque = False
        if name == "shafts":
            pass
        elif layer == "sky":
            im = im.convert("RGB").resize((2048, 2048), Image.LANCZOS)
            opaque = True
        elif name == "sea":
            im = make_sea(im)
            opaque = True
        elif name == "sun":
            im, below = make_sun(im)
            cfg["base"] = round(HORIZON - cfg["units"] * below, 3)
        elif layer == "ground":
            im = make_ground(im, cfg, name)
        else:
            im = trim_rgba(clean_cutout(im))
            im = treat(name, im, cfg)
            if cfg.get("fg"):
                im = trim_rgba(im, 2, keep_bottom=True)
            if layer in ("mid", "near") and cfg["tile"] == "none" and "E" not in cfg["zones"]:
                a = np.asarray(im).copy()
                fw = int(a.shape[1] * 0.1)
                for side in (0, 1):
                    col = a[:, :3, 3] if side == 0 else a[:, -3:, 3]
                    if (col.max(axis=1) > 128).mean() > 0.15:
                        ramp = np.linspace(0, 1, fw) ** 1.4
                        if side == 0:
                            a[:, :fw, 3] = (a[:, :fw, 3] * ramp[None, :]).astype(np.uint8)
                        else:
                            a[:, -fw:, 3] = (a[:, -fw:, 3] * ramp[::-1][None, :]).astype(np.uint8)
                im = Image.fromarray(a)
            if cfg.get("topfade"):
                a = np.asarray(im).copy()
                n = int(a.shape[0] * cfg["topfade"])
                a[:n, :, 3] = (a[:n, :, 3] * np.linspace(0, 1, n)[:, None] ** 1.5).astype(np.uint8)
                im = Image.fromarray(a)
        m = BG_MAX[layer]
        if max(im.size) > m:
            s = m / max(im.size)
            im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS) if opaque else resize_rgba(im, s)
        save_bg(name, im, opaque)
        out[name] = {"file": f"bg/{name}.webp", "w": im.width, "h": im.height, "layer": layer,
                     "units": round(cfg["units"], 3), "base": round(cfg["base"], 3), "tile": cfg["tile"],
                     "parallax": cfg["par"], "zones": cfg["zones"]}
        if cfg.get("anchor"):
            out[name]["anchor"] = cfg["anchor"]
        if name == "shafts":
            out[name]["blend"] = "add"
        print(f"bg {name:16s} {im.width}x{im.height}  {os.path.getsize(os.path.join(OUT, 'bg', name + '.webp')) // 1024} KB")
    order = list(BG)
    out = {k: out[k] for k in order if k in out}
    json.dump(out, open(jpath, "w"), indent=1)
    return out


def kit_sheet(zones="ABCD", out="kit_A-D.png", W=2400):
    meta = json.load(open(os.path.join(DATA, "bg.json")))
    names = [n for n, m in meta.items() if set(m.get("zones", [])) & set(zones) and "E" not in m.get("zones", [])]
    order = {"sky": 0, "clouds": 1, "far": 2, "overlay": 3, "mid": 4, "near": 5, "ground": 6, "fg": 7}
    names.sort(key=lambda n: (order.get(meta[n]["layer"], 9), n))
    cells = []
    for n in names:
        im = Image.open(os.path.join(OUT, meta[n]["file"])).convert("RGBA")
        H = {"sky": 300, "clouds": 160, "far": 160, "overlay": 300, "mid": 420, "near": 200, "ground": 220, "fg": 160}[meta[n]["layer"]]
        s = min(H / im.height, (W - 20) / im.width)
        im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
        bgc = (36, 40, 46, 255) if meta[n]["layer"] == "overlay" else (128, 132, 128, 255)
        bg = Image.new("RGBA", im.size, bgc)
        ck = np.indices((im.height, im.width)).sum(axis=0) // 16 % 2
        if meta[n]["layer"] != "overlay":
            arr = np.asarray(bg).copy()
            arr[ck == 1, :3] = (150, 154, 150)
            bg = Image.fromarray(arr)
        if meta[n].get("blend") == "add":
            a = np.asarray(im).astype(np.float32)
            b = np.asarray(bg).astype(np.float32)
            b[..., :3] = np.clip(b[..., :3] + a[..., :3] * a[..., 3:4] / 255, 0, 255)
            bg = Image.fromarray(b.astype(np.uint8))
        else:
            bg.alpha_composite(im)
        cells.append((n, bg))
    x = y = rowh = 0
    pos = []
    for n, c in cells:
        if x and x + c.width > W:
            x, y, rowh = 0, y + rowh + 12, 0
        pos.append((n, c, x, y))
        x += c.width + 12
        rowh = max(rowh, c.height)
    sheet = Image.new("RGB", (W, y + rowh), (24, 24, 28))
    for n, c, x, y in pos:
        sheet.paste(c.convert("RGB"), (x, y))
    p = os.path.join(PREVIEW, out)
    sheet.save(p)
    print("kit sheet:", p, "(" + ", ".join(n for n, *_ in pos) + ")")
    return p


def payload():
    d = os.path.join(OUT, "bg")
    files = [(f, os.path.getsize(os.path.join(d, f))) for f in os.listdir(d) if f.endswith(".webp")]
    full = sum(sz for f, sz in files if "@half" not in f)
    half = sum(sz for f, sz in files if "@half" in f)
    print(f"public/assets/bg: {len(files)} files, {(full + half) / 1e6:.1f} MB in all; full size {full / 1e6:.1f} MB, "
          f"@half {half / 1e6:.1f} MB")
    for f, sz in sorted(files, key=lambda t: -t[1])[:8]:
        print(f"   {f:28s} {sz / 1e3:7.0f} KB")


def ground_mirror_check():
    for g in ("ground_sand", "ground_deck", "ground_dock", "ground_path", "ground_bank", "ground_bridge",
              "ground_flagstone", "ground_grass"):
        p = os.path.join(OUT, "bg", g + ".webp")
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGBA")
        pair = Image.new("RGBA", (im.width * 2, im.height), (40, 30, 60, 255))
        pair.alpha_composite(im, (0, 0))
        pair.alpha_composite(im.transpose(Image.FLIP_LEFT_RIGHT), (im.width, 0))
        d = ImageDraw.Draw(pair)
        d.line([(0, 128), (pair.width, 128)], fill=(0, 255, 255, 160), width=2)
        pair.convert("RGB").resize((pair.width // 2, pair.height // 2), Image.LANCZOS).save(os.path.join(PREVIEW, f"check_{g}_mirror.png"))


def char_cutouts():
    d = os.path.join(PREVIEW, "mockchars")
    os.makedirs(d, exist_ok=True)
    want = {"hero": ("02-hero-sheet.png", (1414, 345, 2040, 1012), 1.55, False),
            "rifleman": ("03-enemy-lineup.png", (20, 505, 402, 1008), 1.45, True),
            "rusher": ("03-enemy-lineup.png", (330, 425, 690, 1008), 1.40, True),
            "shield": ("03-enemy-lineup.png", (686, 472, 1074, 1008), 1.75, True)}
    res = {}
    for key, (fn, box, height, flip) in want.items():
        p = os.path.join(d, key + ".png")
        if not os.path.exists(p):
            im = np.asarray(Image.open(os.path.join(ROOT, "concept", fn)).convert("RGB").crop(box)).astype(np.int32)
            L = im.mean(axis=2)
            sat = im.max(axis=2) - im.min(axis=2)
            paper = (L > 178) & (sat < 95)
            lab, n = ndimage.label(paper)
            border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
            sizes0 = ndimage.sum(np.ones_like(L), lab, range(1, n + 1))
            big = {i + 1 for i, v in enumerate(sizes0) if v > 250}
            fgm = ~np.isin(lab, list(border | big))
            rows = fgm.mean(axis=1)
            for y in range(fgm.shape[0] - 1, fgm.shape[0] - 40, -1):
                if rows[y] > 0.5 or fgm[y, :3].any() or fgm[y, -3:].any():
                    fgm[y] = False
            fgm = ndimage.binary_opening(fgm, iterations=1)
            lab2, n2 = ndimage.label(fgm)
            sizes = ndimage.sum(np.ones_like(L), lab2, range(1, n2 + 1))
            keep = np.zeros(n2 + 1, bool)
            keep[1:] = sizes >= sizes.max() * 0.1
            m = keep[lab2]
            a = np.zeros(im.shape[:2] + (4,), np.uint8)
            a[:, :, :3] = im
            a[:, :, 3] = np.clip(ndimage.gaussian_filter(m.astype(np.float32), 0.6) * 255, 0, 255)
            trim_rgba(Image.fromarray(a), 0).save(p)
        im = Image.open(p).convert("RGBA")
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        res[key] = (im, height)
    return res


def outline(im, px, col=(30, 22, 48), rim=None):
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
        r2 = ndimage.grey_dilation(big, size=(int(px * 2 * 2 + 1),) * 2)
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


VIEWS = {
    "844x390": (844, 390, False, 12, 5.6, 0.38),
    "390x844": (390, 844, True, 9.6, 5.6, 0.30),
    "1920x1080": (1920, 1080, False, 14, 6.6, 0.38),
}

ZONES = {
    "A": dict(sky="sky_day", haze=ZONE_HAZE["A"], clouds=[("clouds_day_a", -6), ("clouds_day_b", 0)],
              far=[("far_hills_a", -8, "tile"), ("far_hills_b", -5, "tile")],
              mid=[("mid_trees_mist", -3, "tile"), ("mid_trunk_b", 3.2), ("mid_trunk_a", -9.5), ("mid_canopy", -2, "tile")],
              shafts=[("shafts", -6)],
              near=[("near_ferns", -4, "tile"), ("near_log", -4.8), ("near_marker", 6.0)],
              ground="ground_path", fg=[("fg_leaves_a", -9.0), ("fg_root", 4.5)],
              chars=[("hero", 0), ("rifleman", 3.6), ("shield", 6.0), ("rusher", 8.2)],
              props=[("prop.crate", -3.0, 0)]),
    "B": dict(sky="sky_day", haze=ZONE_HAZE["B"], clouds=[("clouds_day_a", -2), ("clouds_day_b", 4)],
              far=[("far_hills_a", -3, "tile"), ("far_hills_b", -1, "tile")],
              mid=[("mid_bank_trees", -6, "tile"), ("mid_waterfall", -1.5)],
              near=[("near_river", -5, "tile"), ("near_boulders", 5.5)],
              ground="ground_bridge", fg=[("fg_rocks", -8.5), ("fg_reeds", 5.0)],
              chars=[("hero", 0), ("rifleman", 3.4, 2.0), ("grenadier", 6.8, 3.7), ("rusher", 7.6)],
              props=[("prop.platform", 3.4, 2.0), ("prop.platform", 6.6, 3.7)]),
    "C": dict(sky="sky_day", haze=ZONE_HAZE["C"], clouds=[("clouds_day_a", 2), ("clouds_day_b", 6)],
              far=[("far_hills_a", -6, "tile"), ("far_hills_b", -3, "tile")],
              mid=[("mid_ruin_tower", -9.0), ("mid_ruin_wall", 4.5), ("mid_ruin_arch", -2.5)],
              shafts=[("shafts", -2)],
              near=[("near_ruinwall", -3, "tile"), ("near_rubble", 6.5)],
              ground="ground_flagstone", fg=[("fg_rubble", -9.0)],
              chars=[("hero", 0), ("shield", 4.6), ("rifleman", 6.6)],
              props=[("prop.drum", -3.0, 0), ("prop.drum", -2.3, 0)]),
    "D": dict(sky="sky_gold", haze=ZONE_HAZE["D"], clouds=[("clouds_day_a", 3), ("clouds_day_b", 9)],
              far=[("far_hills_a", -2, "tile"), ("far_hills_b", -4, "tile")],
              mid=[("mid_hillside", -10), ("mid_tents", -5.5), ("mid_watchtower", 4.0)],
              near=[("near_posts", -4, "tile"), ("near_camp", 4.5)],
              ground="ground_grass", fg=[("fg_grass", 3.0)],
              chars=[("hero", 0), ("grenadier", 5.6), ("rifleman", 3.4, 2.0)],
              props=[("prop.sandbags", 5.4, 0), ("prop.platform", 3.4, 2.0)]),
    "E": dict(sky="sky", haze=ZONE_HAZE["E"], sea=True, sun=6.5, clouds=[("clouds_a", -6), ("clouds_b", 2)],
              far=[("far_wrecks_a", -5), ("far_cranes", 4)],
              mid=[("mid_hull_ribs", -8)],
              near=[("near_fence", -4, "tile"), ("near_scrap", 5.0)],
              ground="ground_sand", fg=[("fg_chain", -8.0), ("fg_bollard", 7.5)],
              chars=[("hero", 0), ("rifleman", 4.0), ("rusher", 6.4)],
              props=[("prop.sandbags", -3.6, 0)]),
}


def _piece(name):
    p = os.path.join(OUT, "bg", name + ".webp")
    if not os.path.exists(p):
        return None
    return Image.open(p).convert("RGBA")


_cache = {}
_atlas = {}
CAST_POSE = {"hero": ("hero", "hero.run", 2, False), "rifleman": ("enemies", "rifleman.shoot", 3, True),
             "rusher": ("enemies", "rusher.run", 3, True), "shield": ("enemies", "shield.walk", 1, True),
             "grenadier": ("enemies", "grenadier.throw", 2, True)}


def atlas_frame(group, key, fi=0):
    if group not in _atlas:
        p = os.path.join(DATA, "atlas", group + ".json")
        _atlas[group] = json.load(open(p)) if os.path.exists(p) else {"anims": {}}
    a = _atlas[group]["anims"].get(key)
    if not a:
        return None
    sk = ("sheet", a["sheet"])
    if sk not in _cache:
        _cache[sk] = Image.open(os.path.join(OUT, "atlas", a["sheet"] + ".webp")).convert("RGBA")
    x, y, w, h, ox, oy = a["frames"][min(fi, len(a["frames"]) - 1)]
    return _cache[sk].crop((x, y, x + w, y + h)), ox, oy, a["ppm"]


def piece_scaled(name, hpx):
    key = (name, int(hpx))
    if key not in _cache:
        im = _piece(name)
        if im is None:
            _cache[key] = None
        else:
            s = hpx / im.height
            _cache[key] = im.resize((max(1, round(im.width * s)), max(1, round(hpx))), Image.LANCZOS)
    return _cache[key]


def mock(zone, view, meta, chars, out):
    W, Hwin, portrait, minW, minAbove, heroFrac = VIEWS[view]
    viewH = round(Hwin * 0.66) if portrait else Hwin
    ppu = min(W / minW, viewH * 0.8 / minAbove)
    gy = viewH * 0.8
    z = ZONES[zone]
    hero_screen = W * heroFrac
    canvas = Image.new("RGBA", (W, viewH), (30, 24, 50, 255))

    def place(name, sx, tile=False, add=False):
        m = meta.get(name)
        if not m:
            return
        hpx = m["units"] * ppu
        im = piece_scaled(name, hpx)
        if im is None:
            return
        top = 0 if m.get("anchor") == "top" else gy - (m["base"] + m["units"]) * ppu
        x = hero_screen + sx * ppu
        spots = []
        if tile:
            w = im.width
            flip = im.transpose(Image.FLIP_LEFT_RIGHT)
            k = int(np.floor(-x / w)) - 1
            while x + k * w < W:
                spots.append((flip if k % 2 else im, int(round(x + k * w))))
                k += 1
        else:
            spots.append((im, int(round(x))))
        for piece, px in spots:
            if add:
                layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
                layer.alpha_composite(piece, (px, int(round(top))))
                la = np.asarray(layer).astype(np.float32)
                ca = np.asarray(canvas).astype(np.float32)
                ca[..., :3] = np.clip(ca[..., :3] + la[..., :3] * la[..., 3:4] / 255, 0, 255)
                canvas.paste(Image.fromarray(ca.astype(np.uint8)))
            else:
                canvas.alpha_composite(piece, (px, int(round(top))))

    sk = meta.get(z["sky"])
    if sk:
        S = max(W, sk["units"] * ppu, gy - sk["base"] * ppu)
        im = piece_scaled(z["sky"], S)
        canvas.alpha_composite(im, (int((W - im.width) / 2), int(round(gy - sk["base"] * ppu - S))))
    for name, sx in z["clouds"]:
        place(name, sx, tile=True)
    if z.get("sea"):
        place("sea", 0, tile=True)
    if "sun" in z and meta.get("sun"):
        place("sun", z["sun"])
    for it in z["far"]:
        place(it[0], it[1], tile=len(it) > 2)
    for it in z["mid"]:
        place(it[0], it[1], tile=len(it) > 2)
    for it in z.get("shafts", []):
        place(it[0], it[1], add=True)
    for it in z["near"]:
        place(it[0], it[1], tile=len(it) > 2)
    hb = np.zeros((viewH, W, 4), np.float32)
    ys = np.arange(viewH)
    yu = (gy - ys) / ppu
    k = np.clip(1 - yu / 3.0, 0, 1) ** 1.6 * 0.32
    k[yu < 0] = 0
    hb[:, :, :3] = z["haze"]
    hb[:, :, 3] = k[:, None] * 255
    canvas.alpha_composite(Image.fromarray(hb.astype(np.uint8)))
    place(z["ground"], 0, tile=True)
    for key, dx, y in z.get("props", []):
        fr = atlas_frame("props", key)
        if fr:
            im, ox, oy, ppm = fr
            s = ppu / ppm
            small = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
            reps = 1
            canvas.alpha_composite(small, (int(round(hero_screen + dx * ppu - ox * s)), int(round(gy - y * ppu - oy * s))))
    cl = ImageDraw.Draw(canvas)
    for it in z["chars"]:
        key, dx = it[0], it[1]
        y = it[2] if len(it) > 2 else 0.0
        group, anim, fi, flip = CAST_POSE[key]
        fr = atlas_frame(group, anim, fi)
        if fr:
            im, ox, oy, ppm = fr
            s = ppu / ppm
            if flip:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
                ox = im.width - ox
        else:
            im, hgt = chars[key]
            s = hgt * ppu / im.height
            ox, oy = im.width / 2, im.height
            if not CAST_POSE[key][3]:
                pass
        small = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
        small, pad = outline(small, 1.5, rim=(250, 236, 200) if key == "hero" else None)
        x = hero_screen + dx * ppu
        foot = gy - y * ppu
        sw = 0.38 * ppu
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([x - sw, foot - 0.07 * ppu, x + sw, foot + 0.07 * ppu], fill=(30, 20, 50, 110))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2)))
        canvas.alpha_composite(small, (int(round(x - ox * s - pad)), int(round(foot - oy * s - pad))))
    for key, dx, y in (("proj.enemy_bullet", 2.6, 1.0), ("proj.bullet", 1.4, 1.05)):
        fr = atlas_frame("props", key)
        if fr:
            im, ox, oy, ppm = fr
            s = ppu / ppm
            small = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
            canvas.alpha_composite(small, (int(round(hero_screen + dx * ppu - ox * s)), int(round(gy - y * ppu - oy * s))))
    for name, sx in z["fg"]:
        place(name, sx)
    final = canvas
    if portrait:
        full = Image.new("RGBA", (W, Hwin), (24, 26, 34, 255))
        full.alpha_composite(canvas, (0, 0))
        deck = os.path.join(OUT, "ui", "deck_panel.webp")
        if os.path.exists(deck):
            dp = Image.open(deck).convert("RGBA")
            s = (Hwin - viewH) / dp.height
            dp = dp.resize((max(1, round(dp.width * s)), Hwin - viewH), Image.LANCZOS)
            for x in range(0, W, dp.width):
                full.alpha_composite(dp, (x, viewH))
        deckH = Hwin - viewH

        def ui_at(name, size, cx, cy):
            p = os.path.join(OUT, "ui", name + ".webp")
            if os.path.exists(p):
                b = Image.open(p).convert("RGBA")
                b = b.resize((size, round(size * b.height / b.width)), Image.LANCZOS)
                full.alpha_composite(b, (int(cx - b.width / 2), int(cy - b.height / 2)))
        ui_at("stick_base", 150, 95, viewH + deckH * 0.55)
        ui_at("stick_knob", 70, 95, viewH + deckH * 0.55)
        ui_at("btn_jump", 96, W - 70, viewH + deckH * 0.66)
        ui_at("btn_roll", 74, W - 165, viewH + deckH * 0.78)
        ui_at("btn_grenade", 74, W - 165, viewH + deckH * 0.42)
        ui_at("btn_fire", 84, W - 70, viewH + deckH * 0.3)
        ui_at("btn_pause", 44, W - 30, 30)
        final = full
    final.convert("RGB").save(out)
    return out


def make_mocks(zones=None, views=None):
    p = os.path.join(DATA, "bg.json")
    meta = json.load(open(p))
    chars = char_cutouts()
    done = []
    for zone in zones or ZONES:
        for view in views or ("844x390", "390x844"):
            o = os.path.join(PREVIEW, f"mock_{zone}_{view}.png")
            mock(zone, view, meta, chars, o)
            done.append(o)
    print("mocks:", len(done))
    return done


FX = {
    "muzzle":        (0.95, 200, "l", 0.03, False),
    "muzzle_big":    (1.6, 160, "l", 0.035, False),
    "spark":         (0.9, 200, "c", 0.04, False),
    "hit":           (1.3, 180, "c", 0.06, False),
    "explosion":     (3.5, 110, "c", 0.07, False),
    "explosion_big": (5.5, 84, "c", 0.08, False),
    "dust":          (1.7, 160, "b", 0.06, False),
    "smoke":         (1.5, 140, "b", 0.1, True),
    "splash":        (1.2, 180, "b", 0.06, False),
    "flame":         (0.9, 180, "b", 0.08, True),
    "stars":         (0.95, 200, "c", 0.09, True),
    "canopy":        (2.4, 130, "b", 0.09, False),
}


def fx_frames(name):
    p = PATHS.get("fx_" + name)
    if not p or not os.path.exists(p):
        return None
    frames, _ = gif_frames(p)
    out = []
    for f in frames:
        a = np.asarray(f).copy()
        m = 6
        a[:m] = 0
        a[-m:] = 0
        a[:, :m] = 0
        a[:, -m:] = 0
        a[a[:, :, 3] < 16] = 0
        out.append(Image.fromarray(a))
    if FX[name][2] == "l":
        still = np.logical_and.reduce([np.asarray(f)[:, :, 3] > 0 for f in out])
        still[:, out[0].width // 3:] = False
        if still.sum() > 400:
            x1 = int(np.nonzero(still.any(axis=0))[0].max()) + 3
            for f in out:
                f.paste((0, 0, 0, 0), (0, 0, x1, f.height))
            print(f"  fx {name}: cut a still barrel left of x={x1}")
    return out


def pack_fx():
    sh = Sheet("fx", maxw=4096)
    anims = {}
    for name, (width, ppm, anc, dur, loop) in FX.items():
        frames = fx_frames(name)
        if frames is None:
            print("fx: no drawing yet for", name)
            continue
        bbs = [bbox(np.asarray(f)) for f in frames]
        good = [b for b in bbs if b]
        ux0, uy0 = min(b[0] for b in good), min(b[1] for b in good)
        ux1, uy1 = max(b[2] for b in good), max(b[3] for b in good)
        scale = width * ppm / (ux1 - ux0)
        if anc == "b":
            ax, ay = (ux0 + ux1) / 2, float(np.percentile([b[3] for b in good], 80))
        elif anc == "l":
            ys = []
            for f in frames[:3]:
                al = np.asarray(f)[:, :, 3].astype(np.float64)
                if al.sum() > 0:
                    ys.append((al.sum(axis=1) * np.arange(al.shape[0])).sum() / al.sum())
            ax, ay = ux0, float(np.median(ys))
        else:
            ax, ay = (ux0 + ux1) / 2, (uy0 + uy1) / 2
        imgs, anchors = cut(frames, scale, lambda i, ax=ax, ay=ay: (ax, ay))
        sh.add("fx." + name, imgs, anchors, ppm, dur, {"loop": loop})
    sheets = {"fx": sh.pack(anims)}
    json.dump({"sheets": sheets, "anims": anims}, open(os.path.join(DATA, "atlas", "fx.json"), "w"), indent=1)
    print("fx", sheets)


PROP_PPM = 160
PROP_SHEETS = {
    "sheet_proj": (4, 2, {
        "proj.bullet": (0, 0, "w", 0.75, "c"), "proj.pellet": (0, 1, "w", 0.16, "c"), "proj.shell": (0, 2, "w", 0.38, "c"),
        "proj.grenade": (0, 3, "h", 0.32, "c"), "proj.enemy_bullet": (1, 0, "w", 0.34, "c"),
        "proj.enemy_grenade": (1, 1, "h", 0.3, "c"), "proj.cannon_shell": (1, 2, "w", 0.8, "c"),
        "proj.brass": (1, 3, "w", 0.14, "c")}),
    "sheet_props": (4, 2, {
        "prop.crate": (0, 0, "w", 0.95, "b"), "prop.drum": (0, 1, "h", 1.05, "b"), "prop.sandbags": (0, 2, "w", 2.2, "b"),
        "prop.post": (0, 3, "h", 1.9, "b"), "prop.plank": (1, 0, "w", 0.8, "c"), "debris.helmet": (1, 1, "w", 0.5, "c"),
        "debris.shovel": (1, 2, "w", 0.95, "c"), "debris.shield": (1, 3, "h", 1.35, "c")}),
    "sheet_pickups": (3, 2, {
        "pickup.mg": (0, 0, "w", 0.85, "b"), "pickup.shotgun": (0, 1, "w", 0.85, "b"), "pickup.launcher": (0, 2, "w", 0.85, "b"),
        "pickup.grenades": (1, 0, "w", 0.8, "b"), "pickup.heart": (1, 1, "w", 0.6, "b"), "pickup.medal": (1, 2, "h", 0.6, "b")}),
}
PROP_EXACT = {"prop.sandbags": (2.2, 0.9), "prop.container": (4.0, 1.2)}
SINGLE = {"prop.sandbags"}


def grid_cells(im, cols, rows):
    px = np.asarray(im).copy()
    px[px[:, :, 3] < 16] = 0
    cw, chh = im.width / cols, im.height / rows
    mask = px[:, :, 3] > 24
    lab, count = ndimage.label(mask)
    if count == 0:
        return {}
    mids = ndimage.center_of_mass(mask, lab, range(1, count + 1))
    sizes = ndimage.sum(mask, lab, range(1, count + 1))
    owner = np.full(count + 1, -1, np.int32)
    for i, ((cy, cx), sz) in enumerate(zip(mids, sizes), 1):
        if sz < 60:
            continue
        owner[i] = min(rows - 1, int(cy / chh)) * cols + min(cols - 1, int(cx / cw))
    out = {}
    for r in range(rows):
        for c in range(cols):
            keep = ndimage.binary_dilation(owner[lab] == r * cols + c, iterations=2)
            one = px.copy()
            one[~keep] = 0
            out[(r, c)] = Image.fromarray(one)
    return out


def tile_seamless(im, frac=0.1):
    a = np.asarray(im).astype(np.float32)
    w = a.shape[1]
    o = int(w * frac)
    ramp = np.linspace(0, 1, o)[None, :, None]
    left = a[:, :o] * ramp + a[:, w - o:] * (1 - ramp)
    b = np.concatenate([left, a[:, o:w - o]], axis=1)
    return Image.fromarray(np.clip(b, 0, 255).astype(np.uint8))


SHORTEN = {"prop.container"}


def shorten(im, aspect, o=48):
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    nw = int(round(h * aspect))
    half = nw // 2
    left = a[:, :half + o // 2]
    right = a[:, w - (nw - half) - o // 2:]
    ramp = np.linspace(0, 1, o)[None, :, None]
    mid = left[:, -o:] * (1 - ramp) + right[:, :o] * ramp
    b = np.concatenate([left[:, :-o], mid, right[:, o:]], axis=1)
    return Image.fromarray(np.clip(b, 0, 255).astype(np.uint8))


def add_prop(sh, key, im, how, units, anc, exact=None):
    a = np.asarray(im)
    bb = bbox(a)
    if bb is None:
        print("props: empty drawing for", key)
        return
    x0, y0, x1, y1 = bb
    w, h = x1 - x0, y1 - y0
    scale = units * PROP_PPM / (w if how == "w" else h)
    crop = im.crop(bb)
    if exact and w / h > exact[0] / exact[1] * 1.08 and key in SHORTEN:
        crop = shorten(crop, exact[0] / exact[1])
        w, h = crop.size
    if exact:
        tw, th = exact[0] * PROP_PPM, exact[1] * PROP_PPM
        if abs((w / h) / (tw / th) - 1) > 0.2:
            print(f"props: {key} drawn at {w / h:.2f}:1, wanted {tw / th:.2f}:1")
        crop = resize_rgba(crop.resize((w, int(round(w * th / tw))), Image.LANCZOS), tw / w)
        scale = 1.0
        x0 = y0 = 0
        w, h = crop.size
        im2 = crop
    else:
        im2 = resize_rgba(crop, scale)
    if anc == "b":
        ox, oy = im2.width / 2, im2.height
    elif anc == "t":
        ox, oy = im2.width / 2, 0
    else:
        ox, oy = im2.width / 2, im2.height / 2
    sh.add(key, [im2], [(ox, oy)], PROP_PPM, 0.1)


ENEMY_DEBRIS = {"debris.helmet", "debris.shield"}


def enemy_paint(im):
    try:
        import pack_chars
        return pack_chars.recolour(im, pack_chars.ENEMY_PAINT)
    except Exception as e:
        print("props: could not use pack_chars.recolour, debris left as drawn:", e)
        return im


def pack_props():
    sh = Sheet("props", maxw=2048)
    anims = {}
    for sheet, (cols, rows, items) in PROP_SHEETS.items():
        im = load_rgba(sheet)
        if im is None:
            print("props: no drawing yet for", sheet)
            continue
        cells = grid_cells(im, cols, rows)
        for key, (r, c, how, units, anc) in items.items():
            single = load_rgba(key.split(".")[1]) if key in SINGLE else None
            src = trim_rgba(clean_cutout(single), 0) if single is not None else cells[(r, c)]
            if key in ENEMY_DEBRIS:
                src = enemy_paint(src)
            add_prop(sh, key, src, how, units, anc, PROP_EXACT.get(key))
    im = load_rgba("platform")
    if im is not None:
        im = trim_rgba(clean_cutout(im), 0, keep_bottom=False)
        im = im.crop((2, 0, im.width - 2, im.height))
        im = tile_seamless(im)
        s = 4.0 * PROP_PPM / im.width
        im = resize_rgba(im, s)
        top = bbox(np.asarray(im))[1]
        sh.add("prop.platform", [im], [(im.width / 2, top)], PROP_PPM, 0.1)
    im = load_rgba("container")
    if im is not None:
        add_prop(sh, "prop.container", trim_rgba(clean_cutout(im), 0), "w", 4.0, "b", PROP_EXACT["prop.container"])
    im = load_rgba("scrap_wave")
    if im is not None:
        add_prop(sh, "proj.scrap_wave", trim_rgba(clean_cutout(im), 0), "h", 0.9 * 1.15, "b")
    sheets = {"props": sh.pack(anims)}
    json.dump({"sheets": sheets, "anims": anims}, open(os.path.join(DATA, "atlas", "props.json"), "w"), indent=1)
    print("props", sheets, len(anims), "frames")


UI_SHEETS = {
    "buttons_a": (3, 2, {"btn_jump": (0, 0), "btn_roll": (0, 1), "btn_grenade": (0, 2), "btn_fire": (1, 0),
                         "btn_pause": (1, 1), "btn_play": (1, 2)}, 288),
    "buttons_b": (3, 2, {"btn_restart": (0, 0), "btn_sound_on": (0, 1), "btn_sound_off": (0, 2),
                         "btn_autofire_on": (1, 0), "btn_autofire_off": (1, 1)}, 288),
    "stick": (2, 1, {"stick_base": (0, 0), "stick_knob": (0, 1)}, 384),
    "icons_a": (4, 2, {"heart_full": (0, 0), "heart_empty": (0, 1), "icon_grenade": (0, 2), "go_arrow": (0, 3),
                       "icon_carbine": (1, 0), "icon_mg": (1, 1), "icon_shotgun": (1, 2), "icon_launcher": (1, 3)}, 192),
    "icons_b": (3, 2, {"icon_time": (0, 0), "icon_captive": (0, 1), "icon_hits": (0, 2), "icon_combo": (1, 0),
                       "medal": (1, 1)}, 192),
}
UI_SIZE = {"stick_knob": 224, "go_arrow": 288, "icon_carbine": 256, "icon_mg": 256, "icon_shotgun": 256, "icon_launcher": 256}


def pack_ui():
    d = os.path.join(OUT, "ui")
    os.makedirs(d, exist_ok=True)
    sh = Sheet("ui", maxw=2048)
    anims = {}
    for sheet, (cols, rows, items, px) in UI_SHEETS.items():
        im = load_rgba(sheet)
        if im is None:
            print("ui: no drawing yet for", sheet)
            continue
        cells = grid_cells(im, cols, rows)
        for name, (r, c) in items.items():
            cell = cells[(r, c)]
            cell = trim_rgba(cell, 0, keep_bottom=False)
            size = UI_SIZE.get(name, px)
            small = bleed(resize_rgba(cell, size / max(cell.size)), 3)
            sq = Image.new("RGBA", (size + 8, size + 8) if name.startswith(("btn", "stick")) else (small.width + 8, small.height + 8), (0, 0, 0, 0))
            sq.paste(small, ((sq.width - small.width) // 2, (sq.height - small.height) // 2))
            sq.save(os.path.join(d, name + ".webp"), quality=92, alpha_quality=100, method=6, exact=True)
            sh.add("ui." + name, [sq], [(sq.width / 2, sq.height / 2)], 100, 0.1)
    im = load_rgba("deck_panel")
    if im is not None:
        im = im.convert("RGB").crop((3, 0, im.width - 3, im.height))
        im = im.resize((1536, round(1536 * im.height / im.width)), Image.LANCZOS)
        im.save(os.path.join(d, "deck_panel.webp"), quality=88, method=6)
        print("ui deck_panel", im.size)
    for t in ("title_wide", "title_tall"):
        im = load_rgba(t)
        if im is not None:
            im = im.convert("RGB")
            im.save(os.path.join(d, t + ".jpg"), quality=86, optimize=True, progressive=True)
            print("ui", t, im.size)
    if sh.items:
        sheets = {"ui": sh.pack(anims)}
        json.dump({"sheets": sheets, "anims": anims}, open(os.path.join(DATA, "atlas", "ui.json"), "w"), indent=1)
        print("ui", sheets, len(anims), "items")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    only = None
    for a in sys.argv[1:]:
        if a.startswith("--only="):
            only = set(a[7:].split(","))
    steps = args or ["bg", "fx", "props", "ui", "mock"]
    os.makedirs(PREVIEW, exist_ok=True)
    if "bg" in steps:
        pack_bg(only)
        ground_mirror_check()
    os.makedirs(os.path.join(DATA, "atlas"), exist_ok=True)
    if "fx" in steps:
        pack_fx()
    if "props" in steps:
        pack_props()
    if "ui" in steps:
        pack_ui()
    if "check" in steps:
        ground_mirror_check()
    if "kit" in steps:
        kit_sheet()
        payload()
    if "mock" in steps:
        zones = [a[7:] for a in sys.argv[1:] if a.startswith("--zone=")] or None
        make_mocks(zones, list(VIEWS) if "--desktop" in sys.argv else None)


if __name__ == "__main__":
    main()
