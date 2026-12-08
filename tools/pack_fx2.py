#!/usr/bin/env python3
import colorsys
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageSequence
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from packlib import Sheet, bbox, bleed, resize_rgba

try:
    from gradelib import grade
except ImportError:
    def grade(img, *a, **k): return img

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art-src")
OUT = os.path.join(ROOT, "public", "assets")
DATA = os.path.join(ROOT, "src", "data")
PREVIEW = os.path.join(SRC, "preview")
MAXSHEET = 4096
BASE = "fx2"


def spec_paths():
    m = {}
    d = os.path.join(ROOT, "tools", "specs")
    for fn in sorted(os.listdir(d)):
        if fn.startswith("fx2_") and fn.endswith(".json"):
            for j in json.load(open(os.path.join(d, fn))):
                m[j["name"]] = os.path.join(ROOT, j["out"])
    return m


PATHS = spec_paths()


def gif_frames(path):
    im = Image.open(path)
    return [f.convert("RGBA") for f in ImageSequence.Iterator(im)]


def clean_frame(f, border=6, thr=16, speck=10):
    a = np.asarray(f).copy()
    if border:
        a[:border] = 0
        a[-border:] = 0
        a[:, :border] = 0
        a[:, -border:] = 0
    a[a[:, :, 3] < thr] = 0
    lab, n = ndimage.label(a[:, :, 3] > 0)
    if n:
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
        small = np.zeros(n + 1, bool)
        small[1:] = sizes < speck
        a[small[lab]] = 0
    a[a[:, :, 3] == 0, :3] = 0
    return Image.fromarray(a)


def main_blob(al):
    m = ndimage.binary_dilation(al > 0, iterations=4)
    lab, n = ndimage.label(m)
    if n == 0:
        return None
    sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
    i = int(np.argmax(sizes)) + 1
    ys, xs = np.nonzero((lab == i) & (al > 0))
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def base_row(al):
    cnt = (al > 128).sum(axis=1)
    if cnt.max() == 0:
        return None
    rows = np.nonzero(cnt >= max(4, 0.05 * cnt.max()))[0]
    return int(rows.max()) + 1


def grid_cells(im, cols, rows):
    px = np.asarray(im).copy()
    px[px[:, :, 3] < 16] = 0
    cw, chh = im.width / cols, im.height / rows
    mask = px[:, :, 3] > 24
    lab, count = ndimage.label(mask)
    out = {}
    if count == 0:
        return out
    mids = ndimage.center_of_mass(mask, lab, range(1, count + 1))
    sizes = ndimage.sum(mask, lab, range(1, count + 1))
    owner = np.full(count + 1, -1, np.int32)
    for i, ((cy, cx), sz) in enumerate(zip(mids, sizes), 1):
        if sz < 30:
            continue
        owner[i] = min(rows - 1, int(cy / chh)) * cols + min(cols - 1, int(cx / cw))
    for r in range(rows):
        for c in range(cols):
            keep = ndimage.binary_dilation(owner[lab] == r * cols + c, iterations=2)
            one = px.copy()
            one[~keep] = 0
            out[(r, c)] = Image.fromarray(one)
    return out


def electric_paint(im):
    a = np.asarray(im).astype(np.float32) / 255.0
    rgb = a[:, :, :3]
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    v = mx
    s = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    d = np.maximum(mx - mn, 1e-6)
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6.0
    edge = (h > 0.6) & (h < 0.86) & (s > 0.35)
    body = (h > 0.44) & (h <= 0.6) & (s > 0.35)
    h2 = h.copy()
    s2 = s.copy()
    v2 = v.copy()
    h2[edge] = 0.765
    s2[edge] = np.minimum(s[edge], 0.78)
    v2[edge] = np.clip(v[edge] * 0.92, 0, 1)
    h2[body] = 0.515
    s2[body] = s[body] * 0.86
    i = np.floor(h2 * 6).astype(int) % 6
    f = h2 * 6 - np.floor(h2 * 6)
    p = v2 * (1 - s2)
    q = v2 * (1 - f * s2)
    t = v2 * (1 - (1 - f) * s2)
    out = np.zeros_like(rgb)
    for k, (R, G, B) in enumerate(((v2, t, p), (q, v2, p), (p, v2, t), (p, q, v2), (t, p, v2), (v2, p, q))):
        m = i == k
        out[:, :, 0][m] = R[m]
        out[:, :, 1][m] = G[m]
        out[:, :, 2][m] = B[m]
    sel = edge | body
    rgb2 = rgb.copy()
    rgb2[sel] = out[sel]
    res = np.concatenate([rgb2, a[:, :, 3:4]], axis=2)
    return Image.fromarray((np.clip(res, 0, 1) * 255 + 0.5).astype(np.uint8))


def lift_smoke(im):
    a = np.asarray(im).astype(np.float32)
    rgb = a[:, :, :3]
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    grey = (mx - mn) < 48
    w = np.clip((mx - 72) / 40.0, 0, 1) * np.clip((190 - mx) / 30.0, 0, 1) * grey * 0.4
    tgt = np.array([214, 204, 190], np.float32)
    rgb = rgb + (tgt - rgb) * w[:, :, None]
    out = np.concatenate([rgb, a[:, :, 3:4]], axis=2)
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8))


PAINT = {"electric": electric_paint, "lift_smoke": lift_smoke}


def E(src, origin, rule, units, cap, dur, holds=None, loop=False, pick=None, ax="union", base="p80", paint=None,
      extra=None, snap=False, air=None):
    return dict(src=src, origin=origin, rule=rule, units=units, cap=cap, dur=dur, holds=holds, loop=loop, pick=pick,
                ax=ax, base=base, paint=paint, extra=extra or {}, snap=snap, air=air)


