#!/usr/bin/env python3
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDIT = "openai/gpt-image-2.6/sunburst/edit"
K01 = "@concept/01-keyframe.png"
K07 = "@concept/07-forest-v2-keyframe.png"
K08 = "@concept/08-ruins-v2-keyframe.png"
HERO = "@concept/02-hero-sheet.png"
CAST = "@concept/03-enemy-lineup.png"
BOSS = "@concept/04-boss-sheet.png"
REF = "@art-src/props/ref/"
BUTTONS = "@art-src/ui/buttons_a.png"
ICONS = "@art-src/ui/icons_a.png"
PROPS_SHEET = "@art-src/props/sheet_props.png"
PROJ_SHEET = "@art-src/props/sheet_proj.png"

VERSION = {"explosion_big": 2,
           "plat_plank_cracked": 2}


def out(folder, name, ext="png"):
    v = VERSION.get(name, 1)
    return f"art-src/{folder}/{name}{'' if v == 1 else f'_v{v}'}.{ext}"


PROP_TAIL = ("Drawn as a hand-inked animation cel prop in the same style as the reference: brush-pen ink outlines of varying "
             "weight in deep indigo-brown, opaque gouache colours with crisp shadow shapes, warm coral light from the upper "
             "right and cool teal shadow, lovingly drawn wear (dents, rivets, chipped paint). Strict side view, as in a "
             "side-scrolling game. Only this object, centred with a little margin: no ground, no cast shadow, no people, no "
             "text, no numbers. Transparent background.")
GEO_TAIL = PROP_TAIL.replace("warm coral light from the upper right", "warm golden light from the upper LEFT")
FX_TAIL = ("Hand-drawn cel effects animation in the manner of classic 1990s arcade and feature-film effects animators: "
           "opaque painted shapes with crisp edges and a thin coloured ink line on the outer edge, strong clear silhouettes "
           "that change shape from frame to frame, drawn on twos. Nothing else in frame: no ground, no characters, no text, "
           "no soft glow, no gradients. Transparent background.")
NO = (" Absolutely none of these anywhere: no people, no animals, no birds, no insects, no lanterns or lamps, no flags or "
      "pennants, no signs, no writing, no numbers, no symbols, no fire, no smoke, no weapons, no crates or barrels on it.")

GEO_STYLE = ("The FIRST reference image is the approved keyframe of this side-scrolling game. {second} Draw {what} on its "
             "own as a game sprite, in exactly the keyframe's rich, crisp hand-inked ink-and-gouache finish: confident "
             "brush-pen ink outlines, opaque gouache with crisp shadow shapes, deep saturated colour, lovingly painted "
             "wear, moss and texture. Do not copy any characters, background or other objects from the references. ")
STAND = (" It is a platform the player stands on, so where to stand must be unmistakable: the walking surface is ONE "
         "perfectly straight, level, horizontal top edge running from the left end to the right end, with no sag, no tilt "
         "and no bumps. It is seen from the side and very slightly from above, so a thin strip of the top surface shows as "
         "the LIGHTEST part of the piece: a pale, warm, sunlit top band lit from the upper left, with the front face below "
         "it a clear step darker and the underside in cool shadow.")
ENDS = (" Both ends are fully inside the picture with a small empty margin at the left and right. Between the two ends the "
        "piece is long and regular, the same all along its length, with no single eye-catching feature in the middle, so "
        "a slice of the middle can be repeated to make it longer. Nothing stands or lies on top of it.")
BLOCK = (" It is a solid block the player stands on and bumps into: its flat top edge is perfectly straight and level and "
         "is the LIGHTEST part of it, a pale, warm, sunlit top band lit from the upper left (seen very slightly from "
         "above), and its left and right sides are straight and upright. It fills its outline solidly, with no holes.")

geo, fx, props, ui = [], [], [], []


def G(name, what, prompt, w, h, second, refs, rules=STAND + ENDS):
    inp = {"prompt": GEO_STYLE.format(second=second, what=what) + prompt + rules + NO + " " + GEO_TAIL,
           "image_urls": refs, "image_size": {"width": w, "height": h}, "background": "transparent",
           "output_format": "png", "quality": "high"}
    geo.append({"name": name, "endpoint": EDIT, "out": out("props/kit", name), "input": inp})


G("plat_bough", "one huge mossy tree bough", "A huge, thick, horizontal mossy tree bough (a giant branch of an ancient "
  "forest tree) lying perfectly level, about six times as long as it is thick: rough warm grey-brown bark with deep "
  "furrows and knots, a thick cushion of bright sunlit moss along its whole top, flattened and walkable, with a few "
  "ferns tucked in at the ends; a few vines and long strands of moss dangle below it. Its LEFT end is a big jagged broken "
  "wood end where it tore from the trunk, its RIGHT end a stout cleanly broken stub with a small sprig of leaves.",
  3072, 1024, "The SECOND image is a detail of it showing the huge mossy bough on the right, which is the design to follow.",
  [K07, REF + "ref_bough.png"])

G("plat_walkway", "one rope-and-plank walkway section", "A rope-and-plank walkway: short, thick, weathered timber planks "
  "laid side by side across two rope-bound stringers, held TAUT and perfectly level (no sag); low rope hand-rails on short "
  "timber posts spaced along it: the rails are thin ropes at about the height of a man's waist, and the space just above "
  "the planks is open, so nothing hides the feet of anyone standing on it; knotted rope lashings at every post, loops of "
  "rope and a few vines hanging below the planks. A sturdier timber post wrapped in rope stands at each end. The planks "
  "are about one fifteenth as thick as the walkway is long.",
  3072, 1024, "The SECOND image is a detail of it showing the rope-and-plank walkway, which is the design to follow.",
  [K07, REF + "ref_walkway.png"])

