#!/usr/bin/env python3
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDIT = "openai/gpt-image-2.6/sunburst/edit"
REF = "@art-src/fx2/ref/"
PROPREF = "@art-src/props/ref/"

VERSION = {"spark_shower": 2,
           "hit_stone": 2,
           "bolt_strike": 2,
           "hit_wood": 2,
           "decals": 2}


def out(name, ext="gif"):
    v = VERSION.get(name, 1)
    return f"art-src/fx2/{name}{'' if v == 1 else f'_v{v}'}.{ext}"


FX_TAIL = ("Hand-drawn cel effects animation in the manner of classic 1990s arcade and feature-film effects animators: "
           "opaque painted shapes with crisp edges and a thin coloured ink line on the outer edge, strong clear silhouettes "
           "that change shape from frame to frame, drawn on twos. Nothing else in frame: no ground, no characters, no text, "
           "no soft glow, no gradients. Transparent background.")
STILL_TAIL = ("Drawn in exactly the reference's hand-inked ink-and-gouache cel style: brush-pen ink outlines of varying "
              "weight, opaque gouache colours with crisp shadow shapes, no soft glow, no airbrush gradients. Nothing else: "
              "no background, no ground, no characters, no text, no numbers, no letters, no frames or boxes around the "
              "items. Transparent background.")
GROUND_LINE = ("An invisible flat ground line runs straight across the frame one eighth of the way up from the bottom "
               "edge, and the effect sits ON that line, centred left to right: nothing is ever drawn below that line, and "
               "the effect's flat base rests on it in every frame. ")
WATER_LINE = ("An invisible flat water line runs straight across the frame one eighth of the way up from the bottom edge, "
              "and the effect rises from that line, centred left to right: nothing is ever drawn below it. ")
LEFT_EDGE = ("There is NO gun, NO nozzle and NO object anywhere in the picture: the effect starts exactly at the LEFT "
             "edge of the picture, at the middle of its height, touching the left edge, as if its source were just "
             "outside the picture, and it points to the RIGHT. ")
SMOKE = (" All smoke is LIGHT warm grey: pale cream-grey puffs with a cream-lit upper left and a slightly darker warm-grey "
         "underside, small and separate, breaking up into thin curling wisps. There is NEVER a big dark smoke cloud, "
         "never a black or brown blob.")
NOFW = " Not a firework, not a starburst in the sky, not a shooting star."
ELEC = ("drawn as bold, jagged cartoon lightning: crooked zig-zag strokes with sharp corners, each with a white-hot core, "
        "an electric cyan body and a thin violet-purple ink edge")
NOT_ICON = " It is an effect in motion, never a symbol, never an icon, never a logo, never a snowflake or a regular star."
LOOP = (" The overall size and position stay the same on every frame, so the 8 frames loop seamlessly, frame 8 flowing "
        "straight back into frame 1.")

REFS = {"ref_ground": ("explosion_ground", 2), "ref_air": ("explosion_air", 2), "ref_big": ("explosion_big_v2", 3),
        "ref_splash": ("splash_big", 4), "ref_puff": ("smoke_puff", 3), "ref_hit": ("hit", 3), "ref_spark": ("spark", 3),
        "ref_dust": ("dust", 3), "ref_kick": ("kick", 2), "ref_pop": ("pop", 3), "ref_flame": ("flame", 2),
        "ref_flash": ("explosion_air", 1), "ref_muzzle": ("muzzle_shotgun", 1)}


def R(n):
    return REF + n + ".png"


jobs = {"blast": [], "debris": [], "electric": [], "small": [], "stills": []}


def gif(group, name, refs, size, d, frames=8, ms=80):
    jobs[group].append({
        "name": "fx2_" + name, "endpoint": EDIT, "out": out(name),
        "input": {"prompt": "Using the reference images only for their drawing style, line and palette, draw: " + d + " " +
                  FX_TAIL, "image_urls": refs, "image_size": {"width": size, "height": size},
                  "background": "transparent", "output_format": "gif", "frame_count": frames,
                  "frame_duration_ms": ms, "quality": "medium"}})


def still(name, refs, w, h, d):
    jobs["stills"].append({
        "name": "fx2_" + name, "endpoint": EDIT, "out": out(name, "png"),
        "input": {"prompt": "Using the reference images only for their drawing style, line and palette, draw: " + d + " " +
                  STILL_TAIL, "image_urls": refs, "image_size": {"width": w, "height": h},
                  "background": "transparent", "output_format": "png", "quality": "high"}})


