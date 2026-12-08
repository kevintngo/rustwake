#!/usr/bin/env python3
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from packlib import Sheet, bbox, bleed, gif_frames, resize_rgba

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


def spec_paths():
    m = {}
    for fn in ("env_fx", "env_props", "env_ui", "kit_geo", "kit_fx", "kit_props", "kit_ui", "kit_sup"):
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


def clean_cutout(im, min_frac=0.004, thr=10):
    a = np.asarray(im).copy()
    al = a[:, :, 3]
    al[al < thr] = 0
    lab, n = ndimage.label(al > 40)
    if n > 1:
        sizes = ndimage.sum(np.ones_like(al), lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes >= sizes.max() * min_frac
        grown = ndimage.binary_dilation(keep[lab], iterations=3)
        al[~grown] = 0
    a[:, :, 3] = al
    a[al == 0, :3] = 0
    return Image.fromarray(a)


def trim_rgba(im, pad=2, keep_bottom=True):
    bb = bbox(np.asarray(im), 8)
    if bb is None:
        return im
    x0, y0, x1, y1 = bb
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad),
                    y1 if keep_bottom else min(im.height, y1 + pad)))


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


def premul(im):
    a = np.asarray(im).astype(np.float32) / 255.0
    a[:, :, :3] *= a[:, :, 3:4]
    return a


def unpremul(a):
    al = np.clip(a[:, :, 3:4], 0, 1)
    rgb = np.where(al > 1e-4, a[:, :, :3] / np.maximum(al, 1e-4), 0)
    return Image.fromarray((np.concatenate([np.clip(rgb, 0, 1), al], axis=2) * 255 + 0.5).astype(np.uint8))


def enemy_paint(im):
    try:
        import pack_chars
        return pack_chars.recolour(im, pack_chars.ENEMY_PAINT)
    except Exception as e:
        print("  could not use pack_chars.recolour, left as drawn:", e)
        return im


FOREIGN_SHEETS = {"fx2", "fx2_2"}


def pack_sheets(base, items, anims, maxw=MAXSHEET):
    groups, cur = [], []
    for it in sorted(items, key=lambda it: -max(f.height for f in it[1])):
        trial = Sheet("t", maxw)
        for x in cur + [it]:
            trial.add(*x[:5], x[5])
        rects = [(k, i, f) for k, fr, *_ in trial.items for i, f in enumerate(fr)]
        _, _, H = trial.layout(rects, maxw)
        if H > MAXSHEET and cur:
            groups.append(cur)
            cur = [it]
        else:
            cur.append(it)
    if cur:
        groups.append(cur)
    sheets = {}
    for gi, g in enumerate(groups):
        name = base if gi == 0 else f"{base}{gi + 1}"
        if name in FOREIGN_SHEETS:
            name = f"{base}_k{gi + 1}"
        sh = Sheet(name, maxw)
        for x in g:
            sh.add(*x[:5], x[5])
        sheets[name] = sh.pack(anims)
    for gi in range(len(groups) + 1, 6):
        for suf in ("", "@half"):
            if f"{base}{gi}" in FOREIGN_SHEETS:
                continue
            p = os.path.join(OUT, "atlas", f"{base}{gi}{suf}.webp")
            if os.path.exists(p):
                os.remove(p)
    return sheets


PPM = 160
GEO = {
    "plat.bough":      dict(src="plat_bough", kind="plat", scale=("deck", 0.55), caps=(0.5, 1.1), tile=(1.2, 2.6), flip=True),
    "plat.walkway":    dict(src="plat_walkway", kind="plat", scale=("deck", 0.38), caps=(0.4, 1.2), tile=(1.0, 2.4)),
    "plat.fungus":     dict(src="plat_fungus", kind="plat", scale=("w", 3.0), ends=(0.7, 0.6), level=False,
                            flip=True),
    "plat.lookout":    dict(src="plat_lookout", kind="plat", scale=("deck", 0.38), caps=(0.4, 1.1), tile=(0.9, 2.2)),
    "plat.raft":       dict(src="plat_raft", kind="plat", scale=("deck", 0.45), caps=(0.35, 0.8), tile=(0.8, 1.8)),
    "plat.plank":      dict(src="plat_plank", kind="plat", scale=("deck", 0.3), caps=(0.2, 0.45), tile=(0.45, 1.1),
                            frames="crumble"),
    "plat.stair":      dict(src="plat_stair", kind="plat", scale=("w", 3.5), caps=(0.4, 1.2), tile=(0.8, 1.8), level=False),
    "plat.scaffold":   dict(src="plat_scaffold", kind="plat", scale=("deck", 0.38), caps=(0.35, 1.0), tile=(0.8, 2.0)),
    "plat.slab":       dict(src="plat_slab", kind="plat", scale=("w", 3.6), caps=(0.4, 1.0), tile=(0.8, 1.8), level=False,
                            frames="crumble"),
    "plat.gantry":     dict(src="plat_gantry", kind="plat", scale=("deck", 0.42), caps=(0.4, 1.0), tile=(1.0, 2.4)),
    "plat.ledge":      dict(src="plat_ledge", kind="plat", scale=("w", 2.1), ends=(0.6, 0.6), level=False),
    "plat.watchtower": dict(src="plat_watchtower", kind="plat", scale=("span", 2.6), ends=(0.6, 0.6), maxhang=3.1,
                            level=False),
    "plat.mast":       dict(src="plat_mast", kind="plat", scale=("span", 2.5), ends=(0.7, 0.7), level=False, maxhang=5.4),
    "plat.deck":       dict(src="plat_deck", kind="plat", scale=("deck", 0.38), caps=(0.35, 1.0), tile=(1.0, 2.4)),
    "block.stub":      dict(src="block_stub", kind="block", scale=("h", 3.3), caps=(0.4, 1.5), tile=(0.8, 1.8), level=False,
                            flip=True),
    "block.pier":      dict(src="block_pier", kind="block", scale=("h", 3.3), caps=(0.4, 0.9), tile=(0.6, 1.4), level=False),
    "block.log":       dict(src="block_log", kind="block", scale=("h", 1.0), caps=(0.5, 0.9), tile=(0.8, 1.6), level=False,
                            flip=True),
    "block.wall_low":  dict(src="block_wall_low", kind="block", scale=("h", 1.2), ends=(0.5, 0.5),
                            level=False),
    "block.step":      dict(src="block_step", kind="block", scale=("h", 1.0), ends=(0.4, 0.4), level=False),
    "block.fortwall":  dict(src="block_fortwall", kind="block", scale=("w", 2.0), ends=(0.5, 0.5),
                            level=False, vcaps=(0.5, 2.6), vtile=(0.8, 1.6)),
    "block.terrace":   dict(src="block_terrace", kind="block", scale=("h", 1.2), caps=(0.4, 0.9), tile=(2.6, 4.4),
                            level=False, vcaps=(0.3, 0.2), vtile=(0.45, 0.7)),
    "bouncer.canopy":  dict(src="bouncer_canopy", kind="bouncer", scale=("span", 2.5), ends=(0.45, 0.45),
                            level=False, frames=("bounce", "shift", 0.3, 0.12), sink=0.03),
    "bouncer.tarp":    dict(src="bouncer_tarp", kind="bouncer", scale=("span", 2.0), ends=(0.4, 0.4),
                            level=False, frames=("bounce", "shift", 0.3, 0.12), sink=0.03),
    "bouncer.tent":    dict(src="bouncer_tent", kind="bouncer", scale=("span", 3.0), ends=(0.5, 0.5),
                            level=False, frames=("bounce", "compress", 0.35, 0.12), sink=0.03),
    "prop.dock":       dict(src="prop_dock", kind="plat", scale=("deck", 0.36), caps=(0.12, 0.4), capsR=(0.9, 1.4),
                            tile=(0.6, 1.4), level=False, maxhang=0.85),
}
GEO_TWEAK = {
    "block.log": dict(scale=("hang", 1.0)),
    "block.wall_low": dict(scale=("hang", 1.2)),
    "block.step": dict(scale=("hang", 1.0)),
    "block.fortwall": dict(fill=7.0),
    "block.terrace": dict(fill=1.2),
    "plat.watchtower": dict(legs=dict(hang=3.0, extend=False, fit=0.7)),
    "plat.mast": dict(legs=dict(hang=5.2, extend=True)),
    "plat.lookout": dict(legs=dict(hang=3.7, extend=True, post=1.0)),
    "plat.scaffold": dict(legs=dict(hang=3.7, extend=True, post=1.0)),
    "bouncer.canopy": dict(level=True, legs=dict(hang=1.0, extend=False, fit=0.6)),
    "bouncer.tarp": dict(level=True, posts=dict(hang=0.9, width=0.13)),
}
ALIASES_GEO = {"plat.lift": "plat.scaffold"}
GEO_ZONE = {
    "plat.bough": "A", "plat.fungus": "A", "plat.lookout": "A", "block.log": "A", "bouncer.canopy": "A",
    "block.stub": "B", "block.pier": "B", "plat.raft": "B", "plat.plank": "B",
    "block.wall_low": "C", "block.step": "C", "plat.stair": "C", "plat.scaffold": "C", "plat.slab": "C",
    "plat.gantry": "C", "plat.ledge": "C", "block.fortwall": "C",
    "block.terrace": "D", "bouncer.tent": "D", "plat.watchtower": "D", "plat.mast": "D", "prop.dock": "B",
}


def runs_down(solid):
    run = np.zeros(solid.shape, np.int32)
    acc = np.zeros(solid.shape[1], np.int32)
    for r in range(solid.shape[0] - 1, -1, -1):
        acc = np.where(solid[r], acc + 1, 0)
        run[r] = acc
    return run


def surface_profile(al, minrun):
    run = runs_down(al > 128)
    thick = run.max(axis=0)
    top = run.argmax(axis=0)
    top = np.where(thick >= minrun, top, -1)
    return top, np.where(thick >= minrun, thick, 0)


def robust_fit(xs, ys, deg, tol):
    inl = np.ones(len(xs), bool)
    p = None
    for _ in range(6):
        if inl.sum() < deg + 3:
            break
        p = np.polyfit(xs[inl], ys[inl], deg)
        res = np.abs(ys - np.polyval(p, xs))
        new = res < max(tol, 2.5 * np.median(res[inl]))
        if (new == inl).all():
            break
        inl = new
    return p, inl


def analyse(im, cfg):
    al = np.asarray(im)[:, :, 3]
    H, W = al.shape
    top, thick = surface_profile(al, max(6, int(H * 0.03)))
    cols = np.arange(W)
    x0, x1 = 0, W - 1
    sel = (top >= 0) & (cols > x0 + 0.12 * W) & (cols < x1 - 0.12 * W)
    xs, ys = cols[sel], top[sel].astype(np.float64)
    shifts = np.zeros(W, np.int32)
    if len(xs) < 10:
        return dict(top=float(np.median(top[top >= 0])), thick=float(np.median(thick[top >= 0])), shifts=shifts)
    p, inl = robust_fit(xs, ys, 2 if cfg.get("level", True) else 1, max(3, 0.012 * H))
    if cfg.get("level", True):
        fit = np.polyval(p, np.clip(cols, xs[inl].min(), xs[inl].max()))
        ref = float(np.median(ys[inl]))
        shifts = np.round(ref - fit).astype(np.int32)
        if np.abs(shifts).max() <= 1:
            shifts[:] = 0
        surf = ref
    else:
        surf = float(np.median(ys[inl]))
    return dict(top=surf, thick=float(np.median(thick[sel][inl])), shifts=shifts)


def apply_shifts(im, shifts):
    a = np.asarray(im)
    pad = int(np.abs(shifts).max())
    big = np.zeros((a.shape[0] + 2 * pad, a.shape[1], 4), np.uint8)
    for c in range(a.shape[1]):
        s = pad + shifts[c]
        big[s:s + a.shape[0], c] = a[:, c]
    return Image.fromarray(big), pad


def band_costs(P, k):
    H, W = P.shape[:2]
    F = P.copy()
    F[:, :, 3] *= 2.0
    F = F.reshape(H, W, 4).transpose(1, 0, 2).reshape(W, -1).astype(np.float64)
    n = (F * F).sum(axis=1)
    with np.errstate(all="ignore"):
        Dm = np.maximum(n[:, None] + n[None, :] - 2 * (F @ F.T), 0) / max(1, F.shape[1])
    assert np.isfinite(Dm).all()
    return Dm


