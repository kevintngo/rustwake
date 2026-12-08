#!/usr/bin/env python3
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDIT = "openai/gpt-image-2.6/sunburst/edit"
K01 = "@concept/01-keyframe.png"
K07 = "@concept/07-forest-v2-keyframe.png"
K08 = "@concept/08-ruins-v2-keyframe.png"
K10 = "@concept/10-shore-v2-keyframe.png"
K11 = "@concept/11-river-run-keyframe.png"
V2 = "@art-src/bg/v2/"

VERSION = {"mid_bridge": 2,
           "ground_grass": 2,
           "near_river": 2,
           "mid_river": 2}


def out(name):
    v = VERSION.get(name, 1)
    return f"art-src/bg/v2/{name}{'' if v == 1 else f'_v{v}'}.png"


BG_TAIL = ("Hand-painted gouache background art for a side-scrolling game, matching the reference keyframe exactly in "
           "technique, brushwork, palette and golden-hour light (sun low on the right): coral, gold and peach light, "
           "sea-teal and indigo shadows, oxide red and rust. Strict side view with a level horizon, no perspective "
           "convergence toward a vanishing point in the middle. No characters, no vehicles in motion, no animals, no birds, "
           "no text, no numbers, no flags, no lanterns, no antennas.")

REFS = {"A": [K07, K01], "B": [K07, K01], "C": [K08, K07], "D": [K01, K07]}
REF_TEXT = {
    "A": "The FIRST reference image is the approved keyframe of this level: an ancient forest in rich late-afternoon "
         "light. The SECOND is the game's first keyframe, in the same technique.",
    "B": "The FIRST reference image is the approved keyframe of this level: an ancient forest in rich late-afternoon "
         "light, with a waterfall in the distance. The SECOND is the game's first keyframe, in the same technique.",
    "C": "The FIRST reference image is the approved keyframe of this part of the level: the inside of a ruined, "
         "overgrown stone fort tower in rich evening light. The SECOND is the forest keyframe of the same game, in the "
         "same technique.",
    "D": "The FIRST reference image is the game's approved keyframe, for its golden-hour light, sky and technique. The "
         "SECOND is the forest keyframe of the same game, in the same technique.",
}
ZONE_TEXT = {
    "A": "This piece belongs to the FOREST: deep emerald and teal-green shade, warm red-brown bark, moss in rich "
         "greens, glowing amber-gold light, and a lilac, rose and peach evening sky.",
    "B": "This piece belongs to the RIVER GORGE: blue-green and jade river water, wet slate-grey and warm grey rocks "
         "that glisten, teal and emerald forest, golden light in the spray, and a lilac, rose and peach evening sky.",
    "C": "This piece belongs to the OLD FORT RUINS: warm grey-gold weathered masonry, deep green ivy and moss, "
         "violet-grey and teal shadows, golden shafts of light, and a rose, violet and peach evening sky.",
    "D": "This piece belongs to the HILLSIDE CAMP at golden hour: honey-gold grass and warm apricot light, olive and "
         "khaki canvas, weathered timber, deep violet-blue and teal shadows, and a dramatic amber, rose and violet sky.",
}
STYLE = ("{ref} Match their painting technique and their RICHNESS exactly: hand-painted gouache with visible confident "
         "brushwork, full saturated colour, a wide value range with deep cool shadows and glowing warm light, and lots "
         "of lovingly painted detail that rewards looking. Not pale, not washed out, no milky fog. {zone} Do NOT copy "
         "either image's composition, characters, platforms or foreground: paint only the one parallax layer described "
         "here, as a separate piece of background art. ")
TAIL_EXTRA = {
    "A": " In this forest, oxide red and rust appear only as small accents (rust on old metal).",
    "B": " In this river gorge, oxide red and rust appear only as small accents.",
    "C": " In these ruins, oxide red and rust appear only as small accents.",
    "D": " In this camp, oxide red and rust appear only as small accents (rust on old metal).",
}
NO = (" Absolutely none of these anywhere: no people, no soldiers, no characters, no animals of any kind, no birds, no "
      "insects, no butterflies, no moths, no bees, no frogs, no fish, no snakes, no lily pads, no flowers, no "
      "sunflowers, no campfire, no fire, no smoke, no embers, no lanterns, no lamps, no light bulbs, no bells, no wind "
      "chimes, no radios, no telephones, no antennas, no wires, no trains, no rails, no rockets, no lighthouse, no "
      "tower blocks, no volcano, no hot-air balloons, no flags, no pennants, no insignia, no emblems, no signs, no "
      "text, no letters, no numbers, no symbols.")
NOWALK = (" Nothing in it looks like somewhere to stand: no platforms, no plank walkways, no rope bridges, no ladders, "
          "no shelves, no flat ledges, no bracket-fungus shelves.")
CUTOUT = (" It is a clean cut-out on a fully transparent background: it stands on a perfectly straight, level base line "
          "along the bottom edge of the picture, where it is cut off cleanly; around it is only empty transparent space: no "
          "sky, no clouds, no ground plane, no mist outside its silhouette, no cast shadow, no loose floating bits, "
          "nothing else.")
TILE = (" Its left and right ends are cut off by the picture's side edges at about the same height, so the strip can be "
        "repeated side by side; nothing large or eye-catching sits at either end.")
LANE = (" IMPORTANT for the game: {pct} of this picture stands directly behind the running characters. Paint "
        "that lower part in cool shade: deeper teal-green, blue-green, violet-grey and dark indigo-brown, a little "
        "softer and lower in detail and contrast than the rest, with no bright highlights, no sunlit spots, and no "
        "mustard yellow, no orange, no coral or red and no blue-grey steel colours there. Shade, not fog: no mist, no "
        "haze, no pale or milky wash. The strongest warm light, the brightest colours and the finest detail are kept "
        "higher up in the picture.")
FAR = (" It is far away: a little bluer, hazier and lower in contrast than the near scenery and simpler in detail, but "
       "still rich in colour, not pale or washed out, with warm evening light catching its upper edges.")
NEAR = (" It stands just behind the play lane, in shade: painted in deep cool colours (dark teal-green, moss green, "
        "violet-grey, dark brown), a step darker, softer and lower in contrast than the brightly lit path in front of "
        "it, with only a thin warm rim of light on its upper edges; no bright highlights, no yellow, orange, coral or "
        "blue-grey. Its top edge is irregular and soft, never a flat surface or a ledge.")
FG = (" It is very close to the camera and in deep shadow: dark indigo-brown and deep green, almost a silhouette but "
      "still painted with its form, with only a thin warm golden rim light along its upper edges, in simple bold "
      "shapes (it will be blurred).")
LOW = (" The shape is low and wide: everything stays in the bottom part of the picture, nothing rises up tall, and it "
       "ends inside the picture with a little empty margin on the left and right.")
GROUND = (" The texture is even from the left edge to the right edge, with no single large objects, no bright column of "
          "reflection and nothing that points left or right, so the strip can be repeated side by side. Nothing stands "
          "on it: no plants standing up, no crates, no posts, no logs, no people.")

REFS.update({"E": [K10, K07], "R": [K11, K07], "PA": [K07, K01], "PC": [K08, K07]})
THIRD = (" The THIRD reference image is a finished piece of this game's background kit: match how it is painted and "
         "cut out as a separate layer, but not its subject or its colours.")
REF_TEXT.update({
    "E": "The FIRST reference image is the approved keyframe of this part of the level: a shipbreakers' shore at "
         "sunset, with the ribbed skeleton of a beached hull, scaffolding and chains, a deep teal sea and cranes on the "
         "horizon. The SECOND is the forest keyframe of the same game, in the same technique.",
    "R": "The FIRST reference image is the approved keyframe of this part of the level: a river run through the "
         "jungle at golden hour, with a broken ivy-covered stone bridge, thatched stilt huts, reed beds, a half-sunk "
         "river steamer and a waterfall on the far bank. The SECOND is the forest keyframe of the same game, in the "
         "same technique.",
    "PA": "The FIRST reference image is the approved keyframe of this level: an ancient forest in rich late-afternoon "
          "light, with colossal mossy tree trunks. The SECOND is the game's first keyframe, in the same technique.",
    "PC": "The FIRST reference image is the approved keyframe of this part of the level: the inside of a ruined, "
          "overgrown stone fort tower in rich evening light, which the player climbs. The SECOND is the forest "
          "keyframe of the same game, in the same technique.",
})
ZONE_TEXT.update({
    "E": "This piece belongs to the SHIPBREAKERS' SHORE at sunset, and its colours are a BALANCE, not all red: a big "
         "coral, rose and magenta sky over a DEEP TEAL sea; land, wrecks and steel in dark violet, plum and blue-black, "
         "with warm rust-orange only on the edges the low sun rakes across. The shadows are deep violet, plum, teal "
         "and blue-black.",
    "R": "This piece belongs to the RIVER RUN: emerald and deep teal river water, lush jungle greens, weathered "
         "grey stone, silver-brown timber and golden thatch, rust on old iron, warm golden light from the low sun on "
         "the right and cool teal-green shade.",
    "PA": "This piece belongs to the FOREST: deep emerald and teal-green shade, warm red-brown bark, moss in rich "
          "greens, a little amber-gold light.",
    "PC": "This piece belongs to the OLD FORT RUINS: cool grey-violet weathered masonry, deep green ivy and moss, "
          "violet-grey and teal shadows, a little warm light at the very top.",
})
TAIL_EXTRA.update({
    "E": " On this shore, rust and oxide red appear only on the sunlit edges of old steel; the shadows are deep violet, "
         "plum, teal and blue-black. No ship names, no hull numbers, no markings, no lighthouse, no tower blocks, no "
         "people.",
    "R": " On this river, oxide red and rust appear only as accents on old iron.",
    "PA": " In this forest, oxide red and rust appear only as small accents.",
    "PC": " In these ruins, oxide red and rust appear only as small accents.",
})
PLAY = (" IMPORTANT for the game: this picture stands directly behind the platforms and the running and jumping "
        "characters, at every height, so ALL of it is quiet: soft even light in cool shade, a step darker, cooler "
        "and lower in contrast than the characters and platforms that will be drawn in front of it, with no bright "
        "highlights, no sunlit spots, and no mustard yellow, no orange, no coral or red and no blue-grey steel "
        "colours. Shade, not fog: no mist, no haze, no pale or milky wash. Still richly painted, with full detail "
        "and texture, just calm in value.")

specs = {"A": [], "B": [], "C": [], "D": [], "E": []}


def P(zone, name, prompt, w, h, transparent=True, lane=None, near=False, walk=True, cut=True, tile=False, refs=None,
      style=None, third=None, play=False):
    st = style or zone
    ref = REF_TEXT[st] + (THIRD if third else "")
    if refs is None:
        refs = REFS[st] + ([V2 + third] if third else [])
    text = STYLE.format(ref=ref, zone=ZONE_TEXT[st]) + prompt
    if play:
        text += PLAY
    if near:
        text += NEAR
    if lane:
        text += LANE.format(pct="all" if lane == "whole" else "the bottom " + lane)
    if not walk:
        text += NOWALK
    if transparent and cut:
        text += CUTOUT
    if tile:
        text += TILE
    text += NO + " " + BG_TAIL + TAIL_EXTRA[st]
    inp = {"prompt": text, "image_urls": refs, "image_size": {"width": w, "height": h},
           "output_format": "png", "quality": "high"}
    if transparent:
        inp["background"] = "transparent"
    specs[zone].append({"name": name, "endpoint": EDIT, "out": out(name), "input": inp})


P("A", "sky_day", "Paint only the empty SKY as a tall square backdrop, like the sky seen between the trees at the upper "
  "right of the first reference image. The colour runs in level horizontal bands, even from the left edge to the right "
  "edge: at the very bottom a warm glowing gold and peach haze above an unseen horizon, then apricot and rose-pink, "
  "then warm lilac and mauve, and at the very top a deep violet-blue. Long thin streaks of rose and peach cloud with "
  "gold-lit undersides float across the middle and upper sky, painted with loose visible gouache strokes. No sun disc, "
  "no big heaped clouds, no land, no trees, nothing but sky.", 2048, 2048, transparent=False)

P("A", "clouds_day_a", "Paint only one long bank of towering sculpted cumulus clouds, like the big glowing clouds at the "
  "upper right of the first reference image: heaped cauliflower towers of different heights rising from a flat, level, "
  "hazy base, their tops and right sides lit peach, apricot and warm cream, their shadow sides lilac, mauve and dusky "
  "rose, painted with bold gouache brushwork and crisp-edged paint shapes. The bank stretches across most of the "
  "picture width; its left and right ends taper off and do not touch the edges, and its flat base is near the bottom "
  "edge. Only the clouds, on a fully transparent background: no sky colour behind or between them, no sun, no land, no "
  "rays.", 3072, 1536, cut=False)

P("A", "clouds_day_b", "Paint only a long, loose band of high evening clouds: drifting rows of small sculpted rounded "
  "puffs and a few longer flat wisps, lit peach and gold underneath with lilac and rose tops, thinning out toward both "
  "ends, which do not touch the edges of the picture, painted with crisp-edged gouache strokes. Only the clouds, on a "
  "fully transparent background: no sky colour behind or between them, no sun, no land.", 3072, 1024, cut=False)

P("A", "far_hills_a", "Paint only a long range of distant wooded hills in strict side view across the whole width of the "
  "picture: two or three overlapping rounded ridges densely covered in forest, like the blue-green wooded hills at the "
  "right of the first reference image, the nearer ridge a richer teal-green, the furthest a soft violet-blue; warm "
  "peach-gold evening light catches the tree crowns along the crests, and the treetops are still painted as small "
  "rounded brush marks. The hills stand on a flat level base along the bottom edge." + FAR, 3840, 1280, tile=True)

P("A", "far_falls", "Paint only a wooded ridge in the distance with a tall rocky cliff in its middle, down which one thin "
  "bright waterfall drops in a long white ribbon into a misty forested valley, like the waterfall at the right of the "
  "first reference image: dense rounded forest crowns on top of and around the cliff, warm golden light on the cliff "
  "top and the crowns, blue-green and teal shade lower down. The ridge slopes down toward the left and right ends of "
  "the picture. It stands on a flat level base along the bottom edge." + FAR, 3072, 1536)

P("A", "mid_forest_deep", "Paint only the deep forest behind the clearing, as a dense wall in the middle distance across "
  "the whole width of the picture: many tall old trunks of different thickness at irregular spacing, hanging lianas "
  "and vines, moss and ivy on the trunks, great masses of foliage, all in rich deep emerald, teal-green and blue-green "
  "shade, with warm golden patches of sunlight on leaves and bark high up and a few soft glowing gaps. At the very top "
  "the canopy has a ragged edge with a few holes; above the canopy and in those holes there is nothing (fully "
  "transparent). Like the dense forest behind the plane and the walkway in the first reference image, but with no "
  "aeroplane, no parachute, no walkway and no platform.", 3072, 2048, lane="quarter", walk=False, tile=True)

P("A", "mid_forest_grove", "Paint only one GROVE of the deep forest in the middle distance, as a separate group of "
  "trees in strict side view: a dense cluster of tall old trunks of different thickness with hanging lianas, moss and "
  "ivy, great masses of foliage above them, all in rich deep emerald, teal-green and blue-green shade with warm golden "
  "patches of sunlight on the crowns and a few lit trunks. In the middle of the group the trees are tallest and "
  "densest; toward the left and right ends they thin out, the last trunks and bushes standing apart and lower, ending "
  "well inside the picture with nothing beyond them. Its top is the irregular rounded line of the tree crowns, with "
  "nothing (fully transparent) above and between them.", 3072, 2048, lane="quarter", walk=False)

TRUNK = ("Paint only ONE colossal ancient forest tree in strict side view, like the giant trunks in the first reference "
         "image, standing from the bottom edge of the picture up past the top edge, which cuts it off: huge buttress "
         "roots flaring out at its foot like walls, deeply furrowed warm red-brown bark, thick cushions of moss, ivy "
         "climbing it, long vines and lianas hanging down from above. Warm golden light rakes down its right side; its "
         "left side is in cool teal-green shade. {v} It is a single tree with nothing around it: no other trees, no "
         "ground beyond its roots.")
P("A", "mid_trunk_a", TRUNK.format(v="It stands straight; high up one thick limb reaches out to the left, draped with "
  "moss and hanging vines."), 2048, 3072, lane="fifth", walk=False)
P("A", "mid_trunk_b", TRUNK.format(v="It leans slightly to the right and high up forks into two great limbs; a dark hollow "
  "opens low between two buttress roots."), 2048, 3072, lane="fifth", walk=False)

P("A", "mid_plane", "Paint only the overgrown wreck of an old twin-engine cargo aeroplane caught high in the trees, in "
  "strict side view, like the wrecked plane in the first reference image: a long rounded riveted aluminium fuselage "
  "with its paint faded to silver-grey, sage and teal and streaked with rust, a row of dark round-cornered windows and "
  "a broken glazed nose, tilted a little nose-down to the left; one wing with two radial engines and bent three-bladed "
  "propellers, the wing broken and hanging at a steep angle; ivy, moss and long vines growing all over it. It is wedged "
  "between two colossal mossy tree trunks that stand at the left and right edges of the picture, rising from the "
  "bottom edge to the top edge, and great mossy branches hold it up; the fuselage's belly is about one third of the "
  "way up the picture. Torn parachute canopies of faded cream and teal silk panels hang snagged in the branches above "
  "the plane, their cords trailing. Between the trunks, below the plane and above the branches, the background is "
  "fully transparent.", 3072, 2048, lane="quarter", walk=False)

P("A", "mid_canopy", "Paint only a band of the high forest canopy hanging down from the top edge of the picture, across "
  "the whole width: great clumps of leaves in rich greens, sunlit gold-green on top and deep teal in the shade beneath, "
  "thick mossy branches, long lianas and vines dangling down at different lengths, and two or three torn scraps of "
  "cream-and-teal parachute silk caught in the branches with trailing cords. The top of the foliage is cut off cleanly "
  "by the straight top edge of the picture; its lower edge is ragged and irregular, hanging lower in places. "
  "Everything below the foliage is empty and fully transparent: no sky, no trunks, no ground.", 3072, 1024, cut=False,
  walk=False, tile=True)