gif("blast", "fire_blast", [R("ref_air"), R("ref_ground")], 960,
    "A FUEL-TANK FIREBALL on the ground that plays once over 8 frames: a heavy, ROLLING ball of burning fuel, redder, "
    "rounder, taller and slower than a grenade blast. " + GROUND_LINE + "Frame 1: a squat, bright yellow-white flash "
    "bulging up from a point on the ground line, as wide as it is tall. Frame 2: a fat ROUND ball of flame rolls up off "
    "the ground on a short thick stem of fire: a yellow-white heart, a deep orange body and crimson-red outer curls, with "
    "a few burning droplets of fuel flung out sideways in arcs. Frame 3: the fireball at its biggest: a big rolling round "
    "ball of curling orange and crimson flame, a little taller than wide, filling the upper two thirds of the frame, its "
    "underside tucking in like a mushroom cap above a thick stem of fire, and a low wide skirt of flame spreading along "
    "the ground at its foot. Frame 4: the ball keeps rolling upward, its curls turning over; deep crimson flame tongues "
    "tipped with small pale warm-grey puffs; burning droplets fall. Frame 5: the ball breaks into separate rising orange "
    "and crimson curls and light grey puffs; small flames lick along the ground at the base. Frame 6: a few rising pale "
    "grey puffs with orange edges high up, and a low row of small flames on the ground. Frames 7 and 8: thin light grey "
    "wisps rising and fading high up, and a low ragged row of small flame tongues still burning on the ground line." +
    SMOKE + NOFW)

gif("blast", "ground_fire", [R("ref_flame")], 832,
    "A LOW PATCH OF BURNING SPILT FUEL on the ground, a looping animation of 8 frames. " + GROUND_LINE + "A long, low, "
    "ragged row of flickering flame tongues rising from a flat strip along the ground line, about two and a half times as "
    "wide as it is tall, filling the middle two thirds of the frame from left to right: a narrow yellow-white base "
    "hugging the ground, orange tongues of different heights above it, crimson tips that pinch off into small separate "
    "flame licks. Each frame the tongues change shape and height, sway and lick upward, the tallest tongue travelling "
    "along the row." + LOOP + " No wood, no logs, no sticks, no stones, no pot, no smoke: only flames on bare flat "
    "ground. Not a campfire.")

gif("blast", "vehicle_blast", [R("ref_big")], 960,
    "A light armoured VEHICLE blowing up, shown as the explosion alone (no vehicle is drawn), playing once over 8 frames: "
    "a CHAIN OF SEVERAL POPS, not one single blast. " + GROUND_LINE + "Frame 1: a small sharp yellow-white flash pops "
    "low on the ground line LEFT of centre. Frame 2: that pop swells into a small round orange fireball while a second, "
    "bigger white-yellow flash bursts at the centre. Frame 3: the BIG BLAST: a wide, tall dome of yellow, orange and red "
    "fire with a white-hot core across the whole middle, flinging up a loose rubber-tyred WHEEL with a steel hub spinning "
    "high to the upper right, two bent steel panels painted slate blue-grey, a bent bumper, bolts and chunks out to both "
    "sides. Frame 4: a third pop bursts at the RIGHT side, while the main fire rolls up into a big rounded fiery cap "
    "edged with small light warm-grey puffs; the wheel and the panels fly at their highest. Frame 5: the fire dies into "
    "orange curls inside rising LIGHT warm-grey puffs; panels tumble down; the wheel starts to fall. Frame 6: light grey "
    "puffs rising and thinning with a few orange tongues low on the ground; the wheel bounces near the ground at the "
    "right; panels lie at the base. Frames 7 and 8: rising pale grey wisps and small flames low on the ground among a few "
    "scattered panels and the wheel lying on its side, almost gone." + SMOKE + NOFW)

gif("blast", "airburst", [R("ref_air")], 960,
    "A SMALL MID-AIR BURST, as when a small engine sputters and pops in the air, centred in the frame, playing once over "
    "8 frames. It is small and quick, NOT a big fireball. Frame 1: a sharp white-yellow flash: a small, flat, "
    "four-pointed burst. Frame 2: a compact, lumpy ball of orange fire with a white core, about a third of the frame "
    "wide, already wrapping itself in a puff of warm grey smoke whose outer edge is a DARK sooty charcoal-brown rim. "
    "Frame 3: the puff at its biggest, about half the frame wide: a round, lumpy cloud of warm grey smoke with a dark "
    "sooty rim and a few orange flame licks inside, two small bent metal scraps, a snapped strap and a few sparks flung "
    "out. Frame 4: the puff opens into a loose ring of grey puffs with dark edges, a hole in the middle; the scraps "
    "start to fall. Frames 5 to 7: the puffs break into small dark-edged curls and wisps that drift apart and sink, the "
    "scraps falling below. Frame 8: two or three faint wisps." + NOFW)

