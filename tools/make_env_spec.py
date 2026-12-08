#!/usr/bin/env python3
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDIT = "openai/gpt-image-2.6/sunburst/edit"
KEY = "@concept/01-keyframe.png"
HERO = "@concept/02-hero-sheet.png"
CAST = "@concept/03-enemy-lineup.png"
BOSS = "@concept/04-boss-sheet.png"

VERSION = {"scrap_wave": 2,
           "title_wide": 2, "title_tall": 2,
           "muzzle_big": 2,
           "smoke": 2,
           "sandbags": 2,
           "near_camp": 2}


def out(folder, name, ext="png"):
    v = VERSION.get(name, 1)
    return f"art-src/{folder}/{name}{'' if v == 1 else f'_v{v}'}.{ext}"


BG_TAIL = ("Hand-painted gouache background art for a side-scrolling game, matching the reference keyframe exactly in "
           "technique, brushwork, palette and golden-hour light (sun low on the right): coral, gold and peach light, "
           "sea-teal and indigo shadows, oxide red and rust. Strict side view with a level horizon, no perspective "
           "convergence toward a vanishing point in the middle. No characters, no vehicles in motion, no animals, no birds, "
           "no text, no numbers, no flags, no lanterns, no antennas.")
PROP_TAIL = ("Drawn as a hand-inked animation cel prop in the same style as the reference: brush-pen ink outlines of varying "
             "weight in deep indigo-brown, opaque gouache colours with crisp shadow shapes, warm coral light from the upper "
             "right and cool teal shadow, lovingly drawn wear (dents, rivets, chipped paint). Strict side view, as in a "
             "side-scrolling game. Only this object, centred with a little margin: no ground, no cast shadow, no people, no "
             "text, no numbers. Transparent background.")
FX_TAIL = ("Hand-drawn cel effects animation in the manner of classic 1990s arcade and feature-film effects animators: "
           "opaque painted shapes with crisp edges and a thin coloured ink line on the outer edge, strong clear silhouettes "
           "that change shape from frame to frame, drawn on twos. Nothing else in frame: no ground, no characters, no text, "
           "no soft glow, no gradients. Transparent background.")

STYLE = ("The reference image is the approved keyframe of this game. Match its technique, brushwork, palette and light "
         "exactly (opaque gouache with visible brush strokes, soft atmospheric haze, coral and gold light from the low sun "
         "on the right, sea-teal and indigo shadows), but do NOT copy its composition, characters or foreground: paint only "
         "the one parallax layer described here, as a separate piece of background art. ")
NOT_HERE = (" Absolutely none of these: no lighthouse, no lamps hanging from posts or wires other than plain bare bulbs, "
            "no masts, aerials, radio masts, radar or dishes, no railway tracks, rails or wagons, no wheels, no birds, no city "
            "skyline or tower blocks, no balloons, no flags or pennants, no signs, no writing, no numbers, no people.")
CUTOUT = (" It is a clean cut-out on a fully transparent background: it stands on a perfectly straight, level base line "
          "along the bottom edge of the picture, where it is cut off cleanly; around it is only empty transparent space: no "
          "sky, no clouds, no sea, no ground plane, no puddles, no mist outside its silhouette, no cast shadow, no loose "
          "floating bits, nothing else.")
MISTY = (" Its lowest part, the bottom {pct} of its height, is painted pale, hazy and low in contrast, as if seen through "
         "warm golden-peach mist, with very little detail and no strong darks; the rich detail, strong darks and the "
         "warm rim light are kept higher up. The mist stays inside the silhouette.")
FAR = (" It is far away: painted nearly flat, as pale hazy blue-violet and lilac silhouettes with only soft peach light "
       "catching the upper edges, small details lost in the haze, very low contrast, exactly like the distant ships and "
       "cranes in the reference.")
FG = (" It is very close to the camera and in deep shadow: dark indigo-brown and near-black, almost a silhouette, with "
      "only a thin warm coral rim light along its upper edges, painted with simple bold shapes (it will be blurred).")

bg, fx, props, ui = [], [], [], []


def B(name, prompt, w, h, transparent=True, ref=KEY):
    inp = {"prompt": prompt, "image_urls": [ref] if isinstance(ref, str) else ref, "image_size": {"width": w, "height": h},
           "output_format": "png", "quality": "high"}
    if transparent:
        inp["background"] = "transparent"
    bg.append({"name": name, "endpoint": EDIT, "out": out("bg", name), "input": inp})


B("sky", STYLE + "Paint only the empty SKY as a tall square backdrop. The colour runs in level horizontal bands, even "
  "from the left edge to the right edge: at the very bottom a warm pale gold and peach haze glowing just above an unseen "
  "horizon; above it soft peach, then coral-pink, then rose and warm magenta, and at the very top a deep dusky violet "
  "with a hint of indigo. A few long, thin, flat streaks of lilac and coral stratus cloud with gold-lit undersides float "
  "across the middle and upper sky, painted with loose visible gouache strokes and a little paper texture, like the sky "
  "in the reference. No sun disc, no big heaped clouds, no sea, no land, no horizon objects. " + BG_TAIL, 2048, 2048, False)

B("clouds_a", STYLE + "Paint only one long bank of towering golden-hour cumulus clouds, like the big billowing clouds in "
  "the reference: heaped, cauliflower-topped towers of different heights rising from a flat, level, hazy base, lit coral, "
  "peach and gold from the low sun on the right, with soft lilac, mauve and dusky rose shadow sides on the left, painted "
  "with the same bold gouache brushwork and crisp-edged paint shapes. The bank stretches across most of the picture width; "
  "its left and right ends taper off and do not touch the edges of the picture, and its flat base is near the bottom "
  "edge. Only the clouds, on a fully transparent background: no sky colour behind or between them, no sun, no sea, no "
  "land, no rays. " + BG_TAIL, 3072, 1536)

B("clouds_b", STYLE + "Paint only a long, loose band of high golden-hour clouds: drifting rows of small rounded "
  "altocumulus puffs and a few longer flat wisps, lit coral and gold underneath with pale lilac and rose tops, thinning "
  "out toward both ends, which do not touch the edges of the picture. They are lighter and flatter than towering "
  "cumulus, painted with loose crisp-edged gouache strokes like the reference. Only the clouds, on a fully transparent "
  "background: no sky colour behind or between them, no sun, no sea, no land. " + BG_TAIL, 3072, 1024)

B("sea", STYLE + "Paint only the calm SEA as a very wide strip. The top tenth of the picture is plain pale gold-peach sky "
  "haze; below it, a perfectly level, ruler-straight, crisp horizon line runs the full width of the picture, and the sea "
  "fills everything below it. Near the horizon the water is pale lilac-blue and peach, reflecting the sunset; lower down "
  "it is drawn in long horizontal gouache strokes of coral, gold, pale teal and lilac, with many small bright gold glints "
  "spread evenly over the whole width (no single sun path, no bright column). Toward the bottom the water turns into very "
  "shallow tidal water over pale wet sand flats, light and glassy with soft sky reflections. The whole strip is calm, "
  "pale and low in contrast, the same from left to right. Nothing stands on the water: no ships, no cranes, no posts, no "
  "rocks, no buoys, no land on the horizon, no sun. " + BG_TAIL, 3072, 1024, False)

B("sun", STYLE + "Paint only the setting SUN as a big round disc, like the sun in the reference: warm pale lemon-gold in "
  "the centre with soft horizontal bands of coral and apricot across its lower half, a clean round edge, painted in "
  "opaque gouache with a slightly uneven brushed surface. Centred in the picture with a wide empty margin all round. Only "
  "the disc on a fully transparent background: no glow painted around it, no rays, no clouds, no sea, no horizon line, "
  "no reflection. " + BG_TAIL, 1024, 1024)

B("far_wrecks_a", STYLE + "Paint only a distant row of three huge derelict cargo freighters run aground far out on the "
  "horizon, seen in strict side view (broadside), overlapping a little, of different lengths: long low hulls with blocky "
  "bridge houses and short square funnels, one of them partly cut apart so a few curved ribs show against the light. "
  "Plain superstructures with no masts and nothing on the roofs. Their waterlines all sit on one perfectly straight level "
  "base line at the very bottom of the picture, where they are cut off: no water below them, no reflections." + FAR +
  CUTOUT + NOT_HERE + " " + BG_TAIL, 3840, 1280)

