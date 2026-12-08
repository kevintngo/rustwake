#!/usr/bin/env python3
import json
import os

import numpy as np
from PIL import Image, ImageSequence

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDIT = "openai/gpt-image-2.6/sunburst/edit"
K01 = "@concept/01-keyframe.png"
RIVER = "@concept/11-river-run-keyframe.png"
LINEUP = "@concept/03-enemy-lineup.png"
ANCHOR = "@art-src/chars/anchors/rifleman.png"
PROPS = "@art-src/haz/ref/ref_props.png"
PROJ_SHEET = "@art-src/props/sheet_proj.png"
SANDBAGS = "@art-src/props/sandbags_v2.png"
IN = "art-src/haz/in/"

VERSION = {"sandbags": 2,
           "wire": 2,
           "rubble": 2,
           "wire_flat": 2,
           "boat": 2,
           "boat_battered": 2,
           "drift_log": 2,
           "hint_up": 2,
           "log": 2}


def out(name, ext="png"):
    v = VERSION.get(name, 1)
    return f"art-src/haz/{name}{'' if v == 1 else f'_v{v}'}.{ext}"


PROP_TAIL = ("Drawn as a hand-inked animation cel prop in the same style as the reference: brush-pen ink outlines of varying "
             "weight in deep indigo-brown, opaque gouache colours with crisp shadow shapes, warm coral light from the upper "
             "right and cool teal shadow, lovingly drawn wear (dents, rivets, chipped paint). Strict side view, as in a "
             "side-scrolling game. Only this object, centred with a little margin: no ground, no cast shadow, no people, no "
             "text, no numbers. Transparent background.")
TAIL = PROP_TAIL.replace("warm coral light from the upper right", "warm golden light from the upper LEFT")
STYLE = ("The FIRST reference image is the approved keyframe of this side-scrolling game: its rich, crisp finish is the "
         "target. The SECOND image shows finished props of the same game (a crate, an oil drum, sandbags and a stone "
         "block): match their rendering exactly. {third}Draw {what} on its own as a game sprite, in exactly that rich "
         "hand-inked ink-and-gouache finish: confident brush-pen ink outlines, opaque gouache with visible brush texture, "
         "crisp dark shadow shapes, deep saturated colour (never pale, never washed out, no milky haze), lovingly painted "
         "wear and texture, strong form light from the upper LEFT and dark confident shadows on the lower right, so it "
         "reads as a bold clear silhouette even when it is tiny. Do not copy any characters, background or other objects "
         "from the references. ")
SIDE = (" Strict orthographic side view, a flat elevation with no perspective and no three-quarter angle, facing RIGHT (its "
        "front is at the right).")
NO = (" Absolutely none of these anywhere: no people, no animals, no birds, no insects, no lanterns or lamps, no radios, "
      "no antennas, no flags or pennants, no signs, no writing, no letters, no numbers, no insignia, no emblems, no stars, "
      "no symbols, no skulls, no fire, no smoke, no water, no splashes, no dust clouds, no muzzle flash.")

CHAR_TAIL = (" Exactly the same character on every frame: same design, proportions, colours, gear and size, at the same scale"
             " across all frames, with the small details (pouches, straps, patches, stripes) in the same places on every"
             " frame. Rendered exactly like the reference model sheet: rich hand-drawn ink-and-gouache animation cel,"
             " confident brush-pen ink outlines of varying weight in deep indigo-brown (never pure black), opaque gouache"
             " colours with crisp shadow shapes and a thin warm coral rim light, chunky squat proportions about three heads"
             " tall. The whole figure fits inside the frame with a little margin, feet near the bottom. Only this one"
             " character: no ground, no cast shadow, no other characters, no muzzle flash, no bullets, no smoke, no text."
             " Transparent background.").replace(
    "The whole figure fits inside the frame with a little margin, feet near the bottom.",
    "The whole drawing fits inside the frame with a little margin, the straight bottom line near the bottom.")
READ = (" It must read instantly when shrunk to a tiny game sprite: a bold, continuous dark outline around the whole"
        " silhouette, an open, clear pose with the arms and the gun kept apart from the body, and big clean areas of"
        " the identifying colours.")
CLEAN = " No insignia, no emblems, no flags, no radios, no antennas, no headsets."
SOLDIER = ("dented oxide-red steel bucket helmet with ONE bone-white painted stripe down its middle, a matching"
           " oxide-red steel chest plate with one bone-white stripe, round brass goggles with glowing cyan-green"
           " lenses that hide his eyes over a dark masked face, charcoal-brown fatigues with rolled sleeves, dark"
           " leather webbing with pouches, brown gloves and heavy brown boots")
LOCK = (" The SECOND reference image is an approved frame of a soldier of this army from the game: draw EXACTLY that"
        " soldier, with the same head and helmet size relative to the body, the same body proportions and build,"
        " the same limb thickness, the same gloves and gear, the same line weight, level of detail and colours (the"
        " oxide-red paint exactly as in that image); only the pose changes.")
GUN = ("In front of him (to the RIGHT) stands a stout vertical steel PINTLE POST that rises from that same bottom line up to a "
       "swivel cradle at the height of his chest; on the cradle sits a chunky air-cooled machine gun with a thick "
       "perforated barrel jacket and a fat blunt muzzle, pointing straight forward to the RIGHT, a short brass ammunition "
       "belt hanging from its side, and a small square riveted steel splinter plate (gun shield) fixed on the gun just in "
       "front of his chest; he grips the two spade handles at the back of the gun with both gloved hands, his helmet and "
       "goggles above the top edge of the splinter plate, so his head is fully visible. His helmet is about one third as "
       "wide as the gun is long.")
GUNNER = (f"a vehicle MACHINE GUNNER of the enemy army: a stocky soldier with a {SOLDIER}, exactly the soldier of the SECOND "
          "reference image and figure 1 (far left) of the FIRST reference line-up sheet")
CUT = ("He is seen only from the BELT UP, as if he stood inside a hatch: his body is cut off by a perfectly straight, level, "
       "horizontal line at his belt, and that line is the bottom of the drawing. ")

base, states = [], []


def job(lst, name, prompt, refs, w, h, ext="png", quality="high", frames=0):
    inp = {"prompt": prompt, "image_urls": refs, "image_size": {"width": w, "height": h}, "background": "transparent",
           "output_format": "gif" if frames else "png", "quality": quality}
    if frames:
        inp.update({"frame_count": frames, "frame_duration_ms": 90, "quality": "medium"})
    lst.append({"name": name, "endpoint": EDIT, "out": out(name, "gif" if frames else ext), "input": inp})


def obj(name, what, prompt, w, h, third="", refs=(), side=True, extra=""):
    job(base, name, STYLE.format(third=third, what=what) + prompt + (SIDE if side else "") + extra + NO + " " + TAIL,
        [K01, PROPS, *refs], w, h)


KEEP = ("Keep this drawing exactly as it is: the same {thing}, the same size, position, outline, colours, light and "
        "brushwork, on the same transparent background. Change only this: {how} Do not move, resize or redraw anything "
        "else, add nothing around it, and keep it in strict side view. No text, no numbers, no symbols, no fire, no smoke, "
        "no water.")


def edit(name, src, thing, how, w, h, refs=()):
    job(states, name, KEEP.format(thing=thing, how=how), ["@" + IN + src + ".png", *refs], w, h)


STAND = (" Every surface someone stands on is ONE perfectly straight, level, horizontal top edge with no sag, no tilt and no "
         "bumps, and is the LIGHTEST part of that piece: a pale, warm, sunlit top band lit from the upper left, with the face "
         "below it a clear step darker.")

if VERSION["boat"] == 1:
    obj("boat", "one small river gunboat of an invented army",
        "A small, flat-decked river gunboat, like a long punt-shaped armoured patrol launch, about three times as long as it is "
        "tall from its keel to its cabin roof. The HULL is a long, low, shallow riveted steel box, deeper than a man's knee, "
        "painted a worn olive drab with rust-brown streaks running down from the rivets, dents, scrapes and chipped paint, a "
        "thick timber rubbing strake along its top edge and three old rope fenders hanging on its side; its bow at the RIGHT "
        "is blunt and square-ended and rakes up and forward like a punt, its stern at the LEFT is a squared transom with a "
        "small rudder. The WHOLE hull is shown, right down to its flat bottom, as if the boat stood on an invisible slipway. "
        "On top a long, FLAT, LEVEL main deck of weathered honey-coloured timber planks runs from the bow to the cabin, wide, "
        "clear and empty, perfectly straight along its whole top edge. At the stern (LEFT third) sits a low, boxy armoured "
        "CABIN BLOCK of riveted steel plate painted a worn steel blue-grey, about one and a half times as tall above the deck "
        "as the hull is deep, with a FLAT, LEVEL roof, one small round porthole, a plain steel door and a short stubby exhaust "
        "pipe at its back. Near the bow (in the RIGHT quarter of the deck) a short, stubby, EMPTY steel pintle socket stands "
        "on the deck, about as tall as a boot, with no gun on it. A coil of rope and a small steel ammunition locker on deck "
        "next to the cabin. No mast, no flagpole, no aerial, no radar, no searchlight, no lamp." + STAND,
        3072, 1280, extra=" Nobody on board.")
else:
    obj("boat", "one small river gunboat of an invented army",
        "A small river gunboat, a riveted armoured patrol launch, about three times as long as it is tall from its keel to "
        "its cabin roof, drawn with exactly the richness of the girl's gunboat in the THIRD image: the same heavy riveted "
        "olive-drab steel hull plates with darker steel-grey patches, rows of fat rivets along every plate seam, thick "
        "rust-brown streaks running down from the rivets, dents, scrapes, chipped paint showing bare metal and older paint "
        "beneath; three old black rubber TYRES hung on short ropes over the side as fenders, and a thick hemp rope slung in "
        "loose swags along the hull just below the deck edge, tied off at iron cleats. The HULL: a long, deep, riveted steel "
        "hull whose side, from the deck edge down to its flat bottom, is about one sixth as deep as the boat is long; a "
        "thick timber rubbing strake runs along its top edge; its bow at the RIGHT rakes up and forward to a heavy, blunt, "
        "riveted steel RAM plate; its stern at the LEFT is a squared transom with a small rudder. The WHOLE hull is shown, "
        "right down to its flat bottom, as if the boat stood on an invisible slipway. On top a long, FLAT, LEVEL, OPEN main "
        "deck of weathered honey-coloured timber planks runs from the bow back to the cabin: completely clear and empty, "
        "with nothing standing on it, perfectly straight along its whole top edge, and it is the top edge of the hull's "
        "outline there (no railing, no posts, no stanchions, no canopy, no frame over it). At the stern, only in the LEFT "
        "QUARTER of the boat's length, sits a low, boxy armoured CABIN BLOCK of riveted steel plate in a worn steel "
        "blue-grey, about as tall above the deck as the hull side is deep, with a FLAT, LEVEL roof, one small round "
        "porthole, a heavy riveted steel door and a short stubby exhaust pipe at its back. Near the bow, in the RIGHT "
        "quarter of the deck, one short, stubby, EMPTY steel pintle socket stands on the deck, about as tall as a boot, "
        "with no gun on it. Unlike the THIRD image: NO canvas canopy, NO crates, NO cargo, NO barrels, NO railing, NO gun, "
        "nobody aboard, no water, no spray, no bow wave, no wake, no lettering or markings on the hull, and strict side "
        "view with no perspective (the deck is seen exactly edge-on as one straight line). No mast, no flagpole, no "
        "aerial, no radar, no searchlight, no lamp." + STAND,
        3072, 1280, refs=(RIVER,), extra=" Nobody on board.",
        third="The THIRD image is the approved keyframe of the river ride: match the rendering, paint, rust, rope, rivet "
              "and tyre detail of the olive-and-steel gunboat the girl rides in it. ")

obj("jeep", "one open military field car of an invented army",
    "An open, boxy military field car of an invented army (not any real make: no real grille, no badge, no lettering), "
    "about two and a half times as long as it is tall. Flat slab sides of riveted steel painted a worn olive drab with "
    "rust-brown wear, scratches and chipped paint; a long, FLAT, LEVEL bonnet at the front (the RIGHT) with a plain panel "
    "of simple horizontal steel slats at its very front and a chunky steel bumper; the windscreen frame folded down flat "
    "onto the bonnet; a small steering wheel on its column; two canvas-covered seats; over the seats a sturdy box-shaped "
    "ROLL BAR of thick dark steel tube: two upright tubes joined at the top by one straight, LEVEL horizontal tube, its top "
    "about as high above the bonnet as the bonnet is above the ground; behind the seats a flat rear deck with a short, "
    "stubby, EMPTY steel pintle socket standing on it (no gun on it), a strapped-down jerry can and a rolled olive canvas "
    "tarp on the back, and a chunky rear bumper. THE WHEELS HAVE BEEN TAKEN OFF: the two big round wheel arches under the "
    "flat mudguards are completely EMPTY half-round openings with a dark shadowed wheel well inside, and there is NOTHING "
    "in them: no tyres, no wheels, no hubs, no axles, no springs hanging down. The car floats in the air with nothing "
    "under it." + STAND, 2816, 1280, extra=" Nobody in it.")

obj("wheel", "one chunky off-road wheel of a military field car",
    "One chunky off-road wheel, seen exactly from the side so it is a perfect circle: a fat dark brown-black rubber tyre "
    "with a bold, chunky tread of big square blocks all round its edge and a worn sidewall, on a steel disc wheel painted "
    "olive drab with a ring of five big bolts round a domed hub cap. Clear ASYMMETRIC marks so its turning reads: one "
    "big rust stain running from the hub toward the rim on one side only, one bright patch of chipped paint showing bare "
    "steel at another spot of the disc, and one deep gash in the tyre's sidewall.",
    1024, 1024, side=False)

job(base, "gunner_idle",
    f"Using {GUNNER}, draw a hand-drawn cel animation: 8 frames. Strict SIDE view (profile) facing RIGHT. {CUT}{GUN} "
    "A looping idle: he keeps watch, scanning the river bank: over the 8 frames he slowly swings the gun a few degrees up "
    "(frames 1 to 4) and back down to level (frames 5 to 8), turning his head with it, his shoulders breathing. The post "
    "and its bottom do not move: they stay in exactly the same place on every frame. No muzzle flash, no smoke, no "
    "bullets." + LOCK + CHAR_TAIL + READ + CLEAN,
    [LINEUP, ANCHOR], 832, 832, frames=8)

obj("log", "one swinging log trap",
    "A heavy swinging log trap of a forest ambush: one THICK, SHORT, stubby section of a big tree trunk lying perfectly "
    "horizontal, ONLY three and a half times as long as it is thick (a fat, heavy log, not a long thin pole), its two ends "
    "sawn flat showing pale wood rings, rough dark furrowed bark with patches of bright moss; two thick rope lashings, each "
    "wound several times round the log about a quarter of its length in from each end and knotted on top, and on top of "
    "each knot one big round rusty IRON RING standing upright (two rings in all, clearly separate, each about as wide as a "
    "fist, with an open centre). The top of the log is fairly flat and level along its length."
    " The log and its two rings fill the picture from its left edge to its right edge AND from near the top to near the "
    "bottom, with only a small margin all round.", 2304, 1024)

