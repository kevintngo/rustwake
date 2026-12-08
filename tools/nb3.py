#!/usr/bin/env python3
import argparse
import os
import sys
import tempfile
import time

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fal

EDIT = "google/nano-banana-3/edit"
TEXT = "google/nano-banana-3"
RATIOS = {"8:1": 8.0, "4:1": 4.0, "21:9": 21 / 9, "16:9": 16 / 9, "3:2": 1.5, "4:3": 4 / 3, "5:4": 1.25, "1:1": 1.0,
          "4:5": 0.8, "3:4": 0.75, "2:3": 2 / 3, "9:16": 9 / 16, "1:4": 0.25, "1:8": 0.125}
WINDOWS = ["16:9", "4:3", "1:1", "3:4", "9:16"]
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".nb3_calls.log")


def tier(w, h):
    a = w * h
    return "1K" if a <= 1.2e6 else "2K" if a <= 4.6e6 else "4K" if a <= 17.5e6 else "8K"


def _upload(x):
    if isinstance(x, str):
        return fal.upload(x)
    f = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    f.close()
    x.save(f.name)
    try:
        return fal.upload(f.name)
    finally:
        os.unlink(f.name)


def run(prompt, images=(), aspect="auto", resolution="2K", transparent=False, mask=None, thinking="medium", seed=None, label="nb3"):
    payload = {"prompt": prompt, "aspect_ratio": aspect, "resolution": resolution, "output_format": "png",
               "background": "transparent" if transparent else "opaque", "thinking_level": thinking, "num_images": 1}
    if seed is not None:
        payload["seed"] = seed
    urls = [_upload(i) for i in images]
    if urls:
        payload["image_urls"] = urls
    if mask is not None:
        payload["mask_image_url"] = _upload(mask)
    res = None
    for attempt in range(4):
        try:
            res = fal.run(EDIT if urls else TEXT, payload, label=label)
            break
        except RuntimeError as e:
            msg = str(e)
            if attempt == 3 or ("content_policy_violation" not in msg and "User is locked" not in msg):
                raise
            time.sleep(20 * (attempt + 1))
    with open(LOG, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{label}\t{aspect}\t{resolution}\n")
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp.close()
    try:
        fal.download(res["images"][0]["url"], tmp.name)
        im = Image.open(tmp.name).convert("RGBA")
        im.load()
    finally:
        os.unlink(tmp.name)
    return im


def has_alpha(im):
    return int(np.asarray(im.convert("RGBA"))[:, :, 3].min()) < 250


def wide(prompt, refs=(), aspect="8:1", resolution="2K", transparent=True, thinking="high", seed=None, label="wide"):
    return run(prompt, refs, aspect, resolution, transparent, None, thinking, seed, label)


KEYS = [(255, 0, 255), (0, 255, 0), (0, 0, 255), (255, 255, 0)]


def pick_key(im):
    a = np.asarray(im.convert("RGBA").resize((96, 96)), np.float32).reshape(-1, 4)
    v = a[a[:, 3] > 32][:, :3]
    if not len(v):
        return KEYS[0]
    return max(KEYS, key=lambda k: float(np.percentile(np.sqrt(((v - np.array(k, np.float32)) ** 2).sum(1)), 2)))


def heal(im, x, what, band=None, thinking="medium", seed=None, label="heal"):
    im = im.convert("RGBA")
    W, H = im.size
    name = next((n for n in WINDOWS if H * RATIOS[n] <= 0.6 * W), "9:16")
    w = min(W, int(round(H * RATIOS[name])))
    x0 = int(max(0, min(W - w, x - w // 2)))
    win = im.crop((x0, 0, x0 + w, H))
    cx = x - x0
    b = int(band if band else max(48, 0.4 * w))
    m = np.zeros((H, w), np.uint8)
    m[:, max(0, cx - b // 2):min(w, cx + b // 2)] = 255
    alpha = has_alpha(win)
    key = pick_key(win)
    src = win
    if alpha:
        src = Image.new("RGBA", win.size, key + (255,))
        src.alpha_composite(win)
    prompt = (f"This is part of a hand-painted game backdrop: {what}. A vertical join runs down the masked band where two pieces of the "
              "painting were put side by side and do not quite match. Repaint only the masked band so the painting continues naturally "
              "from the left side into the right side: same style, brushwork, colours, lighting and level of detail, shapes and tones "
              "flowing across with no vertical line, no mirror symmetry and no new objects. Keep everything outside the band exactly as it is.")
    if alpha:
        prompt += " The flat single-colour area is empty background, not part of the painting: keep it exactly that flat colour, and let the painting's own outline against it continue naturally through the band."
    out = run(prompt, [src.convert("RGB")], name, tier(w, H), False, Image.fromarray(m), thinking, seed, label)
    if out.size != (w, H):
        out = out.resize((w, H), Image.LANCZOS)
    o = np.asarray(out.convert("RGB"), np.float32)
    if alpha:
        k = np.array(key, np.float32)
        al = np.clip((np.sqrt(((o - k) ** 2).sum(2)) - 60.0) / 90.0, 0.0, 1.0)[:, :, None]
        rgb = np.clip((o - (1 - al) * k) / np.maximum(al, 0.05), 0, 255)
        o = np.concatenate([rgb, al * 255.0], 2)
    else:
        o = np.concatenate([o, np.full((H, w, 1), 255.0, np.float32)], 2)
    f = max(6, b // 8)
    soft = np.zeros((H, w), np.uint8)
    soft[:, max(0, cx - b // 2 + 2 * f):min(w, cx + b // 2 - 2 * f)] = 255
    soft = np.asarray(Image.fromarray(soft).filter(ImageFilter.GaussianBlur(f)), np.float32)[:, :, None] / 255.0
    a = np.asarray(win, np.float32)
    mixed = Image.fromarray(np.clip(a * (1 - soft) + o * soft, 0, 255).astype(np.uint8))
    res = im.copy()
    res.paste(mixed, (x0, 0))
    return res


def match_ends(im, reach=0.3, edge=0.04):
    a = np.asarray(im.convert("RGBA"), np.float32).copy()
    H, W = a.shape[:2]
    e = max(4, int(W * edge))
    def prof(cols):
        v = cols[:, :, 3:4] / 255.0
        return (cols[:, :, :3] * v).sum(1) / np.maximum(v.sum(1), 1e-3), v.sum(1)[:, 0] / cols.shape[1]
    lp, lw = prof(a[:, :e])
    rp, rw = prof(a[:, W - e:])
    d = (rp - lp) * np.minimum(lw, rw)[:, None]
    k = max(3, H // 6) | 1
    pad = np.pad(d, ((k // 2, k // 2), (0, 0)), mode="edge")
    d = np.stack([np.convolve(pad[:, c], np.ones(k) / k, mode="valid") for c in range(3)], 1)
    n = max(8, int(W * reach))
    ramp = np.cos(np.linspace(0, np.pi / 2, n)) ** 2
    a[:, :n, :3] += 0.5 * d[:, None, :] * ramp[None, :, None]
    a[:, W - n:, :3] -= 0.5 * d[:, None, :] * ramp[::-1][None, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def roll(im, dx):
    return Image.fromarray(np.roll(np.asarray(im.convert("RGBA")), dx, axis=1))


def heal_wrap(im, what, band=None, thinking="medium", seed=None, label="heal_wrap"):
    W = im.size[0]
    return roll(heal(roll(match_ends(im), W // 2), W // 2, what, band, thinking, seed, label), -(W // 2))


def wrap_score(im):
    a = np.asarray(im.convert("RGBA"), np.float32)
    vis = a[:, :, 3:4] / 255.0
    rgb = a[:, :, :3] * vis
    def step(l, r):
        return float(np.abs(rgb[:, l] - rgb[:, r]).mean() + np.abs(a[:, l, 3] - a[:, r, 3]).mean() * 0.5)
    W = a.shape[1]
    inner = np.median([step(i, i + 1) for i in range(8, W - 9, max(1, W // 200))])
    return step(W - 1, 0) / max(0.5, inner)


def mirror_score(im):
    a = np.asarray(im.convert("RGB").resize((256, 64)), np.float32)
    best = 1e9
    for c in range(48, 208):
        h = min(c, 256 - c, 64)
        l = a[:, c - h:c]
        r = a[:, c:c + h][:, ::-1]
        best = min(best, float(np.abs(l - r).mean()))
    spread = float(np.abs(a[:, :-32] - a[:, 32:]).mean())
    return best / max(1.0, spread)


def sheet(band, motion, rows=8, resolution="4K", thinking="medium", seed=None, label="sheet"):
    band = band.convert("RGBA")
    W, H = band.size
    target = (W / H) / rows
    name = min(RATIOS, key=lambda n: abs(RATIOS[n] - target))
    if abs(RATIOS[name] - target) / target > 0.04:
        raise ValueError(f"{rows} rows of a {W}x{H} picture make a {target:.3f}:1 sheet, which the model cannot paint; pad the picture or change rows")
    prompt = (f"Animation sheet for a 2D game. The image is {rows} equal horizontal rows stacked top to bottom, each row exactly one "
              f"{'eighth' if rows == 8 else str(rows) + 'th'} of the image height, with no lines, gaps, labels or numbers between them.\n"
              f"Every row shows the SAME picture as the reference image, redrawn at {rows} successive moments. Row 1 is the reference as it is.\n"
              f"{motion}\n"
              "Keep the same shapes in the same places, the same colours and the same hand-painted gouache brushwork in every row: only the "
              "motion differs from one row to the next, and the change between two rows is small and steady.\n"
              "Whatever is transparent in the reference stays fully transparent in every row, nothing touches the top of its row, and "
              "whatever reaches the bottom edge in the reference reaches the bottom of its row. No text, no borders.")
    out = run(prompt, [band], name, resolution, has_alpha(band), None, thinking, seed, label)
    SW, SH = out.size
    rh = SH // rows
    return [out.crop((0, i * rh, SW, (i + 1) * rh)) for i in range(rows)]


def register(frames, search=8):
    base = np.asarray(frames[0].convert("L"), np.float32)
    H = base.shape[0]
    lo, hi = H // 2, H - search - 1
    out = [frames[0]]
    for f in frames[1:]:
        g = np.asarray(f.convert("L"), np.float32)
        dy = min(range(-search, search + 1), key=lambda d: float(np.abs(g[lo + d:hi + d] - base[lo:hi]).mean()))
        if dy:
            a = np.roll(np.asarray(f), -dy, axis=0)
            if dy > 0:
                a[-dy:] = a[-dy - 1:-dy]
            else:
                a[:-dy, :, 3] = 0
            f = Image.fromarray(a)
        out.append(f)
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("wide")
    p.add_argument("out")
    p.add_argument("prompt")
    p.add_argument("--ref", action="append", default=[])
    p.add_argument("--aspect", default="8:1")
    p.add_argument("--res", default="2K")
    p.add_argument("--opaque", action="store_true")
    p.add_argument("--thinking", default="high")
    p.add_argument("--seed", type=int)
    p = sub.add_parser("heal")
    p.add_argument("src")
    p.add_argument("out")
    p.add_argument("what")
    p.add_argument("--x", type=int, required=True)
    p.add_argument("--band", type=int)
    p.add_argument("--seed", type=int)
    p = sub.add_parser("heal-wrap")
    p.add_argument("src")
    p.add_argument("out")
    p.add_argument("what")
    p.add_argument("--band", type=int)
    p.add_argument("--seed", type=int)
    p = sub.add_parser("sheet")
    p.add_argument("src")
    p.add_argument("outdir")
    p.add_argument("motion")
    p.add_argument("--rows", type=int, default=8)
    p.add_argument("--res", default="4K")
    p.add_argument("--seed", type=int)
    p = sub.add_parser("check")
    p.add_argument("src", nargs="+")
    a = ap.parse_args()
    if a.cmd == "wide":
        wide(a.prompt, a.ref, a.aspect, a.res, not a.opaque, a.thinking, a.seed, os.path.basename(a.out)).save(a.out)
    elif a.cmd == "heal":
        heal(Image.open(a.src), a.x, a.what, a.band, seed=a.seed, label=os.path.basename(a.out)).save(a.out)
    elif a.cmd == "heal-wrap":
        heal_wrap(Image.open(a.src), a.what, a.band, seed=a.seed, label=os.path.basename(a.out)).save(a.out)
    elif a.cmd == "sheet":
        os.makedirs(a.outdir, exist_ok=True)
        for i, f in enumerate(register(sheet(Image.open(a.src), a.motion, a.rows, a.res, seed=a.seed, label=os.path.basename(a.outdir)))):
            f.save(os.path.join(a.outdir, f"{i:02d}.png"))
    elif a.cmd == "check":
        for s in a.src:
            im = Image.open(s)
            print(f"{s}\t{im.size[0]}x{im.size[1]}\twrap {wrap_score(im):.2f}\tmirror {mirror_score(im):.2f}")


if __name__ == "__main__":
    main()
