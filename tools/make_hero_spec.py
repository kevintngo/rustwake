#!/usr/bin/env python3
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDIT = "openai/gpt-image-2.6/sunburst/edit"
OUT = "art-src/hero2"

TAIL = (" Exactly the same character on every frame: same design, proportions, colours, gear and size, at the same scale"
        " across all frames, with the small details (pouches, straps, patches, stripes) in the same places on every"
        " frame. Rendered exactly like the reference model sheet: rich hand-drawn ink-and-gouache animation cel,"
        " confident brush-pen ink outlines of varying weight in deep indigo-brown (never pure black), opaque gouache"
        " colours with crisp shadow shapes and a thin warm coral rim light, chunky squat proportions about three heads"
        " tall. The whole figure fits inside the frame with a little margin, feet near the bottom. Only this one"
        " character: no ground, no cast shadow, no other characters, no muzzle flash, no bullets, no smoke, no text."
        " Transparent background.")
READ = (" It must read instantly when shrunk to a tiny game sprite: a bold, continuous dark outline around the whole"
        " silhouette, an open, clear pose with the arms, legs and weapon kept apart from the body, and big clean"
        " areas of the identifying colours.")
CLEAN = " No insignia, no emblems, no flags, no radios, no antennas, no headsets, no lettering or numbers on anything."

LEGS_TAIL = TAIL.replace("The whole figure fits inside the frame with a little margin, feet near the bottom. Only this one"
                         " character:",
                         "The legs fit inside the frame with a little margin, boots near the bottom. Only these legs of"
                         " this one character:")
TORSO_TAIL = TAIL.replace("The whole figure fits inside the frame with a little margin, feet near the bottom. Only this"
                          " one character:",
                          "The upper body fits inside the frame with a little margin, the jacket hem in the lower part of"
                          " the frame. Only this upper body of this one character:")
SMOKE_TAIL = TORSO_TAIL.replace("no bullets, no smoke, no text", "no bullets, no text; the only smoke is the small"
                                " wisp from the open breech described above")

HERO_SHEET = "@concept/02-hero-sheet.png"
SPLIT_REF = f"@{OUT}/ref_split.png"
ANCHOR = f"@{OUT}/anchor_sheet.png"


def weapon_anchor(w):
    return f"@{OUT}/anchor_{w}.png"

HERO = ("SERGEANT JUNO REYES, the young woman soldier shown as figure 1 (the strict side view facing right, at the far"
        " left) of the reference model sheet: a sand-tan steel combat helmet with brass goggles strapped on its"
        " front, messy dark-brown hair with a short ponytail, a mustard-yellow field jacket with rolled-up sleeves"
        " that reaches down over her hips, a long tattered coral-red scarf, a canvas webbing belt with ammunition"
        " pouches and a canteen, olive-green trousers with a knee patch and rolled tan cuffs, chunky brown lace-up"
        " boots, brown fingerless gloves")
SIDE_R = "Strict SIDE view (profile) facing RIGHT, exactly like figure 1 on the sheet"

SPLIT_NOTE = (" The second reference image shows how her sprite is split into two layers: the whole figure, the upper"
              " body alone and the legs alone, all at the same scale.")
ANCHOR_NOTE = (" The second reference image shows EXACTLY THIS SPRITE, built from two separate layers: on the left the"
               " whole figure, in the middle the upper-body layer alone, on the right the legs layer alone, all at one"
               " scale. Draw exactly this sprite: the same head and helmet size, the same body proportions, the same leg"
               " length and boot size, the same line weight, colours and level of detail; only the pose changes.")

LEGS_LAYER = ("THIS IS ONLY THE LEGS LAYER of a game sprite that is built from two separate cut-out layers (like the"
              " legs drawing on the right of the second reference image): draw ONLY her legs and hips, that is the"
              " olive-green trousers from the waistband down (hips and seat, the knee patch, the rolled tan cuffs) and"
              " the chunky brown lace-up boots. NOTHING ABOVE THE WAIST is drawn: no jacket, no belt, no pouches, no"
              " canteen, no arms, no hands, no gun, no scarf, no head, no helmet. The trousers end at the top in a"
              " clean, gently rounded waist edge with the same width on every frame (her upper body is drawn"
              " separately and placed on top of it).")
TORSO_LAYER = ("THIS IS ONLY THE UPPER-BODY LAYER of a game sprite that is built from two separate cut-out layers (like"
               " the upper-body drawing in the middle of the second reference image): draw ONLY her upper body, that"
               " is the helmet with goggles, head, ponytail, the coral scarf, the mustard field jacket down to its hem"
               " with the webbing belt, pouches and canteen, both arms, the gloves and the weapon. NOTHING BELOW THE"
               " JACKET HEM is drawn: no trousers, no legs, no boots (her legs are drawn separately underneath). The"
               " hem of the jacket is the bottom edge of the drawing. Her hips stay at exactly the same place in the"
               " frame on every frame; only the chest, shoulders, arms, head and weapon move.")

GUNS = {
    "carbine": ("gun 1, the carbine", "her chunky M4-style carbine (worn gunmetal with a tan stock and grip) with a short"
                " fat grenade-launcher tube under the barrel, exactly as on the model sheet"),
    "mg": ("gun 2, the belt-fed light machine gun", "a big belt-fed LIGHT MACHINE GUN, longer and much heavier than her"
           " carbine: a long barrel inside a perforated cooling jacket, a folded bipod under the muzzle end, a carrying"
           " handle on top, a square box magazine on the side with a short belt of brass rounds looping out of it, a"
           " wooden stock and pistol grip"),
    "shotgun": ("gun 3, the pump shotgun", "a chunky PUMP-ACTION SHOTGUN: one thick round barrel with a magazine tube"
                " under it, a big ridged wooden pump grip on the magazine tube, a wooden stock and grip, a simple bead"
                " sight, worn dark gunmetal"),
    "launcher": ("gun 4, the stubby grenade launcher", "a stubby BREAK-OPEN GRENADE LAUNCHER: one very short, very fat"
                 " wide-bore barrel (about as long as her forearm), a hinge in front of the trigger guard, a chunky"
                 " wooden stock and fore-grip, a flip-up ladder sight, worn olive-drab and gunmetal"),
    "arc": ("the arc caster", "a stubby ARC CASTER coil gun: a short, thick gunmetal body wrapped in shiny copper wire"
            " coils, a round glass cell mounted on top of it that glows soft cyan inside, and at the muzzle end two"
            " short, thick copper prongs sticking straight forward, one above the other with a clear gap between them,"
            " like the tines of a big tuning fork seen from the side,"
            " with a wooden stock and pistol grip"),
}
HOLD_FWD = ("She holds the {gun} with both hands, the stock tucked against her shoulder, the barrel pointing straight"
            " forward to the right and perfectly level at chest height, the whole weapon clearly visible in front of"
            " her body, both elbows bent")