B("far_wrecks_b", STYLE + "Paint only a distant group of wrecks on the horizon, seen in strict side view: one enormous "
  "half-dismantled tanker in the middle, its bow end cut away into a ragged open section with ribs and decks showing, a "
  "smaller rusting coaster lying a little tilted to its left, and the low flat stub of a hull that has been cut down to "
  "its keel on the right. Plain blocky deck houses with no masts and nothing on the roofs. Their waterlines all sit on "
  "one perfectly straight level base line at the very bottom of the picture, where they are cut off: no water below "
  "them, no reflections." + FAR + CUTOUT + NOT_HERE + " " + BG_TAIL, 3840, 1280)

B("far_cranes", STYLE + "Paint only a distant row of three tall shipyard cranes standing on a long low quay, seen in "
  "strict side view: two tall lattice-steel portal cranes on four straddling legs, each with a small cabin and a long "
  "angled lattice jib with a cable and a hanging grab bucket, like the cranes in the reference, and between them one "
  "tall box-girder gantry crane shaped like a wide square arch with a trolley on top. The crane legs stand on the quay, "
  "and the quay's straight level top edge and its bottom sit on the very bottom of the picture." + FAR + CUTOUT +
  NOT_HERE + " " + BG_TAIL, 3840, 1536)

MID = (" It is in the middle distance: full colour, but with soft contrast and a light veil of warm haze, like the hull "
       "and scaffolding in the reference.")
B("mid_hull_ribs", STYLE + "Paint only the enormous cut-open hull of a beached derelict freighter, like the great hull in "
  "the reference, seen in strict side view (broadside) with no perspective: on the left, the stern still has its tall "
  "curved wall of rusted oxide-red and faded teal plating with a row of round portholes and long rust streaks; from the "
  "middle to the right, the plating has been cut away to show the hull's huge curved steel ribs standing in a row, joined "
  "by horizontal stringers and the edge of a deck, with ragged torch-cut plate edges and hanging scraps of plate, so the "
  "sky shows between the ribs. The whole wreck fits inside the picture with its top edge visible and a little space "
  "above it; its flat keel line stands on the bottom edge." + MID + MISTY.format(pct="quarter") + CUTOUT + NOT_HERE +
  " " + BG_TAIL, 3072, 2048)

B("mid_hull_bow", STYLE + "Paint only the towering bow of a colossal derelict freighter run aground on the shore, seen "
  "in strict side view with the bow pointing to the LEFT: a great sweeping prow of rusted oxide-red and weathered teal-grey "
  "plating with rows of rivets, a big anchor hawse hole with a short length of heavy chain hanging from it, long rust "
  "streaks, patched plates and a few torch-cut square holes; the top of the bow has a plain bulwark edge. On the right "
  "the hull ends in a ragged vertical torch-cut edge that shows the plate thickness and two or three bare ribs. The whole "
  "bow fits inside the picture with a little space above it; its flat bottom stands on the bottom edge." + MID +
  MISTY.format(pct="quarter") + CUTOUT + NOT_HERE + " " + BG_TAIL, 3072, 2048)

B("mid_scaffold", STYLE + "Paint only a tall free-standing shipyard scaffolding tower in strict side view, like the "
  "scaffolding in the reference: four storeys of lashed timber poles and rusty steel pipes with diagonal cross braces, "
  "plank walkways on each level, ladders between the levels, two faded teal and olive canvas tarps tied to it, coils of "
  "rope, a simple timber hoist arm with a pulley and a hook at the top, and one string of plain bare light bulbs on a "
  "wire. It is an open lattice: the gaps between the poles are empty and transparent. Its feet stand on the bottom edge."
  + MID + MISTY.format(pct="quarter") + CUTOUT + NOT_HERE + " " + BG_TAIL, 3072, 2048)

B("mid_workshops", STYLE + "Paint only a cluster of patched tin workshop shacks built on timber stilts, in strict side "
  "view, like the workshops in the reference: two storeys of sheds with corrugated iron roofs in faded teal, rust and "
  "grey, patched walls, plank walkways with simple handrails and ladders, open workshop fronts glowing warm orange inside "
  "with workbenches, hanging tools and gas bottles (no people), stacked oil drums, a canvas awning, short stove pipes, "
  "and one string of plain bare light bulbs on a wire. The stilts stand on the bottom edge." + MID +
  MISTY.format(pct="third") + CUTOUT + NOT_HERE + " " + BG_TAIL, 3072, 2048)

B("mid_crane", STYLE + "Paint only one huge rusty shipyard crane in strict side view, closer and bigger than the cranes "
  "in the reference: a tall lattice-steel tower on four splayed lattice legs standing on square concrete footings, an "
  "operator's cabin with dark windows, a machinery house with a counterweight at the back, and a long lattice jib reaching "
  "out and up to the right with a cable hanging down to a big open steel grab bucket. Painted oxide red and rust with "
  "teal-blue shadows. The concrete footings stand on the bottom edge." + MID + MISTY.format(pct="fifth") + CUTOUT +
  NOT_HERE + " " + BG_TAIL, 3072, 2048)

B("mid_gantry", STYLE + "Paint only one massive steel gantry crane in strict side view, straddling the shipyard like a "
  "giant square arch: two tall braced box-girder legs standing on square concrete footings, joined at the top by a wide "
  "horizontal girder beam, with a trolley under the beam and a heavy hook block hanging on cables, ladders and caged "
  "stairs up one leg, a small cabin under the beam. Riveted, rust-streaked, faded teal-grey paint with oxide-red patches. "
  "The concrete footings stand on the bottom edge." + MID + MISTY.format(pct="fifth") + CUTOUT + NOT_HERE + " " +
  BG_TAIL, 3072, 2048)

B("mid_dockgate", STYLE + "Paint only the great closed steel gate of a dry dock, in strict side view, seen straight on: "
  "a towering wall of riveted steel plates with heavy horizontal ribs and big bolts, streaked with rust and water stains, "
  "standing between two massive weathered concrete-and-stone dock piers; along its top a narrow walkway with a simple "
  "pipe handrail, two big winch housings and a heavy chain running down to the gate. Painted rust, oxide red and "
  "weathered teal-grey. The bottom of the gate and the piers stand on the bottom edge." + MID +
  MISTY.format(pct="quarter") + CUTOUT + NOT_HERE + " " + BG_TAIL, 3072, 2048)

NEAR = (" It stands just behind the play lane, so it is painted a step darker, quieter and lower in contrast than the "
        "characters will be, in muted weathered colours (grey-brown, faded teal, slate blue, bleached timber), with no "
        "large areas of yellow, red or orange.")
B("near_fence", STYLE + "Paint only a long, low, rickety shore fence in strict side view, running the full width of the "
  "picture: weathered timber posts of uneven heights, some leaning, joined by sagging ropes and strands of rusty wire, a "
  "few nailed planks, a torn faded canvas sheet tied between two posts, a coil of rope hanging from one post. The posts "
  "stand on the bottom edge." + NEAR + MISTY.format(pct="half") + CUTOUT + NOT_HERE + " " + BG_TAIL, 3072, 1024)

B("near_containers", STYLE + "Paint only a stack of three old steel shipping containers in strict side view: two side "
  "by side on the bottom and one on top, offset, dented and weathered, painted faded teal-blue and dusty grey-green with "
  "rust streaks and patches, corrugated sides, door bars and hinges on the end of one. Blank: no writing, no numbers, no "
  "logos, no stripes. They stand on the bottom edge." + NEAR + MISTY.format(pct="half") + CUTOUT + NOT_HERE + " " +
  BG_TAIL, 3072, 1536)

B("near_scrap", STYLE + "Paint only a long, low heap of shipbreaking scrap in strict side view: bent steel plates "
  "leaning together, cut girders and pipes, a broken winch drum, a coil of cable, a cracked porthole frame, a tangle of "
  "chain and a few loose rivets on top. No wheels, no tyres. The heap rests on the bottom edge." + NEAR +
  MISTY.format(pct="half") + CUTOUT + NOT_HERE + " " + BG_TAIL, 3072, 1024)

B("near_shed", STYLE + "Paint only a small patched tin shed in strict side view: a lean-to corrugated iron roof, walls "
  "of mismatched sheets in faded teal-grey and bleached timber, a plank door standing ajar, a workbench under a little "
  "awning with a vice and hanging tools, two gas cylinders and a stack of planks leaning against the wall, a short stove "
  "pipe. It stands on the bottom edge." + NEAR + MISTY.format(pct="half") + CUTOUT + NOT_HERE + " " + BG_TAIL,
  3072, 1536)

