#!/usr/bin/env python3
import concurrent.futures as cf
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb3

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V3 = os.path.join(ROOT, "art-src", "bg", "v3")
RAW = os.path.join(V3, "raw")
FRAMES = os.path.join(V3, "frames")
SRC2 = os.path.join(ROOT, "art-src", "bg", "v2")
CON = os.path.join(ROOT, "concept")

STYLE = ("Match the painting technique and the richness of the reference images exactly: hand-painted gouache with visible "
         "confident brushwork, full saturated color, a wide value range with deep cool shadows and glowing warm light, and "
         "lovingly painted detail that rewards looking. Not pale, not washed out, no milky fog, no photographic look, no "
         "outlines. Keep the same palette and the same light as the references: the low evening sun from the right.")
STRIP = ("Paint ONE layer for a 2D side-scrolling game as a single continuous band running the full width of the image. "
         "Every part of it is different: no mirror symmetry anywhere, no repeated shapes, no single object that stands out. "
         "The far left and far right ends match in height, color and shape so the band can repeat side by side without a "
         "visible join. No text, no border, no frame.")
CLEAR = ("Everything that is not part of this layer is fully transparent, and nothing touches or is cut by the top edge "
         "of the image.")
LANE = ("The lowest part of this layer stands right behind the running characters: keep it in cool shade there (deep "
        "teal-green, blue-green, violet-grey, dark indigo-brown), a little softer and calmer, with no bright spots and no "
        "mustard yellow, orange, coral red or blue-grey steel colors.")


def src(name):
    return os.path.join(SRC2, name + ".png")


def con(n):
    return os.path.join(V3, "keys", n)


RIVER_KEY = con("11-river-run-keyframe.png")
FOREST_KEY = con("07-forest-v2-keyframe.png")
RUINS_KEY = con("08-ruins-v2-keyframe.png")
CAMP_KEY = con("01-keyframe.png")
SHORE_KEY = con("10-shore-v2-keyframe.png")

JOBS = {
    "river_far": dict(
        aspect="8:1", res="2K", transparent=False, wrap="water", refs=[src("river_a"), RIVER_KEY],
        prompt=("The first reference image is the river water of this game's background kit, the second the approved keyframe of "
                "this part of the level, a jungle river at golden hour. " + STYLE + " " + STRIP + " The layer is the FAR "
                "part of a calm river surface, seen from the side and a little above, water from edge to edge with no "
                "transparent parts. The top edge lies right under the far bank: there the water is calm and a little "
                "lighter, with small tight ripples, soft broken horizontal reflections of green jungle leaves and a few small "
                "cream and peach glints of the evening sky. Toward the bottom edge the water comes a little nearer: emerald, "
                "jade and deep teal with gentle ripples. All strokes are horizontal and evenly spread over the whole width: "
                "no bright column, no sun path, no whirlpool, no white foam patches. No bank, no plants, no rocks, no sky, "
                "no boats, no objects.")),
    "river_near": dict(
        aspect="8:1", res="2K", transparent=False, wrap="water", refs=[src("river_a"), RIVER_KEY],
        prompt=("The first reference image is the river water of this game's background kit, the second the approved keyframe of "
                "this part of the level, a jungle river at golden hour. " + STYLE + " " + STRIP + " The layer is the NEAR "
                "part of the same river, in front of the viewer, seen from the side and a little above, water from edge to "
                "edge with no transparent parts. Along the top edge the surface is emerald and jade with rounded ripples, a "
                "few lit in pale jade and soft cream at their crests and a few small cream flecks of foam; going down the "
                "water gets deeper and darker, deep teal and then indigo-blue, the ripples larger, rounder and calmer, until "
                "the bottom edge is a quiet deep blue-teal. Even over the whole width, all ripples flowing gently sideways: "
                "no bright column, no sun path, no whirlpool, no large foam. No bank, no plants, no rocks, no sky, no boats, "
                "no objects.")),
    "mid_river": dict(
        aspect="8:1", res="2K", transparent=True, wrap="heal", refs=[src("mid_river_v2"), RIVER_KEY],
        what="the far bank of a jungle river: reeds, ferns, roots and mud at the water's edge with their reflection",
        prompt=("The first reference image is the far river bank of this game's background kit (match its plants, colors and "
                "brushwork, but not its straight cut), the second the approved keyframe of this part of the level. " + STYLE +
                " " + STRIP + " The layer is the FAR BANK of a jungle river, seen across the water. From top to bottom: the "
                "top fifth of the image is empty. Then a ragged, natural silhouette of reeds, sedges, ferns, broad leaves, "
                "a few young palms and low shrubs, of different heights, their tops catching warm gold light. Below them the "
                "bank at the water's edge: dark wet mud, mossy stones and tangled roots; the edge is uneven and natural, "
                "never a straight line, with clumps of reeds and roots standing out into the water here and there. The "
                "bottom third of the image is only their soft, broken, horizontally rippled reflection on calm emerald and "
                "teal water, fading out gradually to fully transparent at the bottom edge. Cool teal-green shade along the "
                "water's edge. No tall trees, no cliffs, no sky, no buildings, no boats. " + CLEAR)),
}