HOLD_UP = ("She holds the {gun} with both hands, the stock tucked against her shoulder, the barrel raised steeply about"
           " 55 degrees above level, pointing up and forward to the upper right, the whole weapon clearly visible in"
           " front of her body, leaning back very slightly from the waist")
RECOIL = {
    "carbine": ("Frame 1 is the steady rest hold. Frames 2 to 8 are one shot: in frame 2 she fires and the carbine kicks"
                " back into her shoulder, the barrel jumping up a little and her shoulders and helmet jolting back;"
                " frame 3 is the kick at its strongest, the scarf tails jerking; frames 4 to 8 she settles forward step"
                " by step back to exactly the rest hold of frame 1, the barrel coming back down to its aim."),
    "mg": ("Frame 1 is the steady rest hold. Frames 2 to 5 are a rapid juddering burst that loops: the heavy gun shakes"
           " and hammers back against her shoulder, alternating between a strong kick back with the barrel bouncing up"
           " (frames 2 and 4) and a smaller kick (frames 3 and 5), her shoulders and helmet shaking, the brass belt"
           " jumping; frames 6 to 8 she settles back to exactly the rest hold of frame 1."),
    "shotgun": ("Frame 1 is the steady rest hold. Frames 2 to 8 are one blast and a pump: in frame 2 she fires and the"
                " shotgun kicks hard, the barrel jumping up steeply and her whole upper body rocking back; frame 3 she"
                " rocks forward again; in frame 4 her front hand racks the pump grip back toward her (the grip slides"
                " back along the magazine tube); in frame 5 she pushes the pump grip forward again; frames 6 to 8 she"
                " settles back to exactly the rest hold of frame 1."),
    "launcher": ("Frame 1 is the steady rest hold. Frames 2 to 8 are one heavy shot: in frame 2 she fires and the"
                 " launcher gives a huge kick, the barrel jumping up and her shoulders, head and helmet thrown back;"
                 " frame 3 she is still rocked back; in frames 4 and 5 she breaks the launcher open at the hinge (the"
                 " short barrel tips down) and a small wisp of grey smoke curls out of the open breech; in frame 6 she"
                 " snaps it shut; frames 7 and 8 she settles back to exactly the rest hold of frame 1."),
    "arc": ("Frame 1 is the steady rest hold, the glass cell glowing soft cyan. Frames 2 to 8 are one zap: in frame 2"
            " she fires, a small kick back into her shoulder with the prongs bobbing up a little, and the glass cell"
            " flares bright white-cyan; in frame 3 the cell is still bright and she is still pushed back a little;"
            " frames 4 to 8 the cell dims step by step to its soft cyan glow and she settles back to exactly the rest"
            " hold of frame 1. Nothing electric is drawn outside the gun: no lightning, no sparks, no arcs, no glow"
            " around the prongs (the game draws the bolt)."),
}


def job(name, prompt, refs, frames=8, size=832, fmt="gif", quality="medium", w=None, h=None, out=OUT):
    inp = {"prompt": prompt, "image_urls": refs, "image_size": {"width": w or size, "height": h or size},
           "background": "transparent", "output_format": fmt, "quality": quality}
    if frames > 1:
        inp.update({"frame_count": frames, "frame_duration_ms": 90})
    return {"name": name, "endpoint": EDIT, "out": f"{out}/{name}.{fmt}", "input": inp}


def head(what=f"draw a hand-drawn cel animation: 8 frames."):
    return f"Using {HERO}, {what} "


def ref_jobs():
    split = (f"Using {HERO}, and her chunky M4-style carbine (worn gunmetal with a tan stock and grip) with a short fat"
             " grenade-launcher tube under the barrel, draw a clean LAYER REFERENCE SHEET for a game sprite that is"
             " built from two separate cut-out layers, legs and upper body. Three drawings of her side by side, left"
             " to right, all in strict side view (profile) facing RIGHT exactly like figure 1 on the sheet, all at"
             " EXACTLY THE SAME SCALE and all standing on one shared, invisible, level ground line (the boots of the"
             " first and third drawings touch the same line, the second drawing floats at the height it has in the"
             " first). 1. LEFT: her whole figure, standing at ease with her feet apart, holding the carbine level in"
             " both hands, aimed forward to the right. 2. MIDDLE: the UPPER-BODY LAYER alone, exactly as it is in the"
             " left drawing and at the same height above the ground line: helmet with goggles, head, ponytail, scarf,"
             " the mustard jacket down to its hem with the belt, pouches and canteen, arms, gloves and carbine. Below"
             " the jacket hem nothing is drawn: no trousers, no legs, no boots; the jacket hem is its bottom edge. 3."
             " RIGHT: the LEGS LAYER alone, exactly as in the left drawing and standing on the same ground line: the"
             " olive trousers from the waistband down, hips and seat, the knee patch, the rolled tan cuffs and the"
             " boots. Above the waist nothing is drawn: no jacket, no belt, no arms, no gun, no head; the trousers"
             " end at the top in a clean, gently rounded waist edge. Generous empty space between the three drawings."
             " Rendered exactly like the reference model sheet: rich hand-drawn ink-and-gouache animation cel,"
             " confident brush-pen ink outlines of varying weight in deep indigo-brown (never pure black), opaque"
             " gouache colours with crisp shadow shapes and a thin warm coral rim light, chunky squat proportions about"
             " three heads tall. No ground, no cast shadow, no labels, no text, no numbers, no arrows, no guide lines."
             " Transparent background." + CLEAN)
    return [job("ref_split", split, [HERO_SHEET], frames=1, fmt="png", quality="high", w=2496, h=1248)]


