#!/usr/bin/env python3
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb3
from gradelib import lab_to_rgb8, rgb8_to_lab
from packlib import bleed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art-src", "l3", "repaint")
OUT = os.path.join(ROOT, "public", "assets", "bg", "l3")
ARCHIVE = os.path.join(ROOT, "art-src", "l3", "archive")
BGJSON = os.path.join(ROOT, "src", "data", "l3", "bg.json")

STYLE = ("Use the reference for the game's hand-painted gouache style, palette and night-storm lighting: a harbour at night "
         "in a storm, wet surfaces, warm sodium lamps and lit windows, cold blue-violet storm light. Keep that look, but "
         "paint everything new.\n\n")
STRIP = ("Paint ONE layer for a 2D side-scrolling game, seen exactly side-on, as a single continuous strip running the full "
         "width of the image.\n")
WRAP = ("- Nothing repeats and there is no mirror symmetry anywhere: every building, object and detail is different.\n"
        "- The far left and far right ends match in height, colour and content so the strip can repeat side by side "
        "without a visible join.\n"
        "- No text, no signs with letters, no border. Everything that is not part of the subject is fully transparent.")

PIECES = {
    "quay": dict(ref="l3_quay", seed=211, aspect="8:1", res="2K", prompt=(
        "The subject: a long harbour quay wall at night.\n"
        "- The top eighth of the image height is the wet stone coping along the quay's top, its upper edge a straight "
        "horizontal line, puddles on it catching warm lamplight.\n"
        "- Below the coping, the vertical face of large weathered granite blocks in even horizontal courses, with iron "
        "mooring rings, a few vertical timber fender posts, rusty iron ladders running down the wall, a few black rubber "
        "fenders hanging on chains, small drain outlets with rust streaks. Ladders, posts and fenders are spaced "
        "irregularly and each is different.\n"
        "- Toward the bottom the stone is wet and dark with green weed and barnacles. The wall fills the image down to "
        "the bottom edge and simply continues there: no water, no waterline, no foam (the game paints the sea over it).\n"
        "- Everything above the coping is fully transparent.\n")),
    "docks": dict(ref="l3_mid_docks", seed=223, aspect="8:1", res="2K", prompt=(
        "The subject: the buildings along a harbour's docks at night, behind the quay.\n"
        "- Warehouses with corrugated iron roofs and big sliding doors, brick sheds with arched windows, one tall brick "
        "tower with a small hoist, stacks of rusty shipping containers, and three dockside jib cranes of different "
        "designs standing between the buildings, their grabs hanging on cables.\n"
        "- Lit windows and wall lamps glow warm; the walls are dark and wet.\n"
        "- The buildings come in groups of different lengths with a few gaps between groups where the sky shows "
        "through. Every building and crane stands on the bottom edge of the image.\n"
        "- The tallest crane reaches almost to the top; most rooftops are around the middle of the image height.\n"
        "- Everything above the rooftops and cranes, and in the gaps, is fully transparent.\n")),
    "far": dict(ref="l3_far_harbour", seed=227, aspect="8:1", res="2K", prompt=(
        "The subject: the far side of the harbour at night, small and far away.\n"
        "- A low line of warehouses, harbour cranes, a small lighthouse, moored freighters and tugs, warm lights along "
        "the quays, all quite dark and soft with distance; below them a thin strip of dark water with the lights' "
        "reflections reaching the bottom edge.\n"
        "- The whole skyline stays in the bottom half of the image; only a few crane jibs and masts reach a little "
        "higher.\n"
        "- Everything above the skyline is fully transparent.\n")),
    "clouds": dict(ref="l3_clouds", seed=229, aspect="8:1", res="2K", prompt=(
        "The subject: a long bank of heavy storm clouds at night.\n"
        "- Dark charcoal-violet cloud masses of different sizes, billowing tops lit silver-violet by lightning, ragged "
        "torn undersides with wisps hanging down.\n"
        "- The bank's top and bottom edges are irregular cloud silhouettes; it thins in a few places and is heavier in "
        "others.\n"
        "- Everything outside the clouds is fully transparent.\n")),
    "midships": dict(ref="l3_midships", seed=233, aspect="8:1", res="4K", prompt=(
        "The subject: the superstructure along the middle of a rusty old warship, seen side-on at night.\n"
        "- Steel deckhouses of different lengths and heights with portholes, watertight doors, ventilation louvres, "
        "pipes and ladders; mushroom and cowl ventilators; one big funnel; a lifeboat under a tarpaulin in curved "
        "davits; railings along the deckhouse tops; warm floodlights on the walls.\n"
        "- Between some deckhouses only a low deck railing, with the sky showing through it.\n"
        "- The bottom edge of the image is the deck the deckhouses stand on: every deckhouse and railing stands on it.\n"
        "- Everything above and between the deckhouses, and between the railing bars, is fully transparent.\n")),
    "deck": dict(ref="l3_deck", seed=239, aspect="8:1", res="2K", prompt=(
        "The subject: the side of a rusty warship's hull below its deck edge, a long straight strip.\n"
        "- The top tenth of the image height is a narrow band of wet steel deck seen from slightly above, with puddles "
        "catching warm light; its upper edge is a straight horizontal line.\n"
        "- Then the gunwale: a heavy rounded steel edge with a row of large rivets.\n"
        "- Below it a band of blue-grey painted plating with a weathered white stripe along it and small scupper drains "
        "dribbling water, placed irregularly.\n"
        "- Below that, to the bottom edge, the hull's rust-red riveted plates with vertical seams, rust streaks and "
        "dents; it simply continues at the bottom: no water, no waterline, no foam.\n"
        "- Everything above the deck band is fully transparent.\n")),
}