B("near_hullwall", STYLE + "Paint only the INSIDE wall of a giant ship's hull, seen straight on from inside the hull "
  "(strict side view, flat, no perspective), filling the whole picture to its top and to both side edges: a towering "
  "wall of riveted steel plates divided by tall vertical steel frames at regular spacing and two horizontal stringers, "
  "with a few pipes and a steel ladder fixed to it, rust streaks and patched plates, warm light from the openings. Four or "
  "five big, ragged, torch-cut openings have been cut right through the plating, of different shapes and sizes, at "
  "different heights; through these openings there is NOTHING: they are completely empty holes, fully transparent. The "
  "wall is painted in muted rust-brown, slate blue and teal-grey, a step quieter than the play lane, with no large areas "
  "of yellow or bright red." + MISTY.format(pct="fifth") + " Fully transparent background showing through the openings; "
  "the wall's bottom edge is a straight level line at the bottom of the picture." + NOT_HERE + " " + BG_TAIL, 3072, 2048)

B("near_deckrail", STYLE + "Paint only the edge of a ship's deck in strict side view, running the full width of the "
  "picture: a low steel bulwark wall of riveted plates with a simple handrail of round steel posts and two horizontal "
  "pipe handrails on top of it, two squat mooring bitts, a coil of rope, a closed hatch cover, peeling teal-grey paint "
  "and rust. It stands on the bottom edge." + NEAR + MISTY.format(pct="half") + CUTOUT + NOT_HERE + " " + BG_TAIL,
  3072, 1024)

GROUND = (" The texture is even from the left edge to the right edge, with no single large objects, no bright column "
          "of sun reflection and nothing that points left or right, so the strip can be repeated side by side. ")
B("ground_sand", STYLE + "Paint only the GROUND of the play lane as a very wide strip of wet, reflective tidal sand, "
  "seen from the side and a little above, like the wet sand the characters run on in the reference. From the top: a "
  "narrow band of glassy wet sand at the water's edge; then, in the upper third of the picture, a broad, flat, smooth "
  "band of firm wet sand that is LIGHT, pale and calm, mirroring the peach, coral and lilac sky with very little texture "
  "(this is where the characters walk); below that the sand comes toward the viewer with shallow puddles reflecting the "
  "sky, soft ripples, a few pebbles and half-buried rusty bolts, slowly getting darker and cooler until the bottom edge "
  "is deep indigo-brown shadow." + GROUND + "No posts, no crates, no chains, no planks, no boats, no footprints. " +
  BG_TAIL, 3072, 1024, False)

B("ground_deck", STYLE + "Paint only the GROUND of the play lane as a very wide strip of a ship's worn steel deck, seen "
  "from the side and a little above. In the upper third of the picture, a broad, flat band of worn steel deck plates "
  "that is LIGHT and calm: pale grey-teal steel polished by wear so it reflects the peach and coral sky, with only faint "
  "plate seams and fine rows of rivets running level from side to side (this is where the characters walk). Below it the "
  "deck plates come toward the viewer, more weathered, with rust blooms, scuffs, weld seams, bolts and a few shallow "
  "puddles reflecting the sky, slowly getting darker and cooler until the bottom edge is deep indigo shadow." + GROUND +
  "No hatches, no crates, no chains, no railings. " + BG_TAIL, 3072, 1024, False)

B("ground_dock", STYLE + "Paint only the GROUND of the play lane as a very wide strip of an old timber dock, seen from "
  "the side and a little above. The upper third of the picture is the flat walking surface: long weathered planks running "
  "level from side to side, bleached pale silver-grey and honey, worn smooth and lit warm by the low sun, LIGHT and calm "
  "with little texture (this is where the characters walk), with a few rows of iron nail heads. Below the front edge of "
  "the planks, a thick timber edge beam with big iron bolts, and under it the shadowy space below the dock: timber "
  "piles and cross braces standing in dark water, getting darker and cooler until the bottom edge is deep indigo." +
  GROUND + "No crates, no ropes, no bollards, no boats. " + BG_TAIL, 3072, 1024, False)

LOW = (" The shape is low and wide: everything stays in the bottom part of the picture, nothing rises up tall, and it "
       "ends inside the picture with a little empty margin on the left and right.")
B("fg_chain", STYLE + "Paint only a huge rusty anchor chain with big oval links, seen in strict side view very close to "
  "the camera, lying in a long low sagging curve across the bottom of the picture from the left edge to the right edge, "
  "a few links resting on the bottom edge." + LOW + FG + CUTOUT + " " + BG_TAIL, 3072, 1024)
B("fg_bollard", STYLE + "Paint only a squat cast-iron mooring bollard with a thick frayed rope wrapped around its neck "
  "and trailing off to one side, seen in strict side view very close to the camera, standing on the bottom edge." + FG +
  CUTOUT + " " + BG_TAIL, 2048, 1536)
B("fg_net", STYLE + "Paint only a heap of draped cargo netting with thick knotted ropes, a few cork floats and a loose "
  "rope end, piled low in a long mound, seen in strict side view very close to the camera, resting on the bottom edge."
  + LOW + FG + CUTOUT + " " + BG_TAIL, 3072, 1024)
B("fg_rib", STYLE + "Paint only one single huge curved steel hull rib (a ship's frame) with a ragged torch-cut top, "
  "rising from the bottom edge and arching up and over to the right, seen in strict side view very close to the camera, "
  "with rivet holes and a scrap of plate still attached." + FG + CUTOUT + " " + BG_TAIL, 1536, 2048)
B("fg_debris", STYLE + "Paint only a low pile of shipbreaking debris, seen in strict side view very close to the "
  "camera: chunks of torn steel plate, a bent pipe end, a few big bolts and a cracked timber block, resting on the bottom "
  "edge." + LOW + FG + CUTOUT + " " + BG_TAIL, 3072, 1024)
B("fg_cable", STYLE + "Paint only a thick frayed steel wire cable lying in a loose low coil with one long end snaking "
  "away along the ground, seen in strict side view very close to the camera, resting on the bottom edge." + LOW + FG +
  CUTOUT + " " + BG_TAIL, 3072, 1024)

FKEY = "@concept/05-forest-keyframe.png"
SCRIPT = "@concept/06-colour-script.png"
ZONE_TEXT = {
    "A": "This piece belongs to zone A, the forest path (the first panel of the colour script): soft sage, moss and "
         "olive greens, warm pale bark browns and pale sandy light, a misty golden-green afternoon glow.",
    "B": "This piece belongs to zone B, the river crossing (the second panel of the colour script): pale blue-green "
         "water and mist, soft sage and blue-green foliage, pale warm grey stone, clear cool afternoon light.",
    "C": "This piece belongs to zone C, the old fort ruins (the third panel of the colour script): warm pale grey "
         "stone, soft sage ivy and moss, pale blue sky light, quiet and airy.",
    "D": "This piece belongs to zone D, the hillside camp (the fourth panel of the colour script): warm golden "
         "late-afternoon light, dry pale golden-green grass, faded olive-khaki canvas, soft lilac-blue distant hills.",
    "AC": "This piece is shared by zones A to C (the first three panels of the colour script): a soft, pale, hazy "
          "afternoon in muted harmonious colours.",
    "AD": "This piece is shared by zones A to D (the first four panels of the colour script): soft, pale and hazy, in "
          "muted harmonious colours that sit well in all four.",
}
FSTYLE = ("The FIRST reference image is the approved keyframe of this game: a calm forest path in play. Match its painting "
          "technique and its calm exactly: opaque gouache with soft visible brush strokes, big simple shapes, soft "
          "atmospheric mist, a narrow range of muted harmonious colours, low contrast and very little small detail. The "
          "SECOND reference image is the colour script of the level: five panels, left to right zone A forest, zone B "
          "river crossing, zone C old fort ruins, zone D hillside camp, zone E sunset shore. {zone} Do NOT copy either "
          "image's composition, characters or foreground: paint only the one parallax layer described here, as a "
          "separate piece of background art. ")
FCALM = (" Keep it calm and simple: large soft shapes, gentle mist, muted harmonious colours, low contrast, very little "
         "fine detail, nothing busy, sparkly or high in contrast.")
FCAST = (" Never use the characters' colours: no mustard yellow, no coral red or bright red, no steel blue-grey; greens "
         "are soft sage and moss, stone is warm pale grey, water is pale blue-green.")
FNO = (" Absolutely none of these anywhere: no animals of any kind, no birds, no insects, no butterflies, no moths, no "
       "bees, no dragonflies, no fireflies, no frogs, no fish, no lily pads, no bright flowers, no sunflowers, no "
       "mushrooms, no campfire, no fire, no smoke, no embers, no lanterns or lamps, no bells, no wind chimes, no radios, "
       "no antennas, no lighthouse, no tower blocks, no flags or pennants, no signs, no writing, no letters, no numbers, "
       "no symbols, no carvings, no people, no weapons.")