def legs_prompts():
    lt = LEGS_TAIL + READ.replace("the arms, legs and weapon kept apart from the body", "the two legs kept clearly"
                                  " apart") + CLEAN
    h = head() + ANCHOR_NOTE + " " + LEGS_LAYER + " "
    run = ("A full run cycle of 8 different poses: frames 1 to 4 the right leg leads (contact, down, passing, up),"
           " frames 5 to 8 the left leg leads (contact, down, passing, up), with a clear gap between the legs and a"
           " bouncy up-and-down of the hips. LONG BOUNDING STRIDES: in the contact frames the front heel lands far"
           " ahead of the hips and the back boot pushes off far behind them, the legs spread wide like an open pair of"
           " scissors; in the up frames both boots are off the ground")
    return {
        "legs_idle": h + f"{SIDE_R}: a looping idle on the spot, standing with her feet planted apart, the front (right)"
                     " foot a little forward and the back foot behind, knees soft. She breathes: her knees flex very"
                     " slightly and straighten again over the 8 frames, the hips dipping a tiny amount (frames 1 to 4"
                     " down, frames 5 to 8 up). The boots never move. A smooth loop." + lt,
        "legs_run": h + f"{SIDE_R}: a bouncy cartoon run cycle on the spot (treadmill run: the hips stay centred in the"
                    f" frame and she runs toward the right). {run}. A smooth loop." + lt,
        "legs_air": h + f"{SIDE_R}: the legs during a jump, drawn IN PLACE (the game moves her: the waist stays at the"
                    " same spot in every frame, only the legs change shape), playing once. Frame 1 launch: both legs"
                    " stretched straight down below the hips, toes pointed, pushing off. Frames 2 and 3 rising: the"
                    " knees bend and come up. Frames 4 and 5 apex: both knees tucked up high in front of the hips,"
                    " boots under the seat, a compact floating pose. Frames 6 and 7 falling: the legs extend down again,"
                    " the front leg reaching forward and down for the ground. Frame 8 about to land: both legs straight"
                    " down under the hips, knees slightly bent, boots flat and ready to touch down." + lt,
        "legs_crouch": h + f"{SIDE_R}: a HELD very low crouch on the spot, looping. In ALL 8 frames she squats right"
                       " down, sitting back on her heels, the knees sharply bent and pointing forward to the right, the"
                       " thighs nearly level, so her waist is only about a third of its standing height above the"
                       " ground and the legs are wider than they are tall. The boots never move; the only change is a"
                       " tiny breathing bob of the hips. A smooth loop." + lt,
    }


def legs_jobs():
    return [job(n, p, [HERO_SHEET, SPLIT_REF if n == "legs_idle" else ANCHOR]) for n, p in legs_prompts().items()]


def torso_prompt(weapon, up):
    _gun_name, gun_desc = GUNS[weapon]
    hold = (HOLD_UP if up else HOLD_FWD).format(gun=gun_desc if weapon == "carbine" else "weapon")
    if weapon != "carbine":
        return special_prompt(weapon, hold, up)
    refs_note = SPLIT_NOTE if not up else ANCHOR_NOTE
    tail = TORSO_TAIL + READ + CLEAN
    return (head() + refs_note + " " + TORSO_LAYER + f" {SIDE_R}, firing. {hold}. " + RECOIL[weapon] +
            " The long tattered coral scarf tails flutter behind her. No muzzle flash and no fire at the muzzle: the"
            " game draws those." + tail)


SPECIAL_FWD_NOTE = (" The FIRST reference image is her upper-body layer exactly as it must be drawn (she holds her"
                    " carbine in it). Keep EXACTLY this drawing of her: the same helmet and head at the same size, the"
                    " same long mustard jacket from the scarf all the way down to the hem (the jacket is exactly as"
                    " long as in this image, the body is NOT shorter or squatter), the same shoulders, sleeves,"
                    " gloves, belt, pouches, canteen and scarf, the same line weight and colours. Her proportions"
                    " exactly as in that image: the helmet and head together take up only a little more than the top"
                    " third of the drawing's height, and from her chin down to the jacket hem is almost twice as tall"
                    " as her head. Only the gun changes: replace the carbine with {gun}. The second reference image is her model sheet (figure"
                    " 1 is her strict side view facing right); the third shows how her sprite is split into this"
                    " upper-body layer and a separate legs layer.")


SPECIAL_UP_NOTE = (" The FIRST reference image is her upper-body layer holding exactly this weapon, aimed forward,"
                   " drawn exactly as it must be. Keep EXACTLY this drawing of her and of the weapon: the same helmet"
                   " and head at the same size, the same long mustard jacket from the scarf all the way down to the"
                   " hem (the body is NOT shorter or squatter), the same shoulders, sleeves, gloves, belt, pouches,"
                   " canteen and scarf, the same weapon, the same line weight and colours. Her proportions exactly as"
                   " in that image: the helmet and head together take up only a little more than the top third of"
                   " the drawing's height, and from her chin down to the jacket hem is almost twice as tall as her"
                   " head. Only the aim changes: she now raises the weapon to aim steeply upward. The weapon is {gun}."
                   " The second reference image is her model sheet (figure 1 is her strict side view facing right);"
                   " the third shows how her sprite is split into this upper-body layer and a separate legs layer.")


def special_prompt(weapon, hold, up):
    gun_desc = GUNS[weapon][1]
    tail = (SMOKE_TAIL if weapon == "launcher" else TORSO_TAIL) + READ + CLEAN
    layer = TORSO_LAYER.replace("(like the upper-body drawing in the middle of the second reference image)",
                                "(exactly like the first reference image)")
    assert layer != TORSO_LAYER
    note = (SPECIAL_UP_NOTE if up else SPECIAL_FWD_NOTE).format(gun=gun_desc)
    return (head() + note + " " + layer + f" {SIDE_R}, firing. {hold}. " + RECOIL[weapon] + " The long tattered"
            " coral scarf tails flutter behind her. No muzzle flash and no fire at the muzzle: the game draws those."
            + tail)


def throw_prompt():
    tail = TORSO_TAIL + READ + CLEAN
    return (head() + ANCHOR_NOTE + " " + TORSO_LAYER + f" {SIDE_R}. An overhand grenade lob that plays once, while"
            " her carbine stays in her LEFT hand the whole time: in EVERY frame the carbine is held low and steady at"
            " her side in that one hand, pointing down and forward, fully visible. Frame 1 ready: a small round"
            " olive hand grenade held up in her raised right hand at shoulder height. Frames 2 and 3 the wind-up:"
            " she leans back, the throwing arm cocked far back behind her helmet, the grenade in that hand. Frame 4"
            " the release: the throwing arm whips forward and up in front of her face, the hand open and EMPTY at"
            " the front, high and forward (the game draws the grenade leaving that hand). Frames 5 and 6 the"
            " follow-through: the empty arm swings on forward and down, she leans forward. Frames 7 and 8 she"
            " recovers upright, the throwing hand coming back to the carbine. No grenade is drawn after frame 3."
            + tail)


def torso_jobs():
    jobs = []
    for w in GUNS:
        fwd_refs = [HERO_SHEET, SPLIT_REF] if w == "carbine" else [weapon_anchor("carbine"), HERO_SHEET, ANCHOR]
        jobs.append(job(f"torso_{w}_fwd", torso_prompt(w, False), fwd_refs))
        up_refs = [HERO_SHEET, ANCHOR] if w == "carbine" else [weapon_anchor(w), HERO_SHEET, ANCHOR]
        jobs.append(job(f"torso_{w}_up", torso_prompt(w, True), up_refs))
    jobs.append(job("torso_throw", throw_prompt(), [HERO_SHEET, ANCHOR]))
    return jobs