G("plat_fungus", "one giant bracket-fungus shelf", "A giant bracket-fungus shelf growing out of a tree trunk: a wide, "
  "layered shelf fungus in warm tan, ochre and cream with a pale creamy rim, its upper surface broad, flat and level enough "
  "to stand on; it grows out of a short vertical strip of mossy bark at its LEFT end (only a narrow slice of the trunk, "
  "cut off cleanly a little above and below the shelf); two small fungus brackets cling under it; its RIGHT end is a "
  "rounded, slightly drooping lip. About three times as wide as it is tall.",
  2048, 1024, "The SECOND image is a detail of it showing the bracket-fungus shelves on the tree, which are the design "
  "to follow.", [K07, REF + "ref_fungus.png"], STAND + " Both ends are fully inside the picture with a small empty margin.")

G("plat_lookout", "one timber lookout platform", "A sturdy timber lookout platform built in a tree: a thick deck of "
  "weathered planks on two squared beams, a short square corner post at each end lashed with rope, a low, simple rail of "
  "one thin rope between the posts, and under the deck diagonal knee braces and a few beam ends with ivy hanging. The deck "
  "is about one twelfth as thick as the platform is long.",
  2560, 1024, "The SECOND image is a detail of it showing the timber lookout platform in the tree, which is the design "
  "to follow.", [K07, REF + "ref_lookout.png"])

G("plat_raft", "one log raft floating on a river", "A river raft of long round logs, seen from the side and a little "
  "above: three long peeled logs lying lengthwise, lashed together by thick rope bands at regular intervals, with a few "
  "short cross planks nailed on top to make a flat deck; the lower half of the logs is wet, darker and slick with a "
  "little green weed, as if floating; a rope end trails at one end. About six times as long as it is tall.",
  2304, 768, "The SECOND image is a detail of it showing lashed timber and rope, which is the material to follow.",
  [K07, REF + "ref_walkway.png"])

G("plat_plank", "one short section of a rickety plank footbridge", "A rickety plank footbridge section: uneven, "
  "weathered grey-brown planks of slightly different widths laid side by side across two thin rope-bound beams, small gaps "
  "between some planks, bent nails, a few splits in the wood, frayed rope lashings and a loose loop of rope hanging under "
  "it. The planks are about one twelfth as thick as the section is long. Each end is a cut beam end with a rope lashing.",
  2304, 768, "The SECOND image is a detail of it showing rope-and-plank timberwork, which is the material to follow.",
  [K07, REF + "ref_walkway.png"])

G("plat_stair", "one stone stair ledge of an old fort", "A long, level ledge of big pale weathered limestone blocks from an "
  "old fort stair: its top is a flat, worn stone tread, lit warm and pale, with a little moss and grass in the joints; "
  "below the tread the rough stone courses step down and back underneath; at its LEFT end two smaller steps descend like "
  "a stair; its RIGHT end is a squared block end. A few strands of ivy. About four times as long as it is tall.",
  2304, 1024, "The SECOND image is a detail of it showing the stone stairs, which are the design to follow.",
  [K08, REF + "ref_stairs.png"])

G("plat_scaffold", "one lashed timber scaffold platform", "A lashed timber scaffold platform: a deck of thick weathered "
  "planks on a squared log beam, an upright log pole at each end bound with thick rope lashings and rising a little above "
  "the deck, diagonal log braces below the deck lashed with rope, a coil of rope hanging from one brace. The deck is about "
  "one twelfth as thick as the platform is long.",
  2048, 1024, "The SECOND image is a detail of it showing the lashed timber scaffold, which is the design to follow.",
  [K08, REF + "ref_scaffold_low.png"])

G("plat_slab", "one cracked stone slab jutting out of a ruined wall", "A thick, broken slab of pale weathered fort stone "
  "jutting out level: its top flat and worn, lit warm and pale, with a little moss; its front face cracked into big "
  "irregular blocks with dark crack lines; its underside crumbling, with a few loose stones hanging. Both ends are broken, "
  "rough and irregular. About four times as long as it is thick.",
  2304, 1024, "The SECOND image is a detail of it showing the cracked stone slab, which is the design to follow.",
  [K08, REF + "ref_slab.png"])

G("plat_gantry", "one timber wall-top walkway of an old fort", "A long timber wall-top walkway: a deck of thick weathered "
  "planks on two heavy squared beams, square beam ends sticking out at regular spacing, iron straps and big bolts, and "
  "under the deck a row of heavy timber brackets that once fixed it to a wall, with rope lashings and a little ivy. The "
  "deck is about one sixteenth as thick as the walkway is long.",
  3072, 1024, "The SECOND image is a detail of it showing the heavy lashed timberwork on the ruined fort, which is the "
  "design to follow.", [K08, REF + "ref_scaffold_top.png"])

G("plat_ledge", "one small stone ledge", "A small jutting stone ledge of an old fort wall: two or three big pale weathered "
  "blocks with a flat worn top, lit warm and pale, with a tuft of grass and a little moss; its underside tapers down "
  "into a rough, crumbling point of smaller stones. About two and a half times as wide as it is tall.",
  2048, 1024, "The SECOND image is a detail of it showing the jutting stone slab, which is the stone to follow.",
  [K08, REF + "ref_slab.png"], STAND + " Both ends are fully inside the picture with a small empty margin.")

G("plat_watchtower", "one timber camp watchtower", "A hillside camp watchtower: a square deck of thick weathered planks "
  "with a low, simple log railing at its two ends, standing on four tall log legs (two visible in front, slightly "
  "splayed) joined by X cross braces and rope lashings, the legs about one and a half times as tall as the deck is wide, "
  "their feet cut off cleanly at the bottom of the picture. No roof. The deck is about one eighth as thick as it is wide.",
  1536, 2048, "The SECOND image is a detail of it showing lashed timber scaffolding, which is the timberwork to follow.",
  [K08, REF + "ref_scaffold_low.png"], STAND + " The whole tower is inside the picture with a small margin at the left, "
  "right and top; the legs reach the bottom edge.")

G("plat_mast", "one small crow's-nest platform on a tall pole", "A small lookout platform on top of a single tall, straight "
  "timber pole, like a crow's nest at a hillside camp: a small square deck of thick planks with a very low rope rail, on "
  "the pole with two short diagonal struts under it; the pole has rope lashings and a few rope rungs, and runs down to "
  "the bottom edge of the picture, where it is cut off cleanly. Plain: nothing on top, no flag, no aerial. The deck is "
  "about one eighth as thick as it is wide, and the pole is more than twice as long as the deck is wide.",
  1024, 2304, "The SECOND image is a detail of it showing lashed timber, which is the timberwork to follow.",
  [K08, REF + "ref_scaffold_top.png"], STAND + " The deck is inside the picture with a small margin at the left, right "
  "and top; the pole reaches the bottom edge.")

