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
SRC = os.path.join(ROOT, "art-src", "haz")
OUT = os.path.join(ROOT, "public", "assets")
DATA = os.path.join(ROOT, "src", "data")
PREVIEW = os.path.join(ROOT, "art-src", "preview")
PPM = 160
MAXSHEET = 4096
RIFLEMAN_HELMET_U = 0.4501


def spec_paths():
    m = {}
    for fn in ("haz_base", "haz_states", "haz_extra"):
        p = os.path.join(ROOT, "tools", "specs", fn + ".json")
        if os.path.exists(p):
            for j in json.load(open(p)):
                m[j["name"]] = os.path.join(ROOT, j["out"])
    return m


PATHS = spec_paths()


def have(name):
    return name in PATHS and os.path.exists(PATHS[name])


def load_rgba(name):
    return Image.open(PATHS[name]).convert("RGBA") if have(name) else None


def load_gif(name):
    return gif_frames(PATHS[name])[0] if have(name) else None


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


def clean_frame(f, min_area=60):
    a = np.asarray(f).copy()
    m = a[:, :, 3] > 24
    lab, n = ndimage.label(m)
    if n > 1:
        areas = ndimage.sum(m, lab, index=np.arange(1, n + 1))
        a[np.isin(lab, 1 + np.nonzero(areas < min_area)[0])] = 0
    return Image.fromarray(a)


def solid(im, thr=128, open_px=0):
    m = np.asarray(im)[:, :, 3] > thr
    if open_px:
        m = ndimage.binary_opening(m, structure=np.ones((open_px, open_px)))
    return m


def mask_bbox(m):
    ys, xs = np.nonzero(m)
    if not len(xs):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def body_mask(im, open_px=9, frac=0.05):
    m = solid(im, 128, open_px)
    lab, n = ndimage.label(m)
    if n > 1:
        sizes = ndimage.sum(m, lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes >= sizes.max() * frac
        m = keep[lab]
    return m


def register(base, other, mode="xcorr"):
    A = (np.asarray(base)[:, :, 3] > 128).astype(np.float32)
    B = (np.asarray(other)[:, :, 3] > 128).astype(np.float32)
    if mode == "xcorr":
        f = np.fft.rfft2(A) * np.conj(np.fft.rfft2(B))
        cc = np.fft.irfft2(f, s=A.shape)
        dy, dx = np.unravel_index(np.argmax(cc), cc.shape)
        if dy > A.shape[0] // 2:
            dy -= A.shape[0]
        if dx > A.shape[1] // 2:
            dx -= A.shape[1]
    elif mode == "bottom":
        ba, bb = mask_bbox(A > 0), mask_bbox(B > 0)
        band = max(4, int(0.04 * (ba[3] - ba[1])))
        def mid(M, b):
            cols = np.nonzero(M[b[3] - band:b[3]].any(axis=0))[0]
            return (cols.min() + cols.max()) / 2
        dy = ba[3] - bb[3]
        dx = int(round(mid(A, ba) - mid(B, bb)))
    else:
        dx = dy = 0
    moved = Image.new("RGBA", other.size, (0, 0, 0, 0))
    moved.paste(other, (int(dx), int(dy)))
    M = np.asarray(moved)[:, :, 3] > 128
    iou = float(np.minimum(A, M).sum() / max(1, np.maximum(A, M).sum()))
    return moved, (int(dx), int(dy)), iou


def same_canvas(imgs):
    W = max(i.width for i in imgs)
    H = max(i.height for i in imgs)
    out = []
    for im in imgs:
        if im.size != (W, H):
            c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            c.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
            im = c
        out.append(im)
    return out


def union_crop(imgs, pad=3):
    bbs = [bbox(np.asarray(i), 8) for i in imgs]
    bbs = [b for b in bbs if b]
    x0 = max(0, min(b[0] for b in bbs) - pad)
    y0 = max(0, min(b[1] for b in bbs) - pad)
    x1 = min(imgs[0].width, max(b[2] for b in bbs) + pad)
    y1 = min(imgs[0].height, max(b[3] for b in bbs) + pad)
    return [i.crop((x0, y0, x1, y1)) for i in imgs], (x0, y0)


def resize2(im, sx, sy):
    if abs(sx - sy) < 1e-4:
        return resize_rgba(im, sx)
    w, h = max(2, int(round(im.width * sx))), max(2, int(round(im.height * sy)))
    a = np.asarray(im).astype(np.float32) / 255.0
    a[:, :, :3] *= a[:, :, 3:4]
    chans = [Image.fromarray(a[:, :, i]).resize((w, h), Image.LANCZOS) for i in range(4)]
    b = np.stack([np.asarray(c) for c in chans], axis=2)
    al = np.clip(b[:, :, 3:4], 0, 1)
    rgb = np.where(al > 1e-4, b[:, :, :3] / np.maximum(al, 1e-4), 0)
    return Image.fromarray((np.concatenate([np.clip(rgb, 0, 1), al], axis=2) * 255 + 0.5).astype(np.uint8))


def u(v):
    return round(float(v) / PPM, 3)


def tops(m):
    any_ = m.any(axis=0)
    return np.where(any_, m.argmax(axis=0), -1)


def plateaus(m, min_len, tol=2, max_gap=0, exclude=()):
    t = tops(m)
    runs = []
    x = 0
    W = len(t)
    while x < W:
        if t[x] < 0:
            x += 1
            continue
        s = x
        while x + 1 < W and t[x + 1] >= 0 and abs(int(t[x + 1]) - int(t[x])) <= 1:
            x += 1
        runs.append([s, x + 1, float(np.median(t[s:x + 1]))])
        x += 1
    runs = [r for r in runs if r[1] - r[0] >= 6]
    merged = []
    for r in sorted(runs):
        for j in range(len(merged) - 1, -1, -1):
            p = merged[j]
            if r[0] - p[1] > max_gap:
                break
            if abs(p[2] - r[2]) <= tol:
                gap = t[p[1]:r[0]]
                if (gap >= 0).all() and (gap <= max(p[2], r[2]) + tol).all():
                    p[2] = (p[2] * (p[1] - p[0]) + r[2] * (r[1] - r[0])) / (r[1] - p[0])
                    p[1] = r[1]
                    del merged[j + 1:]
                    r = None
                break
        if r is not None:
            merged.append(r)
    return [tuple(r) for r in merged if r[1] - r[0] >= min_len]


def fit_circle(xs, ys):
    A = np.c_[2 * xs, 2 * ys, np.ones(len(xs))]
    b = xs ** 2 + ys ** 2
    (cx, cy, c), *_ = np.linalg.lstsq(A, b, rcond=None)
    return float(cx), float(cy), float(np.sqrt(c + cx * cx + cy * cy))


def premul(im):
    a = np.asarray(im).astype(np.float32) / 255.0
    a[:, :, :3] *= a[:, :, 3:4]
    return a


def unpremul(a):
    al = np.clip(a[:, :, 3:4], 0, 1)
    rgb = np.where(al > 1e-4, a[:, :, :3] / np.maximum(al, 1e-4), 0)
    return Image.fromarray((np.concatenate([np.clip(rgb, 0, 1), al], axis=2) * 255 + 0.5).astype(np.uint8))


def band_costs(P):
    H, W = P.shape[:2]
    F = P.copy()
    F[:, :, 3] *= 2.0
    F = F.reshape(H, W, 4).transpose(1, 0, 2).reshape(W, -1).astype(np.float64)
    n = (F * F).sum(axis=1)
    with np.errstate(all="ignore"):
        Dm = np.maximum(n[:, None] + n[None, :] - 2 * (F @ F.T), 0) / max(1, F.shape[1])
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
    Dm = band_costs(P)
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


def build_slices(P, cl, a, b, cr, k):
    v = ((np.arange(k) + 1) / k)[None, :, None]
    w = (np.arange(k) / k)[None, :, None]
    LC = P[:, :cl].copy()
    LC[:, cl - k:cl] = P[:, cl - k:cl] * (1 - v) + P[:, b - k:b] * v
    T = P[:, a:b].copy()
    T[:, :k] = P[:, b:b + k] * (1 - w) + P[:, a:a + k] * w
    RC = P[:, cr:].copy()
    RC[:, :k] = P[:, b:b + k] * (1 - w) + P[:, cr:cr + k] * w
    return np.concatenate([LC, T, RC], axis=1)


def three_slice(frames, caps, tile):
    k = max(4, int(0.08 * PPM))
    P = [premul(f) for f in frames]
    W = P[0].shape[1]
    capsp = (int(caps[0] * PPM), int(caps[1] * PPM))
    best = choose_slices(P[0], capsp, capsp, (int(tile[0] * PPM), int(tile[1] * PPM)), k)
    if best is None:
        return frames, None
    _, cl, a, b, cr, ea, ll, rr = best
    out = [unpremul(build_slices(p, cl, a, b, cr, k)) for p in P]
    print(f"    three-slice: caps {cl}+{W - cr}px, tile {b - a}px (seam costs {ea:.4f} {ll:.4f} {rr:.4f})")
    return out, dict(slice=[cl, W - cr], tile=b - a)


def enemy_paint(im, scale=None):
    try:
        import pack_chars
        return pack_chars.recolour(im, pack_chars.ENEMY_PAINT, mask_scale=scale)
    except Exception as e:
        print("  could not use pack_chars.recolour, left as drawn:", e)
        return im


def helmet_px(a):
    try:
        import pack_chars
        return pack_chars.helmet_box(a)
    except Exception as e:
        print("  could not use pack_chars.helmet_box:", e)
        return None


FIX = {
    "jeep.body": {"smooth_src": [(531, 458, 602, 604)]},
}


BOAT_DRAFT = 0.18
BEACH_TILT = 6.0


def boat_hull():
    first = "boat_clear" if have("boat_clear") else "boat"
    if not have(first):
        print("vehicles: no boat drawing yet")
        return None
    if first == "boat":
        print("  boat.hull: frame 0 is the first drawing (v2 is drawn with its deck clear)")
    imgs = [clean_cutout(load_rgba(first))]
    if have("boat_battered"):
        imgs.append(clean_cutout(load_rgba("boat_battered")))
    else:
        print("  boat.hull: no battered drawing yet (whole frame used twice)")
        imgs.append(imgs[0].copy())
    imgs = same_canvas(imgs)
    moved, sh, iou = register(imgs[0], imgs[1], "xcorr")
    print(f"  boat.hull: battered registered by {sh}, overlap {iou:.2f}")
    imgs, _ = union_crop([imgs[0], moved], pad=4)
    fx = FIX.get("boat.hull", {})
    body = body_mask(imgs[0], 9)
    bx0, by0, bx1, by1 = mask_bbox(body)
    s = 5.2 * PPM / (bx1 - bx0)
    pl = plateaus(solid(imgs[0], 128, 5), min_len=int(0.45 * PPM / s), tol=4, max_gap=int(0.6 * PPM / s))
    pl = [p for p in pl if p[2] < by0 + 0.8 * (by1 - by0)]
    main = max(pl, key=lambda p: p[1] - p[0])
    deck_src = fx.get("deck_row_src", main[2])
    water_src = deck_src + 0.55 * PPM / s
    need = int(round(BOAT_DRAFT * PPM / s - (by1 - water_src)))
    if need > 0:
        y_w = int(round(water_src))
        out_imgs = []
        for im in imgs:
            a = np.asarray(im)
            low = Image.fromarray(a[y_w:]).resize((a.shape[1], a.shape[0] - y_w + need), Image.LANCZOS)
            out_imgs.append(Image.fromarray(np.concatenate([a[:y_w], np.asarray(low)], axis=0)))
        imgs = out_imgs
        by1 += need
        print(f"  boat.hull: hull deepened by {need} source px under the waterline (draft {BOAT_DRAFT} u)")
    y_w = water_src
    for i, im in enumerate(imgs):
        a = np.asarray(im).astype(np.float32)
        rows = np.arange(a.shape[0])[:, None]
        t = np.clip((rows - y_w) / max(1.0, 0.04 * PPM / s), 0, 1)
        k = 1 - 0.22 * t
        a[:, :, 0] *= k * 0.97 + (1 - t) * 0.03
        a[:, :, 1] *= k
        a[:, :, 2] *= k * 1.0 + t * 0.04
        imgs[i] = Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))
    graded = [grade(i, "prop", zone="B", name="boat.hull") for i in imgs]
    out = [resize_rgba(i, s) for i in graded]
    m = body_mask(out[0], 3)
    bx0, by0, bx1, by1 = mask_bbox(m)
    deck_y = deck_src * s
    water = water_src * s
    ax = (bx0 + bx1) / 2
    pl = plateaus(solid(out[0], 128, 3), min_len=int(0.45 * PPM), tol=3, max_gap=int(0.6 * PPM))
    pl = [p for p in pl if p[2] <= deck_y + 3]
    main = max(pl, key=lambda p: p[1] - p[0])
    if abs(main[2] + 0.55 * PPM - water) < 0.1 * PPM:
        water = main[2] + 0.55 * PPM
    decks = [[u(x0 - ax), u(x1 - ax), u(water - y)] for x0, x1, y in sorted(pl, key=lambda p: -p[2])]
    decks = fx.get("deck", decks)
    main = max(pl, key=lambda p: p[1] - p[0])
    mount = fx.get("mount") or find_socket(out[0], main, ax, water, side="right")
    al = solid(out[0], 128, 3)
    cols = np.nonzero(al[:int(water)].any(axis=0))[0]
    xr = int(cols.max())
    yr = float(np.nonzero(al[:int(water), max(0, xr - 2):xr + 1].any(axis=1))[0].mean())
    wl = np.nonzero(al[int(water) - 2])[0]
    extra = {"deck": decks, "mount": mount, "bow": [u(xr - ax), u(water - yr)], "wake": [u(wl.min() - ax), 0.0],
             "size": [u(bx1 - bx0), u(by1 - by0)], "draft": u(by1 - water),
             "sprite": [u(out[0].width), u(out[0].height)], "states": ["whole", "battered", "beached"]}
    anchors = [(ax, water), (ax, water)]
    print(f"  boat.hull: {out[0].width}x{out[0].height}px, body {extra['size']} u, deck row {deck_y:.1f}, waterline "
          f"row {water:.1f}, draft {extra['draft']} u, decks {decks}, bow {extra['bow']}, wake {extra['wake']}")
    beached = beach_frame(graded[1], s, (ax / s, water / s), extra)
    if beached:
        im, anc = beached
        out.append(im)
        anchors.append(anc)
    else:
        out.append(out[1])
        anchors.append(anchors[1])
        print("  boat.hull: no heap drawing yet: the beached frame is the battered one, not tilted")
    extra["frameOrigin"] = ["waterline", "waterline", "ground"]
    return ("boat.hull", out, anchors, PPM, 0.1, extra)


def beach_frame(src, s, anc_src, extra):
    if not have("heap"):
        return None
    heap = clean_cutout(load_rgba("heap"))
    heap = grade(heap, "prop", zone="B", name="boat.heap")
    hb = mask_bbox(body_mask(heap, 7))
    heap = heap.crop((max(0, hb[0] - 4), max(0, hb[1] - 4), min(heap.width, hb[2] + 4), hb[3]))
    boat = resize_rgba(src, s)
    rot = boat.rotate(BEACH_TILT, resample=Image.BICUBIC, expand=True)
    m = body_mask(rot, 3)
    H = rot.height
    bottom = np.where(m.any(axis=0), H - 1 - np.argmax(m[::-1], axis=0), -1)
    cols = np.nonzero(bottom >= 0)[0]
    x0, x1 = cols.min(), cols.max()
    ground = float(bottom[x0:x0 + int(0.6 * PPM)].max())
    bow_bottom = float(bottom[x1 - int(0.5 * PPM):x1 + 1].max())
    lift = (ground - bow_bottom) / PPM
    fx = FIX.get("boat.heap", {})
    hw = fx.get("w", 2.7)
    hh = fx.get("h", lift + 0.22)
    hp = resize2(heap, hw * PPM / heap.width, hh * PPM / heap.height)
    ht = tops(np.asarray(hp)[:, :, 3] > 128)
    pk = int(np.argmin(np.where(ht >= 0, ht, 10 ** 6)))
    peak_x = x1 - fx.get("behind", 0.55) * PPM
    hx = int(round(peak_x - pk))
    pad_r = max(0, hx + hp.width - rot.width) + 4
    pad_l = max(0, -hx) + 4
    canvas = Image.new("RGBA", (rot.width + pad_l + pad_r, rot.height + 4), (0, 0, 0, 0))
    canvas.alpha_composite(rot, (pad_l, 0))
    hy = int(round(ground)) - hp.height + 1
    canvas.alpha_composite(hp, (hx + pad_l, hy))
    (crop,), (ox, oy) = union_crop([canvas], pad=2)
    ax = hx + pad_l + hp.width / 2 - ox
    ay = ground + 1 - oy
    main = max(extra["deck"], key=lambda d: d[1] - d[0])
    th = np.radians(BEACH_TILT)
    cx0, cy0 = boat.width / 2, boat.height / 2
    def tr(px, py):
        dx, dy = px - cx0, py - cy0
        rx = dx * np.cos(th) + dy * np.sin(th) + rot.width / 2
        ry = -dx * np.sin(th) + dy * np.cos(th) + rot.height / 2
        return rx + pad_l - ox, ry - oy
    axs, ays = anc_src[0] * s, anc_src[1] * s
    p0 = tr(axs + main[0] * PPM, ays - main[2] * PPM)
    p1 = tr(axs + main[1] * PPM, ays - main[2] * PPM)
    tp = tops(np.asarray(crop)[:, :, 3] > 128).astype(np.float64)
    xs = np.arange(int(p0[0] + 0.15 * PPM), int(p1[0] - 0.15 * PPM))
    ys = tp[xs]
    pred = p0[1] + (xs - p0[0]) * (p1[1] - p0[1]) / (p1[0] - p0[0])
    for _ in range(4):
        ok = (ys >= 0) & (np.abs(ys - pred) < 0.08 * PPM)
        k, b0 = np.polyfit(xs[ok], ys[ok], 1)
        pred = k * xs + b0
    off = float(np.median((ys - pred)[ok]))
    p0 = (p0[0], k * p0[0] + b0 + off)
    p1 = (p1[0], k * p1[0] + b0 + off)
    extra["beach"] = {"tilt": BEACH_TILT, "deck": [u(p0[0] - ax), u(ay - p0[1]), u(p1[0] - ax), u(ay - p1[1])],
                      "size": [u(crop.width), u(ay)]}
    print(f"  boat.hull beached: {crop.width}x{crop.height}px, bow keel {lift:.2f} u up, heap {hw} x {hh:.2f} u, "
          f"deck {extra['beach']['deck']}")
    return crop, (ax, ay)


def find_socket(im, main, ax, ay, side="right", max_h=0.6):
    if main is None:
        return None
    x0, x1, y = main
    m = solid(im, 128, 3)
    t = tops(m)
    cols = np.arange(int(x0), int(x1))
    up = (t[cols] >= 0) & (t[cols] < y - 0.06 * PPM)
    lab, n = ndimage.label(up)
    cands = []
    for i in range(1, n + 1):
        c = cols[lab == i]
        w = c.max() - c.min() + 1
        h = y - t[c].min()
        if w < 0.3 * PPM and h < max_h * PPM:
            cands.append(((c.min() + c.max()) / 2, w, h))
    if not cands:
        return None
    pick = max(cands, key=lambda c: c[0]) if side == "right" else min(cands, key=lambda c: c[0])
    print(f"    socket candidates (x, w, h px): {[(round(a), int(b), int(c)) for a, b, c in cands]} -> {pick[0]:.0f}")
    return [u(pick[0] - ax), u(ay - y)]


def soften(im, box, sigma=9.0, keep=0.25):
    x0, y0, x1, y1 = box
    a = np.asarray(im).astype(np.float32)
    blur = np.stack([ndimage.gaussian_filter(a[:, :, c], sigma) for c in range(3)], axis=2)
    m = np.zeros(a.shape[:2], np.float32)
    m[y0:y1, x0:x1] = 1
    m = ndimage.gaussian_filter(m, 3)[:, :, None] * (1 - keep)
    a[:, :, :3] = a[:, :, :3] * (1 - m) + blur * m
    return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))


def jeep_body():
    if not have("jeep"):
        print("vehicles: no jeep drawing yet")
        return None, None
    base = clean_cutout(load_rgba("jeep"))
    others = {n: clean_cutout(load_rgba(n)) for n in ("jeep_driver", "jeep_wreck") if have(n)}
    imgs = same_canvas([base] + list(others.values()))
    base, rest = imgs[0], dict(zip(others, imgs[1:]))
    for n in list(rest):
        rest[n], sh, iou = register(base, rest[n], "xcorr")
        print(f"  jeep.body: {n} registered by {sh}, overlap {iou:.2f}")
    drv = rest.get("jeep_driver", base)
    wrk = rest.get("jeep_wreck", base)
    for box in FIX.get("jeep.body", {}).get("smooth_src", []):
        base, drv = soften(base, box), soften(drv, box)
    frames, (ox, oy) = union_crop([drv, base, wrk])
    drv, base, wrk = frames
    A = np.asarray(base).astype(np.float32)
    D = np.asarray(drv).astype(np.float32)
    diff = (np.abs(D[:, :, :3] - A[:, :, :3]).sum(axis=2) > 90) & (D[:, :, 3] > 128)
    diff |= (D[:, :, 3] > 128) & (A[:, :, 3] < 64)
    diff = ndimage.binary_opening(diff, structure=np.ones((5, 5)))
    lab, n = ndimage.label(ndimage.binary_closing(diff, structure=np.ones((15, 15))))
    drv_mask = np.zeros(diff.shape, bool)
    if n:
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
        drv_mask = lab == 1 + int(np.argmax(sizes))
        drv_mask = ndimage.binary_fill_holes(drv_mask)
        print(f"  jeep.body: driver blob {int(drv_mask.sum())} px, bbox {mask_bbox(drv_mask)}")
    body = body_mask(base, 9)
    bx0, by0, bx1, by1 = mask_bbox(body)
    s = 4.3 * PPM / (bx1 - bx0)
    soft = ndimage.gaussian_filter(ndimage.binary_dilation(drv_mask, iterations=4).astype(np.float32), 2.0)[:, :, None]
    drv_enemy = grade(enemy_paint(drv, s), "enemy", name="jeep.driver")
    drv_prop = grade(drv, "prop", zone="D", name="jeep.body")
    a1, a2 = np.asarray(drv_enemy).astype(np.float32), np.asarray(drv_prop).astype(np.float32)
    mixed = a2 * (1 - soft) + a1 * soft
    mixed[:, :, 3] = a2[:, :, 3]
    drv_g = Image.fromarray(np.clip(mixed + 0.5, 0, 255).astype(np.uint8))
    graded = [drv_g, grade(base, "prop", zone="D", name="jeep.body"), grade(wrk, "prop", zone="D", name="jeep.body")]
    out = [resize_rgba(i, s) for i in graded]
    m = body_mask(out[1], 3)
    bx0, by0, bx1, by1 = mask_bbox(m)
    src = np.asarray(base).astype(np.float32)
    lum = 0.299 * src[:, :, 0] + 0.587 * src[:, :, 1] + 0.114 * src[:, :, 2]
    sb = mask_bbox(body_mask(base, 9))
    dark = (lum < 78) & (src[:, :, 3] > 200)
    dark[:int(sb[1] + 0.5 * (sb[3] - sb[1]))] = False
    dark = ndimage.binary_opening(dark, structure=np.ones((11, 11)))
    lab, n = ndimage.label(dark)
    arches = []
    if n:
        sizes = ndimage.sum(dark, lab, range(1, n + 1))
        for i in np.argsort(sizes)[::-1][:2]:
            ys, xs = np.nonzero(lab == i + 1)
            if sizes[i] < (0.25 * PPM / s) ** 2:
                continue
            arches.append(dict(x0=xs.min() * s, x1=(xs.max() + 1) * s, top=ys.min() * s, bot=(ys.max() + 1) * s))
    arches = sorted(arches, key=lambda a: a["x0"])
    fx = FIX.get("jeep.body", {})
    gap = fx.get("gap", 0.03) * PPM
    wheels_px = []
    for a in arches:
        half = (a["x1"] - a["x0"]) / 2
        r = half - gap
        cx = (a["x0"] + a["x1"]) / 2
        cy = a["top"] + gap + r
        wheels_px.append((cx, cy, r))
    if len(wheels_px) >= 2:
        ground = max(cy + r for cx, cy, r in wheels_px)
    else:
        ground = by1
    ground = fx.get("ground_row", ground)
    ax = (bx0 + bx1) / 2
    wheels = [[u(cx - ax), u(ground - cy), u(r)] for cx, cy, r in wheels_px]
    wheels = fx.get("wheels", wheels)
    pl = plateaus(solid(out[1], 128, 3), min_len=int(0.25 * PPM), tol=3, max_gap=int(0.3 * PPM))
    decks = []
    for x0, x1, y in pl:
        decks.append([u(x0 - ax), u(x1 - ax), u(ground - y)])
    print(f"  jeep.body: {out[1].width}x{out[1].height}px, body {u(bx1 - bx0)} x {u(by1 - by0)} u, arches "
          f"{[(round(a['x0'], 1), round(a['x1'], 1), round(a['top'], 1), round(a['bot'], 1)) for a in arches]}, ground row {ground:.1f}")
    print(f"    plateaus (x0, x1, y units): {decks}")
    deck = fx.get("deck", [d for d in decks if d[1] - d[0] >= 0.5])
    mount = fx.get("mount")
    if mount is None:
        t = tops(solid(out[1], 128, 3))
        rx0, rx1 = int(bx0 + 0.15 * PPM), int(ax - 0.9 * PPM)
        cols = t[rx0:rx1]
        y_deck = float(np.percentile(cols[cols >= 0], 97))
        mount = find_socket(out[1], (rx0, rx1, y_deck), ax, ground, side="right", max_h=0.35)
    r_wheel = float(np.median([w[2] for w in wheels])) if wheels else 0.42
    extra = {"deck": deck, "mount": mount, "wheels": wheels, "size": [u(bx1 - bx0), u(ground - by0)],
             "sprite": [u(out[1].width), u(out[1].height)], "states": ["driver", "empty", "wreck"]}
    return ("jeep.body", out, [(ax, ground)] * 3, PPM, 0.1, extra), r_wheel


def jeep_wheel(r_units):
    if not have("wheel"):
        print("vehicles: no wheel drawing yet")
        return None
    im = clean_cutout(load_rgba("wheel"))
    m = body_mask(im, 5)
    x0, y0, x1, y1 = mask_bbox(m)
    R = ((x1 - x0) + (y1 - y0)) / 4
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    s = r_units * PPM / R
    g = grade(im, "prop", zone="D", name="jeep.wheel")
    pad = int(R * 0.06) + 2
    g = g.crop((int(cx - R - pad), int(cy - R - pad), int(cx + R + pad), int(cy + R + pad)))
    out = resize_rgba(g, s)
    print(f"  jeep.wheel: r {r_units} u, {out.width}x{out.height}px (drawn {x1 - x0}x{y1 - y0}px)")
    return ("jeep.wheel", [out], [(out.width / 2, out.height / 2)], PPM, 0.1,
            {"r": round(r_units, 3), "size": [round(2 * r_units, 3), round(2 * r_units, 3)], "origin": "center"})


def post_foot(a):
    al = a[:, :, 3] > 128
    bb = mask_bbox(al)
    if bb is None:
        return None
    x0, y0, x1, y1 = bb
    band = al[y1 - max(4, int(0.025 * (y1 - y0))):y1]
    cols = np.nonzero(band.any(axis=0))[0]
    runs = [r for r in np.split(cols, np.nonzero(np.diff(cols) > 2)[0] + 1) if len(r) >= 3]
    if not runs:
        return None
    H, W = y1 - y0, x1 - x0
    xs = []
    for y in range(y1 - max(6, int(0.03 * H)), y1 - int(0.35 * H), -2):
        c = np.nonzero(al[y])[0]
        rr = [r for r in np.split(c, np.nonzero(np.diff(c) > 2)[0] + 1) if len(r) >= 3]
        if len(rr) >= 2 and len(rr[-1]) < 0.15 * W:
            xs.append((rr[-1].min() + rr[-1].max()) / 2)
        if len(xs) >= 12:
            break
    if len(xs) >= 4:
        return float(np.median(xs)), y1, runs
    return (runs[-1].min() + runs[-1].max()) / 2, y1, runs


def gunner_frames(name):
    fr = load_gif(name)
    if fr is None:
        return None
    return [clean_frame(f) for f in fr]


def match_scale(ref, other, fref, foth, region=None, lo=0.85, hi=1.15):
    A = np.asarray(ref)[:, :, 3] > 128
    if region:
        A = A.copy()
        A[:, :int(region[0])] = False
        A[:, int(region[1]):] = False
    best = (1.0, -1)
    for r in np.arange(lo, hi + 1e-6, 0.01):
        o = resize_rgba(other, r) if abs(r - 1) > 1e-6 else other
        B = np.zeros_like(A)
        ob = np.asarray(o)[:, :, 3] > 128
        dx = int(round(fref[0] - foth[0] * r))
        dy = int(round(fref[1] - foth[1] * r))
        ys, xs = np.nonzero(ob)
        xs, ys = xs + dx, ys + dy
        ok = (xs >= 0) & (ys >= 0) & (xs < A.shape[1]) & (ys < A.shape[0])
        B[ys[ok], xs[ok]] = True
        if region:
            B[:, :int(region[0])] = False
            B[:, int(region[1]):] = False
        iou = (A & B).sum() / max(1, (A | B).sum())
        if iou > best[1]:
            best = (float(r), float(iou))
    return best


def tip_gun(gun, foot, angle, fx):
    a = np.asarray(gun)
    al = a[:, :, 3] > 128
    fxp, fyp = foot
    shaft = []
    y = int(fyp) - 2
    while y > 0:
        row = al[y]
        x = int(round(fxp))
        if not row[x]:
            break
        l = x
        while l > 0 and row[l - 1]:
            l -= 1
        r = x
        while r < len(row) - 1 and row[r + 1]:
            r += 1
        shaft.append((y, l, r))
        y -= 1
    widths = np.array([r - l + 1 for _, l, r in shaft])
    w0 = float(np.median(widths[len(widths) // 5: len(widths) // 2])) if len(widths) > 10 else widths.max()
    top = fx.get("pivot_row")
    if top is None:
        top = shaft[-1][0]
        for (y, l, r), w in zip(shaft[len(shaft) // 4:], widths[len(shaft) // 4:]):
            if w > 1.7 * w0:
                top = y
                break
    lo = min(l for y, l, r in shaft if y > top)
    hi = max(r for y, l, r in shaft if y > top)
    post = np.zeros(al.shape, bool)
    post[int(top):, lo - 2:hi + 3] = True
    post &= al
    gun_part = a.copy()
    gun_part[post] = 0
    post_part = a.copy()
    post_part[~post] = 0
    pivot = (fxp, float(top))
    rotated = Image.fromarray(gun_part).rotate(angle, resample=Image.BICUBIC, center=pivot)
    out = Image.fromarray(post_part)
    out.alpha_composite(rotated)
    print(f"  gun.empty: post {lo}..{hi} px wide {w0:.0f}, pivot row {top} (post top), gun turned {angle} degrees")
    return out, pivot


GUN_TIP = 24.0


def gunner_keys():
    items, shared = [], {}
    idle = gunner_frames("gunner_idle")
    if idle is None:
        print("vehicles: no gunner idle loop yet")
        return items
    hb = [helmet_px(np.asarray(f)) for f in idle]
    ws = [h[2] - h[0] for h in hb if h]
    s = RIFLEMAN_HELMET_U * PPM / float(np.median(ws))
    foot0 = post_foot(np.asarray(idle[0]))
    print(f"  gunner.idle: helmet {np.median(ws):.0f} px (frames {len(ws)}) -> scale {s:.4f} ({PPM / s:.1f} source px "
          f"per unit); post foot f0 ({foot0[0]:.1f}, {foot0[1]})")
    loops = {"gunner.idle": (idle, 1.0, 0.12)}
    fire = gunner_frames("gunner_fire")
    if fire is not None:
        ff = post_foot(np.asarray(fire[0]))
        r, iou = match_scale(idle[0], fire[0], foot0[:2], ff[:2], region=(foot0[0] - 0.45 * PPM / s, 832))
        hbf = [helmet_px(np.asarray(f)) for f in fire]
        wsf = [h[2] - h[0] for h in hbf if h]
        helm_r = float(np.median(wsf)) / float(np.median(ws)) if wsf else None
        print(f"  gunner.fire: laid over idle frame 0 at x{r:.2f} (gun and post overlap {iou:.2f}); by helmet it would "
              f"be x{1 / helm_r if helm_r else float('nan'):.2f}")
        loops["gunner.fire"] = (fire, r, 0.07)
    for key, (frames, r, dur) in loops.items():
        fx = FIX.get(key, {})
        sk = s * r
        feet = []
        for f in frames:
            pf = post_foot(np.asarray(f))
            feet.append(pf[:2] if pf else feet[-1])
        med = np.median(np.array(feet), axis=0)
        drift = np.abs(np.array(feet) - med).max()
        anc_src = [tuple(f) for f in feet] if drift > 1.5 else [tuple(med)] * len(frames)
        srcs = []
        for f, (axs, ays) in zip(frames, anc_src):
            g = np.asarray(grade(enemy_paint(f, sk), "enemy", name=key)).copy()
            g[int(round(ays)) + 1:] = 0
            srcs.append(Image.fromarray(g))
        crops, (ox, oy) = union_crop(srcs, pad=2)
        out = [resize_rgba(c, sk) for c in crops]
        anchors = [((axs - ox) * sk, (ays - oy) * sk) for axs, ays in anc_src]
        mz = []
        for c, (ax, ay) in zip(out, anchors):
            al = np.asarray(c)[:, :, 3] > 128
            band = al[:int(ay - 0.25 * PPM)]
            cols = np.nonzero(band.any(axis=0))[0]
            xr = cols.max()
            rows = np.nonzero(al[:, max(0, xr - 3):xr + 1].any(axis=1))[0]
            mz.append([u(xr - ax), u(ay - rows.mean())])
        heads = []
        hbk = hb if key == "gunner.idle" else [helmet_px(np.asarray(f)) for f in frames]
        for h, (axs, ays) in zip(hbk, anc_src):
            if h:
                hx0, hy0, hx1, _y1, _brim = h
                heads.append([u(((hx0 + hx1) / 2 - axs) * sk), u((ays - hy0) * sk), u((hx1 - hx0) * sk)])
        head = [round(float(np.median([h[i] for h in heads])), 3) for i in range(3)] if heads else None
        extra = {"loop": True, "head": fx.get("head", head), "headF": heads,
                 "size": [u(out[0].width), u(out[0].height)]}
        if key == "gunner.fire":
            xs = [m[0] for m in mz]
            kicks = [i for i in range(1, len(mz)) if np.hypot(mz[i][0] - mz[0][0], mz[i][1] - mz[0][1]) > 0.05]
            fire_i = fx.get("fire", kicks[0] if kicks else 1)
            extra.update(fire=fire_i, fireFrames=fx.get("fireFrames", kicks or [fire_i]),
                         muzzle=fx.get("muzzle", mz[fire_i]), muzzleF=mz)
        else:
            extra.update(muzzle=fx.get("muzzle", mz[0]), muzzleF=mz)
        print(f"  {key}: {len(out)} frames {out[0].width}x{out[0].height}px, scale {sk:.4f}, post drift {drift:.1f} src px, "
              f"head {head}, muzzle {extra['muzzle']}"
              f"{', fire ' + str(extra.get('fire')) + ' kicks ' + str(extra.get('fireFrames')) if 'fire' in extra else ''}")
        items.append((key, out, anchors, PPM, dur, extra))
        shared[key] = dict(s=sk, foot=anc_src[0], src0=srcs[0])
    if have("gun_level"):
        g0 = clean_cutout(load_rgba("gun_level"))
        if g0.size != idle[0].size:
            g0 = g0.resize(idle[0].size, Image.LANCZOS)
        fg = post_foot(np.asarray(g0))
        r, iou = match_scale(idle[0], g0, foot0[:2], fg[:2], region=(foot0[0] - 0.3 * PPM / s, 832))
        g1 = resize_rgba(g0, r) if abs(r - 1) > 1e-6 else g0
        canvas = Image.new("RGBA", idle[0].size, (0, 0, 0, 0))
        canvas.alpha_composite(g1, (int(round(foot0[0] - fg[0] * r)), int(round(foot0[1] - fg[1] * r))))
        print(f"  gun alone: laid over idle frame 0 at x{r:.2f} (overlap {iou:.2f})")
        gun_col = grade(enemy_paint(canvas, s), "enemy", name="gun.empty")
        write_mount_refs(shared["gunner.idle"]["src0"], gun_col, s, foot0, items)
        tipped, pivot = tip_gun(gun_col, foot0[:2], GUN_TIP, FIX.get("gun.empty", {}))
        fr = []
        for im in (tipped, gun_col):
            g = np.asarray(im).copy()
            g[int(round(foot0[1])) + 1:] = 0
            fr.append(Image.fromarray(g))
        crops, (ox, oy) = union_crop(fr, pad=2)
        out = [resize_rgba(c, s) for c in crops]
        ax, ay = (foot0[0] - ox) * s, (foot0[1] - oy) * s
        lv = np.asarray(out[1])[:, :, 3] > 128
        xr = np.nonzero(lv[:int(ay - 0.25 * PPM)].any(axis=0))[0].max()
        rows = np.nonzero(lv[:, max(0, xr - 3):xr + 1].any(axis=1))[0]
        items.append(("gun.empty", out, [(ax, ay)] * 2, PPM, 0.1, {
            "size": [u(out[0].width), u(out[0].height)], "tip": GUN_TIP, "states": ["tipped", "level"],
            "pivot": [u((pivot[0] - foot0[0]) * s), u((foot0[1] - pivot[1]) * s)],
            "muzzleLevel": [u(xr - ax), u(ay - rows.mean())]}))
        print(f"  gun.empty: 2 frames {out[0].width}x{out[0].height}px, anchor ({ax:.1f},{ay:.1f}), "
              f"pivot {u((pivot[0] - foot0[0]) * s)},{u((foot0[1] - pivot[1]) * s)}")
    return items


def write_mount_refs(gunner0, gun, s, foot, items):
    d = os.path.join(SRC, "ref")
    os.makedirs(d, exist_ok=True)
    gunner0.save(os.path.join(d, "gunner_f0.png"))
    gun.save(os.path.join(d, "gun_alone.png"))
    idle = [it for it in items if it[0] == "gunner.idle"]
    ref = {"canvas": list(gunner0.size), "source_px_per_unit": round(PPM / s, 2), "atlas_ppm": PPM,
           "scale_source_to_atlas": round(s, 5), "anchor_src": [round(foot[0], 1), round(foot[1], 1)],
           "anchor_is": "the foot of the pintle post (bottom centre of the post); his belt line is the same row"}
    if idle:
        ex = idle[0][5]
        ref["muzzle_units"] = ex["muzzle"]
        ref["muzzle_src"] = [round(foot[0] + ex["muzzle"][0] * PPM / s, 1), round(foot[1] - ex["muzzle"][1] * PPM / s, 1)]
        ref["head_units"] = ex["head"]
        ref["idle_muzzleF_units"] = ex.get("muzzleF")
    fire = [it for it in items if it[0] == "gunner.fire"]
    if fire:
        ex = fire[0][5]
        ref.update(fire_frame=ex["fire"], fire_kick_frames=ex["fireFrames"], fire_muzzle_units=ex["muzzle"],
                   fire_muzzleF_units=ex["muzzleF"])
    ga = np.asarray(gun)[:, :, 3] > 128
    xl = int(np.nonzero(ga.any(axis=0))[0].min())
    yl = float(np.nonzero(ga[:, xl:xl + 6].any(axis=1))[0].mean())
    ref["grips_src"] = [xl, round(yl, 1)]
    ref["grips_units"] = [u((xl - foot[0]) * s), u((foot[1] - yl) * s)]
    ref["sources"] = {"idle": "art-src/haz/gunner_idle.gif", "fire": "art-src/haz/gunner_fire.gif",
                      "gun_level": "art-src/haz/gun_level.png"}
    ref["notes"] = ("Anchors are per frame in the atlas (the drawn post drifts up to about 5 source px between GIF "
                    "frames); the post foot is the anchor on every frame. gunner.fire frames listed in "
                    "fire_kick_frames have the barrel jumped up by the recoil. Everything left of the gun's splinter "
                    "plate and behind the grips is free for the operator's body.")
    json.dump(ref, open(os.path.join(d, "gunner_ref.json"), "w"), indent=1)
    print("  mount references:", ref)


def pack_vehicles():
    anims, sheets = {}, {}
    boat = boat_hull()
    if boat:
        sh = Sheet("boat", 2048)
        sh.add(*boat[:5], boat[5])
        sheets["boat"] = sh.pack(anims)
    jeep, r_wheel = jeep_body()
    items = [jeep] if jeep else []
    w = jeep_wheel(r_wheel if r_wheel else 0.42)
    if w:
        items.append(w)
    items += gunner_keys()
    if items:
        sh = Sheet("jeep", 2048)
        for it in items:
            sh.add(*it[:5], it[5])
        sheets["jeep"] = sh.pack(anims)
    json.dump({"sheets": sheets, "anims": anims}, open(os.path.join(DATA, "atlas", "vehicles.json"), "w"), indent=1)
    print("vehicles", sheets, sorted(anims))


HAZ = {
    "haz.log":       (["log"], "w", 3.2, "center", "A", None, (3.2, 0.9)),
    "haz.peg":       (["peg", "peg_sprung"], "h", 0.5, "bottom", "A", "xcorr", None),
    "haz.spikes":    (["spikes", "spikes_smashed"], "w", 1.8, "bottom", "A", "none", (1.8, 1.0)),
    "haz.mine":      (["mine", "mine_armed", "mine_dug"], "w", 0.7, "bottom", "D", "xcorr", None),
    "haz.wire":      (["wire", "wire_flat"], "w", 2.0, "left_ground", "D", "none", (2.0, 0.8)),
    "haz.crack":     (["crack"], "w", 2.2, "top", "C", None, None),
    "haz.chunk":     (["chunk"], "w", 2.0, "center", "C", None, None),
    "haz.rubble":    (["rubble"], "w", 2.2, "left_surface", "C", None, (2.2, 1.0)),
    "haz.boulder":   (["boulder"], "max", 1.9, "center", "C", None, None),
    "haz.marker":    (["marker", "marker_thin"], "marker", 2.8, "center", "D", "xcorr", (2.8, 0.7)),
    "proj.shell_fall": (["shell_fall"], "w", 0.9, "center", "D", None, None),
    "haz.drift_log": (["drift_log"], "w", 3.0, "left_surface", "B", None, (3.0, 0.72)),
    "haz.sandbags":  (["sandbags", "sandbags_slumped", "sandbags_burst"], "w", 2.0, "bottom", "D", "none", (2.0, 1.1)),
    "haz.boom":      (["boom", "boom_smashed"], "h", 1.7, "left_water", "B", "none", None),
    "haz.gate":      (["gate", "gate_burst"], "w", 3.2, "bottom_water", "B", "xcorr", None),
    "haz.float_mine": (["float_mine"], "w", 0.8, "center", "B", None, None),
}
BOOM_ABOVE, BOOM_BELOW = 1.2, 0.5
GATE_ABOVE = 3.4
STATES = {"haz.peg": ["set", "sprung"], "haz.spikes": ["whole", "smashed"], "haz.mine": ["dormant", "armed", "dug"],
          "haz.wire": ["whole", "flat"], "haz.marker": ["thin", "bold"], "haz.boom": ["whole", "smashed"],
          "haz.gate": ["whole", "burst"], "haz.sandbags": ["whole", "slumped", "burst"]}
MAX_SQUASH = 0.14
DRIFT_ABOVE = 0.36


def haz_key(key, cfg):
    names, rule, units, anchor, zone, reg, exact = cfg
    got = [n for n in names if have(n)]
    if not got or got[0] != names[0]:
        print("hazards: no drawing yet for", key)
        return None
    imgs = same_canvas([clean_cutout(load_rgba(n)) for n in got])
    if len(got) < len(names):
        print(f"  {key}: missing {[n for n in names if n not in got]} (first state repeated)")
    base_i = 0
    regd = []
    for i, im in enumerate(imgs):
        if i == base_i or not reg or reg == "none":
            regd.append(im)
            continue
        mv, sh, iou = register(imgs[base_i], im, reg)
        print(f"  {key}: {got[i]} registered ({reg}) by {sh}, overlap {iou:.2f}")
        regd.append(mv)
    while len(regd) < len(names):
        regd.append(regd[0].copy())
    imgs, _ = union_crop(regd)
    graded = [grade(i, "prop", zone=zone, name=key) for i in imgs]
    m = body_mask(imgs[base_i], 9 if key not in ("haz.wire", "haz.peg", "haz.marker") else 3)
    bx0, by0, bx1, by1 = mask_bbox(m)
    bw, bh = bx1 - bx0, by1 - by0
    fx = FIX.get(key, {})
    if key == "haz.log":
        rows = m.sum(axis=1)
        trunk = np.nonzero(rows > 0.6 * rows.max())[0]
        by0, by1 = int(trunk.min()), int(trunk.max()) + 1
        bh = by1 - by0
    if rule == "marker":
        sx, sy = exact[0] * PPM / bw, exact[1] * PPM / bh
    elif exact:
        sx = exact[0] * PPM / bw
        sy = exact[1] * PPM / bh
        k = sy / sx
        if abs(k - 1) > MAX_SQUASH:
            print(f"  {key}: drawn {bw / bh:.2f}:1, wanted {exact[0] / exact[1]:.2f}:1; height fitted only to "
                  f"{MAX_SQUASH:.0%} distortion")
            sy = sx * (1 + np.sign(k - 1) * MAX_SQUASH)
    else:
        px = {"w": bw, "h": bh, "max": max(bw, bh)}[rule]
        sx = sy = units * PPM / px
    out = [resize2(g, sx, sy) for g in graded]
    W, H = out[0].size
    bx0, bx1, by0, by1 = bx0 * sx, bx1 * sx, by0 * sy, by1 * sy
    extra = {}
    if key in STATES:
        extra["states"] = STATES[key]
    if anchor == "bottom":
        anc = [((bx0 + bx1) / 2, by1)] * len(out)
    elif anchor == "center":
        anc = [((bx0 + bx1) / 2, (by0 + by1) / 2)] * len(out)
        extra["origin"] = "center"
    elif anchor == "top":
        anc = [((bx0 + bx1) / 2, by0)] * len(out)
        extra["origin"] = "top"
    else:
        anc = None
    if key == "haz.mine" and len(out) == 3:
        m2 = body_mask(out[2], 3)
        b2 = mask_bbox(m2)
        anc[2] = ((b2[0] + b2[2]) / 2, (b2[1] + b2[3]) / 2)
        extra["frameOrigin"] = ["bottom", "bottom", "center"]
        a0 = np.asarray(out[0]).astype(np.float32)
        a1 = np.asarray(out[1]).astype(np.float32)
        red = lambda a: (a[:, :, 0] - 0.5 * (a[:, :, 1] + a[:, :, 2])) * (a[:, :, 3] > 128)
        dif = np.clip(red(a1) - red(a0), 0, None)
        yy, xx = np.unravel_index(np.argmax(ndimage.gaussian_filter(dif, 1.0)), dif.shape)
        extra["dot"] = [u(xx - anc[1][0]), u(anc[1][1] - yy)]
    if key == "haz.log":
        al = solid(out[0], 128, 3)
        ax, ay = anc[0]
        top_rows = tops(al)
        pl = plateaus(al[int(by0 - 0.02 * PPM):], int(0.3 * PPM), tol=3, max_gap=int(0.5 * PPM))
        trunk_top = float(np.median(top_rows[int(bx0 + 0.1 * (bx1 - bx0)):int(bx1 - 0.1 * (bx1 - bx0))]))
        above = al.copy()
        above[int(min(by0 + 0.04 * PPM, trunk_top - 0.03 * PPM)):] = False
        lab, n = ndimage.label(above)
        rings = []
        if n:
            sizes = ndimage.sum(above, lab, range(1, n + 1))
            for i in np.argsort(sizes)[::-1][:2]:
                ys, xs = np.nonzero(lab == i + 1)
                rings.append([u(xs.mean() - ax), u(ay - ys.min() - 0.03 * PPM)])
        rings = sorted(rings)
        extra["rings"] = fx.get("rings", rings)
        mid = al[:, int(bx0 + 0.05 * (bx1 - bx0)):int(bx1 - 0.05 * (bx1 - bx0))].copy()
        mid[:int(by0 - 1)] = False
        t = tops(mid)
        extra["top"] = fx.get("top", u(ay - float(np.median(t[t >= 0]))))
        print(f"  haz.log: trunk top row {trunk_top:.1f}, rings {rings}, top {extra['top']}")
    if key == "haz.peg":
        al = solid(out[0], 128, 0)
        ax, ay = anc[0]
        y0b, y1b = int(by0 + 0.45 * (by1 - by0)), int(by0 + 0.8 * (by1 - by0))
        band = al[y0b:y1b]
        xr = int(np.nonzero(band.any(axis=0))[0].max())
        rows = np.nonzero(al[y0b:y1b, max(0, xr - 2):xr + 1].any(axis=1))[0] + y0b
        extra["wire"] = fx.get("wire", [u(xr - ax), u(ay - rows.mean())])
        print(f"  haz.peg: twine end at {extra['wire']} u")
    if key == "haz.boulder":
        extra["r"] = round(units / 2, 3)
    if key in ("haz.wire",):
        out, sl = three_slice(out, caps=(0.25, 0.7), tile=(0.5, 1.2))
        W, H = out[0].size
        al = np.asarray(out[0])[:, :, 3] > 128
        ground = mask_bbox(al)[3]
        anc = [(0.0, float(ground))] * len(out)
        extra.update(sl or {"slice": [int(0.3 * PPM), int(0.3 * PPM)]})
        extra["mid"] = "tile" if sl else "stretch"
        extra["origin"] = "left"
    if key == "haz.float_mine":
        al = solid(out[0], 128, 0)
        core = ndimage.binary_opening(al, structure=np.ones((int(0.16 * PPM), int(0.16 * PPM))))
        cb = mask_bbox(core)
        cx, cy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
        anc = [(cx, cy)]
        ys, xs = np.nonzero(al)
        low = ys.max()
        ring_x = float(xs[ys >= low - 3].mean())
        extra.update(r=round(units / 2, 3), core=u((cb[2] - cb[0]) / 2), ring=[u(ring_x - cx), u(cy - low)],
                     waterline=fx.get("waterline", -0.08))
    if anchor == "left_water":
        out, sl = three_slice(out, caps=(0.35, 0.9), tile=(0.7, 1.6))
        W, H = out[0].size
        al = solid(out[0], 128, 3)
        bb2 = mask_bbox(body_mask(out[0], 5))
        water = bb2[3] - BOOM_BELOW * PPM
        pl = plateaus(al, int(0.5 * PPM), tol=4, max_gap=int(0.4 * PPM))
        main = max(pl, key=lambda p: p[1] - p[0])
        top = fx.get("top_row", main[2])
        row = al[int(min(H - 1, top + 0.03 * PPM))]
        xs = np.nonzero(row)[0]
        inset = [int(xs.min()), int(W - 1 - xs.max())]
        extra.update(sl or {"slice": [int(0.4 * PPM), int(0.4 * PPM)]})
        extra.update(mid="tile" if sl else "stretch", top=round(float(top), 1), inset=inset,
                     surfaceY=u(water - top), below=u(bb2[3] - water), origin="left_waterline")
        anc = [(float(inset[0]), float(water))] * len(out)
        print(f"  {key}: waterline row {water:.1f}, surface row {top:.1f} ({extra['surfaceY']} u above the water), "
              f"inset {inset}")
    if anchor == "bottom_water":
        al = solid(out[0], 128, 3)
        bb2 = mask_bbox(body_mask(out[0], 7))
        water = min(bb2[1] + GATE_ABOVE * PPM, bb2[3] - 0.25 * PPM)
        cx = (bb2[0] + bb2[2]) / 2
        anc = [(cx, float(water))] * len(out)
        pl = plateaus(al, int(0.5 * PPM), tol=4, max_gap=int(0.5 * PPM))
        pl = [p for p in pl if p[2] < bb2[1] + 0.35 * (bb2[3] - bb2[1])]
        decks = [[u(x0 - cx), u(x1 - cx), u(water - y)] for x0, x1, y in pl]
        decks = fx.get("deck", decks)
        main = max(decks, key=lambda d: d[1] - d[0]) if decks else None
        extra.update(deck=decks, top=fx.get("top", main[2] if main else None), above=u(water - bb2[1]),
                     below=u(bb2[3] - water), origin="waterline")
        bx0, bx1, by0, by1 = bb2[0], bb2[2], bb2[1], bb2[3]
        print(f"  {key}: waterline row {water:.1f} ({extra['above']} u of it above the water, {extra['below']} below), "
              f"decks {decks}")
    if anchor == "left_surface":
        al = solid(out[0], 128, 3)
        pl = plateaus(al, int(0.5 * PPM), tol=4, max_gap=int(0.4 * PPM))
        if key == "haz.drift_log":
            tt = tops(al)
            mid = tt[int(bx0 + 0.2 * (bx1 - bx0)):int(bx1 - 0.2 * (bx1 - bx0))]
            pl = [(bx0, bx1, float(np.median(mid[mid >= 0])))]
        main = max(pl, key=lambda p: p[1] - p[0])
        top = fx.get("top_row", main[2])
        if key == "haz.drift_log":
            out, sl = three_slice(out, caps=(0.3, 0.8), tile=(0.6, 1.4))
            W, H = out[0].size
            al = solid(out[0], 128, 3)
            extra.update(sl or {"slice": [int(0.4 * PPM), int(0.4 * PPM)]})
            extra["mid"] = "tile" if sl else "stretch"
        else:
            extra["slice"] = [int(0.5 * PPM), int(0.5 * PPM)]
            extra["mid"] = "stretch"
        row = al[int(min(H - 1, top + 0.03 * PPM))]
        xs = np.nonzero(row)[0]
        inset = [int(xs.min()), int(W - 1 - xs.max())]
        extra.update(top=round(float(top), 1), inset=inset)
        anc = [(float(inset[0]), float(top))] * len(out)
        if key == "haz.drift_log":
            bot = mask_bbox(body_mask(out[0], 5))[3]
            extra["hang"] = u(bot - top)
            extra["waterline"] = fx.get("waterline", -DRIFT_ABOVE)
            extra["support"] = "float"
        print(f"  {key}: surface row {top:.1f}, plateaus {[(int(a), int(b), round(c, 1)) for a, b, c in pl]}, inset {inset}")
    if anchor in ("left_surface", "left_water"):
        extra["size"] = [u(W - extra["inset"][0] - extra["inset"][1]), u(by1 - extra["top"])]
    else:
        extra["size"] = [u(bx1 - bx0), u(by1 - by0)]
    extra["sprite"] = [u(W), u(H)]
    if key == "haz.marker":
        out, anc = out[::-1], anc[::-1]
    print(f"  {key}: {len(out)} frames {W}x{H}px, body {extra['size']} u, scale {sx:.4f}x{sy:.4f}, anchor "
          f"({anc[0][0]:.1f},{anc[0][1]:.1f})")
    return (key, out, anc, PPM, 0.1, extra)


HINT_UNITS = 0.9


def hint_up(name="hint_up"):
    if not have(name):
        print(f"hazards: no {name} drawing yet")
        return None
    im = clean_cutout(load_rgba(name))
    b = mask_bbox(np.asarray(im)[:, :, 3] > 0)
    cell = im.crop((b[0], b[1], b[2], b[3]))
    small = bleed(resize_rgba(grade(cell, "ui", name=name), 288 / max(cell.size)), 3)
    sq = Image.new("RGBA", (296, 296), (0, 0, 0, 0))
    sq.paste(small, ((296 - small.width) // 2, (296 - small.height) // 2))
    print(f"  ui.{name}: drawn {cell.width}x{cell.height}px -> {small.width}x{small.height} on 296x296")
    return ("ui." + name, [sq], [(148.0, 148.0)], 296 / HINT_UNITS, 0.1,
            {"size": [HINT_UNITS, HINT_UNITS], "origin": "center"})


PICKUP_W = 0.85
ICON_PX = 256
FLAG_H = 2.4
FLAG_FPS = (12, 10)
FLAG_HUE = -8.0
FLAG_STATES = (("prop.checkpoint.down", [0]), ("prop.checkpoint.raise", list(range(1, 9))),
               ("prop.checkpoint.up", [9, 10, 11]))
FLAG_JACKET = ((0.0, (18, 9, 2)), (0.45, (124, 66, 10)), (0.65, (176, 99, 26)), (0.83, (212, 126, 35)),
               (0.97, (253, 158, 42)), (1.0, (255, 168, 58)))
FLAG_SCARF = ((0.0, (16, 4, 2)), (0.45, (109, 24, 15)), (0.65, (171, 47, 34)), (0.83, (212, 66, 48)),
              (0.97, (252, 90, 62)), (1.0, (255, 104, 74)))
FLAG_HEM = 0.065
FLAG_BAND_SIGMA = 18.0
FLAG_GRAIN_SIGMA = 5.0
FLAG_DONOR_DY = (36, -36, 48, -48, 60, -60, 24, -24)


def pickup_arc():
    if not have("pickup_arc"):
        print("hazards: no pickup_arc drawing yet")
        return None
    a = np.asarray(load_rgba("pickup_arc")).copy()
    a[a[:, :, 3] < 16] = 0
    im = clean_cutout(Image.fromarray(a))
    x0, y0, x1, y1 = bbox(np.asarray(im))
    s = PICKUP_W * PPM / (x1 - x0)
    out = resize_rgba(grade(im.crop((x0, y0, x1, y1)), "prop", name="pickup.arc"), s)
    print(f"  pickup.arc: drawn {x1 - x0}x{y1 - y0}px -> {out.width}x{out.height} "
          f"({out.width / PPM:.3f} x {out.height / PPM:.3f} u)")
    return ("pickup.arc", [out], [(out.width / 2, float(out.height))], PPM, 0.1,
            {"size": [round(out.width / PPM, 3), round(out.height / PPM, 3)]})


def icon_arc():
    if not have("icon_arc"):
        print("hazards: no icon_arc drawing yet")
        return None
    im = clean_cutout(load_rgba("icon_arc"))
    x0, y0, x1, y1 = bbox(np.asarray(im), 8)
    cell = im.crop((x0, y0, x1, y1))
    small = bleed(resize_rgba(grade(cell, "ui", name="icon_arc"), ICON_PX / max(cell.size)), 3)
    sq = Image.new("RGBA", (small.width + 8, small.height + 8), (0, 0, 0, 0))
    sq.paste(small, (4, 4))
    d = os.path.join(OUT, "ui")
    os.makedirs(d, exist_ok=True)
    sq.save(os.path.join(d, "icon_arc.webp"), quality=92, alpha_quality=100, method=6, exact=True)
    print(f"  ui.icon_arc: drawn {cell.width}x{cell.height}px -> {sq.width}x{sq.height} (+ public/assets/ui/icon_arc.webp)")
    return ("ui.icon_arc", [sq], [(sq.width / 2, sq.height / 2)], 100, 0.1, {})


def cloth_mask(im, x_min):
    a = np.asarray(im).astype(np.float32) / 255.0
    rgb = a[:, :, :3]
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    d = np.maximum(mx - mn, 1e-6)
    s = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60.0
    h = np.where(h > 180, h - 360, h)
    m = (a[:, :, 3] > 0.5) & (h > -20) & (h < 26) & (s > 0.5)
    m[:, :max(0, int(x_min))] = False
    return ndimage.binary_opening(m, np.ones((11, 11), bool))


def shift_cloth_hue(im, deg, x_min):
    a = np.asarray(im).astype(np.float32) / 255.0
    rgb = a[:, :, :3]
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    d = np.maximum(mx - mn, 1e-6)
    s = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60.0
    hh = np.where(h > 180, h - 360, h)
    w = np.clip((30 - hh) / 8.0, 0, 1) * (hh > -20) * np.clip((s - 0.35) / 0.15, 0, 1)
    w[:, :max(0, int(x_min))] = 0
    h2 = (h + deg * w) % 360
    v = mx
    i = np.floor(h2 / 60).astype(int) % 6
    f = h2 / 60 - np.floor(h2 / 60)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    out = np.zeros_like(rgb)
    for k, (R, G, B) in enumerate(((v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q))):
        m = i == k
        out[:, :, 0][m], out[:, :, 1][m], out[:, :, 2][m] = R[m], G[m], B[m]
    a[:, :, :3] = np.where((w > 0)[:, :, None], out, rgb)
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def _hsv(a):
    rgb = a[..., :3].astype(np.float32) / 255.0
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    d = np.maximum(mx - mn, 1e-6)
    s = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60.0
    return np.where(h > 180, h - 360, h), s, mx


def pennant_region(crop, x_min):
    a = np.asarray(crop)
    h, s, v = _hsv(a)
    al = a[..., 3] > 128
    red = cloth_mask(crop, x_min)
    cream = al & ndimage.binary_dilation(red, iterations=30) & (s < 0.5) & (v > 0.55) & (h > -20) & (h < 50)
    cream[:, :max(0, int(x_min))] = False
    reg = ndimage.binary_fill_holes(ndimage.binary_closing(red | cream, iterations=4) & al)
    reg = ndimage.binary_opening(reg, iterations=2)
    lab, n = ndimage.label(reg)
    keep = np.zeros(n + 1, bool)
    keep[np.unique(lab[red & reg])] = True
    keep[0] = False
    reg = keep[lab]
    cand = al & (s > 0.35) & (h > -25) & (h < 40)
    cand[:, :max(0, int(x_min) + 12)] = False
    reg = ndimage.binary_fill_holes(ndimage.binary_dilation(reg, iterations=60, mask=cand | reg))
    ring = ndimage.binary_dilation(reg, iterations=4) & ~reg & (a[..., 3] > 0) & (v < 0.5) & (s > 0.3)
    ring[:, :max(0, int(x_min))] = False
    return reg, ring, cream & reg


def _ramp(v, stops):
    out = np.zeros(v.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(v, [st[0] for st in stops], [st[1][c] for st in stops])
    return out


def pennant_recolour(g, reg, ring, cream, hem_px, x_min):
    a = np.asarray(g).astype(np.float32)
    R = a[..., 0] / 255.0
    red_, cr_ = (reg & ~cream).astype(np.float32), cream.astype(np.float32)

    def nconv(m):
        return ndimage.gaussian_filter(R * m, FLAG_BAND_SIGMA) / np.maximum(ndimage.gaussian_filter(m, FLAG_BAND_SIGMA), 1e-4)
    wc = ndimage.gaussian_filter(cr_, 2.0) * reg
    Rc = R + wc * (nconv(red_) - nconv(cr_))
    base = ndimage.gaussian_filter(Rc, FLAG_GRAIN_SIGMA)
    det = Rc - base
    inside = ndimage.distance_transform_edt(a[..., 3] > 128)
    donor_ok = reg & ~ndimage.binary_dilation(cream, iterations=3) & (inside > 14)
    donor, got = det.copy(), np.zeros(R.shape, bool)
    for dy in FLAG_DONOR_DY:
        take = np.roll(donor_ok, dy, axis=0) & ~got
        donor[take] = np.roll(det, dy, axis=0)[take]
        got |= take
    shade = base + (1 - wc) * det + wc * np.where(got, donor, det)
    dist = np.where(np.arange(a.shape[1])[None, :] < x_min + 12 + hem_px * 1.5, np.maximum(inside, hem_px + 3), inside)
    wh = np.clip((hem_px + 1.0 - dist) / 2.0, 0, 1)[..., None]
    col = _ramp(shade, FLAG_JACKET) * (1 - wh) + _ramp(shade, FLAG_SCARF) * wh
    a[..., :3] = np.where((reg | ring)[..., None], col, a[..., :3])
    return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))


def pole_foot(a):
    m = a[:, :, 3] > 128
    cnt = m.sum(axis=1)
    ys = np.nonzero(cnt)[0]
    top, y1 = int(ys.min()), int(np.nonzero(cnt >= 4)[0].max()) + 1
    mids = []
    for y in range(int(top + 0.1 * (y1 - top)), int(top + 0.9 * (y1 - top)), 4):
        xs = np.nonzero(m[y])[0]
        if not len(xs):
            continue
        e = xs[0]
        while e + 1 < m.shape[1] and m[y, e + 1]:
            e += 1
        if 25 <= e + 1 - xs[0] <= 60:
            mids.append((xs[0] + e + 1) / 2.0)
    return float(np.median(mids)), float(y1), top


def checkpoint_flag():
    if not have("checkpoint"):
        print("hazards: no checkpoint drawing yet")
        return []
    frames = [clean_frame(f) for f in load_gif("checkpoint")]
    feet = [pole_foot(np.asarray(f)) for f in frames]
    s = FLAG_H * PPM / (feet[0][1] - feet[0][2])
    rel = []
    for f, (fx, fy, _) in zip(frames, feet):
        x0, y0, x1, y1 = bbox(np.asarray(f), 8)
        rel.append((x0 - fx, y0 - fy, x1 - fx, min(y1, fy) - fy))
    bx0, by0 = min(r[0] for r in rel), min(r[1] for r in rel)
    bx1 = max(r[2] for r in rel)
    pole_half = 22
    out, anchors, cloth = [], [], []
    for i, (f, (fx, fy, _)) in enumerate(zip(frames, feet)):
        ix, iy = int(round(fx)), int(round(fy))
        box = (ix + int(np.floor(bx0)), iy + int(np.floor(by0)), ix + int(np.ceil(bx1)), iy)
        crop = f.crop(box)
        x_min = fx - box[0] + pole_half
        ys, xs = np.nonzero(cloth_mask(crop, x_min))
        cloth.append([round(float(xs.mean() - (fx - box[0])) * s / PPM, 3), round(float(fy - box[1] - ys.mean()) * s / PPM, 3)]
                     if len(xs) else None)
        reg, ring, cream = pennant_region(crop, x_min)
        crop = shift_cloth_hue(crop, FLAG_HUE, x_min)
        g = grade(crop, "prop", name="prop.checkpoint")
        g = resize_rgba(pennant_recolour(g, reg, ring, cream, FLAG_HEM * PPM / s, x_min), s)
        ax, ay = (fx - box[0]) * s, float(g.height)
        b = bbox(np.asarray(g), 8)
        g = g.crop((b[0], b[1], b[2], g.height))
        out.append(g)
        anchors.append((ax - b[0], ay - b[1]))
    print(f"  checkpoint: {len(frames)} frames, drawn {feet[0][1] - feet[0][2]:.0f}px tall -> {FLAG_H} u "
          f"(scale {s:.3f}); pole foot per frame (src px) "
          f"{' '.join(f'{fx:.0f},{fy:.0f}' for fx, fy, _ in feet)}")
    items = []
    for key, idx in FLAG_STATES:
        if max(idx) >= len(out):
            print("  checkpoint: the drawing has too few frames for", key)
            continue
        ws = [out[i].width for i in idx]
        top = max(anchors[i][1] for i in idx) / PPM
        extra = {"origin": "bottom", "size": [round(max(ws) / PPM, 3), round(top, 3)],
                 "top": round(max(anchors[i][1] for i in idx) / PPM, 3)}
        if key.endswith("raise"):
            extra.update(fps=FLAG_FPS[0], loop=False, cloth=[cloth[i] for i in idx])
            dur = 1.0 / FLAG_FPS[0]
        elif key.endswith("up"):
            cs = [cloth[i] for i in idx if cloth[i]]
            extra.update(fps=FLAG_FPS[1], loop=True, cloth=[round(float(np.mean([c[0] for c in cs])), 3),
                                                            round(float(np.mean([c[1] for c in cs])), 3)])
            dur = 1.0 / FLAG_FPS[1]
        else:
            extra.update(cloth=cloth[idx[0]])
            dur = 0.1
        items.append((key, [out[i] for i in idx], [anchors[i] for i in idx], PPM, dur, extra))
        print(f"  {key}: {len(idx)} frames, {extra['size'][0]} x {extra['size'][1]} u, cloth {extra['cloth']}")
    return items


def pack_hazards():
    items = [it for it in (haz_key(k, v) for k, v in HAZ.items()) if it]
    for it in (hint_up(), hint_up("hint_duck"), pickup_arc(), icon_arc()):
        if it:
            items.append(it)
    items += checkpoint_flag()
    anims, sheets = {}, {}
    if items:
        sh = Sheet("hazards", 2048)
        for it in items:
            sh.add(*it[:5], it[5])
        sheets["hazards"] = sh.pack(anims)
    json.dump({"sheets": sheets, "anims": anims}, open(os.path.join(DATA, "atlas", "hazards.json"), "w"), indent=1)
    print("hazards", sheets, sorted(anims))


_atlas, _sheets = {}, {}


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def anim(key):
    for g in ("vehicles", "hazards", "hero", "enemies", "ui", "props", "fx2", "l2/vehicles", "l2/hazards",
              "l3/vehicles", "l3/hazards", "l4/hazards"):
        if g not in _atlas:
            p = os.path.join(DATA, "atlas", g + ".json")
            _atlas[g] = json.load(open(p)) if os.path.exists(p) else {"anims": {}}
        if key in _atlas[g]["anims"]:
            return _atlas[g]["anims"][key]
    return None


def frame(key, i, ppu):
    a = anim(key)
    if not a:
        return None
    if a["sheet"] not in _sheets:
        _sheets[a["sheet"]] = Image.open(os.path.join(OUT, "atlas", a["sheet"] + ".webp")).convert("RGBA")
    x, y, w, h, ax, ay = a["frames"][min(i, len(a["frames"]) - 1)]
    im = _sheets[a["sheet"]].crop((x, y, x + w, y + h))
    f = ppu / a["ppm"]
    if abs(f - 1) > 1e-3:
        im = resize_rgba(im, f)
    return im, ax * f, ay * f


def put(c, key, i, ppu, x, y):
    fr = frame(key, i, ppu)
    if fr:
        im, ax, ay = fr
        c.alpha_composite(im, (int(round(x - ax)), int(round(y - ay))))
    return fr


def cross(d, x, y, col=(255, 60, 200, 255), r=5):
    d.line((x - r, y, x + r, y), fill=col, width=2)
    d.line((x, y - r, x, y + r), fill=col, width=2)


def hero_on(c, ppu, x, y):
    return put(c, "hero.idle", 0, ppu, x, y)


def vehicles_preview(ppu=110):
    if not anim("boat.hull") and not anim("jeep.body"):
        return
    W = int(26 * ppu)
    H = int(19.6 * ppu)
    c = Image.new("RGBA", (W, H), (150, 170, 168, 255))
    d = ImageDraw.Draw(c)
    fnt = font(max(14, ppu // 6))
    water_y = int(3.6 * ppu)
    b = anim("boat.hull")
    if b:
        for i, x in enumerate((6.5 * ppu, 19.0 * ppu)):
            put(c, "boat.hull", i, ppu, x, water_y)
            decks = b.get("deck") or []
            for x0, x1, y in decks:
                d.line((x + x0 * ppu, water_y - y * ppu, x + x1 * ppu, water_y - y * ppu), fill=(0, 255, 255, 255),
                       width=2)
            mt = b.get("mount")
            if mt:
                mx, my = x + mt[0] * ppu, water_y - mt[1] * ppu
                if i == 0:
                    put(c, "gunner.idle", 0, ppu, mx, my)
                else:
                    g = anim("gunner.fire")
                    fi = g.get("fire", 1) if g else 1
                    put(c, "gunner.fire", fi, ppu, mx, my)
                    if g:
                        mz = g["muzzle"]
                        cross(d, mx + mz[0] * ppu, my - mz[1] * ppu, (255, 230, 0, 255), 8)
                cross(d, mx, my)
            if decks:
                dk = max(decks, key=lambda q: q[1] - q[0]) if i == 0 else max(decks, key=lambda q: q[2])
                hero_on(c, ppu, x + (dk[0] + 0.35 * (dk[1] - dk[0])) * ppu, water_y - dk[2] * ppu)
            cross(d, x, water_y, (255, 255, 255, 255), 7)
            d.text((x - 2.6 * ppu, 0.15 * ppu), ["boat.hull 0 whole + gunner.idle 0", "boat.hull 1 battered + gunner.fire (fire frame)"][i],
                   fill=(20, 20, 30, 255), font=fnt)
        band = Image.new("RGBA", (W, int(1.2 * ppu)), (40, 110, 130, 200))
        c.alpha_composite(band, (0, water_y))
        d.line((0, water_y, W, water_y), fill=(220, 250, 255, 255), width=2)
    g_y = int(8.6 * ppu)
    d.rectangle((0, g_y, W, g_y + int(0.5 * ppu)), fill=(120, 104, 80, 255))
    d.line((0, g_y, W, g_y), fill=(240, 220, 170, 255), width=2)
    j = anim("jeep.body")
    if j:
        for i, x in enumerate((4.0 * ppu, 11.5 * ppu, 19.0 * ppu)):
            put(c, "jeep.body", i, ppu, x, g_y)
            for wx, wy, wr in j.get("wheels", []):
                put(c, "jeep.wheel", 0, ppu, x + wx * ppu, g_y - wy * ppu)
                d.ellipse((x + (wx - wr) * ppu, g_y - (wy + wr) * ppu, x + (wx + wr) * ppu, g_y - (wy - wr) * ppu),
                          outline=(255, 255, 0, 160), width=1)
            for x0, x1, y in j.get("deck", []):
                d.line((x + x0 * ppu, g_y - y * ppu, x + x1 * ppu, g_y - y * ppu), fill=(0, 255, 255, 255), width=2)
            mt = j.get("mount")
            if mt:
                mx, my = x + mt[0] * ppu, g_y - mt[1] * ppu
                if i == 0:
                    g = anim("gunner.fire")
                    fi = g.get("fire", 1) if g else 1
                    put(c, "gunner.fire", fi, ppu, mx, my)
                    if g:
                        mz = g["muzzle"]
                        cross(d, mx + mz[0] * ppu, my - mz[1] * ppu, (255, 230, 0, 255), 8)
                elif i == 1:
                    put(c, "gun.empty", 0, ppu, mx, my)
                cross(d, mx, my)
            decks = j.get("deck", [])
            if decks and i > 0:
                dk = min(decks, key=lambda q: q[2]) if i == 1 else max(decks, key=lambda q: q[2])
                hero_on(c, ppu, x + (dk[0] + dk[1]) / 2 * ppu, g_y - dk[2] * ppu)
            cross(d, x, g_y, (255, 255, 255, 255), 7)
            d.text((x - 2.0 * ppu, g_y - 3.0 * ppu), ["jeep 0 driver + gunner.fire", "jeep 1 empty + gun.empty",
                                                     "jeep 2 wreck"][i], fill=(20, 20, 30, 255), font=fnt)
        put(c, "rifleman.idle", 0, ppu, 24.2 * ppu, g_y)
    gb = int(12.4 * ppu)
    d.rectangle((0, gb, W, gb + int(0.4 * ppu)), fill=(120, 104, 80, 255))
    d.line((0, gb, W, gb), fill=(240, 220, 170, 255), width=2)
    if b and len(b["frames"]) >= 3:
        x = 6.5 * ppu
        put(c, "boat.hull", 2, ppu, x, gb)
        cross(d, x, gb, (255, 255, 255, 255), 7)
        bd = (b.get("beach") or {}).get("deck")
        if bd:
            x0, y0, x1, y1 = bd
            d.line((x + x0 * ppu, gb - y0 * ppu, x + x1 * ppu, gb - y1 * ppu), fill=(0, 255, 255, 255), width=2)
            t = 0.55
            hero_on(c, ppu, x + (x0 + t * (x1 - x0)) * ppu, gb - (y0 + t * (y1 - y0)) * ppu)
        d.text((x - 2.6 * ppu, gb - 2.9 * ppu), "boat.hull 2 beached (anchor: bottom centre of the heap, on the ground)",
               fill=(20, 20, 30, 255), font=fnt)
        hero_on(c, ppu, x + 4.2 * ppu, gb)
        put(c, "rifleman.idle", 0, ppu, 13.5 * ppu, gb)
    for key, y3, x in (("gunner.idle", 13.6 * ppu, 0.8 * ppu), ("gunner.fire", 16.6 * ppu, 0.8 * ppu),
                       ("gun.empty", 16.6 * ppu, 0.8 * ppu + 8 * 1.45 * ppu)):
        a = anim(key)
        if not a:
            continue
        for i in range(len(a["frames"])):
            fr = put(c, key, i, ppu, x + 0.45 * ppu, y3 + 1.4 * ppu)
            ax_, ay_ = x + 0.45 * ppu, y3 + 1.4 * ppu
            cross(d, ax_, ay_)
            mz = (a.get("muzzleF") or [None] * 8)[i] if a.get("muzzleF") else None
            if mz:
                cross(d, ax_ + mz[0] * ppu, ay_ - mz[1] * ppu, (255, 230, 0, 255), 6)
            hf = a.get("headF") or []
            if i < len(hf):
                hx, hy, hw = hf[i]
                d.line((ax_ + (hx - hw / 2) * ppu, ay_ - hy * ppu, ax_ + (hx + hw / 2) * ppu, ay_ - hy * ppu),
                       fill=(0, 255, 120, 255), width=2)
            if key == "gunner.fire" and i in a.get("fireFrames", []):
                d.text((ax_ - 0.3 * ppu, ay_ + 0.1 * ppu), "kick", fill=(255, 240, 0, 255), font=fnt)
            x += 1.45 * ppu
        d.line((0, y3 + 1.4 * ppu, W, y3 + 1.4 * ppu), fill=(240, 220, 170, 120), width=1)
        if key == "gun.empty":
            d.text((x - 2.9 * ppu, y3 + 1.5 * ppu), "gun.empty: tipped, level", fill=(20, 20, 30, 255), font=fnt)
    c.convert("RGB").save(os.path.join(PREVIEW, "haz_vehicles.png"))
    print("preview haz_vehicles.png", c.size)


OBST = [
    ("haz.spikes", 0, "spikes"), ("haz.spikes", 1, "smashed"), ("haz.peg", 0, "peg set"), ("haz.peg", 1, "sprung"),
    ("haz.mine", 0, "mine"), ("haz.mine", 1, "armed"), ("haz.mine", 2, "dug (centre)"),
    ("haz.sandbags", 0, "sandbags"), ("haz.sandbags", 1, "slumped"), ("haz.sandbags", 2, "burst"),
    ("haz.rubble", 0, "rubble"), ("haz.boulder", 0, "boulder"), ("haz.marker", 0, "marker thin"),
    ("haz.marker", 1, "bold"), ("proj.shell_fall", 0, "shell"),
]


def obstacles_preview(ppu, name, bg=(96, 104, 98, 255), labels=True):
    if not anim("haz.spikes") and not anim("haz.log"):
        return
    W = int(30 * ppu)
    H = int(17.2 * ppu)
    c = Image.new("RGBA", (W, H), bg)
    d = ImageDraw.Draw(c)
    fnt = font(max(11, ppu // 7))
    top_y = int(0.3 * ppu)
    d.rectangle((0, 0, W, top_y), fill=(70, 60, 50, 255))
    g1 = int(4.6 * ppu)
    d.rectangle((0, g1, W, g1 + int(0.35 * ppu)), fill=(120, 104, 80, 255))
    d.line((0, g1, W, g1), fill=(240, 220, 170, 255), width=2)
    x = 2.2 * ppu
    lg = anim("haz.log")
    if lg:
        cx, cy = x, g1 - 1.6 * ppu
        for rx, ry in lg.get("rings", []):
            d.line((cx + rx * ppu, cy - ry * ppu, cx + rx * ppu, top_y), fill=(205, 180, 120, 255), width=max(1, ppu // 50))
        put(c, "haz.log", 0, ppu, cx, cy)
        cross(d, cx, cy)
        if lg.get("top") is not None:
            d.line((cx - 1.6 * ppu, cy - lg["top"] * ppu, cx + 1.6 * ppu, cy - lg["top"] * ppu), fill=(0, 255, 255, 255), width=1)
        hero_on(c, ppu, cx + 2.4 * ppu, g1)
        if labels:
            d.text((cx - 1.5 * ppu, g1 + 4), "log (ropes from rings)", fill=(250, 240, 220, 255), font=fnt)
    x += 4.4 * ppu
    if anim("haz.crack"):
        put(c, "haz.crack", 0, ppu, x, top_y)
        cross(d, x, top_y)
        if labels:
            d.text((x - 1.0 * ppu, top_y + 1.8 * ppu), "crack (top centre)", fill=(250, 240, 220, 255), font=fnt)
    x += 2.8 * ppu
    if anim("haz.chunk"):
        put(c, "haz.chunk", 0, ppu, x, g1 - 2.3 * ppu)
        cross(d, x, g1 - 2.3 * ppu)
        put(c, "rifleman.idle", 0, ppu, x, g1)
        if labels:
            d.text((x - 0.8 * ppu, g1 + 4), "chunk / rifleman", fill=(250, 240, 220, 255), font=fnt)
    x += 1.8 * ppu
    wa = anim("haz.wire")
    if wa:
        im = tile3("haz.wire", 0, 6.0, ppu)
        if im:
            img, ox, oy = im
            c.alpha_composite(img, (int(x - ox), int(g1 - oy)))
            cross(d, x, g1)
            if labels:
                d.text((x, g1 + 4), "wire tiled to 6 u", fill=(250, 240, 220, 255), font=fnt)
        im = tile3("haz.wire", 1, 2.0, ppu)
        if im:
            img, ox, oy = im
            c.alpha_composite(img, (int(x + 6.6 * ppu - ox), int(g1 - oy)))
            if labels:
                d.text((x + 6.6 * ppu, g1 + 4), "flat", fill=(250, 240, 220, 255), font=fnt)
        hero_on(c, ppu, x + 3.0 * ppu, g1)
    g2 = int(9.8 * ppu)
    d.rectangle((0, g2, W, g2 + int(0.6 * ppu)), fill=(120, 104, 80, 255))
    d.line((0, g2, W, g2), fill=(240, 220, 170, 255), width=2)
    x = 1.0 * ppu
    hero_on(c, ppu, x, g2)
    x += 0.9 * ppu
    for key, fi, lab in OBST:
        a = anim(key)
        if not a:
            continue
        sz = a.get("sprite", [1, 1])
        x += sz[0] / 2 * ppu + 0.25 * ppu
        if key == "haz.rubble":
            im = tile3("haz.rubble", 0, None, ppu)
            if im:
                img, ox, oy = im
                c.alpha_composite(img, (int(x - img.width / 2), int(g2 - img.height)))
                yt = g2 - img.height + oy
                d.line((x - img.width / 2 + ox, yt, x + img.width / 2 - (img.width - ox - a["size"][0] * ppu), yt),
                       fill=(0, 255, 255, 255), width=1)
        elif key == "haz.boulder":
            put(c, key, fi, ppu, x, g2 - a["r"] * ppu)
            cross(d, x, g2 - a["r"] * ppu)
        elif key in ("haz.marker",):
            put(c, key, fi, ppu, x, g2)
            cross(d, x, g2)
        elif key == "proj.shell_fall":
            put(c, key, fi, ppu, x, g2 - 1.5 * ppu)
            cross(d, x, g2 - 1.5 * ppu)
        elif key == "haz.mine" and fi == 2:
            fr = frame(key, fi, ppu)
            put(c, key, fi, ppu, x, g2 - fr[0].height / 2)
            cross(d, x, g2 - fr[0].height / 2)
        else:
            put(c, key, fi, ppu, x, g2)
            cross(d, x, g2)
        if labels:
            d.text((x - sz[0] / 2 * ppu, g2 + 4 + (fi % 2) * (fnt.size + 2)), lab, fill=(250, 240, 220, 255), font=fnt)
        x += sz[0] / 2 * ppu + 0.25 * ppu
    put(c, "rifleman.idle", 0, ppu, x + 0.6 * ppu, g2)
    wy = int(15.9 * ppu)
    x = 0.8 * ppu
    labs = []
    lab = lambda xx, t: labs.append((xx, t))
    tops_ = []
    if anim("haz.boom"):
        bm = anim("haz.boom")
        for fi in (0, 1):
            im = tile3("haz.boom", fi, 3.0, ppu)
            if im:
                img, ox, oy = im
                c.alpha_composite(img, (int(x - ox), int(wy - oy)))
                cross(d, x, wy)
                sy = wy - bm["surfaceY"] * ppu
                tops_.append((x, x + 3.0 * ppu, sy))
                if fi == 0:
                    put(c, "rifleman.idle", 0, ppu, x + 0.8 * ppu, sy)
                    put(c, "rifleman.idle", 0, ppu, x + 2.2 * ppu, sy)
                lab(x, ["boom (3 u, surface line)", "smashed"][fi])
            x += 3.9 * ppu
    if anim("haz.gate"):
        ga = anim("haz.gate")
        x += 1.0 * ppu
        for fi in (0, 1):
            put(c, "haz.gate", fi, ppu, x, wy)
            cross(d, x, wy)
            for x0, x1, yy in ga.get("deck", []):
                tops_.append((x + x0 * ppu, x + x1 * ppu, wy - yy * ppu))
                if fi == 0:
                    put(c, "rifleman.idle", 0, ppu, x + (x0 + x1) / 2 * ppu, wy - yy * ppu)
            lab(x - 1.5 * ppu, ["gate (deck line)", "burst"][fi])
            x += 4.0 * ppu
    if anim("haz.float_mine"):
        fm = anim("haz.float_mine")
        x += 0.2 * ppu
        cy = wy - (-fm.get("waterline", 0)) * ppu
        put(c, "haz.float_mine", 0, ppu, x, cy)
        cross(d, x, cy)
        rx, ry = fm["ring"]
        d.line((x + rx * ppu, cy - ry * ppu, x + rx * ppu, H), fill=(90, 80, 70, 255), width=max(1, ppu // 40))
        lab(x - 0.6 * ppu, "float mine")
        x += 1.6 * ppu
    if anim("haz.drift_log"):
        dl = anim("haz.drift_log")
        top = wy + dl.get("waterline", -0.3) * ppu
        im = tile3("haz.drift_log", 0, 3.0, ppu)
        if im:
            img, ox, oy = im
            c.alpha_composite(img, (int(x - ox), int(top - oy)))
            cross(d, x, top)
            tops_.append((x, x + 3.0 * ppu, top))
            hero_on(c, ppu, x + 1.5 * ppu, top)
            lab(x, "drift log (top line)")
    band = Image.new("RGBA", (W, H - wy), (40, 110, 130, 215))
    c.alpha_composite(band, (0, wy))
    d.line((0, wy, W, wy), fill=(220, 250, 255, 255), width=2)
    for x0, x1, yy in tops_:
        d.line((x0, yy, x1, yy), fill=(0, 255, 255, 255), width=1)
    for xx, t in labs if labels else []:
        d.text((xx, wy + 0.75 * ppu), t, fill=(250, 240, 220, 255), font=fnt)
    c.convert("RGB").save(os.path.join(PREVIEW, name))
    print("preview", name, c.size)


def tile3(key, fi, width_units, ppu):
    a = anim(key)
    if not a:
        return None
    fr = frame(key, fi, a["ppm"])
    im = fr[0]
    L, R = a["slice"]
    li, ri = a.get("inset", [0, 0])
    Wd = im.width
    if width_units is None:
        width_units = (Wd - li - ri) / a["ppm"]
    total = width_units * a["ppm"] + li + ri
    mid_w = max(1.0, total - L - R)
    parts = [im.crop((0, 0, L, im.height))]
    mid = im.crop((L, 0, Wd - R, im.height))
    if a.get("mid") == "tile":
        n = max(1, int(round(mid_w / mid.width)))
        each = mid_w / n
        acc = 0.0
        for _ in range(n):
            wpx = int(round(acc + each)) - int(round(acc))
            parts.append(mid.resize((max(1, wpx), im.height), Image.LANCZOS))
            acc += each
    else:
        parts.append(mid.resize((max(1, int(round(mid_w))), im.height), Image.LANCZOS))
    parts.append(im.crop((Wd - R, 0, Wd, im.height)))
    out = Image.new("RGBA", (sum(p.width for p in parts), im.height), (0, 0, 0, 0))
    x = 0
    for p in parts:
        out.paste(p, (x, 0))
        x += p.width
    f = ppu / a["ppm"]
    out = resize_rgba(out, f) if abs(f - 1) > 1e-3 else out
    ax, ay = a["frames"][fi][4], a["frames"][fi][5]
    return out, ax * f, ay * f


def phone_preview():
    obstacles_preview(48, "haz_phone_obstacles.tmp.png", bg=(64, 70, 74, 255), labels=False)
    vehicles_small = None
    p1 = os.path.join(PREVIEW, "haz_phone_obstacles.tmp.png")
    ppu = 48
    W = int(35 * ppu)
    c = Image.new("RGBA", (W, int(4.6 * ppu)), (64, 70, 74, 255))
    d = ImageDraw.Draw(c)
    wy = int(2.6 * ppu)
    x = 3.0 * ppu
    b = anim("boat.hull")
    if b:
        put(c, "boat.hull", 0, ppu, x, wy)
        mt = b.get("mount")
        if mt:
            put(c, "gunner.idle", 0, ppu, x + mt[0] * ppu, wy - mt[1] * ppu)
        dk = max(b["deck"], key=lambda q: q[1] - q[0]) if b.get("deck") else None
        if dk:
            hero_on(c, ppu, x + (dk[0] + 0.3 * (dk[1] - dk[0])) * ppu, wy - dk[2] * ppu)
        band = Image.new("RGBA", (int(6 * ppu), int(1.0 * ppu)), (40, 110, 130, 210))
        c.alpha_composite(band, (int(x - 3 * ppu), wy))
    gy = int(4.2 * ppu)
    j = anim("jeep.body")
    for i, jx in enumerate((10.0, 15.5, 21.0)):
        if not j:
            break
        jx *= ppu
        put(c, "jeep.body", i, ppu, jx, gy)
        for wx, wyy, wr in j.get("wheels", []):
            put(c, "jeep.wheel", 0, ppu, jx + wx * ppu, gy - wyy * ppu)
        mt = j.get("mount")
        if mt and i < 2:
            put(c, "gunner.fire" if i == 0 else "gun.empty", 0, ppu, jx + mt[0] * ppu, gy - mt[1] * ppu)
    put(c, "rifleman.idle", 0, ppu, 25.0 * ppu, gy)
    hero_on(c, ppu, 26.2 * ppu, gy)
    if b and len(b["frames"]) >= 3:
        put(c, "boat.hull", 2, ppu, 31.5 * ppu, gy)
    d.line((0, gy, W, gy), fill=(170, 150, 120, 255), width=1)
    if os.path.exists(p1):
        o = Image.open(p1).convert("RGBA")
        full = Image.new("RGBA", (max(W, o.width), c.height + o.height), (64, 70, 74, 255))
        full.alpha_composite(c, (0, 0))
        full.alpha_composite(o, (0, c.height))
        os.remove(p1)
        c = full
    c.convert("RGB").save(os.path.join(PREVIEW, "haz_phone.png"))
    print("preview haz_phone.png", c.size)


def drift_river_preview():
    dl = anim("haz.drift_log")
    if not dl:
        return
    bgd = json.load(open(os.path.join(DATA, "bg.json")))
    def bg_strip(name, ppu, w_units):
        d = bgd[name]
        im = Image.open(os.path.join(OUT, d["file"])).convert("RGBA")
        src_ppu = d["h"] / d["units"]
        x0 = int(14.0 * src_ppu)
        im = im.crop((x0, 0, x0 + int(w_units * src_ppu), im.height))
        return im.resize((int(w_units * ppu), int(d["units"] * ppu)), Image.LANCZOS)
    rows = []
    for ppu in (48, 56):
        W, above, below = 12.0, 2.4, 1.0
        c = Image.new("RGBA", (int(W * ppu), int((above + below) * ppu)), (58, 72, 70, 255))
        d = ImageDraw.Draw(c)
        wy = int(above * ppu)
        back = bg_strip("river_back", ppu, W)
        c.alpha_composite(back, (0, wy - back.height))
        top_y = wy + dl["waterline"] * ppu
        for x_u, w_u in ((0.6, 3.0), (4.4, 5.0)):
            im = tile3("haz.drift_log", 0, w_u, ppu)
            if im:
                img, ox, oy = im
                c.alpha_composite(img, (int(x_u * ppu - ox), int(top_y - oy)))
        front = bg_strip("river_front", ppu, W)
        c.alpha_composite(front.crop((0, 0, front.width, c.height - wy)), (0, wy))
        hero_on(c, ppu, 2.1 * ppu, top_y)
        put(c, "rifleman.idle", 0, ppu, 7.6 * ppu, top_y)
        for i, key in enumerate(("ui.hint_ride", "ui.hint_up")):
            put(c, key, 0, ppu, (10.4 + i * 1.05) * ppu, 0.7 * ppu)
        d.text((4, 2), f"{ppu} px/u", fill=(250, 240, 220, 255), font=font(12))
        rows.append(c)
    out = Image.new("RGBA", (max(r.width for r in rows), sum(r.height for r in rows) + 6), (30, 30, 30, 255))
    y = 0
    for r in rows:
        out.alpha_composite(r, (0, y))
        y += r.height + 6
    out.convert("RGB").save(os.path.join(PREVIEW, "haz_drift_river.png"))
    print("preview haz_drift_river.png", out.size)


def extra_preview(ppu=48):
    if not anim("prop.checkpoint.up"):
        return
    fnt, sm = font(13), font(11)
    rows = []

    def row(h_units, label):
        c = Image.new("RGBA", (int(30.5 * ppu), int(h_units * ppu)), (64, 70, 74, 255))
        d = ImageDraw.Draw(c)
        d.text((6, 4), label, fill=(250, 240, 220, 255), font=fnt)
        rows.append(c)
        return c, d

    def ground(c, d, gy):
        d.rectangle((0, gy, c.width, c.height), fill=(92, 76, 60, 255))
        d.line((0, gy, c.width, gy), fill=(240, 220, 170, 255), width=1)

    c, d = row(3.4, "pickups, checkpoint flag: down / raise (last frame) / up (frame 1), heroine for scale")
    gy = int(3.0 * ppu)
    ground(c, d, gy)
    x = 1.0
    for key in ("pickup.mg", "pickup.arc", "pickup.launcher"):
        put(c, key, 0, ppu, x * ppu, gy)
        d.text((int((x - 0.4) * ppu), gy + 3), key.split(".")[1], fill=(240, 220, 170, 255), font=sm)
        x += 1.15
    x += 0.6
    hero_on(c, ppu, x * ppu, gy)
    x += 1.4
    for key, i, lab in (("prop.checkpoint.down", 0, "down"), ("prop.checkpoint.raise", 7, "raise 8"),
                        ("prop.checkpoint.up", 0, "up")):
        put(c, key, i, ppu, x * ppu, gy)
        cross(d, x * ppu, gy)
        d.text((int((x - 0.2) * ppu), gy + 3), lab, fill=(240, 220, 170, 255), font=sm)
        x += 2.2
    hero_on(c, ppu, (x - 0.4) * ppu, gy)
    x += 1.2
    d.rectangle((int(x * ppu - 2), int(gy - 2.5 * ppu), int(x * ppu + 2), gy), fill=(53, 38, 42, 255))
    d.rectangle((int(x * ppu), int(gy - 2.45 * ppu - 2), int((x + 0.35) * ppu), int(gy - 2.45 * ppu + 2)),
                fill=(53, 38, 42, 255))
    d.ellipse((int((x + 0.33) * ppu - 7), int(gy - 2.45 * ppu - 2), int((x + 0.33) * ppu + 7),
               int(gy - 2.45 * ppu + 12)), fill=(255, 244, 200, 255))
    d.text((int((x - 0.3) * ppu), gy + 3), "old marker", fill=(240, 220, 170, 255), font=sm)
    c, d = row(3.4, "prop.checkpoint.raise (8 frames, 12 fps), then prop.checkpoint.up (3-frame loop, 10 fps); "
                    "+ = anchor")
    ground(c, d, gy)
    x = 0.8
    for key, n in (("prop.checkpoint.raise", 8), ("prop.checkpoint.up", 3)):
        for i in range(n):
            put(c, key, i, ppu, x * ppu, gy)
            cross(d, x * ppu, gy)
            d.text((int(x * ppu) - 4, gy + 3), f"{'r' if key.endswith('raise') else 'u'}{i}",
                   fill=(240, 220, 170, 255), font=sm)
            x += 2.6 if key.endswith("up") else 2.0
        x += 0.6
    before = os.path.join(SRC, "ref", "fx2_before")
    for tag, jp, sd in (("before", os.path.join(before, "fx2.json"), before),
                        ("after", os.path.join(DATA, "atlas", "fx2.json"), os.path.join(OUT, "atlas"))):
        if not os.path.exists(jp):
            continue
        a = json.load(open(jp))["anims"].get("fx.fire_blast")
        if not a:
            continue
        sheet = Image.open(os.path.join(sd, a["sheet"] + ".webp")).convert("RGBA")
        seen = []
        for r in a["frames"]:
            if r not in seen:
                seen.append(r)
        c, d = row(4.1, f"fx.fire_blast {tag} the ground snap: its 8 drawings (d4-d7 play as steps 7-18)")
        gy2 = int(3.75 * ppu)
        ground(c, d, gy2)
        f = ppu / a["ppm"]
        for i, (x0, y0, w, h, ax, ay) in enumerate(seen):
            im = resize_rgba(sheet.crop((x0, y0, x0 + w, y0 + h)), f)
            cx = (1.9 + i * 3.6) * ppu
            c.alpha_composite(im, (int(round(cx - ax * f)), int(round(gy2 - ay * f))))
            cross(d, cx, gy2)
            d.text((int(cx) - 6, gy2 + 3), f"d{i}", fill=(240, 220, 170, 255), font=sm)
    c, d = row(2.6, "HUD weapon icons (public/assets/ui), 30 px tall as the HUD shows them, and at 2x")
    x = 10
    for hpx in (30, 60):
        for n in ("icon_carbine", "icon_mg", "icon_shotgun", "icon_launcher", "icon_arc"):
            p = os.path.join(OUT, "ui", n + ".webp")
            if not os.path.exists(p):
                continue
            im = Image.open(p).convert("RGBA")
            im = resize_rgba(im, hpx / im.height)
            c.alpha_composite(im, (x, int(1.2 * ppu) - hpx // 2))
            lab = f"{n[5:]} {im.width}px"
            d.text((x, int(1.2 * ppu) + hpx // 2 + 4), lab, fill=(240, 220, 170, 255), font=sm)
            x += max(im.width, int(d.textlength(lab, font=sm))) + 18
        x += 30
    out = Image.new("RGBA", (rows[0].width, sum(r.height for r in rows) + 4 * (len(rows) - 1)), (30, 30, 30, 255))
    y = 0
    for r in rows:
        out.alpha_composite(r, (0, y))
        y += r.height + 4
    out.convert("RGB").save(os.path.join(PREVIEW, "haz_arc_flag_fire.png"))
    print("preview haz_arc_flag_fire.png", out.size)


def previews():
    _atlas.clear()
    _sheets.clear()
    vehicles_preview()
    obstacles_preview(100, "haz_obstacles.png")
    phone_preview()
    drift_river_preview()
    extra_preview()


L2_DATA = os.path.join(DATA, "atlas", "l2")
L2_ATLAS = os.path.join(OUT, "atlas", "l2")
L2_PREVIEW = os.path.join(PREVIEW, "l2")


def l2_paths():
    m = {}
    for fn in ("l2_haz_base", "l2_haz_states"):
        p = os.path.join(ROOT, "tools", "specs", fn + ".json")
        if os.path.exists(p):
            for j in json.load(open(p)):
                m[j["name"]] = os.path.join(ROOT, j["out"])
    return m


L2_PATHS = l2_paths()


def have2(name):
    return name in L2_PATHS and os.path.exists(L2_PATHS[name])


def load2(name):
    return Image.open(L2_PATHS[name]).convert("RGBA") if have2(name) else None


def l2_write(fname, items, sheet, maxw=2048):
    os.makedirs(L2_ATLAS, exist_ok=True)
    os.makedirs(L2_DATA, exist_ok=True)
    anims, sheets = {}, {}
    if items:
        sh = Sheet("l2/" + sheet, maxw)
        for it in items:
            sh.add(*it[:5], it[5])
        sheets["l2/" + sheet] = sh.pack(anims)
    order = [it[0] for it in items]
    anims = {k: anims[k] for k in order if k in anims}
    json.dump({"sheets": sheets, "anims": anims}, open(os.path.join(L2_DATA, fname + ".json"), "w"), indent=1)
    print(f"l2/{fname}", sheets, list(anims))


TRUCKS = [("truck.1", "truck1", 9.5, "2C"), ("truck.2", "truck2", 9.0, "2C"), ("truck.3", "truck3", 9.5, "2C"),
          ("truck.4", "truck4", 9.0, "2C"), ("truck.supply", "truck_supply", 7.0, "2B")]
WHEEL_GAP = 0.03
TRUCK_WHEEL_R = 0.5
CALM_BAND = 0.5


def truck_wells(im, body_bb):
    a = np.asarray(im).astype(np.int32)
    bx0, by0, bx1, by1 = body_bb
    well = (a[:, :, :3].max(axis=2) < 75) & (a[:, :, 1] >= a[:, :, 0] - 2) & (a[:, :, 3] > 200)
    well[:int(by0 + 0.55 * (by1 - by0))] = False
    well = ndimage.binary_opening(well, structure=np.ones((15, 15)))
    lab, n = ndimage.label(well)
    if not n:
        return []
    sizes = ndimage.sum(well, lab, range(1, n + 1))
    out = []
    for i in range(n):
        if sizes[i] < 0.2 * sizes.max():
            continue
        ys, xs = np.nonzero(lab == i + 1)
        out.append((int(xs.min()), int(xs.max()) + 1, int(ys.min())))
    return sorted(out)


def calm(out, ax, ay, deck):
    a = np.asarray(out).astype(np.float32)
    lum = 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]
    op = a[:, :, 3] > 200
    res = []
    for x0, x1, y in deck:
        r0 = int(round(ay - y * PPM)) + 3
        r1 = r0 + int(CALM_BAND * PPM)
        c0, c1 = int(round(ax + x0 * PPM)) + 4, int(round(ax + x1 * PPM)) - 4
        band = lum[r0:r1, c0:c1][op[r0:r1, c0:c1]]
        res.append(round(float(band.std()), 1) if band.size else None)
    return res, round(float(lum[op].std()), 1)


def deck_runs(m, min_len=0.5, max_gap=0.6):
    t = tops(m)
    out = []
    for x0, x1, _ in plateaus(m, min_len=int(min_len * PPM), tol=3, max_gap=int(max_gap * PPM)):
        tt = t[int(x0):int(x1)]
        tt = tt[tt >= 0]
        vals, cnt = np.unique(tt, return_counts=True)
        mode = vals[np.argmax(cnt)]
        near = tt[np.abs(tt - mode) <= 2]
        out.append([x0, x1, float(np.median(near))])
    merged = []
    for r in out:
        if merged:
            p = merged[-1]
            gap = t[int(p[1]):int(r[0])]
            if (abs(p[2] - r[2]) <= 3 and r[0] - p[1] <= max_gap * PPM and (gap >= 0).all()
                    and (gap <= max(p[2], r[2]) + 2).all()):
                p[2] = (p[2] * (p[1] - p[0]) + r[2] * (r[1] - r[0])) / (p[1] - p[0] + r[1] - r[0])
                p[1] = r[1]
                continue
        merged.append(r)
    return [tuple(r) for r in merged]


def l2_truck(key, src, L, zone):
    if not have2(src):
        print("l2 vehicles: no drawing yet for", key)
        return None, None
    im = clean_cutout(load2(src))
    body = body_mask(im, 9)
    bb = mask_bbox(body)
    bx0, by0, bx1, by1 = bb
    s = L * PPM / (bx1 - bx0)
    wells = truck_wells(im, bb)
    gap = WHEEL_GAP * PPM / s
    r = min((x1 - x0) / 2 for x0, x1, _ in wells) - gap
    top = max(t for _, _, t in wells)
    cy = top + gap + r
    ground = cy + r
    pad = 4
    cx0, cy0 = bx0 - pad, by0 - pad
    crop = im.crop((cx0, cy0, bx1 + pad, by1 + pad))
    out = resize_rgba(grade(crop, "prop", zone=zone, name=key), s)
    ax, ay = ((bx0 + bx1) / 2 - cx0) * s, (ground - cy0) * s
    hubs = [((x0 + x1) / 2 - cx0) * s for x0, x1, _ in wells]
    wheels = [[u(h - ax), u(ay - (cy - cy0) * s), u(r * s)] for h in hubs]
    m = solid(out, 128, 3)
    deck = [[u(x0 - ax), u(x1 - ax), u(ay - y)] for x0, x1, y in deck_runs(m) if ay - y > 1.0 * PPM]
    cols = np.nonzero(m.any(axis=0))[0]
    def end(c0, c1):
        rows = np.nonzero(m[:, c0:c1].any(axis=1))[0]
        return float(np.median(rows))
    xf, xr = int(cols.max()), int(cols.min())
    front = [u(xf + 1 - ax), u(ay - end(xf - 6, xf + 1))]
    rear = [u(xr - ax), u(ay - end(xr, xr + 7))]
    extra = {"deck": deck, "wheels": wheels, "front": front, "rear": rear,
             "size": [u(out.width - 2 * pad * s), u(ay - pad * s)], "sprite": [u(out.width), u(out.height)]}
    info = dict(im=im, s=s, crop0=(cx0, cy0), ax=ax, ay=ay, out=out, ground=ground, r=r, bb=bb)
    print(f"  {key}: drawn {bx1 - bx0}x{by1 - by0}px -> {out.width}x{out.height}px ({L} u long, scale {s:.3f}); "
          f"arches {[(x0, x1, t) for x0, x1, t in wells]} -> wheel r {u(r * s)} u; ground row {ground:.0f}")
    return [key, [out], [(ax, ay)], PPM, 0.1, extra], info


def walkway(info, item):
    out, ax, ay = info["out"], info["ax"], info["ay"]
    m = solid(out, 128, 3)
    rail = max(item[5]["deck"], key=lambda d: d[2])
    x0, x1 = int(round(ax + rail[0] * PPM)), int(round(ax + rail[1] * PPM))
    cov = m[:, x0:x1].mean(axis=1)
    k = int(0.12 * PPM)
    yw = next(y for y in range(int(ay - rail[2] * PPM) + 2, m.shape[0] - k) if (cov[y:y + k] > 0.85).all())
    band = m[yw - int(0.2 * PPM):yw - int(0.06 * PPM), x0:x1].any(axis=0)
    lab, n = ndimage.label(band)
    hatches = []
    for i in range(1, n + 1):
        c = x0 + np.nonzero(lab == i)[0]
        if len(c) < 0.25 * PPM:
            continue
        tops_ = []
        for x in range(int(c.min()) + 3, int(c.max()) - 2):
            y = yw
            while y > 0 and m[y - 1, x]:
                y -= 1
            tops_.append(y)
        hatches.append([u((c.min() + c.max()) / 2 - ax), u(ay - float(np.median(tops_)))])
    return [u(x0 - ax), u(x1 - ax), u(ay - yw)], hatches, rail


def l2_canvas(info, item):
    im, s = info["im"], info["s"]
    cx0, cy0 = info["crop0"]
    bx0, by0, bx1, by1 = info["bb"]
    H = by1 - by0
    deck = item[5]["deck"]
    top_run = max(deck, key=lambda d: d[2])
    cab = min((d for d in deck if d[0] >= top_run[1] - 0.05), key=lambda d: d[0])
    xs_split = cx0 + (info["ax"] + (top_run[1] + cab[0]) / 2 * PPM) / s
    a = np.asarray(im).astype(np.float32)
    lum = 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]
    r0, r1 = int(by0 + 0.4 * H), int(by0 + 0.62 * H)
    c0, c1 = int(bx0 + 0.08 * (bx1 - bx0)), int(xs_split - 0.05 * (bx1 - bx0))
    y_cut = r0 + int(np.argmin(lum[r0:r1, c0:c1].mean(axis=1)))
    states = [im]
    for n in ("truck1_half", "truck1_full"):
        o = clean_cutout(load2(n)) if have2(n) else None
        if o is None:
            print("  truck.1.canvas: no drawing yet for", n)
            continue
        A, B = np.asarray(im).copy(), np.asarray(o).copy()
        A[:y_cut] = 0
        B[:y_cut] = 0
        _, sh, iou = register(Image.fromarray(A), Image.fromarray(B), "xcorr")
        moved = Image.new("RGBA", o.size, (0, 0, 0, 0))
        moved.paste(o, sh)
        print(f"  truck.1.canvas: {n} registered by {sh} (overlap below the rail {iou:.2f})")
        states.append(moved)
    xi = int(round(xs_split))
    layers = []
    for st in states:
        ov = np.asarray(st).copy()
        ov[y_cut:] = 0
        ov[:, xi:] = 0
        layers.append(Image.fromarray(ov))
    b = np.asarray(im).copy()
    b[:y_cut, :xi] = 0
    cab_top = int(cy0 + (info["ay"] - cab[2] * PPM) / s)
    b[:cab_top - 2, :xi + int(0.3 * PPM / s)] = 0
    body = Image.fromarray(b)
    zone = "2C"
    def fit(x):
        return resize_rgba(grade(x.crop((cx0, cy0, bx1 + 4, by1 + 4)), "prop", zone=zone, name="truck.1"), s)
    body_out = fit(body)
    bb_ = bbox(np.asarray(body_out), 8)
    body_out = body_out.crop(bb_)
    body_anchor = (info["ax"] - bb_[0], info["ay"] - bb_[1])
    outs, anchors, tops_u, meds = [], [], [], []
    for L_ in layers:
        o = fit(L_)
        bbx = bbox(np.asarray(o), 8)
        mo = solid(o, 128, 3)
        t = tops(mo)
        span = (t >= 0)
        xs_ = np.nonzero(span)[0]
        inner = xs_[(xs_ > xs_.min() + 0.6 * PPM) & (xs_ < xs_.max() - 0.6 * PPM)]
        low_x = int(inner[np.argmax(t[inner])])
        tops_u.append((u(low_x - info["ax"]), u(info["ay"] - t[low_x])))
        meds.append(u(info["ay"] - float(np.median(t[inner]))))
        outs.append(o.crop((bbx[0], bbx[1], bbx[2], bbx[3])))
        anchors.append((info["ax"] - bbx[0], info["ay"] - bbx[1]))
    sag = [round(tops_u[0][1] - t[1], 3) for t in tops_u]
    print(f"  truck.1.canvas: cut at the rail row {y_cut} (source), right of x {xi}; sag per state {sag} u")
    extra = {"states": ["taut", "half", "full"][:len(outs)], "top": meds, "low": [list(t) for t in tops_u],
             "sag": sag, "span": [u(xs_[0] - info["ax"]), u(xs_[-1] + 1 - info["ax"])],
             "size": [u(max(o.width for o in outs)), u(max(o.height for o in outs))]}
    return body_out, body_anchor, ["truck.1.canvas", outs, anchors, PPM, 0.1, extra]


def truck_wheel():
    if not have2("truck_wheel"):
        print("l2 vehicles: no truck_wheel drawing yet")
        return None
    im = clean_cutout(load2("truck_wheel"))
    x0, y0, x1, y1 = mask_bbox(body_mask(im, 5))
    R = ((x1 - x0) + (y1 - y0)) / 4
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    s = TRUCK_WHEEL_R * PPM / R
    pad = int(R * 0.06) + 2
    g = grade(im, "prop", zone="2C", name="truck.wheel")
    g = g.crop((int(cx - R - pad), int(cy - R - pad), int(cx + R + pad), int(cy + R + pad)))
    out = resize_rgba(g, s)
    print(f"  truck.wheel: r {TRUCK_WHEEL_R} u, {out.width}x{out.height}px (drawn {x1 - x0}x{y1 - y0}px)")
    return ["truck.wheel", [out], [(out.width / 2, out.height / 2)], PPM, 0.1,
            {"r": TRUCK_WHEEL_R, "size": [2 * TRUCK_WHEEL_R, 2 * TRUCK_WHEEL_R], "origin": "center"}]


def gun_mount(info, bed):
    out, ax, ay = info["out"], info["ax"], info["ay"]
    m = solid(out, 128, 3)
    y = int(round(ay - bed[2] * PPM))
    xa, xb = int(round(ax + (bed[1] - 0.4) * PPM)), int(round(ax + (bed[1] + 1.0) * PPM))
    best = None
    for h in (0.12, 0.18, 0.24):
        row = m[y - int(h * PPM), xa:xb]
        lab, n = ndimage.label(row)
        for i in range(1, n + 1):
            c = xa + np.nonzero(lab == i)[0]
            w = c.max() - c.min() + 1
            if 4 <= w < 0.3 * PPM and (best is None or abs((c.min() + c.max()) / 2 - xa) < abs(best[0] - xa)):
                best = ((c.min() + c.max()) / 2, w, h)
        if best:
            break
    if not best:
        print("    supply: no pintle post found")
        return None
    print(f"    supply: pintle post at x {best[0]:.0f}px, {best[1]}px wide at {best[2]} u above the bed")
    return [u(best[0] - ax), bed[2]]


def pack_l2_vehicles():
    items = []
    for key, src, L, zone in TRUCKS:
        item, info = l2_truck(key, src, L, zone)
        if not item:
            continue
        ex = item[5]
        canvas = None
        if key == "truck.3":
            walk, hatches, rail = walkway(info, item)
            over = lambda d: min(d[1], walk[1]) - max(d[0], walk[0]) > 0.5 * (d[1] - d[0])
            ex["deck"] = sorted([walk] + [d for d in ex["deck"] if not over(d)])
            ex["hatches"] = hatches
            ex["rail"] = rail[2]
        if key == "truck.supply":
            bed = min((d for d in ex["deck"] if d[1] - d[0] > 2.0), key=lambda d: d[2])
            ex["mount"] = gun_mount(info, bed)
            mx = ex["mount"][0] if ex["mount"] else bed[1]
            ex["crew"] = [round((bed[0] + mx) / 2, 3), bed[2]]
        if key == "truck.1":
            body_out, body_anchor, canvas = l2_canvas(info, item)
            item[1], item[2] = [body_out], [body_anchor]
            ex["canvas"] = "truck.1.canvas"
            ex["bouncer"] = max(ex["deck"], key=lambda d: d[2])
        cr, whole = calm(info["out"], info["ax"], info["ay"], ex["deck"])
        print(f"    deck {ex['deck']}; wheels {ex['wheels']}; front {ex['front']} rear {ex['rear']}; size {ex['size']}"
              f"; calm band std {cr} (whole body {whole})")
        for k in ("hatches", "rail", "mount", "crew"):
            if k in ex:
                print(f"    {k} {ex[k]}")
        items.append(item)
        if canvas:
            items.append(canvas)
    w = truck_wheel()
    if w:
        items.append(w)
    l2_write("vehicles", items, "trucks", maxw=2048)


L2_BARRICADE_W = 3.0
L2_RAMP = (5.0, 1.5)
L2_ROCK_W = 1.2
L2_ROCK_H = 0.7
L2_BOULDER_R = 0.95
L2_RUBBLE_W = (1.1, 0.75, 0.5)
L2_PLANK_W = 1.4
L2_CONVEYOR_DECK = 1.6
L2_BELT_FRAMES = 4
BELT_DEPTH = 0.11
L2_BLOCK = (2.2, 1.45)


def islands(im, grow=6, min_frac=0.05):
    m = solid(im, 40, 0)
    lab, n = ndimage.label(ndimage.binary_dilation(m, iterations=grow))
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    out = []
    for i in range(n):
        if sizes[i] < min_frac * sizes.max():
            continue
        mk = lab == i + 1
        out.append((mask_bbox(mk & m), mk))
    return sorted(out, key=lambda t: t[0][0])


def only(im, mk):
    a = np.asarray(im).copy()
    a[~mk] = 0
    return Image.fromarray(a)


def gr(im, key, zone="2B"):
    return grade(im, "prop", zone=zone, name=key)


def piece(key, im, bb, sx, sy, anchor="bottom", zone="2B", pad=4, extra=None):
    x0, y0, x1, y1 = bb
    crop = gr(im.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad)), key, zone)
    out = resize2(crop, sx, sy)
    w, h = (x1 - x0) * sx, (y1 - y0) * sy
    ax = pad * sx + w / 2
    ay = pad * sy + (h if anchor == "bottom" else h / 2)
    ex = dict(extra or {})
    if anchor == "center":
        ex["origin"] = "center"
    ex.update(size=[u(w), u(h)], sprite=[u(out.width), u(out.height)])
    return [key, [out], [(ax, ay)], PPM, 0.1, ex]


def l2_barricades():
    items = []
    if not have2("barricade"):
        print("l2 hazards: no barricade yet")
        return items
    whole = clean_cutout(load2("barricade"))
    bb = mask_bbox(body_mask(whole, 5))
    s = L2_BARRICADE_W * PPM / (bb[2] - bb[0])
    it = piece("l2.barricade", whole, bb, s, s)
    ax, ay = it[2][0]
    m = solid(it[1][0], 128, 3)
    top = [r for r in deck_runs(m, min_len=0.2) if ay - r[2] > 0.5 * PPM]
    main = max(top, key=lambda r: r[1] - r[0])
    beam = [r for r in top if abs(r[2] - main[2]) <= 0.08 * PPM]
    x0b, x1b = min(r[0] for r in beam), max(r[1] for r in beam)
    yb = sum(r[2] * (r[1] - r[0]) for r in beam) / sum(r[1] - r[0] for r in beam)
    it[5]["deck"] = [[u(x0b - ax), u(x1b - ax), u(ay - yb)]]
    items.append(it)
    print(f"  l2.barricade: {it[5]['size']} u (scale {s:.3f}), top beam {it[5]['deck']}")
    if have2("barricade_broken"):
        br = clean_cutout(load2("barricade_broken"))
        it2 = piece("l2.barricade.broken", br, bb, s, s)
        b2 = bbox(np.asarray(it2[1][0]), 8)
        ax2, ay2 = it2[2][0]
        bbs = mask_bbox(body_mask(br, 5))
        it2[1] = [it2[1][0].crop(b2)]
        it2[2] = [(ax2 - b2[0], ay2 - b2[1])]
        it2[5]["size"] = [u((bbs[2] - bbs[0]) * s), u((bb[3] - bbs[1]) * s)]
        it2[5]["sprite"] = [u(it2[1][0].width), u(it2[1][0].height)]
        items.append(it2)
        print(f"  l2.barricade.broken: {it2[5]['size']} u, same anchor as the whole one")
    if have2("planks"):
        pl = clean_cutout(load2("planks"))
        isl = islands(pl)
        s3 = L2_PLANK_W * PPM / max(b[2] - b[0] for b, _ in isl)
        for (b, mk), nm in zip(isl, "abc"):
            it3 = piece(f"l2.plank.{nm}", only(pl, mk), b, s3, s3, anchor="center")
            items.append(it3)
            print(f"  l2.plank.{nm}: {it3[5]['size']} u")
    return items


def l2_ramp():
    if not have2("ramp"):
        print("l2 hazards: no ramp yet")
        return None
    im = clean_cutout(load2("ramp"))
    bb = mask_bbox(body_mask(im, 5))
    sx = L2_RAMP[0] * PPM / (bb[2] - bb[0])
    sy = L2_RAMP[1] * PPM / (bb[3] - bb[1])
    it = piece("l2.ramp", im, bb, sx, sy, zone="2B")
    out = it[1][0]
    ax, ay = it[2][0]
    m = solid(out, 128, 3)
    t = tops(m)
    xs = np.nonzero(t >= 0)[0]
    x_toe, x_back = int(xs.min()), int(xs.max())
    a0, a1 = int(x_toe + 0.15 * (x_back - x_toe)), int(x_toe + 0.75 * (x_back - x_toe))
    xx = np.arange(a0, a1)
    k, c = np.polyfit(xx, t[a0:a1].astype(float), 1)
    y_top = float(np.median(t[x_back - int(0.25 * PPM):x_back - 4]))
    x_g = (ay - c) / k
    x_t = (y_top - c) / k
    xg = max(x_g, x_toe)
    it[5]["slope"] = [[u(xg - ax), u(ay - (k * xg + c)) if xg > x_g else 0.0], [u(x_t - ax), u(ay - y_top)]]
    it[5]["deck"] = [[u(x_t - ax), u(x_back + 1 - ax), u(ay - y_top)]]
    it[5]["angle"] = round(float(np.degrees(np.arctan(-k))), 1)
    print(f"  l2.ramp: {it[5]['size']} u (scale {sx:.3f} x {sy:.3f}), slope {it[5]['slope']} "
          f"({it[5]['angle']} deg), flat top {it[5]['deck']}")
    return it


def l2_rocks():
    items = []
    if have2("rocks"):
        im = clean_cutout(load2("rocks"))
        isl = islands(im)
        if len(isl) != 3:
            print("  l2 rocks: expected 3 drawings, found", len(isl))
        for (b, mk), key in zip(isl, ("l2.rock.a", "l2.rock.b", "l2.boulder")):
            w, h = b[2] - b[0], b[3] - b[1]
            if key == "l2.boulder":
                sx = sy = 2 * L2_BOULDER_R * PPM / ((w + h) / 2)
                it = piece(key, only(im, mk), b, sx, sy, anchor="center", extra={"r": L2_BOULDER_R})
            else:
                sx = L2_ROCK_W * PPM / w
                sy = min(L2_ROCK_H * PPM / h, 1.2 * sx)
                it = piece(key, only(im, mk), b, sx, sy)
                it[5]["top"] = it[5]["size"][1]
            items.append(it)
            print(f"  {key}: {it[5]['size']} u (scale {sx:.3f} x {sy:.3f})")
    if have2("rubble"):
        im = clean_cutout(load2("rubble"))
        isl = sorted(islands(im), key=lambda t: -(t[0][2] - t[0][0]))
        for (b, mk), nm, W in zip(isl, "abc", L2_RUBBLE_W):
            sx = W * PPM / (b[2] - b[0])
            it = piece(f"l2.rubble.{nm}", only(im, mk), b, sx, sx, anchor="center")
            it[5]["r"] = round((it[5]["size"][0] + it[5]["size"][1]) / 4, 3)
            items.append(it)
            print(f"  l2.rubble.{nm}: {it[5]['size']} u, r {it[5]['r']}")
    return items


def belt_strip(P, rows, xa, period, n, T):
    r0, r1 = rows
    w = int(round(n * period))
    seg = P[r0:r1, xa:xa + w + 8].copy()
    k = 8
    f = (np.arange(k) / k)[None, :, None]
    seg[:, :k] = seg[:, w:w + k] * (1 - f) + seg[:, :k] * f
    seg = seg[:, :w]
    xs = np.linspace(0, w, T, endpoint=False)
    i0 = np.floor(xs).astype(int)
    fr = (xs - i0)[None, :, None]
    return seg[:, i0 % w] * (1 - fr) + seg[:, (i0 + 1) % w] * fr


def l2_conveyor():
    if not have2("conveyor"):
        print("l2 hazards: no conveyor yet")
        return None
    im = clean_cutout(load2("conveyor"))
    m0 = solid(im, 128, 0)
    bb = mask_bbox(body_mask(im, 5))
    t0 = tops(m0)
    xs = np.arange(int(bb[0] + 0.25 * (bb[2] - bb[0])), int(bb[0] + 0.75 * (bb[2] - bb[0])))
    vals, cnt = np.unique(t0[xs], return_counts=True)
    belt_src = int(vals[np.argmax(cnt)])
    ground_src = bb[3]
    s = L2_CONVEYOR_DECK * PPM / (ground_src - belt_src)
    c = m0[belt_src - 14:belt_src - 4].any(axis=0)
    lab, n = ndimage.label(c)
    cx = sorted((np.nonzero(lab == i)[0].min() + np.nonzero(lab == i)[0].max()) / 2 for i in range(1, n + 1))
    d = np.diff(cx)
    period_src = float(np.median(d))
    lab2, n2 = ndimage.label(m0[ground_src - int(0.4 * PPM / s)])
    legs = sorted((np.nonzero(lab2 == i)[0].min() + np.nonzero(lab2 == i)[0].max()) / 2 for i in range(1, n2 + 1))
    leg_src = float(np.median(np.diff(legs)))
    pad = 4
    crop = gr(im.crop((bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad)), "l2.conveyor", "2A")
    out = resize_rgba(crop, s)
    T_u = leg_src * s / PPM
    sl_frames, sl = three_slice([out], caps=(0.75, 1.6), tile=(T_u - 0.06, T_u + 0.06))
    base = sl_frames[0]
    W, H = base.size
    T = sl["tile"]
    belt_row = (belt_src - bb[1] + pad) * s
    ground = (ground_src - bb[1] + pad) * s
    mb = solid(base, 128, 0)
    tb = tops(mb)
    flat = np.nonzero(np.abs(tb - belt_row) <= 1)[0]
    xl, xr = int(flat.min()), int(flat.max())
    n_cleat = max(1, int(round(T / (period_src * s))))
    p = T / n_cleat
    r0 = max(0, int(belt_row - 0.2 * PPM))
    r1 = int(belt_row + BELT_DEPTH * PPM)
    P = premul(base)
    Po = premul(out)
    xa = int(out.width / 2 - n_cleat * period_src * s / 2)
    strip = belt_strip(Po, (r0, r1), xa, period_src * s, n_cleat, T)
    frames = []
    k = 6
    for f in range(L2_BELT_FRAMES):
        Q = P.copy()
        shift = f * p / L2_BELT_FRAMES
        xx = np.arange(xl, xr + 1)
        src = (xx - xl - shift) % T
        i0 = np.floor(src).astype(int)
        fr_ = (src - i0)[None, :, None]
        band = strip[:, i0 % T] * (1 - fr_) + strip[:, (i0 + 1) % T] * fr_
        wgt = np.ones(len(xx))
        wgt[:k] = np.arange(1, k + 1) / (k + 1)
        wgt[-k:] = np.arange(k, 0, -1) / (k + 1)
        wgt = wgt[None, :, None] * np.minimum(1.0, (r1 - np.arange(r0, r1)) / 4.0)[:, None, None]
        Q[r0:r1, xl:xr + 1] = Q[r0:r1, xl:xr + 1] * (1 - wgt) + band * wgt
        frames.append(unpremul(Q))
    mfin = solid(frames[0], 128, 3)
    deck_row = float(belt_row)
    extra = {"slice": sl["slice"], "tile": T, "mid": "tile", "origin": "left", "top": round(deck_row, 1),
             "inset": [int(xl), int(W - 1 - xr)], "deck": [[u(xl), u(xr + 1), u(ground - deck_row)]],
             "deckY": u(ground - deck_row), "tileU": u(T), "loop": u(p), "dir": 1,
             "size": [u(W), u(ground - mask_bbox(mfin)[1])], "sprite": [u(W), u(H)]}
    print(f"  l2.conveyor: scale {s:.4f}; belt {extra['deckY']} u up; drawn cleat period {period_src:.1f}px, legs every "
          f"{leg_src:.0f}px; tile {T}px = {u(T)} u ({n_cleat} cleats, the belt moves {u(p)} u a loop); slices "
          f"{sl['slice']}; deck ends {extra['inset']} px in; shortest {u(W)} u")
    return ["l2.conveyor", frames, [(0.0, float(ground))] * len(frames), PPM, 0.125, extra]


def l2_crane(pre="l2", zone="2A"):
    name = "crane"
    if not have2(name):
        print("l2 hazards: no crane yet")
        return []
    im = clean_cutout(load2(name))
    m = solid(im, 128, 0)
    H = m.shape[0]
    wid = np.array([(np.nonzero(r)[0].max() - np.nonzero(r)[0].min() + 1) if r.any() else 0 for r in m])
    def longest(r):
        lab, n = ndimage.label(r)
        return max((int((lab == i).sum()) for i in range(1, n + 1)), default=0)
    run = np.array([longest(r) for r in m])
    rows = np.nonzero(run > 0.8 * run.max())[0]
    stone_top, stone_bot = int(rows.min()), int(rows.max()) + 1
    cols = np.nonzero(m[stone_top + 20:stone_bot - 20].any(axis=0))[0]
    sx0, sx1 = int(cols.min()), int(cols.max()) + 1
    s = L2_BLOCK[0] * PPM / (sx1 - sx0)
    sy_stone = L2_BLOCK[1] * PPM / (stone_bot - stone_top)
    chain_w = np.median(wid[:60])
    pul_top = int(np.argmax(wid > 1.8 * chain_w))
    chain_cols = np.nonzero(m[:pul_top].any(axis=0))[0]
    cx_chain = (chain_cols.min() + chain_cols.max() + 1) / 2
    mid0, mid1 = int(cx_chain - 40), int(cx_chain + 40)
    hook_bot = next(y for y in range(pul_top + 200, stone_top) if not m[y, mid0:mid1].any())
    ch = m[:pul_top, int(chain_cols.min()):int(chain_cols.max()) + 1].astype(np.float32)
    prof = ch - ch.mean(axis=0)
    best, per = -1, None
    for lag in range(40, pul_top // 2):
        v = float((prof[:-lag] * prof[lag:]).sum() / ((pul_top - lag) * ch.shape[1]))
        if v > best:
            best, per = v, lag
    items = []
    pad = 4
    cb = (int(chain_cols.min()) - pad, pul_top - per, int(chain_cols.max()) + 1 + pad, pul_top)
    tile = resize_rgba(gr(im.crop(cb), f"{pre}.chain", zone), s)
    items.append([f"{pre}.chain", [tile], [((cx_chain - cb[0]) * s, float(tile.height))], PPM, 0.1,
                  {"tile": u(tile.height), "tilePx": tile.height, "size": [u(tile.width), u(tile.height)],
                   "mid": "tile", "dir": "up"}])
    hb = mask_bbox(m[pul_top:hook_bot])
    hk = (hb[0] - pad, pul_top, hb[2] + pad, hook_bot)
    hook = resize_rgba(gr(im.crop(hk), f"{pre}.hook", zone), s)
    hax, hay = (cx_chain - hk[0]) * s, float(hook.height)
    items.append([f"{pre}.hook", [hook], [(hax, hay)], PPM, 0.1,
                  {"eye": [0.0, u(hay)], "size": [u(hook.width - 2 * pad * s), u(hook.height)]}])
    if pre != "l2":
        return items
    up = gr(im.crop((sx0 - pad, hook_bot, sx1 + pad, stone_top)), "l2.block", "2A")
    st = gr(im.crop((sx0 - pad, stone_top, sx1 + pad, stone_bot + pad)), "l2.block", "2A")
    up_s = resize_rgba(up, s)
    st_s = resize2(st, s, sy_stone)
    wB = max(up_s.width, st_s.width)
    blk = Image.new("RGBA", (wB, up_s.height + st_s.height), (0, 0, 0, 0))
    blk.alpha_composite(up_s, (0, 0))
    blk.alpha_composite(st_s, (0, up_s.height))
    stone_h = (stone_bot - stone_top) * sy_stone
    bax = pad * s + (sx1 - sx0) * s / 2
    bay = up_s.height + stone_h / 2
    hang = [u((cx_chain - sx0 + pad) * s - bax), u(bay)]
    mb = solid(blk, 128, 3)
    lugs = []
    band = mb[int(up_s.height - 0.12 * PPM):int(up_s.height - 0.02 * PPM)].any(axis=0)
    lab, n = ndimage.label(band)
    for i in range(1, n + 1):
        c = np.nonzero(lab == i)[0]
        if len(c) > 0.2 * PPM:
            lugs.append([u((c.min() + c.max()) / 2 - bax), u(bay - up_s.height)])
    half_w = (sx1 - sx0) * s / 2
    deck = [[u(-half_w + 0.04 * PPM), u(half_w - 0.04 * PPM), u(stone_h / 2)]]
    items.append(["l2.block", [blk], [(bax, bay)], PPM, 0.1,
                  {"origin": "center", "size": [u(2 * half_w), u(stone_h)], "deck": deck, "top": u(stone_h / 2),
                   "hang": hang, "rings": lugs, "sprite": [u(blk.width), u(blk.height)]}])
    print(f"  crane: stone rows {stone_top}-{stone_bot}, x {sx0}-{sx1} -> {L2_BLOCK} u (scale {s:.4f}, stone "
          f"stretched {sy_stone / s:.2f} up); pulley top row {pul_top}, hook bottom {hook_bot}, chain period {per}px "
          f"-> tile {u(tile.height)} u; hang {hang}, lugs {lugs}, hook {u(hook.height)} u long")
    return items


def pack_l2_hazards():
    items = []
    items += l2_barricades()
    r = l2_ramp()
    if r:
        items.append(r)
    items += l2_rocks()
    c = l2_conveyor()
    if c:
        items.append(c)
    items += l2_crane()
    l2_write("hazards", items, "haz", maxw=2048)


K12_PATH = os.path.join(ROOT, "concept", "12-canyon-convoy-keyframe.png")
K12_SHADOW = (0, 730, 300, 920)
K12_ROAD = (980, 1185, 1880, 1262)
CONVOY = ("truck.1", "truck.2", "truck.3", "truck.4")
GAPS = (1.6, 1.2, 2.2)
DECK_COL = (70, 255, 225, 255)
TRUCK_V = 9.0


def _xfade_tile(p, W, H, ov):
    a = np.asarray(p).astype(np.float32)
    h, w = a.shape[:2]
    ov = max(2, min(ov, h // 3, w // 3))
    acc = np.zeros((H + h, W + 2 * w, 4), np.float32)
    wt = np.zeros((H + h, W + 2 * w, 1), np.float32)
    rx = np.minimum(1, np.minimum(np.arange(w) + 1, w - np.arange(w)) / ov)
    ry = np.minimum(1, np.minimum(np.arange(h) + 1, h - np.arange(h)) / ov)
    m = (ry[:, None] * rx[None, :])[:, :, None]
    for j, y in enumerate(range(0, H + 1, h - ov)):
        sh = (w // 2) * (j % 2)
        for x in range(-sh, W + w, w - ov):
            x0 = x + w
            if y + h > acc.shape[0] or x0 + w > acc.shape[1] or x0 < 0:
                continue
            acc[y:y + h, x0:x0 + w] += a * m
            wt[y:y + h, x0:x0 + w] += m
    out = acc / np.maximum(wt, 1e-3)
    return Image.fromarray(np.clip(out[:H, w:w + W], 0, 255).astype(np.uint8))


def l2_swatch(W, H, road_y):
    k = Image.open(K12_PATH).convert("RGBA")
    p = k.crop(K12_SHADOW)
    p = p.resize((int(p.width * 1.3), int(p.height * 1.3)), Image.LANCZOS)
    c = _xfade_tile(p, W, H, 70)
    road = k.crop(K12_ROAD)
    rh = H - road_y + 6
    road = road.resize((int(road.width * rh / road.height), rh), Image.LANCZOS)
    if road.width < W:
        road = _xfade_tile(road, W, rh, 40)
    c.paste(road.crop((0, 0, W, rh)), (0, road_y - 6))
    return c


def l2_zone_backdrop(W, H, ground, ppu, x_off=0.0):
    bgj = os.path.join(DATA, "l2", "bg.json")
    if not os.path.exists(bgj):
        return l2_swatch(W, H, ground)
    pieces = json.load(open(bgj))
    c = Image.new("RGBA", (W, H), (90, 150, 200, 255))
    for name in ("l2_sky", "l2_far_rim", "l2_wall_shade", "l2_road"):
        pc = pieces.get(name)
        if not pc:
            continue
        im = Image.open(os.path.join(OUT, pc["file"])).convert("RGBA")
        if name == "l2_sky":
            sky = im.resize((W, int(im.height * W / im.width)), Image.LANCZOS)
            c.alpha_composite(sky.crop((0, 0, W, min(H, sky.height))))
            continue
        hpx = pc["units"] * ppu
        sc = hpx / im.height
        im = im.resize((max(1, int(im.width * sc)), max(1, int(hpx))), Image.LANCZOS)
        y_top = int(round(ground - (pc["base"] + pc["units"]) * ppu))
        x = -int((x_off * ppu * pc.get("parallax", 1.0)) % im.width)
        while x < W:
            c.alpha_composite(im, (x, y_top)) if x >= 0 else c.alpha_composite(im.crop((-x, 0, im.width, im.height)),
                                                                                  (0, y_top))
            x += im.width
    return c


def wheel_img(r, ppu, angle):
    fr = frame("truck.wheel", 0, ppu * r / TRUCK_WHEEL_R)
    if not fr:
        return None
    im = fr[0].rotate(-np.degrees(angle), resample=Image.BICUBIC)
    return im


def draw_truck(c, key, x, ground, ppu, angle=0.0, canvas=0, lines=True):
    a = anim(key)
    if not a:
        return
    put(c, key, 0, ppu, x, ground)
    if key == "truck.1" and anim("truck.1.canvas"):
        put(c, "truck.1.canvas", canvas, ppu, x, ground)
    for hx, hy, r in a["wheels"]:
        w = wheel_img(r, ppu, angle * TRUCK_WHEEL_R / r)
        if w:
            c.alpha_composite(w, (int(round(x + hx * ppu - w.width / 2)), int(round(ground - hy * ppu - w.height / 2))))
    if lines:
        d = ImageDraw.Draw(c)
        for x0, x1, y in a["deck"]:
            yy = ground - y * ppu
            d.line((x + x0 * ppu, yy, x + x1 * ppu, yy), fill=DECK_COL, width=2)
            d.line((x + x0 * ppu, yy - 4, x + x0 * ppu, yy + 4), fill=DECK_COL, width=2)
            d.line((x + x1 * ppu, yy - 4, x + x1 * ppu, yy + 4), fill=DECK_COL, width=2)


def convoy_layout():
    out, left = [], 0.0
    for i, k in enumerate(CONVOY):
        L = anim(k)["size"][0]
        out.append((k, left + L / 2))
        left += L + (GAPS[i] if i < len(GAPS) else 0)
    return out, left


def deck_at(key, frac):
    a = anim(key)
    d = max(a["deck"], key=lambda r: r[2]) if key != "truck.2" else max(a["deck"], key=lambda r: r[1] - r[0])
    if key == "truck.3":
        d = max(a["deck"], key=lambda r: r[1] - r[0])
    return d[0] + frac * (d[1] - d[0]), d[2]


def stand(c, key, ppu, x, y, flip=False):
    fr = frame(key, 0, ppu)
    if not fr:
        return
    im, ax, ay = fr
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        ax = im.width - ax
    c.alpha_composite(im, (int(round(x - ax)), int(round(y - ay))))


def convoy_scene(ppu, x0_u, W, H, ground, cast, zone=False):
    c = l2_zone_backdrop(W, H, ground, ppu, x0_u) if zone else l2_swatch(W, H, ground)
    lay, _ = convoy_layout()
    pos = dict(lay)
    for k, cx in lay:
        draw_truck(c, k, (cx - x0_u) * ppu, ground, ppu)
    for who, k, frac, flip in cast:
        dx, dy = deck_at(k, frac)
        stand(c, who, ppu, (pos[k] + dx - x0_u) * ppu, ground - dy * ppu, flip)
    return c


def l2_previews():
    if not anim("truck.1"):
        return
    os.makedirs(L2_PREVIEW, exist_ok=True)
    ppu, W, H = 48, 844, 390
    ground = H - 34
    lay, total = convoy_layout()
    pos = dict(lay)
    enemies = ("rifleman.idle", "grenadier.idle", "shield.idle")
    shots = [("truck.1", "truck.2", 0.62), ("truck.2", "truck.3", 0.55), ("truck.3", "truck.4", 0.6)]
    for i, (ka, kb, frac) in enumerate(shots):
        a, b = anim(ka), anim(kb)
        x0 = pos[ka] - W / ppu / 2 + a["size"][0] / 2 + 0.3
        cast = [("hero.idle", ka, frac, False), (enemies[0], kb, 0.2, True), (enemies[1], kb, 0.55, True),
                (enemies[2], kb, 0.85, True)]
        c = convoy_scene(ppu, x0, W, H, ground, cast)
        c.convert("RGB").save(os.path.join(L2_PREVIEW, f"haz_convoy_{'abc'[i]}_844x390.png"))
        c = convoy_scene(ppu, x0, W, H, ground, cast, zone=True)
        c.convert("RGB").save(os.path.join(L2_PREVIEW, f"haz_convoy_{'abc'[i]}_zoneC_844x390.png"))
    Wf = int((total + 2) * ppu)
    cast = [("hero.idle", k, 0.5, False) for k in CONVOY] + [(enemies[0], "truck.1", 0.15, True),
                                                             (enemies[1], "truck.3", 0.15, True),
                                                             (enemies[2], "truck.4", 0.3, True)]
    c = convoy_scene(ppu, -1.0, Wf, H, ground, cast)
    c.convert("RGB").save(os.path.join(L2_PREVIEW, "haz_convoy_strip.png"))
    c = convoy_scene(96, pos["truck.1"] - 844 / 96 / 2 + 4.0, 1688, 780, 780 - 68,
                     [("hero.idle", "truck.1", 0.62, False), (enemies[0], "truck.2", 0.2, True),
                      (enemies[1], "truck.2", 0.55, True), (enemies[2], "truck.2", 0.85, True)])
    c.convert("RGB").save(os.path.join(L2_PREVIEW, "haz_convoy_a_2x.png"))
    l2_lineup_preview()
    l2_quarry_preview(48, 844, 390, "haz_quarry_844x390.png")
    l2_quarry_preview(96, 1688, 780, "haz_quarry_2x.png")
    l2_truck_gif()
    print("l2 previews ->", L2_PREVIEW)


def l2_lineup_preview(ppu=64):
    items = [("jeep.body", 4.3), ("truck.supply", 7.0), ("l2.barricade", 3.0), ("l2.rock.a", 1.2),
             ("l2.rock.b", 1.2), ("l2.ramp", 5.0), ("l2.boulder", 1.9)]
    gap = 0.9
    total = sum(w for _, w in items) + gap * (len(items) + 1)
    W, H = int(total * ppu), int(5.2 * ppu)
    ground = H - int(0.7 * ppu)
    c = l2_swatch(W, H, ground)
    d = ImageDraw.Draw(c)
    x = gap
    for k, w in items:
        cx = (x + w / 2) * ppu
        if k == "jeep.body":
            put(c, k, 0, ppu, cx, ground)
            for hx, hy, r in anim(k)["wheels"]:
                fr = frame("jeep.wheel", 0, ppu * r / anim("jeep.wheel")["r"])
                if fr:
                    im = fr[0]
                    c.alpha_composite(im, (int(cx + hx * ppu - im.width / 2), int(ground - hy * ppu - im.height / 2)))
        elif k.startswith("truck"):
            draw_truck(c, k, cx, ground, ppu, lines=False)
            m = anim(k).get("mount")
            if m:
                cross(d, cx + m[0] * ppu, ground - m[1] * ppu, (255, 230, 60, 255))
            cr = anim(k).get("crew")
            if cr:
                cross(d, cx + cr[0] * ppu, ground - cr[1] * ppu, (120, 255, 120, 255))
        elif k == "l2.boulder":
            put(c, k, 0, ppu, cx, ground - anim(k)["r"] * ppu)
        else:
            put(c, k, 0, ppu, cx, ground)
            sl = anim(k).get("slope")
            if sl:
                (a0, b0), (a1, b1) = sl
                d.line((cx + a0 * ppu, ground - b0 * ppu, cx + a1 * ppu, ground - b1 * ppu), fill=(255, 230, 60, 255),
                       width=2)
        x += w + gap
    hero_on(c, ppu, int((gap * 3 + 4.3 + 7.0 + 3.0) * ppu + 0.45 * ppu), ground)
    d.line((0, ground, W, ground), fill=(20, 20, 20, 160), width=1)
    c.convert("RGB").save(os.path.join(L2_PREVIEW, "haz_road_lineup.png"))


def conveyor_img(ppu, n, f=0):
    a = anim("l2.conveyor")
    fr = frame("l2.conveyor", f, ppu)
    if not fr:
        return None
    im, ax, ay = fr
    k = ppu / a["ppm"]
    L, R, T = [int(round(v * k)) for v in (a["slice"][0], a["slice"][1], a["tile"])]
    L = min(L, im.width)
    W = L + n * T + R
    o = Image.new("RGBA", (W, im.height))
    o.paste(im.crop((0, 0, L, im.height)), (0, 0))
    for i in range(n):
        o.paste(im.crop((L, 0, L + T, im.height)), (L + i * T, 0))
    o.paste(im.crop((im.width - R, 0, im.width, im.height)), (L + n * T, 0))
    return o, ay, k


def l2_quarry_preview(ppu, W, H, name):
    ground = H - int(0.7 * ppu)
    c = l2_swatch(W, H, ground)
    d = ImageDraw.Draw(c)
    cv = conveyor_img(ppu, 3)
    a = anim("l2.conveyor")
    if cv:
        im, ay, k = cv
        x0 = int(0.6 * ppu)
        c.alpha_composite(im, (x0, int(ground - ay)))
        dy = ground - a["deckY"] * ppu
        d.line((x0 + a["inset"][0] * k, dy, x0 + im.width - a["inset"][1] * k, dy), fill=DECK_COL, width=2)
        hero_on(c, ppu, x0 + im.width * 0.45, dy)
    b = anim("l2.block")
    if b:
        bx = W - 3.0 * ppu
        top_y = b["top"]
        by = ground - (2.4 - 0) * ppu - top_y * ppu + top_y * ppu
        by = ground - (2.4 - top_y) * ppu
        put(c, "l2.block", 0, ppu, bx, by)
        hx, hy = bx + b["hang"][0] * ppu, by - b["hang"][1] * ppu
        put(c, "l2.hook", 0, ppu, hx, hy)
        h = anim("l2.hook")
        ex, ey = hx + h["eye"][0] * ppu, hy - h["eye"][1] * ppu
        t = anim("l2.chain")["tile"] * ppu
        yy = ey
        while yy > -t:
            put(c, "l2.chain", 0, ppu, ex, yy)
            yy -= t
        x0b, x1b, yb = b["deck"][0]
        d.line((bx + x0b * ppu, by - yb * ppu, bx + x1b * ppu, by - yb * ppu), fill=DECK_COL, width=2)
        hero_on(c, ppu, bx - 0.25 * ppu, by - yb * ppu)
    c.convert("RGB").save(os.path.join(L2_PREVIEW, name))


def periodic(im, P, ov=40):
    a = np.asarray(im).astype(np.float32)
    w = (np.arange(ov) / ov)[None, :, None]
    out = a[:, :P].copy()
    out[:, :ov] = a[:, P:P + ov] * (1 - w) + a[:, :ov] * w
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8))


def l2_truck_gif(ppu=64, fps=50):
    a, cv = anim("truck.1"), anim("truck.1.canvas")
    if not a or not cv:
        return
    r = min(w[2] for w in a["wheels"])
    T = 3 * 2 * np.pi * r / TRUCK_V
    n = int(round(T * fps))
    W, H = int(11.5 * ppu), int(6.6 * ppu)
    ground = H - int(0.6 * ppu)
    base = l2_swatch(W, H, ground)
    rh = H - ground + 6
    k = Image.open(K12_PATH).convert("RGBA").crop(K12_ROAD)
    k = k.resize((int(k.width * rh / k.height), rh), Image.LANCZOS)
    P = int(round(TRUCK_V * T * ppu / 2))
    road = periodic(k, P)
    strip = Image.new("RGBA", (W + 2 * P, rh))
    for xx in range(0, strip.width, P):
        strip.paste(road, (xx, 0))
    cx = W / 2
    states = len(cv["frames"])
    hx = cv["low"][min(1, states - 1)][0]
    peak = 2.2
    land = [(0.05, 1), (0.15, 2), (0.21, 1)]
    up = land[-1][0]
    frames = []
    for f in range(n):
        t = f / fps
        c = base.crop((0, 0, W, H))
        off = int(round((TRUCK_V * t * ppu) % P))
        c.paste(strip.crop((off, 0, off + W, rh)), (0, ground - 6))
        st = next((sv for tv, sv in land if t < tv), 0)
        st = min(st, states - 1)
        draw_truck(c, "truck.1", cx, ground, ppu, angle=TRUCK_V * t / TRUCK_WHEEL_R, canvas=st,
                   lines=False)
        if t < up:
            feet = cv["low"][st][1] if st else cv["top"][0]
            key = "hero.crouch" if st == 2 else "hero.idle"
        else:
            s_ = (t - up) / (T - up)
            feet = cv["top"][0] + 4 * peak * s_ * (1 - s_)
            key = "hero.jump"
        put(c, key, 0, ppu, cx + hx * ppu, ground - feet * ppu)
        frames.append(c.convert("RGB"))
    pal = frames[n // 2].quantize(colors=255, method=Image.MEDIANCUT)
    q = [fr.quantize(palette=pal, dither=Image.FLOYDSTEINBERG) for fr in frames]
    q[0].save(os.path.join(L2_PREVIEW, "haz_truck1_ride.gif"), save_all=True, append_images=q[1:],
              duration=int(round(1000 / fps)), loop=0, disposal=1)
    sheet = Image.new("RGB", (W * 3, H * 2))
    for i, f in enumerate((0, 3, 6, 9, n // 3, 2 * n // 3)):
        sheet.paste(frames[f], ((i % 3) * W, (i // 3) * H))
    sheet.save(os.path.join(L2_PREVIEW, "haz_truck1_ride_frames.png"))
    print(f"  truck.1 ride gif: {n} frames at {fps} fps ({T:.3f} s = 3 turns of the r {r} wheels, "
          f"{np.degrees(TRUCK_V / r / fps):.1f} deg a frame)")


L2_WANT = {
    "vehicles": {"truck.1": ["deck", "wheels", "front", "rear", "size", "canvas", "bouncer"],
                 "truck.1.canvas": ["states", "top", "sag", "size"],
                 "truck.2": ["deck", "wheels", "front", "rear", "size"],
                 "truck.3": ["deck", "wheels", "front", "rear", "size", "hatches", "rail"],
                 "truck.4": ["deck", "wheels", "front", "rear", "size"],
                 "truck.supply": ["deck", "wheels", "front", "rear", "size", "mount", "crew"],
                 "truck.wheel": ["r", "size"]},
    "hazards": {"l2.barricade": ["size", "deck"], "l2.barricade.broken": ["size"], "l2.plank.a": ["size"],
                "l2.plank.b": ["size"], "l2.plank.c": ["size"], "l2.ramp": ["size", "slope", "deck"],
                "l2.rock.a": ["size", "top"], "l2.rock.b": ["size", "top"], "l2.boulder": ["r", "size"],
                "l2.rubble.a": ["r", "size"], "l2.rubble.b": ["r", "size"], "l2.rubble.c": ["r", "size"],
                "l2.conveyor": ["slice", "tile", "deck", "deckY", "loop", "inset"], "l2.chain": ["tile"],
                "l2.hook": ["eye", "size"], "l2.block": ["deck", "hang", "size", "rings"]},
}


def l2_check():
    l1 = set()
    for fn in os.listdir(os.path.join(DATA, "atlas")):
        if fn.endswith(".json"):
            l1 |= set(json.load(open(os.path.join(DATA, "atlas", fn))).get("anims", {}))
    bad = []
    for fname, want in L2_WANT.items():
        p = os.path.join(L2_DATA, fname + ".json")
        if not os.path.exists(p):
            bad.append(f"{fname}.json missing")
            continue
        j = json.load(open(p))
        for name, sz in j["sheets"].items():
            f = os.path.join(OUT, "atlas", name + ".webp")
            if not os.path.exists(f) or Image.open(f).size != (sz["w"], sz["h"]):
                bad.append(f"sheet {name} missing or not {sz}")
        for key, fields in want.items():
            a = j["anims"].get(key)
            if not a:
                bad.append(f"{key} missing")
                continue
            sz = j["sheets"][a["sheet"]]
            for x, y, w, h, ax, ay in a["frames"]:
                if x < 0 or y < 0 or x + w > sz["w"] or y + h > sz["h"]:
                    bad.append(f"{key} frame outside its sheet")
            for fld in fields:
                if a.get(fld) in (None, [], ""):
                    bad.append(f"{key} has no {fld}")
        for key in j["anims"]:
            if key in l1:
                bad.append(f"{key} is a level-1 key")
    v = json.load(open(os.path.join(L2_DATA, "vehicles.json")))["anims"] if os.path.exists(
        os.path.join(L2_DATA, "vehicles.json")) else {}
    for k in CONVOY:
        if k in v:
            L = v[k]["size"][0]
            roof = max(d[2] for d in v[k]["deck"])
            if not 8.5 <= L <= 10.0:
                bad.append(f"{k} {L} u long (8.5-10)")
            if not 2.4 <= roof <= 3.05:
                bad.append(f"{k} roof {roof} (2.4-3.0)")
    if "truck.1.canvas" in v and len(v["truck.1.canvas"]["frames"]) != 3:
        bad.append("truck.1.canvas has not 3 states")
    print("l2 check:", "OK" if not bad else bad)
    return not bad


def l2_main(todo):
    if "vehicles" in todo:
        pack_l2_vehicles()
    if "hazards" in todo:
        pack_l2_hazards()
    if "preview" in todo:
        l2_previews()
    l2_check()


L3_DATA = os.path.join(DATA, "atlas", "l3")
L3_ATLAS = os.path.join(OUT, "atlas", "l3")
L3_PREVIEW = os.path.join(PREVIEW, "l3")
K13_PATH = os.path.join(ROOT, "concept", "13-storm-harbour-keyframe.png")
PPU3 = 56
ARC_OUT = (150, 70, 230, 255)
ARC_MID = (70, 235, 255, 255)
ARC_CORE = (245, 255, 255, 255)


def l3_paths():
    m = {}
    for fn in ("l3_haz_base", "l3_haz_states"):
        p = os.path.join(ROOT, "tools", "specs", fn + ".json")
        if os.path.exists(p):
            for j in json.load(open(p)):
                m[j["name"]] = os.path.join(ROOT, j["out"])
    return m


L3_PATHS = l3_paths()


def have3(name):
    return name in L3_PATHS and os.path.exists(L3_PATHS[name])


def load3(name):
    return Image.open(L3_PATHS[name]).convert("RGBA") if have3(name) else None


def l3_write(fname, groups):
    os.makedirs(L3_ATLAS, exist_ok=True)
    os.makedirs(L3_DATA, exist_ok=True)
    anims, sheets, order = {}, {}, []
    for sheet, maxw, items in groups:
        if not items:
            continue
        sh = Sheet("l3/" + sheet, maxw)
        for it in items:
            sh.add(*it[:5], it[5])
            order.append(it[0])
        sheets["l3/" + sheet] = sh.pack(anims)
    anims = {k: anims[k] for k in order if k in anims}
    json.dump({"sheets": sheets, "anims": anims}, open(os.path.join(L3_DATA, fname + ".json"), "w"), indent=1)
    print(f"l3/{fname}", sheets, list(anims))


def gr3(im, key, zone="3A"):
    return grade(im, "prop", zone=zone, name=key)


K13_NIGHT = (820, 690, 1380, 930)


def l3_swatch(W, H):
    k = Image.open(K13_PATH).convert("RGBA").crop(K13_NIGHT)
    k = k.resize((int(k.width * H / k.height), H), Image.LANCZOS)
    if k.width >= W:
        x0 = (k.width - W) // 2
        return k.crop((x0, 0, x0 + W, H))
    return _xfade_tile(k, W, H, 60)


def _ss_draw(W, H, ss, fn):
    big = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    fn(ImageDraw.Draw(big), ss, big)
    return resize_rgba(big, 1.0 / ss) if ss != 1 else big


def jag(rng, p0, p1, rough, depth=5):
    pts = [p0, p1]
    for lv in range(depth):
        out = [pts[0]]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            dx, dy = xb - xa, yb - ya
            L = max(1e-3, np.hypot(dx, dy))
            off = rng.uniform(-1, 1) * rough * L / (2 ** (lv * 0.15)) * 0.5
            mx, my = (xa + xb) / 2 - dy / L * off, (ya + yb) / 2 + dx / L * off
            out += [(mx, my), (xb, yb)]
        pts = out
        rough *= 0.62
    return pts


def draw_bolt(d, pts, w, ss):
    pts = [(x * ss, y * ss) for x, y in pts]
    d.line(pts, fill=ARC_OUT, width=int(round((w + 3.0) * ss)), joint="curve")
    d.line(pts, fill=ARC_MID, width=int(round(w * ss)), joint="curve")
    d.line(pts, fill=ARC_CORE, width=max(1, int(round(w * 0.42 * ss))), joint="curve")


def _glow(im, radius, k=0.55):
    a = np.asarray(im).astype(np.float32)
    from PIL import ImageFilter
    al = Image.fromarray(a[:, :, 3].astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
    g = np.asarray(al).astype(np.float32) * k
    out = np.zeros_like(a)
    out[..., 0], out[..., 1], out[..., 2] = ARC_MID[0], ARC_MID[1], ARC_MID[2]
    out[..., 3] = g
    base = Image.fromarray(out.astype(np.uint8))
    base.alpha_composite(im)
    return base


def arc_frames(T, H, n=6, seed=3, base=None, x_wrap=True, extent=None, count=3):
    rng = np.random.default_rng(seed)
    y0 = H - 4 if base is None else base
    frames = []
    for f in range(n):
        def fn(d, ss, big, f=f):
            for k in range(count):
                if x_wrap:
                    a = rng.uniform(0, T)
                    b = a + rng.uniform(0.35, 0.7) * T
                else:
                    a, b = extent
                    L = b - a
                    a, b = a + rng.uniform(0, 0.3) * L, b - rng.uniform(0, 0.3) * L
                lift = rng.uniform(0.25, 0.6) * (y0 - 6)
                m1 = a + rng.uniform(0.2, 0.4) * (b - a)
                m2 = a + rng.uniform(0.6, 0.8) * (b - a)
                l2 = lift * rng.uniform(0.3, 0.9)
                pts = (jag(rng, (a, y0), (m1, y0 - lift), 1.1, 6) + jag(rng, (m1, y0 - lift), (m2, y0 - l2), 1.1, 6)[1:]
                       + jag(rng, (m2, y0 - l2), (b, y0), 1.1, 6)[1:])
                pts = [(x, min(y0, max(4, y))) for x, y in pts]
                w = rng.uniform(4.0, 6.0)
                shifts = (-T, 0, T) if x_wrap else (0,)
                for sh in shifts:
                    draw_bolt(d, [(x + sh, y) for x, y in pts], w, ss)
                for _ in range(2):
                    sx = rng.uniform(a, b)
                    ln = rng.uniform(8, 16)
                    ang = rng.uniform(-2.7, -0.45)
                    for sh in shifts:
                        x = sx + sh
                        d.line([(x * ss, y0 * ss), ((x + ln * np.cos(ang)) * ss, (y0 + ln * np.sin(ang)) * ss)],
                               fill=ARC_CORE, width=int(2.2 * ss))
        im = _ss_draw(T, H, 3, fn)
        frames.append(_glow(im, 5))
    return frames


def prop_disc(H, W, n=4, seed=5):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cy, cx = (H - 1) / 2, (W - 1) / 2
    ry, rx = H / 2 - 1, W / 2 - 1
    r = np.sqrt(((yy - cy) / ry) ** 2 + ((xx - cx) / rx) ** 2)
    inside = np.clip((1.0 - r) * min(ry, rx) / 1.5, 0, 1)
    t = (yy - cy) / ry
    frames = []
    phase0 = rng.uniform(0, 2 * np.pi, 6)
    for f in range(n):
        ph = 2 * np.pi * f / n
        streak = np.zeros_like(t)
        for k, p0 in enumerate(phase0):
            streak += 0.5 + 0.5 * np.cos((t * (3 + k)) * np.pi + p0 + ph * (1 + (k % 3)))
        streak = streak / len(phase0)
        tip = np.exp(-((r - 0.86) / 0.06) ** 2)
        a = (0.22 + 0.26 * streak + 0.45 * tip) * inside
        a *= 0.55 + 0.45 * np.abs(t) ** 0.5
        col = np.zeros((H, W, 4), np.float32)
        col[..., 0] = 196 + 40 * tip
        col[..., 1] = 190 + 34 * tip
        col[..., 2] = 176 + 20 * tip
        col[..., 3] = np.clip(a, 0, 1) * 255
        frames.append(Image.fromarray(col.astype(np.uint8)))
    return frames


def prop_still(H, W):
    def fn(d, ss, big):
        cx = W / 2
        for sgn in (-1, 1):
            pts = []
            for t in np.linspace(0.04, 1.0, 40):
                y = H / 2 + sgn * t * (H / 2 - 2)
                w = W * (0.30 + 0.22 * np.sin(np.pi * min(1.0, t * 1.15)) - 0.12 * t)
                pts.append((cx - w / 2, y, cx + w / 2))
            left = [(x0 * ss, y * ss) for x0, y, x1 in pts]
            right = [(x1 * ss, y * ss) for x0, y, x1 in pts][::-1]
            d.polygon(left + right, fill=(54, 58, 62, 255), outline=(24, 22, 30, 255))
            for x0, y, x1 in pts[2:-6]:
                d.line([((x0 + 0.5) * ss, y * ss), ((x0 + 0.5) * ss, (y + 1) * ss)], fill=(150, 156, 160, 255),
                       width=int(1.2 * ss))
            for x0, y, x1 in pts[-7:]:
                d.line([(x0 * ss, y * ss), (x1 * ss, y * ss)], fill=(222, 212, 186, 255), width=int(1.6 * ss))
        r = W * 0.5
        d.ellipse([(cx - r) * ss, (H / 2 - r) * ss, (cx + r) * ss, (H / 2 + r) * ss], fill=(70, 72, 76, 255),
                  outline=(24, 22, 30, 255), width=int(1.5 * ss))
    return _ss_draw(W, H, 4, fn)


def bubble_frames(W, H, n=8, seed=11):
    rng = np.random.default_rng(seed)
    bub = [(rng.uniform(0.12, 0.88) * W, rng.uniform(0.06, 0.13) * PPM, rng.integers(0, n), rng.uniform(0.6, 1.0))
           for _ in range(11)]
    frames = []
    for f in range(n):
        def fn(d, ss, big, f=f):
            for x, rmax, born, sc in bub:
                age = (f - born) % n
                y = H - 3
                if age < 5:
                    r = rmax * sc * (0.45 + 0.13 * age)
                    cy = y - r * 0.6
                    box = [(x - r) * ss, (cy - r) * ss, (x + r) * ss, (cy + r) * ss]
                    d.ellipse(box, fill=(120, 190, 200, 80), outline=(225, 245, 245, 240), width=int(3.0 * ss))
                    hr = max(1.0, r * 0.28)
                    d.ellipse([(x - r * 0.4 - hr) * ss, (cy - r * 0.45 - hr) * ss, (x - r * 0.4 + hr) * ss,
                               (cy - r * 0.45 + hr) * ss], fill=(255, 255, 255, 240))
                elif age == 5:
                    r = rmax * sc * 1.25
                    d.ellipse([(x - r * 1.3) * ss, (y - r * 0.45) * ss, (x + r * 1.3) * ss, (y + r * 0.2) * ss],
                              outline=(210, 240, 240, 210), width=int(2.6 * ss))
                    for k in range(4):
                        a = -np.pi * (0.15 + 0.7 * k / 3)
                        d.ellipse([(x + np.cos(a) * r * 1.6 - 2.5) * ss, (y - r * 0.4 + np.sin(a) * r * 1.2 - 2.5) * ss,
                                   (x + np.cos(a) * r * 1.6 + 2.5) * ss, (y - r * 0.4 + np.sin(a) * r * 1.2 + 2.5) * ss],
                                  fill=(230, 250, 250, 220))
                elif age == 6:
                    r = rmax * sc * 1.8
                    d.ellipse([(x - r * 1.3) * ss, (y - r * 0.4) * ss, (x + r * 1.3) * ss, (y + r * 0.15) * ss],
                              outline=(200, 235, 235, 120), width=int(2.2 * ss))
            for k in range(10):
                x = (k * 0.097 * W + f * 1.7) % W
                d.ellipse([(x - 3) * ss, (H - 6) * ss, (x + 3) * ss, (H - 2) * ss], fill=(220, 240, 240, 150))
        frames.append(_ss_draw(W, H, 3, fn))
    return frames


def rot_rgba(im, deg, expand=True):
    return im.convert("RGBa").rotate(deg, resample=Image.BICUBIC, expand=expand).convert("RGBA")


def depunch(im, boxes, dark=0.45, max_run=48, grow=2):
    a = np.asarray(im).astype(np.float32).copy()
    for x0, y0, x1, y1 in boxes:
        sub = a[y0:y1, x0:x1]
        lum = sub[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
        sol = sub[..., 3] > 200
        if not sol.any():
            continue
        ref = float(np.percentile(lum[sol], 60))
        hole = sol & (lum < dark * ref)
        hole = ndimage.binary_dilation(hole, iterations=grow) & sol
        for r in range(hole.shape[0]):
            row = hole[r]
            x = 0
            W = len(row)
            while x < W:
                if not row[x]:
                    x += 1
                    continue
                s = x
                while x < W and row[x]:
                    x += 1
                e = x
                if s >= 2 and e <= W - 2 and e - s <= max_run and sol[r, s - 2] and sol[r, e + 1 if e + 1 < W else e]:
                    L = sub[r, s - 2:s].mean(axis=0)
                    R = sub[r, e:e + 2].mean(axis=0)
                    t = (np.arange(s, e) - s + 1) / (e - s + 1)
                    sub[r, s:e] = L[None, :] * (1 - t[:, None]) + R[None, :] * t[:, None]
        a[y0:y1, x0:x1] = sub
    return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))


def red_mask(im):
    a = np.asarray(im).astype(np.float32) / 255.0
    mx = a[..., :3].max(-1)
    mn = a[..., :3].min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    return (a[..., 3] > 0.5) & (a[..., 0] >= mx - 1e-6) & (sat > 0.45) & (a[..., 1] < 0.62 * a[..., 0]) & (mx > 0.25)


def largest(m, open_px=5):
    m = ndimage.binary_opening(m, structure=np.ones((open_px, open_px)))
    lab, n = ndimage.label(m)
    if n == 0:
        return m
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    return lab == 1 + int(np.argmax(sizes))


def nose(im):
    m = solid(im, 128)
    cow = largest(red_mask(im))
    cx0, cy0, cx1, cy1 = mask_bbox(cow)
    mid, half = (cy0 + cy1) / 2, (cy1 - cy0) / 4
    r0, r1 = int(mid - half), int(mid + half)
    right = np.array([np.nonzero(m[y])[0].max() if m[y].any() else -1 for y in range(r0, r1)])
    tip = int(right.max())
    rows = np.nonzero(right >= tip - 25)[0] + r0
    cols = np.nonzero(m.any(axis=0))[0]
    return tip, float(rows.mean()), int(cols.min()), (cx0, cy0, cx1, cy1)


def cut_cols(im, n, x_lo, x_hi, k=8, at=None):
    P = premul(im)
    W = P.shape[1]
    F = P.reshape(P.shape[0], W, 4).transpose(1, 0, 2).reshape(W, -1)
    best = None
    for a in ([at] if at is not None else range(max(k, x_lo), min(x_hi, W - n - k))):
        b = a + n
        c = float(((F[a - k:a + k] - F[b - k:b + k]) ** 2).sum())
        if best is None or c < best[0]:
            best = (c, a)
    a = best[1]
    b = a + n
    w = ((np.arange(2 * k) + 0.5) / (2 * k))[None, :, None]
    mid = P[:, a - k:a + k] * (1 - w) + P[:, b - k:b + k] * w
    out = np.concatenate([P[:, :a - k], mid, P[:, b + k:]], axis=1)
    return unpremul(out), a


def period(im, lo, hi):
    a = np.asarray(im).astype(np.float64)
    prof = ((a[..., :3] @ np.array([0.299, 0.587, 0.114])) * a[..., 3] / 255.0).mean(axis=0)
    prof = prof - prof.mean()
    best = None
    for lag in range(lo, hi + 1):
        v = float((prof[:-lag] * prof[lag:]).sum() / (len(prof) - lag))
        if best is None or v > best[0]:
            best = (v, lag)
    return best[1]


def hue_shift(im, src_hues, dst_hue, sat_k=1.0, val_k=1.0, min_sat=0.3):
    a = np.asarray(im).astype(np.float32) / 255.0
    rgb = a[..., :3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = mx - mn
    s = np.where(mx > 1e-4, d / np.maximum(mx, 1e-4), 0)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.zeros_like(mx)
    nz = d > 1e-5
    rm = nz & (mx == r)
    gm = nz & (mx == g) & ~rm
    bm = nz & ~rm & ~gm
    h[rm] = ((g - b)[rm] / d[rm]) % 6
    h[gm] = (b - r)[gm] / d[gm] + 2
    h[bm] = (r - g)[bm] / d[bm] + 4
    h = h * 60.0
    lo, hi = src_hues
    span = (hi - lo) % 360
    off = (h - lo) % 360
    inside = np.minimum(np.clip(off / 8.0, 0, 1), np.clip((span - off) / 8.0, 0, 1))
    inside = np.where(off <= span, inside, 0)
    wgt = inside * np.clip((s - min_sat) / 0.1, 0, 1)
    h2 = np.full_like(h, dst_hue)
    s2 = np.clip(s * sat_k, 0, 1)
    v2 = np.clip(mx * val_k, 0, 1)
    hh = (h2 / 60.0) % 6
    i = np.floor(hh).astype(int)
    f = hh - i
    p, q, t = v2 * (1 - s2), v2 * (1 - s2 * f), v2 * (1 - s2 * (1 - f))
    sel = [(v2, t, p), (q, v2, p), (p, v2, t), (p, q, v2), (t, p, v2), (v2, p, q)]
    out = np.zeros_like(rgb)
    for k_, (R, G, B) in enumerate(sel):
        mk = i == k_
        out[..., 0][mk], out[..., 1][mk], out[..., 2][mk] = R[mk], G[mk], B[mk]
    rgb2 = rgb * (1 - wgt[..., None]) + out * wgt[..., None]
    a[..., :3] = rgb2
    return Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8))


def top_runs(m, ppm_s, min_u=0.3, tol=3, gap_u=0.4):
    return plateaus(m, min_len=int(min_u * ppm_s), tol=tol, max_gap=int(gap_u * ppm_s))


PLANE_L = 6.4
PLANE_PROP = (1.6, 0.34)
ROLL_MAX_H = 4.0
ROLL_FPS_DUR = 0.075
GUN_JACKETS = {
    "plane": [(2352, 262, 2577, 310), (2515, 351, 2722, 397)],
    "plane_hurt": [(2352, 262, 2577, 310), (2515, 351, 2722, 397)],
    "plane_skid": [(2430, 562, 2660, 635), (2595, 670, 2800, 735)],
    "plane_roll45": [(1625, 470, 1800, 515), (1770, 552, 1915, 597)],
    "plane_roll315": [(1640, 590, 1802, 622), (1757, 632, 1902, 665)],
    "plane_roll90": [(1622, 920, 1825, 962), (1622, 1065, 1825, 1110)],
}
PLANE_SEAT = (1470, 490)
PLANE_BAY = (1630, 952)
PLANE_EXHAUST = (2385, 622)
PLANE_PIT = (1330, 380, 1700, 500)
PLANE_SCREEN = (1660, 280, 1870, 520)
SKID_SEAT = (1510, 662)
SKID_RIM = (1510, 580)
L3_PLANE_ZONE = "3B"


def plane_points(im, m, s, cx, cy):
    tip, hub_y, tail, cow = nose(im)
    right = np.array([np.nonzero(r)[0].max() if r.any() else -1 for r in m])
    rows = [y for y in range(int(hub_y - (cow[3] - cow[1]) * 0.3)) if right[y] > cow[2] + 10]
    runs, cur = [], []
    for y in rows:
        if cur and y != cur[-1] + 1:
            runs.append(cur)
            cur = []
        cur.append(y)
    if cur:
        runs.append(cur)
    runs = [r for r in runs if len(r) >= 8]
    guns = []
    for r in runs[:2]:
        xs = right[r]
        mx = int(xs.max())
        ys = [y for y in r if right[y] >= mx - 3]
        guns.append((mx, float(np.mean(ys))))
    mf = m.copy()
    mf[:PLANE_BAY[1] + 8] = False
    t = tops(mf)
    vals = t[(t >= PLANE_BAY[1] + 12) & (t <= PLANE_BAY[1] + 90)].astype(int)
    fy = int(np.bincount(vals).argmax())
    xs = np.nonzero(np.abs(t - fy) <= 6)[0]
    fl = (int(xs.min()), int(xs.max()) + 1, float(fy))
    bot = mask_bbox(m)[3]
    water = bot - (bot - fl[2]) / 3.0
    U = lambda x, y: [u((x - cx) * s), u((cy - y) * s)]
    pts = {"gunA": U(*guns[0]), "gunB": U(*guns[1]) if len(guns) > 1 else U(*guns[0]),
           "prop": U(tip - 45, hub_y), "seat": U(*PLANE_SEAT), "bay": U(*PLANE_BAY), "exhaust": U(*PLANE_EXHAUST),
           "door": U(PLANE_SEAT[0], fl[2]), "deck": [[u((fl[0] - cx) * s), u((fl[1] - cx) * s), u((cy - fl[2]) * s)]],
           "waterline": u((cy - water) * s)}
    print(f"  plane: hub tip {tip} at row {hub_y:.0f}, tail {tail}, guns {guns}, float run {fl}, waterline row "
          f"{water:.0f}")
    return pts, (tip, hub_y, tail)


def canopy_mask(im):
    a = np.asarray(im).astype(np.float32)
    m = a[..., 3] > 128
    x0, y0, x1, y1 = PLANE_PIT
    lum = a[y0:y1, x0:x1, :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    dark = largest((lum < 62) & m[y0:y1, x0:x1], 3)
    ys, xs = np.nonzero(dark)
    xl, xr = int(xs.min()) + x0, int(xs.max()) + x0
    cut = np.full(m.shape[1], 10 ** 6)
    top = int(ys.min()) + y0 - 14
    cut[xl:xr + 1] = top
    for x in range(xl, xr + 1):
        col = np.nonzero(dark[:, x - x0])[0]
        if len(col):
            cut[x] = int(col.max()) + y0 + 1
    cut[xl - 110:xl] = top
    cut[xr + 1:PLANE_SCREEN[2]] = top
    sx0, sy0, sx1, sy1 = PLANE_SCREEN
    cut[sx0:sx1] = np.minimum(cut[sx0:sx1], sy0)
    rows = np.arange(m.shape[0])[:, None]
    keep = m & (rows >= cut[None, :]) & (rows < max(PLANE_SEAT[1], int(ys.max()) + y0) + int(0.6 * PPM / 0.36))
    keep[:, :xl - 110] = False
    keep[:, sx1:] = False
    print(f"  plane.canopy: opening x {xl}-{xr}, rows {int(ys.min()) + y0}-{int(ys.max()) + y0}")
    return keep


def roll_frame(im, flip, s, body_hub, body_len, cx, cy):
    tip, hub_y, tail, _ = nose(im)
    k = body_len / (tip - tail)
    sc = s * k
    m = solid(im, 40)
    x0, y0, x1, y1 = mask_bbox(m)
    pad = 4
    crop = im.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad))
    crop = gr3(crop, "plane.roll", L3_PLANE_ZONE)
    out = resize_rgba(crop, sc)
    hx, hy = (tip - x0 + pad) * sc, (hub_y - y0 + pad) * sc
    if flip:
        out = out.transpose(Image.FLIP_TOP_BOTTOM)
        hy = out.height - hy
    if out.height > ROLL_MAX_H * PPM:
        sy = ROLL_MAX_H * PPM / out.height
        out = resize2(out, 1.0, sy)
        hy *= sy
    bhx, bhy = (body_hub[0] - cx) * s, (body_hub[1] - cy) * s
    return out, (hx - bhx, hy - bhy)


def l3_plane():
    items = []
    if not have3("plane"):
        print("l3 vehicles: no plane yet")
        return items
    body = depunch(clean_cutout(load3("plane")), GUN_JACKETS["plane"])
    m = solid(body, 128)
    bx0, by0, bx1, by1 = mask_bbox(m)
    s = PLANE_L * PPM / (bx1 - bx0)
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
    pad = 6
    box = (bx0 - pad, by0 - pad, bx1 + pad, by1 + pad)
    anc = ((cx - box[0]) * s, (cy - box[1]) * s)
    pts, (tip, hub_y, tail) = plane_points(body, m, s, cx, cy)
    g_body = gr3(body.crop(box), "plane.body", L3_PLANE_ZONE)
    out = resize_rgba(g_body, s)
    size = [u((bx1 - bx0) * s), u((by1 - by0) * s)]
    ex = dict(origin="center", size=size, sprite=[u(out.width), u(out.height)], **pts)
    items.append(["plane.body", [out], [anc], PPM, 0.1, ex])
    km = Image.fromarray((canopy_mask(body).astype(np.uint8) * 255)).crop(box)
    km = km.resize(out.size, Image.BILINEAR)
    ca = np.asarray(out).copy()
    ca[..., 3] = (ca[..., 3].astype(np.float32) * np.asarray(km).astype(np.float32) / 255.0).astype(np.uint8)
    can = Image.fromarray(ca)
    cb = bbox(np.asarray(can), 8)
    can = can.crop((cb[0] - 2, cb[1] - 2, cb[2] + 2, cb[3] + 2))
    items.append(["plane.canopy", [can], [(anc[0] - cb[0] + 2, anc[1] - cb[1] + 2)], PPM, 0.1,
                  dict(origin="center", over="plane.body", size=[u(can.width), u(can.height)])])
    if have3("plane_hurt"):
        h = depunch(clean_cutout(load3("plane_hurt")), GUN_JACKETS["plane_hurt"])
        h, sh, iou = register(body, h, "xcorr")
        print(f"  plane.hurt registered by {sh}, overlap {iou:.3f}")
        ho = resize_rgba(gr3(h.crop(box), "plane.hurt", L3_PLANE_ZONE), s)
        items.append(["plane.hurt", [ho], [anc], PPM, 0.1, dict(origin="center", size=size)])
    body_len = tip - tail
    views = {n: depunch(clean_cutout(load3(n)), GUN_JACKETS.get(n, [])) for n in
             ("plane_roll45", "plane_roll90", "plane_roll315", "plane_roll270") if have3(n)}
    if len(views) == 4:
        seq = [(body, False), (views["plane_roll45"], False), (views["plane_roll90"], False),
               (views["plane_roll45"], True), (body, True), (views["plane_roll315"], True),
               (views["plane_roll270"], False), (views["plane_roll315"], False)]
        fr, an = [], []
        for src, flip in seq:
            if src is body and not flip:
                fr.append(out)
                an.append(anc)
                continue
            f, a = roll_frame(src, flip, s, (tip, hub_y), body_len, cx, cy)
            fr.append(f)
            an.append(a)
        items.append(["plane.roll", fr, an, PPM, ROLL_FPS_DUR,
                      dict(origin="center", degrees=[0, 45, 90, 135, 180, 225, 270, 315],
                           bust=[True, False, False, False, False, False, False, False],
                           pilotPainted=[False, True, True, True, False, True, False, True],
                           heights=[u(f.height) for f in fr], size=size)])
    else:
        print("l3 vehicles: roll views missing:", [n for n in ("plane_roll45", "plane_roll90", "plane_roll315",
                                                                 "plane_roll270") if n not in views])
    H, W = int(round(PLANE_PROP[0] * PPM)), int(round(PLANE_PROP[1] * PPM))
    disc = prop_disc(H, W, n=4)
    items.append(["plane.prop", disc, [(W / 2, H / 2)] * 4, PPM, 0.035,
                  dict(origin="center", at="plane.body.prop", size=[PLANE_PROP[1], PLANE_PROP[0]])])
    st = prop_still(H, int(round(0.11 * PPM)))
    items.append(["plane.prop.still", [st], [(st.width / 2, H / 2)], PPM, 0.1,
                  dict(origin="center", at="plane.body.prop", size=[u(st.width), PLANE_PROP[0]])])
    if have3("plane_skid"):
        sk = depunch(clean_cutout(load3("plane_skid")), GUN_JACKETS["plane_skid"])
        t2, hy2, tl2, _ = nose(sk)
        ss = s * body_len / (t2 - tl2)
        msk = solid(sk, 128)
        kx0, ky0, kx1, ky1 = mask_bbox(msk)
        band = msk[ky1 - 12:ky1].any(axis=0)
        cols = np.nonzero(band)[0]
        ax_src = (cols.min() + cols.max()) / 2
        kb = (kx0 - pad, ky0 - pad, kx1 + pad, ky1 + pad)
        so = resize_rgba(gr3(sk.crop(kb), "plane.skid", "3C"), ss)
        sa = ((ax_src - kb[0]) * ss, (ky1 - kb[1]) * ss)
        Us = lambda x, y: [u((x - ax_src) * ss), u((ky1 - y) * ss)]
        items.append(["plane.skid", [so], [sa], PPM, 0.1,
                      dict(origin="bottom", seat=Us(*SKID_SEAT), stand=Us(*SKID_RIM), cowl=Us(t2 - 120, hy2),
                           size=[u((kx1 - kx0) * ss), u((ky1 - ky0) * ss)], sprite=[u(so.width), u(so.height)])])
        print(f"  plane.skid: scale {ss / s:.3f} of the body's, {u((kx1 - kx0) * ss)} x {u((ky1 - ky0) * ss)} u")
    print(f"  plane.body: scale {s:.4f}, {size} u, sprite {out.width}x{out.height}px; points {pts}")
    return items


BARGE_L = 6.0
BARGE_MOUNT = 1.6
BARGE_DRAFT = 0.25
BGUN_L = 2.1
BGUN_PIVOT = (740, 580)
BGUN_SINK = 0.18
FBOMB = (0.6, 0.4)
SINK_N = 8
BARGE_TAGS = [(770, 495, 892, 572), (2472, 495, 2590, 572)]


def l3_gun_bomb():
    items = []
    if not have3("gun_bomb"):
        print("l3 vehicles: no gun_bomb yet")
        return items, None
    im = clean_cutout(load3("gun_bomb"))
    isl = islands(im, grow=8)
    (gb, gmk), (bb, bmk) = isl[0], isl[-1]
    gun = only(im, gmk)
    s = BGUN_L * PPM / (gb[2] - gb[0])
    pad = 4
    crop = gr3(gun.crop((gb[0] - pad, gb[1] - pad, gb[2] + pad, gb[3] + pad)), "barge.gun", "3B")
    go = resize_rgba(crop, s)
    px, py = (BGUN_PIVOT[0] - gb[0] + pad) * s, (BGUN_PIVOT[1] - gb[1] + pad) * s
    m = solid(gun, 128)
    right = np.array([np.nonzero(r)[0].max() if r.any() else -1 for r in m])
    tipx = right.max()
    rows = np.nonzero(right >= tipx - 4)[0]
    lab, n = ndimage.label(np.isin(np.arange(m.shape[0]), rows))
    muz = []
    for i in range(1, n + 1):
        ys = np.nonzero(lab == i)[0]
        muz.append([u((tipx - BGUN_PIVOT[0]) * s), u((BGUN_PIVOT[1] - ys.mean()) * s)])
    foot = [u(((gb[0] + gb[2]) / 2 - BGUN_PIVOT[0]) * s), u((BGUN_PIVOT[1] - gb[3]) * s)]
    items.append(["barge.gun", [go], [(px, py)], PPM, 0.1,
                  dict(pivot=[0.0, 0.0], muzzles=muz, foot=foot, size=[u((gb[2] - gb[0]) * s), u((gb[3] - gb[1]) * s)],
                       maxElev=60)])
    print(f"  barge.gun: scale {s:.4f}, muzzles {muz}, foot {foot}")
    bomb = only(im, bmk)
    sb = FBOMB[0] * PPM / (bb[2] - bb[0])
    sby = FBOMB[1] * PPM / (bb[3] - bb[1])
    sby = min(max(sby, sb * (1 - MAX_SQUASH)), sb * (1 + MAX_SQUASH))
    bc = gr3(bomb.crop((bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad)), "proj.fbomb", "3B")
    b0 = resize2(bc, sb, sby)
    frames = [b0] + [rot_rgba(b0, -45 * k) for k in (1, 2, 3)]
    items.append(["proj.fbomb", frames, [(f.width / 2, f.height / 2) for f in frames], PPM, 0.08,
                  dict(origin="center", size=[u((bb[2] - bb[0]) * sb), u((bb[3] - bb[1]) * sby)])])
    return items, (go, (px, py), foot)


def l3_barge(gun):
    items = []
    if not have3("barge"):
        print("l3 vehicles: no barge yet")
        return items
    im = clean_cutout(load3("barge"))
    for b_ in BARGE_TAGS:
        im.paste(hue_shift(im.crop(b_), (330, 30), 34, 0.5, 1.08, min_sat=0.25), b_[:2])
    m = solid(im, 128)
    x0, y0, x1, y1 = mask_bbox(m)
    s = BARGE_L * PPM / (x1 - x0)
    ring = min(plateaus(solid(im, 128, 5), min_len=int(0.25 * PPM / s), tol=4, max_gap=0), key=lambda p: p[2])
    water_src = ring[2] + BARGE_MOUNT * PPM / s
    keep_src = water_src + BARGE_DRAFT * PPM / s
    if keep_src > y1:
        keep_src = y1
    a = np.asarray(im).astype(np.float32).copy()
    rows = np.arange(a.shape[0])[:, None]
    t = np.clip((rows - water_src) / max(1.0, 0.04 * PPM / s), 0, 1)
    k = 1 - 0.22 * t
    a[:, :, 0] *= k * 0.97 + (1 - t) * 0.03
    a[:, :, 1] *= k
    a[:, :, 2] *= k * 1.0 + t * 0.04
    fade = np.clip((keep_src - rows) / (0.05 * PPM / s), 0, 1)
    a[:, :, 3] *= fade
    im2 = Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))
    pad = 4
    box = (x0 - pad, y0 - pad, x1 + pad, int(keep_src) + 2)
    out = resize_rgba(gr3(im2.crop(box), "barge.body", "3B"), s)
    ax, ay = ((x0 + x1) / 2 - box[0]) * s, (water_src - box[1]) * s
    mo = solid(out, 128, 3)
    pl = plateaus(mo, min_len=int(0.25 * PPM), tol=3, max_gap=int(0.3 * PPM))
    top = min(pl, key=lambda p: p[2])
    hull = [p for p in pl if p[2] > top[2] + 0.5 * PPM]
    decks = [[u(p[0] - ax), u(p[1] - ax), u(ay - p[2])] for p in sorted(pl, key=lambda p: p[0])]
    mount = [u((top[0] + top[1]) / 2 - ax), u(ay - top[2])]
    ex = dict(deck=decks, mount=mount, waterline=0.0, draft=BARGE_DRAFT, size=[u((x1 - x0) * s), u(ay - pad * s)],
              sprite=[u(out.width), u(out.height)])
    if gun:
        go, (gpx, gpy), foot = gun
        ex["gun"] = [mount[0], round(mount[1] + BGUN_SINK, 3)]
        ex["gunBehind"] = True
    items.append(["barge.body", [out], [(ax, ay)], PPM, 0.1, ex])
    print(f"  barge.body: scale {s:.4f}, {ex['size']} u above the water, mount {mount}, decks {decks}, "
          f"hull runs {[(u(p[0] - ax), u(p[1] - ax), u(ay - p[2])) for p in hull]}")
    full = Image.new("RGBA", out.size, (0, 0, 0, 0))
    if gun:
        go, (gpx, gpy), foot = gun
        gx, gy = ax + ex["gun"][0] * PPM, ay - ex["gun"][1] * PPM
        big = Image.new("RGBA", (out.width + 2 * go.width, out.height + 2 * go.height), (0, 0, 0, 0))
        big.alpha_composite(go, (int(round(gx - gpx)) + go.width, int(round(gy - gpy)) + go.height))
        big.alpha_composite(out, (go.width, go.height))
        full, ox, oy = big, go.width, go.height
    else:
        full, ox, oy = out, 0, 0
    sx_px, sy_px = ox + 0, oy + ay
    frames, anchors = [], []
    for i in range(SINK_N):
        f_ = i / (SINK_N - 1)
        ang = 4.0 + 30.0 * f_ ** 0.8
        drop = (0.1 + 2.5 * f_ ** 1.5) * PPM
        W2, H2 = full.size
        R = int(np.hypot(W2, H2)) + 4
        canv = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        canv.alpha_composite(full, (int(round(R - sx_px)), int(round(R - sy_px))))
        rot = rot_rgba(canv, ang, expand=False)
        arr = np.asarray(rot).astype(np.float32).copy()
        rows = np.arange(arr.shape[0])[:, None]
        cut = R - drop + 0.1 * PPM
        arr[..., 3] *= np.clip((cut - rows) / (0.05 * PPM), 0, 1)
        wet = np.clip((rows - (R - drop)) / (0.04 * PPM), 0, 1)
        arr[..., :3] *= (1 - 0.2 * wet)[..., None]
        f = Image.fromarray(np.clip(arr + 0.5, 0, 255).astype(np.uint8))
        bb_ = bbox(np.asarray(f), 8)
        if bb_ is None:
            f, a_ = Image.new("RGBA", (2, 2)), (1, 1)
        else:
            f = f.crop(bb_)
            a_ = (R + ax - bb_[0], R - drop - bb_[1])
        frames.append(f)
        anchors.append(a_)
    items.append(["barge.sink", frames, anchors, PPM, 0.12,
                  dict(note="stern first; the anchor is barge.body's (waterline under the middle); cut at the water")])
    return items


def pack_l3_vehicles():
    items = []
    items += l3_plane()
    gb, gun = l3_gun_bomb()
    items += l3_barge(gun)
    items += gb
    by = {it[0]: it for it in items}
    plane = [by[k] for k in ("plane.body", "plane.canopy", "plane.hurt", "plane.skid", "plane.prop", "plane.prop.still")
             if k in by]
    roll = [by[k] for k in ("plane.roll",) if k in by]
    barge = [by[k] for k in ("barge.body", "barge.gun", "barge.sink", "proj.fbomb") if k in by]
    l3_write("vehicles", [("plane", 4096, plane), ("roll", 4096, roll), ("barge", 4096, barge)])


CAP_T = 0.5
HOLE_W = 1.2
CONT = (3.2, 1.6)
CONT_PAINT = {"a": None, "b": (172, 0.32, 0.78), "c": (40, 0.55, 0.92)}
CONT_RED = (340, 24)
ROD_H = 2.6
LAMP_H = 3.6
LAMP_DIR = [0.866, -0.5]
LOW ={"l3.tyres": 0.8, "l3.hatch": 0.4, "l3.locker": 1.0, "l3.bollard": 0.65}
TALL = {"l3.vent": 1.6, "l3.capstan": 1.1, "prop.rod": ROD_H, "l3.lamp": LAMP_H}
RAIL_H = 1.0
LOAD_W = 2.2
LOAD_SY = 1.15
PUDDLE_W = (1.8, 1.0)
WAVE = (8.0, 2.6)
WAVE_KNEE = 0.35
FLAK_W = 1.8
FLAK_SMOKE = ((0.0, (122, 116, 144)), (0.25, (136, 130, 156)), (0.5, (152, 146, 170)), (0.75, (170, 164, 186)),
              (1.0, (190, 184, 202)))
FLAK_WARM = (206, 176, 150)
FLAK_CORE = ((0.0, (238, 120, 40)), (0.55, (255, 178, 72)), (1.0, (255, 246, 214)))
FLAK_FADE = (1, 1, 1, 1, 1, 0.92, 0.8, 0.62)
L3_KIT_ZONE = "3A"


def cap_strip(key, im, box, s):
    return resize_rgba(gr3(im.crop(box), key, L3_KIT_ZONE), s)


def l3_caps():
    items = []
    if not have3("plate"):
        print("l3 hazards: no plate yet")
        return items, None
    plate = clean_cutout(load3("plate"))
    m = solid(plate, 128)
    x0, y0, x1, y1 = mask_bbox(m)
    s = CAP_T * PPM / (y1 - y0)
    pad = 4
    box = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
    srcs = {"l3.plate": plate}
    for k_, n in (("l3.plate.slick", "plate_slick"), ("l3.plate.hole", "plate_hole")):
        if have3(n):
            im, sh, iou = register(plate, clean_cutout(load3(n)), "xcorr")
            print(f"  {k_} registered by {sh}, overlap {iou:.3f}")
            srcs[k_] = im
    outs = {k_: cap_strip(k_, im, box, s) for k_, im in srcs.items()}
    P = period(outs["l3.plate"], int(0.6 * PPM), int(1.6 * PPM))
    keys = [k_ for k_ in ("l3.plate", "l3.plate.slick") if k_ in outs]
    frames, sl = three_slice([outs[k_] for k_ in keys], caps=(0.35, 1.4), tile=((P - 3) / PPM, (P + 3) / PPM))
    W = outs["l3.plate"].width
    top = int(round(pad * s))
    ins = int(round(pad * s))
    for k_, f in zip(keys, frames):
        ex = dict(slice=sl["slice"], tile=sl["tile"], mid="tile", top=float(top), inset=[ins, ins],
                  material="steel", size=[u(f.width - 2 * ins), u(f.height - 2 * ins)], tileU=u(sl["tile"]))
        if k_ == "l3.plate.slick":
            ex["slick"] = True
        items.append([k_, [f], [(ins, top)], PPM, 0.1, ex])
    print(f"  l3.plate: scale {s:.4f}, plate period {P}px, slices {sl}")
    if "l3.plate.hole" in outs:
        H = outs["l3.plate.hole"]
        cl, cr, T = sl["slice"][0], W - sl["slice"][1], sl["tile"]
        Ha = np.asarray(H).copy()
        mh = Ha[..., 3] > 128
        thick = np.median(mh.sum(axis=0)[cl:cr])
        thin = (mh.sum(axis=0) < 0.4 * thick)
        thin[:cl] = False
        thin[cr:] = False
        lab, nl = ndimage.label(thin)
        if nl:
            big = 1 + int(np.argmax(ndimage.sum(thin, lab, range(1, nl + 1))))
            cols = np.nonzero(lab == big)[0]
            Ha[:, cols.min():cols.max() + 1] = 0
            br = (int(cols.min()), int(cols.max()) + 1)
        else:
            br = None
        H = Image.fromarray(Ha)
        mh = solid(H, 128)
        tp = tops(mh)
        gapc = np.nonzero((tp < 0) | (tp > top + 0.06 * PPM))[0]
        gapc = gapc[(gapc > cl) & (gapc < cr)]
        g0, g1 = int(gapc.min()), int(gapc.max()) + 1
        extra = max(0, int(round(HOLE_W * PPM - (g1 - g0))))
        if br and extra:
            mid = (br[0] + br[1]) // 2
            Ha = np.concatenate([Ha[:, :mid], np.zeros((Ha.shape[0], extra, 4), np.uint8), Ha[:, mid:]], axis=1)
            H = Image.fromarray(Ha)
            cr_h = cr + extra
        else:
            cr_h = cr
        mh = solid(H, 128)
        tp = tops(mh)
        gapc = np.nonzero((tp < 0) | (tp > top + 0.06 * PPM))[0]
        gapc = gapc[(gapc > cl) & (gapc < cr_h)]
        g0, g1 = int(gapc.min()), int(gapc.max()) + 1
        print(f"  l3.plate.hole: lip cut at {br}, gap opened by {extra}px")
        xs = cl + max(0, int((g0 - 0.2 * PPM - cl) // T)) * T
        xe = cr_h - max(0, int((cr_h - g1 - 0.2 * PPM) // T)) * T
        Pp, Ph = premul(outs["l3.plate"]), premul(H)
        k = 6
        w = ((np.arange(2 * k) + 0.5) / (2 * k))[None, :, None]
        left = np.concatenate([Pp[:, :cl - k], Pp[:, cl - k:cl + k] * (1 - w) + Ph[:, xs - k:xs + k] * w], axis=1)
        midp = Ph[:, xs + k:xe - k]
        right = np.concatenate([Ph[:, xe - k:xe + k] * (1 - w) + Pp[:, cr - k:cr + k] * w, Pp[:, cr + k:]], axis=1)
        hole = unpremul(np.concatenate([left, midp, right], axis=1))
        gl = cl + (g0 - xs)
        gr_ = cl + (g1 - xs)
        wd = hole.width - 2 * ins
        items.append(["l3.plate.hole", [hole], [(ins, top)], PPM, 0.1,
                      dict(top=float(top), inset=[ins, ins], material="steel", gap=[u(gl - ins), u(gr_ - ins)],
                           deck=[[0.0, u(gl - ins), 0.0], [u(gr_ - ins), u(wd), 0.0]], size=[u(wd), u(hole.height - 2 * ins)],
                           fixed=True)])
        print(f"  l3.plate.hole: gap {u(gl - ins)}..{u(gr_ - ins)} u of {u(wd)} u")
    if have3("plank"):
        pk = clean_cutout(load3("plank"))
        mk = solid(pk, 128)
        a0, b0, a1, b1 = mask_bbox(mk)
        sp = CAP_T * PPM / (b1 - b0)
        po = cap_strip("l3.plank", pk, (a0 - pad, b0 - pad, a1 + pad, b1 + pad), sp)
        Pk = period(po, int(0.15 * PPM), int(0.5 * PPM))
        fr, slk = three_slice([po], caps=(0.3, 1.2), tile=(1.0, 1.9))
        tpk, ik = int(round(pad * sp)), int(round(pad * sp))
        items.append(["l3.plank", fr, [(ik, tpk)], PPM, 0.1,
                      dict(slice=slk["slice"], tile=slk["tile"], mid="tile", top=float(tpk), inset=[ik, ik],
                           material="wood", size=[u(fr[0].width - 2 * ik), u(fr[0].height - 2 * ik)],
                           tileU=u(slk["tile"]))])
        print(f"  l3.plank: scale {sp:.4f}, block period {Pk}px, slices {slk}")
    Hh = int(round(0.55 * PPM))
    arcs = arc_frames(sl["tile"], Hh, n=6, seed=3)
    items.append(["fx.plate_arc", arcs, [(0, Hh - 4)] * len(arcs), PPM, 0.06,
                  dict(tile=sl["tile"], mid="tile", loop=True, on="l3.plate", tileU=u(sl["tile"]),
                       size=[u(sl["tile"]), u(Hh)])])
    return items, sl


def l3_puddles():
    items = []
    if not have3("puddles"):
        print("l3 hazards: no puddles yet")
        return items
    im = clean_cutout(load3("puddles"))
    isl = sorted(islands(im, grow=6), key=lambda t: -(t[0][2] - t[0][0]))[:2]
    for (bb, mk), wu, key in zip(isl, PUDDLE_W, ("l3.puddle", "l3.puddle.small")):
        p = only(im, mk)
        s = wu * PPM / (bb[2] - bb[0])
        pad = 4
        o = resize_rgba(gr3(p.crop((bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad)), key, L3_KIT_ZONE), s)
        ax, ay = o.width / 2, o.height - pad * s
        items.append([key, [o], [(ax, ay)], PPM, 0.1,
                      dict(size=[u((bb[2] - bb[0]) * s), u((bb[3] - bb[1]) * s)], material="steel", decal=True)])
        Hh = int(round(0.5 * PPM))
        arcs = arc_frames(o.width, Hh, n=6, seed=7 if key == "l3.puddle" else 9, x_wrap=False,
                          extent=(int(0.12 * o.width), int(0.88 * o.width)), count=2)
        live, an = [], []
        for a_ in arcs:
            c = Image.new("RGBA", (o.width, Hh + o.height), (0, 0, 0, 0))
            c.alpha_composite(o, (0, Hh - 4 - int(round(o.height * 0.5))))
            c.alpha_composite(a_, (0, 0))
            bb_ = bbox(np.asarray(c), 4)
            live.append(c)
            an.append((ax, Hh - 4 - int(round(o.height * 0.5)) + ay))
        items.append([key + ".live", live, an, PPM, 0.06, dict(loop=True, size=[u(o.width), u(Hh)])])
    return items


def l3_containers():
    items = []
    if not have3("container"):
        print("l3 hazards: no container yet")
        return items
    im = clean_cutout(load3("container"))
    m = solid(im, 128)
    x0, y0, x1, y1 = mask_bbox(m)
    pl = plateaus(m, min_len=int(0.5 * (x1 - x0)), tol=4, max_gap=60)
    deck_src = min(p[2] for p in pl) if pl else y0
    s = CONT[1] * PPM / (y1 - deck_src)
    pad = 4
    box = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
    n = int(round((x1 - x0) * s - CONT[0] * PPM))
    at = None
    for v, paint in CONT_PAINT.items():
        key = f"l3.container.{v}"
        src = im if paint is None else hue_shift(im, CONT_RED, paint[0], paint[1], paint[2])
        o = resize_rgba(gr3(src.crop(box), key, L3_KIT_ZONE), s)
        Wd = o.width
        o2, a = cut_cols(o, n, int(0.2 * Wd), int(0.8 * Wd) - n, k=8, at=at)
        at = a
        ax, ay = o2.width / 2, (y1 - box[1]) * s
        top = ay - (deck_src - box[1]) * s
        half = CONT[0] * PPM / 2
        items.append([key, [o2], [(ax, ay)], PPM, 0.1,
                      dict(size=[u(2 * half), u(top)], deck=[[u(-half), u(half), u(top)]], top=u(top), stack=u(top),
                           sprite=[u(o2.width), u(o2.height)])])
    print(f"  containers: scale {s:.4f}, {n}px cut out at x {at}, top {items[0][5]['top']} u")
    if have3("container_broken"):
        br, sh, iou = register(im, clean_cutout(load3("container_broken")), "bottom")
        o = resize_rgba(gr3(br.crop(box), "l3.container.broken", L3_KIT_ZONE), s)
        o2, _ = cut_cols(o, n, 0, 0, k=8, at=at)
        ax, ay = o2.width / 2, (y1 - box[1]) * s
        mb = solid(o2, 128)
        bx = mask_bbox(mb)
        items.append(["l3.container.broken", [o2], [(ax, ay)], PPM, 0.1,
                      dict(size=[u(bx[2] - bx[0]), u(ay - bx[1])], sprite=[u(o2.width), u(o2.height)], deck=[])])
    return items


def kit_piece(key, im, bb, mk, h_u, anchor="bottom"):
    p = only(im, mk)
    s = h_u * PPM / (bb[3] - bb[1])
    pad = 4
    o = resize_rgba(gr3(p.crop((bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad)), key, L3_KIT_ZONE), s)
    w, h = (bb[2] - bb[0]) * s, (bb[3] - bb[1]) * s
    ax, ay = pad * s + w / 2, pad * s + h
    return o, (ax, ay), s, [u(w), u(h)]


def l3_props():
    items = []
    for name, table in (("props_low", LOW), ("props_tall", TALL)):
        if not have3(name):
            print("l3 hazards: no", name, "yet")
            continue
        im = clean_cutout(load3(name))
        isl = islands(im, grow=8)
        if len(isl) != len(table):
            print(f"  {name}: {len(isl)} pieces, want {len(table)}")
        for (bb, mk), (key, h_u) in zip(isl, table.items()):
            if key == "l3.lamp" and have3("lamp"):
                lim = clean_cutout(load3("lamp"))
                (bb, mk), = islands(lim, grow=8)[:1]
                o, (ax, ay), s, size = kit_piece(key, lim, bb, mk, h_u)
            else:
                o, (ax, ay), s, size = kit_piece(key, im, bb, mk, h_u)
            ex = dict(size=size, sprite=[u(o.width), u(o.height)])
            mo = solid(o, 128, 3)
            pl = plateaus(mo, min_len=int(0.2 * PPM), tol=3, max_gap=int(0.15 * PPM))
            if key in ("l3.tyres", "l3.hatch", "l3.locker", "l3.bollard", "l3.capstan"):
                tp = min(pl, key=lambda p: p[2]) if pl else None
                if tp:
                    top_ = sorted([p for p in pl if p[2] - tp[2] <= 0.12 * PPM], key=lambda p: p[0])
                    run = [top_[0]]
                    for p in top_[1:]:
                        if p[0] - run[-1][1] <= 0.15 * PPM:
                            run.append(p)
                    lg = max(run, key=lambda p: p[1] - p[0])
                    ex["deck"] = [[u(run[0][0] - ax), u(run[-1][1] - ax), u(ay - lg[2])]]
                ex["material"] = {"l3.tyres": "rubber", "l3.hatch": "wood"}.get(key, "steel")
            if key == "l3.vent":
                ex["tie"] = [0.0, round(h_u * 0.45, 3)]
            if key == "l3.lamp":
                a = np.asarray(o).astype(np.float32)
                lum = a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
                hot = (lum > np.percentile(lum[a[..., 3] > 200], 99.0)) & (a[..., 3] > 200)
                hot[int(o.height * 0.35):] = False
                ys, xs = np.nonzero(hot)
                ex["lamp"] = [u(xs.mean() - ax), u(ay - ys.mean())]
                ex["dir"] = [1, 0]
                if have3("lamp"):
                    ex["dir"] = LAMP_DIR
                    mo_ = solid(o, 128)
                    cols = [np.nonzero(mo_[y])[0] for y in range(int(o.height * 0.5), int(o.height * 0.85), 6)]
                    mids = [(c.min() + c.max()) / 2 for c in cols if len(c)]
                    ex["pole"] = u(float(np.median(mids)) - ax)
            if key == "prop.rod":
                items += rod_states(o, (ax, ay), size)
                continue
            items.append([key, [o], [(ax, ay)], PPM, 0.1, ex])
    return items


def rod_states(o, anc, size):
    ax, ay = anc
    m = solid(o, 128)
    ys, xs = np.nonzero(m)
    ty = ys.min()
    tx = xs[ys == ty].mean()
    tip = [u(tx - ax), u(ay - ty)]
    out = [["prop.rod", [o], [anc], PPM, 0.1, dict(size=size, tip=tip, material="steel", lightning=True)]]
    ly = rot_rgba(o, -90)
    ml = solid(ly, 128)
    lb = mask_bbox(ml)
    lax, lay = (lb[0] + lb[2]) / 2, lb[3]
    H0 = o.height
    ltx, lty = H0 - 1 - ty, tx
    out.append(["prop.rod.lying", [ly], [(lax, lay)], PPM, 0.1,
                dict(size=[u(lb[2] - lb[0]), u(lb[3] - lb[1])], tip=[u(ltx - lax), u(lay - lty)])])
    bb = mask_bbox(m)
    c = ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2)
    R = int(np.hypot(o.width, o.height) / 2) + 4
    canv = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
    canv.alpha_composite(o, (int(round(R - c[0])), int(round(R - c[1]))))
    fr, tips = [], []
    for k in range(4):
        f = rot_rgba(canv, -90 * k, expand=False)
        fr.append(f)
        ang = np.radians(-90 * k)
        dx, dy = tx - c[0], ty - c[1]
        rx = dx * np.cos(ang) + dy * np.sin(ang)
        ry = -dx * np.sin(ang) + dy * np.cos(ang)
        tips.append([u(rx), u(-ry)])
    out.append(["prop.rod.spin", fr, [(R, R)] * 4, PPM, 0.06,
                dict(origin="center", tips=tips, size=size)])
    return out


def l3_rail():
    if not have3("railing"):
        print("l3 hazards: no railing yet")
        return []
    im = clean_cutout(load3("railing"))
    m = solid(im, 128)
    x0, y0, x1, y1 = mask_bbox(m)
    s = RAIL_H * PPM / (y1 - y0)
    pad = 4
    o = resize_rgba(gr3(im.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad)), "l3.rail", "3C"), s)
    P = period(o, int(0.5 * PPM), int(2.5 * PPM))
    fr, sl = three_slice([o], caps=(0.15, 1.2), tile=((P - 3) / PPM, (P + 3) / PPM))
    ay = pad * s + (y1 - y0) * s
    return [["l3.rail", fr, [(pad * s, ay)], PPM, 0.1,
             dict(slice=sl["slice"], tile=sl["tile"], mid="tile", origin="left", size=[u(fr[0].width), RAIL_H],
                  railTop=RAIL_H, tileU=u(sl["tile"]))]]


def l3_load():
    if not have3("load"):
        print("l3 hazards: no load yet")
        return []
    im = clean_cutout(load3("load"))
    m = solid(im, 128)
    def longest(r):
        lab, n = ndimage.label(r)
        return max((int((lab == i).sum()) for i in range(1, n + 1)), default=0)
    run = np.array([longest(r) for r in m])
    rows = np.nonzero(run > 0.8 * run.max())[0]
    ct, cb = int(rows.min()), int(rows.max()) + 1
    cols = np.nonzero(m[ct:cb].any(axis=0))[0]
    cx0, cx1 = int(cols.min()), int(cols.max()) + 1
    s = LOAD_W * PPM / (cx1 - cx0)
    x0, y0, x1, y1 = mask_bbox(m)
    pad = 4
    up = gr3(im.crop((x0 - pad, y0 - pad, x1 + pad, ct)), "l3.load", L3_KIT_ZONE)
    lo = gr3(im.crop((x0 - pad, ct, x1 + pad, y1 + pad)), "l3.load", L3_KIT_ZONE)
    up_s = resize_rgba(up, s)
    lo_s = resize2(lo, s, s * LOAD_SY)
    W = max(up_s.width, lo_s.width)
    blk = Image.new("RGBA", (W, up_s.height + lo_s.height), (0, 0, 0, 0))
    blk.alpha_composite(up_s, (0, 0))
    blk.alpha_composite(lo_s, (0, up_s.height))
    ch = (cb - ct) * s * LOAD_SY
    ax = (cx0 + cx1) / 2 - (x0 - pad)
    ax *= s
    ay = up_s.height + ch / 2
    ring = np.nonzero(m[y0:y0 + 6].any(axis=0))[0]
    hang = [u(((ring.min() + ring.max()) / 2 - (x0 - pad)) * s - ax), u(ay - pad * s)]
    half = (cx1 - cx0) * s / 2
    return [["l3.load", [blk], [(ax, ay)], PPM, 0.1,
             dict(origin="center", size=[u(2 * half), u(ch)], deck=[[u(-half + 0.05 * PPM), u(half - 0.05 * PPM),
                                                                      u(ch / 2)]],
                  top=u(ch / 2), hang=hang, material="wood", sprite=[u(blk.width), u(blk.height)])]]


def smooth_gif(f, k=3):
    from PIL import ImageFilter
    a = np.asarray(f).copy()
    rgb = Image.fromarray(a[..., :3]).filter(ImageFilter.MedianFilter(k))
    al = Image.fromarray(a[..., 3]).filter(ImageFilter.GaussianBlur(0.8))
    out = np.dstack([np.asarray(rgb), np.asarray(al)])
    return Image.fromarray(out)


def flak_pale(frames):
    arrs = [np.asarray(f).astype(np.float32) / 255.0 for f in frames]
    W3 = np.array([0.299, 0.587, 0.114], np.float32)
    out = []
    for i, a in enumerate(arrs):
        rgb, al = a[..., :3], a[..., 3]
        h, s, v = _hsv(np.asarray(frames[i]))
        lum = rgb @ W3
        fire = (al > 0.3) & (s > 0.35) & (h > 5) & (h < 60) & (v > 0.35)
        wf = ndimage.gaussian_filter(fire.astype(np.float32), 1.0)
        hull = ndimage.binary_fill_holes(ndimage.binary_closing(fire, iterations=6))
        m_s = (al > 0.5) & (s < 0.35)
        lo_, hi_ = (np.percentile(lum[m_s], 3), np.percentile(lum[m_s], 97)) if m_s.sum() > 50 else (0.15, 0.6)
        tex = np.clip((lum - lo_) / max(hi_ - lo_, 1e-3), 0, 1)
        light = np.zeros_like(lum)
        for sg in (10.0, 28.0):
            gy, gx = np.gradient(ndimage.gaussian_filter(al, sg))
            n = np.hypot(gx, gy)
            nn = np.maximum(n, 1e-6)
            light += 0.5 * ((gx / nn) * 0.6 + (gy / nn) * 0.8) * np.clip(n / (np.percentile(n[al > 0.5], 90) + 1e-6), 0, 1)
        t = np.clip(0.5 + 0.55 * (tex - 0.5) + 0.45 * light, 0, 1)
        smoke = _ramp(t, FLAK_SMOKE) / 255.0
        near = ndimage.gaussian_filter(fire.astype(np.float32), 10.0)
        near = np.clip(near / max(near.max(), 1e-3), 0, 1)[..., None] * 0.8
        smoke = smoke * (1 - near) + np.array(FLAK_WARM, np.float32) / 255.0 * near
        hot = _ramp(np.clip((v - 0.35) / 0.6, 0, 1), FLAK_CORE) / 255.0
        if i <= 1:
            dist = ndimage.distance_transform_edt(hull)
            tc = np.clip(dist / max(dist.max(), 1), 0, 1)
            hot = np.where(((hull & ~fire) | (hull & (tc > 0.4)))[..., None], _ramp(0.6 + 0.4 * tc, FLAK_CORE) / 255.0, hot)
            wf = np.maximum(wf, hull.astype(np.float32))
        a2 = a.copy()
        a2[..., :3] = smoke * (1 - wf[..., None]) + hot * wf[..., None]
        a2[..., 3] = al * FLAK_FADE[min(i, len(FLAK_FADE) - 1)]
        out.append(Image.fromarray(np.clip(a2 * 255 + 0.5, 0, 255).astype(np.uint8)))
    return out


def l3_flak():
    if not have3("flak"):
        print("l3 hazards: no flak yet")
        return []
    fr = gif_frames(L3_PATHS["flak"])[0]
    fr = [smooth_gif(clean_frame(f.convert("RGBA"), 80)) for f in fr]
    cr, (ox, oy) = union_crop(fr, pad=4)
    widths = [bbox(np.asarray(f), 24) for f in cr]
    wmax = max(b[2] - b[0] for b in widths if b)
    s = FLAK_W * PPM / wmax
    a0 = np.asarray(cr[0])[..., 3] > 128
    ys, xs = np.nonzero(a0)
    ax, ay = xs.mean() * s, ys.mean() * s
    frames = [resize_rgba(f, s) for f in flak_pale([grade(f, "fx", name="fx.flak") for f in cr])]
    return [["fx.flak", frames, [(ax, ay)] * len(frames), PPM, 0.07,
             dict(origin="burst", size=[FLAK_W, FLAK_W], once=True)]]


def l3_wave():
    if not have3("wave"):
        print("l3 hazards: no wave yet")
        return []
    fr = [smooth_gif(clean_frame(f.convert("RGBA"), 80)) for f in gif_frames(L3_PATHS["wave"])[0]]
    W0 = fr[0].width
    s = WAVE[0] * PPM / W0
    bot = max(mask_bbox(np.asarray(f)[..., 3] > 128)[3] for f in fr if bbox(np.asarray(f), 24))
    frames = [resize_rgba(grade(f, "fx", name="haz.wave"), s) for f in fr]
    hmax = max(bot - mask_bbox(np.asarray(f)[..., 3] > 128)[1] for f in fr if bbox(np.asarray(f), 24)) * s
    front, wet, tall = [], [], []
    for f in frames:
        m = np.asarray(f)[..., 3] > 128
        b = int(round(bot * s))
        band = m[b - int(0.25 * PPM):b].any(axis=0)
        cols = np.nonzero(band)[0]
        wet.append(u(cols.max()) if len(cols) else 0.0)
        mc = ndimage.binary_closing(m, iterations=3)[:b][::-1]
        deep = []
        for c in range(mc.shape[1]):
            col = mc[:, c]
            if not col[:8].any():
                continue
            st = int(np.argmax(col[:8]))
            z = np.nonzero(~col[st:])[0]
            if (z[0] if len(z) else len(col) - st) >= WAVE_KNEE * PPM:
                deep.append(c)
        front.append(u(max(deep)) if deep else 0.0)
        rows = np.nonzero(m.any(axis=1))[0]
        tall.append(u(bot * s - rows.min()) if len(rows) else 0.0)
    return [["haz.wave", frames, [(0, bot * s)] * len(frames), PPM, 0.09,
             dict(origin="left_deck", size=[WAVE[0], u(hmax)], once=True, rail=[0.0, 0.0], front=front, wet=wet,
                  knee=WAVE_KNEE, tall=tall,
                  behind="cast and raised props",
                  note="frame 0 rises at the rail (x 0), 2-3 curl, 4-5 crash, 6-7 sweep to the right")]]


def l3_bubbles():
    W, H = int(1.0 * PPM), int(0.45 * PPM)
    fr = bubble_frames(W, H, n=8)
    return [["fx.bubbles", fr, [(W / 2, H - 3)] * len(fr), PPM, 0.1,
             dict(loop=True, size=[1.0, 0.45], origin="surface")]]


def pack_l3_hazards():
    caps, sl = l3_caps()
    pud = l3_puddles()
    cont = l3_containers()
    props = l3_props()
    rail = l3_rail()
    load = l3_load()
    crane = [it for it in l2_crane("l3", "3A") if it[0] in ("l3.hook", "l3.chain")]
    fx = [it for it in caps if it[0] == "fx.plate_arc"] + [it for it in pud if it[0].endswith(".live")] + l3_bubbles()
    caps = [it for it in caps if it[0] != "fx.plate_arc"]
    pud = [it for it in pud if not it[0].endswith(".live")]
    l3_write("hazards", [("kit", 4096, caps + pud + cont + props + rail + load + crane),
                         ("fx", 4096, fx + l3_flak()), ("wave", 4096, l3_wave())])


K13_SEA = (700, 1070, 1500, 1290)
PHONE3 = (845, 392)
QUAY_FILL = (24, 30, 44, 255)


def comp(c, im, x, y):
    x, y = int(round(x)), int(round(y))
    sx, sy = max(0, -x), max(0, -y)
    if sx >= im.width or sy >= im.height or x + sx >= c.width or y + sy >= c.height:
        return
    if sx or sy:
        im = im.crop((sx, sy, im.width, im.height))
    c.alpha_composite(im, (x + sx, y + sy))


def put3(c, key, i, x, y, ppu=PPU3, flip=False):
    fr = frame(key, i, ppu)
    if not fr:
        return None
    im, ax, ay = fr
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        ax = im.width - ax
    comp(c, im, x - ax, y - ay)
    return fr


def sea_band(W, h):
    k = Image.open(K13_PATH).convert("RGBA").crop(K13_SEA)
    k = k.resize((int(k.width * h / k.height) + 1, h), Image.LANCZOS)
    if k.width < W:
        k = _xfade_tile(k, W, h, 40)
    return k.crop((0, 0, W, h))


def water_over(c, y_water, x0=0, x1=None, alpha=0.88):
    x1 = c.width if x1 is None else x1
    h = c.height - int(y_water)
    if h <= 0:
        return
    band = sea_band(x1 - x0, h)
    a = np.asarray(band).astype(np.float32)
    a[..., 3] = 255 * alpha
    a[:3, :, :3] = a[:3, :, :3] * 0.4 + np.array([200, 225, 225]) * 0.6
    comp(c, Image.fromarray(a.astype(np.uint8)), x0, y_water)


def bust_img(ppu):
    fr = frame("hero.idle", 0, ppu)
    im, ax, ay = fr
    m = np.asarray(im)[..., 3] > 128
    top = int(np.nonzero(m.any(axis=1))[0].min())
    h = int(round(0.8 * ppu))
    x0, x1 = int(ax - 0.6 * ppu), int(ax + 0.26 * ppu)
    b = im.crop((max(0, x0), top, min(im.width, x1), top + h))
    return b, ax - max(0, x0), h


def plane_img(ppu, key="plane.body", i=0, bust=True, prop=0, still=False):
    a = anim("plane.body")
    R = int(4.4 * ppu)
    c = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
    put3(c, key, i, R, R, ppu)
    if bust:
        b, bx, by = bust_img(ppu)
        comp(c, b, R + a["seat"][0] * ppu - bx, R - a["seat"][1] * ppu - by)
        if key in ("plane.body", "plane.hurt") or (key == "plane.roll" and i == 0):
            put3(c, "plane.canopy", 0, R, R, ppu)
    if prop is not None:
        put3(c, "plane.prop.still" if still else "plane.prop", prop, R + a["prop"][0] * ppu, R - a["prop"][1] * ppu, ppu)
    return c, R


def l3_attitudes(ppu=PPU3, name="haz_plane_attitudes_56.png"):
    row = 3.5 * ppu
    W, H = int(15.1 * ppu), int(3 * row)
    c = l3_swatch(W, H)
    for k, ang in enumerate((0, 12, -12)):
        im, R = plane_img(ppu, prop=k % 4)
        if ang:
            im = rot_rgba(im, ang, expand=False)
        comp(c, im, W / 2 - R, row * (k + 0.5) - R)
    c.convert("RGB").save(os.path.join(L3_PREVIEW, name))


def l3_roll_preview(ppu=PPU3):
    a = anim("plane.roll")
    if not a:
        return
    cw, ch = int(7.2 * ppu), int(4.6 * ppu)
    W, H = cw * 4, ch * 2
    c = l3_swatch(W, H)
    d = ImageDraw.Draw(c)
    for i in range(8):
        x, y = cw * (i % 4) + cw / 2, ch * (i // 4) + ch / 2
        im, R = plane_img(ppu, "plane.roll", i, bust=a["bust"][i], prop=i % 4)
        comp(c, im, x - R, y - R)
        d.text((cw * (i % 4) + 6, ch * (i // 4) + 4), f"{i}: {a['degrees'][i]} deg", fill=(255, 255, 255, 255),
               font=font(14))
    c.convert("RGB").save(os.path.join(L3_PREVIEW, "haz_plane_roll_strip_56.png"))
    W, H = PHONE3
    base = l3_swatch(W, H)
    seq = [0] * 6 + list(range(1, 8)) + [0] * 6
    frames = []
    for j, i in enumerate(seq):
        f = base.copy()
        im, R = plane_img(ppu, "plane.roll", i, bust=a["bust"][i], prop=j % 4)
        comp(f, im, W / 2 - R, H / 2 - R)
        frames.append(f.convert("RGB"))
    pal = frames[8].quantize(colors=255, method=Image.MEDIANCUT)
    q = [fr.quantize(palette=pal, dither=Image.FLOYDSTEINBERG) for fr in frames]
    q[0].save(os.path.join(L3_PREVIEW, "haz_plane_roll.gif"), save_all=True, append_images=q[1:],
              duration=int(round(a["dur"] * 1000)), loop=0, disposal=1)


def l3_moored(ppu=PPU3):
    W, H = PHONE3
    c = l3_swatch(W, H)
    pb = anim("plane.body")
    y_water = H - 1.1 * ppu
    quay_top = y_water - 0.75 * ppu
    qx1 = 4.2 * ppu
    ImageDraw.Draw(c).rectangle((0, quay_top, qx1, H), fill=QUAY_FILL)
    t = tile3("l3.plank", 0, 4.2 - 0.1, ppu)
    if t:
        comp(c, t[0], 0 - t[1] + 0.05 * ppu, quay_top - t[2])
    put3(c, "l3.bollard", 0, qx1 - 0.7 * ppu, quay_top)
    put3(c, "l3.tyres", 0, 0.8 * ppu, quay_top)
    deck = pb["deck"][0]
    px = qx1 + (0.25 - deck[0]) * ppu
    py = y_water + pb["waterline"] * ppu
    im, R = plane_img(ppu, bust=False, prop=0, still=True)
    comp(c, im, px - R, py - R)
    fx = px + (deck[0] + 0.45 * (pb["door"][0] - deck[0])) * ppu
    put3(c, "hero.run", 2, fx, py - deck[2] * ppu)
    put3(c, "rifleman.idle", 0, px + (deck[1] - 0.6) * ppu, py - deck[2] * ppu, flip=True)
    water_over(c, y_water, int(qx1), W)
    c.convert("RGB").save(os.path.join(L3_PREVIEW, "haz_plane_moored_56.png"))


def run_of(c, key, x, ground, wu, ppu=PPU3, fi=0):
    t = tile3(key, fi, wu, ppu)
    if not t:
        return x
    comp(c, t[0], x - t[1], ground - t[2])
    return x + wu * ppu


def l3_quay(ppu=PPU3, f=0):
    W, H = int(20.0 * ppu), int(7.0 * ppu)
    c = l3_swatch(W, H)
    ground = H - 1.6 * ppu
    d = ImageDraw.Draw(c)
    pieces = [("l3.plate", 3.1), ("l3.plank", 3.6), ("l3.plate", 4.08), ("l3.plate.hole", None), ("l3.plate.slick", 3.1)]
    x = 0.3 * ppu
    spans = []
    for key, wu in pieces:
        if key == "l3.plate.hole":
            a = anim(key)
            wu = a["size"][0]
            g0, g1 = a["gap"]
            d.rectangle((x, ground + 0.1 * ppu, x + g0 * ppu, H), fill=QUAY_FILL)
            d.rectangle((x + g1 * ppu, ground + 0.1 * ppu, x + wu * ppu, H), fill=QUAY_FILL)
            put3(c, key, 0, x, ground)
            spans.append((key, x, x + wu * ppu))
            x += wu * ppu
            continue
        d.rectangle((x, ground + 0.1 * ppu, x + wu * ppu, H), fill=QUAY_FILL)
        spans.append((key, x, x + wu * ppu))
        x = run_of(c, key, x, ground, wu, ppu)
    hk = [s_ for s_ in spans if s_[0] == "l3.plate.hole"][0]
    g0, g1 = anim("l3.plate.hole")["gap"]
    water_over(c, ground + 0.9 * ppu, int(hk[1] + g0 * ppu), int(hk[1] + g1 * ppu))
    k3 = spans[2]
    arc = frame("fx.plate_arc", f, ppu)
    if arc:
        im, ax, ay = arc
        xx = k3[1]
        while xx < k3[2] - 1:
            w_ = int(min(im.width, k3[2] - xx))
            comp(c, im.crop((0, 0, w_, im.height)), xx, ground - ay)
            xx += im.width
    put3(c, "l3.puddle", 0, spans[0][1] + 1.6 * ppu, ground + 0.03 * ppu)
    put3(c, "l3.puddle.small.live", f, spans[2][1] + 3.0 * ppu, ground + 0.03 * ppu)
    put3(c, "l3.puddle.small", 0, spans[4][1] + 1.8 * ppu, ground + 0.03 * ppu)
    put3(c, "hero.idle", 0, spans[1][1] + 1.8 * ppu, ground)
    put3(c, "rifleman.idle", 0, spans[2][1] + 1.5 * ppu, ground, flip=True)
    put3(c, "fx.bubbles", f, hk[1] + (g0 + g1) / 2 * ppu, ground + 0.9 * ppu)
    c.convert("RGB").save(os.path.join(L3_PREVIEW, "haz_quay_56.png"))
    x0 = int(spans[1][1] - 0.5 * ppu)
    c.crop((x0, H - PHONE3[1], x0 + PHONE3[0], H)).convert("RGB").save(os.path.join(L3_PREVIEW, "haz_quay_phone_56.png"))


def l3_stack(ppu=PPU3):
    W, H = PHONE3
    c = l3_swatch(W, H)
    ground = H - 0.55 * ppu
    ImageDraw.Draw(c).rectangle((0, ground + 0.1 * ppu, W, H), fill=QUAY_FILL)
    run_of(c, "l3.plate", 0.05 * ppu, ground, 15.0, ppu)
    x = 0.3 * ppu + 1.6 * ppu
    put3(c, "l3.container.a", 0, x, ground)
    top1 = anim("l3.container.a")["top"]
    put3(c, "l3.container.b", 0, x, ground - top1 * ppu)
    put3(c, "hero.idle", 0, x + 0.2 * ppu, ground - 2 * top1 * ppu)
    put3(c, "prop.rod", 0, x + 1.15 * ppu, ground - 2 * top1 * ppu)
    put3(c, "l3.container.c", 0, x + 3.3 * ppu, ground)
    xx = x + 4.9 * ppu
    for key, gap in (("l3.lamp", 0.9), ("l3.tyres", 0.85), ("l3.hatch", 1.35), ("l3.locker", 0.85), ("l3.vent", 0.8),
                     ("l3.capstan", 0.8), ("l3.bollard", 0.8)):
        a = anim(key)
        if not a:
            continue
        w = a["size"][0]
        xx += w / 2 * ppu
        put3(c, key, 0, xx, ground)
        xx += (w / 2 + 0.08) * ppu
    c.convert("RGB").save(os.path.join(L3_PREVIEW, "haz_stack_props_56.png"))


def l3_barge_preview(ppu=PPU3):
    W, H = PHONE3
    c = l3_swatch(W, H)
    b = anim("barge.body")
    if not b:
        return
    y_water = H - 1.3 * ppu
    bx = W / 2 - 1.0 * ppu
    g = frame("barge.gun", 0, ppu)
    if g:
        im, ax, ay = g
        R = int(np.hypot(im.width, im.height)) + 4
        cv = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        comp(cv, im, R - ax, R - ay)
        cv = rot_rgba(cv, 35, expand=False)
        comp(c, cv, bx + b["gun"][0] * ppu - R, y_water - b["gun"][1] * ppu - R)
    put3(c, "barge.body", 0, bx, y_water)
    water_over(c, y_water)
    put3(c, "fx.flak", 2, bx + 4.2 * ppu, y_water - 5.0 * ppu)
    put3(c, "fx.flak", 5, bx - 3.5 * ppu, y_water - 4.4 * ppu)
    put3(c, "proj.fbomb", 1, bx + 1.5 * ppu, y_water - 3.0 * ppu)
    c.convert("RGB").save(os.path.join(L3_PREVIEW, "haz_barge_56.png"))
    s = anim("barge.sink")
    cw, ch = int(7.0 * ppu), int(3.6 * ppu)
    Ws, Hs = cw * 4, ch * 2
    c = l3_swatch(Ws, Hs)
    for i in range(len(s["frames"])):
        x0, y0 = cw * (i % 4), ch * (i // 4)
        yw = y0 + ch - 0.7 * ppu
        sub = c.crop((x0, y0, x0 + cw, y0 + ch))
        put3(sub, "barge.sink", i, cw / 2, yw - y0)
        water_over(sub, yw - y0)
        c.paste(sub, (x0, y0))
    c.convert("RGB").save(os.path.join(L3_PREVIEW, "haz_barge_sink_strip_56.png"))


def l3_wave_preview(ppu=PPU3):
    a = anim("haz.wave")
    if not a:
        return
    W, H = PHONE3
    deck = H - 0.9 * ppu
    rail_x = 1.2 * ppu
    def scene(i):
        c = l3_swatch(W, H)
        water_over(c, deck + 0.6 * ppu, 0, int(rail_x))
        ImageDraw.Draw(c).rectangle((rail_x, deck + 0.1 * ppu, W, H), fill=QUAY_FILL)
        run_of(c, "l3.plate", rail_x, deck, (W - rail_x) / ppu + 0.2, ppu)
        t = tile3("l3.rail", 0, 2.1, ppu)
        if t:
            comp(c, t[0], rail_x - 0.9 * ppu - t[1], deck - t[2])
        if i is not None:
            put3(c, "haz.wave", i, rail_x, deck)
        put3(c, "l3.locker", 0, rail_x + 6.4 * ppu, deck)
        lk = anim("l3.locker")["deck"][0][2]
        put3(c, "hero.idle", 0, rail_x + 6.4 * ppu, deck - lk * ppu)
        put3(c, "rifleman.idle", 0, rail_x + 3.6 * ppu, deck, flip=True)
        return c
    frames = [scene(None).convert("RGB")] * 4 + [scene(i).convert("RGB") for i in range(len(a["frames"]))] + \
        [scene(None).convert("RGB")] * 4
    pal = frames[7].quantize(colors=255, method=Image.MEDIANCUT)
    q = [fr.quantize(palette=pal, dither=Image.FLOYDSTEINBERG) for fr in frames]
    q[0].save(os.path.join(L3_PREVIEW, "haz_wave.gif"), save_all=True, append_images=q[1:],
              duration=int(round(a["dur"] * 1000)), loop=0, disposal=1)
    strip = Image.new("RGB", (W * 4, H * 2))
    for i in range(8):
        strip.paste(scene(i).convert("RGB"), ((i % 4) * W, (i // 4) * H))
    strip.save(os.path.join(L3_PREVIEW, "haz_wave_strip_56.png"))


def l3_previews():
    os.makedirs(L3_PREVIEW, exist_ok=True)
    l3_attitudes()
    l3_attitudes(112, "haz_plane_attitudes_2x.png")
    l3_roll_preview()
    l3_moored()
    l3_quay()
    l3_stack()
    l3_barge_preview()
    l3_wave_preview()
    print("l3 previews ->", sorted(f for f in os.listdir(L3_PREVIEW) if f.startswith("haz_")))


L3_WANT = {
    "vehicles": {"plane.body": ["seat", "gunA", "gunB", "prop", "bay", "exhaust", "door", "deck", "waterline", "size"],
                 "plane.canopy": ["size"], "plane.hurt": ["size"], "plane.roll": ["degrees", "bust"],
                 "plane.prop": ["size"], "plane.skid": ["seat", "stand", "size"], "proj.fbomb": ["size"],
                 "barge.body": ["deck", "mount", "gun", "waterline", "size"], "barge.gun": ["muzzles", "foot", "size"],
                 "barge.sink": []},
    "hazards": {"l3.plate": ["slice", "tile", "top", "inset"], "l3.plate.slick": ["slice", "tile", "top", "inset"],
                "l3.plank": ["slice", "tile", "top", "inset"], "l3.plate.hole": ["gap", "deck", "top"],
                "fx.plate_arc": ["tile"], "l3.puddle": ["size"], "l3.puddle.live": [], "l3.puddle.small": ["size"],
                "fx.bubbles": [], "l3.container.a": ["deck", "size"], "l3.container.b": ["deck", "size"],
                "l3.container.c": ["deck", "size"], "l3.container.broken": ["size"], "prop.rod": ["tip", "size"],
                "prop.rod.lying": ["tip"], "prop.rod.spin": ["tips"], "l3.tyres": ["deck", "size"],
                "l3.hatch": ["deck", "size"], "l3.locker": ["deck", "size"], "l3.vent": ["size", "tie"],
                "l3.capstan": ["size"], "l3.rail": ["slice", "tile"], "l3.bollard": ["size"],
                "l3.lamp": ["lamp", "size"], "l3.hook": ["eye"], "l3.chain": ["tile"],
                "l3.load": ["deck", "hang", "size"], "haz.wave": ["size"], "fx.flak": []},
}
L3_FRAMES = {"plane.roll": 8, "plane.prop": 4, "proj.fbomb": 4, "barge.sink": 8, "fx.flak": 8, "haz.wave": 8,
             "prop.rod.spin": 4}


def l3_check():
    other = set()
    for d in (os.path.join(DATA, "atlas"), L2_DATA):
        for fn in os.listdir(d):
            if fn.endswith(".json"):
                other |= set(json.load(open(os.path.join(d, fn))).get("anims", {}))
    bad = []
    for fname, want in L3_WANT.items():
        p = os.path.join(L3_DATA, fname + ".json")
        if not os.path.exists(p):
            bad.append(f"{fname}.json missing")
            continue
        j = json.load(open(p))
        for name, sz in j["sheets"].items():
            f = os.path.join(OUT, "atlas", name + ".webp")
            if not os.path.exists(f) or Image.open(f).size != (sz["w"], sz["h"]):
                bad.append(f"sheet {name} missing or not {sz}")
        for key, fields in want.items():
            a = j["anims"].get(key)
            if not a:
                bad.append(f"{key} missing")
                continue
            sz = j["sheets"][a["sheet"]]
            for x, y, w, h, ax, ay in a["frames"]:
                if x < 0 or y < 0 or x + w > sz["w"] or y + h > sz["h"]:
                    bad.append(f"{key} frame outside its sheet")
            for fld in fields:
                if a.get(fld) in (None, [], ""):
                    bad.append(f"{key} has no {fld}")
            if key in L3_FRAMES and len(a["frames"]) != L3_FRAMES[key]:
                bad.append(f"{key} has {len(a['frames'])} frames, want {L3_FRAMES[key]}")
        for key in j["anims"]:
            if key in other:
                bad.append(f"{key} is a level-1 or level-2 key")
    print("l3 check:", "OK" if not bad else bad)
    return not bad


def l3_main(todo):
    if "vehicles" in todo:
        pack_l3_vehicles()
    if "hazards" in todo:
        pack_l3_hazards()
    _atlas.clear()
    _sheets.clear()
    if "preview" in todo:
        l3_previews()
    l3_check()


L4_DATA = os.path.join(DATA, "atlas", "l4")
L4_ATLAS = os.path.join(OUT, "atlas", "l4")
L4_PREVIEW = os.path.join(PREVIEW, "l4")
K14_PATH = os.path.join(ROOT, "concept", "14-foundry-keyframe.png")
K14_HALL = (1170, 330, 1960, 700)
PPU4 = 56
PHONE4 = (844, 390)
HOT_RAMP = ((0.0, (110, 18, 8)), (0.3, (205, 58, 14)), (0.55, (250, 128, 26)), (0.8, (255, 204, 84)),
            (1.0, (255, 250, 222)))
HALO = (255, 132, 40)
COLD = (112, 128, 140)


def l4_paths():
    m = {}
    for fn in ("l4_haz_base", "l4_haz_states"):
        p = os.path.join(ROOT, "tools", "specs", fn + ".json")
        if os.path.exists(p):
            for j in json.load(open(p)):
                m[j["name"]] = os.path.join(ROOT, j["out"])
    return m


L4_PATHS = l4_paths()


def have4(name):
    return name in L4_PATHS and os.path.exists(L4_PATHS[name])


def load4(name):
    return clean_cutout(Image.open(L4_PATHS[name]).convert("RGBA")) if have4(name) else None


def l4_write(fname, groups):
    os.makedirs(L4_ATLAS, exist_ok=True)
    os.makedirs(L4_DATA, exist_ok=True)
    anims, sheets, order = {}, {}, []
    for sheet, maxw, items in groups:
        if not items:
            continue
        sh = Sheet("l4/" + sheet, maxw)
        for it in items:
            sh.add(*it[:5], it[5])
            order.append(it[0])
        sheets["l4/" + sheet] = sh.pack(anims)
    anims = {k: anims[k] for k in order if k in anims}
    def py(o):
        if isinstance(o, dict):
            return {k: py(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [py(v) for v in o]
        if isinstance(o, np.generic):
            return o.item()
        return o
    json.dump(py({"sheets": sheets, "anims": anims}), open(os.path.join(L4_DATA, fname + ".json"), "w"), indent=1)
    print(f"l4/{fname}", sheets, list(anims))


def gr4(im, key, zone="4A"):
    return grade(im, "prop", zone=zone, name=key)


def l4_swatch(W, H):
    k = Image.open(K14_PATH).convert("RGBA").crop(K14_HALL)
    k = k.resize((int(round(k.width * H / k.height)), H), Image.LANCZOS)
    if k.width >= W:
        x0 = (k.width - W) // 2
        return k.crop((x0, 0, x0 + W, H))
    return _xfade_tile(k, W, H, 60)


def hsv_arr(a):
    mx, mn = a.max(-1), a.min(-1)
    d = mx - mn
    s = np.where(mx > 1e-4, d / np.maximum(mx, 1e-4), 0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.zeros_like(mx)
    nz = d > 1e-5
    rm = nz & (mx == r)
    gm = nz & (mx == g) & ~rm
    bm = nz & ~rm & ~gm
    h[rm] = ((g - b)[rm] / d[rm]) % 6
    h[gm] = (b - r)[gm] / d[gm] + 2
    h[bm] = (r - g)[bm] / d[bm] + 4
    return h * 60.0, s, mx


def cool_rust(im, k=0.85):
    a = np.asarray(im).astype(np.float32) / 255.0
    rgb = a[..., :3]
    h, s, v = hsv_arr(rgb)
    warm = np.clip(1 - np.abs(((h + 180) % 360 - 180) - 25) / 40, 0, 1) * np.clip((s - 0.12) / 0.15, 0, 1)
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    cold = np.array(COLD, np.float32) / 255.0
    cold_at = cold[None, None, :] * (lum / (cold @ np.array([0.299, 0.587, 0.114], np.float32)))[..., None]
    grey = lum[..., None] * np.ones(3, np.float32)
    tgt = grey * (1 - 0.5) + np.clip(cold_at, 0, 1) * 0.5
    w = (warm * k)[..., None]
    a[..., :3] = rgb * (1 - w) + tgt * w
    return Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8))


def halo(im, r_px, strength=0.55, col=HALO):
    from PIL import ImageFilter
    a = np.asarray(im).astype(np.float32)
    pad = int(2.5 * r_px)
    big = np.zeros((a.shape[0] + 2 * pad, a.shape[1] + 2 * pad, 4), np.float32)
    big[pad:-pad, pad:-pad] = a
    al = Image.fromarray(big[..., 3].astype(np.uint8)).filter(ImageFilter.GaussianBlur(r_px))
    g = np.asarray(al).astype(np.float32) * strength
    out = np.zeros_like(big)
    out[..., :3] = col
    out[..., 3] = np.clip(g * 1.6, 0, 255)
    base = Image.fromarray(out.astype(np.uint8))
    base.alpha_composite(Image.fromarray(big.astype(np.uint8)))
    return base, pad


RING_COL = (226, 244, 255)


def magnet_rings(n=6, W_u=1.8, H_u=2.4, rings=3):
    from PIL import ImageFilter
    W, H = int(round(W_u * PPM)), int(round(H_u * PPM))
    gap = H / rings
    out = []
    rng = np.random.default_rng(14)
    streaks = [(rng.uniform(0.15, 0.85), rng.uniform(0, 1), rng.uniform(0.12, 0.3)) for _ in range(9)]
    for f in range(n):
        ss = 3
        big = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(big)
        col = np.zeros((H, W), np.float32)
        xs = (np.arange(W) - W / 2) / (W / 2)
        ys = np.arange(H) / H
        prof = np.clip(1 - xs ** 2, 0, 1) ** 1.5
        col += prof[None, :] * (0.16 * (1 - 0.6 * ys))[:, None]
        for x0, y0, ln in streaks:
            yy = ((y0 - f / n * (1.0 / rings)) % 1.0) * H
            cx = int(x0 * W)
            y_a, y_b = int(max(0, yy - ln * H / 2)), int(min(H, yy + ln * H / 2))
            if y_b > y_a:
                t = np.linspace(0, np.pi, y_b - y_a)
                col[y_a:y_b, max(0, cx - 2):cx + 3] += (0.14 * np.sin(t))[:, None]
        sh = np.zeros((H, W, 4), np.float32)
        sh[..., :3] = RING_COL
        sh[..., 3] = np.clip(col, 0, 1) * 255
        shim = Image.fromarray(sh.astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
        for k in range(rings + 1):
            y = H - ((k + f / n) * gap) % (H + 1e-6)
            t = y / H
            fade = min(1.0, (1 - t) / 0.18) * min(1.0, t / 0.12)
            if fade <= 0:
                continue
            rx = (0.36 + 0.12 * t) * W_u * PPM * 0.95
            ry = 0.16 * PPM * (0.8 + 0.4 * t)
            cx = W / 2
            lw = 6
            for half, al in (("back", 0.45), ("front", 1.0)):
                a8 = int(255 * fade * al)
                box = [(cx - rx) * ss, (y - ry) * ss, (cx + rx) * ss, (y + ry) * ss]
                if half == "back":
                    d.arc(box, 180, 360, fill=RING_COL + (a8,), width=lw * ss)
                else:
                    d.arc(box, 0, 180, fill=RING_COL + (a8,), width=lw * ss)
        rings_im = resize_rgba(big, 1.0 / ss)
        glow = rings_im.filter(ImageFilter.GaussianBlur(5))
        ga = np.asarray(glow).astype(np.float32)
        ga[..., 3] *= 0.7
        fr = shim.copy()
        fr.alpha_composite(Image.fromarray(ga.astype(np.uint8)))
        fr.alpha_composite(rings_im)
        out.append(fr)
    return out, (W / 2, 0.0)


def drip_frames(n=4):
    from PIL import ImageFilter
    W, H = int(0.34 * PPM), int(0.62 * PPM)
    drops = []
    for f in range(n):
        ss = 4
        big = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(big)
        cx, cy = W / 2, H * 0.68
        r = 0.055 * PPM * (1 + 0.06 * np.sin(f / n * 2 * np.pi))
        ln = 0.3 * PPM * (1 + 0.1 * np.cos(f / n * 2 * np.pi))
        for k, (col, sc) in enumerate(((HOT_RAMP[2][1], 1.0), (HOT_RAMP[3][1], 0.7), (HOT_RAMP[4][1], 0.4))):
            rr = r * sc
            d.ellipse([(cx - rr) * ss, (cy - rr) * ss, (cx + rr) * ss, (cy + rr) * ss], fill=col + (255,))
            d.polygon([((cx - rr * 0.8) * ss, (cy - rr * 0.3) * ss), ((cx + rr * 0.8) * ss, (cy - rr * 0.3) * ss),
                       (cx * ss, (cy - ln * sc) * ss)], fill=col + (255 if k else 200,))
        im = resize_rgba(big, 1.0 / ss)
        g = im.filter(ImageFilter.GaussianBlur(7))
        ga = np.asarray(g).astype(np.float32)
        ga[..., :3] = HALO
        ga[..., 3] *= 0.9
        fr = Image.fromarray(ga.astype(np.uint8))
        fr.alpha_composite(im)
        drops.append(fr)
    Ws, Hs = int(0.7 * PPM), int(0.3 * PPM)
    spots = []
    for f in range(n):
        p = 0.75 + 0.25 * np.sin(f / n * 2 * np.pi)
        yy, xx = np.mgrid[0:Hs, 0:Ws].astype(np.float32)
        e = ((xx - Ws / 2) / (Ws * 0.42)) ** 2 + ((yy - Hs * 0.62) / (Hs * 0.2)) ** 2
        core = np.clip(1 - e, 0, 1)
        glow = np.exp(-e * 1.2) * 0.55 * p
        t = np.clip(core * 1.3 * p, 0, 1)
        rgb = _ramp(0.35 + 0.65 * t, HOT_RAMP)
        a = np.zeros((Hs, Ws, 4), np.float32)
        a[..., :3] = rgb * (core[..., None] > 0) + np.array(HALO, np.float32) * (core[..., None] <= 0)
        a[..., 3] = np.clip(np.maximum(core * 255, glow * 255), 0, 255)
        spots.append(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    return drops, (W / 2, H * 0.68), spots, (Ws / 2, Hs * 0.62)


def cut_rows(im, n, y_lo, y_hi, k=8, at=None):
    o, a = cut_cols(im.transpose(Image.TRANSPOSE), n, y_lo, y_hi, k=k, at=at)
    return o.transpose(Image.TRANSPOSE), a


def insert_rows(im, y0, y1, reps, k=6):
    P = premul(im)
    parts = [P[:y1]] + [P[y0:y1].copy() for _ in range(reps)] + [P[y1:]]
    w = ((np.arange(k) + 0.5) / k)[:, None, None]
    for j in range(1, len(parts) - 1):
        parts[j][:k] = P[y1:y1 + k] * (1 - w) + parts[j][:k] * w
    return unpremul(np.concatenate(parts, axis=0))


def row_period(im, x0, x1, y0, y1, lo, hi):
    return period(im.crop((x0, y0, x1, y1)).transpose(Image.TRANSPOSE), lo, hi)


def take(im, bb, pad=4):
    return im.crop((bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad))


def simplify(pts, tol):
    if len(pts) < 3:
        return pts
    a, b = np.array(pts[0]), np.array(pts[-1])
    d = b - a
    n = np.hypot(*d) or 1.0
    dist = [abs(d[0] * (p[1] - a[1]) - d[1] * (p[0] - a[0])) / n for p in pts[1:-1]]
    i = int(np.argmax(dist)) + 1
    if dist[i - 1] > tol:
        return simplify(pts[:i + 1], tol)[:-1] + simplify(pts[i:], tol)
    return [pts[0], pts[-1]]


def walk_line(o, ax, ay, open_u=0.22, close_u=0.3, tol_u=0.05):
    m = solid(o, 128, 3)
    t = tops(m)
    h = np.where(t >= 0, ay - t, 0).astype(np.float32)
    h = ndimage.grey_opening(h, size=max(3, int(open_u * PPM)))
    h = ndimage.grey_closing(h, size=max(3, int(close_u * PPM)))
    h = ndimage.gaussian_filter1d(h, 4)
    cols = np.nonzero(h > 0.04 * PPM)[0]
    pts = [((x - ax) / PPM, h[x] / PPM) for x in range(int(cols.min()), int(cols.max()) + 1)]
    pts = simplify(pts, tol_u)
    pts = [[round(float(x), 3), round(max(0.0, float(y)), 3)] for x, y in pts]
    pts[0][1] = pts[-1][1] = 0.0 if pts[0][1] < 0.12 else pts[0][1]
    return pts


def max_slope(pts):
    return max((np.degrees(np.arctan2(abs(b[1] - a[1]), max(1e-6, b[0] - a[0]))) for a, b in zip(pts, pts[1:])),
               default=0.0)


def hot_core(im, body=None, k=0.72):
    a = np.asarray(im).astype(np.float32) / 255.0
    al = a[..., 3]
    m = (al > 0.75) if body is None else body
    d = ndimage.distance_transform_edt(m)
    d = np.clip(d / max(1.0, np.percentile(d[m], 90)), 0, 1) if m.any() else d
    lum = a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    lo, hi = (np.percentile(lum[m], 5), np.percentile(lum[m], 95)) if m.any() else (0, 1)
    ln = np.clip((lum - lo) / max(1e-3, hi - lo), 0, 1)
    t = np.clip(0.3 + 0.5 * d + 0.4 * (ln - 0.5), 0, 1)
    rgb = _ramp(t, HOT_RAMP) / 255.0
    w = (m.astype(np.float32) * k)[..., None]
    w = ndimage.gaussian_filter(w[..., 0], 1.2)[..., None]
    a[..., :3] = a[..., :3] * (1 - w) + rgb * w
    return Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8))


def cool_frames(hot, cold, ts, body):
    H_, C_ = premul(hot), premul(cold)
    d = ndimage.distance_transform_edt(body)
    d = np.clip(d / max(1.0, d.max()), 0, 1)
    ha = np.asarray(hot).astype(np.float32) / 255.0
    lum = ha[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    T0 = np.clip((lum - 0.25) / 0.7, 0, 1)
    inside = body[..., None].astype(np.float32)
    out = []
    for t in ts:
        c = np.clip(t * 1.7 - 0.7 * d, 0, 1)
        glow = _ramp(T0 * (1 - 0.85 * c), HOT_RAMP) / 255.0
        w = np.clip((c - 0.55) / 0.45, 0, 1)
        w = (w * w * (3 - 2 * w))[..., None]
        g = np.concatenate([glow * ha[..., 3:4], ha[..., 3:4]], -1)
        mix = g * (1 - w) + C_ * w
        halo_ = H_ * (1 - inside) * (1 - t) ** 1.6
        out.append(unpremul(mix * inside + halo_))
    return out


HEAPS = (("l4.heap.a", "heap_a", 8.0, 2.0), ("l4.heap.b", "heap_b", 7.5, 2.4), ("l4.heap.c", "heap_c", 7.5, 2.8))
HEAP_SY = 1.22
PLATE = (2.4, 0.25)
SLAB = (1.8, 0.25)
INGOT = (1.4, 0.6)
DISC_W = 1.8
LEVER_H = 1.4
LEVER_TILT = 32.0
LEVER_PIVOT = (2065, 740)
LEVER_HOLE = (2766, 1133)
LEVER_CAP_R = 64
COMPACTOR_OPEN_H = 2.6
CAGE = (1.6, 1.8)
KENNEL = (1.4, 0.9)


def l4_heaps():
    items = []
    for key, name, W_u, H_u in HEAPS:
        if not have4(name):
            print("l4: no", name, "yet")
            continue
        im = load4(name)
        bb = mask_bbox(solid(im, 128))
        w0, h0 = bb[2] - bb[0], bb[3] - bb[1]
        sy = H_u * PPM / h0
        q = min(HEAP_SY, max(1.0, (w0 / h0) / (W_u / H_u)))
        sx = sy / q
        o = resize2(gr4(take(im, bb), key, "4A"), sx, sy)
        n = int(round(o.width - 8 * sx - W_u * PPM))
        cuts = []
        if n > 8:
            n1 = n // 2
            o, a1 = cut_cols(o, n1, int(0.2 * o.width), int(0.48 * o.width), k=10)
            o, a2 = cut_cols(o, n - n1, int(0.52 * o.width), int(0.8 * o.width), k=10)
            cuts = [a1, a2]
        ay = o.height - 4 * sy
        ax = o.width / 2
        walk = walk_line(o, ax, ay)
        ex = dict(size=[u(o.width - 8 * sx), H_u], walk=walk, slope=round(max_slope(walk), 1), material="steel",
                  sprite=[u(o.width), u(o.height)])
        print(f"  {key}: stretched {q:.2f} up, {n}px cut at {cuts}; walk {walk}; steepest {ex['slope']} deg")
        items.append([key, [o], [(ax, ay)], PPM, 0.1, ex])
    return items


def l4_steel():
    items = []
    if not have4("steel"):
        print("l4: no steel yet")
        return items
    im = load4("steel")
    hot_im = load4("steel_hot")
    isl = islands(im, grow=8)[:3]
    if hot_im is not None:
        hot_im, sh, iou = register(im, hot_im, "xcorr")
        print(f"  steel_hot registered by {sh}, overlap {iou:.3f}")
    for (bb, mk), (key, (W_u, H_u)) in zip(isl, (("l4.scrap.plate", PLATE), ("l4.slab", SLAB), ("l4.ingot", INGOT))):
        m = solid(only(im, mk), 128)
        cols = m[:, bb[0] + (bb[2] - bb[0]) // 5:bb[2] - (bb[2] - bb[0]) // 5].sum(axis=0)
        th = float(np.median(cols))
        sx = W_u * PPM / (bb[2] - bb[0])
        sy = H_u * PPM / th
        pad = 4 if key == "l4.scrap.plate" else 60
        box = (bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad)
        zone = "4A" if key == "l4.scrap.plate" else "4B"
        cold = gr4(only(im, mk).crop(box), key, zone)
        if key != "l4.scrap.plate":
            cold = cool_rust(cold)
        co = resize2(cold, sx, sy)
        ax = (bb[0] + bb[2]) / 2 - box[0]
        ax *= sx
        ay = (bb[3] - box[1]) * sy
        top = u(th * sy)
        half = W_u / 2
        if key == "l4.scrap.plate":
            items.append([key, [co], [(ax, ay)], PPM, 0.1,
                          dict(size=[W_u, top], deck=[[-half, half, top]], top=top, material="steel", magnetic=True)])
            continue
        ex = dict(size=[W_u, top], material="steel", magnetic=True)
        if key == "l4.slab":
            ex["grip"] = [0.0, round(top / 2, 3)]
        else:
            ex["deck"] = [[round(-half + 0.08, 3), round(half - 0.08, 3), top]]
            ex["top"] = top
        items.append([key + ".cold", [co], [(ax, ay)], PPM, 0.1, ex])
        if hot_im is None:
            continue
        hm = ndimage.binary_dilation(mk, iterations=int(pad * 0.9))
        hot = gr4(only(hot_im, hm).crop(box), key + ".hot", zone)
        ho = resize2(hot, sx, sy)
        body = solid(co, 128)
        ho = hot_core(ho, body)
        hx = dict(ex)
        hx.pop("deck", None)
        hx.pop("top", None)
        hx["hot"] = True
        items.append([key + ".hot", [ho], [(ax, ay)], PPM, 0.1, hx])
        if key == "l4.ingot":
            cf = cool_frames(ho, co, (1 / 3, 2 / 3), body)
            items.append(["l4.ingot.cooling", cf, [(ax, ay)] * 2, PPM, 3.0,
                          dict(size=[W_u, top], note="hot -> cold: the in-betweens at 1/3 and 2/3 of the 6 s cooling",
                               at=[round(1 / 3, 3), round(2 / 3, 3)])])
        print(f"  {key}: thickness {th:.0f}px, scale {sx:.4f} x {sy:.4f} (stretch {sx / sy:.2f} across)")
    return items


def l4_magnet():
    items = []
    if not have4("magnet"):
        print("l4: no magnet yet")
        return items
    im = load4("magnet")
    isl = islands(im, grow=8)
    (bb, mk) = isl[0]
    m = solid(only(im, mk), 128)
    wid = np.array([(np.nonzero(r)[0].max() - np.nonzero(r)[0].min() + 1) if r.any() else 0 for r in m])
    disc_w = float(np.percentile(wid[bb[1]:bb[3]], 99))
    s = DISC_W * PPM / disc_w
    o = resize_rgba(gr4(take(only(im, mk), bb), "l4.magnet", "4A"), s)
    ax, ay = ((bb[0] + bb[2]) / 2 - bb[0] + 4) * s, (bb[3] - bb[1] + 4) * s
    ring = np.nonzero(m[bb[1]:bb[1] + 6].any(axis=0))[0]
    hang = [u(((ring.min() + ring.max()) / 2 - bb[0] + 4) * s - ax), u(ay - 4 * s)]
    rows = np.nonzero(wid > 0.9 * disc_w)[0]
    disc_top = u((bb[3] - rows.min()) * s)
    items.append(["l4.magnet", [o], [(ax, ay)], PPM, 0.1,
                  dict(size=[DISC_W, u((bb[3] - bb[1]) * s)], hang=hang, face=[-DISC_W / 2, DISC_W / 2, 0.0],
                       disc=[DISC_W, disc_top], material="steel",
                       note="the chain (l4.chain, tiles up) hangs from `hang`; fx.magnet_rings hangs from the anchor")])
    print(f"  l4.magnet: scale {s:.4f}, hang {hang}, disc {disc_top} u thick")
    if len(isl) < 3:
        return items
    (sb, smk), (hb, hmk) = isl[1], isl[2]
    stand = gr4(only(im, smk).crop((sb[0] - 4, sb[1] - 4, sb[2] + 4, sb[3] + 4)), "l4.lever", "4A")
    handle = gr4(only(im, hmk).crop((hb[0] - 4, hb[1] - 4, hb[2] + 4, hb[3] + 4)), "l4.lever", "4A")
    px, py = LEVER_PIVOT[0] - (sb[0] - 4), LEVER_PIVOT[1] - (sb[1] - 4)
    hx, hy = LEVER_HOLE[0] - (hb[0] - 4), LEVER_HOLE[1] - (hb[1] - 4)
    reach = hy - 4
    s = LEVER_H * PPM / (reach + (sb[3] - LEVER_PIVOT[1]))
    st, hd = resize_rgba(stand, s), resize_rgba(handle, s)
    px, py, hx, hy = px * s, py * s, hx * s, hy * s
    R = int(np.hypot(hd.width, hd.height)) + 4
    cap = st.crop((int(px - LEVER_CAP_R * s), int(py - LEVER_CAP_R * s), int(px + LEVER_CAP_R * s) + 1,
                   int(py + LEVER_CAP_R * s) + 1))
    ca = np.asarray(cap).copy()
    yy, xx = np.mgrid[0:ca.shape[0], 0:ca.shape[1]]
    rr = np.hypot(xx - LEVER_CAP_R * s, yy - LEVER_CAP_R * s)
    ca[..., 3] = (ca[..., 3] * np.clip(LEVER_CAP_R * s - rr + 0.5, 0, 1)).astype(np.uint8)
    cap = Image.fromarray(ca)
    W, H = st.width + 2 * R, st.height + R
    ox, oy = R, R
    frames, knobs = [], []
    angles = [-LEVER_TILT, -LEVER_TILT / 2, 0.0, LEVER_TILT / 2, LEVER_TILT]
    for ang in angles:
        c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        c.alpha_composite(st, (ox, oy))
        hc = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        hc.alpha_composite(hd, (int(round(R - hx)), int(round(R - hy))))
        hr = rot_rgba(hc, -ang, expand=False)
        comp(c, hr, ox + px - R, oy + py - R)
        comp(c, cap, ox + px - LEVER_CAP_R * s, oy + py - LEVER_CAP_R * s)
        frames.append(c)
        kx, ky = 0.0, -(hy - 0.12 * PPM)
        a_ = np.radians(ang)
        knobs.append((kx * np.cos(a_) - ky * np.sin(a_), kx * np.sin(a_) + ky * np.cos(a_)))
    fr2, (cx0, cy0) = union_crop(frames, pad=3)
    ax = ox + st.width / 2 - cx0
    ay = oy + st.height - 4 * s - cy0
    pv = [u(ox + px - cx0 - ax), u(ay - (oy + py - cy0))]
    def kn(i):
        return [round(pv[0] + knobs[i][0] / PPM, 3), round(pv[1] - knobs[i][1] / PPM, 3)]
    size = [u(st.width - 8 * s), LEVER_H]
    base = dict(size=size, pivot=pv, material="steel")
    items.append(["l4.lever.off", [fr2[0]], [(ax, ay)], PPM, 0.1, dict(base, knob=kn(0), angle=-LEVER_TILT)])
    items.append(["l4.lever.on", [fr2[4]], [(ax, ay)], PPM, 0.1, dict(base, knob=kn(4), angle=LEVER_TILT)])
    items.append(["l4.lever.throw", fr2[1:4], [(ax, ay)] * 3, PPM, 0.06,
                  dict(base, knobs=[kn(i) for i in (1, 2, 3)], angles=angles[1:4], once=True,
                       note="off -> on; play backwards for on -> off")])
    print(f"  l4.lever: scale {s:.4f}, pivot {pv}, knobs off {kn(0)} on {kn(4)}")
    return items


def l4_compactor():
    if not have4("compactor"):
        print("l4: no compactor yet")
        return []
    im = load4("compactor")
    (fb, fmk), (jb, jmk) = islands(im, grow=8)[:2]
    m = solid(only(im, fmk), 128)
    xs = range(int(fb[0] + 0.62 * (fb[2] - fb[0])), int(fb[0] + 0.92 * (fb[2] - fb[0])))
    tops_, bots = [], []
    for x in xs:
        col = m[fb[1]:fb[3], x]
        filled = np.nonzero(col)[0]
        gaps = np.nonzero(np.diff(filled) > 20)[0]
        if len(gaps):
            g = gaps[np.argmax(np.diff(filled)[gaps])]
            tops_.append(fb[1] + filled[g] + 1)
            bots.append(fb[1] + filled[g + 1])
    beam_bot, bed_top = int(np.median(tops_)), int(np.median(bots))
    s = COMPACTOR_OPEN_H * PPM / (bed_top - beam_bot)
    midrows = m[beam_bot + 20:bed_top - 20]
    right_end = fb[2]
    solid_cols = np.nonzero(midrows.any(axis=0))[0]
    open_x0 = int(solid_cols.max()) + 1 if len(solid_cols) else fb[0]
    bed_rows = m[bed_top + 5:bed_top + 40]
    open_x1 = int(np.nonzero(bed_rows.any(axis=0))[0].max()) + 1
    o = resize_rgba(gr4(take(only(im, fmk), fb), "l4.compactor", "4A"), s)
    ax, ay = ((fb[0] + fb[2]) / 2 - fb[0] + 4) * s, (fb[3] - fb[1] + 4) * s
    X = lambda x: u((x - fb[0] + 4) * s - ax)
    Y = lambda y: u(ay - (y - fb[1] + 4) * s)
    mo = solid(o, 128, 3)
    tp = tops(mo)
    top_beam = [X(open_x0), X(open_x1)]
    deck_top = u(ay - np.median(tp[int((open_x0 - fb[0] + 4) * s):int((open_x1 - fb[0] + 4) * s)]))
    jm = solid(only(im, jmk), 128)
    js = COMPACTOR_OPEN_H * PPM / (jb[3] - jb[1])
    jo = resize_rgba(gr4(take(only(im, jmk), jb), "l4.compactor.jaw", "4A"), js)
    right = np.array([np.nonzero(r)[0].max() if r.any() else -1 for r in jm[jb[1]:jb[3]]])
    face_x = float(np.percentile(right[right > 0], 60))
    jax, jay = (face_x - jb[0] + 4) * js, (jb[3] - jb[1] + 4) * js
    left = np.array([np.nonzero(r)[0].min() if r.any() else -1 for r in jm[jb[1]:jb[3]]])
    plate_back = float(np.percentile(left[left > 0], 70))
    jaw_thick = u((face_x - plate_back) * js)
    jaw_open = round(X(open_x0) + jaw_thick, 3)
    items = [["l4.compactor", [o], [(ax, ay)], PPM, 0.1,
              dict(size=[u((fb[2] - fb[0]) * s), u((fb[3] - fb[1]) * s)],
                   opening=[X(open_x0), X(open_x1), Y(bed_top), Y(beam_bot)], bed=Y(bed_top),
                   deck=[[top_beam[0], top_beam[1], deck_top], [X(open_x0), X(open_x1), Y(bed_top)]],
                   jawOpen=jaw_open, jawShut=X(open_x1), jaw="l4.compactor.jaw", material="steel",
                   note="draw the jaw behind the frame; its face runs from jawOpen to jawShut along the bed")],
             ["l4.compactor.jaw", [jo], [(jax, jay)], PPM, 0.1,
              dict(size=[u((jb[2] - jb[0]) * js), COMPACTOR_OPEN_H], face=[[0.0, 0.0], [0.0, COMPACTOR_OPEN_H]],
                   thick=jaw_thick, origin="face", material="steel")]]
    print(f"  l4.compactor: scale {s:.4f}; opening {items[0][5]['opening']} (w {round(X(open_x1) - jaw_open, 2)} "
          f"clear with the jaw open); jaw scale {js:.4f}, {jaw_thick} u thick")
    return items


def l4_cage():
    if not have4("cage"):
        print("l4: no cage yet")
        return []
    im = load4("cage")
    m = solid(im, 128)
    bb = mask_bbox(m)
    wid = np.array([(np.nonzero(r)[0].max() - np.nonzero(r)[0].min() + 1) if r.any() else 0 for r in m])
    rows = np.nonzero(wid > 0.85 * wid.max())[0]
    box_top, box_bot = int(rows.min()), bb[3]
    cols = np.nonzero(m[box_top:box_bot].any(axis=0))[0]
    bx0, bx1 = int(cols.min()), int(cols.max()) + 1
    sy = CAGE[1] * PPM / (box_bot - box_top)
    sx = CAGE[0] * PPM / (bx1 - bx0)
    sx = min(max(sx, sy * 0.9), sy * 1.1)
    pad = 4
    op = None
    if have4("cage_open"):
        op, sh, iou = register(im, load4("cage_open"), "xcorr")
        print(f"  cage_open registered by {sh}, overlap {iou:.3f}")
        ob = mask_bbox(solid(op, 128))
        bb = (min(bb[0], ob[0]), min(bb[1], ob[1]), max(bb[2], ob[2]), max(bb[3], ob[3]))
    box = (bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad)
    shut = gr4(im.crop(box), "l4.cage", "4A")
    o = resize2(shut, sx, sy)
    ax, ay = ((bx0 + bx1) / 2 - box[0]) * sx, (box_bot - box[1]) * sy
    ring = np.nonzero(m[bb[1]:bb[1] + 6].any(axis=0))[0]
    hang = [u(((ring.min() + ring.max()) / 2 - box[0]) * sx - ax), u((box_bot - bb[1]) * sy)]
    mid = m[box_top:box_bot, bx0 + (bx1 - bx0) // 3:bx1 - (bx1 - bx0) // 3]
    full = np.nonzero(mid.all(axis=1))[0]
    rail_top = box_top + int(full[full > 0.6 * (box_bot - box_top)].min()) if len(full) else box_bot
    holes = np.nonzero((~m[box_top:rail_top, bx0 + (bx1 - bx0) // 3:bx1 - (bx1 - bx0) // 3]).any(axis=1))[0]
    floor_y = box_top + int(holes.max()) + 1 if len(holes) else rail_top
    deck = u((box_bot - floor_y) * sy)
    half = CAGE[0] / 2
    ex = dict(size=[u((bx1 - bx0) * sx), CAGE[1]], hang=hang, deck=[[round(-half + 0.12, 3), round(half - 0.12, 3), deck]],
              roof=[[-half, half, CAGE[1]]], material="steel", magnetic=True)
    items = [["l4.cage", [o], [(ax, ay)], PPM, 0.1, ex]]
    if op is not None:
        oo = resize2(gr4(op.crop(box), "l4.cage.open", "4A"), sx, sy)
        items.append(["l4.cage.open", [oo], [(ax, ay)], PPM, 0.1, dict(ex)])
    print(f"  l4.cage: scale {sx:.4f} x {sy:.4f}; hang {hang}; floor deck {deck} u")
    return items


def l4_kennel():
    if not (have4("kennel") and have4("kennel_open")):
        print("l4: no kennel yet")
        return []
    sh_ = load4("kennel")
    op, d_, iou = register(sh_, load4("kennel_open"), "xcorr")
    print(f"  kennel_open registered by {d_}, overlap {iou:.3f}")
    bb = mask_bbox(solid(sh_, 128))
    sx = KENNEL[0] * PPM / (bb[2] - bb[0])
    sy = KENNEL[1] * PPM / (bb[3] - bb[1])
    A, B = np.asarray(sh_).astype(np.float32), np.asarray(op).astype(np.float32)
    diff = np.abs(A[..., :3] - B[..., :3]).sum(-1) * (A[..., 3] > 128)
    dm = ndimage.binary_opening(diff > 120, iterations=4)
    dm = ndimage.binary_closing(dm, structure=np.ones((31, 1)))
    lab, n = ndimage.label(dm)
    dm = lab == 1 + int(np.argmax(ndimage.sum(dm, lab, range(1, n + 1))))
    dx0, dy0, dx1, dy1 = mask_bbox(dm)
    Bo = B.copy()
    reg_ = np.zeros(B.shape[:2], bool)
    reg_[dy0:dy1, dx0:dx1] = True
    lum = Bo[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    dark = reg_ & (lum < 40)
    tt = ((np.arange(B.shape[0]) - dy0) / max(1, dy1 - dy0))[:, None] * np.ones((1, B.shape[1]))
    shade = np.stack([16 + 10 * tt, 24 + 14 * tt, 34 + 18 * tt], -1)
    Bo[..., :3] = np.where(dark[..., None], np.maximum(Bo[..., :3], shade), Bo[..., :3])
    op = Image.fromarray(Bo.astype(np.uint8))
    box = (bb[0] - 4, bb[1] - 4, bb[2] + 4, bb[3] + 4)
    g_sh = gr4(sh_.crop(box), "l4.kennel", "4A")
    g_op = gr4(op.crop(box), "l4.kennel", "4A")
    Sa, Oa = premul(g_sh), premul(g_op)
    x0, y0, x1, y1 = dx0 - box[0], dy0 - box[1], dx1 - box[0], dy1 - box[1]
    frames = []
    for k in (1, 2, 3):
        f = Oa.copy()
        lift = int(round((y1 - y0) * k / 4))
        shutter = Sa[y0 + lift:y1, x0:x1]
        f[y0:y1 - lift, x0:x1] = shutter
        frames.append(unpremul(f))
    frames.append(unpremul(Oa))
    frames = [resize2(f, sx, sy) for f in frames]
    o = resize2(g_sh, sx, sy)
    ax, ay = (bb[2] - bb[0] + 8) / 2 * sx, (bb[3] - bb[1] + 4) * sy
    X = lambda x: u((x - box[0]) * sx - ax)
    Y = lambda y: u(ay - (y - box[1]) * sy)
    door = [X(dx0), X(dx1), Y(dy1), Y(dy0)]
    ex = dict(size=list(KENNEL), door=door, mouth=[round((door[0] + door[1]) / 2, 3), door[2]], material="steel")
    print(f"  l4.kennel: scale {sx:.4f} x {sy:.4f}; door {door}")
    return [["l4.kennel", [o], [(ax, ay)], PPM, 0.1, ex],
            ["l4.kennel.open", frames, [(ax, ay)] * 4, PPM, 0.09, dict(ex, once=True)]]


L4_CAP_T = 0.5
BELT_H = 0.5
BELT_FRAMES = 4
PRESS_W = 3.0
HEAD_DOWN, HEAD_UP = 2.2, 4.6
HEAD_T = 1.7
PRESS_ROD = (838, 1053, 858, 1020)
VALVE_WHEEL = 0.8
VALVE_AT = (303, 501)
NOZZLE_ROSE = 0.7
VENT_W = 1.0
RIVET_L = 0.3
CATWALK_RAIL = 1.0
STAIR = (2.0, 2.0)
LIFT_W = 3.2


def l4_floor():
    items = []
    if not have4("floor"):
        print("l4: no floor yet")
        return items
    fl = load4("floor")
    m = solid(fl, 128)
    x0, y0, x1, y1 = mask_bbox(m)
    s = L4_CAP_T * PPM / (y1 - y0)
    pad = 4
    box = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
    base = resize_rgba(gr4(fl.crop(box), "l4.floor", "4B"), s)
    P = period(base, int(0.4 * PPM), int(1.2 * PPM))
    fr, sl = three_slice([base], caps=(0.2, 1.0), tile=((P - 3) / PPM, (P + 3) / PPM))
    top = int(round(pad * s))
    ins = int(round(pad * s))
    items.append(["l4.floor", fr, [(ins, top)], PPM, 0.1,
                  dict(slice=sl["slice"], tile=sl["tile"], mid="tile", top=float(top), inset=[ins, ins],
                       material="steel", size=[u(fr[0].width - 2 * ins), L4_CAP_T], tileU=u(sl["tile"]))])
    print(f"  l4.floor: scale {s:.4f}, plate period {P}px, slices {sl}")
    if not (have4("floor_cracked") and have4("floor_hole")):
        return items
    cr, d1, i1 = register(fl, load4("floor_cracked"), "xcorr")
    ho, d2, i2 = register(fl, load4("floor_hole"), "xcorr")
    print(f"  floor_cracked registered by {d1} ({i1:.3f}), floor_hole by {d2} ({i2:.3f})")
    ha = np.asarray(ho).copy()
    _, hs, hv = _hsv(ha)
    near = np.zeros(ha.shape[1], bool)
    near[x0 + int(0.3 * (x1 - x0)):x0 + int(0.7 * (x1 - x0))] = True
    haze = (ha[..., 3] < 250) & (hs < 0.16) & (hv > 0.55) & near[None, :]
    ha[haze] = 0
    ha[..., 3] = np.where(near[None, :] & (ha[..., 3] < 60), 0, ha[..., 3])
    ho = Image.fromarray(ha)
    co = resize_rgba(gr4(cr.crop(box), "l4.floor.cracked", "4B"), s)
    hoo = resize_rgba(gr4(ho.crop(box), "l4.floor.hole", "4B"), s)
    ca = np.asarray(co).astype(np.float32) / 255.0
    h_, s_, v_ = hsv_arr(ca[..., :3])
    yel = (ca[..., 3] > 0.5) & (h_ > 35) & (h_ < 65) & (s_ > 0.5) & (v_ > 0.5)
    yc = np.nonzero(yel.sum(axis=0) > 2)[0]
    mid = (yc.min() + yc.max() + 1) / 2
    c0, c1 = int(round(mid - P / 2)), int(round(mid + P / 2))
    Pb, Pc, Ph = premul(base), premul(co), premul(hoo)
    mark = Pc[:, c0:c1]
    crk = np.concatenate([Pb[:, :c0], mark, mark[:, ::-1], Pb[:, c1:]], axis=1)
    mh = solid(hoo, 128)
    tp = tops(mh)
    g = np.nonzero((tp < 0) | (tp > top + 0.08 * PPM))[0]
    g = g[(g > sl["slice"][0]) & (g < hoo.width - sl["slice"][1])]
    g0, g1 = int(g.min()), int(g.max()) + 1
    gm = (g0 + g1) // 2
    L = int(round(gm - P / 2))
    core = np.concatenate([Ph[:, L:gm], np.zeros((Ph.shape[0], c1 - c0, 4), np.float32), Ph[:, gm:L + (c1 - c0)]],
                          axis=1)
    hol = np.concatenate([Pb[:, :c0], core, Pb[:, c1:]], axis=1)
    wd = crk.shape[1] - 2 * ins
    mark_u = [u(c0 - ins), u(c0 - ins + 2 * (c1 - c0))]
    gap_u = [u(c0 + (g0 - L) - ins), u(c0 + (g1 - L) + (c1 - c0) - ins)]
    items.append(["l4.floor.cracked", [unpremul(crk)], [(ins, top)], PPM, 0.1,
                  dict(top=float(top), inset=[ins, ins], material="steel", mark=mark_u, deck=[[0.0, u(wd), 0.0]],
                       size=[u(wd), L4_CAP_T], fixed=True, swap="l4.floor.hole")])
    items.append(["l4.floor.hole", [unpremul(hol)], [(ins, top)], PPM, 0.1,
                  dict(top=float(top), inset=[ins, ins], material="steel", gap=gap_u,
                       deck=[[0.0, gap_u[0], 0.0], [gap_u[1], u(hol.shape[1] - 2 * ins), 0.0]],
                       size=[u(hol.shape[1] - 2 * ins), L4_CAP_T], fixed=True)])
    print(f"  l4.floor.cracked: mark {mark_u} of {u(wd)}; l4.floor.hole: gap {gap_u} of {u(hol.shape[1] - 2 * ins)}")
    return items


def l4_belt():
    if not have4("belt"):
        print("l4: no belt yet")
        return []
    im = load4("belt")
    m0 = solid(im, 128, 0)
    bb = mask_bbox(body_mask(im, 5))
    t0 = tops(m0)
    xs = np.arange(int(bb[0] + 0.25 * (bb[2] - bb[0])), int(bb[0] + 0.75 * (bb[2] - bb[0])))
    vals, cnt = np.unique(t0[xs], return_counts=True)
    belt_src = int(vals[np.argmax(cnt)])
    ground_src = bb[3]
    s = BELT_H * PPM / (ground_src - belt_src)
    c = m0[belt_src - 14:belt_src - 4].any(axis=0)
    lab, n = ndimage.label(c)
    cx = sorted((np.nonzero(lab == i)[0].min() + np.nonzero(lab == i)[0].max()) / 2 for i in range(1, n + 1))
    period_src = float(np.median(np.diff(cx)))
    pad = 4
    out = resize_rgba(gr4(im.crop((bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad)), "l4.belt", "4B"), s)
    pc = period_src * s
    T_lo, T_hi = 2 * pc / PPM - 0.05, 2 * pc / PPM + 0.05
    sl_frames, sl = three_slice([out], caps=(0.3, 0.9), tile=(T_lo, T_hi))
    base = sl_frames[0]
    W, H = base.size
    T = sl["tile"]
    belt_row = (belt_src - bb[1] + pad) * s
    ground = (ground_src - bb[1] + pad) * s
    mb = solid(base, 128, 0)
    tb = tops(mb)
    flat = np.nonzero(np.abs(tb - belt_row) <= 2)[0]
    xl, xr = int(flat.min()), int(flat.max())
    n_cleat = max(1, int(round(T / pc)))
    p = T / n_cleat
    r0 = max(0, int(belt_row - 0.06 * PPM))
    r1 = int(belt_row + 0.07 * PPM)
    P = premul(base)
    Po = premul(out)
    xa = int(out.width / 2 - n_cleat * pc / 2)
    strip = belt_strip(Po, (r0, r1), xa, pc, n_cleat, T)
    frames = []
    k = 6
    for f in range(BELT_FRAMES):
        Q = P.copy()
        shift = f * p / BELT_FRAMES
        xx = np.arange(xl, xr + 1)
        src = (xx - xl - shift) % T
        i0 = np.floor(src).astype(int)
        fr_ = (src - i0)[None, :, None]
        band = strip[:, i0 % T] * (1 - fr_) + strip[:, (i0 + 1) % T] * fr_
        wgt = np.ones(len(xx))
        wgt[:k] = np.arange(1, k + 1) / (k + 1)
        wgt[-k:] = np.arange(k, 0, -1) / (k + 1)
        wgt = wgt[None, :, None] * np.minimum(1.0, (r1 - np.arange(r0, r1)) / 3.0)[:, None, None]
        Q[r0:r1, xl:xr + 1] = Q[r0:r1, xl:xr + 1] * (1 - wgt) + band * wgt
        frames.append(unpremul(Q))
    deck_row = float(belt_row)
    ex = {"slice": sl["slice"], "tile": T, "mid": "tile", "origin": "left", "top": round(deck_row, 1),
          "inset": [int(xl), int(W - 1 - xr)], "deck": [[u(xl), u(xr + 1), u(ground - deck_row)]],
          "deckY": u(ground - deck_row), "tileU": u(T), "loop": u(p), "dir": 1, "material": "steel",
          "size": [u(W), BELT_H], "sprite": [u(W), u(H)]}
    print(f"  l4.belt: scale {s:.4f}; cleats every {pc:.1f}px; tile {T}px = {u(T)} u ({n_cleat} cleats, loop {u(p)} u)")
    return [["l4.belt", frames, [(0.0, float(ground))] * len(frames), PPM, 0.125, ex]]


def l4_press():
    items = []
    if not have4("press"):
        print("l4: no press yet")
        return items
    im = load4("press")
    (fb, fmk) = islands(im, grow=8)[0]
    fr_im = only(im, fmk)
    rx0, rx1, ry0, ry1 = PRESS_ROD
    rod_src = fr_im.crop((rx0 - 6, ry0 + 30, rx1 + 6, ry0 + 110))
    a = np.asarray(fr_im).copy()
    a[ry0 + 4:ry1 + 8, rx0 - 8:rx1 + 8] = 0
    fr_im = Image.fromarray(a)
    m = solid(fr_im, 128)
    s = PRESS_W * PPM / (fb[2] - fb[0])
    yr = int(fb[1] + 0.7 * (fb[3] - fb[1]))
    lab, n = ndimage.label(m[yr])
    runs = sorted((np.nonzero(lab == i)[0].min(), np.nonzero(lab == i)[0].max() + 1) for i in range(1, n + 1))
    runs = [r for r in runs if r[1] - r[0] > 40]
    (lc0, lc1), (rc0, rc1) = runs[-2], runs[-1]
    house_bot = ry0
    per = row_period(fr_im, lc0, rc1, int(fb[1] + 0.5 * (fb[3] - fb[1])), int(fb[1] + 0.9 * (fb[3] - fb[1])), 60, 300)
    want = (HEAD_UP + 0.22) * PPM / s
    have_ = fb[3] - house_bot
    reps = max(0, int(np.ceil((want - have_) / per)))
    y_a = int(fb[1] + 0.55 * (fb[3] - fb[1]))
    st = insert_rows(fr_im, y_a, y_a + per, reps)
    grow = reps * per
    fb2 = (fb[0], fb[1], fb[2], fb[3] + grow)
    o = resize_rgba(gr4(take(st, fb2), "l4.press.frame", "4B"), s)
    ax, ay = ((fb[0] + fb[2]) / 2 - fb[0] + 4) * s, (fb2[3] - fb[1] + 4) * s
    X = lambda x: u((x - fb[0] + 4) * s - ax)
    rod_top = u((fb2[3] - house_bot) * s)
    mo = solid(o, 128)
    cx = int(((lc1 + rc0) / 2 - fb[0] + 4) * s)
    col = mo[:, cx]
    filled = np.nonzero(col)[0]
    gaps = np.nonzero(np.diff(filled) > 10)[0]
    g = gaps[np.argmax(np.diff(filled)[gaps])]
    throat = [X(lc1), X(rc0), u(ay - filled[g + 1]), u(ay - filled[g] - 1)]
    frame_h = u(ay - mask_bbox(mo)[1])
    items.append(["l4.press.frame", [o], [(ax, ay)], PPM, 0.1,
                  dict(size=[PRESS_W, frame_h], throat=throat, headDown=HEAD_DOWN, headUp=HEAD_UP, rodTop=rod_top,
                       columns=[[X(lc0), X(lc1)], [X(rc0), X(rc1)]], material="steel",
                       note="draw the head over the frame (it rides in front of the columns), the rod behind both")])
    rt = resize_rgba(gr4(rod_src, "l4.press.rod", "4B"), s)
    ra = np.asarray(rt).copy()
    kk = 4
    ra[:kk] = (ra[:kk].astype(np.float32) * 0.5 + ra[-kk:].astype(np.float32) * 0.5).astype(np.uint8)
    rt = Image.fromarray(ra)
    items.append(["l4.press.rod", [rt], [(rt.width / 2, float(rt.height))], PPM, 0.1,
                  dict(tile=u(rt.height), tilePx=rt.height, mid="tile", dir="up", size=[u(rt.width), u(rt.height)])])
    print(f"  l4.press.frame: scale {s:.4f}; columns stretched {reps} x {per}px; throat {throat}; rod top {rod_top}; "
          f"{frame_h} tall")
    if not have4("press_head"):
        return items
    hm = load4("press_head")
    hb = mask_bbox(solid(hm, 128))
    mh = solid(hm, 128)
    wid = np.array([(np.nonzero(r)[0].max() - np.nonzero(r)[0].min() + 1) if r.any() else 0 for r in mh])
    rows = np.nonzero(wid > 0.8 * wid.max())[0]
    blk_top, blk_bot = int(rows.min()), int(rows.max()) + 1
    hs = (X(rc1) - X(lc0)) * PPM / (hb[2] - hb[0])
    t_now = (blk_bot - blk_top) * hs
    need = HEAD_T * PPM - t_now
    y_a = int(blk_top + 0.28 * (blk_bot - blk_top))
    y_b = int(blk_top + 0.4 * (blk_bot - blk_top))
    reps_h = max(0, int(round(need / hs / (y_b - y_a))))
    hs_im = insert_rows(hm, y_a, y_b, reps_h, k=8) if reps_h else hm
    add = reps_h * (y_b - y_a)
    hb2 = (hb[0], hb[1], hb[2], hb[3] + add)
    ho = resize_rgba(gr4(take(hs_im, hb2), "l4.press.head", "4B"), hs)
    hax = ((hb[0] + hb[2]) / 2 - hb[0] + 4) * hs
    hay = (blk_top - hb[1] + 4) * hs
    midc = mh[:, hb[0] + (hb[2] - hb[0]) // 4:hb[2] - (hb[2] - hb[0]) // 4]
    face_bot = int(np.nonzero(midc.any(axis=1))[0].max()) + 1
    under = -u((face_bot + add - blk_top) * hs)
    collar = np.nonzero(mh[hb[1]:blk_top].any(axis=0))[0]
    socket = [u(((collar.min() + collar.max()) / 2 - hb[0] + 4) * hs - hax) if len(collar) else 0.0,
              u((blk_top - hb[1]) * hs)]
    half = u((hb[2] - hb[0]) * hs / 2)
    items.append(["l4.press.head", [ho], [(hax, hay)], PPM, 0.1,
                  dict(size=[u((hb[2] - hb[0]) * hs), -under], deck=[[-half + 0.06, half - 0.06, 0.0]], top=0.0,
                       under=under, socket=socket, origin="top", material="steel",
                       downUnder=round(HEAD_DOWN + under, 3), upUnder=round(HEAD_UP + under, 3))])
    print(f"  l4.press.head: scale {hs:.4f}; {reps_h} x {y_b - y_a}px added; face {under} u under its top: "
          f"{round(HEAD_DOWN + under, 3)} down, {round(HEAD_UP + under, 3)} up; socket {socket}")
    return items


def l4_bits():
    items = []
    if not have4("bits"):
        print("l4: no bits yet")
        return items
    im = load4("bits")
    isl = islands(im, grow=8)
    if len(isl) != 5:
        print("  bits: want 5 pieces, have", len(isl))
    (vb, vmk), (wb, wmk), (nb, nmk), (eb, emk), (rb, rmk) = isl[:5]
    ws = VALVE_WHEEL * PPM / max(wb[2] - wb[0], wb[3] - wb[1])
    body = only(im, vmk)
    a = np.asarray(body).copy()
    Rw = VALVE_WHEEL * PPM / ws / 2
    a[:, int(VALVE_AT[0] + Rw * 0.86):] = 0
    body = Image.fromarray(a)
    top_y = min(vb[1], int(VALVE_AT[1] - Rw))
    box = (min(vb[0], int(VALVE_AT[0] - Rw)) - 6, top_y - 6, max(vb[2], int(VALVE_AT[0] + Rw)) + 6, vb[3] + 4)
    bo = resize_rgba(gr4(body.crop(box), "l4.valve", "4B"), ws)
    wh = resize_rgba(gr4(take(only(im, wmk), wb), "l4.valve", "4B"), ws)
    hub = ((VALVE_AT[0] - box[0]) * ws, (VALVE_AT[1] - box[1]) * ws)
    fr = []
    for k in range(4):
        c = bo.copy()
        w_ = rot_rgba(wh, -22.5 * k, expand=True)
        comp(c, w_, hub[0] - w_.width / 2, hub[1] - w_.height / 2)
        fr.append(c)
    ax, ay = ((vb[0] + vb[2]) / 2 - box[0]) * ws, (vb[3] - box[1]) * ws
    items.append(["l4.valve", fr, [(ax, ay)] * 4, PPM, 0.07,
                  dict(size=[u((vb[2] - vb[0]) * ws), u(ay - (top_y - box[1]) * ws)],
                       wheel=[u(hub[0] - ax), u(ay - hub[1])], r=VALVE_WHEEL / 2, loop=True, material="steel",
                       note="frame 0 at rest; the 4 frames loop while it is turned (22.5 degrees each)")])
    ns = NOZZLE_ROSE * PPM / (nb[2] - nb[0])
    nm = solid(only(im, nmk), 128)
    no = resize_rgba(gr4(take(only(im, nmk), nb), "l4.nozzle", "4B"), ns)
    pcols = np.nonzero(nm[nb[1] + 10].astype(bool))[0]
    pxm = (pcols.min() + pcols.max() + 1) / 2
    nax, nay = (pxm - nb[0] + 4) * ns, 4 * ns
    items.append(["l4.nozzle", [no], [(nax, nay)], PPM, 0.1,
                  dict(size=[NOZZLE_ROSE, u((nb[3] - nb[1]) * ns)], mouth=[u(((nb[0] + nb[2]) / 2 - pxm) * ns),
                       -u((nb[3] - nb[1]) * ns)], origin="top", material="steel",
                       note="fx.quench hangs from `mouth`; l4.nozzle.pipe tiles up from the anchor")])
    pipe = gr4(only(im, nmk).crop((int(pcols.min()) - 4, nb[1] + 20, int(pcols.max()) + 5, nb[1] + 120)), "l4.nozzle", "4B")
    pt = resize_rgba(pipe, ns)
    items.append(["l4.nozzle.pipe", [pt], [(pt.width / 2, float(pt.height))], PPM, 0.1,
                  dict(tile=u(pt.height), tilePx=pt.height, mid="tile", dir="up", size=[u(pt.width), u(pt.height)])])
    es = VENT_W * PPM / (eb[2] - eb[0])
    eo = resize_rgba(gr4(take(only(im, emk), eb), "l4.vent", "4B"), es)
    eax, eay = (eb[2] - eb[0] + 8) / 2 * es, (eb[3] - eb[1] + 4) * es
    em = solid(eo, 128, 3)
    etop = u(eay - np.median(tops(em)[int(eo.width * 0.2):int(eo.width * 0.8)]))
    items.append(["l4.vent", [eo], [(eax, eay)], PPM, 0.1,
                  dict(size=[VENT_W, u((eb[3] - eb[1]) * es)], deck=[[-VENT_W / 2 + 0.04, VENT_W / 2 - 0.04, etop]],
                       top=etop, jet=[0.0, etop], material="steel", note="haz.steam stands on `jet`")])
    rs = RIVET_L * PPM / (rb[2] - rb[0])
    rv = take(only(im, rmk), rb).transpose(Image.FLIP_LEFT_RIGHT)
    ro = resize_rgba(gr4(rv, "proj.rivet", "4C"), rs)
    ro = hot_core(ro, solid(ro, 100), k=0.9)
    rh, pad_ = halo(ro, 5, 0.7)
    items.append(["proj.rivet", [rh], [(rh.width / 2, rh.height / 2)], PPM, 0.1,
                  dict(size=[RIVET_L, u((rb[3] - rb[1]) * rs)], origin="center", hot=True, dir=[1, 0])])
    print(f"  bits: wheel scale {ws:.4f}; nozzle {ns:.4f}; vent {es:.4f} (deck {etop}); rivet {rs:.4f}")
    return items


def l4_catwalk():
    if not have4("catwalk"):
        print("l4: no catwalk yet")
        return []
    im = load4("catwalk")
    m = solid(im, 128)
    bb = mask_bbox(m)
    cov = m[:, bb[0]:bb[2]].mean(axis=1)
    hi = cov > 0.85
    rows = np.nonzero(hi)[0]
    blocks = np.split(rows, np.nonzero(np.diff(rows) > 1)[0] + 1)
    deck_src = int(blocks[-1][0])
    rail_src = int(blocks[0][0]) if len(blocks) > 1 else int(np.nonzero(cov > 0.5)[0][0])
    s = CATWALK_RAIL * PPM / (deck_src - rail_src)
    o = resize_rgba(gr4(im.crop((bb[0] - 4, bb[1], bb[2] + 4, bb[3] + 4)), "l4.catwalk", "4B"), s)
    P = period(o.crop((0, int((rail_src - bb[1]) * s), o.width, int((deck_src - bb[1]) * s))), int(0.8 * PPM),
               int(2.2 * PPM))
    fr, sl = three_slice([o], caps=(0.2, 1.4), tile=((2 * P - 4) / PPM, (2 * P + 4) / PPM))
    top = (deck_src - bb[1]) * s
    ins = int(round(4 * s))
    base_ = u((bb[3] - deck_src) * s)
    return [["l4.catwalk", fr, [(ins, top)], PPM, 0.1,
             dict(slice=sl["slice"], tile=sl["tile"], mid="tile", top=round(top, 1), inset=[ins, ins],
                  railTop=CATWALK_RAIL, thick=base_, material="steel", tileU=u(sl["tile"]),
                  size=[u(fr[0].width - 2 * ins), u(fr[0].height)],
                  note="the hanger rods leave the sprite's top edge: hang it so that edge is off screen or under a beam")]]


def l4_stair_lift():
    items = []
    if not have4("stair_lift"):
        print("l4: no stair_lift yet")
        return items
    im = load4("stair_lift")
    (sb, smk), (lb, lmk) = islands(im, grow=8)[:2]
    sp = only(im, smk)
    def steel_of(a8, k):
        a = np.asarray(a8).astype(np.float32) / 255.0
        h_, s_, v_ = hsv_arr(a[..., :3])
        yellow = (h_ > 30) & (h_ < 65) & (s_ > 0.45) & (v_ > 0.45)
        m_ = (a[..., 3] > 0.5) & ~ndimage.binary_dilation(yellow, iterations=3)
        return ndimage.binary_opening(m_, structure=np.ones((k, k)))
    ms = steel_of(sp, 15)
    ts = tops(ms)
    rc = ts[int(sb[2] - 0.08 * (sb[2] - sb[0])):sb[2] - 4]
    land_src = float(np.median(rc[rc >= 0]))
    ss = STAIR[1] * PPM / (sb[3] - land_src)
    so = resize_rgba(gr4(take(sp, sb), "l4.stair", "4B"), ss)
    steel_m = steel_of(so, 3)
    t = tops(steel_m)
    ax, ay = 4 * ss, so.height - 4 * ss
    cols = np.nonzero(t >= 0)[0]
    W_ = (sb[2] - sb[0]) * ss
    xs = cols[(cols > ax + 0.08 * W_) & (cols < ax + 0.62 * W_)]
    hgt = (ay - t[xs]) / PPM
    xu = (xs - ax) / PPM
    k_, b_ = np.polyfit(xu, hgt, 1)
    land = STAIR[1]
    x_land = round(float((land - b_) / k_), 3)
    items.append(["l4.stair", [so], [(ax, ay)], PPM, 0.1,
                  dict(size=[u(W_), STAIR[1]], slope=[[0.0, round(float(b_), 3)], [x_land, land]],
                       angle=round(float(np.degrees(np.arctan(k_))), 1), deck=[[x_land, u(W_), land]],
                       origin="bottom_left", material="steel", railTop=u(ay - 4 * ss),
                       sprite=[u(so.width), u(so.height)])])
    print(f"  l4.stair: scale {ss:.4f}; slope {k_:.3f} ({np.degrees(np.arctan(k_)):.1f} deg) from {b_:.3f}; "
          f"landing {land} from x {x_land} to {u(W_)}")
    ls = LIFT_W * PPM / (lb[2] - lb[0])
    lo = resize_rgba(gr4(take(only(im, lmk), lb), "l4.lift", "4B"), ls)
    lm = solid(lo, 128, 3)
    lt = tops(lm)
    mid = lt[int(lo.width * 0.3):int(lo.width * 0.7)]
    vals, cnt = np.unique(mid[mid >= 0], return_counts=True)
    deck_row = int(vals[np.argmax(cnt)])
    lax, lay = lo.width / 2, float(deck_row)
    high = (lt >= 0) & (lt < deck_row - 0.1 * PPM)
    lab, n = ndimage.label(high)
    gates = []
    for i in range(1, n + 1):
        c = np.nonzero(lab == i)[0]
        if len(c) > 0.1 * PPM:
            gates.append([u(c.min() - lax), u(c.max() + 1 - lax), u(lay - lt[c].min())])
    half = LIFT_W / 2
    items.append(["l4.lift", [lo], [(lax, lay)], PPM, 0.1,
                  dict(size=[LIFT_W, u(lo.height - deck_row)], deck=[[-half + 0.05, half - 0.05, 0.0]], top=0.0,
                       gates=gates, origin="deck", material="steel", under=-u(lo.height - 4 * ls - deck_row))])
    print(f"  l4.lift: scale {ls:.4f}; gates {gates}")
    return items


LADLE = (2.4, 2.0)
LADLE_TRUNNION = (980, 900)
LADLE_TIP = (12.0, 24.0, 36.0)
POUR_W = 0.9
PUDDLE_W = 2.0
CHANNEL_T = 0.5
RACK_H = 1.6
WALL = (1.2, 3.2)
BRICK_L = 0.42
DOORS = (2.0, 5.0)


def _rot_pt(x, y, cx, cy, deg):
    a = np.radians(deg)
    dx, dy = x - cx, y - cy
    return cx + dx * np.cos(a) - dy * np.sin(a), cy + dx * np.sin(a) + dy * np.cos(a)


def l4_ladle():
    if not have4("ladle"):
        print("l4: no ladle yet")
        return []
    im = load4("ladle")
    m = solid(im, 128)
    bb = mask_bbox(m)
    sx = LADLE[0] * PPM / (bb[2] - bb[0])
    sy = LADLE[1] * PPM / (bb[3] - bb[1])
    sy = min(max(sy, sx * 0.94), sx * 1.06)
    o = resize2(gr4(take(im, bb), "l4.ladle", "4C"), sx, sy)
    tx, ty = (LADLE_TRUNNION[0] - bb[0] + 4) * sx, (LADLE_TRUNNION[1] - bb[1] + 4) * sy
    mo = solid(o, 128)
    up = mo[:int(o.height * 0.22)]
    rr = np.array([np.nonzero(r)[0].max() if r.any() else -1 for r in up])
    ly = int(np.argmax(rr))
    lip = (float(rr[ly]), float(ly) + 0.03 * PPM)
    t_rim = tops(mo)
    cols = np.nonzero(t_rim >= 0)[0]
    xl = cols.min() + 0.1 * (cols.max() - cols.min())
    xr = cols.min() + 0.66 * (cols.max() - cols.min())
    hangs0 = [(xl, float(t_rim[int(xl)])), (xr, float(t_rim[int(xr)]))]
    R = int(np.hypot(o.width, o.height)) + 8
    frames, hangs, lips = [], [], []
    for ang in (0.0,) + LADLE_TIP:
        c = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        c.alpha_composite(o, (int(round(R - tx)), int(round(R - ty))))
        frames.append(rot_rgba(c, -ang, expand=False) if ang else c)
        def P_(pt):
            x, y = _rot_pt(pt[0] - tx + R, pt[1] - ty + R, R, R, ang)
            return x, y
        hangs.append([P_(h) for h in hangs0])
        lips.append(P_(lip))
    fr2, (ox, oy) = union_crop(frames, pad=3)
    ax, ay = R - ox, R - oy
    U = lambda p: [u(p[0] - R), u(R - p[1])]
    tilts = (0.0,) + LADLE_TIP
    base = dict(size=list(LADLE), origin="trunnion", material="steel", hot=True)
    print(f"  l4.ladle: scale {sx:.4f} x {sy:.4f}; lip {[U(p) for p in lips]}")
    return [["l4.ladle", [fr2[0]], [(ax, ay)], PPM, 0.1, dict(base, hang=[U(h) for h in hangs[0]], lip=U(lips[0]),
                                                              tilt=0.0)],
            ["l4.ladle.tip", fr2[1:], [(ax, ay)] * 3, PPM, 0.33,
             dict(base, hangs=[[U(h) for h in hs] for hs in hangs[1:]], lips=[U(p) for p in lips[1:]],
                  tilts=list(LADLE_TIP), once=True, note="the 1.0 s warning: level -> tipped; the pour leaves lips[2]")]]


def gif4(name, min_area=80):
    fr = gif_frames(L4_PATHS[name])[0]
    return [smooth_gif(clean_frame(f.convert("RGBA"), min_area)) for f in fr]


def l4_pour():
    if not have4("pour"):
        print("l4: no pour yet")
        return []
    fr = gif4("pour")
    H0 = fr[0].height
    ms = [np.asarray(f)[..., 3] > 128 for f in fr]
    w_mid = np.median([m[int(0.2 * H0):int(0.5 * H0)].sum(axis=1).mean() for m in ms])
    cols = np.nonzero(np.any([m[int(0.2 * H0):int(0.5 * H0)].any(axis=0) for m in ms], axis=0))[0]
    cx = (cols.min() + cols.max() + 1) / 2
    s = POUR_W * PPM / w_mid
    gr_ = [grade(f, "fx", name="fx.pour") for f in fr]
    y0, y1 = int(0.12 * H0), int(0.5 * H0)
    hw = int(w_mid * 0.62)
    tiles = []
    k = 24
    for g in gr_:
        P_ = premul(g)[y0:y1 + k, int(cx - hw):int(cx + hw)]
        wt = ((np.arange(k) + 0.5) / k)[:, None, None]
        P_[:k] = P_[y1 - y0:y1 - y0 + k] * (1 - wt) + P_[:k] * wt
        tiles.append(resize_rgba(unpremul(P_[:y1 - y0]), s))
    tw, th = tiles[0].size
    ys = int(0.6 * H0)
    bot = max(mask_bbox(m)[3] for m in ms)
    sp = [g.crop((0, ys, g.width, bot + 2)) for g in gr_]
    spc, (ox, oy) = union_crop(sp, pad=3)
    spc = [resize_rgba(f, s) for f in spc]
    sax, say = (cx - ox) * s, (bot - ys - oy) * s
    join = u(say)
    return [["fx.pour", tiles, [(tw / 2, 0.0)] * 8, PPM, 0.07,
             dict(tile=u(th), tilePx=th, mid="tile", dir="down", loop=True, size=[POUR_W, u(th)], hot=True,
                  origin="top")],
            ["fx.pour.splash", spc, [(sax, say)] * 8, PPM, 0.07,
             dict(loop=True, join=join, size=[u(spc[0].width), u(spc[0].height)], hot=True,
                  note="the stream tiles down from the lip to `join` above the floor, where the splash takes over")]]


def l4_puddles():
    if not have4("puddles"):
        print("l4: no puddles yet")
        return []
    im = load4("puddles")
    (hb, hmk), (cb, cmk) = islands(im, grow=6)[:2]
    s = PUDDLE_W * PPM / (hb[2] - hb[0])
    pad = 40
    def crop(bb_, mk_, key):
        c = Image.new("RGBA", (hb[2] - hb[0] + 2 * pad, max(hb[3] - hb[1], cb[3] - cb[1]) + 2 * pad), (0, 0, 0, 0))
        p = only(im, mk_).crop((bb_[0], bb_[1], bb_[2], bb_[3]))
        if p.width != hb[2] - hb[0]:
            p = p.resize((hb[2] - hb[0], p.height), Image.LANCZOS)
        c.alpha_composite(p, (pad, c.height - pad - p.height))
        return gr4(c, key, "4C")
    hot = crop(hb, hmk, "fx.hot_puddle")
    cold = cool_rust(crop(cb, cmk, "fx.hot_puddle"))
    hot_s, cold_s = resize_rgba(hot, s), resize_rgba(cold, s)
    body = solid(cold_s, 128)
    hot_s = hot_core(hot_s, solid(hot_s, 128), k=0.5)
    hh, hp = halo(hot_s, 9, 0.6)
    cc = Image.new("RGBA", hh.size, (0, 0, 0, 0))
    cc.alpha_composite(cold_s, (hp, hp))
    bm = np.zeros((hh.height, hh.width), bool)
    bm[hp:hp + body.shape[0], hp:hp + body.shape[1]] = body
    mid = cool_frames(hh, cc, (0.4, 0.75), bm)
    fr = [hh] + mid + [cc]
    ax, ay = hh.width / 2, hp + hot_s.height - pad * s
    return [["fx.hot_puddle", fr, [(ax, ay)] * 4, PPM, 0.5,
             dict(size=[PUDDLE_W, u((hb[3] - hb[1]) * s)], states=["hot", "cooling", "cooling", "cold"], hot=True,
                  decal=True)]]


def l4_channel():
    if not have4("channel"):
        print("l4: no channel yet")
        return []
    im = load4("channel")
    m = solid(im, 128)
    x0, y0, x1, y1 = mask_bbox(m)
    s = CHANNEL_T * PPM / (y1 - y0)
    pad = 4
    base = resize_rgba(gr4(im.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad)), "l4.channel", "4C"), s)
    fr, sl = three_slice([base], caps=(0.2, 0.9), tile=(1.1, 1.5))
    f0 = fr[0]
    a = np.asarray(f0).astype(np.float32) / 255.0
    h_, s_, v_ = hsv_arr(a[..., :3])
    molten = (a[..., 3] > 0.5) & (h_ > 8) & (h_ < 62) & (s_ > 0.4) & (v_ > 0.55)
    molten = ndimage.binary_opening(molten, iterations=1)
    wm = ndimage.gaussian_filter(molten.astype(np.float32), 1.0)
    T = sl["tile"]
    L_, R_ = sl["slice"]
    xs = np.arange(f0.width)
    g = int(0.22 * PPM)
    frames = []
    rng = np.random.default_rng(4)
    ph = rng.uniform(0, 2 * np.pi, 3)
    for f in range(4):
        xm = np.where((xs >= L_) & (xs < f0.width - R_), (xs - L_) % T, xs % T).astype(np.float32)
        wave = (np.sin(2 * np.pi * (xm / T * 2 - f / 4) + ph[0]) * 0.6 +
                np.sin(2 * np.pi * (xm / T * 3 + f / 4) + ph[1]) * 0.4)
        k = (0.16 * wave)[None, :, None] * wm[..., None]
        b = a.copy()
        b[..., :3] = np.clip(b[..., :3] * (1 + k) + np.maximum(k, 0) * 0.35, 0, 1)
        im_ = Image.fromarray(np.clip(b * 255 + 0.5, 0, 255).astype(np.uint8))
        gl = np.zeros((f0.height + g, f0.width, 4), np.float32)
        src = ndimage.gaussian_filter(np.pad(molten.astype(np.float32), ((g, 0), (0, 0))), (8, 3))
        gl[..., :3] = HALO
        gl[..., 3] = np.clip(src * 255 * 0.75, 0, 255)
        c = Image.fromarray(gl.astype(np.uint8))
        c.alpha_composite(im_, (0, g))
        frames.append(c)
    top = int(round(pad * s)) + g
    ins = int(round(pad * s))
    return [["l4.channel", frames, [(ins, top)] * 4, PPM, 0.12,
             dict(slice=sl["slice"], tile=T, mid="tile", top=float(top), inset=[ins, ins], loop=True, hot=True,
                  material="molten", size=[u(f0.width - 2 * ins), CHANNEL_T], tileU=u(T),
                  note="death on foot; the walker wades it")]]


def l4_rack(slab):
    if not have4("rack_empty"):
        print("l4: no rack_empty yet")
        return []
    im = load4("rack_empty")
    m = solid(im, 128)
    bb = mask_bbox(m)
    s = RACK_H * PPM / (bb[3] - bb[1])
    o = resize_rgba(gr4(take(im, bb), "l4.rack", "4C"), s)
    ax, ay = (bb[2] - bb[0] + 8) / 2 * s, (bb[3] - bb[1] + 4) * s
    mo = solid(o, 128)
    lab, n = ndimage.label(mo[int(o.height * 0.1)])
    runs = sorted((np.nonzero(lab == i)[0].min(), np.nonzero(lab == i)[0].max() + 1) for i in range(1, n + 1))
    post = max(runs[:2], key=lambda r: r[1] - r[0]) if len(runs) >= 2 else runs[0]
    xc = int(post[1] + 0.07 * PPM)
    col = mo[:, xc]
    starts = [y for y in range(1, len(col)) if col[y] and not col[y - 1]]
    arms = starts[:3]
    slots = [[0.0, u(ay - y)] for y in arms]
    fr = []
    if slab is not None:
        sim, sax, say = slab
        for k in range(4):
            c = o.copy()
            for j, y in enumerate(arms):
                if j >= k:
                    comp(c, sim, ax - sax, y - say)
            fr.append(c)
    else:
        fr = [o]
    return [["l4.rack", fr, [(ax, ay)] * len(fr), PPM, 0.1,
             dict(size=[u((bb[2] - bb[0]) * s), RACK_H], slots=slots, slab="l4.slab.cold", material="steel",
                  note="frame k holds 3 - k slabs (taken from the top); or draw l4.slab.cold at `slots` over frame 3")]]


def l4_wall():
    items = []
    if not have4("wall"):
        print("l4: no wall yet")
        return items
    im = load4("wall")
    isl = islands(im, grow=6, min_frac=0.002)
    (wb, wmk) = isl[0]
    sx = WALL[0] * PPM / (wb[2] - wb[0])
    sy = WALL[1] * PPM / (wb[3] - wb[1])
    sx = max(sx, sy * 0.88)
    o = resize2(gr4(take(only(im, wmk), wb), "l4.wall", "4C"), sx, sy)
    ax, ay = (wb[2] - wb[0] + 8) / 2 * sx, (wb[3] - wb[1] + 4) * sy
    half = u((wb[2] - wb[0]) * sx / 2)
    ex = dict(size=[u((wb[2] - wb[0]) * sx), WALL[1]], deck=[[-half, half, WALL[1]]], material="brick")
    items.append(["l4.wall", [o], [(ax, ay)], PPM, 0.1, ex])
    if have4("wall_cracked"):
        cr = load4("wall_cracked")
        ci = islands(cr, grow=6, min_frac=0.002)
        cb_, cmk_ = ci[0]
        c2 = only(cr, cmk_)
        c2, d_, iou = register(only(im, wmk), c2, "bottom")
        print(f"  wall_cracked registered by {d_}, overlap {iou:.3f}")
        oc = resize2(gr4(take(c2, wb), "l4.wall.cracked", "4C"), sx, sy)
        items.append(["l4.wall.cracked", [oc], [(ax, ay)], PPM, 0.1, dict(ex)])
    bricks = sorted(isl[1:], key=lambda t: -(t[0][2] - t[0][0]))[:4]
    bricks = sorted(bricks, key=lambda t: t[0][0])
    if bricks:
        bs = BRICK_L * PPM / (bricks[0][0][2] - bricks[0][0][0])
        fr, an = [], []
        for bb_, mk_ in bricks:
            p = resize_rgba(gr4(take(only(im, mk_), bb_), "debris.brick", "4C"), bs)
            fr.append(p)
            an.append((p.width / 2, p.height / 2))
        items.append(["debris.brick", fr, an, PPM, 0.1,
                      dict(origin="center", size=[BRICK_L, u((bricks[0][0][3] - bricks[0][0][1]) * bs)],
                           note="four loose bricks: pick one per piece (frames are variants, not an animation)")])
    print(f"  l4.wall: {sx:.4f} x {sy:.4f}; {len(bricks)} bricks")
    return items


def l4_doors():
    if not have4("doors"):
        print("l4: no doors yet")
        return []
    im = load4("doors")
    bb = mask_bbox(solid(im, 128))
    sx = DOORS[0] * PPM / (bb[2] - bb[0])
    sy = DOORS[1] * PPM / (bb[3] - bb[1])
    sx = max(sx, sy * 0.9)
    srcs = [im]
    for n in ("doors_b1", "doors_b2", "doors_open"):
        if have4(n):
            r, d_, iou = register(im, load4(n), "xcorr")
            print(f"  {n} registered by {d_}, overlap {iou:.3f}")
            srcs.append(r)
    fr = [resize2(gr4(take(s_, bb), "l4.doors", "4C"), sx, sy) for s_ in srcs]
    ax, ay = (bb[2] - bb[0] + 8) / 2 * sx, (bb[3] - bb[1] + 4) * sy
    return [["l4.doors", fr, [(ax, ay)] * len(fr), PPM, 0.1,
             dict(size=[u((bb[2] - bb[0]) * sx), DOORS[1]], states=["whole", "buckled", "buckled2", "open"][:len(fr)],
                  material="steel", note="frame = punches taken (0-2); frame 3 when it bursts on the third")]]


def soften_flash(f, sx=26.0, sy=3.0, col=(255, 236, 190)):
    from PIL import ImageFilter
    a = np.asarray(f).astype(np.float32)
    al = a[..., 3]
    soft = ndimage.gaussian_filter(al, (sy, sx))
    soft = soft / max(1e-3, soft.max()) * 255
    out = np.zeros_like(a)
    out[..., :3] = col
    out[..., 3] = np.clip(soft * 1.1, 0, 255)
    return Image.fromarray(out.astype(np.uint8))


def fx_scale(frames, s, anchor_fn, sy=None):
    cr, (ox, oy) = union_crop(frames, pad=4)
    sy = sy or s
    out = [resize2(f, s, sy) for f in cr]
    ax, ay = anchor_fn(ox, oy)
    return out, (ax * s, ay * sy)


def l4_fx():
    items = []
    if have4("press_slam"):
        fr = gif4("press_slam")
        A = np.stack([np.asarray(f).astype(np.float32) for f in fr])
        always = (A[..., 3] > 128).all(axis=0)
        var = A[..., :3].std(axis=0).mean(-1)
        head = ndimage.binary_opening(always & (var < 40), iterations=3)
        head = largest(head, 5)
        hb = mask_bbox(head)
        head = ndimage.binary_dilation(head, iterations=6)
        cut = np.zeros_like(head)
        cut[:hb[3] - 6, hb[0] - 8:hb[2] + 8] = True
        cut |= head
        out = []
        for f in fr:
            a = np.asarray(f).copy()
            a[cut] = 0
            out.append(Image.fromarray(a))
        s = 2.6 * PPM / (hb[2] - hb[0])
        bot = max(mask_bbox(np.asarray(f)[..., 3] > 128)[3] for f in out if mask_bbox(np.asarray(f)[..., 3] > 128))
        g = [grade(f, "fx", name="fx.press_slam") for f in out]
        fs, (ax, ay) = fx_scale(g, s, lambda ox, oy: ((hb[0] + hb[2]) / 2 - ox, bot - oy))
        items.append(["fx.press_slam", fs, [(ax, ay)] * 8, PPM, 0.07,
                      dict(once=True, size=[u(fs[0].width), u(fs[0].height)], origin="floor",
                           note="anchor on the floor under the head's middle; dust rolls out both ways, sparks fall")])
        print(f"  fx.press_slam: head {hb} cut away, scale {s:.4f}")
    if have4("quench"):
        fr = gif4("quench")
        bbs = [mask_bbox(np.asarray(f)[..., 3] > 128) for f in fr]
        W0 = max(b[2] for b in bbs) - min(b[0] for b in bbs)
        top = min(b[1] for b in bbs)
        bot = max(b[3] for b in bbs)
        sy = 2.6 * PPM / (bot - top)
        sx = min(sy, 2.3 * PPM / W0)
        cx = (min(b[0] for b in bbs) + max(b[2] for b in bbs)) / 2
        g = [grade(f, "fx", name="fx.quench") for f in fr]
        fs, (ax, ay) = fx_scale(g, sx, lambda ox, oy: (cx - ox, top - oy), sy=sy)
        items.append(["fx.quench", fs, [(ax, ay)] * 8, PPM, 0.08,
                      dict(once=True, size=[u(fs[0].width), 2.6], origin="top",
                           note="anchor at the nozzle's mouth; frames 3-7 may loop while it runs")])
    if have4("steam") and have4("steam_ends"):
        loop = gif4("steam")
        ends = gif4("steam_ends")
        ms = [np.asarray(f)[..., 3] > 128 for f in loop]
        wmed = np.median([np.median(m.sum(axis=1)[m.sum(axis=1) > 0]) for m in ms])
        sx = 0.95 * PPM / wmed
        bot = max(mask_bbox(m)[3] for m in ms)
        topm = min(mask_bbox(m)[1] for m in ms)
        sy = 4.0 * PPM / (bot - topm)
        allf = [grade(f, "fx", name="haz.steam") for f in loop + ends]
        cx = np.median([(mask_bbox(m)[0] + mask_bbox(m)[2]) / 2 for m in ms])
        cr, (ox, oy) = union_crop(allf, pad=4)
        fs = [resize2(f, sx, sy) for f in cr]
        ax, ay = (cx - ox) * sx, (bot - oy) * sy
        base = dict(size=[1.0, 4.0], origin="vent", lift=4.0)
        items.append(["haz.steam", fs[:8], [(ax, ay)] * 8, PPM, 0.07, dict(base, loop=True)])
        items.append(["haz.steam.start", fs[8:12], [(ax, ay)] * 4, PPM, 0.08, dict(base, once=True)])
        items.append(["haz.steam.end", fs[12:16], [(ax, ay)] * 4, PPM, 0.08, dict(base, once=True)])
        print(f"  haz.steam: scale {sx:.4f} x {sy:.4f}")
    if have4("steam_burst"):
        fr = gif4("steam_burst")
        pick = [fr[i] for i in (0, 1, 2, 3, 5, 7)]
        bbs = [mask_bbox(np.asarray(f)[..., 3] > 128) for f in fr]
        W0 = max(b[2] for b in bbs) - min(b[0] for b in bbs)
        bot = max(b[3] for b in bbs)
        cx = (min(b[0] for b in bbs) + max(b[2] for b in bbs)) / 2
        s = 4.0 * PPM / W0
        g = [grade(f, "fx", name="fx.steam_burst") for f in pick]
        fs, (ax, ay) = fx_scale(g, s, lambda ox, oy: (cx - ox, bot - oy))
        items.append(["fx.steam_burst", fs, [(ax, ay)] * 6, PPM, 0.07,
                      dict(once=True, size=[4.0, u(fs[0].height)], origin="floor",
                           note="the loader's piston hop: anchor on the floor between its feet")])
    if have4("pound"):
        fr = gif4("pound", 30)
        fr[0] = soften_flash(fr[0])
        bbs = [mask_bbox(np.asarray(f)[..., 3] > 128) for f in fr if mask_bbox(np.asarray(f)[..., 3] > 128)]
        W0 = max(b[2] for b in bbs) - min(b[0] for b in bbs)
        bot = max(b[3] for b in bbs)
        cx = (min(b[0] for b in bbs) + max(b[2] for b in bbs)) / 2
        s = 5.0 * PPM / W0
        g = [grade(f, "fx", name="fx.pound") for f in fr]
        fs, (ax, ay) = fx_scale(g, s, lambda ox, oy: (cx - ox, bot - oy))
        items.append(["fx.pound", fs, [(ax, ay)] * 8, PPM, 0.07,
                      dict(once=True, size=[5.0, u(fs[0].height)], origin="floor", radius=2.5)])
    if have4("rivet_hit"):
        fr = gif4("rivet_hit", 20)
        a0 = np.asarray(fr[0])[..., 3] > 128
        ys, xs = np.nonzero(a0)
        hx, hy = xs.mean(), ys.mean()
        fr[0] = soften_flash(fr[0], 6.0, 6.0, (255, 220, 150))
        bbs = [mask_bbox(np.asarray(f)[..., 3] > 128) for f in fr if mask_bbox(np.asarray(f)[..., 3] > 128)]
        W0 = max(b[2] for b in bbs) - min(b[0] for b in bbs)
        s = 1.4 * PPM / W0
        g = [grade(f, "fx", name="fx.rivet_hit") for f in fr]
        fs, (ax, ay) = fx_scale(g, s, lambda ox, oy: (hx - ox, hy - oy))
        items.append(["fx.rivet_hit", fs, [(ax, ay)] * 8, PPM, 0.06,
                      dict(once=True, size=[1.4, u(fs[0].height)], origin="impact",
                           note="sparks fly back to the left (the round came from the left): flip for hits facing left")])
    rings, (rx, ry) = magnet_rings()
    items.append(["fx.magnet_rings", rings, [(rx, ry)] * 6, PPM, 0.09,
                  dict(loop=True, size=[1.8, 2.4], origin="top", note="hang the top middle on l4.magnet's anchor")])
    drops, da, spots, sa = drip_frames()
    items.append(["fx.drip", drops, [da] * 4, PPM, 0.06, dict(loop=True, size=[0.12, 0.42], hot=True, origin="center",
                                                             note="the falling drop (the view moves it)")])
    items.append(["fx.drip.spot", spots, [sa] * 4, PPM, 0.1, dict(loop=True, size=[0.6, 0.12], hot=True,
                                                                  note="where the pour will land, 1.0 s ahead")])
    return items


def pack_l4_hazards():
    steel = l4_steel()
    slab = next((it for it in steel if it[0] == "l4.slab.cold"), None)
    crane = [it for it in l2_crane("l4", "4A") if it[0] in ("l4.hook", "l4.chain")]
    scrap = l4_heaps() + steel + l4_magnet() + crane + l4_cage() + l4_kennel() + l4_compactor()
    hall = l4_floor() + l4_belt() + l4_press() + l4_bits() + l4_catwalk() + l4_stair_lift()
    cast = (l4_ladle() + l4_puddles() + l4_channel() + l4_rack(None if slab is None else
                                                               (slab[1][0], slab[2][0][0], slab[2][0][1])) +
            l4_wall() + l4_doors())
    fx = l4_fx() + l4_pour()
    steam = [it for it in fx if it[0].startswith("haz.steam")]
    fx = [it for it in fx if not it[0].startswith("haz.steam")]
    l4_write("hazards", [("kit", 4096, scrap), ("hall", 4096, hall), ("cast", 4096, cast), ("fx", 4096, fx),
                         ("steam", 4096, steam)])


FLOOR_FILL = (30, 36, 44, 255)
STAND_IN = (128, 128, 132, 255)


def put4(c, key, i, x, y, ppu=PPU4, flip=False):
    return put3(c, key, i, x, y, ppu, flip)


def floor_run(c, x0, x1, ground, ppu=PPU4):
    ImageDraw.Draw(c).rectangle((x0, ground + 0.12 * ppu, x1, c.height), fill=FLOOR_FILL)
    run_of(c, "l4.floor", x0, ground, (x1 - x0) / ppu, ppu)


def chain_up(c, x, y, ppu=PPU4, top=0):
    a = anim("l4.chain")
    if not a:
        return
    t = frame("l4.chain", 0, ppu)
    im, ax, ay = t
    yy = y
    while yy > top - im.height:
        comp(c, im, x - ax, yy - ay)
        yy -= a["tile"] * ppu


def magnet_at(c, x, y_face, ring_f=None, ppu=PPU4):
    a = anim("l4.magnet")
    if not a:
        return
    chain_up(c, x + a["hang"][0] * ppu, y_face - a["hang"][1] * ppu + 4, ppu)
    put4(c, "l4.magnet", 0, x, y_face, ppu)
    if ring_f is not None:
        put4(c, "fx.magnet_rings", ring_f, x, y_face, ppu)


def tile_v(c, key, x, y_from, y_to, ppu=PPU4, f=0):
    a = anim(key)
    if not a:
        return
    im, ax, ay = frame(key, f, ppu)
    step = a["tile"] * ppu
    if a.get("dir") == "down":
        yy = y_from
        while yy < y_to - 0.5:
            h_ = int(min(im.height, y_to - yy + 1))
            comp(c, im.crop((0, 0, im.width, h_)), x - ax, yy)
            yy += step
    else:
        yy = y_from
        while yy > y_to + 0.5:
            comp(c, im, x - ax, yy - ay)
            yy -= step


def l4_scrapyard(ppu=PPU4, f=0, name="haz_l4_scrapyard_56.png"):
    W, H = 2 * PHONE4[0], PHONE4[1]
    c = l4_swatch(W, H)
    ground = H - 0.62 * ppu
    floor_run(c, 0, W, ground, ppu)
    put4(c, "l4.heap.b", 0, 3.0 * ppu, ground)
    put4(c, "l4.scrap.plate", 0, 8.0 * ppu, ground)
    mx = 9.6 * ppu
    face = ground - 4.1 * ppu
    magnet_at(c, mx, face, None, ppu)
    pa = anim("l4.scrap.plate")
    put4(c, "l4.scrap.plate", 0, mx, face + pa["top"] * ppu, ppu)
    put4(c, "shield.idle", 0, mx + 0.1 * ppu, face + pa["top"] * ppu + 1.55 * ppu, ppu)
    put4(c, "fx.magnet_rings", f, mx, face, ppu)
    put4(c, "l4.lever.on", 0, 12.2 * ppu, ground)
    put4(c, "l4.kennel", 0, 14.0 * ppu, ground)
    ca = anim("l4.cage")
    cx, cy = 16.6 * ppu, ground - 3.3 * ppu
    chain_up(c, cx + ca["hang"][0] * ppu, cy - ca["hang"][1] * ppu + 4, ppu)
    put4(c, "l4.cage", 0, cx, cy)
    put4(c, "captive.tied", 0, cx, cy - ca["deck"] * ppu)
    mx2 = 23.5 * ppu
    face2 = ground - 3.2 * ppu
    magnet_at(c, mx2, face2, None, ppu)
    put4(c, "l4.scrap.plate", 0, mx2, face2 + pa["top"] * ppu, ppu)
    put4(c, "fx.magnet_rings", (f + 3) % 6, mx2, face2, ppu)
    put4(c, "hero.idle", 0, mx2 - 0.5 * ppu, face2 + pa["top"] * ppu)
    put4(c, "l4.lever.off", 0, 20.0 * ppu, ground)
    put4(c, "l4.heap.a", 0, 27.4 * ppu, ground)
    put4(c, "hero.run", 2, 26.0 * ppu, ground - 1.0 * ppu)
    c.convert("RGB").save(os.path.join(L4_PREVIEW, name))
    c.crop((int(7.0 * ppu), 0, int(7.0 * ppu) + PHONE4[0], H)).convert("RGB").save(
        os.path.join(L4_PREVIEW, name.replace("_56", "_phone_56")))
    return c


def l4_compactor_preview(ppu=PPU4):
    W, H = PHONE4[0] + 200, PHONE4[1] + 40
    c = l4_swatch(W, H)
    ground = H - 0.5 * ppu
    floor_run(c, 0, W, ground, ppu)
    ca = anim("l4.compactor")
    x = 6.0 * ppu
    ja = anim("l4.compactor.jaw")
    put4(c, "l4.compactor.jaw", 0, x + (ca["jawOpen"] + 0.6) * ppu, ground - ca["bed"] * ppu)
    put4(c, "l4.compactor", 0, x, ground)
    d = ImageDraw.Draw(c)
    o = ca["opening"]
    d.rectangle((x + o[0] * ppu, ground - o[3] * ppu, x + o[1] * ppu, ground - o[2] * ppu), outline=(255, 60, 200, 255))
    put4(c, "hero.idle", 0, x + 3.4 * ppu, ground - ca["bed"] * ppu)
    c.convert("RGB").save(os.path.join(L4_PREVIEW, "haz_l4_compactor_56.png"))


def l4_presshall(ppu=PPU4, f=0, name="haz_l4_presshall_56.png"):
    W, H = 2 * PHONE4[0] + 300, PHONE4[1]
    c = l4_swatch(W, H)
    ground = H - 0.5 * ppu
    floor_run(c, 0, W, ground, ppu)
    cw = anim("l4.catwalk")
    walk_y = ground - 4.6 * ppu
    st = anim("l4.stair")
    put4(c, "l4.stair", 0, 0.4 * ppu, ground)
    t = tile3("l4.catwalk", 0, 9.0, ppu)
    if t:
        comp(c, t[0], 3.4 * ppu - t[1], walk_y - t[2])
    belt_x = 4.0 * ppu
    run_of(c, "l4.belt", belt_x, ground, 12.0, ppu, fi=f % 4)
    bd = anim("l4.belt")["deckY"]
    put4(c, "l4.ingot.hot", 0, 6.2 * ppu, ground - bd * ppu)
    px1, px2 = 9.0 * ppu, 13.4 * ppu
    fa = anim("l4.press.frame")
    ha = anim("l4.press.head")
    for px, up in ((px1, True), (px2, False)):
        hy = ground - (fa["headUp"] if up else fa["headDown"]) * ppu
        tile_v(c, "l4.press.rod", px, hy - ha["socket"][1] * ppu + 2, ground - fa["rodTop"] * ppu, ppu)
        put4(c, "l4.press.frame", 0, px, ground)
        put4(c, "l4.press.head", 0, px, hy)
    put4(c, "hero.idle", 0, px2 + 0.3 * ppu, ground - fa["headDown"] * ppu)
    put4(c, "l4.ingot.cold", 0, 11.2 * ppu, ground - bd * ppu)
    vx = 17.6 * ppu
    put4(c, "l4.valve", f % 4, vx, ground)
    nx = 19.6 * ppu
    ny = ground - 3.1 * ppu
    tile_v(c, "l4.nozzle.pipe", nx, ny, 0, ppu)
    put4(c, "l4.nozzle", 0, nx, ny)
    na = anim("l4.nozzle")
    put4(c, "l4.ingot.cooling", 1, nx, ground - bd * ppu)
    run_of(c, "l4.belt", nx - 1.6 * ppu, ground, 3.2, ppu)
    put4(c, "l4.ingot.cooling", 1, nx, ground - bd * ppu)
    put4(c, "fx.quench", 5, nx, ny - na["mouth"][1] * ppu)
    ex = 24.0 * ppu
    put4(c, "l4.vent", 0, ex, ground)
    va = anim("l4.vent")
    put4(c, "haz.steam", f % 8, ex, ground - va["jet"][1] * ppu)
    put4(c, "hero.jump", 0, ex, ground - (va["jet"][1] + 4.0) * ppu)
    put4(c, "l4.lift", 0, 28.6 * ppu, ground - 0.02 * ppu)
    c.convert("RGB").save(os.path.join(L4_PREVIEW, name))
    c.crop((int(7.5 * ppu), 0, int(7.5 * ppu) + PHONE4[0], H)).convert("RGB").save(
        os.path.join(L4_PREVIEW, name.replace("_56", "_phone_56")))


def l4_casting(ppu=PPU4, f=0, name="haz_l4_casting_56.png"):
    W, H = 2 * PHONE4[0] + 300, PHONE4[1]
    c = l4_swatch(W, H)
    ground = H - 0.5 * ppu
    floor_run(c, 0, W, ground, ppu)
    run_of(c, "l4.channel", 0.3 * ppu, ground, 3.5, ppu, fi=f % 4)
    put4(c, "l4.rack", 0, 5.6 * ppu, ground)
    lx, ly = 10.6 * ppu, ground - 5.4 * ppu
    la = anim("l4.ladle.tip")
    for hx, hy in la["hangs"][2]:
        chain_up(c, lx + hx * ppu, ly - hy * ppu, ppu)
    put4(c, "l4.ladle.tip", 2, lx, ly)
    lip = la["lips"][2]
    sx = lx + lip[0] * ppu
    bx = sx - 0.2 * ppu
    d = ImageDraw.Draw(c)
    d.rectangle((bx - 1.3 * ppu, ground - 3.0 * ppu, bx + 1.3 * ppu, ground), fill=STAND_IN, outline=(40, 40, 44, 255))
    slab_y = ground - 3.15 * ppu
    put4(c, "l4.slab.hot", 0, sx, slab_y)
    tile_v(c, "fx.pour", sx, ly - lip[1] * ppu, slab_y - 0.25 * ppu, ppu, f % 8)
    sp = frame("fx.pour.splash", f % 8, ppu)
    if sp:
        im, ax, ay = sp
        cut = int(ay - 0.0)
        comp(c, im.crop((0, int(max(0, ay - 1.2 * ppu)), im.width, int(ay))), sx - ax, slab_y - 0.25 * ppu - 1.2 * ppu)
    put4(c, "fx.hot_puddle", 0, 14.4 * ppu, ground + 0.02 * ppu)
    put4(c, "fx.drip.spot", f % 4, 17.2 * ppu, ground)
    put4(c, "fx.drip", f % 4, 17.2 * ppu, ground - 3.0 * ppu)
    put4(c, "l4.wall", 0, 19.4 * ppu, ground)
    put4(c, "l4.wall.cracked", 0, 20.9 * ppu, ground)
    for k in range(4):
        put4(c, "l4.doors", k, (23.0 + 2.3 * k) * ppu, ground)
    for k in range(4):
        put4(c, "debris.brick", k, (19.0 + 0.5 * k) * ppu, ground - 0.12 * ppu)
    c.convert("RGB").save(os.path.join(L4_PREVIEW, name))
    c.crop((int(4.0 * ppu), 0, int(4.0 * ppu) + PHONE4[0], H)).convert("RGB").save(
        os.path.join(L4_PREVIEW, name.replace("_56", "_phone_56")))


def l4_hot_cold(ppu=PPU4):
    W, H = PHONE4
    c = l4_swatch(W, H)
    ground = H - 0.6 * ppu
    floor_run(c, 0, W, ground, ppu)
    pairs = [("l4.ingot.hot", "l4.ingot.cold"), ("l4.slab.hot", "l4.slab.cold"), ("fx.hot_puddle", "fx.hot_puddle")]
    x = 1.3 * ppu
    for hk, ck in pairs:
        put4(c, hk, 0, x, ground + (0.02 * ppu if hk == "fx.hot_puddle" else 0))
        put4(c, ck, 3 if ck == "fx.hot_puddle" else 0, x + 2.2 * ppu, ground + (0.02 * ppu if ck == "fx.hot_puddle" else 0))
        x += 4.9 * ppu
    put4(c, "l4.ingot.cooling", 0, 3.0 * ppu, ground - 2.4 * ppu)
    put4(c, "l4.ingot.cooling", 1, 5.0 * ppu, ground - 2.4 * ppu)
    run_of(c, "l4.channel", 8.0 * ppu, ground - 2.0 * ppu, 3.0, ppu)
    run_of(c, "l4.floor", 11.4 * ppu, ground - 2.0 * ppu, 2.8, ppu)
    put4(c, "proj.rivet", 0, 1.0 * ppu, ground - 3.5 * ppu)
    put4(c, "hero.idle", 0, 7.3 * ppu, ground)
    c.convert("RGB").save(os.path.join(L4_PREVIEW, "haz_l4_hot_cold_56.png"))
    c.convert("L").convert("RGB").save(os.path.join(L4_PREVIEW, "haz_l4_hot_cold_grey_56.png"))


def save_gif(frames, path, ms):
    rgb = [f.convert("RGB") for f in frames]
    pal = rgb[len(rgb) // 2].quantize(colors=255, method=Image.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.FLOYDSTEINBERG) for f in rgb]
    q[0].save(path, save_all=True, append_images=q[1:], duration=ms, loop=0, disposal=1)


def l4_gifs(ppu=PPU4):
    W, H = 420, 390
    fr = []
    for f in range(12):
        c = l4_swatch(W, H)
        face = 1.6 * ppu
        magnet_at(c, W / 2, face, None, ppu)
        pa = anim("l4.scrap.plate")
        put4(c, "l4.scrap.plate", 0, W / 2, face + pa["top"] * ppu + 0.05 * ppu * np.sin(f / 6 * np.pi))
        put4(c, "fx.magnet_rings", f % 6, W / 2, face)
        fr.append(c)
    save_gif(fr, os.path.join(L4_PREVIEW, "haz_l4_magnet_rings.gif"), 90)
    fa, ha = anim("l4.press.frame"), anim("l4.press.head")
    fr = []
    seq = [fa["headUp"]] * 4 + [3.6, 2.6, fa["headDown"]] + [fa["headDown"]] * 9 + [2.8, 3.6, 4.2]
    W2, H2 = 640, 440
    ground = H2 - 0.4 * ppu
    for j, hy in enumerate(seq):
        c = l4_swatch(W2, H2)
        floor_run(c, 0, W2, ground, ppu)
        x = W2 / 2
        y = ground - hy * ppu
        tile_v(c, "l4.press.rod", x, y - ha["socket"][1] * ppu + 2, ground - fa["rodTop"] * ppu, ppu)
        put4(c, "l4.press.frame", 0, x, ground)
        k = j - 6
        if 0 <= k < 8:
            put4(c, "fx.press_slam", k, x, ground)
        put4(c, "l4.press.head", 0, x, y)
        fr.append(c)
    save_gif(fr, os.path.join(L4_PREVIEW, "haz_l4_press_slam.gif"), 70)
    fr = []
    W3, H3 = 520, 440
    ground = H3 - 0.4 * ppu
    la, lt = anim("l4.ladle"), anim("l4.ladle.tip")
    lx, ly = W3 / 2 - 0.9 * ppu, ground - 5.2 * ppu
    lip = lt["lips"][2]
    sx = lx + lip[0] * ppu
    for j in range(36):
        c = l4_swatch(W3, H3)
        floor_run(c, 0, W3, ground, ppu)
        tip = 0 if j < 3 else min(3, (j - 3) // 3 + 1)
        key, fi = ("l4.ladle", 0) if tip == 0 else ("l4.ladle.tip", tip - 1)
        hangs = la["hang"] if tip == 0 else lt["hangs"][tip - 1]
        for hx, hy in hangs:
            chain_up(c, lx + hx * ppu, ly - hy * ppu, ppu)
        if 3 <= j < 12:
            put4(c, "fx.drip.spot", j % 4, sx, ground)
            put4(c, "fx.drip", j % 4, sx, ly - lip[1] * ppu + (j - 3) / 9 * (ground - ly + lip[1] * ppu))
        if 12 <= j < 26:
            pud = 0
            put4(c, "fx.hot_puddle", 0, sx, ground + 0.02 * ppu)
        elif j >= 26:
            put4(c, "fx.hot_puddle", min(3, (j - 26) // 3 + 1), sx, ground + 0.02 * ppu)
        put4(c, key, fi, lx, ly)
        if 12 <= j < 26:
            tile_v(c, "fx.pour", sx, ly - lip[1] * ppu, ground - anim("fx.pour.splash")["join"] * ppu + 2, ppu, j % 8)
            put4(c, "fx.pour.splash", j % 8, sx, ground)
        fr.append(c)
    save_gif(fr, os.path.join(L4_PREVIEW, "haz_l4_pour_puddle.gif"), 80)
    fr = []
    W4, H4 = 420, 390
    ground = H4 - 0.4 * ppu
    nx, ny = W4 / 2 + 0.6 * ppu, ground - 3.2 * ppu
    na = anim("l4.nozzle")
    bd = anim("l4.belt")["deckY"]
    for j in range(20):
        c = l4_swatch(W4, H4)
        floor_run(c, 0, W4, ground, ppu)
        put4(c, "l4.valve", j % 4 if j < 8 else 0, 1.0 * ppu, ground)
        tile_v(c, "l4.nozzle.pipe", nx, ny, 0, ppu)
        put4(c, "l4.nozzle", 0, nx, ny)
        run_of(c, "l4.belt", nx - 1.6 * ppu, ground, 3.2, ppu)
        if j < 6:
            put4(c, "l4.ingot.hot", 0, nx, ground - bd * ppu)
        elif j < 9:
            put4(c, "l4.ingot.cooling", 0, nx, ground - bd * ppu)
        elif j < 11:
            put4(c, "l4.ingot.cooling", 1, nx, ground - bd * ppu)
        else:
            put4(c, "l4.ingot.cold", 0, nx, ground - bd * ppu)
        if 4 <= j < 18:
            k = min(7, j - 4) if j < 12 else 4 + (j % 4)
            put4(c, "fx.quench", k, nx, ny - na["mouth"][1] * ppu)
        fr.append(c)
    save_gif(fr, os.path.join(L4_PREVIEW, "haz_l4_quench.gif"), 90)
    fr = []
    W5, H5 = 300, 390
    ground = H5 - 0.4 * ppu
    va = anim("l4.vent")
    for j in range(4 + 16 + 4 + 2):
        c = l4_swatch(W5, H5)
        floor_run(c, 0, W5, ground, ppu)
        put4(c, "l4.vent", 0, W5 / 2, ground)
        jy = ground - va["jet"][1] * ppu
        if j < 4:
            put4(c, "haz.steam.start", j, W5 / 2, jy)
        elif j < 20:
            put4(c, "haz.steam", (j - 4) % 8, W5 / 2, jy)
            lift = min(4.0, (j - 4) * 0.8)
            put4(c, "hero.jump", 0, W5 / 2, jy - lift * ppu)
        elif j < 24:
            put4(c, "haz.steam.end", j - 20, W5 / 2, jy)
        fr.append(c)
    save_gif(fr, os.path.join(L4_PREVIEW, "haz_l4_steam_column.gif"), 80)


def l4_previews():
    os.makedirs(L4_PREVIEW, exist_ok=True)
    l4_scrapyard()
    l4_compactor_preview()
    l4_presshall()
    l4_casting()
    l4_hot_cold()
    l4_gifs()
    print("l4 previews ->", sorted(f for f in os.listdir(L4_PREVIEW) if f.startswith("haz_")))


L4_WANT = {
    "hazards": {"l4.heap.a": ["walk", "size"], "l4.heap.b": ["walk", "size"], "l4.heap.c": ["walk", "size"],
                "l4.scrap.plate": ["deck", "size"], "l4.slab.cold": ["grip", "size"], "l4.slab.hot": ["grip"],
                "l4.ingot.cold": ["deck", "size"], "l4.ingot.hot": ["size"], "l4.ingot.cooling": [],
                "l4.magnet": ["hang", "face", "size"], "l4.chain": ["tile"], "l4.hook": ["eye"],
                "fx.magnet_rings": [], "l4.lever.off": ["pivot", "knob"], "l4.lever.on": ["pivot", "knob"],
                "l4.lever.throw": ["knobs"], "l4.compactor": ["opening", "jawOpen", "jawShut", "bed"],
                "l4.compactor.jaw": ["face"], "l4.cage": ["hang", "deck"], "l4.cage.open": ["hang", "deck"],
                "l4.kennel": ["door", "mouth"], "l4.kennel.open": ["door"],
                "l4.floor": ["slice", "tile", "top", "inset"], "l4.floor.cracked": ["mark", "top"],
                "l4.floor.hole": ["gap", "deck", "top"], "l4.belt": ["slice", "tile", "deck", "loop"],
                "l4.press.frame": ["throat", "headDown", "headUp", "rodTop"], "l4.press.head": ["deck", "under", "socket"],
                "l4.press.rod": ["tile"], "fx.press_slam": [], "l4.valve": ["wheel", "r"], "l4.nozzle": ["mouth"],
                "l4.nozzle.pipe": ["tile"], "fx.quench": [], "l4.vent": ["deck", "jet"], "haz.steam": ["size"],
                "haz.steam.start": [], "haz.steam.end": [], "l4.catwalk": ["slice", "tile", "top", "railTop"],
                "l4.stair": ["slope", "deck"], "l4.lift": ["deck", "gates"],
                "l4.ladle": ["hang", "lip"], "l4.ladle.tip": ["hangs", "lips"], "fx.pour": ["tile"],
                "fx.pour.splash": ["join"], "fx.hot_puddle": ["states"], "fx.drip": [], "fx.drip.spot": [],
                "l4.channel": ["slice", "tile", "top"], "l4.rack": ["slots"], "l4.wall": ["deck"],
                "l4.wall.cracked": ["deck"], "debris.brick": [], "l4.doors": ["states"], "fx.steam_burst": [],
                "fx.pound": [], "proj.rivet": ["size"], "fx.rivet_hit": []},
}
L4_FRAMES = {"l4.ingot.cooling": 2, "fx.magnet_rings": 6, "l4.lever.throw": 3, "l4.kennel.open": 4, "l4.belt": 4,
             "fx.press_slam": 8, "l4.valve": 4, "fx.quench": 8, "haz.steam": 8, "l4.ladle.tip": 3, "fx.pour": 8,
             "fx.pour.splash": 8, "l4.channel": 4, "l4.rack": 4, "debris.brick": 4, "l4.doors": 4,
             "fx.steam_burst": 6, "fx.pound": 8, "fx.rivet_hit": 8}


def l4_check():
    other = set()
    for d in (os.path.join(DATA, "atlas"), L2_DATA, L3_DATA):
        for fn in os.listdir(d):
            if fn.endswith(".json"):
                other |= set(json.load(open(os.path.join(d, fn))).get("anims", {}))
    bad = []
    for fname, want in L4_WANT.items():
        p = os.path.join(L4_DATA, fname + ".json")
        if not os.path.exists(p):
            bad.append(f"{fname}.json missing")
            continue
        j = json.load(open(p))
        for name, sz in j["sheets"].items():
            f = os.path.join(OUT, "atlas", name + ".webp")
            if not os.path.exists(f) or Image.open(f).size != (sz["w"], sz["h"]):
                bad.append(f"sheet {name} missing or not {sz}")
        for key, fields in want.items():
            a = j["anims"].get(key)
            if not a:
                bad.append(f"{key} missing")
                continue
            sz = j["sheets"][a["sheet"]]
            for x, y, w, h, ax, ay in a["frames"]:
                if x < 0 or y < 0 or x + w > sz["w"] or y + h > sz["h"]:
                    bad.append(f"{key} frame outside its sheet")
            for fld in fields:
                if a.get(fld) in (None, [], ""):
                    bad.append(f"{key} has no {fld}")
            if key in L4_FRAMES and len(a["frames"]) != L4_FRAMES[key]:
                bad.append(f"{key} has {len(a['frames'])} frames, want {L4_FRAMES[key]}")
        for key in j["anims"]:
            if key in other:
                bad.append(f"{key} is another level's key")
    print("l4 check:", "OK" if not bad else bad)
    return not bad


def l4_main(todo):
    if "hazards" in todo:
        pack_l4_hazards()
    _atlas.clear()
    _sheets.clear()
    if "preview" in todo:
        l4_previews()
    l4_check()


def check():
    ok = True
    for g in ("vehicles", "hazards"):
        p = os.path.join(DATA, "atlas", g + ".json")
        if not os.path.exists(p):
            print("check: missing", p)
            ok = False
            continue
        d = json.load(open(p))
        for key, a in d["anims"].items():
            sh = d["sheets"][a["sheet"]]
            for fr in a["frames"]:
                x, y, w, h, ax, ay = fr
                if x < 0 or y < 0 or x + w > sh["w"] or y + h > sh["h"]:
                    print("check: frame outside its sheet", key, fr, sh)
                    ok = False
    want = {"vehicles": {"boat.hull": ["deck", "mount", "size", "bow", "wake", "beach", "states"], "jeep.body": ["deck", "mount", "wheels", "size"],
                         "jeep.wheel": ["r"], "gunner.idle": ["muzzle", "head"], "gunner.fire": ["muzzle", "fire", "head"],
                         "gun.empty": ["pivot", "states"]},
            "hazards": {"haz.log": ["rings", "top"], "haz.peg": ["wire"], "haz.spikes": ["size"], "haz.mine": [],
                        "haz.wire": ["slice", "mid"], "haz.crack": [], "haz.chunk": [],
                        "haz.rubble": ["top", "slice", "inset"], "haz.boulder": ["r"], "haz.marker": [],
                        "proj.shell_fall": [], "haz.drift_log": ["top", "slice", "waterline", "inset"], "haz.sandbags": [],
                        "haz.boom": ["slice", "mid", "top"], "haz.gate": ["top", "deck"],
                        "haz.float_mine": ["r", "ring"], "ui.hint_up": [], "ui.hint_duck": [], "pickup.arc": [], "ui.icon_arc": [],
                        "prop.checkpoint.down": ["top", "cloth"], "prop.checkpoint.raise": ["top", "cloth", "fps"],
                        "prop.checkpoint.up": ["top", "cloth", "fps", "loop"]}}
    no_size = {"ui.icon_arc"}
    frames_n = {"gun.empty": 2, "haz.boom": 2, "haz.gate": 2, "boat.hull": 3, "jeep.body": 3, "gunner.idle": 8, "gunner.fire": 8, "haz.peg": 2, "haz.spikes": 2,
                "haz.mine": 3, "haz.wire": 2, "haz.marker": 2, "haz.sandbags": 3, "prop.checkpoint.raise": 8,
                "prop.checkpoint.up": 3}
    for g, keys in want.items():
        p = os.path.join(DATA, "atlas", g + ".json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p))["anims"]
        for k, fields in keys.items():
            if k not in d:
                print("check: MISSING KEY", k)
                ok = False
                continue
            for f in fields + ([] if k in no_size else ["size"]):
                if d[k].get(f) is None:
                    print("check: missing field", k, f)
                    ok = False
            if len(d[k]["frames"]) != frames_n.get(k, 1):
                print("check: frame count", k, len(d[k]["frames"]), "want", frames_n.get(k, 1))
                ok = False
    print("check:", "OK" if ok else "PROBLEMS")
    return ok


def main():
    args = [a for a in sys.argv[1:]]
    level = 1
    if "--level" in args:
        i = args.index("--level")
        level = int(args[i + 1])
        del args[i:i + 2]
    todo = set(args) or {"vehicles", "hazards", "preview"}
    if level == 2:
        l2_main(todo)
        return
    if level == 3:
        l3_main(todo)
        return
    if level == 4:
        l4_main(todo)
        return
    if "vehicles" in todo:
        pack_vehicles()
    if "hazards" in todo:
        pack_hazards()
    if "preview" in todo:
        previews()
    check()


if __name__ == "__main__":
    main()
