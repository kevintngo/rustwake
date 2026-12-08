#!/usr/bin/env python3
import json
import os
import sys

from PIL import Image, ImageSequence

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENDPOINT = "openai/gpt-image-2.6/sunburst/edit"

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
BOSS_TAIL = TAIL.replace("chunky squat proportions about three heads tall", "chunky, rounded, heavy proportions") \
                .replace("feet near the bottom", "the bottom of the tracks near the bottom") \
                .replace("Only this one character: no ground", "Only this one vehicle and its commander: no ground")
CLEAN = " No insignia, no emblems, no flags, no radios, no antennas, no headsets."

HERO_SHEET = "@concept/02-hero-sheet.png"
LINEUP = "@concept/03-enemy-lineup.png"
BOSS_SHEET = "@concept/04-boss-sheet.png"

HERO = ("SERGEANT JUNO REYES, the young woman soldier shown as figure 1 (the strict side view facing right, at the far"
        " left) of the reference model sheet: a sand-tan steel combat helmet with brass goggles strapped on its"
        " front, messy dark-brown hair with a short ponytail, a mustard-yellow field jacket with rolled-up sleeves,"
        " a long tattered coral-red scarf, a canvas webbing belt with ammunition pouches and a canteen, olive-green"
        " trousers with a knee patch, chunky brown lace-up boots, brown fingerless gloves, and her chunky M4-style"
        " carbine (worn gunmetal with a tan stock and grip) with a short fat grenade-launcher tube under the barrel")
SIDE_R = "Strict SIDE view (profile) facing RIGHT, exactly like figure 1 on the sheet"
GRIP = ("She holds the carbine with both hands, the stock tucked against her right shoulder, the barrel pointing"
        " straight forward to the right and perfectly level at chest height, the whole carbine clearly visible"
        " in front of her body")
GRIP_UP = ("She holds the carbine with both hands, the stock tucked against her shoulder, the barrel raised steeply"
           " about 55 degrees above level, pointing up and forward to the upper right, the whole carbine clearly"
           " visible in front of her body")

SOLDIER = ("dented oxide-red steel bucket helmet with ONE bone-white painted stripe down its middle, a matching"
           " oxide-red steel chest plate with one bone-white stripe, round brass goggles with glowing cyan-green"
           " lenses that hide his eyes over a dark masked face, charcoal-brown fatigues with rolled sleeves, dark"
           " leather webbing with pouches, brown gloves and heavy brown boots")
ENEMY = {
    "rifleman": f"the RIFLEMAN, figure 1 (far left) of the reference line-up sheet: a stocky enemy soldier with a {SOLDIER},"
                " carrying a chunky cartoon AK-style rifle with a wooden stock and a curved magazine",
    "rusher": "the RUSHER, figure 2 (second from the left) of the reference line-up sheet: a wiry enemy soldier with NO"
              " helmet, a red bandana tied over his messy brown hair, round brass goggles with glowing cyan-green"
              " lenses over a dark masked face, an oxide-red steel chest plate with one bone-white stripe, charcoal-"
              "brown fatigues, a leather belt with pouches, heavy brown boots, and a folding entrenching shovel (a"
              " short wooden handle with a pointed steel blade); he carries no gun",
    "shield": f"the SHIELD TROOPER, figure 3 (third from the left) of the reference line-up sheet: a big burly enemy soldier with a {SOLDIER},"
              " carrying a TALL rectangular steel riot shield (as tall as his chin, painted oxide red with one"
              " bone-white vertical stripe, a narrow view slit near the top, rivets around the edge) in his front"
              " hand and a small pistol in his other hand",
    "grenadier": f"the GRENADIER, figure 4 (fourth from the left) of the reference line-up sheet: a stocky enemy soldier with a {SOLDIER},"
                 " and a bandolier of round olive-green hand grenades across his chest plate",
    "para": f"the PARATROOPER, figure 5 (the one hanging under the parachute) of the reference line-up sheet: an enemy soldier with a {SOLDIER},"
            " hanging by harness straps under a small round patched parachute canopy with alternating oxide-red and"
            " cream panels and thin suspension lines, holding a compact cartoon submachine gun",
    "nest": f"the MACHINE-GUN NEST, figure 6 (second from the right) of the reference line-up sheet: an enemy gunner with a {SOLDIER},"
            " crouched behind a low curved wall of worn tan sandbags, gripping a heavy machine gun on a tripod that"
            " stands on the sandbags, with a long perforated barrel jacket and a brass ammunition belt",
    "captive": "the FRIENDLY CAPTIVE, figure 7 (far right) of the reference line-up sheet: a young friendly ranger with a"
               " kind open face and NO goggles over his eyes, messy brown hair, a sand-tan steel helmet, a mustard-yellow"
               " field jacket, a coral-red scarf, olive-grey trousers and brown boots",
}
BOSS = ("THE BREAKER, the comically oversized armoured bulldozer-tank from the reference model sheet, in strict side view"
        " facing LEFT exactly as on the sheet: weathered oxide-red riveted armour with two bold bone-white stripes on"
        " the turret and hull, a huge curved scarred steel dozer blade on hydraulic arms at the front (on the left),"
        " a rounded riveted turret with a short fat main cannon pointing left and a small machine gun below it, wide"
        " caterpillar tracks over five big road wheels, two short exhaust stacks at the back (on the right), a draped"
        " chain, a green jerry can, a rolled bedroll and a tow hook at the rear; and the pompous moustached commander"
        " (oxide-red helmet with a white stripe, round brass goggles with cyan-green lenses, charcoal-brown"
        " fatigues) standing waist-up in the open top hatch with its round lid open behind him")


ANCHOR = {"rifleman": ("rifleman_walk.gif", 0), "rusher": ("rusher_run.gif", 1), "shield": ("shield_walk.gif", 1),
          "grenadier": ("grenadier_walk.gif", 0), "para": ("para_descend.gif", 0), "nest": ("nest_fire.gif", 0),
          "boss": ("boss_drive.gif", 0)}
ANCHOR_CROP = {"para": (250, 300, 600, 810)}
ANCHOR_DIR = os.path.join("art-src", "chars", "anchors")
CREAM = (244, 228, 201)