G("plat_deck", "one shipyard timber-and-steel deck", "A shipyard work deck: thick, weathered timber planks laid lengthwise "
  "on a riveted rusty steel girder frame, with short steel pipe braces and rope lashings underneath and a heavy riveted "
  "steel bracket at each end. Rust, teal-grey paint, honey-coloured timber. The deck is about one fifteenth as thick as "
  "it is long.",
  3072, 1024, "The SECOND image is an older drawing of this deck, whose design and materials to follow.",
  [K01, "@art-src/props/platform.png"])

G("block_stub", "the broken end of an old bridge standing in a river", "The broken end of an old stone-and-timber bridge "
  "standing in a river: a massive square stone pier of big weathered blocks carrying a thick timber deck on its top, the "
  "deck's RIGHT end broken off and splintered; the top two fifths of the pier are dry pale stone lit warm, the lower "
  "three fifths are below the water line: darker, wet, with green weed and moss trailing; the pier's base is cut off "
  "cleanly by the bottom edge of the picture. About as wide as it is tall.",
  2048, 1536, "The SECOND image is a detail of it showing old fort stonework, which is the stone to follow.",
  [K08, REF + "ref_stairs.png"], BLOCK)

G("block_pier", "one stone bridge pier rising out of a river", "A squat stone bridge pier rising out of a river: big "
  "weathered stone blocks in courses, a flat top of worn flagstones lit warm and pale; the top third is dry pale stone, "
  "the lower two thirds are below the water line: darker, wet, with green weed and moss trailing; the base is cut off "
  "cleanly by the bottom edge of the picture. Slightly taller than it is wide.",
  1536, 1536, "The SECOND image is a detail of it showing old fort stonework, which is the stone to follow.",
  [K08, REF + "ref_stairs.png"], BLOCK)

G("block_log", "one fallen tree log", "A huge fallen tree log lying horizontally, three times as long as it is thick: "
  "thick rough bark with moss along its top (flattened, walkable), a root-plate end with a few stubby broken roots on the "
  "LEFT, a jagged broken end showing pale wood and rings on the RIGHT, a couple of short broken branch stubs.",
  2304, 1024, "The SECOND image is a detail of it showing the huge mossy bough, which is the bark and moss to follow.",
  [K07, REF + "ref_bough.png"], BLOCK)

G("block_wall_low", "one broken low fort wall", "A chunk of broken low fort wall, about one and two thirds as wide as it "
  "is tall: big pale weathered stone blocks in courses, the top broken but still flat and level enough to stand on, with "
  "grass tufts and moss, the left and right ends roughly upright, a few fallen stones at its foot.",
  1536, 1024, "The SECOND image is a detail of it showing old fort stonework, which is the stone to follow.",
  [K08, REF + "ref_stairs.png"], BLOCK)

G("block_step", "one big squared stone block", "One big squared block of pale weathered fort stone, one and a half times "
  "as wide as it is tall: chipped corners, a worn flat top with a little moss, cracks and lichen on its face.",
  1536, 1024, "The SECOND image is a detail of it showing old fort stonework, which is the stone to follow.",
  [K08, REF + "ref_stairs.png"], BLOCK)

G("block_fortwall", "one tall section of a massive fort wall with a closed gate", "A tall section of a massive old fort "
  "wall, seen straight on, more than three times as tall as it is wide, filling the whole picture from top to bottom: "
  "big weathered pale stone blocks in regular courses, ivy trailing down one side, a flat level top capped with a row of "
  "long coping stones; at the bottom a closed heavy timber gate with iron straps and big bolts set in a round stone arch, "
  "the gate about a third of the wall's height. The wall's left and right sides are straight and upright.",
  1024, 3072, "The SECOND image is a detail of it showing old fort stonework, which is the stone to follow.",
  [K08, REF + "ref_stairs.png"], BLOCK)

G("block_terrace", "one earth-and-stone terrace bank", "A terrace bank on a hillside: a long horizontal band of a dry-stone "
  "retaining wall of rough rounded fieldstones and packed earth, under a thick lip of dry golden-green grass that runs "
  "along its flat, level top edge and overhangs a little, with a few roots and grass tufts on its face; at its LEFT and "
  "RIGHT ends the stones round off. It is about three times as long as it is tall, and the same all along its length.",
  3072, 1024, "The SECOND image is a detail of it showing weathered stonework, which is the stone to follow, in the warm "
  "golden light of a late afternoon.", [K08, REF + "ref_stairs.png"], BLOCK + ENDS)

BOUNCE = (" It is a trampoline the player bounces on: the stretched cloth is pulled taut and almost flat, with only a "
          "gentle sag, so its top edge is nearly a straight level line between the two ends, and it is clearly lighter on "
          "its top where the sun catches it from the upper left. Both ends are fully inside the picture with a small "
          "empty margin.")
G("bouncer_canopy", "a snagged parachute canopy stretched like a trampoline", "A torn parachute canopy of patched silk "
  "panels in faded cream and teal, stretched taut between two short, stout forked branch stakes like a trampoline or "
  "hammock, its corners knotted to the stakes with rope, its lower edge ragged with a few holes and loose threads, rope "
  "lines hanging from it. About two and a half times as wide as it is tall.",
  2304, 1024, "The SECOND image is a detail of it showing the snagged cream-and-teal parachute stretched like a hammock, "
  "which is the design to follow.", [K07, REF + "ref_hammock.png"], BOUNCE)

G("bouncer_tarp", "an olive tarpaulin stretched between two timber beams", "An olive-drab canvas tarpaulin, patched and a "
  "little torn, with brass grommets, stretched taut between two short squared timber beam ends that stick out level at "
  "the left and right, lashed to them with thick rope; its lower edge hangs a little with a frayed hole or two. About "
  "two and a half times as wide as it is tall.",
  2304, 1024, "The SECOND image is a detail of it showing the olive tarp stretched between timber beams, which is the "
  "design to follow.", [K08, REF + "ref_tarp.png"], BOUNCE)