FX = {
    "fx.fire_blast":    E("fx2_fire_blast", "bottom", "fireball", 3.4, 110, 0.04, [1, 2, 2, 2, 3, 3, 3, 3], ax="foot",
                          snap=True),
    "fx.ground_fire":   E("fx2_ground_fire", "bottom", "unionw", 1.2, 180, 0.075, loop=True, ax="foot"),
    "fx.vehicle_blast": E("fx2_vehicle_blast", "bottom", "peakw", 4.5, 100, 0.05, [1, 1, 2, 2, 2, 3, 3, 3]),
    "fx.airburst":      E("fx2_airburst", "center", "peakmax", 2.2, 130, 0.045, [1, 1, 2, 2, 2, 2, 3, 3], ax="peak",
                          paint="lift_smoke"),
    "fx.water_plume":   E("fx2_water_plume", "bottom", "unionh", 3.0, 120, 0.05, [1, 1, 2, 2, 2, 2, 3, 3], ax="foot"),
    "fx.dirt_burst":    E("fx2_dirt_burst", "bottom", "peakmax", 2.2, 130, 0.045, [1, 1, 2, 2, 2, 2, 3, 3], ax="foot"),
    "fx.shock_ring":    E("fx2_shock_ring", "center", "unionw", 5.0, 100, 0.04, [1, 1, 1, 1, 1, 2, 2, 2]),
    "fx.smoke_column":  E("fx2_smoke_column", "bottom", "unionh", 3.5, 110, 0.1, [1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2],
                          ax="foot", snap=True),
    "fx.spark_shower":  E("fx2_spark_shower", "center", "unionmax", 1.6, 160, 0.04, [1, 1, 1, 2, 2, 2, 2, 2], ax="f0"),
    "fx.burst_wood":    E("fx2_burst_wood", "center", "peakmax", 1.6, 160, 0.045, [1, 1, 1, 2, 2, 2, 2, 2], ax="f0"),
    "fx.burst_stone":   E("fx2_burst_stone", "center", "peakmax", 1.6, 160, 0.045, [1, 1, 2, 2, 2, 2, 2], ax="f0",
                          pick=[1, 2, 3, 4, 5, 6, 7]),
    "fx.burst_metal":   E("fx2_burst_metal", "center", "peakmax", 1.6, 160, 0.045, [1, 1, 2, 2, 2, 2, 2], ax="f0",
                          pick=[1, 2, 3, 4, 5, 6, 7]),
    "fx.burst_canvas":  E("fx2_burst_canvas", "center", "peakmax", 1.6, 160, 0.05, [1, 1, 1, 2, 2, 2, 3, 3], ax="f0"),
    "fx.burst_sand":    E("fx2_burst_sand", "center", "peakmax", 1.6, 160, 0.045, [1, 1, 2, 2, 2, 2, 2], ax="f0",
                          pick=[1, 2, 3, 4, 5, 6, 7]),
    "fx.arc_hit":       E("fx2_arc_hit", "center", "peakmax", 1.0, 200, 0.035, [1, 1, 1, 1, 1, 1, 1, 1], ax="f0",
                          paint="electric"),
    "fx.arc_muzzle":    E("fx2_arc_muzzle", "left", "peakw", 0.6, 240, 0.03, pick=[0, 1, 2, 3], paint="electric"),
    "fx.zap_loop":      E("fx2_zap_loop", "center", "unionmax", 1.4, 180, 0.05, loop=True, paint="electric"),
    "fx.bolt_strike":   E("fx2_bolt_strike", "bottom", "unionh", 9.0, 100, 0.04, [2, 2, 2, 2, 1, 2, 2], ax="foot",
                          base="max", paint="electric", pick=[0, 1, 2, 3, 4, 5, 6],
                          snap=True, air=[0]),
    "fx.rocket_flame":  E("fx2_rocket_flame", "left", "peakw", 0.7, 240, 0.04, loop=True),
    "fx.trail_puff":    E("fx2_trail_puff", "center", "peakmax", 0.45, 200, 0.07, ax="f0"),
    "fx.flame_puff":    E("fx2_flame_puff", "center", "peakmax", 0.9, 200, 0.06, pick=[0, 1, 2, 3, 4, 6], ax="f0"),
    "fx.pilot":         E("fx2_pilot", "left", "peakw", 0.2, 240, 0.06, loop=True),
    "fx.steam_vent":    E("fx2_steam_vent", "bottom", "unionh", 1.5, 180, 0.06, [1, 1, 1, 1, 1, 1, 2, 2], ax="foot",
                          extra={"sustain": [2, 4]}),
    "fx.hit_dirt":      E("fx2_hit_dirt", "center", "peakmax", 0.6, 240, 0.04, [1, 1, 1, 1, 2, 2, 2, 2], ax="f0"),
    "fx.hit_stone":     E("fx2_hit_stone", "center", "peakmax", 0.6, 240, 0.04, [1, 1, 1, 1, 2, 2, 2, 2], ax="f0"),
    "fx.hit_wood":      E("fx2_hit_wood", "center", "peakmax", 0.6, 240, 0.04, [1, 1, 1, 1, 2, 2, 2, 2], ax="f0"),
    "fx.hit_metal":     E("fx2_hit_metal", "center", "peakmax", 0.6, 240, 0.035, [1, 1, 1, 1, 2, 2, 2, 2], ax="f0"),
    "fx.hit_water":     E("fx2_hit_water", "center", "peakmax", 0.6, 240, 0.04, [1, 1, 1, 1, 2, 2, 2, 2], ax="f0"),
    "fx.speedlines":    E("fx2_speedlines", "left", "peakw", 1.6, 200, 0.035),
    "fx.land_ring":     E("fx2_land_ring", "bottom", "unionw", 1.4, 200, 0.045, ax="foot"),
    "fx.skid":          E("fx2_skid", "bottom", "unionw", 1.2, 200, 0.05, ax="f0"),
}

STILLS = {
    "fx2_decals": (1, 4, {
        "decal.crater_a": (0, 0, "bottom", "w", 2.2, 160, {"squash": 0.5, "sink": 0.8}),
        "decal.crater_b": (0, 1, "bottom", "w", 1.5, 160, {"squash": 0.4, "sink": 0.8}),
        "decal.scorch":   (0, 2, "bottom", "w", 2.6, 160, {"squash": 0.45, "sink": 0.8}),
        "decal.crack":    (0, 3, "bottom", "w", 1.8, 160, {"squash": 0.36, "sink": 0.8, "thicken": 3}),
    }),
    "fx2_bolt_forks": (1, 3, {
        "fx.bolt_fork_a": (0, 0, "left", "bolt", 3.5, 200, {"paint": "electric"}),
        "fx.bolt_fork_b": (0, 1, "left", "bolt", 3.5, 200, {"paint": "electric"}),
        "fx.bolt_fork_c": (0, 2, "left", "bolt", 3.5, 200, {"paint": "electric"}),
    }),
    "fx2_ambient": (4, 2, {
        "amb.leaf_a":   (0, 0, "center", "max", 0.22, 240, {}),
        "amb.leaf_b":   (1, 0, "center", "max", 0.2, 240, {}),
        "amb.mote":     (2, 0, "center", "max", 0.09, 240, {}),
        "amb.spray":    (3, 0, "center", "max", 0.16, 240, {}),
        "amb.ember":    (0, 1, "center", "max", 0.11, 240, {}),
        "amb.sand":     (1, 1, "center", "max", 0.08, 240, {}),
        "amb.rain":     (2, 1, "center", "max", 0.36, 240, {}),
        "fx.sight_dot": (3, 1, "center", "max", 0.22, 240, {}),
    }, 116),
}
GROUPS = {"fx.bolt_fork": ["fx.bolt_fork_a", "fx.bolt_fork_b", "fx.bolt_fork_c"]}