obj("peg", "one tripwire release peg on a stake",
    "The release of a forest tripwire trap: a short, stout, sharpened wooden stake standing upright, driven into the ground "
    "(it ends in a straight flat cut at the bottom, where the ground would be), about three times as tall as it is wide, "
    "with a carved notch near its top in which a small wooden trigger peg is wedged crosswise, held by a tight rope knot "
    "wound round the stake; a short end of thin pale twine is tied in a small knot on the RIGHT side of the stake at "
    "about half its height and sticks out a little to the right.", 1024, 1024)

obj("spikes", "one timber spike barricade",
    "A timber spike barricade (a cheval-de-frise): six or seven sharpened log stakes lashed together crossing in X shapes "
    "along one horizontal log rail, their sharpened pale points sticking up and out to both sides; rough bark, fresh "
    "pale-cut points, thick rope lashings at every crossing; the feet of the stakes rest on a straight, level line at the "
    "bottom. About one and four fifths as wide as it is tall.", 2048, 1280)

obj("mine", "one land mine half buried in dirt",
    "A flat, dull-metal disc land mine half buried in a small mound of earth: a wide, flat, round steel disc seen exactly "
    "from the side (so it shows as a low, wide, flat drum shape with a ribbed rim), dull gunmetal grey-olive with a rusty "
    "edge and chipped paint, a small round pressure cap in the middle of its top, dull and dark (not lit); its lower half "
    "is sunk in a low, wide mound of brown earth with a few pebbles and two or three blades of grass at the sides; the "
    "mound's bottom is a straight, level line. About three times as wide as it is tall.", 1536, 768)

obj("wire", "one coil of barbed wire on two stakes",
    "A coil of rusty barbed wire on the ground between two timber stakes: one loose, springy helix of rusty barbed wire "
    "with sharp barbs, lying horizontally, made of only FIVE or SIX BIG, TALL, round loops, each loop as tall as the "
    "stakes, all the same size and evenly spaced (so a slice of the middle can be repeated to make it longer); a stout "
    "wooden stake at each end, as tall as the loops, with the wire wrapped round it; the bottoms of the stakes and the "
    "lowest loops rest on one straight, level line at the bottom. The whole thing is ONLY two and a half times as long as "
    "it is tall: a tall, bulky coil, not a long thin spring. It fills the picture from its left edge to its right edge "
    "AND from near the top to near the bottom, with only a small margin all round.", 2048, 1024)

obj("crack", "one cracked overhanging piece of an old fort arch",
    "Cracked, overhanging stone masonry of an old fort archway, about to fall: a cluster of five or six big pale "
    "weathered limestone voussoir blocks of an arch, wedged together, hanging DOWN from a flat, level, straight top edge "
    "(where it is fixed to the wall above: a clean straight cut along its top), deep dark cracks running right through "
    "them, two blocks slipped down a little out of line, small stones and crumbs hanging below, a little moss, a tuft of "
    "grass and a strand of ivy. About twice as wide as it is tall.", 2304, 1280, side=False)

obj("rubble", "one compact step of fallen fort masonry",
    "A landed pile of broken fort masonry forming a chunky, compact STEP: big pale weathered limestone blocks and broken "
    "chunks stacked into a solid, squat block-like heap; its top is FLAT and LEVEL to stand on (two big flat-topped "
    "blocks side by side make one straight, level top edge across MOST of its width, at least three quarters of it, the "
    "lightest part of the heap, sunlit from the upper left); its left and right sides drop STEEPLY, almost vertically, "
    "with only a few small broken stones at their foot, to a straight, level bottom line. ONLY a little more than twice "
    "as wide as it is tall: a tall, solid step, not a low spread-out heap. It fills its outline solidly, with no holes. "
    "It fills the picture from its left edge to its right edge AND from near the top to near the bottom, with only a "
    "small margin all round.", 2048, 1024, side=False)

obj("boulder", "one big round stone boulder",
    "A big, rough, round stone boulder, almost a perfect ball: pale grey-violet weathered stone with a rough pitted "
    "surface, and clear ASYMMETRIC marks so its rolling reads: one long, deep, dark crack running across its right side "
    "and forking, one big patch of bright green moss on its upper left and a smaller one low on its right, one pale "
    "chipped scar near the bottom, a few lichen spots.", 1280, 1280, side=False)

job(base, "marker",
    "Using the reference image only for its gouache paint style, draw a shell-landing target MARKER painted on the ground, "
    "seen from DIRECTLY ABOVE (a flat top-down view, a perfect circle): a big flat DASHED RING of bold, pale cream-white "
    "paint brushstrokes (twelve thick dashes with even gaps between them), and four short, bold, straight TICKS pointing "
    "inward from the ring toward the centre, at the top, the bottom, the left and the right; the centre is empty. The "
    "paint is pale cream with a thin warm coral-red edge, hand-painted gouache brushwork with crisp edges. Nothing else: "
    "no ground, no other marks, no text, no numbers, no symbols. Transparent background.",
    [K01], 1536, 1536)

obj("shell_fall", "one falling artillery shell",
    "One artillery shell, falling, drawn like the big fat cannon shell (the seventh item) on the THIRD reference sheet: "
    "lying horizontally and pointing RIGHT: a dark steel nose that is rounded and BLUNT at the right, a copper driving "
    "band, a fat dull olive-grey steel body, and a flat base at the left with a brass ring. It has NO fins, no tail, no "
    "nozzle, no flame, no trail. About two and a half times as long as it is thick.", 1536, 768,
    third="The THIRD image is a sheet of this game's projectiles. ", refs=[PROJ_SHEET])

if VERSION["drift_log"] == 1:
    obj("drift_log", "one floating river log",
        "A floating river log: one long, straight, round tree log lying perfectly horizontal, about five times as long as "
        "it is thick, its dark bark wet, slick and glistening, long strands of green weed and moss trailing from its lower "
        "half, a couple of short broken branch stubs on its side, both ends broken off rough and splintered; its top has "
        "been worn FLAT all along its length: one straight, level top edge, the lightest part of the log, catching the "
        "light. The lower half of the log is darker and wet, as if it floats half under water, but no water is drawn. "
        "Both ends fully inside the picture with a small margin.", 3072, 1024)
else:
    obj("drift_log", "one big round floating log",
        "One big, heavy, ROUND tree-trunk log that floats in a river, drawn whole: a thick cylinder lying perfectly "
        "horizontal, about four times as long as it is thick, with rough dark-brown furrowed bark whose ridges and cracks "
        "run ALONG its length. It must read clearly as a ROUND log, not a plank: a bright, warm, sunlit upper RIM along "
        "its top edge (lit from the upper left), the bark turning darker and cooler down its near flank as the round "
        "trunk curves under, and its lower half dark, wet and slick with a little dark-green weed. Its top edge is a long, "
        "softly bumpy line of bark ridges along the whole length, the highest line of the log, gently rounded down at "
        "both ends. Both ends are sawn off and show ROUND, pale honey-coloured end faces with clear concentric growth "
        "rings and a few radial cracks, each seen as a slightly oval disc so the whole end face shows. Two or three dark "
        "knots on its near side, and one short broken-off branch stub growing out of its near side near the left end, "
        "pointing up and to the left, not rising above the top edge. The middle part looks the same all along (so a "
        "slice of the middle can be repeated to make it longer). No water drawn, no splash, no ripples, no reflection. "
        "Both ends fully inside the picture with a small margin.",
        3072, 1024, refs=(RIVER,),
        third="The THIRD image is the approved keyframe of the river ride: match the round floating logs in its water "
              "(their bark, their sawn ends with growth rings, their moss). ")

obj("sandbags", "one sandbag wall",
    "A TALL sandbag wall made of exactly the same sandbags as the THIRD reference image (the same worn tan burlap, colour, "
    "tied ears, stitched tears and patches): plump bags stacked in exactly FOUR rows, each row shifted by half a bag like "
    "brickwork, three bags in the bottom row and fewer above, the wall a little more than half as tall as it is wide "
    "(much taller for its width than the reference), its bottom row resting on a straight, level line, its top row a "
    "little uneven.", 2048, 1280,
    third="The THIRD image is this game's own sandbag prop, which these bags must match. ", refs=[SANDBAGS])

obj("heap", "one low heap of shingle and mud on a river bank",
    "A low, wide mound of wet river shingle, rounded pebbles, gravel and dark glistening mud on a river bank, freshly "
    "pushed up into a ridge as if a boat had just been driven hard into it: churned mud and stones, a few snapped reeds "
    "and a broken plank sticking out, a little green weed; highest a little right of its middle, tapering to both ends; "
    "its bottom is one straight, level line. About four and a half times as wide as it is tall.", 3072, 1024,
    side=False)

obj("boom", "one floating log boom across a river",
    "A floating log BOOM, a barrier laid across a river: three huge round logs lying horizontally and stacked into a low "
    "wall (two side by side low down, one on top of them), lashed together at even intervals by thick rope wraps and "
    "heavy rusty iron chains; the top log's upper side is worn flat and walkable: one straight, level top edge, the "
    "lightest part of the piece, sunlit from the upper left. The lowest third is dark, wet and slick with trailing green "
    "weed, as if it floats in the river, but no water is drawn. Its two ends are sawn log ends bound with chain. The "
    "same all along its length (the same lashings repeating) so a slice of the middle can be repeated to make it "
    "longer. About two and a half times as long as it is tall. Both ends fully inside the picture with a small margin.",
    3072, 1280)

obj("gate", "one timber river gate between two piles",
    "A heavy timber river GATE that closes a river: two massive square timber PILES (tall, thick posts bound with iron "
    "bands) stand upright at the left and the right; between them a gate of heavy vertical planks, cross-braced with a "
    "big timber X and two horizontal rails, iron straps and big bolts; on top, resting on the gate and both piles and "
    "spanning them, a small flat timber PLATFORM: a plank deck with a low timber parapet at each end, an empty place for "
    "a machine-gun nest. The lowest fifth of the piles and planks is dark, wet and weedy as if they stand in the river "
    "(no water drawn), and the piles' feet are cut off straight at the bottom. About one and a quarter times as tall as "
    "it is wide." + STAND, 1536, 2048)

obj("float_mine", "one floating river mine",
    "A horned iron buoy MINE: a round, rusty iron sphere with six short, blunt, stubby horns sticking out evenly round "
    "its upper half, a riveted seam band round its middle, a small iron ring hanging from the bottom of its underside for "
    "its mooring chain, rust streaks, and dark green weed and slime clinging to its lower half. Plain: no symbols, no "
    "skull, no markings, no text.", 1280, 1280, side=False)

if VERSION["boat"] == 1:
    edit("boat_clear", "boat", "boat",
         "the steel ammunition locker and the coil of rope on the deck are gone: the deck there is plain, empty timber "
         "planks, continuing exactly like the rest of the deck, so the whole deck from the cabin to the bow is clear.",
         3072, 1280)

edit("boat_battered", "boat_clear" if VERSION["boat"] == 1 else "boat", "boat",
     "it is badly battered after a fight: the olive hull plates are dented and punched with many bullet holes with bright "
     "bare-metal edges, two plates are buckled and torn, the timber rubbing strake is splintered, several deck planks are "
     "scorched black and split and one is broken off at its end, the cabin's porthole is smashed and its plates "
     "scorched dark around it, " + ("two rope fenders are torn away" if VERSION["boat"] == 1 else "one tyre fender hangs by a torn rope and the rope swags are snapped and dangling") + ". It is still the same shape and size, still afloat, its "
     "outline, its deck line and its bottom exactly where they are, the deck still flat and level.", 3072, 1280)

edit("jeep_driver", "jeep", "field car",
     "a soldier of the enemy army now sits in the DRIVER'S seat, in strict side view facing RIGHT, both gloved hands on "
     "the steering wheel, seen from the chest up above the side of the car: he is exactly the soldier of the SECOND image "
     "(an approved sprite of this game) and figure 1 of the THIRD image: a stocky soldier with a " + SOLDIER + ". He is "
     "drawn in the same rich hand-inked ink-and-gouache style as the car, and to scale: his helmet is about one tenth as "
     "long as the car, and its top is a little lower than the roll bar's top.", 2816, 1280, refs=[ANCHOR, LINEUP])

edit("jeep_wreck", "jeep", "field car",
     "it is a burnt-out WRECK: the olive paint is burnt off to scorched black-brown and rusty bare steel, blistered and "
     "flaking, the canvas seats are burnt away to bare spring frames, the panels are dented and holed by bullets, the "
     "bumpers bent, the jerry can and tarp gone, the steering wheel bent; the bonnet is dented but still flat and level on "
     "top, the roll bar is scorched but still standing straight, and the two wheel arches stay completely EMPTY (no "
     "wheels).", 2816, 1280)

edit("peg_sprung", "peg", "stake",
     "the trap has been SPRUNG: the small wooden trigger peg has popped out of its notch and now hangs loose on its rope "
     "at the side of the stake, the knot pulled undone and the rope slack, a couple of wood chips knocked off the notch. "
     "The stake itself stays exactly where it is.", 1024, 1024)

edit("spikes_smashed", "spikes", "barricade",
     "it has been SMASHED apart: only short, broken, splintered stumps of the stakes still stand along the bottom line "
     "(none taller than a third of the original height), with snapped rope lashings and a few broken pieces of stake "
     "lying at their foot. The bottom line and the left and right ends stay in the same place.", 2048, 1280)

edit("mine_armed", "mine", "mine",
     "it is ARMED: one small round dot in the middle of the pressure cap is lit, a hot glowing coral-red dot with a white "
     "centre, about a quarter as wide as the cap. Nothing else changes: no glow round the mine, no rays, no symbols.",
     1536, 768)

edit("mine_dug", "mine", "mine",
     "the mine has been DUG OUT whole: the mound of earth, the pebbles and the grass are completely gone, and the whole "
     "flat round steel disc mine is shown on its own, the same size and in the same place, its lower half now visible "
     "too (a flat round steel disc with a ribbed rusty rim and the dull cap on top), a few crumbs of dirt clinging to its "
     "underside.", 1536, 768)

edit("wire_flat", "wire", "barbed-wire coil",
     "it has been BLOWN FLAT by an explosion: the coil is torn and squashed down into a low, loose tangle of wire lying "
     "flat along the bottom line, no taller than a quarter of the original height, and the two stakes are snapped off "
     "short and tilted. The left and right ends and the bottom line stay in the same place.", 2048, 1024)

edit("marker_thin", "marker", "marker",
     "every dash and every tick is painted THINNER, about half as thick as now, in exactly the same places, with the "
     "same thin coral-red edge.", 1536, 1536)

edit("sandbags_slumped", "sandbags", "sandbag wall",
     "the wall has been knocked about: the top row has slumped and slid sideways, two bags are split open with sand "
     "spilling out of the tears, the wall sags so its top is lower and uneven (about three quarters of the original "
     "height). The bottom line and the left and right ends stay in the same place.", 2048, 1280)