gif("blast", "water_plume", [R("ref_splash")], 960,
    "A TALL WATER PLUME, as when a shell plunges into a river, playing once over 8 frames. " + WATER_LINE + "Frame 1: a "
    "flat, wide ring of white foam bursts on the line with a short white spike in the middle. Frame 2: a narrow column of "
    "white and pale aqua water shoots straight up to half the frame's height, with a rounded white foam head. Frame 3: "
    "the column at its tallest, reaching almost to the top of the frame, about a quarter as wide as it is tall, crowned "
    "with a ragged white spray head and droplets, with a wide skirt of white foam and spray at its base. Frame 4: the top "
    "of the column bursts outward into a crown of spray and big round droplets that start to fall to both sides; the "
    "column thins. Frame 5: the column collapses into falling curtains of water and droplets arcing down on both sides. "
    "Frames 6 and 7: a low mound of foam and splash on the line, the last droplets falling, rings of ripples. Frame 8: a "
    "flat ring of foam and ripples on the line, almost gone. White, cream and pale aqua water with deep teal shading "
    "shapes and ink lines, crisp cel shapes.")

gif("blast", "dirt_burst", [R("ref_ground")], 960,
    "An EARTH BURST, as when a buried mine or a shell throws up a fountain of soil, playing once over 8 frames. " +
    GROUND_LINE + "Almost no fire: it is a geyser of dirt. Frame 1: a small, sharp, low yellow-white flash on the ground "
    "line. Frame 2: a tight V-shaped fountain of dark brown soil, clods and pebbles erupts up and out from that point, "
    "with a small orange flash at its root. Frame 3: the fountain at its tallest, taller than wide: a fan of dark earth "
    "clods, stones and torn tufts of grass flying up and out in arcs, while a low ring of tan dust rolls out along the "
    "ground at its foot. Frame 4: the clods reach the top of their arcs and fall outward to both sides; the column of "
    "earth opens and thins; tan dust puffs billow at the base. Frame 5: clods raining down on both sides in a loose "
    "curtain of falling soil, tan dust puffs on the ground. Frames 6 and 7: the last clods and pebbles falling, low tan "
    "dust puffs thinning into wisps. Frame 8: a few pebbles on the line and one faint dust wisp. Earthy browns, light tan "
    "dust and a little olive grass; the dust is light tan, never a dark cloud." + NOFW)

gif("blast", "shock_ring", [R("ref_dust")], 960,
    "A FLAT SHOCKWAVE RING OF DUST racing outward along the ground after a blast, seen from the side at a low angle, "
    "centred in the frame, playing once over 8 frames. It is VERY FLAT: a ring lying on the ground, drawn as a long thin "
    "horizontal ellipse, never more than one eighth as tall as it is wide. Frame 1: a small, bright cream-white flat "
    "ellipse ring at the centre, a quarter of the frame wide. Frame 2: the ring races outward: a thin flat ellipse half "
    "the frame wide, its edge a crisp band of pale tan dust curls with a cream-white leading edge, empty in the middle. "
    "Frame 3: wider, three quarters of the frame, its two ends rolling up into small curling dust crests. Frame 4: almost "
    "the full width of the frame, the dust band breaking into separate curls along its length. Frames 5 and 6: the full "
    "width, the ring now a dotted line of small rolling dust curls along the ellipse, thinning. Frames 7 and 8: only a "
    "few faint flat wisps along the ellipse, almost gone. Pale tan, cream and light warm-grey dust; flat in every frame, "
    "never a dome, never a cloud, never a halo.")

gif("blast", "smoke_column", [R("ref_puff"), R("ref_big")], 768,
    "A COLUMN OF LIGHT SMOKE rising from a burning wreck, playing once over 12 frames. " + GROUND_LINE + "The smoke is "
    "LIGHT warm grey and pale cream, made of separate rounded puffs with cream-lit upper left sides and slightly darker "
    "warm-grey undersides, outlined with a thin warm-grey ink line. Frame 1: a few small puffs pushing up from a narrow "
    "base on the ground line with a little orange flame at the very bottom. Frames 2 to 4: a column of rounded puffs "
    "climbs, each puff higher and a bit larger, the column leaning slightly to the right as it rises. Frames 5 to 7: the "
    "column reaches near the top of the frame, about a third as wide as it is tall; the upper puffs swell and open into "
    "curls; the lowest puffs thin. Frames 8 to 10: the column breaks up from the bottom: separate puffs drift upward, "
    "holes open in them, and they turn into long thin curling wisps leaning to the right. Frames 11 and 12: only a few "
    "thin pale wisps high up, fading to almost nothing. Never dark, never black or brown, never one solid blob: light, "
    "airy, broken into puffs and wisps.", frames=12, ms=90)