G("bouncer_tent", "an olive canvas ridge tent", "A faded olive-khaki canvas ridge tent of a hillside camp, seen from its "
  "long side: its ridge is a straight, level, taut top line held by an upright pole at each end, the canvas roof is drawn "
  "tight and sun-bleached on top, sloping down to short canvas walls, patched, with guy ropes running out to pegs at both "
  "ends and the door flap closed. The bottom of the tent is a straight level line along the bottom of the drawing. About "
  "one and three quarters as wide as it is tall. No markings, no fire.",
  2304, 1536, "The SECOND image is a detail of it showing olive canvas and timber, which are the materials to follow.",
  [K08, REF + "ref_tarp.png"], " The taut ridge is the surface the player bounces on: it is the lightest part of the "
  "tent, lit from the upper left. The whole tent and its guy ropes are inside the picture with a small margin.")

CRACK = ("Keep this drawing exactly as it is: the same piece, the same size, position, outline, colours, light and "
         "brushwork, on the same transparent background. Change only this: {how} Do not move, resize or redraw anything "
         "else, and add nothing around it.")
geo.append({"name": "plat_plank_cracked", "endpoint": EDIT, "out": out("props/kit", "plat_plank_cracked"),
            "input": {"prompt": CRACK.format(how="it is about to give way: two planks are snapped with jagged splintered "
                                             "breaks, the others are split with dark crack lines, a nail has popped out "
                                             "and a rope lashing is frayed nearly through."),
                      "image_urls": ["@art-src/props/kit/plat_plank_in.png"], "image_size": {"width": 2304, "height": 768},
                      "background": "transparent", "output_format": "png", "quality": "high"}})
geo.append({"name": "plat_slab_cracked", "endpoint": EDIT, "out": out("props/kit", "plat_slab_cracked"),
            "input": {"prompt": CRACK.format(how="it is about to collapse: deep dark cracks run right through it from the "
                                             "top to the bottom in three places, a few chips have broken off its top "
                                             "edge, and small stones are crumbling from its underside."),
                      "image_urls": ["@" + out("props/kit", "plat_slab")], "image_size": {"width": 2304, "height": 1024},
                      "background": "transparent", "output_format": "png", "quality": "high"}})

props.append({"name": "dud", "endpoint": EDIT, "out": out("props", "dud"),
              "input": {"prompt": "Using the reference image for the style, draw the big fat artillery cannon shell from it "
                        "(the seventh item: a dark steel ogive nose, a copper driving band and a brass body) as a DUD: "
                        "lying on its side on the ground, pointing RIGHT and tilted very slightly nose-down, dented and "
                        "scorched black at the nose, with one thin, short curl of pale grey smoke rising from its nose. "
                        "No flame, no sparks, no fins. " + PROP_TAIL, "image_urls": [PROJ_SHEET],
                        "image_size": {"width": 1536, "height": 1024}, "background": "transparent",
                        "output_format": "png", "quality": "high"}})

GROUND_LINE = ("An invisible flat ground line runs straight across the frame one eighth of the way up from the bottom "
               "edge, and the effect sits ON that line, centred left to right: nothing is ever drawn below that line, and "
               "the effect's flat base rests on it in every frame. ")
MUZZLE = ("There is NO gun and NO barrel anywhere in the picture: the flash starts exactly at the LEFT edge of the "
          "picture, at the middle of its height, touching the left edge, as if the barrel tip were just outside the "
          "picture, and it points to the RIGHT. ")