ANCHOR_WHOLE = f"@{OUT}/anchor_whole.png"
WHOLE_NOTE = (" The FIRST reference image is her whole sprite exactly as it must be drawn. Keep EXACTLY this character"
              " at exactly these proportions: the helmet and head together are only about a quarter of her full"
              " height (she is about four heads tall, helmet included), the long mustard jacket reaches down over her"
              " hips, her legs from the jacket hem down to the soles are about a third of her height, with the same"
              " big chunky boots; she is NOT more big-headed, shorter or squatter than in that image. The same"
              " helmet, goggles, scarf, jacket, belt, pouches, canteen, trousers, boots and carbine, the same line"
              " weight and colours; only the pose changes. The second reference image is her model sheet.")
WHOLE_TAIL = TAIL.replace("chunky squat proportions about three heads tall",
                          "chunky proportions exactly as in the first reference image (about four heads tall, helmet"
                          " included)")


def full_jobs():
    t = TAIL + READ + CLEAN
    note = ANCHOR_NOTE.replace("Draw exactly this sprite", "Draw exactly this sprite, the whole figure as on the left")
    h_dive = head() + note + f" {SIDE_R}"
    assert WHOLE_TAIL != TAIL
    t2 = WHOLE_TAIL + READ + CLEAN
    h = head() + WHOLE_NOTE + f" {SIDE_R}"
    gun = (" her chunky M4-style carbine (worn gunmetal with a tan stock and grip) with a short fat grenade-launcher"
           " tube under the barrel")
    P = {
        "full_slide": h + ". A fast feet-first SLIDE-KICK along the ground, drawn ON THE SPOT (the game moves her),"
                      " playing once. Frame 1: she drops low, leaning back, the front leg shooting forward. Frames 2"
                      " to 6: the slide itself, held: she slides on her seat and hip low along the ground, leaning back"
                      " on her bent left arm, the front (right) leg stretched straight out ahead of her, boot sole"
                      " first and kicking at shin height, the other leg bent under her, the" + gun + " held up and"
                      " back in her right hand, the scarf and ponytail streaming out behind; the pose flutters"
                      " slightly from frame to frame. Frames 7 and 8: she springs back up into a low crouch, ready"
                      " to run. The lowest point of the figure stays on the same ground line in every frame." + t2,
        "full_dive": h_dive + ". A DIVE-KICK held in the air, a looping pose drawn on the spot: her whole body is diving"
                     " forward and DOWN at about 40 degrees below horizontal toward the lower right, the front"
                     " (right) leg stretched out straight ahead along that line, boot sole first, the other leg"
                     " tucked up, the" + gun + " held back in one hand, the other arm flung back, the scarf and"
                     " ponytail whipping up and back behind her; a fierce grin. A smooth loop of 8 frames in which"
                     " only the scarf, ponytail and jacket flutter and the kick quivers; the body stays in the same"
                     " place and at the same angle." + t,
        "full_hurt": h + ", feet roughly in the same spot. A comic hit flinch that plays once: frame 1 ready stance"
                     " with the" + gun + " held level; frame 2 she is jolted backward, eyes squeezed shut, mouth in a"
                     " yelp, helmet knocked askew, arms jerked up; frames 3 and 4 she staggers back on her heels;"
                     " frames 5 to 8 she shakes it off and recovers to the ready stance of frame 1. Gentle and funny,"
                     " no wound." + t2,
        "full_death": h + ". A slapstick knock-out that plays once and stays inside the frame: frame 1 she is jolted"
                      " by a hit, eyes squeezed shut; frame 2 she is knocked backward off her feet, arms and legs flung"
                      " up, the" + gun + " flying loose; frames 3 and 4 she falls backward through the air; frame 5"
                      " she lands flat on her back with a little bounce; frames 6 to 8 she lies flat on her back with"
                      " her helmet tipped over her eyes, dazed, with a few little cartoon dizzy swirls (small spirals, no"
                      " stars) circling above her head; the last frame holds that pose. Gentle and funny: no blood, no"
                      " wound." + t2,
        "full_victory": h + ", turned slightly toward the viewer. A looping victory cheer on the spot: she bounces on"
                        " her toes and thrusts the" + gun + " high above her head in one hand while the other fist"
                        " pumps, with a huge happy grin, the coral scarf fluttering. Two bounces in 8 frames: frames 1"
                        " to 4 down, up, top, down; frames 5 to 8 the same again. A smooth loop." + t2,
    }
    return [job(n, p, [HERO_SHEET, ANCHOR] if n == "full_dive" else [ANCHOR_WHOLE, HERO_SHEET]) for n, p in P.items()]


HAZ_REF = "art-src/haz/ref"
MOUNT_F0 = f"@{OUT}/mount_ref.png"
MOUNT_NOTE = (" The FIRST reference image shows a soldier of the enemy army manning a heavy machine gun on a pintle post,"
              " behind its riveted steel splinter plate, seen from the waist up. Keep EXACTLY that machine gun, its"
              " splinter plate, its ammunition belt and its post: the same drawing, the same size, the same place in the"
              " frame, the bottom of the post on the same row, the barrel level and pointing right. Replace the soldier"
              " with HER, the young woman soldier of the second reference image (her whole sprite exactly as it must be"
              " drawn): the same sand-tan helmet with brass goggles, face, dark-brown hair and short ponytail, coral-red"
              " scarf, mustard jacket, webbing belt and brown fingerless gloves, the same line weight and colours. She is"
              " seen from the waist up behind the gun exactly like him, her belt on the same row as the bottom of the"
              " post, nothing of her below the belt. She is a SMALLER, slimmer figure than that soldier: keep exactly her"
              " proportions from the second reference image (the helmet and head together are only about a quarter of"
              " her full height; from her belt up to the top of her helmet is a little more than half of her full"
              " height), so her helmet is smaller than his and its top is lower in the frame than his was, by about an"
              " eighth of the picture's height. She stands behind the gun facing RIGHT in strict side view (profile),"
              " both hands gripping the two spade handles at the back of the gun (shown in the third reference image,"
              " the same gun alone), elbows bent, her shoulder close behind the gun, her eyes along the barrel; the"
              " splinter plate covers the front of her body. No carbine and no other weapon: only this machine gun.")
MOUNT_TAIL = (TAIL.replace("chunky squat proportions about three heads tall",
                           "chunky proportions exactly as in the second reference image (about four heads tall, helmet"
                           " included)")
              .replace("The whole figure fits inside the frame with a little margin, feet near the bottom. Only this one"
                       " character:",
                       "The framing is exactly that of the first reference image. Only this one character and this"
                       " gun:"))