gif("blast", "spark_shower", [R("ref_spark")], 832,
    "A JET OF GRINDING SPARKS spitting out to ONE side from a point where hot steel is struck, like the sparks from a "
    "grinding wheel or a cutting torch, playing once over 8 frames. The point of impact is at the centre of the frame "
    "and ALL the sparks fly out to the RIGHT and DOWNWARD in a narrow cone: nothing goes up, nothing goes to the left. "
    "Frame 1: a small white-hot flash at the centre. Frame 2: a dense narrow jet of about thirty short white-yellow spark "
    "dashes streaks from the centre to the right and a little down, in a tight cone. Frame 3: the jet is longer; the far "
    "sparks start to curve downward under gravity, a few bounce. Frames 4 to 6: the sparks arc down in a loose curtain "
    "toward the lower right of the frame, turning orange and then dull red, with a few round molten droplets; small new "
    "sparks still spit from the centre; fewer each frame. Frames 7 and 8: a few dull red sparks falling at the lower "
    "right, almost gone. Each spark is a short thick cartoon dash with a white core and an orange ink edge. One-sided and "
    "lopsided: never radial, never round, never symmetric, never a fountain." + NOFW)

DEBRIS = ("centred in the frame, playing once over 8 frames. Frame 1: a small sharp pale flash and a little puff at the "
          "centre where it breaks. Frames 2 and 3: the pieces burst outward in all directions from the centre, spinning, "
          "with {puff} at the centre. Frames 4 to 6: the pieces fly further out, slow, tumble and start falling down under "
          "gravity; the puff thins into wisps. Frames 7 and 8: the last few pieces falling near the bottom of the frame, "
          "almost gone. At their widest the pieces fill about two thirds of the frame. ")
for name, refs, what, puff in (
        ("burst_wood", [R("ref_hit"), PROPREF + "ref_crates.png"],
         "A WOODEN SUPPLY CRATE SMASHED APART (the crate itself is not drawn, only the burst): broken honey-brown timber "
         "planks with dark ink grain, long pale splinters, two bent nails and a stencil-free board end, ",
         "a puff of pale sawdust"),
        ("burst_stone", [R("ref_hit"), PROPREF + "ref_slab.png"],
         "A BLOCK OF OLD MASONRY SHATTERED: angular chunks of pale grey-violet stone with warm lit tops and cool shadowed "
         "sides, flecks of green moss, gravel and grit, ",
         "a puff of pale cream-grey stone dust"),
        ("burst_metal", [R("ref_big")],
         "A STEEL PLATE TORN APART: bent and buckled panels of slate blue-grey painted steel with chipped paint and "
         "rivets, a twisted strip, nuts and bolts, a spring, and five or six short hot yellow sparks, ",
         "a small puff of light grey smoke"),
        ("burst_canvas", [R("ref_pop"), PROPREF + "ref_tarp.png"],
         "A CANVAS TENT TORN APART: ragged scraps of olive-khaki and cream canvas with stitched seams and brass eyelets, "
         "two frayed rope ends and a wooden tent peg, the scraps fluttering, folding and drifting slowly as they fall, ",
         "a small puff of pale dust"),
        ("burst_sand", [R("ref_dust")],
         "A SANDBAG BURSTING: a fan of pale golden sand spraying out, grains and clumps, two scraps of torn brown hessian "
         "sacking, the sand pouring down in streams as it falls, ",
         "a puff of pale sand dust"),
):
    gif("debris", name, refs, 832, what + DEBRIS.format(puff=puff) + NOFW)

gif("electric", "arc_hit", [R("ref_spark")], 832,
    "An ELECTRIC ARC STRIKE where a crackling arc of electricity hits a target, centred in the frame, playing once over "
    "8 frames, " + ELEC + ". Frame 1: a white-hot flash blob at the centre with three short jagged prongs. Frame 2: a "
    "crackling knot of electricity: five or six short jagged zig-zag arcs shoot out from the centre in uneven directions "
    "and of different lengths, each with sharp corners and little side forks, around a bright white core blob. Frame 3: "
    "the biggest: the arcs at full length, reaching about half way to the frame's edges, one curling round, small bright "
    "cyan sparks flicking off. Frame 4: different, shorter arcs in new directions. Frames 5 and 6: two or three small "
    "arcs flicker and a few little cyan sparks fly out. Frames 7 and 8: one tiny arc and a couple of sparks, almost gone. "
    "Uneven and lopsided." + NOT_ICON)