FX = {
    "explosion_ground": (K07, 960, "A cartoon explosion ON THE GROUND that plays once over 8 frames. " + GROUND_LINE +
        "Frame 1: a bright white-yellow flash, a flat star lying on the ground line, wider than tall. Frame 2: a LOW, WIDE "
        "dome of yellow and orange fire with a white-hot core bursts up from the ground line, about twice as wide as it "
        "is tall, while clods of dirt, pebbles and splinters are kicked up and outward to both sides. Frame 3: the "
        "fireball at its biggest, still much wider than tall, its flames curling outward along the ground at both "
        "sides; the debris flies higher and further out. Frame 4: the fire breaks into rolling orange and red flame "
        "curls edged with small pale warm-grey puffs; the debris starts to fall. Frame 5: smaller: a few orange tongues "
        "and small LIGHT warm-grey puffs low on the ground. Frames 6 to 8: only a few thin pale grey wisps and curls and "
        "a couple of falling pebbles remain, fading to almost nothing on frame 8. There is NEVER a big dark smoke cloud: "
        "all the smoke is small, thin and light warm grey. Wide and low, never a tall column, never a firework."),
    "explosion_air": (K07, 960, "A round cartoon explosion in mid-air, centred in the frame, that plays once over 8 "
        "frames. Frame 1: a small white-yellow flash star. Frame 2: a round ball of yellow and orange fire with a "
        "white-hot core and a spiky edge bursts out evenly in all directions, a few small scrap chunks flung outward. "
        "Frame 3: at its biggest, a round billowing fireball with orange and red curls at its edge. Frame 4: it breaks "
        "into orange flame curls edged with small pale warm-grey puffs. Frame 5: a loose ring of small light grey puffs "
        "with a few last orange tongues. Frames 6 to 8: thin pale grey wisps curling away and fading to nothing. There "
        "is NEVER a big dark smoke cloud. One round burst: not a ring of streaks, not a firework."),
    "explosion_big": (BOSS, 960, "A huge cartoon explosion of a destroyed armoured machine, on the ground, that plays once "
        "over 8 frames. " + GROUND_LINE + "Frame 1: a big white-yellow flash, wide and low on the ground line. Frames 2 "
        "and 3: a broad, tall burst of yellow, orange and red fire rises from a wide base on the ground, with a "
        "white-hot core, flinging bent steel plates, bolts and chunks of metal up and outward. Frame 4: the fire rolls "
        "up into a big rounded fiery cap with small light warm-grey puffs at its edges. Frames 5 and 6: the fire dies "
        "into orange curls inside soft LIGHT warm-grey puffs that rise and thin out; scraps fall. Frames 7 and 8: only "
        "thin pale grey wisps and a few falling scraps remain, almost gone. There is NEVER a big dark smoke cloud. Not "
        "a firework."),
    "smoke_puff": (K07, 832, "One small round puff of LIGHT warm-grey smoke in the middle of the frame, that plays once "
        "over 8 frames. Frame 1: a small, tight, rounded puff, pale warm grey with a cream-lit upper left and a slightly "
        "darker warm grey underside. Frames 2 to 4: it swells a little into three or four soft rounded lobes. Frames 5 "
        "to 7: it thins out, holes open in it and it breaks into curls. Frame 8: only two or three tiny wisps remain. "
        "Light and pale in every frame, never dark, never brown. It stays in the middle of the frame, filling about "
        "half of it at its biggest."),
    "muzzle_carbine": (HERO, 832, "A small rifle muzzle flash. " + MUZZLE + "Frame 1: a small, hot, white-yellow "
        "four-pointed star touching the left edge. Frame 2: a sharp flash with a white core and three yellow and orange "
        "pointed petals, the middle one longest and pointing right, reaching about a third of the way across the "
        "picture. Frame 3: smaller, two short orange flame tongues. Frame 4: only a tiny curl of pale grey smoke "
        "touching the left edge. Frames 5 to 8: a second shot: the same as frames 1 to 4 again with slightly different "
        "petal shapes. The flash is compact and stays in the left half of the picture."),
    "muzzle_mg": (HERO, 832, "A machine-gun muzzle flash. " + MUZZLE + "Frame 1: a hot white-yellow star with four "
        "points touching the left edge. Frame 2: a long, spiky flash: a white-hot core, a long yellow-orange spike "
        "pointing right reaching about half way across the picture, and two short side spikes, one up and one down, at "
        "its root. Frame 3: a shorter, ragged star of orange fire. Frame 4: a small yellow star fading out. Frames 5 to "
        "8: a second burst, the same as frames 1 to 4 with different spike shapes."),
    "muzzle_shotgun": (HERO, 832, "A shotgun muzzle blast. " + MUZZLE + "Frame 1: a hot white-yellow star touching "
        "the left edge. Frame 2: a SHORT, WIDE cone of fire fanning out from that point to the right: a white-hot core "
        "at its root and five or six short, blunt yellow and orange flame tongues spreading in a fan about as wide "
        "(top to bottom) as it is long, reaching only about a third of the way across the picture, with a few tiny "
        "sparks. Frame 3: the fan breaks up into a few orange flame curls and a small puff of pale grey smoke. Frame 4: "
        "only a small pale grey puff near the left edge. Frames 5 to 8: the puff drifts a little to the right and "
        "dissolves into wisps. The blast stays in the left half of the picture."),
    "muzzle_launcher": (HERO, 832, "A grenade launcher's muzzle blast. " + MUZZLE + "Frame 1: a small round white-yellow "
        "flash touching the left edge. Frame 2: a short, fat burst of orange fire with a white core, with a ring of "
        "pale warm-grey smoke puffing out around it. Frame 3: the fire is gone; a round, doughnut-shaped SMOKE RING of "
        "light grey puffs stands just right of the left edge. Frame 4: the smoke ring is a little larger and further "
        "right, starting to thin. Frames 5 to 8: the ring drifts right, grows thinner and breaks up into wisps until "
        "almost nothing is left. The smoke ring stays in the left half of the picture."),
    "muzzle_enemy": (CAST, 832, "A small enemy rifle muzzle flash in hot coral-pink, orange and white. " + MUZZLE +
        "Frame 1: a small, hot white star with a coral-pink edge touching the left edge. Frame 2: a sharp flash with a "
        "white core and three hot coral-pink and orange pointed petals, the middle one longest and pointing right, "
        "reaching about a third of the way across the picture. Frame 3: smaller, two short coral and orange tongues. "
        "Frame 4: a tiny curl of pale grey smoke at the left edge. Frames 5 to 8: a second shot, the same as frames 1 "
        "to 4 with slightly different petal shapes."),
    "bonk": (REF + "ref_stomp.png", 832, "A comic stomp impact effect, like the yellow star-burst in the reference where "
        "a boot lands on a helmet, centred in the frame, that plays once over 8 frames. Frame 1: a small white flash. "
        "Frame 2: one flat, chunky, jagged impact star-burst shape (a comic 'pow' shape with no letters) in bright "
        "yellow with a white centre and a thick orange ink edge, wider than tall, with four short straight speed ticks "
        "around it. Frame 3: the burst at its biggest. Frame 4: it shrinks, and two or three small plain five-pointed "
        "yellow cartoon stars with orange outlines pop out of it, flying up and out. Frames 5 to 7: the burst is gone; "
        "the little stars spin and fly a little higher, getting smaller. Frame 8: the stars are tiny, almost gone. One "
        "single burst shape and a few plain stars: not a shower of sparks, not a firework, no streaks of light."),
    "kick": (HERO, 832, "A cartoon kick swoosh that plays once over 8 frames: a curved, crescent-shaped motion swoosh in "
        "cream-white with a pale yellow body and a thin warm orange ink edge, starting exactly at the LEFT edge of the "
        "picture at the middle of its height and sweeping to the RIGHT in a shallow arc, like the trail of a very fast "
        "kick, with two thin parallel speed lines beside it. Frame 1: a thin short arc touching the left edge. Frames 2 "
        "and 3: the arc sweeps out to its full length, about two thirds of the way across, and is thickest. Frames 4 to "
        "6: it thins from its left tail and breaks into separate speed lines. Frames 7 and 8: only two faint short "
        "lines remain. No foot, no boot, no character."),
    "dust_slide": (K07, 832, "A sliding dust spray, as from a fast feet-first slide along a dirt path to the RIGHT, that "
        "plays once over 8 frames. " + GROUND_LINE + "Frame 1: a small low spray of tan sand dust and pebbles kicked up "
        "from the ground at the centre. Frames 2 and 3: a low wedge of tan dust and small pebbles sprays up and BACK to "
        "the left, low and long. Frames 4 to 6: the wedge rolls into a few soft rounded dust curls trailing to the left "
        "and thins. Frames 7 and 8: only a few small wisps and settling grains remain. Low and wide, never tall."),
    "splash_big": (K07, 832, "A big water splash, as when something falls into a river, that plays once over 8 frames. "
        "An invisible flat water line runs straight across the frame one eighth of the way up from the bottom edge, and "
        "the splash rises from that line, centred: nothing is drawn below it. Frame 1: a flat ring of white foam on "
        "the line. Frames 2 and 3: a tall crown of pale blue and white water with a white core shoots up, with round "
        "droplets. Frames 4 and 5: the column at its highest, taller than wide, droplets and spray arcing out to both "
        "sides. Frames 6 to 8: it collapses into falling drops and a low ring of foam and ripples on the line, then "
        "almost nothing."),
    "pop": (CAST, 832, "Using the patched oxide-red and cream striped parachute canopy of the paratrooper in the "
        "reference as the design, draw the canopy alone BURSTING, centred in the frame, playing once over 8 frames. "
        "Frame 1: the round canopy dome, oxide-red and cream panels, bulging. Frame 2: it splits open with a small "
        "white puff of air bursting out of the middle. Frames 3 to 5: it tears into many fluttering scraps of oxide-red "
        "and cream silk and a few loose cords flying outward in all directions. Frames 6 to 8: the scraps flutter and "
        "fall, fewer and smaller, almost gone on frame 8. No soldier, no person."),
}
for name, (ref, size, d) in FX.items():
    fx.append({"name": "fx_" + name, "endpoint": EDIT, "out": out("fx", name, "gif"),
               "input": {"prompt": "Using the reference image only for its style and palette, draw: " + d + " " + FX_TAIL,
                         "image_urls": [ref], "image_size": {"width": size, "height": size}, "background": "transparent",
                         "output_format": "gif", "frame_count": 8, "frame_duration_ms": 80, "quality": "medium"}})

