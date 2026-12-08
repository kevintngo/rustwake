#!/usr/bin/env python3
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from packlib import Sheet, bbox, cut, gif_frames, resize_rgba

try:
    from gradelib import grade
except ImportError:
    def grade(img, *a, **k): return img
GRADE_ROLE = {"boss": "boss", "captive": "captive"}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art-src", "chars")
JSON_DIR = os.path.join(ROOT, "src", "data", "atlas")
PREVIEW = os.path.join(ROOT, "art-src", "preview")
CHECK = os.path.join(SRC, "packcheck")
MAX_SHEET = 4096

from gradelib import ARMY_PAINT, army_tone
ENEMY_PAINT = ARMY_PAINT
RECOLOUR = ("rifleman", "rusher", "shield", "grenadier", "para", "nest", "boss")

KINDS = {
    "rifleman": ("enemies", 1.45, 160, "walk", 1.0),
    "rusher": ("enemies", 1.40, 160, "run", 0.97),
    "shield": ("enemies", 1.75, 160, "walk", 1.0),
    "grenadier": ("enemies", 1.45, 160, "walk", 1.0),
    "para": ("enemies", 3.2, 140, "descend", 1.0),
    "nest": ("enemies", 1.5, 160, "fire", 1.0),
    "captive": ("enemies", 1.4, 160, "run", 0.97),
    "boss": ("boss", 5.0, 96, "drive", 1.0),
}
HELMETED = ("rifleman", "shield", "grenadier", "nest")

A = dict
ALL = None
ANIMS = {
    "rifleman.walk": A(loop=True, dur=0.1, anchor="loop", drift=0.8, speed=1.6, stand=ALL),
    "rifleman.idle": A(loop=True, dur=0.12, anchor="loop", drift=0, stand=ALL),
    "rifleman.shoot": A(loop=False, dur=0.15, anchor="fixed", fire=3, muzzle=0, muzzle_frames=[1, 2, 3], stand=ALL),
    "rifleman.hurt": A(loop=False, dur=0.06, anchor="fixed", stand=[0, 6, 7], head=[0, 5, 6, 7]),
    "rifleman.death": A(loop=False, dur=0.1, anchor="fixed", ground=[0, 7], stand=[0]),
    "rifleman.bonk": A(loop=False, loop_from=3, dur=0.11, anchor="sit", ground=[3, 4, 5, 6, 7], scale="area",
                       area_k=0.86),
    "rifleman.tumble": A(loop=True, dur=0.05, anchor="center", scale="area", area_k=0.80),
    "rusher.run": A(loop=True, dur=0.06, anchor="loop", drift=0.8, speed=5.5, stand=ALL),
    "rusher.idle": A(rel=(None, 1.0), loop=True, dur=0.11, anchor="loop", drift=0, stand=ALL),
    "rusher.attack": A(loop=False, dur=0.1, anchor="fixed", fire=3, stand=[0, 7]),
    "rusher.hurt": A(loop=False, dur=0.06, anchor="fixed", stand=[0, 7]),
    "rusher.death": A(loop=False, dur=0.1, anchor="fixed", ground=[0, 7], stand=[0]),
    "rusher.bonk": A(loop=False, loop_from=3, dur=0.11, anchor="sit", ground=[3, 4, 5, 6, 7], scale="area",
                     area_k=0.86),
    "rusher.tumble": A(loop=True, dur=0.05, anchor="center", scale="area", area_k=0.80),
    "shield.walk": A(loop=True, dur=0.12, anchor="loop", drift=0.8, speed=1.1, stand=ALL),
    "shield.idle": A(loop=True, dur=0.12, anchor="loop", drift=0, stand=ALL),
    "shield.attack": A(loop=False, dur=0.12, anchor="fixed", fire=3, stand=ALL),
    "shield.hurt": A(loop=False, dur=0.06, anchor="fixed", stand=[0, 6, 7], head=[0, 5, 6, 7]),
    "shield.death": A(loop=False, dur=0.1, anchor="fixed", ground=[0, 7], stand=[0]),
    "shield.bonk": A(loop=False, loop_from=3, dur=0.11, anchor="sit", ground=[3, 4, 5, 6, 7], scale="area",
                     area_k=0.86),
    "shield.tumble": A(loop=True, dur=0.05, anchor="center", scale="area", area_k=0.80),
    "grenadier.walk": A(loop=True, dur=0.1, anchor="loop", drift=0.8, speed=1.6, stand=ALL),
    "grenadier.idle": A(loop=True, dur=0.12, anchor="loop", drift=0, stand=ALL),
    "grenadier.throw": A(loop=False, dur=0.1, anchor="fixed", fire=3, stand=[0, 5, 6, 7], hand=[650, 182]),
    "grenadier.hurt": A(loop=False, dur=0.06, anchor="fixed", stand=[0, 6, 7], head=[0, 5, 6, 7]),
    "grenadier.death": A(loop=False, dur=0.1, anchor="fixed", ground=[0, 7], stand=[0]),
    "grenadier.bonk": A(loop=False, loop_from=3, dur=0.11, anchor="sit", ground=[3, 4, 5, 6, 7], scale="area",
                        area_k=0.86),
    "grenadier.tumble": A(loop=True, dur=0.05, anchor="center", scale="area", area_k=0.80),
    "para.descend": A(loop=True, dur=0.12, anchor="feet_fixed"),
    "para.death": A(loop=False, dur=0.1, anchor="feet_fixed"),
    "para.fall": A(loop=True, dur=0.08, anchor="center", scale="helmet", helmet_of="rifleman"),
    "nest.fire": A(loop=True, dur=0.06, anchor="loop", drift=0, muzzle=0, muzzle_frames=ALL, stand=ALL),
    "nest.idle": A(loop=True, dur=0.12, anchor="loop", drift=0, stand=ALL),
    "nest.dazed": A(loop=True, dur=0.12, anchor="loop", drift=0, scale="width"),
    "nest.wreck": A(loop=False, dur=0.1, anchor="fixed", src="nest_wreck.png", scale="width"),
    "captive.tied": A(rel=(None, 0.78), loop=True, dur=0.11, anchor="loop", drift=0),
    "captive.freed": A(rel=([4, 5], 1.03), loop=False, dur=0.11, anchor="fixed", ground=[0, 3, 4, 5]),
    "captive.run": A(loop=True, dur=0.07, anchor="loop", drift=0.8),
    "boss.drive": A(tracks=True, loop=True, dur=0.09, anchor="loop", drift=0, head_top=True),
    "boss.shove": A(tracks=True, rel=([0], 1.0, "w"), loop=False, dur=0.15, anchor="fixed", fire=3, head_top=True),
    "boss.cannon": A(tracks=True, rel=([0], 1.0, "w"), loop=False, dur=0.1, anchor="fixed", fire=3, head_top=True),
    "boss.mg": A(tracks=True, rel=(None, 1.0, "w"), loop=True, dur=0.07, anchor="fixed", head_top=True,
                 muzzle=0, muzzle_dir=-1, muzzle_band=(0.497, 0.532), muzzle_frames=ALL),
    "boss.dazed": A(tracks=True, rel=(None, 1.0, "w"), loop=True, dur=0.12, anchor="fixed", head_top=True),
    "boss.death": A(tracks=True, rel=([0], 1.0, "w"), loop=False, dur=0.15, anchor="fixed"),
}
NEW = [k for k in ANIMS if k.split(".")[1] in ("idle", "hurt", "bonk", "tumble", "fall", "dazed", "mg")]
MATCH_SOLDIER = {"para": "rifleman"}
G2F = {}
HELMET_U = {}
FUDGE = {}
WIDTH_MATCH = {"nest.wreck": 1.0, "nest.dazed": 1.0}
OUTLINE = {"enemies": 0, "boss": 0}
INK = (38, 24, 52)


def load(path):
    if path.endswith(".png"):
        return [Image.open(path).convert("RGBA")]
    return gif_frames(path)[0]


def clean(f, min_area=60):
    a = np.asarray(f).copy()
    m = a[:, :, 3] > 24
    lab, n = ndimage.label(m)
    if n <= 1:
        return f
    areas = ndimage.sum(m, lab, index=np.arange(1, n + 1))
    small = np.isin(lab, 1 + np.nonzero(areas < min_area)[0])
    a[small] = 0
    return Image.fromarray(a)


ERASE = {"shield.death": {6: [(128, 330, 256, 440)]}}


def erase(f, boxes):
    if not boxes:
        return f
    a = np.asarray(f).copy()
    lab, _n = ndimage.label(a[:, :, 3] > 0, structure=np.ones((3, 3)))
    for i, (sy, sx) in enumerate(ndimage.find_objects(lab)):
        if any(sx.start >= x0 and sx.stop <= x1 and sy.start >= y0 and sy.stop <= y1 for x0, y0, x1, y1 in boxes):
            a[lab == i + 1] = 0
    return Image.fromarray(a)


def feet_mid(a, bb, frac=0.06, longest=False):
    x0, y0, x1, y1 = bb
    band = a[max(y0, int(y1 - (y1 - y0) * frac)):y1, :, 3] > 60
    on = band.any(axis=0)
    cols = np.nonzero(on)[0]
    if not len(cols):
        return (x0 + x1) / 2
    if longest:
        lab, n = ndimage.label(ndimage.binary_closing(on, structure=np.ones(9)))
        sizes = ndimage.sum(on, lab, index=np.arange(1, n + 1))
        cols = np.nonzero(lab == 1 + int(np.argmax(sizes)))[0]
    return (cols.min() + cols.max()) / 2


def torso_core(a, bb):
    x0, y0, x1, y1 = bb
    h = y1 - y0
    band = a[int(y0 + h * 0.35):int(y0 + h * 0.65), :, 3] > 60
    cov = band.mean(axis=0)
    cols = np.nonzero(cov >= 0.6)[0]
    if len(cols) < 4:
        cols = np.nonzero(cov >= 0.3)[0]
    return float(cols.mean()) if len(cols) else (x0 + x1) / 2


def goggles(a):
    r, g, b, al = [a[:, :, i].astype(np.int32) for i in range(4)]
    m = (al > 200) & (g > 165) & (g - r > 45) & (b > 110) & (g >= b - 10)
    if m.sum() < 30:
        return None
    lab, n = ndimage.label(m)
    areas = ndimage.sum(m, lab, index=np.arange(1, n + 1))
    keep = 1 + np.argsort(areas)[::-1][:2]
    keep = [k for k in keep if areas[k - 1] >= 0.25 * areas.max()]
    ys, xs = np.nonzero(np.isin(lab, keep))
    return float(xs.mean()), float(ys.mean()), float(np.sqrt(len(xs)))


def head_top_above(a, gx, gy, half):
    cols = slice(int(gx - half), int(gx + half * 0.3))
    y = int(gy)
    while y > 0 and (a[y, cols, 3] > 60).any():
        y -= 1
    return y


def lenses(a):
    r, g, b, al = [a[:, :, i].astype(np.int32) for i in range(4)]
    m = (al > 200) & (g > 165) & (g - r > 45) & (b > 110) & (g >= b - 10)
    if m.sum() < 30:
        return None
    lab, n = ndimage.label(m)
    ar = ndimage.sum(m, lab, range(1, n + 1))
    keep = [k + 1 for k in np.argsort(ar)[::-1][:2] if ar[k] >= 0.25 * ar.max()]
    ys, xs = np.nonzero(np.isin(lab, keep))
    y2 = np.nonzero(lab == 1 + int(np.argmax(ar)))[0]
    return dict(gx=float(xs.mean()), gy=float(ys.mean()), lh=float(y2.max() - y2.min() + 1),
                top=int(ys.min()), bot=int(ys.max()))


def comps(m):
    lab, _n = ndimage.label(m)
    out = []
    for i, s in enumerate(ndimage.find_objects(lab)):
        if s is None:
            continue
        sub = lab[s] == i + 1
        ys, xs = np.nonzero(sub)
        out.append(dict(id=i + 1, y0=s[0].start, y1=s[0].stop, x0=s[1].start, x1=s[1].stop, area=int(sub.sum()),
                        cy=s[0].start + ys.mean(), cx=s[1].start + xs.mean()))
    return lab, out


def paint_of(a):
    lab = oklab(a[:, :, :3].astype(np.float64))
    return (paint_mask(lab, a[:, :, 3] / 255.0) > 0.4) & (a[:, :, 3] > 128)


def helmet_box(a, L="auto"):
    al = a[:, :, 3]
    if L == "auto":
        L = lenses(a)
    paint = ndimage.binary_opening(paint_of(a), structure=np.ones((5, 5)))
    if not paint.any():
        return None
    if L:
        gx, gy, lh = L["gx"], L["gy"], L["lh"]
        cl = ndimage.binary_closing(paint, structure=np.ones((1, max(3, int(1.8 * lh)))))
        lab, cs = comps(cl)
        hel = [c for c in cs if c["area"] > 2.0 * lh * lh and c["cy"] < gy and c["y1"] >= gy - 3 * lh
               and abs(c["cx"] - gx) < 6 * lh]
        ylast_min = int(L["top"] + 0.15 * lh)
    else:
        bb = bbox(a)
        k = max(3, int(0.08 * (bb[3] - bb[1])))
        cl = ndimage.binary_closing(paint, structure=np.ones((1, k)))
        lab, cs = comps(cl)
        big = [c for c in cs if c["area"] > 0.01 * (al > 128).sum()]
        hel = [min(big, key=lambda c: c["y0"])] if big else []
        ylast_min = 0
    if not hel:
        return None
    m = np.isin(lab, [c["id"] for c in hel])
    ys, xs = np.nonzero(m)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    bx0, bx1 = int(xs.min()), int(xs.max()) + 1
    bw = bx1 - bx0
    lo, hi = max(0, bx0 - int(0.30 * bw)), min(al.shape[1], bx1 + int(0.30 * bw))
    ylast = min(al.shape[0], max(y1, ylast_min) + (0 if L else int(0.15 * (y1 - y0))))
    sil = ndimage.binary_opening(al > 100, structure=np.ones((7, 7)))
    best = (0, None)
    for y in range(int(y0 + 0.5 * (ylast - y0)), ylast):
        rowc = np.nonzero(m[y])[0]
        mid = int((rowc.min() + rowc.max()) / 2) if len(rowc) else (bx0 + bx1) // 2
        if not sil[y, mid]:
            continue
        run = sil[y, lo:hi]
        l = mid - lo
        while l > 0 and run[l - 1]:
            l -= 1
        r = mid - lo
        while r < len(run) - 1 and run[r + 1]:
            r += 1
        if l == 0 or r == len(run) - 1:
            continue
        if r - l + 1 > best[0]:
            best = (r - l + 1, (lo + l, y, lo + r + 1))
    if best[1] is None:
        return None
    l, y, r = best[1]
    return (l, y0, r, ylast, y)


def build_of(kind, a, ground):
    L = lenses(a)
    if not L or ground - L["gy"] < 10:
        return None
    if kind == "rusher":
        bb = bbox(a)
        top = head_top_above(a, L["gx"], L["gy"], 0.12 * (bb[3] - bb[1]))
        return dict(S=(L["gy"] - top) / (ground - L["gy"]), gy=L["gy"], top=top)
    h = helmet_box(a, L)
    if not h:
        return None
    return dict(S=(h[2] - h[0]) / (ground - L["gy"]), gy=L["gy"], top=h[1], hb=h)


def body_centre(a):
    al = a[:, :, 3].astype(np.float64)
    al[al < 60] = 0
    s = al.sum()
    ys, xs = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    return float((al * xs).sum() / s), float((al * ys).sum() / s)


GROUND_SKIP = ("para.descend", "para.death")
GROUND_AIR = {"captive.run": [3, 7], "rusher.death": [3], "shield.death": [3], "grenadier.death": [3]}
GROUND_LIE = {"rifleman.death": 4, "rusher.death": 4, "shield.death": 4, "grenadier.death": 4}
GROUND_SINK = 0.5
GROUND_KEEP = {"boss": 0.6}
_DISK4 = (lambda r: (np.add.outer(np.arange(-r, r + 1) ** 2, np.arange(-r, r + 1) ** 2) <= r * r))(4)


def body_mask(a, effects=True):
    m = a[:, :, 3] > 127
    if effects:
        lab = oklab(a[:, :, :3].astype(np.float64))
        C = np.hypot(lab[:, :, 1], lab[:, :, 2])
        h = np.degrees(np.arctan2(lab[:, :, 2], lab[:, :, 1])) % 360
        m &= ~((lab[:, :, 0] > 0.72) & (C > 0.11) & (h > 60) & (h < 115))
    m = ndimage.binary_opening(m, structure=_DISK4)
    lab_, n = ndimage.label(m)
    if n == 0:
        return m
    areas = ndimage.sum(m, lab_, index=np.arange(1, n + 1))
    return np.isin(lab_, 1 + np.nonzero(areas >= max(0.02 * areas.max(), 300))[0])


def body_bottom(a, kind):
    m = body_mask(a, effects=kind != "captive")
    if kind == "boss":
        xs = np.nonzero(m.any(axis=0))[0]
        if len(xs):
            x0, x1 = xs[0], xs[-1] + 1
            m[:, :int(x0 + 0.35 * (x1 - x0))] = False
            m[:, int(x0 + 0.92 * (x1 - x0)):] = False
    rows = np.nonzero(m.any(axis=1))[0]
    return int(rows[-1]) + 1 if len(rows) else None


def ground_lock(key, kind, cfg, frames, arrs, anchors, scale, ppm):
    n = len(arrs)
    px48 = ppm / scale / 48.0
    if cfg["anchor"] == "center" or key in GROUND_SKIP:
        return anchors, frames, arrs, None
    air = set(GROUND_AIR.get(key, []))
    lie = GROUND_LIE.get(key, n)
    anchors, frames, arrs = list(anchors), list(frames), list(arrs)
    before, after = [], []
    for i in range(n):
        bot = body_bottom(arrs[i], kind)
        if bot is None:
            before.append(None)
            after.append(None)
            continue
        before.append((bot - anchors[i][1]) / px48)
        if i in air:
            after.append(None)
            continue
        sink = GROUND_SINK if i >= lie else 0.0
        ay = bot - sink * px48
        anchors[i] = (anchors[i][0], ay)
        after.append((bot - ay) / px48)
        cut_y = int(np.ceil(ay + max(sink, GROUND_KEEP.get(kind, 1.0)) * px48))
        a = arrs[i]
        if cut_y < a.shape[0] and (a[cut_y:, :, 3] > 0).any():
            a = a.copy()
            a[cut_y:] = 0
            arrs[i], frames[i] = a, Image.fromarray(a)
    return anchors, frames, arrs, (before, after)


def stride_dur(arrs, bbs, scale, ppm, speed, lo=0.06, hi=0.12):
    spans = []
    for a, b in zip(arrs, bbs):
        x0, y0, x1, y1 = b
        band = a[int(y1 - (y1 - y0) * 0.07):y1, :, 3] > 60
        cols = band.any(axis=0)
        runs, i = [], 0
        while i < len(cols):
            if cols[i]:
                j = i
                while j < len(cols) and cols[j]:
                    j += 1
                if j - i > 6:
                    runs.append((i, j))
                i = j
            else:
                i += 1
        if len(runs) >= 2:
            spans.append((runs[-1][0] + runs[-1][1]) / 2 - (runs[0][0] + runs[0][1]) / 2)
    if not spans:
        return None
    cycle_units = 2 * max(spans) * scale / ppm
    return round(float(np.clip(cycle_units / (8 * speed), lo, hi)), 3)


def anchors_for(cfg, arrs, bbs, H_px):
    n = len(arrs)
    mode = cfg["anchor"]
    lg = cfg.get("tracks", False)
    if mode == "loop":
        ground = float(np.percentile([b[3] for b in bbs], 85))
        fm = [feet_mid(a, b, 0.06, lg) for a, b in zip(arrs, bbs)]
        cx = float(np.median(fm))
        d = cfg.get("drift", 0.8)
        if d:
            tx = [torso_core(a, b) for a, b in zip(arrs, bbs)]
            med = float(np.median(tx))
            return [(cx + d * (tx[i] - med), ground) for i in range(n)]
        return [(cx, ground)] * n
    if mode == "feet_fixed":
        ground = float(np.median([b[3] for b in bbs]))
        cx = float(np.median([feet_mid(a, b, 0.05) for a, b in zip(arrs, bbs)]))
        return [(cx, ground)] * n
    if mode == "center":
        return [body_centre(a) for a in arrs]
    if mode == "sit":
        gi = [i for i in cfg.get("ground", range(n)) if i < n]
        ground = float(np.median([bbs[i][3] for i in gi]))
        cx = float(np.median([torso_core(arrs[i], bbs[i]) for i in gi]))
        return [(cx, ground)] * n
    if mode == "roll":
        return [((b[0] + b[2]) / 2, float(b[3])) for b in bbs]
    if mode == "jump":
        cx = feet_mid(arrs[0], bbs[0])
        tx = [torso_core(a, b) for a, b in zip(arrs, bbs)]
        air = cfg.get("air", [])
        return [(cx + (tx[i] - tx[0]), (b[1] + H_px) if i in air else float(b[3])) for i, b in enumerate(bbs)]
    gi = cfg.get("ground", [0])
    ground = float(max(bbs[i][3] for i in gi if i < n))
    cx = feet_mid(arrs[0], bbs[0], 0.06, lg)
    return [(cx, ground)] * n


def to_units(px, py, anchor, scale, ppm):
    ax, ay = anchor
    return [round(float((px - ax) * scale / ppm), 3), round(float((ay - py) * scale / ppm), 3)]


def muzzle_for(cfg, arrs, bbs, anchors, scale, ppm):
    ang = cfg["muzzle"]
    sgn = cfg.get("muzzle_dir", 1)
    b0, b1 = cfg.get("muzzle_band", (0.15, 0.7) if ang == 0 else (0.0, 0.6))
    per = []
    for i, (a, b) in enumerate(zip(arrs, bbs)):
        x0, y0, x1, y1 = b
        h = y1 - y0
        band = a[:, :, 3] > 60
        band[:int(y0 + b0 * h)] = False
        band[int(y0 + b1 * h):] = False
        ys, xs = np.nonzero(band)
        if not len(xs):
            per.append(None)
            continue
        th = np.radians(ang)
        proj = sgn * xs * np.cos(th) - ys * np.sin(th)
        k = int(np.argmax(proj))
        sel = proj >= proj[k] - 4
        px, py = (float(xs[k]) if ang == 0 else float(np.median(xs[sel]))), float(np.median(ys[sel]))
        per.append(to_units(px, py, anchors[i], scale, ppm))
    pts = [p for p in per if p]
    if not pts:
        return None, None
    per = [p or pts[0] for p in per]
    if "fire" in cfg:
        single = per[cfg["fire"]]
    else:
        idx = cfg.get("muzzle_frames") or range(len(per))
        single = [round(float(v), 3) for v in np.median(np.array([per[i] for i in idx]), axis=0)]
    return single, per


def hand_for(cfg, arrs, bbs, anchors, scale, ppm):
    i = cfg["fire"]
    if isinstance(cfg.get("hand"), (list, tuple)):
        return to_units(float(cfg["hand"][0]), float(cfg["hand"][1]), anchors[i], scale, ppm)
    a, b = arrs[i], bbs[i]
    m = ndimage.binary_opening(a[:, :, 3] > 100, structure=np.ones((5, 5)))
    m[int(b[1] + 0.55 * (b[3] - b[1])):] = False
    ys, xs = np.nonzero(m)
    th = np.radians(50)
    proj = xs * np.cos(th) - ys * np.sin(th)
    sel = proj >= proj.max() - 0.04 * (b[3] - b[1])
    return to_units(float(np.median(xs[sel])), float(np.median(ys[sel])), anchors[i], scale, ppm)