MOUNT_FIRE_NOTE = (" The FIRST reference image is frame 1 of this animation exactly as it must be drawn: her at this"
                   " machine gun on its pintle post, behind its splinter plate, seen from the waist up. Draw EXACTLY that"
                   " heroine, gun, splinter plate, ammunition belt and post, at the same size and in the same place in"
                   " the frame, her gloved hands on the gun's handles behind the plate; the bottom of the post stays on"
                   " the same row and in the same place on every frame. The second reference image is her whole sprite"
                   " (her proportions and colours), the third the gun alone.")


def mount_jobs():
    t = MOUNT_TAIL + READ + CLEAN
    assert "about four heads tall" in t and "framing is exactly" in t
    idle = (head() + MOUNT_NOTE + " A looping idle: she keeps watch, scanning the bank ahead: over the 8 frames she"
            " slowly swings the gun a few degrees up (frames 1 to 4) and back down to level (frames 5 to 8), turning her"
            " head with it, her shoulders breathing, the coral scarf and the ponytail stirring in the wind. Frame 1 has"
            " the gun level, exactly as in the first reference image. The post and its bottom do not move: they stay in"
            " exactly the same place on every frame. No muzzle flash, no smoke, no bullets." + t)
    still = (head() + MOUNT_FIRE_NOTE + " A looping idle: she keeps watch, scanning the bank ahead: she breathes, her"
             " shoulders rising and falling a little, she turns her head slightly up and back down, her eyes searching,"
             " the coral scarf and the ponytail stirring in the wind, her whole upper body swaying very slightly. The"
             " machine gun, its splinter plate, its ammunition belt and its post do NOT move at all: they are exactly"
             " the same drawing in exactly the same place on every frame, the barrel level; only she moves. No muzzle"
             " flash, no smoke, no bullets." + t)
    fire = (head() + MOUNT_FIRE_NOTE + " A looping burst of fire: frame 1 she aims, still, the gun level; frames 2, 4"
            " and 6 the gun fires and KICKS with a hard recoil: it tips its muzzle up a little, turning on the top of"
            " its post, and jolts back a little toward her, while her shoulders, arms and helmet shudder back, her"
            " teeth gritted; frames 3, 5 and 7 it returns to level; frame 8 is like frame 1; the ammunition belt"
            " jumps, the scarf whips. The post and its bottom do not move: they stay in exactly the same place on every"
            " frame, and the gun stays seated on top of the post. No muzzle flash, no smoke, no bullets, no spent"
            " cases." + t)
    gun = f"@{HAZ_REF}/gun_alone.png"
    return [job("mount_idle_v1", idle, [f"@{HAZ_REF}/gunner_f0.png", ANCHOR_WHOLE, gun]),
            job("mount_idle", still, [MOUNT_F0, ANCHOR_WHOLE, gun]),
            job("mount_fire", fire, [MOUNT_F0, ANCHOR_WHOLE, gun])]


REF_CROUCH = f"@{OUT}/ref_crouch_legacy.png"
CROUCH_NOTE = (" The FIRST reference image is her whole sprite holding exactly this weapon, drawn exactly as it must be:"
               " keep EXACTLY this character and this weapon at exactly this size and these proportions (the helmet and"
               " head together are only about a quarter of her standing height, she is about four heads tall, helmet"
               " included, with the same big chunky boots); she is NOT smaller, NOT more big-headed, NOT squatter than"
               " in that image. The same helmet, goggles, scarf, jacket, belt, pouches, canteen, trousers, boots and"
               " weapon, the same line weight and colours. Only the pose changes: she drops into a deep, LOW firing"
               " crouch. The SECOND reference image is an older drawing of her in that crouch: follow it for the pose"
               " (the kneeling legs, the body folded forward, the head low behind the gun) but NOT for her proportions"
               " (its head is drawn too big) and not for the weapon. The third reference image is her model sheet.")
CROUCH_POSE = (" A deep, LOW firing crouch held on the spot, like a soldier ducking under a low wire or a sprinter down in"
               " the blocks, never a squat with a straight back. Her front knee is up, the front boot planted flat; her"
               " back knee, shin and the toe of the back boot rest on the ground behind it, and she sits back low on"
               " that heel. Her body is folded far forward over her thighs, the back rounded and nearly level, the chest"
               " down close to the front knee; her head is pulled down between her hunched shoulders and pushed"
               " FORWARD, her face ahead of her front knee, not sitting up on top of her body; the helmet brim is tipped"
               " forward and down over her brow. She holds the weapon of the first image, {gun}, level with both hands, the stock tucked into her"
               " shoulder, the barrel pointing straight forward to the right, held LOW, just above the ground at about a"
               " third of her standing height, and she sights along it, her cheek against the stock. The top of her"
               " helmet is only about three fifths as high above the ground as when she stands in the first image (she"
               " is the same size, only folded down low) and stays that low on every frame: nothing of her, not the"
               " helmet, the ponytail or the scarf, ever rises higher than that. The long tattered coral scarf streams"
               " straight back behind her, low, level with her shoulders. Both boots stay on one level ground line on"
               " every frame and never move. ")
CROUCH_STAY = (" She stays down in the crouch the whole time: the recoil rocks her shoulders and helmet BACK, never up;"
               " the helmet never rises higher than in frame 1; her knees and boots never move. No muzzle flash and no"
               " fire at the muzzle: the game draws those.")


def crouch_jobs():
    read = READ.replace("an open, clear pose with the arms, legs and weapon kept apart from the body",
                        "a clear, compact pose with the weapon held clear in front of her face and front knee")
    assert read != READ
    out = []
    for w in GUNS:
        tail = WHOLE_TAIL
        if w == "launcher":
            tail = tail.replace("no bullets, no smoke, no text", "no bullets, no text; the only smoke is the small wisp"
                                " from the open breech described above")
            assert tail != WHOLE_TAIL
        gun = GUNS[w][1] if w != "carbine" else "her carbine"
        p = (head() + CROUCH_NOTE + f" {SIDE_R}." + CROUCH_POSE.format(gun=gun) + RECOIL[w] + CROUCH_STAY + tail +
             read + CLEAN)
        name = f"crouch_{w}_v1" if w in CROUCH2_RECOIL else f"crouch_{w}"
        out.append(job(name, p, [f"@{OUT}/anchor_whole_{w}.png", REF_CROUCH, HERO_SHEET]))
    return out + crouch_redraw_jobs()