gif("electric", "arc_muzzle", [R("ref_muzzle")], 832,
    "An ELECTRIC DISCHARGE leaping from the tip of a coil gun, playing once over 8 frames, " + ELEC + ". " + LEFT_EDGE +
    "Frame 1: a small white-hot spark ball touching the left edge with tiny crackles. Frame 2: three or four short jagged "
    "zig-zag arcs fan out to the right from that point, reaching about a third of the way across. Frame 3: one long "
    "jagged arc leaps to the right, half way across, with small side forks, the others shorter. Frame 4: only small "
    "crackles at the left edge. Frames 5 to 8: a second discharge, the same as frames 1 to 4 with different arc shapes. "
    "It stays in the left half of the picture." + NOT_ICON)

gif("electric", "zap_loop", [R("ref_spark")], 832,
    "ELECTRICITY CRACKLING over an electrified object, a looping animation of 8 frames, centred in the frame, " + ELEC +
    ". In every frame: four to six small, crooked zig-zag electric arcs with sharp corners and tiny side forks dance "
    "over a roughly round area in the middle of the frame, about two thirds of the frame wide, each arc short and "
    "jumping between invisible points, with a few little bright cyan sparks. Each frame shows DIFFERENT arcs in "
    "different places, like a random crackle, but always the same overall size and amount." + LOOP + " No object, no "
    "ball, no sphere, no circle outline: only the arcs and sparks." + NOT_ICON)

gif("electric", "bolt_strike", [R("ref_spark")], 960,
    "A LIGHTNING STRIKE from the sky hitting the ground, playing once over 8 frames, " + ELEC + ". " + GROUND_LINE +
    "The bolt comes down from the TOP edge of the picture and strikes the ground line at the centre. Frame 1: the "
    "LEADER: a thin, faint, crooked cyan zig-zag line feeling its way down from the top edge with a few short branches, "
    "reaching most of the way to the ground. Frame 2: the FULL BOLT: one thick, bold, jagged bolt from the top edge all "
    "the way down to the ground, with two or three thinner branches forking off it; where it hits the ground a bright "
    "white and cyan flat flash spreads sideways along the ground line, only about a QUARTER of the frame wide, and "
    "chips and sparks fly up. Frame 3: the bolt "
    "still there in a slightly different zig-zag, thinner; the ground flash at its widest, a low splash of white and cyan shapes "
    "along the ground about a THIRD of the frame wide with small arcs crawling outward. Frame 4: AFTERGLOW: the bolt is a thin violet and "
    "cyan ghost line, broken in places; small arcs crawl on the ground. Frame 5: FLICKER: the bolt flashes back thick and "
    "bright for a moment along the same path. Frame 6: a thin broken fading line, a few sparks on the ground. Frame 7: "
    "only a few small crackles and sparks on the ground. Frame 8: completely empty, nothing left. Tall and narrow: the "
    "main bolt is about one fifteenth of the frame wide, and nothing ever reaches the left or right edge of the frame." + NOT_ICON)

gif("small", "rocket_flame", [R("ref_muzzle")], 832,
    "The EXHAUST FLAME of a flying projectile's jet, a looping animation of 8 frames. " + LEFT_EDGE + "A short fierce "
    "jet: a white-hot round core touching the left edge, a yellow cone, then orange and red ragged tongues, reaching "
    "about half way across the picture, about a quarter as tall as it is long, with one or two small flame licks "
    "breaking off at its end. Each frame the cone and the tongues flicker and change length a little (longer, shorter, "
    "split)." + LOOP + " No smoke, no trail, no projectile, not a comet, not a shooting star.")

gif("small", "trail_puff", [R("ref_puff")], 832,
    "One SMALL PUFF of exhaust smoke left hanging in the air, centred in the frame, playing once over 8 frames. Frame 1: "
    "a small, tight, round puff with a hot orange-yellow heart and a light grey rim. Frame 2: a little bigger, the heart "
    "turning orange, the puff pale warm grey with two or three rounded lobes. Frames 3 to 5: an all light warm-grey puff "
    "of three or four rounded lobes, cream-lit at the upper left, slowly swelling to about a third of the frame wide. "
    "Frames 6 and 7: it thins, holes open in it and it breaks into curls. Frame 8: two tiny wisps. Light and pale, "
    "never dark.")