def d(p):
    q = os.path.join(SRC, p)
    os.makedirs(q, exist_ok=True)
    return q


def ref_image(name):
    p = os.path.join(OUT, name + ".webp")
    if not os.path.exists(p):
        p = os.path.join(ARCHIVE, name + ".webp")
    return Image.open(p).convert("RGBA")


def gen(piece):
    c = PIECES[piece]
    im = nb3.wide(STYLE + STRIP + c["prompt"] + WRAP, [ref_image(c["ref"])], c["aspect"], c["res"], True, seed=c["seed"],
                  label=f"l3_{piece}")
    p = os.path.join(d(piece), "strip.png")
    im.save(p)
    print(p, im.size, "alpha", nb3.has_alpha(im), "wrap", round(nb3.wrap_score(im), 2), "mirror", round(nb3.mirror_score(im), 2))


def keyed(out, key):
    o = np.asarray(out.convert("RGB"), np.float32)
    k = np.array(key, np.float32)
    al = np.clip((np.sqrt(((o - k) ** 2).sum(2)) - 60.0) / 90.0, 0.0, 1.0)[:, :, None]
    rgb = np.clip((o - (1 - al) * k) / np.maximum(al, 0.05), 0, 255)
    return np.concatenate([rgb, al * 255.0], 2)


def masked(win, mask, prompt, aspect, label):
    w, H = win.size
    key = nb3.pick_key(win)
    src = Image.new("RGBA", win.size, key + (255,))
    src.alpha_composite(win)
    full = (prompt + " The flat single-colour area is empty background, not part of the painting: keep it exactly that "
            "flat colour wherever nothing is painted.")
    out = nb3.run(full, [src.convert("RGB")], aspect, nb3.tier(w, H), False, Image.fromarray(mask), "medium", None, label)
    if out.size != (w, H):
        out = out.resize((w, H), Image.LANCZOS)
    return keyed(out, key)


