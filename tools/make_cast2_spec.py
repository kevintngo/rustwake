#!/usr/bin/env python3
import json
import os
import sys

from PIL import Image, ImageSequence

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENDPOINT = "openai/gpt-image-2.6/sunburst/edit"
OUT = "art-src/cast2"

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
CLEAN = " No insignia, no emblems, no flags, no radios, no antennas, no headsets."
PAINT = (" All his painted steel (helmet, chest plate and any painted kit) is a muted, slightly worn steel blue-grey"
         " (about #5d6a7c) with deeper indigo shadows, exactly as in the reference images; there is NO red or orange"
         " paint anywhere on him.")

LINEUP = "@concept/03-enemy-lineup.png"
KF7 = "@concept/07-forest-v2-keyframe.png"
SHEET = "@concept/09-enemy-lineup-2.png"

KINDS = ("bazooka", "sniper", "flamer", "jetpack", "heavy")
REF_ANIM = {"bazooka": "idle", "sniper": "idle", "flamer": "idle", "jetpack": "hover", "heavy": "idle"}

ARMY = ("same scrappy brigade as the soldiers in the FIRST reference image (the line-up sheet), with the same chunky"
        " squat cartoon build about three heads tall, oversized hands, boots and gear: dented steel bucket helmets with"
        " ONE bone-white painted stripe down the middle, steel chest plates with one bone-white stripe, round brass"
        " goggles with glowing cyan-green lenses that hide the eyes over a dark masked face, charcoal-brown fatigues"
        " with rolled sleeves, dark leather webbing with pouches, brown gloves and heavy brown boots. Their paint is a"
        " muted, slightly worn steel blue-grey (about #5d6a7c) with deeper indigo shadows and chipped edges, like the"
        " soldiers in the SECOND reference image (the forest painting); there is NO oxide red or orange paint anywhere"
        " on them")
FIG = {
    "bazooka": "BAZOOKA TROOPER: a stocky soldier in the standard steel bucket helmet, a long fat olive-drab launcher"
               " tube resting on his right shoulder, level and pointing straight forward, with a pistol grip, a simple"
               " flip-up sight and a flared back end sticking out well behind his shoulder; a bulging canvas satchel on"
               " his hip with the rounded olive noses of three spare rounds poking out of it",
    "sniper": "SNIPER: a lean, lanky soldier, clearly thinner and narrower than the others, wearing a soft PEAKED FIELD"
              " CAP (steel blue-grey with one bone-white stripe and a long stiff peak) instead of a bucket helmet, the"
              " cyan-green goggles worn under the peak, a ragged camouflage-netting scarf in dull sage and khaki draped"
              " around his neck and shoulders with tatters hanging down his back, carrying a very long cartoonized"
              " bolt-action rifle with a big telescopic sight, held level in both hands, its barrel reaching far in"
              " front of him",
    "flamer": "FLAMETHROWER TROOPER: a stocky soldier in the standard helmet with a quilted fire-proof neck curtain"
              " hanging from its back rim, a long heavy brown leather fire-proof apron down to his shins, big padded"
              " leather gauntlets up to his elbows, a BIG fuel tank strapped on his back (two fat round-ended"
              " olive-drab cylinders banded together, with a brass valve on top), a thick dark rubber hose looping from"
              " the tank to a long flame-gun wand held forward at waist height in both hands, its nozzle pointing"
              " straight ahead (no flame)",
    "jetpack": "JETPACK TROOPER: a small soldier hovering a little above the ground line with his legs TUCKED UP under"
               " him (knees bent, boots together), a twin-cylinder jet pack strapped on his back (two upright steel"
               " blue-grey cylinders with brass bands and short flared nozzles pointing straight down, ending just"
               " below his seat, and a control handle at each side of his waist that he grips), big round flying"
               " goggles with cyan-green lenses over a rounded steel helmet with ear flaps and one bone-white stripe,"
               " and a canvas satchel of small round bombs slung across his chest. No flames, no exhaust, no smoke",
    "heavy": "HEAVY GUNNER: a HUGE soldier, one and a half times as tall and twice as wide as the others, barrel-chested"
             " with enormous arms, hands and boots, a big steel helmet with one bone-white stripe, a riveted steel FACE"
             " PLATE covering his mouth and jaw below the cyan-green goggles, carrying a big hand-held rotary machine"
             " gun (a cluster of six barrels, a boxy gunmetal body and a carry handle) at his hip in both hands,"
             " pointing straight forward, fed by a brass ammunition belt from a big round ammunition drum on his back",
}
STYLE = ("Draw it in EXACTLY the rendering style of the reference images: rich hand-drawn ink-and-gouache animation art."
         " Confident brush-pen ink outlines of varying weight in deep indigo-brown (never pure black), opaque gouache"
         " cel colours with crisp shadow shapes and a thin warm coral rim light, a faint dry-brush grain inside the"
         " colour shapes. Chunky squat cartoon proportions about three heads tall (the heavy gunner bigger in every"
         " way), with lots of lovingly drawn small detail (stitching, straps, buckles, canvas folds, rivets, dents,"
         " scuffs, worn paint), in the spirit of richly detailed 1990s arcade run-and-gun character art but drawn as"
         " high-resolution ink-and-gouache animation cels, not pixel art. Comic and slapstick, not grim.")


def sheet_prompt():
    figs = " ".join(f"({i + 1}) {FIG[k]}." for i, k in enumerate(KINDS))
    return ("A cast line-up model sheet of FIVE NEW enemy soldiers for an original hand-drawn 2D run-and-gun arcade game,"
            f" on plain warm off-white paper. They belong to the {ARMY}. Five separate figures in a row with wide gaps"
            " between them, each in STRICT SIDE VIEW (profile) facing RIGHT, all drawn at the same scale and standing"
            " on one thin pencil ground line, with one faint thin pencil height line running across the whole sheet at"
            " the height of an ordinary soldier's helmet top (the heavy gunner rises well above it). Left to right:"
            f" {figs} Each one must be recognisable from the others, and from the soldiers on the first reference"
            f" image, by silhouette alone. {STYLE} Use the reference images for the army's look and the finish only; do"
            " not copy their poses. No muzzle flashes, no flames, no smoke, no bullets, no text, no labels, no numbers,"
            " no tick marks, no logos, no insignia, no emblems, no flags, no radios, no antennas, no headsets, no"
            " animals, no background scenery.")


STOVEPIPE = ("a short, wide, straight recoilless 'stovepipe' gun: a plain fat olive-drab steel pipe of the SAME width"
             " along its whole length and open at both ends (no flare, no bell, no cone at either end), with two brass"
             " bands, a pistol grip and a small flip-up sight")
SHELLS = ("three stubby blunt shells: short fat olive-and-brass cylinders with ROUNDED BLUNT noses and flat bases (no"
          " points, no fins)")
FANPACK = ("a twin-fan flying pack strapped on his back with a leather harness: two small squat TURBINE CANS side by"
           " side, short wide steel blue-grey ducted-fan cowlings with a round wire grille on top and fan blades"
           " visible inside, open at the bottom, joined by brass pipes (no nozzles, no bells, no cones, no fins, no"
           " flames)")
SHEET_FIX = ("Edit this model sheet. Keep figures 2, 3 and 5 (the sniper in the peaked cap, the flamethrower trooper and"
             " the huge heavy gunner), the paper, the pencil lines, the scale and the drawing style EXACTLY as they"
             " are. Redraw only two things. Figure 1, the bazooka trooper (far left): replace his flared launcher with"
             f" {STOVEPIPE}, resting level on his right shoulder, pointing straight forward; his hip satchel now holds"
             f" {SHELLS}. Figure 4, the flying trooper (second from the right): replace the pack on his back with"
             f" {FANPACK}; everything else about him stays (legs tucked, round helmet with ear flaps and one bone-white"
             " stripe, cyan-green flying goggles, control handles in his fists, the satchel of small round bombs). Same"
             " steel blue-grey paint, same rich ink-and-gouache finish. No text, no labels, no numbers, no flames, no"
             " smoke.")


def sheet_jobs():
    out = []
    for v in ("v1a", "v1b"):
        out.append({"name": f"lineup_{v}", "endpoint": ENDPOINT, "out": f"{OUT}/sheet/lineup_{v}.png",
                    "input": {"prompt": sheet_prompt(), "image_urls": [LINEUP, KF7],
                              "image_size": {"width": 3072, "height": 1280}, "output_format": "png",
                              "quality": "high"}})
    for v in ("v2a", "v2b"):
        out.append({"name": f"lineup_{v}", "endpoint": ENDPOINT, "out": f"{OUT}/sheet/lineup_{v}.png",
                    "input": {"prompt": SHEET_FIX, "image_urls": [f"@{OUT}/sheet/lineup_v1b.png"],
                              "image_size": {"width": 3072, "height": 1280}, "output_format": "png",
                              "quality": "high"}})
    return out


SHEET_BOX = {"bazooka": (60, 470, 600, 1156), "sniper": (590, 480, 1170, 1156), "flamer": (1175, 470, 1790, 1156),
             "jetpack": (1700, 390, 2190, 1000), "heavy": (2215, 240, 3045, 1156)}
ANCHOR_DIR = os.path.join("art-src", "cast2", "anchors")
CREAM = (244, 228, 201)


def _sheet_masks():
    import numpy as np
    from scipy import ndimage
    im = np.asarray(Image.open(os.path.join(ROOT, SHEET[1:])).convert("RGB")).astype(np.float32)
    bg = np.median(im[:200].reshape(-1, 3), axis=0)
    m = np.sqrt(((im - bg) ** 2).sum(2)) > 34
    m[1150:] = False
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    m = ndimage.binary_closing(m, np.ones((7, 7)))
    m = ndimage.binary_fill_holes(m)
    lab, _n = ndimage.label(m)
    return im, lab