gif("small", "flame_puff", [R("ref_flame"), R("ref_air")], 832,
    "One PUFF OF FLAMETHROWER FIRE, a single ball of burning spray, centred in the frame, playing once over 8 frames (the "
    "stream of a flamethrower is many of these overlapping). Frame 1: a small round white-hot yellow-white blob with a "
    "ragged edge. Frame 2: it swells into a lumpy ball of yellow flame with a white heart and an orange rim, about a "
    "quarter of the frame wide. Frame 3: bigger, a rolling ball of orange flame with a yellow heart and ragged licking "
    "edges, a third of the frame wide. Frame 4: the biggest, half the frame wide: deep orange and red curls billowing, "
    "the yellow heart shrinking. Frame 5: it breaks into red-orange curling tongues with a small pale grey puff on top. "
    "Frame 6: a pale warm-grey puff with a last orange curl. Frames 7 and 8: a thin pale grey wisp, almost gone. Round "
    "and blobby with no direction, never dark.")

gif("small", "pilot", [R("ref_flame")], 832,
    "A TINY PILOT FLAME at the tip of a nozzle, a looping animation of 8 frames. " + LEFT_EDGE + "A small teardrop of "
    "flame lying on its side: a blue root touching the left edge, a yellow-white heart and an orange tip, about one "
    "fifth of the picture long; each frame the tip wobbles, stretches and shrinks a little, sometimes a tiny lick "
    "breaking off." + LOOP + " Small and simple: not a candle, not a lantern, no smoke.")

gif("small", "steam_vent", [R("ref_puff")], 832,
    "A JET OF WHITE STEAM blasting straight up from a vent, playing once over 8 frames. " + GROUND_LINE + "Frame 1: a "
    "short, narrow, hissing white jet bursts up from a point on the ground line. Frame 2: a tall narrow column of white "
    "steam shoots up into the top third of the frame: a tight jet at the bottom opening into billowing rounded puffs "
    "higher up. Frames 3, 4 and 5: the jet keeps blasting at full strength: the same tall column, a narrow white jet at "
    "the root widening into rounded cream-white and pale blue-grey puffs that roll and swirl upward, the shapes "
    "changing each frame, the overall size the same. Frame 6: the jet weakens and shortens; the upper puffs drift "
    "loose. Frames 7 and 8: the jet stops; a few pale puffs and wisps float up and fade. White, cream and very pale "
    "cool grey with pale blue shading, never dark.")

HIT = ("centred in the frame, playing once over 8 frames. Small and compact: at its biggest it fills only about a third "
       "of the frame. ")
gif("small", "hit_dirt", [R("ref_hit")], 832,
    "A BULLET STRIKING EARTH, " + HIT + "Frame 1: a tiny sharp pale flash. Frame 2: a sharp spurt of brown earth and "
    "little clods kicks up from the centre, mostly upward in a narrow V, with a small tan dust puff. Frame 3: the spurt "
    "at its biggest, clods flying up and out, a rounded tan dust puff. Frames 4 and 5: the clods fall, the dust puff "
    "swells and thins. Frames 6 to 8: a fading tan dust wisp and a couple of falling crumbs.")
gif("small", "hit_stone", [R("ref_hit")], 832,
    "A BULLET STRIKING A STONE WALL, shown as the effect alone: there is NO rock, NO stone block, NO wall and NO bullet "
    "anywhere in the picture, only what flies off the point of impact at the centre of the frame. " + HIT + "Frame 1: a "
    "tiny white-yellow flash with one short ricochet spark. Frame 2: a fan of sharp, small, angular grey-violet stone "
    "chips and grit bursts back to the LEFT and up from the centre, with a small pale cream-grey dust puff and two short "
    "bright spark dashes. Frame 3: the chips fly further, the puff rounder. Frames 4 and 5: the chips fall, the puff "
    "thins. Frames 6 to 8: a faint pale dust wisp and a chip or two, almost gone.")
gif("small", "hit_wood", [R("ref_hit")], 832,
    "A BULLET STRIKING A TIMBER BEAM, shown as the effect alone: there is NO plank, NO beam, NO wood block and NO bullet "
    "anywhere in the picture, only what flies off the point of impact at the centre of the frame. " + HIT + "Frame 1: a "
    "tiny pale flash. Frame 2: long thin pale honey-coloured wooden splinters and slivers spray back to the LEFT and up "
    "from the centre in a fan, with a small puff of pale sawdust. Frame 3: the splinters fly further and spin, the "
    "sawdust puff rounder. Frames 4 and 5: the splinters fall, the puff thins. Frames 6 to 8: a faint sawdust wisp and "
    "one falling sliver, almost gone.")
