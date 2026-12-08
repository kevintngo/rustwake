# RUSTWAKE — build spec

The creative brief is `PROMPT.md`. This file is the contract between the people building it: the numbers, the
asset names, the file formats and who owns which files. If something here is wrong or impossible, change the
game and note it in your report; do not silently diverge from a name or format that another agent depends on.

Look targets (read these images before doing anything visual):

- `concept/01-keyframe.png` the painting technique everything must match (and zone E, the shore)
- `concept/05-forest-keyframe.png` the game in play as it should look now: calm, readable, enemies in muted
  steel blue-grey (zone A)
- `concept/06-colour-script.png` the five zones of the level, left to right
- `concept/02-hero-sheet.png` the hero model sheet (figure 1 is the side view)
- `concept/03-enemy-lineup.png` the brigade and the captive (left to right: rifleman, rusher, shield trooper,
  grenadier, paratrooper, machine-gun nest, captive)
- `concept/04-boss-sheet.png` The Breaker, facing left

`concept/archive/` holds rejected directions (too clean and flat). Do not use them.

## 0. Hard rules

1. BANNED CONTENT. None of these may appear anywhere (art, backgrounds, props, emblems, icons, effects, names,
   sound): lantern, temple bell, lighthouse, Saturn, flying whale, black cat, moth, train, jellyfish, owl,
   telephone, record, frog, bat, wolf, bee, radio, firework, hummingbird, kettle, ferris wheel, piano, rocket,
   tower block, lightning bolt, hot-air balloon, cello, volcano, lily pad, radio telescope, cricket, campfire,
   wind chime, sunflower, snowflake, starling, shooting star. In practice: no radios, antennas or headsets; no
   rockets, missiles or jetpacks; no lightning-bolt icons (use a chevron or a flame for "power"); no hanging
   lanterns (plain bare bulbs and floodlights are fine); no birds or any animals; no city skyline; no rails or
   rolling stock; no bursts that read as fireworks; music without piano or cello. Every generated image is looked
   at before it is accepted, and an image showing any of these is regenerated.
2. No real-world flags, national markings, unit insignia or readable text on characters or scenery.
3. Original work only: no names, characters, sprites, music or layouts from any existing game.
4. Violence is slapstick. No blood, no gore. Enemies are knocked out with stars and dust.
5. Stay inside your own files (section 9). Other agents are writing the rest at the same time.
6. NO TEXT FOR NOW (user, 2026-12-07; overrides PROMPT.md where they differ). Skip everything that is words:
   no logo lettering, no title or story text, no tutorial or hint text, no stencilled weapon call-outs, no
   worded menus or results screens. The interface is pictures and numerals only: icons for hearts, the loaded
   ammunition, grenades and buttons; plain numerals for rounds, grenades, score and combo; icon buttons for
   start, pause, resume, restart, sound and auto-fire; the GO prompt is the arrow alone; the results screen is
   icons with numbers. Do not generate or pack `logo`; title paintings carry no lettering.

## 1. Units, framing, camera

- 1 world unit is about 1 metre. The simulation uses +y up with the base ground at y = 0. The level runs left to
  right, 240 units long. Highest platform is 3.7, so everything fits the tight phone framing below.
- Scale (screen pixels per unit) is chosen so a minimum width and a minimum height above ground are both visible:
  `ppu = min(viewW / minW, (viewH * groundFrac) / minAbove)`. The framing is deliberately TIGHT on phones so
  the characters are big (see 1a). "Compact" means the window's short side is under 500 CSS px.
  - Landscape (viewW >= viewH), the view is the whole window, `groundFrac 0.80`: compact `minW 12`,
    `minAbove 5.6`; otherwise `minW 14`, `minAbove 6.6`.
  - Portrait: the view is the top 66% of the window at full width (below the top safe-area inset); the bottom 34%
    is the control deck. Inside the view: `groundFrac 0.80`, `minW 9.6`, `minAbove 5.6`.
  - Check: phone landscape 844x390 gives ppu 55.7 (15.2 units wide, hero 86 px, 22% of the screen height);
    phone portrait 390x844 gives ppu 40.6 (9.6 units wide, hero 63 px); desktop 1920x1080 gives ppu 131
    (14.7 wide, hero 203 px).
  - The sim is told the visible width each tick. Enemy engagement distances are capped at 55% of it, and enemy
    projectile speed is `7.5 * clamp(visibleWidth / 15, 0.75, 1)`, so the narrow portrait view stays fair.