def extend(piece, what):
    p = os.path.join(d(piece), "strip.png")
    im = Image.open(p).convert("RGBA")
    W, H = im.size
    cw = int(round(H * 8))
    ctx = cw // 4
    win = Image.new("RGBA", (cw, H), (0, 0, 0, 0))
    win.paste(im.crop((W - ctx, 0, W, H)), (0, 0))
    m = np.zeros((H, cw), np.uint8)
    m[:, ctx:] = 255
    n = len([f for f in os.listdir(d(piece)) if f.startswith("strip_")])
    o = masked(win, m, f"This is the left end of a long hand-painted strip for a 2D game: {what}. Paint the masked part as "
               "the same strip continuing to the right: the same top edge at the same height, the same horizontal bands and "
               "courses at the same heights, the same lighting and brushwork, but every detail newly placed and different, "
               "nothing copied from the left part, no mirror symmetry. Let it flow out of the left part with no vertical "
               "line where they meet.", "8:1", f"l3_{piece}_ext{n + 1}")
    a = np.asarray(im, np.float32)
    f = 48
    t = np.clip((np.arange(cw) - ctx + f) / f, 0, 1)[None, :, None]
    base = np.asarray(win, np.float32)
    o = base * (1 - t) + o * t
    os.replace(p, os.path.join(d(piece), f"strip_{n}.png"))
    out = np.concatenate([a[:, :W - ctx], o], 1)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(p)
    print(p, out.shape[1], "x", H)


def wrap(piece, what):
    p = os.path.join(d(piece), "strip.png")
    im = Image.open(p)
    out = nb3.heal_wrap(im, what, label=f"l3_{piece}_wrap")
    q = os.path.join(d(piece), "healed.png")
    out.save(q)
    print(q, "wrap", round(nb3.wrap_score(out), 2), "mirror", round(nb3.mirror_score(out), 2))


def tone_match(new, old, bands=6):
    a = np.asarray(new.convert("RGBA"), np.float32)
    b = np.asarray(old.convert("RGBA"), np.float32)
    H, Ho = a.shape[0], b.shape[0]
    la = rgb8_to_lab(a[..., :3])
    lb = rgb8_to_lab(b[..., :3])
    out = la.copy()
    cuts = np.linspace(0, 1, bands + 1)
    centers, shifts = [], []
    for i in range(bands):
        ra = slice(int(cuts[i] * H), max(int(cuts[i] * H) + 1, int(cuts[i + 1] * H)))
        rb = slice(int(cuts[i] * Ho), max(int(cuts[i] * Ho) + 1, int(cuts[i + 1] * Ho)))
        ma = a[ra, :, 3] > 200
        mb = b[rb, :, 3] > 200
        if ma.sum() < 200 or mb.sum() < 200:
            continue
        sa, sb = la[ra][ma], lb[rb][mb]
        mu_a, mu_b = sa.mean(0), sb.mean(0)
        sd_a, sd_b = sa.std(0) + 1e-3, sb.std(0) + 1e-3
        centers.append((cuts[i] + cuts[i + 1]) / 2 * H)
        shifts.append((mu_a, mu_b, np.clip(sd_b / sd_a, 0.6, 1.6)))
    if not centers:
        return new
    ys = np.arange(H)
    for ch in range(3):
        mu_a = np.interp(ys, centers, [s[0][ch] for s in shifts])
        mu_b = np.interp(ys, centers, [s[1][ch] for s in shifts])
        k = np.interp(ys, centers, [s[2][ch] for s in shifts])
        out[..., ch] = (la[..., ch] - mu_a[:, None]) * k[:, None] + mu_b[:, None]
    rgb = lab_to_rgb8(out)
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), a[..., 3:4]], 2).astype(np.uint8))