def load_frames(name, origin, cut_source=False):
    p = PATHS.get(name)
    if not p or not os.path.exists(p):
        return None
    out = [clean_frame(f) for f in gif_frames(p)]
    if origin == "left" and cut_source:
        still = np.logical_and.reduce([np.asarray(f)[:, :, 3] > 0 for f in out])
        still[:, out[0].width // 4:] = False
        if still.sum() > 600:
            x1 = int(np.nonzero(still.any(axis=0))[0].max()) + 3
            for f in out:
                f.paste((0, 0, 0, 0), (0, 0, x1, f.height))
            print(f"  {name}: cut a still object left of x={x1}")
    return out


def measure(rule, origin, bbs, pb, blob, ux0, uy0, ux1, uy1):
    if rule == "fireball":
        return blob[2] - blob[0]
    if rule == "peakw":
        return pb[2] - ux0 if origin == "left" else pb[2] - pb[0]
    if rule == "peakh":
        return pb[3] - pb[1]
    if rule == "peakmax":
        return max(pb[2] - (ux0 if origin == "left" else pb[0]), pb[3] - pb[1])
    if rule == "unionw":
        return ux1 - ux0
    if rule == "unionh":
        return uy1 - uy0
    if rule == "unionmax":
        return max(ux1 - ux0, uy1 - uy0)
    raise ValueError(rule)


def make_anim(key, c):
    frames = load_frames(c["src"], c["origin"], c["extra"].pop("cut_source", False))
    if frames is None:
        print("fx2: no drawing yet for", key)
        return None
    if c["pick"]:
        frames = [frames[i] for i in c["pick"] if i < len(frames)]
    if c["paint"]:
        frames = [PAINT[c["paint"]](f) for f in frames]
    origin = c["origin"]
    als = [np.asarray(f)[:, :, 3] for f in frames]
    bbs = [bbox(np.asarray(f)) for f in frames]
    good = [b for b in bbs if b]
    ux0, uy0 = min(b[0] for b in good), min(b[1] for b in good)
    ux1, uy1 = max(b[2] for b in good), max(b[3] for b in good)
    areas = [int((al > 0).sum()) for al in als]
    pk = int(np.argmax(areas))
    pb = bbs[pk]
    blob = main_blob(als[pk])
    snapped, als_drawn = [], als
    if origin == "left":
        ax = ux0
        ys = []
        for al in als[:3]:
            band = al[:, ux0:ux0 + max(6, (ux1 - ux0) // 25)].astype(np.float64)
            if band.sum() > 0:
                ys.append((band.sum(axis=1) * np.arange(band.shape[0])).sum() / band.sum())
        ay = float(np.median(ys)) if ys else (uy0 + uy1) / 2
    else:
        if origin == "bottom":
            if c["base"] == "blob":
                ay = float(blob[3])
            elif c["base"] == "max":
                ay = float(uy1)
            else:
                ay = float(np.percentile([b[3] for b in good], 80))
            if c["snap"]:
                air = set(c["air"] or [])
                for i, al in enumerate(als):
                    b = base_row(al)
                    if b is None or i in air:
                        snapped.append(None)
                        continue
                    dy = int(round(ay - b))
                    snapped.append(dy)
                    if dy:
                        g = Image.new("RGBA", frames[i].size, (0, 0, 0, 0))
                        g.paste(frames[i], (0, dy))
                        frames[i] = g
                als = [np.asarray(f)[:, :, 3] for f in frames]
                bbs = [bbox(np.asarray(f)) for f in frames]
                good = [b for b in bbs if b]
                ux0, uy0 = min(b[0] for b in good), min(b[1] for b in good)
                ux1, uy1 = max(b[2] for b in good), max(b[3] for b in good)
                areas = [int((al > 0).sum()) for al in als]
                pk = int(np.argmax(areas))
                pb = bbs[pk]
                blob = main_blob(als[pk])
            for f in frames:
                f.paste((0, 0, 0, 0), (0, int(round(ay)), f.width, f.height))
            uy1 = min(uy1, int(round(ay)))
        if c["ax"] == "peak":
            cx, cy = (blob[0] + blob[2]) / 2, (blob[1] + blob[3]) / 2
        elif c["ax"] == "f0":
            b0 = next(b for b in bbs if b)
            cx, cy = (b0[0] + b0[2]) / 2, (b0[1] + b0[3]) / 2
        elif c["ax"] == "foot":
            band = sum(al[max(0, int(ay) - 14):int(ay)].sum(axis=0).astype(np.float64) for al in als_drawn)
            cx = float((band * np.arange(band.size)).sum() / band.sum()) if band.sum() > 0 else (ux0 + ux1) / 2
            cy = (uy0 + uy1) / 2
        else:
            cx, cy = (ux0 + ux1) / 2, (uy0 + uy1) / 2
        ax = cx
        if origin == "center":
            ay = cy
    px = measure(c["rule"], origin, bbs, pb, blob, ux0, uy0, ux1, uy1)
    ppm = min(c["cap"], px / c["units"])
    s = c["units"] * ppm / px
    x0, y0, x1, y1 = int(min(ux0, ax)), int(min(uy0, ay)), int(max(ux1, ax + 1)), int(max(uy1, ay + 1))
    imgs = [resize_rgba(grade(f.crop((x0, y0, x1, y1)), "fx", name=key), s) for f in frames]
    W, H = imgs[0].size
    ox, oy = (ax - x0) * s, (ay - y0) * s
    if origin == "left":
        ox = 0.0
    if origin == "bottom":
        oy = float(H)
    holds = c["holds"] or [1] * len(imgs)
    holds = holds[:len(imgs)] + [1] * max(0, len(imgs) - len(holds))
    seq = [i for i, h in enumerate(holds) for _ in range(h)]
    meta = {"loop": c["loop"], "origin": origin, **c["extra"]}
    meta["size"] = [round(W / ppm, 3), round(H / ppm, 3)]
    meta["src"] = len(imgs)
    print(f"  {key}: {len(imgs)} drawings, {len(seq)} steps x {c['dur']}s = {len(seq) * c['dur']:.2f}s, "
          f"{W}x{H}px @ {ppm:.0f} ppm = {W / ppm:.2f} x {H / ppm:.2f} u ({c['rule']} {c['units']} u, scale {s:.2f}), "
          f"origin {origin} at ({ox:.0f},{oy:.0f})")
    if snapped:
        print(f"    ground snap, atlas px moved down per drawing ('air' = left as drawn): "
              f"{' '.join('air' if d is None else format(d * s, '.0f') for d in snapped)}")
    return dict(key=key, imgs=imgs, anchors=[(ox, oy)] * len(imgs), ppm=ppm, dur=c["dur"], meta=meta, seq=seq)


def level_bolt(im):
    a = np.asarray(im)
    al = a[:, :, 3] > 24
    xs = np.nonzero(al.any(axis=0))[0]
    x0, x1 = int(xs.min()), int(xs.max())

    def end_y(xa, xb):
        rows = np.nonzero(al[:, xa:xb + 1].any(axis=1))[0]
        return float(rows.mean())
    k = max(4, (x1 - x0) // 80)
    yl, yr = end_y(x0, x0 + k), end_y(x1 - k, x1)
    ang = math.degrees(math.atan2(yr - yl, x1 - x0))
    if abs(ang) > 0.3:
        cx, cy = x0, yl
        im = im.rotate(ang, resample=Image.BICUBIC, center=(cx, cy), expand=False)
        a = np.asarray(im)
        al = a[:, :, 3] > 24
        xs = np.nonzero(al.any(axis=0))[0]
        x0, x1 = int(xs.min()), int(xs.max())
        yl = end_y(x0, x0 + k)
    return im, x0, x1, yl, ang


def make_stills():
    items = []
    for sheet, (cols, rows, keys, *rest) in STILLS.items():
        p = PATHS.get(sheet)
        if not p or not os.path.exists(p):
            print("fx2: no sheet yet for", sheet)
            continue
        src = Image.open(p).convert("RGBA")
        if rest:
            a = np.asarray(src).copy()
            al = a[:, :, 3].astype(np.float32)
            a[:, :, 3] = np.clip((al - rest[0]) * 255.0 / (230 - rest[0]), 0, 255).astype(np.uint8)
            a[a[:, :, 3] == 0, :3] = 0
            src = Image.fromarray(a)
        cells = grid_cells(src, cols, rows)
        for key, (col, row, origin, rule, units, cap, extra) in keys.items():
            im = cells.get((row, col))
            if im is None or bbox(np.asarray(im)) is None:
                print("fx2: empty cell for", key)
                continue
            if extra.get("paint"):
                im = PAINT[extra["paint"]](im)
            meta = {"loop": False, "origin": origin}
            if rule == "bolt":
                im, bx0, bx1, yl, ang = level_bolt(im)
                b = bbox(np.asarray(im))
                crop = im.crop((bx0, b[1], bx1 + 1, b[3]))
                px = bx1 + 1 - bx0
                ppm = min(cap, px / units)
                s = units * ppm / px
                img = resize_rgba(grade(crop, "fx", name=key), s)
                ox, oy = 0.0, (yl - b[1]) * s
                meta["len"] = round(img.width / ppm, 3)
                print(f"  {key}: levelled by {ang:.1f} deg, {img.width}x{img.height}px @ {ppm:.0f} ppm, "
                      f"len {meta['len']} u, left end at row {oy:.0f}")
            else:
                b = bbox(np.asarray(im), 24)
                crop = im.crop(b)
                px = {"w": crop.width, "h": crop.height, "max": max(crop.size)}[rule]
                ppm = min(cap, px / units)
                s = units * ppm / px
                sy = s
                sq = extra.get("squash")
                if sq and crop.height * s / ppm > sq:
                    sy = sq * ppm / crop.height
                g = grade(crop, "fx", name=key)
                if abs(sy - s) > 1e-6:
                    g = resize_rgba(g, s)
                    g = premul_resize(g, g.width, max(2, int(round(crop.height * sy))))
                    print(f"  {key}: pressed flat to {sq} u tall")
                    img = g
                else:
                    img = resize_rgba(g, s)
                if extra.get("thicken"):
                    k = extra["thicken"]
                    arr = np.asarray(img).copy()
                    arr[arr[:, :, 3] < 40, :3] = 255
                    rgb = Image.fromarray(arr[:, :, :3]).filter(ImageFilter.MinFilter(k))
                    al = img.getchannel("A").filter(ImageFilter.MaxFilter(k))
                    img = Image.merge("RGBA", (*rgb.split(), al))
                    print(f"  {key}: ink widened ({k}px)")
                if origin == "bottom":
                    ox, oy = img.width / 2, float(img.height)
                else:
                    ox, oy = img.width / 2, img.height / 2
                print(f"  {key}: {img.width}x{img.height}px @ {ppm:.0f} ppm = {img.width / ppm:.2f} x "
                      f"{img.height / ppm:.2f} u, origin {origin}")
            meta["size"] = [round(img.width / ppm, 3), round(img.height / ppm, 3)]
            if "sink" in extra:
                meta["sink"] = extra["sink"]
            meta["src"] = 1
            items.append(dict(key=key, imgs=[img], anchors=[(ox, oy)], ppm=ppm, dur=1.0, meta=meta, seq=[0]))
    return items


def premul_resize(im, w, h):
    a = np.asarray(im).astype(np.float32) / 255.0
    a[:, :, :3] *= a[:, :, 3:4]
    ch = [np.asarray(Image.fromarray(a[:, :, i]).resize((w, h), Image.LANCZOS)) for i in range(4)]
    b = np.stack(ch, axis=2)
    al = np.clip(b[:, :, 3:4], 0, 1)
    rgb = np.where(al > 1e-4, b[:, :, :3] / np.maximum(al, 1e-4), 0)
    return Image.fromarray((np.concatenate([np.clip(rgb, 0, 1), al], axis=2) * 255 + 0.5).astype(np.uint8))


def pack_sheets(items, anims):
    groups, cur = [], []
    for it in sorted(items, key=lambda it: -max(f.height for f in it["imgs"])):
        trial = Sheet("t", MAXSHEET)
        for x in cur + [it]:
            trial.add(x["key"], x["imgs"], x["anchors"], x["ppm"], x["dur"], x["meta"])
        rects = [(k, i, f) for k, fr, *_ in trial.items for i, f in enumerate(fr)]
        _, _, H = trial.layout(rects, MAXSHEET)
        if H > MAXSHEET and cur:
            groups.append(cur)
            cur = [it]
        else:
            cur.append(it)
    if cur:
        groups.append(cur)
    sheets = {}
    for gi, g in enumerate(groups):
        name = BASE if gi == 0 else f"{BASE}_{gi + 1}"
        sh = Sheet(name, MAXSHEET)
        for x in g:
            sh.add(x["key"], x["imgs"], x["anchors"], x["ppm"], x["dur"], x["meta"])
        sheets[name] = sh.pack(anims)
    for gi in range(len(groups) + 1, 6):
        for suf in ("", "@half"):
            p = os.path.join(OUT, "atlas", f"{BASE}_{gi}{suf}.webp")
            if os.path.exists(p):
                os.remove(p)
    for x in items:
        a = anims[x["key"]]
        fr = a["frames"]
        a["frames"] = [fr[i] for i in x["seq"]]
    return sheets


def pack_fx():
    items = [it for it in (make_anim(k, v) for k, v in FX.items()) if it]
    items += make_stills()
    anims = {}
    sheets = pack_sheets(items, anims)
    for gkey, members in GROUPS.items():
        if all(m in anims for m in members):
            a = dict(anims[members[0]])
            a["frames"] = [anims[m]["frames"][0] for m in members]
            a["src"] = len(members)
            a["len"] = [anims[m]["len"] for m in members]
            a["size"] = [max(anims[m]["size"][0] for m in members), max(anims[m]["size"][1] for m in members)]
            if len({anims[m]["ppm"] for m in members}) > 1:
                print("  warning:", gkey, "members differ in ppm; the group uses the first one's")
            anims[gkey] = a
    order = list(FX) + [k for s in STILLS.values() for k in s[2]] + list(GROUPS)
    anims = {k: anims[k] for k in order if k in anims}
    os.makedirs(os.path.join(DATA, "atlas"), exist_ok=True)
    json.dump({"sheets": sheets, "anims": anims}, open(os.path.join(DATA, "atlas", "fx2.json"), "w"), indent=1)
    print("fx2", sheets, len(anims), "entries")


_atlas, _sheets = {}, {}


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def atlas_anim(key):
    for g in ("fx2", "hero", "fx"):
        if g not in _atlas:
            p = os.path.join(DATA, "atlas", g + ".json")
            _atlas[g] = json.load(open(p)) if os.path.exists(p) else {"anims": {}}
        if key in _atlas[g]["anims"]:
            return _atlas[g]["anims"][key]
    return None


def atlas_frames(key, unique=False):
    a = atlas_anim(key)
    if not a:
        return None, None
    if a["sheet"] not in _sheets:
        _sheets[a["sheet"]] = Image.open(os.path.join(OUT, "atlas", a["sheet"] + ".webp")).convert("RGBA")
    sh = _sheets[a["sheet"]]
    fr = a["frames"]
    if unique:
        seen, keep = set(), []
        for r in fr:
            if tuple(r) not in seen:
                seen.add(tuple(r))
                keep.append(r)
        fr = keep
    return [(sh.crop((x, y, x + w, y + h)), ox, oy) for x, y, w, h, ox, oy in fr], a


def scaled(im, f):
    return resize_rgba(im, f) if abs(f - 1) > 1e-3 else im


def hero_sprite(ppu):
    fr, a = atlas_frames("hero.idle")
    if fr is None:
        return None
    im, ox, oy = fr[0]
    f = ppu / a["ppm"]
    return scaled(im, f), ox * f, oy * f


def paste(canvas, im, x, y):
    canvas.alpha_composite(im, (int(round(x)), int(round(y))))


def draw_at(canvas, key_or_frames, i, x, y, ppu, flip=False):
    fr, a = key_or_frames if isinstance(key_or_frames, tuple) else atlas_frames(key_or_frames)
    im, ox, oy = fr[min(i, len(fr) - 1)]
    f = ppu / a["ppm"]
    s = scaled(im, f)
    if flip:
        s = s.transpose(Image.FLIP_LEFT_RIGHT)
        ox = im.width - ox
    paste(canvas, s, x - ox * f, y - oy * f)


INTENDED = {"fx.fire_blast": ("fireball 3.4 wide", "w", 3.4), "fx.ground_fire": ("1.2 wide, loop", "w", 1.2),
            "fx.vehicle_blast": ("4.5 wide", "w", 4.5), "fx.airburst": ("2.2", "w", 2.2),
            "fx.water_plume": ("3 tall", "h", 3.0), "fx.dirt_burst": ("2.2", "h", 2.2),
            "fx.shock_ring": ("5 wide", "w", 5.0), "fx.smoke_column": ("3.5 tall", "h", 3.5),
            "fx.spark_shower": ("1.6", "w", 1.6), "fx.bolt_strike": ("9 tall", "h", 9.0)}
SHOW_Y = {"fx.airburst": 2.6, "fx.shock_ring": 0.0, "fx.spark_shower": 1.4}


def explosions_preview(ppu=55.7, name="fx2_explosions.png", keys=None):
    keys = keys or ["fx.fire_blast", "fx.ground_fire", "fx.vehicle_blast", "fx.smoke_column", "fx.airburst",
                    "fx.water_plume", "fx.dirt_burst", "fx.shock_ring", "fx.spark_shower"]
    hero = hero_sprite(ppu)
    rows = []
    for key in keys:
        fr, a = atlas_frames(key, unique=True)
        if fr is None:
            continue
        f = ppu / a["ppm"]
        cw = max(int(a["size"][0] * ppu) + 14, int(1.2 * ppu))
        above = max(oy for _, ox, oy in fr) * f
        below = max(im.height - oy for im, ox, oy in fr) * f
        top = max(above + SHOW_Y.get(key, 0) * ppu, 1.7 * ppu) + 26
        rows.append((key, a, fr, f, cw, top, below))
    if not rows:
        return
    lab = 190
    hero_w = int(1.4 * ppu)
    W = max(lab + hero_w + len(r[2]) * r[4] for r in rows) + 20
    H = sum(int(r[5] + max(r[6] - SHOW_Y.get(r[0], 0) * ppu, 0) + 0.6 * ppu) + 16 for r in rows) + 10
    canvas = Image.new("RGBA", (W, int(H)), (54, 66, 66, 255))
    d = ImageDraw.Draw(canvas)
    fnt, sm = font(max(12, int(ppu / 4.2))), font(max(10, int(ppu / 5.5)))
    y = 10
    for key, a, fr, f, cw, top, below in rows:
        g = y + top
        rh = int(top + max(below - SHOW_Y.get(key, 0) * ppu, 0) + 0.6 * ppu)
        d.rectangle((0, g, W, y + rh), fill=(92, 76, 60, 255))
        d.line((0, g, W, g), fill=(240, 220, 170, 255), width=1)
        label, axis, units = INTENDED.get(key, ("", "w", 0))
        d.text((6, y + 4), key, fill=(255, 255, 255, 255), font=fnt)
        d.text((6, y + 4 + fnt.size + 4), f"{a['origin']}  {label}", fill=(220, 214, 200, 255), font=sm)
        n_steps = len(a["frames"])
        d.text((6, y + 8 + fnt.size + 2 * sm.size), f"{a['src']} drawings, {n_steps * a['dur']:.2f} s"
               + (" loop" if a.get("loop") else ""), fill=(220, 214, 200, 255), font=sm)
        if hero:
            him, hox, hoy = hero
            paste(canvas, him, lab + 4 + hero_w / 2 - hox, g - hoy)
        areas = [int((np.asarray(im)[:, :, 3] > 0).sum()) for im, _, _ in fr]
        pk = int(np.argmax(areas))
        for i, (im, ox, oy) in enumerate(fr):
            cx = lab + hero_w + i * cw + cw / 2
            ay = g - SHOW_Y.get(key, 0) * ppu
            s = scaled(im, f)
            paste(canvas, s, cx - ox * f, ay - oy * f)
            d.text((cx - cw / 2 + 3, g + 3), str(i), fill=(240, 220, 170, 255), font=sm)
            if i == pk and units:
                if axis == "w":
                    yy = g + 0.35 * ppu
                    d.line((cx - units * ppu / 2, yy, cx + units * ppu / 2, yy), fill=(255, 120, 120, 255), width=2)
                    for xx in (cx - units * ppu / 2, cx + units * ppu / 2):
                        d.line((xx, yy - 5, xx, yy + 5), fill=(255, 120, 120, 255), width=2)
                else:
                    xx = cx + cw / 2 - 5
                    y0 = ay if a["origin"] == "bottom" else ay - units * ppu / 2
                    d.line((xx, y0, xx, y0 - units * ppu), fill=(255, 120, 120, 255), width=2)
                    for yy in (y0, y0 - units * ppu):
                        d.line((xx - 5, yy, xx + 5, yy), fill=(255, 120, 120, 255), width=2)
        y += rh + 16
    canvas.convert("RGB").save(os.path.join(PREVIEW, name))
    print("preview", name, canvas.size)


def frames_grid(keys, ppu, title_w=200, bg=(54, 66, 66, 255), name=None, ground=True):
    rows = []
    for key in keys:
        fr, a = atlas_frames(key, unique=True)
        if fr is None:
            continue
        f = ppu / a["ppm"]
        rows.append((key, a, fr, f))
    if not rows:
        return None
    cw = max(int(max(im.width for im, _, _ in r[2]) * r[3]) for r in rows) + 18
    W = title_w + cw * max(len(r[2]) for r in rows) + 10
    H = sum(max(int(max(im.height for im, _, _ in r[2]) * r[3]) + 20, 56) + 10 for r in rows) + 20
    canvas = Image.new("RGBA", (W, H), bg)
    d = ImageDraw.Draw(canvas)
    fnt, sm = font(15), font(12)
    y = 10
    for key, a, fr, f in rows:
        rh = max(int(max(im.height for im, _, _ in fr) * f) + 20, 56)
        d.text((6, y + 2), key, fill=(255, 255, 255, 255), font=fnt)
        d.text((6, y + 22), f"{a['origin']} {a['size'][0]}x{a['size'][1]}u", fill=(210, 210, 200, 255), font=sm)
        d.text((6, y + 38), f"{a['src']} drw, {len(a['frames']) * a['dur']:.2f}s" + (" loop" if a.get("loop") else ""),
               fill=(210, 210, 200, 255), font=sm)
        for i, (im, ox, oy) in enumerate(fr):
            x = title_w + i * cw
            s = scaled(im, f)
            d.rectangle((x, y + 6, x + s.width, y + 6 + s.height), outline=(84, 98, 96, 255))
            if a.get("origin") == "bottom" and ground:
                d.line((x - 4, y + 6 + oy * f, x + s.width + 4, y + 6 + oy * f), fill=(240, 220, 170, 255))
            paste(canvas, s, x, y + 6)
            X, Y = x + ox * f, y + 6 + oy * f
            d.line((X - 4, Y, X + 4, Y), fill=(120, 255, 255, 255))
            d.line((X, Y - 4, X, Y + 4), fill=(120, 255, 255, 255))
        y += rh + 10
    if name:
        canvas.convert("RGB").save(os.path.join(PREVIEW, name))
        print("preview", name, canvas.size)
    return canvas


def bolt_layers(P, Q, ppu, rng, thick=1.0, pieces=None):
    pieces = pieces or [atlas_frames(k) for k in ("fx.bolt_fork_a", "fx.bolt_fork_b", "fx.bolt_fork_c")]
    pieces = [p for p in pieces if p[0]]
    (px_, py_), (qx, qy) = P, Q
    L = math.hypot(qx - px_, qy - py_)
    pts = [P]
    n = 1 if L < 3.2 * ppu else 2
    for k in range(1, n):
        t = k / n
        nx, ny = -(qy - py_) / L, (qx - px_) / L
        j = rng.uniform(-0.12, 0.12) * L
        pts.append((px_ + (qx - px_) * t + nx * j, py_ + (qy - py_) * t + ny * j))
    pts.append(Q)
    return [(pts[i], pts[i + 1], rng.choice(pieces), thick) for i in range(len(pts) - 1)]


def draw_piece(layer, A, B, piece, thick, ppu, flipy=False):
    (fr, a) = piece
    im, ox, oy = fr[0]
    L = math.hypot(B[0] - A[0], B[1] - A[1])
    f = ppu / a["ppm"]
    sx = L / max(1, im.width)
    sy = f * thick
    s = im.resize((max(2, int(round(im.width * sx))), max(2, int(round(im.height * sy)))), Image.BICUBIC)
    oy2 = oy * sy
    if flipy:
        s = s.transpose(Image.FLIP_TOP_BOTTOM)
        oy2 = s.height - oy2
    ang = math.degrees(math.atan2(B[1] - A[1], B[0] - A[0]))
    R = s.width + s.height + 4
    pad = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
    cx, cy = pad.width // 2, pad.height // 2
    pad.alpha_composite(s, (cx, int(round(cy - oy2))))
    r = pad.rotate(-ang, resample=Image.BICUBIC, center=(cx, cy))
    layer.alpha_composite(r, (int(round(A[0] - cx)), int(round(A[1] - cy))))


def glow_of(core, radius, color, strength):
    al = core.split()[3].filter(ImageFilter.GaussianBlur(radius))
    a = np.asarray(al).astype(np.float32) / 255.0 * strength
    g = np.zeros((core.height, core.width, 3), np.float32)
    for i in range(3):
        g[:, :, i] = a * color[i]
    return g


def add_light(canvas, glow):
    base = np.asarray(canvas.convert("RGB")).astype(np.float32)
    out = np.clip(base + glow, 0, 255).astype(np.uint8)
    return Image.fromarray(out).convert("RGBA")


def arc_scene(bg, ppu, rng, nodes, muzzle, flash=0.04):
    canvas = bg.copy()
    core = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    pts = [muzzle] + nodes
    for i in range(len(pts) - 1):
        for A, B, piece, th in bolt_layers(pts[i], pts[i + 1], ppu, rng, thick=0.8 if i else 1.0):
            draw_piece(core, A, B, piece, th, ppu, flipy=rng.random() < 0.5)
            if rng.random() < 0.7:
                M = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
                ang = math.atan2(B[1] - A[1], B[0] - A[0]) + rng.choice((-1, 1)) * rng.uniform(0.5, 0.9)
                ln = math.hypot(B[0] - A[0], B[1] - A[1]) * rng.uniform(0.18, 0.3)
                draw_piece(core, M, (M[0] + math.cos(ang) * ln, M[1] + math.sin(ang) * ln), piece, th * 0.45, ppu)
    glow = glow_of(core, 0.22 * ppu, (90, 200, 255), 0.85) + glow_of(core, 0.06 * ppu, (190, 150, 255), 0.9)
    canvas = add_light(canvas, glow)
    canvas.alpha_composite(core)
    if flash:
        canvas = add_light(canvas, np.full((canvas.height, canvas.width, 3), 255 * flash, np.float32))
    hit, ha = atlas_frames("fx.arc_hit")
    if hit:
        for nd in nodes:
            spot = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            ImageDraw.Draw(spot).ellipse((nd[0] - 0.25 * ppu, nd[1] - 0.25 * ppu, nd[0] + 0.25 * ppu, nd[1] + 0.25 * ppu),
                                         fill=(255, 255, 255, 255))
            canvas = add_light(canvas, glow_of(spot, 0.25 * ppu, (110, 210, 255), 0.8))
            draw_at(canvas, (hit, ha), 2, nd[0], nd[1], ppu)
    mz = atlas_frames("fx.arc_muzzle")
    if mz[0]:
        im, ox, oy = mz[0][2]
        f = ppu / mz[1]["ppm"]
        s = scaled(im, f)
        ang = math.degrees(math.atan2(nodes[0][1] - muzzle[1], nodes[0][0] - muzzle[0]))
        R = s.width + s.height + 4
        pad = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        cx, cy = pad.width // 2, pad.height // 2
        pad.alpha_composite(s, (cx, int(round(cy - oy * f))))
        r = pad.rotate(-ang, resample=Image.BICUBIC, center=(cx, cy))
        canvas.alpha_composite(r, (int(round(muzzle[0] - cx)), int(round(muzzle[1] - cy))))
    return canvas


def electric_preview():
    ppu = 111.4
    parts = frames_grid(["fx.arc_hit", "fx.arc_muzzle", "fx.zap_loop", "fx.bolt_fork_a", "fx.bolt_fork_b",
                         "fx.bolt_fork_c"], ppu, bg=(30, 34, 52, 255))
    strike = frames_grid(["fx.bolt_strike"], 40, bg=(30, 34, 52, 255))
    rng = random.Random(7)
    scenes = []
    mockA = Image.open(os.path.join(PREVIEW, "bg2_mock_A_844x390.png")).convert("RGBA")
    dark = Image.new("RGBA", mockA.size, (22, 26, 44, 255))
    dd = ImageDraw.Draw(dark)
    for i in range(0, dark.height, 2):
        c = int(22 + 18 * i / dark.height)
        dd.line((0, i, dark.width, i), fill=(c, c + 4, c + 24, 255))
    dd.rectangle((0, 312, dark.width, dark.height), fill=(40, 40, 54, 255))
    ppu_p = 55.7
    g = 310
    hero = hero_sprite(ppu_p)
    for bg in (dark, mockA):
        b = bg.copy()
        if bg is dark:
            if hero:
                him, hox, hoy = hero
                paste(b, him, 150 - hox, g - hoy)
            mz = (150 + 0.656 * ppu_p, g - 0.941 * ppu_p)
            nodes = [(mz[0] + 5.2 * ppu_p, g - 0.9 * ppu_p), (mz[0] + 7.8 * ppu_p, g - 2.6 * ppu_p),
                     (mz[0] + 10.6 * ppu_p, g - 1.1 * ppu_p)]
        else:
            mz = (404, 254)
            nodes = [(585, 262), (506, 165), (716, 262)]
        for k in range(2):
            scenes.append(arc_scene(b, ppu_p, rng, nodes, mz))
    st = []
    fr, a = atlas_frames("fx.bolt_strike", unique=True)
    if fr:
        for bg in (dark, mockA):
            b = bg.copy()
            for i, x in ((1, 200), (2, 420), (4, 640)):
                spot = Image.new("RGBA", b.size, (0, 0, 0, 0))
                ImageDraw.Draw(spot).ellipse((x - 1.2 * ppu_p, g - 0.4 * ppu_p, x + 1.2 * ppu_p, g + 0.4 * ppu_p),
                                             fill=(255, 255, 255, 255))
                b = add_light(b, glow_of(spot, 0.5 * ppu_p, (120, 200, 255), 0.7))
                draw_at(b, (fr, a), i, x, g, ppu_p)
            st.append(b)
    W = max(parts.width, strike.width, 2 * mockA.width + 30)
    H = parts.height + strike.height + 2 * (mockA.height + 10) + 2 * (mockA.height + 10) + 80
    canvas = Image.new("RGBA", (W, H), (40, 40, 40, 255))
    d = ImageDraw.Draw(canvas)
    fnt = font(16)
    y = 0
    canvas.paste(parts, (0, y))
    y += parts.height
    canvas.paste(strike, (0, y))
    y += strike.height + 10
    d.text((8, y), "procedural arc (fork pieces stretched node to node, glow + core, arc_hit at nodes, arc_muzzle, "
           "4% flash), phone scale, two re-jitters", fill=(255, 255, 255, 255), font=fnt)
    y += 24
    for r in range(2):
        for c in range(2):
            canvas.paste(scenes[r * 2 + c], (c * (mockA.width + 30), y))
        y += mockA.height + 10
    d.text((8, y), "fx.bolt_strike at phone scale: full bolt, ground flash, flicker (with a ground glow sprite)",
           fill=(255, 255, 255, 255), font=fnt)
    y += 24
    for c, b in enumerate(st):
        canvas.paste(b, (c * (mockA.width + 30), y))
    canvas.convert("RGB").save(os.path.join(PREVIEW, "fx2_electric.png"))
    print("preview fx2_electric.png", canvas.size)


def debris_preview():
    ppu = 111.4
    keys = ["fx.burst_wood", "fx.burst_stone", "fx.burst_metal", "fx.burst_canvas", "fx.burst_sand",
            "fx.hit_dirt", "fx.hit_stone", "fx.hit_wood", "fx.hit_metal", "fx.hit_water",
            "fx.rocket_flame", "fx.trail_puff", "fx.flame_puff", "fx.pilot", "fx.steam_vent", "fx.sight_dot",
            "fx.speedlines", "fx.land_ring", "fx.skid"]
    grid = frames_grid(keys, ppu)
    mock = Image.open(os.path.join(PREVIEW, "bg2_mock_A_844x390.png")).convert("RGBA")
    ppu_p, g = 55.7, 308
    scene = mock.copy()
    for key, x in (("decal.crater_a", 120), ("decal.scorch", 330), ("decal.crater_b", 560), ("decal.crack", 740)):
        fr, a = atlas_frames(key)
        if fr:
            draw_at(scene, (fr, a), 0, x, g + a.get("sink", 0) * a["size"][1] * ppu_p, ppu_p)
    zoom = scene.resize((scene.width * 2, scene.height * 2), Image.LANCZOS)
    W = max(grid.width, zoom.width)
    canvas = Image.new("RGBA", (W, grid.height + scene.height + zoom.height + 60), (40, 40, 40, 255))
    d = ImageDraw.Draw(canvas)
    canvas.paste(grid, (0, 0))
    y = grid.height + 10
    d.text((8, y), "decals on the path at phone scale, lowered by their 'sink' (crater_a, scorch, crater_b, crack), and at 2x",
           fill=(255, 255, 255, 255),
           font=font(16))
    canvas.paste(scene, (0, y + 24))
    canvas.paste(zoom, (0, y + 34 + scene.height))
    canvas.convert("RGB").save(os.path.join(PREVIEW, "fx2_debris_impacts.png"))
    print("preview fx2_debris_impacts.png", canvas.size)


def ambient_preview():
    ppu = 55.7
    rng = random.Random(3)
    sets = [("bg2_mock_A_844x390.png", "forest: leaves, motes", [("amb.leaf_a", 7), ("amb.leaf_b", 6), ("amb.mote", 18)]),
            ("bg2_mock_B_844x390.png", "river: spray, motes", [("amb.spray", 14), ("amb.mote", 8)]),
            ("bg2_mock_A_844x390.png", "camp/shore stand-in: embers, sand, rain", [("amb.ember", 14), ("amb.sand", 12),
                                                                                    ("amb.rain", 22)])]
    panels = []
    for fn, label, plist in sets:
        bg = Image.open(os.path.join(PREVIEW, fn)).convert("RGBA")
        lay = Image.new("RGBA", bg.size, (0, 0, 0, 0))
        for key, n in plist:
            fr, a = atlas_frames(key)
            if not fr:
                continue
            im, ox, oy = fr[0]
            f = ppu / a["ppm"]
            for _ in range(n):
                sc = rng.uniform(0.8, 1.2)
                s = scaled(im, f * sc)
                if key == "amb.rain":
                    s = s.rotate(-12, resample=Image.BICUBIC, expand=True)
                elif key != "amb.mote":
                    s = s.rotate(rng.uniform(0, 360), resample=Image.BICUBIC, expand=True)
                alpha = rng.uniform(0.6, 0.9)
                arr = np.asarray(s).copy()
                arr[:, :, 3] = (arr[:, :, 3] * alpha).astype(np.uint8)
                s = Image.fromarray(arr)
                x, y = rng.uniform(20, bg.width - 20), rng.uniform(20, 330)
                lay.alpha_composite(s, (int(x - s.width / 2), int(y - s.height / 2)))
        bg.alpha_composite(lay)
        panels.append((label, bg))
    keys = list(STILLS["fx2_ambient"][2])
    cell = 120
    strip = Image.new("RGBA", (cell * len(keys), cell * 2), (0, 0, 0, 0))
    for i, key in enumerate(keys):
        fr, a = atlas_frames(key)
        if not fr:
            continue
        im, ox, oy = fr[0]
        for r, col in enumerate(((36, 40, 46, 255), (214, 206, 186, 255))):
            ImageDraw.Draw(strip).rectangle((i * cell, r * cell, (i + 1) * cell - 1, (r + 1) * cell - 1), fill=col)
            s = scaled(im, min(1.0, 90 / max(im.size)))
            paste(strip, s, i * cell + cell / 2 - s.width / 2, r * cell + cell / 2 - s.height / 2)
            if r == 0:
                ImageDraw.Draw(strip).text((i * cell + 4, 2), key, fill=(255, 255, 255, 255), font=font(11))
    W = max(p.width for _, p in panels) * 2 + 30
    H = (panels[0][1].height + 30) * 2 + strip.height + 40
    canvas = Image.new("RGBA", (W, H), (40, 40, 40, 255))
    d = ImageDraw.Draw(canvas)
    for i, (label, p) in enumerate(panels):
        x, y = (i % 2) * (p.width + 30), (i // 2) * (p.height + 30)
        d.text((x + 6, y + 4), label + " (phone scale)", fill=(255, 255, 255, 255), font=font(14))
        canvas.paste(p, (x, y + 22))
    x, y = panels[0][1].width + 30, panels[0][1].height + 30 + 22
    canvas.paste(strip.resize((min(strip.width, panels[0][1].width), int(strip.height * min(1, panels[0][1].width /
                                                                                          strip.width)))), (x, y))
    canvas.convert("RGB").save(os.path.join(PREVIEW, "fx2_ambient.png"))
    print("preview fx2_ambient.png", canvas.size)


def timing_gif(ppu=40.0, step=0.04):
    pw, ph = int(6.5 * ppu), int(10.5 * ppu)
    g = ph - int(0.9 * ppu)
    hero = hero_sprite(ppu)
    total = 2.6
    n = int(total / step)
    rng = random.Random(11)

    def frame_at(key, t, loop=None):
        a = atlas_anim(key)
        if not a:
            return None
        k = int(t / a["dur"])
        if a.get("loop") or loop:
            k %= len(a["frames"])
        elif k >= len(a["frames"]):
            return None
        return k

    titles = ["fire_blast + ground_fire", "vehicle_blast + smoke_column", "dirt_burst + shock_ring", "water_plume",
              "bolt_strike", "arc chain"]
    panels_bg = []
    for i in range(6):
        p = Image.new("RGBA", (pw, ph), (58, 72, 74, 255) if i != 4 else (26, 30, 48, 255))
        d = ImageDraw.Draw(p)
        if i == 3:
            d.rectangle((0, g, pw, ph), fill=(52, 104, 120, 255))
        else:
            d.rectangle((0, g, pw, ph), fill=(92, 76, 60, 255))
        d.line((0, g, pw, g), fill=(240, 220, 170, 255))
        d.text((4, 4), titles[i], fill=(255, 255, 255, 255), font=font(12))
        if hero:
            him, hox, hoy = hero
            paste(p, him, int(0.6 * ppu) - hox, g - hoy)
        panels_bg.append(p)
    out = []
    cx = pw / 2 + 0.4 * ppu
    for fi in range(n):
        t = fi * step
        frames = []
        for i in range(6):
            p = panels_bg[i].copy()
            if i == 0:
                fb = atlas_anim("fx.fire_blast")
                L = len(fb["frames"]) * fb["dur"] if fb else 0
                if t > L * 0.55:
                    for dx in (-0.55, 0.55):
                        k = frame_at("fx.ground_fire", t + dx)
                        if k is not None:
                            draw_at(p, "fx.ground_fire", k, cx + dx * ppu, g, ppu)
                k = frame_at("fx.fire_blast", t)
                if k is not None:
                    draw_at(p, "fx.fire_blast", k, cx, g, ppu)
            elif i == 1:
                vb = atlas_anim("fx.vehicle_blast")
                L = len(vb["frames"]) * vb["dur"] if vb else 0
                k = frame_at("fx.smoke_column", t - L * 0.6)
                if t > L * 0.6 and k is not None:
                    draw_at(p, "fx.smoke_column", k, cx, g, ppu)
                k = frame_at("fx.vehicle_blast", t)
                if k is not None:
                    draw_at(p, "fx.vehicle_blast", k, cx, g, ppu)
            elif i == 2:
                k = frame_at("fx.shock_ring", t)
                if k is not None:
                    draw_at(p, "fx.shock_ring", k, cx, g, ppu)
                k = frame_at("fx.dirt_burst", t)
                if k is not None:
                    draw_at(p, "fx.dirt_burst", k, cx, g, ppu)
            elif i == 3:
                k = frame_at("fx.water_plume", t)
                if k is not None:
                    draw_at(p, "fx.water_plume", k, cx, g, ppu)
            elif i == 4:
                k = frame_at("fx.bolt_strike", t)
                if k is not None:
                    draw_at(p, "fx.bolt_strike", k, cx, g, ppu)
            else:
                tt = t % 0.25
                if tt < 0.12:
                    seed = int(t / (2 / 60))
                    nodes = [(cx + 0.9 * ppu, g - 1.0 * ppu), (cx + 1.9 * ppu, g - 2.8 * ppu),
                             (cx - 0.2 * ppu, g - 4.6 * ppu)]
                    p = arc_scene(p, ppu, random.Random(seed), nodes, ((0.6 + 0.656) * ppu, g - 0.941 * ppu),
                                  flash=0.0)
            frames.append(p)
        row = Image.new("RGB", (pw * 6 + 25, ph), (30, 30, 30))
        for i, p in enumerate(frames):
            row.paste(p.convert("RGB"), (i * (pw + 5), 0))
        out.append(row)
    pal = [f.quantize(colors=192, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in out]
    pal[0].save(os.path.join(PREVIEW, "fx2_timing.gif"), save_all=True, append_images=pal[1:],
                duration=int(step * 1000), loop=0, optimize=False)
    print("preview fx2_timing.gif", out[0].size, len(out), "frames")


def previews():
    os.makedirs(PREVIEW, exist_ok=True)
    explosions_preview()
    explosions_preview(111.4, "fx2_explosions_2x.png")
    explosions_preview(30, "fx2_bolt_strike.png", keys=["fx.bolt_strike"])
    electric_preview()
    debris_preview()
    ambient_preview()
    timing_gif()


def main():
    steps = [a for a in sys.argv[1:] if not a.startswith("--")] or ["fx", "preview"]
    if "fx" in steps:
        pack_fx()
    if "preview" in steps:
        previews()


if __name__ == "__main__":
    main()