def head_tops(arrs, bbs, anchors, scale, ppm):
    out = []
    for a, b, an in zip(arrs, bbs, anchors):
        L = lenses(a)
        if not L:
            out.append(None)
            continue
        lh = L["lh"]
        cols = slice(int(L["gx"] - 0.5 * lh), int(L["gx"] + 3.0 * lh))
        y = int(L["gy"])
        while y > 0 and (a[y, cols, 3] > 60).any():
            y -= 1
        row = np.nonzero(a[y + 4, cols, 3] > 60)[0]
        x = cols.start + (float(row.mean()) if len(row) else 1.2 * lh)
        out.append(to_units(x, y + 1, an, scale, ppm))
    return out


def outline(img, anchor, px):
    if px <= 0:
        return img, anchor
    a = np.asarray(img)
    H, W = a.shape[:2]
    big = np.zeros((H + 2 * px, W + 2 * px, 4), np.uint8)
    big[px:px + H, px:px + W] = a
    al = big[:, :, 3] > 40
    yy, xx = np.mgrid[-px:px + 1, -px:px + 1]
    disk = (xx * xx + yy * yy) <= px * px + 0.5
    grown = ndimage.binary_dilation(al, structure=disk)
    ring = np.zeros_like(big)
    ring[grown] = INK + (255,)
    base = Image.fromarray(ring)
    base.alpha_composite(Image.fromarray(big))
    return base, (anchor[0] + px, anchor[1] + px)


def process_kind(kind, log):
    group, height, ppm, ref_anim, pose_ref = KINDS[kind]
    keys = [k for k in ANIMS if k.split(".")[0] == kind]
    data = {}
    for key in keys:
        cfg = ANIMS[key]
        src = cfg.get("src", key.replace(".", "_") + ".gif")
        path = os.path.join(SRC, src)
        if not os.path.exists(path):
            log.append(f"MISSING {key} ({src})")
            continue
        frames = [erase(clean(f), ERASE.get(key, {}).get(i, ())) for i, f in enumerate(load(path))]
        arrs = [np.asarray(f) for f in frames]
        bbs = [bbox(a) for a in arrs]
        if not all(bbs):
            log.append(f"EMPTY FRAME in {key}")
            keep = [i for i, b in enumerate(bbs) if b]
            frames = [frames[i] for i in keep]
            arrs = [arrs[i] for i in keep]
            bbs = [bbs[i] for i in keep]
        data[key] = (frames, arrs, bbs)
    ref_key = f"{kind}.{ref_anim}"
    if ref_key not in data:
        return None
    def heights(key, idx=None):
        _f, arrs, bbs = data[key]
        idx = range(len(arrs)) if idx is None else idx
        if kind != "rusher":
            return [bbs[i][3] - bbs[i][1] for i in idx]
        ground = max(bbs[i][3] for i in idx) if len(idx) == 1 else np.percentile([bbs[i][3] for i in idx], 85)
        out = []
        for i in idx:
            g = goggles(arrs[i])
            if g:
                out.append(ground - head_top_above(arrs[i], g[0], g[1], 0.12 * (bbs[i][3] - bbs[i][1])))
        return out

    def g2f(key):
        _f, arrs, bbs = data[key]
        ground = np.percentile([b[3] for b in bbs], 85)
        gs = [goggles(a) for a in arrs]
        return float(np.median([ground - g[1] for g in gs if g])) if any(gs) else None

    H_ref = float(np.median(heights(ref_key))) / pose_ref
    base = height * ppm / H_ref
    if kind in MATCH_SOLDIER and MATCH_SOLDIER[kind] in G2F and g2f(ref_key):
        base = G2F[MATCH_SOLDIER[kind]] * ppm / g2f(ref_key)
        log.append(f"{kind}: sized by its soldier like the {MATCH_SOLDIER[kind]}: whole drawing "
                   f"{H_ref * base / ppm:.2f} units tall (SPEC {height})")
    if g2f(ref_key):
        G2F[kind] = g2f(ref_key) * base / ppm
    os.makedirs(CHECK, exist_ok=True)
    helmeted = kind in HELMETED

    def helmet_px(key, idx):
        _f, arrs, _b = data[key]
        idx = range(len(arrs)) if idx is None else idx
        ws = [h[2] - h[0] for h in (helmet_box(arrs[i]) for i in idx if i < len(arrs)) if h]
        return float(np.median(ws)) if ws else None

    def area_px(key):
        _f, arrs, _b = data[key]
        return float(np.median([(a[:, :, 3] > 128).sum() for a in arrs]))

    ref_cfg = ANIMS[ref_key]
    if helmeted or kind in MATCH_SOLDIER.values():
        hw = helmet_px(ref_key, ref_cfg.get("head", ref_cfg.get("stand")))
        if hw:
            HELMET_U[kind] = hw * base / ppm
    A_ref_u = area_px(ref_key) * (base / ppm) ** 2
    out = {}
    for key, (frames, arrs, bbs) in data.items():
        cfg = ANIMS[key]
        mode = cfg.get("scale", "helmet" if helmeted and "rel" not in cfg else "rel")
        scale = None
        if key == ref_key:
            rel, how = 1.0, "reference"
        elif key in WIDTH_MATCH or mode == "width":
            rw = float(np.median([b[2] - b[0] for b in data[ref_key][2]]))
            rel, how = float(np.median([b[2] - b[0] for b in bbs])) / (rw * WIDTH_MATCH.get(key, 1.0)), "width"
        elif mode == "helmet":
            of = cfg.get("helmet_of", kind)
            hw = helmet_px(key, cfg.get("head", cfg.get("stand")))
            if hw and of in HELMET_U:
                scale = HELMET_U[of] * ppm / hw
                rel = base / scale
                how = f"helmet{' of the ' + of if of != kind else ''} ({hw:.0f} px)"
            else:
                rel, how = 1.0, "HELMET NOT FOUND, drawn as the reference"
        elif mode == "area":
            k = cfg.get("area_k", 1.0)
            scale = np.sqrt(A_ref_u * k * k / area_px(key)) * ppm
            rel = base / scale
            how = f"area x {k}"
        else:
            spec = cfg.get("rel", ([0], 1.0))
            if isinstance(spec, (int, float)):
                rel, how = float(spec), "by eye"
            elif len(spec) == 3 and spec[2] == "w":
                idx, pose = spec[0], spec[1]
                idx = range(len(bbs)) if idx is None else idx
                rw = float(np.median([b[2] - b[0] for b in data[ref_key][2]]))
                rel = float(np.median([bbs[i][2] - bbs[i][0] for i in idx])) / (rw * pose)
                how = f"hull width / {pose}"
            else:
                idx, pose = spec
                rel = float(np.median(heights(key, idx))) / (H_ref * pose_ref * pose)
                how = f"height of frames {idx if idx else 'all'} / {pose}"
        if scale is None:
            scale = base / rel
        scale *= FUDGE.get(key, 1.0)
        H_px = height * ppm / scale
        anchors = anchors_for(cfg, arrs, bbs, H_px)
        anchors, frames, arrs, glock = ground_lock(key, kind, cfg, frames, arrs, anchors, scale, ppm)
        dur = cfg["dur"]
        if cfg.get("speed"):
            d = stride_dur(arrs, bbs, scale, ppm, cfg["speed"])
            dur = d or dur
        extra = {"loop": bool(cfg["loop"])}
        if "loop_from" in cfg:
            extra["loopFrom"] = cfg["loop_from"]
        if cfg["anchor"] == "center":
            extra["origin"] = "center"
        if "fire" in cfg:
            extra["fire"] = cfg["fire"]
        if "muzzle" in cfg:
            single, per = muzzle_for(cfg, arrs, bbs, anchors, scale, ppm)
            if single:
                extra["muzzle"] = single
                extra["muzzleF"] = per
        if cfg.get("hand"):
            extra["hand"] = hand_for(cfg, arrs, bbs, anchors, scale, ppm)
        if cfg.get("head_top"):
            extra["headTop"] = head_tops(arrs, bbs, anchors, scale, ppm)
        meas = [None] * len(arrs)
        stand = cfg.get("stand", [])
        stand = range(len(arrs)) if stand is None else [i for i in stand if i < len(arrs)]
        if kind in HELMETED or kind == "rusher":
            for i in stand:
                m = build_of(kind, arrs[i], anchors[i][1])
                if m:
                    meas[i] = dict(S=m["S"], top=(anchors[i][1] - m["top"]) * scale / ppm,
                                   eye=(anchors[i][1] - m["gy"]) * scale / ppm,
                                   brim=None if "hb" not in m else
                                   ((m["hb"][0] - anchors[i][0]) * scale / ppm, (m["hb"][2] - anchors[i][0]) * scale / ppm,
                                    (anchors[i][1] - m["hb"][4]) * scale / ppm))
        Ss = [m["S"] for m in meas if m]
        S = float(np.median(Ss)) if Ss else None
        out[key] = dict(frames=frames, arrs=arrs, bbs=bbs, scale=scale, anchors=anchors, dur=dur, extra=extra,
                        ppm=ppm, rel=rel, how=how, S=S, nS=len(Ss), meas=meas, glock=glock)
        if glock:
            fmt = lambda v: "  air" if v is None else f"{v:+5.1f}"
            log.append(f"GROUND {key:16s} before {' '.join(fmt(v) for v in glock[0])}   "
                       f"after {' '.join(fmt(v) for v in glock[1])}")
        log.append(f"{key:18s} rel {rel:5.3f} ({how}) scale {scale:6.4f} dur {dur:.3f}"
                   f"{' build %.3f (%d frames)' % (S, len(Ss)) if S else ''}"
                   f"{' muzzle ' + str(extra.get('muzzle')) if 'muzzle' in extra else ''}"
                   f"{' hand ' + str(extra.get('hand')) if 'hand' in extra else ''}")
    ref_S = out[ref_key]["S"]
    for key, d in out.items():
        d["dS"] = (d["S"] / ref_S - 1) if (d["S"] and ref_S) else None
    return out


_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])
_M1I, _M2I = np.linalg.inv(_M1), np.linalg.inv(_M2)

PAINT_REF = (0.504, 0.138, 34.2)
PAINT_HUE = (6.0, 16.0, 40.0, 50.0)
PAINT_CHROMA = (0.075, 0.115)
PAINT_LIGHT = (0.68, 0.76)
PAINT_DULL = (0.100, 0.112)
PAINT_TUNE = {"nest": {"dull_hue": (38.5, 41.5), "skin_hue": (39.0, 40.5)}}
PAINT_KEEP = {"boss.death": {0: [(424, 248, 454, 282)], 1: [(436, 249, 467, 283), (557, 232, 587, 245)],
                             2: [(428, 271, 456, 300), (625, 220, 642, 242)],
                             3: [(420, 300, 451, 335), (606, 239, 627, 262)],
                             4: [(438, 277, 462, 324), (540, 245, 561, 279), (567, 261, 612, 289), (665, 230, 688, 254)],
                             5: [(591, 240, 635, 267), (718, 345, 761, 391)]}}
PAINT_CHROMA_GAMMA = 0.5
PAINT_SHADE_HUE = 10.0


