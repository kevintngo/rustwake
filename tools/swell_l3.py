#!/usr/bin/env python3
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb3
from packlib import bleed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art-src", "l3", "swell")
OUT = os.path.join(ROOT, "public", "assets", "bg", "l3")
BGJSON = os.path.join(ROOT, "src", "data", "l3", "bg.json")
REF = os.path.join(ROOT, "art-src", "l3", "bg", "l3_sea.png")
ZONES = ["3A", "3B", "3C", "3D"]

STYLE = ("Use the reference only for its hand-painted gouache style, brushwork and palette: a storm sea at night, deep teal "
         "and bottle green water, cream foam, a few small warm gold glints.\n\n")
RULES = ("- Every wave is different. No mirror symmetry anywhere, no repeated shapes. The crests come at irregular "
         "intervals, in uneven groups with quieter stretches between: no regular rhythm, no pattern that repeats.\n"
         "- The far left and far right ends match in height, colour and wave shape so the band can repeat side by side "
         "without a visible join.\n"
         "- No horizon line, no sky, no clouds, no land, no boats, no rocks, no objects, no text, no border.\n"
         "- Everything outside the water is fully transparent.")

BANDS = {
    "far": dict(seed=41, prompt=(
        "Paint ONE layer for a 2D side-scrolling game: the far open sea at night just under the horizon, seen exactly "
        "side-on, a single continuous band running the full width of the image.\n"
        "- The top edge of the band is the distant water's own silhouette: a low line, gently uneven with many small "
        "far-off wave tips and a few tiny whitecaps, never a ruler-straight line. Leave the top third of the image "
        "empty and transparent.\n"
        "- Below it the water is solid down to the bottom edge: small flattened distant swells painted in long "
        "horizontal strokes, thin broken lines of foam, a few faint warm glints far away; the swells grow a little "
        "larger toward the bottom.\n"
        "- Dark slate-teal and quiet, low in contrast: this sits far behind the game's characters.\n")),
    "back": dict(seed=53, prompt=(
        "Paint ONE layer for a 2D side-scrolling game: the middle distance of a storm sea at night, seen exactly "
        "side-on, a single continuous band running the full width of the image.\n"
        "- The top edge of the band is the crest silhouette of rolling swells: low irregular hills of water of "
        "different widths, a few small breaking whitecaps with a little spray. No crest touches the top edge: leave "
        "the top quarter of the image empty and transparent.\n"
        "- Below the crests the water is solid down to the bottom edge: long rolling swells one behind another, "
        "darker and calmer toward the bottom.\n"
        "- Dark and fairly low in contrast: this sits behind the game's characters.\n")),
    "line": dict(seed=71, prompt=(
        "Paint ONE layer for a 2D side-scrolling game: the waterline of a storm sea at night, where boats, floats and "
        "quay walls meet the water, seen exactly side-on, a single continuous band running the full width of the "
        "image.\n"
        "- The top edge of the band is a choppy crest silhouette: many short steep waves and wavelets of uneven "
        "height and spacing, slaps of foam and small bursts of spray. No crest touches the top edge: leave the top "
        "fifth of the image empty and transparent.\n"
        "- Below the crests the water is solid down to the bottom edge: churned dark water with streaks of foam, "
        "darker toward the bottom.\n"
        "- Darker than the characters it sits around; the foam a soft cream, never large bright white areas.\n")),
    "near": dict(seed=79, prompt=(
        "Paint ONE layer for a 2D side-scrolling game: near storm waves at night, seen exactly side-on, a single "
        "continuous band running the full width of the image.\n"
        "- The top edge of the band is the waves' own silhouette: rolling storm swell crests of different heights "
        "and spacing, a few breaking with foam and a little spray, the rest smooth dark shoulders of water. No crest "
        "touches the top edge: leave the top fifth of the image empty and transparent.\n"
        "- Below the crests the water is solid down to the bottom edge, deep teal and bottle green, darker and calmer "
        "toward the bottom.\n"
        "- Dark: it passes in front of the game's characters, so the foam is soft cream and sparing.\n")),
    "fore": dict(seed=97, prompt=(
        "Paint ONE layer for a 2D side-scrolling game: the water closest to the viewer, big dark storm swells at "
        "night, seen exactly side-on, a single continuous band running the full width of the image.\n"
        "- The top edge of the band is the swells' own silhouette: broad heavy rolling swells of different widths, "
        "two or three breaking crests with foam and spray, the rest smooth dark shoulders of water. No crest touches "
        "the top edge: leave the top fifth of the image empty and transparent.\n"
        "- Below the crests the water is solid down to the bottom edge, nearly black teal at the bottom, with a few "
        "long thin foam streaks.\n"
        "- Dark and heavy: it sits in front of the game's characters, so it stays quiet, with few highlights and no "
        "big white areas.\n")),
}

