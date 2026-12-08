#!/usr/bin/env python3
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage
from scipy.signal import fftconvolve

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from packlib import Sheet, bbox, cut, gif_frames, resize_rgba

try:
    from gradelib import grade
except ImportError:
    def grade(img, *a, **k): return img

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art-src", "cast2")
JSON_OUT = os.path.join(ROOT, "src", "data", "atlas", "cast2.json")
ATLAS_DIR = os.path.join(ROOT, "public", "assets", "atlas")
PREVIEW = os.path.join(ROOT, "art-src", "preview")
CHECK = os.path.join(SRC, "packcheck")
MAX_SHEET = 4096
OWN_SHEETS = ("bazooka", "sniper", "flamer", "jetpack", "heavy")

from gradelib import ARMY_PAINT, ARMY_STEEL_REF, army_on, army_steel_mask, army_tone
ENEMY_PAINT = ARMY_PAINT

KINDS = {
    "bazooka": (1.45, 160, "idle"),
    "sniper": (1.45, 160, "idle"),
    "flamer": (1.45, 160, "idle"),
    "jetpack": (1.28, 160, "hover"),
    "heavy": (2.2, 150, "idle"),
}

A = dict
ALL = None
ANIMS = {
    "bazooka.idle": A(loop=True, dur=0.12, anchor="loop", drift=0, stand=ALL),
    "bazooka.walk": A(loop=True, dur=0.1, anchor="loop", drift=0.8, speed=1.4, stand=ALL),
    "bazooka.fire": A(loop=False, dur=0.175, anchor="fixed", ground=[0, 7], fire=4, stand=[0, 7], head=[0, 2, 3, 6, 7],
                      muzzle=0, muzzle_band=(0.0, 0.5)),
    "bazooka.hurt": A(loop=False, dur=0.06, anchor="fixed", ground=[0, 7], stand=[0, 6, 7], head=[0, 5, 6, 7]),
    "bazooka.death": A(loop=False, dur=0.1, anchor="fixed", ground=[0], stand=[0], head=[0], lying=[4, 5, 6, 7]),
    "bazooka.bonk": A(loop=False, loop_from=3, dur=0.11, anchor="sit", ground=[3, 4, 5, 6, 7], scale="area",
                      area_k=0.80),
    "bazooka.tumble": A(loop=True, dur=0.05, anchor="center", scale="area", area_k=0.72),
    "sniper.idle": A(loop=True, dur=0.12, anchor="loop", drift=0, stand=ALL, muzzle=0, muzzle_band=(0.15, 0.6)),
    "sniper.aim": A(loop=True, dur=0.14, anchor="fixed", ground=ALL, stand=[], head=ALL, head_part="rifle",
                    head_ok=0.65, muzzle=0, muzzle_band=(0.0, 0.6)),
    "sniper.fire": A(loop=False, dur=0.08, anchor="fixed", ground=ALL, fire=1, stand=[], head=ALL, scale="as",
                     like="sniper.aim", muzzle=0, muzzle_band=(0.0, 0.6)),
    "sniper.hurt": A(loop=False, dur=0.06, anchor="fixed", ground=[0, 7], stand=[0, 6, 7], head=[0, 5, 6, 7]),
    "sniper.death": A(loop=False, dur=0.1, anchor="fixed", ground=[0], stand=[0], head=[0], lying=[4, 5, 6, 7]),
    "sniper.bonk": A(loop=False, loop_from=3, dur=0.11, anchor="sit", ground=[3, 4, 5, 6, 7], scale="area",
                     area_k=0.80),
    "sniper.tumble": A(loop=True, dur=0.05, anchor="center", scale="area", area_k=0.72),
    "flamer.idle": A(loop=True, dur=0.12, anchor="loop", drift=0, stand=ALL),
    "flamer.walk": A(loop=True, dur=0.1, anchor="loop", drift=0.8, speed=1.4, stand=ALL),
    "flamer.spray": A(loop=True, dur=0.05, anchor="fixed", ground=ALL, stand=ALL, muzzle=0, muzzle_band=(0.3, 0.8)),
    "flamer.hurt": A(loop=False, dur=0.06, anchor="fixed", ground=[0, 7], stand=[0, 6, 7], head=[0, 5, 6, 7]),
    "flamer.death": A(loop=False, dur=0.1, anchor="fixed", ground=[0], stand=[0], head=[0], lying=[4, 5, 6, 7]),
    "flamer.bonk": A(loop=False, loop_from=3, dur=0.11, anchor="sit", ground=[3, 4, 5, 6, 7], scale="area",
                     area_k=0.85),
    "flamer.tumble": A(loop=True, dur=0.05, anchor="center", scale="area", area_k=0.80),
    "jetpack.hover": A(loop=True, dur=0.1, anchor="feet_fixed", stand=ALL, jets=True, air=True),
    "jetpack.idle": A(scale="alias", alias="jetpack.hover"),
    "jetpack.drop": A(loop=False, dur=0.1, anchor="feet_fixed", fire=3, stand=[0, 6, 7], head=[0, 1, 5, 6, 7],
                      jets=True, hand_px=(630, 528), air=True),
    "jetpack.hurt": A(loop=False, dur=0.06, anchor="feet_fixed", stand=[0, 6, 7], head=[0, 5, 6, 7], jets=True,
                      air=True),
    "jetpack.death": A(loop=False, dur=0.1, anchor="fixed", ground=[0], stand=[0], head=[0], aloft=[0, 1, 2, 3, 4, 5]),
    "jetpack.spin": A(loop=True, dur=0.05, anchor="center", scale="area", area_k=0.95),
    "heavy.idle": A(loop=True, dur=0.13, anchor="loop", drift=0, stand=ALL),
    "heavy.walk": A(loop=True, dur=0.12, anchor="loop", drift=0.8, speed=0.8, stand=ALL),
    "heavy.spinup": A(loop=False, dur=0.1, anchor="fixed", ground=ALL, stand=ALL, muzzle=0, muzzle_band=(0.3, 0.8)),
    "heavy.fire": A(loop=True, dur=0.05, anchor="fixed", ground=ALL, stand=ALL, muzzle=0, muzzle_band=(0.3, 0.8)),
    "heavy.vent": A(loop=True, dur=0.1, anchor="fixed", ground=ALL, stand=ALL, vent=-35, vent_band=(0.4, 0.9)),
    "heavy.hurt": A(loop=False, dur=0.06, anchor="fixed", ground=[0, 7], stand=[0, 6, 7], head=[0, 5, 6, 7]),
    "heavy.bonk": A(loop=False, loop_from=3, dur=0.1, anchor="fixed", ground=[0, 3, 4, 5, 6, 7], stand=[],
                    head=[4, 5, 6, 7]),
    "heavy.death": A(loop=False, dur=0.12, anchor="fixed", ground=[0], stand=[0], head=[0], lying=[4, 5, 6, 7]),
}
PROPS = {"proj.rocket": ("proj_rocket.png", 0.9, "bazooka"), "proj.bomblet": ("proj_bomblet.png", 0.30, "jetpack")}
PROP_PPM = 160
FUDGE = {}
_ARCS = [(690, 370, 805, 428), (695, 545, 805, 606)]
ERASE = {
    "bazooka.death": {1: [(425, 185, 525, 280)]},
    "sniper.death": {1: [(290, 155, 375, 258)]},
    "flamer.death": {1: [(425, 35, 540, 145)]},
    "heavy.death": {0: [(70, 160, 165, 285)], 4: [(600, 245, 740, 335)]},
    "heavy.spinup": {i: _ARCS for i in range(3, 8)},
}
VERSION = {
    "sniper.death": "v2",
    "flamer.walk": "v2",
    "heavy.fire": "v2",
}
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


def erase(f, boxes):
    if not boxes:
        return f
    a = np.asarray(f).copy()
    lab, _n = ndimage.label(a[:, :, 3] > 0, structure=np.ones((3, 3)))
    for i, (sy, sx) in enumerate(ndimage.find_objects(lab)):
        if any(sx.start >= x0 and sx.stop <= x1 and sy.start >= y0 and sy.stop <= y1 for x0, y0, x1, y1 in boxes):
            a[lab == i + 1] = 0
    return Image.fromarray(a)


def feet_mid(a, bb, frac=0.06):
    x0, y0, x1, y1 = bb
    band = a[max(y0, int(y1 - (y1 - y0) * frac)):y1, :, 3] > 60
    cols = np.nonzero(band.any(axis=0))[0]
    return (cols.min() + cols.max()) / 2 if len(cols) else (x0 + x1) / 2


def torso_core(a, bb):
    x0, y0, x1, y1 = bb
    h = y1 - y0
    band = a[int(y0 + h * 0.35):int(y0 + h * 0.65), :, 3] > 60
    cov = band.mean(axis=0)
    cols = np.nonzero(cov >= 0.6)[0]
    if len(cols) < 4:
        cols = np.nonzero(cov >= 0.3)[0]
    return float(cols.mean()) if len(cols) else (x0 + x1) / 2


def body_centre(a):
    al = a[:, :, 3].astype(np.float64)
    al[al < 60] = 0
    s = al.sum()
    ys, xs = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    return float((al * xs).sum() / s), float((al * ys).sum() / s)


_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])
_M1I, _M2I = np.linalg.inv(_M1), np.linalg.inv(_M2)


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


def lch(a):
    lab = oklab(a[:, :, :3].astype(np.float64))
    return lab, lab[:, :, 0], np.hypot(lab[:, :, 1], lab[:, :, 2]), np.degrees(np.arctan2(lab[:, :, 2], lab[:, :, 1]))


def lenses(a):
    r, g, b, al = [a[:, :, i].astype(np.int32) for i in range(4)]
    m = (al > 200) & (g > 120) & (g - r > 22) & (g >= b - 12) & (b > 90)
    m = ndimage.binary_opening(m, structure=np.ones((3, 3)))
    if m.sum() < 30:
        return None
    lab, n = ndimage.label(m)
    ar = ndimage.sum(m, lab, range(1, n + 1))
    keep = [k + 1 for k in np.argsort(ar)[::-1][:2] if ar[k] >= 0.25 * ar.max()]
    ys, xs = np.nonzero(np.isin(lab, keep))
    y2 = np.nonzero(lab == 1 + int(np.argmax(ar)))[0]
    return dict(gx=float(xs.mean()), gy=float(ys.mean()), lh=float(y2.max() - y2.min() + 1),
                top=int(ys.min()), bot=int(ys.max()))


def plates(a, lh=None):
    _lab, L, C, _h = lch(a)
    op = a[:, :, 3] > 128
    paint = op & (L > 0.40) & (L < 0.80) & (C < 0.045)
    white = op & (L >= 0.78) & (C < 0.075)
    reg = paint | white
    lab, n = ndimage.label(reg)
    if not n:
        return lab, [], paint, white
    idx = np.arange(1, n + 1)
    area = ndimage.sum(reg, lab, idx)
    wa = ndimage.sum(white, lab, idx)
    pa = ndimage.sum(paint, lab, idx)
    objs = ndimage.find_objects(lab)
    thin = np.array([min(s[0].stop - s[0].start, s[1].stop - s[1].start) for s in objs], float)
    lh = lh or 0.04 * max(1, (bbox(a)[3] - bbox(a)[1]))
    base = (pa >= 0.3 * area) & (area >= 0.002 * op.sum()) & (thin >= 1.2 * lh)
    ok = base & (wa >= 0.05 * area)
    pad = max(6, int(round(0.25 * lh)), int(round(0.012 * op.shape[0])))
    for k in np.nonzero(base & ~ok)[0]:
        sy, sx = objs[k]
        y0, y1, x0, x1 = max(0, sy.start - pad), sy.stop + pad, max(0, sx.start - pad), sx.stop + pad
        near = ndimage.binary_dilation(lab[y0:y1, x0:x1] == k + 1, iterations=pad)
        ok[k] = (white[y0:y1, x0:x1] & near).sum() >= 0.05 * area[k]
    return lab, list(idx[ok]), paint, white


def head_top(a, L):
    half = 1.2 * L["lh"]
    cols = slice(int(L["gx"] - 2 * half), int(L["gx"] + half * 0.3))
    y = int(L["gy"])
    while y > 0 and (a[y, cols, 3] > 60).any():
        y -= 1
    return y


SCALES = np.round(np.arange(0.75, 1.335, 0.01), 3)
NCC_OK = 0.8
NCC_TORSO = 0.7


def _grey(a, bgv=128.0):
    al = a[:, :, 3].astype(np.float64) / 255
    r, g, b = (a[:, :, i].astype(np.float64) for i in range(3))
    return (0.299 * r + 0.587 * g + 0.114 * b) * al + bgv * (1 - al)