gif("small", "hit_metal", [R("ref_spark")], 832,
    "A BULLET STRIKING STEEL PLATE, " + HIT + "Frame 1: a bright white-hot flash with four uneven points. Frame 2: a "
    "sharp hot spark spray: a white core and eight short straight yellow-white spark dashes spraying out to one side in "
    "a fan, and a small flat ring of orange around the core. Frame 3: the sparks fly further and begin to curve down, "
    "turning orange. Frames 4 and 5: a few orange sparks falling and a tiny puff of light grey smoke. Frames 6 to 8: two "
    "or three tiny red sparks, almost gone. Very bright, hot and crisp." + NOFW)
gif("small", "hit_water", [R("ref_splash")], 832,
    "A BULLET STRIKING WATER, " + HIT + "Frame 1: a tiny flat white ring of foam. Frame 2: a thin spout of white and "
    "pale aqua water jumps straight up from the centre with a small crown of spray and droplets around its base. Frame "
    "3: the spout at its tallest, droplets flying out to both sides. Frames 4 and 5: the spout falls back into round "
    "droplets. Frames 6 to 8: a few droplets falling and a small flat ring of foam, almost gone.")

gif("small", "speedlines", [R("ref_kick")], 832,
    "SPEED LINES left behind by something moving very fast, playing once over 8 frames. The lines start near the LEFT "
    "edge of the picture around its middle height and stream to the RIGHT. A bundle of five or six long, straight, "
    "parallel horizontal streaks of cream-white with pale yellow bodies and thin warm orange ink edges, of different "
    "lengths, each tapering to a sharp point at its right end, staggered in a band about a fifth of the picture tall. "
    "Frame 1: short streaks close to the left edge. Frames 2 and 3: the streaks at full length, the longest reaching "
    "three quarters of the way across. Frames 4 to 6: the streaks thin, shorten from their right ends and break into "
    "dashes. Frames 7 and 8: two faint short dashes near the left, almost gone. No character, no foot, no boot.")
gif("small", "land_ring", [R("ref_dust")], 832,
    "A QUICK RING OF DUST puffing out flat along the ground around a landing point, playing once over 8 frames. " +
    GROUND_LINE + "It is very flat: a low ring of dust seen from the side at a low angle, a long narrow ellipse lying on "
    "the ground line. Frame 1: a small flat cream-tan puff on the ground line at the centre. Frame 2: a low flat ring of "
    "small rounded tan dust curls spreading outward to both sides, about a third of the frame wide. Frame 3: wider, half "
    "the frame, the curls rolling outward at both ends, still low. Frames 4 and 5: the ring at its widest, two thirds of "
    "the frame, thinning and breaking into separate small curls along the ellipse. Frames 6 to 8: a few small fading "
    "wisps at the two ends. Low and flat in every frame, never taller than one sixth of its width. Pale tan and cream "
    "dust, light, never dark.")
gif("small", "skid", [R("ref_dust")], 832,
    "A SKID: dust and grit sprayed backward by feet braking hard on a dirt path while sliding to the RIGHT, playing once "
    "over 8 frames. " + GROUND_LINE + "Frame 1: a small burst of grit and dust at the centre on the ground line. Frames 2 "
    "and 3: a low, flat, streaky spray of tan dust, little pebbles and grit shoots back to the LEFT along the ground, low "
    "and long, with three or four short horizontal dust streaks. Frame 4: the spray at its longest, curling up at its "
    "left end into small dust curls. Frames 5 and 6: the dust curls settle, the streaks break into specks. Frames 7 and "
    "8: a few specks and a faint wisp, almost gone. Low and flat, never taller than a quarter of its length.")

still("decals", [R("ref_ground"), REF + "ref_floor.png"], 1536, 1536,
      "4 separate MARKS LEFT ON THE GROUND for a side-scrolling game, one per row in 4 rows, each centred in its row "
      "with wide empty space between the rows. The game's floor is seen from a LOW angle, like the dirt path in the "
      "second reference, so each mark is a FLAT ELLIPSE lying on the ground, about four to five times as wide as it is "
      "tall, with crisp edges and STRONG CONTRAST so it reads clearly on warm orange-brown earth. (1) A SHELL CRATER: a "
      "shallow round hole blasted into the earth, its inside a near-black sooty charcoal hollow with cool dark shadow on "
      "its far side and a little warm light on its near slope, its rim a lumpy ring of broken dark clods and pebbles lit "
      "warm on top, a few clods scattered around it. (2) A SMALLER CRATER of a different, rounder shape, the same kind "
      "of sooty hole and clod rim. (3) A SCORCH MARK: a flat burnt splash of black-brown soot on the ground with ragged "
      "streaks radiating outward, darkest charcoal in the middle, grey ash flecks and a few dull orange specks; no hole, "
      "no rim. (4) A CRACK: a jagged dark crack splitting across a patch of flat stone paving, with branching side "
      "cracks and chipped pale flakes along it, deep indigo-black in the gaps; only the crack and its chips, no "
      "paving stones drawn around it. No ground or path is drawn around any mark.")