KEYS = {"A": FOREST_KEY, "B": RIVER_KEY, "C": RUINS_KEY, "D": CAMP_KEY, "E": SHORE_KEY}
NAMES = {"A": "the forest, an ancient jungle in rich late-afternoon light",
         "B": "the river run, a jungle river gorge at golden hour",
         "C": "the old fort ruins, overgrown stone in rose and lilac evening light",
         "D": "the hillside army camp under a gold and orange sunset",
         "E": "the shore of ship wrecks under a magenta and orange sunset"}


def refs_text(zone, what):
    return (f"The first reference image is the {what} of this game's background kit (match its subject, colors, light and "
            f"brushwork), the second the approved keyframe of this part of the level, {NAMES[zone]}.")


def layer(name, zone, aspect, res, what, body, ref=None, lane=False, transparent=True, heal_what=None, wrap="heal",
          clear=CLEAR):
    p = refs_text(zone, what) + " " + STYLE + " " + (STRIP + " " if wrap else "") + body
    if lane:
        p += " " + LANE
    if transparent:
        p += " " + clear
    JOBS[name] = dict(aspect=aspect, res=res, transparent=transparent, wrap=wrap, refs=[src(ref or name), KEYS[zone]],
                      what=heal_what or what, prompt=p)


GROUND = ("The layer is the GROUND of the play lane, a very wide strip seen from the side and a little above. The top fifth of "
          "the image is the far edge of the ground: a low, soft, uneven natural fringe of {fringe} in shade, against the "
          "empty, fully transparent background above it (never a straight line, nothing taller than a fifth of the image). "
          "Below the fringe, from one fifth of the image height down to the bottom edge, is the walking surface: {surface}. "
          "It is brightest just below the far edge, where the characters walk, and comes toward the viewer getting darker "
          "and cooler until the bottom edge is in deep indigo shadow. The texture is even from the left edge to the right "
          "edge: no single large object, no bright column of light, nothing that points left or right, and nothing standing "
          "up on it (no plants standing up, no crates, no posts, no logs, no people).")
for _n, _z, _ref, _fringe, _surface in [
    ("ground_path", "A", "ground_path", "dark moss, small ferns, fallen leaves and twigs",
     "a forest path of packed red-brown earth with leaf litter, flat grey stepping stones half sunk in the soil, small roots "
     "and moss, with warm dapples of sunlight falling through the canopy"),
    ("ground_bank", "B", "ground_bank", "wet moss, small ferns and pebbles",
     "firm wet earth and flat slabs of rock with rounded pebbles and patches of moss, slick with water so it reflects the warm "
     "evening light in soft rose and peach"),
    ("ground_flagstone", "C", "ground_flagstone", "moss, small weeds and chipped stone edges",
     "old pale flagstones of a ruined fort, cracked and worn, with moss and grass in the joints and a few shallow puddles "
     "reflecting a lilac and rose sky"),
    ("ground_grass", "D", "ground_grass_v2", "dry golden grass tufts and small stones",
     "a trampled camp ground of dry golden grass, bare dusty earth and faint wheel ruts in warm low sunlight with long soft "
     "shadows"),
    ("ground_sand", "E", "ground_sand", "a few dark pebbles, shells and dry seaweed",
     "wet dark sand of a beach at sunset with shallow puddles and ripple marks reflecting a magenta, rose and orange sky"),
]:
    layer(_n, _z, "8:1", "2K", "ground strip", GROUND.format(fringe=_fringe, surface=_surface), ref=_ref,
          heal_what=f"the ground of a side-scrolling game: {_surface}")