FTAIL = " " + BG_TAIL + " In this zone, oxide red and rust appear only as tiny accents, if at all."
FMISTY = (" Its lowest part, the bottom {pct} of its height, is painted pale, hazy and low in contrast, as if seen through "
          "soft pale mist, with very little detail and no strong darks; the detail and the darks are kept higher up. The "
          "mist stays inside the silhouette.")
FFAR = (" It is far away: painted nearly flat, as pale hazy blue-green and blue-grey shapes with soft light on the upper "
        "edges, small details lost in the haze, very low contrast, like the distant hills on the right of the first "
        "reference image.")
FNEAR = (" It stands just behind the play lane, so it is painted a step quieter, softer and lower in contrast than the "
         "characters will be, in muted colours, with no large dark areas and no bright highlights.")
FFG = (" It is very close to the camera and in shadow: dark deep green-indigo and brown, but still painted with its form, "
       "with a thin warm golden rim light along its upper edges, in simple bold shapes, like the dark leaves and roots in "
       "the bottom corners of the first reference image.")
FTILE = (" Its left and right ends are cut off by the picture's side edges at about the same height, so the strip can be "
         "repeated side by side; nothing large or eye-catching sits at either end.")
FGROUND = (" The whole picture is filled by the ground, seen from the side and a little above as in a side-scrolling game: "
           "no sky, no horizon, no trees or plants standing up, no objects standing on it. The upper part of the picture "
           "is the flat walking surface: LIGHT in value, calm and softly lit by the afternoon sun, with little texture; "
           "toward the bottom the ground comes nearer, with a little more texture, and slowly gets darker and cooler "
           "until the bottom edge is in deep soft shadow.")


def F(name, zone, prompt, w, h, transparent=True):
    B(name, FSTYLE.format(zone=ZONE_TEXT[zone]) + prompt + FCALM + FCAST + FNO + FTAIL, w, h, transparent,
      ref=[FKEY, SCRIPT])


F("sky_day", "AC", "Paint only the empty SKY as a tall square backdrop: a soft, pale, hazy afternoon sky. The colour runs "
  "in level horizontal bands, even from the left edge to the right edge: at the bottom a pale warm cream haze, above it a "
  "very pale soft green-blue, at the top a gentle faded sky-blue. Two or three very faint, soft, flat wisps of pale "
  "cloud. No sun disc, no hills, no trees, no ground: nothing but sky.", 2048, 2048, False)
F("sky_gold", "D", "Paint only the empty SKY as a tall square backdrop: an open golden late-afternoon sky. The colour "
  "runs in level horizontal bands, even from the left edge to the right edge: at the bottom a warm pale gold and cream "
  "haze, above it soft peach, then pale lilac, at the top a soft dusky lavender-blue. A few long, soft, flat streaks of "
  "pale lilac and peach cloud. No sun disc, no hills, no trees, no ground: nothing but sky.", 2048, 2048, False)
F("clouds_day_a", "AD", "Paint only one long, low bank of soft rounded cumulus clouds in strict side view, stretching "
  "across the whole width of the picture, like the clouds in the third and fourth panels of the colour script: soft "
  "cream-white tops lit warm by the afternoon sun, pale lilac-grey shaded undersides, soft painted edges, a flat level "
  "underside along the bottom. A clean cut-out on a fully transparent background: no sky colour behind or around the "
  "clouds, no ground, no sun." + FTILE, 3072, 1024)
F("clouds_day_b", "AD", "Paint only a loose row of five or six separate small, soft, puffy clouds in strict side view, "
  "spread across the whole width of the picture at slightly different heights: soft cream-white tops lit warm by the "
  "afternoon sun, pale lilac-grey undersides, soft painted edges. A clean cut-out on a fully transparent background: no "
  "sky colour behind or around the clouds, no ground, no sun." + FTILE, 3072, 1024)

F("far_hills_a", "AD", "Paint only a long range of distant rolling hills in strict side view across the whole width of "
  "the picture: two or three soft rounded overlapping ridges, the nearer one a little darker, with a hazy fringe of tiny "
  "soft treetops along their crests, like the distant hills on the right of the first reference image." + FFAR +
  " The hills stand on a flat level base along the bottom edge." + CUTOUT + FTILE, 3072, 1024)
F("far_hills_b", "AD", "Paint only a long, low band of distant forest treetops in strict side view across the whole "
  "width of the picture: soft rounded tree crowns of different sizes standing close together, their lower part melting "
  "into pale mist, like the band of distant trees below the hills in the first reference image." + FFAR +
  " The band stands on a flat level base along the bottom edge." + CUTOUT + FTILE, 3072, 1024)

F("mid_trees_mist", "A", "Paint only a row of tall forest trees in the misty middle distance, in strict side view, "
  "across the whole width of the picture: straight soft trunks of different thickness at irregular spacing, rising to "
  "the top edge, where their soft leafy crowns are cut off; their lower trunks fade into pale golden-green mist, with a "
  "few soft low bushes between them along the bottom. Pale, hazy and soft, a clear step paler and simpler than the big "
  "trunks in the first reference image. The gaps between the trunks are empty and fully transparent." +
  FMISTY.format(pct="third") + CUTOUT + FTILE, 3072, 1536)
TRUNK = ("Paint only ONE huge ancient forest tree trunk in strict side view, like the big trunks in the first reference "
         "image, standing from the bottom edge of the picture up past the top edge, which cuts it off: massive bark in "
         "warm grey-brown with soft moss, big spreading mossy roots at its foot, warm afternoon light on its right side "
         "and cool soft green shade on its left. {v} It is a single trunk with nothing around it." +
         FMISTY.format(pct="quarter") + CUTOUT)
F("mid_trunk_a", "A", TRUNK.format(v="It stands straight, with one big lower branch reaching out to the left near the "
  "top, carrying a soft clump of leaves."), 2048, 3072)
F("mid_trunk_b", "A", TRUNK.format(v="It leans gently to the right and divides into two thick limbs near the top, with a "
  "soft hollow low in the bark."), 2048, 3072)
F("mid_trunk_c", "A", TRUNK.format(v="It is very thick and straight, with deep bark furrows, long moss on its roots and "
  "a few short broken branch stubs."), 2048, 3072)
F("mid_canopy", "A", "Paint only a band of leafy forest canopy hanging down from the top edge of the picture, in strict "
  "side view, across the whole width: big soft clumps of sage and olive leaves, sunlit pale gold-green on their upper "
  "edges and soft blue-green in the shade, with a few thin branches. The top of the foliage is cut off cleanly by the "
  "straight top edge of the picture; its lower edge is soft, ragged and irregular, hanging lower in places. Everything "
  "below the foliage is empty and fully transparent: no sky, no trunks, no ground, no mist outside the leaves." + FTILE,
  3072, 1024)

F("mid_waterfall", "B", "Paint only a distant tall waterfall in mist, in strict side view, like the waterfall in the "
  "second panel of the colour script: a soft white and pale blue-green curtain of falling water pouring over a wide rock "
  "ledge in two tiers, pale spray and mist rising at its foot, soft mossy pale grey cliffs on either side with soft "
  "blue-green trees growing on and above them. Pale, soft and hazy, low in contrast. Its misty foot stands on a flat level "
  "base along the bottom edge." + FMISTY.format(pct="quarter") + CUTOUT, 3072, 2048)
F("mid_bank_trees", "B", "Paint only a row of soft riverbank trees and bushes in strict side view across the whole width "
  "of the picture: rounded soft crowns of sage and blue-green of different sizes, slender pale trunks, low soft bushes "
  "along the bottom. Hazy and soft." + FMISTY.format(pct="third") + CUTOUT + FTILE, 3072, 1536)

RUIN = " Big simple shapes of weathered blocks of warm pale grey stone, soft sage ivy and moss, grass tufts on its broken top."
F("mid_ruin_arch", "C", "Paint only one great ruined stone archway of an old fort, in strict side view, seen straight on: "
  "a tall round arch of big blocks with a broken wall stub on each side, ivy hanging from the arch." + RUIN +
  " Through the arch there is NOTHING: the opening is completely empty and fully transparent." +
  FMISTY.format(pct="quarter") + CUTOUT, 3072, 2048)
F("mid_ruin_tower", "C", "Paint only the broken stump of an old fort's square stone tower, in strict side view: squat, "
  "about as wide as it is tall, its top half-collapsed and ragged, with two small round-topped window openings that are "
  "completely empty and fully transparent, ivy climbing one side." + RUIN + " It must not look like a lighthouse or a tall "
  "building: it is a low ruin." + FMISTY.format(pct="quarter") + CUTOUT, 2048, 2048)