BTN = (" Each button is a round painted steel button seen perfectly flat and straight-on, exactly like the buttons in the "
       "reference: a thick bevelled ring of riveted gunmetal-blue steel with chipped paint and a warm coral rim highlight "
       "on its upper right, around a slightly domed enamel face; on the face, one big, bold, simple pictogram with a dark "
       "indigo-brown ink outline, filling about half of the face and instantly readable at a small size. All buttons are "
       "exactly the same size and ring design, in the ink-and-gouache style of the reference, evenly spaced in a row with "
       "wide empty gaps, none touching. No letters, no words, no numbers anywhere, no cast shadows. Transparent background.")
ui.append({"name": "kit_buttons", "endpoint": EDIT, "out": out("ui", "kit_buttons"),
           "input": {"prompt": "Draw exactly 3 game buttons in one row (3 columns). (1) KICK: on the usual weathered dark "
                     "teal-slate enamel face, a chunky laced combat boot seen from the side, painted in warm cream, its "
                     "toe kicking forward and up to the RIGHT, with two short cream speed lines behind its heel. (2) and "
                     "(3) are hint badges that float in the game world, so their enamel face is warm CREAM instead of "
                     "teal, with the pictogram painted in deep indigo-brown with coral-red accents: (2) STOMP: a chunky "
                     "boot coming straight DOWN onto the top of a round steel helmet, a short bold coral-red arrow "
                     "pointing down above the boot, and three tiny impact ticks where the sole meets the helmet; (3) KICK "
                     "THE DRUM: a chunky boot on the left kicking a squat oil drum on the right, a bold coral-red arrow "
                     "curving from the drum up and to the right." + BTN,
                     "image_urls": [BUTTONS], "image_size": {"width": 2304, "height": 832}, "background": "transparent",
                     "output_format": "png", "quality": "high"}})
ICON = (" Each icon is a chunky, simple, instantly readable emblem painted in the ink-and-gouache style of the reference: "
        "BIG bold shapes with no thin parts and no fine detail, opaque gouache colours with one crisp shadow tone and a "
        "small cream highlight, and a THICK deep indigo-brown brush-pen outline, so it reads at 28 pixels on a light or "
        "a dark background. All icons are about the same size, centred in their cells, evenly spaced in a row with wide "
        "empty gaps, none touching. No letters, no words, no numbers, no circles or frames around the icons, no cast "
        "shadows. Transparent background.")
ui.append({"name": "kit_icons", "endpoint": EDIT, "out": out("ui", "kit_icons"),
           "input": {"prompt": "Draw exactly 3 game interface icons in one row (3 columns). (1) CHAIN: two chunky "
                     "interlocked oval chain links of polished brass, tilted diagonally, with a small white glint. (2) "
                     "FREED CAPTIVE: one thick coil of rope tied in a single big simple knot, chunky and bold, honey-tan "
                     "with dark outline. (3) EMPTY HEART: a plump heart shape drawn as a thick pale cream outline around "
                     "a dim dark slate-grey inside, the same size as a full heart." + ICON,
                     "image_urls": [ICONS], "image_size": {"width": 2304, "height": 832}, "background": "transparent",
                     "output_format": "png", "quality": "high"}})

sup = []
SUP_RULES = (" Strict side view. Light from the upper LEFT: the left side of every part is lit warm and pale, the right "
             "side falls into cool teal shadow.")


def S(name, what, prompt, w, h, second, refs, rules=""):
    inp = {"prompt": GEO_STYLE.format(second=second, what=what) + prompt + SUP_RULES + rules + NO + " " + GEO_TAIL,
           "image_urls": refs, "image_size": {"width": w, "height": h}, "background": "transparent",
           "output_format": "png", "quality": "high"}
    sup.append({"name": name, "endpoint": EDIT, "out": out("props/kit", name), "input": inp})


REPEAT = (" Between its top end and its bottom end it is plain and regular, exactly the same all along its length, with no "
          "lashings, labels or features in the middle, so a slice of the middle can be repeated to make it taller.")