JOBS["mid_river"]["seed"] = 433
JOBS["mid_river"]["prompt"] += (" The water's edge is very irregular, never a horizontal line: clumps of reeds and sedges stand "
                                "out in the shallow water in front of the bank, tangled roots and fallen branches reach out "
                                "into the water, small spits of mud and mossy stones poke out, and the line where the bank "
                                "meets the water rises and falls by a tenth of the image height along the band.")
JOBS["ground_flagstone"]["seed"] = 907
JOBS["ground_flagstone"]["prompt"] += (" Paint it as one long view of a single courtyard: every flagstone, puddle, weed and "
                                       "chipped edge is different from all the others, and no group of shapes ever comes "
                                       "back further along. There are no plants, palms or boulders on the far edge, only "
                                       "low moss and broken stone edges.")

JOBS["river_shore"] = dict(
    aspect="1:1", res="2K", transparent=True, wrap=None, refs=[os.path.join(V3, "ground_bank.png"), src("river_a"), RIVER_KEY],
    prompt=("The first reference image is the river bank ground of this game's background kit, the second its river water, the "
            "third the approved keyframe of this part of the level, a jungle river at golden hour. " + STYLE + " Paint ONE "
            "separate piece for a 2D side-scrolling game: the place where the LEFT bank of a river ends and the water begins, "
            "seen from the side and a little above like the ground and the water in the references. The land is on the left, "
            "the river on the right. The left part of the image is the bank's ground surface, wet earth, flat rock and pebbles "
            "like the first reference, filling the left edge from top to bottom. Through the middle runs the shoreline from the "
            "top edge to the bottom edge, natural and irregular, never straight: wet rounded stones and small boulders, a few "
            "roots, two or three clumps of reeds and small ferns, dark wet mud, and a thin broken line of cream foam where the "
            "water laps at them. The right part of the image, the open water, is EMPTY and fully transparent, and so is "
            "everything right of the stones and foam. The top edge is the far edge of the bank, level; nothing rises above it: "
            "no tall plants, no trees, no sky. No text, no border."),
)

layer("mid_cliffs", "B", "4:1", "4K", "river gorge cliffs",
      "The layer is the wall of the river gorge in the middle distance: towering cliffs of wet dark rock in slate-grey, warm "
      "grey and teal, streaked with water and moss, buttresses and gullies of different widths at irregular spacing, ferns "
      "and trees clinging to ledges, long vines hanging down the faces and a few thin silver threads of water. Dense jungle "
      "crowns the top with a ragged natural silhouette of tree crowns against the empty sky; the top sixth of the image is "
      "empty. The low sun lights the upper cliffs warm gold, the lower faces are in deep blue-green shade. Along the bottom "
      "edge the cliffs end in wet boulders and dense ferns that run off the bottom edge.", lane=True)
layer("mid_forest_deep", "A", "4:1", "4K", "deep forest wall",
      "The layer is the deep forest behind the clearing, a dense wall in the middle distance: many tall old trunks of "
      "different thickness at irregular spacing, hanging lianas and vines, moss and ivy, great masses of foliage in rich "
      "emerald, teal-green and blue-green shade, warm golden sunlight on leaves and bark high up and a few soft glowing gaps. "
      "The top is a ragged canopy silhouette with a few holes against the empty sky; the top eighth of the image is empty. "
      "The trunks and undergrowth run off the bottom edge.", lane=True)
