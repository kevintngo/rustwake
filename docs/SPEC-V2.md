# RUSTWAKE, version 2 changes (2026-12-07)

This file OVERRIDES `docs/SPEC.md` wherever they disagree. Everything in SPEC.md that is not mentioned here
still holds (hard rules, banned list, no text, units and framing, controls layout, audio, atlas basics).

Why version 2 exists. The user played the first build and said, in substance:

1. the level design is a bit boring, and there should be more platforms;
2. the backgrounds are too light and not detailed or interesting enough;
3. characters need more frames or more animations so the animation looks correct, especially when she
   tosses grenades or uses certain weapons, "it doesn't look right";
4. explosions and other effects must be in the right place;
5. the gameplay should be a bit more unique, "so it's not just a metal slug copy".

What the art director saw in the build (the concrete defects to fix):

- The hero has ONE body per action. She never recoils; every weapon is the same carbine sprite; the shotgun
  flash is huge and starts in mid-air ahead of the barrel; the throw animation pops (the gun vanishes and
  reappears), the grenade appears above and ahead of her hand, and her size and build change between idle and
  throw because every animation was normalised on its own.
- She cannot throw or shoot believably while running or jumping, because the body is one sprite.
- The explosion is drawn centred on the impact point, so half of it is under the ground, and it ends in a
  dark brown smoke cloud three units tall that hides the action.
- In portrait the grenade lands beyond the edge of the view.
- A milky haze band covers the whole lane and washes out the backgrounds. Characters look like stickers.
- The level is a flat lane with a handful of platforms.

---

## V2.1 Identity: a stomp-and-gun

The guns mostly fire themselves (auto-fire on touch). The player's skill is in the FEET. Three additions, no
new buttons:

### HOP (automatic)
Landing on an enemy's head bonks it and bounces the heroine.

- Test each tick while the hero is falling (vy < -1): feet within 0.35 of a stompable's head-top, horizontal
  centres within (target half-width + 0.35).
- Bounce: vy = 11.5 (apex about 1.6), or 15.5 (apex about 2.9) if JUMP is held or was pressed in the last
  0.15 s. 0.2 s invulnerable, 0.05 s hit-stop, restores the air BOOT. Event `hop`.
- Effect by target:
  | Target | Effect |
  | --- | --- |
  | `rifleman`, `rusher`, `grenadier` | knocked out at once (anim `bonk`, then fade); double score; drops a medal |
  | `shield` | 3 damage, stunned 2.5 s with the shield down (anim `bonk`); hittable from the front while stunned |
  | `para` in the air | canopy pops (`fx.pop`), he drops (anim `fall`) and is knocked out on landing; double score |
  | `nest` | 6 damage and the gunner is dazed for 4 s (no firing) |
  | `drum`, `crate` | plain bounce, no damage to either (they are things to stand on) |
  | boss commander | see V2.4 |
- Side contact is unchanged: a rusher mid-swing still hurts.

### BOOT (the old ROLL button; the button icon becomes a boot)
- On the ground: a feet-first SLIDE-KICK. Same numbers as the old roll (4.4 units in 0.34 s, invulnerable for the
  first 0.28 s, collider 0.85 tall, cooldown 0.7 s from the start, passes through enemies and bullets).
  Anything puntable it touches is PUNTED:
  | Thing | Result |
  | --- | --- |
  | `drum` | flies (vx 11, vy 6), explodes on the first enemy or solid it touches, or on its second ground bounce |
  | `rifleman`, `rusher`, `grenadier` (stunned or not), stunned `shield` | launched as a tumbling body (anim `tumble`, vx 12, vy 5): he is out, and every enemy he hits takes 3 and is stunned 1 s; up to three hits, then he drops |
  | un-stunned `shield` | the kick staggers it 0.6 s (shield down); no launch |
  | enemy grenade, on the ground or within 0.9 units in the air | returned on a flat arc at the nearest enemy within 9 units (else straight ahead), explodes on contact |
  | boss dud shell | see V2.4 |
  | `crate` | breaks and drops its contents |
- In the air: a DIVE-KICK, 40 degrees below horizontal in the facing direction at 13 u/s until it touches
  something. On an enemy it is a HOP with 4 damage and the tall bounce; on the ground a 0.12 s landing with
  dust. One per airtime; a HOP or a bouncer restores it.

