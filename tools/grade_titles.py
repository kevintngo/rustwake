#!/usr/bin/env python3
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gradelib import grade

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art-src", "ui")
OUT = os.path.join(ROOT, "public", "assets", "ui")
BEFORE = os.path.join(ROOT, "art-src", "grade", "before", "ui")
PREVIEW = os.path.join(ROOT, "art-src", "preview")


def main():
    opts = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in sys.argv[1:] if a.startswith("--"))
    out = opts.get("out", OUT)
    os.makedirs(out, exist_ok=True)
    pairs = []
    for shape in ("wide", "tall"):
        src = Image.open(os.path.join(SRC, f"title_{shape}_v2.png")).convert("RGB")
        g = grade(src, "title", name=f"title_{shape}")
        p = os.path.join(out, f"title_{shape}.jpg")
        g.save(p, quality=86, optimize=True, progressive=True)
        print("title:", p, g.size, os.path.getsize(p) // 1024, "KB")
        pairs.append((src, g))
    if "preview" in opts:
        (bw, gw), (bt, gt) = pairs
        s = 0.3
        w1, h1 = int(bw.width * s), int(bw.height * s)
        w2, h2 = int(bt.width * s), int(bt.height * s)
        sheet = Image.new("RGB", (w1 + 2 * w2 + 20, max(h1 * 2 + 10, h2)), (10, 10, 12))
        sheet.paste(bw.resize((w1, h1), Image.LANCZOS), (0, 0))
        sheet.paste(gw.resize((w1, h1), Image.LANCZOS), (0, h1 + 10))
        sheet.paste(bt.resize((w2, h2), Image.LANCZOS), (w1 + 10, 0))
        sheet.paste(gt.resize((w2, h2), Image.LANCZOS), (w1 + w2 + 20, 0))
        p = os.path.join(PREVIEW, f"grade_title{opts.get('tag', '')}.png")
        sheet.save(p)
        print("preview:", p, "(wide: before above, after below; tall: before left, after right)")


if __name__ == "__main__":
    main()