edit("boom_smashed", "boom", "log boom",
     "it has been SMASHED by a boat ramming it: the logs are snapped through near both ends, with jagged, pale, "
     "splintered wood at the breaks, the chains and ropes there broken and hanging loose, and the top log is cracked "
     "and knocked a little askew. The bottom line and the overall size stay the same.", 3072, 1280)

edit("gate_burst", "gate", "river gate",
     "the gate has been BURST OPEN by a boat ramming it: the middle of the plank gate is smashed through into a big "
     "jagged opening from its bottom up to about two thirds of its height, with splintered plank ends bent inward and "
     "the X brace snapped; the two piles and the platform on top still stand exactly where they are.", 1536, 2048)

edit("sandbags_burst", "sandbags", "sandbag wall",
     "the wall has been blown apart: only the bottom row of bags is left, torn and burst open, with low heaps of spilled "
     "sand and shreds of burlap, no taller than a third of the original height. The bottom line stays in the same "
     "place.", 2048, 1280)

job(states, "chunk",
    STYLE.format(third="The THIRD image is the cracked arch this piece breaks off from: draw exactly that stone. ",
                 what="one falling cluster of fort masonry") +
    "A cluster of four big pale weathered limestone blocks from the THIRD image's arch, still stuck together with old "
    "mortar, broken loose and falling: rough broken edges all round, deep dark cracks, a little moss and grass, a few "
    "small stones breaking away at its edges. About one and a third times as wide as it is tall." + NO + " " + TAIL,
    [K01, PROPS, "@" + IN + "crack.png"], 1536, 1280)

job(states, "gunner_fire",
    f"Using {GUNNER}, and the THIRD reference image, which is frame 1 of this very gunner's idle loop: draw EXACTLY that "
    "gunner, gun, splinter plate and post, at the same size and in the same place in the frame, as a hand-drawn cel "
    f"animation: 8 frames. Strict SIDE view (profile) facing RIGHT. {CUT}{GUN} A looping burst of fire: frame 1 he aims, "
    "still, the gun level; frames 2, 4 and 6 the gun fires and KICKS back toward him with a hard recoil (the whole gun "
    "jolts back and its muzzle jumps up a little, his shoulders and helmet jolt back); frames 3, 5 and 7 it returns "
    "forward; frame 8 is like frame 1; the ammunition belt jumps. The post and its bottom do not move: they stay in "
    "exactly the same place on every frame. No muzzle flash, no smoke, no bullets, no spent cases." + LOCK + CHAR_TAIL +
    READ + CLEAN, [LINEUP, ANCHOR, "@" + IN + "gunner_idle_f0.png"], 832, 832, frames=8)

job(states, "gun_level",
    "The image shows a machine gunner of this game behind a machine gun on a pintle post. Draw the SAME machine gun, the "
    "same splinter plate, the same ammunition belt and the same post, exactly as they are: the same size, the same place, "
    "the barrel still level and pointing right, in the same rich hand-inked ink-and-gouache style, but with NOBODY at it: "
    "the soldier is gone completely, and where his body, arms and hands were there is only empty transparent background; "
    "the parts of the gun and its two spade handles that his hands covered are drawn in. Strict side view. Nothing else: "
    "no person, no hands, no muzzle flash, no smoke, no text. Transparent background.",
    ["@" + IN + "gunner_idle_f0.png"], 832, 832)


HINT_UP = {
    1: ("Keep this round badge exactly as it is: the same thick riveted gunmetal-blue steel ring with its rivets, chipped "
        "paint and warm coral rim highlight, the same warm CREAM enamel face, the same size and position, on the same "
        "transparent background. Change only the pictogram on the face: remove the hands, the gun grips, the arrow and "
        "the little burst lines completely, and paint instead, in exactly the same flat bold style (a deep indigo-brown "
        "silhouette with a few cream details and a dark ink outline), the carbine of the SECOND image (an assault carbine "
        "with a short grenade tube under its barrel) seen from the side, tilted so that its muzzle points UP and to the "
        "RIGHT at about sixty degrees above level, its stock at the lower left of the face, the whole carbine filling "
        "about half of the face; and beside its muzzle one short, bold coral-red arrow pointing the same way, up and to "
        "the right, the same coral-red as the arrow that is there now. No hands, no person, no letters, no words, no "
        "numbers, no other marks. Transparent background.", "carbine_icon.png"),
    2: ("Keep this round badge exactly as it is: the same thick riveted gunmetal-blue steel ring with its rivets, chipped "
        "paint and warm coral rim highlight, the same warm CREAM enamel face, the same size and position, on the same "
        "transparent background. Change only the pictogram on the face: remove the hands, the gun grips, the arrow and "
        "the little burst lines completely, and paint instead the carbine of the SECOND image (an assault carbine with a "
        "short grenade tube under its barrel) at EXACTLY the angle it has in the SECOND image: steeply tilted, its muzzle "
        "pointing UP and to the RIGHT at sixty degrees, much closer to upright than to level, the muzzle near the top "
        "right of the face and the stock near the bottom left. Paint it exactly in the style of the pictogram that is "
        "on this badge now: a BOLD, SOLID, FILLED deep indigo-brown silhouette, almost entirely dark like the gloves and "
        "the grips, with only a few thin cream lines picking out its parts; not a light outline drawing. It fills about "
        "half of the face. Beside its muzzle, one short, bold coral-red arrow pointing the same way, steeply up and to "
        "the right, the same coral-red as the arrow that is there now. No hands, no person, no letters, no words, no "
        "numbers, no other marks. Transparent background.", "carbine_icon_60.png"),
}
job(base, "hint_up", HINT_UP[VERSION["hint_up"]][0],
    ["@art-src/haz/ref/hint_ride_src.png", "@art-src/haz/ref/" + HINT_UP[VERSION["hint_up"]][1]], 1024, 1024)


extra = []
ARC = ("the ARC CASTER of the SECOND image (the stubby coil gun the girl holds; copy only the gun): a short wooden stock "
       "and pistol grip at the left, a short, thick, stubby gunmetal body with a round dome-shaped glass cell on top, "
       "and TWO short, thick barrels one above the other with a clear gap between them, each wrapped in copper wire "
       "coils and ending in a rounded copper prong, like the two tines of a big tuning fork seen from the side")
job(extra, "pickup_arc",
    "Keep this ammunition crate exactly as it is: the same olive-green riveted steel crate with its lid, corner "
    "brackets, clasps and rope handles, the same rust and chipped paint, the same size, position, angle, outline "
    "weight, colours, light and brushwork, on the same transparent background. Change only the pictogram painted on "
    "its front: remove the machine gun completely (bare worn olive steel where it was) and paint instead, in exactly "
    f"the same flat bold cream paint, the same style and about the same size, a pictogram of {ARC}, seen from the side "
    "and pointing to the RIGHT. At the tips of the two prongs, one small soft teal-white glow: the only colour in the "
    "pictogram besides the cream. No lightning bolt, no zigzag, no sparks, no hands, no person, no letters, no "
    "numbers, no other marks. Transparent background.",
    ["@art-src/haz/ref/pickup_mg_in.png", "@art-src/haz/ref/arc_caster.png"], 1024, 1024)
job(extra, "icon_arc",
    "The FIRST image shows the four weapon icons of this game's interface (a carbine, a machine gun, a pump shotgun "
    "and a stubby grenade launcher). Paint ONE more icon for this set, in EXACTLY their style: the same thick, even, "
    "dark indigo-brown ink outline around the whole silhouette, the same bold painted finish with flat colour areas, "
    "crisp shadow shapes and small bright highlights, the same strict side view pointing to the RIGHT, the same light "
    f"from the upper left. The weapon is {ARC}. Its glass cell glows teal-white inside, and a small soft teal-white "
    "glow sits at the tips of the two prongs. Make it CHUNKY and simple, big clear shapes and few small details, the "
    "outline as thick as on the launcher icon, so that it reads instantly when it is shrunk to 44 pixels wide; about "
    "as stubby as the launcher icon (about one and a half times as long as it is tall). Only this one icon, centred, "
    "filling most of the width of the frame. No lightning bolt, no zigzag, no sparks, no hands, no person, no text, "
    "no letters, no numbers. Transparent background.",
    ["@art-src/haz/ref/icons_weapons.png", "@art-src/haz/ref/arc_caster.png"], 1024, 1024)
FLAG_NO = (" Absolutely none of these anywhere: no people, no hands, no animals, no birds, no lanterns or lamps, no "
           "radios, no antennas, no signs, no writing, no letters, no numbers, no insignia, no emblems, no stars, no "
           "symbols, no skulls, no fire, no smoke, no ground strip, no grass, no cast shadow.")
job(extra, "checkpoint",
    STYLE.format(third="", what="one CHECKPOINT FLAG POLE, animated over 12 frames") +
    "One tall, slender, perfectly straight BAMBOO POLE stands exactly upright, planted in the ground: its foot is wedged "
    "in a small low heap of three or four grey stones, and the bottom of those stones is the bottom of the drawing. "
    "The bamboo is pale golden-green and sun-bleached, with clear darker ring nodes every hand's width, and a small "
    "rounded cap at its top; a thin rope runs up along the pole to a tiny wooden pulley at the top. The pole is about "
    "eight times as tall as the stone heap is wide and fills almost the whole height of the frame; it stands at "
    "EXACTLY the same place and size in every frame, a little LEFT of the middle of the frame, so the cloth can fly "
    "out to the RIGHT. The CLOTH is a long, tapering, triangular PENNANT of faded cotton, about one third as long as "
    "the pole is tall, in the warm red-orange of the heroine's scarf (a faded coral orange: about #E8603F where it is "
    "lit and #A9402C in its folds), with ONE broad CREAM stripe running along its whole length; plain cloth, nothing "
    "on it. Frame 1: the pennant is LOWERED: rolled up and tied with its rope in a small neat bundle at the FOOT of "
    "the pole, resting just above the stones. Frames 2 to 6: the pennant is run up the pole: in frame 2 it starts to "
    "rise, unrolling, hanging limp a fifth of the way up; in frames 3, 4 and 5 it climbs fast, a third, then half, "
    "then three quarters of the way up, starting to stream out to the right; in frame 6 it reaches the top. Frames 7 "
    "and 8: at the top it catches the wind and spreads out fully. Frames 9 to 12: it flies at the top, straight out "
    "to the right, its cloth rippling in the wind in one smooth flutter cycle (the waves run along the cloth from "
    "the pole to its tip), so that frame 12 leads straight back into frame 9." + SIDE.replace(
        "facing RIGHT (its front is at the right)", "the pole exactly vertical") + FLAG_NO + " " +
    TAIL.replace("no ground, ", "no ground strip, "),
    [K01, PROPS], 768, 768, frames=12)


def cell_cutout(im, box):
    a = np.asarray(im.crop(box).convert("RGBA")).copy()
    a[a[:, :, 3] < 40] = 0
    return Image.fromarray(a)


def make_refs():
    d = os.path.join(ROOT, "art-src", "haz", "ref")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "ref_props.png")
    if os.path.exists(p):
        return
    sheet = Image.open(os.path.join(ROOT, "art-src", "props", "sheet_props.png"))
    pieces = [cell_cutout(sheet, (40, 60, 470, 480)), cell_cutout(sheet, (560, 40, 890, 480)),
              cell_cutout(Image.open(os.path.join(ROOT, "art-src", "props", "sandbags_v2.png")), (0, 0, 1536, 768)),
              cell_cutout(Image.open(os.path.join(ROOT, "art-src", "props", "kit", "block_step.png")), (0, 0, 1536, 1024))]
    sized = []
    for pc in pieces:
        pc = pc.crop(pc.getbbox())
        k = min(520 / pc.height, 700 / pc.width)
        sized.append(pc.resize((round(pc.width * k), round(pc.height * k)), Image.LANCZOS))
    canvas = Image.new("RGBA", (sum(pc.width for pc in sized) + 50 * (len(sized) + 1), 680), (238, 226, 204, 255))
    x = 50
    for pc in sized:
        canvas.alpha_composite(pc, (x, 620 - pc.height))
        x += pc.width + 50
    canvas.convert("RGB").save(p)