### CHAIN
A counter that rises by one for each: HOP knock-out or stun, each enemy hit by a punted thing, each kill made
while the heroine is airborne, each kill by a returned grenade. It lapses 2.5 s after the last increment and
resets when she is hurt. Score multiplier = 1 + chain, capped at 8. At chain 3 a grenade pickup (+2) pops out
of the last victim, at 6 a heart (grenades if full), at 9 a refill of the current special ammunition. HUD: a
chain icon and a numeral near the score, punching on each step; sound `combo` pitched up a semitone per step.
Events `chain` (with the count) and `chain_end`.

### Teaching without words
World-space hint icons (`ui.hint_hop`, `ui.hint_boot`) bob above the first few teachable things until the
player has done that move twice in the session.

### Grenades
Thrown from the hand at the release frame. If an enemy is within min(7, 0.5 x visible width) ahead, the throw
is solved to land on it; otherwise it lands min(4.5, 0.4 x visible width) ahead. It must always land inside
the view. Throwing does not stop her: legs keep running or stay airborne (V2.3).

---

## V2.2 Level geometry and the new level

### Pieces of geometry (all in `src/data/level1.ts`)
| Kind | Behaviour | Art key |
| --- | --- | --- |
| `ground` span | walkable at y 0 between x0 and x1; where there is no ground span there is a pit | ground strips (bg) |
| `solid` | full AABB block (terraces, walls, steps, logs) | `block.*` |
| `oneway` | land from above, drop with down + JUMP | `plat.*` |
| `moving` | a `oneway` that travels between two points (speed, pause); carries riders | `plat.raft`, `plat.lift` |
| `crumble` | a `oneway` that shakes 0.5 s after the hero lands, falls, and returns after 4 s | `plat.slab` |
| `bouncer` | launches anything landing on it: vy 17.5 (apex about 3.7), or 19.5 (apex about 4.6) with JUMP held; restores the air BOOT | `bouncer.*` (3-frame squash) |
| `water` | a pit with a splash: the hero respawns on the last safe ground she stood on and loses a heart, but never her last one; enemies that fall in are out | `near_river` |

Every geometry piece carries an `art` key and the view draws that sprite; nothing the player can stand on may
be invisible or part of a far background painting.

### Camera
The camera now also moves vertically. While the hero's feet are below 2.5 it sits exactly as in SPEC 1. Above
that it follows so that she stays between 30% and 62% of the view height (dead zone, critically damped, never
snapping), and it leads 1 unit in the direction of vertical travel. Background layers scroll vertically at
their parallax factor times 0.5 (skies and far layers barely move). Level ceiling: 13 units. In portrait the
taller view simply shows more, and vertical sections should look their best there.

### Level 1, "The Road to the Shore", 0 to 250
Positions are starting points to be tuned by play; the STRUCTURE (routes, set-pieces, what each zone teaches)
is the contract. Tier heights 2.0, 3.7, 5.4, 7.0, 8.7 are each one jump (apex 2.7) apart. High routes are
optional and always pay (medals, crates, captives, a safer line). `M` = a trail of medals.

**A. Forest (0-60). Teaches HOP, bouncer, BOOT.** Ground throughout.
- Bough `oneway` y 2.0, 14-20. Snagged parachute canopy `bouncer` 22-24.5 at y 1.0. Rope-and-plank walkway
  `oneway` y 2.0, 26-36. Bracket-fungus shelves `oneway` y 3.7, 30-33 and y 5.4, 34-36.5 (M, heart crate).
  Fallen log `solid` 1.0 high, 40-43. Lookout `oneway` y 3.7, 44-49.
- Rifleman at 13 with `hint_hop`. Rifleman on the bough (17). Grenade crate at 24. Three rushers from the right
  at 30. Grenadier on the walkway (33). Rifleman and captive 1 (MACHINE GUN) on the lookout (46, 48). A lone
  drum at 47 with `hint_boot`, a drum cluster at 50, and three riflemen behind sandbags at 52-55: the punted
  drum is the intended answer.

**B. River crossing (60-112). Teaches moving and crumbling platforms and the paratrooper hop-chain.**
- Ground 60-66, then `water` 66-96, ground from 96.
- Low route at y 0: bridge stub `solid` 66-70; raft `moving` 70.5 <-> 73.5; stone pier `solid` 74-77; long raft
  `moving` 77.5 <-> 84 (3 wide); pier 84.5-87; three `crumble` plank sections 87-91.5; far stub 91.5-96.