WHAT = "a band of storm sea at night seen side-on, its top edge the crests' own silhouette against empty background"
MOTION = ("The water moves: from row to row every crest rises or falls a little and leans as the swell rolls, the foam "
          "on the crests churns and breaks, spray flies up and falls back, and the foam streaks on the water shift and "
          "stretch. Each crest's height changes visibly over the eight rows, a clear rise and fall, but nothing jumps "
          "and no wave moves to a new place.")


def d(band):
    p = os.path.join(SRC, band)
    os.makedirs(p, exist_ok=True)
    return p


def gen(band):
    b = BANDS[band]
    im = nb3.wide(STYLE + b["prompt"] + RULES, [REF], "8:1", "2K", True, seed=b["seed"], label=f"swell_{band}")
    out = os.path.join(d(band), "band.png")
    im.save(out)
    print(out, im.size, "alpha", nb3.has_alpha(im), "wrap", round(nb3.wrap_score(im), 2), "mirror", round(nb3.mirror_score(im), 2))


def paint(im, x0, x1, prompt, label):
    im = im.convert("RGBA")
    W, H = im.size
    cx = (x0 + x1) // 2
    name = next((n for n in nb3.WINDOWS if H * nb3.RATIOS[n] <= 0.6 * W and H * nb3.RATIOS[n] >= 1.6 * (x1 - x0)), "16:9")
    w = min(W, int(round(H * nb3.RATIOS[name])))
    wx = int(max(0, min(W - w, cx - w // 2)))
    win = im.crop((wx, 0, wx + w, H))
    m = np.zeros((H, w), np.uint8)
    m[:, max(0, x0 - wx):min(w, x1 - wx)] = 255
    key = nb3.pick_key(win)
    src = Image.new("RGBA", win.size, key + (255,))
    src.alpha_composite(win)
    full = (prompt + " Keep everything outside the masked band exactly as it is, and let the shapes, tones and the silhouette "
            "flow into the unmasked painting on both sides with no vertical line. The flat single-colour area is empty "
            "background, not part of the painting: keep it exactly that flat colour.")
    out = nb3.run(full, [src.convert("RGB")], name, nb3.tier(w, H), False, Image.fromarray(m), "medium", None, label)
    if out.size != (w, H):
        out = out.resize((w, H), Image.LANCZOS)
    o = np.asarray(out.convert("RGB"), np.float32)
    k = np.array(key, np.float32)
    al = np.clip((np.sqrt(((o - k) ** 2).sum(2)) - 60.0) / 90.0, 0.0, 1.0)[:, :, None]
    rgb = np.clip((o - (1 - al) * k) / np.maximum(al, 0.05), 0, 255)
    o = np.concatenate([rgb, al * 255.0], 2)
    f = max(6, (x1 - x0) // 10)
    soft = np.zeros((H, w), np.float32)
    soft[:, max(0, x0 - wx + 2 * f):min(w, x1 - wx - 2 * f)] = 1.0
    from PIL import ImageFilter
    soft = np.asarray(Image.fromarray((soft * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(f)), np.float32)[:, :, None] / 255.0
    a = np.asarray(win, np.float32)
    res = im.copy()
    res.paste(Image.fromarray(np.clip(a * (1 - soft) + o * soft, 0, 255).astype(np.uint8)), (wx, 0))
    return res


def fix_fore():
    p = os.path.join(d("fore"), "band.png")
    im = Image.open(p)
    W = im.size[0]
    out = paint(im, int(0.6 * W), int(0.76 * W), "This is part of a hand-painted storm sea band for a 2D game, seen side-on at night. Repaint only the "
                "masked band as broad smooth dark shoulders of swell with only a low, small crest and a thin line of foam: no big "
                "breaking crest and no tall spray there, nothing like the big breaking wave further left.", "swell_fore_fix")
    os.rename(p, os.path.join(d("fore"), "band_first.png"))
    out.save(p)
    print(p, "wrap", round(nb3.wrap_score(out), 2), "mirror", round(nb3.mirror_score(out), 2))


def wrap(band):
    im = Image.open(os.path.join(d(band), "band.png"))
    out = nb3.heal_wrap(im, WHAT, label=f"swell_{band}_wrap")
    p = os.path.join(d(band), "band_healed.png")
    out.save(p)
    print(p, "wrap", round(nb3.wrap_score(out), 2), "mirror", round(nb3.mirror_score(out), 2))


def sheet(band):
    im = Image.open(os.path.join(d(band), "band_healed.png"))
    frames = nb3.register(nb3.sheet(im, MOTION, label=f"swell_{band}_sheet"))
    fd = os.path.join(d(band), "frames")
    os.makedirs(fd, exist_ok=True)
    for i, f in enumerate(frames):
        f.save(os.path.join(fd, f"{i:02d}.png"))
    print(band, "frames", len(frames), frames[0].size, "wraps", [round(nb3.wrap_score(f), 2) for f in frames])


PACK = {
    "far": dict(width=30.0, crest_at=1.5, body=1.27, squash=0.65, ppu=56, drift=-0.05, bob=0.015, period=7.3, phase=0.0, fps=8, slot="back", order=0, gain=1.0),
    "back": dict(width=27.0, solid_at=0.25, body=1.45, squash=0.75, ppu=56, drift=-0.1, bob=0.025, period=6.1, phase=0.35, fps=8, slot="back", order=1, gain=1.0),
    "line": dict(width=25.0, solid_at=-0.35, body=0.6, squash=0.8, ppu=72, drift=-0.18, bob=0.035, period=4.7, phase=0.6, fps=10, slot="front", order=0, gain=0.95),
    "near": dict(width=28.0, solid_at=-0.85, body=0.75, squash=0.9, ppu=72, drift=-0.28, bob=0.045, period=5.3, phase=0.15, fps=9, slot="front", order=1, gain=0.92),
    "fore": dict(width=34.0, solid_at=-1.5, body=1.3, squash=1.0, ppu=72, drift=-0.4, bob=0.055, period=6.7, phase=0.8, fps=8, slot="front", order=2, gain=0.88, settle=0.45),
}
OVERLAP = 0.6
GUTTER = 6


def resize(a, w, h):
    p = a.copy()
    p[..., :3] *= p[..., 3:4] / 255.0
    ch = [np.asarray(Image.fromarray(p[..., i]).resize((w, h), Image.LANCZOS)) for i in range(4)]
    b = np.stack(ch, 2)
    al = np.clip(b[..., 3:4], 0, 255)
    rgb = np.where(al > 0.5, b[..., :3] * 255.0 / np.maximum(al, 1e-3), 0)
    return np.concatenate([np.clip(rgb, 0, 255), al], 2)


def close_wrap(f, ov):
    W = f.shape[1]
    p = f.copy()
    p[..., :3] *= p[..., 3:4] / 255.0
    t = np.linspace(0, 1, ov)
    t = (t * t * (3 - 2 * t))[None, :, None]
    out = p[:, :W - ov].copy()
    out[:, :ov] = p[:, W - ov:] * (1 - t) + p[:, :ov] * t
    al = out[..., 3:4]
    out[..., :3] = np.where(al > 0.5, out[..., :3] * 255.0 / np.maximum(al, 1e-3), 0)
    return out


def pack_band(band):
    c = PACK[band]
    fd = os.path.join(SRC, band, "frames")
    frames = [np.asarray(Image.open(os.path.join(fd, f)).convert("RGBA"), np.float32) for f in sorted(os.listdir(fd)) if f.endswith(".png")]
    H, Wn = frames[0].shape[:2]
    ov = int(round(OVERLAP * Wn / (c["width"] + OVERLAP)))
    frames = [close_wrap(f, ov) for f in frames]
    Wc = frames[0].shape[1]
    sh = Wc / c["width"]
    solid = [f[..., 3] > 230 for f in frames]
    means = np.array([f[..., :3][m].mean(0) for f, m in zip(frames, solid)])
    target = means.mean(0) * c["gain"]
    for f, m in zip(frames, means):
        f[..., :3] = np.clip(f[..., :3] * (target / m)[None, None, :], 0, 255)
    crest, solid = H, 0
    for f in frames:
        al = f[..., 3]
        rows = np.where((al > 128).sum(1) > 0.002 * Wc)[0]
        crest = min(crest, int(rows[0]) if len(rows) else H)
        full = np.where((al > 240).mean(1) >= 0.995)[0]
        solid = max(solid, int(full[0]) if len(full) else H)
    r0 = max(0, crest - 4)
    r1 = min(H, int(round(solid + c["body"] / c["squash"] * sh)))
    W = int(round(c["width"] * c["ppu"]))
    rows = int(round((r1 - r0) * c["squash"] / sh * c["ppu"]))
    cell = GUTTER + rows
    cell += cell % 2
    rows = cell - GUTTER
    to_u = c["squash"] / sh
    if "solid_at" in c:
        y = c["solid_at"] + GUTTER / c["ppu"] + (solid - r0) * to_u
    else:
        y = c["crest_at"] + GUTTER / c["ppu"] + (crest - r0) * to_u
    cells = []
    for f in frames:
        g = resize(f[r0:r1], W, rows)
        if c.get("settle"):
            n = int(round(rows * c["settle"]))
            deep = np.median(np.concatenate([q[-6:] for q in [g]], 0).reshape(-1, 4)[:, :3], 0)
            k = np.zeros(rows, np.float32)
            k[rows - n:] = np.linspace(0, 1, n) ** 1.5 * 0.85
            g[..., :3] = g[..., :3] * (1 - k[:, None, None]) + deep[None, None, :] * k[:, None, None]
        cell_a = np.zeros((cell, W, 4), np.float32)
        cell_a[GUTTER:] = g
        cells.append(cell_a)
    atlas = Image.fromarray(np.clip(np.concatenate(cells, 0), 0, 255).astype(np.uint8))
    atlas = bleed(atlas, 4)
    name = f"l3_swell_{band}"
    full = os.path.join(OUT, name + ".webp")
    half = os.path.join(OUT, name + "@half.webp")
    atlas.save(full, quality=84, alpha_quality=88, method=6, exact=True)
    ha = Image.fromarray(np.clip(np.concatenate([resize(np.asarray(Image.fromarray(q.astype(np.uint8)), np.float32), W // 2, cell // 2) for q in cells], 0), 0, 255).astype(np.uint8))
    bleed(ha, 3).save(half, quality=84, alpha_quality=88, method=6, exact=True)
    units = cell / c["ppu"]
    print(f"  {band}: crest {(crest - r0) * to_u + GUTTER / c['ppu']:.2f} u under the top, solid {(solid - r0) * to_u + GUTTER / c['ppu']:.2f}, bottom {units:.2f}; band from {y:.2f} to {y - units:.2f}")
    entry = {"file": f"bg/l3/{name}.webp", "w": atlas.width, "h": atlas.height, "layer": "ground", "units": round(units, 4),
             "base": 0.0, "tile": "repeat", "parallax": 1.0, "zones": ZONES, "v2": 1, "kind": "swell",
             "swell": {"group": "l3_sea", "frames": len(frames), "width": c["width"], "y": round(y, 4), "drift": c["drift"],
                       "bob": c["bob"], "period": c["period"], "phase": c["phase"], "fps": c["fps"], "depth": c["slot"],
                       "order": c["order"]},
             "note": f"one band of the sea (SPEC-V3 V3.23): {len(frames)} frames stacked top to bottom, each a {cell}-px cell "
                     f"({GUTTER} px of clear gutter over the crests); drawn by src/view/swell.ts"}
    mb = atlas.width * atlas.height * 4 / 2 ** 20
    print(f"{name}: {atlas.width}x{atlas.height} cell {cell} ({units:.2f} u) y {y:.2f}  {mb:.1f} MB full, {mb / 4:.1f} MB half, "
          f"files {os.path.getsize(full) // 1024} KB / {os.path.getsize(half) // 1024} KB")
    return name, entry, mb


def pack(bands):
    meta = json.load(open(BGJSON))
    total = 0.0
    for band in bands or list(PACK):
        name, entry, mb = pack_band(band)
        meta[name] = entry
        total += mb
    json.dump(meta, open(BGJSON, "w"), indent=1)
    print(f"bands packed: {total:.1f} MB full")


LAYOUT = os.path.join(ROOT, "src", "data", "l3", "bg_layout.json")
ARCHIVE = os.path.join(ROOT, "art-src", "l3", "archive")
SLOTS = [{"zone": "3A", "x0": 42.4, "x1": 45.6}, {"zone": "3A", "x0": 74.1, "x1": 77.9}, {"zone": "3A", "x0": 105.7, "x1": 125.0}]
SLOT_LINE = -1.55
DOC_OLD = [
    ("THE SEA is a `water` pair as the river's: l3_sea (front, kind water) and l3_sea_back (kind water_back);",
     "THE SEA (SPEC-V3 V3.23) is l3_sea (kind water: data only, the waterlines) and its swell bands l3_swell_* (kind swell, "
     "group l3_sea: two behind the lane, three in front of the cast, each one wide animated strip; tools/swell_l3.py);"),
    ("`back_line` (3C/3D -0.3): the back is laid with its foot there, so its far horizon stands 1.2 over the deck.",
     "`back_line`: the line the back bands stand on (3C/3D -0.3: the far horizon 1.2 over the deck; 3A -1.6: the slots, "
     "their crests under the walk line)."),
    ("In 3A the back is NOT drawn whole: the quay's SLOTS show it, as l3_sea_slot (kind water_slot: the back's bottom 0.9 "
     "rows, soft-topped) laid in runs at base -0.9, drawn after the front and before the quay strip.",
     "In 3A the back bands are NOT drawn whole: they show only in `sea_slots` (hard runs between quay ends, drawn behind "
     "the ground; the ends cover their cuts); the front bands run over the quay's foot everywhere."),
]


def data():
    meta = json.load(open(BGJSON))
    sea = meta["l3_sea"]
    sea.pop("back", None)
    sea["back_lines"] = {"3A": SLOT_LINE, "3C": -0.3, "3D": -0.3}
    sea["note"] = ("data only (SPEC-V3 V3.23): the sea's waterlines per zone; the water itself is the l3_swell_* bands "
                   "(kind swell, group l3_sea) drawn by src/view/sea.ts through swell.ts. Its picture is a clear 16 px "
                   "square, so the lane's flat water body and the stern's old fill stay hidden; the old mirrored tiles "
                   "are in art-src/l3/archive.")
    for n in ("l3_sea_back", "l3_sea_slot"):
        meta.pop(n, None)
    Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(os.path.join(OUT, "l3_sea.webp"), lossless=True)
    Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(os.path.join(OUT, "l3_sea@half.webp"), lossless=True)
    sea.update(w=16, h=16)
    json.dump(meta, open(BGJSON, "w"), indent=1)
    os.makedirs(ARCHIVE, exist_ok=True)
    for n in ("l3_sea", "l3_sea_back", "l3_sea_slot"):
        for suf in (".webp", "@half.webp"):
            src = os.path.join(OUT, n + suf)
            dst = os.path.join(ARCHIVE, n + suf)
            if os.path.exists(src) and not os.path.exists(dst):
                os.replace(src, dst)
    lay = json.load(open(LAYOUT))
    for old, new in DOC_OLD:
        lay["_doc"] = lay["_doc"].replace(old, new)
    lay["sea_slots"] = SLOTS
    lay["3A"] = [r for r in lay["3A"] if r["name"] != "l3_sea_slot"]
    for r in lay["3A"]:
        if r["name"] == "l3_sea":
            r["back_line"] = SLOT_LINE
    json.dump(lay, open(LAYOUT, "w"), indent=1)
    print("bg.json and bg_layout.json: the sea is its swell bands")


def check():
    for band in BANDS:
        for n in ("band.png", "band_healed.png"):
            p = os.path.join(SRC, band, n)
            if os.path.exists(p):
                im = Image.open(p)
                print(f"{band}/{n}\twrap {nb3.wrap_score(im):.2f}\tmirror {nb3.mirror_score(im):.2f}")
        fd = os.path.join(SRC, band, "frames")
        if os.path.isdir(fd):
            fs = sorted(os.listdir(fd))
            print(f"{band}/frames\t" + " ".join(f"{nb3.wrap_score(Image.open(os.path.join(fd, f))):.2f}" for f in fs))


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "gen":
        gen(args[0])
    elif cmd == "fix-fore":
        fix_fore()
    elif cmd == "wrap":
        wrap(args[0])
    elif cmd == "sheet":
        sheet(args[0])
    elif cmd == "pack":
        pack(args)
    elif cmd == "data":
        data()
    elif cmd == "check":
        check()
    else:
        raise SystemExit("usage: swell_l3.py gen|wrap|sheet <band> | fix-fore | pack [band...] | check")