layer("mid_canopy", "A", "8:1", "2K", "hanging forest canopy",
      "The layer is the edge of the forest canopy hanging into the top of the screen: thick mossy boughs run along the very "
      "top edge of the image and are cut off by it (this layer hangs from the top of the screen), with clusters of leaves, "
      "hanging lianas, moss strands and vines of many different lengths dangling down, and in two or three places a torn, "
      "faded pale canvas scrap caught in the branches. Below the dangling ends the image is empty.",
      clear="Everything that is not boughs, leaves, vines or canvas is fully transparent, and nothing touches the bottom edge.")
layer("mid_ruin_wall", "C", "4:1", "4K", "ruined fortress wall",
      "The layer is a long ruined fortress wall in the middle distance: weathered pale stone blocks in warm grey, rose and "
      "lilac, buttresses of different widths, arched windows of different sizes showing a painted view of distant blue-green "
      "hills and a pale sky, ivy and vines, small trees growing out of the top; the top is a jagged, broken silhouette of "
      "crumbled battlements and collapsed sections of different heights against the empty sky; the top sixth of the image "
      "is empty. The wall runs off the bottom edge.", lane=True)
layer("mid_terraces", "D", "4:1", "4K", "camp hillside terraces",
      "The layer is the hillside of an army camp in the middle distance: dry-stone terrace walls stepping up the hill, golden "
      "grass, canvas tents and camouflage nets on poles, a few crates and sandbags, scattered trees with round crowns; the "
      "top is the hill's grassy crest with a few trees against the empty sky; the top fifth of the image is empty. The "
      "lowest terrace wall runs off the bottom edge.", lane=True)
layer("mid_camp", "D", "8:1", "2K", "camp band",
      "The layer is the busy band of an army camp right behind the play lane: canvas tents of different sizes, stacked "
      "crates, sandbags, barrels, camouflage nets on poles, coiled rope and dry grass, all standing on the ground along the "
      "bottom edge, which they run off; above them the image is empty.", lane=True)
layer("mid_reeds", "B", "8:1", "2K", "river reeds",
      "The layer is the reed bed along the far side of the river just behind the play lane: dense reeds, sedges, rushes, "
      "a few cattails and broad-leaved water plants of many different heights in clumps with low gaps between them, their "
      "tips catching warm gold light, standing in shallow water at the bottom edge, which they run off; above their ragged "
      "natural silhouette the image is empty.", lane=True)
layer("far_hills_a", "A", "8:1", "2K", "distant jungle hills",
      "The layer is a range of distant rolling jungle hills: rich blue-green forest canopy painted in small rounded clumps, "
      "bluer and softer with distance, warm light on the sunlit slopes, a thin pale mist at their foot; the top is the soft "
      "rounded silhouette of the hills against the empty sky; the top third of the image is empty. The hills run off the "
      "bottom edge.")
layer("far_gorge", "B", "8:1", "2K", "far end of the river gorge",
      "The layer is the far end of the river gorge in the distance: forested ridges and pale blue-grey cliffs, two or three "
      "thin distant waterfalls far apart, jungle canopy in blue-green, soft golden light on the upper rocks; the top is the "
      "ragged silhouette of ridges and trees against the empty sky; the top quarter of the image is empty. It runs off the "
      "bottom edge.")
layer("far_mountains", "D", "8:1", "2K", "distant mountains",
      "The layer is a distant mountain range at sunset: soft blue and violet ridges with warm rose and gold light on their "
      "upper slopes and green forested foothills in front; the top is the mountains' silhouette against the empty sky; the "
      "top quarter of the image is empty. It runs off the bottom edge.")
layer("far_camp_hills", "D", "8:1", "2K", "distant camp hills",
      "The layer is a line of distant golden grassy hills with clumps of trees, and far apart on them two or three tiny "
      "distant tents and one small lookout tower; soft blue shade in the hollows, warm sunset light on the slopes; the top is "
      "the hills' silhouette against the empty sky; the top third of the image is empty. It runs off the bottom edge.")