def save_pic(name, im, units=None, extra=None):
    meta = json.load(open(BGJSON))
    os.makedirs(ARCHIVE, exist_ok=True)
    for suf in (".webp", "@half.webp"):
        src = os.path.join(OUT, name + suf)
        dst = os.path.join(ARCHIVE, name + suf)
        if os.path.exists(src) and not os.path.exists(dst):
            os.replace(src, dst)
    im = bleed(im.convert("RGBA"), 4)
    im.save(os.path.join(OUT, name + ".webp"), quality=84, alpha_quality=88, method=6, exact=True)
    a = np.asarray(im, np.float32)
    p = a.copy()
    p[..., :3] *= p[..., 3:4] / 255.0
    w2, h2 = im.width // 2, im.height // 2
    ch = [np.asarray(Image.fromarray(p[..., i]).resize((w2, h2), Image.LANCZOS)) for i in range(4)]
    b = np.stack(ch, 2)
    al = np.clip(b[..., 3:4], 0, 255)
    rgb = np.where(al > 0.5, b[..., :3] * 255.0 / np.maximum(al, 1e-3), 0)
    half = Image.fromarray(np.clip(np.concatenate([rgb, al], 2), 0, 255).astype(np.uint8))
    bleed(half, 3).save(os.path.join(OUT, name + "@half.webp"), quality=84, alpha_quality=88, method=6, exact=True)
    e = meta[name]
    e["w"], e["h"] = im.width, im.height
    if units is not None:
        e["units"] = round(units, 4)
    if extra:
        e.update(extra)
    json.dump(meta, open(BGJSON, "w"), indent=1)
    print(f"{name}: {im.width}x{im.height} units {e['units']}  {im.width * im.height * 4 / 2 ** 20:.1f} MB full")


LAYOUT = os.path.join(ROOT, "src", "data", "l3", "bg_layout.json")
QUAY_WHAT = ("a harbour quay wall at night: wet lamplit stone coping along the top, a face of big granite blocks in courses "
             "below it with iron ladders, mooring rings, timber fender posts and hanging rubber fenders, weed near the bottom")
DECK_WHAT = ("the side of a rusty warship's hull below its deck edge: a wet lamplit deck band on top, a heavy riveted gunwale, "
             "a blue-grey band with a weathered white stripe and dribbling scuppers, rust-red riveted plates below")
QUAY_SRC = 380.0
QUAY_EDGE_Y = 0.034
PPU = dict(quay=120, deck=128, docks=90, far=100, clouds=128, midships=90)
END_MARGIN = 0.15
END_CORNER = {"l": 0.994, "r": -0.995}
DECK_SRC = 256.0
BOW_AT = 2.641
BOW_HALF = 3.055
BOW_PAD = 160
MID_SCALE = 0.92


def shrink(im, w, h):
    a = np.asarray(im.convert("RGBA"), np.float32)
    p = a.copy()
    p[..., :3] *= p[..., 3:4] / 255.0
    ch = [np.asarray(Image.fromarray(p[..., i]).resize((w, h), Image.LANCZOS)) for i in range(4)]
    b = np.stack(ch, 2)
    al = np.clip(b[..., 3:4], 0, 255)
    rgb = np.where(al > 0.5, b[..., :3] * 255.0 / np.maximum(al, 1e-3), 0)
    return Image.fromarray(np.clip(np.concatenate([rgb, al], 2), 0, 255).astype(np.uint8))


def alpha_rows(im, thr=0.002):
    f = (np.asarray(im.convert("RGBA"))[..., 3] > 128).mean(1)
    rows = np.nonzero(f > thr)[0]
    return int(rows[0]), int(rows[-1])


def source(piece, name="healed.png"):
    return Image.open(os.path.join(SRC, piece, name)).convert("RGBA")


def old_pic(name):
    p = os.path.join(ARCHIVE, name + ".webp")
    if not os.path.exists(p):
        p = os.path.join(OUT, name + ".webp")
    return Image.open(p).convert("RGBA")