def _half(g, ds=2):
    return np.asarray(Image.fromarray(g.astype(np.float32)).resize((g.shape[1] // ds, g.shape[0] // ds),
                                                                   Image.BILINEAR), np.float64)


def _box(x, h, w):
    c = np.cumsum(np.cumsum(np.pad(x, ((1, 0), (1, 0))), 0), 1)
    return c[h:, w:] - c[:-h, w:] - c[h:, :-w] + c[:-h, :-w]


PARTS = {
    "head": (-1.3, None, 0.45, 0.35),
    "cap": (-1.3, None, 0.45, "lens"),
    "torso": (-1.4, 0.45, 0.7, 2.2),
    "rifle": (0.25, 0.2, 2.3, 0.95),
}
REACH = {"rifle": 0.9}


def template(a, L, part, ds=2):
    ht = head_top(a, L)
    cr = L["gy"] - ht
    bx0, by0, bx1, by1 = PARTS[part]
    box_ = (L["gx"] + bx0 * cr, ht - 0.12 * cr if by0 is None else L["gy"] + by0 * cr,
            L["gx"] + bx1 * cr, L["top"] - 0.1 * L["lh"] if by1 == "lens" else L["gy"] + by1 * cr)
    x0, y0, x1, y1 = [int(round(v)) for v in box_]
    x0, y0 = max(0, x0), max(0, y0)
    g = _grey(a)[y0:y1, x0:x1]
    out = []
    for s in SCALES:
        k = s / ds
        tw, th = max(8, round(g.shape[1] * k)), max(8, round(g.shape[0] * k))
        T = np.asarray(Image.fromarray(g.astype(np.float32)).resize((tw, th), Image.BILINEAR), np.float64)
        T = T - T.mean()
        out.append((float(s), T, float(np.sqrt((T * T).sum())), (L["gx"] - x0) * s, (L["gy"] - y0) * s))
    return cr, out


def tmatch(tmpl, a, L, gh=None, ds=2, reach=0.45):
    cr, sizes = tmpl
    gh = _half(_grey(a), ds) if gh is None else gh
    best = (-2.0, None)
    for s, T, nT, dx, dy in sizes:
        th, tw = T.shape
        r = reach * cr * s
        X0, Y0 = int((L["gx"] - dx - r) / ds), int((L["gy"] - dy - r) / ds)
        X1, Y1 = int((L["gx"] - dx + r) / ds) + tw, int((L["gy"] - dy + r) / ds) + th
        X0, Y0 = max(0, X0), max(0, Y0)
        R_ = gh[Y0:Y1, X0:X1]
        if R_.shape[0] < th or R_.shape[1] < tw:
            continue
        num = fftconvolve(R_, T[::-1, ::-1], mode="valid")
        n = tw * th
        s1, s2 = _box(R_, th, tw), _box(R_ * R_, th, tw)
        ncc = num / (np.sqrt(np.maximum(s2 - s1 * s1 / n, 1e-6)) * nT)
        m = float(ncc.max())
        if m > best[0]:
            best = (m, s)
    return best


def size_of(matches, ok=None):
    ok = NCC_OK if ok is None else ok
    good = [s for c, s in matches if s is not None and c >= ok]
    return (float(np.median(good)), len(good)) if good else (None, 0)


def steel_mask(a, lh=None):
    lab, keep, paint, white = plates(a, lh)
    kept = np.isin(lab, keep)
    m = kept & paint
    if not m.any():
        return np.zeros(a.shape[:2])
    _lab, L, C, _h = lch(a.astype(np.float64))
    dark = (a[:, :, 3] > 128) & (L > 0.2) & (L <= 0.40) & (C < 0.045)
    dl, _dn = ndimage.label(dark)
    touching = set(np.unique(dl[ndimage.binary_dilation(kept, iterations=2) & dark]).tolist()) - {0}
    pboxes = [(o[1].start - 4, o[0].start - 4, o[1].stop + 4, o[0].stop + 4)
              for k, o in enumerate(ndimage.find_objects(lab)) if (k + 1) in keep]
    dobj = ndimage.find_objects(dl)
    add = [d for d in touching if any(dobj[d - 1][1].start >= x0 and dobj[d - 1][1].stop <= x1 and
                                      dobj[d - 1][0].start >= y0 and dobj[d - 1][0].stop <= y1
                                      for x0, y0, x1, y1 in pboxes)]
    if add:
        shade = np.isin(dl, add)
        m = m | shade
        paint = paint | shade
    near = ndimage.binary_dilation(m, iterations=1) & paint & ~white
    return np.clip(ndimage.gaussian_filter((m | near).astype(np.float64), 0.6) * (paint | near), 0, 1)


STEEL_SHADE_HUE = 10.0
STEEL_REF_L = {}


def retint(im, kind, target=ENEMY_PAINT, lh=None):
    a = np.asarray(im).astype(np.float64)
    m = army_steel_mask(a.astype(np.uint8), lh, jaw=army_on("enemy", kind) == 2)
    if not m.any():
        return im, 0.0
    lab, L, C, _h = lch(a)
    new = army_tone(L, STEEL_REF_L.get(kind, ARMY_STEEL_REF), target=target)
    out = lab + (new - lab) * m[:, :, None]
    rgb = srgb(out)
    op = max(1, int((a[:, :, 3] > 128).sum()))
    return Image.fromarray(np.dstack([rgb, a[:, :, 3]]).astype(np.uint8)), float((m > 0.5).sum() / op)


PAINT_REF = (0.504, 0.138, 34.2)
RED_HUE = (6.0, 14.0, 34.0, 39.0)
RED_CHROMA = (0.075, 0.115)
RED_LIGHT = (0.68, 0.76)
RED_CHROMA_GAMMA = 0.5


def red_mask(a):
    _lab, L, C, h = lch(a)
    h0, h1, h2, h3 = RED_HUE
    core = _smooth(h0, h1, h) * (1 - _smooth(h2, h3, h)) * _smooth(*RED_CHROMA, C) * (1 - _smooth(*RED_LIGHT, L))
    lab, n = ndimage.label(core > 0.35)
    if n:
        area = ndimage.sum(np.ones_like(C), lab, np.arange(1, n + 1))
        op = max(1, int((a[:, :, 3] > 128).sum()))
        small = np.isin(lab, 1 + np.nonzero(area < 0.0015 * op)[0])
        core = np.where(small, 0, core)
    return ndimage.gaussian_filter(core, 0.6) * (a[:, :, 3] > 0)


def red_catch(im, target=ENEMY_PAINT):
    a = np.asarray(im).astype(np.float64)
    m = red_mask(a)
    if m.max() < 0.35:
        return im, 0.0
    lab, L, C, _h = lch(a)
    rL, rC, _rh = PAINT_REF
    new = army_tone(L, rL, C, rC, target=target)
    out = lab + (new - lab) * m[:, :, None]
    rgb = srgb(out)
    op = max(1, int((a[:, :, 3] > 128).sum()))
    return Image.fromarray(np.dstack([rgb, a[:, :, 3]]).astype(np.uint8)), float((m > 0.5).sum() / op)


def red_left(im):
    b = np.asarray(im).astype(np.float64)
    _lab, L, C, h = lch(b)
    red = (b[:, :, 3] > 128) & (h > 16) & (h < 38) & (C > 0.115) & (L < 0.66)
    return red.sum() / max(1, int((b[:, :, 3] > 128).sum()))


def stride_dur(arrs, bbs, scale, ppm, speed, lo=0.06, hi=0.14):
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


def anchors_for(cfg, arrs, bbs):
    n = len(arrs)
    mode = cfg["anchor"]
    if mode == "loop":
        ground = float(np.percentile([b[3] for b in bbs], 85))
        fm = [feet_mid(a, b, 0.06) for a, b in zip(arrs, bbs)]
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
    if mode == "water":
        rows = [body_bottom(a) for a in arrs]
        line = float(np.median([r for r in rows if r is not None]))
        cx = float(np.median([torso_core(a, b) for a, b in zip(arrs, bbs)]))
        return [(cx, line)] * n
    if mode == "lip":
        lp = cfg["lip_px"]
        if isinstance(lp, tuple):
            return [tuple(float(v) for v in lp)] * n
        return [(float(x), float(y) if y is not None else float(body_bottom(a))) for (x, y), a in zip(lp, arrs)]
    if mode == "sit":
        gi = [i for i in cfg.get("ground", range(n)) if i < n]
        ground = float(np.median([bbs[i][3] for i in gi]))
        cx = float(np.median([torso_core(arrs[i], bbs[i]) for i in gi]))
        return [(cx, ground)] * n
    gi = cfg.get("ground", [0])
    gi = range(n) if gi is None else [i for i in gi if i < n]
    ground = float(np.percentile([bbs[i][3] for i in gi], 85)) if cfg.get("ground", [0]) is None \
        else float(max(bbs[i][3] for i in gi))
    cx = feet_mid(arrs[gi[0]], bbs[gi[0]], 0.06)
    return [(cx, ground)] * n


PPU_CHECK = 48
SINK = 0.5


def body_bottom(a, minw=6, whole=False):
    m = a[:, :, 3] > 128
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    if not n:
        return None
    if whole:
        rows = np.nonzero(m.sum(axis=1) >= minw)[0]
        return float(rows.max() + 1) if len(rows) else None
    ar = ndimage.sum(m, lab, range(1, n + 1))
    rows = np.nonzero((lab == 1 + int(np.argmax(ar))).sum(axis=1) >= minw)[0]
    return float(rows.max() + 1) if len(rows) else None


def ground_snap(cfg, arrs, anchors, scale, ppm):
    n = len(arrs)
    if cfg["anchor"] in ("center", "water", "lip") or cfg.get("air"):
        return anchors, [None] * n
    aloft, lying = set(cfg.get("aloft", ())), set(cfg.get("lying", ()))
    out, was = [], []
    for i, (a, (ax, ay)) in enumerate(zip(arrs, anchors)):
        b = None if i in aloft else body_bottom(a, whole=cfg.get("bottom") == "all")
        if b is None:
            out.append((ax, ay))
            was.append(None)
            continue
        was.append(round((b - ay) * scale / ppm * PPU_CHECK, 1))
        out.append((ax, b - (SINK / PPU_CHECK * ppm / scale if i in lying else 0.0)))
    return out, was


def to_units(px, py, anchor, scale, ppm):
    ax, ay = anchor
    return [round(float((px - ax) * scale / ppm), 3), round(float((ay - py) * scale / ppm), 3)]


def tip_for(ang, band_rows, arrs, bbs, anchors, scale, ppm, cols=None):
    b0, b1 = band_rows
    per = []
    for a, b, an in zip(arrs, bbs, anchors):
        x0, y0, x1, y1 = b
        h = y1 - y0
        m = a[:, :, 3] > 60
        m[:int(y0 + b0 * h)] = False
        m[int(y0 + b1 * h):] = False
        if cols:
            m[:, :int(x0 + cols[0] * (x1 - x0))] = False
            m[:, int(x0 + cols[1] * (x1 - x0)):] = False
        ys, xs = np.nonzero(m)
        if not len(xs):
            per.append(None)
            continue
        th = np.radians(ang)
        proj = xs * np.cos(th) - ys * np.sin(th)
        k = int(np.argmax(proj))
        sel = proj >= proj[k] - 4
        px = float(xs[k]) if ang == 0 else float(np.median(xs[sel]))
        per.append(to_units(px, float(np.median(ys[sel])), an, scale, ppm))
    pts = [p for p in per if p]
    if not pts:
        return None
    return [p or pts[0] for p in per]


def single_of(per, cfg, frames_key="muzzle_frames"):
    if "fire" in cfg:
        return per[cfg["fire"]]
    idx = cfg.get(frames_key) or range(len(per))
    return [round(float(v), 3) for v in np.median(np.array([per[i] for i in idx]), axis=0)]


def jets_for(arrs, bbs, anchors, scale, ppm):
    out = []
    for a, b, an in zip(arrs, bbs, anchors):
        _lab, L, C, _h = lch(a)
        L_ = lenses(a)
        grey = (a[:, :, 3] > 128) & (C < 0.05) & (L > 0.28) & (L < 0.85)
        if L_:
            crown = L_["gy"] - head_top(a, L_)
            grey[:, max(0, int(L_["gx"] - 1.5 * crown)):] = False
        grey = ndimage.binary_closing(grey, structure=np.ones((7, 7)))
        lab, n = ndimage.label(grey)
        if not n:
            out.append(None)
            continue
        ar = ndimage.sum(grey, lab, range(1, n + 1))
        k = 1 + int(np.argmax(ar))
        sy, sx = ndimage.find_objects(lab)[k - 1]
        cm = lab == k
        pts = []
        for f in (0.27, 0.73):
            x = int(sx.start + f * (sx.stop - sx.start))
            col = np.nonzero(cm[:, max(0, x - 3):x + 4].any(axis=1))[0]
            pts.append(to_units(x, float(col.max()) if len(col) else sy.stop, an, scale, ppm))
        out.append(pts)
    return out


def outline(img, anchor, px):
    if px <= 0:
        return img, anchor
    a = np.asarray(img)
    H, W = a.shape[:2]
    big = np.zeros((H + 2 * px, W + 2 * px, 4), np.uint8)
    big[px:px + H, px:px + W] = a
    yy, xx = np.mgrid[-px:px + 1, -px:px + 1]
    grown = ndimage.binary_dilation(big[:, :, 3] > 40, structure=(xx * xx + yy * yy) <= px * px + 0.5)
    ring = np.zeros_like(big)
    ring[grown] = INK + (255,)
    base = Image.fromarray(ring)
    base.alpha_composite(Image.fromarray(big))
    return base, (anchor[0] + px, anchor[1] + px)


def process_kind(kind, log):
    height, ppm, ref_anim = KINDS[kind]
    keys = [k for k in ANIMS if k.split(".")[0] == kind and ANIMS[k].get("scale") != "alias"]
    data = {}
    for key in keys:
        path = os.path.join(SRC, key.replace(".", "_") + (f"_{VERSION[key]}" if key in VERSION else "") + ".gif")
        if not os.path.exists(path):
            log.append(f"MISSING {key}")
            continue
        frames = [erase(clean(f), ERASE.get(key, {}).get(i, ())) for i, f in enumerate(load(path))]
        arrs = [np.asarray(f) for f in frames]
        bbs = [bbox(a) for a in arrs]
        if not all(bbs):
            log.append(f"EMPTY FRAME in {key}")
            keep = [i for i, b in enumerate(bbs) if b]
            frames, arrs, bbs = [frames[i] for i in keep], [arrs[i] for i in keep], [bbs[i] for i in keep]
        data[key] = (frames, arrs, bbs)
    ref_key = f"{kind}.{ref_anim}"
    if ref_key not in data:
        return None
    _f, rarrs, rbbs = data[ref_key]
    ref_cfg = ANIMS[ref_key]
    ranch = anchors_for(ref_cfg, rarrs, rbbs)
    hs, lhs = [], []
    for a, an in zip(rarrs, ranch):
        L = lenses(a)
        if L:
            hs.append(an[1] - head_top(a, L))
            lhs.append(L["lh"])
    H_ref = float(np.median(hs))
    lh_ref = float(np.median(lhs))
    base = height * ppm / H_ref
    pl = []
    for a in rarrs:
        lab, keep, paint, _w = plates(a, lh_ref)
        if keep:
            pl.append(np.median(lch(a)[1][np.isin(lab, keep) & paint]))
    STEEL_REF_L[kind] = float(np.median(pl)) if pl else 0.58

    def frames_of(idx, n):
        return list(range(n)) if idx is None else [i for i in idx if i < n]

    a0 = rarrs[0]
    L0 = lenses(a0)
    T = {part: template(a0, L0, part) for part in PARTS}
    match_cache = {}

    def matches(key, idx, part):
        _f, arrs, _b = data[key]
        res = {}
        for i in frames_of(idx, len(arrs)):
            if (key, i, part) not in match_cache:
                L = lenses(arrs[i])
                match_cache[(key, i, part)] = tmatch(T[part], arrs[i], L, reach=REACH.get(part, 0.45)) \
                    if L else (-2.0, None)
            res[i] = match_cache[(key, i, part)]
        return res

    def area_px(key):
        return float(np.median([(a[:, :, 3] > 128).sum() for a in data[key][1]]))

    hs_ref, _n = size_of(list(matches(ref_key, ref_cfg.get("head", ref_cfg.get("stand")), "head").values()))
    A_ref_u = area_px(ref_key) * (base / ppm) ** 2
    log.append(f"{kind}: reference {ref_key}: head-top height {H_ref:.0f} px -> {height} units (ppm {ppm}), its head "
               f"{hs_ref:.3f} x the anchor frame's, lens {lh_ref:.0f} px, plate paint L {STEEL_REF_L[kind]:.3f}")
    out = {}
    for key, (frames, arrs, bbs) in data.items():
        cfg = ANIMS[key]
        mode = cfg.get("scale", "head")
        hpart = cfg.get("head_part", "head")
        hm = matches(key, cfg.get("head", cfg.get("stand")), hpart) if mode != "alias" else {}
        hs, nh = size_of(list(hm.values()), cfg.get("head_ok"))
        if key == ref_key:
            scale, how = base, "reference: head-top height"
        elif mode == "as":
            scale, how = out[cfg["like"]]["scale"], f"as {cfg['like']} (drawn from its frame 0)"
        elif mode == "head":
            if hs:
                scale, how = base * hs_ref / hs, f"{hpart} {hs:.3f} x anchor ({nh} fr)"
            else:
                scale, how = base, "HEAD NOT FOUND: drawn as the reference"
        else:
            k = cfg.get("area_k", 1.0)
            scale, how = float(np.sqrt(A_ref_u * k * k / area_px(key)) * ppm), f"area x {k}"
        scale *= FUDGE.get(key, 1.0)
        anchors, snapped = ground_snap(cfg, arrs, anchors_for(cfg, arrs, bbs), scale, ppm)
        dur = cfg["dur"]
        if cfg.get("speed"):
            dur = stride_dur(arrs, bbs, scale, ppm, cfg["speed"]) or dur
        extra = {"loop": bool(cfg["loop"])}
        if "loop_from" in cfg:
            extra["loopFrom"] = cfg["loop_from"]
        if cfg["anchor"] == "center":
            extra["origin"] = "center"
        if cfg.get("air"):
            extra["air"] = True
        if "fire" in cfg:
            extra["fire"] = cfg["fire"]
        if "muzzle" in cfg:
            per = tip_for(cfg["muzzle"], cfg.get("muzzle_band", (0.15, 0.7)), arrs, bbs, anchors, scale, ppm,
                          cols=cfg.get("muzzle_cols"))
            if per:
                extra["muzzle"] = single_of(per, cfg)
                extra["muzzleF"] = per
        if "vent" in cfg:
            per = tip_for(cfg["vent"], cfg.get("vent_band", (0.4, 0.9)), arrs, bbs, anchors, scale, ppm)
            if per:
                extra["vent"] = [round(float(v), 3) for v in np.median(np.array(per), axis=0)]
                extra["ventF"] = per
        if cfg.get("jets"):
            per = jets_for(arrs, bbs, anchors, scale, ppm)
            good = [p for p in per if p]
            if good:
                per = [p or good[0] for p in per]
                extra["jet"] = [[round(float(v), 3) for v in np.median(np.array([p[j] for p in per]), axis=0)]
                                for j in range(2)]
                extra["jetF"] = per
        if "hand_px" in cfg:
            extra["hand"] = to_units(*cfg["hand_px"], anchors[cfg["fire"]], scale, ppm)
        stand = frames_of(cfg.get("stand", []), len(arrs))
        tm = matches(key, stand, "torso") if stand else {}
        hb = matches(key, stand, "head") if stand else {}
        per = [hb[i][1] / tm[i][1] for i in stand
               if hb[i][1] and tm[i][1] and hb[i][0] >= NCC_OK and tm[i][0] >= NCC_TORSO]
        S, nt = (float(np.median(per)), len(per)) if per else (None, 0)
        ts = float(np.median([tm[i][1] for i in stand if tm[i][1] and tm[i][0] >= NCC_TORSO] or [np.nan]))
        meas = [None] * len(arrs)
        for i in range(len(arrs)):
            L = lenses(arrs[i])
            if not L or (cfg["anchor"] == "center"):
                continue
            meas[i] = dict(top=(anchors[i][1] - head_top(arrs[i], L)) * scale / ppm,
                           eye=(anchors[i][1] - L["gy"]) * scale / ppm,
                           head=hm.get(i), torso=tm.get(i), gx=(L["gx"] - anchors[i][0]) * scale / ppm)
        out[key] = dict(frames=frames, arrs=arrs, bbs=bbs, scale=scale, anchors=anchors, dur=dur, extra=extra,
                        ppm=ppm, how=how, S=S, nS=nt, meas=meas, head=(hs, nh), torso=(ts, nt), snapped=snapped)
    for key, d in out.items():
        d["dS"] = (d["S"] - 1) if d["S"] else None
        ex = d["extra"]
        ncc = [m["head"][0] for m in d["meas"] if m and m.get("head")]
        log.append(f"{key:16s} scale {d['scale']:6.4f} ({d['how']}) dur {d['dur']:.3f}"
                   f"{'  build %.3f %+.1f%% (%d fr)' % (d['S'], 100 * d['dS'], d['nS']) if d['S'] else ''}"
                   f"{'  head ncc %.2f-%.2f' % (min(ncc), max(ncc)) if ncc else ''}"
                   f"{'  muzzle ' + str(ex['muzzle']) if 'muzzle' in ex else ''}"
                   f"{'  vent ' + str(ex['vent']) if 'vent' in ex else ''}"
                   f"{'  jet ' + str(ex['jet']) if 'jet' in ex else ''}"
                   f"{'  hand ' + str(ex['hand']) if 'hand' in ex else ''}")
        sn = d["snapped"]
        log.append(f"{'':16s} ground: " + ("in the air, as drawn" if all(v is None for v in sn) else
                   "drawn offset taken out (px at 48/unit) " + " ".join("air" if v is None else f"{v:+.1f}" for v in sn)))
    for key, cfg in ANIMS.items():
        if key.split(".")[0] == kind and cfg.get("scale") == "alias" and cfg["alias"] in out:
            out[key] = dict(out[cfg["alias"]], alias=cfg["alias"])
    return out


def cut_all(kind, packed, log, graded=True, gname=None):
    res = {}
    for key, d in packed.items():
        if d.get("alias"):
            continue
        srcs, steel, redf, left = [], [], [], []
        for f in d["frames"]:
            bb = bbox(np.asarray(f))
            if bb is None:
                srcs.append(f)
                continue
            im = f.crop(bb)
            im, s = retint(im, kind) if army_on("enemy", gname or key) else (im, 0.0)
            im, r = red_catch(im)
            steel.append(s)
            redf.append(r)
            left.append(red_left(im))
            full = Image.new("RGBA", f.size, (0, 0, 0, 0))
            full.paste(im, bb[:2])
            srcs.append(grade(full, "enemy", name=gname or key) if graded else full)
        imgs, anc = cut(srcs, d["scale"], lambda i, anchors=d["anchors"]: anchors[i])
        res[key] = (imgs, anc)
        med = float(np.median(steel)) if steel else 0
        bad = [i for i, s in enumerate(steel) if med > 0.01 and s < 0.6 * med]
        d["colour"] = (steel, redf, left)
        flag = ""
        if bad:
            flag += f"  STEEL DROPS on frames {bad}"
        if max(left or [0]) > 0.004:
            flag += f"  RED LEFT {['%.4f' % v for v in left]}"
        if max(redf or [0]) > 0.002:
            flag += f"  red caught {['%.4f' % v for v in redf]}"
        log.append(f"colour {key:16s} steel {['%.3f' % v for v in steel]}{flag}")
    for key, d in packed.items():
        if d.get("alias") and d["alias"] in res:
            res[key] = res[d["alias"]]
    return res


def cut_props(log):
    out = {}
    for key, (fn, units, sheet) in PROPS.items():
        p = os.path.join(SRC, fn)
        if not os.path.exists(p):
            log.append(f"MISSING {key} ({fn})")
            continue
        a = np.asarray(Image.open(p).convert("RGBA")).copy()
        a[a[:, :, 3] < 64] = 0
        im = clean(Image.fromarray(a), 400)
        bb = bbox(np.asarray(im))
        im = grade(im.crop(bb), "prop", name=key)
        s = units * PROP_PPM / max(im.size)
        sm = resize_rgba(im, s)
        out[key] = (sheet, [sm], [(sm.width / 2, sm.height / 2)])
        log.append(f"{key}: {sm.width} x {sm.height} px = {sm.width / PROP_PPM:.2f} x {sm.height / PROP_PPM:.2f} units"
                   f" (sheet {sheet}, origin centre)")
    return out


def fits(items):
    sh = Sheet("probe")
    rects = [(k, i, f) for k, frames, *_r in items for i, f in enumerate(frames)]
    pos, W, H = sh.layout(rects, 2048)
    if H > MAX_SHEET:
        pos, W, H = sh.layout(rects, MAX_SHEET)
    return W <= MAX_SHEET and H <= MAX_SHEET


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def mark(dr, x, y, col, r=5, w=2):
    dr.ellipse([x - r, y - r, x + r, y + r], outline=col, width=w)


def draw_points(dr, ex, i, cx, gy, P):
    for f, col in (("muzzleF", (255, 40, 40, 255)), ("ventF", (255, 150, 0, 255)), ("tubeF", (230, 0, 230, 255))):
        if f in ex:
            mx, my = ex[f][i]
            mark(dr, cx + mx * P, gy - my * P, col)
    if "jetF" in ex and ex["jetF"][i]:
        for jx, jy in ex["jetF"][i]:
            mark(dr, cx + jx * P, gy - jy * P, (0, 230, 255, 255))
    if "hand" in ex and i == ex.get("fire"):
        hx, hy = ex["hand"]
        mark(dr, cx + hx * P, gy - hy * P, (255, 220, 0, 255), 7, 3)


def packcheck(kind, cuts, packed):
    P = 120.0
    rows = []
    for key, (imgs, anc) in cuts.items():
        if key not in packed:
            continue
        s = P / packed[key]["ppm"]
        rows.append((key, [resize_rgba(im, s) for im in imgs], [(x * s, y * s) for x, y in anc], packed[key]["extra"]))
    cellw = int(max(max(im.width for im in r[1]) for r in rows)) + 30
    up = max(max(a[1] for a in r[2]) for r in rows) + 30
    down = max(max(im.height - a[1] for im, a in zip(r[1], r[2])) for r in rows) + 26
    rowh = int(up + down)
    sheet = Image.new("RGBA", (cellw * 8 + 220, rowh * len(rows)), (205, 186, 152, 255))
    d = ImageDraw.Draw(sheet)
    for ri, (key, imgs, anc, ex) in enumerate(rows):
        gy = ri * rowh + up
        d.line([(0, gy), (sheet.width, gy)], fill=(120, 80, 60, 255), width=1)
        d.text((6, ri * rowh + 6), key, fill=(40, 24, 40, 255), font=font(16))
        for i, (im, (ax, ay)) in enumerate(zip(imgs, anc)):
            cx = 220 + i * cellw + cellw // 2
            sheet.alpha_composite(im, (int(round(cx - ax)), int(round(gy - ay))))
            d.line([(cx, gy - 6), (cx, gy + 6)], fill=(20, 120, 220, 255), width=2)
            draw_points(d, ex, i, cx, gy, P)
            d.text((cx - cellw // 2 + 4, gy + 6), str(i), fill=(40, 24, 40, 255), font=font(13))
    os.makedirs(CHECK, exist_ok=True)
    sheet.convert("RGB").save(os.path.join(CHECK, f"{kind}.png"))


SHEET_BG = (214, 196, 160)


def _dashed(d, x0, x1, y, col, dash=10, gap=6, width=2):
    x = x0
    while x < x1:
        d.line([(x, y), (min(x + dash, x1), y)], fill=col, width=width)
        x += dash + gap


def grid(blocks, maxw, gap, bg):
    rows, cur, w = [], [], 0
    for b in blocks:
        if cur and w + b.width > maxw:
            rows.append(cur)
            cur, w = [], 0
        cur.append(b)
        w += b.width + gap
    rows.append(cur)
    H = sum(max(b.height for b in r) + gap for r in rows)
    sheet = Image.new("RGBA", (maxw, H), bg)
    y = 0
    for r in rows:
        x = 0
        for b in r:
            sheet.alpha_composite(b, (x, y))
            x += b.width + gap
        y += max(b.height for b in r) + gap
    return sheet


def scale_sheet(cuts_all, packed_all):
    P = 100.0
    LW = 330
    blocks = []
    for kind in KINDS:
        keys = [k for k in ANIMS if k.split(".")[0] == kind and k in cuts_all and not packed_all[k].get("alias")]
        if not keys:
            continue
        ref_key = f"{kind}.{KINDS[kind][2]}"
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
            cellw = int(max(im.width for im in sm)) + 16
            up = int(max(max(a[1] for a in an) + lift, (top_u or 0) * P) + 26)
            down = int(max(max(im.height - a[1] for im, a in zip(sm, an)) - lift, 0) + 22)
            W, H = LW + 8 * cellw, up + down
            blk = Image.new("RGBA", (W, H), SHEET_BG + (255,))
            dr = ImageDraw.Draw(blk)
            gy = up
            dr.line([(LW - 10, gy), (W, gy)], fill=(110, 70, 50, 255), width=2)
            if top_u:
                _dashed(dr, LW - 10, W, gy - top_u * P, (220, 40, 200, 255))
            for i, (im, (ax, ay)) in enumerate(zip(sm, an)):
                cx = LW + i * cellw + cellw // 2
                fy = gy - lift
                blk.alpha_composite(im, (int(round(cx - ax)), int(round(fy - ay))))
                if centre:
                    dr.line([(cx - 7, fy), (cx + 7, fy)], fill=(20, 110, 230, 255), width=2)
                    dr.line([(cx, fy - 7), (cx, fy + 7)], fill=(20, 110, 230, 255), width=2)
                else:
                    dr.line([(cx, gy - 6), (cx, gy + 6)], fill=(20, 110, 230, 255), width=2)
                m = d["meas"][i]
                if m:
                    ey = gy - m["eye"] * P
                    dr.line([(cx - cellw // 2 + 4, ey), (cx - cellw // 2 + 16, ey)], fill=(20, 150, 60, 255), width=3)
                    for part, yy, colr in (("head", gy - m["top"] * P - 16, (0, 120, 160, 255)),
                                           ("torso", ey + 4, (150, 70, 20, 255))):
                        c_s = m.get(part)
                        if c_s and c_s[1] is not None:
                            ok = c_s[0] >= (NCC_OK if part == "head" else NCC_TORSO)
                            dr.text((cx - cellw // 2 + 18, yy), f"{c_s[1]:.2f}" + ("" if ok else "?"),
                                    fill=colr if ok else (190, 30, 30, 255), font=font(11))
                dr.text((cx - cellw // 2 + 4, gy + 4), str(i), fill=(60, 40, 50, 255), font=font(13))
            ex = d["extra"]
            flags = ("loop" if ex.get("loop") else "once") + (f", loopFrom {ex['loopFrom']}" if "loopFrom" in ex else "") \
                + (", origin centre" if centre else "")
            if d["S"] is not None:
                bl = f"build {d['S']:.3f}  {100 * d['dS']:+.1f}% ({d['nS']} fr)" + \
                    ("  (anchor's loop)" if key == ref_key else "")
                col = (40, 120, 40, 255) if abs(d["dS"]) <= 0.05 else (190, 30, 30, 255)
            else:
                bl, col = "build: by eye (no standing frame)", (90, 80, 90, 255)
            y = 6
            for txt, c, fs in ((key, (30, 20, 40, 255), 19), (f"{len(sm)} frames, {flags}", (60, 50, 60, 255), 13),
                               (f"scale: {d['how']}", (60, 50, 60, 255), 13), (bl, col, 15)):
                dr.text((8, y), txt, fill=c, font=font(fs))
                y += fs + 6
            blocks.append(blk)
    body = grid(blocks, max(3600, max(b.width for b in blocks)), 6, (60, 52, 58, 255))
    head = 58
    sheet = Image.new("RGBA", (body.width, body.height + head), (60, 52, 58, 255))
    sheet.alpha_composite(body, (0, head))
    d = ImageDraw.Draw(sheet)
    d.text((10, 8), f"cast2 scale sheet: every animation at {P:.0f} px per unit. Brown: ground. Dashed magenta: the "
                    "kind's helmet top in its reference loop. Green tick: eye line. Blue cross: centre anchor (drawn "
                    "0.75 up). Per frame: head size (blue, over the helmet) and torso size (brown, under the eye line) "
                    "against the anchor frame; red '?' = a poor match, not used.", fill=(240, 232, 220, 255),
           font=font(18))
    d.text((10, 32), "build = head size / torso size on the frames where he stands in his ready hold (the anchor frame, "
                     "frame 0 of the reference loop, is 1.000); red = more than 5% off the anchor.",
           fill=(240, 232, 220, 255), font=font(18))
    sheet.convert("RGB").save(os.path.join(PREVIEW, "cast2_scale_sheet.png"))


def states_sheet(cuts_all, packed_all, props):
    P = 168.0
    blocks = []
    for key in [k for k in ANIMS if k in cuts_all]:
        imgs, anc, ppm = cuts_all[key]
        d = packed_all[key]
        s = P / ppm
        sm = [resize_rgba(im, s) for im in imgs]
        an = [(x * s, y * s) for x, y in anc]
        centre = d["extra"].get("origin") == "center"
        cellw = int(max(im.width for im in sm)) + 14
        up = int(max(a[1] for a in an) + 30)
        down = int(max(im.height - a[1] for im, a in zip(sm, an)) + 24)
        W, H = 8 * cellw + 20, up + down + 34
        blk = Image.new("RGBA", (W, H), (226, 214, 190, 255))
        dr = ImageDraw.Draw(blk)
        ex = d["extra"]
        info = [key + (f"  (= {d['alias']})" if d.get("alias") else ""), f"{len(sm)} fr",
                "loop" if ex.get("loop") else "once"]
        if "loopFrom" in ex:
            info.append(f"loopFrom {ex['loopFrom']}")
        if "fire" in ex:
            info.append(f"fire {ex['fire']}")
        if centre:
            info.append("origin centre")
        for f in ("muzzle", "vent", "jet", "hand"):
            if f in ex:
                info.append(f"{f} {ex[f]}")
        dr.text((10, 6), "   ".join(info), fill=(30, 20, 40, 255), font=font(18))
        for i, (im, (ax, ay)) in enumerate(zip(sm, an)):
            gy = 34 + up
            cx = 10 + i * cellw + cellw // 2
            if not centre:
                dr.line([(cx - cellw // 2 + 6, gy), (cx + cellw // 2 - 6, gy)], fill=(120, 80, 60, 255), width=2)
            blk.alpha_composite(im, (int(round(cx - ax)), int(round(gy - ay))))
            dr.line([(cx - 9, gy), (cx + 9, gy)], fill=(20, 110, 230, 255), width=2)
            dr.line([(cx, gy - 9), (cx, gy + 9)], fill=(20, 110, 230, 255), width=2)
            draw_points(dr, ex, i, cx, gy, P)
            dr.text((cx - cellw // 2 + 4, gy + 6), str(i), fill=(60, 40, 50, 255), font=font(14))
        blocks.append(blk)
    pb = Image.new("RGBA", (900, 200), (226, 214, 190, 255))
    dr = ImageDraw.Draw(pb)
    x = 20
    for key, (sheet, imgs, anc) in props.items():
        im = resize_rgba(imgs[0], P / PROP_PPM)
        pb.alpha_composite(im, (x, 100 - im.height // 2))
        cx, cy = x + anc[0][0] * P / PROP_PPM, 100 - im.height // 2 + anc[0][1] * P / PROP_PPM
        dr.line([(cx - 9, cy), (cx + 9, cy)], fill=(20, 110, 230, 255), width=2)
        dr.line([(cx, cy - 9), (cx, cy + 9)], fill=(20, 110, 230, 255), width=2)
        dr.text((x, 170), f"{key} (origin centre, sheet {sheet})", fill=(30, 20, 40, 255), font=font(15))
        x += max(im.width + 120, 400)
    blocks.append(pb)
    sheet = grid(blocks, max(3400, max(b.width for b in blocks)), 8, (50, 44, 52, 255))
    sheet.convert("RGB").save(os.path.join(PREVIEW, "cast2_states.png"))


MOCK = os.path.join(PREVIEW, "bg2_mock_A_844x390.png")
MOCK_CROP = (0, 0, 280, 390)
MOCK_GROUND = 312
MOCK_PPU = 55.7
OLD = [("rifleman", "rifleman.idle", 2), ("rusher", "rusher.idle", 2), ("shield", "shield.idle", 2),
       ("grenadier", "grenadier.idle", 2), ("para", "para.descend", 0), ("nest", "nest.fire", 0)]
NEW = [("bazooka", "bazooka.idle", 2), ("sniper", "sniper.aim", 2), ("flamer", "flamer.idle", 2),
       ("jetpack", "jetpack.hover", 2), ("heavy", "heavy.idle", 2)]


def old_frame(key, i):
    d = json.load(open(os.path.join(ROOT, "src", "data", "atlas", "enemies.json")))
    a = d["anims"][key]
    x, y, w, h, ox, oy = a["frames"][min(i, len(a["frames"]) - 1)]
    sh = Image.open(os.path.join(ATLAS_DIR, a["sheet"] + ".webp")).convert("RGBA")
    return sh.crop((x, y, x + w, y + h)), (ox, oy), a["ppm"]


def screen_outline(im, width):
    pad = int(np.ceil(width)) + 2
    a = np.zeros((im.height + 2 * pad, im.width + 2 * pad, 4), np.uint8)
    a[pad:pad + im.height, pad:pad + im.width] = np.asarray(im)
    dist = ndimage.distance_transform_edt(a[:, :, 3] < 128)
    out = Image.new("RGBA", (a.shape[1], a.shape[0]), (0, 0, 0, 0))
    ring = np.zeros_like(a)
    ring[:, :, :3] = INK
    ring[:, :, 3] = (np.clip(width + 0.5 - dist, 0, 1) * 255).astype(np.uint8)
    out.alpha_composite(Image.fromarray(ring))
    out.alpha_composite(Image.fromarray(a))
    return out, pad


def backdrop(width, height, gy, ppu):
    kf = Image.open(MOCK).convert("RGBA").crop(MOCK_CROP)
    s = ppu / MOCK_PPU
    piece = kf.resize((max(1, round(kf.width * s)), max(1, round(kf.height * s))), Image.LANCZOS)
    pair = Image.new("RGBA", (piece.width * 2, piece.height))
    pair.paste(piece, (0, 0))
    pair.paste(piece.transpose(Image.FLIP_LEFT_RIGHT), (piece.width, 0))
    out = Image.new("RGBA", (width, height), (40, 50, 40, 255))
    top = int(round(gy - MOCK_GROUND * s))
    x = 0
    while x < width:
        out.alpha_composite(pair, (x, top))
        x += pair.width
    return out


def lineup_phone(cuts_all):
    strips = []
    for ppu in (48, 56):
        items = []
        for kind, key, fr in OLD + NEW:
            if kind in KINDS:
                if key not in cuts_all:
                    continue
                imgs, anc, ppm = cuts_all[key]
                im, a = imgs[min(fr, len(imgs) - 1)], anc[min(fr, len(imgs) - 1)]
            else:
                im, a, ppm = old_frame(key, fr)
            s = ppu / ppm
            im = resize_rgba(im, s).transpose(Image.FLIP_LEFT_RIGHT)
            ax, ay = im.width - a[0] * s, a[1] * s
            lift = 2.2 * ppu if key in ("jetpack.hover", "para.descend") else 0
            items.append((kind, im, ax, ay, lift))
        W = 10 + sum(it[1].width + 22 for it in items)
        up = int(max(it[3] + it[4] for it in items) + 16)
        H = up + int(0.5 * ppu)
        strip = backdrop(W, H, up, ppu)
        sil = Image.new("RGBA", (W, H), (236, 232, 224, 255))
        x = 10
        for kind, im, ax, ay, lift in items:
            foot = up - lift
            if not lift:
                sh = Image.new("RGBA", strip.size, (0, 0, 0, 0))
                r = min(im.width * 0.42, ppu * 0.55)
                ImageDraw.Draw(sh).ellipse([x + ax - r, up - r * 0.18, x + ax + r, up + r * 0.18], fill=(30, 20, 50, 110))
                strip.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2)))
            o, pad = screen_outline(im, 1.5)
            strip.alpha_composite(o, (int(round(x + ax - ax)) - pad, int(round(foot - ay)) - pad))
            m = (np.asarray(im)[:, :, 3] > 128)
            blk = np.zeros((im.height, im.width, 4), np.uint8)
            blk[m] = (28, 24, 34, 255)
            sil.alpha_composite(Image.fromarray(blk), (int(round(x)), int(round(foot - ay))))
            ImageDraw.Draw(sil).text((x, H - 14), kind, fill=(90, 80, 90, 255), font=font(11))
            x += im.width + 22
        ImageDraw.Draw(strip).text((6, 4), f"{ppu} px per unit (true phone size, 1:1); first six: first wave, last five:"
                                   " CAST-2", fill=(250, 244, 230, 255), font=font(14), stroke_width=2,
                                   stroke_fill=(30, 26, 34, 255))
        strips += [strip, sil]
    W = max(s.width for s in strips)
    sheet = Image.new("RGBA", (W, sum(s.height + 4 for s in strips)), (30, 30, 36, 255))
    y = 0
    for s in strips:
        sheet.alpha_composite(s, (0, y))
        y += s.height + 4
    sheet.convert("RGB").save(os.path.join(PREVIEW, "cast2_lineup_phone.png"))


HOOD_DIR = os.path.join(SRC, "hood")
HOOD = {"sniper.idle": "sniper_idle", "sniper.aim": "sniper_aim", "sniper.fire": "sniper_fire",
        "sniper.hurt": "sniper_hurt", "sniper.death": "sniper_death", "sniper.bonk": "sniper_bonk",
        "sniper.tumble": "sniper_tumble"}
HOOD_CELL = 768
HOOD_GROUND = (244, 228, 201)
HOOD_ERASE = {"sniper.death": {1: [(296, 155, 378, 212), (328, 222, 378, 258)]}}
HOOD_TONE = ((109.2, 88.7, 76.9), (63.2, 57.8, 51.8))


def hood_key(E):
    E = E.astype(np.float32)
    mn = E.min(axis=2)
    pale = (mn > 212) & (E.max(axis=2) - mn < 60) & (E[:, :, 0] >= E[:, :, 2] - 4)
    m = ndimage.binary_opening(~pale, np.ones((3, 3)))
    filled = ndimage.binary_fill_holes(m)
    lab, n = ndimage.label(filled)
    if n:
        ar = ndimage.sum(filled, lab, range(1, n + 1))
        filled = np.isin(lab, 1 + np.nonzero(ar > 0.01 * ar.max())[0])
    return filled, filled & pale


def hood_frames(key, frames, log):
    path = os.path.join(HOOD_DIR, HOOD[key] + "_hood.png")
    if not os.path.exists(path):
        return None
    edA = Image.open(path).convert("RGBA")
    own = float((np.asarray(edA)[:, :, 3] < 128).mean()) > 0.3
    base = Image.new("RGBA", edA.size, HOOD_GROUND + (255,))
    base.alpha_composite(edA)
    ed = base.convert("RGB")
    thr = None
    if not own:
        Mall = hood_key(np.asarray(ed))[0]
        bga = np.asarray(edA)[:, :, 3][ndimage.binary_erosion(~Mall, iterations=4)]
        t = float(np.percentile(bga, 99.5)) + 8 if bga.size else 255.0
        thr = t if t < 235 else None
    out, shifts = [], []
    for i, f in enumerate(frames):
        o = np.asarray(f.convert("RGBA"))
        H, W = o.shape[:2]
        box = ((i % 4) * HOOD_CELL, (i // 4) * HOOD_CELL, (i % 4 + 1) * HOOD_CELL, (i // 4 + 1) * HOOD_CELL)
        E = np.asarray(ed.crop(box).resize((W, H), Image.LANCZOS))
        Eo = None
        if own:
            Eo = np.asarray(resize_rgba(edA.crop(box), W / HOOD_CELL))[:H, :W]
            Me = ndimage.binary_opening(Eo[:, :, 3] > 128, np.ones((3, 3)))
            holes = np.zeros_like(Me)
        else:
            Me, holes = hood_key(E)
            if thr is not None:
                Ac = np.asarray(edA.crop(box).getchannel("A").resize((W, H), Image.LANCZOS))
                Me = Me & ndimage.binary_opening(Ac > thr, np.ones((3, 3)))
            Me = Me & ~(ndimage.binary_dilation(~Me, iterations=2) & (E.min(axis=2) > 180))
        Mo = o[:, :, 3] > 128
        ys = np.nonzero(Mo.any(axis=1))[0]
        y0 = int(ys.min() + 0.45 * (ys.max() - ys.min()))
        A = Mo[y0:].astype(np.float32)
        best = (0, 0, -1.0)
        for dy in range(-10, 11):
            for dx in range(-10, 11):
                B = np.roll(np.roll(Me, dy, 0), dx, 1)[y0:].astype(np.float32)
                s = float((A * B).sum() / np.sqrt(A.sum() * B.sum() + 1e-6))
                if s > best[2]:
                    best = (dx, dy, s)
        dx, dy, s = best
        E, Me, holes = (np.roll(np.roll(v, dy, 0), dx, 1) for v in (E, Me, holes))
        if Eo is not None:
            Eo = np.roll(np.roll(Eo, dy, 0), dx, 1)
        shifts.append((dx, dy, round(s, 3)))
        L = lenses(o)
        if not L:
            L = lenses(np.dstack([E, (Me * 255).astype(np.uint8)]))
        yy, xx = np.mgrid[0:H, 0:W]
        if L:
            d2 = (xx - L["gx"]) ** 2 + (yy - L["gy"]) ** 2
            roi = d2 <= (6.5 * L["lh"]) ** 2
            core = d2 <= (2.8 * L["lh"]) ** 2
        else:
            roi, core = np.ones((H, W), bool), np.ones((H, W), bool)
        O = np.asarray(Image.alpha_composite(Image.new("RGBA", (W, H), HOOD_GROUND + (255,)),
                                             Image.fromarray(o)).convert("RGB")).astype(np.float32)
        diff = (np.abs(O - E.astype(np.float32)).max(axis=2) > 45) | (Mo != Me)
        diff = ndimage.binary_opening(diff, np.ones((3, 3)))
        R = ndimage.binary_dilation(diff & roi, iterations=6) & roi
        R = ndimage.binary_closing(R, np.ones((9, 9)))
        fig = Me & ~(holes & ~Mo & ~core)
        new = o.copy()
        if Eo is not None:
            new[R] = Eo[R]
        else:
            new[R, :3] = E[R]
            new[R, 3] = np.where(fig[R], 255, 0)
        out.append((new, R & (new[:, :, 3] > 200)))
    tone = ""
    if not own:
        px = np.concatenate([n[m][:, :3] for n, m in out]).astype(np.float32)
        mu, sd = px.mean(axis=0), px.std(axis=0) + 1e-3
        tmu, tsd = (np.array(v, np.float32) for v in HOOD_TONE)
        for n, m in out:
            n[m, :3] = np.clip((n[m][:, :3] - mu) * (tsd / sd) + tmu, 0, 255).astype(np.uint8)
        tone = f", tone {np.round(mu).astype(int).tolist()} -> {list(HOOD_TONE[0])}"
    log.append(f"{key:16s} hood: {os.path.relpath(path, ROOT)} ({'own alpha' if own else 'keyed off white'}"
               f"{f', alpha > {thr:.0f}' if thr else ''}{tone}) laid over the old frames (shift, fit) {shifts}")
    return [clean(Image.fromarray(n)) for n, _m in out]


def main():
    args = sys.argv[1:]
    audit = "--audit" in args
    log = []
    cuts_all, packed_all, sheets, anims = {}, {}, {}, {}
    props = cut_props(log)
    for kind in KINDS:
        packed = process_kind(kind, log)
        if not packed:
            continue
        for key, d in packed.items():
            if key in HOOD and not d.get("alias"):
                hf = hood_frames(key, d["frames"], log)
                if hf:
                    d["frames"] = [erase(f, HOOD_ERASE.get(key, {}).get(i, ())) for i, f in enumerate(hf)]
        cuts = cut_all(kind, packed, log, graded=True)
        packcheck(kind, cuts, packed)
        for key, (imgs, anc) in cuts.items():
            cuts_all[key] = (imgs, anc, packed[key]["ppm"])
            packed_all[key] = packed[key]
        if audit:
            continue
        items = []
        for key in [k for k in ANIMS if k in cuts and not packed[k].get("alias")]:
            imgs, anc = cuts[key]
            items.append((key, imgs, anc, packed[key]["ppm"], packed[key]["dur"], dict(packed[key]["extra"])))
        for key, (sheet, imgs, anc) in props.items():
            if sheet == kind:
                items.append((key, imgs, anc, PROP_PPM, 0.1, {"loop": False, "origin": "center"}))
        if not fits(items):
            raise SystemExit(f"{kind}: does not fit one {MAX_SHEET} px sheet; lower its ppm in KINDS")
        assert kind in OWN_SHEETS
        sh = Sheet(kind)
        for it in items:
            sh.add(*it)
        sheets[kind] = sh.pack(anims)
        for key, d in packed.items():
            if d.get("alias") and d["alias"] in anims:
                anims[key] = dict(anims[d["alias"]])
    if not audit and anims:
        order = {k: i for i, k in enumerate(list(ANIMS) + list(PROPS))}
        doc = {"sheets": sheets, "anims": {k: anims[k] for k in sorted(anims, key=lambda k: order[k])}}
        with open(JSON_OUT, "w") as f:
            json.dump(doc, f, separators=(",", ":"))
        log.append(f"cast2.json: sheets {sheets}")
    print("\n".join(log))
    if "--no-preview" not in args:
        os.makedirs(PREVIEW, exist_ok=True)
        scale_sheet(cuts_all, packed_all)
        if not audit:
            states_sheet(cuts_all, packed_all, props)
            lineup_phone(cuts_all)
        print("previews written to art-src/preview/")


L2_SRC = os.path.join(ROOT, "art-src", "l2", "cast")
L2_JSON = os.path.join(ROOT, "src", "data", "atlas", "l2", "cast.json")
L2_ATLAS = os.path.join(ATLAS_DIR, "l2")
L2_PREVIEW = os.path.join(ROOT, "art-src", "preview", "l2")
L2_CHECK = os.path.join(L2_SRC, "packcheck")
L2_SHEET_SRC = os.path.join(L2_SRC, "sheet", "lineup_v2b.png")
L2_KF = os.path.join(ROOT, "concept", "12-canyon-convoy-keyframe.png")
L2_PPM = 160
L2_KINDS = {"mortar": (1.15, 160, "idle")}
L2_ANIMS = {
    "mortar.idle": A(loop=True, dur=0.12, anchor="loop", drift=0, stand=ALL, bottom="all"),
    "mortar.load": A(loop=False, dur=0.1, anchor="fixed", ground=ALL, stand=[0, 1, 2, 3], head=[0, 1, 2, 3],
                     bottom="all"),
    "mortar.fire": A(loop=False, dur=0.09, anchor="fixed", ground=ALL, fire=1, stand=[6, 7], head=[4, 5, 6, 7],
                     bottom="all"),
    "mortar.hurt": A(loop=False, dur=0.06, anchor="fixed", ground=ALL, stand=[0, 6, 7], head=[0, 5, 6, 7],
                     bottom="all"),
    "mortar.death": A(loop=False, dur=0.1, anchor="fixed", ground=[0], stand=[0], head=[0], head_ok=0.7,
                      lying=[4, 5, 6, 7], bottom="all"),
    "mortar.bonk": A(loop=True, dur=0.11, anchor="fixed", ground=ALL, stand=[], head=ALL, bottom="all"),
    "mortar.tumble": A(loop=True, dur=0.05, anchor="center", head=[0], stand=[]),
}
L2_FUDGE = {"mortar.tumble": 41.0 / 53.5}
L2_VERSION = {"mortar.load": "v2"}
L2_MOUTH = (725, 307)
L2_SHEET_PPU = 267.0
L2_WALL = ("mortar.wall", (750, 900, 1195, 1069))
L2_STEP = ("mortar.step", (750, 900, 1195, 1007))
L2_SHELL = ("proj.mortar", "proj_mortar.png", 0.5)
L2_BONK_MOUTH = (0.506, 0.55)
L2_TRACK_MIN = 0.5
BK_TUMBLE = ("biker.rider.tumble", "biker_rider_tumble.gif", 0.05)
BK_SPAWN_HELMETS = {"rider": (0.44, 1.44), "gunner": (-0.58, 1.75)}
L2_ORDER = list(L2_ANIMS) + ["mortar.wall", "mortar.step", "proj.mortar", "pillbox.idle", "pillbox.fire",
                             "pillbox.hatch", "pillbox.open", "pillbox.wreck", "pillbox.wrecked", "biker.ride",
                             "biker.fire.fwd", "biker.fire.back", "biker.swerve", "biker.hurt", "biker.wobble",
                             "biker.crash", "biker.wreck", "biker.rider.tumble"]


def l2_resize_to(im, w, h):
    a = np.asarray(im).astype(np.float32) / 255.0
    a[:, :, :3] *= a[:, :, 3:4]
    down = w < im.width or h < im.height
    ch = [Image.fromarray(a[:, :, i]).resize((w, h), Image.LANCZOS if down else Image.BICUBIC) for i in range(4)]
    b = np.stack([np.asarray(c) for c in ch], axis=2)
    al = np.clip(b[:, :, 3:4], 0, 1)
    rgb = np.where(al > 1e-4, b[:, :, :3] / np.maximum(al, 1e-4), 0)
    return Image.fromarray((np.concatenate([np.clip(rgb, 0, 1), al], axis=2) * 255 + 0.5).astype(np.uint8))


def l2_warp(im, sx, sy, tx, ty, size):
    a = np.asarray(im).astype(np.float32) / 255.0
    a[:, :, :3] *= a[:, :, 3:4]
    coef = (1 / sx, 0, -tx / sx, 0, 1 / sy, -ty / sy)
    ch = [Image.fromarray(a[:, :, i]).transform(size, Image.AFFINE, coef, resample=Image.BICUBIC) for i in range(4)]
    b = np.stack([np.asarray(c) for c in ch], axis=2)
    al = np.clip(b[:, :, 3:4], 0, 1)
    rgb = np.where(al > 1e-4, b[:, :, :3] / np.maximum(al, 1e-4), 0)
    return np.concatenate([np.clip(rgb, 0, 1), al], axis=2)


def l2_mix(base, top, w):
    w = w[:, :, None]
    pa = base[:, :, :3] * base[:, :, 3:4] * (1 - w) + top[:, :, :3] * top[:, :, 3:4] * w
    al = base[:, :, 3:4] * (1 - w) + top[:, :, 3:4] * w
    rgb = np.where(al > 1e-4, pa / np.maximum(al, 1e-4), 0)
    return np.concatenate([rgb, al], axis=2)


def l2_img(f):
    return Image.fromarray((np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8))


def l2_sheet_cut(box):
    im = np.asarray(Image.open(L2_SHEET_SRC).convert("RGB")).astype(np.float32)
    bg = np.median(im[:200].reshape(-1, 3), axis=0)
    x0, y0, x1, y1 = box
    sub = im[y0:y1, x0:x1]
    m = np.sqrt(((sub - bg) ** 2).sum(2)) > 34
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    m = ndimage.binary_closing(m, np.ones((7, 7)))
    m = ndimage.binary_fill_holes(m)
    lab, n = ndimage.label(m)
    ar = ndimage.sum(m, lab, range(1, n + 1))
    m = np.isin(lab, 1 + np.nonzero(ar > 0.02 * ar.max())[0])
    soft = ndimage.gaussian_filter(ndimage.binary_dilation(m, iterations=1).astype(np.float32), 0.8)
    fig = Image.fromarray(np.dstack([sub, np.clip(soft * 255, 0, 255)]).astype(np.uint8))
    return fig.crop(bbox(np.asarray(fig)))


def l2_sheet_piece(spec, log):
    key, box = spec
    fig = l2_sheet_cut(box)
    im = resize_rgba(grade(fig, "prop", name=key), L2_PPM / L2_SHEET_PPU)
    a = np.asarray(im)
    tops = [np.nonzero(a[:, x, 3] > 128)[0].min() for x in range(int(0.1 * a.shape[1]), int(0.9 * a.shape[1]))]
    top = round((a.shape[0] - float(np.median(tops))) / L2_PPM, 3)
    size = [round(im.width / L2_PPM, 3), round(im.height / L2_PPM, 3)]
    log.append(f"{key}: cut from the model sheet ({fig.width} x {fig.height} px), at its own scale "
               f"{size[0]} x {size[1]} units, top {top}; anchor bottom centre")
    return im, (im.width / 2, im.height), size, top


def l2_shell(log):
    key, fn, wu = L2_SHELL
    a = np.asarray(Image.open(os.path.join(L2_SRC, fn)).convert("RGBA")).astype(np.float32)
    lum = 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]
    edges = np.hypot(ndimage.sobel(lum, 0), ndimage.sobel(lum, 1)) > 90
    filled = ndimage.binary_fill_holes(ndimage.binary_closing(edges, np.ones((5, 5))))
    lab, _n = ndimage.label(filled)
    body = lab == lab[a.shape[0] // 2, a.shape[1] // 2]
    yy, xx = np.mgrid[-6:7, -6:7]
    disk = xx * xx + yy * yy <= 36
    body = ndimage.binary_dilation(ndimage.binary_opening(body, disk), iterations=1)
    al = ndimage.gaussian_filter(body.astype(np.float32), 0.8)
    rgba = np.dstack([a[:, :, :3], np.clip(al * 255, 0, 255)]).astype(np.uint8)
    im = Image.fromarray(rgba)
    im = im.crop(bbox(np.asarray(im)))
    im = grade(im, "prop", name=key)
    sm = resize_rgba(im, wu * L2_PPM / im.width)
    size = [round(sm.width / L2_PPM, 3), round(sm.height / L2_PPM, 3)]
    frames = [sm.rotate(-90 * i, resample=Image.BICUBIC, expand=True) for i in range(4)]
    log.append(f"{key}: {im.width} x {im.height} px drawn, at its own proportions {size[0]} x {size[1]} units; "
               "4 frames turned 0/90/180/270 clockwise, origin centre")
    return frames, [(f.width / 2, f.height / 2) for f in frames], size


PB_W, PB_H = 3.2, 1.5
PB_WORK = 320
PB_PAD_X, PB_PAD_TOP, PB_PAD_BOT = 0.8, 1.35, 0.15
PB_SIZE = (int((PB_W + 2 * PB_PAD_X) * PB_WORK), int((PB_H + PB_PAD_TOP + PB_PAD_BOT) * PB_WORK))
PB_G = PB_SIZE[1] - PB_PAD_BOT * PB_WORK
PB_L, PB_R, PB_T = PB_PAD_X * PB_WORK, (PB_PAD_X + PB_W) * PB_WORK, PB_G - PB_H * PB_WORK


def pb_features(a):
    m = a[:, :, 3] > 128
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    ar = ndimage.sum(m, lab, range(1, n + 1))
    big = lab == 1 + int(np.argmax(ar))
    rows = np.nonzero(big.sum(axis=1) >= 6)[0]
    B = float(rows.max() + 1)

    def side(y0, y1):
        cols = np.nonzero(big[int(y0):int(y1)].any(axis=0))[0]
        return float(cols.min()), float(cols.max() + 1)

    L, R = side(B - 40, B - 10)
    ys = []
    for x in range(int(L + 0.6 * (R - L)), int(L + 0.9 * (R - L))):
        col = np.nonzero(big[:, x])[0]
        if len(col):
            ys.append(col.min())
    T = float(np.median(ys))
    L, R = side(B - 0.25 * (B - T), B - 0.08 * (B - T))
    return L, R, B, T


def pb_register(im, feat=None):
    L, R, B, T = feat or pb_features(np.asarray(im))
    sx = (PB_R - PB_L) / (R - L)
    sy = (PB_G - PB_T) / (B - T)
    return l2_warp(im, sx, sy, PB_L - L * sx, PB_G - B * sy, PB_SIZE), (sx, sy)


PB_SLIT = (1.606, 0.84, 2.856, 1.10)
PB_FIRE_ROI = (1.58, 0.81, 3.60, 1.14)
PB_GUN_ROWS = (0.86, 1.06)
PB_ROOF_CUT = 1.275
PB_ARMS = (0.64, 0.975, 1.95, 1.275)
PB_FEATHER = 3.0
PB_LOOPS = {
    "pillbox.fire": ("pillbox_fire.gif", "slit", True, 0.06),
    "pillbox.hatch": ("pillbox_hatch.gif", "top", False, 0.1),
    "pillbox.open": ("pillbox_open.gif", "top", True, 0.12),
    "pillbox.wreck": ("pillbox_wreck.gif", "whole", False, 0.1),
}
PB_FIRE_FRAMES = [1, 3, 5, 7]


def pb_px(ux, uy):
    return PB_L + ux * PB_WORK, PB_G - uy * PB_WORK


def pb_box_mask(box, feather=PB_FEATHER):
    x0, y0 = pb_px(box[0], box[3])
    x1, y1 = pb_px(box[2], box[1])
    m = np.zeros((PB_SIZE[1], PB_SIZE[0]), np.float32)
    m[int(round(y0)):int(round(y1)), int(round(x0)):int(round(x1))] = 1
    return np.clip(ndimage.gaussian_filter(m, feather), 0, 1) if feather else m


def l2_pillbox(log):
    loops = {k: load(os.path.join(L2_SRC, fn)) for k, (fn, *_r) in PB_LOOPS.items()}
    master, _k = pb_register(loops["pillbox.fire"][0])
    top = np.zeros((PB_SIZE[1], PB_SIZE[0]), np.float32)
    top[:int(round(pb_px(0, PB_ROOF_CUT)[1]))] = 1
    top = np.clip(ndimage.gaussian_filter(top, PB_FEATHER), 0, 1)
    w_top = np.maximum(top, pb_box_mask(PB_ARMS))
    w_slit = pb_box_mask(PB_FIRE_ROI)
    out = {"pillbox.idle": ([master], 0.1, False)}
    for key, (fn, how, loop, dur) in PB_LOOPS.items():
        fr = loops[key]
        if how == "whole":
            L, R, B, T = pb_features(np.asarray(fr[0]))
            sx, sy = (PB_R - PB_L) / (R - L), (PB_G - PB_T) / (B - T)
            seq = [master]
            for f in fr[1:]:
                b = body_bottom(np.asarray(f))
                seq.append(l2_warp(f, sx, sy, PB_L - L * sx, PB_G - b * sy, PB_SIZE))
        else:
            w = w_slit if how == "slit" else w_top
            seq = [l2_mix(master, pb_register(f)[0], w) for f in fr]
            if key == "pillbox.hatch":
                seq[0] = master
        out[key] = (seq, dur, loop)
    out["pillbox.wrecked"] = ([out["pillbox.wreck"][0][-1]], 0.1, False)
    cx = (PB_L + PB_R) / 2
    al = master[:, :, 3] > 0.5
    roof_row = int(round(PB_T + 0.02 * PB_WORK))
    rc = np.nonzero(al[roof_row])[0]
    deck = [round(float(rc.min() - cx) / PB_WORK, 3), round(float(rc.max() + 1 - cx) / PB_WORK, 3), PB_H]
    lid = np.nonzero(al[:int(PB_T) - 3].any(axis=0))[0]
    lid_x = (lid.min() + lid.max() + 1) / 2
    hatch = [round(float(lid_x - cx) / PB_WORK, 3), PB_H]
    hatch_w = round(float(lid.max() + 1 - lid.min()) / PB_WORK, 3)
    lid_h = round(float(PB_T - np.nonzero(al.any(axis=1))[0].min()) / PB_WORK, 3)
    sx0, sy0 = PB_SLIT[0] - PB_W / 2, PB_SLIT[1]
    sx1, sy1 = PB_SLIT[2] - PB_W / 2, PB_SLIT[3]
    slit = [round((sx0 + sx1) / 2, 3), round((sy0 + sy1) / 2, 3)]
    nums = dict(deck=[deck], hatch=hatch, hatchW=hatch_w, slit=slit,
                slitBox=[round(sx0, 3), round(sy0, 3), round(sx1, 3), round(sy1, 3)], lid=lid_h)
    log.append(f"pillbox: master pillbox_fire frame 0, base {PB_W} wide, roof {PB_H}; deck {deck}, hatch lid at x "
               f"{hatch[0]} ({hatch_w} wide, standing {lid_h} proud of the roof when shut), slit {slit}")
    return out, nums


BK_LEN, BK_HEAD = 3.1, 1.7
BK_BAND = 0.40
BK_LOOPS = {
    "biker.ride": ("biker_ride_v3.gif", True, 0.07, {}),
    "biker.fire.fwd": ("biker_fire_fwd_v3b.gif", True, 0.07, dict(fire=1, fireFrames=[1, 3, 5], track=(619, 210))),
    "biker.fire.back": ("biker_fire_back_v3.gif", True, 0.07, dict(fire=1, fireFrames=[1, 3, 5], back=(0.2, 0.4))),
    "biker.swerve": ("biker_swerve_v3.gif", False, 0.08, {}),
    "biker.hurt": ("biker_hurt_v3.gif", False, 0.06, {}),
    "biker.wobble": ("biker_wobble_v3.gif", True, 0.09, {}),
    "biker.crash": ("biker_crash_v3b.gif", False, 0.1, {}),
}


BK_WHEELS = [(300, 550, 135), (1085, 510, 152)]


def bk_rejoin(frames):
    arr = [np.asarray(f).copy() for f in frames]
    H, W = arr[0].shape[:2]
    strips = {}
    for k, a in enumerate(arr):
        rows = (a[:, :, 3] > 24).any(axis=1)
        if rows[0]:
            e = int(np.argmin(rows))
            strips[k] = a[:e].copy()
            a[:e] = 0
    extra = max([len(s) for s in strips.values()] + [0])
    out, joined = [], []
    for k, a in enumerate(arr):
        s = strips.get(k + 2)
        pad = np.zeros((extra, W, 4), np.uint8)
        if s is not None and (a[:, :, 3] > 24)[-1].any():
            pad[:len(s)] = s
            joined.append(k)
        out.append(Image.fromarray(np.concatenate([a, pad], axis=0)))
    return out, joined


def bk_wheelband(a, top=None):
    m = a[:, :, 3] > 128
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    ar = ndimage.sum(m, lab, range(1, n + 1))
    big = lab == 1 + int(np.argmax(ar))
    rows = np.nonzero(big.sum(axis=1) >= 6)[0]
    B = rows.max() + 1
    T = rows.min() if top is None else top
    y0 = int(B - BK_BAND * (B - T))
    cols = np.nonzero(big[y0:B].any(axis=0))[0]
    return float(cols.min()), float(cols.max() + 1), B


def bk_lens_groups(a):
    r, g, b, al = [a[:, :, i].astype(np.int32) for i in range(4)]
    m = (al > 200) & (g > 120) & (g - r > 22) & (g >= b - 12) & (b > 90)
    m = ndimage.binary_opening(m, structure=np.ones((3, 3)))
    lab, n = ndimage.label(m)
    if not n:
        return []
    ar = ndimage.sum(m, lab, range(1, n + 1))
    objs = ndimage.find_objects(lab)
    blobs = [(k, objs[k]) for k in range(n) if ar[k] >= 0.2 * ar.max()]
    groups = []
    for k, (sy, sx) in sorted(blobs, key=lambda t: t[1][0].start):
        cy, cx, h = (sy.start + sy.stop) / 2, (sx.start + sx.stop) / 2, sy.stop - sy.start
        for gr in groups:
            if abs(gr["cy"] - cy) < 0.8 * h and abs(gr["cx"] - cx) < 3 * h:
                gr["ks"].append(k + 1)
                break
        else:
            groups.append(dict(cy=cy, cx=cx, ks=[k + 1]))
    out = []
    for gr in groups:
        ys, xs = np.nonzero(np.isin(lab, gr["ks"]))
        out.append(dict(gx=float(xs.mean()), gy=float(ys.mean()), lh=float(ys.max() - ys.min() + 1),
                        top=int(ys.min()), bot=int(ys.max())))
    return sorted(out, key=lambda L: L["gy"])


def bk_head(a, L):
    ht = head_top(a, L)
    crown = L["gy"] - ht
    yrow = int(ht + 0.35 * crown)
    row = a[yrow, :, 3] > 128
    x = int(L["gx"] - 0.4 * crown)
    if not row[max(0, min(x, len(row) - 1))]:
        x = int(L["gx"])
    x0 = x
    while x0 > 0 and row[x0 - 1]:
        x0 -= 1
    x1 = x
    while x1 < len(row) - 1 and row[x1 + 1]:
        x1 += 1
    return (x0 + x1 + 1) / 2, float(ht), 1.15 * (x1 + 1 - x0)


BK_HEAD0 = ([0.13, 1.67], [-0.98, 1.67])
BK_HEAD_W = ((0.30, 0.56), (0.30, 0.56))
BK_HEAD_STEP = 0.5
BK_HEAD_Y = ((1.0, 2.0), (1.25, 1.95))
BK_HEAD_SAME = 0.2


def bk_heads(arrs, anchors, u):
    prev = [list(BK_HEAD0[0]) + [0.42], list(BK_HEAD0[1]) + [0.42]]
    tracks, carried = [[], []], [[], []]

    def d(c, p):
        return float(np.hypot(c[0] - p[0], c[1] - p[1]))

    for f, (a, an) in enumerate(zip(arrs, anchors)):
        cands = []
        for Lg in bk_lens_groups(a)[:3]:
            hx_, hy_, hw_ = bk_head(a, Lg)
            c = [round(float((hx_ - an[0]) * u), 3), round(float((an[1] - hy_) * u), 3), round(float(hw_ * u), 3)]
            if BK_HEAD_W[0][0] <= c[2] <= BK_HEAD_W[0][1] and not any(d(c, o) < BK_HEAD_SAME for o in cands):
                cands.append(c)
        best, cost = [None, None], 1e9
        opts = [None] + cands
        for c0 in opts:
            for c1 in opts:
                if c0 is not None and c0 is c1:
                    continue
                pick = [c0, c1]
                if any(c is not None and (d(c, prev[j]) > BK_HEAD_STEP or not BK_HEAD_Y[j][0] <= c[1] <= BK_HEAD_Y[j][1]
                                          or not BK_HEAD_W[j][0] <= c[2] <= BK_HEAD_W[j][1])
                       for j, c in enumerate(pick)):
                    continue
                if c0 is not None and c1 is not None and c0[0] <= c1[0]:
                    continue
                k = sum(d(c, prev[j]) if c is not None else BK_HEAD_STEP for j, c in enumerate(pick))
                if k < cost:
                    best, cost = pick, k
        for j in (0, 1):
            if best[j] is None:
                carried[j].append(f)
                tracks[j].append(list(prev[j]))
            else:
                prev[j] = best[j]
                tracks[j].append(best[j])
    return tracks, carried


def bk_track(arrs, p0, half=22, search=36, src=None):
    g0 = _grey(arrs[0] if src is None else src)
    x, y = int(p0[0]), int(p0[1])
    T = g0[y - half:y + half, x - half:x + half]
    T = T - T.mean()
    nT = np.sqrt((T * T).sum())
    pts = []
    for a in arrs:
        g = _grey(a)
        R_ = g[y - half - search:y + half + search, x - half - search:x + half + search]
        th, tw = T.shape
        num = fftconvolve(R_, T[::-1, ::-1], mode="valid")
        n = tw * th
        s1, s2 = _box(R_, th, tw), _box(R_ * R_, th, tw)
        ncc = num / (np.sqrt(np.maximum(s2 - s1 * s1 / n, 1e-6)) * nT)
        dy, dx = np.unravel_index(int(np.argmax(ncc)), ncc.shape)
        pts.append((x + dx - search, y + dy - search, float(ncc.max())))
    return pts


def l2_biker(log):
    out, nums = {}, {}
    for key, (fn, loop, dur, opt) in BK_LOOPS.items():
        frames = [clean(f) for f in load(os.path.join(L2_SRC, fn))]
        if opt.get("rejoin"):
            frames, joined = bk_rejoin(frames)
            log.append(f"{key}: feet rejoined from the strips at the top of frames {[k + 2 for k in joined]}")
        arrs = [np.asarray(f) for f in frames]
        x0, x1, B0 = bk_wheelband(arrs[0])
        scale = BK_LEN * L2_PPM / (x1 - x0)
        cx = (x0 + x1) / 2
        anchors, was = [], []
        for a in arrs:
            b = body_bottom(a)
            anchors.append((cx, b))
            was.append(round((b - B0) * scale / L2_PPM * PPU_CHECK, 1))
        u = scale / L2_PPM
        extra = {"loop": loop}
        if key != "biker.crash":
            (heads, heads2), carried = bk_heads(arrs, anchors, u)
            extra["head"] = [round(float(v), 3) for v in np.median(np.array(heads), axis=0)]
            extra["headF"] = heads
            extra["gunnerHead"] = [round(float(v), 3) for v in np.median(np.array(heads2), axis=0)]
            extra["gunnerHeadF"] = heads2
            if carried[0] or carried[1]:
                log.append(f"{key}: helmet not seen, last point kept: rider frames {carried[0]}, "
                           f"gunner frames {carried[1]}")
        if "fire" in opt:
            extra["fire"] = opt["fire"]
            extra["fireFrames"] = opt["fireFrames"]
        if "track" in opt:
            pts = bk_track(arrs, opt["track"])
            extra["muzzleF"] = [to_units(px, py, an, scale, L2_PPM) for (px, py, _c), an in zip(pts, anchors)]
            extra["muzzle"] = extra["muzzleF"][opt["fire"]]
            log.append(f"{key}: muzzle followed, ncc {min(c for *_p, c in pts):.2f}-{max(c for *_p, c in pts):.2f}")
        if "back" in opt:
            bbs = [bbox(a) for a in arrs]
            per = tip_for(180, opt["back"], arrs, bbs, anchors, scale, L2_PPM, cols=(0.0, 0.3))
            extra["muzzleF"] = per
            extra["muzzle"] = per[opt["fire"]]
        out[key] = dict(frames=frames, arrs=arrs, anchors=anchors, scale=scale, dur=dur, extra=extra, was=was,
                        length=(x1 - x0) * u)
        top = min(np.nonzero((a[:, :, 3] > 128).any(axis=1))[0].min() for a in arrs[:1])
        log.append(f"{key:16s} scale {scale:.4f} (length {(x1 - x0):.0f} px -> {BK_LEN}); drawing {(B0 - top) * u:.2f} "
                   f"tall; rider's head top {extra['head'][1] if 'head' in extra else '-'}; ground: drawn offset taken "
                   f"out (px at 48/unit) " + " ".join(f"{v:+.1f}" for v in was))
    d = out["biker.ride"]
    u = d["scale"] / L2_PPM
    an = d["anchors"][0]
    d["extra"]["wheels"] = [[round((hx - an[0]) * u, 3), round((an[1] - hy) * u, 3), round(r * u, 3)]
                            for hx, hy, r in BK_WHEELS]
    log.append(f"biker.ride wheels (rear axle, front): {d['extra']['wheels']}")
    return out, nums


def l2_rider_tumble(log, helmet_w):
    key, fn, _dur = BK_TUMBLE
    frames = [clean(f) for f in load(os.path.join(L2_SRC, fn))]
    arrs = [np.asarray(f) for f in frames]
    gs = bk_lens_groups(arrs[0])
    if not gs:
        raise SystemExit(f"{key}: no goggles in frame 0")
    _hx, _hy, hw = bk_head(arrs[0], gs[0])
    scale = helmet_w * L2_PPM / hw
    cs = np.array([ndimage.center_of_mass(a[:, :, 3] > 128) for a in arrs])
    cy, cx = cs.mean(axis=0)
    log.append(f"{key}: helmet {hw:.0f} px in frame 0 -> {helmet_w} units (scale {scale:.4f}); centre of turn "
               f"({cx:.0f}, {cy:.0f}) px, the frames' own centres within {np.abs(cs - cs.mean(axis=0)).max():.0f} px")
    return frames, [(float(cx), float(cy))] * len(frames), scale


def l2_spawn_points(bike, bike_an, ball, ball_an, starts, clear=0.03, step=0.02):
    pad = 4 * L2_PPM
    occ = np.zeros((bike.shape[0] + 2 * pad, bike.shape[1] + 2 * pad), bool)
    occ[pad:pad + bike.shape[0], pad:pad + bike.shape[1]] = bike
    bh, bw = ball.shape
    out = []
    for sx, sy in starts:
        y = sy
        while True:
            x0 = int(round(pad + bike_an[0] + sx * L2_PPM - ball_an[0]))
            y0 = int(round(pad + bike_an[1] - y * L2_PPM - ball_an[1]))
            if y0 < 0 or (occ[y0:y0 + bh, x0:x0 + bw] & ball).sum() <= clear * ball.sum():
                break
            y += step
        occ[y0:y0 + bh, x0:x0 + bw] |= ball
        out.append([round(float(sx), 3), round(float(y), 3)])
    return out


def l2_steel_ref(frames, kind):
    pl = []
    for a in frames:
        L_ = lenses(a)
        lab, keep, paint, _w = plates(a, L_["lh"] if L_ else None)
        if keep:
            pl.append(np.median(lch(a.astype(np.float64))[1][np.isin(lab, keep) & paint]))
    STEEL_REF_L[kind] = float(np.median(pl)) if pl else 0.58
    return STEEL_REF_L[kind]


def l2_colour(im, kind, role="enemy"):
    bb = bbox(np.asarray(im))
    if bb is None:
        return im, 0.0
    c = im.crop(bb)
    L_ = lenses(np.asarray(c))
    c, s = retint(c, kind, lh=L_["lh"] if L_ else None) if army_on(role, kind) else (c, 0.0)
    c, _r = red_catch(c)
    full = Image.new("RGBA", im.size, (0, 0, 0, 0))
    full.paste(c, bb[:2])
    return grade(full, role, name=kind), s


def l2_ground_rows(key, imgs, anc, ppm, whole=False, lift=0.0):
    out = []
    for im, (ax, ay) in zip(imgs, anc):
        b = body_bottom(np.asarray(im), minw=2, whole=whole)
        out.append(None if b is None else round((b - (ay - lift * ppm)) / ppm * PPU_CHECK, 2))
    return out


L2_LIFT = {}


def main_l2():
    global SRC, CHECK, KINDS, ANIMS, ERASE, VERSION, FUDGE
    SRC, CHECK, KINDS, ANIMS, ERASE, VERSION, FUDGE = L2_SRC, L2_CHECK, L2_KINDS, L2_ANIMS, {}, L2_VERSION, L2_FUDGE
    args = sys.argv[1:]
    log = []
    items = {}
    packed = process_kind("mortar", log)
    src0 = packed["mortar.fire"]["arrs"][0]
    for key, name in (("mortar.fire", "muzzle"), ("mortar.idle", "tube"), ("mortar.load", "tube")):
        d = packed[key]
        pts = bk_track(d["arrs"], L2_MOUTH, src=src0, search=100)
        per = [to_units(px, py, an, d["scale"], d["ppm"]) for (px, py, _c), an in zip(pts, d["anchors"])]
        d["extra"][name + "F"] = per
        d["extra"][name] = per[0] if name == "muzzle" else \
            [round(float(v), 3) for v in np.median(np.array(per), axis=0)]
        log.append(f"{key}: {name} (the tube's mouth) followed, ncc {min(c for *_p, c in pts):.2f}-"
                   f"{max(c for *_p, c in pts):.2f}: {d['extra'][name]}")
    d = packed["mortar.bonk"]
    an0, s = d["anchors"][0], d["scale"]
    p0 = (an0[0] + L2_BONK_MOUTH[0] * d["ppm"] / s, an0[1] - L2_BONK_MOUTH[1] * d["ppm"] / s)
    pts = bk_track(d["arrs"], p0, search=60, src=d["arrs"][0])
    per = [to_units(px, py, an, s, d["ppm"]) for (px, py, _c), an in zip(pts, d["anchors"])]
    weak = [i for i, (_x, _y, c) in enumerate(pts) if c < L2_TRACK_MIN]
    per = [per[0] if i in weak else p for i, p in enumerate(per)]
    d["extra"]["tubeF"] = per
    d["extra"]["tube"] = [round(float(v), 3) for v in np.median(np.array(per), axis=0)]
    log.append(f"mortar.bonk: tube (the dented mouth) placed in frame 0 and followed, ncc "
               f"{min(c for *_p, c in pts):.2f}-{max(c for *_p, c in pts):.2f}"
               + (f", frames {weak} kept frame 0's" if weak else "") + f": {d['extra']['tube']}")
    mcuts = cut_all("mortar", packed, log, graded=True, gname="mortar")
    packcheck("mortar", mcuts, packed)
    wim, wan, wsize, wtop = l2_sheet_piece(L2_WALL, log)
    sim, san, ssize, stop = l2_sheet_piece(L2_STEP, log)
    lift = stop
    for key in L2_ANIMS:
        imgs, anc = mcuts[key]
        extra = dict(packed[key]["extra"])
        if packed[key]["ppm"] != L2_PPM:
            raise SystemExit(f"{key}: ppm {packed[key]['ppm']}")
        if key != "mortar.tumble":
            anc = [(ax, ay + lift * L2_PPM) for ax, ay in anc]
            for n in ("tube", "muzzle"):
                if n in extra:
                    extra[n] = [extra[n][0], round(extra[n][1] + lift, 3)]
                if n + "F" in extra:
                    extra[n + "F"] = [[p[0], round(p[1] + lift, 3)] for p in extra[n + "F"]]
        items[key] = (imgs, anc, packed[key]["ppm"], packed[key]["dur"], extra, "l2/mortar")
        if key != "mortar.tumble":
            L2_LIFT[key] = lift
    log.append(f"mortar: kneels on the step, every grounded frame lifted {lift} (the step's top); the wall's top "
               f"{wtop}; idle tube mouth {items['mortar.idle'][4]['tube']}")
    items["mortar.wall"] = ([wim], [wan], L2_PPM, 0.1, {"loop": False, "size": wsize,
                                                        "deck": [[-wsize[0] / 2, wsize[0] / 2, wtop]]}, "l2/mortar")
    items["mortar.step"] = ([sim], [san], L2_PPM, 0.1, {"loop": False, "size": ssize,
                                                        "deck": [[-ssize[0] / 2, ssize[0] / 2, stop]]}, "l2/mortar")
    imgs, anc, shsize = l2_shell(log)
    items["proj.mortar"] = (imgs, anc, L2_PPM, 0.05, {"loop": True, "origin": "center", "size": shsize},
                            "l2/mortar")
    pb, pnums = l2_pillbox(log)
    l2_steel_ref([np.asarray(l2_img(f)) for f in pb["pillbox.open"][0]], "pillbox")
    cx = (PB_L + PB_R) / 2
    k = L2_PPM / PB_WORK
    pcheck, ppacked = {}, {}
    for key in ("pillbox.idle", "pillbox.fire", "pillbox.hatch", "pillbox.open", "pillbox.wreck", "pillbox.wrecked"):
        seq, dur, loop = pb[key]
        imgs, anc = [], []
        for f in seq:
            im, _s = l2_colour(l2_img(f), "pillbox")
            a = np.asarray(im)
            bb = bbox(a)
            b = body_bottom(a)
            imgs.append(resize_rgba(im.crop(bb), k))
            anc.append(((cx - bb[0]) * k, (b - bb[1]) * k))
        extra = {"loop": loop}
        if key in ("pillbox.idle", "pillbox.fire", "pillbox.hatch", "pillbox.open"):
            extra.update({"deck": pnums["deck"], "hatch": pnums["hatch"], "slit": pnums["slit"],
                          "size": [PB_W, PB_H]})
        if key == "pillbox.fire":
            arrs = [np.asarray(l2_img(f)) for f in seq]
            r0 = int(round(pb_px(0, PB_GUN_ROWS[1])[1]))
            r1 = int(round(pb_px(0, PB_GUN_ROWS[0])[1]))
            per = []
            for a in arrs:
                m = a[r0:r1, :, 3] > 60
                ys, xs = np.nonzero(m)
                kx = int(xs.max())
                per.append([round(float((kx - cx) / PB_WORK), 3),
                            round(float((PB_G - (r0 + np.median(ys[xs >= kx - 3]))) / PB_WORK), 3)])
            extra.update({"fire": PB_FIRE_FRAMES[0], "fireFrames": PB_FIRE_FRAMES, "muzzle": per[PB_FIRE_FRAMES[0]],
                          "muzzleF": per})
        if key in ("pillbox.wreck", "pillbox.wrecked"):
            w = imgs[-1]
            extra["size"] = [round(w.width / L2_PPM, 3), round(anc[-1][1] / L2_PPM, 3)]
        items[key] = (imgs, anc, L2_PPM, dur, extra, "l2/pillbox")
        pcheck[key] = (imgs, anc)
        ppacked[key] = {"ppm": L2_PPM, "extra": extra}
    packcheck("pillbox", pcheck, ppacked)
    log.append(f"pillbox: plate paint L {STEEL_REF_L['pillbox']:.3f}; slit box {pnums['slitBox']}")
    bk, _bn = l2_biker(log)
    l2_steel_ref(bk["biker.ride"]["arrs"], "biker")
    bcheck, bpacked = {}, {}
    for key, d in bk.items():
        srcs = [l2_colour(f, "biker")[0] for f in d["frames"]]
        imgs, anc = cut(srcs, d["scale"], lambda i, an=d["anchors"]: an[i])
        extra = d["extra"]
        extra["size"] = [round(d["length"], 3), round(max(a[1] for a in anc) / L2_PPM, 3)]
        items[key] = (imgs, anc, L2_PPM, d["dur"], extra, "l2/biker")
        bcheck[key] = (imgs, anc)
        bpacked[key] = {"ppm": L2_PPM, "extra": extra}
    imgs, anc = items["biker.crash"][0][-1:], items["biker.crash"][1][-1:]
    wa = np.asarray(imgs[0])
    ax, ay = anc[0]
    al = wa[:, :, 3] > 128
    colt = np.array([np.nonzero(al[:, x])[0].min() if al[:, x].any() else 10 ** 6 for x in range(wa.shape[1])])
    mid = colt[int(0.3 * len(colt)):int(0.7 * len(colt))]
    ytop = float(np.median(mid))
    ok = ndimage.binary_closing(np.abs(colt - ytop) <= 0.045 * L2_PPM, np.ones(int(0.12 * L2_PPM), bool))
    lab_, _n = ndimage.label(ok)
    mids = lab_[int(0.3 * len(colt)):int(0.7 * len(colt))]
    k_ = np.bincount(mids[mids > 0]).argmax() if (mids > 0).any() else 0
    flat = np.nonzero(lab_ == k_)[0] if k_ else np.nonzero(np.abs(colt - ytop) <= 0.045 * L2_PPM)[0]
    ytop = float(np.median(colt[flat]))
    deck = [round(float(flat.min() - ax) / L2_PPM, 3), round(float(flat.max() + 1 - ax) / L2_PPM, 3),
            round(float(ay - ytop) / L2_PPM, 3)]
    items["biker.wreck"] = (imgs, anc, L2_PPM, 0.1, {"loop": False, "deck": [deck],
                                                     "size": [round(wa.shape[1] / L2_PPM, 3), round(ay / L2_PPM, 3)]},
                            "l2/biker")
    bcheck["biker.wreck"] = (imgs, anc)
    bpacked["biker.wreck"] = {"ppm": L2_PPM, "extra": items["biker.wreck"][4]}
    key, _fn, tdur = BK_TUMBLE
    frames, tanc, tscale = l2_rider_tumble(log, items["biker.ride"][4]["head"][2])
    srcs = [l2_colour(f, "biker")[0] for f in frames]
    imgs, anc = cut(srcs, tscale, lambda i: tanc[i])
    tsize = [round(max(im.width for im in imgs) / L2_PPM, 3), round(max(im.height for im in imgs) / L2_PPM, 3)]
    items[key] = (imgs, anc, L2_PPM, tdur, {"loop": True, "origin": "center", "size": tsize}, "l2/biker")
    bcheck[key] = (imgs, anc)
    bpacked[key] = {"ppm": L2_PPM, "extra": items[key][4]}
    a0 = np.asarray(imgs[0])
    drop = (anc[0][1] - np.nonzero(a0[:, :, 3].max(axis=1) > 128)[0].min()) / L2_PPM
    starts = [(hx, hy - drop) for hx, hy in (BK_SPAWN_HELMETS["rider"], BK_SPAWN_HELMETS["gunner"])]
    cr = items["biker.crash"]
    spawn = l2_spawn_points(np.asarray(cr[0][2])[:, :, 3] > 128, cr[1][2], a0[:, :, 3] > 128, anc[0], starts)
    cr[4]["spawn"] = spawn
    cr[4]["spawnFrame"] = 2
    log.append(f"{key}: {tsize[0]} x {tsize[1]} units, centre origin; biker.crash spawn (frame 2, ball centres: "
               f"rider, gunner) {spawn}, lifted from their frame-1 places "
               f"{[[round(float(x), 3), round(float(y), 3)] for x, y in starts]}")
    packcheck("biker", bcheck, bpacked)
    log.append(f"biker.wreck: {wa.shape[1] / L2_PPM:.2f} x {ay / L2_PPM:.2f} units, deck {deck}")
    ground = {}
    for key, (imgs, anc, ppm, *_r) in items.items():
        if key in ("proj.mortar", "mortar.tumble", "biker.rider.tumble"):
            continue
        ground[key] = l2_ground_rows(key, imgs, anc, ppm, whole=key.startswith("mortar."),
                                     lift=L2_LIFT.get(key, 0.0) if key in L2_ANIMS else 0.0)
    sheets, anims = {}, {}
    for sheet in ("l2/mortar", "l2/pillbox", "l2/biker"):
        its = [(k, *items[k][:5]) for k in L2_ORDER if k in items and items[k][5] == sheet]
        if not fits(its):
            raise SystemExit(f"{sheet}: does not fit one {MAX_SHEET} px sheet")
        os.makedirs(L2_ATLAS, exist_ok=True)
        sh = Sheet(sheet)
        for it in its:
            sh.add(*it)
        sheets[sheet] = sh.pack(anims)
    for key in anims:
        if key.startswith("mortar.") and key in L2_ANIMS:
            anims[key]["wall"] = [0.0, 0.0]
            anims[key]["step"] = [0.0, 0.0]
            if key != "mortar.tumble":
                anims[key]["stand"] = lift
    os.makedirs(os.path.dirname(L2_JSON), exist_ok=True)
    doc = {"sheets": sheets, "anims": {k: anims[k] for k in L2_ORDER if k in anims}}
    with open(L2_JSON, "w") as f:
        json.dump(doc, f, separators=(",", ":"))
    log.append(f"l2/cast.json: sheets {sheets}")
    print("\n".join(log))
    print("ground (lowest body row against the ground line, px at 48/unit; mortar: the whole frame, his tube and bag "
          f"included, against his step's top {lift} above it):")
    for key, rows in ground.items():
        bad = [i for i, v in enumerate(rows) if v is not None and abs(v) > 1]
        print(f"  {key:16s} " + " ".join("-" if v is None else f"{v:+.1f}" for v in rows) +
              (f"   OFF > 1 px: {bad}" if bad else ""))
    if "--no-preview" not in args:
        l2_previews(items, ground)


L2_PPU = 48
L2_BG_JSON = os.path.join(ROOT, "src", "data", "l2", "bg.json")
L2_STAGE = {"2A": ("l2_wall", "l2_ground_quarry"), "2B": ("l2_wall", "l2_road")}
_STAGE_CACHE = {}
INK_SHADOW = (24, 16, 40)


def l2_atlas_frame(json_name, key, i=0):
    d = json.load(open(os.path.join(ROOT, "src", "data", "atlas", json_name)))
    a = d["anims"][key]
    x, y, w, h, ox, oy = a["frames"][min(i, len(a["frames"]) - 1)]
    sh = Image.open(os.path.join(ATLAS_DIR, a["sheet"] + ".webp")).convert("RGBA")
    return sh.crop((x, y, x + w, y + h)), (ox, oy), a["ppm"], a


def l2_swatch(w, h):
    kf = Image.open(L2_KF).convert("RGB")
    tiles = [kf.crop(b) for b in ((0, 640, 300, 1260), (1495, 640, 1640, 1260), (960, 640, 1130, 1260))]
    strip = Image.new("RGB", (sum(t.width for t in tiles), tiles[0].height))
    x = 0
    for t in tiles:
        strip.paste(t, (x, 0))
        x += t.width
    strip = strip.resize((max(1, round(strip.width * h / strip.height)), h), Image.LANCZOS)
    out = Image.new("RGBA", (w, h))
    x, flip = 0, False
    while x < w:
        out.paste(strip.transpose(Image.FLIP_LEFT_RIGHT) if flip else strip, (x, 0))
        x += strip.width
        flip = not flip
    return out


def l2_layer(name, ppu):
    if (name, ppu) not in _STAGE_CACHE:
        e = json.load(open(L2_BG_JSON))[name]
        im = Image.open(os.path.join(ROOT, "public", "assets", e["file"])).convert("RGBA")
        k = e["units"] * ppu / im.height
        _STAGE_CACHE[(name, ppu)] = (resize_rgba(im, k), e)
    return _STAGE_CACHE[(name, ppu)]


def l2_stage(w, h, gy, zone="2A", shift=0.0, ppu=L2_PPU):
    sky, _e = l2_layer("l2_sky", ppu)
    out = Image.new("RGBA", (w, h))
    out.paste(sky.resize((w, h), Image.BILINEAR), (0, 0))
    for name in L2_STAGE[zone]:
        im, e = l2_layer(name, ppu)
        bottom = gy - e["base"] * ppu
        x = -int(round(shift * e.get("parallax", 1.0) * ppu + 37 * ppu)) % im.width - im.width
        while x < w:
            l2_put(out, im, x, bottom - im.height)
            x += im.width
    return out


def l2_put(canvas, im, x, y):
    x, y = int(round(x)), int(round(y))
    l, t = max(0, -x), max(0, -y)
    r, b = min(im.width, canvas.width - x), min(im.height, canvas.height - y)
    if r > l and b > t:
        canvas.alpha_composite(im.crop((l, t, r, b)), (x + l, y + t))


def l2_draw(canvas, im, anchor, ppm, x, gy, ppu=L2_PPU, flip=False, outline=1.5, shadow=True):
    s = ppu / ppm
    sm = resize_rgba(im, s)
    ax, ay = anchor[0] * s, anchor[1] * s
    if flip:
        sm = sm.transpose(Image.FLIP_LEFT_RIGHT)
        ax = sm.width - ax
    if shadow:
        sw = sm.width * 0.42
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([x - sw, gy - 0.07 * ppu, x + sw, gy + 0.07 * ppu], fill=INK_SHADOW + (110,))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(0.05 * ppu)))
    if outline:
        sm, pad = screen_outline(sm, outline)
        ax, ay = ax + pad, ay + pad
    l2_put(canvas, sm, x - ax, gy - ay)


def l2_hero_frame():
    im, an, ppm, _a = l2_atlas_frame("hero.json", "hero.idle", 0)
    return im, an, ppm


FACES_LEFT = ("mortar", "pillbox")
ZONE_OF = {"mortar": "2A", "pillbox": "2A", "proj": "2A", "biker": "2B"}


def l2_mortar_at(canvas, items, key, i, x, gy, flip=True, wall=True, ppu=L2_PPU):
    for k, fi, sh in (("mortar.step", 0, True), (key, i, False), ("mortar.wall", 0, True)):
        if k == "mortar.wall" and not wall:
            continue
        it = items[k]
        l2_draw(canvas, it[0][fi], it[1][fi], it[2], x, gy, ppu=ppu, flip=flip, shadow=sh)


def l2_phone_sheet(items, backdrop="stage"):
    P = L2_PPU
    hero = l2_hero_frame()
    rows = []
    for key in L2_ORDER:
        if key not in items:
            continue
        imgs, anc, ppm = items[key][:3]
        cw = max(im.width for im in imgs) * P / ppm + 0.35 * P
        rows.append((key, imgs, anc, ppm, cw))
    X0 = 2.0 * P
    W = int(X0 + max(r[4] * len(r[1]) for r in rows) + 0.4 * P)
    RH, GY = int(3.1 * P), int(2.7 * P)
    sheet = Image.new("RGBA", (W, RH * len(rows)), (0, 0, 0, 255))
    for ri, (key, imgs, anc, ppm, cw) in enumerate(rows):
        kind = key.split(".")[0]
        band = l2_stage(W, RH, GY, ZONE_OF[kind], shift=7.0 * ri) if backdrop == "stage" else l2_swatch(W, RH)
        flip = kind in FACES_LEFT
        l2_draw(band, hero[0], hero[1], hero[2], 1.0 * P, GY)
        for i, (im, an) in enumerate(zip(imgs, anc)):
            x = X0 + cw * (i + 0.5)
            if items[key][4].get("origin") == "center":
                l2_draw(band, im, an, ppm, x, GY - 1.2 * P, shadow=False)
            elif key in L2_LIFT:
                l2_mortar_at(band, items, key, i, x, GY, flip=flip, wall=False)
            else:
                l2_draw(band, im, an, ppm, x, GY, flip=flip)
        d = ImageDraw.Draw(band)
        d.text((4, 3), key, fill=(255, 255, 255, 230), font=font(11))
        sheet.alpha_composite(band, (0, ri * RH))
    os.makedirs(L2_PREVIEW, exist_ok=True)
    fn = "cast_phone_48" + ("" if backdrop == "stage" else "_keyframe")
    sheet.convert("RGB").save(os.path.join(L2_PREVIEW, fn + ".png"))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).convert("RGB").save(
        os.path.join(L2_PREVIEW, fn + "_x2.png"))


def l2_ground_sheet(items, ground):
    P, Z = L2_PPU, 4
    keys = [k for k in L2_ORDER if k in ground]
    CW, CH = int(3.6 * P) * Z // 2, int(0.8 * P) * Z
    sheet = Image.new("RGBA", (220 + CW * 8, (CH + 22) * len(keys)), (40, 36, 48, 255))
    d = ImageDraw.Draw(sheet)
    for ri, key in enumerate(keys):
        imgs, anc, ppm = items[key][:3]
        y0 = ri * (CH + 22)
        d.text((6, y0 + 6), key, fill=(255, 255, 255, 255), font=font(14))
        lift = L2_LIFT.get(key, 0.0)
        for i, (im, an) in enumerate(zip(imgs, anc)):
            s_ = P / ppm
            sm = resize_rgba(im, s_)
            ax, ay = an[0] * s_, an[1] * s_
            cell = Image.new("RGBA", (CW // Z, CH // Z), (205, 190, 170, 255))
            gy = int((0.62 + lift) * P)
            if lift:
                st = items["mortar.step"]
                ss = resize_rgba(st[0][0], P / st[2])
                l2_put(cell, ss, CW // Z / 2 - st[1][0][0] * P / st[2], gy - st[1][0][1] * P / st[2])
            l2_put(cell, sm, CW // Z / 2 - ax, gy - ay)
            big = cell.resize((CW, CH), Image.NEAREST)
            dc = ImageDraw.Draw(big)
            ly = (gy - lift * P) * Z
            dc.line([(0, ly), (CW, ly)], fill=(230, 30, 30, 255), width=1)
            sheet.alpha_composite(big, (220 + i * CW, y0))
            v = ground[key][i]
            if v is not None:
                d.text((220 + i * CW + 4, y0 + CH + 3), f"{v:+.1f} px", font=font(13),
                       fill=(255, 90, 90, 255) if abs(v) > 1 else (200, 230, 200, 255))
            d.line([(220 + i * CW, y0), (220 + i * CW, y0 + CH)], fill=(40, 36, 48, 255), width=2)
    sheet.convert("RGB").save(os.path.join(L2_PREVIEW, "cast_ground_check.png"))


def l2_jeep(canvas, x, gy, ppu=L2_PPU):
    body, ban, bppm, ba = l2_atlas_frame("vehicles.json", "jeep.body", 0)
    wheel, wan, wppm, _wa = l2_atlas_frame("vehicles.json", "jeep.wheel", 0)
    l2_draw(canvas, body, ban, bppm, x, gy, ppu)
    for hx, hy, r in ba["wheels"]:
        w = resize_rgba(wheel, ppu / wppm * (r / 0.35))
        w, _pad = screen_outline(w, 1.5)
        l2_put(canvas, w, x + hx * ppu - w.width / 2, gy - hy * ppu - w.height / 2)


def l2_mocks(items):
    P, W, H = L2_PPU, 844, 390
    gy = int(0.8 * H)
    hero = l2_hero_frame()
    out = []
    c = l2_stage(W, H, gy, "2A", shift=3.0)
    l2_draw(c, *hero, 1.6 * P, gy)
    for ux, key, fi in ((7.0, "mortar.idle", 0), (11.2, "mortar.fire", 0), (15.4, "mortar.death", 7)):
        l2_mortar_at(c, items, key, fi, ux * P, gy)
    sh = items["proj.mortar"]
    l2_draw(c, sh[0][1], sh[1][1], sh[2], 9.4 * P, gy - 3.2 * P, shadow=False)
    out.append(("cast_mock_mortar_844x390.png", c))
    c = l2_stage(W, H, gy, "2A", shift=11.0)
    pb = items["pillbox.idle"]
    l2_draw(c, pb[0][0], pb[1][0], pb[2], 4.6 * P, gy, flip=True)
    l2_draw(c, *hero, (4.6 - 0.7) * P, gy - PB_H * P, shadow=False)
    po = items["pillbox.open"]
    l2_draw(c, po[0][3], po[1][3], po[2], 12.6 * P, gy, flip=True)
    l2_draw(c, *hero, (12.6 - 1.05) * P, gy - PB_H * P, shadow=False)
    out.append(("cast_mock_pillbox_844x390.png", c))
    c = l2_stage(W, H, gy, "2B", shift=20.0)
    l2_jeep(c, 3.0 * P, gy)
    bk = items["biker.ride"]
    l2_draw(c, bk[0][0], bk[1][0], bk[2], 8.7 * P, gy)
    bw = items["biker.wreck"]
    l2_draw(c, bw[0][0], bw[1][0], bw[2], 14.6 * P, gy)
    out.append(("cast_mock_biker_jeep_844x390.png", c))
    for fn, im in out:
        both = Image.new("RGB", (W * 2, H * 3 + 8), (20, 18, 24))
        both.paste(im.convert("RGB"), (0, 0))
        both.paste(im.resize((W * 2, H * 2), Image.NEAREST).convert("RGB"), (0, H + 8))
        both.save(os.path.join(L2_PREVIEW, fn))


def l2_ledge_mock(items):
    P, W, H = L2_PPU, 844, 390
    gy = int(0.8 * H)
    hero = l2_hero_frame()
    bench, be = l2_layer("l2_play_bench", P)
    low = min(be["deck"], key=lambda dk: dk[2])
    lip = 9.4
    bx = (lip - low[0]) * P
    mx = (lip + 0.95) * P
    my = gy - low[2] * P
    CW, CHt = int(4.0 * P), int(3.9 * P)
    sheet = Image.new("RGB", (W + 8 + CW * 2, H * 3 + 16), (20, 18, 24))
    for r, (key, fi, dt) in enumerate((("mortar.idle", 0, None), ("mortar.load", 3, None), ("mortar.fire", 1, 0.05))):
        c = l2_stage(W, H, gy, "2A", shift=20.0)
        l2_put(c, bench, bx - bench.width / 2, gy - be["base"] * P - bench.height)
        l2_draw(c, *hero, 3.2 * P, gy)
        l2_mortar_at(c, items, key, fi, mx, my)
        ex = items[key][4]
        if dt is not None:
            mz = ex["muzzle"]
            sh = items["proj.mortar"]
            l2_draw(c, sh[0][1], sh[1][1], sh[2], mx - (mz[0] + 2.4 * dt) * P, my - (mz[1] + 7.0 * dt) * P,
                    shadow=False, outline=1.0)
        crop = c.crop((int(mx - CW / 2), int(my - CHt + 0.5 * P), int(mx + CW / 2), int(my + 0.5 * P)))
        crop = crop.resize((CW * 2, CHt * 2), Image.NEAREST)
        if dt is not None:
            mz = ex["muzzleF"][fi]
            cx_, cy_ = (CW / 2 - mz[0] * P) * 2, (CHt - 0.5 * P - mz[1] * P) * 2
            ImageDraw.Draw(crop).ellipse([cx_ - 0.3 * P * 2, cy_ - 0.3 * P * 2, cx_ + 0.3 * P * 2, cy_ + 0.3 * P * 2],
                                         outline=(120, 240, 255, 255), width=2)
        d = ImageDraw.Draw(c)
        d.text((6, 4), f"{key} frame {fi}: on the bench's low step ({low[2]} above the road)",
               fill=(255, 255, 255, 230), font=font(11))
        sheet.paste(c.convert("RGB"), (0, r * (H + 8)))
        sheet.paste(crop.convert("RGB").crop((0, 0, CW * 2, H)), (W + 8, r * (H + 8)))
    sheet.save(os.path.join(L2_PREVIEW, "cast_mock_mortar_ledge_844x390.png"))


def l2_spawn_preview(items):
    P, W, H = L2_PPU, 520, 220
    gy = int(0.85 * H)
    cr, tb = items["biker.crash"], items["biker.rider.tumble"]
    c = l2_stage(W, H, gy, "2B", shift=24.0)
    l2_draw(c, cr[0][1], cr[1][1], cr[2], 2.6 * P, gy)
    l2_draw(c, cr[0][2], cr[1][2], cr[2], 7.6 * P, gy)
    for (sx, sy), fi in zip(cr[4]["spawn"], (0, 0)):
        l2_draw(c, tb[0][fi], tb[1][fi], tb[2], 7.6 * P + sx * P, gy - sy * P, shadow=False)
    d = ImageDraw.Draw(c)
    d.text((6, 4), "biker.crash 1 | 2 + spawned riders", fill=(255, 255, 255, 230), font=font(11))
    both = Image.new("RGB", (W * 2, H * 3 + 8), (20, 18, 24))
    both.paste(c.convert("RGB"), (0, 0))
    both.paste(c.resize((W * 2, H * 2), Image.NEAREST).convert("RGB"), (0, H + 8))
    both.save(os.path.join(L2_PREVIEW, "cast_biker_spawn.png"))


def l2_save_gif(frames, durs, path, scale=2):
    big = [f.resize((f.width * scale, f.height * scale), Image.NEAREST).convert("RGB") for f in frames]
    pal = [b.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for b in big]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=[int(round(d * 1000)) for d in durs], loop=0,
                disposal=1, optimize=False)


def l2_gifs(items):
    P = L2_PPU
    hero = l2_hero_frame()
    W, H = 420, 200
    gy = int(0.8 * H)
    seq = [("mortar.idle", i) for i in range(4)] + [("mortar.load", i) for i in range(8)] + \
          [("mortar.fire", i) for i in range(8)] + [("mortar.idle", i) for i in range(4, 8)]
    frames, durs, t_fire, t = [], [], None, 0.0
    fire = items["mortar.fire"]
    mz = fire[4]["muzzle"]
    shell = items["proj.mortar"]
    mx = 5.6 * P
    for key, i in seq:
        c = l2_stage(W, H, gy, "2A", shift=3.0)
        l2_draw(c, *hero, 1.2 * P, gy)
        dur = items[key][3]
        l2_mortar_at(c, items, key, i, mx, gy)
        if key == "mortar.fire" and i == fire[4]["fire"]:
            t_fire = t
        if t_fire is not None:
            dt = t - t_fire
            sx, sy = mx - mz[0] * P - 2.4 * dt * P, gy - mz[1] * P - (7.0 * dt - 0.5 * 16 * dt * dt) * P
            k = int(dt / 0.05) % 4
            if sy > -20:
                l2_draw(c, shell[0][k], shell[1][k], L2_PPM, sx, sy, shadow=False, outline=1.0)
        frames.append(c)
        durs.append(dur)
        t += dur
    l2_save_gif(frames, durs, os.path.join(L2_PREVIEW, "cast_mortar_load_fire.gif"))
    frames, durs = [], []
    seq = [("pillbox.idle", 0)] * 6 + [("pillbox.hatch", i) for i in range(8)] + \
          [("pillbox.open", i) for i in range(8)] * 2
    for key, i in seq:
        c = l2_stage(W, H, gy, "2A", shift=11.0)
        im, an, ppm, dur = items[key][0][i], items[key][1][i], items[key][2], items[key][3]
        l2_draw(c, im, an, ppm, 4.4 * P, gy, flip=True)
        l2_draw(c, *hero, (4.4 - 1.05) * P, gy - PB_H * P, shadow=False)
        frames.append(c)
        durs.append(dur)
    l2_save_gif(frames, durs, os.path.join(L2_PREVIEW, "cast_pillbox_hatch.gif"))
    frames, durs, x = [], [], 0.0
    for k in range(24):
        key, i = "biker.ride", k % 8
        im, an, ppm, dur = items[key][0][i], items[key][1][i], items[key][2], items[key][3]
        c = l2_stage(W, H, gy, "2B", shift=x)
        l2_draw(c, im, an, ppm, 4.4 * P, gy)
        frames.append(c)
        durs.append(dur)
        x += 9 * dur
    l2_save_gif(frames, durs, os.path.join(L2_PREVIEW, "cast_biker_ride.gif"))
    frames, durs, x, v, bx = [], [], 0.0, 9.0, 4.4 * P
    seq = [("biker.ride", i) for i in range(8)] + [("biker.wobble", i) for i in range(8)] + \
          [("biker.crash", i) for i in range(8)] + [("biker.wreck", 0)] * 10
    for key, i in seq:
        im, an, ppm, dur = items[key][0][i], items[key][1][i], items[key][2], items[key][3]
        c = l2_stage(W, H, gy, "2B", shift=x)
        l2_draw(c, im, an, ppm, bx, gy)
        frames.append(c)
        durs.append(dur)
        x += 9 * dur
        if key in ("biker.crash", "biker.wreck"):
            v = max(0.0, v - 14.0 * dur)
        bx -= (9.0 - v) * P * dur
    l2_save_gif(frames, durs, os.path.join(L2_PREVIEW, "cast_biker_crash.gif"))


def l2_truck(canvas, key, x, gy, ppu):
    body, ban, bppm, ba = l2_atlas_frame(os.path.join("l2", "vehicles.json"), key, 0)
    wheel, _wan, wppm, _wa = l2_atlas_frame(os.path.join("l2", "vehicles.json"), "truck.wheel", 0)
    for hx, hy, r in ba["wheels"]:
        w = resize_rgba(wheel, ppu / wppm * (2 * r / (wheel.width / wppm)))
        w, _pad = screen_outline(w, 1.5)
        l2_put(canvas, w, x + hx * ppu - w.width / 2, gy - hy * ppu - w.height / 2)
    l2_draw(canvas, body, ban, bppm, x, gy, ppu)


TK_PPU = 56


def l2_trike_proofs(items):
    P = TK_PPU
    hero = l2_hero_frame()
    bk, bw = items["biker.ride"], items["biker.wreck"]
    W, H = 1344, 392
    gy = int(0.87 * H)
    c = l2_swatch(W, H)
    l2_jeep(c, 3.2 * P, gy, ppu=P)
    l2_draw(c, *hero, 2.6 * P, gy - 1.05 * P, ppu=P, shadow=False)
    l2_draw(c, bk[0][0], bk[1][0], bk[2], 8.9 * P, gy, ppu=P)
    l2_truck(c, "truck.supply", 15.6 * P, gy, P)
    d = ImageDraw.Draw(c)
    s = bk[4]["size"]
    d.text((6, 4), f"jeep (level 1) | biker.ride frame 0: {s[0]:.2f} long, driver's helmet top "
                   f"{bk[4]['head'][1]:.2f} | truck.supply   (56 px per unit)", fill=(255, 255, 255, 235), font=font(12))
    both = Image.new("RGB", (W, H * 3 + 8), (20, 18, 24))
    both.paste(c.convert("RGB"), (0, 0))
    z = c.crop((int(2.9 * P), 0, int(2.9 * P) + W // 2, H)).resize((W, H * 2), Image.NEAREST)
    both.paste(z.convert("RGB"), (0, H + 8))
    both.save(os.path.join(L2_PREVIEW, "cast_trike_jeep_truck_56.png"))
    W, H = 640, 300
    gy = int(0.87 * H)
    c = l2_swatch(W, H)
    wx = 5.6 * P
    l2_draw(c, bw[0][0], bw[1][0], bw[2], wx, gy, ppu=P)
    x0, x1, dy = bw[4]["deck"][0]
    l2_draw(c, *hero, wx + 0.5 * (x0 + x1) * P, gy - dy * P, ppu=P, shadow=False)
    d = ImageDraw.Draw(c)
    d.line([(wx + x0 * P, gy - dy * P), (wx + x1 * P, gy - dy * P)], fill=(120, 240, 255, 200), width=1)
    d.text((6, 4), f"biker.wreck: deck {x0:+.2f}..{x1:+.2f} at {dy:.2f} (cyan); the heroine on it",
           fill=(255, 255, 255, 235), font=font(12))
    both = Image.new("RGB", (W * 2, H * 3 + 8), (20, 18, 24))
    both.paste(c.convert("RGB"), (0, 0))
    both.paste(c.resize((W * 2, H * 2), Image.NEAREST).convert("RGB"), (0, H + 8))
    both.save(os.path.join(L2_PREVIEW, "cast_trike_wreck_hero_56.png"))
    W, H = 520, 240
    gy = int(0.87 * H)
    seq = [("biker.ride", i) for i in range(8)] + [("biker.fire.fwd", i) for i in range(8)] + \
          [("biker.fire.back", i) for i in range(8)] + [("biker.wobble", i) for i in range(8)] + \
          [("biker.crash", i) for i in range(8)] + [("biker.wreck", 0)] * 12
    band = l2_swatch(W * 3, H)
    cr, tb = items["biker.crash"], items["biker.rider.tumble"]
    frames, durs, x, v, cam, bx, t, t_sp = [], [], 0.0, 9.0, 9.0, 5.4 * P, 0.0, None
    for key, i in seq:
        im, an, ppm, dur = items[key][0][i], items[key][1][i], items[key][2], items[key][3]
        off = int(x * P) % (band.width - W)
        c = band.crop((off, 0, off + W, H))
        l2_draw(c, im, an, ppm, bx, gy, ppu=P)
        ex = items[key][4]
        if i in ex.get("fireFrames", []):
            mx, my = ex["muzzleF"][i]
            ImageDraw.Draw(c).ellipse([bx + mx * P - 4, gy - my * P - 4, bx + mx * P + 4, gy - my * P + 4],
                                      fill=(255, 236, 150, 255))
        if key == "biker.crash" and i == cr[4]["spawnFrame"]:
            t_sp, sp_x, v_sp = t, bx, v
        if t_sp is not None:
            dt = t - t_sp
            for (sx, sy), vx, vy in zip(cr[4]["spawn"], (1.5, -2.0), (6.0, 5.0)):
                px, py = sp_x + (sx + (vx + v_sp) * dt) * P, sy + vy * dt - 8.0 * dt * dt
                if py > 0.3:
                    k = int(dt / tb[3]) % len(tb[0])
                    l2_draw(c, tb[0][k], tb[1][k], tb[2], px, gy - py * P, ppu=P, shadow=False)
        frames.append(c)
        durs.append(dur)
        t += dur
        x += cam * dur
        if key in ("biker.crash", "biker.wreck"):
            v = max(0.0, v - 14.0 * dur)
            cam = max(0.0, cam - 9.0 * dur)
        bx -= (cam - v) * P * dur
        if t_sp is not None:
            sp_x -= cam * P * dur
    l2_save_gif(frames, durs, os.path.join(L2_PREVIEW, "cast_trike_ride_fire_crash.gif"))


def l2_previews(items, ground):
    l2_trike_proofs(items)
    l2_phone_sheet(items, "stage")
    l2_phone_sheet(items, "keyframe")
    l2_ground_sheet(items, ground)
    l2_mocks(items)
    l2_ledge_mock(items)
    l2_spawn_preview(items)
    l2_gifs(items)
    print("previews written to art-src/preview/l2/ (cast_*)")


def pb_debug(frames, name):
    os.makedirs(L2_CHECK, exist_ok=True)
    W, H = PB_SIZE
    k = 0.5
    sheet = Image.new("RGBA", (int(W * k) * 2, int(H * k) * ((len(frames) + 1) // 2)), (225, 220, 210, 255))
    for i, f in enumerate(frames):
        im = l2_img(f).resize((int(W * k), int(H * k)), Image.LANCZOS)
        cell = Image.new("RGBA", im.size, (225, 220, 210, 255))
        d = ImageDraw.Draw(cell)
        for u10 in range(-10, 60):
            x = (PB_L + (u10 / 10) * PB_WORK) * k
            d.line([(x, 0), (x, cell.height)], fill=(180, 170, 160, 255) if u10 % 5 else (120, 110, 200, 255))
        for u10 in range(-2, 30):
            y = (PB_G - (u10 / 10) * PB_WORK) * k
            d.line([(0, y), (cell.width, y)], fill=(180, 170, 160, 255) if u10 % 5 else (120, 110, 200, 255))
        cell.alpha_composite(im)
        d = ImageDraw.Draw(cell)
        d.text((4, 4), f"{name} {i}", fill=(0, 0, 0, 255), font=font(14))
        sheet.alpha_composite(cell, ((i % 2) * cell.width, (i // 2) * cell.height))
    sheet.convert("RGB").save(os.path.join(L2_CHECK, f"debug_{name}.png"))


L3_SRC = os.path.join(ROOT, "art-src", "l3", "cast")
L3_JSON = os.path.join(ROOT, "src", "data", "atlas", "l3", "cast.json")
L3_ATLAS = os.path.join(ATLAS_DIR, "l3")
L3_PREVIEW = os.path.join(ROOT, "art-src", "preview", "l3")
L3_CHECK = os.path.join(L3_SRC, "packcheck")
L3_KF = os.path.join(ROOT, "concept", "13-storm-harbour-keyframe.png")
L3_PPM = 160
L3_PPU = 56
L3_KINDS = {"sapper": (1.45, 160, "idle"), "diver": (1.45, 160, "idle"), "welder": (1.9, 160, "idle")}
L3_ANIMS = {
    "sapper.idle": A(loop=True, dur=0.12, anchor="loop", drift=0, stand=ALL),
    "sapper.run": A(loop=True, dur=0.08, anchor="loop", drift=0.8, speed=2.6, stand=ALL),
    "sapper.plant": A(loop=False, dur=0.075, anchor="fixed", ground=ALL, fire=4, stand=[0], head=[0, 1, 2, 3, 4]),
    "sapper.flee": A(loop=True, dur=0.08, anchor="loop", drift=0.8, speed=3.0, stand=ALL),
    "sapper.hurt": A(loop=False, dur=0.06, anchor="fixed", ground=[0, 7], stand=[0, 6, 7], head=[0, 5, 6, 7]),
    "sapper.death": A(loop=False, dur=0.1, anchor="fixed", ground=[0], fire=1, stand=[0], head=[0, 1, 2],
                      lying=[5, 6, 7]),
    "sapper.bonk": A(loop=True, dur=0.1, anchor="fixed", ground=ALL, stand=[], head=ALL),
    "diver.idle": A(loop=True, dur=0.12, anchor="loop", drift=0, stand=ALL),
    "diver.walk": A(loop=True, dur=0.1, anchor="loop", drift=0.8, speed=1.2, stand=ALL),
    "diver.fire.deck": A(loop=False, dur=0.08, anchor="fixed", ground=ALL, fire=3, stand=[0], head=ALL,
                         muzzle=0, muzzle_band=(0.15, 0.6), muzzle_cols=(0.55, 1.0)),
    "diver.hurt": A(loop=False, dur=0.06, anchor="fixed", ground=[0, 7], stand=[0, 6, 7], head=[0, 5, 6, 7]),
    "diver.death": A(loop=False, dur=0.1, anchor="fixed", ground=[0], stand=[0], head=[0], lying=[5, 6, 7]),
    "diver.surface": A(loop=False, dur=0.08, anchor="water", stand=[], head=[5, 6, 7]),
    "diver.fire": A(loop=False, dur=0.08, anchor="water", fire=3, stand=[], head=ALL, muzzle=0,
                    muzzle_band=(0.35, 1.0), muzzle_cols=(0.55, 1.0)),
    "diver.sink": A(loop=False, dur=0.08, anchor="water", stand=[], head=[0, 1, 2]),
    "diver.bonk": A(loop=True, dur=0.1, anchor="water", stand=[], head=ALL, head_ok=0.6),
    "diver.climb": A(loop=False, dur=0.1, anchor="lip", lip_px=[(460, 402)] * 4 + [(170, None)] * 4, stand=[7],
                     head=[5, 6, 7]),
    "welder.idle": A(loop=True, dur=0.13, anchor="loop", drift=0, stand=ALL),
    "welder.walk": A(loop=True, dur=0.12, anchor="loop", drift=0.8, speed=0.9, stand=ALL),
    "welder.ground": A(loop=False, dur=0.1, anchor="fixed", ground=ALL, fire=2, stand=[0], head=[0, 1]),
    "welder.jab": A(loop=False, dur=0.1, anchor="fixed", ground=ALL, fire=3, stand=[0], head=ALL),
    "welder.hurt": A(loop=False, dur=0.06, anchor="fixed", ground=[0, 7], stand=[0, 6, 7], head=[0, 5, 6, 7]),
    "welder.death": A(loop=False, dur=0.1, anchor="fixed", ground=[0], stand=[0], head=[0], lying=[5, 6, 7]),
    "welder.bonk": A(loop=True, dur=0.08, anchor="fixed", ground=ALL, stand=[], head=ALL, head_ok=0.6),
}
L3_ERASE = {"sapper.death": {1: [(550, 550, 775, 825)]}}
L3_VERSION = {k: "v2" for k in ("sapper.idle", "sapper.run", "sapper.plant", "sapper.flee", "sapper.hurt",
                                "sapper.death", "sapper.bonk")}
L3_FUDGE = {}
L3_WATER = ("diver.surface", "diver.fire", "diver.sink", "diver.bonk")
L3_DRAFT = 0.12
L3_DROP_PX = {"sapper.plant": (3, (632, 790)), "sapper.death": (1, (658, 795))}
L3_TIP_PX = {"welder.ground": (640, 752)}
L3_AIM = ("diver.aim", "diver.fire", [0, 1, 2, 1], 0.12)
L3_TUMBLE_STILL = "tumble_still.png"
L3_PROJ_STILL = "proj_still.png"
L3_BOX_STILL = "box_still.png"
L3_SATCHEL = (0.5, 0.4)
L3_HARPOON = 1.3
L3_ORDER = (["sapper.idle", "sapper.run", "sapper.plant", "sapper.flee", "sapper.hurt", "sapper.death", "sapper.bonk",
             "sapper.tumble", "proj.satchel",
             "diver.idle", "diver.walk", "diver.surface", "diver.aim", "diver.fire", "diver.sink", "diver.climb",
             "diver.fire.deck", "diver.hurt", "diver.death", "diver.bonk", "diver.tumble", "proj.harpoon",
             "welder.idle", "welder.walk", "welder.ground", "welder.jab", "welder.hurt", "welder.death", "welder.bonk",
             "welder.tumble"])
L3_SHEET_OF = {"sapper": "l3/sapper", "diver": "l3/diver", "welder": "l3/welder", "proj.satchel": "l3/sapper",
               "proj.harpoon": "l3/diver"}


def l3_sheet(key):
    return L3_SHEET_OF.get(key, L3_SHEET_OF.get(key.split(".")[0]))


def l3_still_parts(fn, n):
    a = np.asarray(Image.open(os.path.join(L3_SRC, fn)).convert("RGBA")).copy()
    a[a[:, :, 3] < 64] = 0
    m = ndimage.binary_closing(a[:, :, 3] > 0, structure=np.ones((9, 9)))
    lab, k = ndimage.label(m)
    ar = ndimage.sum(m, lab, range(1, k + 1))
    big = [1 + int(i) for i in np.argsort(ar)[::-1][:n]]
    objs = ndimage.find_objects(lab)
    parts = []
    for j in big:
        sy, sx = objs[j - 1]
        sub = a[sy, sx].copy()
        sub[lab[sy, sx] != j] = 0
        parts.append((sx.start, Image.fromarray(sub)))
    return [p for _x, p in sorted(parts, key=lambda t: t[0])]


L3_VALVE = ("welder_idle.gif", 0, (309, 52), (255, 45, 365, 170))


def l3_rot_template(g, m, p, ang):
    gr = np.asarray(Image.fromarray(g.astype(np.float32)).rotate(-ang, resample=Image.BILINEAR, center=p), np.float64)
    mr = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).rotate(-ang, resample=Image.BILINEAR, center=p),
                    np.float64) > 127
    ys, xs = np.nonzero(mr)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return gr[y0:y1, x0:x1], mr[y0:y1, x0:x1].astype(np.float64), (p[0] - x0, p[1] - y0)


def l3_masked_ncc(I, T, M):
    n = M.sum()
    Tm = (T - (T * M).sum() / n) * M
    nT = np.sqrt((Tm * Tm).sum())
    num = fftconvolve(I, Tm[::-1, ::-1], mode="valid")
    s1 = fftconvolve(I, M[::-1, ::-1], mode="valid")
    s2 = fftconvolve(I * I, M[::-1, ::-1], mode="valid")
    return num / (np.sqrt(np.maximum(s2 - s1 * s1 / n, 1e-3)) * nT)


def l3_valve_track(arrs, R=260, dang=45, lam=0.001, ds=2):
    fn, fi, p0, (bx0, by0, bx1, by1) = L3_VALVE
    a0 = np.asarray(load(os.path.join(L3_SRC, fn))[fi])
    m0 = np.zeros(a0.shape[:2], bool)
    m0[by0:by1, bx0:bx1] = True
    m0 &= a0[:, :, 3] > 128
    gh, mh = _half(_grey(a0), ds), _half(m0.astype(np.float64), ds) > 0.5
    p = (p0[0] / ds, p0[1] / ds)
    temps = {ang: l3_rot_template(gh, mh, p, ang) for ang in range(-90, 135, 5)}
    out, prev = [], None
    for a in arrs:
        g = _half(_grey(a), ds)
        angs = range(-40, 115, 5) if prev is None else range(max(-90, prev[1] - dang), min(130, prev[1] + dang) + 1, 5)
        best = (-9.0, 0, None)
        for ang in angs:
            T, M, q = temps[ang]
            ncc = l3_masked_ncc(g, T, M)
            if prev is not None:
                yy, xx = np.mgrid[0:ncc.shape[0], 0:ncc.shape[1]]
                dist = np.hypot((xx + q[0]) * ds - prev[2][0], (yy + q[1]) * ds - prev[2][1])
                ncc = np.where(dist <= R, ncc - lam * dist, -9.0)
            k = int(np.argmax(ncc))
            dy, dx = np.unravel_index(k, ncc.shape)
            if ncc.flat[k] > best[0]:
                best = (float(ncc.flat[k]), ang, (float((dx + q[0]) * ds), float((dy + q[1]) * ds)))
        prev = best
        out.append(best[2])
    return out


def l3_head_top(a):
    L_ = lenses(a)
    if not L_:
        return None
    y = head_top(a, L_) + 1
    half = 1.2 * L_["lh"]
    lo, hi = int(L_["gx"] - 2 * half), int(L_["gx"] + half * 0.3)
    row = np.nonzero(a[y, lo:hi, 3] > 60)[0]
    x = lo + (row.min() + row.max()) / 2 if len(row) else L_["gx"]
    return float(x), float(y)


def l3_track(arrs, pts0, i0, half=26, search=60):
    out = dict(pts0)
    n = len(arrs)
    for i in range(n):
        if i in out:
            continue
        j = min(out, key=lambda k: abs(k - i))
        (x, y, _c), = bk_track([arrs[i]], out[j], half=half, search=search, src=arrs[j])
        out[i] = (x, y)
    return [out[i] for i in range(n)]


def l3_extend_draft(im, ay, draft_px):
    a = np.asarray(im).copy()
    H, W = a.shape[:2]
    line = int(round(ay))
    src_row = a[max(0, min(H - 1, line - 2))].astype(np.float32)
    out = np.zeros((max(H, line + draft_px), W, 4), np.uint8)
    out[:H] = a
    out[line:] = 0
    for k in range(line, line + draft_px):
        f = 1.0 - 0.25 * (k - line) / max(1, draft_px)
        r = src_row.copy()
        r[:, :3] *= 0.85
        r[:, 3] *= f
        out[k] = np.clip(r, 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def l3_rotations(img, n=8, cw=True):
    out = []
    for i in range(n):
        ang = -360.0 * i / n if cw else 360.0 * i / n
        r = img.rotate(ang, resample=Image.BICUBIC, expand=True)
        out.append(r)
    return out


def l3_rgba_premul_rotate(img, ang):
    a = np.asarray(img).astype(np.float32) / 255
    a[:, :, :3] *= a[:, :, 3:4]
    r = Image.fromarray((a * 255).astype(np.uint8)).rotate(ang, resample=Image.BICUBIC, expand=True)
    b = np.asarray(r).astype(np.float32) / 255
    al = b[:, :, 3:4]
    b[:, :, :3] = np.where(al > 1e-3, b[:, :, :3] / np.maximum(al, 1e-3), 0)
    return Image.fromarray(np.clip(b * 255 + 0.5, 0, 255).astype(np.uint8))


def l3_olive(lab, Lplus, hue, C):
    Ln = np.clip(lab[..., 0] + Lplus, 0, 0.95)
    Cn = C * np.clip(Ln / 0.4, 0.5, 1.4)
    h = np.radians(hue)
    return np.stack([Ln, Cn * np.cos(h), Cn * np.sin(h)], -1)


def l3_diver_suit(im):
    a = np.asarray(im).astype(np.float64)
    lab, L, C, _h = lch(a)
    m = (a[..., 3] > 0) & (L > 0.12) & (L < 0.62) & (C < 0.045)
    soft = ndimage.gaussian_filter(m.astype(np.float64), 0.7) * m
    out = lab + (l3_olive(lab, 0.04, 100.0, 0.05) - lab) * soft[..., None]
    return Image.fromarray(np.dstack([srgb(out), a[..., 3]]).astype(np.uint8))


def l3_face_cloth(im):
    a = np.asarray(im).astype(np.float64)
    L_ = lenses(a.astype(np.uint8))
    if not L_:
        return im
    lab, L, C, h = lch(a)
    op = a[..., 3] > 128
    cr = L_["gy"] - head_top(a.astype(np.uint8), L_)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    cx, cy = L_["gx"] - 0.25 * cr, L_["gy"] + 0.35 * cr
    ell = ((xx - cx) / (0.95 * cr)) ** 2 + ((yy - cy) / (0.75 * cr)) ** 2 < 1
    hd = h % 360
    dark = op & (L > 0.13) & (L < 0.42) & ell & (((hd > 15) & (hd < 95)) | (C < 0.02))
    dark = ndimage.binary_opening(dark, np.ones((3, 3)))
    soft = ndimage.gaussian_filter(dark.astype(np.float64), 1.0) * ndimage.binary_dilation(dark, iterations=2)
    out = lab + (l3_olive(lab, 0.08, 250.0, 0.015) - lab) * soft[..., None]
    return Image.fromarray(np.dstack([srgb(out), a[..., 3]]).astype(np.uint8))


L3_RECOLOUR = {"diver": l3_diver_suit, "sapper": l3_face_cloth}


def l3_colour(im, kind, role="enemy"):
    if kind in L3_RECOLOUR:
        im = L3_RECOLOUR[kind](im)
    return l2_colour(im, kind, role)


def main_l3():
    global SRC, CHECK, KINDS, ANIMS, ERASE, VERSION, FUDGE
    SRC, CHECK, KINDS, ANIMS, ERASE, VERSION, FUDGE = L3_SRC, L3_CHECK, L3_KINDS, L3_ANIMS, L3_ERASE, L3_VERSION, \
        L3_FUDGE
    args = sys.argv[1:]
    log = []
    items = {}
    packed_all = {}
    for kind in L3_KINDS:
        packed = process_kind(kind, log)
        if packed is None:
            log.append(f"{kind}: no reference loop yet")
            continue
        packed_all[kind] = packed
        for key, d in packed.items():
            ex = d["extra"]
            s, ppm = d["scale"], d["ppm"]
            if key in L3_DROP_PX:
                fi, px = L3_DROP_PX[key]
                ex["drop"] = to_units(*px, d["anchors"][fi], s, ppm)
            if kind == "welder":
                ht = {}
                for i, a in enumerate(d["arrs"]):
                    h = l3_head_top(a)
                    if h:
                        ht[i] = h
                bt = l3_valve_track(d["arrs"])
                ht = l3_track(d["arrs"], ht, 0) if ht else [None] * len(d["arrs"])
                ex["bottleF"] = [to_units(*p, an, s, ppm) for p, an in zip(bt, d["anchors"])]
                ex["headTopF"] = [to_units(*p, an, s, ppm) for p, an in zip(ht, d["anchors"])]
                ex["bottle"] = [round(float(v), 3) for v in np.median(np.array(ex["bottleF"]), axis=0)]
                ex["headTop"] = [round(float(v), 3) for v in np.median(np.array(ex["headTopF"]), axis=0)]
                if key == "welder.jab":
                    per = tip_for(0, (0.2, 0.8), d["arrs"], d["bbs"], d["anchors"], s, ppm, cols=(0.5, 1.0))
                    ex["tipF"], ex["tip"] = per, per[ex["fire"]]
                if key in L3_TIP_PX:
                    pts = l3_track(d["arrs"], {ex["fire"]: L3_TIP_PX[key]}, ex["fire"], half=18, search=40)
                    ex["tipF"] = [to_units(*p, an, s, ppm) for p, an in zip(pts, d["anchors"])]
                    pre = tip_for(0, (0.0, 0.85), d["arrs"], d["bbs"], d["anchors"], s, ppm, cols=(0.5, 1.0))
                    for i in range(ex["fire"]):
                        ex["tipF"][i] = pre[i]
                    ex["tip"] = ex["tipF"][ex["fire"]]
        for key, d in packed.items():
            if kind in L3_RECOLOUR:
                d["frames"] = [L3_RECOLOUR[kind](f) for f in d["frames"]]
        cuts = cut_all(kind, packed, log, graded=True, gname=kind)
        for key in packed:
            imgs, anc = cuts[key]
            extra = dict(packed[key]["extra"])
            if key in L3_WATER:
                dp = int(round(L3_DRAFT * L3_PPM))
                imgs = [l3_extend_draft(im, an[1], dp) for im, an in zip(imgs, anc)]
                extra["frameOrigin"] = ["waterline"] * len(imgs)
                extra["draft"] = L3_DRAFT
            items[key] = (imgs, anc, packed[key]["ppm"], packed[key]["dur"], extra, l3_sheet(key))
        packcheck(kind, {k: (items[k][0], items[k][1]) for k in packed}, packed)
    if "diver.fire" in items:
        key, frm, idx, dur = L3_AIM
        f = items[frm]
        items[key] = ([f[0][i] for i in idx], [f[1][i] for i in idx], f[2], dur,
                      {"loop": True, "frameOrigin": ["waterline"] * len(idx), "draft": L3_DRAFT}, f[5])
    if "diver.climb" in items:
        imgs, anc, ppm, dur, ex, sh = items["diver.climb"]
        a = np.asarray(imgs[-1])
        b = body_bottom(a, minw=2)
        bb = bbox(a)
        fm = feet_mid(a, bb, 0.06)
        ex["stand"] = [round(float((fm - anc[-1][0]) / ppm), 3), round(float((anc[-1][1] - b) / ppm), 3)]
        ex["lip"] = [0.0, 0.0]
    if "diver.fire" in items and "diver.idle" in items:
        tops = []
        for im, an in zip(*items["diver.fire"][:2]):
            al = np.asarray(im)[:, :, 3] > 128
            tops.append((an[1] - np.nonzero(al.any(axis=1))[0].min()) / L3_PPM)
        above = float(np.median(tops))
        wl = round(L3_KINDS["diver"][0] - above, 3)
        for k in ("diver.idle", "diver.hurt", "diver.death", "diver.walk", "diver.fire.deck", "diver.tumble"):
            if k in items:
                items[k][4]["waterline"] = wl
        log.append(f"diver: in the sea his head top stands {above:.3f} above the water line, so on his standing frames"
                   f" the sea line is {wl} above his ground point (written as `waterline` on them)")
    tp = os.path.join(L3_SRC, L3_TUMBLE_STILL)
    bp = os.path.join(L3_SRC, L3_BOX_STILL)
    if os.path.exists(tp) and os.path.exists(bp):
        balls = l3_still_parts(L3_TUMBLE_STILL, 3)[1:] + l3_still_parts(L3_BOX_STILL, 3)[2:]
        for kind, ball in zip(("diver", "welder", "sapper"), balls):
            if kind not in packed_all:
                continue
            ref = packed_all[kind][f"{kind}.idle"]
            a = np.asarray(ball)
            Lb = lenses(a)
            Lr = [lenses(x) for x in ref["arrs"]]
            lr = float(np.median([x["lh"] for x in Lr if x]))
            if Lb:
                s = ref["scale"] * lr / Lb["lh"]
                how = f"lens {Lb['lh']:.0f} px against the idle's {lr:.0f}"
            else:
                A_ref = float(np.median([(x[:, :, 3] > 128).sum() for x in ref["arrs"]]))
                s = ref["scale"] * np.sqrt(0.72 * A_ref / (a[:, :, 3] > 128).sum())
                how = "area x 0.72"
            col, _s = l3_colour(ball, kind)
            sm = resize_rgba(col.crop(bbox(np.asarray(col))), s)
            frames = [l3_rgba_premul_rotate(sm, -45.0 * i) for i in range(8)]
            imgs, anc = [], []
            for fr in frames:
                bb = bbox(np.asarray(fr))
                c = fr.crop(bb)
                imgs.append(c)
                anc.append((fr.width / 2 - bb[0], fr.height / 2 - bb[1]))
            size = [round(sm.width / L3_PPM, 3), round(sm.height / L3_PPM, 3)]
            items[f"{kind}.tumble"] = (imgs, anc, L3_PPM, 0.05, {"loop": True, "origin": "center", "size": size},
                                       l3_sheet(kind))
            log.append(f"{kind}.tumble: the curled ball ({how}) {size[0]} x {size[1]} units, turned 45 deg a frame")
    pp = os.path.join(L3_SRC, L3_PROJ_STILL)
    if os.path.exists(pp) and os.path.exists(bp):
        off, on = l3_still_parts(L3_BOX_STILL, 3)[:2]
        harp = l3_still_parts(L3_PROJ_STILL, 3)[2]
        l3_props(items, off, on, harp, log)
    ground = {}
    for key, (imgs, anc, ppm, *_r) in items.items():
        if key.endswith(".tumble") or key.startswith("proj.") or key == "diver.climb":
            continue
        if key in L3_WATER or key == "diver.aim":
            ground[key] = [l3_water_row(im, an, ppm) for im, an in zip(imgs, anc)]
        else:
            ground[key] = l2_ground_rows(key, imgs, anc, ppm)
    sheets, anims = {}, {}
    for sheet in ("l3/sapper", "l3/diver", "l3/welder"):
        its = [(k, *items[k][:5]) for k in L3_ORDER if k in items and items[k][5] == sheet]
        if not its:
            continue
        if not fits(its):
            raise SystemExit(f"{sheet}: does not fit one {MAX_SHEET} px sheet")
        os.makedirs(L3_ATLAS, exist_ok=True)
        sh = Sheet(sheet)
        for it in its:
            sh.add(*it)
        sheets[sheet] = sh.pack(anims)
    os.makedirs(os.path.dirname(L3_JSON), exist_ok=True)
    doc = {"sheets": sheets, "anims": {k: anims[k] for k in L3_ORDER if k in anims}}
    with open(L3_JSON, "w") as f:
        json.dump(doc, f, separators=(",", ":"))
    log.append(f"l3/cast.json: sheets {sheets}")
    print("\n".join(log))
    print("ground (lowest body row against the ground line, px at 48/unit; sea frames: the cut against the water line,"
          " px at 48/unit):")
    for key, rows in ground.items():
        bad = [i for i, v in enumerate(rows) if v is not None and abs(v) > 1]
        print(f"  {key:16s} " + " ".join("-" if v is None else f"{v:+.1f}" for v in rows) +
              (f"   OFF > 1 px: {bad}" if bad else ""))
    if "--no-preview" not in args:
        l3_previews(items, ground)


def l3_water_row(im, an, ppm):
    a = np.asarray(im)
    line = int(round(an[1]))
    top = a[:line]
    rows = np.nonzero((top[:, :, 3] > 128).sum(axis=1) >= 2)[0]
    if not len(rows):
        return None
    return round((rows.max() + 1 - an[1]) / ppm * PPU_CHECK, 2)


def l3_props(items, off, on, harp, log):
    sw, shh = L3_SATCHEL
    co, _ = l3_colour(off, "proj.satchel", "prop")
    cn, _ = l3_colour(on, "proj.satchel", "prop")
    co, cn = co.crop(bbox(np.asarray(co))), cn.crop(bbox(np.asarray(cn)))
    k = sw * L3_PPM / co.width
    so, sn = resize_rgba(co, k), resize_rgba(cn, sw * L3_PPM / cn.width)
    if sn.size != so.size:
        sn = l2_resize_to(sn, so.width, so.height)
    ao, an_ = np.asarray(so).astype(np.float32), np.asarray(sn).astype(np.float32)
    diff = (an_[:, :, :3].sum(2) - ao[:, :, :3].sum(2)) * (an_[:, :, 3] > 128)
    ys, xs = np.nonzero(diff > np.percentile(diff[diff > 0], 97)) if (diff > 0).any() else ([], [])
    lx, ly = (float(np.mean(xs)), float(np.mean(ys))) if len(xs) else (so.width / 2, 0.1 * so.height)
    ax, ay = so.width / 2, float(body_bottom(np.asarray(so), minw=2) or so.height)
    lamp = [round((lx - ax) / L3_PPM, 3), round((ay - ly) / L3_PPM, 3)]
    imgs, anc = [so, sn], [(ax, ay), (ax, ay)]
    for i in range(4):
        r = l3_rgba_premul_rotate(sn, -90.0 * i)
        bb = bbox(np.asarray(r))
        imgs.append(r.crop(bb))
        anc.append((r.width / 2 - bb[0], r.height / 2 - bb[1]))
    size = [round(so.width / L3_PPM, 3), round(so.height / L3_PPM, 3)]
    items["proj.satchel"] = (imgs, anc, L3_PPM, 0.06, {
        "loop": False, "size": size, "lamp": lamp, "lying": [0, 1], "flight": [2, 3, 4, 5],
        "frameOrigin": ["ground", "ground", "center", "center", "center", "center"]}, l3_sheet("proj.satchel"))
    log.append(f"proj.satchel: {size[0]} x {size[1]} units (asked 0.5 x 0.4: width set, height its own), lamp {lamp};"
               " frames 0 lamp off, 1 lamp on (lying, bottom middle), 2-5 flight (the lit one turned 90 deg a frame,"
               " centre)")
    ch, _ = l3_colour(harp, "proj.harpoon", "prop")
    ch = ch.crop(bbox(np.asarray(ch)))
    k = L3_HARPOON * L3_PPM / ch.width
    hf = resize_rgba(ch, k)
    a = np.asarray(hf)
    al = a[:, :, 3] > 128
    mids = [np.nonzero(al[:, x])[0].mean() for x in range(int(0.25 * a.shape[1]), int(0.75 * a.shape[1]))
            if al[:, x].any()]
    my = float(np.median(mids))
    thick = float(np.median([al[:, x].sum() for x in range(int(0.25 * a.shape[1]), int(0.75 * a.shape[1]))]))
    colw = al.sum(axis=0)
    hx = a.shape[1] - 1
    while hx > 0 and colw[hx] <= 1.25 * thick:
        hx -= 1
    while hx > 0 and colw[hx] > 1.25 * thick:
        hx -= 1
    face = hx + 1
    stuck = hf.crop((0, 0, face, hf.height))
    bb = bbox(np.asarray(stuck))
    stuck = stuck.crop(bb)
    sax, say = face - bb[0], my - bb[1]
    top = float(np.nonzero(al[:, int(0.5 * face)])[0].min())
    deck = [[round(-sax / L3_PPM, 3), 0.0, round((my - top) / L3_PPM, 3)]]
    items["proj.harpoon"] = ([hf, stuck], [(hf.width / 2, my), (sax, say)], L3_PPM, 0.1, {
        "loop": False, "size": [round(hf.width / L3_PPM, 3), round(hf.height / L3_PPM, 3)],
        "frameOrigin": ["center", "tip"], "stuck": 1, "deck": deck,
        "buried": round((hf.width - face) / L3_PPM, 3)}, l3_sheet("proj.harpoon"))
    log.append(f"proj.harpoon: {hf.width / L3_PPM:.2f} x {hf.height / L3_PPM:.2f} units; frame 0 flying (centre on the "
               f"shaft line), frame 1 stuck: the head ({(hf.width - face) / L3_PPM:.3f}) buried, anchored on the "
               f"wood's face on the shaft line, deck {deck}")


L3_SEA_DROP = 0.3
L3_STAND_H = 1.15
L3_RIM = (238, 228, 206)


def l3_night(w, h):
    kf = Image.open(L3_KF).convert("RGB")
    tiles = [kf.crop(b) for b in ((560, 980, 1300, 1400), (1650, 640, 2150, 930))]
    th = tiles[0].height
    tiles = [t.resize((round(t.width * th / t.height), th), Image.LANCZOS) for t in tiles]
    strip = Image.new("RGB", (sum(t.width for t in tiles), th))
    x = 0
    for t in tiles:
        strip.paste(t, (x, 0))
        x += t.width
    strip = strip.resize((max(1, round(strip.width * h / th)), h), Image.LANCZOS)
    out = Image.new("RGBA", (w, h))
    x, flip = 0, False
    while x < w:
        out.paste(strip.transpose(Image.FLIP_LEFT_RIGHT) if flip else strip, (x, 0))
        x += strip.width
        flip = not flip
    return out


def l3_rim(im, px=1.0, col=L3_RIM):
    pad = 3
    a = np.zeros((im.height + 2 * pad, im.width + 2 * pad, 4), np.uint8)
    a[pad:pad + im.height, pad:pad + im.width] = np.asarray(im.convert("RGBA"))
    dist = ndimage.distance_transform_edt(a[:, :, 3] < 128)
    ring = np.zeros_like(a)
    ring[:, :, :3] = col
    ring[:, :, 3] = (np.clip(px + 0.5 - dist, 0, 1) * 255).astype(np.uint8)
    out = Image.fromarray(ring)
    out.alpha_composite(Image.fromarray(a))
    return out, pad


def l3_draw(canvas, im, anchor, ppm, x, y, flip=False, rim=False, shadow=True, outline=1.5, ppu=L3_PPU, alpha=1.0):
    s = ppu / ppm
    sm = resize_rgba(im, s)
    ax, ay = anchor[0] * s, anchor[1] * s
    if flip:
        sm = sm.transpose(Image.FLIP_LEFT_RIGHT)
        ax = sm.width - ax
    if shadow:
        sw = sm.width * 0.42
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([x - sw, y - 0.07 * ppu, x + sw, y + 0.07 * ppu], fill=INK_SHADOW + (110,))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(0.05 * ppu)))
    if outline:
        sm, pad = screen_outline(sm, outline)
        ax, ay = ax + pad, ay + pad
    if rim:
        sm, pad = l3_rim(sm)
        ax, ay = ax + pad, ay + pad
    if alpha < 1:
        a = np.asarray(sm).copy()
        a[:, :, 3] = (a[:, :, 3] * alpha).astype(np.uint8)
        sm = Image.fromarray(a)
    l2_put(canvas, sm, x - ax, y - ay)


def l3_item(items, key, i, canvas, x, y, **kw):
    it = items[key]
    l3_draw(canvas, it[0][i], it[1][i], it[2], x, y, **kw)


def l3_hero(key="hero.idle", i=0):
    im, an, ppm, _a = l2_atlas_frame("hero.json", key, i)
    return im, an, ppm


def l3_sea(canvas, x0, x1, wy):
    lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([x0, wy, x1, canvas.height], fill=(13, 33, 36, 238))
    P = L3_PPU
    for k in range(1, 6):
        yy = wy + k * 0.22 * P
        d.line([(x0, yy), (x1, yy)], fill=(30, 58, 58, 200), width=1)
    d.line([(x0, wy), (x1, wy)], fill=(200, 216, 206, 230), width=2)
    canvas.alpha_composite(lay)


def l3_deck(canvas, x0, x1, gy, kind="wood", bottom=None, face=False):
    P = L3_PPU
    bottom = canvas.height if bottom is None else bottom
    lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if kind == "wood":
        d.rectangle([x0, gy, x1, bottom], fill=(86, 58, 40, 255))
        for k in range(1, 12):
            d.line([(x0, gy + k * 0.18 * P), (x1, gy + k * 0.18 * P)], fill=(56, 36, 26, 255), width=1)
        x = x0 + 0.9 * P
        while x < x1:
            d.line([(x, gy), (x, gy + 0.18 * P)], fill=(56, 36, 26, 255), width=1)
            x += 1.3 * P
        d.line([(x0, gy), (x1, gy)], fill=(178, 132, 88, 255), width=2)
    else:
        d.rectangle([x0, gy, x1, bottom], fill=(62, 74, 90, 255))
        x = x0
        while x < x1:
            d.line([(x, gy), (x, bottom)], fill=(34, 40, 52, 255), width=2)
            for yy in (gy + 0.09 * P, gy + 0.5 * P):
                for xx in (x + 0.12 * P, x + 1.08 * P):
                    if xx < x1:
                        d.ellipse([xx - 1.5, yy - 1.5, xx + 1.5, yy + 1.5], fill=(118, 134, 152, 255))
            x += 1.2 * P
        d.line([(x0, gy), (x1, gy)], fill=(150, 170, 192, 255), width=2)
    if face:
        d.rectangle([x1 - 0.22 * P, gy + 2, x1, bottom], fill=(48, 32, 24, 255))
    canvas.alpha_composite(lay)


def l3_box(canvas, x0, x1, top, bottom, kind="container"):
    P = L3_PPU
    lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ink = (26, 20, 32, 255)
    if kind == "container":
        d.rectangle([x0, top, x1, bottom], fill=(86, 92, 98, 255), outline=ink, width=2)
        x = x0 + 0.16 * P
        while x < x1 - 4:
            d.line([(x, top + 0.12 * P), (x, bottom - 0.12 * P)], fill=(64, 70, 76, 255), width=2)
            x += 0.16 * P
        d.rectangle([x0 + 2, top + 2, x1 - 2, top + 0.1 * P], fill=(110, 116, 122, 255))
    else:
        d.rectangle([x0, top, x1, bottom], fill=(116, 80, 50, 255), outline=ink, width=2)
        if kind == "crate":
            for k in range(1, 4):
                yy = top + (bottom - top) * k / 4
                d.line([(x0, yy), (x1, yy)], fill=(74, 50, 32, 255), width=2)
            d.line([(x0 + 3, bottom - 3), (x1 - 3, top + 3)], fill=(150, 108, 70, 255), width=3)
        else:
            x = x0 + 0.3 * P
            while x < x1:
                d.line([(x, top), (x, bottom)], fill=(80, 54, 36, 255), width=1)
                x += 0.3 * P
        d.line([(x0, top + 1), (x1, top + 1)], fill=(186, 140, 94, 255), width=2)
    canvas.alpha_composite(lay)


def l3_label(canvas, txt, xy=(6, 4)):
    ImageDraw.Draw(canvas).text(xy, txt, fill=(255, 255, 255, 230), font=font(11))


def l3_phone_sheet(items, rim=False):
    P = L3_PPU
    hero = l3_hero()
    rows = []
    for key in L3_ORDER:
        if key not in items:
            continue
        imgs, anc, ppm = items[key][:3]
        cw = max(im.width for im in imgs) * P / ppm + 0.35 * P
        rows.append((key, imgs, anc, ppm, cw))
    X0 = 2.0 * P
    W = int(X0 + max(r[4] * len(r[1]) for r in rows) + 0.4 * P)
    RH, GY = int(3.1 * P), int(2.55 * P)
    sheet = Image.new("RGBA", (W, RH * len(rows)), (0, 0, 0, 255))
    for ri, (key, imgs, anc, ppm, cw) in enumerate(rows):
        band = l3_night(W, RH)
        ex = items[key][4]
        sea = key in L3_WATER or key == "diver.aim"
        if sea:
            wy = GY
            l3_deck(band, 0, X0 - 0.3 * P, wy - L3_SEA_DROP * P, "wood", face=True)
            l3_draw(band, *hero, 1.0 * P, wy - L3_SEA_DROP * P, rim=rim)
        else:
            l3_draw(band, *hero, 1.0 * P, GY, rim=rim)
        for i, (im, an) in enumerate(zip(imgs, anc)):
            x = X0 + cw * (i + 0.5)
            fo = ex.get("frameOrigin", [None] * len(imgs))[i] if "frameOrigin" in ex else None
            if ex.get("origin") == "center" or fo == "center":
                l3_draw(band, im, an, ppm, x, GY - 1.0 * P, rim=rim, shadow=False)
            elif key == "proj.harpoon" and fo == "tip":
                fx = x + 0.55 * P
                l3_box(band, fx, fx + 0.5 * P, GY - 2.2 * P, GY, "wood")
                l3_draw(band, im, an, ppm, fx, GY - 1.0 * P, rim=rim, shadow=False)
            elif key == "diver.climb":
                ex_x = x - 0.1 * P
                l3_deck(band, ex_x, x + cw / 2, GY, "wood", bottom=GY + L3_SEA_DROP * P + 0.4 * P)
                l3_draw(band, im, an, ppm, ex_x, GY, rim=rim, shadow=False)
                l3_sea(band, x - cw / 2, ex_x, GY + L3_SEA_DROP * P)
            else:
                l3_draw(band, im, an, ppm, x, GY, rim=rim, shadow=not sea)
        if sea:
            l3_sea(band, X0 - 0.3 * P, W, GY)
        l3_label(band, key + ("   (1 px pale rim)" if rim else ""), (4, 3))
        sheet.alpha_composite(band, (0, ri * RH))
    os.makedirs(L3_PREVIEW, exist_ok=True)
    fn = "cast_phone_56" + ("_rim" if rim else "")
    sheet.convert("RGB").save(os.path.join(L3_PREVIEW, fn + ".png"))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).convert("RGB").save(
        os.path.join(L3_PREVIEW, fn + "_x2.png"))
    return os.path.join(L3_PREVIEW, fn + ".png")


def l3_ground_sheet(items, ground):
    P, Z = L3_PPU, 4
    keys = [k for k in L3_ORDER if k in ground]
    CW, CH = int(3.6 * P) * Z // 2, int(0.8 * P) * Z
    sheet = Image.new("RGBA", (220 + CW * 8, (CH + 22) * len(keys)), (40, 36, 48, 255))
    d = ImageDraw.Draw(sheet)
    for ri, key in enumerate(keys):
        imgs, anc, ppm = items[key][:3]
        y0 = ri * (CH + 22)
        sea = key in L3_WATER or key == "diver.aim"
        d.text((6, y0 + 6), key + ("  (water line)" if sea else ""), fill=(255, 255, 255, 255), font=font(14))
        for i, (im, an) in enumerate(zip(imgs, anc)):
            s_ = P / ppm
            sm = resize_rgba(im, s_)
            ax, ay = an[0] * s_, an[1] * s_
            cell = Image.new("RGBA", (CW // Z, CH // Z), (205, 190, 170, 255))
            gy = int(0.62 * P)
            l2_put(cell, sm, CW // Z / 2 - ax, gy - ay)
            if sea:
                lay = Image.new("RGBA", cell.size, (0, 0, 0, 0))
                ImageDraw.Draw(lay).rectangle([0, gy, cell.width, cell.height], fill=(13, 33, 36, 150))
                cell.alpha_composite(lay)
            big = cell.resize((CW, CH), Image.NEAREST)
            ImageDraw.Draw(big).line([(0, gy * Z), (CW, gy * Z)], fill=(230, 30, 30, 255), width=1)
            sheet.alpha_composite(big, (220 + i * CW, y0))
            v = ground[key][i]
            if v is not None:
                d.text((220 + i * CW + 4, y0 + CH + 3), f"{v:+.1f} px", font=font(13),
                       fill=(255, 90, 90, 255) if abs(v) > 1 else (200, 230, 200, 255))
            d.line([(220 + i * CW, y0), (220 + i * CW, y0 + CH)], fill=(40, 36, 48, 255), width=2)
    sheet.convert("RGB").save(os.path.join(L3_PREVIEW, "cast_ground_check.png"))


def l3_mock_save(fn, im):
    W, H = im.size
    both = Image.new("RGB", (W * 2, H * 3 + 8), (20, 18, 24))
    both.paste(im.convert("RGB"), (0, 0))
    both.paste(im.resize((W * 2, H * 2), Image.NEAREST).convert("RGB"), (0, H + 8))
    both.save(os.path.join(L3_PREVIEW, fn))


def l3_mocks(items):
    P, W, H = L3_PPU, 844, 390
    gy = int(0.8 * H)
    hero = l3_hero()
    crouch = l3_hero("hero.crouch", 0)
    c = l3_night(W, H)
    l3_deck(c, 0, W, gy, "wood")
    cx0 = 10.2
    l3_box(c, cx0 * P, (cx0 + 3.2) * P, gy - 1.6 * P, gy, "container")
    l3_draw(c, *hero, 1.4 * P, gy)
    l3_item(items, "sapper.run", 2, c, 4.4 * P, gy)
    pl, sat = items["sapper.plant"], items["proj.satchel"]
    drop = pl[4]["drop"]
    sx = cx0 - L3_SATCHEL[0] / 2 - 0.03 - drop[0]
    l3_item(items, "sapper.plant", 5, c, sx * P, gy)
    l3_item(items, "proj.satchel", 1, c, (sx + drop[0]) * P, gy - drop[1] * P, shadow=False)
    l3_label(c, "sapper.run 2 (box at arm's length) | sapper.plant 5 + proj.satchel 1 (lamp on) at `drop`, by a "
                "3.2 x 1.6 container")
    l3_mock_save("cast_mock_sapper_container_844x390.png", c)
    edge = 9.2
    wy = gy + L3_SEA_DROP * P
    fi = items["diver.fire"][4]["fire"]
    mz = items["diver.fire"][4]["muzzleF"][fi]
    dx = 11.4
    hp = items["proj.harpoon"]
    for fn, hy, note in (("cast_mock_diver_quay_844x390.png", wy - mz[1] * P,
                          "harpoon level from his muzzle (as drawn): %.2f over the deck" % (mz[1] - L3_SEA_DROP)),
                         ("cast_mock_diver_quay_standing_844x390.png", gy - L3_STAND_H * P,
                          "harpoon at standing height %.2f (V3: crouch passes under), ghosted at his muzzle" % L3_STAND_H)):
        c = l3_night(W, H)
        l3_deck(c, 0, edge * P, gy, "wood", face=True)
        l3_draw(c, *crouch, 5.0 * P, gy)
        l3_item(items, "diver.fire", fi, c, dx * P, wy, flip=True, shadow=False)
        if "standing" in fn:
            l3_draw(c, hp[0][0], hp[1][0], hp[2], 7.4 * P, wy - mz[1] * P, flip=True, shadow=False, alpha=0.35)
        l3_draw(c, hp[0][0], hp[1][0], hp[2], 5.4 * P, hy, flip=True, shadow=False)
        l3_sea(c, edge * P - 0.05 * P, W, wy)
        d = ImageDraw.Draw(c)
        _dashed(d, 0, W, gy - L3_STAND_H * P, (120, 240, 255, 200), dash=8, gap=6, width=1)
        _dashed(d, 0, W, gy - 0.949 * P, (255, 200, 90, 200), dash=4, gap=6, width=1)
        l3_label(c, f"diver.fire {fi} at a quay edge | hero.crouch | {note}")
        l3_label(c, "cyan: standing height 1.15   amber: her crouch top 0.95", (6, 18))
        l3_mock_save(fn, c)
    c = l3_night(W, H)
    l3_deck(c, 0, W, gy, "wood")
    fx = 9.6
    l3_box(c, fx * P, (fx + 2.4) * P, gy - 2.6 * P, gy, "wood")
    ty = gy - L3_STAND_H * P
    l3_draw(c, hp[0][1], hp[1][1], hp[2], fx * P, ty, shadow=False)
    dk = hp[4]["deck"][0]
    l3_draw(c, *hero, (fx + (dk[0] + dk[1]) / 2) * P, ty - dk[2] * P, shadow=False)
    l3_draw(c, *hero, 3.2 * P, gy)
    l3_label(c, f"proj.harpoon 1 (stuck) in a timber face at {L3_STAND_H} | the heroine on its `deck` "
                f"({dk[0]} to {dk[1]}, {dk[2]} up)")
    l3_mock_save("cast_mock_harpoon_peg_844x390.png", c)
    c = l3_night(W, H)
    l3_deck(c, 0, 5.4 * P, gy, "wood")
    l3_deck(c, 5.4 * P, W, gy, "steel")
    l3_box(c, 1.6 * P, 2.6 * P, gy - 1.0 * P, gy, "crate")
    l3_draw(c, *hero, 2.1 * P, gy - 1.0 * P, shadow=False)
    gr = items["welder.ground"]
    wx = 10.0
    gi = 4
    l3_item(items, "welder.ground", gi, c, wx * P, gy, flip=True)
    tip = gr[4]["tipF"][gi]
    tx, ty = (wx - tip[0]) * P, gy - tip[1] * P
    glow = Image.new("RGBA", c.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=(255, 240, 200, 200))
    c.alpha_composite(glow.filter(ImageFilter.GaussianBlur(3)))
    l3_label(c, f"welder.ground {gi} (torch on the plate, `tip` glow) | the heroine on a 1.0 crate on the wood")
    l3_mock_save("cast_mock_welder_plate_844x390.png", c)


def l3_gifs(items):
    P, W, H = L3_PPU, 480, 220
    gy = int(0.8 * H)
    hero = l3_hero()
    sat = items["proj.satchel"]
    cx0 = 6.2
    drop = items["sapper.plant"][4]["drop"]
    px = cx0 - L3_SATCHEL[0] / 2 - 0.03 - drop[0]
    frames, durs = [], []
    x, t, fuse = px - 2.6 * 1.44, 0.0, None
    seq = [("sapper.run", i % 8) for i in range(24)] + [("sapper.plant", i) for i in range(8)] + \
          [("sapper.flee", i % 8) for i in range(20)]
    fire = items["sapper.plant"][4]["fire"]
    for key, i in seq:
        it = items[key]
        dur = it[3]
        c = l3_night(W, H)
        l3_deck(c, 0, W, gy, "wood")
        l3_box(c, cx0 * P, (cx0 + 3.2) * P, gy - 1.6 * P, gy, "container")
        l3_draw(c, *hero, 0.7 * P, gy)
        if key == "sapper.plant" and i == fire:
            fuse = 0.0
        if fuse is not None:
            per = 0.4 - 0.3 * min(1.0, fuse / 2.2)
            lit = int(fuse / per) % 2 == 0
            l3_draw(c, sat[0][1 if lit else 0], sat[1][0], sat[2], (px + drop[0]) * P, gy - drop[1] * P, shadow=False)
        flip = key == "sapper.flee"
        l3_draw(c, it[0][i], it[1][i], it[2], x * P, gy, flip=flip)
        frames.append(c)
        durs.append(dur)
        if key == "sapper.run":
            x = min(px, x + 2.6 * dur)
        elif key == "sapper.flee":
            x -= 3.0 * dur
        if fuse is not None:
            fuse += dur
        t += dur
    l2_save_gif(frames, durs, os.path.join(L3_PREVIEW, "cast_sapper_run_plant_flee.gif"))
    edge = 3.4
    wy = gy - 0.4 * P
    qy = wy - L3_SEA_DROP * P
    dx = 6.6
    hp = items["proj.harpoon"]
    fd = items["diver.fire"][4]
    frames, durs, hx = [], [], None
    seq = [(None, 0)] * 8 + [("diver.surface", i) for i in range(8)] + [("diver.aim", i % 4) for i in range(8)] + \
          [("diver.fire", i) for i in range(8)] + [("diver.sink", i) for i in range(8)] + [(None, 0)] * 4
    for key, i in seq:
        dur = items[key][3] if key else 0.1
        c = l3_night(W, H)
        l3_deck(c, 0, edge * P, qy, "wood", face=True)
        l3_draw(c, *hero, 1.2 * P, qy)
        if key:
            l3_item(items, key, i, c, dx * P, wy, flip=True, shadow=False)
        if key == "diver.fire" and i == fd["fire"]:
            hx = dx - fd["muzzleF"][i][0] - L3_HARPOON / 2
        if hx is not None and hx > -1:
            l3_draw(c, hp[0][0], hp[1][0], hp[2], hx * P, wy - fd["muzzleF"][fd["fire"]][1] * P, flip=True,
                    shadow=False)
            hx -= 14.0 * dur
        l3_sea(c, edge * P - 0.05 * P, W, wy)
        frames.append(c)
        durs.append(dur)
    l2_save_gif(frames, durs, os.path.join(L3_PREVIEW, "cast_diver_surface_aim_fire_sink.gif"))
    frames, durs = [], []
    wx = 5.6
    gr = items["welder.ground"]
    seq = [("welder.idle", i) for i in range(4)] + [("welder.ground", i) for i in range(8)] + \
          [("welder.ground", 7)] * 8 + [("welder.ground", 7, "live")] * 12 + [("welder.bonk", i % 8) for i in range(24)]
    for st in seq:
        key, i = st[0], st[1]
        live = len(st) > 2
        dur = 0.1 if (key == "welder.ground" and i == 7 and len(frames) >= 12) else items[key][3]
        c = l3_night(W, H)
        l3_deck(c, 0, 2.6 * P, gy, "wood")
        l3_deck(c, 2.6 * P, W, gy, "steel")
        l3_box(c, 0.6 * P, 1.6 * P, gy - 1.0 * P, gy, "crate")
        l3_draw(c, *hero, 1.1 * P, gy - 1.0 * P, shadow=False)
        if live and (len(frames) % 2 == 0):
            lay = Image.new("RGBA", c.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).rectangle([2.6 * P, gy, W, gy + 6], fill=(200, 236, 255, 170))
            c.alpha_composite(lay)
        l3_item(items, key, i, c, wx * P, gy, flip=True)
        if key == "welder.ground" and i >= gr[4]["fire"] + 1 and not live:
            tip = gr[4]["tipF"][i]
            tx, ty = (wx - tip[0]) * P, gy - tip[1] * P
            glow = Image.new("RGBA", c.size, (0, 0, 0, 0))
            ImageDraw.Draw(glow).ellipse([tx - 5, ty - 5, tx + 5, ty + 5], fill=(255, 240, 200, 200))
            c.alpha_composite(glow.filter(ImageFilter.GaussianBlur(2.5)))
        frames.append(c)
        durs.append(dur)
    l2_save_gif(frames, durs, os.path.join(L3_PREVIEW, "cast_welder_ground_bonk.gif"))


def l3_previews(items, ground):
    os.makedirs(L3_PREVIEW, exist_ok=True)
    l3_phone_sheet(items, rim=False)
    l3_phone_sheet(items, rim=True)
    l3_ground_sheet(items, ground)
    l3_mocks(items)
    l3_gifs(items)
    print("previews written to art-src/preview/l3/ (cast_*)")


if __name__ == "__main__":
    if "--debug-pillbox" in sys.argv:
        for nm in ("fire", "hatch", "open", "wreck"):
            fr = load(os.path.join(L2_SRC, f"pillbox_{nm}.gif"))
            if nm == "wreck":
                f0 = pb_features(np.asarray(fr[0]))
                regs = [pb_register(f, f0)[0] for f in fr]
            else:
                regs = [pb_register(f)[0] for f in fr]
            print(nm, [tuple(round(v) for v in pb_features(np.asarray(f))) for f in fr])
            pb_debug(regs, f"pillbox_{nm}")
        raise SystemExit
    if "--level" in sys.argv[1:] or any(a.startswith("--level=") for a in sys.argv[1:]):
        lv = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else \
            [a for a in sys.argv if a.startswith("--level=")][0].split("=", 1)[1]
        if lv == "2":
            main_l2()
        elif lv == "3":
            main_l3()
        elif lv == "1":
            main()
        else:
            raise SystemExit(f"--level {lv}: no level-{lv} cast here")
    else:
        main()