P("A", "near_roots", "Paint only a long low band of the forest floor's edge just behind the path, across the whole width "
  "of the picture: big gnarled buttress roots snaking along, mossy boulders, ferns, broad-leaved undergrowth and "
  "fallen leaves at uneven heights, rising higher in two or three places.", 3072, 1024, near=True, walk=False, tile=True)

P("A", "near_trunk", "Paint only the lower part of ONE colossal tree trunk standing close behind the play lane, in strict "
  "side view, from the bottom edge of the picture up past the top edge, which cuts it off: an enormous column of deeply "
  "furrowed bark with great buttress roots flaring at its foot, thick moss and ivy, a few hanging vines. It is in deep "
  "cool shade: dark red-brown and indigo-brown bark with teal-green moss, only a thin warm golden rim of light along its "
  "right edge. Nothing around it.", 1536, 3072, lane="fifth", walk=False)

P("A", "ground_path", "Paint only the GROUND of the play lane as a very wide strip of the warm earthy forest path the "
  "characters run on, like the path in the first reference image, seen from the side and a little above. The top fifth "
  "of the picture is the far edge of the path: a soft dark fringe of moss, small ferns and roots in shade. Below it the "
  "path itself: packed earth in warm red-brown, sienna and soft umber (not yellow), with flat mossy stepping stones, "
  "small roots crossing it, fallen leaves and pools of dappled golden sunlight; it is brightest just below that far "
  "edge, where the characters walk, and comes toward the viewer getting darker and cooler, until the bottom edge is in "
  "deep indigo-brown shadow." + GROUND, 3072, 1024, transparent=False)

P("A", "fg_leaves_a", "Paint only one big clump of broad jungle leaves and a fern rising from the bottom edge, seen in "
  "strict side view very close to the camera, like the dark leaves in the bottom corners of the first reference image; "
  "it is wider than it is tall." + LOW + FG, 3072, 1024)
P("A", "fg_root", "Paint only one big gnarled mossy tree root arching low along the bottom of the picture, seen in strict "
  "side view very close to the camera, like the roots in the bottom right corner of the first reference image." + LOW +
  FG, 3072, 1024)

P("B", "far_gorge", "Paint only the far end of a deep river gorge in the distance, in strict side view across the whole "
  "width of the picture: tall forested cliffs and rocky bluffs of different heights, crowned with dense rounded tree "
  "crowns, a few thin threads of falling water on the cliff faces, warm golden light on the cliff tops, teal and "
  "violet-blue shade in the clefts. They stand on a flat level base along the bottom edge." + FAR, 3840, 1536, tile=True)

P("B", "mid_cliffs", "Paint only the wall of the river gorge in the middle distance, across the whole width of the "
  "picture: towering cliffs of wet dark rock in slate-grey, warm grey and teal, streaked with water and moss, ferns and "
  "trees clinging to ledges, dense forest crowning the top edge, long vines hanging down the faces; the low sun lights "
  "the upper cliffs warm gold while the lower faces are in deep blue-green shade. At its foot, along the bottom of the "
  "picture, the cliffs drop into the river among wet boulders.", 3072, 2048, lane="quarter", walk=False, tile=True)

P("B", "mid_waterfall", "Paint only a broad, powerful waterfall pouring over the lip of a high rocky cliff in the "
  "middle distance and tumbling down in two great tiers into the river gorge: wide white and pale jade curtains of "
  "water, glowing gold where the low sun catches the spray at the top, clouds of spray and drifting veils of mist at "
  "the bottom, wet glistening rocks on both sides, ferns, moss and dense forest on the cliff top and along both flanks. "
  "Near the bottom edge the falling water disappears behind dark wet boulders in deep shade, so the foot of the falls "
  "is hidden. The cliff ends taper away toward the left and right edges of the picture.", 3072, 2048, lane="fifth",
  walk=False)

P("B", "mid_bridge", "Paint ONLY the broken remains of an old timber trestle bridge, as a cut-out with nothing behind "
  "it, seen in strict side view in the middle distance: four tall timber piers of lashed and bolted posts with X "
  "cross-braces stand in a row, rising from the bottom edge of the picture, the right-hand ones a little smaller as "
  "they recede; the deck between them has fallen away, leaving only a few broken beams sticking out from the pier "
  "tops at angles, dangling planks on frayed ropes and a long sagging rope handline. Weathered silver-brown and dark "
  "timber, moss and creepers on the piers, dark water stains on their lower parts. Between and around the piers there "
  "is NOTHING: no cliffs, no waterfall, no trees, no hills, no sky, no clouds, no water surface, no rocks; only the "
  "timber remains on a fully transparent background.", 3072, 2048, lane="quarter")

P("B", "mid_river", "Paint only a long band of wide, calm river surface seen from the side and a little above, across "
  "the whole width of the picture, like the river in the first reference image. The top half of the picture is EMPTY "
  "and fully transparent. Then the far shore line runs level from the left edge to the right edge: a soft, low, "
  "broken line of dark wet mud, pebbles and a few low tufts of sedge. Below it the water fills the rest of the "
  "picture down to the bottom edge, where it is cut off straight: emerald, jade and deep teal water flowing calmly, "
  "with long, thin, perfectly horizontal painted ripple lines, soft blurred reflections of the green banks and of the "
  "golden evening sky, and gentle golden glints on the ripples. The texture is even from the left edge to the right "
  "edge: no rocks or boulders in the water, no foam, no white water, no logs, no boats, no single large or "
  "eye-catching shape, no diagonal or V-shaped ripple strokes.", 3840, 1280, lane="whole", cut=False,
  style="R", third="mid_river.png")

P("B", "near_rocks", "Paint only a low cluster of big wet river boulders and smaller stones in strict side view, "
  "glistening with water, dark slate and teal-grey with moss and ferns on their tops, a little white water foaming "
  "between them.", 3072, 1024, near=True, walk=False)

RIVER_WATER = (
    "Paint only the SURFACE OF THE RIVER as one wide picture that is water from edge to edge: no sky, no bank, no "
    "plants, no transparent parts. We see it from the side and a little above, as the water of a side-scrolling game. "
    "The TOP edge of the picture is the far bank's waterline, where the water meets the far shore; the BOTTOM edge is "
    "the water right in front of the viewer. The perspective runs that way: at the top the water is far away, with "
    "small, tight ripples, a little lighter, holding soft broken green reflections of the jungle bank above it and a "
    "few small broken reflections of the warm evening sky in cream and pale peach; lower down the water comes closer, "
    "with broad, slow ripples and gentle swirls of current in deeper emerald and jade; the lowest quarter is the "
    "closest and darkest water, deep blue-green and teal-indigo, darkest at the very bottom edge. The band from about "
    "a third to about half of the way down is mid-dark teal-emerald, with no bright light in it. The light on the "
    "water is small painted dabs, short curved arcs and a few little curls of white foam, scattered evenly. The water "
    "flows from right to left, so the ripple arcs lean and stretch a little toward the left. Everything is visible "
    "gouache brushwork exactly like the river water in the approved river keyframe. No horizon, no glowing line "
    "anywhere, no line along the top edge, no sky, no sun, no sun path, no bright column of reflection, no orange or "
    "gold stripe, no horizontal bands of colour, no long straight streaks, no smooth digital gradients. The texture is "
    "equally busy from the left edge to the right edge with no single large feature, so the water can continue to "
    "either side. Nothing on or in the water: no boats, no logs, no rafts, no piers, no posts, no rocks, no reeds, no "
    "plants, no lily pads, no people, no animals, no fish.")
WATER_LIGHT = (" On this water the evening light shows only as small warm cream dabs and short arcs of light, never as "
               "a gold or orange stripe or a path of light.")
RIVER_REF = {
    "river_a": ("The FIRST reference image is the approved keyframe of this part of the level, a river run through the "
                "jungle at golden hour: its river water is the reference for the brushwork, colours, ripples, soft "
                "reflections and little white foam. The SECOND is the forest keyframe of the same game, in the same "
                "technique. The THIRD reference image is the far river bank of this game's background kit, which "
                "stands right above this water: the top of the water reflects its greens.",
                [K11, K07, V2 + "mid_river_v2.png"]),
    "edit": ("The FIRST reference image is a finished painting of this game's river water, from the far bank's "
             "waterline at its top edge to the viewer at its bottom edge. Paint the SAME river with exactly the same "
             "colours, the same light, the same brushwork and the same perspective and darkening from top to bottom, "
             "but a DIFFERENT stretch of it a little further along: every ripple, swirl, reflection, highlight and foam "
             "curl is in a different place, nothing is copied or mirrored. The SECOND reference image is the approved "
             "keyframe of the river run, for its gouache water. The THIRD is the far river bank of the same kit, which "
             "stands right above this water.",
             [V2 + "river_a.png", K11, V2 + "mid_river_v2.png"]),
}


def RIVER_TILE(name, ref):
    rt, refs = RIVER_REF[ref]
    text = STYLE.format(ref=rt, zone=ZONE_TEXT["R"]) + RIVER_WATER + NO + " " + BG_TAIL + TAIL_EXTRA["R"] + WATER_LIGHT
    specs["B"].append({"name": name, "endpoint": EDIT, "out": out(name),
                       "input": {"prompt": text, "image_urls": refs, "image_size": {"width": 3840, "height": 1280},
                                 "output_format": "png", "quality": "high"}})


RIVER_TILE("river_a", "river_a")
RIVER_TILE("river_b", "edit")
RIVER_TILE("river_c", "edit")

P("B", "ground_bank", "Paint only the GROUND of the play lane as a very wide strip of a river bank, seen from the side "
  "and a little above. The top fifth of the picture is the far edge of the bank: a soft dark fringe of wet moss, small "
  "ferns and pebbles in shade. Below it the walking surface: firm wet earth and flat slabs of rock with rounded "
  "pebbles and patches of moss, slick with water so it reflects the warm evening light; it is brightest just below the "
  "far edge, where the characters walk, and comes toward the viewer getting darker and cooler, until the bottom edge "
  "is in deep indigo-teal shadow." + GROUND, 3072, 1024, transparent=False)

P("B", "fg_rocks", "Paint only a low group of smooth rounded wet river rocks resting on the bottom edge of the picture, "
  "seen in strict side view very close to the camera, with a few wet highlights." + LOW + FG, 3072, 1024)
P("B", "fg_reeds", "Paint only a low clump of river reeds, sedges and long grass blades rising from the bottom edge of "
  "the picture, seen in strict side view very close to the camera, leaning a little to the right." + LOW + FG,
  3072, 1024)

P("C", "far_fort", "Paint only the distant ruins of an old hill fort on a forested ridge, in strict side view: low "
  "broken curtain walls with a few gaps, two squat ruined round towers no taller than they are wide with their tops "
  "crumbled away, trees growing out of the walls, dense forest covering the ridge below them; warm golden light on "
  "the stones, teal and violet-blue shade. The ridge slopes away toward both ends and stands on a flat level base "
  "along the bottom edge." + FAR, 3840, 1536)

P("C", "mid_tower", "Paint only the INSIDE of a huge ruined round stone tower of an old fort, whose front half has "
  "collapsed, so that we look straight at the inside of its curved back wall, filling the picture from the bottom "
  "edge almost to the top: tiers of round arches, tall arched window openings and a few small square windows rising "
  "storey above storey, built of big weathered blocks of warm grey-gold stone; through the openings we see deep green "
  "forest crowns and a rose and violet evening sky with peach clouds; thick ivy, hanging vines and the roots of a tree "
  "that grows from the wall pour down it; old beam holes and the stubs of fallen floors. The top of the wall is a "
  "broken, ragged rim of masonry against the open sky, about one eighth of the way down from the top edge; above the "
  "rim there is nothing (fully transparent). Shafts of golden light fall from the open top across the upper wall, "
  "while the lower half of the wall is in deep cool violet-grey and teal shade. At the left and right edges of the "
  "picture the wall ends in broken, crumbled edges where it once curved toward us; beyond them is nothing (fully "
  "transparent).", 3072, 2048, lane="sixth", walk=False, cut=False)

P("C", "mid_ruin_wall", "Paint only a long ruined curtain wall of an old fort in the middle distance, in strict side "
  "view across the whole width of the picture: high walls of big weathered grey-gold stone blocks with broken "
  "battlements at uneven heights, tall arched window openings showing deep forest and evening sky through them, "
  "buttresses, cracks, trees and bushes growing out of the top, curtains of ivy and hanging roots. The warm evening "
  "light falls on the upper wall; the lower wall is in deep cool shade.", 3072, 2048, lane="quarter", walk=False,
  tile=True)

P("C", "mid_ruin_arch", "Paint only a great broken arcade of an old fort, in strict side view: three tall round arches "
  "on massive square piers, one arch broken in half with its stones hanging, a toppled column lying at its foot, ivy, "
  "roots and a small tree growing from the top; through the arches there is NOTHING: the openings are completely "
  "empty and fully transparent. Weathered warm grey-gold stone, golden light on the upper parts, deep cool shade "
  "below.", 3072, 2048, lane="fifth", walk=False)

P("C", "near_columns", "Paint only a low heap of fallen ruins in strict side view: two toppled stone columns lying at "
  "angles across each other, broken column drums, a fallen carved capital, square blocks, roots and ivy creeping over "
  "them, ferns between them.", 3072, 1024, near=True, walk=False)

P("C", "near_rubble", "Paint only a long low band of fallen fort masonry in strict side view across the whole width of "
  "the picture: tumbled square blocks and broken stones of different sizes piled unevenly, ivy, roots, ferns and "
  "grass growing over them, rising higher in two or three places.", 3072, 1024, near=True, walk=False, tile=True)

P("C", "ground_flagstone", "Paint only the GROUND of the play lane as a very wide strip of the worn flagstone floor of an "
  "old fort, seen from the side and a little above. The top fifth of the picture is the far edge of the floor: a soft "
  "dark fringe of moss, ferns and broken stones in shade. Below it the floor itself: big irregular flagstones of warm "
  "grey and gold stone, worn smooth, moss and grass in the joints, a few shallow puddles reflecting the warm evening "
  "light; it is brightest just below the far edge, where the characters walk, and comes toward the viewer getting "
  "darker and cooler, until the bottom edge is in deep violet-indigo shadow." + GROUND, 3072, 1024, transparent=False)

P("C", "fg_rubble", "Paint only a low heap of fallen square stone blocks and broken stones resting on the bottom edge "
  "of the picture, seen in strict side view very close to the camera, with a little ivy." + LOW + FG, 3072, 1024)

P("D", "sky_gold", "Paint only the empty SKY as a tall square backdrop: a dramatic golden-hour sky. The colour runs in "
  "level horizontal bands, even from the left edge to the right edge: at the very bottom a blazing warm gold and "
  "amber glow above an unseen horizon, then apricot and warm rose, then dusky mauve, and at the very top a deep "
  "violet-blue. Long sweeping streaks of gold-lit and rose cloud cross the middle and upper sky, painted with loose "
  "visible gouache strokes. No sun disc, no land, nothing but sky.", 2048, 2048, transparent=False)

P("D", "clouds_gold", "Paint only one long bank of towering sculpted cumulus clouds at golden hour: heaped towers of "
  "different heights rising from a flat level base, their tops and right sides blazing gold, apricot and cream, their "
  "shadow sides violet, mauve and dusky rose, with crisp-edged paint shapes and bold gouache brushwork. The bank "
  "stretches across most of the picture width; its ends taper off and do not touch the edges, and its flat base is "
  "near the bottom edge. Only the clouds, on a fully transparent background: no sky colour, no sun, no land, no rays.",
  3072, 1536, cut=False)

P("D", "far_mountains", "Paint only a long range of distant mountains in strict side view across the whole width of "
  "the picture: old worn rounded ridges and broad shoulders, layered one behind another, violet-blue and teal with "
  "golden evening light on their crests and soft warm haze between the layers. No pointed volcano cone, no smoke, no "
  "snow. They stand on a flat level base along the bottom edge." + FAR, 3840, 1280, tile=True)

P("D", "far_camp_hills", "Paint only a band of rolling hills in the distance, in strict side view across the whole "
  "width of the picture: honey-gold grassy slopes cut into terraces, dark rounded trees and hedgerows, and on them, "
  "small and distant, rows of olive canvas tents and two or three low timber watch stands on four legs; golden light "
  "on the slopes, violet-blue shade in the folds. They stand on a flat level base along the bottom edge." + FAR,
  3840, 1280, tile=True)

P("D", "mid_terraces", "Paint only a terraced hillside in the middle distance, in strict side view across the whole "
  "width of the picture: the slope rises in broad steps held up by old dry-stone retaining walls, each terrace "
  "covered in honey-gold grass, with rows of olive canvas ridge tents, stacks of wooden crates, sandbag walls and "
  "camouflage netting stretched over poles on them; a few dark rounded trees. The golden-hour light warms the upper "
  "slopes; the lowest terrace is in cool violet-blue shade.", 3072, 2048, lane="quarter", walk=False, tile=True)

P("D", "mid_depot", "Paint only a big supply depot of a hillside camp, in strict side view: a large olive canvas "
  "marquee tent and two smaller tents under great sweeping drapes of camouflage netting hung from tall timber poles "
  "and guy ropes, walls of stacked wooden crates and sandbags around them, a few rusty oil drums, coiled rope, and "
  "beside it one plain timber watch stand on four braced legs with a small roofed lookout on top; all glowing in "
  "golden-hour light against nothing, with long violet-blue shadows on their lower parts.", 3072, 2048, lane="quarter")

P("D", "mid_watchtower", "Paint only a lone plain timber watch stand of a hillside camp in strict side view: four tall "
  "braced log legs with X cross-braces, a small lookout box with a plank parapet and a sloping plank roof on top, a "
  "ladder up one side, camouflage netting draped over the parapet; weathered timber glowing in golden-hour light. It "
  "is a simple low stand, not a tower: nothing on top of the roof.", 2048, 3072, lane="sixth")

P("D", "near_camp", "Paint only a low row of camp gear just behind the play lane, in strict side view: an untidy pile "
  "of wooden supply crates of different sizes, a low wall of sandbags, a small olive canvas pup tent, a rusty oil drum "
  "on its side and a drape of camouflage netting thrown over some of it, all low and wide, with an uneven top. No "
  "markings. Nothing behind them: no hills, no sky.", 3072, 1024, near=True, walk=False)

