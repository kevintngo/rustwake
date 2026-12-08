#!/usr/bin/env python3
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageSequence
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from packlib import Sheet, bbox, resize_rgba

try:
    from gradelib import grade
except ImportError:
    def grade(img, *a, **k): return img

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art-src", "hero2")
PREVIEW = os.path.join(ROOT, "art-src", "preview")
CHECK = os.path.join(SRC, "check")
JSON_PATH = os.path.join(ROOT, "src", "data", "atlas", "hero.json")
ATLAS_DIR = os.path.join(ROOT, "public", "assets", "atlas")
LEGACY = os.path.join(SRC, "legacy")
MAX_SHEET = 4096

PPM = 200
HEIGHT = 1.55
INK = (38, 24, 52)

REF = os.path.join(SRC, "ref_split.png")
CACHE = os.path.join(SRC, "measure.json")
REF_PPU = 1191 / 1.55
TEMPLATES = {
    "helmet": dict(box=(285, 25, 595, 240), ellipse=(440, 135, 160, 112)),
    "boot": dict(box=(470, 1022, 695, 1218), ellipse=None),
    "foot": dict(box=(470, 1110, 695, 1218), ellipse=None),
}
FOOT_SEARCH_FROM = 0.45
ROTS = {"torso": (-20, 20), "legs": (-50, 50), "full": (-100, 100), "ref": (-5, 5)}
DS, DS_FINE = 4, 2