CLOUD = ("Everything that is not cloud is fully transparent: there is no sky color anywhere, and no cloud touches the top or "
         "the bottom edge of the image.")
layer("clouds_day_a", "A", "8:1", "2K", "cloud bank",
      "The layer is a long bank of big, soft cumulus clouds lit by the low evening sun: peach, rose, pink and warm cream on "
      "their lit sides, lilac and soft violet in their shade, in groups of different sizes with gaps of empty sky between "
      "them.", clear=CLOUD)
layer("clouds_day_b", "A", "8:1", "2K", "thin cloud band",
      "The layer is a thin, high band of wispy, streaky evening clouds in pink, peach and lilac, long and flat, broken into "
      "streaks of different lengths with gaps of empty sky between them.", clear=CLOUD)
layer("clouds_gold", "D", "8:1", "2K", "sunset clouds",
      "The layer is a long bank of towering sunset cumulus clouds in gold, orange, coral and rose on their lit sides and "
      "violet and plum in their shade, in groups of different sizes with gaps of empty sky between them.", clear=CLOUD)
layer("clouds_a", "E", "8:1", "2K", "sunset clouds",
      "The layer is a long bank of big sunset cumulus clouds in orange, coral, rose and magenta on their lit sides and deep "
      "violet in their shade, in groups of different sizes with wide gaps of empty sky between them.", clear=CLOUD)
layer("clouds_b", "E", "8:1", "2K", "high streaky clouds",
      "The layer is a thin high band of long streaky sunset clouds in magenta, rose and orange, broken into streaks of "
      "different lengths with gaps of empty sky between them.", clear=CLOUD)
layer("near_roots", "A", "8:1", "2K", "near roots and ferns",
      "The layer is the low tangle along the forest floor just behind the play lane: thick mossy roots winding along the "
      "ground, ferns, broad leaves, mossy boulders and small plants of different heights, standing on the bottom edge, which "
      "they run off; the upper half of the image is mostly empty above their natural ragged silhouette.", lane=True)
layer("near_rubble", "C", "8:1", "2K", "near rubble",
      "The layer is the rubble along the foot of the ruined fort just behind the play lane: fallen stone blocks, broken "
      "column drums, chunks of masonry, ivy, ferns and weeds, of different heights, standing on the bottom edge, which they "
      "run off; above their natural silhouette the image is empty.", lane=True)
layer("near_posts", "D", "8:1", "2K", "camp fence posts",
      "The layer is the camp's fence just behind the play lane: weathered timber posts of different heights leaning a "
      "little, slack rope and torn camouflage netting hung between them, sandbags and tufts of dry grass at their feet, all "
      "standing on the bottom edge, which they run off; above them the image is empty.", lane=True)

SINGLE = ("Paint ONE separate piece of background art for a 2D side-scrolling game, a whole object standing on the bottom "
          "edge of the image, which it may run off. It is complete on both sides: its left and right ends are its own natural "
          "silhouette (rocks, foliage, rubble, broken edges), with empty transparent space between it and the left and right "
          "edges of the image. Nothing is cut by the left, right or top edge. No text, no border.")


def single(name, zone, aspect, what, body, ref=None, lane=True):
    p = refs_text(zone, what) + " " + STYLE + " " + SINGLE + " " + body
    if lane:
        p += " " + LANE
    p += " Everything around the object is fully transparent."
    JOBS[name] = dict(aspect=aspect, res="2K", transparent=True, wrap=None, refs=[src(ref or name), KEYS[zone]], prompt=p)


single("mid_waterfall", "B", "3:2", "waterfall",
       "The piece is a waterfall in two tiers pouring from a jungle cliff: white and pale jade water falling in broad sheets "
       "into a churning pool of spray, wet dark rocks with ferns and moss on both sides, a few trees on top, warm golden light "
       "in the spray. The rock walls on its left and right sides end in rounded masses of rock and foliage, not cut off.")