P("D", "near_posts", "Paint only a long low fence of weathered timber posts of uneven heights in strict side view "
  "across the whole width of the picture, joined by sagging ropes with strips of camouflage netting and torn canvas "
  "hanging from them, with tufts of dry grass and a few sandbags at their feet.", 3072, 1024, near=True, walk=False,
  tile=True)

P("D", "ground_grass", "Paint only the GROUND of the play lane as a very wide strip of the hard-packed earth road "
  "through a hillside army camp at golden hour, seen from the side and a little above, like the warm earthy path in "
  "the second reference image. The top fifth of the picture is the far edge of the road: a soft dark fringe of "
  "trampled, flattened grass and dry grass tufts in shade. Below it the road itself: deep ochre, warm umber and burnt "
  "sienna earth, rich and dark, packed hard, with two long tyre ruts running perfectly level from the left edge to "
  "the right edge, small pebbles and clods, a few worn flat patches, trampled grass at the edges of the ruts, and long "
  "soft violet-brown evening shadow shapes lying across it from the low sun on the right; it is mid-dark overall (a "
  "rich deep earth, never pale, never khaki, never sandy, no grey or lilac stones), brightest just below the far edge, "
  "where the characters walk, where warm golden light glances along the ruts, and comes toward the viewer getting "
  "darker and cooler, until the bottom edge is in deep violet-indigo shadow." + GROUND, 3072, 1024, transparent=False,
  third="ground_path.png")

P("D", "fg_grass", "Paint only a long low band of tall dry grass tufts and a few sandbags along the bottom edge of the "
  "picture, seen in strict side view very close to the camera." + LOW + FG, 3072, 1024)

P("D", "mid_camp", "Paint only a long band of a busy army supply camp in the middle distance, in strict side view "
  "across the whole width of the picture, standing on flat level ground: long rows of olive and khaki canvas ridge "
  "tents and big store tents, stacks of wooden supply crates under camouflage netting stretched over poles, a dump of "
  "rusty fuel drums standing in rows and lying in stacks, bare timber frames of half-built huts and drying racks, "
  "low sandbag walls, a few dark rounded trees between them. The tops of the tents and stacks catch warm golden "
  "evening light; everything below them is in deep cool violet-blue and olive shade. The camp's top edge is an uneven "
  "line of ridge tents, poles and stacks at different heights, about two thirds of the way up the picture; above it "
  "there is nothing.", 3840, 1280, lane="two thirds", walk=False, tile=True, third="mid_terraces.png")

P("B", "mid_bridge_arch", "Paint only the ruin of an old broken stone bridge in strict side view, like the "
  "overgrown arch at the left of the first reference image: one great round arch of big weathered grey stone blocks "
  "on two massive square piers, its right side broken off in mid-air with loose stones hanging, and further right "
  "the stump of the next pier standing alone; thick curtains of ivy and creepers pour over the stones, ferns and a "
  "small tree grow from the top, whose line is uneven and overgrown. Through the arch and between the piers there is "
  "NOTHING: fully transparent. The piers stand in the river: they are cut off by the straight bottom edge of the "
  "picture (the water is not painted). Warm golden light on the top and right faces, cool teal-green shade below.",
  3072, 2048, lane="quarter", style="R", third="mid_ruin_arch.png")

P("B", "mid_stilt_huts", "Paint only a group of three old timber stilt huts standing over the river in strict side "
  "view, like the stilt huts in the middle of the first reference image: steep, shaggy roofs of golden thatch, walls "
  "of silver-brown planks and woven reed panels, small dark window openings, the hut floors standing high on many tall "
  "thin timber piles with cross-braces, the huts at slightly different heights and sizes, a few fishing nets hung to "
  "dry on poles and a rope or two between them, reeds growing between the piles. The piles go down to the straight "
  "bottom edge of the picture, where they are cut off (the water is not painted). Around and between the huts there "
  "is NOTHING: fully transparent. Golden light on the thatch, cool teal shade under the floors.", 3072, 2048,
  lane="third", style="R", third="mid_bridge_v2.png")

P("B", "mid_steamer", "Paint only the half-sunk wreck of an old river paddle steamer in strict side view, like the "
  "rusty wreck at the right of the first reference image: a long riveted hull, rust-red and flaking, listing slightly "
  "and sunk to its deck at the bow, a two-storey cabin with broken railings and empty window frames, one tall rusty "
  "funnel, a broken paddle wheel housing, ivy and long vines growing all over it. The hull is cut off by the straight "
  "bottom edge of the picture at its waterline (the water is not painted). Around it there is NOTHING: fully "
  "transparent. Golden light on its top and right side, deep teal and violet-brown shade below. No name, no "
  "numbers, no markings.", 3072, 1536, lane="third", style="R", third="mid_plane.png")

P("B", "mid_reeds", "Paint only a long band of tall reed beds and sedges along a river bank in strict side view, "
  "across the whole width of the picture, like the reed beds in the first reference image: dense clumps of tall reeds "
  "with feathery seed heads, broad sedge blades and a few low bushes, at uneven heights, the reed tops catching warm "
  "golden light, their lower parts in cool teal-green shade. They stand in water that is not painted: their feet are "
  "cut off by the straight bottom edge.", 3840, 1280, lane="half", walk=False, tile=True, style="R",
  third="near_roots.png")

TRUNK_PLAY = ("Paint only ONE colossal ancient forest tree trunk in strict side view, seen straight on and filling "
              "the picture's width, like the giant trunks in the first reference image: great buttress roots flare "
              "out at its foot and meet the straight bottom edge of the picture, where they are cut off along the "
              "ground line; from the roots the trunk rises as a huge straight column about two thirds of the picture's "
              "width up past the top edge, which cuts it off. Deeply furrowed dark red-brown bark in emerald-brown "
              "shade, thick cushions of moss, climbing ivy and a few hanging vines; only a thin warm rim of light on "
              "its right edge. {v} The upper half of the trunk is a plain, even column of bark of the same width all "
              "the way up, with no branches, no fork, no hollow and no fungus. Beside the trunk there is NOTHING: "
              "fully transparent; no other trees, no ground beyond its roots.")
P("A", "play_trunk_a", TRUNK_PLAY.format(v="Its roots spread wide and low on both sides."), 1280, 3840, play=True,
  walk=False, cut=False, style="PA", third="near_trunk.png")
P("A", "play_trunk_b", TRUNK_PLAY.format(v="Its roots are gnarled and tall, with a dark gap between two of them, and "
  "more ivy climbs its left side."), 1280, 3840, play=True, walk=False, cut=False, style="PA", third="mid_trunk_b.png")

P("C", "play_tower", "Paint only the INNER WALL of a huge ruined round stone tower of an old fort, seen straight on "
  "from inside, filling the whole picture: big weathered blocks of grey-violet stone laid in level courses, storey "
  "above storey of tall round-arched window openings and a few small square windows (through them we see darker "
  "evening sky and dark forest crowns), rows of empty square beam sockets and the broken stubs of old stone corbels "
  "where floors once were, cracks and stains, deep green ivy, moss and hanging vines. It is the wall behind the "
  "climb in the first reference image, without anything in front of it: no stairs, no slabs, no scaffold, no "
  "platforms, no tarp, no crates. The bottom of the wall is cut off by the straight bottom edge of the picture (the "
  "floor line). The top of the wall is a broken, ragged rim of masonry against the open sky, about one twentieth of "
  "the way down from the top edge; above the rim there is nothing (fully transparent). At the left and right edges "
  "of the picture the wall ends in broken, crumbled vertical edges with stones missing; beyond them is nothing "
  "(fully transparent).", 2160, 3840, play=True, walk=False, cut=False, style="PC", third="mid_tower.png")

P("C", "play_wall", "Paint only one section of a ruined fort wall in strict side view, seen straight on: big "
  "weathered grey-violet stone blocks in level courses, one tall round-arched window opening through which we see "
  "darker evening sky and forest crowns, a row of empty square beam sockets and two broken stubs of old stone "
  "corbels, deep green ivy pouring down it, moss in the joints. The bottom of the wall is cut off by the straight "
  "bottom edge of the picture (the floor line). Its top is a broken, uneven line of crumbled masonry with a few ferns; "
  "its left and right ends are broken off irregularly, stepping down; beyond them and above the top there is "
  "nothing (fully transparent).", 3072, 2304, play=True, walk=False, cut=False, style="PC", third="mid_ruin_wall.png")

P("E", "sky", "Paint only the empty SKY as a tall square backdrop, like the sunset sky at the upper right of the first "
  "reference image. The colour runs in level horizontal bands, even from the left edge to the right edge: at the very "
  "bottom a glowing band of warm gold and coral above an unseen horizon, then hot coral and rose, then magenta, plum "
  "and violet, and at the very top a deep blue-violet. Long thin streaks of coral and magenta cloud with gold-lit "
  "undersides float across the middle and lower sky, painted with loose visible gouache strokes. No sun disc, no big "
  "heaped clouds, no land, no sea, nothing but sky.", 2048, 2048, transparent=False, third="sky_gold.png")

P("E", "clouds_a", "Paint only one long bank of towering sculpted sunset clouds, like the big glowing clouds at the "
  "upper right of the first reference image: heaped cumulus towers of different heights rising from a flat, level "
  "base, their tops and right sides lit hot coral, salmon and warm gold, their shadow sides magenta, plum and dusky "
  "violet, with crisp-edged paint shapes and bold gouache brushwork. The bank stretches across most of the picture "
  "width; its left and right ends taper off and do not touch the edges, and its flat base is near the bottom edge. "
  "Only the clouds, on a fully transparent background: no sky colour behind or between them, no sun, no land, no sea, "
  "no rays.", 3072, 1536, cut=False, third="clouds_day_a.png")

P("E", "clouds_b", "Paint only a long, loose band of high sunset clouds: drifting rows of small sculpted puffs and "
  "long flat streaks, lit coral and gold underneath with magenta and violet tops, thinning out toward both ends, "
  "which do not touch the edges of the picture, painted with crisp-edged gouache strokes. Only the clouds, on a fully "
  "transparent background: no sky colour behind or between them, no sun, no land, no sea.", 3072, 1024, cut=False,
  third="clouds_day_b.png")

P("E", "sea", "Paint only the open SEA at sunset as a very wide strip, like the sea at the right of the first "
  "reference image. The top third of the picture is the glowing sky just above the horizon (warm gold and coral, "
  "plain, no clouds). Then a perfectly straight, level horizon line runs from the left edge to the right edge. Below "
  "it the sea fills the rest of the picture: DEEP TEAL, dark blue-green and blue-black water with long rows of rolling "
  "swells and a few small white-capped crests, the swells getting larger toward the bottom edge, magenta and coral "
  "reflections of the clouds on their backs, and in the exact middle of the picture a narrow glittering sun path of "
  "gold and coral sparkles running from the horizon straight down to the bottom edge. Nothing on the sea: no ships, "
  "no boats, no land, no rocks, no sun disc.", 3840, 1280, transparent=False)

P("E", "far_shipyard", "Paint only a long line of a distant shipbreaking yard on the horizon in strict side view, "
  "across the whole width of the picture, like the cranes and ships on the horizon of the first reference image: the "
  "silhouettes of beached cargo ships and tankers cut open and in pieces, tall gantry cranes on four legs and jib "
  "cranes with hanging hooks standing between them, all small and far away, in dark violet-blue, plum and "
  "blue-black, with thin coral and gold rim light on their upper edges from the low sun on the right. They stand on a "
  "flat level base along the bottom edge (the waterline). No rails, no lighthouse, no tower blocks." + FAR,
  3840, 1280, tile=True, third="far_fort.png")

P("E", "far_wrecks", "Paint only one group of great wrecks far out on the shore in strict side view, like the big "
  "ships on the horizon of the first reference image: a huge old tanker beached at a slight angle with its stern cut "
  "away, a smaller freighter beside it, and two tall gantry cranes on four legs with hanging hooks leaning over them, "
  "in dark violet-blue, plum and blue-black silhouette with thin coral and gold rim light on their upper edges. They "
  "stand on a flat level base along the bottom edge (the waterline); the group ends inside the picture with empty "
  "margins on the left and right. No rails, no lighthouse, no tower blocks." + FAR, 3072, 1536, third="far_fort.png")

P("E", "mid_ribcage", "Paint only the ribbed SKELETON of a huge beached ship's hull seen from inside, in strict side "
  "view, like the giant curved ribs arching over the middle of the first reference image: a row of six or seven "
  "massive curved steel frames (ribs) rising from the bottom edge of the picture and arching up and over to the left, "
  "riveted and flaking, only a few torn hull plates still hanging between them, heavy chains and hook blocks hanging "
  "down from the top, a little timber scaffolding and ladders at the foot of the ribs. Between the ribs there is "
  "NOTHING: fully transparent, so the sky and the sea will show through. The steel is dark violet, plum and "
  "blue-black, with warm rust-orange only on the edges facing the low sun on the right.", 3072, 2048,
  lane="third", walk=False, third="mid_ruin_arch.png")

P("E", "mid_hullwall", "Paint only a tall wall of rusted hull plates of a ship being broken up, in strict side view, "
  "like the left third of the first reference image: big riveted plates with a row of round portholes, timber and "
  "steel scaffolding with diagonal braces and ladders standing in front of it, chains hanging, torn and bent plates, "
  "a heap of cut steel plates leaning at its foot. Its top is the jagged torn edge of the hull; its left and right "
  "ends are torn off irregularly; around it there is nothing (fully transparent). Dark violet, plum and blue-black "
  "steel with rust-orange only on the edges the low sun catches; the scaffolding a darker weathered brown. Calm in "
  "value: no bright patches, the detail kept quiet.", 3072, 2048, lane="half", walk=False, third="mid_ruin_wall.png")

P("E", "mid_scrap", "Paint only a long low band of scrap heaps on a shipbreakers' beach in strict side view, across "
  "the whole width of the picture: piles of cut steel plates and bent girders, coils of heavy chain, tangled pipes, a "
  "broken ship's propeller standing on edge, a half-buried anchor, a cut-off ship's bow section lying on its side, at "
  "uneven heights, rising higher in two or three places. Dark violet, plum and blue-black steel, rust-orange only on "
  "a few sunlit top edges.", 3840, 1280, lane="whole", near=False, walk=False, tile=True, third="near_rubble.png")

P("E", "mid_bow", "Paint only the towering bow of a big ship beached on a shipbreakers' shore, seen in strict side "
  "view, its stem rising tall on the left side of the picture and its hull running out to the right, half cut away by "
  "the breakers so its inner ribs and decks show, chains hanging from the hawse holes, scaffolding at its foot. It "
  "stands on the straight bottom edge of the picture; around it there is nothing (fully transparent). Dark violet, "
  "plum and blue-black steel, rust-orange only on the sunlit edges. No name, no numbers, no markings.",
  2048, 2048, lane="third", walk=False, third="mid_ruin_arch.png")

P("E", "near_wreckage", "Paint only a low heap of wreckage on a beach just behind the play lane, in strict side view: "
  "bent hull plates, a broken bollard, a coil of heavy chain, a rusty oil drum lying on its side, broken timber "
  "pilings and a tangle of steel cable, low and wide, with an uneven top.", 3072, 1024, near=True, walk=False,
  third="near_rubble.png")

P("E", "near_pilings", "Paint only the ruined end of an old timber jetty on a beach just behind the play lane, in "
  "strict side view: a row of broken, leaning timber pilings of uneven heights, encrusted with dark barnacles and "
  "weed at their feet, a few loose beams wedged between them, a heavy chain sagging from one to the next, a rusty "
  "mooring bollard at one end; no deck, nothing to stand on.", 3072, 1024, near=True, walk=False,
  third="near_posts.png")

P("E", "ground_sand", "Paint only the GROUND of the play lane as a very wide strip of a wet shingle beach at sunset, "
  "seen from the side and a little above, like the beach in the first reference image. The top fifth of the picture "
  "is the far edge of the beach: a soft dark fringe of wet pebbles, weed and small scraps of rusty steel in shade. "
  "Below it the walking surface: dark wet sand and shingle in plum-brown, violet-grey and blue-black, with shallow "
  "tide pools and wet flat patches that mirror the coral, magenta and gold sky in long flat shapes; it is mid-dark in "
  "value, brightest just below the far edge, where the characters walk, and comes toward the viewer getting darker "
  "and cooler, until the bottom edge is in deep violet-indigo shadow." + GROUND, 3072, 1024, transparent=False,
  third="ground_flagstone.png")

P("E", "fg_anchor", "Paint only one huge rusty ship's anchor lying on its side half buried in shingle, with a few "
  "links of heavy chain, resting on the bottom edge of the picture, seen in strict side view very close to the "
  "camera." + LOW + FG, 3072, 1024, third="fg_rubble.png")
P("E", "fg_chains", "Paint only a low heap of huge rusty anchor-chain links lying in a loose pile along the bottom "
  "edge of the picture, seen in strict side view very close to the camera." + LOW + FG, 3072, 1024,
  third="fg_rubble.png")


K12 = "@concept/12-canyon-convoy-keyframe.png"
L2 = "@art-src/l2/bg/"
VERSION_L2 = {"l2_near_kit": 2}


def out_l2(name):
    v = VERSION_L2.get(name, 1)
    return f"art-src/l2/bg/{name}{'' if v == 1 else f'_v{v}'}.png"


L2_REF = ("The FIRST reference image is the approved keyframe of this level: a painted-desert canyon at midday, with "
          "banded sandstone cliffs, a timber quarry with a stone crusher, a rope bridge high across the canyon, a far "
          "canyon of mesas with a natural stone arch, and tall white clouds in a turquoise sky. The SECOND is the "
          "approved keyframe of another level of the same game, for its painting technique and richness only, not its "
          "colours or its subject.")
L2_ZONE = ("This piece belongs to the PAINTED-DESERT CANYON at midday, and its colours are a BALANCE, not all red: "
           "banded sandstone in terracotta, warm cream, rose and dusty mauve; deep blue-violet and indigo shadow sides; "
           "sage-green scrub and dark green junipers; warm white light from a high sun on the upper right; a turquoise "
           "sky with tall white clouds.")
L2_TAIL = ("Hand-painted gouache background art for a side-scrolling game, matching the first reference keyframe exactly "
           "in technique, brushwork, palette and midday light (a high sun on the upper right): warm cream and terracotta "
           "light, blue-violet and indigo shadows. Strict side view with a level horizon, no perspective convergence "
           "toward a vanishing point in the middle. No characters, no vehicles, no animals, no birds, no text, no "
           "numbers, no flags, no lanterns, no antennas.")