def write_anchors(force=()):
    os.makedirs(os.path.join(ROOT, ANCHOR_DIR), exist_ok=True)
    for kind, (gif, i) in ANCHOR.items():
        out = os.path.join(ROOT, ANCHOR_DIR, f"{kind}.png")
        if os.path.exists(out) and kind not in force:
            continue
        fr = [f.convert("RGBA") for f in ImageSequence.Iterator(Image.open(os.path.join(ROOT, "art-src", "chars", gif)))][i]
        if kind in ANCHOR_CROP:
            fr = fr.crop(ANCHOR_CROP[kind])
        fig = fr.crop(fr.getbbox())
        k = 0.88 * 1024 / max(fig.size)
        fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
        sq = Image.new("RGBA", (1024, 1024), CREAM + (255,))
        sq.alpha_composite(fig, ((1024 - fig.width) // 2, (1024 - fig.height) // 2))
        sq.convert("RGB").save(out)


def anchor_ref(kind):
    return "@" + os.path.join(ANCHOR_DIR, f"{kind}.png")


def lock(kind):
    who = "tank and its commander" if kind == "boss" else "soldier"
    return (f" The SECOND reference image is an approved frame of this very {who} from the game: draw EXACTLY that"
            " sprite, with the same head and helmet size relative to the body, the same body proportions and build,"
            " the same limb thickness, the same boots, gloves and gear, the same line weight, level of detail and"
            " colours (the oxide-red paint exactly as in that image); only the pose changes.")


def head(who, what="draw a hand-drawn cel animation: 8 frames."):
    return f"Using {who}, {what} "


def job(name, prompt, ref, size=832, frames=8, fmt="gif", quality="medium", extra_refs=()):
    inp = {"prompt": prompt, "image_urls": [ref, *extra_refs], "image_size": {"width": size, "height": size},
           "background": "transparent", "output_format": fmt, "quality": quality}
    if frames > 1:
        inp.update({"frame_count": frames, "frame_duration_ms": 90})
    ext = "png" if frames == 1 else fmt
    return {"name": name, "endpoint": ENDPOINT, "out": f"art-src/chars/{name}.{ext}", "input": inp}


def hero_jobs():
    h = head(HERO)
    t = TAIL + READ + CLEAN
    run_legs = ("A full cycle of 8 different poses: frames 1 to 4 the right leg leads (contact, down, passing, up), frames"
                " 5 to 8 the left leg leads (contact, down, passing, up), with a clear gap between the legs and a bouncy"
                " up-and-down of the body")
    P = {
        "hero_idle": h + f"{SIDE_R}: a looping idle on the spot, standing with her feet planted apart. {GRIP}. She breathes:"
                     " over the 8 frames her chest and shoulders rise gently (frames 1 to 4) and fall (frames 5 to 8),"
                     " the helmet bobs very slightly, and the long tattered coral scarf tails flutter behind her in a"
                     " light sea breeze, rippling a little differently on every frame. Her feet do not move. A smooth loop.",
        "hero_run": h + f"{SIDE_R}: a bouncy cartoon run cycle on the spot (treadmill run, she stays centred in the frame and"
                    f" runs toward the right). {GRIP}; the carbine stays steady and aimed forward while her legs run."
                    f" The long coral scarf streams out horizontally behind her. {run_legs}. A smooth loop.",
        "hero_idle_up": h + f"{SIDE_R}: a looping idle on the spot, standing with her feet planted apart, aiming upward. {GRIP_UP}."
                        " She breathes: her chest and shoulders rise gently (frames 1 to 4) and fall (frames 5 to 8), and"
                        " the coral scarf tails flutter behind her. Her feet do not move. A smooth loop.",
        "hero_run_up": h + f"{SIDE_R}: a bouncy cartoon run cycle on the spot (treadmill run, she stays centred and runs toward"
                       f" the right) while aiming upward. {GRIP_UP}; the carbine stays steady at that angle while her legs"
                       f" run. The coral scarf streams out behind her. {run_legs}. A smooth loop.",
        "hero_crouch": h + f"{SIDE_R}: a HELD very low duck under incoming fire, looping on the spot. In ALL 8 frames she is"
                       " down on both knees, sitting back on her heels, her back hunched and bent forward and her head pulled"
                       " down low between her shoulders, so the top of her helmet is only a little higher than half of her"
                       " standing height and the whole figure is wider than it is tall. The carbine is held level with both"
                       " hands close under her chin, aimed straight forward to the right. She never stands up and never"
                       " rises between frames; the only changes are a gentle breathing motion of her shoulders, a tiny bob"
                       " of the helmet and the coral scarf tails fluttering behind her. A smooth loop.",
        "hero_jump": h + f"{SIDE_R}: a jump drawn IN PLACE (the game moves her, so her helmet stays at about the same height in"
                     " every frame and only her body and legs change shape), carbine held level and forward in both hands"
                     " throughout. Frame 1 take-off: knees bent, pushing off on her toes. Frames 2 and 3 rising: body"
                     " stretched upward, legs trailing straight below, scarf whipping down behind. Frames 4 and 5 apex:"
                     " knees tucked up high to her chest, a compact floating pose. Frames 6 and 7 falling: legs extending"
                     " down and reaching for the ground, scarf and ponytail flying upward. Frame 8 landing: knees bent"
                     " absorbing the impact, slightly squashed.",
        "hero_roll": h + f"{SIDE_R}: a fast forward dodge roll drawn ON THE SPOT (the game moves her), playing once. Frame 1 she"
                     " ducks low and dives forward to the right. Frames 2 to 6 she is curled into a tight ball tumbling head"
                     " over heels forward, the ball turning a quarter turn clockwise each frame (helmet at the right, at the"
                     " bottom, at the left, at the top), the carbine hugged to her chest and the coral scarf wrapping around"
                     " her. Frame 7 she comes out of the roll onto one knee. Frame 8 she is back up in a low crouch, carbine"
                     " level, ready to run. The bottom of the figure stays on the same ground line in every frame.",
        "hero_throw": h + f"{SIDE_R}, feet planted in the same spot throughout. An overhand grenade lob that plays once. Frame 1"
                      " ready stance: the carbine held in her left hand pointing down and forward, a small round olive"
                      " hand grenade in her raised right hand. Frames 2 and 3 the wind-up: she leans back, the throwing arm"
                      " cocked far back behind her helmet. Frame 4 the release: the throwing arm whips forward over her head"
                      " with a bold hand-drawn smear arc, hand open and EMPTY, the grenade already gone. Frames 5 to 8 the"
                      " follow-through and recovery: she leans forward, then settles back to a ready stance with both hands"
                      " on the carbine. No grenade is drawn after frame 3.",
        "hero_hurt": h + f"{SIDE_R}, feet roughly in the same spot. A comic hit flinch that plays once: frame 1 ready stance with"
                     " the carbine level; frame 2 she is jolted backward, eyes squeezed shut, mouth in a yelp, helmet knocked"
                     " askew, arms jerked up; frames 3 and 4 she staggers back on her heels; frames 5 to 8 she shakes it off"
                     " and recovers to the ready stance of frame 1. Gentle and funny, no wound.",
        "hero_death": h + f"{SIDE_R}. A slapstick knock-out that plays once and stays inside the frame: frame 1 she is jolted by a"
                      " hit, eyes squeezed shut; frame 2 she is knocked backward off her feet, arms and legs flung up, the"
                      " carbine flying loose; frames 3 and 4 she falls backward through the air; frame 5 she lands flat on"
                      " her back with a little bounce; frames 6 to 8 she lies flat on her back with her helmet tipped over"
                      " her eyes, dazed, with little cartoon stars and swirls circling above her head; the last frame holds"
                      " that pose. Gentle and funny: no blood, no wound.",
        "hero_victory": h + f"{SIDE_R}, turned slightly toward the viewer. A looping victory cheer on the spot: she bounces on her"
                        " toes and thrusts the carbine high above her head in one hand while the other fist pumps, with a"
                        " huge happy grin, the coral scarf fluttering. Two bounces in 8 frames: frames 1 to 4 down, up, top,"
                        " down; frames 5 to 8 the same again. A smooth loop.",
    }
    return [job(n, p + t, HERO_SHEET) for n, p in P.items()]


def enemy_jobs(prompts_only=False):
    t = TAIL + READ + CLEAN
    side = "Strict SIDE view (profile) facing RIGHT"
    walk = ("A full cycle of 8 different poses: frames 1 to 4 the right foot steps forward (contact, down, passing, up),"
            " frames 5 to 8 the left foot steps forward (contact, down, passing, up), with a clear gap between the legs")
    pops = "his helmet pops off his head and flies up out of the picture (it is not drawn again after frame 2)"
    flat = ("he lands flat on his back with his boots in the air, then lies there dazed with little cartoon stars and"
            " swirls circling above his head, goggles askew; the last frame holds that pose. Gentle and funny: no blood,"
            " no wound")

    def h(c):
        return head(ENEMY[c])

    P = {
        "rifleman_walk": h("rifleman") + f"{side}: a looping walk cycle on the spot (treadmill walk, he stays centred and walks"
                         " toward the right), a determined stomping cartoon march, the rifle held diagonally across his chest"
                         f" in both hands, muzzle pointing up and forward. {walk}. A smooth loop.",
        "rifleman_shoot": h("rifleman") + f"{side}, feet planted wide in the same spot throughout. He fires one shot, playing once:"
                          " frame 1 ready stance, the rifle held diagonally across his chest; frames 2 and 3 the wind-up: he"
                          " brings the rifle up to his shoulder and aims it perfectly level, straight forward to the right at"
                          " chest height, leaning into it, a visible tense pause; frame 4 he fires: the rifle kicks back"
                          " with strong recoil, his shoulders and helmet jolt back, the barrel tips up slightly; frames 5 to"
                          " 8 he settles and lowers the rifle back to the ready stance of frame 1. No muzzle flash.",
        "rifleman_death": h("rifleman") + f"{side}. A comic slapstick knock-out that plays once and stays inside the frame: frame 1"
                          f" he is hit and jolts upright; frame 2 {pops}, his rifle flies out of his hands; frames 3 and 4 he"
                          f" spins half around with arms flailing and topples backward; frames 5 to 8 {flat}.",
        "rusher_run": h("rusher") + f"{side}: a fast frantic sprint cycle on the spot (treadmill run, he stays centred and runs"
                      " toward the right), leaning forward, the shovel brandished high over his head in his right hand, his"
                      " other arm pumping, the bandana tails flapping. A full cycle of 8 different poses: frames 1 to 4 the"
                      " right leg leads (contact, down, passing, up), frames 5 to 8 the left leg leads, with a clear gap"
                      " between the legs. A smooth loop.",
        "rusher_attack": h("rusher") + f"{side}, feet planted in the same spot throughout. A shovel swing that plays once: frame 1"
                         " ready stance, shovel held up; frames 2 and 3 the anticipation: he rears back, the shovel raised"
                         " high behind his head with both hands; frame 4 the hit: he slams the shovel down and forward at"
                         " full extension in front of him, blade at knee height, with a bold hand-drawn smear arc; frame 5"
                         " the impact held with squash; frames 6 to 8 he recovers back to the ready stance of frame 1.",
        "rusher_death": h("rusher") + f"{side}. A comic slapstick knock-out that plays once and stays inside the frame: frame 1 he"
                        " is hit mid-stride and jolts; frame 2 the shovel flies out of his hand up out of the picture (not"
                        " drawn again); frames 3 and 4 he spins around with arms and legs flailing and topples backward;"
                        f" frames 5 to 8 {flat}.",
        "shield_walk": h("shield") + f"{side}: a looping walk cycle on the spot (treadmill walk, he stays centred and advances"
                       " toward the right), a slow heavy determined march, the tall steel shield held upright in front of"
                       " him on the right, covering him from his chin to his shins, his helmet and goggles peeking over the"
                       f" top, the pistol hand hidden behind it. {walk} below the shield. A smooth loop.",
        "shield_attack": h("shield") + f"{side}, feet planted in the same spot throughout. He fires his pistol over the shield,"
                         " playing once: frame 1 crouched behind the tall shield held upright in front; frames 2 and 3 he"
                         " lowers the shield to waist height and raises the small pistol over its top edge, aiming level"
                         " straight forward to the right; frame 4 he fires: the pistol kicks up with recoil, his arm jolts;"
                         " frame 5 he holds the aim; frames 6 to 8 he raises the shield back up to cover himself as in"
                         " frame 1. No muzzle flash.",
        "shield_death": h("shield") + f"{side}. A comic slapstick knock-out that plays once and stays inside the frame: frame 1 he"
                        f" is hit and jolts behind his shield; frame 2 the shield is knocked out of his hand and flies off out"
                        f" of the picture together with his helmet (neither is drawn again); frames 3 and 4 he wobbles,"
                        f" spins and topples backward like a falling tree; frames 5 to 8 {flat}.",
        "grenadier_walk": h("grenadier") + f"{side}: a looping walk cycle on the spot (treadmill walk, he stays centred and walks"
                          " toward the right), a stocky waddling cartoon march, arms swinging, one round grenade held in his"
                          f" right hand. {walk}. A smooth loop.",
        "grenadier_throw": h("grenadier") + f"{side}, feet planted in the same spot throughout. An overhand grenade lob, high and"
                           " forward, that plays once: frame 1 ready stance holding a round olive grenade; frames 2 and 3 the"
                           " wind-up: he leans far back, the grenade held up high behind his helmet; frame 4 the release: the"
                           " throwing arm whips up and forward over his head with a bold hand-drawn smear arc, the hand open"
                           " and EMPTY, the grenade already gone; frames 5 to 8 the follow-through, then he settles back to the"
                           " ready stance and takes a new grenade from the bandolier. He stays in profile facing right the"
                           " whole time (his body does not turn toward the viewer), and the bandolier of round olive grenades"
                           " stays strapped across his chest plate in exactly the same place on EVERY frame.",
        "grenadier_death": h("grenadier") + f"{side}. A comic slapstick knock-out that plays once and stays inside the frame:"
                           f" frame 1 he is hit and jolts; frame 2 {pops}; frames 3 and 4 he spins half around with arms"
                           f" flailing and topples backward; frames 5 to 8 {flat}.",
        "para_descend": h("para") + f"{side}, the whole parachute and the soldier hanging under it visible in every frame, with"
                        " the canopy at the top and his boots near the bottom of the frame. A looping descent on the spot: he"
                        " sways gently from side to side under the canopy like a slow pendulum, the canopy tilting with him,"
                        " his legs dangling and kicking, the submachine gun held level in both hands and aimed forward to the"
                        " right. The same size in every frame. A smooth loop.",
        "para_death": h("para") + f"{side}, the parachute and the soldier both visible. A comic slapstick exit that plays once and"
                      " stays inside the frame: frame 1 he hangs under the open canopy as in a normal descent; frame 2 he is"
                      " hit and jolts, the submachine gun flies out of his hands and his helmet pops off out of the picture;"
                      " frames 3 to 5 the canopy above him crumples and deflates into a limp flapping sheet while he hangs"
                      " limp and dizzy with little cartoon stars circling his head; frames 6 to 8 he drops, tangled in the"
                      " suspension lines, with the crumpled canopy trailing above him. Gentle and funny: no blood.",
        "nest_fire": h("nest") + f"{side}, the gunner, the sandbag wall and the tripod machine gun all visible, the gun pointing"
                     " straight forward to the right, level. A looping burst of fire: frame 1 he crouches behind the gun,"
                     " aiming, still; frames 2 to 8 he fires: the heavy machine gun judders and kicks back and forth with"
                     " recoil, his shoulders and helmet shake, the brass ammunition belt jumps. The sandbags stay still and"
                     " in the same place on every frame. No muzzle flash, no smoke, no bullets.",
        "captive_tied": h("captive") + f"{side}: a looping animation of him sitting on the ground with his legs stretched out in"
                        " front, his back straight as if against a post behind him, a thick rope wound around his chest and"
                        " arms. He wriggles hopefully in the ropes and calls out for help with a cheerful worried face,"
                        " bouncing slightly. A smooth loop of 8 different poses.",
        "captive_freed": h("captive") + f"{side}. He is freed, playing once: frame 1 he sits on the ground as the ropes fall loose"
                         " around him; frames 2 and 3 he springs up to his feet with a big grin, the cut ropes dropping"
                         " away; frames 4 to 6 he stands at attention and gives a smart salute; frames 7 and 8 he swings his"
                         " right arm forward in a friendly underhand toss, hand open (nothing in it).",
        "captive_run": h("captive") + f"{side}: a happy fast run cycle on the spot (treadmill run, he stays centred and runs"
                       " toward the right), arms pumping, scarf streaming behind him, a big relieved grin. A full cycle of 8"
                       " different poses: frames 1 to 4 the right leg leads (contact, down, passing, up), frames 5 to 8 the"
                       " left leg leads, with a clear gap between the legs. A smooth loop.",
    }
    if prompts_only:
        return P
    jobs = [job(n, p + t, LINEUP) for n, p in P.items()]
    wreck = (head(ENEMY["nest"], "draw a single hand-drawn cel drawing.") +
             f"{side}: the nest has been knocked out by an explosion: the sandbag wall slumped and burst open with sand"
             " spilling, the tripod knocked over, the machine gun lying tilted with its long barrel bent comically, and"
             " the gunner, without his helmet, sprawled dazed on his back over the sandbags with little cartoon stars"
             " circling his head. Rendered exactly like the reference model sheet: rich hand-drawn ink-and-gouache"
             " animation cel, confident brush-pen ink outlines of varying weight in deep indigo-brown (never pure"
             " black), opaque gouache colours with crisp shadow shapes and a thin warm coral rim light, chunky squat"
             " proportions about three heads tall. The whole thing fits inside the frame with a little margin, its"
             " bottom near the bottom of the frame. No ground, no cast shadow, no smoke, no fire, no other characters,"
             " no text. Transparent background." + READ.replace("arms, legs and weapon", "shapes") + CLEAN)
    jobs.append(job("nest_wreck", wreck, LINEUP, frames=1, fmt="png"))
    return jobs


def boss_jobs(prompts_only=False):
    h = head(BOSS)
    t = BOSS_TAIL + READ.replace("the arms, legs and weapon kept apart from the body", "the blade, cannon and"
                                 " commander clearly separated") + CLEAN + " No rockets, no missiles."
    same = " The tank stays in the same place and at the same size in every frame; the whole tank fits in the frame."
    P = {
        "boss_drive": h + "A looping drive cycle on the spot (the game moves it): the caterpillar tracks roll and the road"
                      " wheels turn a little each frame, the heavy hull bobs and rumbles slightly on its suspension, the"
                      " dozer blade held just above the ground, and the commander in the hatch shouts and jabs his finger"
                      " forward to the left, moustache bristling. No exhaust smoke." + same + " A smooth loop.",
        "boss_shove": h + "The SHOVE attack, playing once: frames 1 and 2 the engine revs, the whole tank squats back on its"
                      " rear wheels and shudders, the commander braces in the hatch; frame 3 the hydraulic arms slam the"
                      " dozer blade down to the ground; frames 4 to 6 the tank lunges forward to the left and pushes hard"
                      " behind the lowered blade, hull pitched forward, the commander yelling and pointing; frames 7 and 8"
                      " the hydraulic arms lift the dozer blade up HIGH, raised well above the tracks and tilted back,"
                      " exposing the front of the hull. No smoke, no dust, no scrap. The turret keeps its TWO parallel"
                      " bone-white stripes (not one) on every frame, exactly as on the sheet." + same,
        "boss_cannon": h + "The CANNON attack, playing once: frame 1 driving as normal; frames 2 and 3 the turret's short fat"
                       " main cannon elevates to point up and forward to the upper left at about 40 degrees while the"
                       " commander ducks down into the hatch, holding his helmet; frame 4 it fires: the cannon barrel"
                       " recoils hard and the whole tank rocks back on its tracks; frames 5 and 6 the tank rocks forward"
                       " and settles; frames 7 and 8 the cannon lowers back to level and the commander pops back up. No"
                       " muzzle flash, no smoke, no shell." + same,
        "boss_death": h + "The tank is defeated, a slapstick breakdown that plays once: frames 1 and 2 the whole tank shudders"
                      " and jolts, rivets and a couple of armour panels popping loose; frames 3 and 4 the cannon barrel"
                      " droops and bends, the dozer blade drops and digs into the ground, the hull sags on its"
                      " suspension, the armour scorched with sooty black patches; frames 5 and 6 the commander is popped"
                      " up out of the hatch, sooty-faced, his moustache frazzled; frames 7 and 8 he slumps sitting on the"
                      " rim of the hatch, dizzy, with little cartoon stars circling his head, over a sagging, sooty,"
                      " battered wreck of a tank. The last frame holds that pose. No fire, no smoke, no explosion. Gentle"
                      " and funny." + same,
    }
    if prompts_only:
        return P
    return [job(n, p + t, BOSS_SHEET, size=960) for n, p in P.items()]


SIDE = "Strict SIDE view (profile) facing RIGHT"
FIRST = " of the FIRST reference image (the line-up sheet)"
NO_STARS = " Draw NO stars, no swirls, no birds and nothing above his head (the game adds those)."
HOLD = {
    "rifleman": "the rifle held diagonally across his chest in both hands, muzzle pointing up and forward, exactly"
                " as in the second reference image",
    "rusher": "the shovel held up at shoulder height in his right hand, blade pointing up, his other fist clenched",
    "shield": "the tall steel shield held upright in front of him on the right, covering him from his chin to his"
              " shins, his helmet and goggles peeking over its top, the pistol hand hidden behind it, exactly as in"
              " the second reference image",
    "grenadier": "one round olive grenade held up in his right hand at the height of his helmet, exactly as in the"
                 " second reference image, the bandolier of grenades strapped across his chest plate",
}
KIT = {"rifleman": "rifle", "rusher": "shovel", "shield": "pistol", "grenadier": "grenade"}
HEADGEAR = {"rifleman": "helmet", "rusher": "bandana", "shield": "helmet", "grenadier": "helmet"}


def who(kind):
    return ENEMY[kind].replace(" of the reference line-up sheet", FIRST, 1)


def soldier_v2(kind):
    hold, kit = HOLD[kind], KIT[kind]
    hat = HEADGEAR[kind]
    over_eyes = ("his helmet rammed down over his eyes so the goggles are hidden under its brim (only his chin and"
                 " mouth show below it)" if hat == "helmet" else
                 "his red bandana knocked down over his eyes and his goggles knocked askew, his messy hair squashed"
                 " flat")
    drop = {"rifleman": "the rifle flies out of his hands and out of the picture (it is not drawn again)",
            "rusher": "the shovel flies out of his hand and out of the picture (it is not drawn again)",
            "grenadier": "the grenade drops out of his hand and out of the picture (it is not drawn again)",
            "shield": "the pistol flies out of his hand and out of the picture, and his tall shield falls flat on the"
                      " ground in front of him on the right"}[kind]
    beside = (" The shield lies flat on the ground in front of his legs, on its back, seen at a slight angle so its"
              " painted face and stripe show, in exactly the same place in frames 2 to 8." if kind == "shield" else "")
    h = f"Using {who(kind)}, draw a hand-drawn cel animation: 8 frames. "
    P = {
        f"{kind}_idle": h + f"{SIDE}: a looping idle on the spot, standing with his feet planted apart in the same spot"
                      f" throughout, {hold}. A living stand: over the 8 frames he breathes, his chest and shoulders"
                      " rising (frames 1 to 4) and falling (frames 5 to 8), his helmet or head bobbing a tiny amount,"
                      " his head turning a little as he glances ahead and back, his free fingers flexing. Only small"
                      " movements: his feet never move and the whole figure stays the same size. A smooth loop.",
        f"{kind}_hurt": h + f"{SIDE}, feet planted in the same spot throughout. A quick comic flinch that plays once:"
                      f" frame 1 the ready stance, {hold}; frame 2 he is jolted backward by a hit: shoulders hunched up,"
                      f" head snapped back, mouth open in a yelp, his {hat} knocked slightly askew; frame 3 he leans back"
                      " on his heels, wincing; frame 4 he starts to straighten up; frames 5 to 8 he shakes it off and"
                      f" settles back into the ready stance of frame 1. He keeps hold of his {kit}. Gentle and funny,"
                      " no wound.",
        f"{kind}_bonk": h + f"{SIDE}. A comic stomp knock-out: he has just been stomped on the top of the head from"
                      f" above. Frame 1: he is squashed down, knees buckling, {over_eyes}, and {drop}. Frame 2: he"
                      " drops straight down. Frame 3: he lands sitting down hard on his bottom on the ground, legs"
                      " stretched out in front of him to the right, arms limp at his sides. Frames 4 to 8: he sits in"
                      f" that same place in the same pose, {over_eyes.split(' (')[0]}, dazed, his upper body wobbling"
                      " slowly in a small circle from the waist (head swaying back, to one side, forward, to the other"
                      " side), a dizzy loop so that frame 8 leads straight back into frame 4. His bottom and legs stay"
                      f" in the same spot on the ground from frame 3 on.{beside}{NO_STARS} Gentle and funny, no wound.",
        f"{kind}_tumble": h + "He has been kicked and sent flying, drawn IN PLACE (the game moves him): curled up into a"
                        " tight round ball, knees pulled up to his chest, arms wrapped around his shins, chin tucked,"
                        f" his {hat} still on his head, tumbling head over heels. A seamless 8-frame loop of exactly one"
                        " full turn: the whole curled-up body rotates 45 degrees clockwise per frame (frame 1 head at"
                        " the top, frame 3 head at the right, frame 5 head at the bottom, frame 7 head at the left),"
                        " staying exactly the same size and centred on the same point in every frame, so that frame 8"
                        f" leads straight back into frame 1. His {kit} is gone (not drawn)"
                        f"{', and so is his shield' if kind == 'shield' else ''}. No motion lines, no dust,{NO_STARS[1:]}",
    }
    return P


def v2_prompts():
    P = {}
    for kind in ("rifleman", "rusher", "shield", "grenadier"):
        P.update(soldier_v2(kind))
    P["para_fall"] = (f"Using {who('para')}, draw a hand-drawn cel animation: 8 frames. {SIDE}. His parachute is GONE"
                      " (no canopy, no suspension lines above him; only two short torn harness straps flutter up from"
                      " his shoulders) and he falls, drawn IN PLACE (the game moves him): flailing in panic, arms"
                      " windmilling, legs bicycling, mouth open in a yell, his helmet still on. A looping 8-frame cycle,"
                      " the body staying upright, the same size and centred on the same point in every frame. His"
                      " submachine gun is gone (not drawn). No motion lines, no stars.")
    P["nest_idle"] = (f"Using {who('nest')}, draw a hand-drawn cel animation: 8 frames. {SIDE}, the gunner, the sandbag"
                      " wall and the tripod machine gun all visible exactly as in the second reference image, the gun"
                      " pointing straight forward to the right, level. A looping idle: the gunner crouches behind the"
                      " gun keeping watch over the sandbags: he breathes, his shoulders rising and falling, his head"
                      " turns a little as he scans the way ahead, one hand taps the gun's grip. The sandbags and the"
                      " gun stay exactly still and in the same place on every frame. No muzzle flash, no smoke, no"
                      " bullets. A smooth loop.")
    P["nest_dazed"] = (f"Using {who('nest')}, draw a hand-drawn cel animation: 8 frames. {SIDE}, the gunner, the"
                       " sandbag wall and the tripod machine gun all visible as in the second reference image. The"
                       " gunner has just been stomped on the head: he is slumped forward over the machine gun, his"
                       " helmet squashed down over his eyes so the goggles are hidden under its brim, his arms"
                       " dangling limp over the sandbags, the gun's barrel tipped down a little under his weight. A"
                       " looping 8 frames: he wobbles slowly and dizzily from side to side. The sandbags stay exactly"
                       f" still and in the same place on every frame.{NO_STARS} No smoke. A smooth loop.")
    hb = head(BOSS.replace("from the reference model sheet", "from the FIRST reference image (the model sheet)"))
    same = " The tank stays in the same place and at the same size in every frame; the whole tank fits in the frame."
    stripes = " The turret keeps its TWO parallel bone-white stripes (not one) on every frame, exactly as on the sheet."
    P["boss_mg"] = (hb + "The MACHINE-GUN attack, looping: the tank is stopped and stands still (the tracks do not"
                    " move), the dozer blade held just above the ground as in the second reference image. The small"
                    " machine gun under the main cannon (on the left) rattles: it judders back and forth with recoil"
                    " and swings a little up and down. The whole hull shudders a tiny amount. The commander stands up"
                    " high in the open hatch, waist up, shouting and pointing forward to the left with one arm. No"
                    " muzzle flash, no smoke, no bullets, no shell casings." + stripes + same + " A smooth loop.")
    P["boss_dazed"] = (hb + "DAZED, looping: the tank has stopped (the tracks do not move), the dozer blade held just"
                       " above the ground as in the second reference image. The commander has just been stomped on the"
                       " head: he is slumped half out of the open hatch, folded forward over the hatch rim with both"
                       " arms dangling down the front of the turret, his helmet knocked askew down over one eye, his"
                       " moustache drooping, dizzy, his head and shoulders wobbling slowly from side to side over the 8"
                       " frames. No stars, no swirls, nothing above his head (the game adds those). No smoke."
                       + stripes + same + " A smooth loop.")
    return P


def v2_jobs():
    out = []
    for n, p in v2_prompts().items():
        kind = n.split("_")[0]
        if kind == "boss":
            t = BOSS_TAIL + READ.replace("the arms, legs and weapon kept apart from the body", "the blade, cannon and"
                                         " commander clearly separated") + CLEAN + " No rockets, no missiles."
            out.append(job(n, p + lock(kind) + t, BOSS_SHEET, size=960, extra_refs=[anchor_ref(kind)]))
        else:
            out.append(job(n, p + lock(kind) + TAIL + READ + CLEAN, LINEUP, extra_refs=[anchor_ref(kind)]))
    return out


FIX = ["grenadier_throw", "shield_attack", "shield_death", "grenadier_death", "rifleman_death", "rifleman_shoot"]


def fix_jobs():
    P = enemy_jobs(prompts_only=True)
    out = []
    for n in FIX:
        kind = n.split("_")[0]
        p = P[n].replace(" of the reference line-up sheet", FIRST, 1)
        out.append(job(n, p + lock(kind) + TAIL + READ + CLEAN, LINEUP, extra_refs=[anchor_ref(kind)]))
    return out


REDO = ["rifleman_hurt", "grenadier_hurt", "grenadier_throw", "grenadier_death", "rifleman_death"]
PROPORTION = (" Keep the second reference image's proportions exactly in every frame where he stands: his helmet is"
              " exactly as wide and as tall as in that image compared to his body, and the whole figure from the top of"
              " the helmet down to the soles of the boots is exactly as tall as in that image. Do not enlarge the head"
              " or the helmet, do not shorten the legs or the body.")
FRAME1 = " Frame 1 is that reference sprite itself, in the same stance and at the same size."


def redo_jobs():
    v2 = {j["name"]: j for j in v2_jobs()}
    fx = {j["name"]: j for j in fix_jobs()}
    out = []
    for n in REDO:
        j = json.loads(json.dumps(v2.get(n) or fx[n]))
        j["input"]["prompt"] += PROPORTION + (FRAME1 if n.endswith("_death") else "")
        j["out"] = f"art-src/chars/redo/{n}.gif"
        out.append(j)
    return out


L2_DIR = os.path.join("art-src", "l2", "boss")
L2_SHEET = "@concept/16-vulture-sheet.png"
L2_KEYFRAME = "@concept/12-canyon-convoy-keyframe.png"
L2_PX = 110
GUNSHIP = ("a fat, short, comically chunky TWIN-ROTOR transport helicopter turned into a gunship, in strict side view"
           " facing LEFT: a stubby, rounded, boxy fuselage about two and a half times as long as it is tall, a blunt"
           " rounded nose at the front (on the left) with a small framed cockpit windscreen, a big rectangular OPEN"
           " SIDE DOOR in the middle of the fuselage facing the viewer with a dark shadowy interior, a heavy machine"
           " gun on a pintle post at the front corner of the door sill, two short stubby rotor pylons (a low one"
           " over the nose and a taller one at the rear, on the right), each topped by a rotor hub, a belly bomb bay"
           " under the middle closed by two clamshell doors, two long, straight tubular landing SKIDS on short struts"
           " under the belly with a clean straight lower edge, bolted-on armour plates and mismatched patch panels"
           " with rows of rivets, two stubby exhaust stacks on top behind the front pylon, a small hoist pulley on a"
           " short stubby arm above the rear corner of the door, dents, patches and rust streaks running down from"
           " the rivet lines. Paint: weathered OLIVE-DRAB metal, with several bolted-on armour plates in a muted"
           " steel blue-grey (about #5d6a7c), two bold bone-white stripes wrapped round the rear of the fuselage,"
           " rust-orange streaks and chips, brass rivet heads, dark gunmetal rotor hubs and blades")
COMMANDER_V1 = ("the convoy's AIR COMMANDER, a new character: a LEAN, lanky, sharp-featured officer with a long narrow"
                " face, a hooked nose, hollow cheeks, a thin sneering mouth and a neat pencil moustache, wearing a"
                " close-fitting tan leather flying cap buckled under the chin (smooth sides: no ear cups, no earphones,"
                " no headset), big round brass flying goggles with cyan-green lenses over his eyes, a VERY LONG"
                " cream-white silk scarf whipping out behind him, a long double-breasted greatcoat in muted steel"
                " blue-grey (about #5d6a7c) with plain brass buttons, wide lapels and a turned-up collar, a brown"
                " leather belt and brown leather gauntlet gloves")
COMMANDER = ("the convoy's AIR COMMANDER, a comic, blustering cartoon character of the same family as the tank"
             " commander in the style-bar reference: SHORT, STOUT and barrel-chested, with a big ROUND ruddy face,"
             " round cheeks, a small round BUTTON NOSE, bushy eyebrows and a huge bushy grey-white WALRUS MOUSTACHE"
             " drooping over his mouth; a plain brown leather flying cap that fits round his head (smooth sides, a"
             " short chin strap, no ear cups, no earphones, no headset, no peak, no badge); big round brass flying"
             " goggles pulled DOWN over his eyes, their clear turquoise-tinted lenses showing his eyes; a SHORT"
             " bone-white knitted scarf knotted at his throat, its two short ends fluttering; a puffy, quilted OLIVE"
             " padded flying jacket with a zip and a fleece collar, ONE broad bone-white stripe round its left upper"
             " sleeve; bare, chunky hands")
CMDR_CLEAN = (" He wears no long coat, no brass buttons, no belt, no cross-strap, no shoulder boards or epaulettes, no"
              " badges, no medals, no collar tabs, no peaked cap, no tall boots, no gloves, no riding crop. Never"
              " sinister: a funny, puffed-up little man.")
BOMB = ("a fat, blunt, FINLESS drop bomb shaped like a rounded pear or a short barrel: an olive-drab steel body rounded"
        " at both ends with no fins, no tail and no point, one bone-white band round its middle, a small iron lifting"
        " lug on top, a stubby brass fuse cap at the blunt nose and a few rust spots")
L2_STYLE = (" Rendered exactly like the tank boss model sheet reference: rich hand-drawn ink-and-gouache animation"
            " cel, confident brush-pen ink outlines of varying weight in deep indigo-brown (never pure black), opaque"
            " gouache colours with crisp shadow shapes and a thin warm coral rim light, chunky cartoon proportions,"
            " riveted, dented, patched and rust-streaked like that tank.")
L2_CLEAN = (" No text, no letters, no numbers, no labels, no arrows, no insignia, no emblems, no roundels, no flags,"
            " no radios, no antennas, no aerials, no masts, no headsets, no rockets, no missiles, no fins on the"
            " bombs, no birds and no animals of any kind.")


def l2_layout():
    from PIL import ImageDraw
    W, H, u = 2560, 1152, L2_PX
    im = Image.new("RGBA", (W, H), CREAM + (255,))
    d = ImageDraw.Draw(im)
    dash = (150, 140, 128, 255)

    def dashed_rect(x0, y0, x1, y1, step=18):
        for x in range(int(x0), int(x1), 2 * step):
            d.line([(x, y0), (min(x + step, x1), y0)], fill=dash, width=3)
            d.line([(x, y1), (min(x + step, x1), y1)], fill=dash, width=3)
        for y in range(int(y0), int(y1), 2 * step):
            d.line([(x0, y), (x0, min(y + step, y1))], fill=dash, width=3)
            d.line([(x1, y), (x1, min(y + step, y1))], fill=dash, width=3)

    def dashed_ellipse(cx, cy, rx, ry, n=48):
        import math
        for k in range(0, n, 2):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            d.line([(cx + rx * math.cos(a0), cy + ry * math.sin(a0)), (cx + rx * math.cos(a1), cy + ry * math.sin(a1))],
                   fill=dash, width=3)

    bx0, by0 = 260, 170
    dashed_rect(bx0, by0, bx0 + 8 * u, by0 + 3.2 * u)
    dashed_ellipse(bx0 + 0.2 * 8 * u, by0 + 20, 2.75 * u, 26)
    dashed_ellipse(bx0 + 0.85 * 8 * u, by0 + 2, 2.75 * u, 26)
    tx0, ty1 = 205, 1080
    d.rectangle((tx0, ty1 - 2.7 * u, tx0 + 9 * u, ty1), fill=(132, 132, 130, 255), outline=(90, 90, 92, 255), width=4)
    hj = json.load(open(os.path.join(ROOT, "src", "data", "atlas", "hero.json")))
    a = hj["anims"]["hero.idle"]
    x, y, w, h, ox, oy = a["frames"][0][:6]
    fr = Image.open(os.path.join(ROOT, "public", "assets", "atlas", f"{a['sheet']}.webp")).convert("RGBA").crop((x, y, x + w, y + h))
    k = u / a["ppm"]
    fr = fr.resize((round(w * k), round(h * k)), Image.LANCZOS)
    im.alpha_composite(fr, (round(480 - ox * k), round(ty1 - 2.7 * u - oy * k)))
    out = os.path.join(ROOT, L2_DIR, "layout", "sheet_layout.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.convert("RGB").save(out)
    return "@" + os.path.relpath(out, ROOT)


def l2_job(name, prompt, refs, w, h, frames=1, fmt="png", quality="medium", transparent=True, out=None):
    inp = {"prompt": prompt, "image_urls": list(refs), "image_size": {"width": w, "height": h},
           "output_format": fmt, "quality": quality}
    if transparent:
        inp["background"] = "transparent"
    if frames > 1:
        inp.update({"frame_count": frames, "frame_duration_ms": 90})
    ext = fmt if frames > 1 else "png"
    return {"name": name, "endpoint": ENDPOINT, "out": out or f"{L2_DIR}/{name}.{ext}", "input": inp}


def l2_sheet_jobs():
    lay = l2_layout()
    p = ("Using the references, paint a MODEL SHEET for an original hand-drawn 2D run-and-gun arcade game, on plain warm"
         " cream paper. The FIRST reference image is the LAYOUT GUIDE: keep its composition and its scale exactly."
         " Upper left, filling the dashed rectangle exactly (its fuselage, pylons and skids together 8 units long and"
         " 3.2 units tall), paint the level's BOSS: " + GUNSHIP + ". Each of its two rotors is shown SPINNING as a"
         " thin, flat, slightly translucent motion-blur disc seen almost edge-on with a few faint blade streaks,"
         " filling one dashed ellipse (5.5 units across, much wider than half the fuselage). In the open side door"
         " stands " + COMMANDER_V1 + ", seen from the hips up behind the door gun: the door sill hides his legs, his"
         " head and shoulders stand out clearly in the doorway, his scarf streams out of the door. Below the"
         " gunship, the plain grey box (a 9 unit long stand-in for a truck) and the small woman soldier standing"
         " on it stay EXACTLY as they are in the layout guide, same size and place: they show the scale (she is"
         " 1.5 units tall). On the RIGHT HALF of the sheet, large: the air commander alone, three times: (1) full"
         " figure standing, side view facing left, shouting and pointing steeply down to the lower left with his"
         " whole arm; (2) from the hips up behind his pintle-mounted heavy machine gun (a perforated cooling"
         " jacket, a box magazine, two spade grips), firing it down to the lower left, teeth bared; (3) from the"
         " hips up slumped forward over the gun, dazed, goggles askew. Along the bottom right, small detail"
         " studies at the gunship's scale: the bomb bay seen from the side with its two clamshell doors hanging"
         " open and a bomb inside; one bomb falling, " + BOMB + "; the same bomb lying on its side as a dud with a"
         " thin curl of grey smoke from its fuse; a thick hemp drop rope hanging straight down with a heavy knotted"
         " end and a small canvas sandbag weight. The SECOND reference image is the style bar (the tank boss of the"
         " same army: copy its finish, rivets, weathering and the bone-white stripes). The THIRD reference image is"
         " the canyon this gunship flies in (turquoise sky, white clouds, terracotta, cream and mauve rock): its"
         " olive-drab paint must stand out clearly against all of them." + L2_STYLE + " The dashed lines are guides"
         " only: do not draw them." + L2_CLEAN)
    v1 = l2_job("vulture_sheet", p, [lay, BOSS_SHEET, L2_KEYFRAME], 2560, 1152, quality="high", transparent=False,
                out=f"{L2_DIR}/_retired/16-vulture-sheet_v1_greatcoat.png")
    p2 = ("The FIRST reference image is a finished MODEL SHEET for an original hand-drawn 2D run-and-gun arcade game."
          " Redraw it EXACTLY: identical composition, scale and paper, the identical gunship upper left (fuselage,"
          " spinning rotor discs, plates, stripes, rust, its door gun), the identical grey box and small woman soldier"
          " standing on it, and the identical bomb bay, falling bomb, dud and rope studies along the bottom right,"
          " except that the rope's lower end is a plain knot tied round the sandbag's neck with no loop above it."
          " Change ONLY the man, everywhere he appears (in the gunship's open side door behind the door gun, and the"
          " three large studies on the right half): he becomes " + COMMANDER + ". Keep his places, sizes and poses:"
          " in the gunship's door, from the hips up behind the door gun, the sill hiding his legs, his head and"
          " shoulders clear in the doorway; on the right half, (1) the full figure standing, side view facing left,"
          " bellowing under his moustache and pointing steeply down to the lower left with his whole arm, in baggy"
          " olive trousers and short brown lace-up ankle boots; (2) from the hips up behind his pintle-mounted heavy"
          " machine gun (perforated cooling jacket, plain box magazine, two spade grips), firing it to the left,"
          " teeth bared under the moustache; (3) from the hips up slumped forward over the gun, dazed, goggles"
          " askew, tongue out. Nothing of the old long coat, its buttons, belt or long scarf remains anywhere. The"
          " machine gun's ammunition box is plain, with no marks. The SECOND reference image is his cartoon family"
          " (the tank commander: copy his round face, walrus moustache, chunky proportions and finish, but not his"
          " helmet)." + L2_STYLE + L2_CLEAN + CMDR_CLEAN)
    v2 = l2_job("vulture_sheet_cmdr2", p2, [f"@{L2_DIR}/_retired/16-vulture-sheet_v1_greatcoat.png", BOSS_SHEET],
                2560, 1152, quality="high", transparent=False, out="concept/16-vulture-sheet.png")
    return [v1, v2]


L2_CMDR_CROP = (1975, 30, 2490, 314)
L2_CMDR_BOX = (2162, 238, 2246, 300)
L2_SHEET_PLAIN_BOXES = ((626, 460, 671, 504), (2072, 574, 2136, 638), L2_CMDR_BOX)


def l2_anchor(force=False):
    out = os.path.join(ROOT, L2_DIR, "anchors", "cmdr.png")
    if force or not os.path.exists(out):
        import numpy as np
        from PIL import ImageFilter
        os.makedirs(os.path.dirname(out), exist_ok=True)
        sheet = Image.open(os.path.join(ROOT, L2_SHEET[1:])).convert("RGB")
        face = sheet.crop(L2_CMDR_BOX)
        for _ in range(3):
            face = face.filter(ImageFilter.MedianFilter(9))
        sheet.paste(face, L2_CMDR_BOX[:2])
        fig = sheet.crop(L2_CMDR_CROP)
        a = np.asarray(fig).astype(int)
        paper = np.abs(a - np.array([254, 226, 193])).sum(axis=2) < 28
        a[paper] = CREAM
        fig = Image.fromarray(a.astype(np.uint8))
        k = 0.88 * 1024 / max(fig.size)
        fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
        sq = Image.new("RGB", (1024, 1024), CREAM)
        sq.paste(fig, ((1024 - fig.width) // 2, (1024 - fig.height) // 2))
        sq.save(out)
    return "@" + os.path.relpath(out, ROOT)


L2_TAIL = (" Exactly the same character on every frame: same design, proportions, colours, gear and size, at the same"
           " scale across all frames, with the small details (the sleeve stripe, the scarf knot, the jacket's quilting,"
           " the goggles, the gun's rivets) in the same places on every frame." + L2_STYLE + " It must read instantly"
           " when shrunk to a small game sprite: a bold, continuous dark outline around the whole silhouette and big"
           " clean areas of the identifying colours. Only this one character and his gun: no door, no sill, no"
           " gunship, no ground, no cast shadow, no other people, no muzzle flash, no bullets, no shell casings, no"
           " smoke. The ammunition box is plain, with no marks on it. Transparent background." + L2_CLEAN +
           CMDR_CLEAN)
CMDR_FRAME = (" He is seen from the hips up, in strict side view facing LEFT, standing behind his heavy machine gun"
              " (perforated cooling jacket, plain box magazine, two spade grips), which sits on a short pintle post"
              " in front of his hips with its barrel pointing to the left. The picture ends at a straight horizontal"
              " line across his hips, just below the hem of his padded jacket, and at the bottom of the pintle post,"
              " in the same place on every frame (a door sill will hide everything below it): nothing below that"
              " line. He is short, round and stout and leans his big belly and chest forward over the gun so that his"
              " round head and shoulders stick out forward. The two short ends of his bone scarf flutter behind his"
              " neck in the rotor wind.")


def l2_piece_jobs():
    anc = l2_anchor()
    body = f"@{L2_DIR}/vulture_body.png"
    gun_head = ("Using the air commander from the FIRST reference image (an approved drawing of him behind his door gun,"
                " cut from the model sheet that is the SECOND reference image), draw a hand-drawn cel animation:"
                " 8 frames." + CMDR_FRAME + " ")
    no_stars = " Draw NO stars, no swirls, no birds and nothing above his head (the game adds those)."
    cm = {
        "cmdr_idle": "Looping: he leans out over the gun, bellowing, red-faced, his mouth wide open under the walrus"
                     " moustache, and jabs his near arm steeply down to the lower left, pointing at someone far below"
                     " him, his other hand on a spade grip; his round head bobs with each bellow, the moustache"
                     " bristles and the scarf ends flap in the rotor wind. A smooth loop.",
        "cmdr_fire": "Looping: he fires the gun in a long raking burst down to the lower left, both hands on the spade"
                     " grips, teeth bared under the moustache, eyes narrowed behind the goggles, cheeks wobbling, the"
                     " barrel aimed about 25 degrees below level on every frame; the gun kicks back hard on frames 2,"
                     " 4, 6 and 8 and his whole round body shudders with it. A smooth loop.",
        "cmdr_hurt": "Hit, playing once: frame 1 behind the gun as normal; frames 2 and 3 he jerks back flinching, eyes"
                     " squeezed shut, his flying cap and goggles knocked askew; frames 4 to 6 he recovers, puffs out his"
                     " cheeks and shakes his fist, blustering; frames 7 and 8 he is back in his normal stance behind"
                     " the gun.",
        "cmdr_dazed": "Dazed, looping: he is slumped forward over the gun, chest and arms draped on the gun, his head"
                      " lolling just above the receiver, goggles askew, tongue out, eyes rolling; he sways slowly from"
                      " side to side; the scarf hangs limp and only stirs a little. A smooth loop." + no_stars,
        "cmdr_bonk": "A slapstick cartoon BONK, playing once: frame 1 slumped over the gun as when dazed; frames 2 and"
                     " 3 his leather flying cap is squashed down over his goggles with a comic squash, his neck pulled"
                     " down into his fleece collar, his eyes wide with surprise; frames 4 to 6 he sags forward over the gun,"
                     " woozy; frames 7 and 8 he wobbles back up, dizzy, the cap dented. Gentle and funny. No other"
                     " person in the picture." + no_stars,
    }
    jobs = [l2_job(n, gun_head + p + L2_TAIL, [anc, L2_SHEET], 832, 832, frames=8, fmt="gif") for n, p in cm.items()]
    sprite_tail = (" Only this one vehicle: no ground, no cast shadow, no commander, no people, no smoke, no fire."
                   " Transparent background." + L2_STYLE + L2_CLEAN)
    jobs.insert(0, l2_job(
        "vulture_body",
        "Using the FIRST reference image (the model sheet), draw the gunship from its upper left ALONE as one clean game"
        " sprite, in strict side view facing LEFT: " + GUNSHIP + ". Exactly the same design, paint, plates, stripes,"
        " rivets and finish as on the sheet, filling the picture's width with a small margin, the bottom of the skid"
        " near the bottom of the picture. Changes from the sheet: (1) the open side doorway is EMPTY: no commander and"
        " no machine gun, only a short stubby pintle post standing on the front corner of the door sill, and inside"
        " the doorway a dark shadowy cabin interior with faint ribs; the doorway is wide and fairly LOW, its top"
        " edge at about the middle of the fuselage's height, with a broad riveted band of hull above it; (2) NO rotor"
        " blades and NO rotor heads: each pylon ends in a flat round mounting cap where a rotor head will be fitted;"
        " (3) no smoke from the exhaust stacks; (4) the short hoist arm above the rear corner of the doorway ends in a"
        " small pulley with nothing hanging from it; (5) a little shorter and fatter than on the sheet: from nose to"
        " tail it is about 2.4 times as long as it is tall from the bottom of the skid to the tops of the pylons;"
        " (6) the belly bomb bay's two clamshell doors are closed and clearly outlined; (7) the landing skid is a long"
        " straight tube with a perfectly straight, level lower edge." + sprite_tail,
        [L2_SHEET, BOSS_SHEET], 2048, 1024, quality="high"))
    jobs.insert(1, l2_job(
        "vulture_parts",
        "Using the FIRST reference image (the model sheet), draw SIX separate game sprites of parts of the gunship and"
        " its gear, spread out in two rows with wide empty gaps between them, every part whole and complete, all in"
        " strict side view at the same scale as the gunship on the sheet. Top row, left: (1) ONE ROTOR HEAD on its"
        " own, the chunky dark gunmetal hub that sits on top of a pylon, seen from the side, with the stubby roots of"
        " three blades, no blades. Top row, right, filling the rest of the row: (2) ONE single long ROTOR BLADE seen"
        " from the side, lying perfectly horizontal, a long narrow dark gunmetal blade with a bone-white band at its"
        " tip, worn and slightly drooping. Bottom row, left to right: (3) ONE BOMB lying horizontal with its fuse"
        " nose to the left, " + BOMB + ", about as big as a large barrel; (4) a short thin curl of soft grey smoke,"
        " as rising from a fuse; (5) a straight, perfectly vertical length of thick twisted hemp rope, as long as the"
        " row is tall; (6) the rope's lower end: the last bit of rope tied straight down to the neck of a small,"
        " heavy canvas sandbag with a plain wrapped lashing (no loop, no noose, no hook)." + L2_STYLE +
        " Transparent background, nothing else in the picture." + L2_CLEAN,
        [L2_SHEET, BOSS_SHEET], 2048, 1024, quality="high"))
    jobs.append(l2_job(
        "vulture_body_worn",
        "The FIRST reference image is a finished game sprite of a gunship. Redraw EXACTLY the same sprite, with an"
        " identical outline, size, position, proportions, panels and colours, as its BATTLE-DAMAGED version: sooty"
        " black scorch marks blooming round the doorway and the nose, three dented bullet holes with bright bare-metal"
        " rims, ONE of the bolted-on steel blue-grey armour plates torn away leaving the bare riveted frame and dark"
        " ribs showing underneath it, scratched and chipped paint, more rust, a cracked windscreen pane, soot"
        " streaking back from the exhaust stacks. The outline of the whole sprite does not change at all: nothing is"
        " added outside it and nothing is cut out of it. The doorway stays empty. No smoke, no fire, no sparks." +
        L2_STYLE + " Transparent background." + L2_CLEAN,
        [body, L2_SHEET], 2048, 1024, quality="high"))
    jobs.append(l2_job(
        "vulture_death",
        "Using the gunship from the FIRST reference image (the finished game sprite, here with its two rotors as"
        " blurred discs) and the model sheet (SECOND reference image), draw a hand-drawn cel animation: 8 frames,"
        " playing once: the gunship is shot down and SPINS DOWN out of control. The same gunship at the same size on"
        " every frame, in side view facing left, starting in the upper part of the picture. Frame 1: it lurches,"
        " fire bursts from the rear pylon and thick black smoke pours out; frame 2: the rear rotor fails, its blades"
        " slowing and visible, the tail swings down; frames 3 and 4: it tilts steeply nose-down and starts to turn"
        " and drop, an armour plate and the hoist arm fly off, more fire and black smoke; frames 5 and 6: it drops"
        " lower and lower, tumbling, both rotors almost stopped, scraps falling away; frame 7: only its upper half"
        " is still in the picture, sinking out of the bottom edge; frame 8: it has gone out of the bottom of the"
        " picture, only a column of black smoke and a few falling scraps remain. No explosion bursts, no sparks that"
        " read as fireworks, no people." + L2_STYLE + " Transparent background." + L2_CLEAN,
        [f"@{L2_DIR}/layout/body_rotors.png", L2_SHEET], 960, 960, frames=8, fmt="gif"))
    return jobs


def l2_main():
    os.makedirs(os.path.join(ROOT, "tools", "specs"), exist_ok=True)
    groups = {"l2_boss_sheet": l2_sheet_jobs(), "l2_boss_rider": l2_rider_jobs()}
    if os.path.exists(os.path.join(ROOT, L2_SHEET[1:])):
        groups["l2_boss_pieces"] = l2_piece_jobs()
    for name, jobs in groups.items():
        with open(os.path.join(ROOT, "tools", "specs", f"{name}.json"), "w") as f:
            json.dump(jobs, f, indent=1)
        print(f"tools/specs/{name}.json: {len(jobs)} jobs")


def l2_rider_jobs():
    p = (f"Using {who('rifleman')}, draw a hand-drawn cel animation: 4 frames. {SIDE}. He SLIDES DOWN a thick, twisted"
         " hemp ROPE that hangs perfectly straight and vertical through the whole picture, from the top edge to the"
         " bottom edge, in exactly the same place on every frame. Both gloved hands grip the rope one above the other"
         " just above his head, his arms bent, and he clamps the rope between the insides of his boots, knees bent,"
         " his body hanging just beside the rope so the rope runs through his hands and down between his boots. His"
         " rifle is slung across his back on its strap. A looping 4-frame slide: his hands slip and re-grip, his legs"
         " clamp and loosen, his body sways a little and the rope stays still; the figure stays at the same height in"
         " the picture on every frame (the game moves him down). No ground, no motion lines.")
    j = job("rifleman_rope", p + lock("rifleman") + TAIL.replace("feet near the bottom", "the rope running from"
            " the top edge to the bottom edge") + READ + CLEAN, LINEUP, frames=4, extra_refs=[anchor_ref("rifleman")])
    j["out"] = f"{L2_DIR}/rifleman_rope.gif"
    return [j]


L3_DIR = os.path.join("art-src", "l3", "boss")
L3_SHEET = "@concept/18-anvil-sheet.png"
L3_KEYFRAME = "@concept/13-storm-harbour-keyframe.png"
L2_SHEET_REF = "@concept/16-vulture-sheet.png"
TURRET = ("a squat, heavy, armoured TWIN-GUN WARSHIP TURRET in strict side view with its guns pointing LEFT: a low,"
          " wide, boxy gunhouse with a steeply sloped armoured front face (on the left), a flat roof and a squared rear,"
          " built of thick riveted armour plates with heavy rows of rivets and bolted seams, sitting on a round"
          " drum-shaped BARBETTE (a short, wide steel cylinder seen from the side, a little narrower than the"
          " gunhouse) that stands on the deck; two long, straight, heavy gun barrels side by side, pointing left out"
          " of a big round armoured MANTLET on the front face (the far barrel shows a little higher than the near"
          " one), plain smooth barrels of even thickness with straight clean top edges; one armoured RANGEFINDER EAR"
          " near the rear of the gunhouse's side (a short stubby armoured tube sticking out sideways, seen end-on as"
          " a round armoured hood with a dark lens slot); a steel LADDER of rungs up the rear corner; a small round"
          " ARMOURED CUPOLA on the roof (a short riveted drum, about a sixth of the gunhouse's length across) with a"
          " heavy round hatch lid; a caged electric SEARCHLIGHT (a round drum lamp with a wire guard over its glass) on"
          " a short fork mount on the roof just in front of the cupola. Paint: battleship-grey steel (about #646a72)"
          " gone to rust, with rust-brown streaks bleeding down from every rivet row and seam, rusty patches and"
          " chipped edges, two bold bone-white stripes wrapped round the rear of the gunhouse (exactly like the tank's),"
          " dark gunmetal barrels. Lit at NIGHT in the RAIN: the steel is wet and rain-slick, every top edge, rivet row"
          " and the top of each barrel catches a bright warm floodlight glint, glossy wet highlights and runs of rain"
          " on the plates, cool blue-teal storm light on the sides, deep blue-grey shadows underneath")
CAPTAIN = ("the gun's SKIPPER, a new character: a made-up gruff old TRAWLER SKIPPER who has ended up commanding a gun:"
           " BROAD, barrel-chested and heavy-set, with a big bushy grey-and-ginger BEARD, a bulbous red nose, fierce"
           " bushy eyebrows and small fierce eyes, wearing a snug knitted WATCH CAP (a plain ribbed wool beanie with"
           " a folded-up cuff, in faded rust-orange, no badge, no bobble), a thick cable-knit ROLL-NECK jumper in"
           " bone-white cream rolled up under his beard, a heavy, shiny, rain-wet OILSKIN fishing coat in weathered"
           " olive drab, hanging open, with a few plain wooden toggles, bare weathered hands, and heavy"
           " brass-and-black BINOCULARS on a leather strap round his neck. Plain working clothes, no uniform: no"
           " peaked cap, no badges, no rows of buttons, no epaulettes, no medals, no braid. He is rain-wet: glossy"
           " highlights on the oilskin and the binoculars, a warm floodlight rim light")
SHELL = ("a fat, blunt, FINLESS naval SHELL: a short thick steel cylinder with a rounded, blunt dome-shaped nose (not"
         " pointed), a flat base, a copper driving band round it near the base, dull gunmetal grey with one bone-white"
         " band round its middle and a few rust spots; no fins, no tail, no flame")
L3_STYLE = (" Rendered exactly like the tank boss model sheet reference: rich hand-drawn ink-and-gouache animation cel,"
            " confident brush-pen ink outlines of varying weight in deep indigo-brown (never pure black), opaque gouache"
            " colours with crisp shadow shapes and a warm rim light, chunky cartoon proportions, riveted, dented,"
            " patched and rust-streaked like that tank.")
L3_CLEAN = (" No text, no letters, no numbers, no labels, no arrows, no insignia, no emblems, no roundels, no flags, no"
            " crosses, no stars, no eagles, no skulls, no kill marks, no markings of any kind except the bone-white"
            " stripes, no peaked caps, no officer's uniform, no epaulettes, no medals, no aerials, no antennas, no"
            " masts, no radar dishes, no radios, no telephones, no lanterns, no rockets, no missiles, no flares, no"
            " fins on the shells, no lightning-bolt symbols, no birds and no animals of any kind.")
L3_PX = 100
L3_PX2 = 58
L3_PIVOT = 1.45


def l3_layout():
    import math
    from PIL import ImageDraw
    W, H = 2560, 1440
    im = Image.new("RGBA", (W, H), CREAM + (255,))
    d = ImageDraw.Draw(im)
    dash = (150, 140, 128, 255)
    hj = json.load(open(os.path.join(ROOT, "src", "data", "atlas", "hero.json")))
    a = hj["anims"]["hero.idle"]
    x, y, w, h, ox, oy = a["frames"][0][:6]
    hero = Image.open(os.path.join(ROOT, "public", "assets", "atlas", f"{a['sheet']}.webp")).convert("RGBA").crop(
        (x, y, x + w, y + h))

    def dline(p0, p1, step=16):
        n = max(1, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / step))
        for k in range(0, n, 2):
            t0, t1 = k / n, min(1, (k + 1) / n)
            d.line([(p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0),
                    (p0[0] + (p1[0] - p0[0]) * t1, p0[1] + (p1[1] - p0[1]) * t1)], fill=dash, width=3)

    def drect(x0, y0, x1, y1):
        for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            dline(p, q)

    def put_hero(u, fx, fy):
        k = u / a["ppm"]
        fr = hero.resize((round(w * k), round(h * k)), Image.LANCZOS)
        im.alpha_composite(fr, (round(fx - ox * k), round(fy - oy * k)))

    def view(u, x0, deck, ang, deck_x0, deck_x1):
        d.rectangle((deck_x0, deck, deck_x1, deck + 0.4 * u), fill=(132, 132, 130, 255), outline=(90, 90, 92, 255),
                    width=3)
        drect(x0, deck - 3.2 * u, x0 + 7 * u, deck)
        drect(x0 + 3.7 * u, deck - 3.2 * u, x0 + 4.9 * u, deck - 2.65 * u)
        px, py = x0 + 0.25 * u, deck - L3_PIVOT * u
        r = math.radians(ang)
        tip = (px - 4.2 * u * math.cos(r), py - 4.2 * u * math.sin(r))
        dline((px, py), tip)
        d.ellipse((px - 6, py - 6, px + 6, py + 6), outline=dash, width=3)
        return (px, py), tip

    deck1 = 600
    view(L3_PX, 690, deck1, 0, 40, 1440)
    put_hero(L3_PX, 170, deck1)
    deck2 = 1360
    view(L3_PX2, 290, deck2, 35, 40, 720)
    put_hero(L3_PX2, 110, deck2)
    (px, py), tip = view(L3_PX2, 1000, deck2, -16, 760, 1440)
    t = 0.5
    hx, hy = px + (tip[0] - px) * t, py + (tip[1] - py) * t - 0.22 * L3_PX2
    put_hero(L3_PX2, hx, hy)
    out = os.path.join(ROOT, L3_DIR, "layout", "sheet_layout.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.convert("RGB").save(out)
    return "@" + os.path.relpath(out, ROOT)


def l3_job(name, prompt, refs, w, h, frames=1, fmt="png", quality="medium", transparent=True, out=None):
    j = l2_job(name, prompt, refs, w, h, frames, fmt, quality, transparent, out)
    if out is None:
        j["out"] = f"{L3_DIR}/{name}.{fmt if frames > 1 else 'png'}"
    return j


def l3_sheet_jobs():
    lay = l3_layout()
    p = ("Using the references, paint a MODEL SHEET for an original hand-drawn 2D run-and-gun arcade game, on plain warm"
         " cream paper. The FIRST reference image is the LAYOUT GUIDE: keep its composition and its scale exactly."
         " Upper left, filling the large dashed rectangle exactly (gunhouse, barbette and cupola together 7 units long"
         " and 3.2 units tall, standing on the grey deck strip), paint the level's BOSS: " + TURRET + ". Its two"
         " barrels lie along the dashed line, LEVEL, hinged at the small dashed circle on the mantlet and reaching to"
         " the end of the line (4.2 units). The cupola fills the small dashed box on the roof; its hatch lid is swung"
         " OPEN, standing up behind, and in it stands " + CAPTAIN + ", seen from the waist up: the cupola's rim hides"
         " him below the waist, his head and broad shoulders stand out high above the rim, he holds his binoculars"
         " to his eyes. Below, the SAME turret twice, smaller, each on its grey deck strip and filling its dashed"
         " rectangle: on the left with both barrels RAISED steeply along the dashed line (35 degrees up), hatch"
         " closed; on the right with both barrels DROOPED along the dashed line (16 degrees down, the muzzles"
         " resting near the deck), limp and scorched, the turret dazed, wisps of smoke, hatch open and the captain"
         " slumped over the rim of the cupola. The small woman soldier stays EXACTLY as she is in the layout guide,"
         " same size and place each time (beside the turret on the deck, and halfway up the drooped upper barrel):"
         " she shows the scale (1.5 units tall). On the RIGHT HALF of the sheet, large: the captain alone, three"
         " times, each from the waist up, standing in the open cupola (a short riveted armoured drum whose rim hides"
         " him below the waist, its round hatch lid standing open behind him): (1) bellowing with his mouth wide"
         " open, binoculars raised in one fist, the other fist shaking; (2) hauling the searchlight round by its two"
         " rear handles with both hands, leaning into it, the lamp on its fork mount just in front of him on the"
         " cupola's front edge; (3) dazed, slumped forward on the cupola's rim, arms dangling, cap askew, eyes"
         " rolling. Along the bottom right, small detail studies at the turret's scale: one shell falling NOSE-DOWN,"
         " " + SHELL + "; the same shell lying on its side on a strip of deck as a dud, a thin curl of grey smoke from"
         " its fuse; the searchlight alone on its fork mount, side view facing left. The SECOND reference image is the"
         " style bar (the tank boss of the same army: copy its finish, rivets, weathering and the bone-white stripes)."
         " The THIRD reference image is the harbour this turret fights in, at night in a thunderstorm (deep teal and"
         " navy, rain, warm floodlight pools): the turret is painted lit as it would be there, and it must stand out"
         " clearly against that dark scene." + L3_STYLE + " The dashed lines are guides only: do not draw them." +
         L3_CLEAN)
    v1 = l3_job("anvil_sheet_v1", p, [lay, BOSS_SHEET, L3_KEYFRAME], 2560, 1440, quality="high", transparent=False,
                out=f"{L3_DIR}/rejected/anvil_sheet_v1_officer.png")
    p2 = ("The FIRST reference image is a finished MODEL SHEET for an original hand-drawn 2D run-and-gun arcade game."
          " Redraw it EXACTLY: identical composition, scale and paper, identical turrets (the large one upper left, the"
          " raised and the drooped ones below), identical barrels, searchlights, hatch lids, ladder, stripes, rust and"
          " wet lighting, the identical small woman soldier in her three places, and the identical shell, dud and"
          " searchlight studies along the bottom right. Change ONLY the man in the cupola, everywhere he appears (in"
          " the large turret, slumped in the drooped turret, and the three large studies on the right): he becomes " +
          CAPTAIN + ". Keep his size, place and poses: in the large turret he stands in the cupola from the waist up"
          " with the binoculars to his eyes; on the right, each from the waist up in the open cupola, (1) bellowing,"
          " binoculars raised in one fist, the other fist shaking, (2) hauling the searchlight round by its rear"
          " handle with both hands, leaning into it, (3) dazed, slumped forward on the cupola's rim, arms dangling,"
          " watch cap askew, tongue out, eyes rolling; in the drooped turret he is slumped over the rim. The SECOND"
          " reference image is the style bar." + L3_STYLE + L3_CLEAN)
    return [v1, l3_job("anvil_sheet", p2, [f"@{L3_DIR}/rejected/anvil_sheet_v1_officer.png", BOSS_SHEET], 2560, 1440,
                       quality="high", transparent=False, out="concept/18-anvil-sheet.png")]


L3_CAPT_CROP = (1690, 0, 2340, 326)
L3_LID_X = 2238


def l3_anchor(force=False):
    out = os.path.join(ROOT, L3_DIR, "anchors", "captain.png")
    if force or not os.path.exists(out):
        import numpy as np
        from scipy import ndimage
        os.makedirs(os.path.dirname(out), exist_ok=True)
        x0, y0, x1, y1 = L3_CAPT_CROP
        a = np.asarray(Image.open(os.path.join(ROOT, L3_SHEET[1:])).convert("RGB").crop(L3_CAPT_CROP)).astype(int)
        cream = np.array(CREAM)
        a[np.abs(a - np.array([253, 222, 190])).sum(2) < 40] = cream
        L = a.sum(2) / 3
        r_, g_, b_ = a[..., 0], a[..., 1], a[..., 2]
        coat = (g_ - b_ > 12) & (r_ - g_ < 35) & (L < 170)
        keep = coat | ((L < 70) & ndimage.binary_dilation(coat, iterations=2))
        right = np.arange(a.shape[1])[None, :] >= L3_LID_X - x0
        lab_, n_ = ndimage.label(keep & right)
        for i in range(1, n_ + 1):
            if (coat & (lab_ == i)).sum() < 0.3 * (lab_ == i).sum():
                keep[lab_ == i] = False
        keep = ndimage.binary_closing(keep, np.ones((5, 5)))
        a[(np.arange(a.shape[1])[None, :] >= L3_LID_X - x0) & ~keep] = cream
        fg = np.abs(a - cream).sum(2) > 30
        lab, n = ndimage.label(fg)
        big = 1 + int(np.argmax(ndimage.sum(fg, lab, range(1, n + 1))))
        for i, (sy, sx) in enumerate(ndimage.find_objects(lab)):
            if i + 1 != big and sx.start >= L3_LID_X - x0 - 8:
                a[lab == i + 1] = cream
        fig = Image.fromarray(a.astype(np.uint8))
        k = 0.88 * 1024 / max(fig.size)
        fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
        sq = Image.new("RGB", (1024, 1024), CREAM)
        sq.paste(fig, ((1024 - fig.width) // 2, (1024 - fig.height) // 2))
        sq.save(out)
    return "@" + os.path.relpath(out, ROOT)


L3_NIGHT = (" Lit at NIGHT in the RAIN: the steel is wet and rain-slick, every top edge and rivet row catches a bright"
            " warm floodlight glint, glossy wet highlights and runs of rain on the plates, cool blue-teal storm light"
            " on the sides, deep blue-grey shadows underneath.")
TURRET_BODY = ("a squat, heavy, armoured WARSHIP TURRET in strict side view with its front to the LEFT: a low, wide, boxy"
               " gunhouse with a steeply sloped armoured front face (on the left), a flat roof and a squared rear, built"
               " of thick riveted armour plates with heavy rows of rivets and bolted seams, sitting on a round"
               " drum-shaped BARBETTE (a short, wide steel cylinder seen from the side, a little narrower than the"
               " gunhouse); one armoured RANGEFINDER EAR on the gunhouse's side (a round armoured hood with a dark lens"
               " slot, as on the sheet); a steel LADDER of rungs up the rear corner; a small round ARMOURED CUPOLA on the"
               " roof. Paint: battleship-grey steel (about #646a72) gone to rust, with rust-brown streaks bleeding down"
               " from every rivet row and seam, rusty patches and chipped edges, two bold bone-white stripes wrapped"
               " round the rear of the gunhouse (exactly like the tank's).")
L3_TAIL = (" Exactly the same character on every frame: same design, proportions, colours, gear and size, at the same"
           " scale across all frames, with the small details (the cap's cuff, the jumper's cable knit, the toggles, the"
           " binoculars) in the same places"
           " on every frame." + L3_STYLE + " It must read instantly when shrunk to a small game sprite: a bold,"
           " continuous dark outline around the whole silhouette and big clean areas of the identifying colours"
           " (the rust-orange watch cap, the grey-and-ginger beard, the cream roll-neck, the olive oilskin, the brass"
           " binoculars). Only this one"
           " character: no cupola, no hatch lid, no turret, no searchlight, no ground, no cast shadow, no other"
           " people, no falling raindrops, no splashes, no smoke. Transparent background." + L3_CLEAN)
CAPT_FRAME = (" He is seen from the waist up, turned three-quarters to the LEFT exactly as in the first reference image,"
              " standing in an armoured cupola that is NOT drawn: the picture ends at a straight horizontal line across"
              " his waist, just below the second toggle of his oilskin, in the same place on every frame (the cupola's"
              " rim will hide everything below it): nothing below that line. He is broad and bulky: his head, watch cap and"
              " broad shoulders tower high over that line. He has ONE pair of binoculars only, on its leather strap round his"
              " neck (in his hand when he raises them, hanging on his chest otherwise).")


def l3_piece_jobs():
    anc = l3_anchor()
    body = f"@{L3_DIR}/anvil_body.png"
    head_ = ("Using the ship's captain from the FIRST reference image (an approved drawing of him, cut from the model"
             " sheet that is the SECOND reference image), draw a hand-drawn cel animation: 8 frames." + CAPT_FRAME + " ")
    no_stars = " Draw NO stars, no swirls, no birds and nothing above his head (the game adds those)."
    cm = {
        "capt_idle": "Looping: he bellows orders, mouth wide open in his beard, glaring down to the lower left: on frames"
                     " 1 to 4 he holds his binoculars up to his eyes in one fist and scans, on frames 5 to 8 he lowers"
                     " them to his chest and bellows, shaking his other fist; his beard and oilskin shake with each"
                     " bellow. A smooth loop.",
        "capt_light": "Looping: he hauls a heavy searchlight round. Both big fists grip a short, plain, horizontal"
                      " steel handlebar held out in front of his chest to the LEFT (only that bar is drawn: the"
                      " searchlight it belongs to is just off the left edge of the picture), and he heaves on it,"
                      " leaning his whole weight back and then forward, teeth gritted, eyes narrowed, searching the sea;"
                      " his binoculars swing on their strap. The bar stays at the same height on every frame. A smooth"
                      " loop.",
        "capt_hurt": "Hit, playing once: frame 1 standing as normal, binoculars on their strap; frames 2 and 3 he jerks"
                     " back flinching, eyes squeezed shut, his watch cap knocked askew; frames 4 to 6 he recovers, shakes his"
                     " fist and roars; frames 7 and 8 he is back in his normal stance.",
        "capt_dazed": "Dazed, looping: he is slumped forward, his forearms lying flat along the straight waist line as"
                      " if resting on the rim of his cupola, his chin sagging onto his forearms, his head lolling, watch cap"
                      " askew over one eye, tongue out, eyes rolling; he sways slowly from side to side. A smooth loop." +
                      no_stars,
        "capt_bonk": "A slapstick cartoon BONK, playing once: frame 1 slumped forward with his forearms on the waist line,"
                     " as when dazed; frames 2 and 3 his knitted watch cap is squashed flat down over his eyes with a comic"
                     " squash, his neck pulled down into his roll-neck, his eyes wide with surprise; frames 4 to"
                     " 6 he sags lower, woozy; frames 7 and 8 he wobbles back up, dizzy, the cap pushed up crooked. Gentle and"
                     " funny. No other person in the picture." + no_stars,
    }
    jobs = [l3_job(n, head_ + p + L3_TAIL, [anc, L3_SHEET], 832, 832, frames=8, fmt="gif") for n, p in cm.items()]
    jobs.insert(0, l3_job(
        "anvil_body",
        "Using the FIRST reference image (the model sheet), draw the turret from its upper left ALONE as one clean game"
        " sprite: " + TURRET_BODY + " Exactly the same design, plates, stripes, rivets, ladder, rangefinder ear and"
        " finish as on the sheet, filling the picture's width with a small margin. Changes from the sheet: (1) NO gun"
        " barrels and NO mantlet: the sloped front face has a plain round dark recessed SOCKET, low on the face, where"
        " the guns will be fitted; (2) NO searchlight: the roof in front of the cupola is bare; (3) the CUPOLA is SMALL:"
        " a short round riveted drum only about a sixth of the gunhouse's length across and about a third as tall as"
        " the gunhouse's side, standing on the roof a little behind the middle, seen exactly from the side so its open"
        " top does not show: its rim is a straight level edge, with NO hatch lid and nobody in it; (4) no captain and"
        " no people; (5) no rain, no smoke, no light beam; (6) the barbette's bottom edge is perfectly straight and"
        " level, near the bottom of the picture." + L3_NIGHT + L3_STYLE + " Only this one turret: no deck, no cast"
        " shadow. Transparent background." + L3_CLEAN,
        [L3_SHEET, BOSS_SHEET, L3_KEYFRAME], 2048, 1024, quality="high"))
    jobs.insert(1, l3_job(
        "anvil_parts",
        "Using the FIRST reference image (the model sheet), draw FIVE separate game sprites of parts of the turret and"
        " its gear, spread out in two rows with wide empty gaps between them, every part whole and complete, all in"
        " strict side view." + L3_NIGHT + " Top row, filling most of its width: (1) the TWIN GUNS as one piece, lying"
        " perfectly horizontal and pointing LEFT: a big round armoured MANTLET on the right (a thick riveted round"
        " boss, a circle seen from the side) with two long, straight, heavy gun barrels coming out of its left side,"
        " one above the other with a small gap between them, exactly parallel and level, plain smooth dark gunmetal"
        " barrels of even thickness with perfectly straight clean top edges and a plain muzzle ring at each end, each"
        " barrel about four times as long as the mantlet is wide. Bottom row, left to right: (2) the cupola's round"
        " HATCH LID alone, closed and lying flat, seen exactly edge-on from the side: a thick, slightly domed round"
        " armoured lid with rivets round its edge and a chunky hinge knuckle at its right end; (3) the caged electric"
        " SEARCHLIGHT on its short fork mount and small round pedestal, side view, the lamp facing LEFT, its glass"
        " glowing warm behind a wire guard, a short handle sticking out of its rear; (4) ONE SHELL lying horizontal"
        " with its blunt nose to the left, " + SHELL + "; (5) a short thin curl of soft grey smoke, as rising from a"
        " fuse." + L3_STYLE + " Transparent background, nothing else in the picture." + L3_CLEAN,
        [L3_SHEET, BOSS_SHEET], 2048, 1024, quality="high"))
    jobs.append(l3_job(
        "anvil_body_worn",
        "The FIRST reference image is a finished game sprite of a warship turret at night. Redraw EXACTLY the same"
        " sprite, with an identical outline, size, position, proportions, plates and colours, as its BATTLE-DAMAGED"
        " version: sooty black scorch marks blooming over the front face and round the socket, three dented shell"
        " hits with bright bare-metal rims, the round RANGEFINDER EAR on its side TORN OFF leaving a jagged, scorched"
        " stump and a dark hole, buckled and peeled plate edges, scratched paint, more rust, soot streaking up the"
        " plates. The outline of the whole sprite does not change at all: nothing is added outside it and nothing is"
        " cut out of it. The cupola stays empty, with no lid. No smoke, no fire, no sparks." + L3_NIGHT + L3_STYLE +
        " Transparent background." + L3_CLEAN,
        [body, L3_SHEET], 2048, 1024, quality="high"))
    jobs.append(l3_job(
        "anvil_death",
        "Using the turret from the FIRST reference image (the finished game sprite, assembled with its twin guns level,"
        " its searchlight and its closed hatch) and the model sheet (SECOND reference image), draw a hand-drawn cel"
        " animation: 8 frames, playing once: the turret is blown off its ring and topples over the side into the sea."
        " The same turret at the same size on every frame, in side view facing left. Its round BARBETTE stays where it"
        " is on every frame; the gunhouse with its guns, cupola and searchlight comes off it. Frame 1: exactly the"
        " reference picture, with fire and black smoke bursting out of the seam between gunhouse and barbette; frames"
        " 2 and 3: the gunhouse jumps up off the barbette, tilting back (its front and guns rising), the guns drooping"
        " loose; frames 4 and 5: it topples over backwards to the right, the searchlight and the hatch lid flying off,"
        " black smoke pouring out; frames 6 and 7: upside down, it drops down past the right side of the barbette and"
        " out of the bottom of the picture; frame 8: only the empty barbette ring is left, smoking, with a column of"
        " black smoke above it and a few falling scraps. No explosion bursts, no sparks that read as fireworks, no"
        " people." + L3_NIGHT + L3_STYLE + " Transparent background." + L3_CLEAN,
        [f"@{L3_DIR}/layout/body_full.png", L3_SHEET], 960, 960, frames=8, fmt="gif"))
    return jobs


def l3_main():
    os.makedirs(os.path.join(ROOT, "tools", "specs"), exist_ok=True)
    groups = {"l3_boss_sheet": l3_sheet_jobs()}
    if os.path.exists(os.path.join(ROOT, L3_SHEET[1:])):
        groups["l3_boss_pieces"] = l3_piece_jobs()
    for name, jobs in groups.items():
        with open(os.path.join(ROOT, "tools", "specs", f"{name}.json"), "w") as f:
            json.dump(jobs, f, indent=1)
        print(f"tools/specs/{name}.json: {len(jobs)} jobs")


L4_DIR = os.path.join("art-src", "l4", "boss")
L4_KEYFRAME = "@concept/14-foundry-keyframe.png"
L4_LINEUP = "@concept/17-enemy-lineup-4.png"
L4_LOADER_SHEET = "@concept/19-loader-sheet.png"
L4_HAMMER_SHEET = "@concept/20-hammer-sheet.png"
L4_PX = 160
L4_G1, L4_G2 = 3.95, 8.05
L4_LOADER_BOXES = {
    "stand": (2.0, 4.6, L4_G1, 3.0, 0.0), "stoop": (5.3, 8.7, L4_G1, 2.5, 0.0), "stride": (9.4, 12.2, L4_G1, 3.0, 0.0),
    "punch": (12.9, 17.3, L4_G1, 3.0, 0.0), "shield": (18.0, 21.8, L4_G1, 3.7, 0.0),
    "hop": (0.7, 3.5, L4_G2, 3.0, 0.7), "empty": (4.6, 7.6, L4_G2, 2.5, 0.0), "wreck": (8.7, 12.1, L4_G2, 2.1, 0.0),
    "hers": (13.2, 15.8, L4_G2, 3.0, 0.0), "front": (17.0, 19.2, L4_G2, 3.0, 0.0),
}
L4_HEADS = {"stand": (1.1, 2.5), "stoop": (1.35, 1.9), "hers": (1.1, 2.5)}
L4_SLAB = ((3.1, 2.15), (1.7, 3.55))
L4_BUSTS = [(3.15 + k * 4.6, 8.6) for k in range(4)]
L4_SCARF = (20.0, L4_G2 - 3.2, 23.8, L4_G2 - 0.2)
LOADER = ("the LOADER, a two-legged factory cargo WALKER (a made-up machine, not any real vehicle): a chunky, rounded,"
          " boxy riveted TUB body (the cockpit) on two stout bent PISTON LEGS (thick steam cylinders and round"
          " gunmetal knee joints, the knees bending forward like a person's) with big flat rectangular FEET; one big"
          " jointed CLAW ARM on its front shoulder ending in a heavy two-fingered steel pincer claw; a short stubby"
          " RIVET CANNON on top of the front shoulder; an OPEN-TOP roll cage of bent steel tube: one tall roll HOOP"
          " behind the seat (the machine's highest point) and a short rail along each side, and NOTHING over the"
          " pilot's head; inside, the pilot sits at two tall control LEVERS, his head, shoulders and chest above the"
          " tub's rim; two short exhaust stubs at the back that puff white steam. Paint: cream-white factory ENAMEL"
          " gone to rust (rust-brown streaks running down from every rivet row and seam, chipped edges showing dark"
          " steel and orange rust, scuffs and dents), ONE broad hazard-orange stripe wrapped round the tub (its only"
          " marking), dark warm gunmetal joints, pistons and claw. Not olive, no blue and no blue-grey panels")
PILOT = ("an enemy soldier of the army exactly like figure 2 of the line-up reference: a dented round steel BUCKET"
         " HELMET (a plain round riveted bowl with a short even brim) in steel blue-grey with one bone-white stripe,"
         " round brass goggles with glowing cyan-green lenses over his eyes, a face cloth in the same steel blue-grey"
         " with a visible edge at the neck, charcoal-brown fatigues and brown gloves")
L4_STYLE = (" Rendered exactly like the tank boss model sheet reference: rich hand-drawn ink-and-gouache animation cel,"
            " confident brush-pen ink outlines of varying weight in deep indigo-brown (never pure black), opaque gouache"
            " colours with crisp shadow shapes, chunky cartoon proportions, riveted, dented, patched and"
            " rust-streaked like that tank. Lit for the foundry of the look target: cool blue-teal daylight on the top"
            " edges and a warm orange glow from below and behind, a thin warm rim light all round.")
L4_CLEAN = (" No text, no letters, no numbers, no labels, no arrows, no insignia, no emblems, no roundels, no flags, no"
            " crosses (no X on any crate or panel), no stars, no eagles, no skulls, no kill marks, no markings of any"
            " kind except the stripes described, no yellow-and-black hazard chevrons, no peaked caps, no officer's"
            " uniform, no epaulettes, no medals, no aerials, no antennas, no radios, no dials, no telephones, no"
            " loudspeakers, no lanterns, no bells, no kettles, no rails, no rockets, no missiles, no flames or fire"
            " under any foot, no fins, no lightning-bolt symbols, no birds and no animals of any kind.")


def _guide(W, H):
    import math
    from PIL import ImageDraw
    im = Image.new("RGBA", (W, H), CREAM + (255,))
    d = ImageDraw.Draw(im)
    dash = (150, 140, 128, 255)
    hj = json.load(open(os.path.join(ROOT, "src", "data", "atlas", "hero.json")))
    a = hj["anims"]["hero.idle"]
    x, y, w, h, ox, oy = a["frames"][0][:6]
    hero = Image.open(os.path.join(ROOT, "public", "assets", "atlas", f"{a['sheet']}.webp")).convert("RGBA").crop(
        (x, y, x + w, y + h))

    def dline(p0, p1, step=16):
        n = max(1, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / step))
        for k in range(0, n, 2):
            t0, t1 = k / n, min(1, (k + 1) / n)
            d.line([(p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0),
                    (p0[0] + (p1[0] - p0[0]) * t1, p0[1] + (p1[1] - p0[1]) * t1)], fill=dash, width=3)

    def drect(x0, y0, x1, y1):
        for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            dline(p, q)

    def dcircle(cx, cy, r, n=28):
        for k in range(0, n, 2):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            d.line([(cx + r * math.cos(a0), cy + r * math.sin(a0)), (cx + r * math.cos(a1), cy + r * math.sin(a1))],
                   fill=dash, width=3)

    def put_hero(u, fx, fy):
        k = u / a["ppm"]
        fr = hero.resize((round(w * k), round(h * k)), Image.LANCZOS)
        im.alpha_composite(fr, (round(fx - ox * k), round(fy - oy * k)))
    return im, d, dline, drect, dcircle, put_hero


def l4_layout_loader():
    import math
    u = L4_PX
    im, d, dline, drect, dcircle, put_hero = _guide(3840, 1920)
    put_hero(u, 0.95 * u, L4_G1 * u)
    for name, (x0, x1, g, ht, lift) in L4_LOADER_BOXES.items():
        drect(x0 * u, (g - lift - ht) * u, x1 * u, (g - lift) * u)
        if name in L4_HEADS:
            cx, top = L4_HEADS[name]
            dcircle((x0 + cx) * u, (g - top + 0.21) * u, 0.21 * u)
    x0 = L4_LOADER_BOXES["shield"][0]
    (ax, ay), (bx, by) = L4_SLAB
    ang = math.atan2(by - ay, bx - ax)
    nx, ny = -math.sin(ang) * 0.125, math.cos(ang) * 0.125
    c = [((x0 + ax + sx * nx) * u, (L4_G1 - ay - sy * ny) * u, (x0 + bx + sx * nx) * u, (L4_G1 - by - sy * ny) * u)
         for sx, sy in ((1, 1), (-1, -1))]
    dline(c[0][:2], c[0][2:])
    dline(c[1][:2], c[1][2:])
    dline(c[0][:2], c[1][:2])
    dline(c[0][2:], c[1][2:])
    for bx0, by0 in L4_BUSTS:
        drect(bx0 * u, by0 * u, (bx0 + 3.9) * u, (by0 + 2.85) * u)
        dcircle((bx0 + 1.6) * u, (by0 + 0.25 + 0.63) * u, 0.63 * u)
    drect(*(v * u for v in L4_SCARF))
    out = os.path.join(ROOT, L4_DIR, "layout", "loader_layout.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.convert("RGB").save(out)
    return "@" + os.path.relpath(out, ROOT)


def l4_job(name, prompt, refs, w, h, quality="high", out=None):
    j = l2_job(name, prompt, refs, w, h, 1, "png", quality, False, out)
    if out is None:
        j["out"] = f"{L4_DIR}/{name}.png"
    return j


def l4_loader_sheet_job():
    lay = l4_layout_loader()
    p = ("Using the references, paint a MODEL SHEET for an original hand-drawn 2D run-and-gun arcade game, on plain warm"
         " cream paper. The FIRST reference image is the LAYOUT GUIDE: keep its composition and its scale exactly:"
         " every figure fills its dashed box and stands on the box's bottom edge (the floor) with a small soft contact"
         " shadow, and the small woman soldier pasted in at the upper left stays EXACTLY as she is, same size and"
         " place: she shows the scale (1.55 units tall; the loader is 3 units tall and 2.6 long). The SECOND"
         " reference image is the look target: the cream-and-rust two-legged walker in it is the machine to draw (copy"
         " its tub, claw arm, legs, feet, paint and its single orange stripe), but its cage is OPEN AT THE TOP as"
         " described here. Paint " + LOADER + ". In every view but one it is in strict SIDE view (profile) facing"
         " RIGHT, the claw arm in front on the right, at the same size. TOP ROW, after the woman soldier: (1)"
         " standing tall at rest with an enemy PILOT at the levers, " + PILOT + "; his head fills the small dashed"
         " circle (the top of his helmet 2.5 units above the floor, lower than the top of the roll hoop) and he shows"
         " clearly from the chest up above the tub's rim; (2) STOOPED after a punch: the whole machine sunk low on"
         " bent legs and pitched forward, the claw arm stretched out forward and down to the floor, the pilot's head"
         " in the lower dashed circle (1.9 units above the floor), easy to land on; (3) mid-STRIDE: the front leg"
         " lifted and swinging forward, the rear leg pushing back; (4) the CLAW PUNCHING: the arm rammed straight out"
         " forward at full reach to the right edge of its box, the claw shut, the body leaning into it, a puff of"
         " steam at the shoulder; (5) the claw holding a big flat rectangular STEEL SLAB (a plain thick grey steel"
         " plate) raised HIGH in front along the slanted dashed bar, angled like a roof over the front of the cage,"
         " a shield. SECOND ROW: (6) the PISTON HOP: the legs kicked straight, the whole machine off the floor (its"
         " feet at the bottom of its box), a big burst of white STEAM blasting down from the leg pistons and the"
         " soles of the feet, no flame at all; (7) PARKED and EMPTY: crouched low on folded legs, the claw resting on"
         " the floor, nobody aboard, the cage's small side gate swung OPEN; (8) WRECKED: slumped on one buckled leg,"
         " the claw arm hanging broken to the floor, panels torn and hanging, the tub dented, wisps of grey smoke,"
         " nobody aboard; (9) HER loader: the same machine standing tall with the young woman soldier of the THIRD"
         " reference image (figure 1) at the levers, her head in the dashed circle, and her long tattered coral-red"
         " SCARF knotted round the top of the roll hoop, its two ends flapping out behind like a pennant; (10) the"
         " same machine seen from the FRONT, three-quarter, turning towards us, the enemy pilot at the levers; (11)"
         " in the box on the right, at three times the size: only the top of the roll hoop with the coral-red scarf"
         " knotted round it, its tattered ends flying. BOTTOM ROW, at three times the size, four head-and-shoulders"
         " BUSTS at the levers, each in side view facing right, the head in the dashed circle, from the chest up"
         " above the tub's rim, the fists on the tops of the two levers, the roll hoop behind: (12) the enemy pilot,"
         " alert and scowling; (13) the enemy pilot DAZED, helmet knocked crooked, goggles askew, tongue out; (14)"
         " the young woman soldier at the levers, grinning and determined; (15) the young woman soldier hauling both"
         " levers back hard, gritting her teeth. She is EXACTLY figure 1 of the third reference image: sand-tan steel"
         " helmet with brass goggles strapped on its front, messy dark-brown hair with a short ponytail, mustard-yellow"
         " field jacket (in the look target her helmet is different: ignore it); in her busts the scarf is not round"
         " her neck, it is tied to the cage. The FOURTH reference image is the style bar (copy its finish, rivets and"
         " weathering)." + L4_STYLE + " The dashed lines are guides only: do not draw them." + L4_CLEAN)
    v1 = os.path.join(L4_DIR, "_retired", "loader_sheet_v1.png")
    j1 = l4_job("loader_sheet_v1", p, [lay, L4_KEYFRAME, L4_LINEUP, BOSS_SHEET], 3840, 1920, out=v1)
    p2 = ("The FIRST reference image is a finished MODEL SHEET for an original hand-drawn 2D run-and-gun arcade game."
          " Redraw it EXACTLY: identical composition, scale, paper and finish, identical walkers in identical poses,"
          " identical pilots, the identical young woman soldier, the identical scarf study and the four identical"
          " busts. Change ONLY three figures of the second row: (a) the first one, the PISTON HOP: the same walker in"
          " mid-air at the same height, its legs kicked out STRAIGHT below it, fully stretched, the piston rods shot"
          " out long and shining, the feet pointing down; white STEAM bursts out SIDEWAYS in round puffs from the"
          " knee and ankle pistons, and a low, wide, rolling cloud of steam lies on the floor below where it kicked"
          " off; NOTHING comes out of the soles of the feet: no columns, no jets, no plumes, no exhaust trails, no"
          " flame; (b) the second one, PARKED and EMPTY: the same crouched walker with nobody aboard, but its small"
          " side GATE (a hinged half-door in the side of the tub) swung wide OPEN on its hinges, standing out from"
          " the tub, so the empty seat shows; (c) the fifth one (the enemy pilot's walker beside her walker): turn it"
          " into a three-quarter FRONT view, the walker turning towards us, its same size and height: we see the"
          " front of the round tub with the orange stripe wrapping round it, the pilot facing us between his two"
          " levers, the roll hoop rising behind his head, both piston legs with their flat feet, and the claw arm"
          " hanging at the viewer's right. The SECOND reference image is the style bar." + L4_STYLE + L4_CLEAN)
    j2 = l4_job("loader_sheet", p2, ["@" + v1, BOSS_SHEET], 3840, 1920, out="concept/19-loader-sheet.png")
    return [j1, j2]


L4_HERS_BOX = (1922, 664, 2596, 1210)
L4_LOADER_K = 3.0 / 531
L4_H1 = 112
L4_H2 = 58
L4_HAM_STAND = (720, 1830, 9.0, 10.0)
L4_HAM_SMALL = {"stomp": (1930, 740, 9.0, 10.6), "slam": (2500, 740, 11.0, 9.0), "kneel": (3200, 740, 10.5, 6.4)}
L4_GENERAL_BOXES = [(50, 50 + k * 370, 380, 330) for k in range(3)]
L4_PARTS = {"hull": (1950, 830, 6.5, 5.5), "arm": (2740, 840, 6.0, 1.0), "head": (3480, 830, 1.6, 1.4),
            "thigh": (2740, 1010, 1.3, 2.9), "shin": (2940, 1010, 1.2, 1.9), "foot": (3130, 1120, 2.4, 0.9),
            "kneeplate": (3460, 1040, 1.1, 1.1), "chin": (1960, 1540, 1.6, 0.5), "cage": (2220, 1520, 1.6, 0.8),
            "vents": (2480, 1510, 1.6, 1.1), "vents_open": (2740, 1510, 1.6, 1.1)}
HAMMER = ("THE HAMMER, the army's giant two-legged WAR WALKER (a made-up machine, not any real vehicle, tank or famous"
          " robot): a massive, hunched, round-shouldered armoured HULL, heavy and brutish, of thick riveted plates,"
          " with a great jutting armoured JAW at its front and two small round caged electric work lamps for eyes"
          " under a heavy brow; under its chin a small round open-topped CAGE of thick steel bars where its GENERAL"
          " stands at his levers, and a pair of stubby CHIN GUNS in a ball mount beside the cage; a row of louvred"
          " VENTS low on the side of the hull just above the belly; two short exhaust stubs on its back; two thick,"
          " short, powerful LEGS whose knees bend forward like a person's, each a THIGH and a SHIN joined by a big"
          " ROUND knee joint, each knee wearing a curved riveted armour KNEE PLATE, and a big flat rectangular FOOT on"
          " a round ankle joint; and ONE huge HAMMER ARM on its far side, hung from a big round shoulder joint at the"
          " front of the hull: a long straight armoured arm ending in a massive blunt HAMMER HEAD (a heavy squared"
          " steel block with a slightly domed striking face). Paint: OLIVE-DRAB armour gone to rust (rust streaks"
          " running down from every rivet row, chipped edges, dents and patches), two or three bold bone-white"
          " stripes wrapped round the hull and the upper arm (the army's only marking), dark warm gunmetal joints,"
          " pistons and hammer head, a hot orange furnace glow in its vents and joints. No blue and no blue-grey"
          " panels")
GENERAL = ("its GENERAL, a new character of the same comic cartoon family as the tank's commander and the gunship's"
           " commander in the references: a TINY, round, furious little man with a round red face, a button nose,"
           " puffed red cheeks, a huge bristling grey WALRUS MOUSTACHE, round brass goggles with turquoise lenses, an"
           " OVERSIZED round steel BUCKET HELMET (a plain round riveted bowl with a short even brim) in steel"
           " blue-grey that comes right down over his ears, with THREE bone-white stripes down it, a thick quilted,"
           " padded OLIVE COAT with a high collar, and bare hands. No peaked cap, no medals, no badges, no"
           " epaulettes, no monocle, no scars, no greatcoat, no belt and no cross-strap")


def _l4_cut(path, box, paper=(254, 230, 203)):
    import numpy as np
    from scipy import ndimage
    a = np.asarray(Image.open(os.path.join(ROOT, path)).convert("RGB").crop(box)).astype(np.float64)
    dist = np.abs(a - np.array(paper)).sum(2)
    al = np.clip((dist - 22) / 30, 0, 1)
    lab, n = ndimage.label(ndimage.binary_dilation(al > 0.3, iterations=3))
    if n > 1:
        area = ndimage.sum(np.ones_like(al), lab, range(1, n + 1))
        edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        for i in range(1, n + 1):
            if i in edge and area[i - 1] < 0.2 * area.max():
                al[lab == i] = 0
    return Image.fromarray(np.dstack([a, al * 255]).astype(np.uint8))


def l4_layout_hammer():
    import math
    im, d, dline, drect, dcircle, put_hero = _guide(3840, 1920)

    def box(x0, fl, u, bx0, by0, bx1, by1):
        drect(x0 + bx0 * u, fl - by1 * u, x0 + bx1 * u, fl - by0 * u)
    for x, y, w, h in L4_GENERAL_BOXES:
        drect(x, y, x + w, y + h)
    x0, fl, W_, H_ = L4_HAM_STAND
    u = L4_H1
    box(x0, fl, u, 0, 0, W_, H_)
    box(x0, fl, u, 0.0, 0.0, 1.6, 1.4)
    box(x0, fl, u, 2.1, 0.0, 4.5, 0.9)
    box(x0, fl, u, 5.4, 0.0, 7.8, 0.9)
    box(x0, fl, u, 1.6, 5.5, 3.2, 6.3)
    dline((x0 + 2.6 * u, fl - 4.5 * u), (x0 + 8.6 * u, fl - 4.5 * u))
    put_hero(u, 110, fl)
    hers = _l4_cut(L4_LOADER_SHEET[1:], L4_HERS_BOX)
    k = L4_LOADER_K * u
    hers = hers.resize((round(hers.width * k), round(hers.height * k)), Image.LANCZOS)
    import numpy as np
    rows = np.where(np.asarray(hers)[:, :, 3].max(1) > 128)[0]
    im.alpha_composite(hers, (190, int(fl - rows[-1])))
    u = L4_H2
    x0, fl, W_, H_ = L4_HAM_SMALL["stomp"]
    box(x0, fl, u, 0, 0, W_, H_)
    box(x0, fl, u, 5.4, 0.0, 7.8, 0.9)
    box(x0, fl, u, 1.6, 2.6, 4.0, 3.5)
    x0, fl, W_, H_ = L4_HAM_SMALL["slam"]
    box(x0, fl, u, 0, -0.5, W_, H_)
    box(x0, fl, u, 0.0, -0.5, 1.6, 0.9)
    dline((x0 + 1.2 * u, fl - 0.6 * u), (x0 + 4.6 * u, fl - 6.8 * u))
    x0, fl, W_, H_ = L4_HAM_SMALL["kneel"]
    box(x0, fl, u, 0, -0.5, W_, H_)
    box(x0, fl, u, 0.0, -0.5, 1.6, 0.9)
    dline((x0 + 1.2 * u, fl - 0.6 * u), (x0 + 3.6 * u, fl - 2.0 * u))
    dcircle(x0 + 4.25 * u, fl - 1.85 * u, 0.35 * u)
    box(x0, fl, u, 3.8, 3.8, 5.4, 4.6)
    dline((x0 + 4.6 * u, fl - 2.5 * u), (x0 + 9.6 * u, fl - 2.5 * u))
    ang = math.atan2(1.4, 2.4)
    t = 0.45
    put_hero(u, x0 + (1.2 + 2.4 * t) * u, fl - (0.6 + 1.4 * t) * u - 0.12 * u * math.cos(ang))
    u = L4_H1
    for name, (x, y, w, h) in L4_PARTS.items():
        drect(x, y, x + w * u, y + h * u)
    out = os.path.join(ROOT, L4_DIR, "layout", "hammer_layout.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.convert("RGB").save(out)
    return "@" + os.path.relpath(out, ROOT)


def l4_hammer_sheet_job():
    lay = l4_layout_hammer()
    p = ("Using the references, paint a MODEL SHEET for an original hand-drawn 2D run-and-gun arcade game, on plain warm"
         " cream paper. The FIRST reference image is the LAYOUT GUIDE: keep its composition and its scale exactly:"
         " every figure fills its dashed box, and the small woman soldier and her walker pasted into it stay EXACTLY"
         " as they are, same size and place (she is 1.55 units tall, her walker 3 units): they show the scale. The"
         " SECOND reference image is the look target: the dark giant standing in the scaffold at the back of that"
         " foundry is the machine to draw, and the foundry is where it fights. Paint " + HAMMER + ". In every view"
         " it is in strict SIDE view (profile) facing LEFT. LOWER LEFT, large: (A) THE HAMMER standing at full"
         " height (10 units tall, 9 long), filling the big dashed box: its hammer head rests on the floor in the"
         " dashed box at the front, its arm slanting up from it to the shoulder; its two feet stand in the two"
         " dashed boxes on the floor; the General's cage hangs under its chin in the small dashed box (5.5 to 6.3"
         " units above the floor), and its belly is at the dashed line (4.5); it is held in its CRADLE: a tall"
         " scaffold of riveted steel girders, planks and ladders round it, with two heavy clamp arms gripping its"
         " hull from both sides, its legs free below; the small woman soldier and her cream-and-orange walker stand"
         " on the floor in front of it. UPPER LEFT, at three times the size, three studies of " + GENERAL + ", each"
         " from the chest up, standing in his barred cage: (1) IDLE: bellowing orders, red-faced and furious, shaking"
         " a tiny fist; (2) HURT: flinching, his helmet knocked crooked, eyes squeezed shut, moustache bristling;"
         " (3) DAZED: slumped over the cage's rim, eyes rolling, tongue out, the helmet down over one eye (draw NO"
         " stars, no swirls and no birds above his head). UPPER RIGHT, three smaller poses of the same Hammer, each"
         " in its dashed box on its floor: (4) STOMP: the near foot raised high into the raised dashed box, the thigh"
         " lifted, about to stamp, the far foot planted; (5) SLAM: the hull leaning forward, the hammer arm slammed"
         " down along the dashed line, the hammer head buried in the floor in the dashed box at the front, the floor"
         " cracked round it and dust kicked up; (6) KNEELING, beaten: the hull sunk low (its belly at the dashed"
         " line), down on its far knee, which is BARE and glows a dull hot orange, the near leg's foot planted with"
         " its round knee raised in the dashed circle (still wearing its knee plate), the hammer arm buried"
         " head-first in the floor at the front and slanting up along the dashed line, the cage under its chin in"
         " the dashed box; the small woman soldier is walking up the slanting arm. LOWER RIGHT, its PARTS laid out"
         " separately as rigid pieces for posing, each alone in its own dashed box, at the same scale as the big"
         " Hammer, reading left to right: (7) the HULL alone, with no legs, no arm and no cage, empty round sockets"
         " at the hips and the shoulder; (8) the HAMMER ARM alone, lying level, a round shoulder ball at its right"
         " end and an empty socket at its left end; (9) the HAMMER HEAD alone; then below the arm: (10) a THIGH: a"
         " thick armoured limb standing upright with a big ROUND joint at each end; (11) a SHIN, the same, a round"
         " joint at each end; (12) a FOOT with a round ankle joint on top; (13) a KNEE PLATE alone, a curved riveted"
         " armour shield; then below the hull: (14) the CHIN GUNS alone; (15) the General's CAGE alone, EMPTY: round,"
         " open-topped, thick steel bars between a riveted top ring and a riveted floor; (16) the VENTS SHUT, a"
         " panel of closed louvres; (17) the VENTS OPEN, the louvres swung open, a hot orange glow inside. The THIRD"
         " and FOURTH reference images are the style bar and the General's family (the tank's moustached commander,"
         " the gunship's round moustached commander): copy their finish, rivets, weathering and bone-white stripes."
         + L4_STYLE + " The dashed lines are guides only: do not draw them." + L4_CLEAN)
    return l4_job("hammer_sheet", p, [lay, L4_KEYFRAME, BOSS_SHEET, L2_SHEET_REF], 3840, 1920,
                  out="concept/20-hammer-sheet.png")


def l4_main():
    os.makedirs(os.path.join(ROOT, "tools", "specs"), exist_ok=True)
    groups = {"l4_loader_sheet": l4_loader_sheet_job()}
    if os.path.exists(os.path.join(ROOT, L4_LOADER_SHEET[1:])):
        groups["l4_hammer_sheet"] = [l4_hammer_sheet_job()]
    for name, jobs in groups.items():
        with open(os.path.join(ROOT, "tools", "specs", f"{name}.json"), "w") as f:
            json.dump(jobs, f, indent=1)
        print(f"tools/specs/{name}.json: {len(jobs)} jobs")


def _level(argv):
    if "--level" in argv:
        i = argv.index("--level")
        if argv[i + 1] not in ("1", "2", "3", "4"):
            raise SystemExit("make_chars_spec.py: only --level 2, 3 and 4 are known")
        return int(argv[i + 1])
    return 1


def main():
    if _level(sys.argv[1:]) == 2:
        return l2_main()
    if _level(sys.argv[1:]) == 3:
        return l3_main()
    if _level(sys.argv[1:]) == 4:
        return l4_main()
    write_anchors()
    os.makedirs(os.path.join(ROOT, "tools", "specs"), exist_ok=True)
    groups = {"chars_hero": hero_jobs(), "chars_enemies": enemy_jobs(), "chars_boss": boss_jobs(),
              "chars_v2": v2_jobs(), "chars_fix": fix_jobs(), "chars_redo": redo_jobs()}
    for name, jobs in groups.items():
        with open(os.path.join(ROOT, "tools", "specs", f"{name}.json"), "w") as f:
            json.dump(jobs, f, indent=1)
        print(f"tools/specs/{name}.json: {len(jobs)} jobs")


if __name__ == "__main__":
    main()