- High route: `oneway` y 2.0, 67-71; y 3.7, 72-76 (rifleman); then three or four paratroopers descending in a
  staggered line over 77-84 (spawned when the hero passes 72) to hop across; `oneway` y 3.7, 85-89 (M, heart
  crate).
- Grenadier on the pier (75). Two riflemen and a rusher on the far stub (92-95). Checkpoint 97.
- ARENA 1, camera locked 98-112. `oneway` y 2.0 at 100-104 and 107-111; y 3.7 at 103.5-107.5; a stretched tarp
  `bouncer` at 105-107, y 0.6; drums at 101 and 110. Wave 1: four rushers from both sides, two riflemen on the
  y 2.0 tiers. Wave 2: a shield on the ground, two riflemen, a grenadier on y 3.7, three paratroopers.
  Heart crate at 111 afterwards.

**C. Old fort ruins (112-170). The vertical zone: climb a tower, cross the wall top, come down the far side.**
- Checkpoint 113. Ground throughout. Broken wall `solid` 1.2 high, 118-120.
- The fort wall, `solid`, 130-132, 7.0 high, blocks the lane. The tower in front of it (122-130):
  step blocks `solid` y 1.0, 121-122.5; stone stair `oneway` y 2.0, 122-125.5 (shield trooper);
  timber scaffold `oneway` y 3.7, 126-129.5 (grenadier); cracked slabs `crumble` y 5.4, 122-125.5;
  wall-top gantry `oneway` y 7.0, 124-134, with the machine-gun `nest` at 129.5 facing left along it;
  a small ledge `oneway` y 8.7, 122-124 (M) from which the nest can be hopped on.
  A tarp `bouncer` at 126.5-128.5, y 4.4 is the fast way from the scaffold to the gantry.
- Descent: `oneway` y 5.4, 134.5-138; y 3.7, 138-142 with a drum at 141 to punt down onto what waits below:
  two shields with two riflemen behind them on the ground at 146-152. Checkpoint 144 (on the y 3.7 tier).
- Captive 2 (SHOTGUN) at 156. Rushers from behind at 160. Paratroopers drift in through the open top while
  the hero climbs (two at 124-128 when she first reaches y 3.7).

**D. Hillside camp (170-215). Terraces, tent bounces, watchtowers, the bowling lane.**
- Checkpoint 171. Ground 170-215 with `solid` terraces on top: y 1.2 over 178-190, y 2.4 over 190-202,
  y 1.2 over 202-208.
- Tent canvases (`bouncer`): 173-176 top at y 1.6; 183-186 top at y 2.8; 195-198 top at y 4.0.
- Watchtowers (`oneway` tops): 179-181.5 at y 4.4 (rifleman); 192-194.5 at y 5.9 (grenadier); a tall mast
  platform 199-201.5 at y 7.6 with captive 3 (LAUNCHER and grenades), reached from the third tent or by
  hopping paratroopers.
- A row of three drums on the upper terrace at 199.5-201.5: punted, they fly off the terrace into the squad
  of four on the steps below (204-207). Grenadiers behind sandbags at 187 and 205. Paratrooper waves: three
  over 176-184, four over 190-198. Checkpoint 209.

**E. The shore (215-250). The Breaker.**
- ARENA 2, camera locked 222-246. `oneway` y 2.0, 226-231. A hull-tarp `bouncer` at 223.5-225.5, y 0.6.

A first-time player on a phone should finish in four to five minutes. Every fight must be winnable with
bullets alone; HOP and BOOT make it faster, safer and higher-scoring, never mandatory, except that the nest in
zone C is much easier from above.

---

## V2.3 Animation: the hero is drawn in layers

The heroine is composed from LEGS + TORSO, the way the classic run-and-gun sprites were built, so that she can
run, jump, crouch, shoot any weapon in any direction and throw, all at once, without popping.