L2_NO = (" Absolutely none of these anywhere: no people, no soldiers, no characters, no animals of any kind, no birds, no "
         "insects, no snakes, no lizards, no vehicles, no trucks, no cars, no motorbikes, no trains, no rails, no railway "
         "tracks, no mine carts, no telephone or telegraph poles, no wires, no power lines, no radio masts, no antennas, "
         "no rockets, no hot-air balloons, no tower blocks, no lighthouse, no campfire, no fire, no smoke, no lanterns, no "
         "lamps, no flags, no pennants, no insignia, no signs, no text, no letters, no numbers, no symbols, no saguaro "
         "cactus, no banners, no emblems, no crests, no carvings or rock paintings, no statues, no monuments, no "
         "stacked-stone cairns, no shrines, no religious buildings or symbols, no real landmarks or famous rock "
         "formations, no ruins, no burning or wrecked buildings, no red-white-black colour blocks.")
L2_SPEED_MID = (" In the game this layer slides past while the heroine drives at speed, so its beauty is in BROAD "
                "horizontal bands of colour and BIG simple forms with clear planes of light and shadow, not in fine "
                "speckled detail or busy small texture.")
L2_SPEED_NEAR = (" In the game this piece flies past very fast, so paint it in LARGE, SIMPLE, CALM shapes: one bold "
                 "silhouette with softened edges, big plain planes of colour, very little small detail, no fine speckle, "
                 "no thin twigs or single grass blades, no busy texture and no high-contrast spots.")
L2_LANE = (" IMPORTANT for the game: {pct} of this picture stands directly behind the running characters and the road. "
           "Paint that lower part in cool SHADOW: blue-violet, dusky mauve, slate and deep indigo-brown, soft and low in "
           "contrast, with no bright highlights, no sunlit spots, no orange, no bright red and no yellow there. Shade, "
           "not fog: no mist, no haze, no pale or milky wash. The warm sunlit colours, the strongest contrast and the "
           "finest detail are kept higher up in the picture.")
L2_FAR = (" It is far away: bluer, hazier and lower in contrast than the near scenery and simpler in detail, but still "
          "rich in colour, not pale or washed out, with the midday light warm on its tops and right-facing sides.")
L2_PLAY = (" IMPORTANT for the game: this picture stands directly behind the platforms and the running and jumping "
           "characters at every height, so ALL of it is quiet: soft even light in cool shade (blue-violet, dusky mauve, "
           "slate), a step darker and lower in contrast than the characters and platforms drawn in front of it, with no "
           "bright highlights, no sunlit spots, no orange, no bright red and no yellow. Shade, not fog: no mist, no "
           "haze. Still richly painted, just calm in value.")
L2_FG = (" It is very close to the camera and in deep shadow: dark indigo-brown, plum and deep sage, almost a silhouette "
         "but still painted with its form, with only a thin warm rim light along its upper edges.")
L2_GROUND = (" The texture is even from the left edge to the right edge, with no single large objects, no bright spots, "
             "nothing that points left or right, so the strip can be repeated side by side. Nothing stands on it: no "
             "plants standing up, no rocks standing up, no posts, no people.")
L2_THIRD = (" The THIRD reference image is a finished piece of this level's background kit: match how it is painted and "
            "cut out as a separate layer and its colours, but not its subject.")

specs2 = {"A": [], "B": [], "C": [], "D": []}


def P2(zone, name, prompt, w, h, transparent=True, lane=None, walk=True, cut=True, tile=False, third=None, play=False,
       near=False, mid=False, fg=False, refs=None, ref_text=None):
    rt = ref_text or (L2_REF + (L2_THIRD if third else ""))
    if refs is None:
        refs = [K12, K07] + ([L2 + third] if third else [])
    text = STYLE.format(ref=rt, zone=L2_ZONE) + prompt
    if mid:
        text += L2_SPEED_MID
    if near:
        text += L2_SPEED_NEAR
    if fg:
        text += L2_FG + L2_SPEED_NEAR
    if play:
        text += L2_PLAY
    if lane:
        text += L2_LANE.format(pct=lane)
    if not walk:
        text += NOWALK
    if transparent and cut:
        text += CUTOUT
    if tile:
        text += TILE
    text += L2_NO + " " + L2_TAIL
    inp = {"prompt": text, "image_urls": refs, "image_size": {"width": w, "height": h},
           "output_format": "png", "quality": "high"}
    if transparent:
        inp["background"] = "transparent"
    specs2[zone].append({"name": name, "endpoint": EDIT, "out": out_l2(name), "input": inp})


P2("A", "l2_sky", "Paint only the empty SKY as a tall square backdrop: a clear desert sky at midday. The colour runs in "
   "level horizontal bands, even from the left edge to the right edge: at the very bottom a luminous pale turquoise "
   "haze above an unseen horizon, rising through clear bright turquoise into a deep saturated cerulean and cobalt blue "
   "at the very top, like the sky in the first reference image. Only a few small, soft, high wisps of white cloud, "
   "painted with loose visible gouache strokes. No sun disc, no big heaped clouds, no land, no mountains, nothing but "
   "sky.", 2048, 2048, transparent=False)

P2("A", "l2_clouds_a", "Paint only one long bank of towering white summer cumulus clouds, like the tall clouds at the "
   "upper right of the first reference image: heaped, billowing cauliflower towers of different heights rising from a "
   "flat, level base, brilliant warm white on their sunlit tops and right sides, soft blue-grey and lavender in their "
   "shadow sides and along the base, painted with bold gouache brushwork and crisp-edged paint shapes. The bank "
   "stretches across most of the picture width; its ends taper off and do not touch the edges, and its flat base is "
   "near the bottom edge. Only the clouds, on a fully transparent background: no sky colour behind or between them, "
   "no sun, no land.", 3072, 1536, cut=False)

P2("A", "l2_clouds_b", "Paint only a long, loose band of smaller fair-weather clouds: drifting rows of rounded white "
   "cumulus puffs of different sizes and a few long flat wisps, sunlit warm white on top with soft lavender and "
   "blue-grey undersides, thinning out toward both ends, which do not touch the edges of the picture, painted with "
   "crisp-edged gouache strokes. Only the clouds, on a fully transparent background: no sky colour behind or between "
   "them, no sun, no land.", 3072, 1024, cut=False)

VERSION_L2["l2_far_mesas"] = 2
P2("A", "l2_far_mesas", "Paint only a long range of DISTANT mesas and buttes far across the desert, in strict side view "
   "across the whole width of the picture: broad flat-topped mesas and a few square-sided buttes of an invented "
   "desert (no thin spires, no needles or pinnacles, nothing that looks like any famous real place), "
   "their cliffs softly banded in rose, cream and pale terracotta, their shadow sides lavender and soft blue-violet, "
   "hazy with distance like the far canyon in the middle of the first reference image. Their tops are at different "
   "heights, mostly in the lower half of the picture; above them the picture is empty and fully transparent. They "
   "stand on one level base line along the bottom edge." + L2_FAR, 3840, 1280, tile=True)

P2("A", "l2_far_rim", "Paint only the FAR RIM of the canyon in strict side view across the whole width of the picture: "
   "a long wall of banded sandstone cliffs a little way off, horizontal strata in terracotta, cream, rose and dusty "
   "mauve, deep blue-violet shadow in the recesses and along the foot, dark green junipers dotted along the top and on "
   "the ledges. Its top is a long, nearly level skyline with shallow steps, a few square shoulders and a few low "
   "notches, at about two thirds of the picture height; above it the picture is empty and fully transparent. Like the "
   "canyon walls at the right of the first reference image, but further away." + L2_FAR, 3840, 1280, tile=True,
   walk=False)

WALL = ("Paint only the near CANYON WALL in strict side view across the whole width of the picture, as a great cliff "
        "of banded sandstone rising from the bottom edge: bold horizontal strata in terracotta, warm cream, rose and "
        "dusty mauve, huge blocky buttresses and towers, deep clefts, overhangs and a few ledges, deep blue-violet "
        "shadow in the clefts and under the overhangs, a few dark green junipers and clumps of sage scrub clinging to "
        "the ledges, like the canyon walls in the first reference image. Its top is an irregular skyline: tall square "
        "towers and buttresses reaching close to the top edge in places, lower stepped shoulders in between, and one or "
        "two wide notches dropping to about half the picture height; above the skyline the picture is empty and fully "
        "transparent. The high midday sun from the upper right lights the tops and the right-facing planes warm cream "
        "and terracotta.")
P2("A", "l2_wall_a", WALL, 3840, 1280, lane="the bottom third", walk=False, cut=False, tile=True, mid=True)
P2("A", "l2_wall_b", "The FIRST reference image is a finished painting of this game's canyon wall. Paint the SAME "
   "canyon wall again with exactly the same colours, strata, light, brushwork and height, and the same cool shadowed "
   "lower third, but a DIFFERENT stretch of it a little further along the canyon: different towers, buttresses, notches "
   "and ledges, nothing copied or mirrored. In the middle third of this stretch the wall drops away into ONE WIDE LOW "
   "GAP, a side canyon opening, whose floor of low rounded rock is at about one fifth of the picture height, with "
   "steep cliff sides; above the gap's floor the picture is empty and fully transparent. " + WALL, 3840, 1280, lane="the bottom third", walk=False, cut=False,
   tile=True, mid=True, refs=[L2 + "l2_wall_a.png", K12, K07],
   ref_text="The FIRST reference image is a finished painting of this level's canyon wall, the piece to continue. The "
   "SECOND is the approved keyframe of this level. The THIRD is the approved keyframe of another level of the same "
   "game, for technique only.")
P2("C", "l2_wall_shade", "The FIRST reference image is a finished painting of this game's canyon wall. Paint the SAME "
   "kind of canyon wall, a different stretch of it, at the moment when the canyon's own shadow lies across the whole "
   "face: everything in cool blue-violet, dusky mauve, slate and indigo shade, soft and low in contrast, the strata "
   "still showing as gentle bands, the junipers dark green; only the very top edge of the skyline and the tops of the "
   "tallest towers catch a thin line of warm sunlight. Its skyline is lower and more broken than usual: two wide "
   "notches drop to about a third of the picture height. " + WALL.replace("The high midday sun from the upper right lights "
   "the tops and the right-facing planes warm cream and terracotta.", ""), 3840, 1280, lane="all", walk=False,
   cut=False, tile=True, mid=True, refs=[L2 + "l2_wall_a.png", K12, K07],
   ref_text="The FIRST reference image is a finished painting of this level's canyon wall in sunlight. The SECOND is "
   "the approved keyframe of this level. The THIRD is the approved keyframe of another level of the same game, for "
   "technique only.")

P2("B", "l2_road", "Paint only the GROUND of the play lane as a very wide strip of a dirt road along the canyon floor, "
   "seen from the side and a little above. The top fifth of the picture is the far edge of the road: a soft, low fringe "
   "of pale dust, small stones and a few low tufts of sage in shade. Below it the road surface: packed earth and dust "
   "in warm sand, dusty rose and terracotta, with two long, soft, perfectly horizontal wheel ruts running the whole "
   "width and a few scattered small pebbles; it is brightest just below the far edge, where the characters drive and "
   "walk, and comes toward the viewer getting darker and cooler, until the bottom edge is in deep violet-indigo shadow. "
   "Calm and soft: it scrolls past very fast in the game, so no sharp small detail, no high-contrast speckle, no "
   "streaks." + L2_GROUND, 3072, 1024, transparent=False)


P2("B", "l2_road_b", "The FIRST reference image is a finished painting of this game's dirt road strip. Paint the SAME road "
   "again with exactly the same colours, light, brushwork, the same two soft horizontal wheel ruts at the same heights, "
   "the same far edge in the top fifth and the same dark violet-indigo bottom edge, but a DIFFERENT stretch of it: the "
   "pebbles, dust patches and the low sage tufts along the far edge are in different places, nothing copied or "
   "mirrored. Calm and soft: it scrolls past very fast in the game, so no sharp small detail, no high-contrast speckle, "
   "no streaks." + L2_GROUND, 3072, 1024, transparent=False, refs=[L2 + "l2_road.png", K12, K07],
   ref_text="The FIRST reference image is a finished painting of this level's road strip, the piece to continue. The "
   "SECOND is the approved keyframe of this level. The THIRD is the approved keyframe of another level of the same game, "
   "for technique only.")
P2("B", "l2_ground_crack", "The FIRST reference image is a finished painting of this game's dirt road strip. Paint the "
   "SAME road with exactly the same colours, light, brushwork, ruts and far edge, but in the middle of the picture the "
   "road is broken by a CRACK straight across it: a gap about a quarter of the picture width, with steep, broken rock "
   "lips on both sides, dropping into a deep dark chasm whose rock walls fall away into deep indigo and black-violet "
   "darkness below. The road surface to the left and right of the gap is level and continues to the picture's side "
   "edges unchanged. Calm and soft; nothing standing on the road.", 3072, 1024, transparent=False,
   refs=[L2 + "l2_road.png", K12, K07], ref_text="The FIRST reference image is a finished painting of this level's road "
   "strip, the piece to continue. The SECOND is the approved keyframe of this level. The THIRD is the approved keyframe "
   "of another level of the same game, for technique only.")

ROCK3 = "l2_wall_a.png"
P2("B", "l2_mid_arch", "Paint only one GREAT NATURAL STONE ARCH of banded sandstone standing on its own in the canyon, in "
   "strict side view: two massive rock legs rising from a level base line along the bottom edge and joined high up by "
   "a thick curved span, a big open window of empty space under the span (fully transparent, the scenery behind will "
   "show through it), the arch about as wide as the picture and reaching close to its top edge. Bold horizontal strata "
   "in terracotta, cream, rose and dusty mauve, sunlit warm on its top and right-facing planes, deep blue-violet shadow "
   "under the span and on the left-facing planes, a couple of junipers on its shoulders. Like the arch in the far "
   "canyon of the first reference image, but close and large.", 3072, 2048, third=ROCK3, mid=True,
   lane="the bottom quarter", walk=False)
P2("B", "l2_mid_bridge", "Paint only a high ROPE BRIDGE across a narrow side gorge, in strict side view: on the left and on "
   "the right two tall columns of banded sandstone cliff rise from the bottom edge to near the top edge, and between "
   "them, high up near the top of the picture, an old rope-and-plank footbridge sags gently across the gap, hung on "
   "timber posts set on the two cliff tops, like the rope bridge in the first reference image. Between the two cliffs "
   "and below the bridge the picture is empty and fully transparent (the far canyon will show through). Bold strata in "
   "terracotta, cream, rose and mauve, sunlit tops, deep blue-violet shadow low down and in the gorge-facing sides, a "
   "few junipers on the cliff tops. Big simple forms: the bridge's ropes and planks are drawn as a few clear strong "
   "lines, not a fine mesh.", 3840, 1920, third=ROCK3, mid=True, lane="the bottom third")
P2("B", "l2_mid_hoodoos", "Paint only a group of HOODOO SPIRES of banded sandstone in strict side view: five to seven "
   "tall, slender rock spires of different heights standing close together on a shared rocky base along the bottom "
   "edge, each spire stacked from rounded banded drums in terracotta, cream, rose and mauve and capped with a "
   "darker flat cap rock; the tallest reach close to the top edge, the shortest a third of the way up. Sunlit warm on "
   "their right-facing sides, cool blue-violet on their left sides and at their feet, a few sage bushes at their base. "
   "Between and around the spires the picture is empty and fully transparent.", 3072, 2048, third=ROCK3, mid=True,
   lane="the bottom quarter")
P2("B", "l2_mid_slot", "Paint only a SLOT CANYON OPENING in a cliff, in strict side view: a broad block of banded "
   "sandstone cliff filling the picture from the bottom edge to near the top edge, split down the middle by a tall, "
   "narrow, winding slot: a deep cleft whose sculpted, wave-smoothed walls curve in and out, glowing warm orange and "
   "rose where reflected light falls high up inside it, deep violet and indigo in its depths, a thin strip of sky light "
   "at its very top. Bold strata on the cliff face in terracotta, cream, rose and mauve, junipers on the top edge. The "
   "cliff block's left and right sides are rough natural edges; around the cliff the picture is empty and fully "
   "transparent.", 3072, 2048, third=ROCK3, mid=True, lane="the bottom third")
P2("B", "l2_mid_slope", "Paint only a long ROCKFALL SLOPE in strict side view: a broad scree slope of broken sandstone that "
   "falls diagonally from high cliffs at the upper left down to a low, level foot along the bottom edge at the right, "
   "strewn with big rounded boulders resting on it, loose rubble fans, two or three junipers and sage clumps holding on "
   "to it; the cliffs at the top left are banded terracotta, cream and mauve, sunlit; the slope itself is mostly in "
   "cool blue-violet and dusky mauve shade, with warm light only along its upper edges. Above the diagonal skyline of "
   "the slope the picture is empty and fully transparent. Large simple masses, not fine gravel speckle.", 3840, 1920,
   third=ROCK3, mid=True, lane="the bottom third")
P2("B", "l2_mid_ledges", "Paint only THREE separate JUNIPER CLUMPS ON ROCK LEDGES, side by side with wide empty space "
   "between them, each a short broad shelf of banded sandstone (a broken-off ledge, flat on top and ragged underneath) "
   "with a gnarled dark-green juniper tree and a few sage bushes growing on it, like the junipers on the cliffs in the "
   "first reference image: one with a large wind-bent juniper, one with two small junipers, one with a juniper "
   "leaning out over the edge. Sunlit warm on top, cool blue-violet underneath. Each clump is separate; around and "
   "between them the picture is empty and fully transparent.", 3072, 1536, third=ROCK3, mid=True, cut=False)
P2("B", "l2_mid_ramps", "Paint only TWO separate RAMPS OF ROCK side by side with wide empty space between them, in strict "
   "side view, both rising from a level base line along the bottom edge: at the left, a NATURAL RAMP, a long tilted "
   "slab of banded sandstone rising gently from the ground at its left end to a blunt broken top edge at its right end "
   "about a quarter of the picture height up; at the right, a STONE RAMP, a long wedge of roughly cut, stacked "
   "sandstone blocks rising from the ground at its left end to a square top at its right end about a third of the "
   "picture height up. Both in cool shade (blue-violet, dusky mauve) with warm light only along their top edges. "
   "Around and between them the picture is empty and fully transparent.", 3072, 1536, third=ROCK3, near=True)

