#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nb3
from packlib import bleed, resize_rgba

ROOT = os.path.dirname(HERE)
BGJ = os.path.join(ROOT, "src", "data", "l2", "bg.json")
OUT = os.path.join(ROOT, "public", "assets", "bg", "l2")
SRC = os.path.join(ROOT, "art-src", "l2", "nb3")
KEEP = os.path.join(ROOT, "art-src", "l2", "before")

STYLE = ("Hand-painted gouache backdrop for a 2D side-scrolling game, matching the reference painting exactly in style, palette, "
         "brushwork and level of detail: warm desert sandstone in rust red, orange and cream bands, cool mauve and violet shade, "
         "dabbed texture, gnarled junipers and round sage bushes. Seen straight on from the side. No people, no vehicles, no "
         "buildings, no text, no frame, no border, no vignette.")

STRIPS = {
    "l2_wall": dict(
        aspect="8:1", res="4K", units=11.0, base=-0.8, ppu=96, tone=0.55,
        prompt="One continuous canyon wall running the full width of the image: the near wall of a desert canyon seen from the "
               "road at its foot. Tall layered sandstone buttes, stepped towers and broad blocky ledges, upper faces lit warm orange "
               "and cream by high sun, the lower part in cool mauve-violet shade with a soft painted shadow line, junipers and sage "
               "on the ledges, loose rocks at the foot. The rim keeps changing as it runs: tall square buttes, stepped towers, and "
               "three or four low saddles where the wall drops to about a third of its height; irregular spacing, no shape repeated. "
               "The rock fills the whole bottom edge from end to end and both side edges below the rim. Above the rim: nothing, a "
               "fully transparent background (no sky, no clouds, no distant hills). Nothing touches the top edge.",
        what="a continuous desert canyon wall of layered sandstone buttes, lit on top and in violet shade below, on a transparent background"),
    "l2_wall_shade": dict(
        aspect="8:1", res="4K", units=10.0, base=-2.6, ppu=96, tone=0.7,
        prompt="One continuous canyon wall running the full width of the image, the whole wall in the canyon's afternoon shadow: "
               "layered sandstone cliffs and buttes in deep mauve, plum and violet shade, only the very tops of the highest buttes "
               "catching warm orange sun, junipers and sage on the ledges, broken blocks and boulders at the foot. The rim keeps "
               "changing as it runs: tall buttes, stepped towers, and a few low saddles where the wall drops to about half its "
               "height; irregular spacing, no shape repeated. The rock fills the whole bottom edge from end to end and both side "
               "edges below the rim. Above the rim: nothing, a fully transparent background (no sky, no clouds, no distant hills). "
               "Nothing touches the top edge.",
        what="a continuous desert canyon wall of layered sandstone in deep violet afternoon shade, on a transparent background"),
    "l2_road": dict(
        aspect="8:1", res="4K", units=5.0, mode="ground", verge=0.15, ppu=128, tone=0.6, ref_w=0.35,
        prompt="One continuous strip of the dirt road along the floor of a desert canyon, seen from the side at a low angle so the "
               "flat ground recedes toward the top of the image. The top edge of the painting is the far verge of the road: a thin, "
               "irregular line of pebbles, small stones, tufts of dry grass and low sage standing against a fully transparent "
               "background (nothing behind it: no cliff, no sky). Below the verge the road surface fills the whole image down to the "
               "bottom edge and across both side edges: packed pinkish-tan dirt with faint wheel ruts running along its length, "
               "scattered pebbles and small flat stones, soft patches of mauve shade, the nearest part at the bottom darker and cooler "
               "in violet shade. Gentle variation along the whole length, no repeated features, no hard horizontal lines or stripes, "
               "no puddles, no large boulders.",
        what="a dirt road on a desert canyon floor seen from the side, a thin pebbly verge along the top against a transparent background"),
    "l2_ground_quarry": dict(
        aspect="8:1", res="4K", units=5.0, mode="ground", verge=0.15, ppu=128, tone=0.6, ref_w=0.6,
        prompt="One continuous strip of the floor of a sandstone quarry at the foot of a desert canyon, seen from the side at a low "
               "angle so the flat ground recedes toward the top of the image. The top edge of the painting is the far edge of the "
               "quarry floor: a thin, irregular line of stone chips, broken slab edges, a few small cut blocks lying flat and tufts of "
               "dry grass standing against a fully transparent background (nothing behind it: no cliff, no sky). Below it the floor "
               "fills the whole image down to the bottom edge and across both side edges: packed rust-red dust and sand, flat broken "
               "slabs of pale cut sandstone lying flush with the ground, stone chips and grit, soft patches of mauve shade, the nearest "
               "part at the bottom darker and cooler in violet shade. Gentle variation along the whole length, no repeated features, "
               "no hard horizontal lines or stripes, no standing blocks, no tools.",
        what="a sandstone quarry floor seen from the side, a thin line of stone chips along the top against a transparent background"),
    "l2_far_rim": dict(
        aspect="8:1", res="2K", units=4.6, base=0.4, mode="far", ppu=110, tone=0.6,
        prompt="One continuous strip of the far rim of a wide desert canyon, seen across the canyon in hazy afternoon light: long "
               "layered mesas and terraced sandstone cliffs in soft salmon, cream and rose bands with blue-violet haze in the "
               "shadows, small dark junipers dotted along the tops, the cliffs stepping down in two or three receding tiers. The rim "
               "fills the lower three quarters of the image and the whole bottom edge from end to end; its skyline varies along the "
               "length: long flat tops, stepped notches, a few lower gaps. Above the skyline: nothing, a fully transparent background "
               "(no sky, no clouds). Nothing touches the top edge.",
        what="the hazy far rim of a desert canyon, layered mesas and terraced cliffs, on a transparent background"),
    "l2_far_mesas": dict(
        aspect="8:1", res="2K", units=2.6, base=3.1, mode="far", ppu=110, tone=0.6,
        ref_w=0.4,
        prompt="A new wide composition, not a stretched copy of the reference: one continuous strip of very distant desert mesas "
               "and buttes on the horizon, at the same size and proportions as in the reference (nothing stretched sideways), pale "
               "and hazy blue-violet with soft rose and salmon on their sunlit faces: about a dozen flat-topped mesas of different "
               "widths, several tall square buttes and two or three slender spires, spaced irregularly with long low stretches of "
               "plateau between them. The low plateau fills the whole bottom edge from end to end; the landforms rise to different "
               "heights and the tallest reach only about half of the image height. Above them: nothing, a fully transparent "
               "background (no sky, no clouds).",
        what="very distant hazy desert mesas and buttes on the horizon, on a transparent background"),
}