def bandf(Dm, x, y, k):
    W = Dm.shape[0]
    if x < 0 or y < 0 or x + k > W or y + k > W:
        return np.inf
    i = np.arange(k)
    return float(Dm[x + i, y + i].sum())


def bandb(Dm, x, y, k):
    if x - k < 0 or y - k < 0:
        return np.inf
    i = np.arange(1, k + 1)
    return float(Dm[x - i, y - i].sum())


def choose_slices(P, capsL, capsR, tile, k):
    W = P.shape[1]
    Dm = band_costs(P, k)
    tmin, tmax = tile
    best = None
    for b in range(capsL[0] + tmin, W - capsR[0] - k + 1, 2):
        ca = [(bandf(Dm, a, b, k), a) for a in range(max(k, b - tmax), b - tmin + 1)]
        cl = [(bandb(Dm, c, b, k), c) for c in range(max(k, capsL[0]), min(capsL[1], W // 2) + 1)]
        cr = [(bandf(Dm, c, b, k), c) for c in range(max(W // 2, W - capsR[1]), W - capsR[0] - k + 1)]
        if not ca or not cl or not cr:
            continue
        ea, ll, rr = min(ca), min(cl), min(cr)
        tot = ea[0] + ll[0] + rr[0]
        if best is None or tot < best[0]:
            best = (tot, ll[1], ea[1], b, rr[1], ea[0], ll[0], rr[0])
    return best


def build_slices(P, cl, a, b, cr, k, axis=1):
    S = P if axis == 1 else P.transpose(1, 0, 2)
    v = ((np.arange(k) + 1) / k)[None, :, None]
    w = (np.arange(k) / k)[None, :, None]
    LC = S[:, :cl].copy()
    LC[:, cl - k:cl] = S[:, cl - k:cl] * (1 - v) + S[:, b - k:b] * v
    T = S[:, a:b].copy()
    T[:, :k] = S[:, b:b + k] * (1 - w) + S[:, a:a + k] * w
    RC = S[:, cr:].copy()
    RC[:, :k] = S[:, b:b + k] * (1 - w) + S[:, cr:cr + k] * w
    out = np.concatenate([LC, T, RC], axis=1)
    return out if axis == 1 else out.transpose(1, 0, 2)


def register(base, other):
    A = (np.asarray(base)[:, :, 3] > 128).astype(np.float32)
    B = (np.asarray(other)[:, :, 3] > 128).astype(np.float32)
    f = np.fft.rfft2(A) * np.conj(np.fft.rfft2(B))
    cc = np.fft.irfft2(f, s=A.shape)
    dy, dx = np.unravel_index(np.argmax(cc), cc.shape)
    if dy > A.shape[0] // 2:
        dy -= A.shape[0]
    if dx > A.shape[1] // 2:
        dx -= A.shape[1]
    moved = Image.new("RGBA", other.size, (0, 0, 0, 0))
    moved.paste(other, (int(dx), int(dy)))
    iou = (np.minimum(A, (np.asarray(moved)[:, :, 3] > 128)).sum() /
           max(1, np.maximum(A, (np.asarray(moved)[:, :, 3] > 128)).sum()))
    return moved, (int(dx), int(dy)), float(iou)


def bounce_frames(P, top, L, R, how, squash, rebound):
    H, W = P.shape[:2]
    up = int(np.ceil(rebound * PPM)) + 2
    down = int(np.ceil(squash * PPM)) + 2
    cols = np.arange(W)
    t = np.clip((cols - L) / max(1, W - L - R), 0, 1)
    prof = np.sin(np.pi * t) ** 1.3
    out = []
    for amp in (0.0, squash, -rebound):
        d = amp * PPM * prof
        C = np.zeros((H + up + down, W, 4), np.float32)
        for c in range(W):
            col = P[:, c]
            if how == "shift" or d[c] == 0:
                src = np.arange(H + up + down) - up - d[c]
            else:
                bot = H - 1
                rows = np.arange(H + up + down) - up
                src = bot - (bot - rows) * (bot - top) / max(1.0, (bot - top - d[c]))
            ok = (src >= 0) & (src <= H - 1)
            s0 = np.clip(np.floor(src).astype(int), 0, H - 1)
            s1 = np.clip(s0 + 1, 0, H - 1)
            f = (src - np.floor(src))[:, None]
            C[ok, c] = (col[s0] * (1 - f) + col[s1] * f)[ok]
        out.append(C)
    return out, up


def underside(al, top, sl, inset):
    H, W = al.shape
    r0 = int(np.ceil(top)) + 1
    ends = []
    for c0, c1 in ((inset[0], sl[0]), (W - sl[1], W - inset[1])):
        d = []
        for c in range(max(0, c0), min(W, c1)):
            col = al[r0:, c] > 0.5
            if len(col) and col[0]:
                clear = np.nonzero(~col)[0]
                d.append((clear[0] if len(clear) else len(col)) + r0)
        if d:
            ends.append(float(np.median(d)))
    return round((min(ends) - top) / PPM, 3) if ends else 0.0


def make_geo(key, cfg):
    cfg = {**cfg, **GEO_TWEAK.get(key, {})}
    raw = load_rgba(cfg["src"])
    if raw is None:
        print("geo: no drawing yet for", key)
        return None
    base = clean_cutout(raw)
    extra_src = []
    if cfg.get("frames") == "crumble":
        cr_im = load_rgba(cfg["src"] + "_cracked")
        if cr_im is None:
            print("geo: no cracked drawing yet for", key, "(whole frame used twice)")
            extra_src = [base]
        else:
            cr_im = clean_cutout(cr_im)
            if cr_im.size != base.size:
                cr_im = cr_im.resize(base.size, Image.LANCZOS)
            moved, sh, iou = register(base, cr_im)
            print(f"  {key}: cracked frame registered by {sh}, overlap {iou:.2f}")
            extra_src = [moved]
    bb = bbox(np.asarray(base), 8)
    crop0 = base.crop(bb)
    an = analyse(crop0, cfg)
    imgs = [base] + extra_src
    shifts_full = np.zeros(base.width, np.int32)
    shifts_full[bb[0]:bb[2]] = an["shifts"]
    pad = 0
    if shifts_full.any():
        res = [apply_shifts(im, shifts_full) for im in imgs]
        imgs = [r[0] for r in res]
        pad = res[0][1]
        print(f"  {key}: levelled, column shifts {int(an['shifts'].min())}..{int(an['shifts'].max())} px")
    boxes = [bbox(np.asarray(im), 8) for im in imgs]
    X0 = min(b[0] for b in boxes)
    Y0 = min(b[1] for b in boxes)
    X1 = max(b[2] for b in boxes)
    Y1 = max(b[3] for b in boxes)
    imgs = [im.crop((X0, Y0, X1, Y1)) for im in imgs]
    surf = an["top"] + (bb[1] + pad - Y0)
    imgs = [grade(im, "plat", zone=GEO_ZONE.get(key), name=key) for im in imgs]
    Wp, Hp = X1 - X0, Y1 - Y0
    rule, units = cfg["scale"]
    al0 = np.asarray(imgs[0])[:, :, 3]
    if rule == "deck":
        s = units * PPM / max(1.0, an["thick"])
    elif rule == "h":
        s = units * PPM / Hp
    elif rule == "hang":
        mid = al0[:, int(Wp * 0.25):int(Wp * 0.75)] > 128
        first = float(np.median(mid.argmax(axis=0)))
        s = units * PPM / max(1.0, Hp - first)
    elif rule == "w":
        s = units * PPM / Wp
    else:
        r = int(min(Hp - 1, surf + 0.02 * Hp))
        xs = np.nonzero(al0[r] > 128)[0]
        s = units * PPM / max(1, xs.max() - xs.min() + 1)
    P = [premul(resize_rgba(im, s)) for im in imgs]
    H, W = P[0].shape[:2]
    surf_s = surf * s
    natural = W / PPM
    if cfg.get("maxhang") and H - surf_s > cfg["maxhang"] * PPM:
        H = int(surf_s + cfg["maxhang"] * PPM)
        P = [p[:H] for p in P]
    sink = cfg.get("sink", 0.04 if cfg["kind"] != "block" else 0.02)
    meta = {"kind": cfg["kind"]}
    k = max(4, int(0.08 * PPM))
    if "vcaps" in cfg:
        ct = cfg["vcaps"][0] * PPM
        cb = cfg["vcaps"][1] * PPM
        vt = (int(cfg["vtile"][0] * PPM), int(cfg["vtile"][1] * PPM))
        Pt = P[0].transpose(1, 0, 2)
        best = None
        if H > ct + cb + vt[0]:
            best = choose_slices(Pt, (int(ct * 0.8), int(ct * 1.3)), (int(cb * 0.8), int(cb * 1.2)), vt, k)
        if best:
            _, tcl, ta, tb, tcr, *_ = best
            P = [build_slices(p, tcl, ta, tb, tcr, k, axis=0) for p in P]
            H = P[0].shape[0]
            vtile = tb - ta
            bot = H - (tcl + vtile)
            if cfg.get("fill"):
                al = P[0][:, :, 3]
                first = float(np.median((al[:, int(al.shape[1] * 0.25):int(al.shape[1] * 0.75)] > 0.5).argmax(axis=0)))
                n = max(1, int(round((first + cfg["fill"] * PPM - tcl - bot) / vtile)))
                P = [np.concatenate([p[:tcl]] + [p[tcl:tcl + vtile]] * n + [p[tcl + vtile:]], axis=0) for p in P]
                H = P[0].shape[0]
            meta["vslice"] = [tcl, bot]
            meta["vtile"] = vtile
            print(f"  {key}: vertical slices top {tcl}px, tile {tb - ta}px, bottom {meta['vslice'][1]}px")
    W = P[0].shape[1]
    mode = "stretch" if "ends" in cfg else "tile"
    if mode == "tile":
        caps = (int(cfg["caps"][0] * PPM), int(cfg["caps"][1] * PPM))
        tile = (int(cfg["tile"][0] * PPM), int(cfg["tile"][1] * PPM))
        capsR = (int(cfg["capsR"][0] * PPM), int(cfg["capsR"][1] * PPM)) if "capsR" in cfg else caps
        best = choose_slices(P[0], caps, capsR, tile, k)
        if best is None:
            print(f"  {key}: too short to slice ({W}px), stretched instead")
            mode = "stretch"
        else:
            tot, cl, a, b, cr, ea, ll, rr = best
            P = [build_slices(p, cl, a, b, cr, k) for p in P]
            meta["slice"] = [cl, W - cr]
            meta["tile"] = b - a
            print(f"  {key}: caps {cl}+{W - cr}px, tile {b - a}px  (seam costs {ea:.4f} {ll:.4f} {rr:.4f})")
    if mode == "stretch":
        ends = cfg.get("ends", (0.4, 0.4))
        meta["slice"] = [min(int(ends[0] * PPM), W // 3), min(int(ends[1] * PPM), W // 3)]
    meta["mid"] = mode
    H, W = P[0].shape[:2]
    if cfg["kind"] == "block":
        al = P[0][:, :, 3]
        mid = al[:, int(W * 0.25):int(W * 0.75)]
        first = (mid > 0.5).argmax(axis=0)
        surf_s = float(np.median(first))
    top = surf_s + sink * PPM
    al = P[0][:, :, 3]
    r = int(min(H - 1, top))
    xs = np.nonzero(al[r] > 0.5)[0]
    inset = [0, 0] if cfg["kind"] == "block" or len(xs) == 0 else [int(xs.min()), int(W - 1 - xs.max())]
    feet = None
    if "legs" in cfg:
        P, feet, vs = ground_legs(P, top, cfg["legs"], key, GEO_ZONE.get(key))
        if vs:
            meta["vslice"], meta["vtile"] = vs
    elif "posts" in cfg:
        P, feet = post_legs(P, top, meta["slice"], cfg["posts"], key, GEO_ZONE.get(key))
    H, W = P[0].shape[:2]
    if feet is None:
        rows = np.nonzero((P[0][:, :, 3] > 0.5).any(axis=1))[0]
        feet = int(rows.max()) + 1 if len(rows) else H
    frames = P
    if isinstance(cfg.get("frames"), tuple):
        _, how, squash, rebound = cfg["frames"]
        frames, up = bounce_frames(P[0], top, meta["slice"][0], meta["slice"][1], how, squash, rebound)
        top += up
        feet += up
        H = frames[0].shape[0]
        for C in frames:
            C[int(round(feet)):] = 0
    if "vslice" in meta and "legs" in cfg and isinstance(cfg.get("frames"), tuple):
        meta["vslice"] = [meta["vslice"][0] + up, meta["vslice"][1] + (H - feet)]
    meta.update(top=round(top, 1), inset=inset, size=[round(W / PPM, 3), round(H / PPM, 3)],
                feet=int(round(feet)), hang=round((feet - top) / PPM, 3))
    if key in SUPPORT:
        meta["support"] = SUPPORT[key]
        if SUPPORT[key] != "self":
            meta["under"] = underside(P[0][:, :, 3], top, meta["slice"], inset)
    if cfg.get("flip"):
        meta["flip"] = True
    out = [unpremul(f) for f in frames]
    meta["natural"] = round(natural, 3)
    print(f"  {key}: natural {natural:.2f} u wide; sprite {W}x{H}px = {W / PPM:.2f} x {H / PPM:.2f} u, top row {top:.1f}, inset {inset}, "
          f"slice {meta['slice']}, deck {an['thick'] * s / PPM:.2f} u, frames {len(out)}")
    return out, (inset[0], top), meta


SUPPORT = {
    "plat.bough": "trunk", "plat.walkway": "ropes", "plat.fungus": "trunk", "plat.lookout": "self",
    "plat.raft": "float", "plat.plank": "legs", "plat.stair": "bracket", "plat.scaffold": "self",
    "plat.slab": "bracket", "plat.gantry": "legs", "plat.ledge": "bracket", "plat.watchtower": "self",
    "plat.mast": "self", "plat.deck": "legs", "prop.dock": "self",
    "bouncer.canopy": "self", "bouncer.tarp": "self", "bouncer.tent": "self",
}
SUPS = {
    "sup.post":        dict(src="sup_post", obj=(0, 1), kind="vertical", width=0.35, pct=50, plain=(0.8, 1.15),
                            top=(0.1, 0.45), tile=(0.6, 1.4), origin="top"),
    "sup.strut_steel": dict(src="sup_strut_steel", obj=(0, 1), kind="vertical", width=0.3, pct=50, plain=(0.8, 1.15),
                            top=(0.1, 0.45), tile=(0.6, 1.4), origin="top"),
    "sup.rope":        dict(src="sup_rope", obj=(0, 1), kind="vertical", width=0.12, pct=60, plain=(0.7, 1.2),
                            top=(0.08, 0.3), tile=(0.4, 1.2), origin="bottom"),
    "sup.chain":       dict(src="sup_rope_chain", obj=(1, 2), kind="vertical", width=0.14, pct=85, plain=(0.3, 1.1),
                            top=(0.08, 0.3), tile=(0.3, 1.0), origin="bottom"),
    "sup.bracket_wood":  dict(src="sup_brackets", obj=(0, 3), kind="bracket", width=0.9),
    "sup.bracket_stone": dict(src="sup_brackets", obj=(1, 3), kind="bracket", width=0.7),
    "sup.brace":       dict(src="sup_brackets", obj=(2, 3), kind="brace", length=1.6, angle=45),
}
SUP_PARTS = {}


def split_columns(im, n, gap=40):
    a = np.asarray(im)
    occ = (a[:, :, 3] > 40).any(axis=0)
    lab, k = ndimage.label(ndimage.binary_dilation(occ, iterations=gap // 2))
    runs = []
    for i in range(1, k + 1):
        xs = np.nonzero((lab == i) & occ)[0]
        runs.append((int((a[:, xs.min():xs.max() + 1, 3] > 40).sum()), int(xs.min()), int(xs.max()) + 1))
    if len(runs) < n:
        return None
    runs = sorted(sorted(runs, reverse=True)[:n], key=lambda r: r[1])
    return [trim_rgba(im.crop((x0, 0, x1, im.height)), 0, keep_bottom=False) for _, x0, x1 in runs]


def resample_rows(A, n):
    if A.shape[0] == n:
        return A.copy()
    out = np.empty((n, A.shape[1], 4), np.float32)
    for c in range(4):
        out[:, :, c] = np.asarray(Image.fromarray(A[:, :, c]).resize((A.shape[1], n), Image.BICUBIC))
    return np.clip(out, 0, 1)


def rotate_rgba(im, deg):
    a = premul(im)
    chans = [np.asarray(Image.fromarray(a[:, :, c]).rotate(deg, Image.BICUBIC, expand=True)) for c in range(4)]
    return unpremul(np.clip(np.stack(chans, axis=2), 0, 1))


def over(dst, src, x, y):
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    dst[y0:y1, x0:x1] = s + d * (1 - s[:, :, 3:4])


def under(dst, src, x, y):
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    dst[y0:y1, x0:x1] = d + s * (1 - d[:, :, 3:4])


def row_widths(al):
    w = np.zeros(al.shape[0])
    for r in range(al.shape[0]):
        xs = np.nonzero(al[r])[0]
        if len(xs):
            w[r] = xs.max() - xs.min() + 1
    return w


def plain_rows(widths, shaft, plain, run):
    ok = (widths >= shaft * plain[0]) & (widths <= shaft * plain[1])
    H = len(widths)
    foot = H
    for r in range(H - 1, run, -1):
        if ok[r - run:r].all():
            foot = r
            break
    topend = 0
    for r in range(0, H - run):
        if ok[r:r + run].all():
            topend = r
            break
    return topend, foot


def vertical_sup(key, cfg, raw):
    al = np.asarray(raw)[:, :, 3] > 128
    widths = row_widths(al)
    H0 = len(widths)
    midw = widths[int(H0 * 0.3):int(H0 * 0.7)]
    shaft = float(np.percentile(midw[midw > 0], cfg["pct"]))
    topend, foot = plain_rows(widths, shaft, cfg["plain"], int(max(8, 3 * shaft)))
    s = cfg["width"] * PPM / shaft
    if key == "sup.post":
        cx = [np.nonzero(al[r])[0].mean() for r in range(int(H0 * 0.3), int(H0 * 0.7)) if al[r].any()]
        wide = np.nonzero(widths[:max(1, topend)] > shaft * 1.08)[0]
        SUP_PARTS["post"] = dict(raw=raw, shaft_w=shaft, topend=topend, foot=foot, cx=float(np.median(cx)), s=s,
                                 strap0=int(wide.min()) if len(wide) else 0)
    P = premul(resize_rgba(grade(raw, "plat", name=key), s))
    H, W = P.shape[:2]
    k = max(4, int(0.06 * PPM))
    t0 = max(k, int(topend * s))
    f0 = int((H0 - foot) * s) + k
    tops = (max(k, t0, int(cfg["top"][0] * PPM)), max(t0, int(cfg["top"][1] * PPM)) + 1)
    foots = (f0, f0 + int(0.3 * PPM))
    tile = (int(cfg["tile"][0] * PPM), int(cfg["tile"][1] * PPM))
    best = choose_slices(P.transpose(1, 0, 2), tops, foots, tile, k)
    if best is None:
        print(f"  {key}: could not cut a repeating band ({H}px tall)")
        return None
    _, tcl, ta, tb, tcr, ea, ll, rr = best
    if key == "sup.post":
        SUP_PARTS["post"].update(cut=(tcl, ta, tb, tcr), k=k)
    Q = build_slices(P, tcl, ta, tb, tcr, k, axis=0)
    Hq = Q.shape[0]
    alq = Q[:, :, 3] > 0.5
    rows = [r for r in range(tcl, tcl + tb - ta) if alq[r].any()]
    cx = float(np.median([np.nonzero(alq[r])[0].mean() for r in rows]))
    oy = 0.0 if cfg["origin"] == "top" else float(Hq)
    meta = {"kind": "support", "origin": cfg["origin"], "vslice": [tcl, Hq - (tcl + tb - ta)], "vtile": tb - ta,
            "width": cfg["width"], "size": [round(W / PPM, 3), round(Hq / PPM, 3)]}
    print(f"  {key}: {W}x{Hq}px = {W / PPM:.2f} x {Hq / PPM:.2f} u, top cap {tcl}px, band {tb - ta}px, foot "
          f"{meta['vslice'][1]}px (seam costs {ea:.4f} {ll:.4f} {rr:.4f})")
    return key, [unpremul(Q)], [(cx, oy)], PPM, 0.1, meta


def bracket_sup(key, cfg, raw):
    im = resize_rgba(grade(raw, "plat", name=key), cfg["width"] * PPM / raw.width)
    al = np.asarray(im)[:, :, 3] > 128
    widths = row_widths(al)
    top = int(np.nonzero(widths > 0.5 * im.width)[0].min())
    x0 = int(np.nonzero(al[top:top + 6].any(axis=0))[0].min())
    meta = {"kind": "support", "origin": "topleft", "flip": True, "size": [round(im.width / PPM, 3), round(im.height / PPM, 3)]}
    print(f"  {key}: {im.width}x{im.height}px = {im.width / PPM:.2f} x {im.height / PPM:.2f} u, anchor ({x0},{top})")
    return key, [im], [(x0, top)], PPM, 0.1, meta


def brace_sup(key, cfg, raw):
    im = resize_rgba(grade(raw, "plat", name=key), cfg["length"] * PPM / raw.width)
    im = trim_rgba(rotate_rgba(im, cfg["angle"]), 0, keep_bottom=False)
    al = np.asarray(im)[:, :, 3] > 128
    ys, xs = np.nonzero(al)
    th = cfg["length"] * PPM * raw.height / raw.width
    ang = np.radians(cfg["angle"])
    proj = xs * np.cos(ang) - ys * np.sin(ang)
    sel = proj < proj.min() + 0.5 * th
    ox, oy = float(xs[sel].mean()), float(ys[sel].mean())
    meta = {"kind": "support", "origin": "lower", "angle": cfg["angle"], "len": cfg["length"], "flip": True,
            "size": [round(im.width / PPM, 3), round(im.height / PPM, 3)]}
    print(f"  {key}: {im.width}x{im.height}px, {cfg['length']} u at {cfg['angle']} deg, lower end at ({ox:.0f},{oy:.0f})")
    return key, [im], [(ox, oy)], PPM, 0.1, meta


def make_sups():
    items = []
    sheets = {}
    for key, cfg in SUPS.items():
        src, (i, n) = cfg["src"], cfg["obj"]
        if src not in sheets:
            im = load_rgba(src)
            sheets[src] = None if im is None else split_columns(clean_cutout(im, min_frac=0.0005), n)
        objs = sheets[src]
        if not objs:
            print("sup: no drawing yet for", key)
            continue
        raw = objs[i]
        fn = {"vertical": vertical_sup, "bracket": bracket_sup, "brace": brace_sup}[cfg["kind"]]
        it = fn(key, cfg, raw)
        if it:
            items.append(it)
    return items


def foot_pad(leg_w, zone, name):
    pp = SUP_PARTS.get("post")
    if not pp:
        return None
    raw = pp["raw"].crop((0, pp["foot"], pp["raw"].width, pp["raw"].height))
    sc = leg_w / pp["shaft_w"]
    return premul(resize_rgba(grade(raw, "plat", zone=zone, name=name), sc)), pp["cx"] * sc


def post_shaft(width, length, zone, name):
    pp = SUP_PARTS.get("post")
    if not pp:
        return None
    raw = pp["raw"].crop((0, pp["topend"] + (pp["foot"] - pp["topend"]) // 4, pp["raw"].width, pp["foot"]))
    sc = width / pp["shaft_w"]
    g = premul(resize_rgba(grade(raw, "plat", zone=zone, name=name), sc))
    return resample_rows(g, max(2, int(round(length)))), pp["cx"] * sc


def post_column(width, zone, name):
    pp = SUP_PARTS.get("post")
    if not pp or "cut" not in pp:
        return None
    sc = width / pp["shaft_w"]
    A = premul(resize_rgba(grade(pp["raw"], "plat", zone=zone, name=name), sc))
    f = sc / pp["s"]
    tcl, ta, tb, tcr = (int(round(v * f)) for v in pp["cut"])
    Q = build_slices(A, tcl, ta, tb, tcr, max(3, int(round(pp["k"] * f))), axis=0)
    st = min(int(pp["strap0"] * sc), tcl - 2)
    return Q[st:tcl], Q[tcl:tcl + (tb - ta)], pp["cx"] * sc


def ground_legs(P, top, lg, key, zone):
    al = P[0][:, :, 3] > 0.5
    faint = P[0][:, :, 3] > 0.08
    H, W = al.shape
    low = np.where(al.any(axis=0), H - 1 - np.argmax(al[::-1], axis=0), -1)
    tol = int(lg.get("tol", 0.08) * PPM)
    lab, n = ndimage.label(low >= H - 1 - tol)
    legs = []
    for i in range(1, n + 1):
        xs = np.nonzero(lab == i)[0]
        if len(xs) >= 4:
            legs.append([int(xs.min()), int(xs.max()) + 1, int(low[xs].min())])
    if not legs:
        print(f"  {key}: no legs found")
        return P, None, None
    cut = min(l[2] for l in legs)
    legmask = np.zeros(W, bool)
    for x0, x1, _ in legs:
        legmask[max(0, x0 - 2):x1 + 2] = True
    r0 = cut
    while r0 > top + 0.3 * PPM and not (faint[r0 - 1] & ~legmask).any():
        r0 -= 1
    band = cut + 1 - r0
    if lg.get("post"):
        return post_extend(P, top, lg, key, zone, legs, cut, al)
    if not lg.get("extend") or band < 6:
        r0 = int(max(top + 0.3 * PPM, cut - lg.get("fit", 0.6) * PPM))
        band = cut + 1 - r0
    pads = []
    for x0, x1, _ in legs:
        xs = np.nonzero(al[cut, x0:x1])[0]
        lw = (xs.max() - xs.min() + 1) if len(xs) else (x1 - x0)
        pad = foot_pad(lw, zone, key) if lg.get("pads", True) else None
        pads.append((x0 + (xs.min() if len(xs) else 0), lw, pad))
    ph = max((p[2][0].shape[0] for p in pads if p[2] is not None), default=0)
    lap = 3 if ph else 0
    target = int(round(top + lg["hang"] * PPM))
    L = target - ph + lap - r0
    nrep = max(1, int(round(L / band))) if lg.get("extend") else 1
    out = []
    for F in P:
        blk = resample_rows(np.concatenate([F[r0:cut + 1]] * nrep, axis=0), L)
        G = np.concatenate([F[:r0], blk, np.zeros((target - (r0 + L), W, 4), np.float32)], axis=0)
        for lx, lw, pad in pads:
            if pad is not None:
                arr, cx = pad
                over(G, arr, int(round(lx + lw / 2 - cx)), target - arr.shape[0])
        out.append(G)
    feet = target
    vs = None
    if lg.get("extend"):
        vs = ([int(r0), int(target - (r0 + L) + lap)], round((L - lap) / nrep, 2))
    print(f"  {key}: {len(legs)} legs cut flat at row {cut}, lower stretch {band}px x{nrep} -> {L}px, pads {ph}px, "
          f"feet at {feet} = {(feet - top) / PPM:.2f} u below the surface")
    return out, feet, vs


def post_extend(P, top, lg, key, zone, legs, cut, al):
    H, W = al.shape
    widths = []
    for x0, x1, _ in legs:
        xs = np.nonzero(al[cut, x0:x1])[0]
        widths.append((x0 + (xs.min() if len(xs) else 0), (xs.max() - xs.min() + 1) if len(xs) else (x1 - x0)))
    lw = int(round(np.mean([w for _, w in widths]) * lg.get("post", 1.0)))
    col = post_column(lw, zone, key)
    pad = foot_pad(lw, zone, key)
    if col is None or pad is None:
        print(f"  {key}: no post drawing yet, legs left short")
        return P, None, None
    strap, bandp, cx = col
    parr, pcx = pad
    ph, sh, vt = parr.shape[0], strap.shape[0], bandp.shape[0]
    target = int(round(top + lg["hang"] * PPM))
    y_strap = cut - sh // 2
    T = y_strap + sh
    lap = 3
    need = target - ph + lap - T
    n = max(1, int(round(need / vt)))
    colarr = np.concatenate([strap, resample_rows(np.concatenate([bandp] * n, axis=0), need)], axis=0)
    out = []
    for F in P:
        G = np.concatenate([F[:cut + 1], np.zeros((target - (cut + 1), W, 4), np.float32)], axis=0)
        for lx, w in widths:
            over(G, colarr, int(round(lx + w / 2 - cx)), y_strap)
            over(G, parr, int(round(lx + w / 2 - pcx)), target - ph)
        out.append(G)
    vs = ([int(T), int(target - (T + need) + lap)], round((need - lap) / n, 2))
    print(f"  {key}: {len(legs)} legs cut flat at row {cut}, continued as posts {lw}px wide (band {vt}px x{n}), "
          f"pads {ph}px, feet at {target} = {(target - top) / PPM:.2f} u below the surface")
    return out, target, vs


def post_legs(P, top, sl, pc, key, zone):
    al = P[0][:, :, 3] > 0.5
    H, W = al.shape
    pw = int(pc["width"] * PPM)
    target = int(round(top + pc["hang"] * PPM))
    pad = foot_pad(pw, zone, key)
    ph = pad[0].shape[0] if pad else 0
    rows = al[max(0, int(top - 0.1 * PPM)):int(top + 0.12 * PPM)]
    ends = []
    for x0, x1 in ((0, sl[0]), (W - sl[1], W)):
        xs = np.nonzero(rows[:, x0:x1].any(axis=0))[0] + x0
        if not len(xs):
            continue
        runs = np.split(xs, np.nonzero(np.diff(xs) > 2)[0] + 1)
        run = runs[0] if x0 == 0 else runs[-1]
        cx = float(run.mean())
        yb = int(top)
        ends.append((cx, yb))
    out = []
    for F in P:
        G = np.concatenate([F, np.zeros((max(0, target - H), W, 4), np.float32)], axis=0)[:max(H, target)]
        for cx, yb in ends:
            sh = post_shaft(pw, target - ph + 3 - yb, zone, key)
            if sh:
                under(G, sh[0], int(round(cx - sh[1])), yb)
            if pad:
                over(G, pad[0], int(round(cx - pad[1])), target - ph)
        out.append(G)
    print(f"  {key}: tie-off posts at x {[round(e[0]) for e in ends]}, feet at {target} = {pc['hang']} u below the surface")
    return out, target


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
        "pickup.grenades": (1, 0, "w", 0.8, "b"), "pickup.heart": (1, 1, "w", 0.6, "b"), "pickup.medal": (1, 2, "h", 0.48, "b")}),
}
PROP_EXACT = {"prop.sandbags": (2.2, 0.9), "prop.container": (4.0, 1.2)}
SINGLE = {"prop.sandbags", "pickup.medal"}
SHORTEN = {"prop.container"}
ENEMY_DEBRIS = {"debris.helmet", "debris.shield"}


def tile_seamless(im, frac=0.1):
    a = np.asarray(im).astype(np.float32)
    w = a.shape[1]
    o = int(w * frac)
    ramp = np.linspace(0, 1, o)[None, :, None]
    left = a[:, :o] * ramp + a[:, w - o:] * (1 - ramp)
    b = np.concatenate([left, a[:, o:w - o]], axis=1)
    return Image.fromarray(np.clip(b, 0, 255).astype(np.uint8))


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


def prop_item(key, im, how, units, anc, exact=None, role="prop"):
    a = np.asarray(im)
    bb = bbox(a)
    if bb is None:
        print("props: empty drawing for", key)
        return None
    x0, y0, x1, y1 = bb
    w, h = x1 - x0, y1 - y0
    scale = units * PROP_PPM / (w if how == "w" else h)
    crop = grade(im.crop(bb), role, name=key)
    if exact and w / h > exact[0] / exact[1] * 1.08 and key in SHORTEN:
        crop = shorten(crop, exact[0] / exact[1])
        w, h = crop.size
    if exact:
        tw, th = exact[0] * PROP_PPM, exact[1] * PROP_PPM
        crop = resize_rgba(crop.resize((w, int(round(w * th / tw))), Image.LANCZOS), tw / w)
        im2 = crop
    else:
        im2 = resize_rgba(crop, scale)
    if anc == "b":
        ox, oy = im2.width / 2, im2.height
    else:
        ox, oy = im2.width / 2, im2.height / 2
    return (key, [im2], [(ox, oy)], PROP_PPM, 0.1, {})


def pack_props():
    items = []
    for sheet, (cols, rows, entries) in PROP_SHEETS.items():
        im = load_rgba(sheet)
        if im is None:
            print("props: no drawing yet for", sheet)
            continue
        cells = grid_cells(im, cols, rows)
        for key, (r, c, how, units, anc) in entries.items():
            single = load_rgba(key.split(".")[1]) if key in SINGLE else None
            src = trim_rgba(clean_cutout(single), 0) if single is not None else cells[(r, c)]
            if key in ENEMY_DEBRIS:
                src = enemy_paint(src)
            it = prop_item(key, src, how, units, anc, PROP_EXACT.get(key))
            if it:
                items.append(it)
    im = load_rgba("platform")
    if im is not None:
        im = trim_rgba(clean_cutout(im), 0, keep_bottom=False)
        im = im.crop((2, 0, im.width - 2, im.height))
        im = grade(tile_seamless(im), "plat", name="prop.platform")
        im = resize_rgba(im, 4.0 * PROP_PPM / im.width)
        top = bbox(np.asarray(im))[1]
        items.append(("prop.platform", [im], [(im.width / 2, top)], PROP_PPM, 0.1, {}))
    im = load_rgba("container")
    if im is not None:
        items.append(prop_item("prop.container", trim_rgba(clean_cutout(im), 0), "w", 4.0, "b", PROP_EXACT["prop.container"]))
    im = load_rgba("scrap_wave")
    if im is not None:
        items.append(prop_item("proj.scrap_wave", trim_rgba(clean_cutout(im), 0), "h", 0.9 * 1.15, "b"))
    im = load_rgba("dud")
    if im is not None:
        items.append(prop_item("proj.dud", trim_rgba(clean_cutout(im), 0), "w", 0.95, "b"))
    items += make_sups()
    geo_meta = {}
    for key, cfg in GEO.items():
        res = make_geo(key, cfg)
        if res is None:
            continue
        frames, (ox, oy), meta = res
        items.append((key, frames, [(ox, oy)] * len(frames), PPM, 0.1, meta))
        geo_meta[key] = meta
    anims = {}
    sheets = pack_sheets("props", items, anims)
    for alias, src in ALIASES_GEO.items():
        if src in anims:
            anims[alias] = dict(anims[src])
    json.dump({"sheets": sheets, "anims": anims}, open(os.path.join(DATA, "atlas", "props.json"), "w"), indent=1)
    print("props", sheets, len(anims), "entries")


FX = {
    "fx.explosion_ground": ("fx_explosion_ground", "bottom", "fireball", 2 * 2.2 * 0.9, 110, 0.065, False, None, "peak",
                            {"r": 2.2}),
    "fx.explosion_air":    ("fx_explosion_air", "center", "fireball", 2 * 2.2 * 0.9, 110, 0.065, False, None, "peak",
                            {"r": 2.2}),
    "fx.explosion_big":    ("fx_explosion_big", "bottom", "fireball", 5.0, 84, 0.08, False, None, "peak", {}),
    "fx.smoke_puff":       ("fx_smoke_puff", "center", "peakmax", 0.9, 160, 0.075, False, None, "peak", {}),
    "fx.muzzle_carbine":   ("fx_muzzle_carbine", "left", "peakw", 0.45, 240, 0.03, False, [1, 2, 3], "left", {}),
    "fx.muzzle_mg":        ("fx_muzzle_mg", "left", "peakw", 0.6, 240, 0.03, False, [1, 2], "left", {}),
    "fx.muzzle_shotgun":   ("fx_muzzle_shotgun", "left", "peakw", 0.8, 200, 0.035, False, [1, 2, 3], "left", {}),
    "fx.muzzle_launcher":  ("fx_muzzle_launcher", "left", "ring", 0.6, 200, 0.045, False, [1, 2, 3, 4, 5], "left", {}),
    "fx.muzzle_enemy":     ("fx_muzzle_enemy", "left", "peakw", 0.45, 240, 0.03, False, [1, 2, 3], "left", {}),
    "fx.hit":              ("fx_hit", "center", "unionw", 1.3, 180, 0.06, False, None, "union", {}),
    "fx.spark":            ("fx_spark", "center", "unionw", 0.9, 200, 0.04, False, None, "union", {}),
    "fx.bonk":             ("fx_bonk", "center", "peakw", 1.0, 200, 0.05, False, None, "peak", {}),
    "fx.kick":             ("fx_kick", "left", "unionw", 1.2, 200, 0.035, False, None, "left", {}),
    "fx.dust_land":        ("fx_dust", "bottom", "unionw", 1.5, 160, 0.06, False, None, "union", {}),
    "fx.dust_slide":       ("fx_dust_slide", "bottom", "unionw", 1.2, 160, 0.05, False, None, "f0", {}),
    "fx.splash_big":       ("fx_splash_big", "bottom", "unionmax", 1.8, 160, 0.06, False, None, "union", {}),
    "fx.pop":              ("fx_pop", "center", "f0w", 1.35, 160, 0.07, False, None, "f0", {"paint": True}),
    "fx.stars":            ("fx_stars", "center", "unionw", 0.95, 200, 0.09, True, None, "union", {}),
    "fx.dust":             ("fx_dust", "bottom", "unionw", 1.7, 160, 0.06, False, None, "union", {}),
    "fx.smoke":            ("fx_smoke", "bottom", "unionw", 1.5, 140, 0.1, True, None, "union", {}),
    "fx.splash":           ("fx_splash", "bottom", "unionw", 1.2, 180, 0.06, False, None, "union", {}),
    "fx.flame":            ("fx_flame", "bottom", "unionw", 0.9, 180, 0.08, True, None, "union", {}),
    "fx.canopy":           ("fx_canopy", "bottom", "unionw", 2.4, 130, 0.09, False, None, "union", {"paint": True}),
}
FX_ALIASES = {"fx.muzzle": "fx.muzzle_carbine", "fx.muzzle_big": "fx.muzzle_mg", "fx.explosion": "fx.explosion_ground"}
ORIGIN = {"center": "center", "bottom": "bottom", "left": "left"}


def fx_source(name, origin):
    p = PATHS.get(name)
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
        lab, n = ndimage.label(a[:, :, 3] > 0)
        if n:
            sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
            small = np.zeros(n + 1, bool)
            small[1:] = sizes < 10
            a[small[lab]] = 0
        out.append(Image.fromarray(a))
    if origin == "left":
        still = np.logical_and.reduce([np.asarray(f)[:, :, 3] > 0 for f in out])
        still[:, out[0].width // 3:] = False
        if still.sum() > 400:
            x1 = int(np.nonzero(still.any(axis=0))[0].max()) + 3
            for f in out:
                f.paste((0, 0, 0, 0), (0, 0, x1, f.height))
            print(f"  {name}: cut a still barrel left of x={x1}")
    return out


def main_blob(al):
    m = ndimage.binary_dilation(al > 0, iterations=4)
    lab, n = ndimage.label(m)
    if n == 0:
        return None
    sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
    i = int(np.argmax(sizes)) + 1
    ys, xs = np.nonzero((lab == i) & (al > 0))
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def make_fx(key, spec):
    name, origin, rule, units, ppm, dur, loop, pick, axrule, extra = spec
    frames = fx_source(name, origin)
    if frames is None:
        print("fx: no drawing yet for", key)
        return None
    if pick:
        frames = [frames[i] for i in pick if i < len(frames)]
    if extra.get("paint"):
        frames = [enemy_paint(f) for f in frames]
    als = [np.asarray(f)[:, :, 3] for f in frames]
    bbs = [bbox(np.asarray(f)) for f in frames]
    good = [b for b in bbs if b]
    ux0, uy0 = min(b[0] for b in good), min(b[1] for b in good)
    ux1, uy1 = max(b[2] for b in good), max(b[3] for b in good)
    areas = [int((al > 0).sum()) for al in als]
    pk = int(np.argmax(areas))
    pb = bbs[pk]
    blob = main_blob(als[pk])
    if rule == "fireball":
        px = blob[2] - blob[0]
    elif rule == "peakw":
        px = pb[2] - ux0 if origin == "left" else pb[2] - pb[0]
    elif rule == "peakh":
        px = pb[3] - pb[1]
    elif rule == "peakmax":
        px = max(pb[2] - (ux0 if origin == "left" else pb[0]), pb[3] - pb[1])
    elif rule == "ring":
        px = max(b[3] - b[1] for b in bbs[2:4] if b)
    elif rule == "unionw":
        px = ux1 - ux0
    elif rule == "unionh":
        px = uy1 - uy0
    elif rule == "unionmax":
        px = max(ux1 - ux0, uy1 - uy0)
    else:
        px = bbs[0][2] - bbs[0][0]
    s = units * ppm / px
    if origin == "left":
        ax = ux0
        ys = []
        for al in als[:2]:
            band = al[:, ux0:ux0 + max(6, (ux1 - ux0) // 25)].astype(np.float64)
            if band.sum() > 0:
                ys.append((band.sum(axis=1) * np.arange(band.shape[0])).sum() / band.sum())
        ay = float(np.median(ys)) if ys else (uy0 + uy1) / 2
    else:
        if axrule == "peak":
            cx, cy = (blob[0] + blob[2]) / 2, (blob[1] + blob[3]) / 2
        elif axrule == "f0":
            cx, cy = (bbs[0][0] + bbs[0][2]) / 2, (bbs[0][1] + bbs[0][3]) / 2
        else:
            cx, cy = (ux0 + ux1) / 2, (uy0 + uy1) / 2
        ax = cx
        if origin == "bottom":
            ay = float(blob[3] if axrule == "peak" else np.percentile([b[3] for b in good], 80))
            for f in frames:
                f.paste((0, 0, 0, 0), (0, int(ay) + 1, f.width, f.height))
            uy1 = min(uy1, int(ay) + 1)
        else:
            ay = cy
    x0, y0, x1, y1 = int(min(ux0, ax)), int(min(uy0, ay)), int(max(ux1, ax + 1)), int(max(uy1, ay + 1))
    imgs = [resize_rgba(grade(f.crop((x0, y0, x1, y1)), "fx", name=key), s) for f in frames]
    W, H = imgs[0].size
    ox, oy = (ax - x0) * s, (ay - y0) * s
    if origin == "left":
        ox = 0.0
    meta = {"loop": loop, "origin": ORIGIN[origin], **{k: v for k, v in extra.items() if k != "paint"}}
    meta["size"] = [round(W / ppm, 3), round(H / ppm, 3)]
    print(f"  {key}: {len(imgs)} frames {W}x{H}px = {W / ppm:.2f} x {H / ppm:.2f} u, {rule} {units} u, "
          f"origin {origin} at ({ox:.0f},{oy:.0f})")
    return (key, imgs, [(ox, oy)] * len(imgs), ppm, dur, meta)


def pack_fx():
    items = [it for it in (make_fx(k, v) for k, v in FX.items()) if it]
    anims = {}
    sheets = pack_sheets("fx", items, anims)
    for alias, src in FX_ALIASES.items():
        if src in anims:
            anims[alias] = dict(anims[src])
    json.dump({"sheets": sheets, "anims": anims}, open(os.path.join(DATA, "atlas", "fx.json"), "w"), indent=1)
    print("fx", sheets, len(anims), "entries")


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
    "kit_buttons": (3, 1, {"btn_boot": (0, 0), "btn_roll": (0, 0), "hint_hop": (0, 1), "hint_boot": (0, 2)}, 288),
    "kit_icons": (3, 1, {"icon_chain": (0, 0), "icon_captive": (0, 1), "heart_empty": (0, 2)}, 192),
    "kit2_buttons": (2, 1, {"btn_ram": (0, 0), "hint_ride": (0, 1)}, 288),
    "medal": (1, 1, {"medal": (0, 0)}, 192),
    "combo": (1, 1, {"icon_combo": (0, 0)}, 192),
}
UI_SIZE = {"stick_knob": 224, "go_arrow": 288, "icon_carbine": 256, "icon_mg": 256, "icon_shotgun": 256,
           "icon_launcher": 256}
UI_ROUND = ("btn", "stick", "hint")
HINT_UNITS = 0.9


def pack_ui():
    d = os.path.join(OUT, "ui")
    os.makedirs(d, exist_ok=True)
    done = {}
    final = {}
    for sheet, (_, _, entries, _) in UI_SHEETS.items():
        if load_rgba(sheet) is not None:
            for name in entries:
                final[name] = sheet
    for sheet, (cols, rows, entries, px) in UI_SHEETS.items():
        im = load_rgba(sheet)
        if im is None:
            print("ui: no drawing yet for", sheet)
            continue
        cells = grid_cells(im, cols, rows)
        for name, (r, c) in entries.items():
            if final.get(name) != sheet:
                continue
            cell = trim_rgba(cells[(r, c)], 0, keep_bottom=False)
            if bbox(np.asarray(cell)) is None:
                print("ui: empty cell for", name)
                continue
            size = UI_SIZE.get(name, px)
            small = bleed(resize_rgba(grade(cell, "ui", name=name), size / max(cell.size)), 3)
            box = (size + 8, size + 8) if name.startswith(UI_ROUND) else (small.width + 8, small.height + 8)
            sq = Image.new("RGBA", box, (0, 0, 0, 0))
            sq.paste(small, ((sq.width - small.width) // 2, (sq.height - small.height) // 2))
            sq.save(os.path.join(d, name + ".webp"), quality=92, alpha_quality=100, method=6, exact=True)
            done[name] = sq
    items = []
    for name, sq in done.items():
        ppm = sq.width / HINT_UNITS if name.startswith("hint") else 100
        items.append(("ui." + name, [sq], [(sq.width / 2, sq.height / 2)], ppm, 0.1, {}))
    anims = {}
    sheets = pack_sheets("ui", items, anims, maxw=2048)
    json.dump({"sheets": sheets, "anims": anims}, open(os.path.join(DATA, "atlas", "ui.json"), "w"), indent=1)
    print("ui", sheets, len(anims), "items")


_atlas = {}
_sheets = {}


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def atlas_anim(key):
    for g in ("props", "fx", "ui", "hero"):
        if g not in _atlas:
            p = os.path.join(DATA, "atlas", g + ".json")
            _atlas[g] = json.load(open(p)) if os.path.exists(p) else {"anims": {}}
        if key in _atlas[g]["anims"]:
            return _atlas[g]["anims"][key]
    return None


def atlas_frames(key):
    a = atlas_anim(key)
    if not a:
        return None, None
    if a["sheet"] not in _sheets:
        _sheets[a["sheet"]] = Image.open(os.path.join(OUT, "atlas", a["sheet"] + ".webp")).convert("RGBA")
    sh = _sheets[a["sheet"]]
    return [sh.crop((x, y, x + w, y + h)) for x, y, w, h, *_ in a["frames"]], a


def scaled(im, f):
    return resize_rgba(im, f) if abs(f - 1) > 1e-3 else im


def hero_sprite(ppu):
    fr, a = atlas_frames("hero.idle")
    if fr is None:
        return None
    x, y, w, h, ox, oy = a["frames"][0]
    f = ppu / a["ppm"]
    return scaled(fr[0], f), ox * f, oy * f, a.get("muzzle")


def paste(canvas, im, x, y):
    canvas.alpha_composite(im, (int(round(x)), int(round(y))))


def assemble(key, width_units, ppu, frame=0):
    fr, a = atlas_frames(key)
    if fr is None:
        return None
    im = fr[min(frame, len(fr) - 1)]
    L, R = a["slice"]
    li, ri = a.get("inset", [0, 0])
    W = im.width
    total = width_units * a["ppm"] + li + ri
    mid_w = max(1.0, total - L - R)
    parts = [im.crop((0, 0, L, im.height))]
    mid = im.crop((L, 0, W - R, im.height))
    if a.get("mid") == "tile":
        n = max(1, int(round(mid_w / mid.width)))
        each = mid_w / n
        acc = 0.0
        for i in range(n):
            wpx = int(round(acc + each)) - int(round(acc))
            parts.append(mid.resize((max(1, wpx), im.height), Image.LANCZOS))
            acc += each
    else:
        parts.append(mid.resize((max(1, int(round(mid_w))), im.height), Image.LANCZOS))
    parts.append(im.crop((W - R, 0, W, im.height)))
    out = Image.new("RGBA", (sum(p.width for p in parts), im.height), (0, 0, 0, 0))
    x = 0
    for p in parts:
        out.paste(p, (x, 0))
        x += p.width
    f = ppu / a["ppm"]
    return scaled(out, f), a["top"] * f, li * f, a


GEO_SHOW = {
    "plat.bough": (2.0, [2.6, 4.0, 6.0]), "plat.walkway": (2.0, [3.0, 5.5, 10.0]), "plat.fungus": (3.7, [2.5, 3.0]),
    "plat.lookout": (3.7, [3.0, 5.0]), "plat.raft": (0.1, [2.5, 3.0, 4.0]), "plat.plank": (0.0, [1.5, 3.0, 4.5]),
    "plat.stair": (2.0, [2.5, 3.5]), "plat.scaffold": (3.7, [2.5, 3.5, 5.0]), "plat.slab": (5.4, [2.0, 3.5]),
    "plat.gantry": (7.0, [4.0, 10.0]), "plat.ledge": (8.7, [1.5, 2.0]), "plat.watchtower": (3.0, [2.5, 3.0]),
    "plat.mast": (5.2, [2.5]), "plat.deck": (2.0, [3.0, 5.0, 8.0]), "prop.dock": (0.0, [3.0, 4.0]),
    "block.stub": (0.0, [4.0, 4.5]), "block.pier": (0.0, [2.5, 3.0]), "block.log": (1.0, [3.0, 4.0]),
    "block.wall_low": (1.2, [2.0, 2.6]), "block.step": (1.0, [1.5, 2.0]), "block.fortwall": (7.0, [2.0]),
    "block.terrace": (1.2, [4.0, 6.0]), "bouncer.canopy": (1.0, [2.5]), "bouncer.tarp": (0.9, [2.0]),
    "bouncer.tent": (1.41, [3.0]),
}


def vfill(im, a, top_px, h_units, ppu):
    if "vslice" not in a:
        return im
    f = ppu / a["ppm"]
    T, B = a["vslice"]
    T, B = int(round(T * f)), int(round(B * f))
    need = int(round(h_units * ppu + top_px))
    vt = int(round(a.get("vtile", 0) * f)) or (im.height - B - T)
    band = im.crop((0, T, im.width, T + vt))
    mid_need = max(1, need - T - B)
    n = max(1, int(round(mid_need / band.height)))
    parts = [im.crop((0, 0, im.width, T))] + [band.resize((im.width, max(1, int(round(mid_need / n)))), Image.LANCZOS)
                                               for _ in range(n)] + [im.crop((0, im.height - B, im.width, im.height))]
    out = Image.new("RGBA", (im.width, sum(p.height for p in parts)), (0, 0, 0, 0))
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height
    return out


WATER_KEYS = ("plat.raft", "plat.plank", "block.stub", "block.pier", "prop.dock")


def sup_fill(key, length_u, ppu):
    fr, a = atlas_frames(key)
    if fr is None:
        return None
    im, ppm = fr[0], a["ppm"]
    T, B = a["vslice"]
    vt = a["vtile"]
    need = max(T + B + 2, int(round(length_u * ppm)))
    mid = need - T - B
    n = max(1, int(round(mid / vt)))
    band = im.crop((0, T, im.width, T + vt))
    parts = [im.crop((0, 0, im.width, T))]
    acc = 0.0
    for i in range(n):
        h = int(round(acc + mid / n)) - int(round(acc))
        parts.append(band.resize((im.width, max(1, h)), Image.LANCZOS))
        acc += mid / n
    parts.append(im.crop((0, im.height - B, im.width, im.height)))
    out = Image.new("RGBA", (im.width, sum(p.height for p in parts)), (0, 0, 0, 0))
    y = 0
    for p_ in parts:
        out.paste(p_, (0, y))
        y += p_.height
    f = ppu / ppm
    out = scaled(out, f)
    return out, a["frames"][0][4] * f, (0 if a["origin"] == "top" else out.height)


def sup_sprite(key, ppu, flip=False):
    fr, a = atlas_frames(key)
    if fr is None:
        return None
    f = ppu / a["ppm"]
    im = scaled(fr[0], f)
    ox, oy = a["frames"][0][4] * f, a["frames"][0][5] * f
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        ox = im.width - ox
    return im, ox, oy


def trunk_img(h_px, w_u, ppu):
    fr, a = atlas_frames("plat.bough")
    if fr is None:
        return None
    L, R = a["slice"]
    t = int(a["top"])
    body = fr[0].crop((L, max(0, t - 6), fr[0].width - R, t + int(0.62 * a["ppm"]))).rotate(90, expand=True)
    body = scaled(body, w_u * ppu / body.width)
    out = Image.new("RGBA", (body.width, max(1, int(h_px))), (0, 0, 0, 0))
    y = 0
    while y < out.height:
        out.alpha_composite(body, (0, y))
        y += body.height - 2
    return out


def water_front(canvas, x0, x1, lane_y, bottom, ppu):
    y0 = int(lane_y - WATER_BAND_Y * ppu)
    if bottom <= y0:
        return
    band = Image.new("RGBA", (int(x1 - x0), int(bottom - y0)), (42, 82, 96, 230))
    bd = ImageDraw.Draw(band)
    bd.rectangle((0, 0, band.width, int(0.3 * ppu)), fill=(90, 168, 172, 215))
    bd.rectangle((0, 0, band.width, max(2, int(0.05 * ppu))), fill=(216, 242, 236, 230))
    canvas.alpha_composite(band, (int(x0), y0))


def wall_at(canvas, x_face, wall_right, h_u, g, ppu, w_u=1.2):
    r = assemble("block.fortwall", w_u, ppu)
    if r is None:
        return
    im, top, li, a = r
    f = ppu / a["ppm"]
    T, vt = int(round(a["vslice"][0] * f)), max(4, int(round(a["vtile"] * f)))
    need = int(round(h_u * ppu + top))
    band = im.crop((0, T, im.width, T + vt))
    col = Image.new("RGBA", (im.width, need + vt), (0, 0, 0, 0))
    col.paste(im.crop((0, 0, im.width, T)), (0, 0))
    yy = T
    while yy < need:
        col.paste(band, (0, yy))
        yy += vt
    im = col.crop((0, 0, im.width, need))
    x = x_face - im.width + 0.08 * ppu if not wall_right else x_face - 0.08 * ppu
    paste(canvas, im, x, g - h_u * ppu - top)
    return x, im.width


def put_bracket(canvas, key, x_wall, y_under, flip, ppu):
    b = sup_sprite(key, ppu, flip)
    if b:
        im, ox, oy = b
        paste(canvas, im, x_wall - ox, y_under - oy)


def put_strip(canvas, key, x, y_from, y_to, ppu):
    r = sup_fill(key, (y_to - y_from) / ppu, ppu)
    if r:
        paste(canvas, r[0], x - r[1], y_from)


def draw_support(canvas, key, x0, x1, ys, g, row_top, ppu, layer):
    sup = SUPPORT.get(key)
    u = ppu
    if sup == "legs" and layer == "back":
        post = "sup.strut_steel" if key == "plat.deck" else "sup.post"
        foot = g if key not in WATER_KEYS else g + 1.0 * u
        ytop = ys + 0.12 * u
        xs = [x0 + 0.25 * u, x1 - 0.25 * u]
        span = (x1 - x0) / u
        braced = key == "plat.gantry" and span >= 3.5 and (foot - ytop) / u >= 2.4
        if braced:
            xs += [x0 + 1.38 * u, x1 - 1.38 * u]
        k = int(span // 3.2)
        xs += [x0 + (x1 - x0) * (i + 1) / (k + 1) for i in range(k)] if not braced or span > 8 else []
        for x in xs:
            r = sup_fill(post, (foot - ytop) / u, u)
            if r:
                paste(canvas, r[0], x - r[1], ytop - r[2])
        if braced:
            ymid = (ytop + foot) / 2
            for xa in (x0 + 0.25 * u, x1 - 1.38 * u):
                for fl in (False, True):
                    b = sup_sprite("sup.brace", u, fl)
                    if b:
                        im, ox, oy = b
                        lx = xa if not fl else xa + 1.13 * u
                        paste(canvas, im, lx - ox, ymid + 0.565 * u - oy)
    elif sup == "ropes" and layer == "front":
        xs = [x0 + 0.12 * u, x1 - 0.12 * u] + ([(x0 + x1) / 2] if (x1 - x0) / u > 5 else [])
        for x in xs:
            yb = ys + 0.32 * u
            r = sup_fill("sup.rope", (yb - row_top) / u, u)
            if r:
                paste(canvas, r[0], x - r[1], yb - r[2])
    elif sup == "bracket" and layer == "back":
        under = (atlas_anim(key) or {}).get("under", 0.3)
        ends = [(x0, False)] + ([(x1, True)] if (x1 - x0) / u > 2.2 else [])
        for xe, fl in ends:
            wall_at(canvas, xe, fl, (g - ys) / u + 1.2, g, u)
            put_bracket(canvas, "sup.bracket_stone", xe, ys + (under - 0.06) * u, fl, u)
    elif sup == "trunk" and layer == "back":
        t = trunk_img(g - row_top, 0.75, u)
        if t:
            cx = x0 + (0.12 if key == "plat.fungus" else 0.4) * u
            paste(canvas, t, cx - t.width / 2, row_top)


def preview_platforms(ppu, out_name, widths_max=3):
    hero = hero_sprite(ppu)
    keys = [k for k in GEO_SHOW if atlas_anim(k)]
    rows = []
    for key in keys:
        y_top, widths = GEO_SHOW[key]
        a = atlas_anim(key)
        nfr = len(a["frames"])
        cells = []
        for w in widths[:widths_max]:
            for fi in range(nfr if w == widths[0] else 1):
                r = assemble(key, w, ppu, fi)
                if r is None:
                    continue
                im, top, li, _ = r
                if key in ("block.fortwall", "block.terrace"):
                    im = vfill(im, a, top, y_top, ppu)
                cells.append((im, top, li, w, fi))
        if not cells:
            continue
        above = max(y_top + (c[1] / ppu) + 0.0 for c in cells) + 1.9
        below = max(1.3 if key in WATER_KEYS else 0.6, max((c[0].height - c[1]) / ppu - y_top for c in cells) + 0.3)
        rows.append((key, y_top, cells, above, below))
    gap = int(1.2 * ppu)
    lw = int(3.4 * ppu) if ppu < 100 else 260
    W = max(lw + sum(c[0].width for c in r[2]) + gap * (len(r[2]) + 1) for r in rows)
    H = sum(int((r[3] + r[4]) * ppu) + 10 for r in rows) + 20
    canvas = Image.new("RGBA", (W, H), (58, 66, 64, 255))
    d = ImageDraw.Draw(canvas)
    fnt = font(max(12, int(ppu * 0.28)))
    y = 10
    for i, (key, y_top, cells, above, below) in enumerate(rows):
        rh = int((above + below) * ppu)
        bgc = (62, 72, 70, 255) if i % 2 == 0 else (74, 80, 74, 255)
        d.rectangle((0, y, W, y + rh), fill=bgc)
        g = y + int(above * ppu)
        d.rectangle((0, g, W, y + rh), fill=(88, 78, 62, 255))
        d.line((0, g, W, g), fill=(236, 214, 170, 255), width=max(1, ppu // 40))
        d.text((8, y + 6), key, fill=(250, 240, 220, 255), font=fnt)
        a = atlas_anim(key)
        d.text((8, y + 6 + fnt.size + 4), f"y {y_top}  {a.get('mid')}", fill=(200, 200, 190, 255), font=fnt)
        x = lw
        for im, top, li, w, fi in cells:
            sy = g - y_top * ppu - top
            ys = g - y_top * ppu
            draw_support(canvas, key, x + li, x + li + w * ppu, ys, g, y + 2, ppu, "back")
            paste(canvas, im, x, sy)
            draw_support(canvas, key, x + li, x + li + w * ppu, ys, g, y + 2, ppu, "front")
            if key in WATER_KEYS:
                water_front(canvas, x - gap // 2, x + im.width + gap // 2, g, y + rh, ppu)
            sx0, sx1 = x + li, x + li + w * ppu
            for sx in (sx0, sx1):
                d.line((sx, g - y_top * ppu - 6, sx, g - y_top * ppu + 6), fill=(120, 255, 255, 255), width=1)
            if hero and fi == 0:
                him, hox, hoy, _ = hero
                hx = sx0 + min(w * ppu * 0.3, w * ppu - him.width / 2)
                paste(canvas, him, hx - hox, g - y_top * ppu - hoy)
            if fi:
                lab = ["", "cracked", ""] if a.get("kind") != "bouncer" else ["", "squashed", "rebound"]
                d.text((x + 4, g + 4), lab[min(fi, 2)], fill=(250, 240, 220, 255), font=fnt)
            x += im.width + gap
        y += rh + 10
    canvas.convert("RGB").save(os.path.join(PREVIEW, out_name))
    print("preview", out_name, canvas.size)


def blast_preview():
    ppu = 60
    fr, a = atlas_frames("fx.explosion_ground")
    if fr is None:
        return
    hero = hero_sprite(ppu)
    radii = [2.2, 1.9, 1.5]
    cw = int(5.4 * ppu)
    W = cw * len(fr) + 20
    rowh = int(4.4 * ppu)
    H = rowh * (len(radii) + 1) + 30
    canvas = Image.new("RGBA", (W, H), (52, 70, 66, 255))
    d = ImageDraw.Draw(canvas)
    fnt = font(14)
    for ri, r in enumerate(radii):
        k = r / a["r"]
        y0 = 10 + ri * rowh
        g = y0 + int(3.6 * ppu)
        d.rectangle((0, g, W, y0 + rowh), fill=(96, 80, 60, 255))
        d.line((0, g, W, g), fill=(240, 220, 170, 255), width=2)
        d.text((6, y0 + 4), f"radius {r} (fireball {2 * r * 0.9:.2f} u)", fill=(255, 255, 255, 255), font=fnt)
        for i, im in enumerate(fr):
            cx = 10 + i * cw + cw // 2
            f = ppu / a["ppm"] * k
            s = scaled(im, f)
            ox, oy = a["frames"][i][4] * f, a["frames"][i][5] * f
            d.ellipse((cx - r * ppu, g - r * ppu, cx + r * ppu, g + r * ppu), outline=(255, 120, 120, 255), width=1)
            fw = 2 * r * 0.9 * ppu
            d.line((cx - fw / 2, g + 6, cx + fw / 2, g + 6), fill=(255, 200, 80, 255), width=2)
            paste(canvas, s, cx - ox, g - oy)
            if hero and i == 2:
                him, hox, hoy, _ = hero
                paste(canvas, him, cx + r * ppu + 4 - hox, g - hoy)
    y0 = 10 + len(radii) * rowh
    g = y0 + int(4.0 * ppu)
    d.rectangle((0, g, W, H), fill=(96, 80, 60, 255))
    d.line((0, g, W, g), fill=(240, 220, 170, 255), width=2)
    d.text((6, y0 + 4), "on a platform top (plat.walkway at y 2.0), and in the air (fx.explosion_air)",
           fill=(255, 255, 255, 255), font=fnt)
    pl = assemble("plat.walkway", 6, ppu)
    if pl:
        pim, ptop, pli, _ = pl
        py = g - 2.0 * ppu
        paste(canvas, pim, 20, py - ptop)
        f = ppu / a["ppm"]
        s = scaled(fr[2], f)
        paste(canvas, s, 20 + pli + 3 * ppu - a["frames"][2][4] * f, py - a["frames"][2][5] * f)
    fa, aa = atlas_frames("fx.explosion_air")
    if fa:
        f = ppu / aa["ppm"]
        for j, i in enumerate((1, 2, 3, 4)):
            s = scaled(fa[i], f)
            cx, cy = int(9.5 * ppu) + j * int(4.4 * ppu), g - 2.0 * ppu
            d.ellipse((cx - 2.2 * ppu, cy - 2.2 * ppu, cx + 2.2 * ppu, cy + 2.2 * ppu), outline=(255, 120, 120, 255))
            paste(canvas, s, cx - aa["frames"][i][4] * f, cy - aa["frames"][i][5] * f)
    canvas.convert("RGB").save(os.path.join(PREVIEW, "kit_fx_ground.png"))
    print("preview kit_fx_ground.png", canvas.size)


def muzzle_preview():
    keys = ["fx.muzzle_carbine", "fx.muzzle_mg", "fx.muzzle_shotgun", "fx.muzzle_launcher", "fx.muzzle_enemy"]
    out_rows = []
    for ppu in (48, 144):
        hero = hero_sprite(ppu)
        if hero is None:
            return
        him, hox, hoy, muz = hero
        muz = muz or [0.66, 0.94]
        cw = int(him.width + 1.6 * ppu)
        rh = int(2.2 * ppu)
        nfr = 4
        W = 10 + len(keys) * (nfr * cw) // 2 + 10
        canvas = Image.new("RGBA", (max(W, 10 + len(keys) * cw * 2), rh * 2 + 30), (60, 72, 70, 255))
        d = ImageDraw.Draw(canvas)
        fnt = font(12 if ppu < 100 else 18)
        for ki, key in enumerate(keys):
            fr, a = atlas_frames(key)
            if fr is None:
                continue
            for fi in range(min(4, len(fr))):
                row, col = divmod(fi, 2)
                x = 10 + ki * cw * 2 + col * cw
                g = 20 + row * rh + int(1.9 * ppu)
                d.line((x, g, x + cw - 6, g), fill=(230, 210, 170, 255))
                paste(canvas, him, x + 4, g - hoy)
                mx, my = x + 4 + hox + muz[0] * ppu, g - muz[1] * ppu
                f = ppu / a["ppm"]
                s = scaled(fr[fi], f)
                paste(canvas, s, mx - a["frames"][fi][4] * f, my - a["frames"][fi][5] * f)
                d.line((mx, my - 3, mx, my + 3), fill=(120, 255, 255, 255))
                if fi == 0:
                    d.text((x + 2, 2 + row * rh), key.split(".")[1], fill=(255, 255, 255, 255), font=fnt)
        out_rows.append(canvas)
    W = max(c.width for c in out_rows)
    big = Image.new("RGBA", (W, sum(c.height for c in out_rows) + 10), (40, 40, 40, 255))
    y = 0
    for c in out_rows:
        big.paste(c, (0, y))
        y += c.height + 10
    big.convert("RGB").save(os.path.join(PREVIEW, "kit_fx_muzzles.png"))
    print("preview kit_fx_muzzles.png", big.size)


def misc_preview():
    keys = ["fx.explosion_air", "fx.explosion_big", "fx.smoke_puff", "fx.bonk", "fx.kick", "fx.dust_land",
            "fx.dust_slide", "fx.splash_big", "fx.pop", "fx.hit", "fx.spark", "fx.stars", "fx.canopy"]
    ppu = 80
    rows = []
    for key in keys:
        fr, a = atlas_frames(key)
        if fr is None:
            continue
        f = ppu / a["ppm"]
        sc = [scaled(im, f) for im in fr]
        rows.append((key, a, sc, f))
    cw = max(max(s.width for s in r[2]) for r in rows) + 16
    W = 200 + cw * 8
    H = sum(max(s.height for s in r[2]) + 40 for r in rows) + 20
    canvas = Image.new("RGBA", (W, H), (60, 72, 70, 255))
    d = ImageDraw.Draw(canvas)
    fnt = font(14)
    y = 10
    for key, a, sc, f in rows:
        rh = max(s.height for s in sc) + 30
        d.text((6, y + 4), key, fill=(255, 255, 255, 255), font=fnt)
        d.text((6, y + 22), f"{a.get('origin', '')} {a['size'][0]}x{a['size'][1]}u", fill=(210, 210, 200, 255), font=fnt)
        for i, s in enumerate(sc):
            x = 200 + i * cw
            ox, oy = a["frames"][i][4] * f, a["frames"][i][5] * f
            d.rectangle((x, y + 10, x + s.width, y + 10 + s.height), outline=(90, 104, 100, 255))
            if a.get("origin") == "bottom":
                d.line((x - 4, y + 10 + oy, x + s.width + 4, y + 10 + oy), fill=(240, 220, 170, 255))
            paste(canvas, s, x, y + 10)
            d.line((x + ox - 5, y + 10 + oy, x + ox + 5, y + 10 + oy), fill=(120, 255, 255, 255))
            d.line((x + ox, y + 10 + oy - 5, x + ox, y + 10 + oy + 5), fill=(120, 255, 255, 255))
        y += rh + 10
    canvas.convert("RGB").save(os.path.join(PREVIEW, "kit_fx_misc.png"))
    print("preview kit_fx_misc.png", canvas.size)


def icons_preview():
    names = ["btn_boot", "btn_roll", "btn_ram", "hint_hop", "hint_boot", "hint_ride", "icon_chain", "icon_captive", "heart_empty", "heart_full",
             "icon_combo", "icon_grenade", "icon_carbine", "icon_mg", "icon_shotgun", "icon_launcher", "icon_time",
             "medal", "btn_jump", "btn_grenade"]
    ims = []
    for n in names:
        p = os.path.join(OUT, "ui", n + ".webp")
        if os.path.exists(p):
            ims.append((n, Image.open(p).convert("RGBA")))
    sizes = [28, 44, 88]
    cws = [max(100, round(im.width * sizes[-1] / im.height) + 16) for _, im in ims]
    xs = [10 + sum(cws[:i]) for i in range(len(ims))]
    W = 20 + sum(cws)
    rowh = [s + 22 for s in sizes]
    H = 2 * sum(rowh) + 30
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(canvas)
    fnt = font(11)
    y = 6
    for bg in ((236, 226, 204, 255), (28, 32, 40, 255)):
        for s, rh in zip(sizes, rowh):
            d.rectangle((0, y, W, y + rh), fill=bg)
            for i, (n, im) in enumerate(ims):
                f = s / im.height
                t = im.resize((max(1, round(im.width * f)), max(1, round(im.height * f))), Image.LANCZOS)
                x = xs[i] + (cws[i] - t.width) // 2
                paste(canvas, t, x, y + 4 + (s - t.height) // 2)
                if s == 28 and bg[0] > 100:
                    d.text((xs[i], y + s + 6), n, fill=(60, 50, 40, 255), font=fnt)
            y += rh
        y += 10
    canvas.convert("RGB").save(os.path.join(PREVIEW, "kit_icons.png"))
    print("preview kit_icons.png", canvas.size)


WATER_BAND_Y = -0.3


def preview_long_water(ppu=60):
    rows = [("plat.walkway", 2.0, 10.0, 0), ("plat.gantry", 7.0, 10.0, 0), ("block.terrace", 1.2, 12.0, 1.2),
            ("block.terrace", 2.4, 12.0, 2.4)]
    river = [("block.stub", 0.0, 4.0, 0), ("plat.raft", 0.1, 2.0, 0), ("block.pier", 0.0, 3.0, 0),
             ("plat.raft", 0.1, 3.0, 0), ("plat.plank", 0.0, 1.5, 0), ("plat.plank", 0.0, 1.5, 0),
             ("block.stub", 0.0, 4.5, 0)]
    hero = hero_sprite(ppu)
    W = int(22 * ppu)
    H = int((len(rows) * 3.6 + 5.0) * ppu)
    canvas = Image.new("RGBA", (W, H), (58, 66, 64, 255))
    d = ImageDraw.Draw(canvas)
    fnt = font(14)
    y = 0
    for key, yt, w, h in rows:
        r = assemble(key, w, ppu)
        if r is None:
            continue
        im, top, li, a = r
        if h:
            im = vfill(im, a, top, h, ppu)
        g = y + int(3.4 * ppu)
        d.rectangle((0, g, W, y + int(3.6 * ppu)), fill=(88, 78, 62, 255))
        d.text((8, y + 6), f"{key}  {w} u wide, top y {yt}", fill=(250, 240, 220, 255), font=fnt)
        x = int(1.0 * ppu)
        ys = yt if key.startswith("block.") else 1.3
        draw_support(canvas, key, x, x + w * ppu, g - ys * ppu, g, y, ppu, "back")
        paste(canvas, im, x - li, g - ys * ppu - top)
        draw_support(canvas, key, x, x + w * ppu, g - ys * ppu, g, y, ppu, "front")
        if hero:
            him, hox, hoy, _ = hero
            paste(canvas, him, x + w * ppu * 0.5 - hox, g - ys * ppu - hoy)
        y += int(3.6 * ppu)
    g = y + int(2.6 * ppu)
    d.text((8, y + 6), f"river crossing: lane y 0, raft decks y 0.1, water band from y {WATER_BAND_Y} drawn in front",
           fill=(250, 240, 220, 255), font=fnt)
    x = 0.5 * ppu
    for key, yt, w, h in river:
        r = assemble(key, w, ppu)
        if r is None:
            continue
        im, top, li, a = r
        draw_support(canvas, key, x, x + w * ppu, g - yt * ppu, g, y, ppu, "back")
        paste(canvas, im, x - li, g - yt * ppu - top)
        x += w * ppu + 0.25 * ppu
    band = Image.new("RGBA", (W, H - int(g - WATER_BAND_Y * ppu)), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    bd.rectangle((0, 0, W, band.height), fill=(42, 82, 96, 235))
    bd.rectangle((0, 0, W, int(0.3 * ppu)), fill=(90, 168, 172, 220))
    bd.rectangle((0, 0, W, max(2, int(0.06 * ppu))), fill=(216, 242, 236, 230))
    canvas.alpha_composite(band, (0, int(g - WATER_BAND_Y * ppu)))
    d.line((0, g, W, g), fill=(236, 214, 170, 255), width=1)
    canvas.convert("RGB").save(os.path.join(PREVIEW, "kit_long_water.png"))
    print("preview kit_long_water.png", canvas.size)


def preview_supports(ppu=60):
    u = ppu
    hero = hero_sprite(u)
    W = int(27 * u)
    panels = [7.2, 8.0, 9.2, 4.6]
    H = int(sum(panels) * u) + 40
    canvas = Image.new("RGBA", (W, H), (58, 66, 64, 255))
    d = ImageDraw.Draw(canvas)
    fnt = font(15)
    sfnt = font(12)
    earth = (88, 78, 62, 255)

    def ground(y0, g, x0=0, x1=W):
        d.rectangle((x0, g, x1, y0), fill=earth)
        d.line((x0, g, x1, g), fill=(236, 214, 170, 255), width=1)

    def her(x, ys):
        if hero:
            him, hox, hoy, _ = hero
            paste(canvas, him, x - hox, ys - hoy)

    def piece(key, w_u, x, ys, flip=False):
        r = assemble(key, w_u, u)
        if r is None:
            return x, x + w_u * u
        im, top, li, a = r
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            li = im.width - li - w_u * u
        paste(canvas, im, x - li, ys - top)
        return x, x + w_u * u

    def label(x, y, text, f=None):
        d.text((x, y), text, fill=(250, 240, 220, 255), font=f or sfnt)

    y = 0
    g = y + int((panels[0] - 0.9) * u)
    d.rectangle((0, y, W, y + int(panels[0] * u)), fill=(64, 72, 70, 255))
    ground(y + int(panels[0] * u), g)
    label(8, y + 6, "sup.* at true scale (60 px/u); posts stand on the ground, ropes and chains hang from out of view", fnt)
    her(0.8 * u, g)
    x = 2.0 * u
    for key, lens in (("sup.post", (1.0, 2.5, 5.0)), ("sup.strut_steel", (1.0, 2.0, 4.0))):
        for L in lens:
            put_strip(canvas, key, x, g - L * u, g, u)
            label(x - 10, g + 4, f"{L}")
            x += 0.85 * u
        label(x - 2.7 * u, g + 22, key)
        x += 0.5 * u
    for key, lens in (("sup.rope", (1.0, 3.0, 5.4)), ("sup.chain", (1.0, 3.0, 5.4))):
        for L in lens:
            put_strip(canvas, key, x, y + 30, y + 30 + L * u, u)
            label(x - 10, y + 34 + L * u, f"{L}")
            x += 0.75 * u
        label(x - 2.4 * u, g + 22, key)
        x += 0.5 * u
    r = wall_at(canvas, x + 1.2 * u, True, 4.6, g, u)
    if r:
        wx, ww = r
        wr = wx + ww
        put_bracket(canvas, "sup.bracket_wood", wr, g - 3.6 * u, False, u)
        put_bracket(canvas, "sup.bracket_wood", wx, g - 3.6 * u, True, u)
        put_bracket(canvas, "sup.bracket_stone", wr, g - 1.6 * u, False, u)
        put_bracket(canvas, "sup.bracket_stone", wx, g - 1.6 * u, True, u)
        label(wr + 1.0 * u, g - 3.6 * u, "sup.bracket_wood (and flipped)")
        label(wr + 0.8 * u, g - 1.6 * u, "sup.bracket_stone (and flipped)")
        label(wx - 0.3 * u, g + 22, "on a ruin wall column")
    bx = wx + 5.2 * u
    b = sup_sprite("sup.brace", u)
    if b:
        im, ox, oy = b
        paste(canvas, im, bx - ox, g - oy)
        label(bx - 0.2 * u, g + 22, "sup.brace (origin lower end)")

    y += int(panels[0] * u) + 10
    g = y + int((panels[1] - 0.7) * u)
    d.rectangle((0, y, W, y + int(panels[1] * u)), fill=(70, 78, 72, 255))
    ground(y + int(panels[1] * u), g)
    label(8, g + 8, "plat.walkway 10 u at y 2.0: sup.rope at both ends and mid-span, up out of the view", fnt)
    ys = g - 2.0 * u
    x0, x1 = piece("plat.walkway", 10.0, 0.8 * u, ys)
    for xr in (x0 + 0.12 * u, (x0 + x1) / 2, x1 - 0.12 * u):
        put_strip(canvas, "sup.rope", xr, y, ys + 0.32 * u, u)
    her(x0 + 3.0 * u, ys)
    sx = 14.6 * u
    label(sx - 1.6 * u, g + 8, "plat.slab 3.5 u at y 5.4, a corbel at each end; plat.ledge at y 3.0, one corbel", fnt)
    ys = g - 5.4 * u
    under = (atlas_anim("plat.slab") or {}).get("under", 0.3)
    wall_at(canvas, sx, False, 6.6, g, u)
    wall_at(canvas, sx + 3.5 * u, True, 6.1, g, u)
    put_bracket(canvas, "sup.bracket_stone", sx, ys + (under - 0.06) * u, False, u)
    put_bracket(canvas, "sup.bracket_stone", sx + 3.5 * u, ys + (under - 0.06) * u, True, u)
    piece("plat.slab", 3.5, sx, ys)
    her(sx + 1.6 * u, ys)
    lx = sx + 6.6 * u
    ys = g - 3.0 * u
    under = (atlas_anim("plat.ledge") or {}).get("under", 0.3)
    wall_at(canvas, lx, False, 5.2, g, u)
    put_bracket(canvas, "sup.bracket_stone", lx, ys + (under - 0.06) * u, False, u)
    piece("plat.ledge", 2.0, lx, ys)

    y += int(panels[1] * u) + 10
    g = y + int((panels[2] - 0.7) * u)
    d.rectangle((0, y, W, y + int(panels[2] * u)), fill=(64, 72, 70, 255))
    ground(y + int(panels[2] * u), g)
    label(8, g + 8, "plat.gantry 6 u at y 5: sup.post pairs 1.13 u apart, sup.brace crossed", fnt)
    ys = g - 5.0 * u
    gx0, gx1 = 1.0 * u, 7.0 * u
    draw_support(canvas, "plat.gantry", gx0, gx1, ys, g, y, u, "back")
    piece("plat.gantry", 6.0, gx0, ys)
    her(gx0 + 2.6 * u, ys)
    tx = 12.6 * u
    label(tx - 4.4 * u, g + 8, "trunk stand-in: fungus y 3.7, bough y 2.0, plank 1.8 u at y 5.8 on sup.bracket_wood", fnt)
    t = trunk_img(g - y, 0.9, u)
    if t:
        paste(canvas, t, tx - t.width / 2, y)
        tr, tl = tx + t.width / 2, tx - t.width / 2
        piece("plat.fungus", 3.0, tr - 0.08 * u, g - 3.7 * u)
        her(tr + 1.3 * u, g - 3.7 * u)
        piece("plat.bough", 4.0, tl - 4.0 * u + 0.25 * u, g - 2.0 * u, flip=True)
        her(tl - 2.2 * u, g - 2.0 * u)
        ys = g - 5.8 * u
        under = (atlas_anim("plat.plank") or {}).get("under", 0.2)
        put_bracket(canvas, "sup.bracket_wood", tl, ys + (under - 0.06) * u, True, u)
        piece("plat.plank", 1.8, tl - 1.8 * u, ys)
    ox_ = 18.6 * u
    label(ox_ + 0.4 * u, g + 8, "self: plat.scaffold y 3.7, plat.watchtower y 3.0", fnt)
    piece("plat.scaffold", 3.5, ox_, g - 3.7 * u)
    her(ox_ + 1.2 * u, g - 3.7 * u)
    piece("plat.watchtower", 2.6, ox_ + 4.6 * u, g - 3.0 * u)
    her(ox_ + 5.6 * u, g - 3.0 * u)

    y += int(panels[2] * u) + 10
    g = y + int((panels[3] - 1.4) * u)
    d.rectangle((0, y, W, y + int(panels[3] * u)), fill=(70, 78, 72, 255))
    ground(y + int(panels[3] * u), g, 0, int(13.5 * u))
    label(8, g + 8, "plat.deck 8 u at y 2: sup.strut_steel at the ends and every 3 u", fnt)
    ys = g - 2.0 * u
    dx0, dx1 = 1.0 * u, 9.0 * u
    draw_support(canvas, "plat.deck", dx0, dx1, ys, g, y, u, "back")
    piece("plat.deck", 8.0, dx0, ys)
    her(dx0 + 3.2 * u, ys)
    label(13.7 * u, y + 6, "prop.dock 3 u at y 0 from the shore, plat.raft at y 0.1, water band from y -0.3", fnt)
    sh = 13.5 * u
    piece("block.stub", 2.5, sh - 2.5 * u, g)
    piece("prop.dock", 3.0, sh, g)
    her(sh + 1.0 * u, g)
    piece("plat.raft", 3.0, sh + 3.6 * u, g - 0.1 * u)
    her(sh + 5.0 * u, g - 0.1 * u)
    water_front(canvas, sh - 0.1 * u, W, g, y + int(panels[3] * u), u)
    d.line((0, g, sh, g), fill=(236, 214, 170, 255), width=1)
    canvas.convert("RGB").save(os.path.join(PREVIEW, "kit_supports.png"))
    print("preview kit_supports.png", canvas.size)


def previews():
    os.makedirs(PREVIEW, exist_ok=True)
    preview_platforms(48, "kit_platforms.png")
    preview_platforms(144, "kit_platforms_3x.png", widths_max=2)
    preview_long_water()
    preview_supports()
    blast_preview()
    muzzle_preview()
    misc_preview()
    icons_preview()


def main():
    steps = [a for a in sys.argv[1:] if not a.startswith("--")] or ["props", "fx", "ui", "preview"]
    os.makedirs(os.path.join(DATA, "atlas"), exist_ok=True)
    if "props" in steps:
        pack_props()
    if "fx" in steps:
        pack_fx()
    if "ui" in steps:
        pack_ui()
    if "preview" in steps:
        previews()


if __name__ == "__main__":
    main()