F("mid_ruin_wall", "C", "Paint only a long ruined stone fort wall in strict side view across the whole width of the "
  "picture: tall at the left with a few broken battlements, stepping down to the right where it has partly fallen, with "
  "two round-topped window openings that are completely empty and fully transparent." + RUIN +
  FMISTY.format(pct="third") + CUTOUT, 3072, 1536)

F("mid_hillside", "D", "Paint only a gentle grassy hillside in strict side view: a soft rounded slope rising from the "
  "lower left to the upper right, covered with dry pale golden-green grass, a few soft rounded trees and bushes on it and "
  "one pale weathered rock outcrop, lit warm by the low late-afternoon sun. Soft and hazy. It stands on a flat level base "
  "along the bottom edge." + FMISTY.format(pct="quarter") + CUTOUT, 3072, 1536)
F("mid_watchtower", "D", "Paint only a simple low timber watch platform of a hillside camp in strict side view: four "
  "sturdy log legs with cross braces, a small plank platform at about twice a man's height with a simple log railing, a "
  "plain sloping plank roof on four short posts, and a plain timber ladder leaning up to the platform. Weathered pale "
  "grey-brown timber. It is a low stand, not a tower: nothing on top of the roof." + FMISTY.format(pct="quarter") + CUTOUT,
  2048, 2048)
F("mid_tents", "D", "Paint only a group of three faded olive-khaki canvas camp tents of different sizes in strict side "
  "view: ridge tents with soft sagging canvas, guy ropes and pegs, patched and sun-bleached, one with its door flap tied "
  "open showing a soft dark interior; a couple of plain wooden crates and a few sandbags at their feet. No markings, no "
  "fire." + FMISTY.format(pct="third") + CUTOUT, 3072, 1536)

F("near_ferns", "A", "Paint only a long low band of soft forest ferns and undergrowth in strict side view across the "
  "whole width of the picture: big soft fern fronds and leafy bushes of muted sage and moss green at uneven heights, a few "
  "low mossy stones." + FNEAR + FMISTY.format(pct="half") + CUTOUT + FTILE, 3072, 1024)
F("near_log", "A", "Paint only one long fallen mossy tree log lying on its side in strict side view, like the fallen log "
  "in the first reference image: a broken jagged stump end, a few short broken branch stubs, soft moss along its top and "
  "a few small ferns at its foot." + FNEAR + FMISTY.format(pct="half") + CUTOUT, 3072, 1024)
F("near_marker", "A", "Paint only one plain old weathered standing stone waymarker in strict side view, like the mossy "
  "stone in the first reference image: an upright slab of pale grey stone with a rounded top, soft moss on its top and "
  "soft lichen, a few fern fronds and grass at its foot. Completely plain: no writing, no carving, no symbols." + FNEAR +
  FMISTY.format(pct="half") + CUTOUT, 1536, 1536)
F("near_river", "B", "Paint only a long band of calm shallow river water in strict side view across the whole width of "
  "the picture, seen from the side and a little above: pale blue-green water with soft level reflections of the sky and "
  "gentle ripples, a few smooth pale stones just breaking the surface, and along the top of the water the soft far bank "
  "of low pale pebbles and soft sage grass. The water's bottom edge is a straight level line along the bottom of the "
  "picture; above the far bank everything is empty and fully transparent." + FNEAR + FTILE, 3072, 1024)
F("near_boulders", "B", "Paint only a low cluster of big smooth rounded river boulders in strict side view: pale warm "
  "grey stone with soft moss on their tops, a few smaller stones and grass tufts between them." + FNEAR +
  FMISTY.format(pct="half") + CUTOUT, 3072, 1024)
F("near_ruinwall", "C", "Paint only a long low ruined stone wall of an old fort in strict side view across the whole "
  "width of the picture, about as high as a man: a row of small round-topped arched openings through it that are "
  "completely empty and fully transparent, a broken uneven top with grass tufts and soft ivy, big blocks of warm pale grey "
  "stone." + FNEAR + FMISTY.format(pct="half") + CUTOUT + FTILE, 3072, 1024)
F("near_rubble", "C", "Paint only a low heap of fallen fort stones in strict side view: broken square blocks and rounded "
  "stones of warm pale grey, soft moss and grass tufts between them." + FNEAR + FMISTY.format(pct="half") + CUTOUT,
  3072, 1024)
F("near_camp", "D", "Paint only a low row of camp gear in strict side view: two small low faded olive canvas tents, a "
  "stack of plain wooden supply crates, a few sandbags and a coil of rope, all low and wide. No markings, no fire. "
  "Nothing behind them: no hills, no mountains, no trees, no sky; only the camp gear itself on transparency." +
  FNEAR + FMISTY.format(pct="half") + CUTOUT, 3072, 1024)
F("near_posts", "D", "Paint only a long low fence of weathered pale timber posts of slightly uneven heights, joined by "
  "sagging ropes, in strict side view across the whole width of the picture, with tufts of dry pale grass at their feet."
  + FNEAR + FMISTY.format(pct="half") + CUTOUT + FTILE, 3072, 1024)

F("ground_path", "A", "Paint only the GROUND of the play lane as a very wide strip of a pale sandy dirt forest path, like "
  "the path the characters run on in the first reference image: pale warm sand-beige packed earth with soft dappled "
  "patches of sunlight, a few small flat pale stones, a thin fringe of soft sparse grass only along the very top edge." +
  FGROUND + GROUND, 3072, 1024, False)
F("ground_bank", "B", "Paint only the GROUND of the play lane as a very wide strip of a riverside bank of pale rounded "
  "pebbles and fine gravel: pale warm grey, cream and soft blue-green-grey stones, packed flat where people walk." +
  FGROUND + GROUND, 3072, 1024, False)
F("ground_bridge", "B", "Paint only the GROUND of the play lane as a very wide strip of a timber footbridge in strict side "
  "view: in the upper part of the picture the bridge deck seen a little from above, weathered pale silver-grey planks "
  "laid across, LIGHT and calm; below its front edge a thick timber edge beam; under the beam short square timber posts "
  "at regular spacing going down into calm pale blue-green water, with rope lashings around the posts and simple cross "
  "braces; the water reflects the sky and gets darker and cooler toward the bottom edge. No sky, no railings above the "
  "deck." + GROUND, 3072, 1024, False)
F("ground_flagstone", "C", "Paint only the GROUND of the play lane as a very wide strip of the pale worn flagstones of an "
  "old fort courtyard: big irregular flat stones of warm pale grey, worn smooth, with thin lines of grass and moss in the "
  "joints." + FGROUND + GROUND, 3072, 1024, False)
F("ground_grass", "D", "Paint only the GROUND of the play lane as a very wide strip of the trodden ground of a hillside "
  "camp: short dry pale golden-green grass worn down to pale warm dirt along the walking band, soft and even." + FGROUND +
  GROUND, 3072, 1024, False)

F("fg_leaves_a", "A", "Paint only one big clump of broad forest leaves and a fern rising from the bottom edge near the "
  "LEFT side of the picture, seen in strict side view very close to the camera; it is wider than it is tall." + LOW + FFG +
  CUTOUT, 3072, 1024)
F("fg_leaves_b", "A", "Paint only a long low band of broad leaves and small bushes along the bottom edge of the picture, "
  "seen in strict side view very close to the camera, uneven and soft along its top." + LOW + FFG + CUTOUT, 3072, 1024)
F("fg_root", "A", "Paint only one big gnarled mossy tree root arching low along the bottom of the picture, seen in strict "
  "side view very close to the camera, like the roots in the bottom right corner of the first reference image." + LOW +
  FFG + CUTOUT, 3072, 1024)
F("fg_rocks", "B", "Paint only a low group of smooth rounded river rocks resting on the bottom edge of the picture, seen "
  "in strict side view very close to the camera, with a few wet highlights." + LOW + FFG + CUTOUT, 3072, 1024)
F("fg_reeds", "B", "Paint only a low clump of river reeds and long grass blades rising from the bottom edge of the "
  "picture, seen in strict side view very close to the camera, leaning a little to the right." + LOW + FFG + CUTOUT,
  3072, 1024)
F("fg_rubble", "C", "Paint only a low heap of fallen square stone blocks and broken stones resting on the bottom edge of "
  "the picture, seen in strict side view very close to the camera, with a little moss." + LOW + FFG + CUTOUT, 3072, 1024)