### Sim to view contract (fields on the hero entity; `src/sim/types.ts`)
```
pose:    'layered' | 'full'
full:    'slide' | 'dive' | 'hurt' | 'death' | 'victory'     (drawn when pose is 'full', at fullT)
fullT:   seconds
legs:    'idle' | 'run' | 'air' | 'crouch'
legsT:   seconds (run and idle)
airPhase: 0..1 for legs 'air' (0 = launch, 0.5 = apex, 1 = about to land); the view picks frame floor(airPhase * n)
torso:   'hold' | 'fire' | 'throw'
torsoT:  seconds since that state began (fire restarts on every shot; the view plays the recoil cycle once)
weapon:  'carbine' | 'mg' | 'shotgun' | 'launcher'
aimUp:   boolean (which torso set)
aimAng:  the exact shot angle in degrees
squash:  seconds remaining of a landing or bounce squash (the view scales y 0.86, x 1.08 and eases back)
```
Enemies keep the single `anim` / `animT`, with new values `idle`, `hurt`, `bonk`, `tumble`, and for
paratroopers `fall`; the nest adds `idle`, `dazed`; the boss adds `mg`, `dazed`.

### Atlas keys and extra fields (`src/data/atlas/hero.json`)
| Key | Frames | Notes |
| --- | --- | --- |
| `hero.legs.idle`, `hero.legs.run`, `hero.legs.air`, `hero.legs.crouch` | 8 (run may be 12 or 16 if the endpoint allows) | anchor = feet centre on the ground; `"hip": [[x, y], ...]` per frame, in units from the anchor: where the torso attaches |
| `hero.torso.<weapon>.fwd`, `hero.torso.<weapon>.up` | 8: frame 0 is the rest hold, frames 1-7 one recoil cycle (the shotgun's includes the pump, the machine gun loops 1-4) | anchor = the hip point; `"angle"`: the aim angle the set is drawn at (0 and about 55); `"shoulder": [x, y]` rotation pivot; `"muzzle": [[x, y], ...]` barrel tip per frame; `"fire": 1` |
| `hero.torso.throw` | 8 | anchor = hip; `"fire"`: the release frame; `"hand": [x, y]` hand position at release. The gun is held low in the other hand and stays visible in every frame |
| `hero.slide`, `hero.dive`, `hero.hurt`, `hero.death`, `hero.victory` | 8 | full body, anchor = feet centre |

The view draws legs at (x, y), then the torso at the legs' hip point for the current frame, rotated about
`shoulder` by (aimAng - angle) clamped to +-25 degrees, then the muzzle flash at the rotated `muzzle` point of
the current torso frame. Grenades, bullets and casings are spawned by the sim from the same numbers (the sim
reads the atlas JSON for `muzzle`, `hand` and `hip`; the atlas is the single source of truth for those).

### Art requirements (all characters)
- SCALE LOCK. A character must be exactly the same size and build in every animation. Normalise every GIF to a
  fixed, pose-independent measure (for the heroine: helmet width; for soldiers: helmet width), not to the
  bounding box. Prove it with a contact sheet of every animation at one scale with guide lines.
- FEET LOCK. No sliding: grounded frames share one ground line; run cycles are checked against the run speed.
- Each weapon is its own drawing in her hands: the carbine, a belt-fed light machine gun, a pump shotgun, a
  stubby break-open grenade launcher. Cartoonised real guns, same family as the model sheet.
- Enemies gain `idle`, `hurt`, `bonk` (sat down dazed, helmet squashed over the eyes, stars), `tumble` (a
  curled-up spinning body), paratroopers `fall`; the nest `idle`, `dazed`; the boss `mg` and `dazed`
  (commander slumped in the hatch, stars).
- Fallbacks so code never waits for art: a missing `bonk` uses the last `death` frame; a missing `tumble`
  uses a `death` frame spun by the view; a missing layered hero uses the old full-body animations.

### The animation viewer (a required tool)
`/anim.html` (development only): every atlas animation playing at true phone size and at 3x, with the anchor
cross, a ground line, frame stepping and onion skin; a hero composer (choose legs, torso, weapon, aim angle;
shows hip, shoulder and muzzle points and a looping fire test with the real flash); an effects bench
(explosion on the ground line, on a platform and in the air, each with a blast-radius circle; muzzle flash on
each weapon; hop, boot, dust and splash on a ground line). Art and code are both judged in this viewer.

---

## V2.4 Boss changes

The Breaker keeps its HP and cycle. It becomes a HOP and BOOT fight:

- CANNON: the last shell of each volley is a DUD that lies smoking where it lands for 2.5 s (two duds in
  phase 3). BOOT it and it flies back: 25 damage and the blade is knocked up for 2 s (shots land, double
  damage). `hint_boot` shows on the first dud.
- After each SHOVE, while the tank is stopped with the blade raised (2.5 s), and during the MACHINE GUN rake,
  the commander is up in the hatch (head-top about y 4.9). HOP on him: 20 damage, anim `dazed` for 3 s (no
  attacks, double damage). The hull top (about y 3.2) is a `oneway` platform only while the tank is stopped.
  Reach it from the arena platform, the tarp bouncer, or a paratrooper's head.
- Everything is still beatable from the ground with bullets and grenades.

---

## V2.5 Effects are placed by rule

| Effect | Origin in its frames | Placed at | Size rule |
| --- | --- | --- | --- |
| `fx.explosion_ground` | bottom centre | the impact x, on the surface under it (ground or platform top) | fireball width = 2 x blast radius x 0.9 |
| `fx.explosion_air` | centre | the impact point | same |
| `fx.explosion_big` | bottom centre | boss and nest deaths, on their ground line | |
| smoke after an explosion | | three to five small light warm-grey `fx.smoke_puff` sprites rising 1.5 units and fading in 0.6 s; never a single large dark cloud | each at most 0.9 units |
| `fx.muzzle_carbine`, `_mg`, `_shotgun`, `_launcher`, `fx.muzzle_enemy` | left centre (the barrel tip) | the torso's per-frame `muzzle` point, rotated to the shot angle | carbine 0.45 long, mg 0.6, shotgun 0.8 wide cone, launcher a 0.6 smoke ring |
| `fx.hit`, `fx.spark` | centre | where the bullet met the collider, not the entity's centre | |
| `fx.bonk` | centre | the stomped head-top | 1.0 |
| `fx.kick` (a swoosh) | left centre | the hero's leading foot during BOOT | 1.2 |
| `fx.dust_land`, `fx.dust_slide` | bottom centre | the feet, on the surface | |
| `fx.splash_big` | bottom centre | the water line | 1.8 |
| `fx.pop` | centre | a popped canopy | 1.6 |

Each fx animation declares `"origin": "center" | "bottom" | "left"` in the atlas JSON and the packer anchors
its frames accordingly (the same anchor in every frame, never per-frame trimming drift).

---

## V2.6 Look: rich, not pale

The "CALM IS A REQUIREMENT" paragraph of SPEC 10.2 is withdrawn. The target is `concept/01-keyframe.png` and
the title painting for richness, and the new keyframes `concept/07-forest-v2-keyframe.png` and
`concept/08-ruins-v2-keyframe.png` for the level.

- Backgrounds are saturated, deep and detailed, with a wide value range, strong light and landmarks worth
  looking at in every zone.
- Characters read because of LIGHT, not haze: the band of scenery directly behind the lane is a little
  darker, cooler and softer than the cast; the path they stand on is lit; the cast keeps the strongest
  saturation and the crispest edges. Still nothing behind the lane in the cast's colours.
- The view's lane haze drops to a faint, warm ground mist (at most 12% at the ground line, gone by 1.2 units
  up). The dark character outline stays (1.5 CSS px); the cream rim on the hero drops to 35% and is off when
  the scenery behind her is already darker than she is.