- The ground line sits at `groundFrac` of the view height. The camera does not scroll vertically (only shake).
  Below the ground line the ground art continues, then fades to deep indigo.
- Horizontal camera: follows the hero with look-ahead in her facing direction (hero rests about 38% from the
  left when heading right in landscape, 30% in portrait), critically damped, never moves left past the furthest
  point reached minus 4 units, clamps to the level and to the active arena lock.
- Because portrait shows less width, everything that depends on what the player can see is keyed to the camera,
  not to fixed world x: spawn triggers fire when `cam.right` passes them; enemies do not start an attack until
  they are at least 1 unit inside the view; off-screen enemies never shoot.
- Renderer resolution `min(devicePixelRatio, 2)`; drop to 1.5 then 1 if the frame time stays above 20 ms.

## 1a. Readability on a phone (a hard requirement, from the user)

The characters must be easy to see on a phone screen at a glance. Rich painted backgrounds make this easy to get
wrong, so all of the following are required and are checked on a 390 px wide phone in both orientations:

1. SIZE. The hero is never drawn smaller than 60 CSS px tall; on a landscape phone she is about 22% of the
   screen height. If a window would make her smaller, zoom in (raise `ppu`) rather than show more world.
2. THE LANE IS THE CALMEST, LIGHTEST BAND. Between the walk line and about 2.6 units above it, whatever is
   behind the characters is pale, hazy and low in contrast: the view draws a soft warm haze band (a gradient,
   strongest at the walk line, gone by 3 units up) between the `near` layer and the lane, and `near` and `mid`
   art is painted quiet and misty in its lowest part. The ground's top surface is light (wet sand and worn
   steel reflecting the sky). Dark, saturated characters on a pale lane read instantly.
3. OUTLINES. Every character sprite is drawn with a dark indigo contour about 1.5 CSS px wide added in the view
   (a cheap outline pass or pre-baked at pack time), so the silhouette survives downscaling; the hero also gets a
   thin cream outer rim so she is never lost in a crowd. Check that goggles (cyan-green) on enemies and the
   yellow jacket and coral scarf on the hero stay visible at 60 px.
4. NOTHING COVERS THE ACTION. Foreground (`fg`) silhouettes live only in the strip below the walk line and at
   the screen edges; any that would overlap a character fades to 25% opacity. HUD and touch buttons never sit
   on the lane band; in landscape the buttons are translucent until pressed.
5. THREATS POP. Enemy rounds are at least 10 CSS px across with a white core, a hot coral-pink body and a dark
   edge, and pulse slightly; grenades and shells show a ground marker; a blob shadow sits under every character.
6. Post-processing (grade, vignette, grain) must not lower the contrast of the lane: keep the vignette off the
   middle band and the grain very light on phones.