def path(*p):
    return os.path.join(*p)


def load_old(name):
    os.makedirs(KEEP, exist_ok=True)
    if not os.path.exists(path(KEEP, "bg.json")):
        shutil.copy2(BGJ, path(KEEP, "bg.json"))
    for suf in (".webp", "@half.webp"):
        src = path(OUT, name + suf)
        dst = path(KEEP, name + suf)
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)
    return Image.open(path(KEEP, name + ".webp")).convert("RGBA")


def cached(file, make):
    p = path(SRC, file)
    if os.path.exists(p):
        return Image.open(p).convert("RGBA")
    os.makedirs(SRC, exist_ok=True)
    im = make()
    im.save(p)
    return im


def ref_of(im, maxw=3072):
    s = min(1.0, maxw / im.width)
    return resize_rgba(im, s) if s < 1 else im


def srgb_lab(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]], np.float32)
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883], np.float32)
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab_srgb(lab):
    fy = (lab[..., 0] + 16) / 116
    fx = fy + lab[..., 1] / 500
    fz = fy - lab[..., 2] / 200
    f = np.stack([fx, fy, fz], -1)
    xyz = np.where(f > 0.206893, f ** 3, (f - 16 / 116) / 7.787) * np.array([0.95047, 1.0, 1.08883], np.float32)
    m = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]], np.float32)
    c = xyz @ m.T
    c = np.where(c > 0.0031308, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055, 12.92 * c)
    return np.clip(c * 255, 0, 255)