- All platform, block and bouncer art is crisp ink-and-gouache like props, lit from the upper left, with a
  clear readable top edge (a lighter top surface line) so that where you can stand is never in doubt.

---

## V2.7 Contracts between the two code agents and the art

### Level data and runtime geometry
```
LevelDef.geo:   Array<{ id: string, kind: 'solid'|'oneway'|'moving'|'crumble'|'bouncer',
                        x0: number, x1: number, y: number,      // y = the top surface
                        h?: number,                              // solids: height (default: down to the ground)
                        art: string,                             // atlas key, for example 'plat.walkway'
                        to?: { x: number, y: number }, speed?: number, pause?: number }>   // moving
LevelDef.water: Array<{ x0: number, x1: number }>
LevelDef.hints: Array<{ x: number, y: number, icon: 'hop'|'boot' }>
world.geo:      runtime array parallel to LevelDef.geo:
                { x0, x1, y, state: 'idle'|'shake'|'fallen'|'squash', t: number }   // the view draws from this
world.cam:      gains y (the world height of the bottom edge of the view), smoothed by the sim
world.hintsDone: { hop: boolean, boot: boolean }
world.chain:    { n: number, t: number }
```
The old `platforms[]` and `solids[]` are migrated into `geo`.

### Platform art (three-slice)
Each `plat.*`, `block.*` and `bouncer.*` atlas entry is one sprite with `"slice": [left, right]` (pixels of
fixed end caps); the view keeps the caps and tiles or stretches the middle to the piece's width. `"top"`: the
pixel row of the standing surface (the view aligns that row to `y`). Bouncers have three frames: rest,
squashed, rebound. Crumbling pieces have two: whole, cracked. Art may hang below the surface (supports, roots,
tent bodies); that is decoration.