7. PALETTE SEPARATION (user, 2026-12-07: "red on red is hard to see; it does not need to be so themed, just a
   beautiful style that works well together"). The world is warm (coral, gold, peach, rust accents); the cast is
   kept apart from it and from each other. Hero: mustard yellow with a coral-red scarf. Brigade and The Breaker:
   a muted steel blue-grey as in `concept/05-forest-keyframe.png` (remapped from the original oxide red at pack
   time; the constant is at the top of `tools/pack_chars.py`) with the bone-white stripe and cyan-green goggles. The concept sheets still show the
   old red: the packed atlases are the truth. Behind the lane, backgrounds use pale, quiet, varied colours (cream,
   sage, faded sky-blue, pale timber, sand) with rust only as accents: no large saturated red, rust-orange, strong
   yellow or navy at character height. Enemy rounds stay hot coral-pink with a white core.

## 2. Controls

Auto-fire with auto-aim is ON by default when the last input was touch and OFF by default for keyboard and
gamepad; a toggle in the pause menu flips it and is remembered.

| Action | Touch | Keyboard | Gamepad |
| --- | --- | --- | --- |
| Run | floating stick, left half (dead zone 0.22) | A/D, Left/Right | stick, d-pad |
| Crouch, drop through platform | stick down (drop: down + Jump) | S, Down | down |
| Jump (hold for height) | JUMP, 88 px | W, Up, Space | A |
| Roll | ROLL, 68 px | K, X, Shift | B |
| Grenade | GRENADE, 68 px | L, C | Y, RB |
| Fire (manual mode) | FIRE, 80 px, replaces nothing: it appears above JUMP | J, Z, left mouse | X, RT |
| Aim up (manual mode) | automatic | hold W/Up while firing on the ground | up |
| Pause | pause button, top right | P, Esc | Start |

Touch buttons: minimum 64 CSS px visual, hit area extended 12 px, inside `env(safe-area-inset-*)`, pressed state,
`navigator.vibrate(8)` where available. Buttons track their own touch id so holding one never blocks another.
The page never scrolls, zooms, selects text or shows a context menu. Audio unlocks on the first tap or key.

## 3. Hero numbers (tune by feel; these are the starting point)

- Collider 0.7 wide, 1.45 tall (0.85 crouched or rolling). Sprite height 1.55.
- Run 5.2 u/s, acceleration 60 on ground and 40 in air, near-instant stop on ground.
- Jump: apex 2.7 units (platform tiers are at 2.0 and 3.7), 0.36 s to apex (gravity 41.7, launch 15.0), gravity x1.5 when falling, release cuts
  upward speed to 45%, coyote 0.09 s, buffer 0.12 s. Platforms are one-way (land from above, drop with
  down + Jump). Solid blocks and level walls are full AABBs.
- Roll: 4.4 units in 0.34 s in the facing (or held) direction, invulnerable for the first 0.28 s, passes through
  enemies and bullets, cooldown 0.7 s from start, usable on the ground only.
- Health 3 hearts. After a hit: 1.2 s invulnerable with a blink, small knockback. At 0: knock-out animation,
  then respawn at the last checkpoint with full hearts, starting ammunition and 8 grenades; the score keeps
  counting but the combo resets and "hits taken" grows. No lives, no game over screen mid-level.
- Facing: follows the stick. With the stick neutral and auto-fire on, she turns to face the nearest threat
  within 9 units.

## 4. Weapons

Aim solver, every tick: gather shootable targets in the facing half-plane that are on screen and within the
weapon's range, with line of sight. FORWARD mode covers -15 to +22 degrees from horizontal; UP mode covers +22 to
+80. Prefer the nearest target in FORWARD; if none, the nearest in UP; if none, no target. Shots leave the
muzzle at the exact angle to the target (clamped to the mode), or dead level with no target. UP mode plays the
`idle_up` / `run_up` animations. Enemies come first; with no enemy in the cone, crates and captive ropes within
8 units are targets; drums are only auto-targeted when an enemy is inside the blast and the hero is outside it.
Auto-fire shoots whenever there is a target. Manual fire shoots while the button is held, using the same solver.

| Ammunition | Rate | Damage | Notes |
| --- | --- | --- | --- |
| Carbine (default, unlimited) | 7 /s | 1 | speed 24, range 14 |
| MACHINE GUN, 150 rounds | 15 /s | 1 | spread 3 degrees, range 15, heavy brass and shake |
| SHOTGUN, 24 shells | 1.8 /s | 7 pellets x 1.5 | spread 14 degrees, range 6.5, knocks back, staggers shields |
| LAUNCHER, 14 shells | 1.3 /s | 7 in radius 1.9 | arcing shell (speed 15, auto elevation), ignores shields |
| Hand grenade, start 8, max 12 | 0.5 s cooldown | 8 in radius 2.2 | thrown at (7.5, 9.5), one bounce, fuse 1.1 s or on enemy contact |

One special ammunition at a time; a new crate replaces it. Enemy bullets are slow (7.5 u/s), large and bright,
and at most about six are in the air outside the boss fight.

## 5. Enemies

All soldier art faces right in the atlas; the view flips it. "Wind-up" is the telegraph before the attack lands.

| Kind | HP | Move | Attack | Score |
| --- | --- | --- | --- | --- |
| `rifleman` | 3 | walks 1.6 to a spot 5 to 8 units from the hero | wind-up 0.45 s, one bullet at chest height (y 1.0), every 2.2 to 3.0 s | 100 |
| `rusher` | 2 | sprints 5.5 straight in, may come from behind | shovel swing at 0.9 units, wind-up 0.3 s | 150 |
| `shield` | 8 | advances 1.1 | bullets from the front are stopped (ricochet) while the shield is up; lowers it 0.9 s to fire a pistol every 3 s, and is hittable then, from behind, by explosions always, and staggered 0.6 s by the shotgun | 300 |
| `grenadier` | 3 | holds position, often on a platform | lobs a grenade every 3.2 s; it lands with a marker, 0.7 s fuse, radius 1.5 | 200 |
| `para` | 2 | descends 1.6 u/s swaying | one 2-round burst on the way down; on landing becomes a `rifleman` with its remaining HP | 250 in the air |
| `nest` | 22 | fixed, faces left | 5-round bursts at y 1.0 every 2.4 s (crouch or roll); grenades and launcher do double | 500 |
| `drum` (prop) | 2 | | explodes radius 2.2: 6 to enemies, 1 heart to the hero, chains | |
| `crate` (prop) | 2 | | drops what the level says | |
| `captive` | | tied to a post | freed by touching him or shooting the rope: salute, toss a crate, run off | 1000 |

Death: 0.1 s hit-stop, knockback in the shot direction, the death animation, then fade. The helmet (and shovel
or shield) pops off as a bouncing debris sprite.

## 6. Boss: The Breaker (`boss`)

HP 300. Art faces left; it enters from the right through the dock gate and occupies about 7.5 x 5 units. The
lowered dozer blade stops level shots; the turret and commander (above y 2.2) are always hittable (auto-aim UP
finds them, and so does the arena's platform at y 2.0); explosions always count. Touching it costs a heart.
Cycle, with about 1 s between attacks:

1. SHOVE: 0.9 s telegraph (engine revs, blade glints), drives forward 6 units pushing a low wave of scrap
   (0.9 high) that keeps rolling 10 more units at 9 u/s; jump it. Then the blade stays raised 2.5 s (all shots
   land, double damage) while it reverses home.
2. CANNON: three arcing shells onto marked spots near the hero (markers 1.0 s ahead, radius 1.6).
3. MACHINE GUN: a 1.6 s rake of ten rounds at y 1.0; crouch, roll or jump.

Below 66%: two paratroopers drop between cycles, smoke pours from the engine. Below 33%: faster, five shells,
a double shove, fires burning on the hull. Last hit: 0.8 s of slow motion, a 2.2 s chain of explosions, the
commander shot out of the hatch sooty and dizzy, then the tally.

## 7. Level 1, "The Road to the Shore" (x in units)

The setting changed on 2026-12-07 (user: "a more foresty level, more variety, not too noisy"); this section and
10.2 override the world paragraph of PROMPT.md. The level is a journey through five calm, clearly different
places as the light moves from afternoon to sunset. Look targets: `concept/05-forest-keyframe.png` (zone A in
play, and the approved enemy colour) and `concept/06-colour-script.png` (the five zones left to right). The
gameplay beats are unchanged.

| Zone | x | Place, ground | What happens |
| --- | --- | --- | --- |
| A Forest path | 0-55 | huge mossy trunks, misty green depth, light shafts; pale sandy dirt path (`ground_path`) | Two lone riflemen (18, 26). Crate with grenades (30). Three rushers (38). Captive 1 at 46 gives MACHINE GUN. Three riflemen behind sandbags beside a cluster of drums (50). |
| B River crossing | 55-105 | blue-green river, distant waterfall in mist; pebble bank then a timber footbridge (`ground_bank`, `ground_bridge` over 62-82) | Timber platforms: y 2.0 at 60-68 and 72-80, y 3.7 at 66-76. Grenadiers up top (70, 74), riflemen on the first tier, rushers below. Checkpoint 84. ARENA 1, camera locked 84-104: wave 1 four rushers from both sides and two riflemen; wave 2 a shield, two riflemen, a grenadier on the platform at y 2.0 (92-98) and three paratroopers. Heart crate at 100. |
| C Old fort ruins | 105-160 | overgrown grey stone walls and arches; pale flagstones (`ground_flagstone`) | Checkpoint 106. Machine-gun nest at 122 in an archway. Two shields with riflemen behind (132). Captive 2 at 140 gives SHOTGUN. Drums. Rushers from behind (148). |
| D Hillside camp | 160-205 | olive tents, crates, a watch platform, open golden sky; trodden grass (`ground_grass`) | Checkpoint 161. Paratrooper waves (three, then four). Grenadiers behind sandbags. A solid step (y 1.2, 176-180) and a platform (y 2.0, 184-190). Captive 3 at 196 gives LAUNCHER and grenades. Checkpoint 200. |
| E The shore | 205-240 | sunset beach with the cut-open ship hull, sea and sun (the existing shipyard kit); wet sand (`ground_sand`) | ARENA 2, camera locked 212-236, one platform (y 2.0, 216-221). The Breaker. |

A first-time player on a phone should finish in three to four minutes and beat the boss within about three
tries. Every arena and the boss must be beatable without special ammunition.

## 8. Architecture

TypeScript, Vite, PixiJS v8 (`preference: 'webgl'`, `?gpu=webgpu` to opt in). Fonts through Fontsource: one
stencil display face and one condensed sans for numbers.

```
src/
  main.ts          boot, loading, resize and orientation
  sim/             PURE simulation, no DOM, no Pixi: world, physics, hero, weapons, enemies, boss, pickups,
                   director (spawns, arenas, checkpoints), level data, events
  view/            Pixi stage: parallax, sprites from the atlas, effects, camera, post-processing
  input/           keyboard, touch, gamepad -> one InputFrame per tick
  ui/              DOM overlay: HUD, touch controls, title, pause, results
  audio/           Web Audio player driven by src/data/sounds.json
  data/            tunables (defs.ts), level1.ts, atlas/*.json, bg.json, sounds.json
tools/             the art and audio pipeline, the headless bot (tools/sim/bot.ts)
```

- The simulation steps at a fixed 60 Hz: `world.step(input)`. Rendering interpolates. Hit-stop and slow motion
  are simulation time scaling, so they are deterministic.
- Every entity carries `kind`, `x`, `y`, `face`, `anim` (for example `walk`), `animT` (seconds in that
  animation), `flash`. The view is dumb: it draws atlas animation `${kind}.${anim}` at frame
  `floor(animT / dur)` (looping or clamped) with the anchor at (x, y). One-off effects, sounds and shake come from
  a `world.events` queue drained each frame.
- `npm run sim` plays the whole level headless with a simple bot and fails if it cannot finish, if any entity
  leaves the world, or if any NaN appears. Run it before reporting.
- Missing art must never break the game: an animation that is not in the atlas draws as a labelled coloured box
  of the right world size, a missing background layer is skipped, a missing sound is silent.

## 9. Files and owners (first wave)

| Agent | Owns |
| --- | --- |
| CODE | `package.json`, `index.html`, `vite.config.ts`, `tsconfig.json`, `src/**` except the data files below, `tools/sim/**`, `.claude/launch.json` |
| ART-CHAR | `tools/make_chars_spec.py`, `tools/pack_chars.py`, `tools/contact.py`, `art-src/chars/**`, `public/assets/atlas/{hero,rifleman,rusher,shield,grenadier,para,nest,captive,boss*}*.webp`, `src/data/atlas/{hero,enemies,boss}.json` |
| ART-ENV | `tools/make_env_spec.py`, `tools/pack_env.py`, `art-src/{bg,props,fx,ui}/**`, `public/assets/bg/**`, `public/assets/ui/**`, `public/assets/atlas/{fx,props,ui}*.webp`, `src/data/atlas/{fx,props,ui}.json`, `src/data/bg.json` |
| AUDIO | `tools/make_audio_spec.py`, `tools/audio.py`, `art-src/audio/**`, `public/assets/audio/**`, `src/data/sounds.json` |

Shared and read-only for everyone: `tools/fal.py`, `tools/gen.py`, `tools/packlib.py`, `concept/**`, `docs/**`,
`PROMPT.md`. Spec files go in `tools/specs/<your-prefix>_*.json`.

## 10. Asset contract

### 10.1 Atlases

`tools/packlib.py` (helpers lifted from `../last-lantern/tools/pack.py`) scales, trims, anchors and shelf-packs
frames. Each group writes `public/assets/atlas/<sheet>.webp`, a half-size `<sheet>@half.webp`, and
`src/data/atlas/<group>.json`:

```json
{ "sheets": { "hero": { "w": 2048, "h": 1536 } },
  "anims": { "hero.run": { "sheet": "hero", "ppm": 200, "dur": 0.07, "loop": true,
                           "frames": [[x, y, w, h, ox, oy], ...] } } }
```

`ppm` is atlas pixels per world unit at full size; `(ox, oy)` is the anchor inside the frame rectangle (feet
centre for characters, visual centre for effects and projectiles); `dur` is seconds per frame; optional extras:
`loop`, `fire` (frame index where the shot, swing or throw happens), `muzzle` ([x, y] in units from the anchor,
facing right). No sheet larger than 4096 x 4096; split a big cast member across sheets if needed.

Characters. All GIF animations are 8 frames at 832 x 832 unless noted, side view, facing RIGHT (boss: LEFT).

| Key | Kind | Height (units) | ppm | Notes |
| --- | --- | --- | --- | --- |
| `hero.idle` | loop | 1.55 | 200 | carbine level, breathing, scarf moving |
| `hero.run` | loop | | | carbine level and aimed forward, scarf streaming |
| `hero.idle_up`, `hero.run_up` | loop | | | carbine raised about 55 degrees up and forward |
| `hero.crouch` | loop | | | low crouch, carbine level |
| `hero.jump` | once | | | 1 take-off, 2-3 rising, 4-5 apex, 6-7 falling, 8 landing; the view picks frames by vertical speed |
| `hero.roll` | once | | | a forward tumble along the ground |
| `hero.throw` | once | | | overhand lob, release on frame 4 (`fire: 3`), no grenade drawn after release |
| `hero.hurt` | once | | | flinch |
| `hero.death` | once | | | knocked flat, stars, stays down on the last frame |
| `hero.victory` | loop | | | cheer, carbine held up |
| `rifleman.walk` / `.shoot` / `.death` | | 1.45 | 160 | shoot: 1 ready, 2-3 wind-up, 4 fire with recoil (`fire: 3`), 5-8 recover |
| `rusher.run` / `.attack` / `.death` | | 1.40 | 160 | attack lands on frame 4 |
| `shield.walk` / `.attack` / `.death` | | 1.75 | 160 | attack: lowers shield 2-3, pistol shot 4, raises 6-8 |
| `grenadier.walk` / `.throw` / `.death` | | 1.45 | 160 | release on frame 4 |
| `para.descend` (loop), `para.death` | | 3.2 with canopy | 140 | anchor at the soldier's feet |
| `nest.fire` (loop), `nest.wreck` (1 frame) | | 1.5 (2.6 wide) | 160 | anchor bottom centre; frame 0 of `fire` is the idle |
| `captive.tied` (loop), `captive.freed` (once), `captive.run` (loop) | | 1.4 standing | 160 | |
| `boss.drive` (loop), `boss.shove`, `boss.cannon`, `boss.death` | | 5.0 (7.5 long) | 96 | 1024 x 1024 frames, faces LEFT, anchor bottom centre of the tracks |

Effects (`fx.json`, 8-frame GIFs, anchors at the visual centre unless noted): `fx.muzzle` (pointing right, anchor
at the muzzle end), `fx.muzzle_big`, `fx.spark` (bullet on steel), `fx.hit` (dusty puff with a couple of stars),
`fx.explosion` (3.5 units across), `fx.explosion_big` (5.5), `fx.dust` (landing puff, anchor bottom centre),
`fx.smoke` (rising loop), `fx.splash` (anchor bottom centre), `fx.flame` (small loop on wreckage), `fx.stars`
(dizzy loop), `fx.canopy` (parachute collapsing).

Props, projectiles and pickups (`props.json`, single frames cut from sheets): `proj.bullet` (yellow-white tracer
streak), `proj.pellet`, `proj.shell`, `proj.grenade`, `proj.enemy_bullet` (hot coral-pink orb with a white core,
readable on every background), `proj.enemy_grenade`, `proj.cannon_shell`, `proj.brass`, `proj.scrap_wave`,
`prop.crate`, `prop.plank` (crate debris), `prop.drum`, `prop.sandbags` (2.2 wide, 0.9 high), `prop.platform`
(a scaffold plank deck 4 units wide that tiles end to end), `prop.container` (4 x 1.2 solid step), `prop.post`
(the captive's post), `pickup.mg`, `pickup.shotgun`, `pickup.launcher` (ammunition crates with a painted
pictogram of the weapon, no text), `pickup.grenades`, `pickup.heart`, `pickup.medal`, `debris.helmet`,
`debris.shovel`, `debris.shield`.

Interface (`public/assets/ui/*.png` or `.webp`, plus `ui.json` if packed): `logo` (RUSTWAKE, hand-lettered,
transparent), `btn_jump`, `btn_roll`, `btn_grenade`, `btn_fire`, `btn_pause` (round painted steel buttons with a
pictogram), `stick_base`, `stick_knob`, `deck_panel` (riveted steel plate, tiles horizontally), `heart_full`,
`heart_empty`, `icon_carbine`, `icon_mg`, `icon_shotgun`, `icon_launcher`, `icon_grenade`, `go_arrow`,
`title_wide.jpg` (16:9 key art with room for the logo and a start prompt), `title_tall.jpg` (9:16).

### 10.2 Backgrounds

`public/assets/bg/<name>.webp` and `<name>@half.webp`, listed in `src/data/bg.json`:

```json
{ "mid_hull_ribs": { "file": "bg/mid_hull_ribs.webp", "w": 3072, "h": 2048, "layer": "mid",
                     "units": 11, "base": 0.0, "tile": "none", "parallax": 0.45, "zones": ["E"] } }
```

`units` is the suggested height in world units, `base` the suggested height of its bottom edge above the ground
line, `tile` is `none` or `mirror`, `parallax` the layer speed, and `zones` the zones (A to E, section 7) the
piece belongs to. CODE dresses each zone from the pieces tagged for it in `src/data/level1.ts`, and cross-fades
the sky, clouds and far layers between zones over about 12 units of travel.

CALM IS A REQUIREMENT. Every background is large simple shapes, soft mist, a narrow range of muted harmonious
colours and low contrast, with little small detail; each zone has one gentle colour family (see the colour
script). The lane band stays pale and quiet (1a). Nothing behind the lane uses the cast's colours: mustard
yellow, coral red, or the enemies' steel blue-grey.

| Layer (parallax) | Names | What |
| --- | --- | --- |
| `sky` (0) | `sky_day` (A-C), `sky_gold` (D), `sky` (E, exists) | opaque tall skies, 2048 x 2048, drawn to cover the view, cross-faded |
| `clouds` (0.03) | `clouds_day_a`, `clouds_day_b` (A-D), `clouds_a`, `clouds_b` (E, exist) | transparent cumulus banks, mirror-tiled, slow drift |
| `horizon` (0.06) | `sea`, `sun` (E, exist) | |
| `far` (0.1-0.2) | `far_hills_a`, `far_hills_b` (A-D: pale blue-green hills and treetops), `far_wrecks_a`, `far_wrecks_b`, `far_cranes` (E, exist) | hazy, nearly flat |
| `mid` (0.3-0.55) | A: `mid_trees_mist` (tiles), `mid_trunk_a`, `mid_trunk_b`, `mid_trunk_c`, `mid_canopy` (top-anchored foliage band, tiles). B: `mid_waterfall`, `mid_bank_trees`. C: `mid_ruin_arch`, `mid_ruin_tower`, `mid_ruin_wall`. D: `mid_hillside`, `mid_watchtower`, `mid_tents`. E (exist): `mid_hull_ribs`, `mid_hull_bow`, `mid_dockgate` and the other shipyard pieces | big transparent cut-outs |
| `near` (0.8-0.92) | A: `near_ferns` (tiles), `near_log`, `near_marker`. B: `near_river` (tiles; the water band behind the lane), `near_boulders`. C: `near_ruinwall` (tiles, see-through arches), `near_rubble`. D: `near_camp` (tents and crates, low), `near_posts` (tiles). E (exist): `near_fence`, `near_scrap` | just behind the lane, pale and quiet |
| `ground` (1) | `ground_path` (A), `ground_bank` (B), `ground_bridge` (B, 62-82: a timber footbridge deck with posts and rope), `ground_flagstone` (C), `ground_grass` (D), `ground_sand` (E, exists) | 2048 x 640, walk line exactly 20% down, mirror-tiled, painted surface starting at the walk line |
| `fg` (1.3-1.6) | A: `fg_leaves_a`, `fg_leaves_b`, `fg_root`. B: `fg_rocks`, `fg_reeds`. C: `fg_rubble`. D: `fg_grass`. E (exist): `fg_chain`, `fg_bollard`, `fg_net` | dark, soft but painted; bottom strip and corners only |
| overlay | `shafts` (A-C) | soft golden light shafts on transparent, drawn additively over the mid layers |

### 10.3 Sound

`src/data/sounds.json`, files under `public/assets/audio/`:

```json
{ "sfx": { "shot_carbine": { "files": ["sfx/shot_carbine_1.mp3", "sfx/shot_carbine_2.mp3"], "gain": 0.7 } },
  "music": { "level": { "file": "music/level.mp3", "gain": 0.5, "loop": true } } }
```

Names: `shot_carbine`, `shot_mg`, `shot_shotgun`, `shot_launcher`, `enemy_shot`, `enemy_pistol`, `nest_burst`,
`hit_body`, `hit_steel`, `ricochet`, `explosion`, `explosion_big`, `grenade_throw`, `grenade_bounce`, `jump`,
`land`, `roll`, `hurt`, `hero_down`, `pickup_weapon`, `pickup_item`, `heart`, `captive_free`, `captive_thanks`,
`enemy_yelp`, `rusher_yell`, `canopy`, `crate_break`, `drum_hit`, `tank_engine` (loop), `tank_shove`,
`tank_cannon`, `tank_hurt`, `tank_death`, `shell_whistle`, `ui_tap`, `ui_start`, `go`, `combo`, `checkpoint`,
`mission_complete`, `vo_machine_gun`, `vo_shotgun`, `vo_launcher`, `vo_mission_start`, `vo_mission_complete`.
Music: `title`, `level`, `boss`.

## 11. Art bible

Endpoints (fal, `FAL_KEY` is in the environment): `openai/gpt-image-2.6/sunburst/text-to-image` and
`openai/gpt-image-2.6/sunburst/edit` (takes `image_urls`; a value starting with `@` is a local path that
`gen.py` uploads). Useful inputs: `image_size {width, height}` (up to 3840 on a side), `quality` (`medium` for
animation GIFs, `high` for backgrounds and sheets), `background: "transparent"`, `output_format` (`png`, or `gif`
with `frame_count` and `frame_duration_ms` for a drawn animation). Run `python3 tools/gen.py
tools/specs/<file>.json --workers 3 [--only a,b] [--force]`; existing outputs are skipped, the content checker
is flaky on tame prompts and `gen.py` already retries. Read `../last-lantern/tools/make_char_spec.py`,
`make_art_spec.py` and `make_map_spec.py` for prompt patterns that are known to work (reference sheet plus a
fixed style tail, frame-by-frame choreography, "on the spot" treadmill cycles).

Always pass the matching concept sheet as a reference image and say which figure is meant. Style tails to reuse
verbatim (extend, do not paraphrase):

CHARACTER animation tail:
> Exactly the same character on every frame: same design, proportions, colours, gear and size, at the same scale
> across all frames, with the small details (pouches, straps, patches, stripes) in the same places on every
> frame. Rendered exactly like the reference model sheet: rich hand-drawn ink-and-gouache animation cel,
> confident brush-pen ink outlines of varying weight in deep indigo-brown (never pure black), opaque gouache
> colours with crisp shadow shapes and a thin warm coral rim light, chunky squat proportions about three heads
> tall. The whole figure fits inside the frame with a little margin, feet near the bottom. Only this one
> character: no ground, no cast shadow, no other characters, no muzzle flash, no bullets, no smoke, no text.
> Transparent background.

PROP tail:
> Drawn as a hand-inked animation cel prop in the same style as the reference: brush-pen ink outlines of varying
> weight in deep indigo-brown, opaque gouache colours with crisp shadow shapes, warm coral light from the upper
> right and cool teal shadow, lovingly drawn wear (dents, rivets, chipped paint). Strict side view, as in a
> side-scrolling game. Only this object, centred with a little margin: no ground, no cast shadow, no people, no
> text, no numbers. Transparent background.

EFFECT tail:
> Hand-drawn cel effects animation in the manner of classic 1990s arcade and feature-film effects animators:
> opaque painted shapes with crisp edges and a thin coloured ink line on the outer edge, strong clear silhouettes
> that change shape from frame to frame, drawn on twos. Nothing else in frame: no ground, no characters, no text,
> no soft glow, no gradients. Transparent background.

BACKGROUND tail:
> Hand-painted gouache background art for a side-scrolling game, matching the reference keyframe exactly in
> technique, brushwork, palette and golden-hour light (sun low on the right): coral, gold and peach light,
> sea-teal and indigo shadows, oxide red and rust. Strict side view with a level horizon, no perspective
> convergence toward a vanishing point in the middle. No characters, no vehicles in motion, no animals, no birds,
> no text, no numbers, no flags, no lanterns, no antennas.

Depth rules for backgrounds: the further the layer, the paler, bluer, hazier and simpler it is; `far` pieces are
nearly flat blue-violet silhouettes; `mid` pieces have full colour but soft contrast; `near` pieces are a step
darker and quieter than the lane; the lane (`ground`, props, characters) has the strongest contrast and the
cleanest edges; `fg` pieces are near-black indigo with a warm rim. Transparent cut-outs must have clean edges and
nothing floating around them. Enemy rounds and the hero's yellow jacket must read against every piece.

Quality gate for every image before it is packed: open it and look (for a GIF, build a contact sheet with
`tools/contact.py` and look at all frames). Reject and regenerate (adjust the prompt, up to three tries) if it is
off model, changes scale or design between frames, faces the wrong way, has the wrong number of frames or limbs,
has stray objects, a dirty or non-transparent background, baked-in text, or anything from the banned list.

## 12. Budgets

60 fps on a mid-range phone. At most about 220 sprites and 300 particles live. Phones (short side under 500 CSS
px or `deviceMemory <= 4`) load the `@half` sheets and backgrounds. Total download for first play under 25 MB on
phones. No allocation in the per-frame hot path (pool bullets, particles, debris, enemies).

## 13. Done means

Loads with zero console errors and warnings; title to results is playable start to finish with touch only in
landscape and in portrait, and with keyboard only; rotating mid-game works; the boss can be beaten; `npm run
build` and `npm run sim` pass; nothing from the banned list is visible or audible anywhere.