F("fg_grass", "D", "Paint only a long low band of tall dry grass tufts along the bottom edge of the picture, seen in "
  "strict side view very close to the camera, swaying a little to the right." + LOW + FFG + CUTOUT, 3072, 1024)

FX = {
    "muzzle": (KEY, "A carbine muzzle flash pointing to the RIGHT that plays once over 8 frames. The gun muzzle is just off "
               "the left edge, at the middle of the frame height, and the flash starts at the left-middle edge. Frame 1: a "
               "small hot white-yellow four-pointed star. Frame 2: a sharp spiky flash: white core, yellow and orange "
               "petals, one long pointed tongue reaching right. Frame 3: the biggest, a wide diamond of yellow-white fire "
               "with orange edges and two short side spikes. Frame 4: smaller, breaking into three flame tongues. Frames 5 "
               "to 8: a little curl of pale grey smoke drifts right and up and thins away to nothing."),
    "muzzle_big": (KEY, "A heavy gun muzzle blast pointing to the RIGHT that plays once over 8 frames. The muzzle is at the "
                   "left edge, at the middle of the frame height, and the WHOLE effect stays inside the frame on every "
                   "frame, never reaching the right edge or the top or bottom edge (keep a wide empty margin there). "
                   "Frame 1: a hot white-yellow star at the muzzle. Frames 2 and 3: a cone of yellow-white and orange fire "
                   "bursts out to the right, reaching about halfway across the frame, with jagged side spikes and a "
                   "white-hot core. Frame 4: the fire shrinks and a small roll of grey-brown smoke pours out. Frames 5 to "
                   "8: the smoke drifts forward and upward as a few rounded puffs, thins into curls and vanishes, all "
                   "within the middle of the frame."),
    "spark": (KEY, "Bullet sparks on steel that play once over 8 frames, centred. Frame 1: a tiny white flash. Frames 2 and "
              "3: a tight fan of short straight bright yellow-white spark streaks sprays out up and to the left, with a "
              "small orange star of impact at the centre. Frames 4 to 6: the streaks fly further, curve downward and "
              "turn orange. Frames 7 and 8: only a few tiny falling orange dots remain, then nothing. A small, "
              "one-sided spray, not a round burst."),
    "hit": (CAST, "A cartoon impact puff that plays once over 8 frames, centred. Frame 1: a small sharp white-yellow star. "
            "Frames 2 and 3: a round cloud of tan and dusty grey puffs bursts outward, with two small yellow five-pointed "
            "cartoon stars popping out of it. Frames 4 to 6: the puffs billow and spread, the stars spin and shrink. "
            "Frames 7 and 8: the dust breaks into a few small curls and fades away."),
    "explosion": (KEY, "A cartoon explosion on the ground that plays once over 8 frames, centred a little below the middle "
                  "of the frame. Frame 1: a sharp white-yellow flash star. Frames 2 and 3: it bursts into a big spiky "
                  "ball of yellow and orange fire with a white-hot core, with a few chunks of scrap metal flung out. "
                  "Frames 4 to 6: the fire curls into rolling rounded puffs of dark brown-grey smoke with orange "
                  "undersides that rise and billow. Frames 7 and 8: the smoke breaks into shrinking curls and is almost "
                  "gone. One big rounded blast, not a ring of streaks."),
    "explosion_big": (BOSS, "A huge cartoon explosion that plays once over 8 frames, centred a little below the middle of "
                      "the frame. Frame 1: a big white-yellow flash. Frames 2 and 3: a towering mushroom of yellow, orange "
                      "and red fire bursts upward with a white-hot core, flinging bent oxide-red armour plates, bolts and "
                      "chunks of metal outward. Frames 4 to 6: it becomes a rolling column of dark charcoal-brown smoke "
                      "with fiery orange undersides, the plates tumbling. Frames 7 and 8: the smoke spreads into big "
                      "drifting puffs and starts to break apart. One big rounded blast, not a ring of streaks."),
    "dust": (KEY, "A landing dust puff that plays once over 8 frames. It sits on an invisible ground line at the bottom of "
             "the frame, centred. Frame 1: a small flat puff of tan sand dust at the centre bottom. Frames 2 to 4: two "
             "rolling curls of dust spread outward to the left and to the right along the ground, low and wide. Frames "
             "5 to 7: the curls rise a little, thin out and break into small wisps. Frame 8: almost nothing left."),
    "smoke": (BOSS, "One puff of thick smoke rising from a point at the bottom centre of the frame, playing over 8 frames so "
              "that it can repeat: frame 1 a small dark charcoal-brown puff with a warm orange underside just above the "
              "bottom centre; frames 2 to 4 it swells and rises, drifting slightly to the left; frames 5 and 6 it is near "
              "the top half of the frame and starts to thin and break into curls; frames 7 and 8 only a few small faint "
              "curls remain high up, almost gone. Frame 8 is nearly empty so the next puff can follow."),
    "splash": (KEY, "A water splash in a shallow puddle that plays once over 8 frames. It sits on an invisible water line "
               "at the bottom of the frame, centred. Frame 1: a small flat ring of white water. Frames 2 and 3: a crown "
               "of pale blue-white water shoots up with a few round droplets. Frames 4 and 5: the crown reaches its "
               "highest, droplets fly out to both sides. Frames 6 to 8: it falls back into small drops and a low ripple, "
               "then nothing."),
    "flame": (BOSS, "A small fire burning on a broken steel edge, in a seamless 8-frame loop: three or four tongues of "
              "yellow, orange and red flame lick upward from a flat line at the bottom centre of the frame, swaying and "
              "flickering into different shapes on every frame, with one or two small flame flecks breaking off at the "
              "top. No wood, no logs, no fuel visible, no smoke."),
    "stars": (CAST, "A cartoon dizzy effect in a seamless 8-frame loop: three small bright yellow five-pointed stars with "
              "dark orange outlines circle around in a flat horizontal ellipse in the middle of the frame, like the "
              "stars over a knocked-out cartoon character's head. Each frame they have moved one eighth of the way "
              "round the ellipse; the star at the back is a little smaller. Only the three stars: no ring, no birds, no "
              "head."),
    "canopy": (CAST, "Using the patched oxide-red and cream striped parachute canopy of the paratrooper in the reference "
               "lineup as the design, draw the empty parachute alone collapsing to the ground, playing once over 8 "
               "frames: frame 1 the round canopy fully open with its lines hanging below; frames 2 and 3 it sags and "
               "tilts; frames 4 to 6 it folds over and crumples down as it falls; frames 7 and 8 it lies as a flat "
               "rumpled heap of striped cloth at the bottom centre of the frame. No soldier, no person."),
}
for name, (ref, d) in FX.items():
    size = 960 if name in ("explosion_big", "explosion") else 832
    fx.append({"name": "fx_" + name, "endpoint": EDIT, "out": out("fx", name, "gif"),
               "input": {"prompt": "Using the reference image only for its style and palette, draw: " + d + " " + FX_TAIL,
                         "image_urls": [ref], "image_size": {"width": size, "height": size}, "background": "transparent",
                         "output_format": "gif", "frame_count": 8, "frame_duration_ms": 80, "quality": "medium"}})

SHEET = (" Every item is a separate hand-inked cel prop drawn in the same style as the reference images: brush-pen ink "
         "outlines of varying weight in deep indigo-brown, opaque gouache colours with crisp shadow shapes, warm coral "
         "light from the upper right and cool teal shadow, lovingly drawn wear. Strict side view, as in a side-scrolling "
         "game. The items are centred in their grid cells, evenly spaced with wide empty gaps between them, none touching "
         "or overlapping and none crossing into a neighbouring cell. No labels, no letters, no numbers, no frames or "
         "boxes around the items, no ground, no cast shadows. Transparent background.")


def P(name, prompt, w, h, refs, folder="props", quality="high"):
    (props if folder == "props" else ui).append(
        {"name": name, "endpoint": EDIT, "out": out(folder, name),
         "input": {"prompt": prompt, "image_urls": refs, "image_size": {"width": w, "height": h},
                   "background": "transparent", "output_format": "png", "quality": quality}})