def _feat(im, k):
    small = im.resize((max(1, im.width // k), max(1, im.height // k)), Image.BOX)
    a = np.asarray(small).astype(np.float32) / 255.0
    al = a[:, :, 3]
    lum = (0.30 * a[:, :, 0] + 0.55 * a[:, :, 1] + 0.15 * a[:, :, 2]) * al
    sat = (a[:, :, :3].max(axis=2) - a[:, :, :3].min(axis=2)) * al
    return np.stack([lum, al, sat], axis=2)


_tcache = {}


def _template(name, k):
    if (name, k) not in _tcache:
        ref = Image.open(REF).convert("RGBA")
        t = TEMPLATES[name]
        x0, y0, _x1, _y1 = t["box"]
        f = _feat(ref.crop(t["box"]), k)
        h, w = f.shape[:2]
        if t["ellipse"]:
            cx, cy, rx, ry = t["ellipse"]
            yy, xx = np.mgrid[0:h, 0:w]
            m = ((((xx + 0.5) * k + x0 - cx) / rx) ** 2 + (((yy + 0.5) * k + y0 - cy) / ry) ** 2 <= 1)
        else:
            m = np.ones((h, w), bool)
        _tcache[(name, k)] = (f, m.astype(np.float32))
    return _tcache[(name, k)]


def _variant(f, m, s, r):
    h, w = m.shape
    W, H = max(3, int(round(w * s))), max(3, int(round(h * s)))
    ch = [np.asarray(Image.fromarray(f[:, :, c]).resize((W, H), Image.BILINEAR).rotate(r, Image.BILINEAR, expand=True))
          for c in range(f.shape[2])]
    mm = np.asarray(Image.fromarray(m).resize((W, H), Image.BILINEAR).rotate(r, Image.BILINEAR, expand=True)) > 0.5
    return np.stack(ch, axis=2), mm.astype(np.float32)


def _ncc(img, variants):
    H, W, C = img.shape
    th_max = max(v[3].shape[0] for v in variants)
    tw_max = max(v[3].shape[1] for v in variants)
    N0 = 1 << int(np.ceil(np.log2(H + th_max)))
    N1 = 1 << int(np.ceil(np.log2(W + tw_max)))
    F = [np.fft.rfft2(img[:, :, c], (N0, N1)) for c in range(C)]
    F2 = [np.fft.rfft2(img[:, :, c] ** 2, (N0, N1)) for c in range(C)]
    out = []
    for s, r, t, m in variants:
        th, tw = m.shape
        n = m.sum()
        if th >= H or tw >= W or n < 20:
            continue
        Mf = np.fft.rfft2(m[::-1, ::-1], (N0, N1))
        den = np.zeros((N0, N1))
        tden = 0.0
        acc = 0
        for c in range(C):
            tc = t[:, :, c]
            tz = (tc - (tc * m).sum() / n) * m
            tden += float((tz ** 2).sum())
            acc = acc + F[c] * np.fft.rfft2(tz[::-1, ::-1], (N0, N1))
            s1 = np.fft.irfft2(F[c] * Mf, (N0, N1))
            s2 = np.fft.irfft2(F2[c] * Mf, (N0, N1))
            den += np.maximum(s2 - s1 * s1 / n, 0)
        num = np.fft.irfft2(acc, (N0, N1))
        sc = (num / np.sqrt((den + 0.02 * tden) * tden))[th - 1:H, tw - 1:W]
        k = np.unravel_index(int(np.argmax(sc)), sc.shape)
        out.append((float(sc[k]), s, r, int(k[1]), int(k[0]), tw, th))
    out.sort(key=lambda v: -v[0])
    return out


def match(im, name, kind):
    r0, r1 = ROTS[kind]
    f, m = _template(name, DS)
    scales = np.exp(np.arange(np.log(0.45), np.log(2.2), 0.07))
    coarse = _ncc(_feat(im, DS), [(s, r) + _variant(f, m, s, r) for s in scales for r in np.arange(r0, r1 + 0.1, 10.0)])
    if not coarse:
        return None
    _sc, s0, rr0, x0, y0, tw, th = coarse[0]
    cx, cy = (x0 + tw / 2) * DS, (y0 + th / 2) * DS
    rad = max(tw, th) * DS * 1.1
    box = (int(max(0, cx - rad)), int(max(0, cy - rad)), int(min(im.width, cx + rad)), int(min(im.height, cy + rad)))
    f2, m2 = _template(name, DS_FINE)
    fs = s0 * np.exp(np.arange(-0.09, 0.0901, 0.015))
    fine = _ncc(_feat(im.crop(box), DS_FINE),
                [(s, r) + _variant(f2, m2, s, r) for s in fs for r in rr0 + np.arange(-8, 8.1, 2.0)])
    if not fine:
        return None
    best = fine[0]
    by_s = {}
    for v in fine:
        if v[1] not in by_s or v[0] > by_s[v[1]][0]:
            by_s[v[1]] = v
    ss = sorted(by_s)
    i = ss.index(best[1])
    s_best = best[1]
    if 0 < i < len(ss) - 1:
        ya, yb, yc = by_s[ss[i - 1]][0], by_s[ss[i]][0], by_s[ss[i + 1]][0]
        d = ya - 2 * yb + yc
        if d < 0:
            s_best = float(np.exp(np.log(ss[i]) + np.clip(0.5 * (ya - yc) / d, -1, 1) * 0.015))
    _sc, _s, r, x, y, tw, th = best
    return dict(score=round(best[0], 4), s=round(s_best, 4), rot=float(r),
                cx=round(box[0] + (x + tw / 2) * DS_FINE, 1), cy=round(box[1] + (y + th / 2) * DS_FINE, 1))


def _load_cache():
    try:
        with open(CACHE) as f:
            return json.load(f)
    except Exception:
        return {}


FORCE_MEASURE = False
_measured = set()


def measure_frames(path, frames, name, kind):
    cache = _load_cache()
    st = os.stat(path)
    key = f"{os.path.relpath(path, ROOT)}|{name}|{kind}"
    stamp = f"{st.st_size}:{int(st.st_mtime)}"
    if (not FORCE_MEASURE or key in _measured) and key in cache and cache[key]["stamp"] == stamp and len(cache[key]["frames"]) == len(frames):
        return cache[key]["frames"]
    res = []
    for f in frames:
        y0 = 0
        if name == "foot":
            ys = np.nonzero(opaque(np.asarray(f)).any(axis=1))[0]
            y0 = int(ys.min() + FOOT_SEARCH_FROM * (ys.max() - ys.min()))
        r = match(f.crop((0, y0, f.width, f.height)) if y0 else f, name, kind)
        if r and y0:
            r["cy"] = round(r["cy"] + y0, 1)
        res.append(r)
    _measured.add(key)
    cache = _load_cache()
    cache[key] = {"stamp": stamp, "frames": res}
    with open(CACHE, "w") as f:
        json.dump(cache, f, indent=0)
    return res


def robust_scale(matches, min_score=0.55, frames=None, max_rot=None):
    if frames is not None:
        matches = [m for i, m in enumerate(matches) if i in frames]
    good = [m for m in matches if m and m["score"] >= min_score]
    if max_rot is not None and sum(abs(m["rot"]) <= max_rot for m in good) >= 3:
        good = [m for m in good if abs(m["rot"]) <= max_rot]
    if len(good) < 3:
        good = sorted([m for m in matches if m], key=lambda m: -m["score"])[:3]
    best = max(m["score"] for m in good)
    if sum(m["score"] >= best - 0.06 for m in good) >= 2:
        good = [m for m in good if m["score"] >= best - 0.06]
    s = np.array([m["s"] for m in good])
    med = float(np.median(s))
    keep = s[np.abs(np.log(s / med)) < 0.08]
    if len(keep) >= 2:
        med = float(np.median(keep))
    return med, float(np.std(np.log(s))), len(good)


HEM_TO_WAIST = 0.29
PIVOT = (0.0, 0.12)
RUN_SPEED = 5.2

A = dict
ANIMS = {
    "hero.legs.idle": A(src="legs_idle.gif", layer="legs", mode="planted", loop=True, dur=0.12),
    "hero.legs.run": A(src="legs_run.gif", layer="legs", mode="run", loop=True, dur=0.07, speed=RUN_SPEED),
    "hero.legs.air": A(src="legs_air.gif", layer="legs", mode="air", loop=False, dur=0.08),
    "hero.legs.crouch": A(src="legs_crouch.gif", layer="legs", mode="planted", loop=True, dur=0.12),
    "hero.torso.carbine.fwd": A(src="torso_carbine_fwd.gif", layer="torso", aim=0, dur=0.02, weapon="carbine"),
    "hero.torso.carbine.up": A(src="torso_carbine_up.gif", layer="torso", aim=55, dur=0.02, weapon="carbine"),
    "hero.torso.mg.fwd": A(src="torso_mg_fwd.gif", layer="torso", aim=0, dur=0.034, weapon="mg"),
    "hero.torso.mg.up": A(src="torso_mg_up.gif", layer="torso", aim=55, dur=0.034, weapon="mg"),
    "hero.torso.shotgun.fwd": A(src="torso_shotgun_fwd.gif", layer="torso", aim=0, dur=0.075, weapon="shotgun"),
    "hero.torso.shotgun.up": A(src="torso_shotgun_up.gif", layer="torso", aim=55, dur=0.075, weapon="shotgun"),
    "hero.torso.launcher.fwd": A(src="torso_launcher_fwd.gif", layer="torso", aim=0, dur=0.1, weapon="launcher",
                                 erase_marks=True),
    "hero.torso.launcher.up": A(src="torso_launcher_up.gif", layer="torso", aim=55, dur=0.1, weapon="launcher"),
    "hero.torso.arc.fwd": A(src="torso_arc_fwd.gif", layer="torso", aim=0, dur=0.034, weapon="arc"),
    "hero.torso.arc.up": A(src="torso_arc_up.gif", layer="torso", aim=55, dur=0.034, weapon="arc"),
    "hero.torso.throw": A(src="torso_throw.gif", layer="torso", throw=True, fire=3, dur=0.06),
    "hero.slide": A(src="full_slide.gif", layer="full", mode="ground", loop=False, dur=0.0425, kick=-8),
    "hero.dive": A(src="full_dive.gif", layer="full", mode="float", loop=True, dur=0.07, kick=-40),
    "hero.hurt": A(src="full_hurt.gif", layer="full", mode="ground", loop=False, dur=0.06),
    "hero.death": A(src="full_death.gif", layer="full", mode="ground", ground=[0, 1, 4, 5, 6, 7], loop=False, dur=0.1),
    "hero.victory": A(src="full_victory.gif", layer="full", mode="ground", loop=True, dur=0.09),
}
CROUCH_DUR = {"carbine": 0.02, "mg": 0.034, "shotgun": 0.075, "launcher": 0.1, "arc": 0.034}
for _w, _d in CROUCH_DUR.items():
    ANIMS[f"hero.crouch.{_w}"] = A(src=f"crouch_{_w}.gif", layer="full", mode="ground", loop=False, dur=_d, aim=0,
                                   weapon=_w, snap=True)
FUDGE = {}
HIP_DAMP = {"hero.legs.idle": 0.4, "hero.legs.crouch": 0.4}
OVERRIDE = {"hero.torso.shotgun.fwd": {"angle": 0.0}, "hero.torso.shotgun.up": {"angle": 41.0}}


def load(path):
    im = Image.open(path)
    out = [f.convert("RGBA") for f in ImageSequence.Iterator(im)]
    return [clean(f) for f in out]


def clean(f, min_area=80):
    a = np.asarray(f).copy()
    m = a[:, :, 3] > 128
    a[:, :, 3] = np.where(m, 255, 0)
    lab, n = ndimage.label(m)
    if n > 1:
        areas = ndimage.sum(m, lab, index=np.arange(1, n + 1))
        a[np.isin(lab, 1 + np.nonzero(areas < min_area)[0])] = 0
    return Image.fromarray(a)


def hsv(a):
    rgb = a[:, :, :3].astype(np.float32) / 255.0
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    d = mx - mn + 1e-6
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60.0
    return h, d / (mx + 1e-6), mx


def jacket_mask(a):
    h, s, v = hsv(a)
    return (a[:, :, 3] > 128) & (h > 26) & (h < 48) & (s > 0.5) & (v > 0.55)


def metal_mask(a):
    h, s, v = hsv(a)
    return (a[:, :, 3] > 128) & (s < 0.36)


def opaque(a):
    return a[:, :, 3] > 128


def only_body(f):
    a = np.asarray(f).copy()
    m = opaque(a)
    lab, nl = ndimage.label(m, structure=np.ones((3, 3), bool))
    if nl < 2:
        return f, 0
    big = 1 + int(np.argmax(ndimage.sum(m, lab, index=np.arange(1, nl + 1))))
    gone = m & (lab != big)
    a[gone] = 0
    return Image.fromarray(a), int(gone.sum())


def body_bottom(a):
    m = opaque(a)
    lab, nl = ndimage.label(m, structure=np.ones((3, 3), bool))
    if nl > 1:
        m = lab == 1 + int(np.argmax(ndimage.sum(m, lab, index=np.arange(1, nl + 1))))
    return int(np.nonzero(m.any(axis=1))[0].max()) + 1


def analyse_legs(key, cfg, frames, ppu, log, meas=None):
    arrs = [np.asarray(f) for f in frames]
    tops, hipx, bots, feet, waist = [], [], [], [], []
    for a in arrs:
        m = opaque(a)
        ys, xs = np.nonzero(m)
        top = int(ys.min())
        band = m[top:top + max(3, int(0.05 * ppu))]
        cols = np.nonzero(band.any(axis=0))[0]
        thin = np.nonzero(m[top:top + max(3, int(0.012 * ppu))].any(axis=0))[0]
        waist.append((thin.max() - thin.min()) / ppu)
        tops.append(top)
        hipx.append((cols.min() + cols.max()) / 2.0)
        bot = int(ys.max())
        bots.append(bot)
        fb = m[max(0, bot - int(0.04 * ppu)):bot + 1]
        fc = np.nonzero(fb.any(axis=0))[0]
        feet.append((fc.min() + fc.max()) / 2.0)
    n = len(arrs)
    mode = cfg["mode"]
    tol = 0.035 * ppu
    if mode == "air":
        hs = ANALYSIS.get("hip_stand", 0.8)
        anchors = [(hipx[i], tops[i] + max(hs * ppu, bots[i] - tops[i])) for i in range(n)]
        ground = None
    else:
        ground = float(max(bots)) if mode == "planted" else float(np.percentile(bots, 85))
        ys = [float(bots[i]) if abs(bots[i] - ground) <= tol else ground for i in range(n)]
        xs = feet if mode == "planted" else hipx
        anchors = [(xs[i], ys[i]) for i in range(n)]
    hip = [((hipx[i] - anchors[i][0]) / ppu, (anchors[i][1] - tops[i]) / ppu) for i in range(n)]
    if key in HIP_DAMP:
        my = float(np.median([h[1] for h in hip]))
        hip = [(x, my + HIP_DAMP[key] * (y - my)) for x, y in hip]
    extra = {"hip": [[round(x, 3), round(y, 3)] for x, y in hip]}
    dur = cfg["dur"]
    if cfg.get("speed"):
        r = run_dur(arrs, anchors, bots, ground, ppu, cfg["speed"], log, key)
        if r:
            dur, extra["stride"] = r
    if ground is not None:
        ANALYSIS.setdefault("feet_drawn", {})[key] = [round((ground - b) / ppu * 48, 2) for b in bots]
    if key == "hero.legs.idle":
        ANALYSIS["hip_stand"] = float(np.median([h[1] for h in hip]))
    ANALYSIS.setdefault("leg_extent", {})[key] = float(max(bots[i] - tops[i] for i in range(n)) / ppu)
    ANALYSIS.setdefault("waist", {})[key] = float(np.median(waist))
    log.append(f"{key:24s} hip y {min(h[1] for h in hip):.3f}..{max(h[1] for h in hip):.3f}  "
               f"hip x {min(h[0] for h in hip):+.3f}..{max(h[0] for h in hip):+.3f}  dur {dur:.3f}")
    return anchors, extra, dur


def run_dur(arrs, anchors, bots, ground, ppu, speed, log, key):
    tol = 0.035 * ppu
    pos = []
    for a, (ax, _ay), b in zip(arrs, anchors, bots):
        if abs(b - ground) > tol:
            pos.append(None)
            continue
        m = opaque(a)
        band = m[int(ground - 0.03 * ppu):int(ground) + 1]
        cols = np.nonzero(band.any(axis=0))[0]
        runs, i = [], 0
        while i < len(cols):
            j = i
            while j + 1 < len(cols) and cols[j + 1] - cols[j] <= 3:
                j += 1
            runs.append((cols[i], cols[j]))
            i = j + 1
        lo, hi = max(runs, key=lambda r: r[1] - r[0])
        pos.append(((lo + hi) / 2.0 - ax) / ppu)
    steps = []
    n = len(pos)
    for i in range(n):
        p, q = pos[i], pos[(i + 1) % n]
        if p is not None and q is not None and -0.6 < q - p < -0.02:
            steps.append(p - q)
    if not steps:
        log.append(f"{key}: no planted-boot steps found, frame time left as set")
        return None
    step = float(np.median(steps))
    d = float(np.clip(step / speed, 0.03, 0.10))
    log.append(f"{key}: planted boot moves back {step:.3f} units per frame over {len(steps)} steps -> dur {d:.4f} s "
               f"at {speed} u/s, stride {n * step:.3f} units per loop "
               f"(positions {['-' if p is None else round(float(p), 2) for p in pos]})")
    return round(d, 4), round(n * step, 3)


def barrel_tip(a, ang, hip, ppu, head=None):
    m = opaque(a).copy()
    lab, nl = ndimage.label(m)
    if nl > 1:
        m = lab == 1 + int(np.argmax(ndimage.sum(m, lab, index=np.arange(1, nl + 1))))
    m[int(hip[1] + HEM_TO_WAIST * ppu * 0.5):] = False
    m[:, :int(hip[0])] = False
    if head is not None:
        yy, xx = np.ogrid[:m.shape[0], :m.shape[1]]
        m[(xx - head[0]) ** 2 + (yy - head[1]) ** 2 < (0.26 * ppu) ** 2] = False
    ys, xs = np.nonzero(m)
    th = np.radians(ang)
    proj = xs * np.cos(th) - ys * np.sin(th)
    k = proj.max()
    sel = proj >= k - 3
    return float(np.median(xs[sel])), float(np.median(ys[sel])), xs, ys, proj


def barrel_angle(a, tip, ang, ppu, ties=None):
    gun = opaque(a)
    d = np.arange(0.01 * ppu, 0.22 * ppu, 1.0)
    w = np.arange(-0.006 * ppu, 0.0061 * ppu, 1.0)
    res = []
    for cand in np.arange(ang - 30, ang + 30.01, 0.5):
        t = np.radians(cand)
        ux, uy = np.cos(t), -np.sin(t)
        px = tip[0] - d[:, None] * ux + w[None, :] * (-uy)
        py = tip[1] - d[:, None] * uy + w[None, :] * ux
        xi = np.clip(np.round(px).astype(int), 0, a.shape[1] - 1)
        yi = np.clip(np.round(py).astype(int), 0, a.shape[0] - 1)
        cov = gun[yi, xi].mean(axis=1) >= 0.8
        miss, run = 0, 0
        for c in cov:
            if c:
                run += 1 + miss
                miss = 0
            else:
                miss += 1
                if miss > 3:
                    break
        res.append((run, float(cand)))
    top = max(r for r, _c in res)
    best = [c for r, c in res if r >= 0.98 * top]
    if ties is not None:
        ties[:] = [min(best), max(best)]
    return float(np.mean(best))


def analyse_torso(key, cfg, frames, ppu, log, meas=None):
    arrs = [np.asarray(f) for f in frames]
    n = len(arrs)
    anchors, hems = [], []
    for a in arrs:
        jm = jacket_mask(a)
        rows = jm.sum(axis=1)
        lower = rows[len(rows) // 3:]
        thr = 0.25 * lower.max()
        hem = int(np.nonzero(rows >= thr)[0].max())
        band = jm[max(0, hem - int(0.1 * ppu)):hem + 1]
        _ys, xs = np.nonzero(band)
        hx = float(np.median(xs))
        hems.append(hem)
        anchors.append((hx, hem - HEM_TO_WAIST * ppu))
    extra = {}
    if cfg.get("throw"):
        fire = cfg["fire"]
        a = arrs[fire]
        ax, ay = anchors[fire]
        m = opaque(a)
        ys, xs = np.nonzero(m)
        th = np.radians(35)
        proj = (xs - ax) * np.cos(th) - (ys - ay) * np.sin(th)
        sel = proj >= proj.max() - 0.06 * ppu
        hand = ((float(np.median(xs[sel])) - ax) / ppu, (ay - float(np.median(ys[sel]))) / ppu)
        hand = OVERRIDE.get(key, {}).get("hand", hand)
        extra.update({"fire": fire, "hand": [round(hand[0], 3), round(hand[1], 3)]})
    else:
        ang0 = cfg["aim"]
        heads = [(m["cx"], m["cy"]) if m else None for m in meas["matches"]] if meas else [None] * n
        tip0 = barrel_tip(arrs[0], ang0, anchors[0], ppu, heads[0])
        ang = barrel_angle(arrs[0], tip0[:2], ang0, ppu)
        if "angle" in OVERRIDE.get(key, {}):
            log.append(f"{key:24s} drawn barrel angle {OVERRIDE[key]['angle']} (checked by eye; measured {ang:.1f})")
            ang = OVERRIDE[key]["angle"]
        mz = []
        for a, (ax, ay), hd in zip(arrs, anchors, heads):
            tx, ty = barrel_tip(a, ang, (ax, ay), ppu, hd)[:2]
            mz.append([round((tx - ax) / ppu, 3), round((ay - ty) / ppu, 3)])
        extra.update({"angle": round(ang, 1), "shoulder": [PIVOT[0], PIVOT[1]], "muzzle": mz, "fire": 1})
        log.append(f"{key:24s} drawn barrel angle {ang:5.1f} (nominal {ang0})  muzzle f0 {mz[0]}")
    tops = [int(np.nonzero(opaque(a).any(axis=1))[0].min()) for a in arrs]
    height = float(np.median([(anchors[i][1] - tops[i]) / ppu for i in range(n)]))
    ANALYSIS.setdefault("torso_height", {})[key] = height
    log.append(f"{key:24s} hip->top {height:.3f} u, hem drift x {np.ptp([p[0] for p in anchors]) / ppu:.3f} "
               f"y {np.ptp(hems) / ppu:.3f} u")
    return anchors, extra, cfg["dur"]


def analyse_full(key, cfg, frames, ppu, log, meas=None):
    arrs = [np.asarray(f) for f in frames]
    bbs = [bbox(a) for a in arrs]
    n = len(arrs)
    if cfg["mode"] == "ground":
        gi = cfg.get("ground", list(range(n)))
        feet = [body_bottom(a) for a in arrs]
        ground = float(max(feet[i] for i in gi))
        tol = 0.035 * ppu
        b0 = bbs[0]
        m = opaque(arrs[0])[int(feet[0] - 0.05 * ppu):feet[0]]
        cols = np.nonzero(m.any(axis=0))[0]
        cx = (cols.min() + cols.max()) / 2.0 if key != "hero.slide" else float(np.median([(b[0] + b[2]) / 2 for b in bbs]))
        grounded = [i in gi and (cfg.get("snap") or abs(feet[i] - ground) <= tol) for i in range(n)]
        anchors = [(cx, float(feet[i]) if grounded[i] else ground) for i in range(n)]
        ANALYSIS.setdefault("feet_full", {})[key] = dict(
            grounded=grounded, lift=[round((ground - feet[i]) / ppu, 3) for i in range(n)],
            stray=[round((bbs[i][3] - feet[i]) / ppu, 3) for i in range(n)])
        log.append(f"{key:24s} feet: body bottom above the ground line per frame (units) "
                   f"{' '.join(('=' if grounded[i] else '') + format((ground - feet[i]) / ppu, '.3f') for i in range(n))}"
                   f" ('=' snapped); parts below the body {[round((bbs[i][3] - feet[i]) / ppu, 3) for i in range(n)]}")
    else:
        cx = float(np.median([(b[0] + b[2]) / 2 for b in bbs]))
        cy = float(np.median([b[3] for b in bbs]))
        anchors = [(cx, cy)] * n
    extra = {}
    if "fire" in cfg:
        extra["fire"] = cfg["fire"]
    if cfg.get("weapon"):
        heads = [(m["cx"], m["cy"]) if m else None for m in meas["matches"]] if meas else [None] * n
        hips = [(ax, ay - 0.30 * ppu) for ax, ay in anchors]
        tip0 = barrel_tip(arrs[0], cfg["aim"], hips[0], ppu, heads[0])
        ties = []
        ang = barrel_angle(arrs[0], tip0[:2], cfg["aim"], ppu, ties)
        if ties[1] - ties[0] > 8.0 and ties[0] <= cfg["aim"] <= ties[1]:
            log.append(f"{key:24s} barrel fan {ties[0]:+.1f}..{ties[1]:+.1f} deg fits the drawing -> angle {cfg['aim']}"
                       f" (the fan's mean would be {ang:+.1f})")
            ang = float(cfg["aim"])
        mz = []
        for a, (ax, ay), hp, hd in zip(arrs, anchors, hips, heads):
            tx, ty = barrel_tip(a, ang, hp, ppu, hd)[:2]
            mz.append([round((tx - ax) / ppu, 3), round((ay - ty) / ppu, 3)])
        tops = [(ay - int(np.nonzero(opaque(a).any(axis=1))[0].min())) / ppu for a, (_ax, ay) in zip(arrs, anchors)]
        extra.update({"angle": round(ang, 1), "muzzle": mz, "fire": 1, "headTop": round(float(max(tops)), 3)})
        ANALYSIS.setdefault("crouch", {})[key] = dict(tops=tops, angle=ang)
        log.append(f"{key:24s} drawn barrel angle {ang:5.1f}  muzzle y {min(m[1] for m in mz):.3f}..{max(m[1] for m in mz):.3f}"
                   f"  headTop {max(tops):.3f} (per frame {' '.join(f'{t:.3f}' for t in tops)})")
    if "kick" in cfg:
        th = np.radians(cfg["kick"])
        foot = []
        for a, (ax, ay) in zip(arrs, anchors):
            ys, xs = np.nonzero(opaque(a))
            proj = xs * np.cos(th) - ys * np.sin(th)
            sel = proj >= proj.max() - 0.05 * ppu
            foot.append([round((float(np.median(xs[sel])) - ax) / ppu, 3), round((ay - float(np.median(ys[sel]))) / ppu, 3)])
        extra["foot"] = foot
    return anchors, extra, cfg["dur"]


ANALYSIS = {}


def scale_of(key, cfg, path, frames, log):
    layer = cfg["layer"]
    name = "foot" if layer == "legs" else "helmet"
    kind = {"legs": "legs", "torso": "torso", "full": "full"}[layer]
    ms = measure_frames(path, frames, name, kind)
    s, spread, used = robust_scale(ms, frames=cfg.get("measure"), max_rot=25 if layer == "legs" else None)
    ppu = REF_PPU * s * SIZE_CAL * FUDGE.get(key, 1.0)
    return ppu, dict(part=name, s=s, spread=spread, used=used, matches=ms, fudge=FUDGE.get(key, 1.0))


SIZE_CAL = 1.0


def calibrate(log):
    global SIZE_CAL
    SIZE_CAL = 1.0
    process([], only={"hero.legs.idle", "hero.torso.carbine.fwd"})
    h = ANALYSIS["hip_stand"] + ANALYSIS["torso_height"]["hero.torso.carbine.fwd"]
    SIZE_CAL = h / HEIGHT
    log.append(f"calibration: the anchor sprite measures {h:.3f} units at the scale of ref_split.png -> x{1 / SIZE_CAL:.4f}"
               f" so that it stands {HEIGHT} units")


def cut_frames(key, frames, anchors, k):
    imgs, anc = [], []
    for f, (ax, ay) in zip(frames, anchors):
        b = bbox(np.asarray(f))
        crop = grade(f, 'hero', name=key).crop(b)
        imgs.append(resize_rgba(crop, k))
        anc.append(((ax - b[0]) * k, (ay - b[1]) * k))
    return imgs, anc


def process(log, only=None):
    out = {}
    order = [k for k in ANIMS if ANIMS[k]["layer"] == "legs"] + [k for k in ANIMS if ANIMS[k]["layer"] != "legs"]
    for key in order:
        cfg = ANIMS[key]
        if only and key not in only:
            continue
        path = os.path.join(SRC, cfg["src"])
        if not os.path.exists(path):
            log.append(f"MISSING {key} ({cfg['src']})")
            continue
        frames = load(path)
        if cfg.get("weapon") and (cfg["layer"] == "full" or cfg.get("erase_marks")):
            frames, gone = (list(t) for t in zip(*[only_body(f) for f in frames]))
            if any(gone):
                log.append(f"{key:24s} detached marks erased (px per frame): {list(gone)}")
        ppu, meas = scale_of(key, cfg, path, frames, log)
        fn = {"legs": analyse_legs, "torso": analyse_torso, "full": analyse_full}[cfg["layer"]]
        anchors, extra, dur = fn(key, cfg, frames, ppu, log, meas)
        if cfg["layer"] == "torso":
            reach = [np.hypot(m["cx"] - ax, m["cy"] - ay) / ppu for m, (ax, ay) in zip(meas["matches"], anchors) if m]
            ANALYSIS.setdefault("torso_reach", {})[key] = float(np.median(reach))
        k = PPM / ppu
        imgs, anc = cut_frames(key, frames, anchors, k)
        if cfg["layer"] == "legs":
            ANALYSIS.setdefault("feet_row", {})[key] = [round((ay - im.height) / PPM * 48, 2)
                                                        for im, (_ax, ay) in zip(imgs, anc)]
            log.append(f"{key:24s} feet row px@48 drawn {ANALYSIS.get('feet_drawn', {}).get(key, '-')} "
                       f"packed {ANALYSIS['feet_row'][key]}")
        extra = {"loop": bool(cfg.get("loop", False)), **extra}
        out[key] = dict(imgs=imgs, anc=anc, extra=extra, dur=dur, ppu_src=ppu, meas=meas, frames=frames,
                        src_anchors=anchors)
        log.append(f"{key:24s} {meas['part']} s {meas['s']:.4f} (spread {meas['spread']:.3f}, {meas['used']} frames)"
                   f" -> {ppu:.1f} src px/unit, x{k:.4f}")
    return out


HAZ_REF = os.path.join(ROOT, "art-src", "haz", "ref")
MOUNT = {"hero.mount.idle": A(src="mount_idle.gif", dur=0.12), "hero.mount.fire": A(src="mount_fire.gif", dur=0.07)}
MOUNT_V1 = "mount_idle_v1.gif"
TURN_MAX, LIFT_MAX = 20.0, 32.0
MOUNT_GRIP = (332.0, 564.0)
DRAWN_STILL = (0.6, 3.5)
SHAFT_ROWS = (640, 714)
PLATE_X = 346
PLATE_ROWS = (376, 694)
POST_ROW, POST_X = 640, 486
GUN_PIVOT = (547.5, 605.0)
WAIST_X = 484
GUN_HALO = 5
REF_WEDGE = ((330, 410), (355, 386))


GLOVE_BOX = (346, 520, 386, 645)
_gun_cache = {}


def _their_gun():
    if "g" in _gun_cache:
        return [im.copy() for im in _gun_cache["g"][:2]] + [_gun_cache["g"][2]]
    alone = np.asarray(Image.open(os.path.join(HAZ_REF, "gun_alone.png")).convert("RGBA"))
    gf0 = np.asarray(Image.open(os.path.join(HAZ_REF, "gunner_f0.png")).convert("RGBA"))
    yy, xx = np.mgrid[0:alone.shape[0], 0:alone.shape[1]]
    al = alone[:, :, 3] > 128
    edge = np.full(alone.shape[0], 10 ** 6, np.float64)
    for y in range(*PLATE_ROWS):
        xs = np.nonzero(al[y, PLATE_X:])[0]
        if len(xs):
            edge[y] = PLATE_X + xs.min()
    gun_rows = (yy >= PLATE_ROWS[0]) & (yy < 688) & (xx >= edge[yy] - 3)
    gun_rows |= (yy >= 688) & (xx >= POST_X)
    x0, y0, x1, y1 = GLOVE_BOX
    his = (gf0[:, :, 3] > 128) & gun_rows & ~((xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1))
    g = alone.copy()
    g[his] = gf0[his]
    g[~(his | al)] = 0
    post = (yy >= POST_ROW) & (xx >= POST_X)
    front = g.copy()
    front[(xx < PLATE_X) | post] = 0
    fixed = g.copy()
    fixed[~post] = 0
    _gun_cache["g"] = (Image.fromarray(front), Image.fromarray(fixed), edge)
    return _their_gun()


def drawn_gun_motion(frames, log, key):
    a0 = opaque(np.asarray(frames[0]))
    cols = np.nonzero(a0.any(axis=0))[0]
    xr = int(cols.max())
    my = float(np.nonzero(a0[:, xr - 8:xr + 1].any(axis=1))[0].mean())
    box = (xr - 230, int(my - 80), min(a0.shape[1], xr + 3), int(my + 70))
    tmpl = frames[0].crop(box)
    c0 = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    f1, m1 = _feat(tmpl, 1), (np.asarray(tmpl)[:, :, 3] > 128).astype(np.float32)
    f2 = _feat(tmpl, 2)
    m2 = (np.asarray(tmpl.resize(f2.shape[1::-1], Image.BOX))[:, :, 3] > 128).astype(np.float32)
    out, raw = [], [(0.0, (0.0, 0.0))]
    for i, f in enumerate(frames):
        if i == 0:
            out.append((0.0, (0.0, 0.0), 1.0))
            continue
        co = _ncc(_feat(f, 2), [(1.0, r) + _variant(f2, m2, 1.0, r) for r in np.arange(-14, 14.1, 1.0)])
        _s, _1, r0, x, y, tw, th = co[0]
        cx, cy = (x + tw / 2) * 2, (y + th / 2) * 2
        win = (int(max(0, cx - 200)), int(max(0, cy - 140)), int(min(f.width, cx + 200)), int(min(f.height, cy + 140)))
        fi = _ncc(_feat(f.crop(win), 1), [(1.0, r) + _variant(f1, m1, 1.0, r) for r in r0 + np.arange(-1.5, 1.51, 0.25)])
        sc, _1, r, x, y, tw, th = fi[0]
        ci = (win[0] + x + tw / 2, win[1] + y + th / 2)
        px, py = rot_pt(c0[0], c0[1], GUN_PIVOT[0], GUN_PIVOT[1], r)
        d = (ci[0] - px, ci[1] - py)
        raw.append((float(r), d))
        if abs(r) < DRAWN_STILL[0] and np.hypot(*d) < DRAWN_STILL[1]:
            r, d = 0.0, (0.0, 0.0)
        r = float(np.clip(r, -TURN_MAX, TURN_MAX))
        d = (0.0, float(np.clip(d[1], -LIFT_MAX, 0.0)))
        out.append((r, d, float(sc)))
    log.append(f"{key:24s} her drawn gun per frame (turn deg/shift px): "
               + " ".join(f"{t:+.1f}/{dx:+.0f},{dy:+.0f}" for t, (dx, dy) in raw) + "; their gun: "
               + " ".join(f"{t:+.1f}/{dx:+.0f},{dy:+.0f}" for t, (dx, dy), _s in out)
               + f"; scores {min(s for *_x, s in out[1:]):.2f}..{max(s for *_x, s in out[1:]):.2f}")
    return out


def transplant(frame, her_scale, anchor, turn, shift, key, graded=True, ref_wedge=False, about=None):
    ax, ay = about or anchor
    W, H = frame.size
    if abs(her_scale - 1) > 1e-4:
        big = resize_rgba(frame, her_scale)
        f = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        paste(f, big, ax - ax * her_scale, ay - ay * her_scale)
    else:
        f = frame.copy()
    a = np.asarray(f).copy()
    front, fixed, edge = _their_gun()
    moved = abs(turn) > 0 or shift != (0.0, 0.0)
    if moved:
        front = front.rotate(turn, resample=Image.BICUBIC, center=GUN_PIVOT, translate=shift)
    lift = int(round(-shift[1]))
    if moved:
        s0, s1 = SHAFT_ROWS
        extra = int(np.ceil(60 * abs(np.sin(np.radians(turn))))) + 2
        p = fixed
        shaft = p.crop((0, s0, W, s1)).resize((W, s1 - s0 + lift + extra), Image.BICUBIC)
        fixed = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fixed.alpha_composite(p.crop((0, s1, W, H)), (0, s1))
        fixed.alpha_composite(shaft, (0, s0 - lift - extra))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    gx, gy = rot_pt(xx - shift[0], yy - shift[1], GUN_PIVOT[0], GUN_PIVOT[1], -turn) if moved else (xx, yy)
    gyi = np.clip(np.round(gy).astype(int), 0, len(edge) - 1)
    cut = (gy >= PLATE_ROWS[0]) & (gy < PLATE_ROWS[1]) & (gx >= edge[gyi])
    cut |= (gy >= PLATE_ROWS[1]) & (xx >= WAIST_X)
    gun = (np.asarray(front)[:, :, 3] > 128) | (np.asarray(fixed)[:, :, 3] > 128)
    halo = ndimage.binary_dilation(gun, structure=np.ones((3, 3), bool), iterations=GUN_HALO)
    cut |= halo & (gx >= PLATE_X - 2)
    if ref_wedge:
        for y0, x0 in REF_WEDGE:
            cut |= (gy >= y0) & (gy < PLATE_ROWS[1]) & (gx >= x0)
    a[cut] = 0
    her = grade(Image.fromarray(a), 'hero', name=key) if graded else Image.fromarray(a)
    her.alpha_composite(fixed)
    her.alpha_composite(front)
    return her


def mount_muzzles(frames, anchors, ppu):
    out = []
    for f, (ax, ay) in zip(frames, anchors):
        al = opaque(np.asarray(f))
        band = al[:int(ay - 0.25 * ppu)]
        cols = np.nonzero(band.any(axis=0))[0]
        xr = int(cols.max())
        rows = np.nonzero(band[:, max(0, xr - int(0.02 * ppu)):xr + 1].any(axis=1))[0]
        out.append([round((xr - ax) / ppu, 3), round((ay - float(rows.mean())) / ppu, 3)])
    return out


def process_mount(log):
    out = {}
    if not os.path.exists(os.path.join(HAZ_REF, "gun_alone.png")):
        log.append("mount: no VEH-HAZ references (art-src/haz/ref/gun_alone.png), skipped")
        return out
    for key, cfg in MOUNT.items():
        path = os.path.join(SRC, cfg["src"])
        if not os.path.exists(path):
            log.append(f"MISSING {key} ({cfg['src']})")
            continue
        frames = load(path)
        ref = json.load(open(os.path.join(HAZ_REF, "gunner_ref.json")))
        ag = tuple(ref["anchor_src"])
        ppu = ref["source_px_per_unit"]
        anchors = [ag] * len(frames)
        motion = drawn_gun_motion(frames, log, key)
        meas = measure_frames(path, frames, "helmet", "torso")
        s, spread, used = robust_scale(meas)
        ratio = REF_PPU * s * SIZE_CAL / ppu
        her_scale = float(np.clip(1.0 / ratio, 0.8, 1.2))
        gx_, gy_ = MOUNT_GRIP
        bottom = min(int(np.nonzero(opaque(np.asarray(f)).any(axis=1))[0].max()) for f in frames)
        if gy_ + (bottom - gy_) * her_scale < ag[1]:
            log.append(f"{key:24s} WARNING: scaled x{her_scale:.3f} her drawing stops above the deck row")
        comp = []
        for f, (turn, shift, _sc) in zip(frames, motion):
            c = transplant(f, her_scale, ag, turn, shift, key, about=MOUNT_GRIP)
            a = np.asarray(c).copy()
            a[int(round(ag[1])) + 1:] = 0
            a[:, :, 3] = np.where(a[:, :, 3] > 128, 255, 0)
            comp.append(Image.fromarray(a))
        heads = []
        for m in meas:
            if m and m["score"] >= 0.5:
                cx = gx_ + (m["cx"] - gx_) * her_scale
                top = gy_ + (m["cy"] - (132.5 - 29) * m["s"] - gy_) * her_scale
                hw = (TEMPLATES["helmet"]["box"][2] - TEMPLATES["helmet"]["box"][0]) * m["s"] * her_scale
                heads.append([round((cx - ag[0]) / ppu, 3), round((ag[1] - top) / ppu, 3), round(hw / ppu, 3)])
        head = [round(float(np.median([h[i] for h in heads])), 3) for i in range(3)] if heads else None
        mz = mount_muzzles(comp, anchors, ppu)
        extra = {"loop": True}
        if key.endswith("fire"):
            kicks = [i for i in range(1, len(mz)) if np.hypot(mz[i][0] - mz[0][0], mz[i][1] - mz[0][1]) > 0.05]
            fire = kicks[0] if kicks else 1
            extra.update(fire=fire, fireFrames=kicks or [fire], muzzle=mz[fire], muzzleF=mz)
        else:
            extra.update(muzzle=mz[0], muzzleF=mz)
        extra.update(head=head, headF=heads)
        k = ref["atlas_ppm"] / ppu
        imgs, anc = [], []
        for c in comp:
            b = bbox(np.asarray(c))
            imgs.append(resize_rgba(c.crop(b), k))
            anc.append(((ag[0] - b[0]) * k, (ag[1] - b[1]) * k))
        extra["size"] = [round(imgs[0].width / ref["atlas_ppm"], 3), round(imgs[0].height / ref["atlas_ppm"], 3)]
        ANALYSIS.setdefault("mount", {})[key] = dict(ratio=ratio, her_scale=her_scale, s=s, spread=spread, used=used,
                                                     head=head, motion=motion)
        out[key] = dict(imgs=imgs, anc=anc, extra=extra, dur=cfg["dur"], ppm=ref["atlas_ppm"], ppu_src=ppu,
                        frames=comp, src_anchors=anchors, meas=dict(part="helmet", s=s, spread=spread, used=used,
                                                                    matches=meas, fudge=1.0))
        log.append(f"{key:24s} helmet s {s:.4f} (spread {spread:.3f}, {used} frames): as drawn her helmet is x{ratio:.3f}"
                   f" of the layered heroine's at this canvas -> she is scaled x{her_scale:.3f} about her grip; head "
                   f"{head}; muzzle {extra['muzzle']}{', fire ' + str(extra['fire']) if 'fire' in extra else ''}")
    return out


def write_mount_ref(packed):
    path = os.path.join(SRC, MOUNT_V1)
    if not os.path.exists(path):
        return None
    ref = json.load(open(os.path.join(HAZ_REF, "gunner_ref.json")))
    ag = tuple(ref["anchor_src"])
    frames = load(path)
    s, _spread, _used = robust_scale(measure_frames(path, frames, "helmet", "torso"))
    ratio = REF_PPU * s * SIZE_CAL / ref["source_px_per_unit"]
    her_scale = float(np.clip(1.0 / ratio, 0.92, 1.08))
    c = transplant(frames[0], her_scale, ag, 0.0, (0.0, 0.0), "hero.mount.idle", graded=False, ref_wedge=True)
    a = np.asarray(c).copy()
    a[int(round(ag[1])) + 1:] = 0
    out = os.path.join(SRC, "mount_ref.png")
    Image.fromarray(a).save(out)
    print(f"mount_idle_v1: her helmet x{ratio:.3f} of the layered heroine's -> scaled x{her_scale:.3f} about the anchor")
    return out


CROUCH_FIX = {
    "carbine": dict(g=1.36, rise=0.02),
    "mg": dict(g=1.26, rise=None),
    "arc": dict(g=1.24, rise=None),
    "launcher": dict(g=1.22, rise=None),
}


def crouch_src(w):
    fix = os.path.join(SRC, f"crouch_{w}_fix.png")
    return os.path.basename(fix) if w in CROUCH_FIX and os.path.exists(fix) else f"crouch_{w}.gif"


def warp_body(f, anchor, head, g, ppu, pull=(0.0, 0.0), chin=0.22, rx=0.34, ry=0.27, r1=1.45):
    a = np.asarray(f).astype(np.float32)
    H, W = a.shape[:2]
    ax, ay = anchor
    hx, hy = head
    ex, ey = hx - 0.06 * ppu, hy + 0.02 * ppu
    cx, cy = hx + 0.02 * ppu, hy + chin * ppu
    tx = (g - 1) * (cx - ax) + pull[0] * ppu
    ty = (g - 1) * (cy - ay) + pull[1] * ppu

    def disp(qx, qy):
        d = np.sqrt(((qx - ex) / (rx * ppu)) ** 2 + ((qy - ey) / (ry * ppu)) ** 2)
        t = np.clip((r1 - d) / (r1 - 1.0), 0, 1)
        wgt = t * t * (3 - 2 * t)
        return wgt * tx + (1 - wgt) * (g - 1) * (qx - ax), wgt * ty + (1 - wgt) * (g - 1) * (qy - ay)

    Wo, Ho = int(np.ceil(W * g)), int(np.ceil(H * g))
    oy, ox = np.mgrid[0:Ho, 0:Wo].astype(np.float32)
    px, py = ox + ax * (1 - g), oy + ay * (1 - g)
    qx, qy = ax + (px - ax) / g, ay + (py - ay) / g
    for _ in range(40):
        dx, dy = disp(qx, qy)
        rx_, ry_ = qx + dx - px, qy + dy - py
        ex_, ey_ = disp(qx + 0.5, qy)
        fx_, fy_ = disp(qx, qy + 0.5)
        jxx, jyx = 1 + (ex_ - dx) * 2, (ey_ - dy) * 2
        jxy, jyy = (fx_ - dx) * 2, 1 + (fy_ - dy) * 2
        det = jxx * jyy - jxy * jyx
        sx, sy = (jyy * rx_ - jxy * ry_) / det, (-jyx * rx_ + jxx * ry_) / det
        k = np.minimum(1.0, 8.0 / np.maximum(np.hypot(sx, sy), 1e-6))
        qx, qy = qx - k * sx, qy - k * sy
    dx, dy = disp(qx, qy)
    res_ = np.hypot(qx + dx - px, qy + dy - py)
    res_[(qx < -2) | (qy < -2) | (qx > W + 1) | (qy > H + 1)] = 0
    assert float(res_.max()) < 0.05, f"warp inversion did not converge ({float(res_.max()):.3f} px)"
    pm = a.copy()
    pm[:, :, :3] *= pm[:, :, 3:4] / 255.0
    out = np.stack([ndimage.map_coordinates(pm[:, :, c], [qy, qx], order=1, mode="constant", cval=0) for c in range(4)],
                   axis=2)
    al = out[:, :, 3:4]
    rgb = np.where(al > 1, out[:, :, :3] * 255.0 / np.maximum(al, 1), 0)
    res = np.concatenate([rgb, np.where(al > 128, 255, 0)], axis=2).clip(0, 255).astype(np.uint8)
    return Image.fromarray(res, "RGBA"), (ax * g, ay * g)


def write_crouch_fix(log, only=None):
    out = []
    for w, fx in CROUCH_FIX.items():
        if only and w not in only:
            continue
        key = f"hero.crouch.{w}"
        cfg = dict(ANIMS[key], src=f"crouch_{w}.gif")
        path = os.path.join(SRC, cfg["src"])
        if not os.path.exists(path):
            continue
        frames = load(path)
        ppu, meas = scale_of(key, cfg, path, frames, log)
        anchors, _extra, _dur = analyse_full(key, cfg, frames, ppu, [], meas)
        ms = meas["matches"]
        y0 = ms[0]["cy"] - anchors[0][1]
        ims = []
        for i, (f, m) in enumerate(zip(frames, ms)):
            rise = (y0 - (m["cy"] - anchors[i][1])) / ppu * fx["g"]
            hold = max(0.0, rise - fx["rise"]) if fx.get("rise") is not None else 0.0
            im, _a = warp_body(f, anchors[i], (m["cx"], m["cy"]), fx["g"], ppu, pull=(0.0, hold))
            ims.append(clean(im))
        p = os.path.join(SRC, f"crouch_{w}_fix.png")
        ims[0].save(p, format="PNG", save_all=True, append_images=ims[1:], duration=90, loop=0, disposal=0, blend=0)
        back = load(p)
        assert all(np.array_equal(np.asarray(x), np.asarray(y)) for x, y in zip(back, ims)), "APNG round trip"
        log.append(f"{key:24s} body grown x{fx['g']} about the feet, head kept (rise cap {fx.get('rise')}) -> {p}")
        out.append(p)
    return out


CROUCH_REF = {"shotgun": dict(g=1.26, pull=(0.03, 0.02)), "launcher": dict(g=1.33, pull=(0.03, 0.02))}


def write_crouch_ref(log):
    out = []
    for w, fx in CROUCH_REF.items():
        key = f"hero.crouch.{w}"
        src = f"crouch_{w}_v1.gif" if os.path.exists(os.path.join(SRC, f"crouch_{w}_v1.gif")) else f"crouch_{w}.gif"
        path = os.path.join(SRC, src)
        frames = load(path)
        m = measure_frames(path, frames, "helmet", "full")[0]
        ppu = REF_PPU * m["s"] * SIZE_CAL
        anchors, _e, _d = analyse_full(key, dict(ANIMS[key], src=src), frames[:1], ppu, [], {"matches": [m]})
        im, (ax, ay) = warp_body(frames[0], anchors[0], (m["cx"], m["cy"]), fx["g"], ppu, pull=fx["pull"])
        im = clean(im)
        b = bbox(np.asarray(im))
        pad = int(0.12 * ppu)
        canvas = Image.new("RGBA", (b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad), ANCHOR_BG)
        paste(canvas, im.crop(b), pad, pad)
        p = os.path.join(SRC, f"crouch_ref_{w}.png")
        canvas.convert("RGB").save(p)
        log.append(f"{key:24s} reference from {src} frame 0: body x{fx['g']}, head pulled {fx['pull']} u -> {p} "
                   f"(top {(ay - b[1]) / ppu:.3f} u above the feet)")
        out.append(p)
    return out


def fits(items):
    sh = Sheet("probe")
    rects = [(k, i, f) for k, frames, _a, _p, _d, _e in items for i, f in enumerate(frames)]
    _pos, W, H = sh.layout(rects, 2048)
    if H > MAX_SHEET:
        _pos, W, H = sh.layout(rects, MAX_SHEET)
    return W <= MAX_SHEET and H <= MAX_SHEET


def pack_sheets(name, items, anims, sheets):
    groups = [items]
    while not all(fits(g) for g in groups):
        nxt = []
        for g in groups:
            nxt += [g] if fits(g) or len(g) == 1 else [g[:len(g) // 2], g[len(g) // 2:]]
        groups = nxt
    names = []
    for gi, g in enumerate(groups):
        sname = name if gi == 0 else f"{name}{'bcdefg'[gi - 1]}"
        sh = Sheet(sname)
        for it in g:
            sh.add(*it)
        sheets[sname] = sh.pack(anims)
        names.append(sname)
    for suf in "bcdefg"[len(groups) - 1:]:
        for half in ("", "@half"):
            p = os.path.join(ATLAS_DIR, f"{name}{suf}{half}.webp")
            if os.path.exists(p):
                os.remove(p)
    return names


def write_atlas(packed, log):
    anims, sheets = {}, {}
    legacy = json.load(open(os.path.join(LEGACY, "hero_v1.json")))
    for suf in ("", "@half"):
        src = Image.open(os.path.join(LEGACY, f"hero_v1{suf}.webp")).convert("RGBA")
        graded = grade(src, 'hero', name="hero.legacy")
        if graded is src:
            shutil.copyfile(os.path.join(LEGACY, f"hero_v1{suf}.webp"), os.path.join(ATLAS_DIR, f"hero{suf}.webp"))
        else:
            graded.save(os.path.join(ATLAS_DIR, f"hero{suf}.webp"), "WEBP", quality=92, method=6, exact=True)
    sheets.update(legacy["sheets"])
    for k, v in legacy["anims"].items():
        if k not in packed:
            anims[k] = v
    items = []
    for key in list(ANIMS) + list(MOUNT):
        if key not in packed:
            continue
        p = packed[key]
        items.append((key, p["imgs"], p["anc"], p.get("ppm", PPM), p["dur"], p["extra"]))
    crouch = [it for it in items if it[0].startswith("hero.crouch.")]
    if crouch and not fits(items):
        items = [it for it in items if not it[0].startswith("hero.crouch.")]
        names = pack_sheets("hero2", items, anims, sheets) + pack_sheets("hero3", crouch, anims, sheets)
    else:
        names = pack_sheets("hero2", items, anims, sheets)
        for half in ("", "@half"):
            p = os.path.join(ATLAS_DIR, f"hero3{half}.webp")
            if os.path.exists(p):
                os.remove(p)
    order =list(legacy["anims"]) + [k for k in list(ANIMS) + list(MOUNT) if k not in legacy["anims"]]
    doc = {"sheets": sheets, "anims": {k: anims[k] for k in order if k in anims}}
    with open(JSON_PATH, "w") as f:
        json.dump(doc, f, separators=(",", ":"))
    log.append(f"hero.json: sheets {sheets} (layered set on {names})")


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def paste(dst, im, x, y):
    x, y = int(round(x)), int(round(y))
    sx0, sy0 = max(0, -x), max(0, -y)
    dx0, dy0 = max(0, x), max(0, y)
    w = min(im.width - sx0, dst.width - dx0)
    h = min(im.height - sy0, dst.height - dy0)
    if w > 0 and h > 0:
        dst.alpha_composite(im.crop((sx0, sy0, sx0 + w, sy0 + h)), (dx0, dy0))


_scache = {}


def sprite(packed, key, i, ppu):
    ck = (key, i, round(ppu, 3))
    if ck not in _scache:
        p = packed[key]
        i = min(i, len(p["imgs"]) - 1)
        s = ppu / PPM
        ax, ay = p["anc"][i]
        _scache[ck] = (resize_rgba(p["imgs"][i], s), (ax * s, ay * s))
    return _scache[ck]


def rot_pt(px, py, cx, cy, deg):
    t = np.radians(deg)
    dx, dy = px - cx, py - cy
    return cx + dx * np.cos(t) + dy * np.sin(t), cy - dx * np.sin(t) + dy * np.cos(t)


def compose(packed, legs, li, torso, ti, ppu, rot=0.0, W=None, H=None, foot=None, pivot=None):
    W = W or int(3.0 * ppu)
    H = H or int(2.6 * ppu)
    fx, fy = foot or (1.1 * ppu, H - 0.35 * ppu)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lim, (lax, lay) = sprite(packed, legs, li, ppu)
    paste(img, lim, fx - lax, fy - lay)
    hip = packed[legs]["extra"]["hip"][min(li, len(packed[legs]["extra"]["hip"]) - 1)]
    hx, hy = fx + hip[0] * ppu, fy - hip[1] * ppu
    pts = {"feet": (fx, fy), "hip": (hx, hy)}
    if torso:
        te = packed[torso]["extra"]
        tim, (tax, tay) = sprite(packed, torso, ti, ppu)
        sh = pivot or te.get("shoulder", PIVOT)
        px, py = hx + sh[0] * ppu, hy - sh[1] * ppu
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        paste(layer, tim, hx - tax, hy - tay)
        if abs(rot) > 0.01:
            layer = layer.rotate(rot, resample=Image.BICUBIC, center=(px, py))
        img.alpha_composite(layer)
        pts["pivot"] = (px, py)
        if "muzzle" in te:
            m = te["muzzle"][min(ti, len(te["muzzle"]) - 1)]
            pts["muzzle"] = rot_pt(hx + m[0] * ppu, hy - m[1] * ppu, px, py, rot)
            pts["angle"] = te["angle"] + rot
        if "hand" in te:
            pts["hand"] = rot_pt(hx + te["hand"][0] * ppu, hy - te["hand"][1] * ppu, px, py, rot)
    return img, pts


def full_sprite(packed, key, i, ppu, W=None, H=None, foot=None):
    W = W or int(3.0 * ppu)
    H = H or int(2.6 * ppu)
    fx, fy = foot or (1.1 * ppu, H - 0.35 * ppu)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im, (ax, ay) = sprite(packed, key, i, ppu)
    paste(img, im, fx - ax, fy - ay)
    pts = {"feet": (fx, fy)}
    mz = packed[key]["extra"].get("muzzle")
    if isinstance(mz, list) and mz and isinstance(mz[0], list):
        m = mz[min(i, len(mz) - 1)]
        pts["muzzle"] = (fx + m[0] * ppu, fy - m[1] * ppu)
    return img, pts


def screen_outline(im, width=1.5, rim=(250, 236, 200), rim_w=1.2, rim_a=0.35):
    pad = int(np.ceil(width + rim_w)) + 2
    a = np.zeros((im.height + 2 * pad, im.width + 2 * pad, 4), np.uint8)
    a[pad:pad + im.height, pad:pad + im.width] = np.asarray(im)
    dist = ndimage.distance_transform_edt(a[:, :, 3] < 128)
    out = Image.new("RGBA", (a.shape[1], a.shape[0]), (0, 0, 0, 0))
    for w, col, al in ((width + rim_w, rim, rim_a), (width, INK, 1.0)):
        ring = np.zeros_like(a)
        ring[:, :, :3] = col
        ring[:, :, 3] = (np.clip(w + 0.5 - dist, 0, 1) * 255 * al).astype(np.uint8)
        out.alpha_composite(Image.fromarray(ring))
    out.alpha_composite(Image.fromarray(a))
    return out.crop((pad, pad, pad + im.width, pad + im.height))


def mark(d, p, col, r=3, w=2):
    x, y = p
    d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=w)


def cross(d, p, col, r=5, w=1):
    x, y = p
    d.line([(x - r, y), (x + r, y)], fill=col, width=w)
    d.line([(x, y - r), (x, y + r)], fill=col, width=w)


def backdrop(W, H, gy, kind="sand"):
    if kind == "sand":
        g = Image.new("RGBA", (W, H), (226, 210, 176, 255))
        ImageDraw.Draw(g).rectangle([0, gy, W, H], fill=(196, 172, 132, 255))
        return g
    kf = Image.open(os.path.join(ROOT, "concept", "07-forest-v2-keyframe.png")).convert("RGBA")
    top = kf.crop((1500, 820, 2560, 1180)).resize((W, gy), Image.LANCZOS)
    bot = kf.crop((900, 1250, 2560, 1440)).resize((W, max(1, H - gy)), Image.LANCZOS)
    out = Image.new("RGBA", (W, H))
    out.paste(top, (0, 0))
    out.paste(bot, (0, gy))
    return out


PHONE = ((63, "portrait 63 px"), (86, "landscape 86 px"))
WEAPONS = ("carbine", "mg", "shotgun", "launcher", "arc")
LEGS_SHOW = (("idle", 0), ("run", 2), ("air", 4), ("crouch", 0))


def save_png(im, name):
    os.makedirs(PREVIEW, exist_ok=True)
    p = os.path.join(PREVIEW, name)
    im.convert("RGB").save(p)
    return p


def save_gif(frames, name, ms):
    os.makedirs(PREVIEW, exist_ok=True)
    p = os.path.join(PREVIEW, name)
    pal = [f.convert("RGB").quantize(colors=255, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG) for f in frames]
    pal[0].save(p, save_all=True, append_images=pal[1:], duration=ms, loop=0, disposal=1, optimize=False)
    return p


def torso_sets(packed):
    return [f"hero.torso.{w}.{s}" for w in WEAPONS for s in ("fwd", "up") if f"hero.torso.{w}.{s}" in packed]


def preview_composites(packed):
    legs = [(f"hero.legs.{n}", f) for n, f in LEGS_SHOW if f"hero.legs.{n}" in packed]
    tors = torso_sets(packed) + (["hero.torso.throw"] if "hero.torso.throw" in packed else [])
    if not legs or not tors:
        return None
    blocks = []
    for px, label in PHONE + ((258, "3x landscape (258 px), no outline"),):
        ppu = px / HEIGHT
        cw, ch = int(1.55 * ppu), int(2.05 * ppu)
        lab_w = 120
        W = lab_w + len(tors) * cw
        H = 40 + len(legs) * ch
        for bg in (("forest", "sand") if px < 200 else ("sand",)):
            blk = Image.new("RGBA", (W, H), (34, 30, 40, 255))
            d = ImageDraw.Draw(blk)
            d.text((6, 4), f"{label} on {bg}", fill=(240, 230, 210, 255), font=font(13))
            for ci, t in enumerate(tors):
                d.text((lab_w + ci * cw + 2, 21 + (ci % 2) * 9 if px < 100 else 22), t.replace("hero.torso.", ""),
                       fill=(200, 196, 180, 255), font=font(9 if px < 100 else 14))
            for ri, (lk, lf) in enumerate(legs):
                d.text((6, 40 + ri * ch + ch // 2), lk.replace("hero.", ""), fill=(200, 196, 180, 255), font=font(12))
                for ci, t in enumerate(tors):
                    gy = int(ch * 0.86)
                    cell = backdrop(cw, ch, gy, bg)
                    fig, _pts = compose(packed, lk, lf, t, 0, ppu, W=cw, H=ch, foot=(cw * 0.42, gy))
                    if px < 200:
                        fig = screen_outline(fig, 1.5)
                    cell.alpha_composite(fig)
                    blk.paste(cell, (lab_w + ci * cw, 40 + ri * ch))
            blocks.append(blk)
    ppu = 86 / HEIGHT
    sil = [t for t in tors if t.endswith(".fwd") or t.endswith(".up")]
    if sil and "hero.legs.idle" in packed:
        cw, ch = int(1.55 * ppu), int(2.05 * ppu)
        blk = Image.new("RGBA", (120 + len(sil) * cw, ch + 22), (226, 210, 176, 255))
        d = ImageDraw.Draw(blk)
        d.text((6, 4), "silhouettes, 86 px", fill=(40, 30, 40, 255), font=font(13))
        for ci, t in enumerate(sil):
            fig, _pts = compose(packed, "hero.legs.idle", 0, t, 0, ppu, W=cw, H=ch, foot=(cw * 0.42, int(ch * 0.86)))
            a = np.asarray(fig).copy()
            a[:, :, :3] = (34, 26, 44)
            blk.alpha_composite(Image.fromarray(a), (120 + ci * cw, 22))
        blocks.append(blk)
    W = max(b.width for b in blocks)
    sheet = Image.new("RGBA", (W, sum(b.height + 8 for b in blocks)), (20, 18, 24, 255))
    y = 0
    for b in blocks:
        sheet.paste(b, (0, y))
        y += b.height + 8
    return save_png(sheet, "hero2_composites.png")


def flash_shape(d, p, ang, length, col=(255, 236, 140, 255)):
    t = np.radians(ang)
    x, y = p
    ex, ey = x + np.cos(t) * length, y - np.sin(t) * length
    nx, ny = -np.sin(t) * length * 0.22, -np.cos(t) * length * 0.22
    d.polygon([(x + nx, y + ny), (ex, ey), (x - nx, y - ny)], fill=col)


def ground_strip(img, gy, ppu, offset):
    d = ImageDraw.Draw(img)
    d.rectangle([0, gy, img.width, img.height], fill=(196, 172, 132, 255))
    k = -int(np.floor(offset / 0.5)) - 1
    while True:
        x = (k * 0.5 + offset) * ppu
        if x > img.width:
            break
        if x > -10:
            d.line([(x, gy + 2), (x - 6, gy + 10)], fill=(150, 126, 96, 255), width=2)
        k += 1


RATE = {"carbine": 7.0, "mg": 15.0, "shotgun": 1.8, "launcher": 1.3, "arc": 4.0}
FLASH_LEN = {"carbine": 0.45, "mg": 0.6, "shotgun": 0.8, "launcher": 0.6, "arc": 1.6}


def arc_shape(d, p, ang, length, seed):
    rng = np.random.default_rng(seed)
    t = np.radians(ang)
    ux, uy, nx, ny = np.cos(t), -np.sin(t), np.sin(t), np.cos(t)
    pts = [p]
    for k in range(1, 9):
        u = length * k / 8
        j = rng.uniform(-1, 1) * length * 0.06
        pts.append((p[0] + ux * u + nx * j, p[1] + uy * u + ny * j))
    d.line(pts, fill=(120, 220, 255, 255), width=5)
    d.line(pts, fill=(240, 252, 255, 255), width=2)


def torso_frame(packed, key, weapon, t_since_shot, firing_for):
    p = packed[key]
    n = len(p["imgs"])
    dur = p["dur"]
    if weapon == "mg":
        if t_since_shot < 0.12:
            return 1 + int(firing_for / dur) % 4
        k = int((t_since_shot - 0.12) / dur)
        return 5 + k if 5 + k < n else 0
    k = 1 + int(t_since_shot / dur)
    return k if k < n else 0


def preview_run_fire(packed, weapon):
    key = f"hero.torso.{weapon}.fwd"
    if key not in packed or "hero.legs.run" not in packed:
        return None
    ppu = 258 / HEIGHT
    W, H = int(3.6 * ppu), int(2.3 * ppu)
    gy = int(H - 0.3 * ppu)
    legs = packed["hero.legs.run"]
    nl, ld = len(legs["imgs"]), legs["dur"]
    loops = 4
    step = 0.02
    frames = []
    T = nl * ld * loops
    t = 0.0
    while t < T - 1e-9:
        loop = int(t / (nl * ld))
        li = int(t / ld) % nl
        shot_t = (t % (1.0 / RATE[weapon]))
        ti = torso_frame(packed, key, weapon, shot_t, t)
        img = Image.new("RGBA", (W, H), (226, 210, 176, 255))
        ground_strip(img, gy, ppu, -(t * RUN_SPEED) % 0.5)
        fig, pts = compose(packed, "hero.legs.run", li, key, ti, ppu, W=W, H=H, foot=(1.2 * ppu, gy))
        fig = screen_outline(fig, 4.5)
        img.alpha_composite(fig)
        d = ImageDraw.Draw(img)
        if weapon == "arc" and shot_t < 0.12 and "muzzle" in pts:
            arc_shape(d, pts["muzzle"], pts["angle"], FLASH_LEN[weapon] * ppu, int(t / 0.04))
        elif shot_t < step and "muzzle" in pts:
            flash_shape(d, pts["muzzle"], pts["angle"], FLASH_LEN[weapon] * ppu)
        if loop % 2 == 1 and "muzzle" in pts:
            mark(d, pts["muzzle"], (0, 200, 255, 255), 5, 2)
            cross(d, pts["hip"], (230, 40, 120, 255), 6, 2)
        d.text((8, 6), f"legs.run + torso.{weapon}.fwd at {RATE[weapon]:g}/s; muzzle and hip marked on alternate "
               f"loops", fill=(60, 40, 50, 255), font=font(14))
        frames.append(img)
        t += step
    return save_gif(frames, f"hero2_run_fire_{weapon}.gif", int(step * 1000))


def grenade(d, x, y, r):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(92, 112, 60, 255), outline=(30, 34, 24, 255), width=2)


def preview_throw(packed, air):
    if "hero.torso.throw" not in packed or ("hero.legs.air" if air else "hero.legs.run") not in packed:
        return None
    ppu = (258 if not air else 200) / HEIGHT
    W, H = int((5.2 if not air else 6.0) * ppu), int((4.6 if not air else 7.4) * ppu)
    gy = int(H - 0.3 * ppu)
    th = packed["hero.torso.throw"]
    fire, tdur, nt = th["extra"]["fire"], th["dur"], len(th["imgs"])
    legs_key = "hero.legs.air" if air else "hero.legs.run"
    lg = packed[legs_key]
    step = 0.02
    t_throw0 = 0.12 if air else 0.15
    T = 1.3
    g_pos = None
    trail = []
    frames = []
    t = 0.0
    while t < T:
        img = Image.new("RGBA", (W, H), (226, 210, 176, 255))
        ground_strip(img, gy, ppu, -(t * RUN_SPEED) % 0.5)
        if air:
            ty = 0.36
            if t < ty:
                yh = 15.0 * t - 0.5 * 41.7 * t * t
            else:
                yh = 2.7 - 0.5 * 41.7 * 1.5 * (t - ty) ** 2
            yh = max(0.0, yh)
            tland = ty + np.sqrt(2.7 / (0.5 * 41.7 * 1.5))
            phase = min(0.999, t / tland)
            li = min(len(lg["imgs"]) - 1, int(phase * len(lg["imgs"])))
            if yh <= 0 and t > ty:
                li = len(lg["imgs"]) - 1
        else:
            yh = 0.0
            li = int(t / lg["dur"]) % len(lg["imgs"])
        tt = t - t_throw0
        ti = min(nt - 1, int(tt / tdur)) if tt >= 0 else None
        foot = (1.2 * ppu, gy - yh * ppu)
        if ti is None or tt >= nt * tdur:
            key = "hero.torso.carbine.fwd" if "hero.torso.carbine.fwd" in packed else None
            fig, pts = compose(packed, legs_key, li, key, 0, ppu, W=W, H=H, foot=foot)
        else:
            fig, pts = compose(packed, legs_key, li, "hero.torso.throw", ti, ppu, W=W, H=H, foot=foot)
            if ti == fire and g_pos is None:
                hx, hy = pts["hand"]
                g_pos = [(hx - foot[0]) / ppu, (foot[1] - hy) / ppu + yh, 7.5 - RUN_SPEED, 9.5]
                trail.append((hx, hy))
        img.alpha_composite(screen_outline(fig, 4.5))
        d = ImageDraw.Draw(img)
        if g_pos is not None:
            gx, gyu = 1.2 * ppu + g_pos[0] * ppu, gy - g_pos[1] * ppu
            trail.append((gx, gyu))
            for a, b in zip(trail, trail[1:]):
                d.line([a, b], fill=(120, 90, 70, 255), width=1)
            grenade(d, gx, gyu, 0.07 * ppu)
            if len(trail) == 2:
                mark(d, trail[0], (230, 40, 120, 255), 7, 2)
            g_pos[0] += g_pos[2] * step
            g_pos[1] += g_pos[3] * step
            g_pos[3] -= 24.0 * step
            if g_pos[1] < 0.07:
                g_pos[1], g_pos[3] = 0.07, 0.0
        if ti is not None and ti <= fire and "hand" in pts:
            mark(d, pts["hand"], (230, 40, 120, 255), 4, 2)
        d.text((8, 6), f"{'legs.air' if air else 'legs.run'} + torso.throw; release frame {fire}, grenade from the "
               f"hand point", fill=(60, 40, 50, 255), font=font(14))
        frames.append(img)
        t += step
    return save_gif(frames, "hero2_air_throw.gif" if air else "hero2_run_throw.gif", int(step * 1000))


def preview_aim_sweep(packed, pivot=None, name="hero2_aim_sweep.gif"):
    sets = [(k, lo, hi) for k, lo, hi in (("hero.torso.carbine.fwd", -15, 25), ("hero.torso.carbine.up", 30, 80))
            if k in packed]
    if not sets or "hero.legs.idle" not in packed:
        return None
    ppu = 258 / HEIGHT
    W, H = int(2.6 * ppu) * len(sets), int(2.5 * ppu)
    gy = int(H - 0.3 * ppu)
    frames = []
    n = 40
    for i in range(n):
        u = 0.5 - 0.5 * np.cos(2 * np.pi * i / n)
        img = Image.new("RGBA", (W, H), (226, 210, 176, 255))
        ImageDraw.Draw(img).rectangle([0, gy, W, H], fill=(196, 172, 132, 255))
        for si, (k, lo, hi) in enumerate(sets):
            aim = lo + (hi - lo) * u
            ang = packed[k]["extra"]["angle"]
            rot = float(np.clip(aim - ang, -25, 25))
            cw = int(2.6 * ppu)
            fig, pts = compose(packed, "hero.legs.idle", 0, k, 0, ppu, rot=rot, W=cw, H=H, foot=(0.9 * ppu, gy),
                               pivot=pivot)
            fig = screen_outline(fig, 4.5)
            img.alpha_composite(fig, (si * cw, 0))
            d = ImageDraw.Draw(img)
            mx, my = pts["muzzle"]
            mx += si * cw
            t = np.radians(pts["angle"])
            d.line([(mx, my), (mx + np.cos(t) * 0.9 * ppu, my - np.sin(t) * 0.9 * ppu)], fill=(0, 160, 230, 255), width=2)
            mark(d, (mx, my), (0, 200, 255, 255), 5, 2)
            px, py = pts["pivot"]
            cross(d, (px + si * cw, py), (230, 40, 120, 255), 6, 2)
            d.text((si * cw + 8, 6), f"{k.replace('hero.torso.', '')}: aim {aim:5.1f} (drawn {ang:.0f}, turn {rot:+.0f})",
                   fill=(60, 40, 50, 255), font=font(14))
        frames.append(img)
    return save_gif(frames, name, 60)


def preview_scale_sheet(packed):
    P = 110.0
    hs = ANALYSIS.get("hip_stand", 0.8)
    th = ANALYSIS.get("torso_height", {}).get("hero.torso.carbine.fwd", HEIGHT - hs)
    top_u = hs + th
    keys = [k for k in ANIMS if k in packed]
    label_w = 300
    cell = int(1.75 * P)
    rowh = int(2.25 * P)
    W = label_w + 8 * cell
    sheet = Image.new("RGBA", (W, rowh * len(keys)), (228, 214, 184, 255))
    d = ImageDraw.Draw(sheet)
    helm_u = (TEMPLATES["helmet"]["box"][2] - TEMPLATES["helmet"]["box"][0]) / REF_PPU
    for ri, key in enumerate(keys):
        p = packed[key]
        cfg = ANIMS[key]
        y0 = ri * rowh
        gy = y0 + int(1.95 * P)
        if ri % 2:
            d.rectangle([0, y0, W, y0 + rowh], fill=(220, 205, 174, 255))
        for yy, col in ((gy, (120, 80, 60, 255)), (gy - hs * P, (200, 60, 120, 255)), (gy - top_u * P, (40, 110, 200, 255)),
                        (gy - HEIGHT * P, (40, 110, 200, 90))):
            d.line([(label_w - 20, yy), (W, yy)], fill=col, width=1)
        m = p["meas"]
        lines = [key, f"{m['part']} scale {m['s']:.3f} (spread {m['spread'] * 100:.1f}%, {m['used']}/8 frames)",
                 f"-> {p['ppu_src']:.0f} src px/unit  fudge {m['fudge']}"]
        if cfg["layer"] == "torso":
            th_ = ANALYSIS["torso_height"].get(key, 0)
            ref_ = ANALYSIS["torso_height"].get("hero.torso.carbine.fwd", th_)
            rr = ANALYSIS["torso_reach"].get(key, 0)
            rref = ANALYSIS["torso_reach"].get("hero.torso.carbine.fwd", rr)
            lines.append(f"hip->top {th_:.3f} u = {th_ / ref_:.3f} x anchor")
            lines.append(f"helmet->hip {rr:.3f} u = {rr / rref:.3f} x anchor")
            if "angle" in p["extra"]:
                lines.append(f"drawn angle {p['extra']['angle']}")
        if cfg["layer"] == "legs":
            hy = [h[1] for h in p["extra"]["hip"]]
            le = ANALYSIS["leg_extent"].get(key, 0)
            ref_ = ANALYSIS["leg_extent"].get("hero.legs.idle", le)
            lines.append(f"hip y {min(hy):.2f}..{max(hy):.2f} u  dur {p['dur']}")
            lines.append(f"leg extent {le:.3f} u = {le / ref_:.3f} x idle")
            fr_ = ANALYSIS.get("feet_row", {}).get(key)
            if fr_:
                lines.append("feet row px@48: " + " ".join(f"{v:.1f}" for v in fr_))
            if "stride" in p["extra"]:
                lines.append(f"stride {p['extra']['stride']} u/loop")
        for li, t in enumerate(lines):
            d.text((8, y0 + 8 + li * 17), t, fill=(50, 30, 40, 255), font=font(14 if li == 0 else 12))
        n = len(p["imgs"])
        for i in range(n):
            cx = label_w + i * cell + int(0.62 * P)
            if cfg["layer"] == "torso":
                fig, pts = compose(packed, "hero.legs.idle", 0, key, i, P, W=cell, H=rowh, foot=(int(0.62 * P), gy - y0)) \
                    if "hero.legs.idle" in packed else (None, None)
            elif cfg["layer"] == "legs":
                fig, pts = compose(packed, key, i, None, 0, P, W=cell, H=rowh, foot=(int(0.62 * P), gy - y0))
            else:
                fig, pts = full_sprite(packed, key, i, P, W=cell, H=rowh, foot=(int(0.62 * P), gy - y0))
            if fig is None:
                continue
            sheet.alpha_composite(fig, (cx - int(0.62 * P), y0))
            dd = ImageDraw.Draw(sheet)
            off = (cx - int(0.62 * P), y0)
            cross(dd, (pts["feet"][0] + off[0], pts["feet"][1] + off[1]), (20, 120, 220, 255), 6, 2)
            if "hip" in pts and cfg["layer"] != "full":
                cross(dd, (pts["hip"][0] + off[0], pts["hip"][1] + off[1]), (230, 40, 120, 255), 6, 2)
            if "muzzle" in pts:
                mark(dd, (pts["muzzle"][0] + off[0], pts["muzzle"][1] + off[1]), (0, 200, 255, 255), 4, 2)
            if "hand" in pts and i == p["extra"].get("fire"):
                mark(dd, (pts["hand"][0] + off[0], pts["hand"][1] + off[1]), (230, 40, 120, 255), 5, 2)
            if "pivot" in pts:
                cross(dd, (pts["pivot"][0] + off[0], pts["pivot"][1] + off[1]), (120, 60, 200, 255), 4, 1)
            mt = m["matches"][i] if i < len(m["matches"]) else None
            if mt:
                sax, say = p["src_anchors"][i]
                k = P / p["ppu_src"]
                if cfg["layer"] == "torso":
                    hip = packed["hero.legs.idle"]["extra"]["hip"][0]
                    bx = off[0] + pts["feet"][0] + hip[0] * P + (mt["cx"] - sax) * k
                    by = off[1] + pts["feet"][1] - hip[1] * P + (mt["cy"] - say) * k
                else:
                    bx = off[0] + pts["feet"][0] + (mt["cx"] - sax) * k
                    by = off[1] + pts["feet"][1] + (mt["cy"] - say) * k
                tb = TEMPLATES[m["part"]]["box"]
                half = (tb[2] - tb[0]) / REF_PPU / SIZE_CAL * P / 2
                col = (0, 150, 90, 255) if mt["score"] >= 0.55 else (220, 60, 40, 255)
                dd.line([(bx - half, by - 0.13 * P), (bx + half, by - 0.13 * P)], fill=col, width=2)
                dd.line([(bx - half, by - 0.17 * P), (bx - half, by - 0.09 * P)], fill=col, width=2)
                dd.line([(bx + half, by - 0.17 * P), (bx + half, by - 0.09 * P)], fill=col, width=2)
            dd.text((cx - 20, gy + 6), f"{i}", fill=(50, 30, 40, 255), font=font(12))
    d.text((W - 520, 6), "lines: ground / standing hip (pink) / helmet top of the idle composite (blue) / 1.55 (faint)",
           fill=(50, 30, 40, 255), font=font(12))
    return save_png(sheet, "hero2_scale_sheet.png")


CROUCH_LINES = ((1.0, (200, 200, 200, 255), "y 1.0"), ("headTop", (80, 210, 110, 255), "headTop"),
                ("bullet", (235, 60, 50, 255), "nest bullet = headTop + 0.12"))


def crouch_lines(d, x0, x1, gy, ppu, head_top, w=1):
    for v, col, _lab in CROUCH_LINES:
        u = 1.0 if v == 1.0 else head_top + (0.12 if v == "bullet" else 0.0)
        y = gy - u * ppu
        d.line([(x0, y), (x1, y)], fill=col, width=w)


def preview_crouch(packed):
    keys = [f"hero.crouch.{w}" for w in WEAPONS if f"hero.crouch.{w}" in packed]
    if not keys:
        return []
    blocks = []
    for (px, label), bg in [(p, b) for p in PHONE for b in ("forest", "sand")]:
        ppu = px / HEIGHT
        sw, cw, ch = int(1.25 * ppu), int(1.6 * ppu), int(2.05 * ppu)
        pair = sw + cw
        blk = Image.new("RGBA", (12 + len(keys) * (pair + 10), 40 + ch), (34, 30, 40, 255))
        d = ImageDraw.Draw(blk)
        d.text((6, 4), f"{label}, {bg}: standing idle | crouch f0; lines: y 1.0 (grey), headTop (green), nest bullet"
                       f" headTop + 0.12 (red)", fill=(240, 230, 210, 255), font=font(12))
        for ci, key in enumerate(keys):
            w = key.rsplit(".", 1)[1]
            ht = packed[key]["extra"]["headTop"]
            x0 = 12 + ci * (pair + 10)
            gy = int(ch * 0.86)
            cell = backdrop(pair, ch, gy, bg)
            if "hero.legs.idle" in packed and f"hero.torso.{w}.fwd" in packed:
                fig, _p = compose(packed, "hero.legs.idle", 0, f"hero.torso.{w}.fwd", 0, ppu, W=sw, H=ch,
                                  foot=(sw * 0.4, gy))
                cell.alpha_composite(screen_outline(fig, 1.5), (0, 0))
            fig, _p = full_sprite(packed, key, 0, ppu, W=cw, H=ch, foot=(cw * 0.42, gy))
            cell.alpha_composite(screen_outline(fig, 1.5), (sw, 0))
            crouch_lines(ImageDraw.Draw(cell), 0, pair, gy, ppu, ht)
            blk.paste(cell, (x0, 40))
            d.text((x0, 22), f"{w}  headTop {ht:.3f}", fill=(200, 196, 180, 255), font=font(10 if px < 80 else 12))
        blocks.append(blk)
    ppu = 258 / HEIGHT
    sw, cw, ch = int(1.35 * ppu), int(1.75 * ppu), int(1.72 * ppu)
    for key in keys:
        w = key.rsplit(".", 1)[1]
        ex = packed[key]["extra"]
        n = len(packed[key]["imgs"])
        blk = Image.new("RGBA", (sw + n * cw, ch + 24), (226, 210, 176, 255))
        d = ImageDraw.Draw(blk)
        gy = 24 + int(ch * 0.95)
        ImageDraw.Draw(blk).rectangle([0, gy, blk.width, blk.height], fill=(196, 172, 132, 255))
        if "hero.legs.idle" in packed and f"hero.torso.{w}.fwd" in packed:
            fig, _p = compose(packed, "hero.legs.idle", 0, f"hero.torso.{w}.fwd", 0, ppu, W=sw, H=gy + 2,
                              foot=(sw * 0.33, gy))
            blk.alpha_composite(fig, (0, 0))
        for i in range(n):
            fig, p = full_sprite(packed, key, i, ppu, W=cw, H=gy + 2, foot=(cw * 0.36, gy))
            blk.alpha_composite(fig, (sw + i * cw, 0))
            if "muzzle" in p:
                cross(d, (p["muzzle"][0] + sw + i * cw, p["muzzle"][1]), (0, 150, 230, 255), 7, 2)
            d.text((sw + i * cw + 4, 26), str(i), fill=(40, 24, 40, 255), font=font(14))
        crouch_lines(d, 0, blk.width, gy, ppu, ex["headTop"], 2)
        d.text((6, 4), f"{key}  headTop {ex['headTop']:.3f}  angle {ex['angle']}  muzzle y "
                       f"{min(m[1] for m in ex['muzzle']):.3f}..{max(m[1] for m in ex['muzzle']):.3f}  dur {packed[key]['dur']}",
               fill=(40, 24, 40, 255), font=font(15))
        blocks.append(blk)
    W = max(b.width for b in blocks)
    sheet = Image.new("RGBA", (W, sum(b.height + 8 for b in blocks)), (20, 18, 24, 255))
    y = 0
    for b in blocks:
        sheet.paste(b, (0, y))
        y += b.height + 8
    out = [save_png(sheet, "hero2_crouch.png")]
    ppu = 172 / HEIGHT
    cw, ch = int(1.95 * ppu), int(1.5 * ppu)
    gy = int(ch * 0.9)
    bg = Image.new("RGBA", (len(keys) * cw, ch), (0, 0, 0, 255))
    for ci in range(len(keys)):
        bg.paste(backdrop(cw, ch, gy, "forest"), (ci * cw, 0))
    frames = []
    for t in range(60):
        f = bg.copy()
        d = ImageDraw.Draw(f)
        for ci, key in enumerate(keys):
            n, dur = len(packed[key]["imgs"]), packed[key]["dur"]
            i = int(t * 0.02 / dur) % (n + 4)
            i = 0 if i >= n else i
            fig, _p = full_sprite(packed, key, i, ppu, W=cw, H=ch, foot=(cw * 0.36, gy))
            f.alpha_composite(screen_outline(fig, 2.0), (ci * cw, 0))
            crouch_lines(d, ci * cw, (ci + 1) * cw, gy, ppu, packed[key]["extra"]["headTop"])
            d.text((ci * cw + 4, 4), key.replace("hero.crouch.", ""), fill=(250, 240, 220, 255), font=font(12))
        frames.append(f)
    out.append(save_gif(frames, "hero2_crouch.gif", 20))
    return out


def preview_contacts(packed):
    os.makedirs(CHECK, exist_ok=True)
    for key, p in packed.items():
        if key not in ANIMS:
            continue
        P = 160.0
        n = len(p["imgs"])
        cell = int(2.0 * P)
        img = Image.new("RGBA", (cell * n, int(2.6 * P)), (205, 190, 160, 255))
        for i in range(n):
            if ANIMS[key]["layer"] == "torso":
                fig, pts = compose(packed, "hero.legs.idle", 0, key, i, P, W=cell, H=img.height) \
                    if "hero.legs.idle" in packed else full_sprite(packed, key, i, P, W=cell, H=img.height)
            elif ANIMS[key]["layer"] == "legs":
                fig, pts = compose(packed, key, i, None, 0, P, W=cell, H=img.height)
            else:
                fig, pts = full_sprite(packed, key, i, P, W=cell, H=img.height)
            img.alpha_composite(fig, (i * cell, 0))
            d = ImageDraw.Draw(img)
            o = i * cell
            cross(d, (pts["feet"][0] + o, pts["feet"][1]), (20, 120, 220, 255), 8, 2)
            for k2, col in (("hip", (230, 40, 120, 255)), ("muzzle", (0, 200, 255, 255)), ("hand", (230, 40, 120, 255)),
                            ("pivot", (120, 60, 200, 255))):
                if k2 in pts:
                    mark(d, (pts[k2][0] + o, pts[k2][1]), col, 5, 2)
            d.text((o + 6, 6), str(i), fill=(40, 24, 40, 255), font=font(14))
        img.convert("RGB").save(os.path.join(CHECK, key.replace("hero.", "") + ".png"))


def veh_frame(key, i, ppu):
    doc = json.load(open(os.path.join(ROOT, "src", "data", "atlas", "vehicles.json")))
    a = doc["anims"][key]
    x, y, w, h, ox, oy = a["frames"][i % len(a["frames"])]
    sheet = Image.open(os.path.join(ATLAS_DIR, f"{a['sheet']}.webp")).convert("RGBA")
    s = ppu / a["ppm"]
    return resize_rgba(sheet.crop((x, y, x + w, y + h)), s), (ox * s, oy * s)


def mount_sprite(packed, key, i, ppu):
    p = packed[key]
    s = ppu / p["ppm"]
    ax, ay = p["anc"][i]
    return resize_rgba(p["imgs"][i], s), (ax * s, ay * s)


def preview_mount(packed):
    if "hero.mount.idle" not in packed:
        return None
    ppu = 420.0
    cw, ch = int(1.9 * ppu), int(1.45 * ppu)
    gx, gy = cw * 0.62, ch - 30
    lab_h = 46
    W = 4 * cw
    bp = 250.0
    bh = int(2.7 * bp)
    H = lab_h + ch + 2 * (lab_h + ch // 2) + lab_h + bh
    sheet = Image.new("RGBA", (W, H), (34, 30, 40, 255))
    d = ImageDraw.Draw(sheet)
    an = ANALYSIS.get("mount", {})
    mi = an.get("hero.mount.idle", {})

    def cell(bg=True):
        c = backdrop(cw, ch, int(gy), "sand") if bg else Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        return c

    gun, (gax, gay) = veh_frame("gunner.idle", 0, ppu)
    her, (hax, hay) = mount_sprite(packed, "hero.mount.idle", 0, ppu)
    c1 = cell()
    paste(c1, gun, gx - gax, gy - gay)
    c2 = cell()
    paste(c2, her, gx - hax, gy - hay)
    c3 = Image.new("RGBA", (cw, ch), (250, 248, 240, 255))
    for im, (ax, ay), col in ((gun, (gax, gay), (0, 170, 220)), (her, (hax, hay), (220, 0, 140))):
        lay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        paste(lay, im, gx - ax, gy - ay)
        a = np.asarray(lay).astype(np.float32)
        lum = (0.3 * a[:, :, 0] + 0.55 * a[:, :, 1] + 0.15 * a[:, :, 2]) / 255.0
        ink = np.clip(1.25 - 1.6 * lum, 0, 1) * (a[:, :, 3] / 255.0)
        base = np.asarray(c3).astype(np.float32)
        for k in range(3):
            base[:, :, k] = base[:, :, k] * (1 - ink * (1 - col[k] / 255.0))
        c3 = Image.fromarray(base.clip(0, 255).astype(np.uint8))
    c4 = cell()
    fig, pts = compose(packed, "hero.legs.idle", 0, "hero.torso.carbine.fwd", 0, ppu, W=cw, H=int(ch + 0.9 * ppu),
                       foot=(gx - 0.55 * ppu, gy + packed["hero.legs.idle"]["extra"]["hip"][0][1] * ppu))
    c4.alpha_composite(fig.crop((0, 0, cw, ch)))
    for i, (c, t) in enumerate(((c1, "VEH-HAZ gunner.idle frame 0"), (c2, "hero.mount.idle frame 0"),
                                (c3, "both on one anchor: gunner cyan, heroine magenta"),
                                (c4, "layered heroine, same ppu, hip on the belt row"))):
        sheet.paste(c, (i * cw, lab_h))
        d.text((i * cw + 6, 6), t, fill=(240, 230, 210, 255), font=font(15))
    mf = an.get("hero.mount.fire", {})
    d.text((6, 26), f"gun: VEH-HAZ's own pixels in place.  her helmet as drawn x{mi.get('ratio', 0):.3f} (idle), "
           f"x{mf.get('ratio', 0):.3f} (fire) of the layered heroine's -> scaled x{mi.get('her_scale', 1):.3f} / "
           f"x{mf.get('her_scale', 1):.3f} about her grip (= x1.000 after)", fill=(250, 210, 120, 255), font=font(14))
    q = ppu / 2
    qw, qh = cw // 2, ch // 2
    for ri, key in enumerate(("hero.mount.idle", "hero.mount.fire")):
        if key not in packed:
            continue
        y0 = lab_h + ch + ri * (lab_h + qh)
        ex = packed[key]["extra"]
        d.text((6, y0 + 8), f"{key}  dur {packed[key]['dur']}  fire {ex.get('fire', '-')}  muzzle (cross) per frame "
               f"muzzleF; head {ex.get('head')}", fill=(240, 230, 210, 255), font=font(14))
        for i in range(len(packed[key]["imgs"])):
            c = backdrop(qw, qh, int(qh - 15), "sand")
            im, (ax, ay) = mount_sprite(packed, key, i, q)
            fx, fy = qw * 0.62, qh - 15
            paste(c, im, fx - ax, fy - ay)
            cd = ImageDraw.Draw(c)
            mx, my = ex["muzzleF"][i]
            cross(cd, (fx + mx * q, fy - my * q), (230, 0, 120, 255), r=7, w=2)
            cross(cd, (fx, fy), (0, 120, 230, 255), r=7, w=2)
            if ex.get("fire") == i:
                cd.text((4, 4), "FIRE", fill=(200, 0, 0, 255), font=font(14))
            cd.text((4, qh - 14), str(i), fill=(60, 40, 30, 255), font=font(11))
            sheet.paste(c, ((i % 8) * qw, y0 + lab_h))
    doc = json.load(open(os.path.join(ROOT, "src", "data", "atlas", "vehicles.json")))
    hull = doc["anims"].get("boat.hull")
    if hull:
        y0 = lab_h + ch + 2 * (lab_h + ch // 2)
        d.text((6, y0 + 8), f"boat.hull frame 0, mount {hull['mount']}: VEH-HAZ gunner.idle 0 | hero.mount.idle 0 | "
               "hero.mount.fire 1 (kick)", fill=(240, 230, 210, 255), font=font(15))
        bw = W // 3
        for i, (key, fi) in enumerate((("gunner.idle", 0), ("hero.mount.idle", 0), ("hero.mount.fire", 1))):
            c = Image.new("RGBA", (bw, bh), (150, 172, 168, 255))
            wy = int(bh * 0.78)
            ImageDraw.Draw(c).rectangle([0, wy, bw, bh], fill=(64, 120, 132, 255))
            him, (hax2, hay2) = veh_frame("boat.hull", 0, bp)
            hx, hy = bw * 0.42, wy
            paste(c, him, hx - hax2, hy - hay2)
            mx, my = hull["mount"]
            if key.startswith("gunner"):
                im, (ax, ay) = veh_frame(key, fi, bp)
            elif key in packed:
                im, (ax, ay) = mount_sprite(packed, key, fi, bp)
            else:
                continue
            paste(c, im, hx + mx * bp - ax, hy - my * bp - ay)
            sheet.paste(c, (i * bw, y0 + lab_h))
    out = [save_png(sheet, "hero2_mount.png")]
    g = []
    gw, gh = int(1.9 * 300), int(1.45 * 300)
    fx, fy = gw * 0.62, gh - 22
    for who in ["g", "h"] * 4:
        c = backdrop(gw, gh, int(fy), "sand")
        im, (ax, ay) = veh_frame("gunner.idle", 0, 300) if who == "g" else mount_sprite(packed, "hero.mount.idle", 0, 300)
        paste(c, im, fx - ax, fy - ay)
        ImageDraw.Draw(c).text((6, 6), "swap: " + ("VEH-HAZ gunner.idle 0" if who == "g" else "hero.mount.idle 0"),
                               fill=(60, 40, 30, 255), font=font(14))
        g += [c] * 6
    for key, loops in (("hero.mount.idle", 2), ("hero.mount.fire", 3)):
        if key not in packed:
            continue
        ex = packed[key]["extra"]
        n = len(packed[key]["imgs"])
        reps = max(1, int(round(packed[key]["dur"] / 0.04)))
        for _ in range(loops):
            for i in range(n):
                c = backdrop(gw, gh, int(fy), "sand")
                im, (ax, ay) = mount_sprite(packed, key, i, 300)
                paste(c, im, fx - ax, fy - ay)
                cd = ImageDraw.Draw(c)
                if key.endswith("fire") and i in ex.get("fireFrames", []):
                    mx, my = ex["muzzleF"][i]
                    flash_shape(cd, (fx + mx * 300, fy - my * 300), 0.0, 0.35 * 300)
                cd.text((6, 6), key, fill=(60, 40, 30, 255), font=font(14))
                g += [c] * reps
    out.append(save_gif(g, "hero2_mount.gif", 40))
    return out


ANCHOR_BG = (238, 233, 224, 255)
ANCHOR_LEGS = ("hero.legs.idle", 0)
ANCHOR_TORSO = ("hero.torso.carbine.fwd", 0)


def src_sprite(packed, key, i, ppu):
    p = packed[key]
    k = ppu / p["ppu_src"]
    f = p["frames"][i]
    b = bbox(np.asarray(f))
    ax, ay = p["src_anchors"][i]
    return resize_rgba(f.crop(b), k), ((ax - b[0]) * k, (ay - b[1]) * k)


def build_anchors(packed):
    ppu = 700.0
    W, H = 2496, 1248
    gy = 1180
    sheet = Image.new("RGBA", (W, H), ANCHOR_BG)
    lk, li = ANCHOR_LEGS
    tk, ti = ANCHOR_TORSO
    hip = packed[lk]["extra"]["hip"][li]
    lim, (lax, lay) = src_sprite(packed, lk, li, ppu)
    tim, (tax, tay) = src_sprite(packed, tk, ti, ppu)
    for cx, legs, torso in ((520, True, True), (1290, False, True), (2040, True, False)):
        hx, hy = cx + hip[0] * ppu, gy - hip[1] * ppu
        if legs:
            paste(sheet, lim, cx - lax, gy - lay)
        if torso:
            paste(sheet, tim, hx - tax, hy - tay)
    sheet.convert("RGB").save(os.path.join(SRC, "anchor_sheet.png"))
    whole = Image.new("RGBA", (1180, 1300), ANCHOR_BG)
    gw, cw = 1220, 430
    hx, hy = cw + hip[0] * ppu, gw - hip[1] * ppu
    paste(whole, lim, cw - lax, gw - lay)
    paste(whole, tim, hx - tax, hy - tay)
    whole.convert("RGB").save(os.path.join(SRC, "anchor_whole.png"))
    out = ["anchor_sheet.png", "anchor_whole.png"]
    for w in WEAPONS:
        key = f"hero.torso.{w}.fwd"
        if key not in packed:
            continue
        wim, (wax, way) = src_sprite(packed, key, 0, ppu)
        canvas = Image.new("RGBA", (1280, 1300), ANCHOR_BG)
        paste(canvas, lim, cw - lax, gw - lay)
        paste(canvas, wim, hx - wax, hy - way)
        canvas.convert("RGB").save(os.path.join(SRC, f"anchor_whole_{w}.png"))
        out.append(f"anchor_whole_{w}.png")
    for w in WEAPONS:
        key = f"hero.torso.{w}.fwd"
        if key not in packed:
            continue
        im, (ax, ay) = src_sprite(packed, key, 0, 900.0)
        bg = Image.new("RGBA", (im.width + 160, im.height + 160), ANCHOR_BG)
        paste(bg, im, 80, 80)
        bg.convert("RGB").save(os.path.join(SRC, f"anchor_{w}.png"))
        out.append(f"anchor_{w}.png")
    return out


L3 = os.path.join(ROOT, "art-src", "l3", "hero")
L3_PREVIEW = os.path.join(PREVIEW, "l3")
L3_JSON = os.path.join(ROOT, "src", "data", "atlas", "l3", "hero.json")
L3_ATLAS = os.path.join(ATLAS_DIR, "l3")
L3_SHEET = "l3/hero"
L3_CACHE = os.path.join(L3, "measure.json")
STANDIN = (36, 92, 230, 255)
REF_BG = (238, 233, 224, 255)
CANVAS = {
    "bust": dict(ppu=900.0, seat=(510, 790), blocks=[(0, 790, 832, 832)]),
    "board": dict(ppu=450.0, seat=(450, 380), size=(832, 1024),
                  blocks=[(0, 380, 832, 808), (60, 808, 86, 895), (700, 808, 726, 895), (0, 895, 832, 1010)]),
    "leap": dict(ppu=260.0, seat=(250, 560), blocks=[(0, 560, 832, 832)]),
}
THROW_FRAME, THROW_CUT, THROW_CHEST = 7, 548, 484
THROW_STOCK = (522.0, 0.12, 392)
THROW_LEAN = 6.0
SEATED_REFS = {"fire": dict(ppu=850.0, rim=800, x=440), "bomb": dict(ppu=850.0, rim=800, x=450),
               "hurt": dict(ppu=820.0, rim=800, x=560)}
BOARD_FEET = (-0.05, -1.143)
LEAP_END_LEGS, LEAP_END_HIP = 2, (0.95, 1.15)


def _whole(packed, legs, li, torso, ti, ppu):
    lim, (lax, lay) = src_sprite(packed, legs, li, ppu)
    tim, (tax, tay) = src_sprite(packed, torso, ti, ppu)
    hip = packed[legs]["extra"]["hip"][li]
    W = H = int(3 * ppu)
    gx, gy = W / 2, H * 0.85
    can = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    paste(can, lim, gx - lax, gy - lay)
    paste(can, tim, gx + hip[0] * ppu - tax, gy - hip[1] * ppu - tay)
    return can, (gx, gy), hip


def write_l3_seated_refs(log):
    pk = process_l3(log, only={"hero.cockpit.idle"})
    p = pk["hero.cockpit.idle"]
    f0 = p["frames"][0]
    sx, sy = p["src_anchors"][0]
    ppu = p["ppu_src"]
    b = bbox(np.asarray(f0))
    bust = f0.crop(b)
    outs = []

    def put(can, seat, ppu_t):
        k = ppu_t / ppu
        paste(can, resize_rgba(bust, k), seat[0] - (sx - b[0]) * k, seat[1] - (sy - b[1]) * k)

    def save(can, name):
        out = os.path.join(L3, name)
        can.convert("RGB").save(out)
        outs.append(out)

    for name, r in SEATED_REFS.items():
        pt = r.get("ppu", ppu)
        rim = r.get("rim", sy)
        seat = (r.get("x", sx + r.get("dx", 0.0) * ppu), rim)
        can = Image.new("RGBA", (832, 832), REF_BG)
        put(can, seat, pt)
        ImageDraw.Draw(can).rectangle([0, rim, 831, 831], fill=STANDIN)
        save(can, f"cockpit_ref_{name}.png")
        log.append(f"cockpit_ref_{name}.png: idle frame 1 at {pt:.0f} px/unit, seat ({seat[0]:.0f}, {rim})")
    need = {"hero.legs.idle", "hero.legs.air", "hero.torso.carbine.fwd"}
    packed = process([], only=need)
    C = CANVAS["board"]
    (cx, cy), pt = C["seat"], C["ppu"]
    start = standin("board")
    whole, (gx, gy), _hip = _whole(packed, "hero.legs.idle", 0, "hero.torso.carbine.fwd", 0, pt)
    paste(start, whole, cx + BOARD_FEET[0] * pt - gx, cy - BOARD_FEET[1] * pt - gy)
    save(start, "board_ref_start.png")
    end = standin("board")
    put(end, (cx, cy), pt)
    save(end, "board_ref_end.png")
    C = CANVAS["leap"]
    (cx, cy), pt = C["seat"], C["ppu"]
    start = standin("leap")
    put(start, (cx, cy), pt)
    save(start, "leap_ref_start.png")
    end = standin("leap")
    whole, (gx, gy), hip = _whole(packed, "hero.legs.air", LEAP_END_LEGS, "hero.torso.carbine.fwd", 0, pt)
    hx, hy = cx + LEAP_END_HIP[0] * pt, cy - LEAP_END_HIP[1] * pt
    paste(end, whole, hx - hip[0] * pt - gx, hy + hip[1] * pt - gy)
    save(end, "leap_ref_end.png")
    log.append(f"board: feet {BOARD_FEET} u from the seat; leap: ends with the hip {LEAP_END_HIP} u from the seat")
    return outs


def standin(canvas, size=None, bg=REF_BG):
    im = Image.new("RGBA", size or CANVAS[canvas].get("size", (832, 832)), bg)
    d = ImageDraw.Draw(im)
    for x0, y0, x1, y1 in CANVAS[canvas]["blocks"]:
        d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=STANDIN)
    return im


def inpaint(a, hole, iters=400):
    rgb = a[:, :, :3].astype(np.float32)
    known = (~hole) & (a[:, :, 3] > 128)
    rgb[~known] = 0
    k = known.astype(np.float32)
    for _ in range(iters):
        acc = np.zeros_like(rgb)
        cnt = np.zeros(k.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            acc += np.roll(rgb * k[:, :, None], (dy, dx), axis=(0, 1))
            cnt += np.roll(k, (dy, dx), axis=(0, 1))
        new = hole & (cnt > 0)
        rgb[new] = acc[new] / cnt[new][:, None]
        k = np.where(new, 1.0, k)
        if (k[hole] > 0).all():
            break
    out = a.copy()
    out[hole, :3] = np.clip(rgb[hole], 0, 255).astype(np.uint8)
    out[hole, 3] = 255
    return out


def write_l3_bust_ref(log):
    packed = process(log, only={"hero.torso.throw"})
    p = packed["hero.torso.throw"]
    f = p["frames"][THROW_FRAME]
    hx, _hy = p["src_anchors"][THROW_FRAME]
    a = np.asarray(f).copy()
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    a[THROW_CUT:] = 0
    a[(yy >= 470) & (xx >= THROW_CHEST)] = 0
    y0, slope, x0 = THROW_STOCK
    stock = (xx >= x0) & (xx < THROW_CHEST) & (yy >= y0 + (xx - x0) * slope) & (yy < THROW_CUT)
    a = inpaint(a, stock)
    a, _gone = (np.asarray(t) for t in only_body(Image.fromarray(a)))
    C = CANVAS["bust"]
    k = C["ppu"] / p["ppu_src"]
    im = Image.fromarray(np.asarray(a))
    b = bbox(np.asarray(im))
    small = resize_rgba(im.crop(b), k)
    can = standin("bust")
    sx, sy = C["seat"]
    her = Image.new("RGBA", can.size, (0, 0, 0, 0))
    paste(her, small, sx - (hx - b[0]) * k, sy - (THROW_CUT - b[1]) * k)
    h = np.asarray(her).copy()
    hh, ss, _vv = hsv(h[sy - 5:sy - 4])
    scarf = ((hh[0] < 22) | (hh[0] > 335)) & (ss[0] > 0.45)
    cols = np.nonzero((h[sy - 2, :, 3] > 128) & ~scarf)[0]
    h[sy:sy + 90, cols] = h[sy - 5, cols][None]
    her = Image.fromarray(h).rotate(-THROW_LEAN, resample=Image.BICUBIC, center=(sx, sy))
    can.alpha_composite(her)
    d = ImageDraw.Draw(can)
    for x0_, y0_, x1_, y1_ in C["blocks"]:
        d.rectangle([x0_, y0_, x1_ - 1, y1_ - 1], fill=STANDIN)
    os.makedirs(L3, exist_ok=True)
    out = os.path.join(L3, "cockpit_ref_bust.png")
    can.convert("RGB").save(out)
    log.append(f"cockpit_ref_bust.png: torso.throw frame {THROW_FRAME} cut at row {THROW_CUT} (bust "
               f"{(THROW_CUT - b[1]) / p['ppu_src']:.3f} u), x{k:.4f} to {C['ppu']} px/unit, hip line on the seat {C['seat']}, "
               f"leaned {THROW_LEAN} degrees forward")
    return out


L3_ANIMS = {
    "hero.cockpit.idle": A(src="cockpit_idle.gif", canvas="bust", loop=True, dur=0.09, seat_from=0),
    "hero.cockpit.fire": A(src="cockpit_fire.gif", canvas="bust", loop=True, dur=0.07, seat_from=0, fire=True),
    "hero.cockpit.bomb": A(src="cockpit_bomb.gif", canvas="bust", loop=False, dur=0.05, seat_from=0, front=True,
                           mark=1),
    "hero.cockpit.hurt": A(src="cockpit_hurt.gif", canvas="bust", loop=False, dur=0.06, seat_from=0),
    "hero.cockpit.board": A(src="cockpit_board.gif", canvas="board", loop=False, dur=0.1, seat_from=-1, front=True,
                            kind="full", deck=(1.0, 1.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0), seated_cut=True,
                            seat_head=True, end_idle=True),
    "hero.cockpit.leap": A(src="cockpit_leap.gif", canvas="leap", loop=False, dur=0.07, seat_from=0, front=True,
                           kind="full", perframe=True),
}
FEET_SHOWN = 0.10
OVER_RIM = 0.02
SEATED_AREA = 0.03
DECK_DOWN = 1.143


def clear_border(a, px=2):
    a = a.copy()
    a[:px, :, 3] = 0
    a[-px:, :, 3] = 0
    a[:, :px, 3] = 0
    a[:, -px:, 3] = 0
    return a


def deck_row(a, rim):
    frac = key_mask(a).mean(axis=1)
    y, H = int(rim) + 10, a.shape[0]
    while y < H and frac[y] >= 0.3:
        y += 1
    while y < H and frac[y] < 0.5:
        y += 1
    if y >= H:
        return None
    col = key_mask(a)[max(0, y - 12):y + 1]
    tops = [max(0, y - 12) + int(np.argmax(col[:, x])) for x in np.nonzero(col[-1])[0]]
    return int(np.median(tops)) if tops else y


def key_mask(a):
    h, s, v = hsv(a)
    r, g, b = (a[:, :, i].astype(np.int32) for i in range(3))
    blue = (h > 195) & (h < 250) & (s > 0.45) & (v > 0.35)
    tint = (b > r + 60) & (b > g + 25)
    return opaque(a) & (blue | tint)


def rim_row(a, approx):
    k = key_mask(a)
    frac = k.mean(axis=1)
    lo = max(0, int(approx) - 160)
    rows = np.nonzero(frac[lo:] >= 0.5)[0]
    if not len(rows):
        return None
    r0 = lo + int(rows[0])
    tops = []
    for x in np.nonzero(k[r0])[0]:
        col = k[max(0, r0 - 12):r0 + 1, x]
        tops.append(max(0, r0 - 12) + int(np.argmax(col)))
    return int(np.median(tops)) if tops else r0


def l3_measure(path, frames, kind):
    try:
        cache = json.load(open(L3_CACHE))
    except Exception:
        cache = {}
    st = os.stat(path)
    key = f"{os.path.relpath(path, ROOT)}|helmet|{kind}"
    stamp = f"{st.st_size}:{int(st.st_mtime)}"
    if not FORCE_MEASURE and key in cache and cache[key]["stamp"] == stamp and len(cache[key]["frames"]) == len(frames):
        return cache[key]["frames"]
    res = [match(f, "helmet", kind) for f in frames]
    cache[key] = {"stamp": stamp, "frames": res}
    with open(L3_CACHE, "w") as fh:
        json.dump(cache, fh, indent=0)
    return res


def jacket_span(a, y0, y1):
    m = jacket_mask(a)[max(0, y0):y1]
    cols = np.nonzero(m.sum(axis=0) >= 2)[0]
    return (int(cols.min()), int(cols.max())) if len(cols) else None


def l3_cut(a, rim, front):
    a = a.copy()
    k = key_mask(a)
    if front:
        a[k] = 0
    else:
        a[rim:] = 0
        a[k] = 0
    return a


def l3_scales(meas, perframe):
    s, spread, used = robust_scale(meas)
    n = len(meas)
    if not perframe:
        return [REF_PPU * s * SIZE_CAL] * n, s, spread, used
    good = [(i, m["s"]) for i, m in enumerate(meas) if m and m["score"] >= 0.6]
    b, a = np.polyfit([g[0] for g in good], [np.log(g[1]) for g in good], 1)
    fit = [float(np.exp(a + b * i)) for i in range(n)]
    return [REF_PPU * v * SIZE_CAL for v in fit], s, spread, len(good)


FIRE_JOLT, FIRE_KEEP = 0.05, 0.4


def l3_head(m, seat, ppu):
    if not m or m["score"] < 0.5:
        return None
    top = m["cy"] - (132.5 - 29) * m["s"]
    hw = (TEMPLATES["helmet"]["box"][2] - TEMPLATES["helmet"]["box"][0]) * m["s"]
    return [round((m["cx"] - seat[0]) / ppu, 3), round((seat[1] - top) / ppu, 3), round(hw / ppu, 3)]


def process_l3(log, only=None):
    out = {}
    for key, cfg in L3_ANIMS.items():
        if only and key not in only:
            continue
        path = os.path.join(L3, cfg["src"])
        if not os.path.exists(path):
            log.append(f"MISSING {key} ({cfg['src']})")
            continue
        raw = [Image.fromarray(clear_border(np.asarray(f))) for f in load(path)]
        n = len(raw)
        C = CANVAS[cfg["canvas"]]
        rims = [rim_row(np.asarray(f), C["seat"][1] * 1.08) for f in raw]
        if any(r is None for r in rims):
            log.append(f"{key:24s} WARNING: no stand-in edge in frames {[i for i, r in enumerate(rims) if r is None]}")
            good = [r for r in rims if r is not None]
            rims = [r if r is not None else int(np.median(good)) for r in rims]
        rim = int(round(float(np.median(rims))))
        frames = [Image.fromarray(l3_cut(np.asarray(f), rim, cfg.get("front"))) for f in raw]
        frames = [clean(f, min_area=150) for f in frames]
        kind = cfg.get("kind", "torso")
        meas = l3_measure(path, frames, kind)
        ppus, s, spread, used = l3_scales(meas, cfg.get("perframe"))
        below = [opaque(np.asarray(f)[int(r) + 2:]).sum() / p ** 2 for f, r, p in zip(frames, rims, ppus)]
        if cfg.get("seated_cut"):
            for i in range(n):
                if below[i] < SEATED_AREA:
                    a = np.asarray(frames[i]).copy()
                    a[int(rims[i]):] = 0
                    frames[i] = clean(Image.fromarray(a), min_area=150)
                    below[i] = 0.0
        idle = None
        if cfg.get("seat_head") or cfg.get("end_idle"):
            idle = out.get("hero.cockpit.idle") or process_l3([], only={"hero.cockpit.idle"})["hero.cockpit.idle"]
        sf = cfg["seat_from"] % n
        rim_i = [float(r) for r in rims] if cfg.get("front") else [float(rim)] * n
        sp = jacket_span(np.asarray(frames[sf]), int(rim_i[sf]) - int(0.08 * ppus[sf]), int(rim_i[sf]))
        sx = (sp[0] + sp[1]) / 2.0 if sp else C["seat"][0] * 1.0
        if cfg.get("seat_head") and meas[sf]:
            sx0, sx = sx, meas[sf]["cx"] - idle["extra"]["headF"][0][0] * ppus[sf]
            log.append(f"{key:24s} seat x {sx:.0f} from the helmet of frame {sf} over idle frame 1's (the jacket gave "
                       f"{sx0:.0f})")
        drop = [0.0] * n
        if cfg.get("deck"):
            decks = [deck_row(np.asarray(f), r) for f, r in zip(raw, rims)]
            gaps = [(d - r) / p if d else None for d, r, p in zip(decks, rims, ppus)]
            drop = [w * max(0.0, DECK_DOWN - g) if g else 0.0 for w, g in zip(cfg["deck"], gaps)]
            log.append(f"{key:24s} float deck below the rim per frame (u): "
                       + " ".join("-" if g is None else f"{g:.3f}" for g in gaps)
                       + f"; drawn lower by {' '.join(f'{d:.3f}' for d in drop)} u")
        seats = [(sx, r - d * p) for r, d, p in zip(rim_i, drop, ppus)]
        seat = seats[sf]
        heads = [l3_head(m, st, ppu) for m, st, ppu in zip(meas, seats, ppus)]
        extra = {"loop": bool(cfg["loop"])}
        if cfg.get("fire"):
            h0 = heads[0]
            jolt = [i for i, h in enumerate(heads) if h and h0 and np.hypot(h[0] - h0[0], h[1] - h0[1]) > FIRE_JOLT]
            moves = []
            for i in jolt:
                dx, dy = heads[i][0] - h0[0], heads[i][1] - h0[1]
                px, py = -(1 - FIRE_KEEP) * dx * ppus[i], (1 - FIRE_KEEP) * dy * ppus[i]
                f = Image.new("RGBA", frames[i].size, (0, 0, 0, 0))
                paste(f, frames[i], px, py)
                a = np.asarray(f).copy()
                a[rim:] = 0
                frames[i] = Image.fromarray(a)
                m = dict(meas[i], cx=meas[i]["cx"] + px, cy=meas[i]["cy"] + py)
                heads[i] = l3_head(m, seats[i], ppus[i])
                moves.append(f"{i}: {dx:+.3f},{dy:+.3f} u -> x{FIRE_KEEP}")
            extra.update(fire=jolt[0] if jolt else 1, fireFrames=jolt or [1])
            log.append(f"{key:24s} shot frames {jolt}: drawn jolt of the helmet from frame 1 ({'; '.join(moves)})")
        if "mark" in cfg:
            extra["fire"] = cfg["mark"]
        arrs = [np.asarray(f) for f in frames]
        tops, feet, over = [], [], []
        for a, ppu, seat, hd in zip(arrs, ppus, seats, heads):
            m_ = opaque(a)
            ys = np.nonzero(m_.any(axis=1))[0]
            y0, y1 = int(ys.min()), int(ys.max())
            hm = m_
            if hd:
                c, half = seat[0] + hd[0] * ppu, (hd[2] / 2 + 0.1) * ppu
                hm = m_.copy()
                hm[:, :max(0, int(c - half))] = False
                hm[:, int(c + half) + 1:] = False
            hy = np.nonzero(hm.any(axis=1))[0]
            t0 = int(hy.min()) if len(hy) else y0
            xs = np.nonzero(hm[t0:t0 + 4].any(axis=0))[0] if len(hy) else np.nonzero(m_[y0:y0 + 4].any(axis=0))[0]
            tops.append([round((float(np.median(xs)) - seat[0]) / ppu, 3), round((seat[1] - t0) / ppu, 3)])
            if (y1 - seat[1]) / ppu > FEET_SHOWN or (cfg["canvas"] == "leap" and y0 < seat[1] - 0.9 * ppu):
                fx = float(np.median(np.nonzero(m_[y1 - 3:y1 + 1].any(axis=0))[0]))
                feet.append([round((fx - seat[0]) / ppu, 3), round((seat[1] - y1 - 1) / ppu, 3)])
            else:
                feet.append(None)
        over = []
        for a, r, ppu, f in zip(arrs, rims, ppus, feet):
            ys = np.nonzero(opaque(a).any(axis=1))[0]
            over.append(int((int(ys.max()) - r) / ppu > OVER_RIM or f is not None))
        drawn_end = heads[-1]
        if cfg.get("end_idle"):
            tops[-1], heads[-1], feet[-1], over[-1] = idle["extra"]["headTop"][0], idle["extra"]["headF"][0], None, 0
        extra.update(headTop=tops, head=[round(float(np.median([h[i] for h in heads if h])), 3) for i in range(3)],
                     headF=heads)
        if cfg["canvas"] != "bust":
            extra["feet"] = feet
        if cfg.get("front"):
            extra["overCanopy"] = over
        imgs, anc = [], []
        for f, ppu, seat in zip(frames, ppus, seats):
            k = PPM / ppu
            b = bbox(np.asarray(f))
            crop = grade(f, 'hero', name=key).crop(b)
            imgs.append(resize_rgba(crop, k))
            anc.append(((seat[0] - b[0]) * k, (seat[1] - b[1]) * k))
        if cfg.get("end_idle"):
            imgs[-1], anc[-1] = idle["imgs"][0], idle["anc"][0]
            if drawn_end:
                log.append(f"{key:24s} last frame = idle frame 1 (the drawn one had its helmet "
                           f"{drawn_end[0] - heads[-1][0]:+.3f}, {drawn_end[1] - heads[-1][1]:+.3f} u from it)")
        extra["size"] = [round(imgs[0].width / PPM, 3), round(imgs[0].height / PPM, 3)]
        out[key] = dict(imgs=imgs, anc=anc, extra=extra, dur=cfg["dur"], ppu_src=float(np.median(ppus)), ppus=ppus,
                        meas=dict(part="helmet", s=s, spread=spread, used=used, matches=meas, fudge=1.0),
                        frames=frames, src_anchors=seats, raw=raw, rims=rims, rim=rim)
        seat = seats[sf]
        sc = (f"{ppus[0]:.0f}..{ppus[-1]:.0f} src px/unit (per frame, fitted)" if cfg.get("perframe")
              else f"{ppus[0]:.1f} src px/unit, x{PPM / ppus[0]:.4f}")
        log.append(f"{key:24s} helmet s {s:.4f} (spread {spread:.3f}, {used} frames) -> {sc}; rim row {rim} (per frame "
                   f"{min(rims)}..{max(rims)}), seat x {seat[0]:.0f}; headTop y {' '.join(format(t[1], '.3f') for t in tops)}")
        if cfg["canvas"] != "bust":
            log.append(f"{key:24s} feet (lowest point, units from the seat) per frame: "
                       + " ".join("-" if f is None else f"({f[0]:+.2f},{f[1]:+.2f})" for f in feet))
        if cfg.get("front"):
            log.append(f"{key:24s} overCanopy {over}")
    return out


def write_l3_atlas(packed, log):
    os.makedirs(L3_ATLAS, exist_ok=True)
    os.makedirs(os.path.dirname(L3_JSON), exist_ok=True)
    anims = {}
    sh = Sheet(L3_SHEET)
    for key in L3_ANIMS:
        if key in packed:
            p = packed[key]
            sh.add(key, p["imgs"], p["anc"], PPM, p["dur"], p["extra"])
    sheets = {L3_SHEET: sh.pack(anims)}
    doc = {"sheets": sheets, "anims": {k: anims[k] for k in L3_ANIMS if k in anims}}
    with open(L3_JSON, "w") as f:
        json.dump(doc, f, separators=(",", ":"))
    log.append(f"l3/hero.json: sheets {sheets}, {len(doc['anims'])} keys")


L3_PHONE = 56.0
NIGHT_SKY = (0, 0, 711, 256)
NIGHT_SEA = (600, 1090, 1340, 1300)
PLANE_SIDE = (92, 104, 96, 255)
FLOAT_COL = (70, 78, 74, 255)
PALE = (238, 230, 206)


def save_l3(im, name):
    os.makedirs(L3_PREVIEW, exist_ok=True)
    out = os.path.join(L3_PREVIEW, name)
    im.convert("RGB").save(out)
    return out


def save_l3_gif(frames, name, ms):
    os.makedirs(L3_PREVIEW, exist_ok=True)
    out = os.path.join(L3_PREVIEW, name)
    pal = [f.convert("RGB").quantize(colors=255, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG) for f in frames]
    pal[0].save(out, save_all=True, append_images=pal[1:], duration=ms, loop=0, disposal=1, optimize=False)
    return out


_night = {}


def night(W, H, which="sky"):
    if (W, H, which) not in _night:
        kf = Image.open(os.path.join(ROOT, "concept", "13-storm-harbour-keyframe.png")).convert("RGBA")
        box = NIGHT_SKY if which == "sky" else NIGHT_SEA
        c = kf.crop(box)
        sc = max(W / c.width, H / c.height)
        c = c.resize((int(np.ceil(c.width * sc)), int(np.ceil(c.height * sc))), Image.LANCZOS)
        _night[(W, H, which)] = c.crop((0, 0, W, H))
    return _night[(W, H, which)].copy()


def pale_rim(im, px=1):
    a = np.asarray(im)
    m = a[:, :, 3] > 128
    ring = ndimage.binary_dilation(m, iterations=px) & ~m
    out = np.zeros_like(a)
    out[ring] = (*PALE, 255)
    o = Image.fromarray(out)
    o.alpha_composite(im)
    return o


def l3_sprite(packed, key, i, ppu):
    p = packed[key]
    s = ppu / PPM
    ax, ay = p["anc"][i]
    return resize_rgba(p["imgs"][i], s), (ax * s, ay * s)


def l3_scene(W, H, seat, ppu, board_feet=None):
    im = night(W, H)
    d = ImageDraw.Draw(im)
    sx, sy = seat
    d.rectangle([0, sy, W, H], fill=PLANE_SIDE)
    d.line([(0, sy), (W, sy)], fill=(150, 160, 150, 255), width=1)
    if board_feet:
        fy = sy - board_feet[1] * ppu
        d.rectangle([0, fy, W, fy + max(2, 0.12 * ppu)], fill=FLOAT_COL)
    return im


def l3_cell_geom(packed, key, ppu):
    p = packed[key]
    xs0, xs1, ys0, ys1 = [], [], [], []
    for im, (ax, ay) in zip(p["imgs"], p["anc"]):
        xs0.append(-ax)
        xs1.append(im.width - ax)
        ys0.append(-ay)
        ys1.append(im.height - ay)
    s = ppu / PPM
    m = int(0.12 * ppu) + 4
    W = int((max(xs1) - min(xs0)) * s) + 2 * m
    H = int((max(ys1) - min(ys0)) * s) + 2 * m + int(0.15 * ppu)
    return W, H, (m - min(xs0) * s, m - min(ys0) * s)


def preview_l3_strips(packed):
    outs = []
    f = font(14)
    for key in L3_ANIMS:
        if key not in packed:
            continue
        p = packed[key]
        n = len(p["imgs"])
        ex = p["extra"]
        feet0 = ex.get("feet", [None])[0] if key.endswith("board") else None
        rows = []
        for ppu, lab in ((4 * L3_PHONE, "4x (224 px/unit)"), (L3_PHONE, "phone (56 px/unit)")):
            W, H, seat = l3_cell_geom(packed, key, ppu)
            if feet0:
                H = max(H, int(seat[1] - feet0[1] * ppu + 0.25 * ppu))
            for rim in (False, True):
                row = Image.new("RGBA", (W * n, H + 20), (20, 20, 28, 255))
                d = ImageDraw.Draw(row)
                for i in range(n):
                    cell = l3_scene(W, H, seat, ppu, feet0)
                    im, (ax, ay) = l3_sprite(packed, key, i, ppu)
                    if rim:
                        im = pale_rim(im)
                    paste(cell, im, seat[0] - ax, seat[1] - ay)
                    row.alpha_composite(cell, (i * W, 20))
                    marks = []
                    if i in ex.get("fireFrames", [ex["fire"]] if "fire" in ex else []):
                        marks.append("FIRE" if key.endswith("fire") else "DROP")
                    d.text((i * W + 3, 3), f"{i} {' '.join(marks)}", fill=(230, 230, 230), font=f)
                if ppu == L3_PHONE:
                    row = row.resize((row.width * 3, row.height * 3), Image.NEAREST)
                rows.append((f"{lab}, {'with a 1 px pale rim' if rim else 'plain'}", row))
        title = (f"{key}  dur {p['dur']}  loop {ex['loop']}  {n} frames  seat = anchor (the line: the stand-in cockpit"
                 f" side, drawn first)  headTop y {' '.join(format(t[1], '.2f') for t in ex['headTop'])}")
        Wt = max(r.width for _l, r in rows)
        Ht = 30 + sum(r.height + 26 for _l, r in rows)
        sheet = Image.new("RGBA", (Wt, Ht), (16, 16, 22, 255))
        d = ImageDraw.Draw(sheet)
        d.text((6, 6), title, fill=(255, 230, 160), font=font(16))
        y = 30
        for lab, r in rows:
            d.text((6, y + 4), lab, fill=(200, 200, 200), font=f)
            sheet.alpha_composite(r, (0, y + 22))
            y += r.height + 26
        outs.append(save_l3(sheet, f"l3_hero_{key.split('.')[-1]}.png"))
    return outs


def preview_l3_gifs(packed):
    outs = []
    ppu = 2 * L3_PHONE
    tick = 10
    geo = [l3_cell_geom(packed, k, ppu) for k in L3_ANIMS if k in packed]
    W = max(g[0] for g in geo)
    H = max(g[1] for g in geo)
    if "hero.cockpit.board" in packed:
        H = max(H, int(packed["hero.cockpit.board"]["extra"]["feet"][0][1] * -ppu + 0.6 * ppu + max(g[2][1] for g in geo)))
    seat = (max(g[2][0] for g in geo), max(g[2][1] for g in geo))
    W = int(max(W, seat[0] + 1.3 * ppu))

    def frames_of(key, idx):
        return [(key, i) for i in idx]

    idle = "hero.cockpit.idle"
    plays = {
        "idle": frames_of(idle, list(range(8)) * 3),
        "fire": frames_of("hero.cockpit.fire", list(range(8)) * 3),
        "bomb": frames_of(idle, range(8)) + frames_of("hero.cockpit.bomb", range(8)) + frames_of(idle, range(8)),
        "hurt": frames_of(idle, range(8)) + frames_of("hero.cockpit.hurt", range(8)) + frames_of(idle, range(8)),
        "board": frames_of("hero.cockpit.board", [0] * 3 + list(range(8))) + frames_of(idle, list(range(8)) * 2),
        "leap": frames_of(idle, range(8)) + frames_of("hero.cockpit.leap", list(range(8)) + [7] * 4),
    }
    for name, seq in plays.items():
        if not all(k in packed for k, _i in seq):
            continue
        feet0 = packed["hero.cockpit.board"]["extra"]["feet"][0] if name == "board" else None
        out = []
        for key, i in seq:
            cell = l3_scene(W, H, seat, ppu, feet0)
            im, (ax, ay) = l3_sprite(packed, key, i, ppu)
            paste(cell, im, seat[0] - ax, seat[1] - ay)
            reps = max(1, int(round(packed[key]["dur"] * 1000 / tick)))
            out += [cell] * reps
        outs.append(save_l3_gif(out, f"l3_hero_{name}.gif", tick))
    return outs


def preview_l3_overlay(packed):
    ppu = 4 * L3_PHONE
    W, H = int(2.4 * ppu), int(1.15 * ppu)
    seat = (W * 0.42, H * 0.82)
    left = night(W, H)
    ImageDraw.Draw(left).rectangle([0, seat[1], W, H], fill=PLANE_SIDE)
    cols = {"idle": (255, 255, 255), "fire": (255, 90, 90), "bomb": (90, 200, 255), "hurt": (255, 210, 60),
            "board": (120, 255, 120), "leap": (230, 120, 255)}
    base, (ax, ay) = l3_sprite(packed, "hero.cockpit.idle", 0, ppu)
    paste(left, base, seat[0] - ax, seat[1] - ay)
    d = ImageDraw.Draw(left)
    y = 4
    for key in L3_ANIMS:
        if key not in packed:
            continue
        nm = key.split(".")[-1]
        i = len(packed[key]["imgs"]) - 1 if nm == "board" else 0
        im, (ax, ay) = l3_sprite(packed, key, i, ppu)
        a = np.asarray(im)[:, :, 3] > 128
        edge = a & ~ndimage.binary_erosion(a, iterations=1)
        ov = np.zeros(a.shape + (4,), np.uint8)
        ov[edge] = (*cols[nm], 255)
        paste(left, Image.fromarray(ov), seat[0] - ax, seat[1] - ay)
        d.text((4, y), f"{nm} frame {i}", fill=cols[nm], font=font(13))
        y += 15
    cross(d, seat, (255, 255, 0), r=8, w=2)
    fp = 4 * ppu / 2
    right = Image.new("RGBA", (int(2.0 * fp), int(0.75 * fp)), (60, 70, 80, 255))
    j = json.load(open(JSON_PATH))
    mi = j["anims"]["hero.mount.idle"]
    x, y_, w, h, max_, may = mi["frames"][0]
    sheet = Image.open(os.path.join(ATLAS_DIR, f"{mi['sheet']}.webp")).convert("RGBA")
    mimg = resize_rgba(sheet.crop((x, y_, x + w, y_ + h)), fp / mi["ppm"])
    mhead = mi["headF"][0]
    cim, (cax, cay) = l3_sprite(packed, "hero.cockpit.idle", 0, fp)
    chead = packed["hero.cockpit.idle"]["extra"]["headF"][0]
    dr = ImageDraw.Draw(right)
    for k_, (im, (ax_, ay_), hd, lab) in enumerate(((cim, (cax, cay), chead, "hero.cockpit.idle 0"),
                                                    (mimg, (max_ * fp / mi["ppm"], may * fp / mi["ppm"]), mhead,
                                                     "hero.mount.idle 0"))):
        cx = (0.5 + k_) * fp
        paste(right, im, cx - (ax_ + hd[0] * fp), 0.12 * fp - (ay_ - hd[1] * fp))
        dr.text((cx - 0.45 * fp, 4), lab, fill=(255, 255, 255), font=font(16))
    dr.line([(0, 0.12 * fp), (right.width, 0.12 * fp)], fill=(255, 255, 0), width=1)
    out = Image.new("RGBA", (left.width + right.width + 10, max(left.height, right.height)), (16, 16, 22, 255))
    out.alpha_composite(left, (0, 0))
    out.alpha_composite(right, (left.width + 10, 0))
    return [save_l3(out, "l3_hero_overlay.png")]


def preview_l3(packed):
    outs = preview_l3_strips(packed) + preview_l3_gifs(packed) + preview_l3_overlay(packed)
    outs += preview_l3_plane(packed) or []
    return outs


def preview_l3_plane(packed):
    vj = os.path.join(ROOT, "src", "data", "atlas", "l3", "vehicles.json")
    if not os.path.exists(vj):
        return []
    j = json.load(open(vj))
    pb = j["anims"].get("plane.body")
    if not pb or "seat" not in pb:
        return []
    pc = j["anims"].get("plane.canopy")
    sheet = Image.open(os.path.join(ATLAS_DIR, f"{pb['sheet']}.webp")).convert("RGBA")
    seat_u = pb["seat"]
    door_u = pb.get("door")

    def crop_frame(anim, ppu):
        x, y, w, h, ax, ay = anim["frames"][0]
        k = ppu / anim["ppm"]
        return resize_rgba(sheet.crop((x, y, x + w, y + h)), k), (ax * k, ay * k)

    def cell(key, i, ppu, box, bg="sea"):
        x0, x1, t, bt = box
        W, H = int((x1 - x0) * ppu), int((t - bt) * ppu)
        sx, sy = -x0 * ppu, t * ppu
        ox, oy = sx - seat_u[0] * ppu, sy + seat_u[1] * ppu
        im = night(W, H, bg)
        body, (bax, bay) = crop_frame(pb, ppu)
        paste(im, body, ox - bax, oy - bay)
        her, (hax, hay) = l3_sprite(packed, key, i, ppu)
        over = packed[key]["extra"].get("overCanopy", [0] * 8)[i]
        if not over:
            paste(im, her, sx - hax, sy - hay)
        if pc:
            can, (cax, cay) = crop_frame(pc, ppu)
            paste(im, can, ox - cax, oy - cay)
        if over:
            paste(im, her, sx - hax, sy - hay)
        return im

    def row(cells, labels, ppu):
        H = max(c.height for c in cells)
        r = Image.new("RGBA", (sum(c.width for c in cells) + 2 * (len(cells) - 1), H + 16), (16, 16, 22, 255))
        d = ImageDraw.Draw(r)
        xx = 0
        for c, lab in zip(cells, labels):
            r.alpha_composite(c, (xx, 16))
            d.text((xx + 2, 1), lab, fill=(230, 230, 230), font=font(12))
            xx += c.width + 2
        return r

    whole = (-3.3, 3.3, 1.45, -1.6)
    seated, boardb, leapb = (-1.0, 1.4, 0.95, -0.45), (-1.5, 1.5, 1.45, -1.75), (-1.1, 2.6, 2.3, -0.5)
    plan = [("whole plane", whole, [("hero.cockpit.idle", 0), ("hero.cockpit.fire", 1)]),
            ("seated", seated, [("hero.cockpit.idle", 0), ("hero.cockpit.idle", 4), ("hero.cockpit.fire", 1)]
             + [("hero.cockpit.bomb", i) for i in range(len(packed.get("hero.cockpit.bomb", {}).get("imgs", [])))]
             + [("hero.cockpit.hurt", 1), ("hero.cockpit.hurt", 3)]),
            ("board", boardb, [("hero.cockpit.board", i) for i in range(8)]),
            ("leap", leapb, [("hero.cockpit.leap", i) for i in range(8)])]
    outs = []
    for ppu, nm in ((L3_PHONE, "phone"), (2 * L3_PHONE, "2x")):
        rows = []
        for title, box, seq in plan:
            seq = [(k, i) for k, i in seq if k in packed and i < len(packed[k]["imgs"])]
            if not seq:
                continue
            labs = [f"{k.split('.')[-1]} {i}{' over' if packed[k]['extra'].get('overCanopy', [0] * 8)[i] else ''}"
                    for k, i in seq]
            rows.append(row([cell(k, i, ppu, box) for k, i in seq], labs, ppu))
        if nm == "phone":
            rows = [r.resize((r.width * 2, r.height * 2), Image.NEAREST) for r in rows]
        W = max(r.width for r in rows)
        out = Image.new("RGBA", (W, sum(r.height + 8 for r in rows)), (16, 16, 22, 255))
        y = 0
        for r in rows:
            out.alpha_composite(r, (0, y))
            y += r.height + 8
        outs.append(save_l3(out, f"l3_hero_on_plane_{nm}.png"))
    if "hero.cockpit.board" in packed and "hero.cockpit.idle" in packed:
        ppu, tick = 2 * L3_PHONE, 10
        seq = [("hero.cockpit.board", 0)] * 3 + [("hero.cockpit.board", i) for i in range(8)] + \
              [("hero.cockpit.idle", i) for i in range(8)] * 2
        if "hero.cockpit.leap" in packed:
            seq += [("hero.cockpit.leap", i) for i in range(8)] + [("hero.cockpit.leap", 7)] * 3
        box = (-1.5, 2.6, 2.3, -1.75)
        frames = []
        for k, i in seq:
            frames += [cell(k, i, ppu, box)] * max(1, int(round(packed[k]["dur"] * 1000 / tick)))
        outs.append(save_l3_gif(frames, "l3_hero_on_plane.gif", tick))
    if door_u:
        f0 = packed.get("hero.cockpit.board", {}).get("extra", {}).get("feet", [None])[0]
        if f0:
            outs.append(f"(board frame 0 feet {f0} u from the seat; the plane's door is "
                        f"{[round(door_u[0] - seat_u[0], 3), round(door_u[1] - seat_u[1], 3)]} u from its seat)")
    return outs


def main_l3(args):
    log = []
    calibrate(log)
    if "--ref" in args:
        which = args[args.index("--ref") + 1]
        outs = {"bust": lambda: [write_l3_bust_ref(log)], "seated": lambda: write_l3_seated_refs(log)}[which]()
        print("\n".join(log))
        print("references written:", *outs, sep="\n  ")
        return
    packed = process_l3(log)
    if "--check" not in args and packed:
        write_l3_atlas(packed, log)
    print("\n".join(log))
    if "--no-preview" in args:
        return
    print("previews:", *preview_l3(packed), sep="\n  ")


def main():
    global FORCE_MEASURE
    args = sys.argv[1:]
    FORCE_MEASURE = "--remeasure" in args
    if "--level" in args:
        lv = args[args.index("--level") + 1]
        if lv != "3":
            raise SystemExit(f"--level {lv}: the heroine has no level-{lv} sets (level 3: hero.cockpit.*)")
        return main_l3(args)
    log = []
    calibrate(log)
    if "--crouch-ref" in args:
        print("\n".join(write_crouch_ref(log)))
        print("\n".join(log))
        return
    if "--crouch-fix" in args:
        print("\n".join(write_crouch_fix(log)))
        print("\n".join(log))
        return
    for w in CROUCH_DUR:
        ANIMS[f"hero.crouch.{w}"]["src"] = crouch_src(w)
    if "--crouch-check" in args:
        need = {k for k in ANIMS if k.startswith("hero.crouch.")} | {"hero.legs.idle"} | \
               {f"hero.torso.{w}.fwd" for w in WEAPONS}
        packed = process(log, only=need)
        print("\n".join(l for l in log if "crouch" in l))
        print("previews:", *preview_crouch(packed), sep="\n  ")
        return
    packed = process(log)
    if "--anchors" in args:
        print("anchors written:", build_anchors(packed))
        return
    packed.update(process_mount(log))
    if "--mount-ref" in args:
        print("\n".join(log))
        print("mount reference written:", write_mount_ref(packed))
        return
    if "--preview-only" not in args and packed:
        write_atlas(packed, log)
    print("\n".join(log))
    if "--no-preview" in args:
        return
    outs = [preview_scale_sheet(packed), preview_composites(packed)]
    for w in WEAPONS:
        outs.append(preview_run_fire(packed, w))
    outs += [preview_throw(packed, False), preview_throw(packed, True), preview_aim_sweep(packed),
             preview_aim_sweep(packed, pivot=(0.0, 0.33), name="hero2_aim_sweep_trueshoulder.gif")]
    outs += preview_mount(packed) or []
    outs += preview_crouch(packed) or []
    preview_contacts(packed)
    print("previews:", *[o for o in outs if o], sep="\n  ")


if __name__ == "__main__":
    main()