P2("B", "l2_play_arch", "Paint only a LOW ROCK ARCH that spans the road like a gateway, in strict side view: two short "
   "thick legs of banded sandstone at the left and right ends of the picture standing on a level base line along the "
   "bottom edge, and between them a thick rock span whose top is a broad, FLAT, LEVEL walkable crown running "
   "straight across the picture at about four fifths of the picture height, and whose underside is a wide, smooth, "
   "gently curved arch high enough to drive under; the open space under the span between the legs is empty and fully "
   "transparent. A few small sage tufts on the flat crown, no trees on it. Strata in terracotta, cream and mauve, "
   "the crown's top edge catching a thin warm rim of sunlight, everything else in cool shade. Above the flat crown "
   "the picture is empty and fully transparent.", 3072, 1536, third=ROCK3, play=True, near=True, walk=True)
OVER = ("Paint only a MASSIVE OVERHANG OF ROCK that hangs down from above, in strict side view: a huge slab of the "
        "canyon's banded sandstone that fills the picture from its top edge, where it is cut off cleanly, down to a "
        "hard, nearly FLAT, LEVEL UNDERSIDE about four fifths of the way down the picture; below the underside the "
        "picture is empty and fully transparent. The underside runs straight across most of the slab's width and is "
        "the clearest line in the picture: a dark, clean, solid lower edge with a thin bright warm rim of reflected "
        "light along it, and NO hanging roots, no dangling plants, no icicle-like spikes, no stalactites, no fringe, "
        "nothing thin hanging below it. The slab's left and right ends are rounded, broken rock faces that curve up "
        "into the top edge. Strata in terracotta, cream, rose and dusty mauve, mostly in cool blue-violet shade, a "
        "few sage tufts in cracks on its face. Big simple forms with clear planes: it sweeps past very fast in the "
        "game.")
P2("C", "l2_play_overhang_a", OVER, 2048, 2048, third=ROCK3, play=True, near=True, cut=False)
P2("C", "l2_play_overhang_b", "Paint a second, different overhang slab of the same kind: a different arrangement of "
   "strata, cracks and broken ends, the underside again flat, level and hard. " + OVER, 2048, 2048, third=ROCK3,
   play=True, near=True, cut=False)

P2("B", "l2_near_kit", "Paint only a SHEET of separate background props for a desert canyon, laid out in two rows with "
   "wide empty space between them, each standing on its own level base: three big rounded sandstone boulders of "
   "different sizes (one a pair leaning together), a low wide clump of sage brush, a round clump of dry desert grass, "
   "two weathered split-timber fence posts with no wire, and two low flat slabs of broken sandstone. In cool canyon shade "
   "(dusky mauve, blue-violet, slate, deep sage) with only a thin warm rim along their tops. Every prop is a clean "
   "cut-out on a FULLY TRANSPARENT background: no sky, no clouds, no blue, no ground plane between the props, no glow, "
   "halo or haze around them; the space around and between them is empty.", 3072, 1536, third=ROCK3, near=True,
   cut=False)
P2("B", "l2_fg_kit", "Paint only a SHEET of separate FOREGROUND props very close to the camera, laid out with wide empty "
   "space between them, each standing on its own level base: three large dark rounded boulders of different shapes, "
   "two low tufts of dry desert grass, and a low wide clump of sage brush.", 3072, 1536, third=ROCK3, fg=True, cut=False)

P2("A", "l2_ground_quarry", "Paint only the GROUND of a stone quarry floor as a very wide strip, seen from the side and a "
   "little above. The top fifth of the picture is the far edge: a low fringe of stone chips, small cut-stone offcuts "
   "and pale dust. Below it the floor: packed dust and crushed sandstone in warm sand, cream and dusty rose, a few flat "
   "worn slabs flush with the floor and faint chisel scars, getting darker and cooler toward the viewer until the "
   "bottom edge is in deep violet-indigo shadow." + L2_GROUND, 3072, 1024, transparent=False,
   refs=[L2 + "l2_road.png", K12, K07], ref_text="The FIRST reference image is a finished ground strip of this level "
   "(a dirt road): match its layout, light and colours, but paint a quarry floor. The SECOND is the approved keyframe "
   "of this level. The THIRD is the approved keyframe of another level of the same game, for technique only.")
P2("A", "l2_mid_quarry", "Paint only the TERRACED FACES OF A SANDSTONE QUARRY cut into the canyon wall, in strict side "
   "view: a broad cliff of banded sandstone in which great steps have been cut, three or four tall flat sawn faces with "
   "crisp square edges and level benches between them, rising like a giant staircase from lower left to upper right; "
   "the sawn faces show the strata as clean bands of terracotta, cream, rose and mauve, with faint vertical saw marks; "
   "a few stacked cut blocks wait on the benches; the natural cliff with junipers continues above and to the sides. "
   "Around the cliff the picture is empty and fully transparent.", 3840, 1920, third=ROCK3, mid=True,
   lane="the bottom third", walk=False)
P2("A", "l2_mid_crusher", "Paint only a STONE CRUSHER HOUSE of a quarry, in strict side view: a tall timber-framed house "
   "on heavy trestle legs with plank walls and a shingle roof, a big iron flywheel and a crusher hopper on its side, a "
   "covered conveyor gallery slanting up from the ground at the left into the house (the belt itself is not shown, "
   "only its timber housing), and a heap of crushed pale gravel pouring from a chute below it, like the crusher in the "
   "first reference image. Weathered grey-brown timber, rusty iron, pale stone dust. It stands on a level base line "
   "along the bottom edge.", 3072, 2048, third=ROCK3, mid=True, lane="the bottom third")
P2("A", "l2_mid_crane", "Paint only a tall timber QUARRY CRANE, a derrick, in strict side view: a stout timber mast held by "
   "diagonal timber legs and braces on a heavy timber base, a long timber boom angled up and out to the right with an "
   "iron pulley at its tip, a big wooden winch drum with iron bands at the foot of the mast, ropes running from the "
   "winch up the mast to the boom tip. The rope ENDS at the pulley on the boom tip: NO hook, NO hanging block, nothing "
   "hanging from the boom. Weathered timber, rusty iron. It stands on a level base line along the bottom edge.",
   2048, 2048, third=ROCK3, mid=True, lane="the bottom third")
P2("A", "l2_play_bench", "Paint only the BACK WALL OF THREE QUARRY BENCHES, in strict side view: a stepped face of sawn "
   "sandstone like a giant staircase of three level steps rising from left to right, each step a tall flat sawn face "
   "with a crisp square top edge; the three top edges are at about one third, one half and two thirds of the picture "
   "height, each running level for a third of the width. Clean horizontal strata on the sawn faces in soft cream, "
   "rose and mauve, faint saw marks. Above the steps the picture is empty and fully transparent.", 3072, 2048,
   third=ROCK3, play=True, walk=True)
P2("A", "l2_play_cliff", "Paint only a tall COLUMN OF CANYON ROCK with ledges, in strict side view: a narrow upright pillar "
   "of banded sandstone rising from a level base line along the bottom edge to the top edge, with three short rock "
   "brackets, thick tapering corbels of rock, jutting out from its right side at about one quarter, one half and three "
   "quarters of its height, each with a flat level top. A few small sage tufts in its cracks. Around the column the "
   "picture is empty and fully transparent.", 1536, 3072, third=ROCK3, play=True, walk=True)

P2("D", "l2_mid_gate", "Paint only THE CANYON GATE, in strict side view seen from the front: the canyon narrows to a slot "
   "between two towering cliffs of banded sandstone at the left and right edges, and the slot is closed by a HUGE "
   "double gate of heavy squared timbers bound with riveted steel plates and iron straps, the two doors shut and "
   "barred, filling the slot from the ground to about two thirds of the picture height; on top of the gate a timber "
   "gallery with a plank parapet joins two timber watch platforms built out on brackets from the cliffs to either "
   "side. Sunlit tops on the cliffs, the gate in cool shade with warm light glancing on the steel bands. It stands on a "
   "level base line along the bottom edge; above the cliffs the picture is empty and fully transparent.", 3072, 2048,
   third=ROCK3, mid=True, lane="the bottom third")
P2("D", "l2_mid_gate_open", "The FIRST reference image is a finished painting of this level's canyon gate. Paint EXACTLY "
   "the same picture, every cliff, timber, gallery and platform in the same place with the same colours and light, "
   "with one change: the two great doors now stand OPEN, swung back inward, so the slot between them is an opening "
   "onto the deep, shadowed canyon road beyond, in deep violet and indigo with a warm glimpse of sunlit cliff far "
   "behind. Everything else unchanged.", 3072, 2048, refs=["@art-src/l2/bg/l2_mid_gate.png", K12, K07],
   ref_text="The FIRST reference image is the finished gate to repaint with its doors open. The SECOND is the approved "
   "keyframe of this level. The THIRD is the approved keyframe of another level of the same game, for technique only.",
   mid=True, lane="the bottom third")


L2P2_FINISH = (" FINISH, the most important thing: paint it with the density and crispness of detail of the two keyframes: "
               "sandstone built of stacked blocks with joints and cracks at uneven spacing, chipped and eroded edges and "
               "corners, crisp fractured strata with thin darker and paler lines inside each band, desert-varnish streaks "
               "running down the faces, narrow ledges with tufts of dry grass and sage, rubble and fallen chips on the "
               "shelves, dry-brush stone texture. Not smooth, not airbrushed, no soft rounded featureless lumps, no plain "
               "flat areas.")
L2P2_SUN = (" LIGHT: a high, strong midday sun. Above a clear shadow line the rock is in full sun: its tops and upper faces "
            "glow warm cream, pale gold and warm orange, the bands rich terracotta and cream (terracotta, not pink), the "
            "planes turned away from the sun in blue-violet. The shadow line is the cast shadow of the opposite canyon rim "
            "falling across this wall: a crisp, slightly ragged edge running across the whole width at about {h} of the "
            "picture height from the bottom, stepping up and down a little over the buttresses.")
L2P2_SHADE = (" Below that line, {pct} of the picture stands directly behind the running characters in the game. It lies in "
              "the cool shadow: blue-violet, dusky mauve, slate and indigo-brown, clearly darker and lower in contrast than "
              "the sunlit rock above, but FULLY PAINTED with the same care: the strata continue through it in subdued cool "
              "values, with cracks, joints and chipped block edges; talus slopes, scree fans and fallen blocks gather at its "
              "foot; a few dark sage and juniper scrub clumps; a little warm bounce light catches the upper edges of ledges "
              "and blocks. No sunlit spots, no orange or yellow inside the shadow. Shade, not fog: no mist, no haze, no "
              "milky wash.")
L2P2_KEEP = ("KEEP ITS COMPOSITION EXACTLY: the same outline, the same masses, notches and openings in the same places and "
             "at the same heights, the same width and height; where it is empty and transparent now, it stays empty and "
             "fully transparent. REPAINT it to the finish and the light of the SECOND reference image, the approved "
             "keyframe of this level.")


def P2b(zone, name, prompt, w, h, first, **kw):
    VERSION_L2[name] = 2
    kw.setdefault("refs", [L2 + first, K12, K07])
    kw.setdefault("ref_text", "The FIRST reference image is the piece to repaint, as it is now. The SECOND is the "
                  "approved keyframe of this level. The THIRD is the approved keyframe of another level of the same "
                  "game, for its painting technique and richness only. The composition to keep is the FIRST image's; "
                  "from the SECOND and THIRD take only their light, finish and technique.")
    P2(zone, name, prompt, w, h, **kw)


P2b("A", "l2_wall_a", "The FIRST reference image is this level's canyon wall as it is now. " + L2P2_KEEP + " The "
    "junipers stay in the same places." + L2P2_FINISH + L2P2_SUN.format(h="two fifths")
    + L2P2_SHADE.format(pct="the bottom third"), 3840, 1280, "l2_wall_a.png", cut=False, tile=True)
P2b("A", "l2_wall_b", "The FIRST reference image is this level's canyon wall as it is now, the stretch with the wide low "
    "gap of a side canyon in its middle. " + L2P2_KEEP + " The gap stays exactly where it is, as wide, with its floor "
    "of low rock at the same height and only empty transparent space above that floor. The junipers stay in the same "
    "places." + L2P2_FINISH + L2P2_SUN.format(h="two fifths") + L2P2_SHADE.format(pct="the bottom third"), 3840, 1280,
    "l2_wall_b.png", cut=False, tile=True)
P2b("C", "l2_wall_shade", "The FIRST reference image is this level's canyon wall in the convoy stretch, as it is now. "
    + L2P2_KEEP + L2P2_FINISH + " LIGHT: the canyon's own shadow lies across almost the whole face; only the top fifth, "
    "the skyline and the tops of the towers, is in full warm sun (cream, pale gold, warm orange), above a crisp, "
    "slightly ragged shadow line." + L2P2_SHADE.format(pct="everything below the top fifth"), 3840, 1280,
    "l2_wall_shade.png", cut=False, tile=True)

L2P2_ROAD = ("Paint only the GROUND of the play lane as a very wide strip of a dirt road along the canyon floor, seen from "
             "the side and a little above, in the light and finish of the SECOND reference image (the approved keyframe). "
             "Keep the layout of the FIRST reference image (the road as it is now): the same far edge in the top fifth "
             "and the same bands at the same heights. From top to bottom, every band running perfectly level from the "
             "left edge to the right edge: the far VERGE, where the road meets the foot of the rock: gravel, small and "
             "medium stones, a few flat rocks and tufts of dry grass and low sage, partly sunlit; then the far WHEEL RUT, "
             "a broad, shallow trough of darker, cooler packed earth with soft tyre marks; then the CROWN between the "
             "ruts, a broad raised band of paler, sun-bleached dust that catches the light, warm cream and pale sand; then "
             "the near wheel rut, broad and darker; then the near edge, falling into cool violet-indigo shade at the "
             "bottom edge. Along its length the colour varies in broad, gentle patches: warm sunlit sand and terracotta "
             "here, cooler mauve shade there, a few darker patches and flat stones pressed into the surface. Painted with "
             "broad, confident gouache strokes: rich, textured painted ground, not a gradient, but its shapes are LARGE "
             "and soft because it scrolls past fast: no fine high-contrast speckle, no streaks, no motion blur.")
L2P2_GROUND = (" The texture is even along the whole strip so it can be repeated side by side: no single large object, "
               "nothing that points left or right. On the road surface itself nothing stands up: the stones and tufts "
               "are only along the far verge.")
P2b("B", "l2_road", L2P2_ROAD + L2P2_GROUND, 3072, 1024, "l2_road.png", transparent=False)
P2b("B", "l2_road_b", "The FIRST reference image is a finished painting of this game's dirt road strip. Paint the SAME "
    "road again with exactly the same colours, light, brushwork, the same broad ruts and pale crown at the same "
    "heights, the same verge and the same shaded bottom edge, but a DIFFERENT stretch of it: the stones, flat rocks, "
    "tufts, sunlit and shaded patches are in different places, nothing copied or mirrored. Large soft shapes, no fine "
    "speckle, no streaks." + L2P2_GROUND, 3072, 1024, "l2_road_v2.png", transparent=False,
    ref_text="The FIRST reference image is a finished painting of this level's road strip, the piece to continue. The "
    "SECOND is the approved keyframe of this level. The THIRD is the approved keyframe of another level of the same "
    "game, for technique only.")
P2b("B", "l2_ground_crack", "The FIRST reference image is a finished painting of this game's dirt road strip. Paint the "
    "SAME road with exactly the same colours, light, brushwork, ruts, crown and verge, but in the middle of the picture "
    "the road is broken by a CRACK straight across it: a gap about a quarter of the picture width, with steep, broken "
    "rock lips on both sides, dropping into a deep dark chasm whose rock walls fall away into deep indigo and "
    "black-violet darkness below. The road surface to the left and right of the gap is level and continues to the "
    "picture's side edges unchanged. Nothing standing on the road.", 3072, 1024, "l2_road_v2.png", transparent=False,
    ref_text="The FIRST reference image is a finished painting of this level's road strip, the piece to continue. The "
    "SECOND is the approved keyframe of this level. The THIRD is the approved keyframe of another level of the same "
    "game, for technique only.")
P2b("A", "l2_ground_quarry", "The FIRST reference image is this level's quarry floor strip as it is now. Keep its layout: "
    "the same far edge in the top fifth and the same bands at the same heights, every band level from the left edge "
    "to the right edge. REPAINT it to the light and finish of the SECOND reference image, with much more to look at "
    "(it is walked at normal speed): stone chips and flakes, two shallow cart ruts running level along it, cut-stone "
    "offcuts and small squared blocks lying flat, pale chalky dust drifts, flat worn slabs with chisel scars and drill "
    "marks, sunlit patches of warm cream and sand light alternating with cool mauve shade; the far edge a fringe of "
    "stone chips, offcuts and a few dry tufts; the bottom edge in deep violet-indigo shade. Rich painted ground, not "
    "a gradient." + L2P2_GROUND, 3072, 1024, "l2_ground_quarry.png", transparent=False)
P2b("A", "l2_play_bench", "The FIRST reference image is the back wall of three quarry benches as it is now: a stepped "
    "face of sawn sandstone, three level steps rising from left to right. " + L2P2_KEEP + " Above all, the three top "
    "edges stay exactly at the same heights and run level over the same lengths. Make it a WORKED QUARRY: tool and "
    "drill marks on the sawn faces (rows of vertical drill-hole grooves, chisel scars), block joints at uneven "
    "spacing, chipped edges and corners, rubble and stone chips lying on the treads, a timber ladder leaning against "
    "the tallest face, two timber props wedged against a face, a coil of rope on a tread, a small stack of cut blocks "
    "standing against the back of a tread (low, below the next step's edge). LIGHT: the top surface of every tread in "
    "warm sun with a crisp cream rim of light along each top edge; the sawn faces below in cool blue-violet and mauve "
    "shade with the cast shadow of each edge above and of the ladder and props; the strata still showing on the faces "
    "in subdued cool bands." + L2P2_FINISH, 3072, 2048, "l2_play_bench.png")
