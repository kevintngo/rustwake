#!/usr/bin/env python3
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nb3 import wrap_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = {1: "src/data/bg.json", 2: "src/data/l2/bg.json", 3: "src/data/l3/bg.json"}
MIN_UNITS = 22.0
WRAP_BAD = 1.5
MIRROR_BAD = 0.3
CLIP_FRAC = 0.12
STRAIGHT_PX = 2
BAND = 6


def mirror_score(im):
    a = np.asarray(im.convert("RGBA").resize((256, 64), Image.BOX), np.float32)
    rgb, w = a[:, :, :3], a[:, :, 3] / 255.0
    sw = w[:, :-32] * w[:, 32:]
    if sw.sum() < 64:
        return 9.0
    spread = float((np.abs(rgb[:, :-32] - rgb[:, 32:]).mean(2) * sw).sum() / sw.sum())
    best = 9.0
    for c in range(48, 208):
        h = min(c, 256 - c, 64)
        ww = w[:, c - h:c] * w[:, c:c + h][:, ::-1]
        if ww.sum() < 0.25 * ww.size:
            continue
        d = np.abs(rgb[:, c - h:c] - rgb[:, c:c + h][:, ::-1]).mean(2)
        best = min(best, float((d * ww).sum() / ww.sum()) / max(1.0, spread))
    return best


def edge_run(al):
    op = al > 200
    has = op.any(1)
    if has.sum() < 4:
        return 0.0
    first = np.argmax(op[has], 1)
    m = int(first.min())
    return float((first <= m + 1).sum()) / al.shape[0] if m < BAND else 0.0


def clipped(al, d):
    sides = {"L": al, "R": al[:, ::-1]}
    if not (d.get("anchor") == "top" or d.get("vrep") or d.get("vtile")):
        sides["T"] = al.T
    out = []
    for k, v in sides.items():
        f = edge_run(v)
        if f > CLIP_FRAC:
            out.append(f"{k}{round(100 * f)}%")
    return out


def straight_top(al):
    cols = al > 128
    has = cols.any(0)
    if has.sum() < 8:
        return False
    tops = np.argmax(cols[:, has], 0)
    return int(tops.max() - tops.min()) <= STRAIGHT_PX


def check(name, d):
    flags = []
    tile = d.get("tile", "none")
    rep = tile in ("repeat", "mirror")
    wu = d.get("units", 0) * d.get("w", 1) / max(1, d.get("h", 1))
    path = os.path.join(ROOT, "public", "assets", d.get("file", ""))
    row = {"name": name, "layer": d.get("layer", ""), "tile": tile, "wu": wu, "wrap": None, "mirror": None, "flags": flags}
    if tile == "mirror":
        flags.append("mirror-tiled")
    if rep and wu < MIN_UNITS:
        flags.append(f"narrow {wu:.1f}u")
    if not os.path.exists(path):
        flags.append("missing file")
        return row
    im = Image.open(path).convert("RGBA")
    al = np.asarray(im)[:, :, 3]
    row["size"] = f"{im.width}x{im.height}"
    if tile == "repeat":
        row["wrap"] = wrap_score(im)
        if row["wrap"] > WRAP_BAD:
            flags.append(f"wrap {row['wrap']:.2f}")
    if d.get("layer") != "sky":
        row["mirror"] = mirror_score(im)
        if row["mirror"] < MIRROR_BAD:
            flags.append(f"mirrored {row['mirror']:.2f}")
    if not rep and d.get("layer") != "sky":
        c = clipped(al, d)
        if c:
            flags.append("clipped " + " ".join(c))
    if str(d.get("kind", "")).startswith("water") and straight_top(al):
        flags.append("straight water top")
    return row


def main():
    ap = argparse.ArgumentParser(description="flag background pictures that will show seams, repeats or cut edges")
    ap.add_argument("--level", type=int, choices=sorted(LEVELS))
    ap.add_argument("--flagged", action="store_true", help="only rows with a flag")
    ap.add_argument("names", nargs="*", help="only these pictures")
    a = ap.parse_args()
    total = bad = 0
    print(f"{'lvl':3} {'name':24} {'layer':7} {'tile':7} {'size':11} {'units':>6} {'wrap':>5} {'mirr':>5}  flags")
    for lv, rel in LEVELS.items():
        if a.level and lv != a.level:
            continue
        data = json.load(open(os.path.join(ROOT, rel)))
        for name, d in data.items():
            if not isinstance(d, dict) or "file" not in d or (a.names and name not in a.names):
                continue
            r = check(name, d)
            total += 1
            bad += bool(r["flags"])
            if a.flagged and not r["flags"]:
                continue
            wrap = f"{r['wrap']:.2f}" if r["wrap"] is not None else "-"
            mir = f"{r['mirror']:.2f}" if r["mirror"] is not None and r["mirror"] < 9 else "-"
            print(f"{lv:<3} {name:24} {r['layer']:7} {r['tile']:7} {r.get('size', '-'):11} {r['wu']:6.1f} {wrap:>5} {mir:>5}  "
                  f"{', '.join(r['flags']) or 'ok'}")
    print(f"{bad} of {total} pictures flagged (repeat narrower than {MIN_UNITS:g}u, wrap over {WRAP_BAD}, mirror under {MIRROR_BAD}, "
          f"a straight opaque edge on a border over {round(100 * CLIP_FRAC)}% of it, water top within {STRAIGHT_PX}px)")


if __name__ == "__main__":
    main()