def fade_cols(im, n, left):
    a = np.asarray(im, np.float32).copy()
    n = max(1, int(n))
    ramp = np.clip((np.arange(n) + 0.5) / n, 0, 1)
    if left:
        a[:, :n, 3] *= ramp[None, :]
    else:
        a[:, -n:, 3] *= ramp[::-1][None, :]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def lab_stats(im):
    a = np.asarray(im.convert("RGBA"), np.float32)
    m = a[..., 3] > 200
    lab = rgb8_to_lab(a[..., :3])[m]
    return lab.mean(0).round(1), lab.std(0).round(1)


def quay_edge(im):
    top, _ = alpha_rows(im, 0.5)
    lum = np.asarray(im.convert("RGB"), np.float32).mean(2).mean(1)
    return top, top + 30 + int(np.argmax(lum[top + 30:top + 90])) - 4


def quay_geometry(im):
    W, H = im.size
    top, edge = quay_edge(im)
    r0 = max(0, top - 6)
    f = PPU["quay"] / QUAY_SRC
    h = round((H - r0) * f)
    units = h / PPU["quay"]
    base = QUAY_EDGE_Y + (edge - r0) / QUAY_SRC - units
    return r0, f, h, units, base


def set_layout_base(names, zone, value):
    lay = json.load(open(LAYOUT))
    for r in lay[zone]:
        if r.get("name") in names and "base" in r:
            r["base"] = round(value, 3)
    json.dump(lay, open(LAYOUT, "w"), indent=1)


def pack_quay():
    im = source("quay")
    W, H = im.size
    r0, f, h, units, base = quay_geometry(im)
    out = shrink(im.crop((0, r0, W, H)), round(W * f), h)
    save_pic("l3_quay", out, units, {"base": round(base, 3)})
    pier = json.load(open(LAYOUT))["pier"]["y"]
    set_layout_base({"l3_quay", "l3_quay_end_l", "l3_quay_end_r"}, "3B", pier + base)
    print("quay base", round(base, 3), "top", round(base + units, 3), "width", round(W / QUAY_SRC, 1), "units")


def gen_end(side):
    im = source("quay")
    W, H = im.size
    cw = int(round(H * 16 / 9))
    ctx = int(round(1.5 * QUAY_SRC))
    win = Image.new("RGBA", (cw, H), (0, 0, 0, 0))
    m = np.zeros((H, cw), np.uint8)
    if side == "l":
        x = W // 3
        win.paste(im.crop((x - ctx, 0, x, H)), (0, 0))
        m[:, ctx:] = 255
        come, where, rest = "left", "about three quarters of the way across the image", "Right of the corner"
    else:
        win.paste(im.crop((0, 0, ctx, H)), (cw - ctx, 0))
        m[:, :cw - ctx] = 255
        come, where, rest = "right", "about a quarter of the way across the image", "Left of the corner"
    prompt = (f"This is part of a long hand-painted strip for a 2D game: {QUAY_WHAT}. The wall comes in from the {come}. In the "
              "masked part, continue the same wall with the top edge at exactly the same height, the same coping and the same "
              f"block courses at the same heights, and END the wall at a finished corner {where}: a straight vertical corner "
              "built of big dressed corner stones from the coping down to the bottom edge, the lit coping capping the corner, "
              f"water stains and weed at its foot. {rest} there is nothing at all: empty background from top to bottom.")
    o = masked(win, m, prompt, "16:9", f"l3_quay_end_{side}")
    base = np.asarray(win, np.float32)
    n = 48
    t = np.clip((np.arange(cw) - ctx + n) / n, 0, 1) if side == "l" else np.clip((cw - ctx + n - np.arange(cw)) / n, 0, 1)
    t = t[None, :, None]
    out = base * (1 - t) + o * t
    p = os.path.join(SRC, "quay", f"end_{side}.png")
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(p)
    print(p)


def corner_of(im, side, rows):
    a = np.asarray(im.convert("RGBA"), np.float32)[rows[0]:rows[1], :, 3] / 255.0
    cols = np.nonzero(a.mean(0) > 0.5)[0]
    return int(cols[-1]) + 1 if side == "l" else int(cols[0])