P("sheet_proj", "Using the reference images for the style and the cast's weapons, draw a prop sheet with exactly 8 small "
  "separate game projectiles in a grid of 4 columns and 2 rows, each drawn large in its cell. Top row, left to right: "
  "(1) a bullet tracer: a short straight horizontal streak of hot yellow-white light pointing RIGHT, with a pale yellow "
  "body, a white-hot rounded head on the right, tapering to a thin point on the left, and a thin warm orange ink edge; "
  "(2) one small round steel shotgun pellet with a hot yellow-white glint; (3) a stubby fat round launcher grenade shell "
  "lying horizontal pointing RIGHT: an olive-drab rounded nose and a short brass base, no fins, no flame; (4) a classic "
  "olive-green hand grenade with a segmented pineapple body, a steel lever and a pull ring. Bottom row, left to right: "
  "(5) an enemy round: a big perfectly round glowing orb with a pure white core, a hot coral-pink body and a thin dark "
  "indigo outline, like a bright candy ball; (6) an enemy hand grenade: a round dark iron grenade with an oxide-red band "
  "and a bone-white stripe and a short fuse cap; (7) a big fat artillery cannon shell lying horizontal pointing RIGHT: a "
  "dark steel ogive nose with a copper driving band and a brass body, no fins, no flame, no smoke trail; (8) one small "
  "empty brass cartridge case lying horizontal." + SHEET, 2048, 1024, [KEY, HERO])

P("sheet_props", "Using the reference images for the style and the shipyard props, draw a prop sheet with exactly 8 "
  "separate game props in a grid of 4 columns and 2 rows. Top row, left to right: (1) a sturdy square wooden supply "
  "crate of weathered planks with corner battens and iron corner plates; (2) a rusty oxide-red steel oil drum standing "
  "upright, with two rolled hoops and one bone-white band, dented; (3) a long low wall of stacked burlap sandbags, two "
  "rows high and about two and a half times as wide as it is tall, lumpy and tied; (4) a tall rough timber post with "
  "iron bands, a coil of rope wound round its middle and a frayed rope end hanging. Bottom row, left to right: (5) one "
  "broken weathered crate plank with splintered ends and a bent nail; (6) the enemy soldiers' dented oxide-red steel "
  "helmet with one bone-white stripe, shown alone, empty, from the side; (7) an entrenching shovel with a wooden handle "
  "and a dented steel blade, lying horizontal; (8) the shield trooper's tall rectangular oxide-red steel riot shield "
  "with one bone-white stripe and a small viewing slit, shown alone and upright." + SHEET, 2048, 1024, [KEY, CAST])

P("sheet_pickups", "Using the reference images for the style and the heroine's gear, draw a sheet with exactly 6 "
  "separate game pickups in a grid of 3 columns and 2 rows, each the same size. Top row, left to right: (1) a small "
  "olive-green steel ammunition crate with rope handles and riveted corners, its front side painted with a big clear "
  "cream pictogram of a machine gun with a long barrel and a bipod; (2) the same olive-green ammunition crate with a big "
  "cream pictogram of a pump shotgun; (3) the same olive-green ammunition crate with a big cream pictogram of a "
  "stubby single-shot grenade launcher with a fat short barrel. Bottom row, left to right: (4) an open wooden box packed "
  "with four olive-green pineapple hand grenades; (5) a plump glossy coral-red heart, drawn like a painted cartoon "
  "heart with a cream highlight and a dark outline; (6) a round brass medal with an embossed five-pointed star, hanging "
  "from a short plain teal ribbon. The pictograms are simple bold silhouettes with no letters." + SHEET, 1536, 1024,
  [KEY, HERO])

P("platform", "Using the reference image for the style and its scaffolding, draw one long scaffold plank deck seen in "
  "strict side view: a level walkway of thick weathered timber planks laid lengthwise on a steel pipe frame, with short "
  "cross braces and rope lashings underneath, spanning the whole width of the picture from the left edge to the right "
  "edge. Its top edge is perfectly straight and level. It is the same along its length, with no end posts and nothing "
  "standing on it, so copies can be placed end to end. " + PROP_TAIL.replace("Only this object, centred with a little "
  "margin", "Only this deck, reaching both side edges of the picture"), 2304, 768, [KEY])

P("sandbags", "Using the reference images for the style and the sandbags in them, draw one sandbag wall in strict side "
  "view: a short stack of plump, lumpy burlap sandbags, exactly three rows high with exactly three sandbags in each "
  "row, the rows offset like brickwork, tied at the ends. The whole stack is only about two and a half times as wide as "
  "it is tall. " + PROP_TAIL, 1536, 768, [KEY, CAST])

P("container", "Using the reference image for the style, draw one low steel cargo box in strict side view, about three "
  "and a third times as wide as it is tall: a squat riveted steel container with corrugated sides, reinforced corners "
  "and a flat top, painted faded teal-blue with rust streaks and dents, blank with no writing. " + PROP_TAIL, 2048, 768,
  [KEY])

P("scrap_wave", "Using the reference images for the style, draw one low wide heap of scrap metal being shoved forward "
  "by a bulldozer, in strict side view: bent oxide-red and rusty steel plates, a crushed oil drum, twisted pipes, chain, "
  "broken planks and gravel heaped into a rolling wave shape that is tallest on its left side and tumbles over toward "
  "the left, with a few chunks flying off the top. About three times as wide as it is tall. Only the heap of scrap: "
  "no bulldozer, no blade, no machine, no vehicle, no tracks. " + PROP_TAIL, 2048, 1024, [KEY])

BTN = (" Each button is a round painted steel button seen perfectly flat and straight-on: a thick bevelled ring of "
       "riveted gunmetal-blue steel with chipped paint and a warm coral rim highlight on its upper right, around a "
       "slightly domed face of weathered dark teal-slate painted steel; on the face, one big, bold, simple pictogram "
       "painted in warm cream with a dark indigo-brown ink outline, filling about half of the face and instantly "
       "readable at a small size. All buttons are exactly the same size and design apart from the pictogram, in the "
       "ink-and-gouache style of the reference, evenly spaced in a tidy grid with wide empty gaps, none touching. No "
       "letters, no words, no numbers anywhere, no cast shadows. Transparent background.")
P("buttons_a", "Draw a sheet of exactly 6 game buttons in a grid of 3 columns and 2 rows. Top row, left to right: (1) "
  "JUMP: a bold upward-pointing chevron; (2) ROLL: a thick curved arrow sweeping around in a forward somersault "
  "curve; (3) GRENADE: a classic pineapple hand grenade with its lever and ring. Bottom row, left to right: (4) FIRE: a "
  "crosshair (a circle with four short ticks and a centre dot); (5) PAUSE: two upright rounded bars; (6) PLAY: one "
  "rounded triangle pointing right." + BTN, 1920, 1280, [KEY], "ui")
P("buttons_b", "Draw a sheet of exactly 6 game buttons in a grid of 3 columns and 2 rows. Top row, left to right: (1) "
  "RESTART: a thick circular arrow going round almost a full turn; (2) SOUND ON: a loudspeaker with two curved sound "
  "waves; (3) SOUND OFF: the same loudspeaker with no waves, crossed out by one bold diagonal coral-red stroke. Bottom "
  "row, left to right: (4) AUTO-FIRE ON: a crosshair surrounded by a circular arrow going round it; (5) AUTO-FIRE OFF: "
  "the same crosshair with circular arrow, crossed out by one bold diagonal coral-red stroke; (6) a plain button with an "
  "empty face and no pictogram." + BTN, 1920, 1280, [KEY], "ui")
P("stick", "Draw exactly 2 separate interface pieces side by side with a wide gap, both seen perfectly flat and "
  "straight-on. Left: a joystick base: a wide shallow round dish of riveted gunmetal-blue painted steel with a bevelled "
  "rim, a slightly darker recessed centre, and four small cream arrow notches pointing up, down, left and right just "
  "inside the rim. Right: a joystick knob, about half the width of the base: a chunky round domed knob of weathered dark "
  "teal-slate painted steel with a ring of rivets, a cream highlight on its upper right and a coral rim light. Painted in "
  "the ink-and-gouache style of the reference with deep indigo-brown ink outlines. No letters, no numbers, no cast "
  "shadows. Transparent background.", 2048, 1024, [KEY], "ui")
P("deck_panel", "Draw a wide rectangular panel of riveted steel plate filling the entire picture edge to edge, seen "
  "perfectly flat and straight-on, for the control area of a game: several overlapping weathered steel plates in dark "
  "teal-slate and gunmetal blue with rows of round rivets along the seams, chipped paint, soft rust blooms, a few "
  "scratches and a faint warm coral light along the top edge, which has a thicker riveted edge strip. Calm and fairly "
  "dark in the middle so buttons stand out on it. The plates and seams run evenly from left to right so the panel can be "
  "repeated side by side. Painted in the ink-and-gouache style of the reference. No letters, no numbers, no symbols, no "
  "buttons.", 2048, 1024, [KEY], "ui")