S("sup_post", "one rough timber support post", "A single rough-hewn squared timber post standing perfectly upright and "
  "straight, filling the picture from near the top edge to near the bottom edge, about one tenth as wide as it is tall: "
  "weathered honey-brown wood with long vertical grain, a few cracks and knots. At its TOP the post ends in a flat, "
  "square-cut top with an iron strap and two big bolts, ready to carry a beam laid across it. At its FOOT it stands on a "
  "squat flat stone pad set in a little mound of packed earth with a few grass tufts; the bottom of the pad and earth is a "
  "straight, level line." + REPEAT,
  1024, 2048, "The SECOND image is a detail of it showing lashed timber, which is the wood to follow.",
  [K08, REF + "ref_scaffold_low.png"], " The whole post, its top and its stone pad are inside the picture with a small "
  "empty margin above and below.")

S("sup_strut_steel", "one riveted steel girder leg", "A single riveted steel girder leg standing perfectly upright, "
  "filling the picture from near the top edge to near the bottom edge, about one twelfth as wide as it is tall: an "
  "H-section girder seen from the side, with a row of round rivets down each flange, chipped teal-grey paint over "
  "orange-brown rust and rust streaks running down. At its TOP a square riveted steel cap plate with two small gusset "
  "corners, flat on top, ready to carry a deck. At its FOOT a wide riveted base plate bolted onto a squat block of "
  "weathered concrete whose bottom is a straight, level line." + REPEAT,
  1024, 2048, "The SECOND image is a deck from this game showing riveted rusty steel with teal-grey paint, which is the "
  "material to follow.", [K01, "@" + out("props/kit", "plat_deck")], " The whole leg, its cap and its footing are inside "
  "the picture with a small empty margin above and below.")

S("sup_rope_chain", "a hanging rope and a hanging chain", "Two separate objects side by side, each hanging perfectly "
  "straight down in its own half of the picture, with wide empty space between them. On the LEFT: one thick twisted hemp "
  "rope, about one twentieth as wide as the picture is tall, honey-tan with dark twist lines, hanging from the top edge of "
  "the picture down to a big, chunky lashing knot near the bottom: three tight turns of rope and a knot, closing into an "
  "empty loop at the very bottom (as if tied round a beam end that is not drawn), with a short frayed tail. On the RIGHT: "
  "one heavy chain of identical oval wrought-iron links, about one sixteenth as wide as the picture is tall, each link "
  "turned at a right angle to the next, dark iron with orange rust and a warm highlight on each link, hanging from the "
  "top edge of the picture down to a heavy iron shackle ring at its bottom end. Above their bottom ends the rope and the "
  "chain are plain and regular, exactly the same all along their length, so a slice of each can be repeated to make "
  "them longer.",
  1024, 2048, "The SECOND image is a detail of it showing rope lashings on timber, which is the rope to follow.",
  [K07, REF + "ref_walkway.png"], " Both reach the top edge of the picture; their bottom ends are inside it with a "
  "small empty margin below.")

S("sup_rope", "one hanging rope", "One thick twisted hemp rope hanging perfectly straight down in the middle of the "
  "picture, about one twentieth as wide as the picture is tall, honey-tan with dark twist lines, from the top edge of the "
  "picture down to its bottom end. Its bottom end is bound in a tight, flat LASHING: six close wraps of the same rope "
  "wound round it side by side, as if tied round the end of a beam just behind it, finished with a short frayed tail "
  "sticking out to one side. There is NO loop, NO noose and NO ring anywhere. Above the lashing the rope is plain and "
  "regular, exactly the same all along its length, so a slice of it can be repeated to make it longer.",
  1024, 2048, "The SECOND image is a detail of it showing rope lashings on timber, which is the rope to follow.",
  [K07, REF + "ref_walkway.png"], " The rope reaches the top edge of the picture; its lashed bottom end is inside it with "
  "a small empty margin below.")

S("sup_brackets", "two wall brackets and a brace plank", "Three separate objects in a row, each in its own third of "
  "the picture with wide empty space between them. (1) A WOODEN BRACKET, a triangular timber strut as if fixed to a wall "
  "just off its LEFT side: a squared vertical timber flat against that wall, a squared horizontal beam along its top "
  "running to the right, and a diagonal brace from the bottom of the vertical timber up to the right end of the beam, "
  "joined with big iron bolts and a rope lashing; its top edge is perfectly flat and level; it is as wide as it is tall. "
  "(2) A STONE CORBEL of pale weathered fort stone jutting out to the right from a wall just off its LEFT side: a flat, "
  "level top; its underside carved in two or three stepped, rounded mouldings that narrow down toward the wall; a little "
  "moss; its left side a straight vertical cut where it enters the wall; a little wider than it is tall. (3) A BRACE "
  "PLANK: one plain rough timber plank lying perfectly horizontal, about ten times as long as it is thick, with a big "
  "iron bolt near each end and a little wear along its edges.",
  3072, 1024, "The SECOND image is a detail of it showing old fort stonework and lashed timber, which are the materials "
  "to follow.", [K08, REF + "ref_scaffold_top.png"], " Each object is complete and inside its third of the picture with "
  "a small empty margin.")

S("prop_dock", "one timber jetty end of a river dock", "A short timber jetty end of a river dock: a flat deck of thick, "
  "weathered planks lying perfectly level on a heavy squared beam, standing on three round timber pilings that go "
  "straight down and are cut off cleanly by the bottom edge of the picture; the lower half of the pilings is wet, darker "
  "and trailing green weed. Near the RIGHT end two stout round mooring posts rise a little above the deck, the right one "
  "with a big coil of rope looped over it and a rope end hanging. The LEFT end of the deck is cut square where it joins "
  "the rest of the pier. About two and a half times as wide as it is tall.",
  3072, 1024, "The SECOND image is a detail of it showing a rope-and-plank walkway, which is the timber and rope to follow.",
  [K07, REF + "ref_walkway.png"], STAND + " The deck reaches from the left edge of the picture almost to the right edge, "
  "with a small empty margin at the right.")