def pack_end(side):
    q = source("quay")
    r0, f, h, units, base = quay_geometry(q)
    _, edge = quay_edge(q)
    im = source("quay", f"end_{side}.png")
    W, H = im.size
    c = corner_of(im, side, (edge + 40, H - 40))
    half = abs(END_CORNER[side]) + END_MARGIN
    centre = c - END_CORNER[side] * QUAY_SRC
    x0, x1 = int(round(centre - half * QUAY_SRC)), int(round(centre + half * QUAY_SRC))
    pad = Image.new("RGBA", (x1 - x0, H - r0), (0, 0, 0, 0))
    pad.alpha_composite(im.crop((max(0, x0), r0, min(W, x1), H)), (max(0, -x0), 0))
    out = shrink(pad, round((x1 - x0) * f), h)
    out = fade_cols(out, 0.5 * PPU["quay"], side == "l")
    save_pic(f"l3_quay_end_{side}", out, units, {"base": round(base, 3), "corner": END_CORNER[side]})
    print("end", side, "corner col", c, "of", W, "crop", x0, x1)


def pack_deck():
    im = source("deck")
    W, H = im.size
    top, _ = alpha_rows(im, 0.5)
    r0 = top - 10
    f = PPU["deck"] / DECK_SRC
    h = round((H - r0) * f)
    out = shrink(im.crop((0, r0, W, H)), round(W * f), h)
    units = h / PPU["deck"]
    old = json.load(open(BGJSON))["l3_deck"]
    top_y = old["base"] + old["units"]
    save_pic("l3_deck", out, units, {"base": round(top_y - units, 3)})
    print("deck rows", h, "units", round(units, 3), "width", round(W / DECK_SRC, 1))


def gen_bow():
    im = source("deck")
    W, H = im.size
    Hb = H + BOW_PAD
    cw = int(round(Hb * 21 / 9))
    ctx = int(round(1.6 * DECK_SRC))
    win = Image.new("RGBA", (cw, Hb), (0, 0, 0, 0))
    win.paste(im.crop((W - ctx, 0, W, H)), (0, BOW_PAD))
    m = np.zeros((Hb, cw), np.uint8)
    m[:, ctx:] = 255
    prompt = (f"This is the end of a long hand-painted strip for a 2D game: {DECK_WHAT}. In the masked part, continue the same "
              "hull with the same bands at the same heights for a short way, then end it in the ship's BOW, seen exactly side-on: "
              "the deck edge and a steel bow railing sweep gently upward toward the front, the stem is a raked steel edge leaning "
              "forward from the bottom edge up to the deck, with an anchor in its hawse pipe and a chain near the front. The front "
              "of the stem at deck height is about nine tenths of the way across the image. Beyond the stem there is nothing at all: "
              "empty background.")
    o = masked(win, m, prompt, "21:9", "l3_bow")
    base = np.asarray(win, np.float32)
    t = np.clip((np.arange(cw) - ctx + 48) / 48, 0, 1)[None, :, None]
    out = base * (1 - t) + o * t
    p = os.path.join(SRC, "deck", "bow.png")
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(p)
    print(p)