single("mid_bridge", "B", "16:9", "ruined timber trestle bridge", "The piece is the ruins of a timber trestle bridge: three "
       "or four weathered silver-brown timber towers of different heights with cross braces, broken beams and slack rope "
       "railings hanging between them, moss and vines on the timber, the deck long gone; the outermost towers lean and end "
       "in broken stumps.", ref="mid_bridge_v2")
single("mid_bridge_arch", "B", "3:2", "broken stone bridge arch", "The piece is a broken old stone bridge: one great ivy-"
       "covered arch of weathered grey stone with the ends of the span broken off raggedly in the air, a small tree growing "
       "on top, vines hanging down.")
single("mid_stilt_huts", "B", "16:9", "stilt huts", "The piece is two or three thatched huts on tall timber stilts with a "
       "plank walkway between them, ladders, nets and baskets, golden thatch, all standing on stilts whose feet run off the "
       "bottom edge.")
single("near_rocks", "B", "4:1", "river bank rocks", "The piece is a low cluster of wet mossy boulders with ferns and a few "
       "reeds, darker and in shade at the bottom.")
single("mid_ruin_arch", "C", "3:2", "ruined arcade", "The piece is a ruined arcade of the old fort: three tall round arches on "
       "heavy piers of weathered pale stone, ivy and vines, a small tree on top, the ends crumbled into broken masonry and "
       "rubble on both sides; the arches are open, with empty transparent space seen through them.")
single("near_camp", "D", "4:1", "camp supplies", "The piece is a low heap of army camp supplies: stacked crates, sandbags, a "
       "small pup tent, a barrel lying on its side and camouflage netting, with dry grass at their feet.")
single("mid_hullwall", "E", "3:2", "wrecked hull wall", "The piece is the side of a huge rusted ship hull lying wrecked on "
       "the shore: riveted plates in rust red, plum and dark iron, broken open in places, ending in torn, jagged plate edges "
       "on both sides.")
single("mid_ribcage", "E", "3:2", "ship ribs", "The piece is the bare curved iron ribs of a wrecked ship's skeleton standing "
       "on the shore, five or six tall curved ribs of different heights in rust red and dark iron with torn plates hanging, "
       "seen from the side; the open sky between them is empty and transparent.")
single("mid_bow", "E", "1:1", "wrecked ship bow", "The piece is the tall bow of a wrecked old steamship rising from the "
       "sand, rusted plates in rust red and plum, a broken railing and an anchor hawse, its torn-off stern end ragged.")
single("near_pilings", "E", "4:1", "old pilings", "The piece is a row of old wooden pilings of a broken jetty, weathered and "
       "barnacled, of different heights, with a few chains and ropes slung between them.")
single("near_wreckage", "E", "4:1", "beach wreckage", "The piece is a low heap of wreckage on the beach: broken planks, a "
       "rusted plate, a coil of chain, a cracked barrel and kelp.")


def out_path(name):
    return os.path.join(V3, name + ".png")


def raw_path(name):
    return os.path.join(RAW, name + ".png")