ui.append({"name": "kit2_buttons", "endpoint": EDIT, "out": out("ui", "kit2_buttons"),
           "input": {"prompt": "Draw exactly 2 game buttons in one row (2 columns), matching the reference buttons exactly "
                     "in size, ring and finish. (1) RAM: on the usual weathered dark teal-slate enamel face, the bow of a "
                     "small river gunboat seen from the side, pointing RIGHT and cutting forward, painted in warm cream, "
                     "with three short cream speed lines behind it and a small curl of bow wave under its nose. (2) is a "
                     "hint badge that floats in the game world, so its enamel face is warm CREAM instead of teal, like "
                     "the third button of the SECOND reference, with the pictogram painted in deep indigo-brown with "
                     "coral-red accents: RIDE: two gloved hands seen from behind gripping the two upright handles of a "
                     "mounted gun's twin spade grips, and a short bold coral-red arrow pointing in toward the grips "
                     "from the left." + BTN,
                     "image_urls": [BUTTONS, "@art-src/ui/kit_buttons.png"], "image_size": {"width": 1536, "height": 832},
                     "background": "transparent", "output_format": "png", "quality": "high"}})

ui.append({"name": "medal", "endpoint": EDIT, "out": out("ui", "token"),
           "input": {"prompt": "Draw exactly one thick, chunky bronze game token: a heavy round coin standing upright, centred, "
                     "filling about four fifths of the image height, turned only very slightly so that its thick ridged edge "
                     "shows as a narrow band down its right side. Its face is a disc of warm, worn bronze with a broad raised "
                     "rim, and struck into the middle of the face in raised low relief, in the same bronze, is one big simple "
                     "emblem: a chunky lace-up boot seen exactly side-on, toe pointing right, with a thick lugged sole, the "
                     "same boot as the pictogram on the first button in the second reference. Painted in the ink-and-gouache "
                     "style of the first reference: big bold shapes with no thin parts, opaque gouache colours in warm bronze "
                     "and copper with one crisp darker brown shadow tone, a few small cream-gold highlights along the rim and "
                     "the top edges of the boot, a hint of dull green patina in the recesses, and a THICK deep indigo-brown "
                     "brush-pen outline all round, so it reads at 30 pixels on a light or a dark background. Only the coin "
                     "and its boot: no ribbon, no loop or ring on top, no star, no wreath, no laurel, no leaves, no shield, "
                     "no cross, no wings, no letters, no words, no numbers, no beads or text around the rim, no cast shadow. "
                     "Transparent background.",
                     "image_urls": ["@art-src/ui/icons_a.png", "@art-src/ui/kit_buttons.png"],
                     "image_size": {"width": 1024, "height": 1024},
                     "background": "transparent", "output_format": "png", "quality": "high"}})

ui.append({"name": "combo", "endpoint": EDIT, "out": out("ui", "combo"),
           "input": {"prompt": "Draw exactly one game interface icon, taller than it is wide, centred, filling about four "
                     "fifths of the image height: at the bottom, two chunky interlocked oval chain links of polished brass "
                     "gold, tilted diagonally, the same two links as the CHAIN icon at the left of the second reference; and "
                     "sitting on top of the upper link, a small bright flame of orange and yellow tongues, the same flame as "
                     "the one at the top of the first icon in the second row of the first reference. Painted in the "
                     "ink-and-gouache style of the references: big bold shapes with no thin parts, opaque gouache colours "
                     "with one crisp shadow tone and small cream highlights, and a THICK deep indigo-brown brush-pen outline "
                     "all round, so it reads at 28 pixels on a light or a dark background. Only the two links and the flame: "
                     "no chevrons, no stripes, no bars, no arrows, no star, no wreath, no badge, no shield, no letters, no "
                     "words, no numbers, no circle or frame around it, no cast shadow. Transparent background.",
                     "image_urls": ["@art-src/ui/icons_b.png", "@art-src/ui/kit_icons.png"],
                     "image_size": {"width": 1024, "height": 1536},
                     "background": "transparent", "output_format": "png", "quality": "high"}})

REF_CROPS = {"ref_walkway": ("07", (900, 520, 1960, 760)), "ref_fungus": ("07", (40, 120, 640, 440)),
             "ref_lookout": ("07", (1760, 90, 2200, 440)), "ref_hammock": ("07", (1150, 660, 1900, 920)),
             "ref_bough": ("07", (1700, 470, 2560, 920)), "ref_stomp": ("07", (540, 840, 820, 1000)),
             "ref_crates": ("07", (1020, 950, 1480, 1200)), "ref_scaffold_top": ("08", (690, 120, 1380, 620)),
             "ref_slab": ("08", (740, 820, 1340, 1010)), "ref_scaffold_low": ("08", (50, 1280, 640, 1700)),
             "ref_stairs": ("08", (800, 1350, 1350, 1600)), "ref_tarp": ("08", (280, 1540, 1110, 1820)),
             "ref_drum_kick": ("08", (560, 1130, 920, 1330))}


def clean_inputs():
    import numpy as np
    from PIL import Image
    for n in ("plat_plank", "plat_slab"):
        src = os.path.join(ROOT, out("props/kit", n))
        dst = os.path.join(ROOT, "art-src", "props", "kit", n + "_in.png")
        if os.path.exists(src) and not os.path.exists(dst):
            a = np.asarray(Image.open(src).convert("RGBA")).copy()
            a[a[:, :, 3] < 24] = 0
            Image.fromarray(a).save(dst)


def make_refs():
    from PIL import Image
    d = os.path.join(ROOT, "art-src", "props", "ref")
    os.makedirs(d, exist_ok=True)
    src = {"07": "concept/07-forest-v2-keyframe.png", "08": "concept/08-ruins-v2-keyframe.png"}
    for name, (k, box) in REF_CROPS.items():
        p = os.path.join(d, name + ".png")
        if not os.path.exists(p):
            Image.open(os.path.join(ROOT, src[k])).convert("RGB").crop(box).save(p)


if __name__ == "__main__":
    make_refs()
    clean_inputs()
    os.makedirs(os.path.join(ROOT, "tools", "specs"), exist_ok=True)
    for fn, items in (("kit_geo", geo), ("kit_fx", fx), ("kit_props", props), ("kit_ui", ui), ("kit_sup", sup)):
        json.dump(items, open(os.path.join(ROOT, "tools", "specs", fn + ".json"), "w"), indent=1)
        print(fn, len(items), "jobs")