P2b("A", "l2_play_cliff", "The FIRST reference image is a tall column of canyon rock with three rock brackets jutting "
    "from its right side, as it is now. " + L2P2_KEEP + " Above all, the three brackets stay exactly where they are, "
    "with their flat tops at the same heights. Repaint the rock with the keyframe's finish, the brackets' flat tops in "
    "warm sun with a crisp cream rim of light along their edges, the column's faces below in cool blue-violet shade "
    "with the brackets' cast shadows." + L2P2_FINISH, 1536, 3072, "l2_play_cliff.png")
L2P2_OVER = (" " + "Keep its size, the height of its flat underside and the line of that underside exactly. Repaint it as "
             "the canyon's rock: horizontal strata in subdued terracotta, cream and mauve within cool blue-violet shade, "
             "joints, cracks and chipped block edges, desert-varnish streaks. Its UNDERSIDE stays a hard, nearly flat, "
             "level line across most of the width and the clearest line in the picture: a dark, clean lower face with a "
             "thin, crisp warm rim of reflected light running along the whole lower edge; nothing hangs below it: no "
             "roots, no plants, no spikes, no fringe. BOTH ENDS of the slab are inside the picture with a little empty "
             "transparent space beside them, each painted as a rounded, broken rock face that curves up into the top "
             "edge, with its own light and shade, never cut off flat. The top of the slab is cut off cleanly by the top "
             "edge. Below the underside and beside the ends the picture is empty and fully transparent.")
P2b("C", "l2_play_overhang_a", "The FIRST reference image is a massive overhang of rock hanging down from above, as it "
    "is now." + L2P2_OVER + L2P2_FINISH, 2048, 2048, "l2_play_overhang_a.png", cut=False)
P2b("C", "l2_play_overhang_b", "The FIRST reference image is a massive overhang of rock hanging down from above, as it "
    "is now." + L2P2_OVER + L2P2_FINISH, 2048, 2048, "l2_play_overhang_b.png", cut=False)
P2b("B", "l2_play_arch", "The FIRST reference image is a low rock arch that spans the road like a gateway, as it is "
    "now: two thick legs of banded sandstone and a thick span with a broad, flat, level crown. " + L2P2_KEEP + " Above "
    "all, the flat crown stays exactly as high and as long, perfectly level, and the opening under the span keeps "
    "its shape. Repaint the rock as the canyon's sandstone: blocky strata with joints and cracks at uneven spacing, "
    "chipped edges, desert-varnish streaks, a few small sage tufts in cracks and on the crown, rubble at the feet of "
    "the legs. LIGHT: only the crown's top surface is in warm sun, with a crisp cream rim of light along its edge; the "
    "faces of the span and the legs are in cool blue-violet and dusky mauve shade, the strata showing as subdued "
    "cool bands, a little warm bounce light on the upper edges of the blocks, deep indigo shade on the underside of "
    "the span." + L2P2_FINISH, 3072, 1536, "l2_play_arch.png")
P2b("B", "l2_mid_hoodoos", "The FIRST reference image is a group of hoodoo spires of banded sandstone, as it is now. " +
    L2P2_KEEP + " Every spire keeps its outline, height and place, and its cap rock. Repaint the rock as the canyon's "
    "sandstone: each spire built of stacked, eroded drums and blocks with crisp fractured strata (thin darker and paler "
    "lines inside each band), chipped and undercut edges where the softer bands weather back, cracks and joints at "
    "uneven spacing, desert-varnish streaks running down from the cap rocks, small ledges with tufts of dry grass, "
    "rubble and fallen chips around the shared base. LIGHT: a high, strong sun from the right: the right-facing sides "
    "and the tops of the drums glow warm cream, pale gold and terracotta (terracotta, not pink) with a crisp cream rim "
    "of light along each cap rock; the left sides turn to cool blue-violet. The bottom quarter, the shared base and the "
    "feet of the spires, lies in cool shade: dusky mauve, slate and indigo-brown, fully painted but darker and lower in "
    "contrast, a few dark sage clumps, a little warm bounce light on upper edges." + L2P2_FINISH, 3072, 2048,
    "l2_mid_hoodoos.png")
VERSION_L2["l2_far_rim_b"] = 1
P2("A", "l2_far_rim_b", "The FIRST reference image is a finished painting of this level's far canyon rim. Paint the "
   "SAME far rim again, with exactly the same colours, haze, light, brushwork and the same skyline height, but a "
   "DIFFERENT stretch of it a little further along: different shoulders, notches and junipers, nothing copied or "
   "mirrored. Its top is a long, nearly level skyline with shallow steps, a few square shoulders and low notches at "
   "about two thirds of the picture height; above it the picture is empty and fully transparent." + L2_FAR, 3840, 1280,
   tile=True, walk=False, refs=[L2 + "l2_far_rim.png", K12, K07],
   ref_text="The FIRST reference image is a finished painting of this level's far canyon rim, the piece to continue. "
   "The SECOND is the approved keyframe of this level. The THIRD is the approved keyframe of another level of the same "
   "game, for technique only.")


L2P3_LINE = (" THE SHADOW LINE, the most important thing about the light: the opposite canyon rim, outside the picture, "
             "casts a HARD-EDGED SHADOW across this rock. Above the line the rock is in full, strong midday sun: its tops, "
             "ledges and upper faces glow bright warm cream, pale gold and warm orange, the brightest cream along the top "
             "edges; below the line everything, every band, ledge, block and juniper, is in cool shadow: blue-violet, "
             "dusky mauve, slate and indigo-brown. The line itself is a SHARP, CLEAN EDGE, like the edge of a cast shadow "
             "on a sunny day, not a gradient and not a soft fade. It runs across the whole width at about {h} of the "
             "picture height from the bottom, nearly level, stepping up and down a little as it falls over buttresses "
             "and recesses{ends}. The darkest accents, near-black indigo, are in the cracks, under the ledges and in the "
             "recesses below the line.")
L2P3_ENDS = ", and it meets the left and right edges of the picture at the same height"


def P3b(zone, name, prompt, w, h, first, version, **kw):
    VERSION_L2[name] = version
    kw.setdefault("refs", [L2 + first, K12, K07])
    kw.setdefault("ref_text", "The FIRST reference image is the piece to repaint, as it is now. The SECOND is the "
                  "approved keyframe of this level. The THIRD is the approved keyframe of another level of the same "
                  "game, for its painting technique and richness only. The composition to keep is the FIRST image's; "
                  "from the SECOND and THIRD take only their light, finish and technique.")
    P2(zone, name, prompt, w, h, **kw)


P3b("A", "l2_wall_c", "The FIRST reference image is a stretch of this level's canyon wall, as it is now. Keep its left "
    "two thirds exactly as they are: the same outline, buttresses, junipers, strata, colours and finish. Keep its right "
    "end, the last tenth of the width, as it is too, at the same height, so it still joins the next stretch of wall. "
    "ONE CHANGE OF SHAPE: from about two thirds of the width to about nine tenths, the top of the wall falls away into a "
    "WIDE, DEEP DIP: the rim steps down in broken sandstone ledges to a rough, level rock shoulder at about two fifths "
    "of the picture height, runs along that low shoulder for a while, then climbs again in steps to the right end. Above "
    "that low shoulder the picture is empty and fully transparent: a broad open window where the sky and the far "
    "canyon will show through. The stepped sides of the dip are sandstone ledges with a juniper or two on them."
    + L2P2_FINISH + L2P3_LINE.format(h="45 percent (a little under half)", ends=L2P3_ENDS)
    + L2P2_SHADE.format(pct="the bottom third"), 3840, 1280, "l2_wall_a_v2.png", 1, cut=False, tile=True)
P3b("A", "l2_wall_b", "The FIRST reference image is this level's canyon wall as it is now, the stretch with the wide low "
    "gap of a side canyon in its middle. " + L2P2_KEEP + " The gap stays exactly where it is, as wide, with its floor "
    "of low rock at the same height and only empty transparent space above that floor. The junipers stay in the same "
    "places." + L2P2_FINISH + L2P3_LINE.format(h="45 percent (a little under half)", ends=L2P3_ENDS)
    + L2P2_SHADE.format(pct="the bottom third"), 3840, 1280, "l2_wall_b_v2.png", 3, cut=False, tile=True)
P3b("B", "l2_mid_ledges", "The FIRST reference image is three separate juniper clumps on broken-off rock ledges, as it "
    "is now. " + L2P2_KEEP + " Each ledge keeps its outline, size and place and its junipers. Repaint the rock as the "
    "canyon's sandstone: a short broad shelf of stacked blocks with crisp fractured strata, chipped and broken edges, "
    "a ragged underside with hanging blocks, desert-varnish streaks, small tufts of dry grass and sage. LIGHT: the flat "
    "tops and upper edges in full warm sun with a crisp cream rim of light, the faces below in cool blue-violet and "
    "dusky mauve, the undersides in deep indigo shadow; the junipers dark green with warm light on their tops."
    + L2P2_FINISH, 3072, 1536, "l2_mid_ledges.png", 2, cut=False)
P3b("B", "l2_mid_slope", "The FIRST reference image is a long rockfall slope below high cliffs, as it is now. "
    + L2P2_KEEP + " The diagonal skyline, the boulders on the slope and the junipers stay in the same places. Repaint "
    "the cliffs at the upper left as the canyon's sandstone (stacked blocks, crisp fractured strata, cracks and joints, "
    "varnish streaks) and the slope as broken sandstone: big angular blocks and slabs resting on it, broad rubble fans "
    "built of large plain chunks, the boulders with chipped facets and dark crevices beneath them." + L2P2_FINISH
    + L2P3_LINE.format(h="70 percent", ends="") + L2P2_SHADE.format(pct="the bottom half"), 3840, 1920,
    "l2_mid_slope.png", 2)
P3b("B", "l2_mid_slot", "The FIRST reference image is a cliff split by a tall, narrow, winding slot canyon, as it is "
    "now. " + L2P2_KEEP + " The slot keeps its outline, width and curves, with its thin strip of sky light at the very "
    "top. Repaint the cliff face as the canyon's sandstone: stacked blocks, crisp fractured strata, cracks and joints at "
    "uneven spacing, chipped edges, varnish streaks, junipers on the top edge; inside the slot the sculpted, "
    "wave-smoothed walls glow warm orange and rose high up where reflected light falls and sink to deep violet and "
    "near-black indigo in its depths." + L2P2_FINISH + L2P3_LINE.format(h="half", ends="")
    + L2P2_SHADE.format(pct="the bottom third"), 3072, 2048, "l2_mid_slot.png", 2)
VERSION_L2["l2_fg_kit2"] = 1
P2("B", "l2_fg_kit2", "Paint only a SHEET of six separate FOREGROUND SILHOUETTES very close to the camera, laid out in one "
   "row with wide empty space between them, each standing on its own level base along the bottom edge, each one single "
   "connected shape: (1) the trunk of an old juniper tree, a thick twisted trunk rising from a small rock at the bottom "
   "and leaning to the right as it climbs to near the top of the picture, with three heavy rounded masses of dark "
   "foliage at its top; (2) a big rounded boulder with a few tufts of dry grass at its foot; (3) a heavy squared timber "
   "beam leaning at a steep angle against a block of cut stone, with an iron band near its top and a coil of rope at "
   "its foot; (4) a long low rock shelf with a flat top, three times as wide as it is tall; (5) two big rounded boulders "
   "side by side, touching; (6) a broad low dome of sage brush. All of them dark and plain, big simple shapes.",
   3072, 1536, third="l2_fg_kit.png", fg=True, cut=True)


K13 = "@concept/13-storm-harbour-keyframe.png"
L3 = "@art-src/l3/bg/"
VERSION_L3 = {}


def out_l3(name):
    v = VERSION_L3.get(name, 1)
    return f"art-src/l3/bg/{name}{'' if v == 1 else f'_v{v}'}.png"


L3_REF = ("The FIRST reference image is the approved keyframe of this level: a harbour at night in a thunderstorm, with "
          "towering storm clouds lit violet-white from inside, a green-black sea with white-capped waves, a stone "
          "breakwater, far dock sheds and dockside cranes with warm lit windows, and a rusty bollard with a hawser in the "
          "foreground. Ignore its aircraft, its flying figures, its gunboat and its warship: paint none of them. The "
          "SECOND is the approved keyframe of another level of the same game, for its painting technique and richness "
          "only, not its colours, its daylight or its subject.")
L3_ZONE = ("This piece belongs to the STORM HARBOUR at NIGHT in a thunderstorm: deep teal, navy and blue-green shadows, "
           "greyed slate and wet dark stone, rust and sea-grey steel, warm amber-gold pools of electric floodlight on wet "
           "surfaces, and pale violet-white light glowing inside the storm clouds. Dark but never murky: clear shapes, "
           "crisp edges, every wet surface catching a little light, real light sources (electric floodlights, lit "
           "windows) in every part of the scene.")
L3_TAIL = ("Hand-painted gouache background art for a side-scrolling game, matching the first reference keyframe exactly "
           "in technique, brushwork and palette, at night in a storm: warm amber floodlight and pale violet storm light, "
           "deep teal and navy shadows. Strict side view with a level horizon, no perspective convergence toward a "
           "vanishing point in the middle. No rain streaks (the game draws its own rain), no lightning bolts. No "
           "characters, no vehicles, no animals, no birds, no text, no numbers, no flags, no lanterns, no antennas.")
L3_NO = (" Absolutely none of these anywhere: no people, no soldiers, no sailors, no characters, no animals of any kind, no "
         "birds, no seagulls, no bats, no owls, no moths or insects, no fish, no jellyfish, no aircraft, no seaplanes, no "
         "airships, no blimps, no balloons of any kind, no lighthouse, no tower with a light on top, no beacon, no "
         "lanterns, no round globe lamps, no ball-shaped lamps, no lamp on top of any pole, post or mast, no light at "
         "the top of any mast, no hanging lamps, no oil lamps, no candles, no fire, no burning drums, no braziers, no "
         "campfire, no smoke, no sun, no sun rays, no sunbeams fanning out, no radio "
         "masts, no antennas, no aerials, no wires, no power lines, no radar, no dishes, no telephone poles, no "
         "telephones, no trains, no railway tracks, no rails on the ground, no rockets, no signal flares, no fireworks, no "
         "meteors, no shooting stars, no streaks of light in the sky, no lightning bolts, no rain streaks, no moon, no "
         "stars, no tower blocks, no high-rise buildings, no skyscrapers, no ferris wheel, no big wheel, no churches, no "
         "domes, no spires, no religious buildings or symbols, no real landmarks, no statues, no monuments, no flags, no "
         "ensigns, no pennants, no banners, no bunting, no emblems, no insignia, no roundels, no crests, no hull numbers, "
         "no ship names, no signs, no posters, no text, no letters, no numbers, no symbols, no coloured bands on funnels, "
         "no red-white-black colour blocks, no burning or wrecked buildings, no wrecked ships.")
L3_LAMP = (" Every lamp is an electric FLOODLIGHT with a FLAT RECTANGULAR head: a shallow steel box with a ribbed glass "
           "lens on its face, tilted downward on a short bracket, fixed to the SIDE of a wall, a mast, a post or a cab, "
           "throwing warm amber light downward. Never a round lamp, never a globe, never a ball of light, never a lamp "
           "standing on top of a pole or a mast, never a lantern, never a flame. Masts and posts end at the top in a "
           "plain flat cap or a small plain crossbar, with nothing standing on top.")
L3_SHIP = (" Any ship is squat, chunky and toy-like, an invented design that looks like no real class of ship: rust-red "
           "and sea-grey with at most one bone-white stripe, plain dark funnel with no bands, masts that are short plain "
           "thick poles ending in a plain flat cap or a small plain crossbar (a rectangular floodlight on a bracket on "
           "the mast's side, below the top), and no markings of any kind.")
L3_FINISH = (" FINISH, the most important thing: paint it with the density and crispness of detail of the first "
             "keyframe: riveted steel plates with seams and rust streaks, chipped paint, stone blocks with joints and "
             "chipped edges, wet surfaces with sharp little highlights and broken reflections, dry-brush texture. Not "
             "smooth, not airbrushed, no soft featureless lumps, no plain flat areas.")
L3_LANE = (" IMPORTANT for the game: {pct} of this picture stands directly behind the running characters. Paint that "
           "part DARK and GREYED: deep slate-teal, charcoal-navy and wet blue-black, a clear step darker than the "
           "characters in front of it and lower in contrast, but fully painted with its form and detail; no saturated "
           "blue, no royal or cobalt blue, no mustard yellow, no orange and no coral there, only a few small warm lit "
           "windows or lamp glints. Dark, not foggy: no mist, no haze, no milky wash. The warm floodlight, the brightest "
           "storm light and the finest detail are higher up in the picture.")
L3_FAR = (" It is far away: bluer, hazier and lower in contrast than the near scenery and simpler in detail, dark "
          "slate-blue silhouettes, but still rich in colour, not pale or washed out, with many small warm amber lights.")
L3_PLAY = (" IMPORTANT for the game: this picture stands directly behind the running and jumping characters at many "
           "heights, so its lower half is dark and greyed (deep slate-teal, charcoal-navy, wet blue-black, never "
           "saturated blue, never mustard, orange or coral) and calm in value, while the warm floodlight catches only "
           "its upper parts. Still richly painted.")
L3_FG = (" It is very close to the camera and in deep shadow: near-black blue-green, dark slate and wet charcoal, almost a "
         "silhouette but still painted with its form, with only a thin rim of warm amber floodlight and a little pale "
         "storm light along its upper edges.")
L3_STREAM = (" In the game this layer slides past while the heroine flies at speed, so its beauty is in BROAD horizontal "
             "bands and BIG simple forms with clear planes of light and shadow, not in fine speckled detail.")

L3_EMPTY = (" Behind and above the buildings and cranes there is NOTHING: no sky, no clouds, no storm, no glow, no "
            "light beams or cones of light in the air; only empty, fully transparent space, so the cut-out's top edge is "
            "the roofs and the cranes themselves.")

specs3 = {"A": [], "B": []}