def water_wrap(im, frac=0.06):
    a = np.asarray(im.convert("RGBA"), np.float32)
    W = a.shape[1]
    k = max(8, int(W * frac))
    t = ((np.arange(k) + 0.5) / k)[None, :, None]
    t = t * t * (3 - 2 * t)
    head = a[:, :k] * t + a[:, W - k:] * (1 - t)
    out = np.concatenate([head, a[:, k:W - k]], axis=1)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def seam_smooth(im, R=72, sig=5):
    a = np.asarray(im.convert("RGBA"), np.float32)
    W = a.shape[1]
    r = np.roll(a, W // 2, axis=1)
    c = W // 2
    al = r[:, :, 3:4] / 255.0
    pm = r[:, :, :3] * al
    d = pm[:, c] - pm[:, c - 1]
    from scipy import ndimage
    d = ndimage.gaussian_filter1d(d, sig, axis=0)
    both = np.minimum(al[:, c, 0], al[:, c - 1, 0])[:, None]
    d *= both
    for k in range(R):
        w = 0.5 * (1 - k / R)
        for x, sgn in ((c + k, -1), (c - 1 - k, 1)):
            m = al[:, x, 0] > 0.02
            pm[m, x] += sgn * w * d[m]
    r[:, :, :3] = np.where(al > 0.02, np.clip(pm / np.maximum(al, 0.02), 0, 255), r[:, :, :3])
    return Image.fromarray(np.roll(r, -(W // 2), axis=1).astype(np.uint8))


def finish(name, im):
    job = JOBS[name]
    if job.get("wrap") == "water":
        return water_wrap(nb3.match_ends(im))
    if job.get("wrap") == "heal":
        if im.height > 1400:
            im = im.resize((round(im.width * 1280 / im.height), 1280), Image.LANCZOS)
        return seam_smooth(nb3.heal_wrap(im, job["what"], label="l1_heal_" + name))
    return im


def gen(name, force=False):
    job = JOBS[name]
    os.makedirs(RAW, exist_ok=True)
    rp = raw_path(name)
    if force or not os.path.exists(rp):
        im = nb3.wide(job["prompt"], job["refs"], job["aspect"], job["res"], job["transparent"], seed=job.get("seed"),
                      label="l1_" + name)
        im.save(rp)
    im = Image.open(rp).convert("RGBA")
    out = finish(name, im)
    out.save(out_path(name))
    return f"{name}: {out.size[0]}x{out.size[1]} wrap {nb3.wrap_score(out):.2f} mirror {nb3.mirror_score(out):.2f}"


SHEETS = {
    "river_far": "The water flows slowly to the right: every ripple and reflection stroke drifts a little to the right from one "
                 "row to the next and gently changes shape, the small glints twinkle, appearing and fading. A calm, living river.",
    "river_near": "The water flows to the right: every ripple drifts to the right from one row to the next, swells and settles, "
                  "the lit crests and small foam flecks shift, break up and form again. Calm but clearly moving water.",
}


CROPS = {"river_far": (0, 440), "river_near": (250, 704)}


def sheet(name, force=False):
    d = os.path.join(FRAMES, name)
    if not force and os.path.exists(os.path.join(d, "07.png")):
        return f"{name}: frames exist"
    os.makedirs(d, exist_ok=True)
    band = Image.open(out_path(name)).convert("RGBA")
    W, H = band.size
    r0, r1 = CROPS.get(name, (0, H))
    band = band.crop((0, r0, W, r1))
    frames = nb3.register(nb3.sheet(band, SHEETS[name], 8, "4K", label="l1_sheet_" + name))
    for i, f in enumerate(frames):
        water_wrap(nb3.match_ends(f)).save(os.path.join(d, f"{i:02d}.png"))
    return f"{name}: 8 frames {frames[0].size}"


def count():
    n = 0
    with open(nb3.LOG) as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) > 1 and parts[1].startswith("l1_"):
                n += 1
    return n


def main():
    a = sys.argv[1:]
    force = "--force" in a
    a = [x for x in a if x != "--force"]
    cmd, names = a[0], a[1:]
    if cmd == "count":
        print(count())
        return
    if cmd == "smooth":
        for n in names:
            p = out_path(n)
            im = seam_smooth(Image.open(p))
            im.save(p)
            print(f"{n}: wrap {nb3.wrap_score(im):.2f}")
        return
    if cmd == "check":
        for n in names or sorted(JOBS):
            p = out_path(n)
            if os.path.exists(p):
                im = Image.open(p)
                print(f"{n:20s} {im.size[0]}x{im.size[1]} wrap {nb3.wrap_score(im):.2f} mirror {nb3.mirror_score(im):.2f}")
        return
    fn = {"gen": lambda n: gen(n, force), "heal": lambda n: gen(n, False), "sheet": lambda n: sheet(n, force)}[cmd]
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fn, n): n for n in names}
        for f in cf.as_completed(futs):
            try:
                print(f.result(), flush=True)
            except Exception as e:
                print(f"{futs[f]}: FAILED {e}", flush=True)
    print("level 1 calls so far:", count())


if __name__ == "__main__":
    main()