def write_sheet_crops(force=False):
    import numpy as np
    from scipy import ndimage
    os.makedirs(os.path.join(ROOT, ANCHOR_DIR), exist_ok=True)
    im, lab = _sheet_masks()
    for kind, (x0, y0, x1, y1) in SHEET_BOX.items():
        out = os.path.join(ROOT, ANCHOR_DIR, f"{kind}_sheet.png")
        if os.path.exists(out) and not force:
            continue
        sub = lab[y0:y1, x0:x1]
        ids, cnt = np.unique(sub[sub > 0], return_counts=True)
        tot = np.asarray(ndimage.sum(np.ones_like(lab), lab, ids))
        mine = ids[(cnt > 0.02 * sub.size) & (cnt > 0.6 * tot)]
        m = ndimage.binary_dilation(np.isin(sub, mine), iterations=3)
        rgb = im[y0:y1, x0:x1].copy()
        rgb[~m] = CREAM
        fig = Image.fromarray(rgb.astype(np.uint8))
        bb = Image.fromarray((m * 255).astype(np.uint8)).getbbox()
        fig = fig.crop(bb)
        k = 0.88 * 1024 / max(fig.size)
        fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
        sq = Image.new("RGB", (1024, 1024), CREAM)
        sq.paste(fig, ((1024 - fig.width) // 2, (1024 - fig.height) // 2))
        sq.save(out)
        print("wrote", out)


ANCHOR = {"bazooka": ("bazooka_idle.gif", 0), "sniper": ("sniper_idle.gif", 0), "flamer": ("flamer_idle.gif", 0),
          "jetpack": ("jetpack_hover.gif", 0), "heavy": ("heavy_idle.gif", 0)}


def write_anchors(force=()):
    os.makedirs(os.path.join(ROOT, ANCHOR_DIR), exist_ok=True)
    for kind, (gif, i) in ANCHOR.items():
        src = os.path.join(ROOT, OUT, gif)
        out = os.path.join(ROOT, ANCHOR_DIR, f"{kind}.png")
        if not os.path.exists(src) or (os.path.exists(out) and kind not in force):
            continue
        fr = [f.convert("RGBA") for f in ImageSequence.Iterator(Image.open(src))][i]
        fig = fr.crop(fr.getbbox())
        k = 0.88 * 1024 / max(fig.size)
        fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
        sq = Image.new("RGBA", (1024, 1024), CREAM + (255,))
        sq.alpha_composite(fig, ((1024 - fig.width) // 2, (1024 - fig.height) // 2))
        sq.convert("RGB").save(out)
        print("wrote", out)


FIRST = "the FIRST reference image (the model sheet)"
SOLDIER = ("dented steel bucket helmet painted a muted steel blue-grey with ONE bone-white painted stripe down its"
           " middle, a matching steel blue-grey chest plate with one bone-white stripe, round brass goggles with"
           " glowing cyan-green lenses that hide his eyes over a dark masked face, charcoal-brown fatigues with rolled"
           " sleeves, dark leather webbing with pouches, brown gloves and heavy brown boots")
WHO = {
    "bazooka": f"the BAZOOKA TROOPER, figure 1 (far left) of {FIRST}: a stocky enemy soldier with a {SOLDIER},"
               f" carrying {STOVEPIPE.replace(' (no flare', ' (NO flare')}, and a bulging canvas satchel on his hip"
               f" holding {SHELLS}",
    "sniper": f"the SNIPER, figure 2 (second from the left) of {FIRST}: a lean enemy soldier in a soft PEAKED FIELD CAP"
              " (steel blue-grey with one bone-white stripe and a long stiff peak) instead of a helmet, round brass"
              " goggles with glowing cyan-green lenses under the peak over a dark masked face, a ragged sage-and-khaki"
              " camouflage-netting scarf draped around his neck and shoulders with tatters hanging down his back, a"
              " steel blue-grey chest plate, charcoal-brown fatigues, dark leather webbing with pouches, brown gloves"
              " and brown boots, carrying a very long cartoonized bolt-action rifle with a wooden stock and a big"
              " telescopic sight",
    "flamer": f"the FLAMETHROWER TROOPER, figure 3 (in the middle) of {FIRST}: a stocky enemy soldier with a {SOLDIER},"
              " a quilted fire-proof neck curtain hanging from the back of his helmet, a long rust-brown leather"
              " fire-proof apron down to his shins, big padded leather gauntlets, a BIG fuel tank strapped on his back"
              " (two tall round-topped olive-drab bottles side by side with brass bands and a brass valve wheel on"
              " top), and a thick dark rubber hose looping from the bottom of the tank to a long brass-and-gunmetal"
              " flame-gun wand with a perforated nozzle",
    "jetpack": f"the FLYING TROOPER, figure 4 (second from the right) of {FIRST}: a small enemy soldier in a rounded steel"
               " blue-grey helmet with ear flaps and one bone-white stripe, round brass flying goggles with glowing"
               " cyan-green lenses over a dark masked face, a brown leather flying jacket with a chest harness,"
               " charcoal-brown trousers, brown gloves and boots, a little satchel of three small round olive bombs"
               f" on his chest, two control handles held in his fists at his sides, and {FANPACK}",
    "heavy": f"the HEAVY GUNNER, figure 5 (far right) of {FIRST}: a HUGE barrel-chested enemy soldier with enormous"
             " arms, hands and boots, a big dented steel bucket helmet (steel blue-grey with one bone-white stripe),"
             " round brass goggles with glowing cyan-green lenses, a riveted steel FACE PLATE covering his mouth and"
             " jaw, a steel blue-grey chest plate with one bone-white stripe, charcoal-brown fatigues with rolled"
             " sleeves, brown gloves and heavy boots, carrying a big hand-held rotary machine gun (a cluster of six"
             " barrels, a boxy gunmetal body and a carry handle on top) at his hip in both hands, fed by a brass"
             " ammunition belt that loops from a big round ammunition drum on his back",
}
HOLD = {
    "bazooka": "the stovepipe gun resting level on his right shoulder and pointing straight forward, one hand on its"
               " pistol grip and the other steadying it, exactly as in the second reference image",
    "sniper": "the very long scoped rifle held level at waist height in both hands, pointing straight forward, its long"
              " barrel reaching far in front of him",
    "flamer": "the flame-gun wand held forward at waist height in both gauntleted hands, the nozzle pointing straight"
              " forward, the dark hose looping from the bottom of the tank on his back to the wand, exactly as in the"
              " second reference image",
    "heavy": "the big rotary machine gun held at his hip in both hands, pointing straight forward and level, the brass"
             " belt looping from the drum on his back to the gun, exactly as in the second reference image",
}
KIT = {"bazooka": "stovepipe gun", "sniper": "rifle", "flamer": "flame-gun wand", "heavy": "rotary gun",
       "jetpack": "control handles"}
HAT = {"bazooka": "helmet", "sniper": "cap", "flamer": "helmet", "heavy": "helmet", "jetpack": "helmet"}
SIDE = "Strict SIDE view (profile) facing RIGHT"
NO_STARS = " Draw NO stars, no swirls, no birds and nothing above his head (the game adds those)."
WALK = ("A full cycle of 8 different poses: frames 1 to 4 the right foot steps forward (contact, down, passing, up),"
        " frames 5 to 8 the left foot steps forward (contact, down, passing, up), with a clear gap between the legs")
FLAT = ("he lands flat on his back with his boots in the air, then lies there dazed, goggles askew; the last frame"
        " holds that pose. Gentle and funny: no blood, no wound")
NOFX = " No muzzle flash, no smoke, no fire, no projectile, no shell casings."
HOVER = ("hovering in mid-air with his legs tucked up under him (knees bent, boots together) and his fists gripping"
         " the two control handles at his sides")
NOAIR = " Nothing comes out of the fan cans: no air, no flame, no smoke, no motion lines."


def head(kind):
    return f"Using {WHO[kind]}, draw a hand-drawn cel animation: 8 frames. "


def lock_ref(kind):
    return (" The SECOND reference image is this very soldier cut from the model sheet and enlarged: draw EXACTLY him,"
            " with the same head and helmet size relative to the body, the same body proportions and build, the same"
            " gear in the same places and the same colours; only the pose changes as described.")


def lock(kind):
    return (" The SECOND reference image is an approved frame of this very soldier from the game: draw EXACTLY that"
            " sprite, with the same head and helmet size relative to the body, the same body proportions and build,"
            " the same limb thickness, the same boots, gloves and gear, the same line weight, level of detail and"
            " colours (the steel blue-grey paint exactly as in that image); only the pose changes.")


def common(kind):
    h, hold, kit, hat = head(kind), HOLD.get(kind, ""), KIT[kind], HAT[kind]
    drop = {"bazooka": "the stovepipe gun slides off his shoulder and drops out of the picture",
            "sniper": "the rifle flies out of his hands and out of the picture",
            "flamer": "the flame-gun wand drops out of his hands and dangles on its hose at his side"}.get(kind)
    P = {
        f"{kind}_idle": h + f"{SIDE}: a looping idle on the spot, standing with his feet planted apart in the same spot"
                      f" throughout, {hold}. A living stand: over the 8 frames he breathes, his chest and shoulders"
                      " rising (frames 1 to 4) and falling (frames 5 to 8), his head bobbing a tiny amount, his head"
                      " turning a little as he glances ahead and back, his free fingers flexing. Only small movements:"
                      " his feet never move and the whole figure stays the same size. A smooth loop.",
        f"{kind}_hurt": h + f"{SIDE}, feet planted in the same spot throughout. A quick comic flinch that plays once:"
                      f" frame 1 the ready stance, {hold}; frame 2 he is jolted backward by a hit: shoulders hunched up,"
                      f" head snapped back, mouth open in a yelp, his {hat} knocked slightly askew; frame 3 he leans"
                      " back on his heels, wincing; frame 4 he starts to straighten up; frames 5 to 8 he shakes it off"
                      f" and settles back into the ready stance of frame 1. He keeps hold of his {kit}. Gentle and"
                      " funny, no wound.",
    }
    if kind == "heavy":
        return P
    lose = (f"his {hat} pops off his head and flies up out of the picture (it is not drawn again after frame 2), and"
            f" {drop}" + (" (it is not drawn again)" if kind != "flamer" else ""))
    over = (f"his {hat} rammed down over his eyes so the goggles are hidden under its "
            f"{'peak' if hat == 'cap' else 'brim'} (only his chin shows below it)")
    P[f"{kind}_death"] = (h + f"{SIDE}. A comic slapstick knock-out that plays once and stays inside the frame: frame 1"
                          f" he is hit and jolts upright; frame 2 {lose}; frames 3 and 4 he spins half around with"
                          f" arms flailing and topples backward; frames 5 to 8 {FLAT}.")
    if kind != "flamer":
        P[f"{kind}_bonk"] = (h + f"{SIDE}. A comic stomp knock-out: he has just been stomped on the top of the head"
                             f" from above. Frame 1: he is squashed down, knees buckling, {over}, and {drop} (it is"
                             " not drawn again). Frame 2: he drops straight down. Frame 3: he lands sitting down hard"
                             " on his bottom on the ground, legs stretched out in front of him to the right, arms limp"
                             f" at his sides. Frames 4 to 8: he sits in that same place in the same pose, {over.split(' (')[0]},"
                             " dazed, his upper body wobbling slowly in a small circle from the waist (head swaying"
                             " back, to one side, forward, to the other side), a dizzy loop so that frame 8 leads"
                             " straight back into frame 4. His bottom and legs stay in the same spot on the ground from"
                             f" frame 3 on.{NO_STARS} Gentle and funny, no wound.")
    keep = {"bazooka": "His stovepipe gun is gone (not drawn); his satchel stays on his hip",
            "sniper": "His rifle is gone (not drawn); the netting scarf wraps around him",
            "flamer": "The big fuel tank is still strapped on his back and the hose is wrapped around him; the wand"
                      " is gone (not drawn)"}[kind]
    P[f"{kind}_tumble"] = (h + "He has been kicked and sent flying, drawn IN PLACE (the game moves him): curled up"
                           " into a tight round ball, knees pulled up to his chest, arms wrapped around his shins, chin"
                           f" tucked, his {hat} still on his head, tumbling head over heels. A seamless 8-frame loop of"
                           " exactly one full turn: the whole curled-up body rotates 45 degrees clockwise per frame"
                           " (frame 1 head at the top, frame 3 head at the right, frame 5 head at the bottom, frame 7"
                           " head at the left), staying exactly the same size and centred on the same point in every"
                           f" frame, so that frame 8 leads straight back into frame 1. {keep}. No motion lines, no"
                           f" dust,{NO_STARS[1:]}")
    return P


def prompts():
    P = {}
    for k in ("bazooka", "sniper", "flamer", "heavy"):
        P.update(common(k))
    h = head("bazooka")
    P["bazooka_walk"] = (h + f"{SIDE}: a looping walk cycle on the spot (treadmill walk, he stays centred and walks"
                         f" toward the right), a stocky waddling cartoon march, {HOLD['bazooka']}, the gun bobbing"
                         f" with his steps. {WALK}. A smooth loop.")
    P["bazooka_fire"] = (h + f"{SIDE}, his back foot kept planted in the same spot throughout. He fires the stovepipe"
                         f" gun from one knee, playing once. Frame 1: standing ready, {HOLD['bazooka']}. Frame 2: he"
                         " drops down onto one knee, his front foot forward. Frames 3 and 4: kneeling on one knee, he"
                         " aims the gun perfectly level and straight forward to the right, his goggles pressed to its"
                         " little sight, braced and leaning into it: a tense held pause (frames 3 and 4 almost the"
                         " same). Frame 5: the shot: the whole gun kicks back hard with recoil, his shoulders and"
                         " helmet jolt back and his body rocks back on his heel, mouth open. Frame 6: still rocked"
                         " back, the gun tipped up a little. Frame 7: he pushes himself back up off his knee. Frame 8:"
                         " standing ready again exactly as in frame 1. The gun is the same plain straight tube on"
                         " every frame." + NOFX + " No back-blast.")
    h = head("sniper")
    KNEEL = ("kneeling on his back knee with his front foot planted forward and his front elbow resting on his raised"
             " front knee, the very long rifle levelled perfectly straight forward to the right at the height of his"
             " eyes, the stock tucked into his shoulder and his goggles pressed to the telescopic sight")
    P["sniper_aim"] = (h + f"{SIDE}: a HELD kneeling aim, looping on the spot. In ALL 8 frames he is {KNEEL}. He never"
                       " moves the rifle: the barrel stays perfectly level and in exactly the same place on every"
                       " frame. The only changes are tiny: his back and shoulders rise and fall a little as he"
                       " breathes, and the tatters of his netting scarf stir in the breeze. His knee and feet never"
                       " move. A smooth loop." + NOFX)
    P["sniper_fire"] = (h + f"{SIDE}. One sharp shot that plays once, {KNEEL}, exactly as in the THIRD reference image."
                        " Frame 1: the held aim. Frame 2: the shot: the rifle kicks back sharply into his shoulder and"
                        " the barrel jumps up, his shoulders, head and cap jolt back. Frame 3: the barrel still tipped"
                        " up a little. Frame 4: the barrel comes back down to level. Frame 5: his rear hand pulls the"
                        " rifle bolt back. Frame 6: he pushes the bolt forward again. Frames 7 and 8: the held aim"
                        " exactly as in frame 1. His knee and feet stay in the same spot on every frame." + NOFX)
    h = head("flamer")
    P["flamer_walk"] = (h + f"{SIDE}: a looping walk cycle on the spot (treadmill walk, he stays centred and walks"
                        f" toward the right), a heavy, waddling cartoon march, {HOLD['flamer']}, the big fuel tank on"
                        f" his back bobbing with his steps and the apron swinging. {WALK}. A smooth loop.")
    P["flamer_spray"] = (h + f"{SIDE}, feet planted wide in the same spot throughout: a HELD spraying pose, looping. In"
                         " all 8 frames he leans forward into it, front knee bent, the flame-gun wand thrust forward"
                         " at waist height in both hands, held level and pointing straight forward to the right, the"
                         " nozzle at the far right. The wand and the dark hose shake and judder with the pressure from"
                         " frame to frame (small jerks of the nozzle up and down), his arms and shoulders vibrate and"
                         " the apron flaps a little; his feet and the fuel tank stay in place. Do NOT draw any flame,"
                         " fire, smoke or spray coming out of the nozzle: the nozzle is empty. A smooth loop.")
    P["flamer_bonk"] = (h + f"{SIDE}. A comic stomp stun: he has just been stomped on the top of the head from above."
                        " Frame 1: he is squashed down, knees buckling, his helmet rammed down over his eyes so the"
                        " goggles are hidden under its brim, the flame-gun wand dropping from his hands to dangle on"
                        " its hose. Frame 2: he folds forward. Frame 3: he lands kneeling on both knees, bent double"
                        " forward over his knees with his head hanging low in front, so that the BIG fuel tank on his"
                        " back is now on top, the highest and most visible part of him, clearly exposed. Frames 4 to"
                        " 8: he stays kneeling and bent double in that same place, dazed, his head and arms wobbling"
                        " slowly from side to side and the fuel tank rocking a little on his back, a dizzy loop so"
                        " that frame 8 leads straight back into frame 4. The wand hangs on its hose at his side. His"
                        f" knees stay in the same spot on the ground from frame 3 on.{NO_STARS} Gentle and funny.")
    h = head("jetpack")
    P["jetpack_hover"] = (h + f"{SIDE}: a looping hover on the spot, {HOVER}, exactly as in the second reference image."
                          " Over the 8 frames he bobs gently: in frames 1 to 4 his whole body rises a little, in"
                          " frames 5 to 8 it sinks back, his boots and the bomb satchel swinging a little behind the"
                          " motion; the fan pack stays strapped to his back in exactly the same place on his body."
                          f"{NOAIR} The same size on every frame. A smooth loop.")
    P["jetpack_hurt"] = (h + f"{SIDE}, {HOVER}. A quick comic flinch in mid-air that plays once: frame 1 the hover;"
                         " frame 2 he is jolted backward by a hit: shoulders hunched up, head snapped back, mouth"
                         " open in a yelp, helmet knocked slightly askew, his legs kicking out; frame 3 he tilts back,"
                         " wincing; frame 4 he starts to right himself; frames 5 to 8 he settles back into the hover"
                         f" of frame 1. He stays in the same place in the frame.{NOAIR} Gentle and funny, no wound.")
    P["jetpack_death"] = (h + f"{SIDE}. A comic knock-out in mid-air, drawn IN PLACE (the game makes him fall), that"
                          f" plays once and stays inside the frame: frame 1 {HOVER}; frame 2 he is jolted by a hit,"
                          " goggles knocked askew, helmet tipped, arms flung up, the control handles let go; frames 3"
                          " and 4 he tips backward, arms and legs flailing; frames 5 to 8 he goes limp, slumped with"
                          " his head lolling, arms and legs dangling loosely, dazed, the fan pack still on his back;"
                          f" the last frame holds that pose.{NOAIR} Gentle and funny: no blood, no wound.")
    P["jetpack_drop"] = (h + f"{SIDE}, {HOVER}, staying in the same place throughout. He drops a small bomb, playing"
                         " once. Frame 1: the hover, both fists on the control handles. Frame 2: his front hand lets go"
                         " and plucks one small round bomb from the satchel on his chest. Frame 3: he holds the bomb"
                         " up at his shoulder, leaning back a little. Frame 4: the toss: he leans forward and swings"
                         " that arm down and forward, his hand low in front of his knees, open and EMPTY, the bomb"
                         " already gone. Frames 5 to 8: he swings back and settles into the hover of frame 1, the fist"
                         f" back on its handle. No bomb is drawn after frame 3, and the satchel keeps its bombs.{NOAIR}")
    P["jetpack_spin"] = (h + "Out of control, drawn IN PLACE (the game moves him): his fan pack has failed and he"
                         " spins round and round in mid-air, head over heels, arms and legs flailing wildly, goggles"
                         " askew, mouth wide open in a yell, the fan pack still strapped on his back. A seamless"
                         " 8-frame loop of exactly one full turn: the whole body rotates 45 degrees clockwise per"
                         " frame (frame 1 head at the top, frame 3 head at the right, frame 5 head at the bottom, frame"
                         " 7 head at the left), staying exactly the same size and centred on the same point in every"
                         " frame, so that frame 8 leads straight back into frame 1. No smoke, no flame, no sparks, no"
                         " motion lines.")
    h = head("heavy")
    P["heavy_walk"] = (h + f"{SIDE}: a looping walk cycle on the spot (treadmill walk, he stays centred and walks"
                       " toward the right), a slow, ponderous, heavy stomping march, his huge body swaying from side"
                       f" to side, {HOLD['heavy']}, the drum on his back bouncing with each step. {WALK}. A smooth loop.")
    BRACE = ("braced with his feet planted wide, leaning back a little against the recoil, the rotary gun held at his"
             " hip and pointing straight forward to the right, level")
    P["heavy_fire"] = (h + f"{SIDE}, feet planted wide in the same spot throughout: firing, a HELD juddering loop. In"
                       f" all 8 frames he is {BRACE}; the cluster of barrels is a spinning blur (drawn with a few"
                       " curved smear lines around the barrels), and the gun judders back and forth with recoil, his"
                       " shoulders, belly and arms shaking, the brass ammunition belt jumping and jiggling. His feet"
                       " and the drum on his back stay in place." + NOFX + " A smooth loop.")
    P["heavy_spinup"] = (h + f"{SIDE}, feet planted in the same spot throughout: spinning up the rotary gun, playing"
                         f" once. Frame 1: standing ready, {HOLD['heavy']}. Frames 2 and 3: he plants his feet wider"
                         " and braces, leaning back a little, gripping the gun hard, the barrel cluster starting to"
                         " turn. Frames 4 to 6: the barrels turn faster and start to blur, a couple of curved smear"
                         " lines appear around them, the gun begins to shudder in his hands. Frames 7 and 8: the"
                         f" barrels are a full spinning blur with smear lines and he is {BRACE}, exactly the pose of"
                         " the THIRD reference image." + NOFX)
    P["heavy_vent"] = (h + f"{SIDE}, feet planted in the same spot throughout: his gun has overheated, a looping rest."
                       " In all 8 frames the rotary gun hangs LOWERED in his hands, its barrels tipped down toward the"
                       " ground in front of his boots, and he pants heavily: his huge shoulders and chest heave up"
                       " (frames 1 to 4) and down (frames 5 to 8), his head drooping a little, worn out. Do NOT draw"
                       " any steam, smoke or glow (the game adds it). A smooth loop.")
    P["heavy_bonk"] = (h + f"{SIDE}. Stomped on the top of the head, he is staggered but stays on his feet. Frame 1: he"
                       " is squashed down, knees buckling, his helmet knocked crooked and tipped down over one goggle."
                       " Frames 2 and 3: he staggers one heavy step backward (to the left), arms flung out, the gun"
                       " swinging up in one hand. Frames 4 to 8: he stands swaying dizzily on that spot with the"
                       " helmet still askew, the gun hanging low in his hands, his upper body wobbling slowly in a"
                       " small circle, a dizzy loop so that frame 8 leads straight back into frame 4. He does NOT fall"
                       f" and does NOT sit down.{NO_STARS} Gentle and funny.")
    P["heavy_death"] = (h + f"{SIDE}. He topples like a felled tree, playing once and staying inside the frame: frame 1"
                        " he is hit and jolts upright, the gun dropping out of his hands; frame 2 he stands stiff as a"
                        " plank, swaying, his helmet sliding back; frames 3 and 4 he tips over backward, perfectly"
                        " stiff and straight, like a falling tree; frame 5 he lands flat on his back with a big"
                        " bounce; frames 6 to 8 he lies flat on his back, stiff, boots in the air, dazed; the last"
                        " frame holds that pose. Gentle and funny: no blood, no wound.")
    return P


REF = {f"{k}_{a}" for k, a in REF_ANIM.items()}
THIRD = {"sniper_fire": ("sniper_aim.gif", 0), "heavy_spinup": ("heavy_fire.gif", 0)}


def third_ref(name):
    gif, i = THIRD[name]
    out = os.path.join(ANCHOR_DIR, f"{name}_third.png")
    src = os.path.join(ROOT, OUT, gif)
    if os.path.exists(src) and not os.path.exists(os.path.join(ROOT, out)):
        fr = [f.convert("RGBA") for f in ImageSequence.Iterator(Image.open(src))][i]
        fig = fr.crop(fr.getbbox())
        k = 0.88 * 1024 / max(fig.size)
        fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
        sq = Image.new("RGBA", (1024, 1024), CREAM + (255,))
        sq.alpha_composite(fig, ((1024 - fig.width) // 2, (1024 - fig.height) // 2))
        sq.convert("RGB").save(os.path.join(ROOT, out))
    return "@" + out


def job(name, prompt, refs, size=832, frames=8, fmt="gif", quality="medium", out=None):
    inp = {"prompt": prompt, "image_urls": list(refs), "image_size": {"width": size, "height": size},
           "background": "transparent", "output_format": fmt, "quality": quality}
    if frames > 1:
        inp.update({"frame_count": frames, "frame_duration_ms": 90})
    ext = "png" if frames == 1 else fmt
    return {"name": name, "endpoint": ENDPOINT, "out": out or f"{OUT}/{name}.{ext}", "input": inp}


THIRD_LINE = (" The THIRD reference image is an approved frame of this very soldier from another of his animations:"
              " match that pose exactly where the description says so.")


def anim_job(name, p, out=None):
    kind = name.split("_")[0]
    t = TAIL + READ + CLEAN + PAINT
    if name in REF:
        return job(name, p + lock_ref(kind) + t, [SHEET, "@" + os.path.join(ANCHOR_DIR, f"{kind}_sheet.png")], out=out)
    refs = [SHEET, "@" + os.path.join(ANCHOR_DIR, f"{kind}.png")]
    extra = ""
    if name in THIRD:
        refs.append(third_ref(name))
        extra = THIRD_LINE
    return job(name, p + lock(kind) + extra + t, refs, out=out)


def ref_jobs():
    P = prompts()
    return [anim_job(n, P[n]) for n in sorted(REF)]


def anims_jobs():
    P = prompts()
    return [anim_job(n, p) for n, p in P.items() if n not in REF]


FIX = {
    "sniper_death": ("v2", " CONTINUITY: once the cap has flown off in frame 2 it is gone for good. In frames 3 to 8 he"
                           " is bare-headed: his round head with only the goggles strapped around it, no cap, no hood,"
                           " no hat and no helmet of any kind on or near his head; the netting scarf stays around his"
                           " neck and shoulders."),
    "flamer_walk": ("v2", " PROPORTIONS: keep his helmet exactly as small and his legs exactly as long as in the second"
                          " reference; he walks tall and upright with only a slight bend at the knee, not crouched,"
                          " his helmet top at the same height above the ground as in the second reference."),
    "flamer_spray": ("v2", " PROPORTIONS: keep his helmet exactly as small and his legs exactly as long as in the second"
                           " reference; he is braced but stands tall, knees only slightly bent, his helmet top at the"
                           " same height above the ground as in the second reference."),
    "heavy_fire": ("v2", " PROPORTIONS: keep his helmet exactly as small and his legs exactly as long as in the second"
                         " reference; he is braced but stands tall, knees only slightly bent, his helmet top at the"
                         " same height above the ground as in the second reference."),
}


def fix_jobs():
    P = prompts()
    return [anim_job(n, P[n] + extra, out=f"{OUT}/{n}_{suf}.gif") for n, (suf, extra) in FIX.items()]


PROP_TAIL = (" Drawn as a hand-inked animation cel prop in the same style as the reference: brush-pen ink outlines of"
             " varying weight in deep indigo-brown, opaque gouache colours with crisp shadow shapes, warm coral light"
             " from the upper right and cool teal shadow, lovingly drawn wear (dents, rivets, chipped paint). Strict"
             " side view, as in a side-scrolling game. Only this object, centred with a little margin: no ground, no"
             " cast shadow, no people, no text, no numbers. Transparent background.")
PROPS = {
    "proj_rocket": ("A single fat, blunt, finless SHELL for a recoilless gun, like an oversized slow cannon round, lying"
                    " horizontally and pointing RIGHT: a stubby olive-drab steel cylinder about two and a half times as"
                    " long as it is wide, with a ROUNDED BLUNT brass nose cap on the right end, a FLAT base on the left"
                    " end with a brass driving band, one bone-white painted band around its middle and a few rivets."
                    " No fins, no cone, no point, no nozzle, no flame, no smoke, no motion lines.", (1024, 512)),
    "proj_bomblet": ("A single small round cartoon bomb, the size of a fist: a round dark iron ball with a short brass"
                     " fuse cap on top, a hot coral-pink painted band around its middle and a few rivets. No fins, no"
                     " flame, no sparks, no smoke.", (512, 512)),
}


def prop_jobs():
    return [job(n, p + PROP_TAIL, [SHEET], size=None, frames=1, fmt="png") | {"input": {
        "prompt": p + PROP_TAIL, "image_urls": [SHEET], "image_size": {"width": w, "height": hh},
        "background": "transparent", "output_format": "png", "quality": "high"}} for n, (p, (w, hh)) in PROPS.items()]


HOOD_DIR = f"{OUT}/hood"
HOOD_SRC = {"sniper_idle": "sniper_idle.gif", "sniper_aim": "sniper_aim.gif", "sniper_fire": "sniper_fire.gif",
            "sniper_hurt": "sniper_hurt.gif", "sniper_death": "sniper_death_v2.gif", "sniper_bonk": "sniper_bonk.gif",
            "sniper_tumble": "sniper_tumble.gif"}
HOOD_CELL = 768
HOOD_REF = f"{HOOD_DIR}/ref_helmet.png"
HOOD = ("The FIRST image is EIGHT separate animation frames of one cartoon soldier, a sniper, laid out in a grid of two"
        " rows of four (left to right, top row first), each frame its own square picture of the same soldier. Edit"
        " ONLY his headwear and the cloth over his face, in every one of the eight frames, and keep EVERYTHING else"
        " exactly as it is, pixel for pixel: the grid, the place, size and pose of the soldier in each square, his"
        " rifle, his cape, his body, hands, boots, colours and line work. The change: his peaked field cap is gone"
        " completely. Instead he wears a plain ROUND riveted steel BUCKET HELMET with a short, even brim all round (no"
        " peak, no neck flare, no brow step), painted steel blue-grey with one bone-white stripe, exactly like the"
        " helmet of the soldier in the SECOND reference image, and over it a RAGGED GHILLIE HOOD made of the same"
        " tattered sand-and-olive netting and burlap strips as his cape: the hood drapes over the top and back of the"
        " helmet and hangs in short ragged strips at the sides and back of his head onto his shoulders, joining his"
        " cape; the helmet's brim and his round brass goggles with glowing cyan-green lenses show clearly at the front"
        " under the hood's edge. His face below the goggles is covered by a plain SLATE-GREY cloth wrap with a visible"
        " edge at his neck (not dark brown, not black). The new headwear keeps the head's size: the hood's top is no"
        " higher than a hand's width above where the cap's top was. Keep the rendering exactly as in the image: rich"
        " hand-drawn ink-and-gouache animation cels, brush-pen ink outlines in deep indigo-brown. No peaked cap, no"
        " visor, no badge, no insignia, no emblem, no text, no numbers anywhere. Transparent background.")
HOOD_NOTE = {
    "sniper_hurt": " In the frames where his head jolts back, the helmet and hood jolt with it and stay on.",
    "sniper_death": (" In this fall the helmet and the hood STAY ON HIS HEAD in every frame: nothing flies off, there"
                     " is no cap or hat anywhere in the air or on the ground."),
    "sniper_bonk": " The helmet and hood sit a little askew on his dazed head.",
    "sniper_tumble": (" He is curled up in a ball and turning: his helmet and hood stay on his head, curled in with him;"
                      " there is no cap or hat flying round the ball."),
}


def hood_grids(force=False):
    os.makedirs(os.path.join(ROOT, HOOD_DIR), exist_ok=True)
    for name, fn in HOOD_SRC.items():
        out = os.path.join(ROOT, HOOD_DIR, f"{name}_grid.png")
        if os.path.exists(out) and not force:
            continue
        frs = [f.convert("RGBA") for f in ImageSequence.Iterator(Image.open(os.path.join(ROOT, OUT, fn)))]
        g = Image.new("RGBA", (4 * HOOD_CELL, 2 * HOOD_CELL), CREAM + (255,))
        for i, f in enumerate(frs[:8]):
            g.alpha_composite(f.resize((HOOD_CELL, HOOD_CELL), Image.LANCZOS),
                              ((i % 4) * HOOD_CELL, (i // 4) * HOOD_CELL))
        g.convert("RGB").save(out)
        print("wrote", out)
    out = os.path.join(ROOT, HOOD_REF)
    if not os.path.exists(out) or force:
        d = json.load(open(os.path.join(ROOT, "src", "data", "atlas", "enemies.json")))
        a = d["anims"]["rifleman.idle"]
        x, y, w, h, _ox, _oy = a["frames"][0]
        sh = Image.open(os.path.join(ROOT, "public", "assets", "atlas", f"{a['sheet']}.webp")).convert("RGBA")
        fig = sh.crop((x, y, x + w, y + h))
        k = 0.88 * 1024 / max(fig.size)
        fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
        sq = Image.new("RGBA", (1024, 1024), CREAM + (255,))
        sq.alpha_composite(fig, ((1024 - fig.width) // 2, (1024 - fig.height) // 2))
        sq.convert("RGB").save(out)
        print("wrote", out)


def hood_jobs():
    return [{"name": f"cast2_{name}_hood", "endpoint": ENDPOINT, "out": f"{HOOD_DIR}/{name}_hood.png",
             "input": {"prompt": HOOD + HOOD_NOTE.get(name, ""),
                       "image_urls": [f"@{HOOD_DIR}/{name}_grid.png", f"@{HOOD_REF}"],
                       "image_size": {"width": 4 * HOOD_CELL, "height": 2 * HOOD_CELL},
                       "background": "transparent", "output_format": "png", "quality": "high"}}
            for name in HOOD_SRC]


def main():
    write_sheet_crops(force="--crops" in sys.argv)
    write_anchors(force=tuple(a.split("=")[1].split(",") for a in sys.argv if a.startswith("--anchor="))[0]
                  if any(a.startswith("--anchor=") for a in sys.argv) else ())
    hood_grids()
    os.makedirs(os.path.join(ROOT, "tools", "specs"), exist_ok=True)
    groups = {"cast2_sheet": sheet_jobs(), "cast2_ref": ref_jobs(), "cast2_anims": anims_jobs(),
              "cast2_fix": fix_jobs(), "cast2_props": prop_jobs(), "cast2_hood": hood_jobs()}
    for name, jobs in groups.items():
        with open(os.path.join(ROOT, "tools", "specs", f"{name}.json"), "w") as f:
            json.dump(jobs, f, indent=1)
        print(f"tools/specs/{name}.json: {len(jobs)} jobs")


L2_OUT = "art-src/l2/cast"
L2_KF = "@concept/12-canyon-convoy-keyframe.png"
L2_SHEET_SRC = f"{L2_OUT}/sheet"
L2_ARMY = ("the same scrappy army as the soldiers in the FIRST reference image (a model sheet): the same chunky squat"
           " cartoon build about three heads tall with oversized hands, boots and gear, dented steel bucket helmets"
           " painted a muted, slightly worn steel blue-grey (about #5d6a7c) with ONE bone-white painted stripe down the"
           " middle, round brass goggles with glowing cyan-green lenses over dark masked faces, charcoal-brown fatigues,"
           " dark leather webbing, brown gloves and heavy brown boots; NO oxide red or orange paint anywhere. Here they"
           " are DRESSED FOR THE DESERT like the soldiers in the SECOND reference image (a canyon painting): a dusty"
           " sand-khaki scarf wrapped round the neck and pulled up over the lower face under the goggles, a short"
           " sand-khaki canvas cape over the shoulders reaching the waist, canvas gaiters over the boots")
L2_FIG = {
    "mortar": ("MORTAR TROOPER: a stocky soldier KNEELING on his right knee, his left foot planted in front, both hands"
               " resting on a short, fat, stubby MORTAR TUBE that stands on a square steel baseplate on the ground just"
               " in front of his knees, angled up steeply (about 70 degrees) towards the upper right, held up by a small"
               " two-legged stand; a canvas bag holding three blunt round-nosed shells on the ground behind his heel."
               " Beside him, as a SEPARATE object to his right with a clear gap: HIS LOW WALL, a short wall of four"
               " stacked cut sandstone blocks with two fat sandbags on top, twice as wide as it is tall, its top at the"
               " height of his chest when he kneels"),
    "pillbox": ("PILLBOX: a low, squat bunker of stacked fat sandbags held in by heavy timber beams and corner posts,"
                " a little more than twice as wide as it is tall, with a perfectly FLAT roof of thick timber planks"
                " whose top edge is one straight, level line (nothing stands on the roof), seen very slightly from above"
                " so the roof's top shows as a thin strip of planks with a square timber trapdoor hatch set flush into"
                " it, with an iron ring; a long, narrow, dark horizontal firing slit framed by timber across the right"
                " half of the front wall at about two thirds of its height, the dark steel barrel of a machine gun"
                " poking out of the slit and pointing straight to the right, and a pair of glowing cyan-green goggle"
                " lenses glinting in the darkness of the slit; a few sandbags slumped at its foot"),
    "biker": ("BIKER: a sturdy old army MOTORCYCLE WITH A SIDECAR on the near side (the sidecar is on OUR side, in front"
              " of the bike), riding to the right, about three times as long as a soldier is tall: the bike and the"
              " sidecar's boat-shaped tub painted steel blue-grey with one bone-white stripe, a leather saddle, wide"
              " handlebars, a fat fuel tank, a short exhaust pipe, a spare canvas bag strapped on the back; ALL THREE"
              " WHEELS fully visible (the rear wheel, the front wheel, and the sidecar's wheel under the middle of the"
              " tub), each a chunky knobbly dark tyre on a plain pressed-steel DISC wheel (no spokes), with plain"
              " mudguards arcing over them. The RIDER sits in the saddle hunched over the handlebars, his long sand"
              " scarf streaming out behind him; the GUNNER sits in the sidecar tub, seen from the chest up, gripping a"
              " small machine gun on a swivel post at the front of the tub, pointing forward"),
}
L2_STYLE = ("Draw it in EXACTLY the rendering style of the reference images: rich hand-drawn ink-and-gouache animation"
            " art. Confident brush-pen ink outlines of varying weight in deep indigo-brown (never pure black), opaque"
            " gouache cel colours with crisp shadow shapes and a thin warm coral rim light, a faint dry-brush grain"
            " inside the colour shapes, lots of lovingly drawn small detail (stitching, straps, buckles, canvas folds,"
            " rivets, dents, scuffs, worn paint, dust), in the spirit of richly detailed 1990s arcade run-and-gun art"
            " but drawn as high-resolution ink-and-gouache animation cels, not pixel art, not flat vector art. Comic"
            " and slapstick, not grim.")


def l2_sheet_prompt():
    figs = " ".join(f"({i + 1}) {L2_FIG[k]}." for i, k in enumerate(("mortar", "pillbox", "biker")))
    return ("A cast model sheet of THREE NEW enemies for an original hand-drawn 2D run-and-gun arcade game set in a"
            f" painted desert canyon, on plain warm off-white paper. They belong to {L2_ARMY}. Three separate items in"
            " a row with wide gaps between them, each in STRICT SIDE VIEW (profile) facing RIGHT, all drawn at the"
            " same scale and standing on one thin pencil ground line. Left to right:"
            f" {figs} {L2_STYLE} Use the reference images for the army's look, the desert dress and the finish only;"
            " do not copy their poses. No muzzle flashes, no flames, no smoke, no dust clouds, no bullets, no text, no"
            " labels, no numbers, no tick marks, no logos, no insignia, no emblems, no flags, no radios, no antennas,"
            " no headsets, no lamps, no animals, no background scenery.")


L2_SHEET_V2 = ("Redraw this paste-up as a finished, clean cast model sheet on plain warm off-white paper. The FIRST image"
               " is a rough paste-up made TO EXACT SCALE: keep the size, the position and the ground line of every"
               " object exactly as laid out, so each one keeps its outer width and height. The soldier at the far left"
               " is the scale ruler (an ordinary soldier of the same army): keep him exactly as he is. Some objects were"
               " crudely stretched to their exact size: redraw them properly at that size, with natural, unstretched"
               " detail, in the rich ink-and-gouache finish of the SECOND image (the earlier sheet they were cut from),"
               " keeping their designs, colours and desert dress. Left to right after the ruler:"
               " (1) the MORTAR TROOPER kneeling behind his stubby mortar tube, exactly as he is."
               " (2) HIS LOW WALL, a separate object: a long, low wall of cut sandstone blocks, four blocks long and two"
               " blocks high, topped with a row of fat sandbags, exactly as wide and as tall as its stretched outline."
               " (3) the PILLBOX, filling its outline: a long, low, heavy bunker with more rows and columns of stacked"
               " fat sandbags held in by thick timber corner posts and beams; a perfectly FLAT roof of thick timber"
               " planks whose top edge is ONE straight, level line at the same height along its whole length, seen only"
               " very slightly from above so the roof's top is a THIN strip of planks with a flush square trapdoor"
               " hatch with an iron ring set into it left of centre; a long, narrow firing slit framed in timber across"
               " the right half of the front wall at two thirds of its height, the dark barrel of a machine gun poking"
               " out of it and pointing straight right; the glowing goggles in the dark of the slit belong to an"
               " ordinary-size soldier, as small as the ruler soldier's goggles."
               " (4) the BIKER, filling its outline: it is the MACHINE that is longer, not the people: a long, sturdy"
               " army motorcycle with the sidecar on our side, with a long frame and wheelbase, a long boat-shaped"
               " sidecar tub and three big chunky wheels; the sidecar's wheel sits under the middle of the tub, halfway"
               " between the bike's rear and front wheels, so all three wheels are separate and fully visible, each a"
               " knobbly dark tyre on a plain pressed-steel disc wheel; the rider and the gunner are ordinary soldiers"
               " exactly as big as the ruler soldier (the same helmet size), the rider sitting up in the saddle with his"
               " helmet at the top of the outline, the gunner in the tub behind his small swivel machine gun, both"
               " with streaming sand scarves."
               " Everything in STRICT SIDE VIEW facing right, standing on the one thin pencil ground line. No muzzle"
               " flashes, no smoke, no dust clouds, no bullets, no text, no labels, no numbers, no insignia, no flags,"
               " no radios, no antennas, no lamps, no animals, no background scenery.")


def l2_sheet_jobs():
    v1 = [{"name": f"l2_lineup_{v}", "endpoint": ENDPOINT, "out": f"{L2_SHEET_SRC}/lineup_{v}.png",
           "input": {"prompt": l2_sheet_prompt(), "image_urls": [SHEET, L2_KF],
                     "image_size": {"width": 3072, "height": 1280}, "output_format": "png", "quality": "high"}}
          for v in ("v1a", "v1b")]
    v2 = [{"name": f"l2_lineup_{v}", "endpoint": ENDPOINT, "out": f"{L2_SHEET_SRC}/lineup_{v}.png",
           "input": {"prompt": L2_SHEET_V2, "image_urls": [f"@{L2_SHEET_SRC}/pasteup_v2.png",
                                                           f"@{L2_SHEET_SRC}/lineup_v1b.png"],
                     "image_size": {"width": 3072, "height": 1280}, "output_format": "png", "quality": "high"}}
          for v in ("v2a", "v2b")]
    return v1 + v2


L2_SHEET = "@art-src/l2/cast/sheet/lineup_v2b.png"
L2_ANCHOR_DIR = os.path.join("art-src", "l2", "cast", "anchors")
L2_SHEET_BOX = {"mortar": (370, 800, 749, 1131), "wall": (750, 900, 1195, 1131),
                "pillbox": (1236, 740, 2126, 1131), "biker": (2174, 650, 3017, 1131)}
L2_ANCHOR = {"mortar": ("mortar_idle.gif", 0), "pillbox": ("anchors/pillbox_sheet.png", 0)}
L2_RETIRED = ("biker",)


def l2_square(img, out, bg=CREAM, fill=0.88):
    fig = img.crop(img.getbbox())
    k = fill * 1024 / max(fig.size)
    fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
    sq = Image.new("RGBA", (1024, 1024), bg + (255,))
    sq.alpha_composite(fig, ((1024 - fig.width) // 2, (1024 - fig.height) // 2))
    sq.convert("RGB").save(out)
    print("wrote", out)


def l2_write_crops(force=False, sheet=None, boxes=None, adir=None):
    import numpy as np
    from scipy import ndimage
    sheet, boxes, adir = sheet or L2_SHEET, boxes or L2_SHEET_BOX, adir or L2_ANCHOR_DIR
    src = os.path.join(ROOT, sheet[1:])
    if not os.path.exists(src) or not boxes:
        return
    os.makedirs(os.path.join(ROOT, adir), exist_ok=True)
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    bg = np.median(a[:200].reshape(-1, 3), axis=0)
    for name, (x0, y0, x1, y1) in boxes.items():
        out = os.path.join(ROOT, adir, f"{name}_sheet.png")
        if (os.path.exists(out) and not force) or (adir == L2_ANCHOR_DIR and name in L2_RETIRED):
            continue
        sub = a[y0:y1, x0:x1]
        m = np.sqrt(((sub - bg) ** 2).sum(2)) > 34
        m = ndimage.binary_opening(m, np.ones((3, 3)))
        m = ndimage.binary_closing(m, np.ones((7, 7)))
        m = ndimage.binary_fill_holes(m)
        lab, n = ndimage.label(m)
        if n:
            ar = ndimage.sum(m, lab, range(1, n + 1))
            m = np.isin(lab, 1 + np.nonzero(ar > 0.02 * ar.max())[0])
        m = ndimage.binary_dilation(m, iterations=3)
        rgba = np.dstack([sub.astype(np.uint8), (m * 255).astype(np.uint8)])
        l2_square(Image.fromarray(rgba), out)


def l2_write_anchors(force=()):
    os.makedirs(os.path.join(ROOT, L2_ANCHOR_DIR), exist_ok=True)
    for kind, (fn, i) in L2_ANCHOR.items():
        src = os.path.join(ROOT, L2_OUT, fn)
        out = os.path.join(ROOT, L2_ANCHOR_DIR, f"{kind}.png")
        if not os.path.exists(src) or (os.path.exists(out) and kind not in force):
            continue
        fr = [f.convert("RGBA") for f in ImageSequence.Iterator(Image.open(src))][i]
        l2_square(fr, out)


L2_TAIL = (" Rendered exactly like the reference images: rich hand-drawn ink-and-gouache animation cel, confident"
           " brush-pen ink outlines of varying weight in deep indigo-brown (never pure black), opaque gouache colours"
           " with crisp shadow shapes and a thin warm coral rim light, lots of lovingly drawn wear and dust, chunky"
           " squat cartoon soldiers about three heads tall. Exactly the same design, proportions, colours, gear and size"
           " on every frame, at the same scale across all frames, with the small details in the same places. The whole"
           " subject fits inside the frame with a little margin, its lowest point near the bottom. Nothing else: no"
           " ground, no cast shadow, no other characters, no muzzle flash, no bullets, no smoke, no dust clouds, no"
           " sparks, no motion lines, no text. Transparent background.")
L2_READ = (" It must read instantly when shrunk to a tiny game sprite: a bold, continuous dark outline around the whole"
           " silhouette, clear shapes kept apart, big clean areas of the identifying colours.")
L2_CLEAN = " No insignia, no emblems, no flags, no radios, no antennas, no headsets, no lamps, no numbers, no lettering."
L2_PAINT = (" All painted steel (helmets, the motorbike, the sidecar) is a muted, slightly worn steel blue-grey (about"
            " #5d6a7c) with deeper indigo shadows and one bone-white stripe, exactly as in the reference images; there"
            " is NO red or orange paint anywhere.")
L2_FIRST = "the FIRST reference image (the model sheet)"
L2_TROOPER = ("steel blue-grey bucket helmet with one bone-white stripe, round brass goggles with glowing cyan-green"
              " lenses over a dark masked face, a dusty sand-khaki scarf wrapped up over his lower face, a short"
              " sand-khaki canvas cape over his shoulders, charcoal-brown fatigues, leather webbing with pouches,"
              " canvas gaiters, brown gloves and boots")
L2_WHO = {
    "mortar": (f"the MORTAR TROOPER of {L2_FIRST}: a stocky enemy soldier KNEELING on his right knee, with a"
               f" {L2_TROOPER}, and his short, fat, stubby MORTAR TUBE (dark gunmetal with two bands) standing on its"
               " square steel baseplate on the ground just in front of his knees, angled steeply up to the upper"
               " right on its small two-legged stand, and his canvas bag of three blunt round-nosed shells on the"
               " ground behind his heel. His low wall is NOT drawn (the game draws it in front of him)"),
    "pillbox": (f"the PILLBOX of {L2_FIRST}: a long, low, heavy bunker of stacked fat sandbags held in by thick"
                " timber corner posts and beams, with a perfectly FLAT roof of thick timber planks whose top edge is"
                " one straight level line, a flush square trapdoor hatch with an iron ring set into the roof left of"
                " centre, and a long, narrow firing slit framed in timber across the right half of the front wall"
                " with the dark barrel of a machine gun poking out of it to the right and a pair of glowing cyan-green"
                " goggles glinting in the dark of the slit"),
    "biker": (f"the BIKER of {L2_FIRST}: a long, sturdy army motorcycle with a SIDECAR on our side, painted steel"
              " blue-grey with one bone-white stripe on the tank and on the boat-shaped sidecar tub, three big chunky"
              " wheels (rear, front, and the sidecar's wheel under the middle of the tub, all separate and fully"
              " visible), each a knobbly dark tyre on a plain pressed-steel disc wheel; the RIDER, a soldier with a"
              f" {L2_TROOPER}, sits up in the saddle gripping the wide handlebars; the GUNNER, dressed the same, sits"
              " in the sidecar tub behind a small machine gun on a swivel post at the front of the tub"),
}
L2_SIDE = "Strict SIDE view (profile) facing RIGHT"
L2_NOFX = " No muzzle flash, no smoke, no fire, no projectile, no shell casings."
L2_NOSTARS = " Draw NO stars, no swirls, no birds and nothing above his head (the game adds those)."
L2_FLAT = ("he lands flat on his back with his boots in the air, then lies there dazed, goggles askew; the last frame"
           " holds that pose. Gentle and funny: no blood, no wound")
L2_RIDE = ("the bike rolls along to the right on the spot (the game moves it), its wheels turning, the scarves of the"
           " rider and the gunner streaming out behind them in the wind, all three wheels on one level ground line")


def l2_prompts():
    P = {}
    h = "Using {}, draw a hand-drawn cel animation: 8 frames. "
    m = h.format(L2_WHO["mortar"])
    P["mortar_idle"] = (m + f"{L2_SIDE}: a looping idle, kneeling in the same spot throughout, one gloved hand resting"
                        " on the tube, peering ahead over the top of the (invisible) wall in front of him. A living"
                        " pose: over the 8 frames he breathes, his shoulders and cape rising (frames 1 to 4) and"
                        " falling (frames 5 to 8), his head bobbing a tiny amount and turning a little as he glances"
                        " ahead and back, the scarf ends stirring. His knee and boots, the tube, its baseplate and the"
                        " shell bag never move. A smooth loop.")
    P["mortar_load"] = (m + f"{L2_SIDE}, kneeling in the same spot throughout. He loads the mortar, playing once."
                        " Frame 1: kneeling ready, a hand on the tube. Frame 2: he reaches back and takes one blunt"
                        " round-nosed shell out of the bag. Frame 3: he lifts it up to the mouth of the tube in both"
                        " hands. Frame 4: he holds it just inside the mouth of the tube. Frame 5: he lets go and the"
                        " shell has dropped inside (it is not drawn any more); he ducks his head down, clapping both"
                        " hands over his ears. Frames 6 to 8: he stays ducked down, hands over his ears, eyes squeezed"
                        " shut behind the goggles, waiting. The tube and its baseplate never move." + L2_NOFX)
    P["mortar_fire"] = (m + f"{L2_SIDE}, kneeling in the same spot throughout. The shot, playing once. Frame 1: he is"
                        " ducked down beside the tube with both hands clapped over his ears. Frame 2: the shot: the"
                        " whole tube KICKS, jolting down hard on its baseplate and shuddering, its legs flexing, and he"
                        " flinches, his helmet jolting up off his head a little. Frame 3: the tube springs back up."
                        " Frame 4: it settles. Frames 5 to 7: he straightens up, takes his hands off his ears and"
                        " peers ahead to see where it landed. Frame 8: kneeling ready, a hand on the tube, as at the"
                        " start of his idle." + L2_NOFX)
    P["mortar_hurt"] = (m + f"{L2_SIDE}, kneeling in the same spot throughout. A quick comic flinch that plays once:"
                        " frame 1 kneeling ready; frame 2 he is jolted backward by a hit: shoulders hunched up, head"
                        " snapped back, helmet knocked slightly askew; frame 3 he leans back, wincing; frame 4 he starts"
                        " to straighten up; frames 5 to 8 he shakes it off and settles back to kneeling ready. The tube"
                        " and the bag never move. Gentle and funny, no wound.")
    P["mortar_death"] = (m + f"{L2_SIDE}. A comic slapstick knock-out that plays once and stays inside the frame:"
                         " frame 1 he is hit and jolts upright on his knees; frame 2 his helmet pops off and flies up"
                         " out of the picture (it is not drawn again after frame 2); frames 3 and 4 he topples over"
                         f" backward to the LEFT, away from the tube, arms flailing; frames 5 to 8 {L2_FLAT}. The"
                         " mortar tube on its baseplate and the shell bag stay exactly where they were on the ground.")
    P["mortar_bonk"] = (m + f"{L2_SIDE}, kneeling in the same spot throughout. His mortar has just been JAMMED by"
                        " somebody landing on it from above. Frame 1: the tube is squashed down at an angle on its"
                        " stand, its mouth dented and crumpled half shut, and he jumps in surprise. Frame 2: he leans"
                        " over to look at it. Frame 3: he grabs the bent tube in both hands. Frames 4 to 8: he FUSSES"
                        " with the jammed tube in a loop: he bangs on its side with his fist, peers into the crumpled"
                        " mouth, shakes it, scratches his helmet, bangs it again, so that frame 8 leads straight back"
                        " into frame 4. From frame 1 on the tube stays dented, crumpled and tipped at the same place on"
                        f" its baseplate.{L2_NOSTARS} Gentle and funny.")
    P["mortar_tumble"] = (m + "He has been kicked away from his mortar and sent flying, drawn IN PLACE (the game"
                          " moves him): curled up into a tight round ball, knees pulled up to his chest, arms wrapped"
                          " round his shins, chin tucked, his helmet still on his head, his cape wrapped round him,"
                          " tumbling head over heels. The mortar tube and the bag are NOT drawn. A seamless 8-frame"
                          " loop of exactly one full turn: the whole curled-up body rotates 45 degrees clockwise per"
                          " frame (frame 1 head at the top, frame 3 head at the right, frame 5 head at the bottom,"
                          " frame 7 head at the left), staying exactly the same size and centred on the same point in"
                          f" every frame.{L2_NOSTARS}")
    p = h.format(L2_WHO["pillbox"])
    STILL = (" The bunker itself is EXACTLY the bunker of the second reference image and does not move at all: the"
             " same size and place, every sandbag, beam and plank identical on every frame, the roof's top edge one"
             " straight level line at the same height on every frame.")
    P["pillbox_fire"] = (p + f"{L2_SIDE}.{STILL} Only the machine gun in the firing slit moves: it fires a burst of"
                         " four, the barrel jolting back into the slit with recoil on frames 2, 4, 6 and 8 and pushing"
                         " out again on frames 1, 3, 5 and 7, the goggles in the slit narrowing as he fires. A smooth"
                         " loop." + L2_NOFX)
    P["pillbox_hatch"] = (p + f"{L2_SIDE}.{STILL} Only the roof hatch and the crewman move, playing once. Frame 1:"
                          " the flush trapdoor is shut. Frame 2: the trapdoor bursts open, flipping up on its back"
                          " hinge to stand upright on the roof. Frames 3 to 5: a dazed crewman pops up out of the"
                          " hatch to his waist (an ordinary-size soldier of the army: steel bucket helmet with one"
                          " bone-white stripe knocked askew, goggles, sand scarf), arms flung up, mouth open. Frames 6"
                          " to 8: he sags, dizzy, swaying half out of the hatch, his arms dangling over the rim. Only"
                          f" his upper body shows above the roof; the roof stays flat.{L2_NOSTARS}")
    P["pillbox_open"] = (p + f"{L2_SIDE}.{STILL} The roof trapdoor stands OPEN, upright on its back hinge, and a dazed"
                         " crewman (an ordinary-size soldier of the army: steel bucket helmet with one bone-white stripe"
                         " knocked askew, goggles, sand scarf) sticks out of the hatch from the waist up, slumped"
                         " forward over its rim, arms dangling, swaying slowly in a small dizzy circle: a smooth loop"
                         " in which frame 8 leads straight back into frame 1. Only his upper body shows above the"
                         f" roof; the roof stays flat.{L2_NOSTARS}")
    P["pillbox_wreck"] = (p + f"{L2_SIDE}. It collapses, playing once and staying inside the frame, its foot staying"
                          " in the same place on the ground. Frame 1: the whole bunker exactly as in the second"
                          " reference image. Frame 2: the roof planks crack and sag in the middle. Frame 3: the timber"
                          " posts buckle and lean. Frames 4 to 6: the roof caves in, the sandbag walls slump and burst"
                          " outward, the machine gun barrel tips down and the goggles are gone. Frames 7 and 8: a low"
                          " wrecked heap of burst, slumped sandbags and broken, splintered timbers and planks, as long"
                          " as the bunker was and about half as tall, settled; the last frame holds. No fire, no"
                          " smoke, no dust cloud.")
    b = h.format(L2_WHO["biker"])
    P["biker_ride"] = (b + f"{L2_SIDE}: a looping ride: {L2_RIDE}. Over the 8 frames the bike bounces a little on its"
                       " springs over the bumps, the riders bobbing with it, the rider's hands steady on the bars, the"
                       " gunner's hands on his gun, the scarves flapping. The bike stays in the same place in the frame"
                       " and the same size. A smooth loop.")
    P["biker_fire_fwd"] = (b + f"{L2_SIDE}, riding: {L2_RIDE}. The GUNNER fires his swivel machine gun straight"
                           " FORWARD, to the RIGHT, level, a burst of three: the gun jolts back with recoil on frames"
                           " 2, 4 and 6 and his shoulders shake, frames 7 and 8 he holds his aim. The rider rides on,"
                           " hunched over the bars. A smooth loop." + L2_NOFX)
    P["biker_fire_back"] = (b + f"{L2_SIDE}, riding: {L2_RIDE}. The GUNNER has twisted right round in the sidecar"
                            " tub to face BACKWARD and swung his swivel machine gun round so it points straight"
                            " BACKWARD, to the LEFT, level, over the back of the tub, firing a burst of three: the gun"
                            " jolts with recoil on frames 2, 4 and 6, frames 7 and 8 he holds his aim. The rider rides"
                            " on, hunched over the bars, glancing back. A smooth loop." + L2_NOFX)
    P["biker_swerve"] = (b + f"{L2_SIDE}. It lunges in to RAM, playing once: frame 1 riding along; frame 2 the rider"
                         " hunches low over the bars and guns the engine, teeth gritted; frames 3 and 4 the bike"
                         " surges forward with its front wheel lifting off the ground in a small wheelie, the sidecar"
                         " rising on its spring, the gunner bracing against the rim; frame 5 the front wheel slams"
                         " back down; frames 6 to 8 riding along again. The rear wheel stays on the ground throughout."
                         " Scarves streaming." + L2_NOFX)
    P["biker_hurt"] = (b + f"{L2_SIDE}, riding: {L2_RIDE}. A quick comic jolt that plays once: frame 1 riding;"
                       " frame 2 a hit: the rider and the gunner both jolt and yelp, helmets knocked askew, the whole"
                       " bike jolting and dipping on its springs; frame 3 they wince; frames 4 to 8 they shake it off"
                       " and ride on as in frame 1. Gentle and funny, no wound.")
    P["biker_wobble"] = (b + f"{L2_SIDE}. The rider has been knocked silly and the bike WEAVES out of control, a"
                         " loop: the rider slumps back in the saddle, dazed, goggles askew, his hands slipping off the"
                         " flapping handlebars; the front wheel swings and the whole bike pitches nose-down and"
                         " nose-up in turn, wobbling (frames 1 to 4 one way, frames 5 to 8 back), the gunner clinging"
                         " to the rim of the tub in panic, mouth wide. The wheels stay on the ground line. A smooth"
                         f" loop in which frame 8 leads back into frame 1.{L2_NOSTARS}")
    P["biker_crash"] = (b + f"{L2_SIDE}. It CRASHES, drawn IN PLACE (the game moves it), playing once and staying"
                        " inside the frame. Frame 1: wobbling along. Frame 2: the front wheel digs in and the bike"
                        " pitches forward, its back end rising. Frame 3: it flips over forward; the rider and the"
                        " gunner are flung up and out of the picture (they are not drawn again from frame 3 on)."
                        " Frame 4: the bike and sidecar crash down upside down. Frames 5 and 6: the upside-down wreck"
                        " skids along the ground. Frames 7 and 8: it comes to rest: a low crumpled wreck lying upside"
                        " down, the sidecar tub turned over with its long flat bottom on top forming a flat, level"
                        " top, the bike crushed down beside it, the wheels bent and folded under it, about as long as"
                        " the bike and a third as tall; the last frame holds." + L2_NOFX)
    return P


L2_REF = {"mortar_idle": "mortar", "biker_ride": "biker"}


def l2_job(name, prompt, refs, w=832, h=832, frames=8, quality="medium", out=None):
    inp = {"prompt": prompt, "image_urls": list(refs), "image_size": {"width": w, "height": h},
           "background": "transparent", "output_format": "gif" if frames > 1 else "png", "quality": quality}
    if frames > 1:
        inp.update({"frame_count": frames, "frame_duration_ms": 90})
    ext = "gif" if frames > 1 else "png"
    return {"name": f"l2_{name}", "endpoint": ENDPOINT, "out": out or f"{L2_OUT}/{name}.{ext}", "input": inp}


def l2_lock(kind):
    what = {"mortar": "soldier", "pillbox": "bunker", "biker": "motorbike and its two riders"}[kind]
    return (f" The SECOND reference image is an approved frame of this very {what} from the game: draw EXACTLY that,"
            " with the same proportions and build, the same size of the heads and helmets relative to the rest, the"
            " same gear in the same places, the same line weight, level of detail and colours; only the pose and what"
            " the description changes may change.")


def l2_lock_ref(kind):
    what = {"mortar": "soldier", "pillbox": "bunker", "biker": "motorbike and its two riders"}[kind]
    return (f" The SECOND reference image is this very {what} cut from the model sheet and enlarged: draw EXACTLY it,"
            " with the same proportions, the same size of the heads and helmets relative to the rest, the same gear in"
            " the same places and the same colours.")


def l2_anim_job(name, p, out=None):
    kind = name.split("_")[0]
    t = L2_TAIL + L2_READ + L2_CLEAN + L2_PAINT
    if name in L2_REF:
        return l2_job(name, p + l2_lock_ref(kind) + t, [L2_SHEET, "@" + os.path.join(L2_ANCHOR_DIR, f"{kind}_sheet.png")],
                      out=out)
    if kind in L2_WIDE:
        j = l2_job(name, p + L2_BIKE_PROP + l2_lock(kind) + t, [L2_SHEET, "@" + os.path.join(L2_ANCHOR_DIR, f"{kind}.png")],
                   out=out)
        j["input"]["image_size"] = {"width": 1280, "height": 704}
        return j
    return l2_job(name, p + l2_lock(kind) + t, [L2_SHEET, "@" + os.path.join(L2_ANCHOR_DIR, f"{kind}.png")], out=out)


L2_STILL_TAIL = (" Drawn as a hand-inked animation cel in the same style as the reference: brush-pen ink outlines of"
                 " varying weight in deep indigo-brown, opaque gouache colours with crisp shadow shapes, warm coral"
                 " light from the upper right and cool violet shadow, lovingly drawn wear, dents and dust. Strict side"
                 " view, as in a side-scrolling game. Only this object, centred with a little margin: no ground, no"
                 " cast shadow, no people, no text, no numbers. Transparent background.")


def l2_still_jobs():
    J = []
    J.append(l2_job("pillbox_base", f"Draw {L2_WHO['pillbox']}, as one clean game sprite, {L2_SIDE}, exactly the"
                    " bunker of the second reference image (cut from the model sheet): the same design, proportions,"
                    " colours and finish, but a little more compact: exactly 2.1 times as wide as it is tall (ground to roof"
                    " top), with the firing slit at two thirds of its height; the roof's top edge is ONE"
                    " straight, level line along its whole length with nothing standing on it, its top seen as a thin"
                    " strip of planks. The trapdoor hatch is shut and flush with the roof. Only the bunker and the"
                    " glint of the goggles in the slit: no ground, no cast shadow, no smoke, no muzzle flash, no text."
                    " Transparent background." + L2_READ + L2_CLEAN,
                    [L2_SHEET, "@" + os.path.join(L2_ANCHOR_DIR, "pillbox_sheet.png")], w=2048, h=1024, frames=1,
                    quality="high"))
    J.append(l2_job("mortar_wall", "Draw the mortar trooper's LOW WALL from the FIRST reference image (the model"
                    " sheet), as one clean game sprite: a long, low wall of cut sandstone blocks, four blocks long and"
                    " two blocks high, topped with a row of fat sand-khaki sandbags; exactly TWICE as wide as it is"
                    " tall; its top fairly level. Warm cream and pale terracotta sandstone with cool violet shade, the"
                    " sandbags a dusty sand-khaki." + L2_STILL_TAIL + L2_READ,
                    [L2_SHEET, "@" + os.path.join(L2_ANCHOR_DIR, "wall_sheet.png")], w=1536, h=768, frames=1,
                    quality="high"))
    J.append(l2_job("proj_mortar", "A single fat, blunt, finless cartoon SHELL for a stubby little field gun, lying"
                    " horizontally and pointing RIGHT, like the round-nosed shells in the soldier's canvas bag on the"
                    " reference sheet: a stubby"
                    " dark olive-drab steel body about one and two-thirds times as long as it is wide, a ROUNDED BLUNT"
                    " brass nose cap on the right end, a flat, slightly narrower base on the left end with a brass band,"
                    " one bone-white painted band round its middle, a few rivets. No fins, no tail, no cone, no point, no"
                    " nozzle, no flame, no smoke, no motion lines." + L2_STILL_TAIL, [L2_SHEET], w=1024, h=640,
                    frames=1, quality="high"))
    J.append(l2_job("biker_wheel", "One wheel of the army motorbike in the reference sheet, seen exactly from the side"
                    " so it is a perfect circle: a fat, dark brown-black knobbly rubber tyre with a bold, chunky tread"
                    " of big square blocks all round its edge and a worn sidewall, on a plain pressed-steel disc wheel"
                    " painted steel blue-grey with a domed brass hub cap and five bolts round it, one chipped bone-white"
                    " mark on the disc so its turning reads, dust in the tread." + L2_STILL_TAIL, [L2_SHEET], w=1024,
                    h=1024, frames=1, quality="high"))
    return J


def l2_anim_jobs():
    P = l2_prompts()
    return [l2_anim_job(n, p) for n, p in P.items() if n not in L2_REF]


def l2_ref_jobs():
    P = l2_prompts()
    return [l2_anim_job(n, P[n]) for n in L2_REF]


L2_LINEUP = "concept/15-enemy-lineup-3.png"
L2_PREVIEW = os.path.join("art-src", "preview", "l2")
L2_SHEET_PPU = 267.0


def l2_atlas_frame(json_name, key, i=0):
    d = json.load(open(os.path.join(ROOT, "src", "data", "atlas", json_name)))
    a = d["anims"][key]
    sh = Image.open(os.path.join(ROOT, "public", "assets", "atlas", f"{a['sheet']}.webp")).convert("RGBA")
    x, y, w, h, ox, oy = a["frames"][i]
    return sh.crop((x, y, x + w, y + h)), (ox, oy), a["ppm"]


def l2_sheet_items(sheet=None, boxes=None):
    import numpy as np
    from scipy import ndimage
    im = np.asarray(Image.open(os.path.join(ROOT, (sheet or L2_SHEET)[1:])).convert("RGB")).astype(np.float32)
    bg = np.median(im[:200].reshape(-1, 3), axis=0)
    out = {}
    for name, (x0, y0, x1, y1) in (boxes or L2_SHEET_BOX).items():
        sub = im[y0:y1, x0:x1]
        m = np.sqrt(((sub - bg) ** 2).sum(2)) > 34
        m = ndimage.binary_opening(m, np.ones((3, 3)))
        m = ndimage.binary_closing(m, np.ones((7, 7)))
        m = ndimage.binary_fill_holes(m)
        lab, n = ndimage.label(m)
        ar = ndimage.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, 1 + np.nonzero(ar > 0.02 * ar.max())[0])
        soft = ndimage.gaussian_filter(ndimage.binary_dilation(m, iterations=1).astype(np.float32), 0.8)
        rgba = np.dstack([sub, np.clip(soft * 255, 0, 255)]).astype(np.uint8)
        fig = Image.fromarray(rgba)
        out[name] = fig.crop(fig.getbbox())
    return out


def l2_swatch(w, h, warm=False):
    kf = Image.open(os.path.join(ROOT, L2_KF[1:])).convert("RGB")
    boxes = [(900, 470, 1500, 720)] if warm else [(0, 640, 300, 1260), (1495, 640, 1640, 1260), (960, 640, 1130, 1260)]
    tiles = [kf.crop(b) for b in boxes]
    th = tiles[0].height
    strip = Image.new("RGB", (sum(t.width for t in tiles), th))
    x = 0
    for t in tiles:
        strip.paste(t, (x, 0))
        x += t.width
    k = h / th
    strip = strip.resize((max(1, round(strip.width * k)), h), Image.LANCZOS)
    out = Image.new("RGB", (w, h))
    x, flip = 0, False
    while x < w:
        out.paste(strip.transpose(Image.FLIP_LEFT_RIGHT) if flip else strip, (x, 0))
        x += strip.width
        flip = not flip
    return out


def l2_lineup():
    from PIL import ImageDraw
    items = l2_sheet_items()
    row = []
    for jf, key in (("hero.json", "hero.idle"), ("enemies.json", "rifleman.idle")):
        fr, (ox, oy), ppm = l2_atlas_frame(jf, key)
        row.append((fr, ppm, ox, oy))
    for name in ("mortar", "wall", "pillbox", "biker"):
        fig = items[name]
        row.append((fig, L2_SHEET_PPU, fig.width / 2, fig.height))

    def compose(ppu, bg, gap=0.35, margin=0.4):
        figs = []
        for fr, src_ppu, ax, ay in row:
            k = ppu / src_ppu
            figs.append((fr.resize((max(1, round(fr.width * k)), max(1, round(fr.height * k))), Image.LANCZOS),
                         ax * k, ay * k))
        W = int(sum(f.width for f, _, _ in figs) + (len(figs) - 1) * gap * ppu + 2 * margin * ppu)
        H = int(2.6 * ppu)
        gy = int(2.25 * ppu)
        canvas = bg(W, H) if callable(bg) else Image.new("RGBA", (W, H), bg)
        canvas = canvas.convert("RGBA")
        x = margin * ppu
        for f, ax, ay in figs:
            canvas.alpha_composite(f, (int(round(x)), int(round(gy - ay))))
            x += f.width + gap * ppu
        return canvas, gy

    paper, gy = compose(220, (253, 232, 205, 255))
    d = ImageDraw.Draw(paper)
    d.line([(20, gy + 1), (paper.width - 20, gy + 1)], fill=(110, 84, 64, 255), width=2)
    for u in (1.0, 1.5):
        y = gy - u * 220
        for x0 in range(20, paper.width - 20, 24):
            d.line([(x0, y), (x0 + 10, y)], fill=(190, 160, 130, 255), width=1)
    paper.convert("RGB").save(os.path.join(ROOT, L2_LINEUP))
    print("wrote", L2_LINEUP, paper.size)
    cool, gyc = compose(48, lambda w, h: l2_swatch(w, h))
    warm, _ = compose(48, lambda w, h: l2_swatch(w, h, warm=True))
    big = cool.resize((cool.width * 3, cool.height * 3), Image.NEAREST)
    sheet = Image.new("RGB", (big.width, cool.height * 2 + big.height + 40), (40, 36, 44))
    sheet.paste(cool.convert("RGB"), (0, 0))
    sheet.paste(warm.convert("RGB"), (0, cool.height + 10))
    sheet.paste(big.convert("RGB"), (0, cool.height * 2 + 30))
    os.makedirs(os.path.join(ROOT, L2_PREVIEW), exist_ok=True)
    sheet.save(os.path.join(ROOT, L2_PREVIEW, "lineup_phone.png"))
    print("wrote", os.path.join(L2_PREVIEW, "lineup_phone.png"), sheet.size)


L2_BIKE_PROP = (" PROPORTIONS (most important): the machine is LONG AND LOW, exactly as in the second reference image:"
                " from the back of the rear wheel to the front of the front wheel it is 1.8 times as long as it is"
                " tall from the ground to the top of the rider's helmet. The riders are SMALL beside the machine:"
                " each rider's helmet is only two thirds as wide as one wheel, and the rider's helmet top is no"
                " higher than twice the height of a wheel. Use the whole width of the frame for the long machine.")
L2_FIX = {
    "biker_ride": ("v2", L2_BIKE_PROP),
}
L2_WIDE = {"biker"}


def l2_fix_jobs():
    P = l2_prompts()
    out = []
    for n, (suf, extra) in L2_FIX.items():
        j = l2_anim_job(n, P[n] + extra, out=f"{L2_OUT}/{n}_{suf}.gif")
        if n.split("_")[0] in L2_WIDE:
            j["input"]["image_size"] = {"width": 1280, "height": 704}
        out.append(j)
    return out


L2_RIDER = (f"the RIDER of the biker in {L2_FIRST}: a stocky enemy soldier with a {L2_TROOPER}")
L2_RIDER_LOCK = (" The SECOND reference image is an approved frame from the game of this soldier riding his motorbike:"
                 " draw EXACTLY its RIDER (the soldier up in the saddle, NOT the gunner in the sidecar), with the same"
                 " proportions and build, the same size of the helmet and goggles relative to the body, the same gear,"
                 " line weight, level of detail and colours; only the pose changes, and the motorbike, the sidecar and"
                 " the gunner are NOT drawn.")


def l2_fix2_jobs():
    p = ("Using {}, draw a hand-drawn cel animation: 8 frames. ".format(L2_RIDER) +
         "He has been thrown off his motorbike and sent flying, drawn IN PLACE (the game moves him): curled up into a"
         " tight round ball, knees pulled up to his chest, arms wrapped round his shins, chin tucked, his helmet still"
         " on his head, his sand-khaki cape and scarf wrapped round him with their ends fluttering, tumbling head over"
         " heels. A seamless 8-frame loop of exactly one full turn: the whole curled-up body rotates 45 degrees"
         " clockwise per frame (frame 1 head at the top, frame 3 head at the right, frame 5 head at the bottom, frame"
         " 7 head at the left), staying exactly the same size and centred on the same point in every frame." +
         L2_NOSTARS)
    t = L2_TAIL + L2_READ + L2_CLEAN + L2_PAINT
    m = "Using {}, draw a hand-drawn cel animation: 8 frames. ".format(L2_WHO["mortar"])
    load = (m + f"{L2_SIDE}, kneeling in the same spot throughout. He loads the mortar, playing once. The SHELL is big"
            " and bright: one fat, blunt, round-nosed shell of polished brass, as long as his forearm and exactly as"
            " fat as the tube's mouth. Frame 1: kneeling ready, a hand on the tube. Frame 2: he reaches back and takes"
            " the shell out of the bag. Frame 3: he lifts it up high in both hands and holds it upright, base down,"
            " right ABOVE the mouth of the tube, so the whole shell shows clearly above the tube with empty space"
            " round it, his hands holding it only at its sides. Frame 4: the shell is half way down INTO the mouth of"
            " the tube: its rounded brass top still sticks up clearly out of the mouth, and his hands are letting go,"
            " opening away from it to either side, NOT covering it. Frame 5: the shell has dropped inside (it is not"
            " drawn any more); he ducks his head down, clapping both hands over his ears. Frames 6 to 8: he stays"
            " ducked down, hands over his ears, eyes squeezed shut behind the goggles, waiting. The tube and its"
            " baseplate never move. No muzzle flash, no smoke, no fire, no shell casings.")
    return [l2_job("biker_rider_tumble", p + L2_RIDER_LOCK + t,
                   [L2_SHEET, "@" + os.path.join(L2_ANCHOR_DIR, "biker.png")]),
            l2_anim_job("mortar_load", load, out=f"{L2_OUT}/mortar_load_v2.gif")]


L2_TRIKE_DESIGN = f"{L2_SHEET_SRC}/trike_v3"
L2_TRIKE = f"@{L2_SHEET_SRC}/trike_v3e.png"
L2_TRIKE_ANCHOR = os.path.join(L2_ANCHOR_DIR, "biker_v3.png")
L2_JEEP_REF = os.path.join(L2_ANCHOR_DIR, "jeep_ref.png")
L2_TRIKE_RIDER = ("a soldier of the army in the FIRST reference image: chunky squat cartoon build about three heads"
                  " tall, a LOW, plain, round steel BUCKET HELMET with a flat top, straight sides and a flat, even brim"
                  " all round (no dome, no neck flare, no brow step) painted steel blue-grey with one bone-white stripe, round brass goggles with glowing"
                  " cyan-green lenses, a SHORT sand-khaki scarf tucked over his lower face (no long loose ends), a"
                  " short sand-khaki canvas cape, charcoal-brown fatigues, leather webbing, brown gloves and boots")
L2_TRIKE_WHAT = ("a made-up, toy-like army THREE-WHEELER (NOT a motorcycle with a sidecar, not any real vehicle): ONE"
                 " big fat front wheel at the front (the right end) under a short, sturdy fork with wide handlebars,"
                 " and TWO fat rear wheels side by side on one axle at the back (seen from the side the near rear"
                 " wheel hides most of the far one; a thin crescent of the far rear wheel shows just behind it);"
                 " between them a stubby, rounded body: a chunky rounded engine cowl and fuel tank in front of a"
                 " leather saddle, and behind the saddle a FLAT, LOW LOAD DECK of planks with low steel side rails over"
                 " the rear wheels, its top one flat level line at about the height of the tops of the wheels. Painted"
                 " olive drab like the jeep in the SECOND reference image, worn, chipped and dusty, with ONE bone-white"
                 " stripe along the cowl; fat, knobbly dark tyres on plain pressed-steel disc wheels with brass hub"
                 " caps; plain rounded mudguards; a short exhaust pipe low at the back")
L2_TRIKE_CREW = (f"The DRIVER sits astride the saddle in front, leaning forward, both hands on the handlebars; the"
                 f" GUNNER kneels on the rear load deck behind a small square steel gun shield, both hands on a small"
                 f" machine gun on a short pintle post, pointing forward. Both are {L2_TRIKE_RIDER}")
L2_TRIKE_PROP = (" PROPORTIONS (most important): the machine is LONG AND LOW: from the back of the rear wheels to the"
                 " front of the front wheel it is 1.8 times as long as it is tall from the ground to the top of the"
                 " driver's helmet. The riders are SMALL beside the machine: each helmet is only two thirds as wide as"
                 " one wheel; the gunner kneeling on the deck is as tall as the driver sitting in the saddle.")
L2_TRIKE_NO = (" No sidecar, no tracks, no flag, no pennant, no badge, no insignia, no emblem, no number, no lettering,"
               " no lamp, no antenna, no radio, no skull, no cross. No ground, no cast shadow, no dust cloud, no smoke,"
               " no muzzle flash, no bullets, no motion lines. Transparent background.")


def l2_trike_refs():
    out = os.path.join(ROOT, L2_JEEP_REF)
    if os.path.exists(out):
        return
    fr, _an, _ppm = l2_atlas_frame("vehicles.json", "jeep.body")
    l2_square(fr, out)


def l2_trike_jobs():
    design = (f"Draw ONE vehicle with its two riders for an original hand-drawn 2D run-and-gun arcade game, as one"
              f" clean game sprite in STRICT SIDE VIEW (profile) facing RIGHT: {L2_TRIKE_WHAT}. {L2_TRIKE_CREW}."
              f"{L2_TRIKE_PROP} The whole thing fits inside the frame with a little margin, its wheels at the bottom."
              f" {L2_STYLE}{L2_READ}{L2_TRIKE_NO}")
    J = [{"name": f"l2_trike_v3{v}", "endpoint": ENDPOINT, "out": f"{L2_TRIKE_DESIGN}{v}.png",
          "input": {"prompt": design, "image_urls": [f"@{L2_ANCHOR_DIR}/mortar_sheet.png", f"@{L2_JEEP_REF}"],
                    "image_size": {"width": 2048, "height": 1024}, "background": "transparent",
                    "output_format": "png", "quality": "high"}} for v in ("a", "b")]
    edit = ("Edit this drawing of a made-up toy-like army three-wheeler with two riders. Keep EVERYTHING exactly as it"
            " is (the same style, line weight, colours, wheels, riders, helmets, goggles, scarves, gun plate, the same"
            " size of the riders and the wheels), with only these two changes: (1) the flat plank LOAD DECK behind the"
            " saddle is made much SHORTER, so the back of the deck ends just behind the rear wheels and the whole machine"
            " is only 1.8 times as long as it is tall from the ground to the top of the driver's helmet; the gunner still"
            " kneels on it behind his gun plate, and the rear wheels stay under the deck; (2) the gun's barrel is a"
            " plain, smooth, round steel tube with no holes, slots or cooling jacket. Strict side view facing right, the"
            " whole thing inside the frame with a margin. No ground, no shadow, no flag, no insignia, no emblem, no"
            " number, no lettering, no lamp. Transparent background.")
    J += [{"name": f"l2_trike_v3{v}", "endpoint": ENDPOINT, "out": f"{L2_TRIKE_DESIGN}{v}.png",
           "input": {"prompt": edit, "image_urls": [f"@{L2_TRIKE_DESIGN}b.png"],
                     "image_size": {"width": 2048, "height": 1024}, "background": "transparent",
                     "output_format": "png", "quality": "high"}} for v in ("c", "d")]
    helm = ("Edit the FIRST image (a made-up toy-like army three-wheeler with two riders). Change ONLY the two riders'"
            " HELMETS: each becomes exactly the helmet of the soldier in the SECOND reference image: a LOW, plain, round"
            " steel BUCKET helmet with a FLAT TOP, straight sides and a wide, flat, EVEN brim all the way round (no"
            " neck flare, no brow step, no dome), steel blue-grey with one bone-white stripe, a few rivets, the round"
            " brass goggles with glowing cyan-green lenses under its brim as now. The helmets stay the same size on"
            " the heads. Keep EVERYTHING else exactly as it is: the machine, the wheels, the deck, the gun plate, the"
            " gun, the riders' poses, scarves, capes, colours, line weight and style, the same size and position in"
            " the frame. No ground, no shadow, no flag, no insignia, no emblem, no number, no lettering, no lamp."
            " Transparent background.")
    J += [{"name": f"l2_trike_v3{v}", "endpoint": ENDPOINT, "out": f"{L2_TRIKE_DESIGN}{v}.png",
           "input": {"prompt": helm, "image_urls": [f"@{L2_TRIKE_DESIGN}d.png", "@art-src/cast2/hood/ref_helmet.png"],
                     "image_size": {"width": 2048, "height": 1024}, "background": "transparent",
                     "output_format": "png", "quality": "high"}} for v in ("e", "f")]
    who = (f"the THREE-WHEELER of the FIRST reference image (an approved design still) with its two riders: {L2_TRIKE_WHAT}."
           f" {L2_TRIKE_CREW}")
    ride = ("the machine rolls along to the right on the spot (the game moves it), its wheels turning, all three"
            " wheels on one level ground line, the riders' short scarves fluttering")
    h = f"Using {who}, draw a hand-drawn cel animation: 8 frames. "
    P = {
        "biker_ride": (f"{L2_SIDE}: a looping ride: {ride}. Over the 8 frames the machine bounces a little on its"
                       " springs over the bumps, the riders bobbing with it, the driver's hands steady on the bars, the"
                       " gunner's hands on his gun. The machine stays in the same place in the frame and the same size."
                       " A smooth loop."),
        "biker_fire_fwd": (f"{L2_SIDE}, riding: {ride}. The GUNNER fires his small machine gun straight FORWARD, to the"
                           " RIGHT, level, over the DRIVER, who ducks low over the handlebars: a burst of three, the gun"
                           " jolting back with recoil on frames 2, 4 and 6 and his shoulders shaking, frames 7 and 8 he"
                           " holds his aim. A smooth loop." + L2_NOFX),
        "biker_fire_back": (f"{L2_SIDE}, riding: {ride}. The GUNNER has turned right round on the load deck to face"
                            " BACKWARD and swung his small machine gun on its pintle so it points straight BACKWARD, to"
                            " the LEFT, level, out over the back of the deck, firing a burst of three: the gun jolts with"
                            " recoil on frames 2, 4 and 6, frames 7 and 8 he holds his aim. The driver rides on, glancing"
                            " back. A smooth loop." + L2_NOFX),
        "biker_swerve": (f"{L2_SIDE}. It lunges in to RAM, playing once: frame 1 riding along; frame 2 the driver"
                         " hunches low over the bars and guns the engine, teeth gritted; frames 3 and 4 the machine"
                         " surges forward with its front wheel lifting off the ground in a small wheelie, the gunner"
                         " bracing on the deck; frame 5 the front wheel slams back down; frames 6 to 8 riding along"
                         " again. The rear wheels stay on the ground throughout." + L2_NOFX),
        "biker_hurt": (f"{L2_SIDE}, riding: {ride}. A quick comic jolt that plays once: frame 1 riding; frame 2 a hit:"
                       " the driver and the gunner both jolt and yelp, helmets knocked askew, the whole machine jolting"
                       " and dipping on its springs; frame 3 they wince; frames 4 to 8 they shake it off and ride on as"
                       " in frame 1. Gentle and funny, no wound."),
        "biker_wobble": (f"{L2_SIDE}. The driver has been knocked silly and the machine WEAVES out of control, a loop:"
                         " the driver slumps back on the saddle, dazed, goggles askew, his hands slipping off the"
                         " flapping handlebars; the front wheel swings and the whole machine pitches nose-down and"
                         " nose-up in turn, wobbling (frames 1 to 4 one way, frames 5 to 8 back), the gunner clinging"
                         " to the deck rail in panic, mouth wide. The wheels stay on the ground line. A smooth loop in"
                         f" which frame 8 leads back into frame 1.{L2_NOSTARS}"),
        "biker_crash": (f"{L2_SIDE}. It CRASHES, drawn IN PLACE (the game moves it), playing once and staying inside"
                        " the frame. Frame 1: wobbling along. Frame 2: the front wheel digs in and the machine pitches"
                        " forward, its back end rising. Frame 3: it flips over forward; the driver and the gunner are"
                        " flung up and out of the picture (they are not drawn again from frame 3 on). Frame 4: the"
                        " machine crashes down upside down. Frames 5 and 6: the upside-down wreck skids along the"
                        " ground. Frames 7 and 8: it comes to rest: a low crumpled wreck lying upside down, its flat"
                        " load deck now underneath and the dented, flattened belly of the body on top forming a flat,"
                        " level top, the wheels bent and sticking out, about as long as the machine and a third as"
                        " tall; the last frame holds." + L2_NOFX),
    }
    lock = (" The SECOND reference image is an approved frame of this very machine and its riders from the game: draw"
            " EXACTLY that, with the same proportions, the same size of the riders, helmets and wheels relative to the"
            " rest, the same parts in the same places, the same line weight, level of detail and colours; only the"
            " pose and what the description changes may change.")
    lock_ride = (" The SECOND reference image is a soldier of the same army (for the riders' look only); the machine"
                 " and both riders must look EXACTLY like the design in the FIRST reference image.")
    t = L2_TAIL + L2_READ + L2_CLEAN + L2_PAINT.replace("(helmets, the motorbike, the sidecar)", "(the helmets)") + \
        " The MACHINE is painted olive drab with one bone-white stripe, exactly as in the first reference image."
    for name, p in P.items():
        if name == "biker_ride":
            j = l2_job(name, h + p + L2_TRIKE_PROP + lock_ride + t,
                       [L2_TRIKE, f"@{L2_ANCHOR_DIR}/mortar_sheet.png"], out=f"{L2_OUT}/{name}_v3.gif")
        else:
            j = l2_job(name, h + p + L2_TRIKE_PROP + lock + t, [L2_TRIKE, "@" + L2_TRIKE_ANCHOR],
                       out=f"{L2_OUT}/{name}_v3.gif")
        j["name"] = f"l2_{name}_v3"
        j["input"]["image_size"] = {"width": 1280, "height": 704}
        J.append(j)
    duck = (f"{L2_SIDE}, riding: {ride}. The GUNNER fires his small machine gun straight FORWARD, to the RIGHT, level,"
            " a burst of three, the gun jolting back with recoil on frames 2, 4 and 6, frames 7 and 8 he holds his aim."
            " The DRIVER, to keep out of the line of fire, lies FLAT along the fuel tank on ALL 8 frames, chest on the"
            " tank, head down low between his arms on the handlebars, so the TOP OF HIS HELMET is clearly BELOW the"
            " gun's barrel and there is open air between the barrel and his helmet; the barrel and its line ahead pass"
            " over him with nothing in the way. A smooth loop." + L2_NOFX)
    j = l2_job("biker_fire_fwd", h + duck + L2_TRIKE_PROP + lock + t, [L2_TRIKE, "@" + L2_TRIKE_ANCHOR],
               out=f"{L2_OUT}/biker_fire_fwd_v3b.gif")
    j["name"] = "l2_biker_fire_fwd_v3b"
    j["input"]["image_size"] = {"width": 1280, "height": 704}
    J.append(j)
    crash = (f"{L2_SIDE}. It CRASHES, drawn IN PLACE (the game moves it), playing once and staying inside the frame."
             " Frame 1: wobbling along, both riders aboard. Frame 2: the front wheel digs in and the machine pitches"
             " forward, its back end rising, both riders still aboard. Frame 3: it flips right over forward; the driver"
             " and the gunner are flung up and out of the picture (they are NOT drawn again from frame 3 on). Frame 4:"
             " it lands on its back. Frame 5: it rolls on over and slams back down the right way up onto its wheels,"
             " which buckle and splay flat outward. Frames 6 and 7: the battered machine skids along squashed low on its"
             " splayed wheels. Frame 8: it comes to rest: a LOW, squashed, battered wreck sitting the right way up on its"
             " flattened, splayed wheels, the gun and its plate knocked off and gone, the handlebars bent down flat, the"
             " cowl caved in, and its FLAT plank LOAD DECK on top as one flat, LEVEL surface running along most of its"
             " length (nothing sticking up above it), the whole wreck about as long as the machine and a third as tall;"
             " the last frame holds." + L2_NOFX)
    j = l2_job("biker_crash", h + crash + L2_TRIKE_PROP + lock + t, [L2_TRIKE, "@" + L2_TRIKE_ANCHOR],
               out=f"{L2_OUT}/biker_crash_v3b.gif")
    j["name"] = "l2_biker_crash_v3b"
    j["input"]["image_size"] = {"width": 1280, "height": 704}
    J.append(j)
    return J


def l2_trike_anchor(force=False):
    src = os.path.join(ROOT, L2_OUT, "biker_ride_v3.gif")
    out = os.path.join(ROOT, L2_TRIKE_ANCHOR)
    if os.path.exists(src) and (force or not os.path.exists(out)):
        l2_square([f.convert("RGBA") for f in ImageSequence.Iterator(Image.open(src))][0], out)


def main_l2():
    if "--lineup" in sys.argv:
        l2_lineup()
        return
    l2_trike_refs()
    l2_trike_anchor(force="--trike-anchor" in sys.argv)
    l2_write_crops(force="--crops" in sys.argv)
    l2_write_anchors(force=tuple(a.split("=")[1].split(",") for a in sys.argv if a.startswith("--anchor="))[0]
                     if any(a.startswith("--anchor=") for a in sys.argv) else ())
    os.makedirs(os.path.join(ROOT, "tools", "specs"), exist_ok=True)
    groups = {"l2_cast_sheet": l2_sheet_jobs(), "l2_cast_ref": l2_ref_jobs(), "l2_cast_stills": l2_still_jobs(),
              "l2_cast_anims": l2_anim_jobs(), "l2_cast_fix": l2_fix_jobs(), "l2_cast_fix2": l2_fix2_jobs(),
              "l2_cast_trike": l2_trike_jobs()}
    for name, jobs in groups.items():
        with open(os.path.join(ROOT, "tools", "specs", f"{name}.json"), "w") as f:
            json.dump(jobs, f, indent=1)
        print(f"tools/specs/{name}.json: {len(jobs)} jobs")


L3_OUT = "art-src/l3/cast"
L3_KF = "@concept/13-storm-harbour-keyframe.png"
L3_SHEET_SRC = f"{L3_OUT}/sheet"
L3_ARMY = ("the same scrappy army as the soldiers in the FIRST reference image (a model sheet): the same chunky squat"
           " cartoon build about three heads tall with oversized hands, boots and gear, dented steel bucket helmets"
           " painted a muted, slightly worn steel blue-grey (about #5d6a7c) with ONE bone-white painted stripe down the"
           " middle, round brass goggles with glowing cyan-green lenses over dark masked faces, charcoal-brown fatigues,"
           " dark leather webbing, brown gloves and heavy brown boots; NO oxide red or orange paint anywhere. Here they"
           " are DRESSED FOR A WET HARBOUR AT NIGHT IN A STORM, like the scene in the SECOND reference image: everything"
           " they wear glistens with rain, with bright wet highlights along every edge and fold")
L3_FIG = {
    "sapper": ("SAPPER: an ordinary-size soldier of the army in a long PALE BUFF OILSKIN CAPE (a light, warm sand-buff"
               " waxed cloth, glossy with rain, bright wet highlights on every fold) over his shoulders down to his"
               " knees, standing hunched forward and hugging a fat SATCHEL CHARGE to his chest with both arms: a squat,"
               " boxy satchel of pale bone-white canvas with leather straps and two brass buckles, and one small round"
               " electric lamp in a little brass cage on its top flap (unlit)"),
    "diver": ("DIVER: an ordinary-size soldier of the army as a combat diver: a tight, dark charcoal rubber diving suit,"
              " glossy and wet, with bright pale wet highlights running along every edge of it; a snug rubber hood with"
              " ONE bone-white stripe over the crown; a round BRASS-RIMMED diving mask over his eyes with glowing"
              " cyan-green glass; on his back a breathing set of two short, polished BRASS cylinders with brass valves,"
              " a ribbed rubber hose looping from them to a brass mouthpiece; a pale canvas belt and chest harness with"
              " brass buckles; short rubber boots; he holds a HARPOON GUN at his hip pointing right: a short stocky"
              " spear gun with a polished brass barrel and a dark wooden stock, loaded with a long plain steel harpoon"
              " with a short plain iron head (no fins, no flights, no feathers) sticking far out of its muzzle"),
    "welder": ("WELDER: a BIG trooper of the army, a head taller and much broader and heavier than the others: on the"
               " front of his bucket helmet a hinged steel WELDING MASK flipped down over his face, with one narrow"
               " horizontal eye slit glowing bright cyan-green; a heavy brown LEATHER APRON from chest to knees with"
               " brass rivets, glossy with rain; thick leather gauntlets; strapped on his back a tall GAS BOTTLE painted"
               " cream-white with a polished brass valve and cap, standing up well clear of his shoulders so that its"
               " brass-capped top rises behind his head a little higher than the top of his helmet; a black rubber"
               " cable looping from the bottle's valve to an ARC TORCH in his right hand: a chunky brass-and-black"
               " torch with a stubby nozzle (unlit)"),
}
L3_STYLE = L2_STYLE.replace("dust)", "rain beading on everything)").replace(
    " Comic and slapstick", " Lit by warm floodlight from the upper right with a cool blue rim from behind. Comic"
    " and slapstick")


def l3_sheet_prompt():
    figs = " ".join(f"({i + 2}) {L3_FIG[k]}." for i, k in enumerate(("sapper", "diver", "welder")))
    return ("A cast model sheet of THREE NEW enemies for an original hand-drawn 2D run-and-gun arcade game set in a"
            f" stormy harbour at night, on plain warm off-white paper. They belong to {L3_ARMY}. Four separate figures"
            " in a row with wide gaps between them, each in STRICT SIDE VIEW (profile) facing RIGHT, all drawn at the"
            " same scale and standing on one thin pencil ground line. Left to right: (1) the scale ruler: an ordinary"
            " rifleman of the army standing at ease with his rifle, exactly like the soldiers of the FIRST reference"
            f" image. {figs} {L3_STYLE} Use the reference images for the army's look, the night-harbour wetness and"
            " the finish only; do not copy their poses. No muzzle flashes, no sparks, no flames, no smoke, no lightning,"
            " no water splashes, no bullets, no text, no labels, no numbers, no tick marks, no logos, no insignia, no"
            " emblems, no lightning-bolt symbols, no flags, no radios, no antennas, no headsets, no lanterns, no"
            " animals, no background scenery.")


def l3_sheet_jobs():
    return [{"name": f"l3_lineup_{v}", "endpoint": ENDPOINT, "out": f"{L3_SHEET_SRC}/lineup_{v}.png",
             "input": {"prompt": l3_sheet_prompt(), "image_urls": [SHEET, L3_KF],
                       "image_size": {"width": 3072, "height": 1280}, "output_format": "png", "quality": "high"}}
            for v in ("v1a", "v1b")]


L3_SHEET_RAW = f"{L3_SHEET_SRC}/lineup_v1b.png"
L3_SHEET = f"@{L3_SHEET_SRC}/lineup_v1b_fix.png"
L3_HEAD = dict(erase=(2094, 724, 2192, 806), shaft=(2078, 2092, 744, 767), stub=2110, tip=2146, mid=755, half=12)
L3_ANCHOR_DIR = os.path.join("art-src", "l3", "cast", "anchors")
L3_SHEET_BOX = {"sapper": (733, 375, 1282, 1191), "diver": (1388, 400, 2190, 1191),
                "welder": (2205, 165, 3022, 1191)}
L3_LINEUP = "concept/17-enemy-lineup-4.png"
L3_PREVIEW = os.path.join("art-src", "preview", "l3")
L3_PHONE = 56
L3_SIZE = {"sapper": 1.45, "diver": 1.45, "welder": 1.9}


L3_V2 = {"sapper"}
L3_SHEET2_RAW = f"{L3_SHEET_SRC}/lineup_v2.png"
L3_SHEET2 = f"@{L3_SHEET_SRC}/lineup_v2_fix.png"
L3_HELMET2 = dict(src=(890, 370, 1190, 548), dx=-86, erase=(820, 400, 1110, 548))
L3_SHEET2_BOX = {"sapper_v2": (650, 360, 1352, 1191)}
L3_SAPPER2 = ("a demolition engineer of the army, an ordinary-size soldier: a plain round riveted steel bowl helmet"
              " with a short even brim (no neck flare, no brow step) painted steel blue-grey with one bone-white stripe,"
              " round brass goggles with glowing cyan-green lenses over a dark masked face, a SHORT PALE BUFF OILSKIN"
              " CAPE over his shoulders that ends at his hips (a light, warm sand-buff waxed cloth, glossy with rain),"
              " charcoal-brown fatigues, brown gloves and short laced brown boots, and a neat COIL OF PALE BONE-WHITE"
              " FUSE CORD hung over one shoulder; he carries a small, squat WOODEN CHARGE BOX by its rope handle in one"
              " gloved hand, at arm's length out in front of him, held well away from his body: a little box of pale"
              " scrubbed pine planks with dark iron corner brackets, a loop of thick rope on its lid as the handle, and"
              " one small round electric lamp in a little brass cage on the lid. Nothing is strapped to his body")
L3_SHEET_V2 = ("Edit this cast model sheet. Keep EVERYTHING exactly as it is (the paper, the thin pencil ground line, the"
               " scale-ruler soldier on the far left, the frogman and the big welder on the right, their sizes, places"
               " and finish) and redraw ONLY the second figure from the left (the soldier in the pale cape) as a NEW"
               " DESIGN, standing on the same ground line in the same place, as tall as he is now: the SAPPER,"
               f" {L3_SAPPER2}. STRICT SIDE VIEW facing RIGHT: he leans back a little, his right arm stretched forward"
               " holding the box by its rope handle so that it dangles clear of his body below his hand, his other arm"
               " out for balance; the lamp is unlit. The same rich hand-drawn ink-and-gouache finish as the rest of the"
               " sheet, with bright wet rain highlights. No text, no labels, no numbers, no insignia, no badges, no"
               " armbands, no emblems, no lightning-bolt symbols, no flags, no radios, no lanterns, no smoke, no sparks.")


def l3_fix_sheet2():
    import numpy as np
    out = os.path.join(ROOT, L3_SHEET2[1:])
    src = os.path.join(ROOT, L3_SHEET2_RAW)
    if os.path.exists(out) or not os.path.exists(src):
        return
    a = np.asarray(Image.open(src).convert("RGB")).copy()
    v1 = np.asarray(Image.open(os.path.join(ROOT, L3_SHEET[1:])).convert("RGB")).astype(np.float32)
    bg = np.median(a[:200].reshape(-1, 3), axis=0)
    ex0, ey0, ex1, ey1 = L3_HELMET2["erase"]
    a[ey0:ey1, ex0:ex1] = bg.astype(np.uint8)
    sx0, sy0, sx1, sy1 = L3_HELMET2["src"]
    piece = v1[sy0:sy1, sx0:sx1]
    bg1 = np.median(v1[:200].reshape(-1, 3), axis=0)
    fg = np.sqrt(((piece - bg1) ** 2).sum(2)) > 34
    dx = L3_HELMET2["dx"]
    sub = a[sy0:sy1, sx0 + dx:sx1 + dx]
    sub[fg] = piece[fg].astype(np.uint8)
    Image.fromarray(a).save(out)
    print("wrote", out)


def l3_sheet2_jobs():
    return [{"name": "l3_lineup_v2", "endpoint": ENDPOINT, "out": f"{L3_SHEET_SRC}/lineup_v2.png",
             "input": {"prompt": L3_SHEET_V2, "image_urls": [L3_SHEET],
                       "image_size": {"width": 3072, "height": 1280}, "output_format": "png", "quality": "high"}}]


def l3_fix_sheet():
    import numpy as np
    from PIL import ImageDraw
    out = os.path.join(ROOT, L3_SHEET[1:])
    src = os.path.join(ROOT, L3_SHEET_RAW)
    if os.path.exists(out) or not os.path.exists(src):
        return
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).copy()
    x0, y0, x1, y1 = L3_HEAD["erase"]
    paper = np.concatenate([a[y0 - 30:y0 - 6, x0:x1].reshape(-1, 3), a[y1 + 6:y1 + 30, x0:x1].reshape(-1, 3)])
    a[y0:y1, x0:x1] = np.median(paper, axis=0).astype(np.uint8)
    sx0, sx1, sy0, sy1 = L3_HEAD["shaft"]
    piece = a[sy0:sy1, sx0:sx1]
    x = x0
    while x < L3_HEAD["stub"] + 4:
        w = min(piece.shape[1], L3_HEAD["stub"] + 4 - x)
        a[sy0:sy1, x:x + w] = piece[:, :w]
        x += w
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    s, t, m, h = L3_HEAD["stub"], L3_HEAD["tip"], L3_HEAD["mid"], L3_HEAD["half"]
    ink, steel, lit, dark = (44, 30, 40), (128, 118, 122), (196, 190, 192), (84, 74, 82)
    d.polygon([(s, m - h), (s + 10, m - h), (t, m - 2), (t, m + 2), (s + 10, m + h), (s, m + h)], fill=steel)
    d.polygon([(s + 3, m - h + 3), (s + 10, m - h + 3), (t - 4, m - 2), (s + 3, m - 2)], fill=lit)
    d.polygon([(s + 3, m + 3), (t - 4, m + 2), (s + 10, m + h - 3), (s + 3, m + h - 3)], fill=dark)
    d.line([(s, m - h), (s + 10, m - h), (t, m - 2), (t, m + 2), (s + 10, m + h), (s, m + h), (s, m - h)],
           fill=ink, width=3)
    im.save(out)
    print("wrote", out)


def l3_swatch(w, h, kind="sea"):
    kf = Image.open(os.path.join(ROOT, L3_KF[1:])).convert("RGB")
    boxes = {"sea": [(560, 980, 1300, 1400), (1650, 640, 2150, 930)],
             "pier": [(0, 860, 540, 1280)]}[kind]
    tiles = [kf.crop(b) for b in boxes]
    th = tiles[0].height
    tiles = [t.resize((round(t.width * th / t.height), th), Image.LANCZOS) for t in tiles]
    strip = Image.new("RGB", (sum(t.width for t in tiles), th))
    x = 0
    for t in tiles:
        strip.paste(t, (x, 0))
        x += t.width
    k = h / th
    strip = strip.resize((max(1, round(strip.width * k)), h), Image.LANCZOS)
    out = Image.new("RGB", (w, h))
    x, flip = 0, False
    while x < w:
        out.paste(strip.transpose(Image.FLIP_LEFT_RIGHT) if flip else strip, (x, 0))
        x += strip.width
        flip = not flip
    return out


def l3_rim(im, px=1.0, col=(238, 228, 206)):
    import numpy as np
    from scipy import ndimage
    pad = 3
    a = np.zeros((im.height + 2 * pad, im.width + 2 * pad, 4), np.uint8)
    a[pad:pad + im.height, pad:pad + im.width] = np.asarray(im.convert("RGBA"))
    dist = ndimage.distance_transform_edt(a[:, :, 3] < 128)
    ring = np.zeros_like(a)
    ring[:, :, :3] = col
    ring[:, :, 3] = (np.clip(px + 0.5 - dist, 0, 1) * 255).astype(np.uint8)
    out = Image.fromarray(ring)
    out.alpha_composite(Image.fromarray(a))
    return out, pad


def l3_sheet_heights():
    items = l2_sheet_items(L3_SHEET, L3_SHEET_BOX)
    if os.path.exists(os.path.join(ROOT, L3_SHEET2[1:])):
        items["sapper"] = l2_sheet_items(L3_SHEET2, L3_SHEET2_BOX)["sapper_v2"]
    return {k: v.height for k, v in items.items()}, items


def l3_lineup():
    from PIL import ImageDraw
    hts, items = l3_sheet_heights()
    print("sheet heights (px):", hts, {k: round(hts[k] / L3_SIZE[k], 1) for k in hts}, "px per unit each")
    row = []
    for jf, key in (("hero.json", "hero.idle"), ("enemies.json", "rifleman.idle")):
        fr, (ox, oy), ppm = l2_atlas_frame(jf, key)
        row.append((fr, ppm, ox, oy))
    packed = os.path.exists(os.path.join(ROOT, "src", "data", "atlas", "l3", "cast.json"))
    for name in ("sapper", "diver", "welder"):
        if packed:
            fr, (ox, oy), ppm = l2_atlas_frame("l3/cast.json", f"{name}.idle")
            row.append((fr, ppm, ox, oy))
            continue
        fig = items[name]
        row.append((fig, fig.height / L3_SIZE[name], fig.width / 2, fig.height))

    def compose(ppu, bg, rim=False, gap=0.35, margin=0.4):
        figs = []
        for fr, src_ppu, ax, ay in row:
            k = ppu / src_ppu
            f = fr.resize((max(1, round(fr.width * k)), max(1, round(fr.height * k))), Image.LANCZOS)
            ax, ay = ax * k, ay * k
            if rim:
                f, pad = l3_rim(f)
                ax, ay = ax + pad, ay + pad
            figs.append((f, ax, ay))
        W = int(sum(f.width for f, _, _ in figs) + (len(figs) - 1) * gap * ppu + 2 * margin * ppu)
        H = int(2.6 * ppu)
        gy = int(2.25 * ppu)
        canvas = bg(W, H) if callable(bg) else Image.new("RGBA", (W, H), bg)
        canvas = canvas.convert("RGBA")
        x = margin * ppu
        for f, ax, ay in figs:
            canvas.alpha_composite(f, (int(round(x)), int(round(gy - ay))))
            x += f.width + gap * ppu
        return canvas, gy

    paper, gy = compose(220, (253, 232, 205, 255))
    d = ImageDraw.Draw(paper)
    d.line([(20, gy + 1), (paper.width - 20, gy + 1)], fill=(110, 84, 64, 255), width=2)
    for u in (1.0, 1.45, 1.9):
        y = gy - u * 220
        for x0 in range(20, paper.width - 20, 24):
            d.line([(x0, y), (x0 + 10, y)], fill=(190, 160, 130, 255), width=1)
    paper.convert("RGB").save(os.path.join(ROOT, L3_LINEUP))
    print("wrote", L3_LINEUP, paper.size)
    rows = [compose(L3_PHONE, lambda w, h: l3_swatch(w, h, s), rim=r)[0] for s in ("sea", "pier") for r in (False, True)]
    big = [r.resize((r.width * 3, r.height * 3), Image.NEAREST) for r in rows[:2]]
    W = max(b.width for b in big)
    sheet = Image.new("RGB", (W, sum(r.height + 10 for r in rows) + sum(b.height + 10 for b in big)), (40, 36, 44))
    y = 0
    for r in rows + big:
        sheet.paste(r.convert("RGB"), (0, y))
        y += r.height + 10
    os.makedirs(os.path.join(ROOT, L3_PREVIEW), exist_ok=True)
    sheet.save(os.path.join(ROOT, L3_PREVIEW, "lineup_phone.png"))
    print("wrote", os.path.join(L3_PREVIEW, "lineup_phone.png"), sheet.size)


L3_ANCHOR = {"sapper_v2": ("sapper_idle_v2.gif", 0), "diver": ("diver_idle.gif", 0), "welder": ("welder_idle.gif", 0)}
L3_TAIL = (" Rendered exactly like the reference images: rich hand-drawn ink-and-gouache animation cel, confident"
           " brush-pen ink outlines of varying weight in deep indigo-brown (never pure black), opaque gouache colours"
           " with crisp shadow shapes, lots of lovingly drawn wear and bright wet rain highlights, chunky squat cartoon"
           " soldiers about three heads tall. Exactly the same design, proportions, colours, gear and size on every"
           " frame, at the same scale across all frames, with the small details in the same places. The whole"
           " subject fits inside the frame with a little margin, its lowest point near the bottom. Nothing else: no"
           " ground, no water, no puddles, no rain streaks, no cast shadow, no other characters, no muzzle flash, no"
           " sparks, no flames, no smoke, no steam, no gas cloud, no bubbles, no splashes, no motion lines, no text."
           " Transparent background.")
L3_CLEAN = (" No insignia, no emblems, no lightning-bolt symbols, no flags, no radios, no antennas, no headsets, no"
            " lanterns, no numbers, no lettering.")
L3_PAINT = (" All painted steel (helmets, the welding mask) is a muted, slightly worn steel blue-grey (about #5d6a7c)"
            " with deeper indigo shadows and one bone-white stripe, exactly as in the reference images; there is NO red"
            " or orange paint anywhere.")
L3_FIRST = "the FIRST reference image (the model sheet)"
L3_WHO = {
    "sapper": (f"the SAPPER of {L3_FIRST} (the second figure from the left), " + L3_SAPPER2.replace(
        "a demolition engineer", "an engineer").replace("WOODEN CHARGE BOX", "WOODEN BOX").replace(
        "FUSE CORD", "CORD")),
    "diver": (f"the DIVER of {L3_FIRST} (the third figure from the left): a stocky enemy frogman in a tight, dark"
              " charcoal rubber diving suit, glossy and wet with bright pale highlights along every edge, a snug rubber"
              " hood with one bone-white stripe over the crown, a round BRASS-RIMMED diving mask with glowing"
              " cyan-green glass, a breathing set of two short polished BRASS cylinders on his back with a ribbed"
              " rubber hose to a brass mouthpiece, a pale canvas belt and chest harness with brass buckles, short"
              " rubber boots; his HARPOON GUN has a polished brass barrel and a dark wooden stock and is loaded with a"
              " long plain steel harpoon whose short, stubby plain iron head sticks out of the muzzle (no barbs, no"
              " fins)"),
    "welder": (f"the WELDER of {L3_FIRST} (the big figure on the right): a BIG, broad, heavy enemy trooper with a"
               " steel blue-grey bucket helmet with one bone-white stripe and a hinged steel WELDING MASK down over his"
               " face with one narrow horizontal eye slit glowing bright cyan-green, a heavy brown LEATHER APRON with"
               " brass rivets glossy with rain, thick leather gauntlets, heavy brown boots, and strapped upright on his"
               " back a tall cream-white GAS BOTTLE with a polished brass valve and cap whose top stands up behind his"
               " head, clearly above his shoulders; a black rubber cable runs from the bottle's valve to the chunky"
               " brass-and-black ARC TORCH with a stubby nozzle in his right hand"),
}
L3_SIDE = "Strict SIDE view (profile) facing RIGHT"
L3_NOSTARS = " Draw NO stars, no swirls, no birds and nothing above his head (the game adds those)."
L3_FLAT = ("he topples over backwards and lands flat on his back with his boots in the air, then lies there dazed;"
           " the last frame holds that pose. Gentle and funny: no blood, no wound")
L3_SEA = ("He is IN THE SEA, but the sea is NOT drawn: his figure simply ENDS at one perfectly straight, level"
          " horizontal line (the water surface) that stays at exactly the same height in every frame, about one"
          " third of the way up from the bottom of the frame; nothing of him is drawn below that line, and he is cut"
          " off cleanly along it; a thin ring of white foam ripples hugs his body right along that line.")


def l3_prompts():
    P = {}
    h = "Using {}, draw a hand-drawn cel animation: 8 frames. "
    s = h.format(L3_WHO["sapper"])
    box = (" He always holds the box AWAY from his body, by its rope handle, at the end of his straight arm; it never"
           " touches his chest and nothing is strapped to him.")
    P["sapper_idle"] = (s + f"{L3_SIDE}: a looping idle, standing in the same spot throughout, leaning back a little"
                        " and holding the box out at arm's length in front of him by its rope handle, the box"
                        " dangling and swaying gently below his hand, his other arm out for balance, shifting his"
                        " weight nervously from boot to boot and glancing about; the box's little lamp is unlit. A"
                        " seamless loop." + box)
    P["sapper_run"] = (s + f"{L3_SIDE}: a seamless 8-frame RUN cycle to the right, drawn on the spot (the game moves"
                       " him): a quick, careful, tiptoeing hurry with a clear stride, the legs well apart at the"
                       " extremes, holding the box out IN FRONT of him at arm's length by its rope handle, the"
                       " box swinging below his hand, his other arm pumping, the coil of cord bouncing on his shoulder,"
                       " the short cape flapping; the lamp is unlit." + box)
    P["sapper_plant"] = (s + f"{L3_SIDE}, in the same spot throughout. He plants the box, playing once. Frame 1:"
                         " standing, the box held out at arm's length by its handle. Frame 2: he drops down onto one"
                         " knee, the box still held out in front. Frame 3: kneeling, he lowers the box by its handle"
                         " toward the ground in front of his knee. Frame 4: the box stands on the ground in front of his"
                         " knee, his hand still on the rope handle. Frame 5: his hand lets go of the handle and comes"
                         " away, open, and the box is NOT drawn any more (the game draws it standing there). Frames 6"
                         " and 7: still kneeling, he looks down at the empty spot and starts to rise, turning his"
                         " head back over his shoulder. Frame 8: he springs up, ready to run off to the right.")
    P["sapper_flee"] = (s + f"{L3_SIDE}: a seamless 8-frame RUN cycle to the right WITHOUT the box (he has left it"
                        " behind), drawn on the spot (the game moves him): a frantic stride with the legs well apart"
                        " at the extremes, his arms pumping wildly, his head turned to glance back over his shoulder"
                        " to the left in fright, the coil of cord bouncing on his shoulder, the short cape flapping. No"
                        " box anywhere.")
    P["sapper_hurt"] = (s + f"{L3_SIDE}: a short hit reaction, playing once, in the same spot. Frame 1: standing,"
                        " the box held out at arm's length by its handle. Frames 2 to 4: he is jolted back by a hit,"
                        " flinching, eyes squeezed shut behind the goggles, the box swinging wildly on its handle at"
                        " the end of his arm but he keeps hold. Frames 5 to 8: he recovers back into the frame 1 pose."
                        + box)
    P["sapper_death"] = (s + f"{L3_SIDE}, playing once. Frame 1: standing, the box held out at arm's length by its"
                         " handle. Frame 2: a hit jolts him and the box drops from his hand and lands upright on the"
                         " ground in front of him, clear of his boots. From frame 3 on the box is NOT drawn any more"
                         " (the game draws it). Frames 3 to 8: " + L3_FLAT + "." + L3_NOSTARS)
    P["sapper_bonk"] = (s + f"{L3_SIDE}: a seamless looping juggle, standing in the same spot. Something has bounced"
                        " off his helmet and he has FUMBLED the box: it flips up off his hand and he juggles it"
                        " frantically out in front of him at arm's length, catching at its rope handle and its corners,"
                        " tossing it up, nearly dropping it, never quite catching it, knees knocking, the lamp unlit."
                        " The box is always out in front of him, away from his body." + L3_NOSTARS)
    d = h.format(L3_WHO["diver"])
    P["diver_idle"] = (d + f"{L3_SIDE}: a looping idle, standing on deck in the same spot throughout, holding the"
                       " loaded harpoon gun at his hip pointing straight right, breathing through the mouthpiece,"
                       " dripping, glancing about. A seamless loop.")
    P["diver_surface"] = (d + f"{L3_SIDE}. {L3_SEA} He SURFACES, playing once, rising straight up in the same spot:"
                          " frame 1: only the top of his hood and the brass rim of his mask show above the line;"
                          " frames 2 to 6: he rises steadily, his head and then his shoulders coming up out of the"
                          " sea; frames 7 and 8: he is up to the middle of his chest, raising the loaded harpoon gun"
                          " out of the water in both hands and levelling it to the right at shoulder height.")
    P["diver_fire"] = (d + f"{L3_SIDE}. {L3_SEA} He is up to the middle of his chest in the sea, in the same spot"
                       " throughout, holding the harpoon gun in both hands at SHOULDER height, levelled straight to"
                       " the right. Frames 1 to 3: aiming, loaded, steady, with only the faintest sway. Frame 4: he"
                       " FIRES: the gun kicks back and up a little and the harpoon is GONE from it (NOT drawn: the game"
                       " draws it in flight). Frames 5 to 8: he lowers the empty gun to his chest, recovering. No"
                       " muzzle flash, no harpoon in flight, no line.")
    P["diver_sink"] = (d + f"{L3_SIDE}. {L3_SEA} He SINKS, playing once, sliding straight down in the same spot,"
                       " holding the EMPTY harpoon gun (no harpoon in it) to his chest: frame 1: up to the middle of"
                       " his chest; frame 3: up to his shoulders; frame 5: only his head; frame 7: only the top of his"
                       " hood; frame 8: only the very top of his hood still showing above the line.")
    P["diver_climb"] = (d + f"{L3_SIDE}. He CLIMBS OUT OF THE SEA over the edge of a quay, playing once. The quay is"
                        " NOT drawn: imagine its flat top as a level line across the right half of the frame, at"
                        " about the middle of the frame's height, ending at a square corner at the frame's centre;"
                        " he is in front of its left end. Frame 1: he hangs from the edge, both gloved hands gripping"
                        " its top at the corner, his head and mask just above the line, his body hanging straight"
                        " down below it. Frames 2 and 3: he hauls himself up, elbows over the edge. Frame 4: his chest"
                        " over it, one knee coming up onto the top. Frame 5: kneeling on the top, the harpoon gun slung"
                        " on its strap. Frames 6 and 7: he pushes himself up to his feet on the top. Frame 8: standing"
                        " on the top just to the right of the corner, the loaded harpoon gun at his hip pointing"
                        " right, exactly as he stands when idle. In every frame his knees and boots never go below"
                        " that top line once they are on it.")
    P["diver_walk"] = (d + f"{L3_SIDE}: a seamless 8-frame WALK cycle to the right, drawn on the spot (the game moves"
                       " him): a slow, heavy, squelching walk in his rubber boots, a clear stride with the legs well"
                       " apart at the extremes, holding the loaded harpoon gun at his hip pointing straight right,"
                       " the brass cylinders bobbing on his back.")
    P["diver_fire_deck"] = (d + f"{L3_SIDE}, standing on deck in the same spot throughout, playing once. Frame 1:"
                            " standing, the loaded harpoon gun at his hip. Frames 2 and 3: he raises it to his"
                            " SHOULDER and aims it straight and level to the right at the height of his own chest,"
                            " loaded, steady. Frame 4: he FIRES: the gun kicks back and up a little and the harpoon is"
                            " GONE from it (NOT drawn: the game draws it in flight). Frames 5 to 8: he lowers the empty"
                            " gun back to his hip. No muzzle flash, no harpoon in flight, no line.")
    P["diver_hurt"] = (d + f"{L3_SIDE}: a short hit reaction, playing once, standing in the same spot. Frame 1:"
                       " standing with the loaded harpoon gun at his hip. Frames 2 to 4: he is jolted back by a hit,"
                       " flinching, his mask knocked askew. Frames 5 to 8: he recovers back into the frame 1 pose.")
    P["diver_death"] = (d + f"{L3_SIDE}, playing once. Frame 1: standing with the harpoon gun at his hip. Frame 2: a"
                        " hit jolts him and the gun flies out of his hands, out of the picture. Frames 3 to 8: " +
                        L3_FLAT + ", his mask askew." + L3_NOSTARS)
    P["diver_bonk"] = (d + f"{L3_SIDE}. {L3_SEA} Something has stamped on his head and pushed him UNDER: a seamless"
                       " loop in the same spot, spluttering: his head bobs down under the line and pops back up again,"
                       " coughing, the mask knocked askew, the mouthpiece out of his mouth, his arms flailing at the"
                       " water; the harpoon gun is lost (not drawn). At his lowest only the top of his hood shows; at"
                       " his highest he is up to his shoulders." + L3_NOSTARS)
    w = h.format(L3_WHO["welder"])
    P["welder_idle"] = (w + f"{L3_SIDE}: a looping idle, standing heavily in the same spot throughout, breathing"
                        " deeply, the arc torch held low in his right hand with its nozzle pointing down and forward,"
                        " unlit, the cable looping to the bottle, the bottle standing up on his back behind his head."
                        " A seamless loop.")
    P["welder_walk"] = (w + f"{L3_SIDE}: a seamless 8-frame WALK cycle to the right, drawn on the spot (the game"
                        " moves him): a slow, heavy, stomping walk, a clear stride with the legs well apart at the"
                        " extremes, the torch held low in his right hand, the apron swinging, the bottle rocking on"
                        " his back but always standing up behind his head.")
    P["welder_ground"] = (w + f"{L3_SIDE}, in the same spot throughout. He GROUNDS THE TORCH in the steel deck,"
                          " playing once. Frames 1 and 2: he raises the torch high in both gauntlets, nozzle pointing"
                          " down. Frame 3: he drives it down hard, stabbing the nozzle onto the ground line just in"
                          " front of his boots, its tip now glowing white-hot blue. Frames 4 to 8: he holds it"
                          " pressed down there, crouched over it, bracing with both hands, the tip glowing. The bottle"
                          " stays upright on his back. No sparks, no flame, no smoke (the game draws those).")
    P["welder_jab"] = (w + f"{L3_SIDE}, in the same spot throughout. He JABS with the torch, playing once. Frames 1"
                       " to 3: he winds up, drawing the torch back past his hip, leaning back. Frame 4: he thrusts it"
                       " forward at arm's length, the nozzle straight out to the right at chest height, its tip"
                       " glowing white-hot blue. Frames 5 to 8: he pulls it back to his side, the tip fading. No"
                       " sparks, no flame (the game draws those).")
    P["welder_hurt"] = (w + f"{L3_SIDE}: a short hit reaction, playing once, standing in the same spot. Frame 1:"
                        " standing, torch held low. Frames 2 to 4: he staggers back heavily from a hit, the bottle"
                        " rocking on his back. Frames 5 to 8: he recovers back into the frame 1 pose.")
    P["welder_death"] = (w + f"{L3_SIDE}, playing once. Frame 1: standing, torch held low. Frame 2: a hit jolts him;"
                         " he drops the torch. Frames 3 to 8: he topples slowly FORWARD and lands flat on his front,"
                         " the gas bottle still strapped on his back pointing along his body, then lies there dazed;"
                         " the last frame holds that pose. Gentle and funny: no blood, no wound." + L3_NOSTARS)
    P["welder_bonk"] = (w + f"{L3_SIDE}: a seamless looping panic, in the same spot. The gas bottle on his back has"
                        " been dented and is VENTING (the game draws the gas): he runs on the spot in a flap, knees"
                        " pumping high, twisting to look back over his shoulder at the valve on top of the bottle and"
                        " flapping at it with both gauntlets, the torch dangling on its cable; the bottle stays on his"
                        " back, standing up behind his head. No gas, no steam, no smoke drawn." + L3_NOSTARS)
    return P


L3_REF = {"sapper_idle": "sapper", "diver_idle": "diver", "welder_idle": "welder"}


def l3_job(name, prompt, refs, w=832, h=832, frames=8, quality="medium", out=None):
    j = l2_job(name, prompt, refs, w=w, h=h, frames=frames, quality=quality, out=out)
    j["name"] = "l3_" + j["name"][3:]
    if out is None:
        j["out"] = f"{L3_OUT}/{name}.{'gif' if frames > 1 else 'png'}"
    return j


def l3_lock(kind):
    what = {"sapper": "soldier", "diver": "frogman", "welder": "big soldier"}[kind]
    return (f" The SECOND reference image is an approved frame of this very {what} from the game: draw EXACTLY that,"
            " with the same proportions and build, the same size of the head and helmet relative to the rest, the"
            " same gear in the same places, the same line weight, level of detail and colours; only the pose and what"
            " the description changes may change.")


def l3_lock_ref(kind):
    what = {"sapper": "soldier", "diver": "frogman", "welder": "big soldier"}[kind]
    return (f" The SECOND reference image is this very {what} cut from the model sheet and enlarged: draw EXACTLY it,"
            " with the same proportions, the same size of the head and helmet relative to the rest, the same gear in"
            " the same places and the same colours.")


L3_RULE = (" A made-up army of no real nation: no gas mask, no badges, no armbands, no collar tabs, no medals, no"
           " long coat, nothing strapped to his body.")


def l3_anim_job(name, p, out=None):
    kind = name.split("_")[0]
    t = L3_TAIL + L2_READ + L3_CLEAN + L3_PAINT
    if kind in L3_V2:
        out = out or f"{L3_OUT}/{name}_v2.gif"
        if name in L3_REF:
            return l3_job(name, p + l3_lock_ref(kind) + t + L3_RULE,
                          [L3_SHEET2, "@" + os.path.join(L3_ANCHOR_DIR, f"{kind}_v2_sheet.png")], out=out)
        return l3_job(name, p + l3_lock(kind) + t + L3_RULE,
                      [L3_SHEET2, "@" + os.path.join(L3_ANCHOR_DIR, f"{kind}_v2.png")], out=out)
    if name in L3_REF:
        return l3_job(name, p + l3_lock_ref(kind) + t,
                      [L3_SHEET, "@" + os.path.join(L3_ANCHOR_DIR, f"{kind}_sheet.png")], out=out)
    return l3_job(name, p + l3_lock(kind) + t, [L3_SHEET, "@" + os.path.join(L3_ANCHOR_DIR, f"{kind}.png")], out=out)


def l3_ref_jobs():
    P = l3_prompts()
    return [l3_anim_job(n, P[n]) for n in L3_REF]


def l3_anim_jobs():
    P = l3_prompts()
    return [l3_anim_job(n, p) for n, p in P.items() if n not in L3_REF]


L3_STILL_TAIL = (" Drawn as hand-inked animation cels in the same style as the reference: brush-pen ink outlines of"
                 " varying weight in deep indigo-brown, opaque gouache colours with crisp shadow shapes, warm"
                 " floodlight from the upper right and cool blue shadow, bright wet rain highlights, lovingly drawn"
                 " wear. Strict side view, as in a side-scrolling game. Only these objects, each on its own with wide"
                 " gaps between them: no ground, no water, no cast shadow, no motion lines, no sparks, no smoke, no"
                 " text, no numbers, no letters. Transparent background.")


def l3_still_jobs():
    proj = ("Three separate game props in a row, all at the same scale, from the FIRST reference image (the model"
            " sheet). LEFT: the sapper's SATCHEL CHARGE lying flat on its bottom on the ground, its lamp OFF: a squat,"
            " boxy satchel of pale bone-white canvas, a little wider than it is tall (5 wide to 4 tall), with leather"
            " straps, two brass buckles and a carrying strap, and one small round electric lamp in a little brass"
            " cage standing on its top flap, its glass dark and unlit. MIDDLE: exactly the same satchel in exactly the"
            " same pose and size, but its lamp is ON: the little glass glowing bright warm amber-red with a small soft"
            " glow round it. RIGHT: the diver's HARPOON, lying perfectly horizontal and pointing RIGHT, as long as"
            " both satchels side by side are wide and more: a long, plain, polished steel rod with a short, stubby,"
            " plain iron cone head on its right end (no barbs, no fins, no flights, no feathers) and a small brass"
            " collar and a plain brass end cap on its left end." + L3_STILL_TAIL + L3_CLEAN)
    balls = ("Three separate characters in a row from the FIRST reference image (the model sheet), each CURLED UP INTO"
             " A TIGHT ROUND BALL as if tumbling head over heels through the air, knees pulled up to the chest, arms"
             " wrapped round the shins, chin tucked, all three drawn at the same scale as on the sheet. LEFT: the"
             " SAPPER (pale buff oilskin cape wrapped round him, steel bucket helmet with its bone-white stripe, brass"
             " goggles with glowing cyan-green lenses; WITHOUT his satchel). MIDDLE: the DIVER (dark glossy rubber"
             " suit, hood with its bone-white stripe, brass-rimmed mask with cyan-green glass, the two brass cylinders"
             " on his back; WITHOUT his harpoon gun). RIGHT: the big WELDER (steel helmet and welding mask with the"
             " glowing cyan-green slit, leather apron, gauntlets, the cream-white gas bottle with its brass cap still"
             " strapped along his back, sticking out a little past the ball; WITHOUT his torch). Each is compact and"
             " round, the helmet at the top." + L3_STILL_TAIL + L3_CLEAN + L3_PAINT)
    box = ("Three separate things in a row, all at the same scale, from the FIRST reference image (the model sheet)."
           " LEFT: the sapper's small WOODEN CHARGE BOX standing on its bottom on the ground, its lamp OFF: a squat box"
           " of pale scrubbed pine planks, a little wider than it is tall (5 wide to 4 tall), dark iron corner"
           " brackets, a loop of thick rope on its lid as the handle, and one small round electric lamp in a little"
           " brass cage standing on the lid, its glass dark and unlit. MIDDLE: exactly the same box in exactly the same"
           " pose and size, but its lamp is ON: the little glass glowing bright warm amber-red with a small soft glow"
           " round it. RIGHT: the SAPPER (the second figure on the sheet: his steel bucket helmet with its bone-white"
           " stripe, brass goggles with glowing cyan-green lenses, his short pale buff oilskin cape and the coil of"
           " pale fuse cord on his shoulder; WITHOUT his box) CURLED UP INTO A TIGHT ROUND BALL as if tumbling head"
           " over heels through the air, knees pulled up to the chest, arms wrapped round the shins, chin tucked, the"
           " helmet at the top, drawn at the same scale as on the sheet." + L3_STILL_TAIL + L3_CLEAN + L3_RULE)
    return [l3_job("proj_still", proj, [L3_SHEET], w=2048, h=1024, frames=1, quality="high"),
            l3_job("tumble_still", balls, [L3_SHEET], w=2048, h=1024, frames=1, quality="high"),
            l3_job("box_still", box, [L3_SHEET2], w=2048, h=1024, frames=1, quality="high")]


def l3_write_anchors(force=()):
    os.makedirs(os.path.join(ROOT, L3_ANCHOR_DIR), exist_ok=True)
    for kind, (fn, i) in L3_ANCHOR.items():
        src = os.path.join(ROOT, L3_OUT, fn)
        out = os.path.join(ROOT, L3_ANCHOR_DIR, f"{kind}.png")
        if not os.path.exists(src) or (os.path.exists(out) and kind not in force):
            continue
        fr = [f.convert("RGBA") for f in ImageSequence.Iterator(Image.open(src))][i]
        l2_square(fr, out)


def main_l3():
    l3_fix_sheet()
    l3_fix_sheet2()
    if "--lineup" in sys.argv:
        l3_lineup()
        return
    l2_write_crops(force="--crops" in sys.argv, sheet=L3_SHEET, boxes=L3_SHEET_BOX, adir=L3_ANCHOR_DIR)
    l3_fix_sheet2()
    l2_write_crops(force="--crops" in sys.argv, sheet=L3_SHEET2, boxes=L3_SHEET2_BOX, adir=L3_ANCHOR_DIR)
    l3_write_anchors(force=tuple(a.split("=")[1].split(",") for a in sys.argv if a.startswith("--anchor="))[0]
                     if any(a.startswith("--anchor=") for a in sys.argv) else ())
    os.makedirs(os.path.join(ROOT, "tools", "specs"), exist_ok=True)
    groups = {"l3_cast_sheet": l3_sheet_jobs(), "l3_cast_sheet2": l3_sheet2_jobs(), "l3_cast_ref": l3_ref_jobs(),
              "l3_cast_stills": l3_still_jobs(), "l3_cast_anims": l3_anim_jobs()}
    for name, jobs in groups.items():
        with open(os.path.join(ROOT, "tools", "specs", f"{name}.json"), "w") as f:
            json.dump(jobs, f, indent=1)
        print(f"tools/specs/{name}.json: {len(jobs)} jobs")


def level_arg(argv):
    for i, a in enumerate(argv):
        if a == "--level" and i + 1 < len(argv):
            return int(argv[i + 1])
        if a.startswith("--level="):
            return int(a.split("=", 1)[1])
    return 1


if __name__ == "__main__":
    if level_arg(sys.argv[1:]) == 2:
        main_l2()
    elif level_arg(sys.argv[1:]) == 3:
        main_l3()
    else:
        main()