Styles the level uses: `plat.bough`, `plat.walkway`, `plat.fungus`, `plat.lookout`, `plat.raft`, `plat.plank`
(crumble), `plat.stair`, `plat.scaffold`, `plat.slab` (crumble), `plat.gantry`, `plat.ledge`,
`plat.watchtower` (with its legs below), `plat.mast`, `plat.deck`; `block.stub`, `block.pier`, `block.log`,
`block.wall_low`, `block.step`, `block.fortwall` (2 x 7, closed gate), `block.terrace` (earth bank with a
grass top, three-slice, drawn down to the ground); `bouncer.canopy`, `bouncer.tarp`, `bouncer.tent`.

### New events (all carry x, y)
`hop` (s: target kind), `bonk`, `boot`, `dive`, `punt` (s: what), `return` (a grenade sent back), `bounce`
(a bouncer), `crumble` (a: 0 shake, 1 fall), `splash`, `pop`, `chain` (a: count), `chain_end`, `dud`.
`explode` gains `g` (1 on a surface, 0 in the air) and `sy` (the surface height) so the view can pick
`fx.explosion_ground` or `fx.explosion_air`.

### New sounds (silent until the files exist)
`bonk`, `boing`, `kick`, `splash`, `pop`, `crumble`, `dud_thunk`. Until then: `bonk` and `kick` fall back to
`hit_body`, `boing` to `jump` pitched up.

---

## V2.8 Files and owners (second wave)

| Agent | Owns |
| --- | --- |
| CODE-SIM | `src/sim/**`, `src/data/defs.ts`, `src/data/level1.ts`, `tools/sim/**` |
| CODE-VIEW | `src/view/**`, `src/ui/**`, `src/input/**`, `src/audio/**`, `src/main.ts`, `index.html`, `anim.html`, `src/dev/**`, `vite.config.ts`, `package.json` |
| ANIM-HERO | `tools/make_hero_spec.py`, `tools/pack_hero.py`, `tools/specs/hero2_*.json`, `art-src/hero2/**`, `public/assets/atlas/hero*.webp`, `src/data/atlas/hero.json` |
| ANIM-CAST | `tools/make_chars_spec.py`, `tools/pack_chars.py`, `tools/specs/chars_*.json`, `art-src/chars/**`, enemy, captive and boss atlas images, `src/data/atlas/{enemies,boss}.json` |
| ENV-BG | `tools/make_bg_spec.py`, `tools/pack_bg.py` (new; start from `pack_env.py`), `tools/specs/bg2_*.json`, `art-src/bg/**`, `public/assets/bg/**`, `src/data/bg.json` |
| KIT-FX | `tools/make_kit_spec.py`, `tools/pack_kit.py` (new; start from `pack_env.py`), `tools/specs/kit_*.json`, `art-src/{props,fx,ui}/**`, `public/assets/ui/**`, the fx, props and ui atlas images, `src/data/atlas/{fx,props,ui}.json` |

`src/sim/types.ts` is CODE-SIM's file and CODE-VIEW's input: the names in V2.3 and V2.7 are fixed by this
document so both can work at once. Read-only for everyone: `tools/fal.py`, `tools/gen.py`, `tools/packlib.py`,
`tools/make_env_spec.py`, `tools/pack_env.py` (kept as reference), `concept/**`, `docs/**`.

If a build or type error is in a file you do not own, it is the owner's work in progress: wait two minutes and
try again; never edit it. Preview images go in `art-src/preview/` with your own prefix.