CROUCH2_NOTE = (" The FIRST reference image is frame 1 of this animation exactly as it must be drawn: her in a deep, low"
                " firing crouch, holding {gun}. Keep EXACTLY this drawing: the same pose, the same size and the same"
                " proportions (her helmet and head, her body, arms, gloves, legs, boots and the weapon exactly as big"
                " as in this image: her head is NOT bigger, her body and weapon are NOT smaller), the same place in"
                " the frame, the same line weight and colours; only tidy the joins around her neck and scarf. The"
                " second reference image is her whole sprite standing with the same weapon (she is about four heads"
                " tall, helmet included); the third is her model sheet.")
CROUCH2_RECOIL = {
    "shotgun": ("Frame 1 is the steady rest hold, exactly the first reference image. Frames 2 to 8 are one blast and a"
                " pump: in frame 2 she fires and the shotgun kicks back into her shoulder, the barrel jumping up a"
                " little and her shoulders and helmet rocking BACK toward the left, not up; frame 3 she rocks forward"
                " again; in frame 4 her front hand racks the pump grip back toward her (the grip slides back along the"
                " magazine tube); in frame 5 she pushes the pump grip forward again; frames 6 to 8 she settles back"
                " to exactly the rest hold of frame 1."),
    "launcher": ("Frame 1 is the steady rest hold, exactly the first reference image. Frames 2 to 8 are one heavy shot:"
                 " in frame 2 she fires and the launcher kicks hard back into her shoulder, the barrel jumping up a"
                 " little and her shoulders and helmet rocking BACK toward the left, not up; frame 3 she is still"
                 " rocked back; in frames 4 and 5 she breaks the launcher open at the hinge, the short fat barrel"
                 " tipping down a little in front of her while she keeps it low and close, and a small wisp of grey"
                 " smoke curls up out of the open breech, touching the gun; in frame 6 she snaps it shut; frames 7"
                 " and 8 she settles back to exactly the rest hold of frame 1."),
}
CROUCH2_STAY = (" She stays down in the crouch on every frame: the top of her helmet never rises above its height in"
                " frame 1, her back stays rounded and low, her head stays pulled down between her shoulders behind"
                " the gun, her knees and boots never move. The long tattered coral scarf streams straight back behind"
                " her, low. No muzzle flash and no fire at the muzzle: the game draws those.")


def crouch_redraw_jobs():
    read = READ.replace("an open, clear pose with the arms, legs and weapon kept apart from the body",
                        "a clear, compact pose with the weapon held clear in front of her face and front knee")
    out = []
    for w, rec in CROUCH2_RECOIL.items():
        tail = WHOLE_TAIL.replace("chunky proportions exactly as in the first reference image",
                                  "chunky proportions exactly as in the first and second reference images")
        if w == "launcher":
            tail = tail.replace("no bullets, no smoke, no text", "no bullets, no text; the only smoke is the small wisp"
                                " from the open breech described above")
        assert "first and second reference images" in tail
        p = (head() + CROUCH2_NOTE.format(gun=GUNS[w][1]) + f" {SIDE_R}. " + rec + CROUCH2_STAY + tail + read + CLEAN)
        out.append(job(f"crouch_{w}", p, [f"@{OUT}/crouch_ref_{w}.png", f"@{OUT}/anchor_whole_{w}.png", HERO_SHEET]))
    return out


def test_jobs():
    p = legs_prompts()["legs_run"]
    out = []
    for n in (12, 16):
        q = p.replace("draw a hand-drawn cel animation: 8 frames.", f"draw a hand-drawn cel animation: {n} frames.")
        half = n // 2
        q = q.replace("A full run cycle of 8 different poses: frames 1 to 4 the right leg leads (contact, down,"
                      " passing, up), frames 5 to 8 the left leg leads (contact, down, passing, up)",
                      f"A full run cycle of {n} different poses: frames 1 to {half} the right leg leads (contact,"
                      f" down, passing, up), frames {half + 1} to {n} the left leg leads (contact, down, passing, up)")
        assert q != p
        out.append(job(f"legs_run_f{n}", q, [HERO_SHEET, ANCHOR], frames=n, size={12: 672, 16: 576}[n]))
    return out


L3_OUT = "art-src/l3/hero"
L3_BUST = f"@{L3_OUT}/cockpit_ref_bust.png"
STANDIN_NOTE = (" The plain flat BRIGHT-BLUE block along the bottom of the first image is only a STAND-IN for the side of"
                " her open cockpit (the game draws the real plane over it). Keep that blue block EXACTLY as it is on"
                " every frame: one plain, flat, bright-blue shape, the same size, in the same place, its top edge"
                " perfectly straight and level on the same row; no outline, no shading, no texture, no rivets, nothing"
                " drawn on it or added to it.")
PILOT_LOOK = (" She is the pilot of a small propeller float-plane, sitting in its open cockpit behind that block: it hides"
              " everything of her below its top edge (her hands are low on the control stick, hidden behind it). She"
              " wears exactly what the first image shows: the same sand-tan helmet with the brass goggles strapped on"
              " its front (never over her eyes), the same face, dark-brown hair and short ponytail, the long tattered"
              " coral-red scarf, the mustard jacket, the same line weight and colours, at exactly the same size; only"
              " the pose changes. Nothing is added to her: no badges, wings, medals, rank marks or insignia, no"
              " leather flying helmet, no flying jacket. No carbine and no weapon, nothing in her hands, no flying cap,"
              " no headphones, no"
              " microphone, no windscreen, no gunsight, no cockpit rim, no seat, no propeller, no wings: nothing of the"
              " plane is drawn, only her and the blue block.")
NO_MARKS = (" Nothing is added to her: no badges, wings, medals, rank marks or insignia, no leather flying helmet, no"
            " flying jacket.")
assert NO_MARKS in PILOT_LOOK
COCKPIT_TAIL = (TAIL.replace("chunky squat proportions about three heads tall",
                             "chunky proportions exactly as in the first reference image (about four heads tall, helmet"
                             " included)")
                .replace("The whole figure fits inside the frame with a little margin, feet near the bottom. Only this one"
                         " character:",
                         "The framing is exactly that of the first reference image. Only this one character and the"
                         " blue block:"))
SEATED_NOTE = (" The FIRST reference image is frame 1 of this animation exactly as it must be drawn: her in the cockpit"
               " behind the blue block, in her flying pose. The second reference image is her whole sprite (her"
               " proportions and colours), the third her model sheet.")