ICON = (" Each icon is a chunky, simple, instantly readable emblem painted in the ink-and-gouache style of the "
        "reference: opaque gouache colours with one crisp shadow tone and a small cream highlight, and a bold deep "
        "indigo-brown brush-pen outline, so it reads at a small size on any background. All icons are about the same "
        "size, centred in their grid cells, evenly spaced with wide empty gaps, none touching. No letters, no words, no "
        "numbers, no circles or frames around the icons, no cast shadows. Transparent background.")
P("icons_a", "Draw a sheet of exactly 8 game interface icons in a grid of 4 columns and 2 rows. Top row, left to "
  "right: (1) a full heart, plump and glossy coral-red; (2) an empty heart: the same heart shape as a dark hollow "
  "outline with a dim slate-grey inside; (3) a classic olive-green pineapple hand grenade; (4) a big bold arrow "
  "pointing RIGHT, warm gold-yellow with a coral shadow. Bottom row, left to right, each weapon lying horizontal and "
  "pointing RIGHT: (5) the heroine's carbine from the reference sheet: an M4-style carbine with a grenade-launcher tube "
  "under its barrel; (6) a heavy machine gun with a long barrel, a bipod and an ammunition belt; (7) a pump shotgun; "
  "(8) a stubby single-shot grenade launcher with a fat short barrel." + ICON, 2048, 1024, [KEY, HERO], "ui")
P("icons_b", "Draw a sheet of exactly 6 game interface icons in a grid of 3 columns and 2 rows. Top row, left to right: "
  "(1) a brass stopwatch with a winding crown; (2) a thick rope tied in a big knot; (3) a coral-red heart with a "
  "jagged crack running down its middle. Bottom row, left to right: (4) two stacked bold upward chevrons with a small "
  "flame on top, gold and coral; (5) a round brass medal with an embossed five-pointed star hanging from a short plain "
  "teal ribbon; (6) the same medal again." + ICON, 1536, 1024, [KEY, HERO], "ui")

TITLE = (" Keep exactly the same hand-painted ink-and-gouache technique, palette and golden-hour light as the reference "
         "keyframe. It is a pure painting: no lettering, no logo, no text, no numbers, no interface, no flags, no birds or "
         "other animals.")
ui.append({"name": "title_wide", "endpoint": EDIT, "out": out("ui", "title_wide"),
           "input": {"prompt": "Recompose the FIRST image (the game's keyframe) as a calm, heroic 16:9 title painting for "
                     "the game. The shipbreaking shore at golden hour: the towering cut-open rusted hull with its ribs and "
                     "scaffolding on the left, the glittering sea, the hazy blue far wrecks and cranes and the low sun on "
                     "the right under a tall sky of coral and gold cumulus. The heroine from the SECOND image (sand-tan "
                     "helmet with brass goggles, mustard-yellow field jacket, long tattered coral-red scarf blowing in the "
                     "wind, olive trousers, carbine held across her chest) stands confidently on a low heap of scrap in "
                     "the lower left third, seen from the side, looking out to the right toward the sea. No enemies. The "
                     "upper middle of the picture is open sky with soft clouds, and the lower middle and lower right are a "
                     "calm stretch of wet reflective sand with little detail, so an icon button can sit there." + TITLE,
                     "image_urls": [KEY, HERO], "image_size": {"width": 2560, "height": 1440}, "output_format": "png",
                     "quality": "high"}})
ui.append({"name": "title_tall", "endpoint": EDIT, "out": out("ui", "title_tall"),
           "input": {"prompt": "Recompose the FIRST image (the game's keyframe) as a calm, heroic tall 9:16 title "
                     "painting for the game. The shipbreaking shore at golden hour: the towering cut-open rusted hull with "
                     "its ribs and scaffolding rising up the left side, the glittering sea and the low sun on the right "
                     "with hazy blue far wrecks and cranes on the horizon, and a tall sky of coral and gold cumulus filling "
                     "the upper half. The heroine from the SECOND image (sand-tan helmet with brass goggles, "
                     "mustard-yellow field jacket, long tattered coral-red scarf blowing in the wind, olive trousers, "
                     "carbine held across her chest) stands confidently on a low heap of scrap a little below the middle, "
                     "seen from the side, looking out to the right toward the sea. No enemies. The top quarter is calm open "
                     "sky, and the bottom fifth is a calm stretch of wet reflective sand with little detail, so an icon "
                     "button can sit there." + TITLE,
                     "image_urls": [KEY, HERO], "image_size": {"width": 1440, "height": 2560}, "output_format": "png",
                     "quality": "high"}})

FIX = ("Keep this painting exactly as it is, with the same composition, heroine, colours, light and brushwork. Change only "
       "the distant ships and cranes on the horizon: remove every mast, aerial, radar, spar, pole and thin vertical line "
       "from the ships' superstructures and decks, so each ship has only plain blocky deck houses and short square "
       "funnels. The cranes keep their jibs and grab buckets. Also make sure the little lights strung on the scaffolding "
       "are plain bare bulbs on a wire. No text, no lettering, no flags, no birds.")
for t in ("title_wide", "title_tall"):
    job = next(j for j in ui if j["name"] == t)
    v1 = f"art-src/ui/{t}.png"
    ui.append({"name": t + "_v1", "endpoint": EDIT, "out": v1, "input": job["input"]})
    job["input"] = {"prompt": FIX, "image_urls": ["@" + v1], "image_size": dict(job["input"]["image_size"]),
                    "output_format": "png", "quality": "high"}

FTITLE = (" Paint it exactly in the technique, calm and light of the FIRST image: opaque gouache with soft visible brush "
          "strokes, big simple shapes, soft mist, muted harmonious greens and warm golden afternoon light, low contrast in "
          "the background. It is a pure painting: no lettering, no logo, no text, no numbers, no interface, no flags, no "
          "insignia. Absolutely no animals, no birds, no insects, no fire, no lanterns.")
CASTLINE = ("Far behind her, small in the misty middle distance on the path, three soldiers of the enemy brigade exactly as "
            "in the FIRST image: squat figures in muted, slightly worn steel blue-grey bucket helmets and chest plates "
            "with a bone-white stripe, round cyan-green goggles, brown fatigues; one carries a tall steel blue-grey shield. ")
for t in ("title_wide", "title_tall"):
    job = next(j for j in ui if j["name"] == t)
    job["name"] = t + "_shore"
wide = ("Paint a calm, heroic 16:9 title painting for the game at the edge of the forest of the FIRST image: huge mossy "
        "trunks and soft golden light shafts on the left, the forest opening on the right onto a wide misty valley of pale "
        "blue-green hills under a soft afternoon sky with a few cumulus clouds. In the lower left third the heroine from "
        "the SECOND image (sand-tan helmet with brass goggles, mustard-yellow field jacket, long tattered coral-red scarf "
        "blowing in the wind, olive trousers, carbine held across her chest) stands confidently on a low mossy rock on the "
        "pale sandy path, seen from the side, looking out to the right. " + CASTLINE + "The upper middle of the picture is "
        "open sky and soft foliage, and the lower middle and lower right are a calm stretch of the pale sandy path with "
        "little detail, so an icon button can sit there." + FTITLE)
tall = ("Paint a calm, heroic tall 9:16 title painting for the game at the edge of the forest of the FIRST image: huge "
        "mossy trunks rising up the left side, soft golden light shafts, a leafy canopy across the top, and on the right "
        "a glimpse of a misty valley of pale blue-green hills. A little below the middle the heroine from the SECOND image "
        "(sand-tan helmet with brass goggles, mustard-yellow field jacket, long tattered coral-red scarf blowing in the "
        "wind, olive trousers, carbine held across her chest) stands confidently on a low mossy rock on the pale sandy "
        "path, seen from the side, looking out to the right. " + CASTLINE + "The top quarter is calm soft foliage and "
        "sky, and the bottom fifth is a calm stretch of the pale sandy path with little detail, so an icon button can sit "
        "there." + FTITLE)
for t, prompt, size in (("title_wide", wide, (2560, 1440)), ("title_tall", tall, (1440, 2560))):
    ui.append({"name": t, "endpoint": EDIT, "out": f"art-src/ui/{t}_forest.png",
               "input": {"prompt": prompt, "image_urls": [FKEY, HERO], "image_size": {"width": size[0], "height": size[1]},
                         "output_format": "png", "quality": "high"}})

for fn, items in (("env_bg", bg), ("env_fx", fx), ("env_props", props), ("env_ui", ui)):
    json.dump(items, open(os.path.join(ROOT, "tools", "specs", fn + ".json"), "w"), indent=1)
    print(fn, len(items), "jobs")