def pack_bow():
    d = source("deck")
    top, _ = alpha_rows(d, 0.5)
    r0 = top - 10
    im = source("deck", "bow.png")
    W, H = im.size
    deck = json.load(open(BGJSON))["l3_deck"]
    walk_row = int(round(BOW_PAD + r0 + (deck["base"] + deck["units"]) * DECK_SRC))
    a = np.asarray(im, np.float32)[..., 3] / 255.0
    band = a[walk_row - 6:walk_row + 6].mean(0)
    stem = int(np.nonzero(band > 0.5)[0][-1]) + 1
    centre = stem - BOW_AT * DECK_SRC
    x0, x1 = int(round(centre - BOW_HALF * DECK_SRC)), int(round(centre + BOW_HALF * DECK_SRC))
    bt, _ = alpha_rows(im.crop((max(0, x0), 0, min(W, x1), H)), 0.002)
    y0 = max(0, bt - 10)
    f = PPU["deck"] / DECK_SRC
    pad = Image.new("RGBA", (x1 - x0, H - y0), (0, 0, 0, 0))
    pad.alpha_composite(im.crop((max(0, x0), y0, min(W, x1), H)), (max(0, -x0), 0))
    h = round((H - y0) * f)
    out = fade_cols(shrink(pad, round((x1 - x0) * f), h), 0.5 * PPU["deck"], True)
    units = h / PPU["deck"]
    rail = [r for r in range(H) if a[r, max(0, stem - int(1.5 * DECK_SRC)):stem].mean() > 0.02]
    head = (walk_row - rail[0]) / DECK_SRC
    save_pic("l3_bow", out, units, {"base": deck["base"], "bow": BOW_AT, "head": round(head, 3)})
    print("bow stem col", stem, "of", W, "head", round(head, 3), "units", round(units, 3))


def pack_plain(piece, name, ppu, units_for, base_for):
    im = source(piece)
    W, H = im.size
    top, bottom = alpha_rows(im)
    r0, r1 = max(0, top - 4), min(H, bottom + 5)
    src_ppu = units_for(im, top, bottom)
    f = ppu / src_ppu
    h = round((r1 - r0) * f)
    out = shrink(im.crop((0, r0, W, r1)), round(W * f), h)
    units = h / ppu
    save_pic(name, out, units, {"base": round(base_for(units, top, bottom, r0, r1, src_ppu), 3)})
    print(name, out.size, "units", round(units, 3), "width", round(W / src_ppu, 1), "MB", round(out.width * out.height * 4 / 2 ** 20, 1))


def old_rows(name):
    o = old_pic(name)
    t, b = alpha_rows(o)
    meta = json.load(open(BGJSON))[name]
    ppu = o.height / meta["units"]
    return o, t, b, ppu, meta


def pack_docks():
    o, t, b, oppu, meta = old_rows("l3_mid_docks")
    pack_plain("docks", "l3_mid_docks", PPU["docks"], lambda im, top, bottom: im.height / meta["units"],
               lambda units, top, bottom, r0, r1, s: meta["base"] - (r1 - 1 - bottom) / s)


def pack_far():
    o, t, b, oppu, meta = old_rows("l3_far_harbour")
    old_h = (b - t + 1) / oppu
    old_bottom = meta["base"] + (o.height - 1 - b) / oppu
    pack_plain("far", "l3_far_harbour", PPU["far"], lambda im, top, bottom: (bottom - top + 1) / old_h,
               lambda units, top, bottom, r0, r1, s: old_bottom - (r1 - 1 - bottom) / s)


def pack_clouds():
    o, t, b, oppu, meta = old_rows("l3_clouds")
    old_h = (b - t + 1) / oppu
    old_bottom = meta["base"] + (o.height - 1 - b) / oppu
    pack_plain("clouds", "l3_clouds", PPU["clouds"], lambda im, top, bottom: (bottom - top + 1) / old_h,
               lambda units, top, bottom, r0, r1, s: old_bottom - (r1 - 1 - bottom) / s)


def pack_midships():
    o, t, b, oppu, meta = old_rows("l3_midships")
    old_h = (b - t + 1) / oppu
    old_bottom = meta["base"] + (o.height - 1 - b) / oppu
    pack_plain("midships", "l3_midships", PPU["midships"], lambda im, top, bottom: (bottom - top + 1) / (old_h * MID_SCALE),
               lambda units, top, bottom, r0, r1, s: old_bottom - (r1 - 1 - bottom) / s)