def P3(zone, name, prompt, w, h, transparent=True, lane=None, cut=True, tile=False, play=False, far=False, fg=False,
       stream=False, lamp=True, ship=False, finish=True, refs=None, ref_text=None):
    rt = ref_text or L3_REF
    refs = refs or [K13, K07]
    text = STYLE.format(ref=rt, zone=L3_ZONE) + prompt
    if lamp:
        text += L3_LAMP
    if ship:
        text += L3_SHIP
    if finish:
        text += L3_FINISH
    if far:
        text += L3_FAR
    if stream:
        text += L3_STREAM
    if fg:
        text += L3_FG
    if play:
        text += L3_PLAY
    if lane:
        text += L3_LANE.format(pct=lane)
    if transparent and cut:
        text += CUTOUT
    if tile:
        text += TILE
    text += L3_NO + " " + L3_TAIL
    inp = {"prompt": text, "image_urls": refs, "image_size": {"width": w, "height": h},
           "output_format": "png", "quality": "high"}
    if transparent:
        inp["background"] = "transparent"
    specs3[zone].append({"name": name, "endpoint": EDIT, "out": out_l3(name), "input": inp})


P3("A", "l3_sky", "Paint only the night SKY of a thunderstorm as a tall square backdrop, filled from edge to edge with "
   "storm clouds in strict side view: huge heaped thunderhead towers and rolling, billowing cloud masses with clear, "
   "sculpted forms and crisp edges, layered in depth, so that every cloud shape reads clearly. The cloud bodies are "
   "deep navy, slate-teal and indigo, darkest at the very top of the picture. In three places in the lower two thirds "
   "of the picture the clouds are lit from INSIDE by a soft pale violet-white glow, like the clouds in the first "
   "reference image, which rims the billows around it with pale light; between these glows the cloud bodies stay calm "
   "and dark. Along the very bottom the cloud undersides are a greyed dark teal with a faint warm amber glow from "
   "harbour lights far below. No lightning bolts, no rain streaks, no moon, no stars, no land, no sea, no horizon, "
   "nothing but clouds.", 2048, 2048, transparent=False, lamp=False, finish=False)
P3("A", "l3_clouds", "Paint only one long band of dark, ragged, low STORM CLOUD drifting across the whole picture: rolling "
   "billows and torn scud in deep navy and slate-teal, their upper edges and the tops of the billows caught by pale "
   "violet-grey light from above, their undersides darker; broken into a few big masses with gaps of empty space "
   "between them. Only the clouds, on a fully transparent background: no sky colour behind or between them, no land, "
   "no sea, no lightning, no rain.", 3840, 1280, cut=False, tile=True, lamp=False, finish=False)
P3("A", "l3_sea", "Paint only the open SEA at night in a storm, in strict side view from just above the water, filling "
   "the whole picture from edge to edge. The top edge of the picture is the far horizon of the sea, a level line with "
   "nothing on it; just below it the water is a dark band of small far waves, and the waves grow steadily larger toward "
   "the bottom of the picture, where the nearest swells are big, rounded and glossy. Deep green-black, bottle green and "
   "dark teal water; pale aqua light in the thin crests, crisp white caps and blown spray along the crests, lacy white "
   "foam across the backs of the waves; and in a few places long broken streaks of warm amber-gold reflection from "
   "distant floodlights lying on the wave faces. The waves run evenly across the picture from left to right, so the "
   "strip can be repeated side by side; nothing large or eye-catching sits at either end. No boats, no ships, no land, "
   "no breakwater, no sky, no rain.", 3840, 1280, transparent=False, lamp=False)
VERSION_L3["l3_far_harbour"] = 2
P3("A", "l3_far_harbour", "Paint only the FAR SIDE OF A HARBOUR at night as a long, LOW, DISTANT skyline seen from across "
   "the water, in strict side view across the whole width of the picture, everything small and far away. The skyline "
   "is low: it fills only the BOTTOM HALF of the picture, and the top half is empty. Along the bottom, a band of dark "
   "water with broken warm reflections of lights; on it a long, low breakwater of squared stone blocks with a few white "
   "splashes against it, running across the whole width. Behind it, from left to right and never repeating: a long "
   "low dock shed with a row of warm lit windows; a tall dockside crane on four legs with its jib raised high; a short "
   "stack of containers; a squat cargo ship at anchor in front of the breakwater with a few lit portholes; a wide low "
   "warehouse with a shallow roof; two smaller cranes of different heights, one with its jib lowered; a cluster of "
   "small sheds with lit doorways; a second, smaller ship at anchor; a long shed with a few lit windows at the right "
   "end. Every building, crane and ship has its own size and shape. Dark slate-blue and charcoal silhouettes with many "
   "small warm amber lights. Only low buildings: nothing tall except the crane jibs. The breakwater has NOTHING "
   "standing on it or at its ends: no tower, no light, no beacon." + L3_EMPTY, 3840, 1280, far=True, tile=True,
   ship=True, cut=False)
VERSION_L3["l3_mid_docks"] = 2
P3("A", "l3_mid_docks", "Paint only TWO GROUPS OF DOCK BUILDINGS on a quay at night, as one cut-out strip across the "
   "whole width of the picture, in strict side view. The left group fills about the left half: long low dock sheds "
   "and a warehouse of corrugated iron and dark brick with shallow pitched roofs and wide loading doors, a stack of "
   "plain ribbed shipping containers two and three high in dull rust red, dark teal and sea-grey (no markings), and "
   "behind them the tall lattice legs and raised lattice jib of one dockside crane. Then a WIDE OPEN GAP, about a "
   "fifth of the width, with nothing in it at all (fully transparent down to the bottom edge). The right group fills "
   "the rest up to the right edge: another long low shed, a lower stack of containers and a second crane. The left "
   "and right edges of the picture cut through buildings at about the same height. Warm amber light only HIGH UP: lit "
   "windows under the eaves, caged floodlights on the crane cabs and on brackets at the roof line glowing as small "
   "bright lamps, their light on the wet roofs and the tops of the walls. The lower half of every wall, door and "
   "container is in deep shade, dark and greyed. Everything stands on one straight level base along the bottom edge: "
   "the foot of the walls, with no quay edge, no bollards, no water and no ground in front." + L3_EMPTY, 3840, 1920,
   lane="the bottom half", cut=False)
P3("A", "l3_quay", "Paint only a long stone QUAY WALL seen from the water at night, in strict side view, as a strip that "
   "fills the whole picture from edge to edge: along the top, the top fifth of the picture, the flat top of the quay, "
   "plain dark wet concrete seen at a low angle, with long warm amber reflections of floodlights shining in shallow "
   "puddles on it (the floodlights themselves are outside the picture); below that a heavy edge of squared granite "
   "coping stones; then the vertical FACE of the quay, big dark squared granite blocks and patched concrete, wet and "
   "glistening, dropping straight down to the sea: hung at intervals with heavy black rubber fenders and vertical timber "
   "fender beams, iron mooring rings, rusty iron ladder rungs set into the wall, rust streaks; at the bottom, where the "
   "waves wash, the blocks are dark with green-black weed and barnacles; and along the bottom fifth of the picture dark "
   "green-black water slapping against the foot of the wall with white foam. Lit from above by warm floodlight on the "
   "top edge and by cool pale storm light; the face below the coping in deeper teal shade but fully painted. The wall "
   "runs evenly across the picture, so the strip can be repeated side by side; nothing large or eye-catching sits at "
   "either end. Nothing stands on top of the quay: no bollards, no crates, no posts, no people.", 3840, 1280,
   transparent=False, lamp=False)
P3("A", "l3_quay_gap", "The FIRST reference image is this level's quay wall as it is now. Keep everything exactly as it "
   "is: the same wall, blocks, coping, fenders, ladders and rings, the same water, the same light and finish, the same "
   "sky above. ONE CHANGE: in the middle of the picture, cut a GAP through the quay, about one sixth of the picture's "
   "width: there the quay is missing from its top down to the water, and through the gap you look into a narrow dark "
   "slip whose back wall, set far back, is in deep teal-black shadow; the sea comes into the gap at the same level as "
   "the water at the foot of the wall, with a little foam. The two cut ends of the quay on either side of the gap are "
   "square corners of big granite blocks, each with one vertical timber fender beam on the corner. Nothing stands in "
   "or over the gap.", 3840, 1280, transparent=False, lamp=False, refs=[L3 + "l3_quay.png", K13, K07],
   ref_text="The FIRST reference image is the piece to edit, as it is now. The SECOND is the approved keyframe of this "
            "level. The THIRD is the approved keyframe of another level of the same game, for its painting technique "
            "only. The composition to keep is the FIRST image's.")
P3("A", "l3_crane", "Paint only ONE dockside JIB CRANE standing on four legs, in strict side view, as a sturdy, chunky, "
   "simplified, toy-like machine: a square PORTAL of two straight steel lattice legs set wide apart (from the left "
   "quarter to the middle of the picture), joined at the top by a heavy riveted box girder, with a tall open space "
   "between the legs; each leg stands on a plain square concrete block (no rails, no wheels, nothing on the ground "
   "between them). On top of the portal sits a squat boxy CAB with a flat roof, a wide open front window and a flat "
   "floor deck that sticks out a little at the front with a waist-high railing; behind the cab a squat counterweight "
   "box. From the cab one long straight lattice JIB rises at about 30 degrees to the RIGHT, reaching the right quarter "
   "of the picture, ending in a pulley head at its tip with one short steel cable and a heavy hook block hanging "
   "from it. Riveted steel in rust-red and sea-grey, wet, with one caged floodlight on the cab roof throwing a warm "
   "amber cone down past the legs. No rails, no ladders up the jib, no other cables, no aerials, no markings, no "
   "letters or numbers.", 2048, 2048, play=True)
P3("A", "l3_fg_kit", "Paint only a SHEET of six separate FOREGROUND objects from a wet quayside at night, very close to "
   "the camera, laid out in one row with wide empty space between them, each standing on its own level base along the "
   "bottom edge, each one single connected shape: (1) a big squat iron mooring BOLLARD with a thick wet hawser rope "
   "looped twice round it, the rope's end lying along the ground beside it; (2) a low heavy coil of hawser rope; (3) "
   "a stack of two heavy wooden cargo crates; (4) the dark BASE of a tall steel lamp post: a heavy riveted foot with "
   "bolts and the round post rising straight up and out of the top edge of the picture; (5) a pair of small iron "
   "bollards side by side; (6) a low heap of heavy anchor chain. All of them dark and plain, big simple shapes.",
   3072, 1536, fg=True, lamp=False)
P3("B", "l3_freighter", "Paint only ONE small squat CARGO SHIP at anchor at night, in strict side view facing LEFT, as a "
   "chunky, simplified, toy-like boat across most of the picture's width: a short deep hull with a high rounded bow, "
   "rust-red below and sea-grey above, streaked with rust, with one bone-white stripe along the hull; a squat block of "
   "deckhouse at the stern with rows of warm lit round portholes and one short plain dark funnel; two short stubby "
   "MASTS, plain thick round poles, each topped by a small round lamp platform with one caged floodlight; low cargo "
   "hatches on the flat deck between them; an anchor chain running down from the bow. Warm floodlight pools on the deck "
   "and the wet steel catching the light, the hull's sides in dark teal shade. The hull stands in the water: it is cut "
   "off by a straight, level waterline along the bottom edge of the picture, with a little white foam where the waves "
   "meet it. No rigging, no yards, no wires, no aerials, no radar, no derricks, no cranes, no flags, no hull numbers, "
   "no name, no markings, no guns.", 3840, 1280, ship=True, play=True)


ANVIL = "@concept/18-anvil-sheet.png"
specs3.update({"C": [], "D": []})
L3_EDIT_REF = ("The FIRST reference image is the piece to edit, as it is now. The SECOND is the approved keyframe of this "
               "level. The THIRD is the approved keyframe of another level of the same game, for its painting technique "
               "only. The composition to keep is the FIRST image's: change only what is asked.")
L3_SHIP_REF = ("The FIRST reference image is the approved keyframe of this level: a harbour at night in a thunderstorm. "
               "Ignore its aircraft, its flying figures and the shapes of its ships. The SECOND reference image is the "
               "approved design sheet of THIS warship's own gun turret, drawn on plain light paper: match its steel "
               "exactly (slate grey-violet plates with rust streaks and patches, big round rivets in rows, brass-gold "
               "highlights on wet edges, bone-white stripes) but not its paper background or its daylight, and paint no "
               "person. The THIRD is the approved keyframe of another level of the same game, for its painting technique "
               "and richness only.")
L3_DECK_REF = ("The FIRST reference image is this level's warship as already painted, side-on at night: match its steel, "
               "colours, rivets, light and finish exactly. The SECOND is the design sheet of its gun turret, drawn on "
               "plain light paper: match its slate grey-violet steel, rust and big rivets, not its paper or its daylight, "
               "and paint no person. The THIRD is the approved keyframe of this level, for its night light and finish.")
L3_GRAND = ("The steel is slate grey-violet with rust streaks and patches and big round rivets in rows, like the "
            "references, wet, with brass-gold highlights on its edges.")


def P3e(zone, name, src, version, prompt, w, h, **kw):
    VERSION_L3[name] = version
    kw.setdefault("refs", [L3 + src, K13, K07])
    kw.setdefault("ref_text", L3_EDIT_REF)
    P3(zone, name, prompt, w, h, **kw)


P3("B", "l3_sky_flight", "Paint only the night SKY of a thunderstorm over the open sea as a tall square backdrop, filled "
   "from edge to edge with cloud, in strict side view, in three horizontal bands. TOP BAND, the top two fifths of the "
   "picture: huge dark heaped storm-cloud towers and rolling billows in deep navy, slate-teal and indigo, darkest at the "
   "very top, lit from INSIDE in two places by a soft pale violet-white glow that rims the billows around it. MIDDLE "
   "BAND, from two fifths down to four fifths of the height, the widest band: a CALM, open stretch of LIGHTER sky: "
   "smooth, broad, softly layered sheets of thin cloud in greyed blue-grey, soft slate and muted grey-violet, evenly lit "
   "from behind by diffuse storm light, a clear step lighter than the cloud towers above, with gentle, broad, quiet, "
   "nearly level forms, no strong contrasts, no dark blobs, no bright spots. BOTTOM BAND, the bottom fifth: a low, dark "
   "bank of storm cloud lying along the horizon, its top edge rimmed with pale light, with a faint warm amber glow "
   "from harbour lights far below and one soft violet-white glow inside it. No lightning bolts, no rain streaks, no "
   "moon, no stars, no land, no sea, nothing but sky and clouds.", 2048, 2048, transparent=False, lamp=False,
   finish=False)
P3("D", "l3_sky_dawn", "Paint only the SKY at the moment a night thunderstorm breaks up into a grey-gold DAWN over the "
   "sea, as a tall square backdrop in strict side view, filled from edge to edge with sky and cloud. The top third: the "
   "last dark grey-blue storm clouds, torn and breaking apart into big ragged masses drifting away, with wide gaps "
   "between them showing clear pale sky. The middle: long soft layers of cloud thinning out, their undersides and edges "
   "lit warm pale gold and peach from below, the sky between them a soft clear pale grey-blue turning to warm cream. "
   "The bottom third: a broad calm glow of pale gold, warm cream and soft rose along the horizon, light and clean, with "
   "a few thin low bands of grey cloud lit gold along their tops. The light comes from below the horizon: no sun disc, "
   "no visible sun, no rays, no sunbeams fanning out, no sunburst. No birds, no lightning, no rain, no moon, no stars, "
   "no land, no sea, nothing but sky and clouds.", 2048, 2048, transparent=False, lamp=False, finish=False,
   refs=[K13, K07], ref_text="The FIRST reference image is the approved keyframe of this level, a harbour in a "
   "thunderstorm at night: this sky is the same storm breaking up at dawn, so match its cloud forms and its painting. "
   "The SECOND is the approved keyframe of another level of the same game, for its painting technique and richness only.")
P3e("A", "l3_far_harbour", "l3_far_harbour_v2.png", 3, "Keep everything exactly as it is: the same breakwater, sheds, "
    "cranes, ships and containers in the same places, the same water, colours, light and finish, and the same empty "
    "transparent space above. ONE CHANGE, to the LAMPS: every round or globe-shaped lamp becomes a small flat "
    "RECTANGULAR floodlight head fixed to the SIDE of a wall, a mast or a post on a short bracket, tilted down, glowing "
    "warm amber. On the two ships each mast now ends at the top in a plain flat cap with a small plain crossbar, with "
    "NOTHING on top of it: no lamp, no ball, no light at the top of any mast; their floodlights sit on brackets on the "
    "side of the mast, lower down. The lamp posts on the quay become plain steel posts ending in a flat cap, with a "
    "rectangular floodlight on a bracket on their side." + L3_EMPTY, 3840, 1280, far=True, tile=True, ship=True,
    cut=False)
P3e("A", "l3_mid_docks", "l3_mid_docks_v2.png", 3, "Keep everything exactly as it is: the same two groups of sheds, "
    "warehouse, containers and cranes in the same places, the same wide open gap between them, the same colours, light "
    "and finish, and the same empty transparent space above and around them. ONE CHANGE, to the LAMPS: every round, "
    "globe-shaped or lantern-shaped lamp, on the crane cabs and on the walls of the sheds, becomes a flat RECTANGULAR "
    "floodlight head: a shallow steel box with a ribbed glass lens, on a short bracket fixed to the side of the wall or "
    "the cab, tilted down, glowing warm amber and lighting the wall below it; nothing stands on the crane cabs' roofs "
    "but a plain railing. The cranes keep their jibs and grabs as they are." + L3_EMPTY, 3840, 1920,
    lane="the bottom half", cut=False)
P3("A", "l3_mid_docks_b", "Paint only a long row of DOCK BUILDINGS on a quay at night, as one cut-out strip across the "
   "whole width of the picture, in strict side view, from left to right: a tall narrow brick warehouse of three storeys "
   "with a hoist beam and a loading door high up and two rows of tall lit windows; a long low corrugated-iron shed with "
   "a shallow roof and a row of small lit windows under the eaves; a WIDE OPEN GAP, about a sixth of the width, with "
   "nothing in it at all (fully transparent down to the bottom edge); a stack of plain ribbed shipping containers three "
   "high in dull rust red, dark teal and sea-grey (no markings) with a steel ladder up its side; a squat round-roofed "
   "storage shed of riveted iron; and at the right a second long shed with a row of small ventilators on its roof, cut "
   "by the right edge. Behind the middle of the row stand the tall lattice tower and the lowered, nearly level jib of "
   "one dockside crane, with a grab hanging from its jib. The left and right edges of the picture cut through buildings "
   "at about the same height. Warm amber light only HIGH UP: lit windows in the upper floor and under the eaves, "
   "floodlights on brackets high on the walls, their light on the wet roofs and the tops of the walls. The lower half "
   "of every wall, door and container is in deep shade, dark and greyed. Everything stands on one straight level base "
   "along the bottom edge: the foot of the walls, with no quay edge, no bollards, no water and no ground in front."
   + L3_EMPTY, 3840, 1920, lane="the bottom half", cut=False)