def band_stats(lab, al, ys, edges):
    mu, sd, ok = [], [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        rows = (ys >= lo) & (ys < hi)
        m = al[rows] > 200
        v = lab[rows][m]
        ok.append(len(v) > 200)
        mu.append(v.mean(0) if len(v) else np.zeros(3))
        sd.append(v.std(0) + 1e-3 if len(v) else np.ones(3))
    return np.array(mu), np.array(sd), np.array(ok)


def tone(new, nb, nu, old, ob, ou, k, bands=14, stats=None):
    a = np.asarray(new, np.float32)
    o = np.asarray(old.resize((max(1, old.width // 4), max(1, old.height // 4)), Image.BOX), np.float32)
    yn = nb + nu * (1 - (np.arange(a.shape[0]) + 0.5) / a.shape[0])
    yo = ob + ou * (1 - (np.arange(o.shape[0]) + 0.5) / o.shape[0])
    lo, hi = max(nb, ob), min(nb + nu, ob + ou)
    edges = np.linspace(lo, hi, bands + 1)
    src = stats or new
    small = np.asarray(src.resize((max(1, src.width // 4), max(1, src.height // 4)), Image.BOX), np.float32)
    ys = nb + nu * (1 - (np.arange(small.shape[0]) + 0.5) / small.shape[0])
    mn, sn, okn = band_stats(srgb_lab(small[..., :3]), small[..., 3], ys, edges)
    mo, so, oko = band_stats(srgb_lab(o[..., :3]), o[..., 3], yo, edges)
    good = okn & oko
    if not good.any():
        return new
    cen = (edges[:-1] + edges[1:]) / 2
    def at(v):
        return np.stack([np.interp(yn, cen[good], v[good, c]) for c in range(3)], 1)
    MN, SN, MO, SO = at(mn), at(sn), at(mo), at(so)
    ratio = np.clip(SO / SN, 0.6, 1.6)
    lab = srgb_lab(a[..., :3])
    out = (lab - MN[:, None]) * ratio[:, None] + MO[:, None]
    lab = lab * (1 - k) + out * k
    rgb = lab_srgb(lab)
    return Image.fromarray(np.concatenate([rgb, a[..., 3:]], 2).astype(np.uint8))


def resize_wrap(im, s):
    a = np.asarray(im.convert("RGBA"), np.float32)
    pad = 32
    w, h = a.shape[1], a.shape[0]
    big = np.concatenate([a[:, -pad:], a, a[:, :pad]], 1)
    big[..., :3] *= big[..., 3:4] / 255
    nw = max(2, int(round(w * s / 2)) * 2)
    k = nw / w
    tw, th = int(round(big.shape[1] * k)), max(2, int(round(h * s)))
    r = np.stack([np.asarray(Image.fromarray(big[..., i]).resize((tw, th), Image.LANCZOS)) for i in range(4)], 2)
    al = np.clip(r[..., 3:4], 0, 255)
    r[..., :3] = np.where(al > 0.05, r[..., :3] / np.maximum(al, 0.05) * 255, 0)
    r[..., 3:4] = al
    x0 = int(round(pad * k))
    return Image.fromarray(np.clip(r[:, x0:x0 + nw], 0, 255).astype(np.uint8))


def mend(im, x=0, k=56, probe=4):
    a = np.asarray(im.convert("RGBA"), np.float32)
    W = a.shape[1]
    c = W // 2
    a = np.roll(a, c - x, 1)
    L, R = a[:, c - probe:c], a[:, c:c + probe]
    w = np.minimum(L[..., 3].mean(1), R[..., 3].mean(1)) / 255.0
    d = (R[..., :3].mean(1) - L[..., :3].mean(1)) * w[:, None]
    ker = np.ones(7) / 7
    d = np.stack([np.convolve(np.pad(d[:, i], 3, mode="edge"), ker, mode="valid") for i in range(3)], 1)
    ramp = (np.linspace(0, 1, k) ** 2)[None, :, None]
    a[:, c - k:c, :3] += 0.5 * d[:, None, :] * ramp
    a[:, c:c + k, :3] -= 0.5 * d[:, None, :] * ramp[:, ::-1]
    a = np.roll(a, x - c, 1)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def defringe(im, x0, x1, n=8):
    a = np.asarray(im.convert("RGBA"), np.float32).copy()
    W = a.shape[1]
    cols = np.arange(x0, x1) % W
    b = a[:, cols]
    rgb = b[..., :3].copy()
    known = binary_erosion(b[..., 3] >= 250, iterations=3)
    todo = (b[..., 3] > 0) & ~known
    for _ in range(n):
        acc = np.zeros_like(rgb)
        cnt = np.zeros(known.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            k = np.roll(known, (dy, dx), (0, 1))
            acc += np.roll(rgb, (dy, dx), (0, 1)) * k[..., None]
            cnt += k
        new = todo & ~known & (cnt > 0)
        rgb[new] = acc[new] / cnt[new][:, None]
        known = known | new
    b[..., :3] = np.where(todo[..., None], rgb, b[..., :3])
    a[:, cols] = b
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def trim_top(im, thr=8, pad=2):
    al = np.asarray(im)[:, :, 3]
    rows = np.nonzero((al > thr).any(1))[0]
    y0 = max(0, int(rows[0]) - pad) if len(rows) else 0
    return im.crop((0, y0, im.width, im.height)), y0


def save(name, im, repeat, units, base, extra=None):
    full = path(OUT, name + ".webp")
    half = path(OUT, name + "@half.webp")
    im = bleed(im.convert("RGBA"), 4)
    im.save(full, quality=86, alpha_quality=90, method=6, exact=True)
    h = resize_wrap(im, 0.5) if repeat else resize_rgba(im, 0.5)
    bleed(h, 3).save(half, quality=86, alpha_quality=90, method=6, exact=True)
    data = json.load(open(BGJ))
    e = data[name]
    e.update(w=im.width, h=im.height, units=round(units, 3), base=round(base, 3))
    if extra:
        e.update(extra)
    json.dump(data, open(BGJ, "w"), indent=1)
    print(f"{name}: {im.width}x{im.height}, {units:.3f} u tall, {units * im.width / im.height:.1f} u wide, base {base:.3f}, "
          f"wrap {nb3.wrap_score(im):.2f}")


def old_entry(name):
    return json.load(open(path(KEEP, "bg.json")))[name]


def measure_walk(im, units_full, verge_u):
    fr = (np.asarray(im)[:, :, 3] > 128).mean(1)
    r = int(np.argmax(fr > 0.99))
    ppu = im.height / units_full
    return r + verge_u * ppu


def strip(name, step):
    cfg = STRIPS[name]
    old = load_old(name)
    od = old_entry(name)
    ref = old.crop((0, 0, int(old.width * cfg.get("ref_w", 1.0)), old.height))
    raw = cached(name + "_raw.png", lambda: nb3.wide(STYLE + " " + cfg["prompt"], [ref_of(ref)], cfg["aspect"], cfg["res"],
                                                    True, label=name + "_raw"))
    print(name, "raw", raw.size, "alpha", nb3.has_alpha(raw), f"wrap {nb3.wrap_score(raw):.2f} mirror {nb3.mirror_score(raw):.2f}")
    if step == "raw":
        return
    loop = cached(name + "_loop.png", lambda: nb3.heal_wrap(raw, cfg["what"], label=name + "_loop"))
    print(name, "loop", f"wrap {nb3.wrap_score(loop):.2f}")
    if step == "loop":
        return
    loop = mend(loop)
    W = loop.width
    loop = defringe(loop, -int(0.13 * W), int(0.13 * W))
    mode = cfg.get("mode", "wall")
    t, y0 = trim_top(loop)
    if mode == "ground":
        ppu_raw = loop.height / cfg["units"]
        walk = measure_walk(loop, cfg["units"], cfg["verge"])
        units = t.height / ppu_raw
        base = -(loop.height - walk) / ppu_raw
    elif mode == "far":
        units, base = cfg["units"], cfg["base"]
    else:
        units, base = cfg["units"] * t.height / loop.height, cfg["base"]
    t = tone(t, base, units, old, od["base"], od["units"], cfg["tone"])
    s = cfg["ppu"] * units / t.height
    t = resize_wrap(t, s)
    save(name, t, True, units, base)


EDGE = (" Same style, palette, lighting, brushwork and level of detail as the rest of the painting. No straight vertical "
        "edges, no new people, vehicles, ladders or objects. Keep everything outside the masked bands exactly as it is.")

EXT = {
    "l2_play_bench": dict(left=1.4, right=1.6, band=0.45, prompt=(
        "This is part of a hand-painted 2D side-scrolling game: a tiered sandstone quarry bench (cut rock steps with a wooden "
        "ladder and props) standing on a flat background colour. At its left and right ends the painting was cut off by the "
        "picture's edge, leaving dead-straight vertical sides. Repaint only the masked bands so both ends finish naturally: each "
        "tier's flat top stays exactly at its height and ends at a weathered, chipped corner (never extend a top further out); "
        "below the corners the rock steps down and spreads into a rough flank of broken stone, rubble and loose cut blocks that "
        "slopes out to the ground at the bottom edge, with an irregular natural outline.")),
    "l2_play_arch": dict(left=1.5, right=1.5, band=0.5, prompt=(
        "This is part of a hand-painted 2D side-scrolling game: a natural sandstone arch whose two legs stand on the ground, on a "
        "flat background colour. The outer side of each leg was cut off by the picture's edge, leaving a nearly straight vertical "
        "side. Repaint only the masked bands so each leg's outer side is a natural weathered flank: bulging, stepped layers of the "
        "same banded sandstone with a rounded irregular outline, widening toward the bottom edge into a footing of boulders and "
        "scree. The flat top of the arch stays exactly at its height and ends in a rounded, chipped corner; nothing rises above "
        "it and the top is not extended outward.")),
    "l2_mid_quarry": dict(left=2.5, right=4.0, band=0.6, prompt=(
        "This is part of a hand-painted 2D side-scrolling game backdrop: a terraced sandstone quarry face on a hillside (cut "
        "benches with stacked blocks and junipers) on a flat background colour. On the right the hillside was cut off by the "
        "picture's edge and on the left it ends abruptly. Repaint only the masked bands so the hill ends naturally on both sides: "
        "the cut benches end in broken corners and the hillside rolls down in rounded weathered rock, sage and scree to the "
        "bottom edge, with an irregular natural outline against the flat background. Both ends come all the way down to the "
        "bottom edge well inside the picture: a wide margin of the empty flat background colour stays between the hill and the "
        "picture's left and right edges, and nothing touches them.")),
}


def ratio_for(w, h):
    r = w / h
    names = [n for n, v in nb3.RATIOS.items() if v <= r + 1e-6]
    return max(names, key=lambda n: nb3.RATIOS[n]) if names else "1:1"


def soft_of(mask, feather=10):
    return gaussian_filter(binary_erosion(mask > 0, iterations=feather).astype(np.float32), feather / 2)[:, :, None]


def masked_edit(im, mask, prompt, label, aspect, feather=10):
    im = im.convert("RGBA")
    W, H = im.size
    alpha = nb3.has_alpha(im)
    key = nb3.pick_key(im)
    src = im
    if alpha:
        src = Image.new("RGBA", im.size, key + (255,))
        src.alpha_composite(im)
        prompt += (" The flat single-colour area is empty background, not part of the painting: keep it exactly that flat colour, "
                   "and give the painting a natural outline against it.")
    m = Image.fromarray((mask > 0).astype(np.uint8) * 255)
    out = nb3.run(prompt, [src.convert("RGB")], aspect, nb3.tier(W, H), False, m, "medium", None, label)
    if out.size != (W, H):
        out = out.resize((W, H), Image.LANCZOS)
    o = np.asarray(out.convert("RGB"), np.float32)
    if alpha:
        k = np.array(key, np.float32)
        al = np.clip((np.sqrt(((o - k) ** 2).sum(2)) - 60.0) / 90.0, 0.0, 1.0)[:, :, None]
        rgb = np.clip((o - (1 - al) * k) / np.maximum(al, 0.05), 0, 255)
        o = np.concatenate([rgb, al * 255.0], 2)
    else:
        o = np.concatenate([o, np.full((H, W, 1), 255.0, np.float32)], 2)
    soft = soft_of(mask, feather)
    a = np.asarray(im, np.float32)
    return Image.fromarray(np.clip(a * (1 - soft) + o * soft, 0, 255).astype(np.uint8))


def extend(name):
    cfg = EXT[name]
    old = load_old(name)
    od = old_entry(name)
    ppu = old.height / od["units"]
    W, H = old.size
    p = int(round(max(cfg["left"], cfg["right"]) * ppu))
    W2 = W + 2 * p
    aspect = ratio_for(W2, H)
    H2 = max(H, int(round(W2 / nb3.RATIOS[aspect])))
    canvas = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    canvas.paste(old, (p, H2 - H))
    mask = np.zeros((H2, W2), np.uint8)
    band = int(cfg["band"] * ppu)
    if cfg["left"]:
        mask[:, :p + band] = 1
    if cfg["right"]:
        mask[:, p + W - band:] = 1
    out = cached(name + "_ext.png", lambda: masked_edit(canvas, mask, cfg["prompt"] + EDGE, name + "_ext", aspect))
    out = defringe(out, 0, p + band + 8)
    out = defringe(out, p + W - band - 8, W2)
    al = np.asarray(out)[:, :, 3]
    xs = np.nonzero((al > 8).any(0))[0]
    ys = np.nonzero((al > 8).any(1))[0]
    half = int(max(W2 / 2 - xs[0], xs[-1] + 1 - W2 / 2)) + 4
    x0 = int(W2 / 2 - half)
    out = out.crop((max(0, x0), max(0, int(ys[0]) - 2), min(W2, x0 + 2 * half), H2))
    save(name, out, False, od["units"] * out.height / H, od["base"])


CRACK_HALF = 14.2
ROAD_CUT = 221.5


def road_runs():
    lp = path(ROOT, "src", "data", "l2", "bg_layout.json")
    raw = open(lp).read()
    lay = json.loads(raw)
    rd = json.load(open(BGJ))["l2_road"]
    road_u = rd["units"] * rd["w"] / rd["h"]
    at = next(r["at"] for r in lay["2B"] if r["name"] == "l2_ground_crack")
    x0 = round(float(np.ceil((at + 5.9) / road_u) * road_u), 5)
    assert ROAD_CUT < at - 5.9 and x0 + 2.2 < at + CRACK_HALF
    rows = [r for r in lay["2B"] if r["name"] != "l2_road"]
    i = next(k for k, r in enumerate(lay["2B"]) if r["name"] == "l2_road")
    rows[i:i] = [{"name": "l2_road", "at": 0, "x0": 0, "x1": ROAD_CUT, "zones": ["2B"]},
                 {"name": "l2_road", "at": 0, "x0": float(x0), "x1": lay["zones"]["2B"]["x1"] + 10, "zones": ["2B"]}]
    lay["2B"] = rows
    open(lp, "w").write(json.dumps(lay, indent=1) + ("\n" if raw.endswith("\n") else ""))
    return x0


def crack():
    name = "l2_ground_crack"
    old = load_old(name)
    od = old_entry(name)
    rd = json.load(open(BGJ))["l2_road"]
    lay = json.load(open(path(ROOT, "src", "data", "l2", "bg_layout.json")))
    at = next(r["at"] for r in lay["2B"] if r["name"] == name)
    road = Image.open(path(OUT, "l2_road.webp")).convert("RGBA")
    ppu = road.height / rd["units"]
    road_u = rd["units"] * road.width / road.height
    width_u = 2 * CRACK_HALF
    wpx = int(round(width_u * ppu / 2)) * 2
    phase = ((at - width_u / 2) % road_u) * ppu
    cols = (np.arange(wpx) + int(round(phase))) % road.width
    base = np.asarray(road, np.float32)[:, cols]
    H = base.shape[0]
    o = resize_rgba(old, ppu / (old.height / od["units"]))
    oa = np.asarray(o, np.float32)
    top_new = rd["base"] + rd["units"]
    top_old = od["base"] + od["units"]
    y0 = int(round((top_new - top_old) * ppu))
    x0 = (wpx - o.width) // 2
    lay_o = np.zeros_like(base)
    h = min(oa.shape[0], H - y0)
    lay_o[y0:y0 + h, x0:x0 + o.width] = oa[:h]
    if y0 + h < H:
        tail = oa[-48:]
        need = H - (y0 + h)
        st = np.asarray(Image.fromarray(tail.astype(np.uint8)).resize((o.width, need + 48), Image.BICUBIC), np.float32)
        lay_o[y0 + h - 48:, x0:x0 + o.width] = st
    xu = (np.arange(wpx) - wpx / 2) / ppu
    cl, cr, f = -4.3, 4.5, 1.0
    wgt = np.clip(np.minimum(xu - (cl - f), (cr + f) - xu) / f, 0, 1)
    outside = Image.fromarray(np.concatenate([lay_o[..., :3], lay_o[..., 3:] * (np.abs(xu - 0.1) > 3.2)[None, :, None]], 2).astype(np.uint8))
    lo = Image.fromarray(lay_o.astype(np.uint8))
    raw = np.asarray(lo, np.float32)
    lo = np.asarray(tone(lo, rd["base"], rd["units"], road, rd["base"], rd["units"], 0.85, stats=outside), np.float32)
    lum = srgb_lab(raw[..., :3])[..., :1]
    keep = np.clip((lum - 14.0) / 22.0, 0, 1)
    lo[..., :3] = raw[..., :3] * (1 - keep) + lo[..., :3] * keep
    g = wgt[None, :, None]
    ba, la = base[..., 3:] / 255.0, lo[..., 3:] / 255.0
    A = ba * (1 - g) + la * g
    C = base[..., :3] * ba * (1 - g) + lo[..., :3] * la * g
    comp = np.concatenate([C / np.maximum(A, 1e-4), A * 255.0], 2)
    comp = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8))
    win = int(round(H * 4)) // 2 * 2
    wx0 = (wpx - win) // 2
    window = comp.crop((wx0, 0, wx0 + win, H))
    wu = (np.arange(win) + wx0 - wpx / 2) / ppu
    mask = np.zeros((H, win), np.uint8)
    mask[:, ((wu > cl - f - 0.4) & (wu < cl + 0.5)) | ((wu > cr - 0.5) & (wu < cr + f + 0.4))] = 1
    prompt = ("This is part of a hand-painted 2D side-scrolling game: a dirt road on a desert canyon floor seen from the side, split "
              "by a deep crack in the middle. In the two masked bands, a second painting of the road was laid over the first and "
              "they do not quite match. Repaint only the masked bands so the road surface flows naturally from the plain road on "
              "the outside into the broken rock edges of the crack on the inside: same dirt, pebbles, ruts and shade, no vertical "
              "lines, no new cracks." + EDGE)
    healed = cached(name + "_heal.png", lambda: masked_edit(window, mask, prompt, name + "_heal", "4:1"))
    sm = soft_of(mask)
    cw = np.asarray(comp, np.float32)
    cw[:, wx0:wx0 + win] = cw[:, wx0:wx0 + win] * (1 - sm) + np.asarray(healed, np.float32) * sm
    comp = Image.fromarray(np.clip(cw, 0, 255).astype(np.uint8))
    a = np.asarray(comp, np.float32).copy()
    ramp = np.clip(np.minimum(np.arange(wpx), wpx - 1 - np.arange(wpx)) / (0.6 * ppu), 0, 1)
    a[..., 3] *= ramp[None, :]
    save(name, Image.fromarray(a.astype(np.uint8)), False, rd["units"], rd["base"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--step", default="save", choices=["raw", "loop", "save"])
    a = ap.parse_args()
    for n in a.names:
        if n == "l2_ground_crack":
            crack()
            print("road runs split, right run from", road_runs())
        elif n in EXT:
            extend(n)
        else:
            strip(n, a.step)


if __name__ == "__main__":
    main()