def unramp(path, x0, mirror=False, n=48, cut=12):
    a = np.asarray(Image.open(path).convert("RGBA"), np.float32).copy()
    if mirror:
        a = a[:, ::-1].copy()
    for k in range(cut, n):
        a[:, x0 + k] = np.clip(a[:, x0 + k] * n / k, 0, 255)
    l, r = a[:, x0 - 1], a[:, x0 + cut]
    for k in range(cut):
        w = (k + 1) / (cut + 1)
        a[:, x0 + k] = l * (1 - w) + r * w
    if mirror:
        a = a[:, ::-1]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(path)
    print("unramped", path, x0)


def loop_units(name):
    e = json.load(open(BGJSON))[name]
    return e["units"] * e["w"] / e["h"]


def phase_layout():
    lay = json.load(open(LAYOUT))
    L = loop_units("l3_quay")
    q = source("quay")
    f = PPU["quay"] / QUAY_SRC
    W = q.width
    ctx = int(round(1.5 * QUAY_SRC))
    el = source("quay", "end_l.png")
    er = source("quay", "end_r.png")
    _, edge = quay_edge(q)
    cl = corner_of(el, "l", (edge + 40, el.height - 40))
    cr = corner_of(er, "r", (edge + 40, er.height - 40))
    lead = (er.width - ctx - cr) / QUAY_SRC
    ends_r = [r["at"] for z in ("3A", "3B") for r in lay[z] if r["name"] == "l3_quay_end_r"]
    first_l = min(r["at"] for r in lay["3A"] if r["name"] == "l3_quay_end_l")
    w0 = first_l + END_CORNER["l"] - cl / QUAY_SRC
    c0 = (W // 3 - ctx) / QUAY_SRC
    for z in ("3A", "3B"):
        rows = [r for r in lay[z] if r["name"] == "l3_quay" and "x0" in r]
        for r in rows:
            after = [a for a in ends_r if abs(a - r["x0"]) < 1.0]
            if after:
                r["x0"] = round(after[0] + END_CORNER["r"] + lead, 3)
            elif r["x0"] < first_l:
                r["x0"] = round(w0 - c0 - 2 * L, 3)
            print(z, "quay run", r["x0"], r["x1"])
    for name in ("l3_deck", "l3_midships"):
        L = loop_units(name)
        for r in lay["3D"]:
            if r["name"] == name and "x0" in r:
                k = int(r["x0"] // L)
                r["x0"] = round(k * L, 3)
                print(name, "3D run", r["x0"], r["x1"], "loop", round(L, 3))
    json.dump(lay, open(LAYOUT, "w"), indent=1)


def stats():
    for piece, name in (("quay", "l3_quay"), ("docks", "l3_mid_docks"), ("far", "l3_far_harbour"), ("clouds", "l3_clouds"),
                        ("midships", "l3_midships"), ("deck", "l3_deck")):
        p = os.path.join(SRC, piece, "healed.png")
        if not os.path.exists(p):
            continue
        im = Image.open(p)
        o = old_pic(name)
        print(piece, "new", *lab_stats(im), "old", *lab_stats(o))


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "gen":
        gen(args[0])
    elif cmd == "extend":
        extend(args[0], args[1])
    elif cmd == "wrap":
        wrap(args[0], args[1])
    elif cmd == "end":
        gen_end(args[0])
    elif cmd == "bow":
        gen_bow()
    elif cmd == "stats":
        stats()
    elif cmd == "phase":
        phase_layout()
    elif cmd == "pack":
        for piece in args:
            {"quay": pack_quay, "end_l": lambda: pack_end("l"), "end_r": lambda: pack_end("r"), "deck": pack_deck,
             "bow": pack_bow, "docks": pack_docks, "far": pack_far, "clouds": pack_clouds, "midships": pack_midships}[piece]()
    else:
        raise SystemExit("usage: repaint_l3.py gen <piece> | extend <piece> <what> | wrap <piece> <what> | end l|r | bow | "
                         "stats | pack <piece>...")