def make_hint_refs():
    d = os.path.join(ROOT, "art-src", "haz", "ref")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "hint_ride_src.png")
    if not os.path.exists(p):
        sheet = Image.open(os.path.join(ROOT, "art-src", "ui", "kit2_buttons.png"))
        pc = cell_cutout(sheet, (sheet.width // 2, 0, sheet.width, sheet.height))
        pc = pc.crop(pc.getbbox())
        k = 880 / max(pc.size)
        pc = pc.resize((round(pc.width * k), round(pc.height * k)), Image.LANCZOS)
        c = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        c.alpha_composite(pc, ((1024 - pc.width) // 2, (1024 - pc.height) // 2))
        c.save(p)
    p = os.path.join(d, "carbine_icon.png")
    if not os.path.exists(p):
        sheet = Image.open(os.path.join(ROOT, "art-src", "ui", "icons_a.png"))
        cw, ch = sheet.width // 4, sheet.height // 2
        pc = cell_cutout(sheet, (0, ch, cw, 2 * ch))
        a = np.asarray(pc)[:, :, 3] > 0
        rows, cols = np.nonzero(a.sum(axis=1) > 20)[0], np.nonzero(a.sum(axis=0) > 20)[0]
        pc = pc.crop((int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1))
        c = Image.new("RGBA", (pc.width + 80, pc.height + 80), (0, 0, 0, 0))
        c.alpha_composite(pc, (40, 40))
        c.save(p)
    p60 = os.path.join(d, "carbine_icon_60.png")
    if not os.path.exists(p60):
        im = Image.open(p).rotate(60, resample=Image.BICUBIC, expand=True)
        im.crop(im.getbbox()).save(p60)


def make_extra_refs():
    d = os.path.join(ROOT, "art-src", "haz", "ref")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "pickup_mg_in.png")
    if not os.path.exists(p):
        sheet = Image.open(os.path.join(ROOT, "art-src", "props", "sheet_pickups.png"))
        pc = cell_cutout(sheet, (0, 0, sheet.width // 3, sheet.height // 2))
        pc = pc.crop(pc.getbbox())
        pc = pc.resize((pc.width * 2, pc.height * 2), Image.LANCZOS)
        c = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        c.alpha_composite(pc, ((1024 - pc.width) // 2, (1024 - pc.height) // 2))
        c.save(p)
    p = os.path.join(d, "icons_weapons.png")
    if not os.path.exists(p):
        sheet = Image.open(os.path.join(ROOT, "art-src", "ui", "icons_a.png"))
        cw, ch = sheet.width // 4, sheet.height // 2
        pcs = []
        from scipy import ndimage
        for col in range(4):
            pc = cell_cutout(sheet, (col * cw, ch, (col + 1) * cw, 2 * ch))
            a = np.asarray(pc).copy()
            lab, n = ndimage.label(ndimage.binary_dilation(a[:, :, 3] > 0, iterations=3))
            sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
            big = 1 + int(np.argmax(sizes))
            sl = ndimage.find_objects(lab)
            by, bx = sl[big - 1]
            ids = [i + 1 for i, s in enumerate(sl) if s and s[0].start < by.stop and s[0].stop > by.start
                   and s[1].start < bx.stop and s[1].stop > bx.start and sizes[i] >= 0.002 * sizes.max()]
            keep = np.isin(lab, ids)
            a[~keep] = 0
            pc = Image.fromarray(a)
            pcs.append(pc.crop(pc.getbbox()))
        c = Image.new("RGBA", (sum(pc.width for pc in pcs) + 60 * 5, max(pc.height for pc in pcs) + 120), (0, 0, 0, 0))
        x = 60
        for pc in pcs:
            c.alpha_composite(pc, (x, c.height - 60 - pc.height))
            x += pc.width + 60
        c.save(p)
    p = os.path.join(d, "arc_caster.png")
    if not os.path.exists(p):
        Image.open(os.path.join(ROOT, "art-src", "hero2", "anchor_arc.png")).convert("RGB").crop(
            (440, 460, 1030, 790)).save(p)


def clean_inputs():
    d = os.path.join(ROOT, IN)
    os.makedirs(d, exist_ok=True)
    for n in ("boat", "boat_clear", "jeep", "peg", "spikes", "mine", "wire", "marker", "sandbags", "crack", "boom", "gate"):
        src = os.path.join(ROOT, out(n))
        dst = os.path.join(d, n + ".png")
        if os.path.exists(src) and (not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src)):
            a = np.asarray(Image.open(src).convert("RGBA")).copy()
            a[a[:, :, 3] < 24] = 0
            Image.fromarray(a).save(dst)
    g = os.path.join(ROOT, out("gunner_idle", "gif"))
    dst = os.path.join(d, "gunner_idle_f0.png")
    if os.path.exists(g) and (not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(g)):
        f0 = next(ImageSequence.Iterator(Image.open(g))).convert("RGBA")
        f0.save(dst)


job(extra, "hint_duck",
    "Keep this round badge exactly as it is: the same thick riveted gunmetal-blue steel ring with its rivets, chipped "
    "paint and warm coral rim highlight, the same warm CREAM enamel face, the same size and position, on the same "
    "transparent background. Change only the pictogram on the face: remove the carbine and the arrow completely, and "
    "paint instead, in exactly the same bold flat style, ONE big, bold coral-red CHEVRON pointing straight DOWN (a "
    "thick V shape with a dark ink outline, the same coral-red as the arrow that is there now), centred on the face "
    "and filling about half of it, and just above the chevron one short, thick, flat, LEVEL deep indigo-brown bar "
    "(a low ceiling). No hands, no person, no letters, no words, no numbers, no other marks. Transparent background.",
    ["@art-src/haz/ref/hint_up_in.png"], 1024, 1024)


def make_duck_ref():
    p = os.path.join(ROOT, "art-src", "haz", "ref", "hint_up_in.png")
    src = os.path.join(ROOT, out("hint_up"))
    if os.path.exists(src) and not os.path.exists(p):
        a = np.asarray(Image.open(src).convert("RGBA")).copy()
        a[a[:, :, 3] < 24] = 0
        Image.fromarray(a).save(p)


K12 = "@concept/12-canyon-convoy-keyframe.png"
ARMY = "@art-src/l2/haz/ref/army.png"
VERSION2 = {"crane": 2}
l2_base, l2_states = [], []


def out2(name, ext="png"):
    v = VERSION2.get(name, 1)
    return f"art-src/l2/haz/{name}{'' if v == 1 else f'_v{v}'}.{ext}"


def job2(lst, name, prompt, refs, w, h, frames=0):
    inp = {"prompt": prompt, "image_urls": refs, "image_size": {"width": w, "height": h}, "background": "transparent",
           "output_format": "gif" if frames else "png", "quality": "high"}
    if frames:
        inp.update({"frame_count": frames, "frame_duration_ms": 90, "quality": "medium"})
    lst.append({"name": name, "endpoint": EDIT, "out": out2(name, "gif" if frames else "png"), "input": inp})


def obj2(name, what, prompt, w, h, third="", refs=(), side=True, extra="", no=None):
    job2(l2_base, name, STYLE.format(third=third, what=what) + prompt + (SIDE if side else "") + extra +
         (NO if no is None else no) + " " + TAIL, [K12, PROPS, *refs], w, h)


def edit2(name, src, thing, how, w, h, refs=()):
    job2(l2_states, name, KEEP.format(thing=thing, how=how), ["@art-src/l2/haz/in/" + src + ".png", *refs], w, h)


ARMY3 = ("The THIRD image shows two finished vehicles of the same enemy army (a field car drawn without its wheels, and "
         "a river gunboat): the truck belongs to that army, so match their paint, rust, rivets, canvas and finish "
         "exactly. ")
TRUCK = ("a heavy military truck of that invented army, not any real make: no real grille, no badge, no lettering, no "
         "numbers, no insignia, no emblems, no stars. Worn olive-drab riveted steel with rust-brown streaks running down "
         "from the rivets, dents, scrapes and chipped paint showing bare metal, and one plain, faded CREAM stripe painted "
         "along the body (the army's only marking). The CAB is at the RIGHT end: {cab}, a short flat-topped bonnet "
         "in front of it with plain horizontal steel slats at its very front and a heavy steel front bumper; behind the "
         "cab {body}; a sturdy steel chassis rail runs under everything, with a heavy steel towing hitch at the very back. "
         "The truck is about {aspect} times as long as it is tall from the bottom of its chassis to its highest roof. ")
CAB = ("a boxy steel cab with a FLAT, LEVEL roof, a flat upright windscreen of dark glass, one small dark side window "
       "and a plain door with a step below it (nobody inside)")
WHEELS_OFF = ("THE WHEELS HAVE BEEN TAKEN OFF: under the mudguards the {where} are completely EMPTY half-round openings "
              "with a dark shadowed wheel well inside, and there is NOTHING in them: no tyres, no wheels, no hubs, no "
              "axles, no springs hanging down. The truck floats in the air with nothing under it. ")
ARCHES3 = "three big round wheel arches (one under the cab, two close together under the rear of the body)"
ROOF = ("Every top a person can stand on ({tops}) is ONE perfectly straight, level, horizontal top edge with no sag, no "
        "tilt and no bumps, and the band just below each such edge, about a sixth of the truck's height deep, is CALM: "
        "plain, evenly lit worn paint or canvas in a middle tone, with no rivets, no stripe, no dark marks and no bright "
        "highlights in it, so a small figure standing on top reads clearly against it. ")
TRUCK_NO = (" Absolutely none of these anywhere: no people, no driver, no animals, no lamps lit, no searchlight, no "
            "radios, no antennas, no aerials, no flags, no signs, no writing, no letters, no numbers, no number plate, no "
            "insignia, no emblems, no stars, no symbols, no skulls, no fire, no smoke, no dust, no ground, no road, no "
            "shadow under it, no rails.")


def truck(name, what, cab, body, aspect, where, tops, more=""):
    obj2(name, what, TRUCK.format(cab=cab, body=body, aspect=aspect) + more + WHEELS_OFF.format(where=where) +
         ROOF.format(tops=tops), 3072, 1024, third=ARMY3, refs=(ARMY,), no=TRUCK_NO)


truck("truck1", "one canvas-topped military troop truck",
      CAB, "a long cargo bed with low riveted steel side boards, and over the bed a big khaki-olive CANVAS TILT "
      "stretched TAUT over hidden hoops: a long box-shaped canvas cover with a FLAT, LEVEL top and straight upright "
      "ends, its bottom edge tied down with short ropes along the straight top rail of the side boards; the canvas is "
      "worn, with two or three darker sewn-on repair patches low on its side, but pulled tight with no sag; the "
      "canvas top is the highest point of the truck, a little higher than the cab roof", "three and a half",
      ARCHES3, "the canvas top and the cab roof")
truck("truck2", "one military flatbed truck",
      CAB, "a long, flat, completely EMPTY flatbed of thick weathered timber planks on the steel chassis, its top edge "
      "one straight level line from the back of the cab to the rear end, and along it a LOW STAKE SIDE: a row of short, "
      "separate upright timber stakes, about knee high to a soldier, standing in iron pockets along the bed edge with "
      "clear gaps between them and nothing joining their tops. Nothing at all on the bed: no cargo, no crates, no "
      "drums, no tarp", "four", ARCHES3, "the flatbed's plank top and the cab roof")
truck("truck3", "one military tanker truck",
      CAB, "a long, fat, round steel TANK lying along the chassis: a horizontal cylinder with rounded domed ends, "
      "riveted bands around it, the cream stripe running along its middle; on top of the tank, along its whole "
      "length, a FLAT, LEVEL steel WALKWAY of chequer plate, and along the walkway a simple low RAILING of thin steel "
      "posts spaced well apart with ONE thin top rail, about waist high to a soldier; two round HATCHES sit on the "
      "walkway, one in the front third and one in the rear third of the tank: low, flat, domed steel lids with "
      "clamps, each about a quarter as wide as the tank is tall", "three and a half",
      ARCHES3, "the walkway on top of the tank and the cab roof",
      more="The walkway's top edge is the straight level line along the top of the tank, below the railing. ")
truck("truck4", "one armoured military lead truck",
      "a boxy cab clad in thick riveted ARMOUR PLATES with a FLAT, LEVEL armoured roof and a hinged armoured shutter "
      "over the windscreen leaving only a narrow dark vision slit", "a big, FLAT ARMOURED BOX body of heavy riveted "
      "steel plates with a FLAT, LEVEL roof a little higher than the cab roof, a heavy armoured door with big hinges "
      "at its rear end, a row of three small closed firing ports along its side and heavy armoured skirts over the "
      "wheel arches; a massive riveted ram bumper at the front. It is the heaviest and most solid of the convoy's "
      "trucks", "three and a half", "three extra big round wheel arches (one under the cab, two close together under "
      "the rear of the body)", "the armoured box roof and the cab roof")
truck("truck_supply", "one small open military supply truck",
      CAB, "a short OPEN cargo bed whose floor edge is one straight level line, with only a very low steel lip along "
      "it (ankle high), and on the bed, just behind the cab, one short, stubby, EMPTY steel pintle post standing "
      "upright on the bed floor (no gun on it), like the empty gun post on the back of the field car in the THIRD "
      "image; the rear half of the bed is clear and empty. It is a smaller, shorter truck than the army's big cargo "
      "trucks", "three", "two big round wheel arches (one under the cab and one under the bed)",
      "the bed floor and the cab roof")
obj2("truck_wheel", "one heavy military truck wheel",
     "One heavy military truck wheel, seen exactly from the side so it is a perfect circle: a fat dark brown-black "
     "rubber tyre with a bold, chunky tread of big square blocks all round its edge and a worn sidewall, on a steel "
     "disc wheel painted olive drab with a ring of eight big wheel nuts round a big domed hub. Clear ASYMMETRIC marks "
     "so its turning reads: one big rust stain running from the hub toward the rim on one side only, one bright patch "
     "of chipped paint showing bare steel at another spot of the disc, and one deep gash in the tyre's sidewall.",
     1024, 1024, third=ARMY3, refs=(ARMY,), side=False)

SAND = ("banded SANDSTONE exactly like the canyon of the FIRST image: warm terracotta, cream and dusty mauve bands, "
        "the sunlit faces warm, the shadow faces cool blue-violet, crisp cracks")
ROAD_NO = NO.replace("no dust clouds, ", "no dust clouds, no ground, no road, no grass, ")
obj2("barricade", "one timber road barricade",
     "A timber road barricade of the enemy army, built across a canyon road, about twice as wide as it is tall: two "
     "heavy X-shaped trestles of rough squared timber beams, one at each end, joined by three thick horizontal timber "
     "beams bolted across them at different heights, the top beam's top edge one straight level line; iron bolts, "
     "strap irons and rope lashings at the joints; a few heavy sandstone blocks piled at the feet of the trestles; the "
     "wood weathered grey-brown with splits and knots; the top beam painted with faded alternating cream and olive "
     "bands. The bottom of the drawing (the feet and the stones) is one straight level line.", 2048, 1024, no=ROAD_NO)
obj2("planks", "three loose broken timber pieces",
     "Three loose pieces of broken barricade timber, side by side in a row with wide empty gaps between them, each "
     "lying horizontal: at the LEFT a long squared beam with one end splintered; in the MIDDLE a shorter broken plank "
     "with a jagged splintered break and an iron strap bolted across it; at the RIGHT a short chunk of beam with a "
     "rusty bolt sticking out. Weathered grey-brown wood with splits and knots; the long beam has a faded cream and "
     "olive band painted on it.", 3072, 1024, no=ROAD_NO)
obj2("ramp", "one rideable stone ramp",
     "A rideable stone RAMP built across a canyon road for cars to drive up: a long, low wedge of big cut sandstone "
     "blocks and packed rubble, about three and a third times as long as it is tall at its high end. Its TOP is ONE "
     "perfectly straight sloping line rising evenly from the road at its thin LEFT tip to its highest point at the "
     "RIGHT end, where it ends in a steep upright face of stacked cut blocks; the sloping surface is packed earth and "
     f"flat worn stone slabs, smooth enough to drive on; its bottom edge is one straight level line. Made of {SAND}.",
     3072, 1024, no=ROAD_NO)
obj2("rocks", "two road rocks and one boulder",
     f"Three separate pieces of {SAND}, side by side in a row with wide empty gaps between them: at the LEFT a low road "
     "rock, a chunky rounded slab about one and three quarter times as wide as it is tall with a flat bottom; in the "
     "MIDDLE a second, different road rock of the same size, more angular and blocky, two stacked plates, with a flat "
     "bottom; at the RIGHT one big round BOULDER, nearly a perfect ball in outline, as wide as it is tall and about "
     "two and a half times as tall as the rocks, with clear deep cracks and a few darker patches so its rolling reads.",
     3072, 1024, no=ROAD_NO)
obj2("rubble", "three falling chunks of rock",
     f"Three separate falling chunks of {SAND} broken off a canyon cliff, side by side in a row with wide empty gaps "
     "between them: at the LEFT a big angular chunk, in the MIDDLE a medium wedge-shaped chunk about two thirds of its "
     "size, at the RIGHT a small blocky chunk about half its size; each a solid lump with sharp fresh broken faces "
     "(paler cream where freshly broken) and weathered terracotta and mauve outer faces.", 3072, 1024, no=ROAD_NO,
     side=False)
obj2("conveyor", "one quarry belt conveyor",
     "A quarry stone CONVEYOR seen exactly from the side: one long, straight, perfectly LEVEL belt conveyor reaching "
     "from near the left edge of the picture to near the right edge: a thick dark rubber BELT with raised cross "
     "cleats at an even short spacing, running round one big round steel END ROLLER at each end (each roller with a "
     "hub and spokes), on a long riveted steel side frame with small idler rollers showing under the top run; the "
     "frame stands on FIVE identical sturdy timber LEGS with steel feet, at exactly even spacing, each braced with "
     "one diagonal cross brace, reaching straight down to the bottom of the picture. The belt's top edge is ONE "
     "straight level line, about one fifth of the conveyor's length above the feet of the legs. Rust, worn olive paint "
     "on the steel, grey weathered timber; no stones on the belt.", 3072, 1024, no=ROAD_NO)
obj2("crane", "one quarry crane hook carrying a cut stone block",
     "A quarry crane's lifting rig hanging perfectly still in the air: at the top a heavy iron CHAIN hangs straight "
     "down from the top edge of the picture to a big rusty iron crane HOOK (a thick curved hook hanging from a small "
     "iron pulley block); on the hook hangs a two-leg chain SLING whose two chains run straight down and outward to "
     "two iron lifting eyes set in the top of a big CUT STONE BLOCK of cream and terracotta sandstone, one eye near "
     "each end of its top: a neat, sawn, heavy block that is NEARLY SQUARE in this side view, only one third wider "
     "than it is tall (width 4 to height 3: a big chunky cube of stone, NOT a flat slab), its TOP one perfectly flat, "
     "level line between and beyond the two lifting eyes, chisel marks and drill grooves on its face. Everything is "
     "symmetric about the vertical chain; the block is big and fills the whole lower half of the picture from side "
     "to side.", 1024, 1536, no=ROAD_NO)

CANVAS = "canvas-topped truck"
edit2("truck1_half", "truck1", CANVAS,
      "the canvas tilt has been jumped on: its top now SAGS DOWN in a soft curve in the middle, the middle of the top "
      "about one tenth of the canvas height lower than its ends, the canvas sides creased by the pull; the hoops' "
      "ends at the front and rear of the canvas stay where they are, and everything below the top rail of the side "
      "boards (the bed, the cab, the chassis, the empty wheel arches) stays exactly the same.", 3072, 1024)
edit2("truck1_full", "truck1", CANVAS,
      "the canvas tilt is being jumped on hard: its top SAGS DEEPLY in the middle, a deep soft hollow whose lowest point "
      "is about one third of the canvas height below its ends, the canvas sides stretched and creased toward the hollow; "
      "the front and rear ends of the canvas stay where they are, and everything below the top rail of the side boards "
      "(the bed, the cab, the chassis, the empty wheel arches) stays exactly the same.", 3072, 1024)
edit2("barricade_broken", "barricade", "timber barricade",
      "the barricade has been rammed straight through by a heavy car: its middle is smashed open, the three "
      "horizontal beams broken and gone from the middle with jagged splintered ends left on the trestles, the left "
      "trestle knocked over and lying low, the right trestle leaning and cracked; what is left is a low wreck no more "
      "than about a third as tall as before, with splinters and the stones scattered at its foot.", 2048, 1024)


def make_l2_refs():
    d = os.path.join(ROOT, "art-src", "l2", "haz", "ref")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "army.png")
    if os.path.exists(p):
        return
    pieces = [cell_cutout(Image.open(os.path.join(ROOT, out(n))), (0, 0, 3072, 1280)) for n in ("jeep", "boat")]
    sized = []
    for pc in pieces:
        pc = pc.crop(pc.getbbox())
        k = 560 / pc.height
        sized.append(pc.resize((round(pc.width * k), round(pc.height * k)), Image.LANCZOS))
    canvas = Image.new("RGBA", (sum(pc.width for pc in sized) + 60 * 3, 680), (238, 226, 204, 255))
    x = 60
    for pc in sized:
        canvas.alpha_composite(pc, (x, 620 - pc.height))
        x += pc.width + 60
    canvas.convert("RGB").save(p)


def l2_inputs():
    d = os.path.join(ROOT, "art-src", "l2", "haz", "in")
    os.makedirs(d, exist_ok=True)
    for n in ("truck1", "barricade"):
        src = os.path.join(ROOT, out2(n))
        dst = os.path.join(d, n + ".png")
        if os.path.exists(src) and (not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src)):
            a = np.asarray(Image.open(src).convert("RGBA")).copy()
            a[a[:, :, 3] < 24] = 0
            Image.fromarray(a).save(dst)


K13 = "@concept/13-storm-harbour-keyframe.png"
LIVERY = "@art-src/l3/haz/ref/livery.png"
PLANE_IN = "@art-src/l3/haz/in/plane.png"
VERSION3 = {"barge": 2, "gun_bomb": 2}
l3_base, l3_states = [], []


def out3(name, ext="png"):
    v = VERSION3.get(name, 1)
    return f"art-src/l3/haz/{name}{'' if v == 1 else f'_v{v}'}.{ext}"


def job3(lst, name, prompt, refs, w, h, frames=0, ms=90):
    inp = {"prompt": prompt, "image_urls": refs, "image_size": {"width": w, "height": h}, "background": "transparent",
           "output_format": "gif" if frames else "png", "quality": "high"}
    if frames:
        inp.update({"frame_count": frames, "frame_duration_ms": ms, "quality": "medium"})
    lst.append({"name": name, "endpoint": EDIT, "out": out3(name, "gif" if frames else "png"), "input": inp})


STYLE3 = ("The FIRST reference image is the approved keyframe of this side-scrolling game's night harbour level: its "
          "rich, crisp finish and its night lighting are the target. The SECOND image shows finished props of the same "
          "game (a crate, an oil drum, sandbags and a stone block): match their hand-inked rendering exactly. {third}"
          "Draw {what} on its own as a game sprite, in exactly that rich hand-inked ink-and-gouache finish: confident "
          "brush-pen ink outlines in deep indigo-brown, opaque gouache with visible brush texture, crisp shadow shapes, "
          "deep rich colour (never pale, never murky, never muddy). It is NIGHT in a rainstorm: it is lit by a warm "
          "electric floodlight from the upper LEFT, which lays a bright lit edge along every top edge and warm light on "
          "the upper faces, and by a cool teal-blue storm light on its shadow side; it is WET: small crisp white "
          "specular highlights on rivets, bolt heads, edges and curved surfaces and a few thin wet streaks. The shadow "
          "faces stay a readable deep teal-blue, never black, so it holds its shape as a bold, clear silhouette in low "
          "light even when it is tiny. Do not copy any characters, background or other objects from the references. ")
TAIL3 = ("Strict side view, as in a side-scrolling game. Only this, centred with a little margin: no ground, no water "
         "surface, no cast shadow, no rain drops, no people, no text, no numbers. Transparent background.")
NO3 = (" Absolutely none of these anywhere: no people, no animals, no birds, no bats, no moths, no insects, no "
       "lanterns, no candles, no radios, no antennas, no aerials, no radar dishes, no masts, no flags or pennants, no "
       "signs, no writing, no letters, no numbers, no codes, no logos, no insignia, no emblems, no stars, no symbols, no "
       "lightning-bolt symbols, no skulls, no fire, no flames, no smoke, no rockets, no flares, no rain drops, no "
       "splashes, no muzzle flash.")
WATER_NO = NO3.replace(" no rain drops, no splashes,", " no rain drops,")


def obj3(name, what, prompt, w, h, third="", refs=(), side=True, no=None):
    job3(l3_base, name, STYLE3.format(third=third, what=what) + prompt + (SIDE if side else "") +
         (NO3 if no is None else no) + " " + TAIL3, [K13, PROPS, *refs], w, h)


def edit3(name, src, thing, how, w, h, refs=()):
    job3(l3_states, name, KEEP.format(thing=thing, how=how).replace(" no water.", "") + NO3,
         ["@art-src/l3/haz/in/" + src + ".png", *refs], w, h)


LIVERY3 = ("The THIRD image is the army's armoured gunship and the FOURTH its field car and gunboat: the aeroplane "
           "belongs to that army, so match their paint, rust, rivets and patches exactly. ")
PLANE = ("A stubby single-engine military FLOAT-PLANE of an invented army, not any real aircraft, a propeller biplane "
         "(no jet, no rocket): a short, fat, barrel-like riveted fuselage; at the RIGHT end (the nose) a big round "
         "radial-engine cowling ring painted dull red-oxide, three short exhaust stubs on its side, and at its very "
         "front a round domed propeller HUB. THE PROPELLER BLADES HAVE BEEN TAKEN OFF: nothing sticks out of the hub. "
         "Two short machine-gun barrels lie along the top of the cowling pointing straight forward to the RIGHT, one "
         "a little higher and further back than the other so both show. A long straight UPPER WING held above the "
         "fuselage on slanted struts and a LOWER WING low on the fuselage, both seen exactly edge-on as long thin "
         "horizontal shapes, stubby (each wing hardly longer than the fuselage). An OPEN COCKPIT in the middle of the "
         "fuselage top, BEHIND the upper wing: a wide, EMPTY round opening with a padded leather rim and a small "
         "curved glass windscreen in front of it, nobody in it, and nothing (no wing, no strut) over the space above "
         "it where a pilot's head and shoulders would be; two small foot steps on the fuselage side below it. A tall "
         "rounded tail fin and tailplane at the LEFT end. Under the belly between the float struts a small empty bomb "
         "rack. Under it all, on sturdy struts, a BIG FLOAT (twin floats, the far one hidden exactly behind the near "
         "one): a long boat-shaped pontoon nearly as long as the fuselage, its TOP one straight, LEVEL line along most "
         "of its length (a person walks along it to the cockpit), its bow curving up at the right, a step in its keel. "
         "Worn OLIVE-DRAB riveted metal and doped fabric with rust streaks running from the rivets, dents, patched "
         "panels of blue-grey steel riveted on, and two broad faded BONE-WHITE bands around the rear fuselage like the "
         "gunship's stripes. The whole aeroplane is about three times as long as it is tall from the bottom of the "
         "float to the top of the upper wing.")
PLANE_NO = (" Absolutely none of these anywhere: no pilot, no people, no animals, no birds, no propeller blades, no "
            "jet engine, no flames, no exhaust fire, no smoke, no muzzle flash, no tracers, no water, no splashes, no "
            "rain drops, no antennas, no aerial wire, no radio mast, no searchlight, no lamps lit, no rockets, no "
            "bombs, no letters, no numbers, no roundels, no insignia, no emblems, no stars, no symbols, no "
            "lightning-bolt symbols.")
obj3("plane", "one military float-plane", PLANE, 3072, 1280, third=LIVERY3, refs=(LIVERY, ARMY), no=PLANE_NO)

ROLL = ("The FIRST image is a finished float-plane of this game, drawn side-on facing RIGHT. Draw EXACTLY this same "
        "aeroplane, with the same design, proportions, colours, livery, rivets, patches, stripes and finish (night "
        "floodlight from the upper left, wet highlights), at the same size, now caught in a BARREL ROLL: it has "
        "turned about its own long nose-to-tail axis, which stays perfectly HORIZONTAL with the nose still pointing "
        "straight to the RIGHT and the fuselage still at the same height; only the turn about that axis changes. "
        "{view} The pilot sits in the open cockpit: a small girl pilot seen only from the shoulders up, a tan leather "
        "flying helmet with brass goggles and a red scarf, exactly the girl of the SECOND image. The propeller blades "
        "are taken off (only the round hub). No other change.")
ROLL_VIEWS = {
    "plane_roll45": ("It has rolled 45 degrees TOWARD the viewer: we now see its TOP side at an angle from above. Both "
                     "wings are seen at 45 degrees, foreshortened, their upper surfaces showing: the near half of each "
                     "wing reaches DOWN and toward us in front of the fuselage, the far half reaches UP behind it; the "
                     "float is seen from the side and a little from above, lower and behind the fuselage; the open "
                     "cockpit opening is seen tilted toward us.", 2048, 1536),
    "plane_roll90": ("It has rolled 90 degrees TOWARD the viewer, onto its side (knife-edge): we look straight down onto "
                     "its TOP: the whole fuselage seen from directly above, nose to the RIGHT, the cockpit opening seen "
                     "from above with the pilot's helmet; the upper wing seen in full plan view as a long straight wing "
                     "standing UPRIGHT across the fuselage, reaching straight up and straight down from it, the lower "
                     "wing just behind it; the tailplane upright at the left; the float hidden behind. The wings are "
                     "stubby: from tip to tip they are only a little longer than the fuselage.", 2048, 2048),
    "plane_roll315": ("It has rolled 45 degrees AWAY from the viewer: we now see its UNDERSIDE at an angle from below. "
                      "Both wings are seen at 45 degrees, foreshortened, their undersides showing: the near half of each "
                      "wing reaches UP and toward us in front of the fuselage, the far half reaches DOWN behind it; the "
                      "big float is seen from below and the side, in front of the fuselage, with its struts; the "
                      "cockpit is on the far upper side, only the top of the pilot's helmet showing.", 2048, 1536),
}
HERO_REF = "@art-src/l3/haz/ref/heroine.png"
for _n, (_v, _w, _h) in ROLL_VIEWS.items():
    job3(l3_states, _n, ROLL.format(view=_v) + PLANE_NO.replace("no pilot, no people, ", "no other people, ") + " " +
         TAIL3.replace("no people, ", ""), [PLANE_IN, HERO_REF, K13], _w, _h)

job3(l3_states, "plane_roll270",
     "The FIRST image is a finished float-plane of this game, drawn side-on facing RIGHT; the SECOND image is the same "
     "aeroplane seen from directly ABOVE (rolled onto its side). Draw EXACTLY this same aeroplane, with the same "
     "design, proportions, colours, livery, rivets, patches, stripes and finish (night floodlight from the upper left, "
     "wet highlights), now seen from directly BELOW: it has rolled 90 degrees AWAY from the viewer onto its other side "
     "(knife-edge), nose still pointing straight to the RIGHT, so we look straight up at its BELLY: the fuselage's "
     "underside seen from below at the same length and position as in the SECOND image; the lower wing seen in full "
     "plan view from below, the same size and place as the wing in the SECOND image, standing UPRIGHT across the "
     "fuselage and reaching straight up and straight down from it, the upper wing just behind it; the tailplane "
     "upright at the left; nearest to us the TWIN FLOATS seen from below: two long boat-shaped pontoons side by side, "
     "one a little above and one a little below the fuselage's line, parallel to it, held on short struts, and the "
     "small empty bomb rack between them under the belly. The cockpit is on the far side: no pilot is seen. The "
     "propeller blades are taken off (only the round hub)." + PLANE_NO + " " + TAIL3,
     [PLANE_IN, "@art-src/l3/haz/plane_roll90.png", K13], 2048, 2048)
edit3("plane_hurt", "plane", "float-plane",
      "it has been shot up: a few ragged bullet holes and two bigger torn holes in the fuselage and the upper wing with "
      "curled-back metal edges, black scorch marks round them and around the engine cowling, a torn flap of doped "
      "fabric on the tail, a dent in the float, oil streaks running back from the cowling; the OUTLINE of the "
      "aeroplane stays exactly the same (nothing hangs off it, nothing is missing at its edges).", 3072, 1280)
edit3("plane_skid", "plane", "float-plane",
      "it has crash-landed on the flat steel deck of a ship and skidded to a stop: the float is CRUSHED flat and "
      "crumpled under it and splayed out, its struts bent, so the fuselage now sits LOW, its belly only a little "
      "above the bottom line of the picture, tilted slightly nose-down; the cowling ring dented and the hub knocked "
      "askew; the lower wing's tip bent and crumpled; a few torn panels. The bottom of the wreck (the crushed float) is "
      "ONE straight level line at the bottom of the picture, as if it lay on a flat deck. The open cockpit stays "
      "empty.", 3072, 1280)

obj3("barge", "one flat harbour flak barge",
     "A flat, low steel harbour BARGE of the same invented army, seen from the side: a long rectangular riveted steel "
     "hull with blunt, raked ends and a heavy rubbing strake, worn olive and blue-grey paint with rust running from "
     "its rivets, two old rubber tyres hung on ropes along its side as fenders; its DECK is one straight, LEVEL line "
     "along its whole length, a little above its middle height; on the deck a low wall of grey-khaki SANDBAGS stacked "
     "two high runs along the left and right thirds, and in the MIDDLE stands a round steel GUN PEDESTAL: a short "
     "thick riveted drum with a flat turntable ring on top, EMPTY (no gun on it). The whole hull is shown down to its "
     "flat bottom, as if it stood on an invisible slipway. The FIFTH image is an earlier drawing of this barge: keep "
     "its look, paint, sandbags and tyres, but NOT its proportions, which were too long and low. Now the hull is "
     "DEEP: from its flat bottom to its deck the hull's side is a fifth as tall as the hull is long, and the round gun "
     "pedestal is a TALL riveted steel drum TOWER that rises above the deck by more than half the hull's height, its "
     "flat turntable ring on top the highest point. The whole barge is about THREE times as long as it is tall from "
     "its bottom to the top of the pedestal.", 3072, 1280, third=LIVERY3,
     refs=(LIVERY, ARMY, "@art-src/l3/haz/barge.png"))
obj3("gun_bomb", "one made-up twin gun and one drum bomb",
     "Two separate objects side by side in a row with a wide empty gap between them, both of the same invented army "
     "(olive and blue-grey paint, rust, rivets), chunky and toy-like, not modelled on any real weapon. At the LEFT: "
     "the elevating part of a plain, made-up TWIN gun, seen from the side, barrels LEVEL and pointing straight to the "
     "RIGHT: a squat, rounded, riveted steel cradle box with a big round trunnion pivot boss on its side and a small "
     "rounded steel plate at its front, and two THICK, plain, SMOOTH round gun barrels one above the other, simple "
     "round tubes each with two plain bands and a blunt, square-cut muzzle: no holes, no perforated jackets, no "
     "cooling fins, no flash hiders, no magazines, no sights, no handles; no pedestal, no base, no seat, no crew. At "
     "the RIGHT, much smaller: a blunt, finless FLOAT-BOMB: a short fat steel drum with rounded ends, two riveted "
     "bands round it and one bone-white stripe, about one and a half times as long as it is wide, with no fins, no "
     "nose cone, no fuse cap.", 3072, 1024, third=LIVERY3, refs=(LIVERY, ARMY))

CAP = ("It is one long, perfectly straight, LEVEL strip, about twenty times as long as it is thick, reaching from near "
       "the left edge of the picture to near the right edge, its TOP one straight, level line that is the LIGHTEST "
       "part of it (a bright lit, wet top edge where a person walks), its bottom one straight level line; ")
obj3("plate", "one strip of steel deck plating",
     CAP + "it is made of FIVE identical heavy STEEL deck plates laid end to end with a straight seam between each, "
     "each plate about four times as long as the strip is thick: COLD, dark BLUE-GREY painted steel, worn and wet, "
     "two neat rows of round rivet heads along each plate, a raised diamond tread texture on the lit top edge, a "
     "little rust at the seams; each END of the strip is squared off with a bolted angle-iron edge. It must read at "
     "once as cold metal: blue-grey, riveted, hard and smooth, no warm colours.", 3072, 1024)
obj3("plank", "one strip of wooden dock planking",
     CAP + "it is wooden dock DECKING seen from the side: the face shows the ends of a row of thick cross planks "
     "laid side by side (a row of tall rectangular plank ends with end grain, small gaps between them) sitting on a "
     "long timber stringer beam with big iron nail heads; WARM, honey and amber-brown timber, weathered and wet, the "
     "lit top edge warm gold; at even spacing a slightly darker plank. Each END of the strip is a plain squared plank "
     "end. It must read at once as warm wood: golden brown grain, plank ends, no grey, no blue.", 3072, 1024)
obj3("puddles", "two rain puddles",
     "Two separate shallow RAIN PUDDLES side by side with a wide empty gap between them, each lying flat on an "
     "invisible level deck and seen from the side at a very low angle, so each is a long, very thin, flat sheet of "
     "water (about twelve times as long as it is thick) with soft rounded ends, its bottom one straight level line: "
     "dark glossy teal-black water reflecting a warm floodlight as a few bright broken streaks along it, a thin "
     "bright rim along its top, two or three small rain rings on it. The left puddle longer than the right one.",
     3072, 1024, side=False, no=WATER_NO)
obj3("container", "one steel shipping container",
     "One steel SHIPPING CONTAINER seen exactly from the side (its long side): a long box exactly twice as long as it "
     "is tall, deep vertical CORRUGATION ribs along its whole side, a heavy steel frame round its edges with a corner "
     "casting block at each of its four corners; its TOP is one straight, LEVEL line and so is its BOTTOM (so two "
     "stack cleanly), the top edge the lightest part (a lit, wet top rail). Muted, worn RUST-RED paint with darker "
     "rust streaks, dents and scrapes. Completely plain: no markings, no letters, no numbers, no codes, no logos, no "
     "labels, no doors on this side.", 2048, 1024)
obj3("props_low", "four deck props",
     "Four separate objects side by side in a row with wide empty gaps between them, each standing on the same "
     "straight, level bottom line, each with a flat LEVEL top a person can stand on (its lit top edge the lightest "
     "part): (1) at the LEFT a stack of three old black rubber TYRES lying flat one on another, seen from the side as "
     "three thick rounded bands with worn tread, about as tall as it is wide; (2) a ship's deck HATCH: a low steel "
     "coaming box with a heavy WOODEN hatch cover of thick warm golden-brown planks on top held by iron straps, about "
     "five times as long as it is tall; (3) a steel deck LOCKER: a riveted cold blue-grey steel box with a hinged lid "
     "and a hasp, a little taller than it is wide; (4) at the RIGHT a squat cast-iron mooring BOLLARD: two short thick "
     "round posts with flared caps on one base plate, rusty, about as tall as the tyre stack.", 3072, 1024)
obj3("props_tall", "four tall deck fittings",
     "Four separate objects side by side in a row with wide empty gaps between them, each standing upright on the "
     "same straight, level bottom line: (1) at the LEFT a ship's VENTILATOR cowl: a thick vertical steel pipe rising "
     "from a round flange, topped by a big curved bell-mouthed cowl turned to face the RIGHT, its inside dark, painted "
     "cream with rust; (2) a ship's CAPSTAN: a short thick iron drum with vertical whelps and a row of square holes "
     "for capstan bars near its domed cap, on a round base, about as tall as it is wide; (3) a LIGHTNING ROD: a tall, "
     "thin, straight steel pole with a sharp pointed copper tip, a few copper bands along it, standing on a heavy "
     "round cast-iron WEIGHTED FOOT (a thick disc), about seven times as tall as its foot is wide; (4) at the RIGHT a "
     "tall steel POLE carrying a caged electric FLOODLIGHT at its top: a round drum-shaped lamp housing facing the "
     "RIGHT, its glass lens glowing warm white (switched ON) behind a wire guard cage, a small junction box and a "
     "cable on the pole, a base flange at its foot; it is the tallest, about one and a half times as tall as the "
     "lightning rod. Only one electric lamp, no lanterns.", 3072, 1280,
     no=NO3.replace("no lanterns, no candles,", "no lanterns, no candles, no other lamps,"))
obj3("lamp", "one dockside floodlight post",
     "One tall dockside FLOODLIGHT POST of the same invented harbour, standing upright on a straight, level bottom "
     "line: a tall, straight, plain riveted steel POLE (cold blue-grey paint, rust streaks) on a round base flange "
     "bolted down at its foot, a small square junction box and a cable clipped along the pole, and a plain FLAT CAP "
     "closing the pole's top. Just below the top, a short sturdy steel BRACKET arm sticks out sideways to the RIGHT, "
     "and from its end hangs a FLAT RECTANGULAR FLOODLIGHT held in a U-shaped yoke at its two sides: a shallow, wide, "
     "squared-off steel BOX (much wider than it is deep, square corners, a thick rim and a few cooling ribs on its "
     "back), its whole front one flat glass LENS of fine horizontal RIBS (ribbed glass), TILTED DOWN about thirty "
     "degrees so the lens faces down and to the RIGHT. The ribbed lens GLOWS warm white (switched ON), the rim and "
     "the bracket lit by it. The floodlight box is about as wide as a fifth of the pole's height. The pole and base are "
     "seen exactly from the side; the floodlight head is turned a little toward us so its glowing ribbed lens face "
     "shows. The whole thing is about three times as tall as it is wide. Nothing round at the top: no globe, no round "
     "drum lamp, no bulb, no cage, no wire guard, no lantern, no hood over a bulb.", 1024, 2560, side=False,
     no=NO3.replace("no lanterns, no candles,", "no lanterns, no candles, no globes, no other lamps,"))
obj3("railing", "one strip of ship's deck railing",
     "One long, straight, LEVEL ship's deck RAILING reaching from near the left edge of the picture to near the right "
     "edge: SIX identical steel stanchion posts at exactly even spacing, each standing on a small foot plate on the "
     "straight, level bottom line, joined by a round steel top rail (one straight level line) and one middle rail; "
     "cold blue-grey paint, rust at the joints, wet highlights along the top rail. The railing is about one sixth as "
     "tall as it is long.", 3072, 1024)
obj3("load", "one netted crane load",
     "A crane's cargo LOAD hanging still in the air: a big, sturdy WOODEN cargo crate (warm brown planks, iron corner "
     "brackets) a little wider than it is tall, wrapped in a coarse rope cargo NET whose meshes cover its sides; the "
     "net's corners gather up above the crate into four rope legs that meet at ONE iron lifting RING at the top centre "
     "of the picture. The crate's TOP is one flat, level line under the net, the lightest part (lit and wet). "
     "Symmetric about the vertical through the ring.", 1536, 1536, side=False)

edit3("plate_slick", "plate", "strip of steel deck plating",
      "its whole TOP surface is now covered by a film of rainwater and oil and is very GLOSSY and slippery: a bright, "
      "glassy band along the top of every plate with long mirror-like streaks of reflected warm floodlight and white "
      "highlights, a thin sheen of water running over its top edge and a few drips down its face, the steel under it "
      "darker and wetter; the plates, seams and rivets stay where they are.", 3072, 1024)
edit3("plate_hole", "plate", "strip of steel deck plating",
      "the MIDDLE of the strip (the third plate and half of each neighbour) has been blown clean through by a blast: a "
      "ragged gap all the way through the strip, its torn steel edges bent and curled DOWN into the gap with blackened "
      "scorched rims and a few bent rivets; the plates to the left and right of the gap stay exactly as they are.",
      3072, 1024)
edit3("container_broken", "container", "steel shipping container",
      "it has been wrecked by a blast: the box is crumpled and buckled, its TOP caved in and torn into a jagged, "
      "uneven line (no longer flat), one end crushed lower than the other, the corrugated side dented and split with "
      "black scorch marks; it still stands on the same straight, level bottom line with the same length.", 2048, 1024)

FX3 = (" Painted in the hand-inked ink-and-gouache style of the reference image, rich and crisp, never washed out; only "
       "this effect, centred, on a transparent background; no people, no aircraft, no ship, no buildings, no text.")
job3(l3_base, "flak", "Using the FIRST reference image (the night harbour keyframe, with its dark flak bursts in the sky) "
     "for its style and palette, draw one anti-aircraft FLAK shell bursting in the night sky, playing once over 8 frames: "
     "frame 1 a small bright orange-white flash with a few dark fragments; frames 2 and 3 it blooms into a ragged ball of "
     "DARK sooty grey-brown smoke with a brief hot orange core glowing inside it and short dark streaks flying out; "
     "frames 4 to 6 the core dies away, the dark smoke puff swells and rolls; frames 7 and 8 the puff thins into wisps "
     "and fades out. Mostly dark smoke, the orange only brief and small, no fire on the ground." + FX3,
     [K13], 832, 832, frames=8, ms=80)
job3(l3_base, "wave", "Using the FIRST reference image (the night harbour keyframe, with its green-black sea and white "
     "foam) for its style and palette, draw one big sea WAVE breaking over the side of a ship and sweeping across its "
     "flat deck, seen from the side, playing once over 8 frames. The bottom edge of every frame is the deck: one "
     "straight, level line along the very bottom of the picture (the deck itself is not drawn), and the wave comes "
     "from the LEFT edge: frame 1 a dark green-black hump of sea water with a white crest rising at the LEFT edge; "
     "frames 2 and 3 it rears up tall (most of the picture's height) and its crest curls over to the RIGHT; frames 4 "
     "and 5 it crashes down onto the deck line and a surge of white foam and green water rushes to the RIGHT; frames "
     "6 and 7 a long low sheet of foaming water sweeps along the deck line to the right edge, thinning; frame 8 only a "
     "thin film of foam draining away along the bottom. Wet, glossy, lit by warm floodlight on the foam, the water "
     "deep green-black with teal lights." + FX3.replace("no ship, ", "no ship drawn, no rail, "),
     [K13], 1536, 512, frames=8, ms=90)


def make_l3_refs():
    d = os.path.join(ROOT, "art-src", "l3", "haz", "ref")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "livery.png")
    if not os.path.exists(p):
        im = Image.open(os.path.join(ROOT, "concept", "16-vulture-sheet.png")).convert("RGB")
        im.crop((110, 90, 1320, 640)).save(p)
    p = os.path.join(d, "heroine.png")
    if not os.path.exists(p):
        j = json.load(open(os.path.join(ROOT, "src", "data", "atlas", "hero.json")))
        a = j["anims"]["hero.mount.idle"]
        x, y, w, h = a["frames"][0][:4]
        sh = Image.open(os.path.join(ROOT, "public", "assets", "atlas", a["sheet"] + ".webp")).convert("RGBA")
        f = sh.crop((x, y, x + w, y + h))
        f = f.resize((f.width * 3, f.height * 3), Image.LANCZOS)
        c = Image.new("RGBA", (f.width + 120, f.height + 120), (236, 224, 202, 255))
        c.alpha_composite(f, (60, 60))
        c.convert("RGB").save(p)


def l3_inputs():
    d = os.path.join(ROOT, "art-src", "l3", "haz", "in")
    os.makedirs(d, exist_ok=True)
    for n in ("plane", "plate", "container"):
        src = os.path.join(ROOT, out3(n))
        dst = os.path.join(d, n + ".png")
        if os.path.exists(src) and (not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src)):
            a = np.asarray(Image.open(src).convert("RGBA")).copy()
            a[a[:, :, 3] < 24] = 0
            Image.fromarray(a).save(dst)


K14 = "@concept/14-foundry-keyframe.png"
l4_base, l4_states = [], []


def out4(name, ext="png"):
    return f"art-src/l4/haz/{name}.{ext}"


def job4(lst, name, prompt, refs, w, h, frames=0, ms=90):
    inp = {"prompt": prompt, "image_urls": refs, "image_size": {"width": w, "height": h}, "background": "transparent",
           "output_format": "gif" if frames else "png", "quality": "high"}
    if frames:
        inp.update({"frame_count": frames, "frame_duration_ms": ms, "quality": "medium"})
    lst.append({"name": name, "endpoint": EDIT, "out": out4(name, "gif" if frames else "png"), "input": inp})


STYLE4 = ("The FIRST reference image is the approved keyframe of this side-scrolling game's foundry level: its rich, "
          "crisp finish, its riveted rusty steel, its presses, catwalks and floor plates are the target. The SECOND "
          "image shows finished props of the same game (a crate, an oil drum, sandbags and a stone block): match their "
          "hand-inked rendering exactly. Draw {what} on its own as a game sprite, in exactly that rich hand-inked "
          "ink-and-gouache finish: confident brush-pen ink outlines in deep indigo-brown, opaque gouache with visible "
          "brush texture, crisp shadow shapes, deep rich colour (never pale, never murky, never muddy). It stands in a "
          "great factory hall in the morning: lit by cool blue-teal DAYLIGHT falling from the upper LEFT through a glass "
          "roof, which lays a pale cool lit edge along its top edges, with deep blue-teal shadow faces (never black); "
          "steel is cold blue-grey and gunmetal, worn, with dull brown-orange RUST in streaks and patches; rust is "
          "matte and never glows. It reads as a bold, clear silhouette even when it is tiny. Do not copy any characters, "
          "background or other objects from the references. ")
TAIL4 = ("Only this, centred with a little margin: no floor, no ground line, no cast shadow, no people, no text, no "
         "numbers. Transparent background.")
NO4 = (" Absolutely none of these anywhere: no people, no animals, no birds, no insects, no lanterns, no lamps, no "
       "candles, no fire, no flames, no smoke, no sparks, no glow, no molten metal, no radios, no antennas, no aerials, "
       "no loudspeakers, no dials, no gauges, no flags or pennants, no signs, no stencils, no writing, no letters, no "
       "numbers, no codes, no logos, no insignia, no emblems, no stars, no symbols, no hazard symbols, no skulls, no "
       "lightning-bolt symbols, no rails, no wheels on rails, no wagons.")
SIDE4 = " Strict orthographic side view, a flat elevation with no perspective and no three-quarter angle."


def obj4(name, what, prompt, w, h, side=True, no=None, refs=()):
    job4(l4_base, name, STYLE4.format(what=what) + prompt + (SIDE4 if side else "") + (NO4 if no is None else no) +
         " " + TAIL4, [K14, PROPS, *refs], w, h)


def edit4(name, src, thing, how, w, h, no=None):
    job4(l4_states, name, KEEP.format(thing=thing, how=how).replace(", no fire, no smoke, no water.", ".") +
         (NO4 if no is None else no), ["@art-src/l4/haz/in/" + src + ".png"], w, h)


HOT_NO = NO4.replace(" no fire, no flames, no smoke, no sparks, no glow, no molten metal,", " no fire, no flames, no smoke,")
WET_NO = NO4.replace(" no fire, no flames, no smoke, no sparks, no glow, no molten metal,", " no fire, no flames,")
FX_NO = (" Absolutely none of these anywhere: no people, no animals, no buildings, no machines, no floor drawn, no text, "
         "no numbers, no symbols, no stars, no star-shaped bursts, no fireworks, no lightning.")
FX4 = (" Painted in the hand-inked ink-and-gouache style of the reference image, rich and crisp, never washed out; only "
       "this effect, centred, on a transparent background.")
SCRAP = ("mixed scrap metal: bent girders and I-beams, rusty pipes and elbows, crushed sheet-metal panels, big gear "
         "wheels, coil springs, chains, buckets, barrel hoops, cogs and plates, all heaped together; nothing in the "
         "pile is a recognisable vehicle, car, tank, aircraft, helmet or weapon, and nothing carries any marking")
HEAP = ("One SCRAP HEAP seen from the side: a big pile of " + SCRAP + ". The heap stands on one straight, LEVEL bottom "
        "line. Its TOP is one clear, continuous, walkable surface (flattened plates and girders lying along it, so a "
        "person can walk up and over it) that is the lightest part (a pale cool lit edge): {shape} Cold blue-grey "
        "steel and gunmetal with dull rust, a few pale plates catching the daylight.")
obj4("heap_a", "one scrap heap", HEAP.format(
    shape="it rises from the left end in a smooth, gentle slope (about thirty degrees) to a broad FLAT top in the "
          "middle (a quarter of its length) and falls in a matching gentle slope to the right end. The heap is "
          "four times as long as it is tall."), 3072, 1024)
obj4("heap_b", "one scrap heap", HEAP.format(
    shape="it is a long RAMP: from the left end it rises in one smooth, gentle, straight slope (about twenty-five "
          "degrees) to its highest point near the RIGHT end, where it drops in a short steep face of jammed girders "
          "and plates. The heap is three times as long as it is tall."), 3072, 1024)
obj4("heap_c", "one big scrap heap", HEAP.format(
    shape="it climbs in TWO steps: from the left end a gentle slope up to a low flat shelf (half its height, a "
          "quarter of its length), then a second gentle slope up to a flat summit (a fifth of its length) a little "
          "right of the middle, then a long gentle slope down to the right end. The heap is two and a half times as "
          "long as it is tall."), 3072, 1280)
obj4("steel", "three loose steel pieces",
     "Three separate objects side by side in a row with wide empty gaps between them, all COLD bare steel (dull "
     "blue-grey, gunmetal, a little rust; no warm light, nothing hot): (1) at the LEFT a loose scrap STEEL PLATE: a long, "
     "thin, flat riveted plate lying flat, about ten times as long as it is thick, slightly battered, a row of rivets "
     "and a bent corner; its TOP one straight level line, the lightest part; (2) in the middle a rolled steel SLAB: a "
     "plain flat bar of steel, about seven times as long as it is thick, crisp square ends, mill-scale marks; (3) at "
     "the RIGHT a cast steel INGOT: a plain chunky block with slightly tapered sides and a flat top, a little more "
     "than twice as long as it is tall.", 3072, 1024)
obj4("magnet", "a crane magnet and a big throw lever",
     "Three separate objects side by side in a row with wide empty gaps between them: (1) at the LEFT a crane's "
     "LIFTING MAGNET: a big flat round steel disc seen exactly edge-on as a wide, shallow, rounded drum (about four "
     "times as wide as it is tall), a slightly domed riveted top with a thick cable gland, cooling ribs round its rim, "
     "its flat bottom face one straight line, and on top a heavy steel shackle with three short chain links rising to "
     "one big iron ring at the top centre; cold blue-grey steel with rust; (2) a big floor LEVER STAND without its "
     "handle: a squat riveted steel pedestal box on a base plate, with a heavy round pivot boss near its top, a "
     "curved notched quadrant plate over the boss (a half circle), about as tall as it is wide; (3) at the RIGHT the "
     "LEVER HANDLE alone, lying straight UP and DOWN (vertical): a long thick steel bar with a round hole at its "
     "bottom end (where it sits on the pivot) and a big round ball KNOB painted dull red at its top end.", 3072, 1280)
obj4("compactor", "a scrap compactor laid on its side",
     "Two separate objects side by side in a row with a wide empty gap between them. (1) At the LEFT the fixed FRAME "
     "of a big scrap COMPACTOR, a hydraulic press laid on its side, seen from the side: a heavy riveted steel C-shaped "
     "frame OPEN to the RIGHT: a tall thick back wall at the left holding a big horizontal hydraulic cylinder, a heavy "
     "top beam and a heavy bottom bed beam reaching out to the right, leaving a big EMPTY square opening between them "
     "(a little wider than it is tall) that is open on the right; plain yellow-and-black diagonal hazard stripes along "
     "the front edges of the top beam and the bed; cold blue-grey steel, rust. (2) At the RIGHT the press's moving "
     "JAW alone: a thick, tall, flat steel ram plate standing upright, as tall as the frame's opening, its RIGHT face "
     "one flat vertical crushing face with heavy teeth ridges, a stout piston rod sticking out of its LEFT side.",
     3072, 1280)
obj4("cage", "a hanging scrap cage",
     "A hanging CAGE made from scrap: an upright box a little taller than it is wide, built of welded square steel "
     "bars and riveted flat strips, a flat steel floor plate and a flat steel roof, a heavy barred DOOR filling its "
     "RIGHT half with a big hinge on its right edge and a plain hasp, SHUT; on the roof a lifting shackle with one "
     "big iron RING at the top centre (it hangs from a crane). Empty inside. Cold blue-grey steel and rust.",
     1536, 1536, side=False)
obj4("kennel", "a low roller door",
     "A low steel ROLLER DOOR set in a squat riveted steel doorway, seen from the front: a heavy steel frame with two "
     "short side posts and a big round roll HOUSING across the top, the door below it a corrugated roller SHUTTER of "
     "horizontal steel slats, SHUT down to the bottom line, a plain grab handle on its bottom slat; plain "
     "yellow-and-black diagonal hazard stripes on the two side posts. The doorway is about one and a half times as "
     "wide as it is tall. Cold blue-grey steel, rust.", 1536, 1024, side=False)
CAP4 = ("It is one long, perfectly straight, LEVEL strip, about twelve times as long as it is thick, reaching from "
        "near the left edge of the picture to near the right edge, its TOP one straight, level line that is the "
        "LIGHTEST part of it (a pale cool lit edge where a person walks), its bottom one straight level line; ")
obj4("floor", "one strip of steel factory floor",
     CAP4 + "it is the thick edge of a riveted STEEL FLOOR seen from the side: FIVE identical heavy floor plates laid "
     "end to end with a straight seam between each, each plate about two and a half times as long as the strip is "
     "thick, a chequered tread along the lit top edge, two rows of big round rivet heads on each plate's face, a "
     "deep riveted girder under it; cold blue-grey worn steel with dull rust along the seams; each END of the strip "
     "squared off with a bolted angle-iron edge.", 3072, 1024)
obj4("belt", "one conveyor belt run",
     CAP4.replace("twelve", "sixteen") + "it is a factory CONVEYOR seen from the side: a thick dark rubber BELT running "
     "along the top over a long row of identical round steel ROLLERS at exactly even spacing (about eight of them, "
     "their round ends showing), held in a riveted steel side frame with short stout legs at even spacing; small "
     "raised cleats across the belt at even spacing; each END of the run a big round end drum. Cold blue-grey steel, "
     "black rubber, rust.", 3072, 1024)
obj4("press", "a big hydraulic press in two parts",
     "Two separate objects side by side with a wide empty gap between them. (1) At the LEFT the FRAME of a big "
     "factory forging PRESS, seen from the side, about one and three-quarters times as tall as it is wide: two thick "
     "upright riveted steel COLUMNS standing on a heavy base plate, joined at the TOP by a massive riveted crown "
     "block that holds a big hydraulic cylinder pointing down, with a thick round piston ROD coming down out of the "
     "crown a short way; the whole space between the columns under the crown is EMPTY and open (the throat), right "
     "down to the base plate; pipes run up one column. (2) At the RIGHT the press HEAD alone: the heavy moving ram, a "
     "wide thick rectangular steel block as wide as the space between the columns, about a third as tall as it is "
     "wide, its front face banded with plain yellow-and-black diagonal hazard stripes, its BOTTOM face one flat level "
     "line, its TOP one flat level line with a round socket in the middle where the piston rod meets it. Cold "
     "blue-grey steel, gunmetal and rust, like the presses in the keyframe.", 3072, 2048)
obj4("bits", "five small factory fittings",
     "Five separate objects side by side in a row with wide empty gaps between them: (1) at the LEFT a VALVE BODY: a "
     "short thick pipe stub rising from a round floor flange, a round valve bonnet on top with a short spindle "
     "sticking out toward the viewer (no wheel on it); (2) a big valve HANDWHEEL alone seen exactly face-on: a round "
     "iron wheel rim with FOUR straight spokes to a round hub, painted dull red, worn; (3) an overhead SPRAY NOZZLE: "
     "a pipe coming straight DOWN from the top of the picture to a wide, flat, round shower-head spray rose with a "
     "ring of small holes on its flat underside; (4) a floor steam VENT: a low, flat, wide steel grating box seen from "
     "the side, a heavy grille of thick slats on top, about four times as wide as it is tall; (5) at the RIGHT a "
     "heavy RIVET round: a fat short steel rivet slug with a domed head, about one and a half times as long as it is "
     "wide, lying pointing to the RIGHT.", 3072, 1024)
obj4("catwalk", "one strip of hanging catwalk",
     "One long, straight, LEVEL hanging factory CATWALK seen from the side, reaching from near the left edge of the "
     "picture to near the right edge: a walkway of steel grating on a riveted edge channel (its TOP one straight "
     "level line, the walking surface, lit), a yellow-painted steel HANDRAIL along it at about two thirds of a "
     "person's height with a mid rail and evenly spaced posts, and evenly spaced thin steel HANGER RODS rising "
     "straight up from the walkway's edge right OUT OF THE TOP of the picture (it hangs from the roof); each END of "
     "the walkway squared off with an end post. The walkway's edge channel is about one tenth as tall as the rail is "
     "high.", 3072, 1280)
obj4("stair_lift", "a steel stair and a goods lift platform",
     "Two separate objects side by side with a wide empty gap between them. (1) At the LEFT a straight steel STAIR "
     "seen from the side, rising from the bottom LEFT to the top RIGHT at forty-five degrees, as tall as it is long: "
     "riveted steel stringers, open grating treads, a yellow-painted handrail along its upper side, a small flat "
     "landing at the top. (2) At the RIGHT a goods LIFT platform seen from the side: a thick flat riveted steel "
     "platform deck (its TOP one straight level line), about eight times as long as it is thick, with a low folding "
     "safety GATE of criss-cross steel lattice at each end (about a third of a person's height), plain yellow-and-black "
     "hazard stripes along its front edge, no cables, no shaft, no roof.", 3072, 1280)
obj4("press_head", "the moving head of a big forging press",
     "The heavy moving RAM HEAD of a big factory forging press, alone, seen from the side: one massive riveted steel "
     "block about one and a half times as wide as it is tall, built of thick plates with heavy rivets; its TOP one "
     "flat, level line (people stand on it), with a short round collar socket in the middle of the top where the "
     "piston rod enters (only a short collar, no rod); a broad band of plain yellow-and-black diagonal hazard stripes "
     "across its lower front; its BOTTOM face one flat level line (a hardened die plate); a short guide lug at each "
     "end. Cold blue-grey steel and gunmetal with rust, like the press heads in the keyframe.", 2048, 1536)
obj4("ladle", "one foundry ladle",
     "A big foundry casting LADLE seen from the side: an OPEN-TOPPED steel BUCKET, a little wider than it is tall, its "
     "sides tapering slightly toward a rounded flat bottom, built of heavy riveted plates with thick reinforcing "
     "bands; a short open POURING LIP on the RIGHT end of its rim (a shallow open channel, not a spout); a thick round "
     "TRUNNION pin sticking out from the middle of its side, near the top, where a crane's hanger holds it; the rim "
     "seen a little from above so the top of the MOLTEN STEEL inside shows as a glowing white-yellow and orange "
     "surface. The bucket itself is dark rusty steel, its rim lit orange by the metal. It is NOT a bell, NOT a kettle: "
     "no spout, no handle, no lid, no bail.", 2048, 2048, side=False, no=HOT_NO)
obj4("puddles", "a hot metal pool and the same pool cooled",
     "Two separate objects side by side with a wide empty gap between them, each a flat POOL of spilled metal lying "
     "on an invisible level floor, seen from the side at a very low angle so each is a long, thin, flat sheet "
     "(about eight times as long as it is thick) with soft lumpy rounded ends, its bottom one straight level line: "
     "(1) at the LEFT the pool still MOLTEN: glowing white-yellow in its middle, orange toward its edges, a thin dark "
     "crust curling at its rim; (2) at the RIGHT the SAME pool, the same shape, now cooled solid: dull blue-grey "
     "metal with a rough crust, no glow at all.", 3072, 1024, no=HOT_NO)
obj4("channel", "one molten metal channel in a floor",
     CAP4 + "it is a shallow open CHANNEL set in a steel-and-firebrick floor, seen from the side: a thick riveted "
     "steel edge and a course of dark firebricks, and along its top a long shallow trough of MOLTEN STEEL, its "
     "surface level with the top line, glowing white-yellow along its middle and orange toward the edges, with a "
     "faint orange glow on the bricks just under it; each END of the strip squared off with a steel end plate.",
     3072, 1024, no=HOT_NO)
obj4("rack", "a floor rack with three steel slabs",
     "A sturdy steel floor RACK seen from the side, a little wider than it is tall: two riveted upright posts on "
     "a base frame with three pairs of short arms sticking out level, and on the arms THREE identical flat rolled "
     "steel SLABS lying one above the other with a gap between each (each slab a plain flat bar about seven times as "
     "long as it is thick, reaching a little past the rack on both sides). Cold blue-grey steel, no glow.", 2048, 1536)
obj4("wall", "a brick wall and four loose bricks",
     "Two separate things side by side with a wide empty gap between them. (1) At the LEFT a free-standing section "
     "of factory BRICK WALL seen from the side: a tall narrow pier of dark red-brown bricks in neat courses, about "
     "two and two-thirds times as tall as it is wide, a riveted steel cap plate on top and a steel sill at its foot, "
     "soot and a little green damp; (2) at the RIGHT FOUR loose broken BRICK chunks in a row with gaps between "
     "them, each a different broken shape (a whole brick, a half brick, a corner, a chip).", 2048, 2048, side=False)
obj4("doors", "a pair of tall hall doors",
     "A pair of tall FACTORY HALL DOORS shut, as one piece, seen exactly from the front: two tall heavy riveted steel "
     "door leaves meeting in the middle, together two and a half times as tall as they are wide, each leaf with "
     "heavy horizontal steel bands and diagonal braces, big hinges on the outer edges, a heavy steel drop BAR "
     "across both leaves at the middle height held in two brackets, a steel sill at the bottom and a steel lintel "
     "across the top. Cold blue-grey steel, rust streaks.", 1024, 2560, side=False)
job4(l4_base, "press_slam", "Using the FIRST reference image (the foundry keyframe) for its style and palette, draw "
     "the effect of a giant press head SLAMMING onto a steel floor, seen from the side, playing once over 8 frames. "
     "The bottom edge of every frame is the floor (one straight level line; the floor is not drawn) and the slam "
     "lands in the middle of it: frame 1 a flat bright flash line and a puff of grey dust squirting out low to the "
     "left and right along the floor; frames 2 and 3 two rolling rings of pale grey dust race out left and right "
     "along the floor, and a SPRAY of orange sparks is flung out sideways and FALLS in arcs to the floor; frames 4 "
     "to 6 the dust rolls further out and rises a little, the sparks fall and die; frames 7 and 8 the dust thins and "
     "fades. The dust stays low (under a fifth of the picture's height); sparks always fall, never burst in the air." +
     FX4 + FX_NO, [K14], 1536, 512, frames=8, ms=70)
job4(l4_base, "quench", "Using the FIRST reference image (the foundry keyframe) for its style and palette, draw a "
     "QUENCH spray playing over 8 frames: clear WATER pours down from the top middle of the picture in a wide "
     "sheeting curtain (a fan of falling water, about two fifths of the picture's width) and where it lands at the "
     "bottom it bursts into a big billowing cloud of white STEAM that swells up and out: frame 1 the water just "
     "starting to fall from the top; frames 2 and 3 the sheet reaches the bottom and the first steam bursts out "
     "there; frames 4 to 6 a full sheet of water and a big white steam cloud rolling up around its foot, droplets "
     "splashing; frames 7 and 8 the water still falling and the steam billowing. Cool clear water with pale blue-white "
     "lights; the steam soft white with cool grey shadows." + FX4 + FX_NO, [K14], 832, 832, frames=8, ms=80)
job4(l4_base, "steam", "Using the FIRST reference image (the foundry keyframe, with its white steam) for its style and "
     "palette, draw a strong column of white STEAM blasting straight UP from the bottom middle of the picture, a "
     "LOOPING cycle of 8 frames: a straight upright column about a quarter of the picture's width, rising the whole "
     "height of the picture, its billows rolling upward a little further in each frame so the cycle repeats "
     "seamlessly, a narrow bright jet at the bottom where it leaves a vent, widening a little as it rises, with soft "
     "cool grey shadows on its right side. Soft white steam only." + FX4 + FX_NO, [K14], 512, 1536, frames=8, ms=70)
job4(l4_base, "steam_ends", "Using the FIRST reference image (the foundry keyframe, with its white steam) for its "
     "style and palette, draw a column of white STEAM from a vent at the bottom middle of the picture over 8 frames: "
     "frames 1 to 4 it STARTS: a hiss of a small puff at the bottom, then a jet shooting up, then a column halfway "
     "up, then a full upright column the whole height of the picture (about a quarter of the picture's width); "
     "frames 5 to 8 it STOPS: the jet at the bottom cuts off, the column detaches from the bottom and rises, thins "
     "and fades away at the top. Soft white steam only." + FX4 + FX_NO, [K14], 512, 1536, frames=8, ms=80)
job4(l4_base, "pour", "Using the FIRST reference image (the foundry keyframe, with its pour of molten steel) for its "
     "style and palette, draw a STREAM of molten steel falling straight DOWN from the top middle of the picture to "
     "the bottom, over 8 looping frames: a smooth, thick, vertical glowing stream (about a sixth of the picture's "
     "width), white-yellow at its core and orange at its edges, rippling as it falls, landing at the bottom in a "
     "splash of molten metal that spreads a little sideways along the bottom line, with a SPRAY of orange sparks "
     "flung out sideways and FALLING in arcs. Sparks always fall, never burst in the air." + FX4 + FX_NO,
     [K14], 512, 1536, frames=8, ms=70)
job4(l4_base, "steam_burst", "Using the FIRST reference image (the foundry keyframe, with its white steam) for its "
     "style and palette, draw a sudden BURST of white steam blasting out sideways and down along the floor, played "
     "once over 8 frames, as from two big pistons kicking off the floor: the bottom of every frame is the floor (a "
     "straight level line, not drawn); frame 1 two hard jets of steam shoot out low to the left and right; frames 2 "
     "to 4 they billow into two big rolling white clouds along the floor and up a little; frames 5 to 8 the clouds "
     "drift, thin and fade. Soft white steam with cool grey shadows only." + FX4 + FX_NO, [K14], 1536, 512, frames=8,
     ms=70)
job4(l4_base, "pound", "Using the FIRST reference image (the foundry keyframe) for its style and palette, draw the "
     "SHOCK of a huge machine stamping down on a steel floor, seen from the side, played once over 8 frames: the "
     "bottom of every frame is the floor (a straight level line, not drawn) and the stamp lands in the middle: frame "
     "1 a pale flash flattened along the floor; frames 2 to 5 a low wave of pale grey-brown dust, grit and small "
     "bits of debris races out left and right along the floor as a ring seen side-on, reaching the picture's edges, "
     "with chips of rust and small stones kicked up and falling back; frames 6 to 8 the dust settles and fades. "
     "It stays low (under a third of the picture's height)." + FX4 + FX_NO, [K14], 1536, 512, frames=8, ms=70)
job4(l4_base, "rivet_hit", "Using the FIRST reference image (the foundry keyframe) for its style and palette, draw a "
     "hot RIVET round hitting something and breaking up, played once over 8 frames, seen from the side, the impact at "
     "the middle of the picture's RIGHT half: frame 1 a small orange-white flash; frames 2 to 4 a SPRAY of orange "
     "sparks thrown back to the LEFT that arc down and FALL, a puff of dark grey smoke; frames 5 to 8 the sparks fall "
     "out of the picture and the puff thins away. Sparks always fall, never burst in a star." + FX4 + FX_NO,
     [K14], 832, 832, frames=8, ms=60)
edit4("steel_hot", "steel", "row of three steel pieces",
      "the middle SLAB and the right INGOT are now RED-HOT, fresh from the furnace: each glows white-yellow in its "
      "core and middle, orange toward its edges and ends, with a soft orange glow halo round it, dark scale flakes "
      "on its surface; the left plate stays exactly as it is, cold.", 3072, 1024, no=HOT_NO)
edit4("cage_open", "cage", "hanging scrap cage",
      "its barred DOOR (the right half of the front) now hangs wide OPEN: swung out on its hinge so it sticks out "
      "to the RIGHT beyond the cage, showing the empty cage inside; the hasp hangs loose.", 1536, 1536)
edit4("kennel_open", "kennel", "low roller door",
      "the roller SHUTTER is now rolled UP into the housing at the top, leaving the doorway fully OPEN: a dark empty "
      "opening under the housing with a little cool light on its floor edge; the frame, posts and stripes stay.",
      1536, 1024)
edit4("floor_cracked", "floor", "strip of steel floor",
      "the MIDDLE floor plate (the third) is now marked and CRACKED: a plain yellow-and-black diagonal hazard-stripe "
      "border painted round its face, deep jagged cracks running across it from the top edge, its rivets sprung; "
      "the plates to its left and right stay exactly as they are.", 3072, 1024)
edit4("floor_hole", "floor", "strip of steel floor",
      "the MIDDLE floor plate (the third) is now GONE: smashed through, leaving a ragged gap all the way through the "
      "strip, the torn edges of the plates either side bent DOWN into it; the plates to its left and right stay "
      "exactly as they are.", 3072, 1024)
edit4("wall_cracked", "wall", "brick wall section and four loose bricks",
      "the brick WALL is now badly CRACKED and caving: big zigzag cracks run through its courses, several bricks "
      "knocked half out and a few missing, its cap plate bent; the four loose bricks at the right stay exactly as "
      "they are.", 2048, 2048)
edit4("doors_b1", "doors", "pair of hall doors",
      "the doors have been PUNCHED once from the far side: both leaves are bent and dented TOWARD the viewer around "
      "the middle, the drop bar bent, a few rivets popped; they are still shut and the outline stays nearly the same.",
      1024, 2560)
edit4("doors_b2", "doors", "pair of hall doors",
      "the doors have been PUNCHED hard twice from the far side: both leaves are badly buckled and bulging TOWARD the "
      "viewer around the middle, the drop bar bent into a V and half torn from one bracket, the seam between the "
      "leaves split open a little, many rivets popped; they are still standing.", 1024, 2560)
edit4("doors_open", "doors", "pair of hall doors",
      "the doors have BURST OPEN: the drop bar is snapped and gone, the two leaves are torn and bent OUTWARD and "
      "apart, each folded back against its hinge side, leaving a wide dark open doorway between them under the "
      "lintel; the sill and lintel stay.", 1024, 2560)
edit4("rack_empty", "rack", "steel floor rack",
      "the three long horizontal steel SLABS lying across it are GONE: the rack stands EMPTY, its two upright posts, "
      "its base frame and its three pairs of short bracket arms all showing in full where the slabs lay, the empty "
      "space between the posts open.", 2048, 1536)


def l4_inputs():
    d = os.path.join(ROOT, "art-src", "l4", "haz", "in")
    os.makedirs(d, exist_ok=True)
    for n in ("steel", "cage", "kennel", "floor", "wall", "doors", "rack"):
        src = os.path.join(ROOT, out4(n))
        dst = os.path.join(d, n + ".png")
        if os.path.exists(src) and (not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src)):
            a = np.asarray(Image.open(src).convert("RGBA")).copy()
            a[a[:, :, 3] < 24] = 0
            Image.fromarray(a).save(dst)


if __name__ == "__main__":
    import sys
    level = int(sys.argv[sys.argv.index("--level") + 1]) if "--level" in sys.argv else 1
    os.makedirs(os.path.join(ROOT, "tools", "specs"), exist_ok=True)
    if level == 4:
        l4_inputs()
        for fn, items in (("l4_haz_base", l4_base), ("l4_haz_states", l4_states)):
            json.dump(items, open(os.path.join(ROOT, "tools", "specs", fn + ".json"), "w"), indent=1)
            print(fn, len(items), "jobs")
        sys.exit(0)
    if level == 3:
        make_l3_refs()
        l3_inputs()
        for fn, items in (("l3_haz_base", l3_base), ("l3_haz_states", l3_states)):
            json.dump(items, open(os.path.join(ROOT, "tools", "specs", fn + ".json"), "w"), indent=1)
            print(fn, len(items), "jobs")
        sys.exit(0)
    if level == 2:
        make_l2_refs()
        l2_inputs()
        for fn, items in (("l2_haz_base", l2_base), ("l2_haz_states", l2_states)):
            json.dump(items, open(os.path.join(ROOT, "tools", "specs", fn + ".json"), "w"), indent=1)
            print(fn, len(items), "jobs")
        sys.exit(0)
    make_refs()
    make_hint_refs()
    make_extra_refs()
    make_duck_ref()
    clean_inputs()
    for fn, items in (("haz_base", base), ("haz_states", states), ("haz_extra", extra)):
        json.dump(items, open(os.path.join(ROOT, "tools", "specs", fn + ".json"), "w"), indent=1)
        print(fn, len(items), "jobs")