The image service has refused requests once today with "Exhausted balance". If that error comes back, wait two
minutes and retry, three times at most; if it persists, stop generating, finish everything that does not need
new images, and say exactly what is still missing.

---

## V2.9 Colour: remove the generator's yellow cast, grade per zone (2026-12-07)

The user: "gpt image 2.6 tends to do a yellow-ish tint. I want you to analyze the game colors and styles and
edit/grade it so it looks great. This should be a AAA game."

### What was measured (CIELAB, on the packed art and mock-ups; tools in `art-src/grade/`)
- Highlights are far into yellow: b* +40 to +52 in the brightest 8% of pixels (neutral is 0; warm sunlight is
  about +10 to +18). There are no real whites: the 95th percentile of lightness is only L 68 to 75.
- Shadows are colourless (a*, b* about 0), so there is no warm-cool contrast.
- Hue is piled into orange. In the FOREST mock, saturated pixels are 29% orange and 13% yellow but only 12%
  green; the camp is 55% orange. Every zone trends to the same amber, so the zones look alike.

### The grade (art direction; the prototype with starting numbers is `art-src/grade/proto.py`, the result is
`art-src/preview/grade_before_after.png`)
1. White balance by tonal range: pull b* down hard in the highlights (about -20 to -24 in A, C, D; -14 in B;
   -8 in E), moderately in the mid-tones, and push the shadows cool (b* about -7 to -9, a hint of magenta) so
   shadows are indigo-teal and lights are clean. Light sources that are MEANT to be gold (shafts, sunset
   clouds, the lit path) stay warm, but as a deliberate +12 to +20, not +50.
2. Tone: stretch each piece so true blacks sit near L 7 and the brightest lights near L 94 to 96, with a gentle
   S-curve. No milky lift, no clipped detail.
3. Hue separation: rotate yellow-greens toward true green (about +20 degrees around hue 100), calm
   background oranges (chroma x0.72 to x0.86), lift greens slightly and blues, teals and violets more
   (x1.25 to x1.4). Aerial perspective: the further the layer, the cooler and bluer.
4. A colour script that changes along the level, so each zone has its own family and the journey runs cool to
   warm: A emerald and teal shade with gold light; B aqua, blue-green and white water; C cool grey-violet stone
   with warm top light; D clean golden hour (gold, not amber or pink); E coral, magenta and violet sunset.
5. The cast is graded separately and stays constant across zones: neutral bone-white stripes and metal, clean
   skin, the heroine's mustard and coral kept fully saturated (she pops more once the world is no longer
   yellow), enemies steel blue-grey. Effects stay hot. Platforms and props are a step warmer, lighter and more
   saturated than the scenery behind them.

### Pipeline contract (pack time)
`tools/gradelib.py` (owner: COLOR) exposes
```python
grade(img, role, zone=None, layer=None, name=None) -> PIL.Image   # RGBA in, RGBA out, alpha untouched
# role:  'bg' | 'plat' | 'prop' | 'fx' | 'hero' | 'enemy' | 'boss' | 'captive' | 'ui' | 'title'
# zone:  'A'..'E' (bg pieces shared by several zones pass the first); layer: the bg layer name; name: asset key
```
Every packer calls it on each source image at source resolution, exactly once, just before resizing and
encoding (packers always start from raw sources, so re-packing never grades twice), and after any recolour
step. The call is wrapped so a missing module means "no change":
```python
try:
    from gradelib import grade
except ImportError:
    def grade(img, *a, **k): return img
```
Tuning happens only in gradelib; then the packers are re-run.

### Runtime look (view)
`src/data/look.json` (owner: COLOR; read by the view) gives per zone: `ambient` (a colour and strength, at most
8%, multiplied into characters and props so they sit in the light), `rim` (key-light colour for the hero's rim),
`fog` (colour and strength per far layer), `shadow` (contact-shadow colour and opacity), `grade` (lift, gamma,
gain, saturation for the full-screen pass, all near neutral) and `vignette`. The view cross-fades these between
zones with the sky. The full-screen pass must be NEUTRAL in white balance (the old "warm highlights" term is
removed): the assets carry the colour. Required at runtime: soft contact shadows under every character and prop
on whatever surface they stand on; additive glow sprites on muzzle flashes, explosions and bright pickups
instead of a bloom pass; no banding.