still("bolt_forks", [R("ref_spark")], 1536, 1024,
      "3 separate pieces of jagged cartoon lightning, one per row in 3 rows, with wide empty space between the rows, each "
      + ELEC + ". Each piece lies HORIZONTALLY: it starts exactly at the left side of the picture at the middle of its "
      "row and ends exactly at the right side of the picture at the SAME height, running the full width, crooked in "
      "between. (1) a bold thick bolt with big zig-zags and one short side fork; (2) a thinner, more crooked bolt with "
      "many small kinks and two tiny side forks; (3) a medium bolt with uneven zig-zags and one longer side fork that "
      "splits off and ends in a point. Each zig-zag stays within its own row." + NOT_ICON)

still("ambient", [R("ref_puff"), R("ref_spark")], 2048, 1024,
      "8 separate tiny game particles in a grid of 4 columns and 2 rows, each centred in its own cell with lots of empty "
      "space around it, each drawn LARGE so it fills about half of its cell. Top row: (1) a single slender pointed jungle "
      "leaf, fresh emerald green with a lighter midrib and a cream sunlit edge, tilted; (2) a different single leaf: "
      "rounded, golden ochre and russet with a curled tip, seen at an angle; (3) a floating MOTE of sunlit dust: a plain "
      "round soft cream-gold dot with a white centre and a thin warm rim, perfectly round and simple, no wings, not an "
      "insect; (4) SPRAY: a small cluster of three round water droplets in white and pale aqua with white glints, one "
      "big and two small. Bottom row: (5) an EMBER: a small irregular flake of glowing ash, hot orange with a yellow "
      "centre and a dark red-brown edge, like a scrap of burnt paper glowing at its edge; (6) SAND: a tiny cluster of "
      "five or six grains of pale golden sand of different sizes; (7) RAIN: one single thin straight raindrop streak, a "
      "long slim stroke slanting slightly to the left at the bottom, pale blue-white with a white core; (8) a SIGHT DOT: "
      "a small round hot coral-red dot with a white-hot centre and a thin dark crimson ring around it, like the spot of "
      "a sight beam.")


def make_refs():
    import numpy as np
    from PIL import Image, ImageSequence
    d = os.path.join(ROOT, "art-src", "fx2", "ref")
    os.makedirs(d, exist_ok=True)
    for name, (g, i) in REFS.items():
        p = os.path.join(d, name + ".png")
        if os.path.exists(p):
            continue
        src = Image.open(os.path.join(ROOT, "art-src", "fx", g + ".gif"))
        fr = [f.convert("RGBA") for f in ImageSequence.Iterator(src)][i]
        a = np.asarray(fr)
        ys, xs = np.nonzero(a[:, :, 3] > 24)
        m = 40
        box = (max(0, xs.min() - m), max(0, ys.min() - m), min(fr.width, xs.max() + m), min(fr.height, ys.max() + m))
        crop = fr.crop(box)
        bg = Image.new("RGBA", crop.size, (88, 100, 98, 255))
        bg.alpha_composite(crop)
        s = 768 / max(bg.size)
        if s < 1:
            bg = bg.resize((round(bg.width * s), round(bg.height * s)), Image.LANCZOS)
        bg.convert("RGB").save(p)
    p = os.path.join(d, "ref_floor.png")
    if not os.path.exists(p):
        m = Image.open(os.path.join(ROOT, "art-src", "preview", "bg2_mock_A_844x390.png")).convert("RGB")
        m.crop((0, 230, 844, 390)).resize((1266, 240), Image.LANCZOS).save(p)


if __name__ == "__main__":
    make_refs()
    os.makedirs(os.path.join(ROOT, "tools", "specs"), exist_ok=True)
    for g, items in jobs.items():
        json.dump(items, open(os.path.join(ROOT, "tools", "specs", f"fx2_{g}.json"), "w"), indent=1)
        print(f"fx2_{g}", len(items), "jobs")
