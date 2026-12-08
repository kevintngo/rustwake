#!/usr/bin/env python3
import json
import os
import sys

import numpy as np
from PIL import Image, ImageSequence

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art-src")
OUT = os.path.join(ROOT, "public", "assets")
ATLAS_JSON = os.path.join(ROOT, "src", "data", "atlas.json")
PPU = 128.0
PAD = 6


def gif_frames(path):
    im = Image.open(path)
    out = [f.convert("RGBA") for f in ImageSequence.Iterator(im)]
    dur = im.info.get("duration", 90) / 1000.0
    return out, dur


def bbox(a, thr=24):
    ys, xs = np.nonzero(a[:, :, 3] > thr)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def centroid_x(a):
    al = a[:, :, 3].astype(np.float64)
    s = al.sum()
    return float((al.sum(axis=0) * np.arange(a.shape[1])).sum() / s) if s > 0 else a.shape[1] / 2


def resize_rgba(im, scale):
    w = max(2, int(round(im.width * scale)))
    h = max(2, int(round(im.height * scale)))
    a = np.asarray(im).astype(np.float32) / 255.0
    a[:, :, :3] *= a[:, :, 3:4]
    chans = [Image.fromarray(a[:, :, i]).resize((w, h), Image.LANCZOS if scale < 1 else Image.BICUBIC) for i in range(4)]
    b = np.stack([np.asarray(c) for c in chans], axis=2)
    al = np.clip(b[:, :, 3:4], 0, 1)
    rgb = np.where(al > 1e-4, b[:, :, :3] / np.maximum(al, 1e-4), 0)
    out = np.concatenate([np.clip(rgb, 0, 1), al], axis=2)
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8))


def bleed(im, n=4):
    a = np.asarray(im).astype(np.float32)
    rgb = a[:, :, :3].copy()
    known = a[:, :, 3] > 0
    for _ in range(n):
        if known.all():
            break
        acc = np.zeros_like(rgb)
        cnt = np.zeros(known.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            k = np.roll(known, (dy, dx), axis=(0, 1))
            acc += np.roll(rgb, (dy, dx), axis=(0, 1)) * k[:, :, None]
            cnt += k
        new = (~known) & (cnt > 0)
        rgb[new] = acc[new] / cnt[new][:, None]
        known = known | new
    out = np.concatenate([rgb, a[:, :, 3:4]], axis=2)
    return Image.fromarray(out.astype(np.uint8))


class Sheet:
    def __init__(self, name, maxw=2048):
        self.name = name
        self.maxw = maxw
        self.items = []

    def add(self, key, frames, anchors, ppm, dur=0.09, extra=None):
        self.items.append((key, frames, anchors, ppm, dur, extra or {}))

    def layout(self, rects, maxw):
        order = sorted(range(len(rects)), key=lambda i: -rects[i][2].height)
        x = y = PAD
        rowh = 0
        pos = {}
        W = 0
        for i in order:
            f = rects[i][2]
            w = f.width + (f.width & 1)
            h = f.height + (f.height & 1)
            if x + w + PAD > maxw:
                x = PAD
                y += rowh + PAD
                rowh = 0
            pos[i] = (x, y)
            x += w + PAD
            rowh = max(rowh, h)
            W = max(W, x)
        return pos, W, y + rowh + PAD

    def pack(self, anims):
        rects = []
        for key, frames, anchors, ppm, dur, extra in self.items:
            for i, f in enumerate(frames):
                rects.append((key, i, f))
        pos, W, H = self.layout(rects, self.maxw)
        if H > 4096:
            pos, W, H = self.layout(rects, 4096)
        W += W & 1
        H += H & 1
        W = (W + 3) // 4 * 4
        H = (H + 3) // 4 * 4
        sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        placed = {}
        for i, (key, fi, f) in enumerate(rects):
            px, py = pos[i]
            sheet.paste(f, (px, py))
            placed[(key, fi)] = (px, py, f.width, f.height)
        sheet = bleed(sheet, 5)
        os.makedirs(os.path.join(OUT, "atlas"), exist_ok=True)
        sheet.save(os.path.join(OUT, "atlas", f"{self.name}.webp"), quality=92, method=6, exact=True)
        half = resize_rgba(sheet, 0.5)
        bleed(half, 3).save(os.path.join(OUT, "atlas", f"{self.name}@half.webp"), quality=92, method=6, exact=True)
        for key, frames, anchors, ppm, dur, extra in self.items:
            fr = []
            for i in range(len(frames)):
                px, py, w, h = placed[(key, i)]
                ox, oy = anchors[i]
                fr.append([px, py, w, h, round(ox, 1), round(oy, 1)])
            anims[key] = {"sheet": self.name, "ppm": round(ppm, 3), "dur": round(dur, 3), "frames": fr, **extra}
        return {"w": W, "h": H}


def cut(frames, scale, anchor_fn):
    imgs, anchors = [], []
    for i, f in enumerate(frames):
        a = np.asarray(f)
        bb = bbox(a)
        ax, ay = anchor_fn(i)
        if bb is None:
            imgs.append(Image.new("RGBA", (2, 2), (0, 0, 0, 0)))
            anchors.append((1, 1))
            continue
        x0, y0, x1, y1 = bb
        crop = f.crop((x0, y0, x1, y1))
        small = resize_rgba(crop, scale)
        imgs.append(small)
        anchors.append(((ax - x0) * scale, (ay - y0) * scale))
    return imgs, anchors