def l3_jobs():
    t = COCKPIT_TAIL + READ + CLEAN
    assert "framing is exactly" in t and "about four heads tall" in t
    h = head() + SEATED_NOTE + STANDIN_NOTE + PILOT_LOOK + f" {SIDE_R}, flying fast to the right in daylight colours."
    idle = (head() + " The FIRST reference image is frame 1 of this animation exactly as it must be drawn: her, seen"
            " from the elbows up, at exactly this size and in this place in the frame (do not zoom in or out). The"
            " second reference image is her whole sprite (her proportions and colours), the third her model sheet."
            + STANDIN_NOTE + " The top edge of the blue block is at the height of her elbows: her head, shoulders, upper"
            " arms and elbows show above it, exactly as in the first image; do not draw her any bigger than in the"
            " first image." + PILOT_LOOK + f" {SIDE_R}, flying fast to"
            " the right in daylight colours. A looping idle: she keeps the pose of the first image, leaning just"
            " slightly forward into a strong headwind, chin forward, head held high, eyes narrowed against the wind but"
            " bright and determined. The long tattered coral scarf and her ponytail stream straight back to the LEFT,"
            " flapping and rippling hard in the wind, a different ripple on every frame. She bobs only very slightly"
            " with the plane: her head and shoulders dip by a few pixels and rise again (frames 1 to 4 one small dip,"
            " frames 5 to 8 a second one), so that frame 8 leads smoothly back into frame 1. She does not duck or bow:"
            " her head stays as high as in the first image, within a few pixels, on every frame." + t)
    idle_v2 = idle.replace("; do not draw her any bigger than in the first image.", ".").replace(NO_MARKS, "")
    idle_v1 = (head() + " The FIRST reference image shows her, seen from the elbows up, at exactly the size and in the place"
            " she must be drawn. The second reference image is her whole sprite (her proportions and colours), the"
            " third her model sheet." + STANDIN_NOTE + PILOT_LOOK + f" {SIDE_R}, flying fast to the right in"
            " daylight colours. A looping idle: she leans her shoulders forward into a strong headwind, chin forward, eyes"
            " narrowed against the wind but bright and determined. The long tattered coral scarf and her ponytail"
            " stream straight back to the LEFT, flapping and rippling in the wind, a different ripple on every frame;"
            " her head and shoulders bob gently down and up with the plane (frames 1 to 4 one bob, frames 5 to 8 a"
            " second one), so that frame 8 leads smoothly back into frame 1. Her body stays in the same place over the"
            " block on every frame." + t).replace(NO_MARKS, "")
    fire = (h + " A looping burst of fire from the plane's nose guns (they are not drawn): frame 1 she hunches forward"
            " low, her face pushed forward close behind an unseen gunsight just in front of her, one eye squeezed"
            " shut, the other squinting hard along the sight, teeth gritted; frames 2, 4 and 6 the guns hammer: her"
            " shoulders, head and helmet shake with a hard small jolt back and down; frames 3, 5 and 7 she pushes"
            " forward into the aim again; frame 8 is like frame 1. The scarf and ponytail stream back to the left."
            " Nothing in front of her face: no gun, no sight, no muzzle flash, no smoke, no bullets." + t)
    bomb = (h + " A quick look down that plays once: frame 1 exactly the first image; frames 2 and 3 she leans out over"
            " the near side of the cockpit, toward the viewer: her head and shoulders tip forward and down over the top"
            " edge of the blue block, one gloved hand gripping that top edge, her face turned down, looking down past"
            " the block at the bomb falling far below; frames 4 and 5 she holds that look, her eyes following it down;"
            " frames 6 to 8 she swings back up into the flying pose of frame 1. Her head always stays above the top"
            " edge of the blue block. No bomb is drawn." + t)
    hurt = (h + " A hit that plays once: frame 1 exactly the first image; frame 2 she is jolted hard backward in her"
            " seat, her shoulders and head thrown back to the left, eyes squeezed shut, mouth open in a yelp, one arm"
            " flung up across her face to shield it (the forearm in front of her face, elbow out), her hair, ponytail"
            " and scarf whipping FORWARD to the right; frames 3 and 4 she stays thrown back, rocking, the arm still up;"
            " frames 5 to 8 she lowers the arm and leans forward again into the flying pose of frame 1. Gentle and"
            " funny: no wound." + t)
    board_note = (" The FIRST reference image is frame 1 of this animation exactly as it must be drawn: her standing on"
                  " the plane's float beside the cockpit, at exactly this size. The second reference image is the last"
                  " frame exactly as it must be drawn: her sitting in the cockpit in her flying pose. The third is her"
                  " model sheet. The plain flat BRIGHT-BLUE shapes in the first two images are only a STAND-IN for the"
                  " plane (the game draws the real plane): the tall block is the side of the plane's body, its top edge"
                  " the rim of the open cockpit; the long thin block at the bottom is the float she stands on, with two"
                  " struts. Keep every blue shape EXACTLY as it is on every frame: plain, flat, bright blue, the same"
                  " size and place, straight edges, no outline, no shading, no texture, nothing drawn on them.")
    board = (head() + board_note + f" {SIDE_R}. She climbs into the cockpit, playing once. Frame 1 exactly the first"
             " image: she stands on the float in front of the plane's side, her carbine in one hand. Frame 2 she grabs"
             " the top edge of the tall block with her free hand and springs up. Frame 3 she swings one leg up and over"
             " the top edge, the boot going over into the cockpit. Frame 4 she sits astride the edge for an instant, one"
             " leg inside (hidden behind the block), one outside in front of it. Frame 5 she swings the other leg over"
             " and drops in: her body sinks behind the block. Frame 6 she lands in the seat, only her head, shoulders and"
             " upper arms above the block, the carbine stowed out of sight. Frame 7 she settles, her hands going down"
             " to the control stick (hidden). Frame 8 exactly the second image: her flying pose. In front of the blue"
             " block she is drawn whole; behind it nothing of her shows. No carbine is drawn after frame 5." + NO_MARKS
             + " She wears"
             " the same sand-tan helmet with the brass goggles on its front, the coral scarf, the mustard jacket, the"
             " olive trousers and brown boots as in the images; no flying cap, no headphones; nothing of the plane is"
             " drawn but the blue shapes." + WHOLE_TAIL.replace("The whole figure fits inside the frame with a little"
             " margin, feet near the bottom. Only this one character:", "The framing is exactly that of the first"
             " reference image. Only this one character and the blue shapes:") + READ + CLEAN)
    board2_note = (" The FIRST reference image is frame 1 of this animation exactly as it must be drawn: her standing on"
                   " the plane's float beside the cockpit, at exactly this size; do not draw her any bigger than in the"
                   " first image. The second reference image is the last frame exactly as it must be drawn: her sitting in"
                   " the cockpit in her flying pose, at the same size. The third is her model sheet. The plain flat"
                   " BRIGHT-BLUE shapes in the first two images are only a STAND-IN for the plane (the game draws the real"
                   " plane): the tall block is the side of the plane's body, its top edge the rim of the open cockpit,"
                   " level with her shoulders when she stands on the float; the long block at the bottom is the float she"
                   " stands on, with two thin struts. Keep every blue shape EXACTLY as it is on every frame: plain, flat,"
                   " bright blue, the same size and place, straight edges, no outline, no shading, no texture, nothing"
                   " drawn on them.")
    board2 = (head() + board2_note + f" {SIDE_R}. She climbs up into the cockpit, playing once. Frame 1 exactly the"
              " first image: she stands on the float in front of the plane's side, the carbine in her hands. Frame 2 she"
              " tosses the carbine up over the top edge into the cockpit and reaches up with both hands to grab the"
              " edge. Frame 3 she pulls herself up, one boot pushing against the side of the tall block, her chest"
              " rising above the edge. Frame 4 she swings one leg up and over the top edge into the cockpit. Frame 5 she"
              " sits astride the edge for an instant, one leg inside (hidden behind the block), the other outside in"
              " front of it. Frame 6 she swings the other leg over and drops in, her body sinking behind the block."
              " Frame 7 she lands in the seat, only her head, shoulders and upper arms above the edge, her hands going"
              " down to the control stick (hidden). Frame 8 exactly the second image: her flying pose. Her feet start"
              " on the float, never below it. In front of the blue block she is drawn whole; behind it nothing of her"
              " shows. No carbine is drawn after frame 2." + NO_MARKS + " She wears the same sand-tan helmet with the"
              " brass goggles on its front, the coral scarf, the mustard jacket, the olive trousers and brown boots as"
              " in the images; no flying cap, no headphones; nothing of the plane is drawn but the blue shapes."
              + WHOLE_TAIL.replace("The whole figure fits inside the frame with a little margin, feet near the bottom."
                                   " Only this one character:", "The framing is exactly that of the first reference"
                                   " image. Only this one character and the blue shapes:") + READ + CLEAN)
    leap_note = (" The FIRST reference image is frame 1 of this animation exactly as it must be drawn: her sitting in the"
                 " open cockpit of her plane behind the plain flat BRIGHT-BLUE block, which is only a STAND-IN for the"
                 " side of the cockpit (its top edge is the cockpit rim). The second reference image is the last frame"
                 " exactly as it must be drawn: her in the air off to the right in a jump, the carbine level in both"
                 " hands. The third is her model sheet. Keep the blue block EXACTLY as it is on every frame: plain, flat,"
                 " bright blue, the same size and place, its top edge straight and level, no outline, no shading, nothing"
                 " drawn on it.")
    leap = (head() + leap_note + f" {SIDE_R}. She bails out of the cockpit with a leap, playing once. Frame 1 exactly"
            " the first image. Frame 2 she grabs her carbine from beside her and pushes herself up out of the seat, her"
            " body rising behind the block. Frame 3 she plants one boot on the top edge of the block, rising out of the"
            " cockpit, the carbine in her hand. Frame 4 she crouches on the top edge of the block, both boots on it,"
            " ready to spring. Frame 5 she springs off it up and to the right, legs pushing off. Frame 6 she flies up"
            " and to the right, legs trailing. Frames 7 and 8 she is in the air at the upper right, knees tucked up,"
            " the carbine level in both hands, exactly the pose and place of the second image. Behind the blue block"
            " nothing of her shows; above it and in front of it she is drawn whole." + NO_MARKS + " She wears the same"
            " sand-tan helmet"
            " with the brass goggles on its front, the coral scarf, the mustard jacket, the olive trousers and brown"
            " boots; no parachute, no flying cap, no headphones; nothing of the plane is drawn but the blue block."
            + WHOLE_TAIL.replace("The whole figure fits inside the frame with a little margin, feet near the bottom."
                                 " Only this one character:", "The framing is exactly that of the first reference"
                                 " image. Only this one character and the blue block:") + READ + CLEAN)
    o = L3_OUT
    return [job("cockpit_idle_v1", idle_v1, [f"@{o}/cockpit_ref_bust_v1.png", ANCHOR_WHOLE, HERO_SHEET], out=o),
            job("cockpit_idle_v2", idle_v2, [f"@{o}/cockpit_ref_bust_v2.png", ANCHOR_WHOLE, HERO_SHEET], out=o),
            job("cockpit_idle", idle, [L3_BUST, ANCHOR_WHOLE, HERO_SHEET], out=o),
            job("cockpit_fire", fire, [f"@{o}/cockpit_ref_fire.png", ANCHOR_WHOLE, HERO_SHEET], out=o),
            job("cockpit_bomb", bomb, [f"@{o}/cockpit_ref_bomb.png", ANCHOR_WHOLE, HERO_SHEET], out=o),
            job("cockpit_hurt", hurt, [f"@{o}/cockpit_ref_hurt.png", ANCHOR_WHOLE, HERO_SHEET], out=o),
            job("cockpit_board_v1", board, [f"@{o}/board_ref_start_v1.png", f"@{o}/board_ref_end_v1.png", HERO_SHEET],
                out=o),
            job("cockpit_board", board2, [f"@{o}/board_ref_start.png", f"@{o}/board_ref_end.png", HERO_SHEET], out=o,
                w=832, h=1024),
            job("cockpit_leap", leap, [f"@{o}/leap_ref_start.png", f"@{o}/leap_ref_end.png", HERO_SHEET], out=o)]