def oklab(rgb):
    c = np.asarray(rgb, np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    with np.errstate(all="ignore"):
        return np.cbrt(lin @ _M1.T) @ _M2.T


def srgb(lab):
    with np.errstate(all="ignore"):
        lin = np.clip(((lab @ _M2I.T) ** 3) @ _M1I.T, 0, 1)
    c = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.clip(c * 255 + 0.5, 0, 255)


def hex_oklch(hx):
    lab = oklab([[int(hx[i:i + 2], 16) for i in (1, 3, 5)]])[0]
    return lab[0], float(np.hypot(lab[1], lab[2])), float(np.degrees(np.arctan2(lab[2], lab[1])) % 360)


def _smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def paint_mask(lab, alpha=None, face=None, tune=None):
    L = lab[:, :, 0]
    C = np.hypot(lab[:, :, 1], lab[:, :, 2])
    h = np.degrees(np.arctan2(lab[:, :, 2], lab[:, :, 1]))
    h0, h1, h2, h3 = PAINT_HUE
    hue = _smooth(h0, h1, h) * (1 - _smooth(h2, h3, h))
    core = hue * _smooth(*PAINT_CHROMA, C) * (1 - _smooth(*PAINT_LIGHT, L))
    regions, n = ndimage.label(core > 0.35)
    if n:
        idx = np.arange(1, n + 1)
        mc, ml, mh = (np.asarray(ndimage.median(v, regions, idx)) for v in (C, L, h))
        cy = np.asarray([c[0] for c in ndimage.center_of_mass(np.ones_like(C), regions, idx)])
        ys = np.nonzero((alpha if alpha is not None else core) > 0.1)[0]
        low = (cy - ys.min()) / max(1, ys.max() - ys.min()) if len(ys) else np.zeros(n)
        tune = tune or {}
        skin = _smooth(*tune.get("skin_hue", (36.5, 38.0)), mh) * _smooth(0.55, 0.57, ml)
        dull = (1 - _smooth(*PAINT_DULL, mc)) * (_smooth(*tune["dull_hue"], mh) if "dull_hue" in tune else 1.0)
        boot = (1 - _smooth(0.106, 0.116, mc)) * np.maximum(_smooth(0.76, 0.80, low), dull)
        out = np.maximum(skin, boot)
        if face is not None:
            fx, fy, fs = face
            cx = np.asarray([c[1] for c in ndimage.center_of_mass(np.ones_like(C), regions, idx)])
            area = np.asarray(ndimage.sum(np.ones_like(C), regions, idx))
            inface = ((cx > fx - 4 * fs) & (cx < fx + 7 * fs) & (cy > fy + 1.2 * fs) & (cy < fy + 6 * fs)
                      & (area < 30 * fs * fs))
            out = np.maximum(out, inface.astype(float))
        w = np.concatenate([[0.0], 1 - out])
        _d, (iy, ix) = ndimage.distance_transform_edt(regions == 0, return_indices=True)
        core = core * w[regions[iy, ix]]
    edge = (ndimage.maximum_filter(core, size=3) * _smooth(0, h1, h) * (1 - _smooth(h2, h3, h))
            * _smooth(0.012, 0.035, C) * (1 - _smooth(0.45, 0.6, L)))
    return ndimage.gaussian_filter(np.maximum(core, edge), 0.6)


def recolour(im, target, face=False, tune=None, keep=(), mask_scale=None, hull=False):
    if not target:
        return im
    a = np.asarray(im).astype(np.float64)
    lab = oklab(a[:, :, :3])
    if mask_scale and mask_scale < 0.95:
        b = np.asarray(resize_rgba(im, mask_scale)).astype(np.float64)
        ms = paint_mask(oklab(b[:, :, :3]), b[:, :, 3] / 255.0, goggles(b) if face else None, tune)
        m = np.clip(np.asarray(Image.fromarray(ms.astype(np.float32)).resize(im.size, Image.BILINEAR)), 0, 1)
        m = m.astype(np.float64)
    else:
        m = paint_mask(lab, a[:, :, 3] / 255.0, goggles(a) if face else None, tune)
    for x0, y0, x1, y1 in keep:
        m[max(0, int(y0)):max(0, int(np.ceil(y1))), max(0, int(x0)):max(0, int(np.ceil(x1)))] = 0
    rL, rC, _rh = PAINT_REF
    new = army_tone(lab[:, :, 0], rL, np.hypot(lab[:, :, 1], lab[:, :, 2]), rC, target=target, hull=hull)
    out = lab + (new - lab) * m[:, :, None]
    rgb = srgb(out)
    return Image.fromarray(np.dstack([rgb, a[:, :, 3]]).astype(np.uint8))


def cut_all(kind, packed, px, paint=ENEMY_PAINT, graded=True):
    res = {}
    role = GRADE_ROLE.get(kind, "enemy")
    for key, d in packed.items():
        anchors, sc = d["anchors"], d["scale"]
        srcs = []
        for i, f in enumerate(d["frames"]):
            bb = bbox(np.asarray(f))
            if bb is None:
                srcs.append(f)
                continue
            bx, by = bb[0], bb[1]
            im = f.crop(bb)
            if paint and kind in RECOLOUR:
                keep = [(x0 - 3 - bx, y0 - 3 - by, x1 + 3 - bx, y1 + 3 - by)
                        for x0, y0, x1, y1 in PAINT_KEEP.get(key, {}).get(i, [])]
                im = recolour(im, paint, face=kind == "boss", tune=PAINT_TUNE.get(kind), keep=keep, mask_scale=sc,
                              hull=kind == "boss")
            full = Image.new("RGBA", f.size, (0, 0, 0, 0))
            full.paste(im, (bx, by))
            srcs.append(grade(full, role, name=key) if graded else full)
        imgs, anc = cut(srcs, sc, lambda i, anchors=anchors: anchors[i])
        if px:
            pairs = [outline(im, a, px) for im, a in zip(imgs, anc)]
            imgs, anc = [p[0] for p in pairs], [p[1] for p in pairs]
        res[key] = (imgs, anc)
    return res


def fits(items):
    sh = Sheet("probe")
    rects = [(k, i, f) for k, frames, _a, _p, _d, _e in items for i, f in enumerate(frames)]
    pos, W, H = sh.layout(rects, 2048)
    if H > MAX_SHEET:
        pos, W, H = sh.layout(rects, MAX_SHEET)
    return W <= MAX_SHEET and H <= MAX_SHEET


def pack_sheets(name, items, anims, sheets):
    if name.startswith("hero"):
        raise SystemExit("pack_chars.py must not write the hero atlas (owned by ANIM-HERO)")
    groups = [items]
    while not all(fits(g) for g in groups):
        nxt = []
        for g in groups:
            if fits(g) or len(g) == 1:
                nxt.append(g)
            else:
                nxt += [g[:len(g) // 2], g[len(g) // 2:]]
        groups = nxt
    for gi, g in enumerate(groups):
        sname = name if gi == 0 else f"{name}{gi + 1}"
        sh = Sheet(sname)
        for it in g:
            sh.add(*it)
        sheets[sname] = sh.pack(anims)
    adir = os.path.join(ROOT, "public", "assets", "atlas")
    for k in range(len(groups) + 1, 6):
        for suf in ("", "@half"):
            p = os.path.join(adir, f"{name}{k}{suf}.webp")
            if os.path.exists(p):
                os.remove(p)


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def packcheck(kind, cuts, packed):
    P = 120.0
    rows = []
    for key, (imgs, anc) in cuts.items():
        ppm = packed[key]["ppm"]
        s = P / ppm
        rows.append((key, [resize_rgba(im, s) for im in imgs], [(x * s, y * s) for x, y in anc],
                     packed[key]["extra"].get("muzzle")))
    cellw = int(max(max(im.width for im in r[1]) for r in rows) * 1.0) + 30
    up = max(max(a[1] for a in r[2]) for r in rows) + 30
    down = max(max(im.height - a[1] for im, a in zip(r[1], r[2])) for r in rows) + 26
    rowh = int(up + down)
    sheet = Image.new("RGBA", (cellw * 8 + 220, rowh * len(rows)), (205, 186, 152, 255))
    d = ImageDraw.Draw(sheet)
    for ri, (key, imgs, anc, mz) in enumerate(rows):
        gy = ri * rowh + up
        d.line([(0, gy), (sheet.width, gy)], fill=(120, 80, 60, 255), width=1)
        d.text((6, ri * rowh + 6), key, fill=(40, 24, 40, 255), font=font(16))
        for i, (im, (ax, ay)) in enumerate(zip(imgs, anc)):
            cx = 220 + i * cellw + cellw // 2
            sheet.alpha_composite(im, (int(round(cx - ax)), int(round(gy - ay))))
            d.line([(cx, gy - 6), (cx, gy + 6)], fill=(20, 120, 220, 255), width=2)
            if mz:
                mx, my = cx + mz[0] * P, gy - mz[1] * P
                d.ellipse([mx - 4, my - 4, mx + 4, my + 4], outline=(0, 220, 255, 255), width=2)
            d.text((cx - cellw // 2 + 4, gy + 6), str(i), fill=(40, 24, 40, 255), font=font(13))
    sheet.convert("RGB").save(os.path.join(CHECK, f"{kind}.png"))


SAND = (222, 200, 160)


def world_sprite(cuts_all, key, frame, ppu):
    imgs, anc, ppm = cuts_all[key]
    im = imgs[min(frame, len(imgs) - 1)]
    s = ppu / ppm
    a = anc[min(frame, len(imgs) - 1)]
    return resize_rgba(im, s), (a[0] * s, a[1] * s)


def action_frame(key):
    cfg = ANIMS[key]
    if "fire" in cfg:
        return cfg["fire"]
    if key.endswith("death") or key.endswith("wreck"):
        return 7
    return 4


def overview(cuts_all):
    ppu = 110.0
    keys = [k for k in ANIMS if k in cuts_all]
    items = []
    for k in keys:
        for fr in sorted({0, action_frame(k)}):
            if fr >= len(cuts_all[k][0]):
                continue
            im, a = world_sprite(cuts_all, k, fr, ppu)
            items.append((f"{k} {fr}", im, a))
    maxw = 3000
    rows, cur, w = [], [], 0
    for it in items:
        iw = it[1].width + 24
        if w + iw > maxw and cur:
            rows.append(cur)
            cur, w = [], 0
        cur.append(it)
        w += iw
    rows.append(cur)
    hs = [(max(it[2][1] for it in r) + 20, max(it[1].height - it[2][1] for it in r) + 34) for r in rows]
    H = int(sum(u + d for u, d in hs))
    sheet = Image.new("RGBA", (maxw, H), SAND + (255,))
    d = ImageDraw.Draw(sheet)
    y = 0
    for r, (u, dn) in zip(rows, hs):
        gy = y + u
        d.rectangle([0, gy, maxw, gy + dn], fill=(200, 176, 134, 255))
        x = 12
        for label, im, (ax, ay) in r:
            sheet.alpha_composite(im, (int(x), int(round(gy - ay))))
            d.text((x, gy + 8), label, fill=(60, 40, 50, 255), font=font(14))
            x += im.width + 24
        d.line([(maxw - 30, gy), (maxw - 30, gy - ppu)], fill=(60, 40, 50, 255), width=3)
        y += u + dn
    sheet.convert("RGB").save(os.path.join(PREVIEW, "chars_overview.png"))


def screen_outline(im, width, rim=None, rim_w=1.2):
    pad = int(np.ceil(width + (rim_w if rim else 0))) + 2
    a = np.zeros((im.height + 2 * pad, im.width + 2 * pad, 4), np.uint8)
    a[pad:pad + im.height, pad:pad + im.width] = np.asarray(im)
    dist = ndimage.distance_transform_edt(a[:, :, 3] < 128)
    out = Image.new("RGBA", (a.shape[1], a.shape[0]), (0, 0, 0, 0))
    for w, col in (((width + rim_w), rim), (width, INK)):
        if col is None:
            continue
        ring = np.zeros_like(a)
        ring[:, :, :3] = col
        ring[:, :, 3] = (np.clip(w + 0.5 - dist, 0, 1) * 255).astype(np.uint8)
        out.alpha_composite(Image.fromarray(ring))
    out.alpha_composite(Image.fromarray(a))
    return out


def action_frame2(key):
    anim = key.split(".")[1]
    pick = {"idle": 2, "walk": 2, "run": 2, "hurt": 2, "bonk": 5, "tumble": 1, "fall": 2, "dazed": 4, "mg": 3,
            "descend": 0, "tied": 0, "freed": 4}
    if anim in pick:
        return pick[anim]
    return action_frame(key)


SHEET_BG = (214, 196, 160)


def _dashed(d, x0, x1, y, col, dash=10, gap=6, width=2):
    x = x0
    while x < x1:
        d.line([(x, y), (min(x + dash, x1), y)], fill=col, width=width)
        x += dash + gap


def cast_scale_sheet(cuts_all, packed_all):
    P = 100.0
    LW = 330
    blocks = []
    for kind in KINDS:
        keys = [k for k in ANIMS if k.split(".")[0] == kind and k in cuts_all]
        if not keys:
            continue
        ref_key = f"{kind}.{KINDS[kind][3]}"
        ref = packed_all.get(ref_key)
        tops = [m["top"] for m in (ref["meas"] if ref else []) if m]
        top_u = float(np.median(tops)) if tops else None
        for key in keys:
            imgs, anc, ppm = cuts_all[key]
            d = packed_all[key]
            s = P / ppm
            sm = [resize_rgba(im, s) for im in imgs]
            an = [(x * s, y * s) for x, y in anc]
            centre = d["extra"].get("origin") == "center"
            lift = 0.75 * P if centre else 0
            per_line = 4 if kind == "boss" else 8
            cellw = int(max(im.width for im in sm)) + 16
            up = int(max(max(a[1] for a in an) + lift, (top_u or 0) * P) + 26)
            down = int(max(max(im.height - a[1] for im, a in zip(sm, an)) - lift, 0) + 22)
            lines = (len(sm) + per_line - 1) // per_line
            W = LW + per_line * cellw
            H = lines * (up + down)
            blk = Image.new("RGBA", (W, H), SHEET_BG + (255,))
            dr = ImageDraw.Draw(blk)
            for li in range(lines):
                gy = li * (up + down) + up
                dr.line([(LW - 10, gy), (W, gy)], fill=(110, 70, 50, 255), width=2)
                if top_u:
                    _dashed(dr, LW - 10, W, gy - top_u * P, (220, 40, 200, 255))
            for i, (im, (ax, ay)) in enumerate(zip(sm, an)):
                li, ci = divmod(i, per_line)
                gy = li * (up + down) + up
                cx = LW + ci * cellw + cellw // 2
                fy = gy - lift
                blk.alpha_composite(im, (int(round(cx - ax)), int(round(fy - ay))))
                if centre:
                    dr.line([(cx - 7, fy), (cx + 7, fy)], fill=(20, 110, 230, 255), width=2)
                    dr.line([(cx, fy - 7), (cx, fy + 7)], fill=(20, 110, 230, 255), width=2)
                else:
                    dr.line([(cx, gy - 6), (cx, gy + 6)], fill=(20, 110, 230, 255), width=2)
                m = d["meas"][i]
                if m and m.get("brim"):
                    x0, x1, by = m["brim"]
                    dr.line([(cx + x0 * P, gy - by * P), (cx + x1 * P, gy - by * P)], fill=(0, 200, 230, 255), width=3)
                if m:
                    ey = gy - m["eye"] * P
                    dr.line([(cx - cellw // 2 + 4, ey), (cx - cellw // 2 + 16, ey)], fill=(20, 150, 60, 255), width=3)
                dr.text((cx - cellw // 2 + 4, gy + 4), str(i), fill=(60, 40, 50, 255), font=font(13))
            ex = d["extra"]
            flags = ("loop" if ex.get("loop") else "once") + (f", loopFrom {ex['loopFrom']}" if "loopFrom" in ex else "") \
                + (", origin centre" if centre else "")
            if d["S"] is not None:
                rs = packed_all[ref_key]["S"]
                if key == ref_key:
                    bl = f"build {d['S']:.3f}  ANCHOR ({d['nS']} fr)"
                else:
                    bl = f"build {d['S']:.3f}  {100 * d['dS']:+.1f}% ({d['nS']} fr)"
                col = (40, 120, 40, 255) if key == ref_key or abs(d["dS"]) <= 0.05 else (190, 30, 30, 255)
            else:
                bl, col = "build: by eye (no standing frame)", (90, 80, 90, 255)
            y = 6
            for txt, c, fs in ((key, (30, 20, 40, 255), 19), (f"{len(sm)} frames, {flags}", (60, 50, 60, 255), 13),
                               (f"scale: {d['how']}", (60, 50, 60, 255), 13), (bl, col, 15)):
                dr.text((8, y), txt, fill=c, font=font(fs))
                y += fs + 6
            blocks.append(blk)
    maxw = max(3600, max(b.width for b in blocks))
    rows, cur, w = [], [], 0
    for b in blocks:
        if cur and w + b.width > maxw:
            rows.append(cur)
            cur, w = [], 0
        cur.append(b)
        w += b.width + 6
    rows.append(cur)
    head = 58
    H = head + sum(max(b.height for b in r) + 6 for r in rows)
    sheet = Image.new("RGBA", (maxw, H), (60, 52, 58, 255))
    d = ImageDraw.Draw(sheet)
    d.text((10, 8), f"cast scale sheet: every animation at {P:.0f} px per unit. Brown: ground. Dashed magenta: the "
                    "kind's helmet top in its reference loop. Cyan: measured helmet brim. Green tick: eye line. Blue "
                    "cross: centre anchor (drawn 0.75 up).", fill=(240, 232, 220, 255), font=font(18))
    d.text((10, 32), "build = helmet brim width / eye-line height on standing frames (rusher: goggles-to-head-top / "
                     "eye-line height); red = more than 5% off the anchor (the reference loop).",
           fill=(240, 232, 220, 255), font=font(18))
    y = head
    for r in rows:
        x = 0
        for b in r:
            sheet.alpha_composite(b, (x, y))
            x += b.width + 6
        y += max(b.height for b in r) + 6
    sheet.convert("RGB").save(os.path.join(PREVIEW, "cast_scale_sheet.png"))


def cast_new_anims(cuts_all, packed_all, keys=None):
    P = 168.0
    pts = ["rifleman.shoot", "grenadier.throw", "nest.fire", "boss.drive", "boss.shove", "boss.cannon"]
    keys = [k for k in (keys or NEW + pts) if k in cuts_all]
    blocks = []
    for key in keys:
        imgs, anc, ppm = cuts_all[key]
        d = packed_all[key]
        s = P / ppm
        sm = [resize_rgba(im, s) for im in imgs]
        an = [(x * s, y * s) for x, y in anc]
        centre = d["extra"].get("origin") == "center"
        per_line = 4 if key.startswith("boss") else 8
        cellw = int(max(im.width for im in sm)) + 14
        up = int(max(a[1] for a in an) + 30)
        down = int(max(im.height - a[1] for im, a in zip(sm, an)) + 24)
        lines = (len(sm) + per_line - 1) // per_line
        W, H = per_line * cellw + 20, lines * (up + down) + 34
        blk = Image.new("RGBA", (W, H), (226, 214, 190, 255))
        dr = ImageDraw.Draw(blk)
        ex = d["extra"]
        info = [key, f"{len(sm)} fr", "loop" if ex.get("loop") else "once"]
        if "loopFrom" in ex:
            info.append(f"loopFrom {ex['loopFrom']}")
        if centre:
            info.append("origin centre")
        for f in ("muzzle", "hand"):
            if f in ex:
                info.append(f"{f} {ex[f]}")
        dr.text((10, 6), "   ".join(info), fill=(30, 20, 40, 255), font=font(20))
        for i, (im, (ax, ay)) in enumerate(zip(sm, an)):
            li, ci = divmod(i, per_line)
            gy = 34 + li * (up + down) + up
            cx = 10 + ci * cellw + cellw // 2
            if not centre:
                dr.line([(cx - cellw // 2 + 6, gy), (cx + cellw // 2 - 6, gy)], fill=(120, 80, 60, 255), width=2)
            blk.alpha_composite(im, (int(round(cx - ax)), int(round(gy - ay))))
            dr.line([(cx - 9, gy), (cx + 9, gy)], fill=(20, 110, 230, 255), width=2)
            dr.line([(cx, gy - 9), (cx, gy + 9)], fill=(20, 110, 230, 255), width=2)
            if "muzzleF" in ex:
                mx, my = ex["muzzleF"][i]
                dr.ellipse([cx + mx * P - 5, gy - my * P - 5, cx + mx * P + 5, gy - my * P + 5],
                           outline=(255, 40, 40, 255), width=2)
            if "headTop" in ex and ex["headTop"][i]:
                hx, hy = ex["headTop"][i]
                dr.ellipse([cx + hx * P - 6, gy - hy * P - 6, cx + hx * P + 6, gy - hy * P + 6],
                           outline=(255, 200, 0, 255), width=3)
            if "hand" in ex and i == ex.get("fire"):
                hx, hy = ex["hand"]
                dr.ellipse([cx + hx * P - 7, gy - hy * P - 7, cx + hx * P + 7, gy - hy * P + 7],
                           outline=(255, 220, 0, 255), width=3)
            dr.text((cx - cellw // 2 + 4, gy + 6), str(i), fill=(60, 40, 50, 255), font=font(14))
        blocks.append(blk)
    if not blocks:
        return
    maxw = max(3400, max(b.width for b in blocks))
    rows, cur, w = [], [], 0
    for b in blocks:
        if cur and w + b.width > maxw:
            rows.append(cur)
            cur, w = [], 0
        cur.append(b)
        w += b.width + 8
    rows.append(cur)
    H = sum(max(b.height for b in r) + 8 for r in rows)
    sheet = Image.new("RGBA", (maxw, H), (50, 44, 52, 255))
    y = 0
    for r in rows:
        x = 0
        for b in r:
            sheet.alpha_composite(b, (x, y))
            x += b.width + 8
        y += max(b.height for b in r) + 8
    sheet.convert("RGB").save(os.path.join(PREVIEW, "cast_new_anims.png"))


KF7 = os.path.join(ROOT, "concept", "07-forest-v2-keyframe.png")
KF7_CROP = (945, 740, 1680, 1330)
KF7_GROUND = 1185


def kf7_backdrop(width, height, gy):
    kf = Image.open(KF7).convert("RGBA").crop(KF7_CROP)
    s = gy / (KF7_GROUND - KF7_CROP[1])
    piece = kf.resize((max(1, round(kf.width * s)), max(1, round(kf.height * s))), Image.LANCZOS)
    pair = Image.new("RGBA", (piece.width * 2, piece.height))
    pair.paste(piece, (0, 0))
    pair.paste(piece.transpose(Image.FLIP_LEFT_RIGHT), (piece.width, 0))
    out = Image.new("RGBA", (width, height), (40, 50, 40, 255))
    x = 0
    while x < width:
        out.alpha_composite(pair, (x, 0))
        x += pair.width
    return out


def cast_phone(cuts_all):
    out_rows = []
    keys = [k for k in ANIMS if k in cuts_all]
    for ppu in (48, 56):
        items = []
        for key in keys:
            fr = action_frame2(key)
            imgs, anc, ppm = cuts_all[key]
            fr = min(fr, len(imgs) - 1)
            im, (ax, ay) = world_sprite(cuts_all, key, fr, ppu)
            kind = key.split(".")[0]
            if kind not in ("boss", "captive"):
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
                ax = im.width - ax
            if ANIMS[key]["anchor"] == "center":
                ay += 0.6 * ppu
            items.append((key, im, ax, ay))
        maxw = 1700
        lines, cur, w = [], [], 10
        for it in items:
            if cur and w + it[1].width + 16 > maxw:
                lines.append(cur)
                cur, w = [], 10
            cur.append(it)
            w += it[1].width + 16
        lines.append(cur)
        for li, line in enumerate(lines):
            up = int(max(max(ay for *_, ay in line), 3.0 * ppu) + 14)
            height = up + int(ppu * 0.5)
            strip = kf7_backdrop(maxw, height, up)
            x = 10
            for key, im, ax, ay in line:
                centre = ANIMS[key]["anchor"] == "center"
                stage(strip, im, ax, ay, x + ax, up, shadow=0 if centre or key == "para.descend"
                      else min(im.width * 0.42, ppu * (2.6 if key.startswith("boss") else 0.5)))
                x += im.width + 16
            if li == 0:
                ImageDraw.Draw(strip).text((6, 4), f"{ppu} px per unit (true phone size, 1:1)",
                                           fill=(250, 244, 230, 255), font=font(14), stroke_width=2,
                                           stroke_fill=(30, 26, 34, 255))
            out_rows.append(strip)
    W = max(r.width for r in out_rows)
    H = sum(r.height + 4 for r in out_rows)
    sheet = Image.new("RGBA", (W, H), (30, 30, 36, 255))
    y = 0
    for r in out_rows:
        sheet.paste(r, (0, y))
        y += r.height + 4
    sheet.convert("RGB").save(os.path.join(PREVIEW, "cast_phone.png"))


def recolour_check(kind, packed, cuts, log):
    for key, d in packed.items():
        if kind not in RECOLOUR:
            continue
        mf, rr = [], []
        for src, im in zip(d["frames"], cuts[key][0]):
            a = np.asarray(src)
            op = max(1, int((a[:, :, 3] > 128).sum()))
            mf.append(paint_of(a).sum() / op)
            b = np.asarray(im).astype(np.float64)
            lab = oklab(b[:, :, :3])
            C = np.hypot(lab[:, :, 1], lab[:, :, 2])
            h = np.degrees(np.arctan2(lab[:, :, 2], lab[:, :, 1]))
            red = (b[:, :, 3] > 128) & (h > 16) & (h < 40) & (C > 0.115) & (lab[:, :, 0] < 0.66)
            rr.append(red.sum() / max(1, int((b[:, :, 3] > 128).sum())))
        med = float(np.median(mf))
        bad = [i for i, (m, r) in enumerate(zip(mf, rr)) if r > 0.004 or (med > 0.02 and m < 0.7 * med)]
        d["recolour"] = (mf, rr, bad)
        if bad:
            log.append(f"RECOLOUR {key}: check frames {bad} (paint {['%.3f' % m for m in mf]}, "
                       f"red left {['%.4f' % r for r in rr]})")


OXIDE = "#a54029"
PAINT_CANDIDATES = [("oxide red, as drawn", None), ("concept 05 paint, sampled", "#767270"),
                    ("soft steel blue-grey", "#5d6a7c"), ("steel blue-grey", "#556880"), ("petrol teal", "#2e6670"),
                    ("khaki / sand tan", "#93845a")]
BG_DIR = os.path.join(ROOT, "public", "assets", "bg")
KF5 = os.path.join(ROOT, "concept", "05-forest-keyframe.png")
KF5_PPU = 254.0
CAST_CMP = [("hero.run", 2, 1.7, 0.0), ("rifleman.shoot", 0, 4.0, 0.0), ("shield.walk", 1, 5.8, 0.0),
            ("rusher.run", 3, 7.6, 0.0), ("grenadier.throw", 2, 9.5, 0.0), ("para.descend", 0, 12.2, 1.7)]
CAST_CMP_BOSS = [("hero.run", 2, 1.5, 0.0), ("rifleman.shoot", 0, 3.4, 0.0), ("shield.walk", 1, 5.0, 0.0),
                 ("rusher.run", 3, 6.6, 0.0), ("boss.drive", 0, 11.6, 0.0)]
CAST_CMP_REF = [("rifleman.shoot", 0, 10.3, 0.0), ("shield.walk", 1, 12.0, 0.0), ("rusher.run", 3, 13.7, 0.0)]
SCENES = [("concept 05 at the same scale: painted cast | ours", "kfref"), ("forest lane (concept 05 crop)", "forest"),
          ("stone ruins (placeholder paint)", "ruins"), ("tide flats: pale sand, sea", "shore"),
          ("sunset dock gate", "dock")]
_bgc = {}


def bg_piece(name, hpx):
    key = (name, int(round(hpx)))
    if key not in _bgc:
        im = Image.open(os.path.join(BG_DIR, name + "@half.webp")).convert("RGBA")
        _bgc[key] = im.resize((max(1, round(im.width * hpx / im.height)), max(1, round(hpx))), Image.LANCZOS)
    return _bgc[key]


def place_bg(c, meta, name, x, ppu, gy, tile=False):
    m = meta[name]
    im = bg_piece(name, m["units"] * ppu)
    top = int(round(gy - (m["base"] + m["units"]) * ppu))
    if not tile:
        c.alpha_composite(im, (int(round(x)), top))
        return
    flip = im.transpose(Image.FLIP_LEFT_RIGHT)
    k = int(np.floor(-x / im.width)) - 1
    while x + k * im.width < c.width:
        c.alpha_composite(flip if k % 2 else im, (int(round(x + k * im.width)), top))
        k += 1


def haze(c, gy, ppu, col, strength=0.32):
    yu = (gy - np.arange(c.height)) / ppu
    k = np.clip(1 - yu / 3.0, 0, 1) ** 1.6 * strength
    k[yu < 0] = 0
    hb = np.zeros((c.height, c.width, 4), np.uint8)
    hb[:, :, :3] = col
    hb[:, :, 3] = (k[:, None] * 255).astype(np.uint8)
    c.alpha_composite(Image.fromarray(hb))


def vgrad(W, H, top, bottom, y0=0, y1=None):
    y1 = H if y1 is None else y1
    t = np.clip((np.arange(H) - y0) / max(1, y1 - y0), 0, 1)[:, None, None]
    g = np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t
    return Image.fromarray(np.dstack([np.broadcast_to(g, (H, W, 3)), np.full((H, W, 1), 255)]).astype(np.uint8))


def fade_edges(im, top=0, right=0):
    a = np.asarray(im).copy()
    al = a[:, :, 3].astype(np.float32)
    if top:
        al[:top, :] *= np.linspace(0, 1, top)[:, None]
    if right:
        al[:, -right:] *= np.linspace(1, 0, right)[None, :]
    a[:, :, 3] = al.astype(np.uint8)
    return Image.fromarray(a)


_kf5 = {}


def kf5():
    if "im" not in _kf5:
        _kf5["im"] = Image.open(KF5).convert("RGBA")
    return _kf5["im"]


def forest_backdrop(width, height, gy, x0=0):
    kf = kf5()
    s = (gy + 6) / 630
    top = kf.crop((0, 0, kf.width, 630)).resize((round(kf.width * s), gy + 6), Image.LANCZOS)
    src = kf.crop((0, 1185, kf.width, kf.height))
    bot = src.resize((round(kf.width * s), max(height - gy + 8, round(src.height * s))), Image.LANCZOS)
    bot = fade_edges(bot, top=8)
    out = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    for piece, y in ((top, 0), (bot, gy - 8)):
        pair = Image.new("RGBA", (piece.width * 2, piece.height))
        pair.paste(piece, (0, 0))
        pair.paste(piece.transpose(Image.FLIP_LEFT_RIGHT), (piece.width, 0))
        x = -(x0 % pair.width)
        while x < width:
            out.alpha_composite(pair, (int(x), y))
            x += pair.width
    return out


def scene_kfref(W, H, gy, ppu):
    c = forest_backdrop(W, H, gy, x0=W // 3)
    kf = kf5()
    s = ppu / KF5_PPU
    crop = kf.crop((200, 0, kf.width, kf.height))
    crop = crop.resize((round(crop.width * s), round(crop.height * s)), Image.LANCZOS)
    c.alpha_composite(fade_edges(crop, top=12, right=16), (0, int(round(gy - 1150 * s))))
    return c


def scene_ruins(W, H, gy, ppu):
    rng = np.random.default_rng(5)
    c = vgrad(W, H, (198, 212, 222), (236, 230, 214), 0, int(gy - 2 * ppu))
    d = ImageDraw.Draw(c)
    for _ in range(26):
        x, y, r = rng.uniform(-40, W + 40), gy - rng.uniform(2.6, 4.4) * ppu, rng.uniform(0.6, 1.2) * ppu
        d.ellipse([x - r, y - r, x + r, y + r], fill=(172, 186, 168))
    c = c.filter(ImageFilter.GaussianBlur(1.2))
    d = ImageDraw.Draw(c)

    def wall(x0, x1, top_u, arch=None):
        ch = 0.42 * ppu
        y = gy - 0.3 * ppu
        row = 0
        while y > gy - top_u * ppu:
            x = x0 - (row % 2) * 0.4 * ppu
            lim = x1 - max(0, (gy - y) / ppu - top_u + 1.6) * rng.uniform(0.6, 1.4) * ppu
            while x < lim:
                bw = rng.uniform(0.6, 1.1) * ppu
                col = np.array((142, 132, 118)) + rng.uniform(-1, 1) * np.array((18, 17, 15)) + rng.uniform(-6, 6, 3)
                if not (arch and abs(x + bw / 2 - arch[0]) < arch[1] and (gy - y) / ppu < arch[2]):
                    box = [x, y - ch, min(x + bw, lim), y]
                    d.rectangle(box, fill=tuple(col.astype(int)), outline=(92, 86, 78), width=2)
                    d.line([(box[0] + 2, box[1] + 2), (box[2] - 2, box[1] + 2)], fill=tuple((col + 18).astype(int)),
                           width=2)
                x += bw
            y -= ch
            row += 1
        if arch:
            ax, aw, ah = arch
            d.rectangle([ax - aw, gy - (ah - aw / ppu) * ppu, ax + aw, gy - 0.3 * ppu], fill=(96, 90, 80))
            d.ellipse([ax - aw, gy - ah * ppu - aw * 0.1, ax + aw, gy - (ah - 2 * aw / ppu) * ppu], fill=(96, 90, 80))
        for _ in range(int((x1 - x0) / ppu * 1.5)):
            mx, my, r = rng.uniform(x0, x1), gy - rng.uniform(1.0, top_u) * ppu, rng.uniform(0.08, 0.22) * ppu
            d.ellipse([mx - r * 1.6, my - r, mx + r * 1.6, my + r * 0.6], fill=(108, 128, 82))

    wall(-20, W * 0.42, 5.4, arch=(W * 0.2, 0.75 * ppu, 3.2))
    wall(W * 0.62, W + 40, 4.2)
    for cx, hu in ((W * 0.5, 3.6), (W * 0.56, 2.1)):
        w = 0.32 * ppu
        d.rectangle([cx - w, gy - hu * ppu, cx + w, gy], fill=(176, 166, 148))
        for k in (-0.5, 0, 0.5):
            d.line([(cx + k * w, gy - hu * ppu + 4), (cx + k * w, gy)], fill=(140, 130, 116), width=2)
        d.rectangle([cx - w * 1.3, gy - hu * ppu - 0.2 * ppu, cx + w * 1.3, gy - hu * ppu], fill=(166, 156, 138))
    haze(c, gy, ppu, (232, 228, 214), 0.36)
    yt = int(gy - 0.55 * ppu)
    band = vgrad(W, H - yt, (196, 188, 170), (96, 90, 80), int(0.3 * ppu), H - yt)
    bd = ImageDraw.Draw(band)
    bd.line([(0, 0), (W, 0)], fill=(150, 142, 126), width=2)
    x = rng.uniform(0, 1) * ppu
    while x < W:
        bd.line([(x, 2), (x - 0.15 * ppu, band.height)], fill=(132, 124, 110), width=2)
        x += rng.uniform(0.9, 1.5) * ppu
    bd.line([(0, int(0.5 * ppu)), (W, int(0.5 * ppu))], fill=(132, 124, 110), width=2)
    c.alpha_composite(band, (0, yt))
    return c


def scene_real(kind, W, H, gy, ppu, meta):
    c = Image.new("RGBA", (W, H), (30, 24, 50, 255))
    S = max(W, meta["sky"]["units"] * ppu, gy)
    sky = bg_piece("sky", S)
    c.alpha_composite(sky, (int((W - sky.width) / 2), int(round(gy - S))))
    place_bg(c, meta, "clouds_a", -0.2 * W, ppu, gy, tile=True)
    if kind == "shore":
        place_bg(c, meta, "sea", 0, ppu, gy, tile=True)
        place_bg(c, meta, "sun", W * 0.55, ppu, gy)
        place_bg(c, meta, "far_wrecks_a", W * 0.05, ppu, gy)
        haze(c, gy, ppu, (246, 206, 178))
        place_bg(c, meta, "ground_sand", 0, ppu, gy, tile=True)
    else:
        place_bg(c, meta, "far_cranes", W * 0.3, ppu, gy)
        place_bg(c, meta, "mid_dockgate", -0.12 * W, ppu, gy)
        place_bg(c, meta, "near_containers", W * 0.55, ppu, gy)
        haze(c, gy, ppu, (246, 206, 178))
        place_bg(c, meta, "ground_dock", 0, ppu, gy, tile=True)
    return c


def scene(sc, W, H, gy, ppu, meta):
    if sc == "kfref":
        return scene_kfref(W, H, gy, ppu)
    if sc == "forest":
        return forest_backdrop(W, H, gy, x0=int(W * 0.9))
    if sc == "ruins":
        return scene_ruins(W, H, gy, ppu)
    return scene_real(sc, W, H, gy, ppu, meta)


def cast_sprite(cuts, key, fr, ppu, paint):
    imgs, anc, ppm = cuts[key]
    fr = min(fr, len(imgs) - 1)
    kind = key.split(".")[0]
    im = recolour(imgs[fr], paint, face=kind == "boss", tune=PAINT_TUNE.get(kind)) if kind in RECOLOUR else imgs[fr]
    s = ppu / ppm
    im, (ax, ay) = resize_rgba(im, s), (anc[fr][0] * s, anc[fr][1] * s)
    if kind not in ("hero", "boss"):
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        ax = im.width - ax
    return im, ax, ay


def stage(cell, im, ax, ay, x, foot, hero=False, shadow=0.0):
    if shadow:
        sh = Image.new("RGBA", cell.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([x - shadow, foot - shadow * 0.18, x + shadow, foot + shadow * 0.18],
                                   fill=(30, 20, 50, 110))
        cell.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2)))
    draw = screen_outline(im, 1.5, rim=(250, 236, 200) if hero else None)
    pad = (draw.width - im.width) // 2
    cell.alpha_composite(draw, (int(round(x - ax)) - pad, int(round(foot - ay)) - pad))


def cmp_cell(base, sc, cuts, ppu, gy, paint, cache):
    cell = base.copy()
    cast = CAST_CMP_REF if sc == "kfref" else CAST_CMP_BOSS if sc == "dock" else CAST_CMP
    for key, fr, xu, yu in cast:
        if key not in cuts:
            continue
        if (key, fr, paint) not in cache:
            cache[(key, fr, paint)] = cast_sprite(cuts, key, fr, ppu, paint)
        im, ax, ay = cache[(key, fr, paint)]
        sw = 0 if yu else (3.0 if key.startswith("boss") else 0.38) * ppu
        stage(cell, im, ax, ay, xu * ppu, gy - yu * ppu, key.startswith("hero"), sw)
    return cell


def swatch_label(d, x, y, label, paint):
    sw = tuple(int((paint or OXIDE)[i:i + 2], 16) for i in (1, 3, 5))
    d.rectangle([x, y, x + 40, y + 40], fill=sw + (255,), outline=(230, 226, 214, 255))
    d.text((x + 50, y + 2), label, fill=(230, 226, 214, 255), font=font(15))
    d.text((x + 50, y + 22), paint or OXIDE, fill=(170, 166, 160, 255), font=font(14))


def palette_compare(cuts):
    meta = json.load(open(os.path.join(ROOT, "src", "data", "bg.json")))
    LW, TH, G = 250, 64, 6
    cache = {}
    W, H = 844, 390
    ppu, gy = 86 / 1.55, int(round(H * 0.8))
    bases = {sc: scene(sc, W, H, gy, ppu, meta) for _l, sc in SCENES}
    sheet = Image.new("RGBA", (LW + len(SCENES) * (W + G), TH + len(PAINT_CANDIDATES) * (H + G)), (28, 28, 34, 255))
    d = ImageDraw.Draw(sheet)
    for ci, (label, _sc) in enumerate(SCENES):
        d.text((LW + ci * (W + G) + 8, 22), label, fill=(230, 226, 214, 255), font=font(18))
    for ri, (label, paint) in enumerate(PAINT_CANDIDATES):
        y0 = TH + ri * (H + G)
        swatch_label(d, 12, y0 + 12, label + ("  (chosen)" if paint == ENEMY_PAINT else ""), paint)
        for ci, (_l, sc) in enumerate(SCENES):
            sheet.paste(cmp_cell(bases[sc], sc, cuts, ppu, gy, paint, cache), (LW + ci * (W + G), y0))
    sheet.convert("RGB").save(os.path.join(PREVIEW, "enemy_palette_candidates.png"))
    print("written", os.path.join(PREVIEW, "enemy_palette_candidates.png"), sheet.size)
    for hero_px, W, H, name in ((86, 844, 390, "enemy_palette_compare.png"), (64, 628, 290, "enemy_palette_compare_64.png")):
        ppu, gy = hero_px / 1.55, int(round(H * 0.8))
        cache = {}
        sheet = Image.new("RGBA", (LW + 2 * (W + G), TH + len(SCENES) * (H + G)), (28, 28, 34, 255))
        d = ImageDraw.Draw(sheet)
        for ci, (label, paint) in enumerate((("before: oxide red, as drawn", None), ("after: ENEMY_PAINT", ENEMY_PAINT))):
            swatch_label(d, LW + ci * (W + G) + 8, 12, label, paint)
        for ri, (label, sc) in enumerate(SCENES):
            y0 = TH + ri * (H + G)
            yy = y0 + 8
            for line in label.replace(": ", ":\n").replace(" | ", "\n| ").split("\n"):
                d.text((12, yy), line, fill=(230, 226, 214, 255), font=font(15))
                yy += 20
            base = scene(sc, W, H, gy, ppu, meta)
            for ci, paint in enumerate((None, ENEMY_PAINT)):
                sheet.paste(cmp_cell(base, sc, cuts, ppu, gy, paint, cache), (LW + ci * (W + G), y0))
        sheet.convert("RGB").save(os.path.join(PREVIEW, name))
        print("written", os.path.join(PREVIEW, name), sheet.size)


def main():
    args = sys.argv[1:]
    if "--level" in args and args[args.index("--level") + 1] != "1":
        lvl = args[args.index("--level") + 1]
        if lvl not in ("2", "3", "4"):
            raise SystemExit("pack_chars.py: only --level 2, 3 and 4 are known")
        return {"2": l2_main, "3": l3_main, "4": l4_main}[lvl](args)
    want = ({a for a in args if not a.startswith("--")} or {"enemies", "boss"}) - {"hero"}
    if "--palette-compare" in args:
        log, cuts = [], {}
        for kind in sorted({k.split(".")[0] for k, *_r in CAST_CMP + CAST_CMP_BOSS + CAST_CMP_REF} - {"hero"}):
            packed = process_kind(kind, log)
            for key, (imgs, anc) in cut_all(kind, packed, 0, paint=None, graded=False).items():
                cuts[key] = (imgs, anc, packed[key]["ppm"])
        os.makedirs(PREVIEW, exist_ok=True)
        palette_compare(cuts)
        return
    if "--preview-only" in args or "--audit" in args:
        want = set()
    log = []
    cuts_all, packed_all = {}, {}
    for group in ("enemies", "boss"):
        anims, sheets = {}, {}
        for kind, (g, *_rest) in KINDS.items():
            if g != group:
                continue
            packed = process_kind(kind, log)
            if not packed:
                continue
            cuts = cut_all(kind, packed, OUTLINE[group])
            recolour_check(kind, packed, cuts, log)
            packcheck(kind, cuts, packed)
            for key, (imgs, anc) in cuts.items():
                cuts_all[key] = (imgs, anc, packed[key]["ppm"])
                packed_all[key] = packed[key]
            if group not in want:
                continue
            items = []
            for key in [k for k in ANIMS if k in cuts]:
                imgs, anc = cuts[key]
                extra = dict(packed[key]["extra"])
                if OUTLINE[group]:
                    extra["outlined"] = True
                items.append((key, imgs, anc, packed[key]["ppm"], packed[key]["dur"], extra))
            pack_sheets(kind, items, anims, sheets)
        if group in want and anims:
            os.makedirs(JSON_DIR, exist_ok=True)
            order = {k: i for i, k in enumerate(ANIMS)}
            doc = {"sheets": sheets, "anims": {k: anims[k] for k in sorted(anims, key=lambda k: order[k])}}
            with open(os.path.join(JSON_DIR, f"{group}.json"), "w") as f:
                json.dump(doc, f, separators=(",", ":"))
            log.append(f"{group}.json: sheets {sheets}")
    print("\n".join(log))
    if "--no-preview" not in args:
        os.makedirs(PREVIEW, exist_ok=True)
        cast_scale_sheet(cuts_all, packed_all)
        if "--audit" not in args:
            overview(cuts_all)
            cast_new_anims(cuts_all, packed_all)
            cast_phone(cuts_all)
        print("previews written to art-src/preview/")


L2_SRC = os.path.join(ROOT, "art-src", "l2", "boss")
L2_JSON = os.path.join(ROOT, "src", "data", "atlas", "l2", "boss.json")
L2_PREVIEW = os.path.join(ROOT, "art-src", "preview", "l2")
L2_SHEET = "l2/vulture"
L2_PPM = 96
L2_ZONE = "2D"
L2_KEYFRAME = os.path.join(ROOT, "concept", "12-canyon-convoy-keyframe.png")
VUL_LEN = 8.0
ROTOR_R = 2.75
ROTOR_RY = 0.16
CMDR_H = 1.8
VUL_SRC = dict(post=(868, 625), sill=715, frame=(756, 705, 1452, 786), bay=(766, 780, 1411, 1010),
               doors=((835, 1105), (1107, 1365)), bay_y=(787, 917), skid_y=925, ring=(1520, 458),
               smoke=((958, 190), (1088, 196), (1508, 214)))
CMDR = {
    "idle": (True, 0.11, 1.0, 250, None),
    "fire": (True, 0.06, 0.95, 325, None),
    "hurt": (False, 0.07, 1.0, 228, None),
    "dazed": (True, 0.12, 0.9, 258, None),
    "bonk": (False, 0.1, 0.9, 240, None),
}
CMDR_FIRE = [1, 3, 5, 7]


def l2_src(name):
    return os.path.join(L2_SRC, name)


def l2_body_geom(img):
    a = np.asarray(img)[:, :, 3] > 128
    H, W = a.shape
    ys, xs = np.nonzero(a)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    ppu = (x1 - x0) / VUL_LEN
    top = np.array([np.argmax(a[:, x]) if a[:, x].any() else H for x in range(W)])
    bot = np.array([H - 1 - np.argmax(a[::-1, x]) if a[:, x].any() else -1 for x in range(W)])
    caps = []
    for lo, hi in ((0.15, 0.45), (0.7, 0.95)):
        seg = top[int(x0 + lo * (x1 - x0)):int(x0 + hi * (x1 - x0))]
        m = seg.min()
        cx = np.nonzero(seg <= m + 4)[0] + int(x0 + lo * (x1 - x0))
        caps.append(((cx.min() + cx.max() + 1) / 2, float(m), cx.max() + 1 - cx.min()))
    low = np.nonzero(bot >= bot.max() - 3)[0]
    return dict(box=(x0, y0, x1, y1), c=((x0 + x1) / 2, (y0 + y1) / 2), ppu=ppu, rotorF=caps[0][:2],
                rotorR=caps[1][:2], cap_w=(caps[0][2] + caps[1][2]) / 2, skidA=(low.min(), bot.max() + 1),
                skidB=(low.max() + 1, bot.max() + 1))


def l2_units(g, p):
    return [round((p[0] - g["c"][0]) / g["ppu"], 3), round((g["c"][1] - p[1]) / g["ppu"], 3)]


def l2_points(g):
    s = VUL_SRC
    pts = {"rotorF": g["rotorF"], "rotorR": g["rotorR"], "door": (s["post"][0], s["sill"]), "gun": s["post"],
           "belly": ((s["doors"][0][0] + s["doors"][1][1]) / 2, s["bay_y"][1]), "rope": s["ring"],
           "skidA": g["skidA"], "skidB": g["skidB"]}
    for i, p in enumerate(s["smoke"]):
        pts[f"smoke{i + 1}"] = p
    return {k: l2_units(g, p) for k, p in pts.items()}


def l2_worn(body, worn):
    bb, wb = bbox(np.asarray(body), 128), bbox(np.asarray(worn), 128)
    w = worn.crop(wb).resize((bb[2] - bb[0], bb[3] - bb[1]), Image.LANCZOS)
    full = Image.new("RGBA", body.size, (0, 0, 0, 0))
    full.paste(w, bb[:2])
    A = np.asarray(body).astype(np.float64)
    Wa = np.asarray(full).astype(np.float64)
    t = np.clip((Wa[:, :, 3] - 64) / 128, 0, 1)[:, :, None]
    rgb = Wa[:, :, :3] * t + A[:, :, :3] * (1 - t)
    return Image.fromarray(np.dstack([rgb, A[:, :, 3]]).astype(np.uint8))


def l2_parts():
    im = Image.open(l2_src("vulture_parts.png")).convert("RGBA")
    a = np.asarray(im)
    m = a[:, :, 3] > 40
    lab, n = ndimage.label(ndimage.binary_dilation(m, iterations=6))
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    keep = [i + 1 for i in np.argsort(sizes)[::-1][:6]]
    objs = ndimage.find_objects(lab)
    items = []
    for j in keep:
        sy, sx = objs[j - 1]
        cut_ = a[sy, sx].copy()
        cut_[lab[sy, sx] != j] = 0
        items.append(((sy.start + sy.stop) / 2, (sx.start + sx.stop) / 2, Image.fromarray(cut_)))
    H = a.shape[0]
    top = sorted([it for it in items if it[0] < H / 2], key=lambda t: t[1])
    bot = sorted([it for it in items if it[0] >= H / 2], key=lambda t: t[1])
    names = dict(zip(("hub", "blade"), [t[2] for t in top]))
    names.update(zip(("bomb", "smoke", "rope", "rope_end"), [t[2] for t in bot]))
    return {k: v.crop(v.getbbox()) for k, v in names.items()}


def _blade_at(blade, e, T, v, size, c, alpha):
    L = float(np.hypot(*v))
    s = max(L, 2.0) / max(1.0, blade.width - e)
    al = np.arctan2(v[1], v[0])
    ca, sa = np.cos(al), np.sin(al)
    a_, b_ = ca / s, sa / s
    d_, e2 = -sa, ca
    data = (a_, b_, -(a_ * c[0] + b_ * c[1]) + e, d_, e2, -(d_ * c[0] + e2 * c[1]) + T / 2)
    lay = blade.transform(size, Image.AFFINE, data, resample=Image.BICUBIC)
    if alpha < 1:
        arr = np.asarray(lay).copy()
        arr[:, :, 3] = (arr[:, :, 3] * alpha).astype(np.uint8)
        lay = Image.fromarray(arr)
    return lay


def l2_rotor(parts, g, slow=False):
    from PIL import ImageDraw
    P = 2 * L2_PPM
    hub, blade = parts["hub"], parts["blade"]
    ha = np.asarray(hub)[:, :, 3] > 128
    rows = np.nonzero(ha.any(1))[0]
    base = np.nonzero(ha[rows.max() - 6])[0]
    k = (g["cap_w"] / g["ppu"]) * P / (base.max() - base.min() + 1)
    hub = resize_rgba(hub, k)
    ha = np.asarray(hub)[:, :, 3] > 128
    widths = ha.sum(1)
    root_y = int(np.argmax(widths[: int(0.8 * len(widths))]))
    bt = blade.height
    blade = blade.resize((int(round(ROTOR_R * P * blade.width / (blade.width - bt / 2))), max(3, int(0.085 * P))),
                         Image.LANCZOS)
    e, T = bt / 2 * blade.width / parts["blade"].width, blade.height
    R, r = ROTOR_R * P, ROTOR_RY * P
    W = int(2 * R + 0.3 * P)
    Hc = int(hub.height + r + 0.25 * P)
    ax, ay = W / 2, Hc - 2
    c = (ax, ay - hub.height + root_y)
    frames = []
    n, step = (8, 15.0) if slow else (6, 20.0)
    for j in range(n):
        can = Image.new("RGBA", (W, Hc), (0, 0, 0, 0))
        disc = Image.new("RGBA", (W, Hc), (0, 0, 0, 0))
        d = ImageDraw.Draw(disc)
        box = lambda f: (c[0] - R * f, c[1] - r * f, c[0] + R * f, c[1] + r * f)
        if not slow:
            d.ellipse(box(1.0), fill=(150, 144, 136, 84))
            lay = Image.new("RGBA", (W, Hc), (0, 0, 0, 0))
            dl = ImageDraw.Draw(lay)
            for i, f in enumerate((0.42, 0.58, 0.7, 0.82, 0.9)):
                st = (j * 60 + i * 47) % 360
                dl.arc(box(f), st, st + 150, fill=(44, 38, 44, 120), width=3)
                dl.arc(box(f), st + 180, st + 290, fill=(226, 218, 200, 110), width=3)
            dl.ellipse(box(0.955), outline=(240, 230, 208, 150), width=5)
            dl.ellipse(box(1.0), outline=(40, 30, 44, 150), width=3)
            disc.alpha_composite(lay)
        else:
            d.ellipse(box(1.0), fill=(86, 80, 78, 18))
            d.ellipse(box(1.0), outline=(40, 30, 44, 40), width=2)
        disc = disc.filter(ImageFilter.GaussianBlur(1.4))
        can.alpha_composite(disc)
        smear = [(0, 0.55), (6, 0.32), (12, 0.2), (18, 0.12), (24, 0.07)] if not slow else [(0, 1.0), (3, 0.3),
                                                                                              (6, 0.12)]
        front = []
        for b in range(3):
            th0 = np.radians(j * step + b * 120)
            for dth, alpha in smear[::-1]:
                th = th0 - np.radians(dth)
                v = (R * np.cos(th), r * np.sin(th))
                lay = _blade_at(blade, e, T, v, (W, Hc), c, alpha)
                if np.sin(th) > 0:
                    front.append(lay)
                else:
                    can.alpha_composite(lay)
        can.alpha_composite(hub, (int(round(ax - hub.width / 2)), int(round(ay - hub.height))))
        for lay in front:
            can.alpha_composite(lay)
        frames.append(can)
    return frames, (ax, ay)


def l2_bay(body, bomb, g):
    s = VUL_SRC
    x0, y0, x1, y1 = s["bay"]
    base = body.crop((x0, y0, x1, y1))
    dy0, dy1 = s["bay_y"]
    h = dy1 - dy0
    skid = np.asarray(base).copy()
    skid[: s["skid_y"] - y0] = 0
    skid = Image.fromarray(skid)
    out = []
    for phi in (0, 45, 90, 135, 90, 45, 0):
        f = base.copy()
        if phi:
            for dx0, dx1 in s["doors"]:
                w = dx1 - dx0
                plate = body.crop((dx0, dy0, dx1, dy1))
                cav = np.zeros((h, w, 4), np.float64)
                tt = np.linspace(0, 1, h)[:, None]
                cav[:, :, 0] = 26 + 30 * tt
                cav[:, :, 1] = 18 + 24 * tt
                cav[:, :, 2] = 24 + 18 * tt
                cav[:, :, 3] = 255
                cav[:6], cav[-4:] = (38, 24, 52, 255), (38, 24, 52, 255)
                cav[:, :4], cav[:, -4:] = (38, 24, 52, 255), (38, 24, 52, 255)
                cav = Image.fromarray(cav.astype(np.uint8))
                bm = resize_rgba(bomb, 0.78 * h / bomb.height)
                bm = Image.fromarray((np.asarray(bm).astype(np.float64) * [0.62, 0.6, 0.62, 1]).astype(np.uint8))
                cav.alpha_composite(bm, ((w - bm.width) // 2, h - bm.height - 6))
                pl = np.asarray(plate)
                cav_a = np.asarray(cav).copy()
                cav_a[:, :, 3] = np.minimum(cav_a[:, :, 3], pl[:, :, 3])
                f.paste(Image.fromarray(cav_a), (dx0 - x0, dy0 - y0))
                ph = abs(np.cos(np.radians(phi)))
                if phi < 90:
                    p2 = plate.resize((w, max(2, int(round(h * ph)))), Image.LANCZOS)
                    f.alpha_composite(p2, (dx0 - x0, dy1 - y0 - p2.height))
                elif phi == 90:
                    edge = Image.new("RGBA", (w, 7), (38, 24, 52, 255))
                    f.alpha_composite(edge, (dx0 - x0, dy1 - y0 - 4))
                else:
                    inner = np.asarray(plate.transpose(Image.FLIP_TOP_BOTTOM)).astype(np.float64)
                    lum = inner[:, :, :3].mean(axis=2, keepdims=True)
                    inner[:, :, :3] = (0.5 * inner[:, :, :3] + 0.5 * lum) * 0.55
                    p2 = Image.fromarray(inner.astype(np.uint8)).resize((w, max(2, int(round(h * ph)))),
                                                                       Image.LANCZOS)
                    f.alpha_composite(p2, (dx0 - x0, dy1 - y0))
            f.alpha_composite(skid)
        out.append(f)
    belly = ((s["doors"][0][0] + s["doors"][1][1]) / 2 - x0, dy1 - y0)
    return out, belly


def l2_bombs(bomb, smoke):
    P = 2 * L2_PPM
    bm = resize_rgba(bomb, 0.6 * P / bomb.width)
    fall, fa = [], []
    for k in range(4):
        r = bm.rotate(-90 * k, resample=Image.BICUBIC, expand=True)
        fall.append(r)
        fa.append((r.width / 2, r.height / 2))
    a = np.asarray(bm)[:, :, 3] > 128
    ys, xs = np.nonzero(a)
    fuse = (xs.min() + 4, float(np.mean(ys[xs < xs.min() + 8])))
    wisp = resize_rgba(smoke, 0.32 * P / smoke.width)
    wa = np.asarray(wisp).astype(np.float64)
    wh, ww = wa.shape[:2]
    tall = np.concatenate([wa, wa], axis=0)
    pad = int(0.6 * P)
    W = bm.width + 2 * pad
    Hh = bm.height + wh + pad
    dud, da, fuses = [], [], []
    for j, ang in enumerate((0, 3, 5, 3, 0, -3, -5, -3)):
        can = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
        cx, cy = W / 2, Hh - 4 - bm.height / 2
        r = bm.rotate(ang, resample=Image.BICUBIC, expand=True)
        can.alpha_composite(r, (int(round(cx - r.width / 2)), int(round(cy - r.height / 2))))
        t = np.radians(ang)
        fx, fy = fuse[0] - bm.width / 2, fuse[1] - bm.height / 2
        px = cx + fx * np.cos(t) + fy * np.sin(t)
        py = cy - fx * np.sin(t) + fy * np.cos(t)
        off = int(round(j * wh / 8))
        win = tall[off:off + wh].copy()
        yy = np.linspace(0, 1, wh)
        fade = np.clip(yy / 0.45, 0, 1) * np.clip((1 - yy) / 0.12, 0, 1)
        win[:, :, 3] = np.clip(win[:, :, 3] * 1.35, 0, 255) * fade[:, None]
        sway = np.zeros_like(win)
        for y in range(wh):
            sh = int(round(3 * np.sin(2 * np.pi * (y / wh + j / 8)) * (1 - yy[y])))
            sway[y] = np.roll(win[y], sh, axis=0)
        wl = Image.fromarray(sway.astype(np.uint8))
        can.alpha_composite(wl, (int(round(px - ww * 0.35)), int(round(py - wh + 4))))
        ca = np.asarray(can)[:, :, 3] > 128
        body_rows = np.nonzero(ca[:, int(cx - bm.width * 0.4):int(cx + bm.width * 0.4)].any(1))[0]
        da.append((cx, float(body_rows.max() + 1)))
        fuses.append((px, py))
        dud.append(can)
    return fall, fa, dud, da, fuses


def l2_rope(parts):
    P = 2 * L2_PPM

    def thick(im, rows):
        a = np.asarray(im)[:, :, 3] > 128
        return float(np.median([a[y].sum() for y in rows if a[y].any()]))
    rope, end = parts["rope"], parts["rope_end"]
    rope = resize_rgba(rope, 0.12 * P / thick(rope, range(10, rope.height - 10)))
    end = resize_rgba(end, 0.12 * P / thick(end, range(4, 40)))
    a = np.asarray(rope).astype(np.float64)
    lum = a[:, :, :3].mean(axis=2)
    H = a.shape[0]
    best, bp = 1e9, H // 2
    for p in range(int(H * 0.3), int(H * 0.8)):
        dd = np.abs(lum[6:12] - lum[6 + p:12 + p]).mean()
        if dd < best:
            best, bp = dd, p
    seg = a[6:6 + bp].copy()
    n = min(8, bp // 4)
    for i in range(n):
        w = (i + 1) / (n + 1)
        seg[bp - n + i] = seg[bp - n + i] * (1 - w) + a[6 + i] * w
    seg = Image.fromarray(seg.astype(np.uint8))
    return seg, (seg.width / 2, 0.0), bp / P, end, (end.width / 2, 0.0)


def l2_cmdr(name, factor, post_guess, order, ppu_idle):
    frames = [clean(f) for f in load(l2_src(f"cmdr_{name}.gif"))]
    if order:
        frames = [frames[i] for i in order]
    anchors, heads, muzzles = [], [], []
    for f in frames:
        a = np.asarray(f)[:, :, 3] > 128
        ys, xs = np.nonzero(a)
        lo = max(0, post_guess - 110)
        win = a[:, lo:post_guess + 110]
        cols = np.nonzero(win.any(0))[0]
        foot = max(np.nonzero(win[:, c])[0].max() for c in cols)
        best = None
        for y in range(foot - 30, foot - 3):
            row = np.nonzero(a[y])[0]
            if not len(row):
                continue
            runs, s0, p0 = [], row[0], row[0]
            for x in row[1:]:
                if x != p0 + 1:
                    runs.append((s0, p0))
                    s0 = x
                p0 = x
            runs.append((s0, p0))
            for r0, r1 in runs:
                cxr = (r0 + r1) / 2
                if 30 <= r1 - r0 <= 220 and (best is None or abs(cxr - post_guess) < abs(best[0] - post_guess)):
                    best = (cxr, y)
        anchors.append((best[0] if best else float(post_guess), float(foot + 1)))
        left = xs < 0.5 * a.shape[1]
        ty = ys[left].min()
        heads.append((float(np.median(xs[left][ys[left] == ty])), float(ty)))
        mx = xs.min()
        sel = xs < mx + 22
        muzzles.append((float(xs[sel].mean()), float(ys[sel].mean())))
    sc = L2_PPM * factor / ppu_idle
    return frames, anchors, sc, heads, muzzles


def l2_grade(img, key):
    out = grade(img, "boss", zone=L2_ZONE, name=key)
    if key != "vulture.death":
        return out
    plain = np.asarray(grade(img, "boss", zone=L2_ZONE)).astype(np.float64)
    a = np.asarray(img).astype(np.float64)
    lab = oklab(a[:, :, :3])
    C = np.hypot(lab[:, :, 1], lab[:, :, 2])
    h = np.degrees(np.arctan2(lab[:, :, 2], lab[:, :, 1])) % 360
    fire = (_smooth(0.62, 0.72, lab[:, :, 0]) * _smooth(0.1, 0.14, C) * (h > 35) * (h < 115))[:, :, None]
    o = np.asarray(out).astype(np.float64)
    return Image.fromarray((o * (1 - fire) + plain * fire).astype(np.uint8))


def l2_item(key, frames, anchors, sc, dur, loop, extra=None, graded=True):
    srcs = [l2_grade(f, key) if graded else f for f in frames]
    imgs, anc = cut(srcs, sc, lambda i: anchors[i])
    return (key, imgs, anc, L2_PPM, dur, dict(loop=loop, **(extra or {})))


def l2_build(log):
    body = Image.open(l2_src("vulture_body.png")).convert("RGBA")
    g = l2_body_geom(body)
    sc = L2_PPM / g["ppu"]
    pts = l2_points(g)
    c = g["c"]
    items = []
    size = [VUL_LEN, round((g["box"][3] - g["box"][1]) / g["ppu"], 3)]
    items.append(l2_item("vulture.body", [body], [c], sc, 0.1, False,
                         dict(origin="center", points=pts, size=size)))
    worn = None
    if os.path.exists(l2_src("vulture_body_worn.png")):
        worn = l2_worn(body, Image.open(l2_src("vulture_body_worn.png")).convert("RGBA"))
        items.append(l2_item("vulture.body.worn", [worn], [c], sc, 0.1, False,
                             dict(origin="center", points=pts, size=size)))
    fx0, fy0, fx1, fy1 = VUL_SRC["frame"]
    for key, im in (("vulture.doorframe", body), ("vulture.doorframe.worn", worn)):
        if im is None:
            continue
        ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ov.paste(im.crop((fx0, fy0, fx1, fy1)), (fx0, fy0))
        items.append(l2_item(key, [ov], [c], sc, 0.1, False, dict(origin="center", attach="body")))
    parts = l2_parts()
    ref = l2_src(os.path.join("layout", "body_rotors.png"))
    if not os.path.exists(ref):
        l2_body_rotors(body, g, parts)[0].save(ref)
    for key, slow, dur in (("vulture.rotor", False, 0.035), ("vulture.rotor.slow", True, 0.09)):
        fr, anc = l2_rotor(parts, g, slow)
        items.append(l2_item(key, fr, [anc] * len(fr), 0.5, dur, True, dict(attach=["rotorF", "rotorR"])))
    bay, belly = l2_bay(body, parts["bomb"], g)
    items.append(l2_item("vulture.bay", bay, [belly] * len(bay), sc, 0.06, False, dict(attach="belly", open=3)))
    fall, fa, dud, da, fuses = l2_bombs(parts["bomb"], parts["smoke"])
    items.append(l2_item("proj.vbomb", fall, fa, 0.5, 0.08, True, dict(origin="center")))
    items.append(l2_item("proj.vbomb.dud", dud, da, 0.5, 0.11, True,
                         dict(fuse=[[round((x - ax) / (2 * L2_PPM), 3), round((ay - y) / (2 * L2_PPM), 3)]
                                    for (x, y), (ax, ay) in zip(fuses, da)])))
    seg, sa, tile, end, ea = l2_rope(parts)
    items.append(l2_item("vulture.rope", [seg], [sa], 0.5, 0.1, False, dict(attach="rope", tile=round(tile, 3))))
    items.append(l2_item("vulture.rope.end", [end], [ea], 0.5, 0.1, False, dict(attach="rope")))
    f0 = load(l2_src("cmdr_idle.gif"))[0]
    a0 = np.asarray(f0)[:, :, 3] > 128
    ys0 = np.nonzero(a0.any(1))[0]
    ppu_idle = (ys0.max() + 1 - ys0.min()) / CMDR_H
    cm = {}
    for name, (loop, dur, factor, guess, order) in CMDR.items():
        frames, anchors, csc, heads, muzzles = l2_cmdr(name, factor, guess, order, ppu_idle)
        u = csc / L2_PPM
        ex = dict(attach="door", headTop=[[round((hx - ax) * u, 3), round((ay - hy) * u, 3)]
                                          for (hx, hy), (ax, ay) in zip(heads, anchors)])
        if name == "fire":
            mf = [[round((mx - ax) * u, 3), round((ay - my) * u, 3)] for (mx, my), (ax, ay) in zip(muzzles, anchors)]
            ex.update(fire=CMDR_FIRE, muzzle=mf[CMDR_FIRE[0]], muzzleF=mf)
        cm[name] = (frames, anchors, csc)
        items.append(l2_item(f"vulture.cmdr.{name}", frames, anchors, csc, dur, loop, ex))
        log.append(f"vulture.cmdr.{name}: {len(frames)} frames, size x{factor}, head top "
                   f"{min(h[1] for h in ex['headTop']):.2f}..{max(h[1] for h in ex['headTop']):.2f} above the sill")
    if os.path.exists(l2_src("vulture_death.gif")):
        items.append(l2_death(g, parts, log))
    if os.path.exists(l2_src("rifleman_rope.gif")):
        items.append(l2_rider(log))
    return items, g, pts


def l2_death(g, parts, log):
    frames = [clean(f) for f in load(l2_src("vulture_death.gif"))]
    sc, anchor = l2_death_fit(frames[0], g, parts)
    log.append(f"vulture.death: {len(frames)} frames, scale {sc:.3f}, anchor {anchor}")
    return l2_item("vulture.death", frames, [anchor] * len(frames), sc, 0.12, False, dict(origin="center"))


def l2_sheet(items):
    os.makedirs(os.path.join(ROOT, "public", "assets", "atlas", "l2"), exist_ok=True)
    os.makedirs(os.path.dirname(L2_JSON), exist_ok=True)
    anims, sheets = {}, {}
    sh = Sheet(L2_SHEET, maxw=4096)
    rider = Sheet(L2_RIDER_SHEET, maxw=2048)
    for it in items:
        key, imgs, anc, ppm, dur, ex = it
        (rider if key == "rifleman.rope" else sh).add(key, imgs, anc, ppm, dur, ex)
    sheets[L2_SHEET] = sh.pack(anims)
    if rider.items:
        sheets[L2_RIDER_SHEET] = rider.pack(anims)
    with open(L2_JSON, "w") as f:
        json.dump({"sheets": sheets, "anims": anims}, f, indent=1)
    return anims, sheets


def l2_main(args):
    log = []
    items, g, pts = l2_build(log)
    lvl1 = set()
    for p in os.listdir(JSON_DIR):
        if p.endswith(".json"):
            lvl1 |= set(json.load(open(os.path.join(JSON_DIR, p)))["anims"])
    clash = [it[0] for it in items if it[0] in lvl1]
    if clash:
        raise SystemExit(f"level-2 keys collide with level 1: {clash}")
    anims, sheets = l2_sheet(items)
    log.append(f"wrote {os.path.relpath(L2_JSON, ROOT)} ({len(anims)} keys) and public/assets/atlas/"
               f"{L2_SHEET}.webp {sheets[L2_SHEET]['w']}x{sheets[L2_SHEET]['h']}")
    print("\n".join(log))
    if "--no-preview" not in args:
        os.makedirs(L2_PREVIEW, exist_ok=True)
        l2_previews(items, g, pts)
        print("previews written to art-src/preview/l2/")


def l2_body_rotors(body, g, parts):
    fr, (ax, ay) = l2_rotor(parts, g, False)
    k = g["ppu"] / (2 * L2_PPM)
    rot = resize_rgba(fr[0], k)
    ax, ay = ax * k, ay * k
    pad = int(rot.width / 2)
    can = Image.new("RGBA", (body.width + 2 * pad, body.height + pad), (0, 0, 0, 0))
    for p in (g["rotorR"], g["rotorF"]):
        can.alpha_composite(rot, (int(round(p[0] + pad - ax)), int(round(p[1] + pad - ay))))
    can.alpha_composite(body, (pad, pad))
    bb = bbox(np.asarray(can), 128)
    can = can.crop(bb)
    cx, cy = g["c"][0] + pad - bb[0], g["c"][1] + pad - bb[1]
    box_u = (-cx / g["ppu"], cy / g["ppu"], (can.width - cx) / g["ppu"], (cy - can.height) / g["ppu"])
    return can, box_u


def l2_death_fit(f0, g, parts):
    a = np.asarray(f0)[:, :, 3] > 128
    H, W = a.shape
    bot = np.array([H - 1 - np.argmax(a[::-1, x]) if a[:, x].any() else -1 for x in range(W)], float)
    xs = np.nonzero(bot >= bot.max() - 14)[0]
    k_, b_ = np.polyfit(xs, bot[xs], 1)
    xs = np.nonzero((bot >= 0) & (np.abs(bot - (k_ * np.arange(W) + b_)) < 3))[0]
    k_, b_ = np.polyfit(xs, bot[xs], 1)
    x0, x1 = xs.min(), xs.max() + 1
    skid_px = (x1 - x0) * np.hypot(1, k_)
    skid_u = (g["skidB"][0] - g["skidA"][0]) / g["ppu"]
    sc = skid_u * L2_PPM / skid_px
    k = L2_PPM / sc
    mid = (x0 + x1) / 2
    cxu = (g["c"][0] - (g["skidA"][0] + g["skidB"][0]) / 2) / g["ppu"]
    cyu = (g["skidA"][1] - g["c"][1]) / g["ppu"]
    return sc, (float(mid + cxu * k), float(k_ * mid + b_ + 1 - cyu * k))


L2_RIDER_SHEET = "l2/roperider"


def l2_rope_line(a):
    m = a[:, :, 3] > 128
    rows = np.nonzero(m.any(1))[0]
    cnt = m.sum(1)
    mid = (m * np.arange(m.shape[1])[None, :]).sum(1) / np.maximum(cnt, 1)
    edge = np.concatenate([rows[:max(3, len(rows) // 25)], rows[-max(3, len(rows) // 25):]])
    rope_w = float(np.median(cnt[edge]))
    x = float(np.median(mid[edge]))
    wide = np.nonzero(cnt > 2.2 * rope_w)[0]
    r = int(3 * rope_w)
    near = m[:, max(0, int(x) - r):int(x) + r + 1].sum(1)
    grip = np.nonzero(near > 1.8 * rope_w)[0]
    return x, int(wide.min()), int(wide.max()) + 1, rope_w, int(grip.min()), int(grip.max()) + 1


def l2_rider(log):
    frames = [clean(f) for f in load(l2_src("rifleman_rope.gif"))]
    if "rifleman" not in HELMET_U:
        process_kind("rifleman", [])
    hws, lines = [], []
    for f in frames:
        a = np.asarray(f)
        lines.append(l2_rope_line(a))
        h = helmet_box(a)
        if h:
            hws.append(h[2] - h[0])
    ppm = KINDS["rifleman"][2]
    sc = HELMET_U["rifleman"] * ppm / float(np.median(hws))
    out, anchors, grips = [], [], []
    for f, (x, y0, y1, rw, g0, g1) in zip(frames, lines):
        a = np.asarray(f).copy()
        a[:max(0, y0 - 2)] = 0
        a[y1 + 2:] = 0
        im = Image.fromarray(a)
        bb = bbox(a)
        crop = im.crop(bb)
        crop = recolour(crop, ENEMY_PAINT, tune=PAINT_TUNE.get("rifleman"), mask_scale=sc)
        full = Image.new("RGBA", im.size, (0, 0, 0, 0))
        full.paste(crop, bb[:2])
        out.append(grade(full, GRADE_ROLE.get("rifleman", "enemy"), name="rifleman.rope"))
        anchors.append((x, g0))
        grips.append([[0.0, 0.0], [0.0, round(-(g1 - g0) * sc / ppm, 3)]])
    imgs, anc = cut(out, sc, lambda i: anchors[i])
    log.append(f"rifleman.rope: {len(imgs)} frames, helmet {np.median(hws):.0f} px -> scale {sc:.3f}, "
               f"rope {np.median([l[3] for l in lines]) * sc / ppm:.3f} u thick, hands to boots "
               f"{-np.median([g[1][1] for g in grips]):.2f} u")
    return ("rifleman.rope", imgs, anc, ppm, 0.09,
            dict(loop=True, attach="rope", grip=grips[0], gripF=grips))


def l2_atlas():
    d = json.load(open(L2_JSON))
    sheets = {n: Image.open(os.path.join(ROOT, "public", "assets", "atlas", f"{n}.webp")).convert("RGBA")
              for n in d["sheets"]}
    return d["anims"], sheets


class L2Frames:
    def __init__(self):
        self.anims, self.sheets = l2_atlas()
        for grp in ("hero", "fx"):
            d = json.load(open(os.path.join(JSON_DIR, f"{grp}.json")))
            for n in d["sheets"]:
                self.sheets[n] = Image.open(os.path.join(ROOT, "public", "assets", "atlas", f"{n}.webp")).convert("RGBA")
            self.anims.update(d["anims"])

    def get(self, key, i, s=48.0):
        a = self.anims[key]
        x, y, w, h, ox, oy = a["frames"][i % len(a["frames"])][:6]
        im = self.sheets[a["sheet"]].crop((x, y, x + w, y + h))
        k = s / a["ppm"]
        return resize_rgba(im, k), ox * k, oy * k

    def n(self, key):
        return len(self.anims[key]["frames"])


def l2_gunship(F, s, worn=False, cmdr=("vulture.cmdr.idle", 0), rotor=("vulture.rotor", 0), bay=0, rope=0,
               smoke=False, tilt=0.0, flash=None):
    pts = F.anims["vulture.body"]["points"]
    R = int(9 * s)
    lay = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))

    def put(key, i, at=(0.0, 0.0)):
        im, ox, oy = F.get(key, i, s)
        lay.alpha_composite(im, (int(round(R + at[0] * s - ox)), int(round(R - at[1] * s - oy))))
    put(rotor[0], rotor[1], pts["rotorR"])
    put(rotor[0], rotor[1] + 2, pts["rotorF"])
    put("vulture.body.worn" if worn else "vulture.body", 0)
    put("vulture.bay", bay, pts["belly"])
    if rope:
        seg = F.anims["vulture.rope"]["tile"]
        x, y = pts["rope"]
        for k in range(int(rope / seg)):
            put("vulture.rope", 0, (x, y - k * seg))
        put("vulture.rope.end", 0, (x, y - int(rope / seg) * seg))
    put(cmdr[0], cmdr[1], pts["door"])
    if flash is not None:
        fl, fox, foy = F.get("fx.muzzle_mg", flash, s)
        fl = fl.transpose(Image.FLIP_LEFT_RIGHT).rotate(-25, resample=Image.BICUBIC, expand=True,
                                                         center=(fl.width - fox, foy))
        m = F.anims[cmdr[0]]["muzzleF"][cmdr[1] % F.n(cmdr[0])]
        mx, my = pts["door"][0] + m[0], pts["door"][1] + m[1]
        lay.alpha_composite(fl, (int(round(R + mx * s - fl.width + 4)), int(round(R - my * s - fl.height / 2 + 6))))
    put("vulture.doorframe.worn" if worn else "vulture.doorframe", 0)
    if smoke:
        for k, nm in enumerate(("smoke1", "smoke2", "smoke3")):
            im, ox, oy = F.get("fx.smoke", (k * 3 + smoke) % 8, s * 0.8)
            x, y = pts[nm]
            lay.alpha_composite(im, (int(round(R + x * s - ox)), int(round(R - y * s - oy))))
    if tilt:
        lay = lay.rotate(tilt, resample=Image.BICUBIC, center=(R, R))
    return lay, R, R


L2_SWATCH = {"landscape": (1540, 300), "portrait": (0, 0)}


def l2_backdrop(W, H):
    kf = Image.open(L2_KEYFRAME).convert("RGBA")
    x0, y0 = L2_SWATCH["landscape" if W > H else "portrait"]
    return kf.crop((x0, y0, x0 + W, y0 + H))


def l2_scene(F, W, H, state, s=48.0, x_ship=None, frame=0):
    from PIL import ImageDraw
    can = l2_backdrop(W, H)
    d = ImageDraw.Draw(can)
    road = H - 0.3 * s
    roof = road - 2.7 * s
    xs = [0.4 * s, 9.8 * s] if W > H else [-5.0 * s, 4.4 * s]
    for x in xs:
        d.rectangle((x, roof, x + 9 * s, road), fill=(138, 138, 136, 255), outline=(70, 70, 74, 255), width=2)
    hx = (3.2 if W > H else 1.0) * s
    hero, hox, hoy = F.get("hero.idle", frame, s)
    can.alpha_composite(hero, (int(round(hx - hox)), int(round(roof - hoy))))
    st = dict(state)
    skid = st.pop("skid")
    if isinstance(skid, tuple):
        skid = skid[0] if W > H else skid[1]
    ship, R, _ = l2_gunship(F, s, **st)
    pts = F.anims["vulture.body"]["points"]
    cy = roof - (skid - pts["skidA"][1]) * s
    cx = (x_ship if x_ship is not None else (12.4 if W > H else 6.2)) * s
    can.alpha_composite(ship, (int(round(cx - R)), int(round(cy - R))))
    return can, dict(roof=roof, road=road, cx=cx, cy=cy, hero_x=hx)


L2_STATES = {
    "whole": dict(skid=(0.7, 2.4), cmdr=("vulture.cmdr.idle", 0)),
    "worn": dict(skid=(0.7, 2.4), worn=True, cmdr=("vulture.cmdr.fire", 1), bay=3, smoke=1, flash=0),
    "dazed": dict(skid=(0.12, 0.12), worn=True, cmdr=("vulture.cmdr.dazed", 0), smoke=2),
    "tilt": dict(skid=(0.35, 0.6), cmdr=("vulture.cmdr.idle", 3), tilt=12.0),
}


def l2_rider_preview(F):
    from PIL import ImageDraw
    if "rifleman.rope" not in F.anims:
        return
    s = 48.0
    pts = F.anims["vulture.body"]["points"]
    rope_len = 3.4
    frames = []
    for t in range(20):
        can, info = l2_scene(F, 844, 390, dict(skid=2.4, cmdr=("vulture.cmdr.idle", t % 8),
                                                rotor=("vulture.rotor", (t * 2) % 6), rope=rope_len), frame=t // 3)
        depth = 0.45 + 2.2 * t / 19
        im, ox, oy = F.get("rifleman.rope", t % 4, s)
        x = info["cx"] + pts["rope"][0] * s
        y = info["cy"] - (pts["rope"][1] - depth) * s
        can.alpha_composite(im, (int(round(x - ox)), int(round(y - oy))))
        frames.append(can.convert("RGB"))
    frames[0].save(os.path.join(L2_PREVIEW, "vulture_rope_rider.gif"), save_all=True, append_images=frames[1:],
                   duration=90, loop=0, optimize=True)
    still = frames[8]
    x = int(info["cx"] + pts["rope"][0] * s)
    y = int(info["cy"] - pts["rope"][1] * s)
    crop = still.crop((x - 70, y - 10, x + 70, y + int(rope_len * s) + 20))
    big = crop.resize((crop.width * 3, crop.height * 3), Image.NEAREST)
    out = Image.new("RGB", (still.width + big.width + 20, max(still.height, big.height)), (24, 20, 28))
    out.paste(still, (0, 0))
    out.paste(big, (still.width + 20, 0))
    ImageDraw.Draw(out).text((8, still.height - 22), "rifleman.rope on vulture.rope, 48 px per unit (right: 3x)",
                             fill=(240, 230, 210), font=font(16))
    out.save(os.path.join(L2_PREVIEW, "vulture_rope_rider.png"))


L2_OLD_BUSTS = os.path.join(L2_SRC, "_retired", "cmdr_busts_v1_56ppu.png")
L2_BUST_PICKS = (("idle", 0), ("idle", 4), ("fire", 1), ("hurt", 2), ("dazed", 0), ("bonk", 1))


def l2_cmdr_proof(F):
    from PIL import ImageDraw
    s = 56.0
    W, H = 844, 390
    fnt = font(16)
    pts = F.anims["vulture.body"]["points"]
    lift = pts["door"][1] - pts["skidA"][1]
    dz = [lift + h[1] for h in F.anims["vulture.cmdr.dazed"]["headTop"]]
    panels = []
    for label, st in (("idle", dict(cmdr=("vulture.cmdr.idle", 0))),
                      ("firing", dict(cmdr=("vulture.cmdr.fire", 1), flash=0)),
                      (f"dazed (worn): head top {min(dz):.2f}..{max(dz):.2f} above the skid",
                       dict(worn=True, cmdr=("vulture.cmdr.dazed", 0), smoke=2))):
        can = l2_backdrop(W, H)
        d = ImageDraw.Draw(can)
        road = H - 0.3 * s
        d.rectangle((0, road, W, H), fill=(150, 126, 100, 255), outline=(90, 70, 60, 255), width=2)
        hero, hox, hoy = F.get("hero.idle", 0, s)
        can.alpha_composite(hero, (int(round(2.0 * s - hox)), int(round(road - hoy))))
        ship, R, _ = l2_gunship(F, s, **st)
        cy = road - (1.0 - pts["skidA"][1]) * s
        cx = 9.4 * s
        can.alpha_composite(ship, (int(round(cx - R)), int(round(cy - R))))
        d.text((8, 6), f"vulture, new commander {label}, 56 px per unit", fill=(20, 20, 30, 255), font=fnt)
        panels.append(can.convert("RGB"))
    out = Image.new("RGB", (W, 3 * H + 20), (24, 20, 28))
    for i, p in enumerate(panels):
        out.paste(p, (0, i * (H + 10)))
    out.save(os.path.join(L2_PREVIEW, "vulture_cmdr2_canyon_56.png"))
    new = Image.new("RGBA", (len(L2_BUST_PICKS) * 130, 150), (0, 0, 0, 0))
    for j, (k, i) in enumerate(L2_BUST_PICKS):
        im, ox, oy = F.get(f"vulture.cmdr.{k}", i, s)
        new.alpha_composite(im, (int(round(65 + j * 130 - ox)), int(round(130 - oy))))
    rows = [("retired commander (long coat), 56 px per unit", Image.open(L2_OLD_BUSTS).convert("RGBA"))] \
        if os.path.exists(L2_OLD_BUSTS) else []
    rows.append(("new commander, 56 px per unit: " + ", ".join(f"{k}[{i}]" for k, i in L2_BUST_PICKS), new))
    bw = max(r[1].width for r in rows)
    sw = l2_backdrop(bw, 150).convert("RGBA")
    out = Image.new("RGB", (bw * 3, len(rows) * (150 * 4 + 40)), (24, 20, 28))
    y = 0
    for label, r in rows:
        bg = sw.copy()
        ImageDraw.Draw(bg).line([(0, 130), (bw, 130)], fill=(38, 24, 52, 255), width=2)
        bg.alpha_composite(r, (0, 0))
        bg = bg.convert("RGB")
        out.paste(bg, (0, y + 24))
        out.paste(bg.resize((bw * 3, 450), Image.NEAREST), (0, y + 24 + 150 + 10))
        ImageDraw.Draw(out).text((8, y + 4), label + "  (below: 3x)", fill=(240, 230, 210), font=fnt)
        y += 150 * 4 + 40
    out.save(os.path.join(L2_PREVIEW, "vulture_cmdr_old_new.png"))


def l2_previews(items, g, pts):
    from PIL import ImageDraw
    F = L2Frames()
    l2_rider_preview(F)
    l2_cmdr_proof(F)
    fnt = font(16)
    for W, H in ((844, 390), (390, 844)):
        panels = []
        for name, st in L2_STATES.items():
            can, info = l2_scene(F, W, H, st)
            if name == "dazed":
                d = ImageDraw.Draw(can)
                apex = info["roof"] - 2.7 * 48
                for x in range(0, W, 12):
                    d.line([(x, apex), (x + 6, apex)], fill=(255, 255, 255, 255), width=2)
                tops = F.anims["vulture.cmdr.dazed"]["headTop"]
                door = pts["door"]
                for t in tops:
                    hx = info["cx"] + (door[0] + t[0]) * 48
                    hy = info["cy"] - (door[1] + t[1]) * 48
                    d.ellipse((hx - 3, hy - 3, hx + 3, hy + 3), outline=(255, 60, 200, 255), width=2)
            can.convert("RGB").save(os.path.join(L2_PREVIEW, f"vulture_phone_{W}x{H}_{name}.png"))
            panels.append((name, can))
        gap = 34
        if W > H:
            sheet = Image.new("RGB", (W * 2 + gap, (H + gap) * 2), (24, 20, 28))
        else:
            sheet = Image.new("RGB", (W * 4 + gap * 3, H + gap), (24, 20, 28))
        d = ImageDraw.Draw(sheet)
        for i, (name, can) in enumerate(panels):
            x, y = ((i % 2) * (W + gap), (i // 2) * (H + gap)) if W > H else (i * (W + gap), 0)
            sheet.paste(can.convert("RGB"), (x, y + gap))
            d.text((x + 6, y + 8), {"whole": "whole (idle)", "worn": "worn, firing, bay open",
                                    "dazed": "dazed sag (dashes: her jump apex; dots: his head tops)",
                                    "tilt": "tilted 12 deg: skid sweep"}[name], fill=(240, 230, 210), font=fnt)
        sheet.save(os.path.join(L2_PREVIEW, f"vulture_phone_{W}x{H}.png"))
    frames = []
    nf = F.n("vulture.cmdr.fire")
    for t in range(24):
        bob = 0.07 * np.sin(2 * np.pi * t / 24)
        ci = t % nf
        fire = ci in F.anims["vulture.cmdr.fire"]["fire"]
        st = dict(skid=0.7 + bob, cmdr=("vulture.cmdr.fire", ci), rotor=("vulture.rotor", (t * 2) % 6),
                  flash=0 if fire else None)
        can, _ = l2_scene(F, 844, 390, st, frame=t // 3)
        frames.append(can.convert("RGB"))
    frames[0].save(os.path.join(L2_PREVIEW, "vulture_hover.gif"), save_all=True, append_images=frames[1:],
                   duration=60, loop=0, optimize=True)
    frames = []
    for t in range(6):
        st = dict(skid=0.7 - 0.05 * t, worn=True, cmdr=("vulture.cmdr.hurt", t % 3 + 1),
                  rotor=("vulture.rotor.slow", t), smoke=t % 8, tilt=2.0 * t)
        can, _ = l2_scene(F, 844, 390, st)
        frames.append(can.convert("RGB"))
    if "vulture.death" in F.anims:
        base, info = l2_scene(F, 844, 390, dict(skid=99.0))
        pts_ = F.anims["vulture.body"]["points"]
        cy = info["roof"] - (0.7 - 0.25 - pts_["skidA"][1]) * 48
        for i in range(F.n("vulture.death")):
            can = base.copy()
            im, ox, oy = F.get("vulture.death", i, 48)
            can.alpha_composite(im, (int(round(info["cx"] - ox)), int(round(cy - oy))))
            frames += [can.convert("RGB")] * 2
        frames += [base.convert("RGB")] * 6
    frames[0].save(os.path.join(L2_PREVIEW, "vulture_death.gif"), save_all=True, append_images=frames[1:],
                   duration=[60] * 6 + [120] * (len(frames) - 6), loop=0, optimize=True)
    s = 48.0
    W, H = 420, 160
    can = Image.new("RGBA", (W, H), (170, 205, 215, 255))
    d = ImageDraw.Draw(can)
    roof = H - 30
    d.rectangle((0, roof, W, H), fill=(138, 138, 136, 255), outline=(70, 70, 74, 255), width=1)
    hero, hox, hoy = F.get("hero.idle", 0, s)
    can.alpha_composite(hero, (int(60 - hox), int(roof - hoy)))
    errs = []
    for i in range(F.n("proj.vbomb.dud")):
        im, ox, oy = F.get("proj.vbomb.dud", i, s)
        x = 130 + i * 36
        can.alpha_composite(im, (int(round(x - ox)), int(round(roof - oy))))
        a = np.asarray(im)[:, :, 3] > 96
        rows = np.nonzero(a[:, max(0, int(ox - 8)):int(ox + 8)].any(1))[0]
        errs.append(round(float(rows.max() + 1 - oy) * 48 / s, 2))
    for i in range(4):
        im, ox, oy = F.get("proj.vbomb", i, s)
        can.alpha_composite(im, (int(round(140 + i * 40 - ox)), int(round(40 - oy))))
    can = can.convert("RGB")
    big = can.resize((W * 3, H * 3), Image.NEAREST)
    out = Image.new("RGB", (W * 3, H * 4 + 20), (24, 20, 28))
    out.paste(can, (0, 0))
    out.paste(big, (0, H + 20))
    ImageDraw.Draw(out).text((W + 12, 10), f"dud on its resting line, feet error per frame (px at 48/u): {errs}",
                             fill=(240, 230, 210), font=fnt)
    out.save(os.path.join(L2_PREVIEW, "vulture_dud_roof.png"))
    print(f"proj.vbomb.dud resting-line error, px at 48 px per unit: {errs}")
    body = Image.open(l2_src("vulture_body.png")).convert("RGBA")
    kf = Image.open(L2_KEYFRAME).convert("RGBA")
    sw = [kf.crop((x, y, x + 440, y + 210)) for x, y in ((1540, 300), (700, 0), (0, 560), (2060, 280))]
    k = 48.0 / g["ppu"]
    rows = []
    for label, im in (("boss grade, no row", grade(body, "boss", zone=L2_ZONE)),
                      ("with the vulture row (olive drab, rust quieted)", l2_grade(body, "vulture.body"))):
        sm = resize_rgba(im, k)
        row = Image.new("RGBA", (4 * 446, 236), (24, 20, 28, 255))
        ImageDraw.Draw(row).text((6, 4), label, fill=(240, 230, 210, 255), font=fnt)
        for i, b in enumerate(sw):
            t = b.copy()
            t.alpha_composite(sm, (12, 20))
            row.alpha_composite(t, (i * 446, 24))
        rows.append(row)
    out = Image.new("RGB", (4 * 446, 236 * len(rows)))
    for i, r in enumerate(rows):
        out.paste(r.convert("RGB"), (0, i * 236))
    out.save(os.path.join(L2_PREVIEW, "vulture_grade.png"))
    im, ox, oy = F.get("vulture.body", 0, 96)
    can = Image.new("RGBA", (im.width + 360, im.height + 120), (120, 170, 200, 255))
    can.alpha_composite(im, (60, 60))
    d = ImageDraw.Draw(can)
    for name, (x, y) in F.anims["vulture.body"]["points"].items():
        px, py = 60 + ox + x * 96, 60 + oy - y * 96
        d.line([(px - 9, py), (px + 9, py)], fill=(255, 0, 200, 255), width=3)
        d.line([(px, py - 9), (px, py + 9)], fill=(255, 0, 200, 255), width=3)
        d.text((px + 8, py - 22), f"{name} {x:+.2f},{y:+.2f}", fill=(0, 0, 0, 255), font=fnt)
    d.line([(60 + ox - 12, 60 + oy), (60 + ox + 12, 60 + oy)], fill=(0, 0, 0, 255), width=3)
    d.text((60 + ox + 10, 60 + oy + 4), "anchor 0,0", fill=(0, 0, 0, 255), font=fnt)
    can.convert("RGB").save(os.path.join(L2_PREVIEW, "vulture_points.png"))
    keys = [k for k in F.anims if k.startswith("vulture.cmdr.")]
    cols = []
    for k in keys:
        for i in (0, F.n(k) // 2):
            cols.append((k, i) + F.get(k, i, 96))
    W = sum(c[2].width + 30 for c in cols) + 30
    can = Image.new("RGBA", (W, 300), (120, 170, 200, 255))
    d = ImageDraw.Draw(can)
    sill = 250
    d.line([(0, sill), (W, sill)], fill=(38, 24, 52, 255), width=2)
    x = 30
    for k, i, im, ox, oy in cols:
        can.alpha_composite(im, (int(x), int(sill - oy)))
        ht = F.anims[k]["headTop"][i]
        hx, hy = x + ox + ht[0] * 96, sill - ht[1] * 96
        d.ellipse((hx - 4, hy - 4, hx + 4, hy + 4), outline=(255, 0, 200, 255), width=2)
        d.text((x, sill + 12), f"{k[13:]}[{i}]", fill=(0, 0, 0, 255), font=fnt)
        x += im.width + 30
    can.convert("RGB").save(os.path.join(L2_PREVIEW, "vulture_cmdr_scale.png"))


L3_SRC = os.path.join(ROOT, "art-src", "l3", "boss")
L3_JSON = os.path.join(ROOT, "src", "data", "atlas", "l3", "boss.json")
L3_PREVIEW = os.path.join(ROOT, "art-src", "preview", "l3")
L3_SHEET = "l3/anvil"
L3_PPM = 96
L3_ZONE = "3D"
L3_KEYFRAME = os.path.join(ROOT, "concept", "13-storm-harbour-keyframe.png")
TUR_LEN = 7.0
BARREL_LEN = 4.2
CAPT_H = 1.15
CAPT_SINK = 0.08
LAMP_H = 0.8
HATCH_K = 0.92
SHELL_WH = (0.7, 0.45)
ANV_SRC = dict(anchor=(964.5, 1004), socket=(326, 544), cupola=(1286, 58), cup_x=(1081, 1491), strike=(475, 226),
               smoke=((640, 200), (1620, 198), (1240, 405)), lamp_x=880)
LAMP_TRUNNION = (965, 750)
CAPT = {
    "idle": (True, 0.12, 1.0, CAPT_SINK, (0, 1, 2, 3, 3, 5, 6, 7)),
    "light": (True, 0.1, 1.04, CAPT_SINK, None),
    "hurt": (False, 0.07, 1.06, CAPT_SINK, None),
    "dazed": (True, 0.13, 1.12, 0.0, None),
    "bonk": (False, 0.1, 1.1, 0.0, None),
}


def l3_src(name):
    return os.path.join(L3_SRC, name)


def l3_body_geom(img):
    a = np.asarray(img)[:, :, 3] > 128
    ys, xs = np.nonzero(a)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    ppu = (x1 - x0) / TUR_LEN
    top = np.array([np.argmax(a[:, x]) if a[:, x].any() else a.shape[0] for x in range(a.shape[1])])
    return dict(box=(x0, y0, x1, y1), ppu=ppu, anchor=ANV_SRC["anchor"], top=top)


def l3_units(g, p):
    ax, ay = g["anchor"]
    return [round((p[0] - ax) / g["ppu"], 3), round((ay - p[1]) / g["ppu"], 3)]


def l3_parts():
    im = Image.open(l3_src("anvil_parts.png")).convert("RGBA")
    a = np.asarray(im)
    m = a[:, :, 3] > 40
    lab, n = ndimage.label(ndimage.binary_dilation(m, iterations=6))
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    keep = [i + 1 for i in np.argsort(sizes)[::-1][:5]]
    objs = ndimage.find_objects(lab)
    items = []
    for j in keep:
        sy, sx = objs[j - 1]
        c = a[sy, sx].copy()
        c[lab[sy, sx] != j] = 0
        items.append(((sy.start + sy.stop) / 2, (sx.start + sx.stop) / 2, Image.fromarray(c),
                      (sx.start, sy.start, sx.stop, sy.stop)))
    H = a.shape[0]
    top = [it for it in items if it[0] < H / 2]
    bot = sorted([it for it in items if it[0] >= H / 2], key=lambda t: t[1])
    out = {"guns": top[0][2:]}
    out.update(dict(zip(("lid", "lamp", "shell", "smoke"), [t[2:] for t in bot])))
    return out


def l3_barrels(guns):
    im, _box = guns
    a = np.asarray(im)[:, :, 3] > 128
    H, W = a.shape
    colh = a.sum(0)
    xs = np.nonzero(colh)[0]
    xmin = xs.min()
    pair = np.median(colh[xmin + int(0.1 * W):xmin + int(0.4 * W)])
    mant = np.nonzero(colh > 1.25 * pair)[0]
    mant = mant[mant > xmin + 0.5 * W]
    mx0, mx1 = mant.min(), mant.max() + 1
    rows = np.nonzero(a[:, mx0:mx1].any(1))[0]
    pivot = ((mx0 + mx1) / 2, (rows.min() + rows.max() + 1) / 2)
    ppu = (pivot[0] - xmin) / BARREL_LEN
    col = a[:, xmin + 6]
    r = np.nonzero(col)[0]
    runs = np.split(r, np.nonzero(np.diff(r) > 3)[0] + 1)
    runs = sorted(runs, key=len)[-2:]
    runs = sorted(runs, key=lambda q: q[0])
    muz = [(float(xmin), (q[0] + q[-1] + 1) / 2) for q in runs]
    top = np.array([np.argmax(a[:, x]) if a[:, x].any() else H for x in range(W)], float)
    xa, xb = xmin + 30, mx0 - 60
    xr = np.arange(xa, xb)
    k_, b_ = np.polyfit(xr, top[xa:xb], 1)
    keep = np.abs(top[xa:xb] - (k_ * xr + b_)) < 3
    k_, b_ = np.polyfit(xr[keep], top[xa:xb][keep], 1)
    dev = float(np.percentile(np.abs(top[xa:xb] - (k_ * xr + b_)), 98))
    xe = xb
    while xe < mx1 and top[xe] > k_ * xe + b_ - 4:
        xe += 1
    ramp = [(float(xmin), k_ * xmin + b_), (float(xe), k_ * xe + b_)]

    def u(p):
        return [round((p[0] - pivot[0]) / ppu, 3), round((pivot[1] - p[1]) / ppu, 3)]
    pts = {"muzzleA": u(muz[0]), "muzzleB": u(muz[1]), "ramp": [u(ramp[0]), u(ramp[1])]}
    return im, pivot, 2 * L3_PPM / ppu, pts, dev


def l3_lamp(lamp):
    im, box = lamp
    a = np.asarray(im)
    m = a[:, :, 3] > 128
    ys, xs = np.nonzero(m)
    ppu = (ys.max() + 1 - ys.min()) / LAMP_H
    tr = (LAMP_TRUNNION[0] - box[0], LAMP_TRUNNION[1] - box[1])
    rgb = a[:, :, :3].astype(np.float64)
    glow = m & (rgb[:, :, 0] > 200) & (rgb[:, :, 1] > 130) & (rgb[:, :, 0] - rgb[:, :, 2] > 60)
    gy, gx = np.nonzero(glow)
    lens = (float(xs.min()), float(gy.mean()))
    bot = ys.max() + 1
    foot = (float(xs[ys > bot - 6].mean()), float(bot))

    def u(p):
        return [round((p[0] - tr[0]) / ppu, 3), round((tr[1] - p[1]) / ppu, 3)]
    return im, tr, 2 * L3_PPM / ppu, {"lens": u(lens), "foot": u(foot)}


def l3_hatch(lid, g):
    im, _box = lid
    a = np.asarray(im)[:, :, 3] > 128
    ys, xs = np.nonzero(a)
    x0, x1, y1 = xs.min(), xs.max() + 1, ys.max() + 1
    kn = a[:, x1 - 40:x1]
    kr = np.nonzero(kn.any(1))[0]
    kh = kr.max() + 1 - kr.min()
    hinge = (x1 - kh / 2, (kr.min() + kr.max() + 1) / 2)
    cup_w = (ANV_SRC["cup_x"][1] - ANV_SRC["cup_x"][0]) / g["ppu"]
    ppu = (hinge[0] - x0) / (HATCH_K * cup_w)
    P = 2 * L3_PPM
    lid_s = resize_rgba(im, P / ppu)
    k = P / ppu
    hx, hy = hinge[0] * k, hinge[1] * k
    body_cx = (x0 + hinge[0]) / 2 * k
    anchor_rel = (body_cx - hx, y1 * k - hy)
    R = int(max(lid_s.width, lid_s.height) * 1.6)
    frames, anchors = [], []
    for ang in (0, 22, 46, 70, 94, 112):
        can = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        can.alpha_composite(lid_s, (int(round(R - hx)), int(round(R - hy))))
        can = can.rotate(-ang, resample=Image.BICUBIC, center=(R, R))
        frames.append(can)
        anchors.append((R + anchor_rel[0], R + anchor_rel[1]))
    hinge_u = [round(-anchor_rel[0] / P, 3), round(anchor_rel[1] / P, 3)]
    return frames, anchors, hinge_u


def l3_shells(shell, smoke):
    P = 2 * L3_PPM
    im, _box = shell
    a = np.asarray(im)[:, :, 3] > 128
    ys, xs = np.nonzero(a)
    im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    L, D = SHELL_WH
    sh = im.resize((int(round(L * P)), int(round(D * P))), Image.LANCZOS)
    fall, fa = [], []
    for ang in (0, 4, 0, -4):
        r = sh.rotate(90 + ang, resample=Image.BICUBIC, expand=True)
        fall.append(r)
        fa.append((r.width / 2, r.height / 2))
    a = np.asarray(sh)[:, :, 3] > 128
    ys, xs = np.nonzero(a)
    fuse = (xs.min() + 3, float(np.mean(ys[xs < xs.min() + 6])))
    sm, _b = smoke
    wisp = resize_rgba(sm, 0.3 * P / sm.width)
    wa = np.asarray(wisp).astype(np.float64)
    wh, ww = wa.shape[:2]
    tall = np.concatenate([wa, wa], axis=0)
    pad = int(0.5 * P)
    W = sh.width + 2 * pad
    Hh = sh.height + wh + pad
    dud, da, fuses = [], [], []
    for j, ang in enumerate((0, 3, 5, 3, 0, -3, -5, -3)):
        can = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
        cx, cy = W / 2, Hh - 4 - sh.height / 2
        r = sh.rotate(ang, resample=Image.BICUBIC, expand=True)
        can.alpha_composite(r, (int(round(cx - r.width / 2)), int(round(cy - r.height / 2))))
        t = np.radians(ang)
        fx, fy = fuse[0] - sh.width / 2, fuse[1] - sh.height / 2
        px = cx + fx * np.cos(t) + fy * np.sin(t)
        py = cy - fx * np.sin(t) + fy * np.cos(t)
        off = int(round(j * wh / 8))
        win = tall[off:off + wh].copy()
        yy = np.linspace(0, 1, wh)
        fade = np.clip(yy / 0.45, 0, 1) * np.clip((1 - yy) / 0.12, 0, 1)
        win[:, :, 3] = np.clip(win[:, :, 3] * 1.35, 0, 255) * fade[:, None]
        sway = np.zeros_like(win)
        for y in range(wh):
            s_ = int(round(3 * np.sin(2 * np.pi * (y / wh + j / 8)) * (1 - yy[y])))
            sway[y] = np.roll(win[y], s_, axis=0)
        can.alpha_composite(Image.fromarray(sway.astype(np.uint8)),
                            (int(round(px - ww * 0.35)), int(round(py - wh + 4))))
        ca = np.asarray(can)[:, :, 3] > 128
        rows = np.nonzero(ca[:, int(cx - sh.width * 0.4):int(cx + sh.width * 0.4)].any(1))[0]
        da.append((cx, float(rows.max() + 1)))
        fuses.append((px, py))
        dud.append(can)
    return fall, fa, dud, da, fuses


def l3_capt(name, factor, sink, order, ppu_idle):
    frames = [clean(f) for f in load(l3_src(f"capt_{name}.gif"))]
    if order:
        frames = [frames[i] for i in order]
    ppu = ppu_idle * factor
    anchors, heads = [], []
    for f in frames:
        a = np.asarray(f)[:, :, 3] > 128
        ys, xs = np.nonzero(a)
        bot = ys.max() + 1
        band = a[bot - max(6, int(0.03 * (bot - ys.min()))):bot]
        bx = np.nonzero(band.any(0))[0]
        anchors.append(((bx.min() + bx.max() + 1) / 2, bot - sink * ppu))
        ty = ys.min()
        heads.append((float(np.median(xs[ys == ty])), float(ty)))
    return frames, anchors, L3_PPM / ppu, heads


def l3_grade(img, key):
    out = grade(img, "boss", zone=L3_ZONE, name=key)
    plain = np.asarray(grade(img, "boss", zone=L3_ZONE)).astype(np.float64)
    o = np.asarray(out).astype(np.float64)
    if np.abs(o - plain).max() < 1:
        return out
    a = np.asarray(img).astype(np.float64)
    lab = oklab(a[:, :, :3])
    C = np.hypot(lab[:, :, 1], lab[:, :, 2])
    h = np.degrees(np.arctan2(lab[:, :, 2], lab[:, :, 1])) % 360
    fire = (_smooth(0.66, 0.76, lab[:, :, 0]) * _smooth(0.1, 0.14, C) * (h > 35) * (h < 115))[:, :, None]
    return Image.fromarray((o * (1 - fire) + plain * fire).astype(np.uint8))


def l3_item(key, frames, anchors, sc, dur, loop, extra=None, graded=True):
    srcs = [l3_grade(f, key) if graded else f for f in frames]
    imgs, anc = cut(srcs, sc, lambda i: anchors[i])
    return (key, imgs, anc, L3_PPM, dur, dict(loop=loop, **(extra or {})))


def l3_worn(body, worn):
    return l2_worn(body, worn)


def l3_full(body, g, parts, angle=0.0):
    im, pv, sc_b, _p, _d = l3_barrels(parts["guns"])
    k = g["ppu"] * sc_b / (2 * L3_PPM)
    bar = resize_rgba(im, k)
    px, py = pv[0] * k, pv[1] * k
    pad = int(BARREL_LEN * g["ppu"] + 40)
    can = Image.new("RGBA", (body.width + pad, body.height + 60), (0, 0, 0, 0))
    ox, oy = pad, 60
    pts = l3_points(g)
    fr, anc, _hu = l3_hatch(parts["lid"], g)
    kk = g["ppu"] / (2 * L3_PPM)
    hz = resize_rgba(fr[0], kk)
    cu = ANV_SRC["cupola"]
    can.alpha_composite(hz, (int(round(ox + cu[0] - anc[0][0] * kk)), int(round(oy + cu[1] - anc[0][1] * kk))))
    can.alpha_composite(body, (ox, oy))
    s_ = ANV_SRC["socket"]
    b2 = bar.rotate(-angle, resample=Image.BICUBIC, expand=False, center=(px, py)) if angle else bar
    can.alpha_composite(b2, (int(round(ox + s_[0] - px)), int(round(oy + s_[1] - py))))
    lim, ltr, lsc, _lp = l3_lamp(parts["lamp"])
    kl = g["ppu"] * lsc / (2 * L3_PPM)
    lm = resize_rgba(lim, kl)
    lp = pts["lamp"]
    lx, ly = g["anchor"][0] + lp[0] * g["ppu"], g["anchor"][1] - lp[1] * g["ppu"]
    can.alpha_composite(lm, (int(round(ox + lx - ltr[0] * kl)), int(round(oy + ly - ltr[1] * kl))))
    bb = bbox(np.asarray(can), 100)
    can = can.crop(bb)
    return can, (g["anchor"][0] + ox - bb[0], g["anchor"][1] + oy - bb[1])


def l3_points(g, parts=None):
    s = ANV_SRC
    pts = {"pivot": s["socket"], "cupola": s["cupola"], "strike": s["strike"]}
    for i, p in enumerate(s["smoke"]):
        pts[f"smoke{i + 1}"] = p
    out = {k: l3_units(g, p) for k, p in pts.items()}
    parts = parts or l3_parts()
    _im, _tr, _sc, lp = l3_lamp(parts["lamp"])
    roof = float(g["top"][int(s["lamp_x"])])
    foot = l3_units(g, (s["lamp_x"], roof))
    out["lamp"] = [round(foot[0] - lp["foot"][0], 3), round(foot[1] - lp["foot"][1], 3)]
    return out


def l3_layout_full(body, g, parts):
    full, (ax, ay) = l3_full(body, g, parts)
    k = 0.8 * 960 / full.width
    sm = resize_rgba(full, k)
    can = Image.new("RGBA", (960, 960), (0, 0, 0, 0))
    can.alpha_composite(sm, (24, 520 - sm.height))
    return can


def l3_build(log):
    body = Image.open(l3_src("anvil_body.png")).convert("RGBA")
    g = l3_body_geom(body)
    sc = L3_PPM / g["ppu"]
    parts = l3_parts()
    pts = l3_points(g, parts)
    ax, ay = g["anchor"]
    size = [TUR_LEN, round((g["box"][3] - g["box"][1]) / g["ppu"], 3)]
    items = []
    items.append(l3_item("anvil.body", [body], [g["anchor"]], sc, 0.1, False, dict(points=pts, size=size)))
    if os.path.exists(l3_src("anvil_body_worn.png")):
        worn = l3_worn(body, Image.open(l3_src("anvil_body_worn.png")).convert("RGBA"))
        items.append(l3_item("anvil.body.worn", [worn], [g["anchor"]], sc, 0.1, False, dict(points=pts, size=size)))
    im, pv, bsc, bpts, dev = l3_barrels(parts["guns"])
    log.append(f"anvil.barrels: ramp edge straight to {dev:.1f} source px ({dev / (2 * L3_PPM) * bsc:.3f} u, 98th"
               f" percentile); muzzles {bpts['muzzleA']} {bpts['muzzleB']}; ramp {bpts['ramp']}")
    items.append(l3_item("anvil.barrels", [im], [pv], bsc * 0.5, 0.1, False,
                         {"attach": "pivot", "points": bpts, "raise": 35, "droop": -16}))
    lim, ltr, lsc, lpts = l3_lamp(parts["lamp"])
    items.append(l3_item("anvil.lamp", [lim], [ltr], lsc * 0.5, 0.1, False, dict(attach="lamp", points=lpts)))
    hf, ha, hinge_u = l3_hatch(parts["lid"], g)
    items.append(l3_item("anvil.hatch", hf, ha, 0.5, 0.06, False, dict(attach="cupola", open=len(hf) - 1,
                                                                      hinge=hinge_u)))
    fall, fa, dud, da, fuses = l3_shells(parts["shell"], parts["smoke"])
    items.append(l3_item("proj.anvil_shell", fall, fa, 0.5, 0.07, True, dict(origin="center")))
    items.append(l3_item("proj.anvil_shell.dud", dud, da, 0.5, 0.11, True,
                         dict(fuse=[[round((x - a_) / (2 * L3_PPM), 3), round((b_ - y) / (2 * L3_PPM), 3)]
                                    for (x, y), (a_, b_) in zip(fuses, da)])))
    f0 = load(l3_src("capt_idle.gif"))[0]
    a0 = np.asarray(clean(f0))[:, :, 3] > 128
    ys0 = np.nonzero(a0.any(1))[0]
    ppu_idle = (ys0.max() + 1 - ys0.min()) / CAPT_H
    for name, (loop, dur, factor, sink, order) in CAPT.items():
        if not os.path.exists(l3_src(f"capt_{name}.gif")):
            continue
        frames, anchors, csc, heads = l3_capt(name, factor, sink, order, ppu_idle)
        u = csc / L3_PPM
        ex = dict(attach="cupola", headTop=[[round((hx - a_) * u, 3), round((b_ - hy) * u, 3)]
                                            for (hx, hy), (a_, b_) in zip(heads, anchors)])
        items.append(l3_item(f"anvil.cmdr.{name}", frames, anchors, csc, dur, loop, ex))
        log.append(f"anvil.cmdr.{name}: {len(frames)} frames, size x{factor}, head top "
                   f"{min(h[1] for h in ex['headTop']):.2f}..{max(h[1] for h in ex['headTop']):.2f} above the rim")
    ref = l3_src(os.path.join("layout", "body_full.png"))
    if not os.path.exists(ref):
        os.makedirs(os.path.dirname(ref), exist_ok=True)
        l3_layout_full(body, g, parts).save(ref)
    if os.path.exists(l3_src("anvil_death.gif")):
        items.append(l3_death(body, g, parts, log))
    return items, g, pts, parts


ANV_SEAM = (170, 1758, 850)
ANV_SMOKE = (365, 762, 95.0)
ANV_DEATH = (
    ((0.0, 0.0), 0, 0, None, None, 0.0),
    ((0.08, 0.45), 4, 0, None, None, 0.15),
    ((0.4, 1.25), 13, -6, (0.1, 0.5, 20), None, 0.35),
    ((1.15, 1.7), 30, -14, (0.6, 1.5, 70), (-0.3, 0.3, -40), 0.55),
    ((2.3, 1.6), 58, -22, (1.3, 2.3, 150), (-1.2, 0.5, -100), 0.7),
    ((3.6, 0.7), 98, -28, (2.2, 2.8, 240), (-2.3, -0.4, -160), 0.85),
    ((4.8, -1.2), 140, -30, (3.2, 3.0, 330), (-4.0, -2.6, -220), 1.0),
    ((5.9, -7.5), 175, -30, "gone", (-5.4, "land", -270), 1.0),
)
_FX2 = {}


def l3_fx(key, i, s):
    if not _FX2:
        d = json.load(open(os.path.join(JSON_DIR, "fx2.json")))
        _FX2["anims"] = d["anims"]
        for n in d["sheets"]:
            _FX2[n] = Image.open(os.path.join(ROOT, "public", "assets", "atlas", f"{n}.webp")).convert("RGBA")
    a = _FX2["anims"][key]
    x, y, w, h, ox, oy = a["frames"][i % len(a["frames"])][:6]
    k = s / a["ppm"]
    return resize_rgba(_FX2[a["sheet"]].crop((x, y, x + w, y + h)), k), ox * k, oy * k


def l3_death(body, g, parts, log):
    P = 2 * L3_PPM
    worn = l3_worn(body, Image.open(l3_src("anvil_body_worn.png")).convert("RGBA"))
    kb = P / g["ppu"]
    wa = np.asarray(worn).copy()
    yy, xx = np.mgrid[0:wa.shape[0], 0:wa.shape[1]]
    x0s, x1s, ys_ = ANV_SEAM
    m = (yy >= ys_) & (xx >= x0s) & (xx < x1s)
    ring_a, house_a = np.zeros_like(wa), wa.copy()
    ring_a[m], house_a[m] = wa[m], 0
    anc_b = (g["anchor"][0] * kb, g["anchor"][1] * kb)
    ring = (resize_rgba(Image.fromarray(ring_a), kb), anc_b)
    house = (resize_rgba(Image.fromarray(house_a), kb), anc_b)
    hm = house_a[:, :, 3] > 128
    hy, hx = np.nonzero(hm)
    cen = l3_units(g, (hx.mean(), hy.mean()))
    pts = l3_points(g, parts)
    bim, bpv, bsc, _bp, _bd = l3_barrels(parts["guns"])
    guns = (resize_rgba(bim, bsc), (bpv[0] * bsc, bpv[1] * bsc))
    hf, ha, _hu = l3_hatch(parts["lid"], g)
    lid = (hf[0], ha[0])
    lim, ltr, lsc, _lp = l3_lamp(parts["lamp"])
    lamp = (resize_rgba(lim, lsc), (ltr[0] * lsc, ltr[1] * lsc))
    dr = [clean(f) for f in load(l3_src("anvil_death.gif"))]
    fx_, fy_, sppu = ANV_SMOKE
    smokes = []
    for f in dr[6:8]:
        a = np.asarray(f).astype(np.float64).copy()
        a[int(fy_):, :, 3] = 0
        a[int(fy_) - 10:int(fy_), :, 3] *= np.linspace(1, 0, 10)[:, None]
        sm = Image.fromarray(a.astype(np.uint8))
        bb = bbox(np.asarray(sm), 8)
        sm = sm.crop(bb)
        smokes.append((resize_rgba(sm, P / sppu), ((fx_ - bb[0]) * P / sppu, (fy_ - bb[1]) * P / sppu)))
    seam_u = (g["anchor"][1] - ys_) / g["ppu"]
    X0, Y1 = 7.5, 9.8
    W, H = int(20.0 * P), int(11.0 * P)
    O = (X0 * P, Y1 * P)

    def at(u):
        return O[0] + u[0] * P, O[1] - u[1] * P

    def put(lay, piece, u, spin=0.0):
        im, (ax, ay) = piece
        if spin:
            R = int(np.hypot(im.width, im.height)) + 4
            c = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
            c.alpha_composite(im, (int(round(R - ax)), int(round(R - ay))))
            im, (ax, ay) = c.rotate(-spin, resample=Image.BICUBIC, center=(R, R)), (R, R)
        px, py = at(u)
        lay.alpha_composite(im, (int(round(px - ax)), int(round(py - ay))))
    rows_u = (O[1] - np.arange(H)) / P
    fade = np.clip(1 + rows_u / 1.1, 0, 1)[:, None]

    def moved(j, p):
        (sx, sy), t = ANV_DEATH[j][0], np.radians(ANV_DEATH[j][1])
        x, y = p[0] - cen[0], p[1] - cen[1]
        return (cen[0] + x * np.cos(t) + y * np.sin(t) + sx, cen[1] - x * np.sin(t) + y * np.cos(t) + sy)

    def off(which, p):
        col = 3 if which == "lid" else 4
        d = next(i for i, r in enumerate(ANV_DEATH) if r[col] is not None)
        return moved(d, p), ANV_DEATH[d][1]
    frames, anchors = [], []
    for j, (sh, tilt, droop, lidf, lampf, rev) in enumerate(ANV_DEATH):
        turret = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if rev > 0:
            sm, (sax, say) = smokes[1 if j == len(ANV_DEATH) - 1 else 0]
            a = np.asarray(sm).astype(np.float64).copy()
            if rev < 1:
                top = say * (1 - rev)
                yv = np.arange(a.shape[0])[:, None]
                a[:, :, 3] *= np.clip((yv - top) / max(1.0, 0.3 * rev * say), 0, 1)
            sm2 = Image.fromarray(a.astype(np.uint8))
            kk = 0.7 + 0.3 * rev
            put(turret, (resize_rgba(sm2, kk), (sax * kk, say * kk)), (0.0, seam_u - 0.05))
        put(turret, ring, (0.0, 0.0))
        grp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if lidf is None:
            put(grp, lid, pts["cupola"])
        put(grp, house, (0.0, 0.0))
        gb, (gx, gy) = guns
        if droop:
            R = int(np.hypot(gb.width, gb.height)) + 4
            c = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
            c.alpha_composite(gb, (int(round(R - gx)), int(round(R - gy))))
            gb, gx, gy = c.rotate(-droop, resample=Image.BICUBIC, center=(R, R)), R, R
        put(grp, (gb, (gx, gy)), pts["pivot"])
        if lampf is None:
            put(grp, lamp, pts["lamp"])
        if sh != (0.0, 0.0) or tilt:
            cx, cy = at(cen)
            grp = grp.rotate(-tilt, resample=Image.BICUBIC, center=(cx, cy), translate=(sh[0] * P, -sh[1] * P))
        mov = grp
        if lidf not in (None, "gone"):
            dx, dy, sp = lidf
            (bx, by), t0 = off("lid", pts["cupola"])
            put(mov, lid, (bx + dx, by + dy), t0 + sp)
        if lampf is not None:
            dx, dy, sp = lampf
            (bx, by), t0 = off("lamp", pts["lamp"])
            if dy == "land":
                tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                put(tmp, lamp, (bx + dx, 0.0), t0 + sp)
                low = np.nonzero(np.asarray(tmp)[:, :, 3].max(1) > 128)[0].max() + 1
                dy = -by + (low - O[1]) / P
            put(mov, lamp, (bx + dx, by + dy), t0 + sp)
        ma = np.asarray(mov).copy()
        r0 = int(O[1])
        ma[r0:, :, 3] = (ma[r0:, :, 3] * fade[r0:]).astype(np.uint8)
        turret.alpha_composite(Image.fromarray(ma))
        bb = bbox(np.asarray(turret), 4)
        bb = (max(0, bb[0] - 8), max(0, bb[1] - 8), min(W, bb[2] + 8), min(H, bb[3] + 8))
        fr = l3_grade(turret.crop(bb), "anvil.death")
        oa = (O[0] - bb[0], O[1] - bb[1])
        def fire(key, i, u, s=1.0):
            im, ox, oy = l3_fx(key, i, P * s)
            fr.alpha_composite(im, (int(round(oa[0] + u[0] * P - ox)), int(round(oa[1] - u[1] * P - oy))))
        if j < 2:
            for n, x in enumerate((-2.3, -0.9, 0.5, 1.9)):
                fire("fx.ground_fire", j * 3 + n * 2, (x, seam_u - 0.12), 0.8 + 0.15 * j)
            fire("fx.flame_puff", 2 + j * 2, (-1.4, seam_u + 0.1), 1.3)
            fire("fx.flame_puff", 1 + j * 2, (1.3, seam_u + 0.05), 1.1)
        else:
            sc_f = max(0.6, 1.1 - 0.08 * j)
            for n, x in enumerate((-1.7, 0.0, 1.6)):
                fire("fx.ground_fire", j * 3 + n * 3, (x, seam_u - 0.1), sc_f)
        frames.append(fr)
        anchors.append(oa)
    log.append(f"anvil.death: {len(frames)} frames from the turret's own pieces (seam {seam_u:.2f} u above the deck,"
               f" gunhouse centre {cen}); smoke from the drawn death at {sppu} px per unit")
    return l3_item("anvil.death", frames, anchors, 0.5, 0.12, False, graded=False)


def l3_sheet(items):
    os.makedirs(os.path.join(ROOT, "public", "assets", "atlas", "l3"), exist_ok=True)
    os.makedirs(os.path.dirname(L3_JSON), exist_ok=True)
    anims, sheets = {}, {}
    sh = Sheet(L3_SHEET, maxw=4096)
    for key, imgs, anc, ppm, dur, ex in items:
        sh.add(key, imgs, anc, ppm, dur, ex)
    sheets[L3_SHEET] = sh.pack(anims)
    with open(L3_JSON, "w") as f:
        json.dump({"sheets": sheets, "anims": anims}, f, indent=1)
    return anims, sheets


def l3_main(args):
    log = []
    items, g, pts, parts = l3_build(log)
    taken = set()
    for root, _d, files in os.walk(JSON_DIR):
        for p in files:
            fp = os.path.join(root, p)
            if p.endswith(".json") and os.path.abspath(fp) != os.path.abspath(L3_JSON):
                taken |= set(json.load(open(fp)).get("anims", {}))
    clash = [it[0] for it in items if it[0] in taken]
    if clash:
        raise SystemExit(f"level-3 keys collide with other atlases: {clash}")
    anims, sheets = l3_sheet(items)
    log.append(f"wrote {os.path.relpath(L3_JSON, ROOT)} ({len(anims)} keys) and public/assets/atlas/"
               f"{L3_SHEET}.webp {sheets[L3_SHEET]['w']}x{sheets[L3_SHEET]['h']}")
    print("\n".join(log))
    if "--no-preview" not in args:
        os.makedirs(L3_PREVIEW, exist_ok=True)
        l3_previews(g, pts)
        print("previews written to art-src/preview/l3/")


L3_S = 56.0


class L3Frames(L2Frames):
    def __init__(self):
        d = json.load(open(L3_JSON))
        self.anims = dict(d["anims"])
        self.sheets = {n: Image.open(os.path.join(ROOT, "public", "assets", "atlas", f"{n}.webp")).convert("RGBA")
                       for n in d["sheets"]}
        for grp in ("hero", "fx", "fx2"):
            dd = json.load(open(os.path.join(JSON_DIR, f"{grp}.json")))
            for n in dd["sheets"]:
                self.sheets[n] = Image.open(os.path.join(ROOT, "public", "assets", "atlas", f"{n}.webp")).convert("RGBA")
            self.anims.update(dd["anims"])


def l3_turret(F, s, worn=False, cmdr=None, cmdr_dy=0.0, hatch=0, angle=0.0, lamp_angle=0.0, smoke=None):
    pts = F.anims["anvil.body"]["points"]
    R = int(10 * s)
    lay = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
    ax, ay = R, int(1.4 * R)

    def put(key, i, at=(0.0, 0.0), rot=0.0):
        im, ox, oy = F.get(key, i, s)
        if rot:
            P = int(max(im.width, im.height) * 2.2)
            c = Image.new("RGBA", (P, P), (0, 0, 0, 0))
            c.alpha_composite(im, (int(round(P / 2 - ox)), int(round(P / 2 - oy))))
            im, ox, oy = c.rotate(rot, resample=Image.BICUBIC, center=(P / 2, P / 2)), P / 2, P / 2
        lay.alpha_composite(im, (int(round(ax + at[0] * s - ox)), int(round(ay - at[1] * s - oy))))
    put("anvil.hatch", hatch, pts["cupola"])
    if cmdr:
        c = pts["cupola"]
        put(cmdr[0], cmdr[1], (c[0], c[1] - cmdr_dy))
    put("anvil.body.worn" if worn else "anvil.body", 0)
    put("anvil.barrels", 0, pts["pivot"], rot=-angle)
    put("anvil.lamp", 0, pts["lamp"], rot=lamp_angle)
    if smoke is not None:
        for k, nm in enumerate(("smoke1", "smoke2", "smoke3")):
            im, ox, oy = F.get("fx.smoke", (k * 3 + smoke) % 8, s * 0.8)
            x, y = pts[nm]
            lay.alpha_composite(im, (int(round(ax + x * s - ox)), int(round(ay - y * s - oy))))
    return lay, ax, ay


L3_KF_K = 0.5
L3_SWATCH = (436, 30)
L3_KF_HOLES = ((736, 146, 924, 250), (544, 241, 776, 366), (430, 232, 654, 278),
               (910, 283, 1000, 328))
L3_KF_RAIN = (926, 190, 1006, 235)
_L3_KF = []


def l3_keyframe():
    if _L3_KF:
        return _L3_KF[0]
    kf = Image.open(L3_KEYFRAME).convert("RGB")
    kf = kf.resize((int(kf.width * L3_KF_K), int(kf.height * L3_KF_K)), Image.LANCZOS)
    a = np.asarray(kf).astype(np.float64)
    H, W = a.shape[:2]
    m = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in L3_KF_HOLES:
        m[y0:y1, x0:x1] = True

    def fill(f, mk, it):
        f = f.copy()
        f[mk] = f[~mk].mean(0)
        for _ in range(it):
            b = np.asarray(Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(3)))
            f[mk] = b.astype(np.float64)[mk]
        return f
    small = np.asarray(kf.resize((W // 4, H // 4), Image.BOX)).astype(np.float64)
    ms = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((W // 4, H // 4), Image.BOX)) > 0
    up = Image.fromarray(np.clip(fill(small, ms, 300), 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    f = a.copy()
    f[m] = np.asarray(up).astype(np.float64)[m]
    f = fill(f, m, 60)
    mm = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(6))) / 255.0
    mm = np.maximum(mm, m)[:, :, None]
    x0, y0, x1, y1 = L3_KF_RAIN
    hp = (a - np.asarray(kf.filter(ImageFilter.GaussianBlur(4))).astype(np.float64))[y0:y1, x0:x1]
    row = np.concatenate([hp] * (W // hp.shape[1] + 2), axis=1)
    tile = np.concatenate([np.roll(row, 37 * j, axis=1) for j in range(H // hp.shape[0] + 2)], axis=0)[:H, :W]
    out = a * (1 - mm) + f * mm + tile * mm
    _L3_KF.append(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA"))
    return _L3_KF[0]


def l3_backdrop(W, H):
    x0, y0 = L3_SWATCH
    return l3_keyframe().crop((x0, y0, x0 + W, y0 + H))


def l3_deck(can, deck):
    from PIL import ImageDraw
    d = ImageDraw.Draw(can)
    W, H = can.size
    d.rectangle((0, deck, W, H), fill=(54, 60, 72, 255))
    for x in range(0, W, int(2.4 * L3_S)):
        d.line([(x, deck + 2), (x, H)], fill=(36, 40, 50, 255), width=2)
    d.line([(0, deck), (W, deck)], fill=(168, 162, 150, 255), width=2)
    d.line([(0, deck + 2), (W, deck + 2)], fill=(92, 98, 110, 255), width=2)


L3_X = 10.0
L3_DECK = 0.75


def l3_scene(F, W=844, H=390, state=None, hero=("hero.idle", 0), hero_at=None):
    s = L3_S
    can = l3_backdrop(W, H)
    deck = H - L3_DECK * s
    l3_deck(can, deck)
    st = dict(state or {})
    lay, ax, ay = l3_turret(F, s, **st)
    tx = L3_X * s
    can.alpha_composite(lay, (int(round(tx - ax)), int(round(deck - ay))))
    hx, hy = (2.0 * s, deck) if hero_at is None else (tx + hero_at[0] * s, deck - hero_at[1] * s)
    im, ox, oy = F.get(hero[0], hero[1], s)
    can.alpha_composite(im, (int(round(hx - ox)), int(round(hy - oy))))
    return can, dict(deck=deck, tx=tx)


def l3_ramp_at(F, t, angle):
    pts = F.anims["anvil.body"]["points"]
    (x0, y0), (x1, y1) = F.anims["anvil.barrels"]["points"]["ramp"]
    x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
    ph = np.radians(-angle)
    rx, ry = x * np.cos(ph) - y * np.sin(ph), x * np.sin(ph) + y * np.cos(ph)
    return pts["pivot"][0] + rx, pts["pivot"][1] + ry


L3_STATES = [
    ("level", "barrels level, whole, the skipper up with his binoculars", dict(cmdr=("anvil.cmdr.idle", 0), hatch=5)),
    ("raised", "barrels raised 35 (salvo), hatch shut", dict(angle=35.0)),
    ("worn", "worn: hauling the searchlight round", dict(worn=True, cmdr=("anvil.cmdr.light", 2), hatch=5, smoke=1)),
    ("droop", "worn, dazed, barrels drooped 16: she is halfway up the ramp (dashes: her jump apex from the ramp top;"
              " dots: his head tops)", dict(worn=True, cmdr=("anvil.cmdr.dazed", 0), hatch=5, angle=-16.0, smoke=3)),
]


def l3_previews(g, pts):
    from PIL import ImageDraw
    F = L3Frames()
    fnt = font(16)
    s = L3_S
    panels = []
    for name, label, st in L3_STATES:
        kw = {}
        if name == "droop":
            kw["hero_at"] = l3_ramp_at(F, 0.5, -16.0)
        can, info = l3_scene(F, state=st, **kw)
        d = ImageDraw.Draw(can)
        if name == "droop":
            tx, deck = info["tx"], info["deck"]
            a = l3_ramp_at(F, 0.0, -16.0)
            b = l3_ramp_at(F, 1.0, -16.0)
            for t in np.linspace(0, 1, 30)[::2]:
                p0 = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                p1 = (a[0] + (b[0] - a[0]) * (t + 1 / 30), a[1] + (b[1] - a[1]) * (t + 1 / 30))
                d.line([(tx + p0[0] * s, deck - p0[1] * s), (tx + p1[0] * s, deck - p1[1] * s)],
                       fill=(120, 255, 160, 255), width=2)
            apex = deck - (b[1] + 2.7) * s
            for x in range(int(tx + b[0] * s) - 40, int(tx + 3 * s), 12):
                d.line([(x, apex), (x + 6, apex)], fill=(255, 255, 255, 255), width=2)
            c = pts["cupola"]
            for h in F.anims["anvil.cmdr.dazed"]["headTop"]:
                hx, hy = tx + (c[0] + h[0]) * s, deck - (c[1] + h[1]) * s
                d.ellipse((hx - 3, hy - 3, hx + 3, hy + 3), outline=(255, 60, 200, 255), width=2)
        can.convert("RGB").save(os.path.join(L3_PREVIEW, f"anvil_phone_844x390_{name}.png"))
        panels.append((label, can))
    W, H, gap = 844, 390, 34
    sheet = Image.new("RGB", (W * 2 + gap, (H + gap) * 2), (24, 20, 28))
    d = ImageDraw.Draw(sheet)
    for i, (label, can) in enumerate(panels):
        x, y = (i % 2) * (W + gap), (i // 2) * (H + gap)
        sheet.paste(can.convert("RGB"), (x, y + gap))
        d.text((x + 6, y + 8), label, fill=(240, 230, 210), font=fnt)
    sheet.save(os.path.join(L3_PREVIEW, "anvil_phone_844x390.png"))
    frames = []
    for t in range(10):
        frames.append(l3_scene(F, state=dict(angle=35.0 * min(1, t / 7)), hero=("hero.idle", t // 3))[0])
    for t in range(6):
        frames.append(l3_scene(F, state=dict(angle=35.0 * (1 - t / 5)), hero=("hero.idle", t // 3))[0])
    nh = F.n("anvil.hatch")
    for t in range(nh):
        frames.append(l3_scene(F, state=dict(hatch=t))[0])
    rise = 1.4
    for t in range(7):
        dy = rise * (1 - t / 6)
        frames.append(l3_scene(F, state=dict(hatch=nh - 1, cmdr=("anvil.cmdr.idle", t), cmdr_dy=dy))[0])
    for t in range(16):
        frames.append(l3_scene(F, state=dict(hatch=nh - 1, cmdr=("anvil.cmdr.idle", 7 + t), lamp_angle=0))[0])
    frames = [f.convert("RGB") for f in frames]
    frames[0].save(os.path.join(L3_PREVIEW, "anvil_raise_hatch.gif"), save_all=True, append_images=frames[1:],
                   duration=100, loop=0, optimize=True)
    frames = []
    for t in range(4):
        frames.append(l3_scene(F, state=dict(worn=True, smoke=t))[0])
    if "anvil.death" in F.anims:
        for i in range(F.n("anvil.death")):
            can = l3_backdrop(844, 390)
            deck = 390 - L3_DECK * s
            l3_deck(can, deck)
            im, ox, oy = F.get("anvil.death", i, s)
            can.alpha_composite(im, (int(round(L3_X * s - ox)), int(round(deck - oy))))
            hero, hox, hoy = F.get("hero.idle", i, s)
            can.alpha_composite(hero, (int(round(2.0 * s - hox)), int(round(deck - hoy))))
            frames += [can] * 2
        frames += [frames[-1]] * 6
    frames = [f.convert("RGB") for f in frames]
    frames[0].save(os.path.join(L3_PREVIEW, "anvil_death.gif"), save_all=True, append_images=frames[1:],
                   duration=[90] * 4 + [120] * (len(frames) - 4), loop=0, optimize=True)
    W, H = 460, 170
    can = l3_backdrop(W, H)
    deck = H - 30
    l3_deck(can, deck)
    hero, hox, hoy = F.get("hero.idle", 0, s)
    can.alpha_composite(hero, (int(60 - hox), int(deck - hoy)))
    errs = []
    for i in range(F.n("proj.anvil_shell.dud")):
        im, ox, oy = F.get("proj.anvil_shell.dud", i, s)
        x = 130 + i * 42
        can.alpha_composite(im, (int(round(x - ox)), int(round(deck - oy))))
        a = np.asarray(im)[:, :, 3] > 40
        rows = np.nonzero(a.any(1))[0]
        errs.append(round(float(rows.max() + 1 - oy), 2))
    for i in range(4):
        im, ox, oy = F.get("proj.anvil_shell", i, s)
        can.alpha_composite(im, (int(round(150 + i * 50 - ox)), int(round(40 - oy))))
    can = can.convert("RGB")
    big = can.resize((W * 3, H * 3), Image.NEAREST)
    out = Image.new("RGB", (W * 3, H * 4 + 20), (24, 20, 28))
    out.paste(can, (0, 0))
    out.paste(big, (0, H + 20))
    ImageDraw.Draw(out).text((W + 12, 10), f"proj.anvil_shell.dud on its resting line, error per frame (px at 56/u):"
                             f" {errs}", fill=(240, 230, 210), font=fnt)
    out.save(os.path.join(L3_PREVIEW, "anvil_dud_deck.png"))
    print(f"proj.anvil_shell.dud resting-line error, px at 56 px per unit: {errs}")
    S = 96.0
    lay, ax, ay = l3_turret(F, S, cmdr=None, hatch=0)
    bb = bbox(np.asarray(lay), 10)
    can = Image.new("RGBA", (bb[2] - bb[0] + 520, bb[3] - bb[1] + 200), (110, 150, 185, 255))
    ox, oy = 60 - bb[0], 100 - bb[1]
    can.alpha_composite(lay, (ox, oy))
    d = ImageDraw.Draw(can)

    def mark(x, y, label, col=(255, 0, 200, 255)):
        px, py = ox + ax + x * S, oy + ay - y * S
        d.line([(px - 9, py), (px + 9, py)], fill=col, width=3)
        d.line([(px, py - 9), (px, py + 9)], fill=col, width=3)
        d.text((px + 8, py - 22), f"{label} {x:+.2f},{y:+.2f}", fill=(0, 0, 0, 255), font=fnt)
    for name, (x, y) in F.anims["anvil.body"]["points"].items():
        mark(x, y, name)
    mark(0.0, 0.0, "anchor", (0, 0, 0, 255))
    pv = pts["pivot"]
    bp = F.anims["anvil.barrels"]["points"]
    for name in ("muzzleA", "muzzleB"):
        mark(pv[0] + bp[name][0], pv[1] + bp[name][1], name, (0, 120, 255, 255))
    for i, (x, y) in enumerate(bp["ramp"]):
        mark(pv[0] + x, pv[1] + y, f"ramp[{i}]", (0, 160, 60, 255))
    lp, ll = pts["lamp"], F.anims["anvil.lamp"]["points"]
    mark(lp[0] + ll["lens"][0], lp[1] + ll["lens"][1], "lens", (0, 120, 255, 255))
    c, hu = pts["cupola"], F.anims["anvil.hatch"]["hinge"]
    mark(c[0] + hu[0], c[1] + hu[1], "hinge", (0, 120, 255, 255))
    can.convert("RGB").save(os.path.join(L3_PREVIEW, "anvil_points.png"))
    keys = [k for k in F.anims if k.startswith("anvil.cmdr.")]
    cols = []
    for k in keys:
        for i in (0, F.n(k) // 2):
            cols.append((k, i) + F.get(k, i, 96))
    W = sum(c_[2].width + 30 for c_ in cols) + 30
    can = Image.new("RGBA", (W, 260), (110, 150, 185, 255))
    d = ImageDraw.Draw(can)
    rim = 200
    d.line([(0, rim), (W, rim)], fill=(38, 24, 52, 255), width=2)
    x = 30
    for k, i, im, ox_, oy_ in cols:
        can.alpha_composite(im, (int(x), int(rim - oy_)))
        ht = F.anims[k]["headTop"][i]
        hx, hy = x + ox_ + ht[0] * 96, rim - ht[1] * 96
        d.ellipse((hx - 4, hy - 4, hx + 4, hy + 4), outline=(255, 0, 200, 255), width=2)
        d.text((x, rim + 12), f"{k[11:]}[{i}]", fill=(0, 0, 0, 255), font=fnt)
        x += im.width + 30
    can.convert("RGB").save(os.path.join(L3_PREVIEW, "anvil_cmdr_scale.png"))
    tiles = []
    for k in keys:
        lay, ax, ay = l3_turret(F, s, cmdr=(k, 0), hatch=F.n("anvil.hatch") - 1)
        c = pts["cupola"]
        cx, cy = ax + c[0] * s, ay - c[1] * s
        t = lay.crop((int(cx - 1.6 * s), int(cy - 1.7 * s), int(cx + 1.6 * s), int(cy + 0.5 * s)))
        bg = Image.new("RGBA", t.size, (40, 48, 70, 255))
        bg.alpha_composite(t)
        tiles.append(bg.resize((bg.width * 3, bg.height * 3), Image.NEAREST))
    out = Image.new("RGB", (sum(t.width for t in tiles), tiles[0].height), (24, 20, 28))
    x = 0
    for t in tiles:
        out.paste(t.convert("RGB"), (x, 0))
        x += t.width
    out.save(os.path.join(L3_PREVIEW, "anvil_cupola_3x.png"))


L4_PREVIEW = os.path.join(ROOT, "art-src", "preview", "l4")
L4_KEYFRAME = os.path.join(ROOT, "concept", "14-foundry-keyframe.png")
L4_LOADER_SHEET = os.path.join(ROOT, "concept", "19-loader-sheet.png")
L4_HAMMER_SHEET = os.path.join(ROOT, "concept", "20-hammer-sheet.png")
L4_S = 56.0
L4_VW, L4_VH = 844, 390
L4_KF_FLOOR = 404
L4_KF_HOLES = ((120, 196, 300, 300), (96, 255, 372, 418), (270, 250, 410, 345), (350, 230, 486, 372),
               (495, 334, 648, 364), (638, 272, 790, 418), (648, 110, 790, 174))
L4_KF_TEX = (((0, 200, 90, 330), 0.55), ((470, 410, 640, 445), 0.8))
L4_LOADER_K = 3.0 / 531
L4_LOADER_FIGS = {"stand": (263, 40, 905, 600), "stoop": (878, 150, 1585, 598), "stride": (1576, 82, 2279, 598),
                  "punch": (2244, 145, 3078, 598), "shield": (3073, 12, 3806, 600), "hop": (5, 580, 641, 1212),
                  "empty": (622, 772, 1237, 1212), "wreck": (1243, 714, 1932, 1218), "hers": (1922, 664, 2596, 1210),
                  "front": (2556, 680, 3120, 1208)}
_L4 = {}


def l4_keyframe():
    if "kf" in _L4:
        return _L4["kf"]
    kf = Image.open(L4_KEYFRAME).convert("RGB")
    kf = kf.resize((L4_VW, round(kf.height * L4_VW / kf.width)), Image.LANCZOS)
    a = np.asarray(kf).astype(np.float64)
    H, W = a.shape[:2]
    m = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in L4_KF_HOLES:
        m[y0:y1, x0:x1] = True

    def fill(f, mk, it, reset=True):
        f = f.copy()
        if reset:
            f[mk] = f[~mk].mean(0)
        for _ in range(it):
            b = np.asarray(Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(3)))
            f[mk] = b.astype(np.float64)[mk]
        return f
    def diffuse(mk):
        small = np.asarray(kf.resize((W // 4, H // 4), Image.BOX)).astype(np.float64)
        ms = np.asarray(Image.fromarray(mk.astype(np.uint8) * 255).resize((W // 4, H // 4), Image.BOX)) > 0
        up = Image.fromarray(np.clip(fill(small, ms, 400), 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        f = a.copy()
        f[mk] = np.asarray(up).astype(np.float64)[mk]
        return fill(f, mk, 40, reset=False)
    rows, cols = np.arange(H)[:, None], m.any(0)[None, :]
    fl = L4_KF_FLOOR
    fw = diffuse(m | ((rows >= fl - 2) & (rows < fl + 30) & cols))
    ff = diffuse(m | ((rows < fl + 2) & (rows > fl - 60) & cols))
    f = np.where((rows < fl)[:, :, None], fw, ff)
    mm = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(3))) / 255.0
    mm = np.maximum(mm, m)[:, :, None]
    hp = a - np.asarray(kf.filter(ImageFilter.GaussianBlur(4))).astype(np.float64)

    def tile(box):
        x0, y0, x1, y1 = box
        p = hp[y0:y1, x0:x1]
        row = np.concatenate([p, p[:, ::-1]] * (W // (2 * p.shape[1]) + 2), axis=1)
        return np.concatenate([np.roll(row, 41 * j, axis=1) for j in range(H // p.shape[0] + 2)], axis=0)[:H, :W]
    (wb, wk), (fb, fk) = L4_KF_TEX
    tex = np.where((rows >= fl)[:, :, None], tile(fb) * fk, tile(wb) * wk)
    out = a * (1 - mm) + (f + tex) * mm
    _L4["kf"] = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")
    return _L4["kf"]


def l4_backdrop(floor=340):
    y0 = L4_KF_FLOOR - floor
    return l4_keyframe().crop((0, y0, L4_VW, y0 + L4_VH))


def l4_cut(path, box):
    a = np.asarray(Image.open(path).convert("RGB").crop(box)).astype(np.float64)
    paper = np.median(np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]), axis=0)
    dist = np.abs(a - paper).sum(2)
    grad = ndimage.gaussian_gradient_magnitude(a.mean(2), 1.0)
    near = (dist < 45) & (grad < 4)
    lab, n = ndimage.label(near)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(edge))
    if n:
        area = ndimage.sum(np.ones_like(dist), lab, range(1, n + 1))
        mean = ndimage.mean(dist, lab, range(1, n + 1))
        holes = [i for i in range(1, n + 1) if i not in edge and area[i - 1] >= 80 and mean[i - 1] < 16]
        bg |= np.isin(lab, holes)
    al = (~bg).astype(np.float64)
    rim = (al > 0) & ndimage.binary_dilation(bg)
    al[rim] = np.clip((dist[rim] - 10) / 35, 0, 1)
    lab, n = ndimage.label(ndimage.binary_dilation(al > 0.3, iterations=3))
    if n > 1:
        area = ndimage.sum(np.ones_like(al), lab, range(1, n + 1))
        edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        for i in range(1, n + 1):
            if i in edge and area[i - 1] < 0.2 * area.max():
                al[lab == i] = 0
    im = Image.fromarray(np.dstack([a, al * 255]).astype(np.uint8))
    return im, bbox(np.asarray(im))


def l4_fig(path, box, k, flip=False):
    im, bb = l4_cut(path, box)
    im = im.crop(bb)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return resize_rgba(im, k)


def l4_atlas_frame(group, key, i, s, flip=False):
    d = json.load(open(os.path.join(JSON_DIR, f"{group}.json")))
    a = d["anims"][key]
    x, y, w, h, ox, oy = a["frames"][i][:6]
    im = Image.open(os.path.join(ROOT, "public", "assets", "atlas", f"{a['sheet']}.webp")).convert("RGBA").crop(
        (x, y, x + w, y + h))
    if flip:
        im, ox = im.transpose(Image.FLIP_LEFT_RIGHT), w - ox
    k = s / a["ppm"]
    return resize_rgba(im, k), ox * k, oy * k


def l4_put_feet(can, im, cx, floor):
    can.alpha_composite(im, (int(round(cx - im.width / 2)), int(round(floor - im.height))))


def l4_put_anchor(can, fr, x, floor):
    im, ox, oy = fr
    can.alpha_composite(im, (int(round(x - ox)), int(round(floor - oy))))


def l4_hline(can, y, col, x0=0, x1=None, dash=6):
    d = ImageDraw.Draw(can)
    for x in range(int(x0), int(x1 if x1 is not None else can.width), 2 * dash):
        d.line([(x, y), (x + dash, y)], fill=col, width=1)


def l4_loader_proofs():
    k = L4_LOADER_K * L4_S
    fl = 340
    fig = {n: l4_fig(L4_LOADER_SHEET, b, k, flip=n not in ("hers",)) for n, b in L4_LOADER_FIGS.items()}
    hero = l4_atlas_frame("hero", "hero.idle", 0, L4_S)
    rif = l4_atlas_frame("enemies", "rifleman.idle", 0, L4_S, flip=True)
    views = []
    a = l4_backdrop(fl)
    l4_put_anchor(a, hero, 120, fl)
    l4_put_feet(a, fig["stand"], 300, fl)
    l4_put_anchor(a, rif, 470, fl)
    l4_put_feet(a, fig["stoop"], 650, fl)
    views.append(("loader_proof_a", a))
    b = l4_backdrop(fl)
    l4_put_feet(b, fig["hers"], 200, fl)
    l4_put_anchor(b, rif, 420, fl)
    l4_put_feet(b, fig["stand"], 600, fl)
    views.append(("loader_proof_b", b))
    os.makedirs(L4_PREVIEW, exist_ok=True)
    for name, v in views:
        v.convert("RGB").save(os.path.join(L4_PREVIEW, f"{name}.png"))
        m = v.copy()
        for h, col in ((2.5, (255, 230, 90, 255)), (1.9, (120, 255, 200, 255)), (3.0, (255, 255, 255, 255))):
            l4_hline(m, fl - h * L4_S, col)
        l4_hline(m, fl, (255, 120, 120, 255))
        m.convert("RGB").save(os.path.join(L4_PREVIEW, f"{name}_marked.png"))
        v.resize((v.width * 2, v.height * 2), Image.NEAREST).convert("RGB").save(
            os.path.join(L4_PREVIEW, f"{name}_2x.png"))
    rows = []
    for n, im in fig.items():
        rows.append((n, im.width / L4_S, im.height / L4_S))
    return rows


L4_HAM_STAND = ((505, 660, 1940, 1822), 112.0, 1787, 725)
L4_HAM_KNEEL = ((3140, 300, 3800, 735), 57.4, 695, 3157)
L4_ROUTE_DRAWN = {"head": 2.2, "shoulder": 4.3, "knee": 2.84, "belly": 1.3, "hull": 5.8}
L4_ROUTE_SPEC = ((2.0, (255, 230, 90, 255)), (2.2, (120, 255, 200, 255)), (3.4, (255, 160, 255, 255)),
                 (4.6, (255, 255, 255, 255)))


def l4_place(can, path, view, at, flip=False, clear=()):
    box, ppu, fly, fx = view
    k = L4_S / ppu
    im, _bb = l4_cut(path, box)
    if clear:
        al = np.asarray(im)[:, :, 3].copy()
        for x0, y0, x1, y1 in clear:
            al[max(0, y0 - box[1]):max(0, y1 - box[1]), max(0, x0 - box[0]):max(0, x1 - box[0])] = 0
        im.putalpha(Image.fromarray(al))
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        fx = box[0] + box[2] - fx
    im = resize_rgba(im, k)
    can.alpha_composite(im, (int(round(at[0] - (fx - box[0]) * k)), int(round(at[1] - (fly - box[1]) * k))))


def l4_hammer_proofs():
    k = L4_LOADER_K * L4_S
    hers = l4_fig(L4_LOADER_SHEET, L4_LOADER_FIGS["hers"], k)
    punch = l4_fig(L4_LOADER_SHEET, L4_LOADER_FIGS["punch"], k)
    fl = 362
    outs = []
    for name, fig, cx in (("hammer_proof_a", hers, 250), ("hammer_proof_b", punch, 648 - punch.width / 2 + 4)):
        v = l4_backdrop(fl)
        l4_place(v, L4_HAMMER_SHEET, L4_HAM_STAND, (430, fl))
        l4_put_feet(v, fig, cx, fl)
        outs.append((name, v, fl))
    fl = 360
    v = l4_backdrop(fl)
    l4_place(v, L4_HAMMER_SHEET, L4_HAM_KNEEL, (230, fl), clear=((3266, 400, 3362, 511),))
    box, ppu, fly, fx = L4_HAM_KNEEL
    k = L4_S / ppu
    hero = l4_atlas_frame("hero", "hero.idle", 0, L4_S)
    l4_put_anchor(v, hero, 230 + (3314 - fx) * k, fl - (fly - 514) * k)
    l4_put_anchor(v, hero, 150, fl)
    outs.append(("hammer_kneel_proof", v, fl))
    for name, v, fl in outs:
        v.convert("RGB").save(os.path.join(L4_PREVIEW, f"{name}.png"))
        v.resize((v.width * 2, v.height * 2), Image.NEAREST).convert("RGB").save(
            os.path.join(L4_PREVIEW, f"{name}_2x.png"))
        m = v.copy()
        if name == "hammer_kneel_proof":
            for h, col in L4_ROUTE_SPEC:
                l4_hline(m, fl - h * L4_S, col)
        else:
            for h, col in ((4.5, (255, 230, 90, 255)), (5.5, (255, 255, 255, 255)), (6.3, (255, 255, 255, 255)),
                           (2.2, (120, 255, 200, 255))):
                l4_hline(m, fl - h * L4_S, col)
        l4_hline(m, fl, (255, 120, 120, 255))
        m.convert("RGB").save(os.path.join(L4_PREVIEW, f"{name}_marked.png"))


def l4_main(args):
    os.makedirs(L4_PREVIEW, exist_ok=True)
    for n, w, h in l4_loader_proofs():
        print(f"loader {n:7s} {w:4.2f} x {h:4.2f} u")
    if os.path.exists(L4_HAMMER_SHEET):
        l4_hammer_proofs()
    print("previews written to art-src/preview/l4/")


if __name__ == "__main__":
    main()