P3e("A", "l3_quay", "l3_quay.png", 2, "Keep the wall exactly as it is: the same granite blocks, coping, fenders, "
    "ladders, rings, weed and water in the same places, the same colours, light and finish. ONE CHANGE, to the TOP of "
    "the quay, the flat strip along the top above the coping stones: repaint it as wet stone setts, small squared "
    "cobbles laid in rows, and patches of wet concrete, seen at a low angle, gleaming with rain, with long streaks of "
    "warm amber reflection under the floodlights and small bright highlights on the wet stones. Its FRONT EDGE, the top "
    "edge of the coping stones along the whole length, catches the light as a crisp, bright, pale warm line, a clear "
    "step lighter than the face below, so the edge of the quay reads at once. The top strip is a touch lighter than "
    "before, but still dark and wet. Nothing stands on top of the quay.", 3840, 1280, transparent=False, lamp=False)
P3e("A", "l3_crane", "l3_crane.png", 2, "Keep the crane exactly as it is: the same portal legs, girder, cab, "
    "counterweight and jib, in the same places and sizes, the same colours, light and finish, and the same empty "
    "transparent space around it. TWO CHANGES: (1) take away the steel cable, the pulley block and the hook that hang "
    "down from the tip of the jib: nothing hangs from the jib any more, the jib ends in its pulley head with empty space "
    "below it. (2) The round caged lamp on the cab roof is replaced by a flat RECTANGULAR floodlight head, a shallow "
    "steel box with a ribbed glass lens, on a short bracket fixed to the SIDE of the cab at the front, below the roof, "
    "tilted down; the roof keeps only its railing. No beam or cone of light is drawn in the air.", 2048, 2048,
    play=True)
P3("A", "l3_crane_b", "Paint only ONE dockside crane of a different kind, in strict side view, as a sturdy, chunky, "
   "simplified, toy-like machine: a square PORTAL of two straight steel lattice legs set wide apart (from the left "
   "quarter to just past the middle of the picture), joined at the top by a heavy riveted box girder, with a tall open "
   "space between the legs; each leg stands on a plain square concrete block (no rails, no wheels, nothing on the "
   "ground between them). On the portal stands a short square lattice tower; on top of the tower a long, straight, "
   "LEVEL lattice JIB reaches out to the RIGHT to near the right edge, with a small wheeled trolley under its far end "
   "and nothing hanging from the trolley; behind the tower a short level counter-jib reaches left carrying a heavy squat "
   "counterweight block. The operator's CAB, a squat steel box with a wide lit window and a flat floor deck with a "
   "waist-high railing at its front, sits on the side of the tower just under the jib. Riveted steel in rust-red and "
   "sea-grey, wet, catching warm floodlight on its upper edges. No cable, no hook, no chain hanging anywhere, no rails, "
   "no ladders up the jib, no aerials, no markings, no letters or numbers. No beam or cone of light drawn in the air.",
   2048, 2048, play=True)
P3e("B", "l3_freighter", "l3_freighter.png", 2, "Keep the ship exactly as it is: the same hull, bow, stripe, "
    "deckhouse, portholes, funnel, hatches, rails and anchor chain in the same places and sizes, the same colours, light "
    "and finish, the same waterline and the same empty transparent space around it. ONE CHANGE, to the two MASTS and "
    "their lamps: each mast keeps its height but now ends at the top in a plain flat cap with a small plain crossbar, "
    "with NOTHING on top: no lamp platform, no globe, no ball, no light at the top of either mast. Instead each mast "
    "carries one flat RECTANGULAR floodlight head, a shallow steel box with a ribbed glass lens, on a short bracket on "
    "its side about two thirds of the way up, tilted down toward the deck. No beam or cone of light drawn in the air.",
    3840, 1280, ship=True, play=True)
P3("B", "l3_freighter_b", "Paint only ONE small squat COASTER, a short cargo ship at anchor at night, in strict side "
   "view facing RIGHT, as a chunky, simplified, toy-like boat across most of the picture's width: a short deep hull with "
   "a raised blunt forecastle at the bow (right) and a raised poop at the stern (left), rust-red below and sea-grey "
   "above, streaked with rust, one bone-white stripe along the hull; a tall squat block of bridge and deckhouse "
   "AMIDSHIPS with rows of warm lit square windows and round portholes, and a short fat plain dark funnel just behind "
   "it; one short stubby MAST forward and one aft, plain thick round poles each ending in a plain flat cap with a small "
   "crossbar and nothing on top, each with one flat rectangular floodlight on a bracket on its side; two low cargo "
   "hatches with tarpaulins between; an anchor chain running down from the bow. Warm floodlight pools on the deck and "
   "the wet steel catching the light, the hull's sides in dark teal shade. The hull stands in the water: it is cut off "
   "by a straight, level waterline along the bottom edge of the picture, with a little white foam where the waves meet "
   "it. No rigging, no yards, no wires, no aerials, no radar, no derricks, no cranes, no flags, no hull numbers, no "
   "name, no markings, no guns, no beams of light in the air.", 3840, 1280, ship=True, play=True)
P3("B", "l3_breakwater", "Paint only the END OF A BREAKWATER at the mouth of a harbour at night, in strict side view, "
   "as one cut-out piece: from the left edge a long, low breakwater of huge squared granite blocks and big tumbled "
   "concrete blocks runs to about two thirds of the picture's width and ends in a broad, plain, rounded HEAD of big "
   "stone blocks; it is low and long, about a third of the picture's height, with a low parapet wall along its top. "
   "Heavy waves burst white against its face and its head, with sheets of spray and white foam pouring off the "
   "blocks; dark green-black water slaps at its foot. Lit by cool pale storm light from above and a faint warm amber "
   "glow from harbour lights far behind; the blocks wet and glistening. NOTHING stands on the breakwater or on its "
   "head: no tower, no lighthouse, no light, no lamp, no beacon, no post, no pole, no mast, no building, no hut. To "
   "the right of the head there is only empty transparent space. Its foot, where it stands in the sea, is a band of "
   "white foam and dark water along the bottom edge.", 3840, 1280, lamp=False, stream=True)
P3("B", "l3_warship", "Paint only ONE WARSHIP at sea at night, in strict side view facing RIGHT, as a squat, chunky, "
   "simplified, toy-like invented gunboat-cruiser filling the whole width of the picture: a long, low, heavy hull, "
   "slate grey-violet steel with rust streaks above a rust-red lower hull, one bone-white stripe along the hull, rows "
   "of big rivets. From LEFT to RIGHT: (1) the STERN, low and rounded, and a long, flat, EMPTY AFTER DECK over the left "
   "third of the ship, the lowest part of the ship, only a little above the water (its deck at about one seventh of "
   "the picture's height above the bottom edge), with a low rail of stanchions along its edge; at the right end of the "
   "after deck a squat pedestal deck crane whose short jib reaches back to the left over the after deck, with nothing "
   "hanging from it; (2) amidships, a raised steel deckhouse with rows of warm lit round portholes and riveted doors, "
   "ventilator cowls, a covered launch on a pair of davits, and ONE squat, fat, plain dark funnel leaning slightly "
   "back; (3) a squat rounded twin-gun turret like the one in the second reference image, its two thick barrels "
   "pointing LEFT toward the stern, standing on the deck in front of (4) the tall, stepped BRIDGE block with a row of "
   "warm lit windows across its top, open bridge wings with railings, and a short plain stubby mast ending in a small "
   "crossbar with nothing on it, its top near the top edge of the picture; (5) a short foredeck rising to a high, "
   "blunt BOW at the right end, with an anchor and its chain. Floodlights are flat rectangular heads on brackets on "
   "the sides of the deckhouse and the bridge, throwing warm amber pools onto the wet decks. The hull's side in dark "
   "teal shade with warm light catching its upper edge. The hull stands in the water: it is cut off by a straight, "
   "level waterline along the bottom edge of the picture, with white foam where the waves meet it. No flags, no "
   "ensigns, no pennants, no flagstaff, no jackstaff, no hull numbers, no name, no letters, no emblems, no markings, "
   "no aerials, no wires, no radar, no rigging, no searchlight beams in the air. " + L3_GRAND, 3840, 1280, ship=True,
   play=True, refs=[K13, ANVIL, K07], ref_text=L3_SHIP_REF)
P3e("A", "l3_quay_b", "l3_quay_v2.png", 1, "Keep the same quay wall: the same kind of granite blocks, coping, wet top "
    "of stone setts with its bright lit front edge, the same weed, water, colours, light and finish, the same heights "
    "of the top, the coping and the waterline. ONE CHANGE, so that this is a DIFFERENT stretch of the same wall: the "
    "things along the face are at different places and spacing: the rubber fenders hang in pairs at wider intervals, "
    "the timber fender beams stand in other places, one iron ladder only, two mooring rings, one stretch of patched "
    "grey concrete between the granite blocks, a small drain outlet with a rust stain running down below it, and a "
    "patch of thicker weed. The wall still runs evenly across the picture, so the strip can be repeated side by side; "
    "nothing large or eye-catching sits at either end. Nothing stands on top of the quay.", 3840, 1280,
    transparent=False, lamp=False)
P3e("A", "l3_quay_ends", "l3_quay_v2.png", 1, "Keep the same quay wall: the same granite blocks, coping, wet top of "
    "stone setts with its bright lit front edge, fenders, ladders, rings, weed, water, colours, light and finish, at "
    "the same heights. ONE CHANGE: the wall is cut into TWO separate parts by a wide opening of open water in the middle "
    "of the picture, from about two fifths to three fifths of the width. The left part ENDS at the opening and the right "
    "part BEGINS at it, each with a square, finished CORNER seen straight on: a vertical column of big squared granite "
    "corner stones from the top of the quay right down into the water, with a heavy vertical timber fender beam bolted "
    "on the corner, a black rubber fender hanging beside it, and dark green-black weed and barnacles thick at the foot "
    "where the waves wash. In the opening there is only dark green-black open water with a little foam, level with the "
    "water at the foot of the wall, and nothing else: no back wall, no slip, no steps, no ladder, nothing in the opening "
    "above the water. Nothing stands on top of the quay.", 3840, 1280, transparent=False, lamp=False)
P3("C", "l3_deck", "Paint only a long stretch of the SIDE OF A WARSHIP'S HULL and the edge of its deck at night, seen "
   "from the sea in strict side view, as a strip that fills the whole picture from edge to edge, in horizontal bands. "
   "Along the TOP, the top fifth of the picture: the flat main DECK seen at a very low angle, plain dark steel deck "
   "plates with welded seams and rows of rivets, wet and gleaming with rain, with long streaks of warm amber reflection "
   "from floodlights outside the picture and pale storm light. At one fifth of the height: the deck's EDGE, a heavy "
   "rounded steel gunwale whose top catches the light as a crisp pale line along the whole length. Below it, down to "
   "the middle of the picture: the hull's near SIDE, big riveted steel plates with rust streaks running down from the "
   "rivets and from a few small round scuppers draining water, a bone-white stripe along it just under the gunwale. At "
   "the middle of the picture the WATERLINE, rust-red hull below it, with white foam where the waves slap against the "
   "hull. The bottom half: the rust-red lower hull going down under dark green-black water, with waves in front of it. "
   "The hull runs evenly across the picture, so the strip can be repeated side by side; nothing large or eye-catching "
   "sits at either end. Nothing stands on the deck: no rail, no posts, no objects. " + L3_GRAND, 3840, 1280,
   transparent=False, lamp=False, ship=True, refs=[L3 + "l3_warship.png", ANVIL, K13], ref_text=L3_DECK_REF)
P3("C", "l3_midships", "Paint only the MIDSHIPS of a warship seen from its own deck at night, in strict side view: a "
   "long cut-out strip of the ship's superstructure standing along the bottom edge of the picture (the deck), across "
   "the whole width. From left to right: a long low steel DECKHOUSE with rows of warm lit round portholes and riveted "
   "watertight doors with wheel handles; a group of tall mushroom and cowl VENTILATORS; a pair of curved boat DAVITS "
   "holding a covered launch high up; a squat, fat, plain dark FUNNEL rising from a deckhouse to near the top of the "
   "picture, with a steel ladder and a railed platform; a second, lower deckhouse with a raised walkway on top and "
   "railings. Between these, two open stretches where only the ship's RAIL runs along the deck at the bottom: steel "
   "stanchions about one seventh of the picture's height tall with two horizontal bars between them, and only empty "
   "transparent space between and above the bars. Flat rectangular floodlights on brackets high on the deckhouse walls "
   "throw warm amber light down onto the wet steel. The left and right edges of the picture cut through deckhouses at "
   "about the same height. " + L3_GRAND + L3_EMPTY, 3840, 1920, lane="the bottom half", cut=False, ship=True,
   refs=[L3 + "l3_warship.png", ANVIL, K13], ref_text=L3_DECK_REF)
P3("D", "l3_bridge", "Paint only the BRIDGE of a warship seen side-on at night from its foredeck, in strict side view, "
   "as one cut-out piece standing on a straight level base along the bottom edge (the deck): a tall, squat, stepped "
   "block of riveted steel in three tiers, each a little narrower than the one below: the lowest tier a broad plain "
   "steel wall with a riveted watertight door and a steel ladder; the middle tier with a row of round lit portholes and "
   "an open walkway with railings; the top tier the wheelhouse, with a long row of square windows glowing warm amber, "
   "and open bridge wings with railings sticking out on both sides; on its roof a short, plain, thick stubby mast "
   "ending in a small crossbar with nothing on it. The left side of the block is a clean vertical face; the right edge "
   "of the picture cuts through the block. Flat rectangular floodlights on brackets on its walls throw warm amber light "
   "down. " + L3_GRAND, 3072, 2048, lane="the bottom third", ship=True, refs=[L3 + "l3_warship.png", ANVIL, K13],
   ref_text=L3_DECK_REF)
P3("D", "l3_bow", "Paint only the BOW of a warship seen from the sea at night, in strict side view facing RIGHT, as a "
   "cut-out piece. Along the left two thirds the ship runs in from the left edge exactly like a long hull strip: the "
   "top fifth of the picture is the flat main deck seen at a very low angle (plain dark wet steel plates); at one fifth "
   "of the height the deck's edge, a heavy rounded steel gunwale catching a pale line of light; below it the hull's "
   "near side of big riveted steel plates with rust streaks and a bone-white stripe, down to the waterline at the "
   "middle of the picture with white foam, and the rust-red lower hull below it under dark green-black water. Toward "
   "the right the gunwale sweeps gently UP and the hull's side rises and narrows into a tall, blunt, raked STEM, the "
   "very front of the ship, ending at about four fifths of the picture's width, with a heavy anchor in its hawse pipe "
   "and the anchor chain running down into the sea, and a low rail of stanchions along the deck's edge rising with it "
   "to the bow. To the right of the stem, and above the deck and the rail, only empty transparent space. No flagstaff, "
   "no jackstaff, no pole at the bow, no flags, no markings, no letters or numbers. " + L3_GRAND, 3840, 1280,
   cut=False, lamp=False, ship=True, refs=[L3 + "l3_warship.png", ANVIL, K13], ref_text=L3_DECK_REF)

P3e("D", "l3_bow", "l3_deck.png", 2, "Keep the hull strip exactly as it is over the left two thirds of the picture: the "
    "same deck band, gunwale, plating, rivets, bone-white stripe, scuppers, waterline and water, at exactly the same "
    "heights, colours, light and finish. ONE CHANGE: from about two thirds of the width the ship ENDS in its BOW: the "
    "gunwale and the deck band sweep gently UP toward the right, and the hull's side, stripe and all, narrows into a "
    "tall, blunt, raked STEM, the very front of the ship, ending at about nine tenths of the picture's width, with a "
    "heavy anchor in its hawse pipe and the anchor chain running down into the sea; along the deck's edge a low rail "
    "of stanchions with two bars rises with the gunwale to the bow. To the right of the stem, and everywhere above the "
    "deck band and the rail, there is only empty, fully transparent space: no sky, no clouds, no sea beyond the stem. "
    "No flagstaff, no jackstaff, no pole or mast at the bow, nothing standing on the deck but the rail. " + L3_GRAND,
    3840, 1280, cut=False, lamp=False, ship=True, refs=[L3 + "l3_deck.png", L3 + "l3_warship.png", K13],
    ref_text="The FIRST reference image is the hull strip to edit, as it is now. The SECOND is the same warship painted "
             "side-on, for the shape and finish of its bow. The THIRD is the approved keyframe of this level, for its "
             "night light and finish. The composition to keep is the FIRST image's: change only what is asked.")


def main():
    os.makedirs(os.path.join(ROOT, "tools", "specs"), exist_ok=True)
    if "--level" in sys.argv and sys.argv[sys.argv.index("--level") + 1] == "3":
        for z, jobs in specs3.items():
            p = os.path.join(ROOT, "tools", "specs", f"l3_bg_{z}.json")
            last = {j["name"]: i for i, j in enumerate(jobs)}
            jobs = [j for i, j in enumerate(jobs) if last[j["name"]] == i]
            json.dump(jobs, open(p, "w"), indent=1)
            print(f"{p}: {len(jobs)} paintings")
        return
    if "--level" in sys.argv and sys.argv[sys.argv.index("--level") + 1] == "2":
        for z, jobs in specs2.items():
            p = os.path.join(ROOT, "tools", "specs", f"l2_bg_{z}.json")
            json.dump(jobs, open(p, "w"), indent=1)
            print(f"{p}: {len(jobs)} paintings")
        return
    for z, jobs in specs.items():
        p = os.path.join(ROOT, "tools", "specs", f"bg2_{z}.json")
        json.dump(jobs, open(p, "w"), indent=1)
        print(f"{p}: {len(jobs)} paintings")


if __name__ == "__main__":
    main()