def main():
    os.makedirs(os.path.join(ROOT, "tools", "specs"), exist_ok=True)
    if "--level" in sys.argv[1:]:
        lv = sys.argv[sys.argv.index("--level") + 1]
        if lv != "3":
            raise SystemExit(f"--level {lv}: the heroine has no level-{lv} jobs (level 3: the pilot)")
        os.makedirs(os.path.join(ROOT, L3_OUT), exist_ok=True)
        jobs = l3_jobs()
        with open(os.path.join(ROOT, "tools", "specs", "l3_hero_cockpit.json"), "w") as f:
            json.dump(jobs, f, indent=1)
        print(f"tools/specs/l3_hero_cockpit.json: {len(jobs)} jobs ({', '.join(j['name'] for j in jobs)})")
        return
    os.makedirs(os.path.join(ROOT, OUT), exist_ok=True)
    groups = {"hero2_refs": ref_jobs(), "hero2_legs": legs_jobs(), "hero2_torso": torso_jobs(),
              "hero2_full": full_jobs(), "hero2_tests": test_jobs(), "hero2_mount": mount_jobs(),
              "hero2_crouch": crouch_jobs()}
    for name, jobs in groups.items():
        with open(os.path.join(ROOT, "tools", "specs", f"{name}.json"), "w") as f:
            json.dump(jobs, f, indent=1)
        print(f"tools/specs/{name}.json: {len(jobs)} jobs ({', '.join(j['name'] for j in jobs)})")


if __name__ == "__main__":
    main()
