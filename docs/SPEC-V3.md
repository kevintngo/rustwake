# RUSTWAKE, version 3: more enemies, obstacles, effects and levels (2026-12-07)

Adds to `docs/SPEC-V2.md` and `docs/SPEC.md`; where they disagree this file wins. The user: "let's have more
enemy types, more vfx like various explosions, lightnings, and so on. obstacles and so on. make gameplay and
level design fun. and more variety of levels. you can do a few more levels after this too".

One exception to the banned list (SPEC section 0, item 25, "lightning bolt"): the user has now asked for
lightning EFFECTS by name. Electric arcs, storm lightning and electric weapons are allowed as effects and
hazards. A lightning-bolt ICON, emblem or logo is still not used. Everything else on the list stands.

NO CONTROVERSIAL OR REAL-WORLD IMAGERY (user, 2026-12-08: "make sure going forward we don't have any
controversial imagery or germany imagery or anything like that"). This is a hard rule for every picture, in
every level, and it ranks with the banned list. The enemy is a made-up army with its own shapes:
- Nothing of the Second World War German look, which generated military art drifts to by default: no helmet
  with a flared neck skirt and a brow step (the enemy helmet is a plain ROUND riveted bowl with a short even
  brim, goggles on it); no field-grey greatcoats, peaked officer caps, breeches and tall boots, monocles,
  duelling scars or riding crops; no black, red-white-black or grey-and-black schemes on kit or machines; no
  straight-armed crosses, eagles, wreaths, runes, skull badges, armbands or collar tabs; no sidecar outfit, staff
  car, half-track, tracked mine or tank drawn as a recognisable German type; no gas masks (dust masks and
  goggles only).
- Nothing of ANY real nation, army or movement: no real flags or flag-like banners, roundels, stars, crescents,
  national colours, rank insignia or unit badges; no real uniform copied; no real people. The army's only
  marking is its bone-white stripe on olive.
- No hate, political or religious symbols or buildings; no real wars, atrocities or disasters echoed; no
  ethnic or national caricature in any face or costume; no civilians in harm's way.
- No trooper who reads as a suicide bomber (charges are carried by a handle at arm's length and set down,
  never worn or hugged); no executions, no gore, no blood; captives are plainly unhurt and are freed.
- No lettering anywhere (already a rule), which also keeps slogans and signs out.
If a design could be mistaken for any of this at phone size, change it; when unsure, choose the plainer,
more toy-like shape. Reviewers check every delivery against this list before anything else.

AUDIT OF THE ART MADE BEFORE THE RULE (2026-12-08; I looked at every enemy, boss, vehicle and UI sheet):
- TO REDO: `biker.*` (level 2): a sidecar outfit with a machine-gunner is the single most German-coded
  picture in the project. It becomes a made-up three-wheeler (V3.14). Its V3.17 measurements are void until
  it is redelivered.
- TO REDO: `vulture.cmdr.*` (level 2): a long blue-grey double-breasted coat, and a thin hook-nosed sneering
  face that could be taken for an ethnic caricature. New commander: round-faced, a big walrus moustache (the
  Breaker commander's family), goggles down over his eyes, an olive padded jacket and the bone scarf.
- TO REDO: `sniper.*` (level 1): his peaked field cap becomes a ragged ghillie hood (same pose set).
- TO RECOLOUR: `prop.checkpoint.*`: the pennant is red-white-red in bands, which is a national flag. It
  becomes HER pennant: plain jacket-yellow with a scarf-orange edge, no bands.
- (Withdrawn: the "star" I saw on the wrecked jeep in a boss-arena screenshot was the touch stick's arrow drawn
  over it. The jeep, its wreck and the gunboat carry no markings; checked by the props agent.)
- TO REPLACE: the results screen's combo icon, orange chevrons under a flame, reads as rank stripes. It becomes
  the gold chain links of `icon_chain` with a flame.
- DONE 2026-12-08: gunship commander, checkpoint pennant, medal (now a boot token); level 2 backgrounds checked
  (a real-landmark spire group and two cairns removed); `biker.*` is the three-wheeler and `sniper.*` wears the
  hood (both redelivered on the same keys, fields and frame counts).
- IN HAND (level 3 cast, found at review): the sapper's charge (a pale box with glowing panes and an arched
  handle: a lantern, banned list item 1) becomes a solid drab olive case with one bone band and no glow; the
  diver's olive dome with one lens and a hose (too near a gas mask) gets a BRASS diver's helmet. Both in the
  packer.
- DECIDED (user, 2026-12-08: "Recolour to blue"): the army's GREY-BLUE STEEL paint (helmets, vests, shields,
  the Breaker's hull, and every other picture of a trooper's kit: drivers, gunners, debris, icons) becomes a
  clear toy-soldier BLUE with the bone stripe unchanged (`art-src/preview/audit/army_colours.jpg`, row B;
  about #2c5490 in the mid-tones). It is a pack-time colour step, not new art: sources stay as drawn, and new
  enemies are still DRAWN in the steel blue-grey kit so the same step carries them. Goggles stay turquoise,
  guns stay gunmetal, machines stay olive with the bone stripe.
- GOING FORWARD: troopers' face coverings are drawn as cloth in the army's kit colour with a visible edge at
  the neck (never a brown-black that could be read as skin), and commanders come from one cartoon family:
  round, moustached, in the bucket helmet or a plain cap, never in a peaked cap and greatcoat.
- CHECKED AND KEPT: the bucket-hat rank and file otherwise (no insignia anywhere), the Breaker and its
  commander, the jeep, the gunboat, the gunship's body, the trucks, the pillbox and mortar, the title painting,
  the captives (unhurt, smiling, freed by touch).
- TO REPLACE (added after two agents flagged it): the reward MEDAL, a star on a ribboned disc, is a real
  decoration's shape. It becomes a made-up bronze TOKEN embossed with her boot: no ribbon, star or wreath.

Order of work: (1) level 1 is finished and fun with the additions below; (2) then levels 2 to 4, one at a time,
each through the same pipeline.

---

## V3.1 What makes it fun (rules for every encounter and every level)

1. INTRODUCE, DEVELOP, TWIST, COMBINE. A new enemy or obstacle first appears alone, in a safe spot, where its
   trick is obvious. Next it appears with something familiar. Then with a twist (on a moving platform, over a
   pit, in the dark). Then in a mix. Never two new things at once.
2. EVERY ENEMY HAS FOUR THINGS: a silhouette you know at 60 px, a telegraph of at least 0.5 s, an answer with
   bullets, and a BETTER answer with feet (HOP or BOOT). The feet answer is quicker, safer or pays more.
3. OBSTACLES HURT ENEMIES TOO, and the best plays turn them: a tripped log trap bowls over a squad, a kicked
   mine clears a nest, a boulder flattens the troopers waiting below. Anything the hero sets off counts for her
   CHAIN.
4. RHYTHM. Fights of 20 to 30 seconds alternate with 10 to 15 seconds of movement. Each zone has one set-piece
   people would describe to a friend, and a breather before each arena.
5. TWO ROUTES wherever there is room: the low road is a fight, the high road is a platforming line with a
   reward. Three hidden medal caches per level.
6. FAIR ON A PHONE. Nothing kills from off-screen. Every hazard is readable at phone size and telegraphed with
   shape and sound, not colour alone. After any hit, 1.2 s of grace.
7. ENCOUNTER RECIPES worth using: sniper above + rushers below (look up or look out); shield in front +
   bazooka behind (hop the shield, ride the rocket); jetpacks over a pit (stepping stones that shoot back);
   flamer in a corridor of drums (one kick ends it); heavy in an arena with a bouncer (get above him); mines
   and a rusher (let him find them).

---

## V3.2 New enemies

All soldier art faces right; all recoloured steel blue-grey like the others; all have `idle`, `hurt`, `death`
plus what is listed. "Feet" is what HOP and BOOT do.

| Kind | HP | Behaviour and telegraph | Bullets | Feet | First seen |
| --- | --- | --- | --- | --- | --- |
| `bazooka` | 4 | kneels; a 0.7 s wind-up with a glint on the tube, then a slow fat SHELL (5 u/s, level, smoke trail, blast 1.6; key `proj.rocket`, but it is drawn as a blunt finless shell, see the note under this table) every 3.5 s. Anims `walk`, `fire`, `bonk`, `tumble` | shoot him, or shoot the rocket (1 HP) | HOP on a ROCKET: bounce, and it drops as a dud. BOOT a rocket: it flies back. HOP him: out. Punt him: launched | L1 zone A end |
| `sniper` | 3 (was 2: round F, so he gets his shot) | sits on a high perch; a thin red sight line follows the hero 1.2 s, locks and blinks 0.4 s, then one fast shot down the locked line. Anims `aim`, `fire`, `bonk`, `tumble` | only inside the UP cone, so usually not | break the line (jump, slide, cover), climb, HOP him. Worth 400 | L1 zone C |
| `flamer` | 6 | walks 1.4; inside 3.2 units the pilot flame flares 0.5 s, then a 1.2 s cone of fire 3 long. Fuel tank on his back. Anims `walk`, `spray`, `bonk`, `tumble` | from behind, or any explosion: the tank goes up (`fx.fire_blast`, radius 2.4, hurts his friends, leaves 2.5 s of ground fire) | HOP: 3 and stunned 1.5 s with the tank exposed; HOP again: out. BOOT him stunned: a tumbling firebomb | L1 zone D |
| `jetpack` | 3 | flies at height 3 to 5, bobbing; strafes and drops small bombs (marker, radius 1.2) every 2.5 s. Anims `hover`, `drop`, `spin` (out of control) | UP aim | HOP: the pack sputters, he spirals away and bursts in the air (`fx.airburst`); stepping stones over pits | L1 zone D |
| `heavy` | 26 | a huge trooper with a rotary gun; walks 0.8; spins up 0.8 s (barrels whirr), then a 2 s stream that sweeps from level up to 35 degrees; then vents steam 1.6 s (double damage). Not launchable. Anims `walk`, `spinup`, `fire`, `vent`, `bonk` (staggered), `death` | during the vent | HOP: 4 and it interrupts the spin-up. BOOT: staggers 0.4 s. A punted drum: 10. Get above him | L1 arena 1, wave 3 |
| `boat` (vehicle) | 14 | a small river gunboat that patrols the water; its deck is a moving `oneway`; the deck gunner fires 3-round bursts. Anims `drift`, `fire`, `sink` | the gunner, or the hull | HOP the gunner: out, and the boat becomes a free raft; when the hull dies it sinks over 2 s, still standable | L1 zone B |
| `jeep` (vehicle) | 18 | drives in from the right, stops, the gunner on the back fires bursts; reverses out after 6 s if alive. Bonnet and roll bar are standable. Anims `drive`, `fire`, `wreck` | the gunner or the jeep | HOP the gunner: out; the driver bails; the jeep stays as cover and explodes if shot (`fx.vehicle_blast`) | L1 zone D |

"Rocket" is item 23 on the banned list, so nothing is drawn as a rocket: the bazooka's round is a stubby, blunt,
finless shell from a short recoilless tube; the jetpack is two small turbine cans, never finned boosters; the
words "rocket" in keys (`proj.rocket`, `fx.rocket_flame`) are internal names only (the second is the small burn
at the back of the shell).

Reserved for later levels (designed with their level, V3.6): `biker`, `mortar`, `pillbox`, `diver`, `sapper`
(rolls bomb-barrels you can kick back), `tesla` trooper (arc gun), `welder` (heavy shield with a cutting torch),
and one boss per level.

---

## V3.3 Obstacles and hazards (level 1 set)

Each is level data (`LevelDef.hazards[]`, runtime `world.hazards[]` with `kind, x, y, state, t`), has art, a
telegraph and a sound, and hurts enemies as well as the hero.

| Kind | What it does | Telegraph | Turned against enemies | Zone |
| --- | --- | --- | --- | --- |
| `log_swing` | a log on ropes, set off by a shin-high tripwire or by shooting its release peg; one heavy swing through the lane, then it hangs and sways as a slow `moving` platform | the wire is visible; 0.6 s of creak as the peg goes | knocks out and launches everything in its arc | A |
| `spikes` | a timber spike barricade, 1.0 tall, `solid`, hurts on contact from the side or top | static | explosions and punted things destroy it; enemies will not cross it | A, C |
| `mine` | half-buried; arms 0.35 s after anything steps on it (click), then bursts, radius 1.5 | a dull cap with a pulsing dot | shoot it (2 HP) to clear, or BOOT it: it skids forward as a rolling bomb | D |
| `wire` | a coil of barbed wire: 40% speed and a heart every 1.2 s while inside | static | explosions clear it; rushers go round | D |
| `rockfall` | cracked masonry overhead drops when the hero passes under; lands as a 1.0-high `solid` rubble step | shadow and falling dust for 0.7 s | crushes enemies below | C |
| `boulder` | a stone ball released by a trigger; rolls 20 units down the ruin steps at 6 u/s, crushing | rumble, shake, dust from the top of the steps | crushes enemies; HOP on it to bounce over | C descent |
| `barrage` | a 12-unit stretch under shell fire: shells land on marked circles (1.4 s ahead, the length of the whistle; radius 1.4) in a rolling pattern for as long as the hero is inside | markers, whistle | enemies inside are hit too; craters stay as decals | D |
| `firepatch` | 2.5 s of ground flames left by `fx.fire_blast` | it is fire | enemies will not cross; rushers who do are out | anywhere |
| `drift_log` | logs floating down the river: `moving` platforms that sink 1.5 s after being stood on | bobbing, then bubbling | | B |
| `sandbags` | destructible cover, blocks bullets both ways (10 HP to explosions and punts) | | | A, D |

---

## V3.4 The ARC CASTER (a fifth special ammunition) and lightning

- 40 charges, 4 per second. No projectile: a lightning arc leaps from the muzzle to the nearest target within
  7 units in the aim cone, then CHAINS to up to three more targets, each within 3.5 units of the last. 2 damage
  each, 0.3 s stun, shields do not stop it. It also jumps to drums and mines (setting them off) and to water
  (a 3-unit patch is electrified for 1 s; anything standing in or on it is hit, boats included).
- Each kill by a chained arc counts for the CHAIN.
- The look is procedural, drawn by the view: a jagged bolt re-jittered every two frames for 0.12 s, in two
  passes (a white-hot core and a wide cyan-violet glow, additive), small forks, `fx.arc_hit` at every node,
  `fx.arc_muzzle` at the barrel, a 4% screen flash, the victims flickering to a pale silhouette for two frames
  (no skeletons). Sound `arc_zap`.
- In her hands it is its own gun: a stubby coil gun with a glass cell and copper prongs
  (`hero.torso.arc.fwd`, `hero.torso.arc.up`).
- Level 1: a hidden crate on the forest's top fungus shelf (the first secret) and a crate before the boss.
- Storm lightning as weather and hazard arrives with level 3.

---

## V3.5 Effects library

New art goes in its own atlas (`src/data/atlas/fx2.json`, keys below), every entry with `origin` as in SPEC-V2
V2.5 and a fixed anchor across frames. Sizes are world units. All get the colour grade role `fx`.

| Family | Keys | Notes |
| --- | --- | --- |
| Explosions | `fx.fire_blast` (bottom, 3.4 wide: a rolling fuel fireball), `fx.ground_fire` (bottom, loop, 1.2 wide), `fx.vehicle_blast` (bottom, 4.5 wide: several pops, a wheel and panels thrown), `fx.airburst` (centre, 2.2: flash and a small dark-edged puff), `fx.water_plume` (bottom, 3 tall), `fx.dirt_burst` (bottom, 2.2), `fx.shock_ring` (centre, a flat dust ring racing along the ground, 5 wide), `fx.smoke_column` (bottom, 3.5 tall, light warm grey, rises and thins; never a black blob), `fx.spark_shower` (centre, 1.6) | every explosion in the game picks by cause: grenade and drum use V2's ground and air bursts plus `shock_ring`; fuel uses `fire_blast`; vehicles `vehicle_blast` then `smoke_column`; water hits `water_plume` |
| Debris by material | `fx.burst_wood`, `fx.burst_stone`, `fx.burst_metal`, `fx.burst_canvas`, `fx.burst_sand` (centre, about 1.6) | crates, masonry, vehicles, tents and canopies, sandbags |
| Decals | `decal.crater_a`, `decal.crater_b`, `decal.scorch`, `decal.crack` (static, bottom origin, drawn on the surface, fade after 20 s) | |
| Electric | `fx.arc_hit` (centre, 1.0), `fx.arc_muzzle` (left, 0.6), `fx.zap_loop` (centre, loop, 1.4: crackle over an electrified thing), `fx.bolt_strike` (bottom, 9 tall: a sky bolt hitting the ground, with a ground flash), `fx.bolt_fork` (three static jagged pieces for the procedural bolt) | cyan-white core, violet glow; no bolt icons |
| Weapons | `fx.rocket_flame` (left, loop), `fx.trail_puff` (centre, small, for rocket and launcher trails), `fx.flame_puff` (centre, 4 frames, the flamethrower stream is many of these), `fx.pilot` (left, tiny loop), `fx.steam_vent` (bottom, 1.5 tall), `fx.sight_dot` | |
| Impacts by surface | `fx.hit_dirt`, `fx.hit_stone`, `fx.hit_wood`, `fx.hit_metal`, `fx.hit_water` (centre, about 0.6) | chosen from what the bullet struck |
| Movement | `fx.speedlines` (left, for the dive-kick), `fx.land_ring` (bottom, a quick dust ring), `fx.skid` (bottom) | |
| Ambient particles | `amb.leaf_a`, `amb.leaf_b`, `amb.mote`, `amb.spray`, `amb.ember`, `amb.sand`, `amb.rain` (single small sprites the view scatters per zone) | forest leaves and motes, river spray, ruin dust, camp embers from no fire in particular (sunset-lit ash), shore sand |

Procedural, in the view: the lightning arc; the flamethrower stream; rain; screen flashes; a brief radial
time-slow ring on chain milestones; per-zone ambient emitters; glow sprites. Budgets: at most 400 live
particles on a phone, pooled; no full-screen bloom.

---

## V3.6 The campaign (levels 2 to 4 are built after level 1 passes its playtest)

Familiar run-and-gun places, each with its own palette, obstacles, two or three new enemies and a boss. Level
select is a strip of painted postcards with numerals, no text.

| # | Name | Zones | New enemies | Obstacles | Set-piece and boss |
| --- | --- | --- | --- | --- | --- |
| 1 | The Road to the Shore | forest, river, ruined fort, hillside camp, sunset shore | bazooka, sniper, heavy, boat, jetpack, flamer, jeep | log trap, spikes, rockfall, boulder, mines, wire, barrage | the tower climb; boss: The Breaker (dozer tank) |
| 2 | Canyon Convoy | quarry at noon, a moving convoy of trucks through a red canyon (the ground scrolls; trucks are the platforms), a rope-bridge gorge, the canyon gate | biker, mortar, pillbox | rolling boulders, falling rock, landmines, gaps between trucks, a collapsing bridge, dust gusts that push | jumping truck to truck at speed; boss: an armoured gunship that strafes the convoy, beaten by kicking its dud bombs back and hopping its escorts |
| 3 | Storm Harbour | night docks in a thunderstorm, container stacks and cranes, a pitching warship deck, the bridge | diver, sapper, welder | storm lightning (marked strikes that electrify puddles and steel), waves that sweep the deck, swinging crane loads, slick decks | a fight lit by lightning; boss: the warship's twin gun turret and its captain |
| 4 | The Foundry (V3.19) | the war factory: scrapyard at dawn, press hall, casting floor, assembly hall | crawler, magnet, loader | crane magnets, belts, presses, pours of molten steel, valves and steam vents | a loader walker through the pours; final boss: THE HAMMER, a giant walker with the General aboard |

---

## V3.7 Files and owners (third wave; everyone else keeps what SPEC-V2 V2.8 gives them)

| Agent | Owns |
| --- | --- |
| CAST-2 | `tools/make_cast2_spec.py`, `tools/pack_cast2.py`, `tools/specs/cast2_*.json`, `art-src/cast2/**`, `concept/09-enemy-lineup-2.png`, `public/assets/atlas/{bazooka,sniper,flamer,jetpack,heavy}*.webp`, `src/data/atlas/cast2.json` |
| VFX-2 | `tools/make_fx2_spec.py`, `tools/pack_fx2.py`, `tools/specs/fx2_*.json`, `art-src/fx2/**`, `public/assets/atlas/fx2*.webp`, `src/data/atlas/fx2.json` |
| VEH-HAZ (starts when KIT-FX has finished) | `tools/make_haz_spec.py`, `tools/pack_haz.py`, `tools/specs/haz_*.json`, `art-src/haz/**`, `public/assets/atlas/{boat,jeep,hazards}*.webp`, `src/data/atlas/{vehicles,hazards}.json` |
| SIM-3, VIEW-3 (start when CODE-SIM and CODE-VIEW have finished) | as CODE-SIM and CODE-VIEW |

The game loads every `src/data/atlas/*.json` automatically; a sheet named `x` is `public/assets/atlas/x.webp`
plus `x@half.webp`. All packers call `tools/gradelib.py` as in SPEC-V2 V2.9.

---

## V3.8 Vehicle and hazard art contract (VEH-HAZ makes it; SIM-3 and VIEW-3 use it)

Atlas format as SPEC 10.1 (`sheets`, `anims`; frames `[x, y, w, h, ax, ay]`), all at ppm 160, everything facing
RIGHT (the view flips), nothing with crew, flame, smoke or water baked in unless said. Extra fields per key are
listed; all lengths in the JSON extras are world units relative to the anchor, x to the right, y up.

`src/data/atlas/vehicles.json` (sheets `boat`, `jeep`):

| Key | What | Anchor | Extra fields |
| --- | --- | --- | --- |
| `boat.hull` | a small flat river gunboat, about 5.2 long, deck 0.55 above the waterline, low cabin block at the stern, an empty pintle post near the bow; 2 frames: whole, battered | bottom centre AT THE WATERLINE (the hull below it is drawn, the water band covers it) | `deck: [[x0, x1, y], ...]` standable tops (main deck, cabin roof), `mount: [x, y]` where the gunner's anchor goes, `size` |
| `jeep.body` | an open field car, about 4.3 long, bonnet about 1.05 high, roll bar about 1.9; NO wheels drawn (wheel arches empty), pintle post on the back; 3 frames: with a seated driver, empty seat, burnt wreck | bottom centre on the ground line (where the tyres touch) | `deck` (bonnet, roll bar), `mount`, `wheels: [[x, y, r], ...]`, `size` |
| `jeep.wheel` | one wheel, chunky tyre with clear tread and hub marks so rotation reads | centre | `r` |
| `gunner.idle`, `gunner.fire` | a soldier of the army (steel blue-grey, same build as `rifleman`) from the waist up behind a pintle machine gun with a small splinter plate; `idle` 8 frames scanning, `fire` 8 frames with recoil; used on BOTH vehicles | the foot of the pintle post (bottom centre of the post) | `muzzle: [x, y]`, `fire: <frame>`, `head: [x, y, w]` (the helmet top, for HOP) |
| `gun.empty` | the same gun and post, unmanned, barrel tipped up | as `gunner` | |

When the gunner is hopped the view swaps him for `gun.empty` plus the standard `rifleman.tumble`.

`src/data/atlas/hazards.json` (sheet `hazards`):

| Key | What | Anchor | Extra fields |
| --- | --- | --- | --- |
| `haz.log` | the swinging trap log: a heavy trunk section with rope lashings and two iron rings on top, 3.2 x 0.9 | centre | `rings: [[x, y], [x, y]]` (the view draws the ropes as lines up to the canopy), `top` (standable when hanging) |
| `haz.peg` | the release peg and stake with a knot, 0.5 tall; 2 frames: set, sprung | bottom centre | `wire: [x, y]` (the tripwire is a procedural line from here) |
| `haz.spikes` | a timber spike barricade (sharpened logs lashed in an X row), 1.8 wide x 1.0 tall; 2 frames: whole, smashed stumps | bottom centre | `size` |
| `haz.mine` | a flat dull-metal disc mine half buried in dirt, 0.7 wide; 3 frames: dormant, armed (a small pulsing dot lit), dug out whole (for the kicked, skidding mine; origin centre for that frame) | bottom centre | |
| `haz.wire` | a coil of barbed wire on two short stakes, tileable, 2.0 x 0.8; 2 frames: whole, blown flat | left end, on the ground | `slice`, `mid: "tile"` |
| `haz.crack` | cracked overhead masonry about to fall (an arch block cluster), 2.2 wide, hangs from the top | top centre | |
| `haz.chunk` | the falling masonry cluster, 2.0 wide | centre | |
| `haz.rubble` | the landed rubble step, 2.2 wide x 1.0 tall, flat enough on top to stand on | left end of the standing surface | `top`, `slice`, `inset` (as `block.*`) |
| `haz.boulder` | a rough stone ball 1.9 across with clear cracks and moss patches so rolling reads | centre | `r` |
| `haz.marker` | the shell-landing marker: a flat dashed ring with four inward ticks, seen in perspective as an ellipse 2.8 x 0.7, pale so it reads on any ground; 2 frames (thin, bold) | centre | |
| `proj.shell_fall` | a falling artillery shell, blunt, no fins, 0.9 long, pointing right | centre | |
| `haz.drift_log` | a floating log platform, 3.0 x 0.6, wet bark, a flat top | left end of the standing surface | `top`, `slice` |
| `haz.sandbags` | a sandbag wall 2.0 x 1.1 in 3 damage states (whole, slumped, burst) matching `prop.sandbags` | bottom centre | |

---

## V3.9 Sim and view contract for version 3 (SIM-3 writes the types FIRST, before any behaviour; VIEW-3 draws from them)

Everything in SPEC-V2 V2.7 and the header of `src/sim/types.ts` stands. Additions, with exactly these names:

```ts
// ---- enemies (world.enemies, same pool)
type EnemyKind += 'bazooka' | 'sniper' | 'flamer' | 'jetpack' | 'heavy'
// Enemy.anim values; the view plays `<kind>.<anim>` from src/data/atlas/cast2.json
//   bazooka: idle walk fire hurt bonk tumble death      sniper: idle aim fire hurt bonk tumble death
//   flamer:  idle walk spray hurt bonk tumble death     jetpack: hover drop spin hurt death
//   heavy:   idle walk spinup fire vent bonk hurt death
interface Enemy {
  aimAng: number          // radians, 0 = facing direction, + is up: sniper line, heavy sweep, flamer cone
  sight: 0 | 1 | 2        // sniper: none, tracking, locked (blinking)
  sightX: number; sightY: number   // where the sight line ends (first solid or the view edge)
  spray: number           // flamer: current length of the fire cone in units, 0 when off
  tank: boolean           // flamer: tank exposed (stunned)
  vent: boolean           // heavy: venting, takes double damage
  spinT: number           // heavy: 0..1 barrel spin-up
}

// ---- vehicles (new list; NOT in world.enemies)
interface Vehicle {
  id: number; kind: 'boat' | 'jeep'
  x: number; y: number; px: number; py: number; face: 1 | -1
  hp: number; state: 'in' | 'stop' | 'out' | 'free' | 'wreck' | 'sink' | 'gone'; t: number
  gunner: 0 | 1 | 2       // gone, idle, firing;  gunT: seconds in the current gunner anim
  gunT: number; driver: boolean
  wheel: number           // radians the wheels have turned (jeep)
  tilt: number            // radians (boat bobbing and sinking, jeep braking)
  flash: number           // hit flash 0..1
  decks: { x0: number; x1: number; y: number }[]   // world-space standable tops this tick (from vehicles.json)
}
world.vehicles: Vehicle[]

// ---- enemy shots (EShotKind) and hero shots (ShotKind)
EShotKind += 'rocket'     // the bazooka's blunt shell, key proj.rocket; Shot.ang; hp 1; can be hopped (-> 'dud') or kicked
           | 'bomblet'    // jetpack bomb, key proj.bomblet, falls; EShot.mark = ground x of its marker
           | 'tracer'     // heavy and vehicle gunner rounds (draw as proj.enemy_bullet, 1.4x long)
           | 'arty'       // barrage shell falling, key proj.shell_fall, EShot.ang
ShotKind  += 'rocket_back' | 'mine'   // a kicked shell flying back; a kicked mine skidding (rot)
// the sniper's shot and the flamer's fire are NOT shots: see the events and Enemy.spray

// ---- hazards
interface HazardDef { kind: HazardKind; x: number; y?: number; w?: number; len?: number; trig?: number; dir?: 1 | -1 }
type HazardKind = 'log_swing' | 'spikes' | 'mine' | 'wire' | 'rockfall' | 'boulder' | 'barrage' | 'drift_log' | 'sandbags'
LevelDef.hazards: HazardDef[]
interface Hazard {
  id: number; kind: HazardKind | 'firepatch'
  x: number; y: number; px: number; py: number; w: number
  state: string; t: number; hp: number
  ang: number             // log: swing angle from vertical; boulder and kicked things: rotation
  pivotX: number; pivotY: number; len: number      // log_swing: rope pivot and length
  marks: { x: number; t: number; r: number }[]     // barrage: landing markers, t = seconds to impact
}
world.hazards: Hazard[]
// states.  log_swing: set | creak | swing | hang      spikes: whole | broken       mine: idle | armed | gone
//          wire: whole | flat      rockfall: idle | warn | fall | rubble           boulder: idle | warn | roll | gone
//          barrage: idle | active  drift_log: float | sink | gone                  sandbags: whole | slumped | burst
//          firepatch: burn (t counts down from 2.5)

// ---- the arc caster
AmmoKind += 'arc'
world.arcs: { pts: [number, number][]; t: number; seed: number }[]   // muzzle first, then every node; lives 0.12 s
world.zaps: { x0: number; x1: number; y: number; t: number }[]       // electrified water or steel, t counts down

// ---- events (all carry x, y)
'arc' (n: nodes) 'arc_hit'
'rocket_fire' 'rocket_dud' 'rocket_back'
'sniper_lock' 'sniper_fire' (a: angle, s: length of the streak; the view draws a 0.1 s white streak along it)
'flame_on' 'flame_off' 'tank_burst' 'jet_sputter' 'airburst'
'heavy_spinup' 'heavy_fire' 'heavy_vent'
'veh_arrive' (s: kind) 'veh_wreck' (s: kind) 'veh_sink' 'gunner_out'
'log_creak' 'log_swing' 'log_hit' 'spike_break' 'mine_arm' 'mine_kick' 'wire_cut'
'rock_warn' 'rock_land' 'boulder_start' 'boulder_crush' 'barrage_mark' (a: seconds to impact) 'fire_start' (a: width)
'zap_water' (a: width)
// `explode` gains  cause: 'grenade' | 'drum' | 'launcher' | 'fuel' | 'vehicle' | 'air' | 'mine' | 'shell'
//              and surf:  'dirt' | 'stone' | 'wood' | 'metal' | 'water' | 'sand' | 'air'
// `hit` (a bullet striking something that is not an enemy) gains surf; `debris` (x, y, s: material) when a crate,
// masonry, vehicle, tent, canopy or sandbag breaks: 'wood' | 'stone' | 'metal' | 'canvas' | 'sand'

// ---- levels
// src/data/levels.ts exports LEVELS: LevelDef[] (level 1 only for now); LevelDef.id; the World takes a LevelDef.
```

Which effect plays for what is a DATA TABLE in the view (`src/view/fxTable.ts`), keyed by event, cause and
surface, never a `switch`: V3.5's "picks by cause" column is that table. Missing art falls back to the nearest
V2 effect, never to nothing and never to a labelled box in a normal build (boxes only with `?debug=1`).

Sounds are named after what makes them; the audio layer plays `sfx/<key>` if the file exists and stays silent if
not: `arc_zap, rocket_fire, rocket_dud, sniper_lock, sniper_shot, flame_loop, tank_burst, jet_loop, jet_sputter,
heavy_spinup, heavy_fire, steam_vent, boat_engine, jeep_engine, log_creak, log_whoosh, spike_break, mine_click,
wire_snag, rock_crumble, boulder_rumble, shell_whistle, fire_crackle, zap_water, ram, ram_hit, beach, ride_on,
veh_wreck`. The version 2 set (`bonk, boing, kick, splash, pop, crumble, dud_thunk`) is in the game's audio folder.

ROBUSTNESS RULES (from the first review of the version 2 build):
- No view state may be integrated with an unbounded time step. Clamp the frame dt to 1/30 s at the top of
  `render`, sub-step springs, and reset any value that is not finite. (The camera-kick spring blew up to 1e12
  after one long frame and blanked the screen for the rest of the session.)
- Nothing fog-like, misty or pale is drawn in FRONT of characters, in any zone.

---

## V3.10 Captives are freed by TOUCH only (user, 2026-12-07)

"we shouldn't be able to free hostages by shooting them, we should run to them to touch them".

- The only way to free a captive is for the heroine's body to reach them (the existing touch test in
  `updateCaptives`). Bullets, explosions, punted things and enemy fire pass through captives and do nothing to
  them; auto-aim never targets them or their ropes. Remove every `freeCaptive` call that is not the touch.
- Touching works while running, jumping, sliding or riding past: she does not have to stop. A quick untie
  flourish plays on the captive (`captive.freed`), the knot icon pops, the chain timer is refreshed by 1 s.
- Captives sit where reaching them is the point: up a side route, behind a hazard, on a perch. A tied captive
  shows the small knot icon bobbing above them so a player who has just shot at one learns to walk over.

---

## V3.11 Grounding: nothing floats, nothing looks weightless (user: "make sure all the physics look right and nothing is floating or weird")

A rule for level data, sim and view, checked by tools, not by hope.

EVERYTHING RESTS ON SOMETHING YOU CAN SEE.
1. Platforms. Every `oneway`, `moving`, `crumble` and `bouncer` piece declares how it is held up:
   `GeoDef.support: 'legs' | 'ropes' | 'bracket' | 'trunk' | 'float' | 'self'`.
   - `legs`: posts from the underside down to the next surface below (ground, terrace, another platform).
   - `ropes`: two ropes from the ends up to the canopy or out of the top of the view (bridges, hanging logs).
   - `bracket`: struts back into a wall or trunk that the background really has at that x (ruin slabs, fungus).
   - `trunk`: the piece grows from a tree the view places behind it (boughs).
   - `float`: on water (rafts, logs, boats), with bob and a waterline.
   - `self`: the art already includes its own support (watchtower, mast, lookout, scaffold) and its feet must
     meet the surface below within 0.05 u: level heights are chosen to fit the art, never the reverse.
   The view draws the support from the kit's support pieces (`sup.*`, V3.8b). A platform with no declared or
   drawable support is a level bug. Nothing hangs in the air on its own, including in the boss arena.
2. Props, pickups, hazards, enemies, captives, vehicles: spawn on a surface (`supportY`) unless they fly, fall or
   are tagged `hover` (pickups from a kill may bob 0.25 u above the surface, with a shadow). Stacked props rest
   on each other. If a support is destroyed or crumbles, what stood on it falls.
3. Bodies obey one gravity. Launched, tumbling and dying bodies land on the first surface under them (platforms
   included), bounce at most once, and come to rest there; nothing hovers, sinks into the floor, or slides
   after it has stopped. Bodies over water splash and are gone. Debris, shells, helmets and brass fall, land
   and settle.
4. Riders. Anything standing on a moving piece (raft, lift, boat, swinging log, vehicle deck) moves with it
   exactly: no jitter, no slipping, no one-frame lag; it inherits the piece's velocity when it leaves.
5. Feet. Walk and run animation speed is tied to ground speed (stride locked: no sliding feet, no moonwalking);
   a soldier who stops plays `idle`; turning flips at once. Characters stand ON the surface row: the art's
   feet line is the surface line, on every frame, at every scale (0 to 1 px error at 48 px/unit).
6. Contact. Every grounded thing has a soft contact shadow on the surface it stands on, clipped to that
   surface's ends, shrinking and fading with height when airborne. No shadow on water (a reflection glint
   instead). No shadow hanging past a ledge.
7. Hands and muzzles. Thrown things leave the hand; bullets and flashes leave the muzzle; explosions sit where
   the thing burst (SPEC-V2 V2.5 holds). Hit boxes match what is drawn within 15%.
8. Water. One waterline for sim and view (use -0.3: the sim's -0.4 is changed to match). Floating things sit
   in it with a drawn waterline, bob with a period of 2 to 3 s, and dip 0.05 to 0.1 u when stood on.
9. Scenery. Background landmarks that play pieces attach to (tower, trestles, trunks) sit so the attachment
   lines up; decorative props (tents, crates, posts, lamps) stand on the ground line or a terrace top, never
   on a seam or half over an edge.

TOOLS (required, and their output is part of every report):
- `npm run audit` (sim, headless): loads the level and fails on any spawn, prop, pickup, captive, hazard or
  vehicle that is not on a surface (tolerance 0.02 u) and is not flying or tagged `hover`; any platform without
  `support`; any `self`/`legs` platform whose feet do not meet a surface (uses the art's `hang` from the atlas);
  any two solids overlapping; any jump in the main route or the marked high routes that the hero's jump, hop or
  bouncer cannot make (reachability from the movement constants). Then runs the bot for the whole level and
  fails if any body comes to rest off a surface, any actor's y is below its support, or any rider's offset
  from its platform changes by more than 0.01 u between ticks.
- `/anim.html?strip=A` (also B, C, D, E, or `all`): the whole zone drawn at rest as one long strip at
  48 px/unit (wraps into rows), with every entity at its spawn and every support drawn; `&lines=1` overlays
  the surface rows and anchors. This is what the planner reviews by eye for floating or odd things.
- `/anim.html?feet=1`: every character animation playing on a ground line at 4x with the feet row drawn, and a
  treadmill view (the ground scrolling under the walk and run cycles at the sim's speed) to judge sliding.

### V3.8b Support pieces (KIT-2 makes them; in `props.json`)

`sup.post` (a timber post with a diagonal brace, tiles vertically: `vslice`, `vtile`; 0.35 wide), `sup.rope`
(a hanging rope, tiles vertically, 0.12 wide, a knot at the bottom end), `sup.bracket_wood` (a triangular
timber strut that goes back into a trunk or wall, 0.9 x 0.9), `sup.bracket_stone` (a corbel, 0.7 x 0.6),
`sup.strut_steel` (a riveted girder leg, tiles vertically, 0.3 wide), `sup.chain` (tiles vertically, 0.14).
Also `ui.hint_ride` (a round badge like the other hints: a pair of hands on two gun grips with an arrow in),
`prop.dock` (a short timber jetty end with mooring posts and a coil of rope, 3.0 x 1.2, `top`, `slice`).

---

## V3.12 A ride in every level (user: "have some special mechanics per level too, like riding a mech, or getting on a plane or a boat. like part of the level")

Each level has one stretch, 20 to 40 seconds long, where she takes over a machine. It is part of the route, it
is introduced by taking the machine from the enemy with her feet (the game's identity), it changes what the
buttons do in an obvious way, and it ends in a set-piece. One rule for all rides: the machine has its own
armour, hits go to it first, JUMP always gets her out, and when it is wrecked she is thrown clear unhurt with
1.2 s of grace. A ride is never the only way through: there is a foot route for a player who loses it.

| Level | Ride | How it handles | Set-piece |
| --- | --- | --- | --- |
| 1 The Road to the Shore | THE RIVER RUN: a captured gunboat | below | ram the log boom and beach the boat |
| 2 Canyon Convoy | a captured gun-jeep chasing the convoy across the quarry | auto-scroll; left and right place the jeep in the view, JUMP hops the jeep over gaps and rocks, FIRE is the mounted gun, BOOT is a nitro ram through barricades and bikers | drive up a ramp and leap from the jeep onto the last truck |
| 3 Storm Harbour | a float-plane from the pier to the warship, through the storm | free flight in the view (a side-on shooter), FIRE is the nose gun, GRENADE drops a bomb, BOOT is a barrel roll that slips through flak and lightning | bail out over the deck as the plane is hit |
| 4 The Foundry | a captured loader WALKER (a two-legged cargo machine, about 3 units tall) | heavy and slow; JUMP is a short piston hop, landing is a ground-pound that bonks everything near; BOOT is a claw punch that launches crates, troopers and shield men; FIRE is a rivet cannon; its armour takes the hits | walker against the giant walker: tear the boss's leg armour off by hand |

Shared contract (SIM-3 adds the types with the rest of V3.9):

```ts
Vehicle.owner: 'enemy' | 'hero' | 'none'
Vehicle.ram: number                 // seconds left of the ram surge
Vehicle.armour: number; armourMax   // while the hero owns it
world.hero.ride: number             // id of the vehicle she is operating, 0 when on foot
// while riding: hero.pose = 'full', hero.full = 'mount', hero.fullT; the view draws `hero.mount.idle` or
// `hero.mount.fire` at the vehicle's `mount` point instead of `gunner.*`
interface RideDef { kind: 'boat' | 'jeep' | 'plane' | 'walker'; x0: number; x1: number; v: number }
LevelDef.rides: RideDef[]
world.scroll: { on: boolean; v: number; x0: number; x1: number }   // the camera auto-scrolls while a ride is on
// events: 'ride_on' 'ride_off' 'ram' 'ram_hit' 'ride_hit' 'ride_wreck' 'beach'
// icon ui.hint_ride at the machine until she has ridden once
```

### Level 1: THE RIVER RUN, and the new layout

The river is longer. Everything in SPEC-V2 V2.2 from x 96 on moves +36; nothing else about zones C, D and E
changes. New extents: A 0 to 60, B 60 to 148 (river 66 to 132, checkpoint 133, ARENA 1 134 to 148), C 148 to
206, D 206 to 251, E 251 to 286.

- 66 to 87: the crossing as designed (stub, raft, pier, long raft, the high route with the paratrooper hops),
  ending on the pier at 84.5 to 87, which is now the DOCK (`prop.dock` dresses it).
- 88: the gunboat is moored at the dock, bow to the right, one gunner aboard firing bursts at the pier. First
  meeting with a vehicle: HOP the gunner (or shoot him) and it is hers. `ui.hint_ride` over the deck gun.
- TAKING IT: walking into the deck gun mans it (no button). Controls while manning: LEFT and RIGHT move the
  boat inside the view (2 u/s relative to the scroll); FIRE is the deck gun (heavy tracers, 3 damage, 8 per
  second, auto-aims in a 50 degree cone, UP raises the cone toward bridges and jetpacks); GRENADE throws as
  normal; BOOT is RAM (a 0.6 s surge of +6 u/s, 2 s cooldown: smashes log booms, floating mines' chains and
  enemy boats, and throws their crews); JUMP lets go and jumps (she can hop onto an enemy boat or a soldier
  for the CHAIN and land back on her own deck, which keeps moving with the scroll).
- THE RUN, 88 to 128 at 2.4 u/s (about 17 s plus the fights), camera auto-scrolling with the boat:
  1. 90 to 98, calm: drift logs to weave through, medals in an arc to jump for. Learn left, right and fire.
  2. 98 to 106: a log BOOM across the river with two riflemen standing on it. Ram it (or shoot the lashing).
  3. 106 to 114: two enemy boats, one pulling alongside from behind, one ahead; riflemen on a low rope bridge
     overhead shoot down (UP to answer). Hopping a gunner frees that boat as a spare.
  4. 114 to 122: floating MINES (horned buoys on chains, shoot or steer round; a rammed chain sends the mine
     skidding ahead as a bomb), with paratroopers dropping onto the deck.
  5. 122 to 128: the big boom, a timber gate with a machine-gun nest on it. RAM at speed: the gate bursts
     (`fx.burst_wood`, `fx.water_plume`), the boat rides up the far bank at 128 to 132 and BEACHES (the
     `beach` event: a long skid, she is thrown forward onto the shore in a hop, the boat stays as a wreck).
- ARMOUR 20 on her boat, shown as the hull's battered frame and smoke at 50% and a small bar by the hearts.
  At 0 it sinks over 3 s (still standable). ON FOOT ROUTE: drift logs come down the whole run every 2.5 s
  and enemy boats can be taken, so a player without a boat crosses by hopping; falling in costs a heart and
  puts her back on the nearest log.
- New pieces for it (VEH-HAZ): `haz.boom` (a floating log boom, 3.0 wide x 1.2 above the water, 2 frames:
  whole, smashed; tiles with `slice`), `haz.gate` (the timber river gate, 3.2 wide x 3.4 tall, 2 frames),
  `haz.float_mine` (a horned iron buoy 0.8 across with a ring, centre origin; the chain is `sup.chain`).
- New hero art (ANIM-HERO): `hero.mount.idle` and `hero.mount.fire`: the heroine from the waist up gripping
  the twin handles of the pintle gun, same canvas, anchor and `muzzle` as `gunner.idle` / `gunner.fire` so
  either can sit on the same mount.
- Backgrounds (the background owner): zone B art covers 60 to 148; every placement at x >= 96 moves +36; the
  ride stretch gets its own landmarks so it is not a repeat of the crossing (the waterfall moves to about 110
  as the centrepiece the boat passes; a broken stone bridge; stilt huts on the far bank; reed beds; a
  half-sunk hull), and zone E is repainted to the standard of zones A to D.

## V3.13 Delivered art and sound: the measured contract (read the atlases, these are the notes)

NEW ENEMIES (`src/data/atlas/cast2.json`; sheets bazooka, sniper, flamer, jetpack, heavy; model sheet
`concept/09-enemy-lineup-2.png`; previews `art-src/preview/cast2_states.png`, `cast2_lineup_phone.png`).
Every key has 8 frames. ppm 160, except heavy at 150. Feet anchors with one ground line per animation unless
"origin centre". Extras follow the first wave (`fire`, `muzzle`, `muzzleF`, `loopFrom`, `headTop`).
- bazooka (1.45 u): idle, walk, fire (once, `fire` 4, muzzle), hurt, death, bonk (once, `loopFrom` 3),
  tumble (loop, origin centre). `proj.rocket` 0.90 x 0.34 (origin centre; a blunt finless shell).
- sniper (1.45 u, kneels to aim): idle, aim (loop, muzzle), fire (once, `fire` 1), hurt, death, bonk, tumble.
  The laser sight starts at aim's `muzzle`. There is no walk: he never walks (he is placed, or drops in).
- flamer (1.45 u): idle, walk, spray (loop, `muzzle` = the nozzle: the flame cone starts there), hurt, death,
  bonk (the tank is on top: the HOP that vents it), tumble.
- jetpack (1.28 u, always flying): hover (loop; `jet` / `jetF` = the two can mouths, draw the downwash and
  heat shimmer there, never a flame), idle (= hover), drop (once, `fire` 3, `hand` [0.299, 0.404] = where the
  bomblet leaves), hurt, death, spin (loop, origin centre: the sputtering fall). `proj.bomblet` 0.25 x 0.30.
- heavy (2.2 u tall, 1.6 wide, 1.95 with the gun): idle, walk, spinup (once, muzzle), fire (loop, muzzle;
  drawn level only: the 35 degree sweep is NOT drawn, so the sim sweeps the bullets no more than +-12 degrees
  and the view does not rotate the body), vent (loop, `vent` / `ventF` = the lowered barrel tip:
  `fx.steam_vent` there), hurt, bonk (staggers, does not sit), death. No tumble: a BOOT only staggers him.
  The gun sits 0.1 u higher in `fire` than at the end of `spinup`: blend by holding spinup's last frame for
  one tick less, or accept it.
Known soft spots (accepted): flamer spray and hurt builds +5%; jetpack death turns to three-quarter view;
the sniper's cap has a 2 x 4 px dark mark.

SOUNDS (`src/data/sounds.json`, 28 new keys, all present): as the V3.9 list. Notes that change code:
- `shell_whistle` is 1.39 s long: the barrage marker appears 1.4 s before impact (not 1.0) and the whistle
  starts with the marker.
- Loops: `flame_loop`, `jet_loop`, `heavy_fire`, `boat_engine`, `jeep_engine`, `boulder_rumble`,
  `fire_crackle` (start on the on-event, stop on the off-event or when the source dies or leaves the view by
  more than 4 u; fade 0.1 s; at most one instance per key, volume by the nearest source).
- `arc_zap` has 2 takes (alternate); it fires up to 4 times a second, so no more than one voice at a time.
- Weak takes to revisit if a human listen agrees: jet_sputter, rocket_dud, veh_wreck, log_creak.

VEHICLES AND HAZARDS: `src/data/atlas/vehicles.json`, `hazards.json`; previews
`art-src/preview/haz_vehicles.png`, `haz_obstacles.png`. Units rule: `slice`, `tile`, `inset` and a
three-slice `top` are pixels; everything else is units from the anchor, y up (`haz.gate.top` is units).

HEROINE (`src/data/atlas/hero.json`, sheet `hero2`; previews `art-src/preview/hero2_*.png`): keys and extras as
SPEC-V2 V2.3 plus `hero.torso.arc.*` and `hero.mount.*`. Decisions taken on delivery:
- AIM: up sets are drawn at 39.5 to 54.3 degrees. The view turns a torso at most 32 degrees on the up sets (25
  on the forward sets); the sim's highest aim is 75 degrees (was 80).
- CROUCH is stationary and is drawn FULL-BODY per weapon: `hero.crouch.<weapon>` (8 frames, `fire`, per-frame
  `muzzle`, `headTop`). The sim reads the tallest `headTop` of the five: crouched collider height =
  headTop - 0.06; every bullet meant to be ducked (nest, boss rake, sniper low shot) flies at
  headTop + 0.12 or higher, and that line is also where the shooter's muzzle flash is drawn. Crouched fire is
  level only (UP is ignored while crouched). A grenade thrown while crouched stands her up for the throw,
  collider included.
- SLIDE and DIVE take their contact point from the per-frame `foot`.
- RUN cadence comes from `hero.legs.run.stride` (2.586 u per loop).

---

## V3.14 Level 2: CANYON CONVOY (design; production starts when level 1 passes its playtest)

Look target: `concept/12-canyon-convoy-keyframe.png`. A painted-desert canyon at midday whose colour is a
balance, not all red: banded sandstone in terracotta, cream and mauve, blue-violet shadow sides, sage scrub and
junipers, a turquoise sky with tall white clouds. The play band is in cool shadow so the cast glows against it.
Nothing from the banned list (in particular no trains or rails, no rockets, no radio masts, no balloons).
Everything in V3.1 (fun rules), V3.10 (captives by touch) and V3.11 (grounding) applies. About 600 units long,
most of it at speed.

| Zone | x | What it is | On the player's mind |
| --- | --- | --- | --- |
| A The Quarry | 0 to 70 | on foot: stepped quarry benches of cut stone (solid), timber scaffolds on legs, a stone crusher whose conveyor is a moving platform, a cut block hanging from a crane hook (the log trap's rules with block art), falling rock and one rolling boulder | new enemies taught one at a time: `mortar`, then `pillbox` |
| B The Chase | 70 to 430 | THE RIDE: a gun-jeep at 9 u/s through the canyon after the convoy (about 40 s) | steer, jump, ram, shoot |
| C The Convoy | 430 to 520 | on foot on the roofs of four trucks nose to tail at speed; the road streams by underneath | gaps, low rock arches to duck, bikers alongside |
| D The Gate | 520 to 600 | the boss on the last two trucks, then the canyon gate | the gunship |

NEW ENEMIES (three, each with idle, hurt, death, bonk and tumble as the first wave, plus what is listed)
- `mortar` (HP 3): a kneeling trooper with a stubby tube behind a low wall. Every 3 s a high lob (a marker on
  the ground 1.2 s ahead, radius 1.3, the shell `proj.mortar` is a blunt finless bomb). Counters: his own wall
  hides him from level shots, so jump and shoot down, lob a grenade, or HOP the tube (it jams: `bonk`, 3 s),
  or stand next to him (he cannot aim that close). A BOOTed dud flies back. Anims `load`, `fire`.
  STAGING (2026-12-08, after the art review): he is always on a ledge, bench or truck bed at least 1.5 u
  above the lane he shells, at its lip, so he is seen from below and rounds from below stop on the lip (the
  sniper's rule). Reach his level and he is an ordinary 3 HP target.
- `pillbox` (HP 12, fixed): a low sandbag-and-timber bunker with a firing slit; bursts of four at standing
  height, so the CROUCH passes under them. Proof against bullets from the front. Counters: a grenade through
  the slit, the arc caster, or HOP the roof hatch twice (first hop pops the hatch and stuns the crew 1.5 s,
  second finishes it). The roof is a platform. Frames: whole, hatch open, wrecked; `fire` loop.
- `biker` (HP 4, vehicle 8; the key name stays): REDESIGNED 2026-12-08 under the imagery rule: not a
  sidecar outfit. A made-up fat-tyred THREE-WHEELER, one wheel in front and two behind under a flat load
  deck: the driver sits astride in front, the gunner kneels on the rear deck at a small pintle gun behind a
  plate. Olive with the bone stripe; toy-like, not any real machine. In the chase and the convoy it pulls
  alongside from behind or drops back from ahead, the gunner fires 3-round bursts, then it swerves in to
  ram. Counters: shoot the driver or the gunner, RAM it with the jeep, or HOP the driver (it wobbles off
  and crashes: a stepping stone between trucks). Anims `ride`, `fire`, `swerve`, `crash`. About 3.1 long,
  the driver's head at 1.7, the wreck a platform about 2.1 wide at 0.6, as before.
Returning cast: rifleman, grenadier, shield, bazooka (on truck roofs), jetpack (canyon air), sniper (ledges).

THE RIDE (V3.12 contract, kind `jeep`, 70 to 430 at 9 u/s). A parked gun-jeep at 68 with its gunner asleep at
the gun: HOP him or shoot him, walk into the gun to take it (`ride_on`); the driver is not her concern (it
drives itself). Controls: LEFT and RIGHT place the jeep in the view (4 u/s relative), FIRE the mounted gun
(as the boat's, UP raises the cone), JUMP hops the JEEP (a 1.6 u hop, 0.7 s: over rocks, cracks and low
barricades; wheels leave the ground, dust on landing), BOOT is a NITRO RAM (0.7 s surge, 2.5 s cooldown:
through timber barricades, bikers and boulders), GRENADE as normal. Armour 20; at 0 the jeep wrecks and she is
thrown clear onto a slow supply truck that carries her on (the on-foot fallback: the same beats from a truck
bed, weaker gun).
Beats: (1) 70 to 130 open road: rocks to hop, medals over a ramp. (2) 130 to 200 a rockfall stretch (markers,
then boulders bouncing down the slope across the road) and the first bikers. (3) 200 to 270 timber barricades
with riflemen (ram them), a crack in the road to jump, a low rock arch with a sniper on it. (4) 270 to 350 the
convoy's rear guard: two bikers and a jetpack pair, a mortar truck lobbing shells back along the road (steer
between markers). (5) 350 to 430 the last truck comes into view; a stone ramp at 425: hit it with nitro and
the jeep leaps, she jumps clear onto the truck's canvas roof (a bouncer) as the jeep falls away (`ride_off`).

THE CONVOY (430 to 520, treadmill: the four trucks hold station in the world while the road, wheels and the
canyon stream past at 9 u/s; each truck drifts +-0.6 u against its neighbours so the gaps breathe). Roof
heights 2.4 to 3.0. Truck 1 canvas top (bouncer) with riflemen; truck 2 a flatbed of crates and drums (punt
them forward); truck 3 a tanker (round top, a railing: slippery edges; do not stand on it when it is shot);
truck 4 the armoured lead truck. Falling to the road costs a heart and puts her back on the nearest roof.
Low rock arches sweep through every 8 s (a marker flashes at the right edge 1.2 s ahead: CROUCH or be swept
off the roof). Bikers pull alongside as stepping stones. A captive is tied on truck 2 (touch to free).

BOSS: THE VULTURE, an armoured twin-rotor gunship with the convoy's commander (round, walrus-moustached, goggles
down, olive padded jacket: see the imagery rule's audit) in its open side door, fought on
trucks 3 and 4. HP 60 in two halves. Attacks: (a) a strafing rake along the roofs (a sight line 0.6 s ahead:
jump it); (b) a stick of four blunt dud-prone bombs: the duds lie on the roof 2 s, BOOT one back up into its
belly for 8 and a dazed beat in which it sags low enough to HOP the commander (12); (c) it lowers a rope and
drops two troopers; (d) second half: it flies low and sideways to sweep the roof with its skid (crouch or
jump to the other truck) and drops bazooka troopers on the far truck whose shells can be booted into it.
Its rotor wash pushes her 1 u/s when it hovers close. Death: it spins down behind the canyon wall; the gate
opens; victory on the roof as the convoy stops.

ART LIST (each to the standards and tools of level 1): backgrounds for four zones as repeating canyon tiles
plus landmarks (the quarry with its crusher and crane; stone arches; a rope bridge over a side gorge; the
gate), a `play` layer for quarry benches and cliff brackets, road and roof ground strips, speed streaks as a
view effect (never baked); platform kit: cut-stone blocks, scaffolds, the conveyor, crane hook and hanging
block, ramp, barricade (whole, smashed), four trucks (body, wheels, roofs with their deck lines measured),
the supply truck; cast: mortar, pillbox, biker (+ bike wreck), THE VULTURE (body, rotors as separate spinning
pieces, door commander, dazed, death), `hero` on the jeep = the existing `hero.mount.*` on `jeep.body`'s mount;
sounds: jeep engine and nitro, bike, rotor loop, arch whoosh, truck rumble.

---

## V3.15 Staging rule for special enemies (2026-12-08, after the first bot runs with the new cast)

Finding: with auto-fire at 7 rounds a second the specials died before their telegraph finished (47 bazookas
killed, 0 shells fired). Rule from now on, for every level: A SPECIAL ENEMY MUST GET TO ACT ON SCREEN. Do not
weaken the heroine's gun; stage and armour the special so its telegraph completes, visibly, and so the
counters in its table row stay the answer. Level 1 changes to V3.2:
- bazooka: always behind sandbags or on a ledge 1.2 u up; fires on sight from 11 u (first delay 0.25 s,
  wind-up 0.7 s); HP 5; his SHELL shrugs off bullets (spark): feet, a jump, explosions or the arc answer it.
- sniper: HP 3; rounds from more than 1.5 u below his feet stop on the perch's lip (spark); hurt from his level or
  above, by explosions and the arc.
- flamer: rounds from the front do 0.35 (spark); closes at 2.0 once the pilot flares; enters within 6 u (a
  tent mouth, a ledge).
- jetpack: dips into jump reach for 0.7 s around each drop (the HOP window).
- a heart crate at the boss checkpoint; a respawn gives full hearts.
Check for every new enemy in every level: in the bot's nine runs it must complete its attack at least once
per run on average, and each of its counters must fire at least a few times.

---

## V3.16 More than one level: where things live, and the level 2 art contract (2026-12-08)

Level 1's files stay where they are and are not renamed. Everything made for a later level goes in that
level's own folders, so level 1 never loads it and no level-1 file is touched by a level-2 agent.

| What | Level 1 (unchanged) | Level N (N = 2, 3, 4) |
| --- | --- | --- |
| background pictures | `public/assets/bg/*.webp` | `public/assets/bg/lN/*.webp` (`file` in the json is `bg/lN/x.webp`) |
| background data | `src/data/bg.json`, `src/data/bg_layout.json` | `src/data/lN/bg.json`, `src/data/lN/bg_layout.json` |
| atlas sheets | `public/assets/atlas/*.webp` | `public/assets/atlas/lN/*.webp` |
| atlas data | `src/data/atlas/*.json` (loaded for every level: the heroine, effects, UI, shared cast) | `src/data/atlas/lN/*.json` (loaded only for level N) |
| art sources, specs | `art-src/**`, `tools/specs/*` | `art-src/lN/**`, `tools/specs/lN_*.json` |
| level table | `src/data/level1.ts` | `src/data/levelN.ts` |
| previews | `art-src/preview/` | `art-src/preview/lN/` |

Rules:
- Atlas KEYS stay global and must not collide with any level-1 key. New kinds take new names (`mortar.*`,
  `pillbox.*`, `biker.*`, `vulture.*`, `truck.*`, `l2.*` for level-only props).
- Packers take a level option (`--level 2`) rather than being copied. With no option they behave exactly as
  today. A level-2 pack must not rewrite, re-grade or delete any level-1 output.
- The grade (`tools/gradelib.py`) gets rows per level and zone (`zone="2A"` ... `"2D"`); level-1 rows are not
  edited. Level 2's target is the keyframe `concept/12-canyon-convoy-keyframe.png`.
- Until the loader is made level-aware (VIEW-3, after level 1 passes), nothing in `lN` folders is loaded by
  the game. Art agents prove their work with their own preview sheets and mock-ups at phone scale
  (844×390 and 390×844 at 48 px per unit), composed from the packed, graded output.
- Shared with level 1 and reused as is: the heroine, effects, UI, the first-wave and second-wave cast, and
  `jeep.*` (the gun-jeep she rides in level 2 is the level-1 jeep; she takes the gunner's place).

LEVEL 2 SIZES (units; 48 px per unit on a phone; the heroine stands 1.5 tall)

| Thing | Size | Notes |
| --- | --- | --- |
| mortar trooper | 1.15 tall kneeling | his wall is a separate key `mortar.wall` 1.5 × 0.75, so it stays when he falls |
| `proj.mortar` | 0.5 × 0.3 | blunt, finless; 4 tumbling frames |
| pillbox | 3.2 × 1.5 | flat roof, a walkable deck at 1.5; slit at 1.0; states whole, hatch open, wrecked |
| biker | 3.1 long, driver's head at 1.7 | a made-up three-wheeler with a rear gun deck (NOT a sidecar outfit: see the imagery rule); wreck 2.6 × 0.9 with a deck line |
| trucks | 8.5 to 10 long, roof 2.4 to 3.0 | wheels separate (they spin); cab at the right (they drive right) |
| THE VULTURE | body 8 × 3.2, rotors 5.5 across each | rotors, door gunner-commander and rope are separate pieces |
| low rock arch | 7 wide, underside 1.1 above a roof | sweeps right to left over the roofs |
| canyon wall tile | 9 to 11 tall | seamless left to right: zones C and D stream past without end |

---

## V3.17 Level 2 delivered art: the measured contract (the atlases are the truth; these are the notes)

All under `src/data/atlas/l2/` and `public/assets/atlas/l2/`; backgrounds under `src/data/l2/` and
`public/assets/bg/l2/`. Units from each key's anchor, y up. Nothing here is loaded by the game yet.

TRUCKS (`l2/vehicles.json`, sheet `trucks`; anchor on the ground under the body's middle; cab at the right)

| Key | Size | Decks [x0, x1, y] | Wheels | Notes |
| --- | --- | --- | --- | --- |
| `truck.1` | 9.5 × 2.99 | canvas −4.43..1.64 @ 2.98 (`bouncer`), cab 1.66..3.28 @ 2.77, bonnet 3.36..4.5 @ 1.87 | x −2.72, −1.09, 3.43; r 0.478 | `truck.1.canvas` taut/half/full, tops 2.98 / 2.75 / 2.44 |
| `truck.2` | 9.0 × 2.76 | bed −3.76..1.56 @ 1.65, cab 1.61..3.16 @ 2.76, bonnet @ 1.96 | x −2.64, −0.95, 3.16; r 0.518 | the bed is low: crates (level-1 props) fill the step |
| `truck.3` | 9.5 × 3.07 | walkway −4.13..1.83 @ 2.61, cab 1.93..3.46 @ 2.77, bonnet @ 1.90 | x −3.08, −1.57, 3.25; r 0.525 | `hatches` [−2.86, 2.85], [0.67, 2.85]; `rail` 3.04 |
| `truck.4` | 9.0 × 2.95 | box −4.16..1.54 @ 2.95, cab 1.56..2.94 @ 2.66, bonnet @ 1.90 | x −2.07, −0.58, 2.81; r 0.498 | the armoured lead truck |
| `truck.supply` | 7.0 × 2.53 | bed −3.19..0.36 @ 1.58, cab 0.37..2.13 @ 2.53, bonnet @ 1.76 | x −1.95, 2.01; r 0.548 | `mount` [0.03, 1.58] (as `jeep.body`'s), `crew` [−1.58, 1.58] |

`truck.wheel` is one sprite drawn at r 0.5, centre anchor: scale to each body's r. Couplings are in the json.

OBSTACLES (`l2/hazards.json`, sheet `haz`)
- `l2.barricade` 3.0 × 1.3 (top beam −1.41..1.41 @ 1.23), `l2.barricade.broken`, `l2.plank.a/b/c`.
- `l2.ramp` 5.0 × 1.5: slope [−2.5, 0.09] to [2.16, 1.49], flat top 2.16..2.5 @ 1.49.
- `l2.rock.a/b` 1.2 × 0.60 / 0.70; `l2.boulder` r 0.95 (rolled in code); `l2.rubble.a/b/c`.
- `l2.conveyor`: deck 1.6, tile 1.294, shortest build 3.98; 4-frame belt loop moving 0.259 u per loop to the right.
- `l2.chain` (tile 0.269), `l2.hook` (`eye` [0, 1.15]), `l2.block` 2.2 × 1.45 (deck −1.06..1.06 @ 0.725; hang point [0, 1.42]).
- `ui.hint_duck` is in level 1's `hazards.json` beside `ui.hint_up`.

THE VULTURE (`l2/boss.json`, sheet `vulture`; body anchor at its centre)
- `vulture.body` / `.worn` 8.0 × 3.58. Points: rotorF (−2.00, 1.54), rotorR (2.42, 1.79), door (−0.62, −0.75),
  gun (−0.62, −0.40), belly (0.30, −1.55), rope (1.96, 0.26), skidA (−3.25, −1.79), skidB (3.30, −1.79), three `smoke`.
- `vulture.rotor` (6 frames, 5.5 wide; at both hubs), `vulture.rotor.slow`; `vulture.bay` (7 frames at `belly`;
  release on frame 3); `vulture.doorframe` / `.worn`; `vulture.rope` (tile 0.797) and `vulture.rope.end`.
- `vulture.cmdr.idle / fire / hurt / dazed / bonk` at `door`, each with `headTop`; `fire` has `muzzle`, frames 1, 3, 5, 7.
- `proj.vbomb` (0.58 × 0.43, 4 frames), `proj.vbomb.dud` (8 frames, resting-line anchor, `fuse` point).
- `vulture.death` 8 frames; drawn behind the canyon wall.
- Draw order: rotorR, rotorF, body, bay, rope, commander, doorframe.
- For the fight: his dazed head is 2.3 to 2.9 above the skid and her jump peaks at 2.7, so the dazed sag must
  bring the skid to within 0.1 to 0.3 of the roof. On a landscape phone (8.1 u tall) the ship is 4.3 u from
  skid to hub, so the camera must frame the roofs low in the view for the fight. In portrait its right end is
  always off screen: keep the commander's door inside the view.

BACKGROUNDS (`src/data/l2/bg.json`, `bg_layout.json`; `python3 tools/pack_bg.py --level=2 [bg place mock film pay]`)
- Walkable (after the second pass, 2026-12-08): play arch crown y 4.113 (x −3.596..2.572); bench steps
  y 1.992 (−7.323..−3.308), 3.68 (−3.238..1.535), 5.481 (1.535..7.323); cliff brackets y 1.627, 3.583, 5.417
  (about −0.15..1.35; the 0.39 foot step is gone); road crack open −1.39..1.57.
- Overhangs `overhang_a/b`: the underside is the anchor line, y 0.008 in the piece; flat part a ±3.176
  (6.35 wide), b ±3.425 (6.85 wide); base = roof + 1.1 − 0.008; `vrep` 1.6 upward.
- The view needs for level 2: a `tile: "repeat"` mode that never mirrors (`at` sets the phase); `stream` rows
  that scroll by camera x plus the distance the stream has run; `every` (a landmark repeating at an interval);
  `arrive {run, dx}` (the gate comes in over the last 40 units and stops 2.5 right of centre); `open` (the open
  gate's picture); `anchor_line: "underside"` on play pieces. The layout file's `_doc` field explains each.

CAST (`l2/cast.json`, sheets `mortar`, `pillbox`, `biker`; 160 px per unit; art faces right; ground anims
anchor bottom-centre)
- `mortar.idle / load / fire / hurt / death / bonk / tumble` (tumble centre origin). He kneels on `mortar.step`
  (1.631 × 0.256, top 0.231) behind `mortar.wall` (1.631 × 0.487, top 0.463): put step, man and wall on ONE
  ground point and draw step, man, wall in that order; each anim carries `stand: 0.231`. `tube` / `tubeF` on
  idle, load and bonk; `fire` frame 1 with `muzzle` / `muzzleF` (the mouth is about 0.86 up on the kick).
  About 0.9 u of him shows over the wall, so on flat ground level shots hit him: stage him on a ledge (V3.14).
- `proj.mortar` 0.5 × 0.25, centre origin, 4 frames.
- `pillbox.idle / fire / hatch / open / wreck` and `pillbox.wrecked` (rubble, no deck). 3.2 × 1.5 base; roof
  `deck` [−1.438, 1.425] @ 1.5 in every standable state; `slit` [0.631, 0.97]; `muzzle` [1.45, 0.959];
  `fireFrames` 1, 3, 5, 7; hatch at x −0.527 on the roof.
- `biker.*` (the THREE-WHEELER, redelivered 2026-12-08; same keys, fields and frame counts):
  `biker.ride / fire.fwd / fire.back / swerve / hurt / wobble / crash` and `biker.wreck` (3.331 × 0.692; deck
  [−1.465, 0.253] @ 0.561, 1.72 wide). 3.1 long; it drives RIGHT: never flip it. `ride` 1.722 tall, driver's
  helmet top 1.665, gunner's 1.672; `head` / `gunnerHead` per frame. Wheels are drawn in the frames (rear axle
  [−0.959, 0.35] r 0.358, front [1.121, 0.456] r 0.403; the hub points are for dust). Forward fire: the driver
  lies flat on the tank (head 1.184) and the gunner fires over him, `muzzle` [−0.092, 1.2], frames 1, 3, 5: the
  round clears his helmet by 0.016, so start the bullet sprite 0.3 ahead of the muzzle. Backward fire `muzzle`
  [−1.659, 1.108], same frames. The riders leave the picture at crash frame 2: spawn `biker.rider.tumble`
  (centre origin, loops) at `biker.crash.spawn` (rider [0.44, 1.686], gunner [−0.58, 2.236]); the machine
  rights itself on flattened tyres with a level load deck.

---

## V3.18 Level 3: STORM HARBOUR (design, 2026-12-08; art may start, code follows level 2)

Look target: `concept/13-storm-harbour-keyframe.png` (ignore the jet flames in it: the game's aircraft is a
propeller float-plane). Night docks in a thunderstorm: deep teal and navy, rain, warm pools of floodlight
on wet decks, a green-black sea with whitecaps, white-violet lightning that for an instant lights everything.
It must not be murky: the play band is always inside a pool of light or lit by the storm, and the cast keeps
its rim. Files and rules as V3.16 (`l3` folders, keys global, grade rows "3A".."3D"). About 520 units.
Banned-list traps of a harbour, none of which may appear: a lighthouse; lanterns (lamps are caged electric
floodlights and searchlights); radio masts, aerials and radar dishes; trains or rail tracks (cranes stand on
legs); rockets, signal flares or fireworks; jellyfish; balloons of any kind; telephones; burning drums that
read as a campfire; moths, bats or owls round the lamps; a lightning-bolt symbol on anything.

| Zone | x | What it is | On the player's mind |
| --- | --- | --- | --- |
| 3A The Docks | 0 to 110 | on foot: container stacks as platforms (tops at 1.6 and 3.2), jib cranes with swinging loads, a quay of STEEL plates and WOOD planking with puddles | the storm's rule; `sapper`, then `diver`, then `welder` |
| 3B The Flight | 110 to 400 | THE RIDE: a float-plane over the harbour through the storm (about 38 s at 7.6 u/s) | fly, shoot, roll, bomb |
| 3C The Deck | 400 to 470 | on foot on the warship's deck in a heavy sea | footing and timing |
| 3D The Turret | 470 to 520 | the boss on the foredeck | lightning as her weapon |

THE STORM (this level's own rule; taught in 3A with nothing else going on)
- A strike is announced for 1.0 s by a crackling pale ring on whatever it will hit, then the bolt falls
  (`fx.bolt_strike`). Lightning takes the TALLEST METAL thing within 3 u of its column: a crane jib, a steel
  pole, a welder's gas bottle, a raised gun barrel. If nothing metal is taller than her and she is standing
  on steel, it takes her.
- What it hits is live for 1.5 s, and so is every STEEL plate and puddle touching it: anything standing there
  is hurt, enemies as much as her. WOOD, crates, tyres and being in the air are safe. Steel and wood must be
  told apart at a glance at phone size: cold riveted blue-grey plate against warm planking.
- Her tools: stand on wood; lure enemies onto steel before a strike; BOOT a LIGHTNING ROD (`prop.rod`, a loose
  steel pole on a weighted foot, 2.6 tall: it lands upright) to choose what the next strike hits.

NEW ENEMIES (idle, hurt, death, bonk and tumble as always, plus what is listed)
- `sapper` (HP 3): runs in carrying a demolition charge by its handle at arm's length (never worn or hugged:
  see the imagery rule at the top), plants it on a marked piece (a stack's lower container, a
  deck plate): 0.6 s to plant, a 2.2 s fuse shown by a quickening red blink that the game draws at the case's `lamp` point (the case itself is
  a plain drab olive box with a bone band: nothing on it glows, so it can never read as a lantern), then he runs. The blast (radius 1.6)
  breaks the piece: a stack drops a level, a plate becomes a hole to the water. Counters: shoot him running
  (he drops it armed, among his friends); BOOT the planted charge (it flies 6 u and bursts on contact: 6, or 8
  to a boss); HOP him (he fumbles it: a dud she can boot). Anims `run`, `plant`, `flee`; `proj.satchel`
  (lying and blinking; flying).
- `diver` (HP 3): a frogman. Bubbles for 0.8 s, then he surfaces at a quay edge or a ship's rail, fires one
  harpoon straight and level and sinks after 1.6 s. From the water the harpoon leaves 0.445 above the
  waterline, so he surfaces beside LOW decks (landing stages, the slipway, a rail's foot) and it skims the
  deck at ankle height: JUMP it. On deck (`fire.deck`, muzzle 1.11) it flies at chest height: CROUCH under it.
  He wears an old diver's BRASS helmet with one round port (never a mask with a hose that reads as a gas mask). A harpoon
  that hits wood stays in it for 3 s as a peg she can stand on. In 3C divers climb the rail and fight on
  deck. Counters: shoot him while he is up; BOOT him off the edge; HOP his head (he goes under, stunned 3 s).
  Anims `surface`, `aim`, `fire`, `sink`, `climb`, `walk`; `proj.harpoon` (flying; stuck).
- `welder` (HP 9): a big trooper in a welding mask and leather apron with a gas bottle on his back and an arc
  torch on a cable. Rounds from the front do 0.35 (spark). He grounds the torch in the deck: sparks crawl
  along the plate for 0.8 s, then every steel plate within 2.5 u of him is live for 1.2 s. At 1.2 u he jabs
  (0.5 s wind-up). Counters: shots from behind or above; HOP the bottle (the second hop bursts it: he runs
  in circles venting, `bonk`); the arc caster does double; and his bottle is the tallest metal near him, so a
  strike on his column does it for her and shocks his neighbours. Anims `walk`, `ground`, `jab`.
Returning cast: rifleman, grenadier, shield, bazooka (on container tops), sniper (a crane cab), jetpack (in the
flight), heavy (the deck arena).

THE RIDE (V3.12 contract, kind `plane`, 110 to 400 at 7.6 u/s; free flight inside the view). A float-plane
moored at the end of the quay (106), a rifleman on its float. Walk along the float into the cockpit
(`ride_on`): it taxis, skips twice on the swell and lifts. Controls: the STICK flies it anywhere in the view
(5 u/s; the nose tilts up to 12 degrees with climb and dive); FIRE is the twin nose guns along the nose line;
JUMP is a BARREL ROLL (0.6 s, nothing can hurt it, 1.2 s cooldown; rolling through a jetpack trooper knocks
him away and counts as a HOP); BOOT drops a blunt float-bomb that falls ahead with the plane's speed (a marker
shows where; 1.5 s cooldown) for boats, barges and gun mounts below; GRENADE scatters three small ones for one
grenade. Armour 20. At 0 the engine burns, the plane sinks to the wave tops and she LEAPS from the float onto a
tug (the level-1 gunboat, regraded) that carries her through the same beats with its deck gun. (A leap, not a
parachute: it needs no new art beyond `hero.cockpit.leap` and keeps her in play.)
THE PILOT (`hero.cockpit.*`, a head-and-shoulders bust about 0.8 tall, rigid with the plane at its `seat`
point and tilting with it): `idle` (scarf and hair streaming back), `fire` (hunched to the sight), `bomb` (a
glance down over the cockpit side as it goes), `hurt`, `board` (in over the cockpit side from the float) and
`leap` (up and out for the bail-out and for the deck after the skid). During the 0.6 s roll the view hides
the bust on the frames where the plane's back or belly faces the camera.
Beats: (1) 110 to 170 take-off and the harbour mouth: wave crests to clear, mooring cables between ships to
pass over or under (marked), medal arcs. (2) 170 to 230 the crane line: jibs swinging loads across the lane,
jetpack pairs, a flak barge below whose bursts are marked at a height (change height, or bomb it). (3) 230 to
300 the storm cell: strike columns (stay out, or fly low beside a crane so the crane takes it; lure troopers
into a column), a squall that darkens the view between flashes. (4) 300 to 360 the picket line: two patrol
boats with gunners, and searchlight beams that sweep: held in a beam for 1 s she draws a marked salvo from
the warship (leave the light or roll). (5) 360 to 400 the warship: lanes of marked bursts from its deck
guns, then a clear run-in: she puts the plane down on the after deck, it skids in sparks and wedges under a
crane (`ride_off`). From the tug she climbs the anchor chain instead.

THE DECK (400 to 470). The ship PITCHES: the deck tilts 5 degrees each way on a 6 s cycle. Loose things
(crates, drums, a spare barrel) slide downhill; she slides only on SLICK plates (drawn glossy), 2 u/s unless
she runs against it. Every 9 s a WAVE sweeps the low side (the sea rises at the rail 1.2 s ahead): anything
on the main deck there is carried 4 u and she loses a heart, unless she is on a raised hatch, locker or gun
mount (1.0 to 1.6 up). Waves take enemies too: time a wave and it clears the deck for her. Divers come over
the rails, welders make the steel live (stand on the wooden hatch covers), a crane load swings across as
platform and hazard, a heavy holds the mid-deck arena. A captive is tied to a ventilator (touch).

BOSS: THE ANVIL, the foredeck twin-gun turret (7 × 3.2 on its barbette, guns pointing left over the arena) and
the ship's CAPTAIN in the armoured cupola on its roof (a gruff bearded trawler skipper in oilskins and a knitted
cap, not a naval officer: no peaked cap, greatcoat or badges). HP 70 in two halves. (a) Salvo: the barrels rise
(0.8 s), two shells fall on marked circles; one in three is a dud that lies smoking 2 s: BOOT it back (8 and a
dazed beat). (b) Muzzle blast: the barrels drop level and fire flat across the deck, a 6 u blast at standing
height: CROUCH, or be behind the capstan. (c) The captain opens the cupola and works a searchlight: where the
beam rests for 1 s two divers come over the rail. (d) Second half: faster, and the storm is overhead with a
strike every 4 s. A LIGHTNING ROD lies on the deck: BOOT it to stand beside the turret and the next strike
there arcs into the turret (10, dazed 3 s, barrels drooped: a ramp she runs up to HOP the captain for 12).
Barrels raised for a salvo are the tallest metal on the deck: a strike on their column while they are up
dazes it for nothing, a reward for watching the sky. Death: the turret lifts off its ring and goes over the
side; the storm breaks to a grey dawn; victory.

SIZES (units): float-plane 6.4 long × 2.2 tall on its floats, propeller disc 1.6; flak barge 6 × 1.6 with a
gun mount at 1.6; container 3.2 × 1.6; lightning rod 2.6 tall; sapper and diver standard trooper height
(1.45); welder 1.9 tall; turret 7 × 3.2, barrels 4.2 long as separate pieces pivoting at the mantlet,
cupola 1.2 across; shell dud 0.7 × 0.45; harpoon 1.3 long; satchel 0.5 × 0.67 (as drawn); wave 8 wide × 2.6 tall.

ART LIST: backgrounds for four zones (storm sky and cloud layers, harbour lights and ships at anchor, sheds
and crane legs, the sea as a `water` pair for the quay and the flight, the warship side-on for the approach,
a deck strip that the view tilts, the bridge front behind the turret); kit: containers, steel and wood deck
pieces, puddles, tyres, `prop.rod`, floodlight poles, bollards, hatches, lockers, ventilators, rails, capstan,
crane hook loads, `haz.wave`, the live-plate crackle; vehicles: float-plane (body, propeller disc, three nose
attitudes, the roll, the skid wreck), flak barge; cast: sapper, diver, welder; THE ANVIL (turret, barrels,
cupola hatch, captain, worn state, death, shell and dud); the heroine in the cockpit (`hero.cockpit`, head
and shoulders, level, climbing, diving, hurt); sounds: rain, thunder, engine, roll, flak, wave, salvo,
harpoon, the fuse.

---

## V3.19 Level 4: THE FOUNDRY (design, 2026-12-08; the last level; art follows level 3's, code follows level 3)

Look target: `concept/14-foundry-keyframe.png` (her helmet in it is not hers: she is as in every other level).
The war factory the morning after the storm: cold blue-teal steel and glass against rust and the orange of hot
metal, shafts of daylight through a broken glass roof. Never a brown murk: every play band has a cold side and
a warm side, and the cast keeps its rim. Files and rules as V3.16 (`l4` folders, keys global, grade rows
"4A".."4D"). About 520 units.
Banned-list traps of a factory, none of which may appear: rails, ingot wagons or anything else that reads as a
train (loads travel on belts and overhead cranes); a ladle, hood or signal that reads as a bell, or a vessel
with a spout and handle that reads as a kettle (ladles are open buckets with a pouring lip); a furnace drawn
as a cone with fire running down it (a volcano); rockets, shells with fins, or the walker hopping on rocket
flame (it kicks off on pistons in a burst of steam); sparks that burst in the air as a star (a firework: sparks
fall as sprays); lanterns (caged electric work lamps and the glow of the metal only); braziers and oil-drum
fires (a campfire); loudspeaker horns, control desks with handsets, aerials, dials that read as a radio set;
a big spoked wheel with hanging buckets (a ferris wheel); high-rise blocks through the windows (chimneys and
sheds only); ringed tanks; a zigzag bolt on any sign or as the look of magnetism (magnetism is drawn as pale
concentric rings and a shimmer, never as arcs).

| Zone | x | What it is | On the player's mind |
| --- | --- | --- | --- |
| 4A The Scrapyard | 0 to 110 | on foot, dawn, outside: scrap heaps as slopes, loose steel plates, overhead MAGNET cranes | what a magnet lifts; `crawler`, then `magnet` |
| 4B The Press Hall | 110 to 230 | on foot, inside: belts, presses, hot ingots, valves and steam | hot and cold; timing; take a loader |
| 4C The Casting Floor | 230 to 400 | THE RIDE: a captured loader WALKER through the pours (about 60 s) | punch, pound, carry, throw |
| 4D The Assembly Hall | 400 to 520 | the last boss, walker against giant walker, finished on foot | everything she has learned |

THE LEVEL'S TWO RULES (each taught alone, with nothing else going on)
- MAGNETS (4A, back in the boss). A crane magnet is a flat round disc on a chain that travels a gantry on a
  cycle. ON (rings pulse under it): every loose STEEL thing below it rises and is carried: scrap plates (her
  lifts and bridges), crawlers, mines, shield men by their shields, magnet troopers by their own magnets, and
  later a walker. OFF: it all drops. Some cranes have a big wall lever: BOOT it (or hit it with anything
  thrown) to switch the magnet. Wood, crates, drums and people without steel are not lifted.
- HOT AND COLD (4B on). What GLOWS hurts; what is GREY is safe to stand on. A pour is announced for 1.0 s by
  the ladle tipping and a drip on the spot. Hot ingots ride the belts and cool to grey in 6 s on their own.
  A VALVE wheel (BOOT it) opens a quench spray for 6 s: whatever is under it goes grey at once, in a burst of
  steam that hides her for a second. Steam VENTS blow on a cycle: a column that lifts her 4 u and blows troopers
  off catwalks. Flamers reheat what they spray. Enemies are hurt by everything she is.

NEW ENEMIES (idle, hurt, death, bonk and tumble as always, plus what is listed)
- `crawler` (HP 2; 1.1 × 0.55): a wind-up mine shaped like a squat steel tortoise on six little wheels, with a
  big clockwork key turning on its back (a toy, not a tracked mine of any real type). It rolls out of a floor-level kennel
  door, chases along the floor at 3.5 u/s, turns slowly, and on reaching her stops, blinks for 0.5 s and bursts
  (radius 1.4). Counters: jump it (it overshoots and must turn); BOOT it: it rolls back the way it came 8 u and
  bursts on the first thing it meets (6, or 8 to a boss or a loader); HOP onto it: while she stands on it it
  cannot fire and carries her along at its own speed, over hot floor and spikes; shoot it and it bursts where
  it is, among its friends. A magnet picks it up. Anims `roll`, `turn`, `arm` (blinking), `flip` (on its back,
  wheels spinning: the bonk); `l4.kennel` (door shut, opening).
- `magnet` (HP 4; standard height): a trooper with a big horseshoe electromagnet on a chest frame and a
  hand-cranked dynamo on his back. He cranks for 0.8 s, then it is ON for 2 s and OFF for 1.5 s. While ON her
  rounds within 4 u bend into the magnet and do nothing; a grenade sticks to it and he flings it back after 1 s;
  loose steel (crawlers, mines, plates, weapon pick-ups) slides to him. Counters: shoot in the OFF beat or from
  behind; BOOT something that is not steel into him (a crate, a drum, a trooper); punt a crawler or a mine: the
  magnet takes it and it bursts on him, double; HOP him: the magnet slams him flat onto the steel floor, stuck
  for 3 s (`bonk`). Under a crane magnet that is ON he is lifted by his own magnet and dropped. Anims `walk`,
  `crank`, `pull` (leaning back against the pull, loops), `fling`.
- `loader` (HP 16; body 2.6 wide × 3.0 tall, the claw reaching beyond it): a two-legged factory cargo walker in
  cream with orange bands (the factory's machine, not the army's olive), one big claw arm, an open tub with a
  REAR roll bar that hooks forward over the seat, a pilot at the levers. From the front the claw guards: rounds do 0.5. It punches (1.0 s wind-up,
  reach 2.4, launches her 5 u), and throws a crate or ingot in a marked arc. It turns slowly (1.2 s). The
  pilot's head is at 2.65 when it stands tall, out of reach from the floor, and at 1.7 for 0.6 s while it is
  stooped after a punch. Counters: get behind it; lure it under a press (pinned and dazed 3 s) or a pour; HOP
  the pilot while it stoops, or from a crate, a press head or a vent: the first hop stuns him, the second
  throws him out, and the loader stands empty with `ui.hint_ride` over it. This is how she gets her ride.

Returning cast: rifleman, grenadier (catwalks), shield (on belts: the belt carries him into a press), flamer,
heavy, jetpack, sapper (catwalk supports).

4A THE SCRAPYARD (0 to 110). Heaps of scrap as walkable slopes, a compactor that closes on a rhythm (a press
laid on its side: the first timing gate), and three magnet cranes. Crane 1 (alone, no enemies): a plate she
is standing on is lifted to a ledge with a medal row: the lesson. Crane 2: two shield men under it: wait for
ON and they go up by their shields, dropped on OFF. Crane 3 has a lever: a `magnet` trooper and crawlers
below it: switch it ON and the lot is carried off. A captive is locked in a scrap cage hung from crane 2:
ride a plate up to touch it.

4B THE PRESS HALL (110 to 230). BELTS move everything on them at 2 u/s; some run against her and some can be
reversed by a lever. PRESSES: head up 1.2 s, a hiss and a shadow 0.6 s, the slam, then down 0.5 s: while it is
down its top (2.2) is a step up to the catwalks. Under it when it slams: a heart, and she is pushed clear.
Hot ingots ride the belts under the presses: hurdles while they glow, stepping stones once quenched (the
first VALVE is beside the first ingot). Two VENTS lift her to the catwalk medals. The arena, 205 to 230: a
goods lift brings up the first `loader` between two presses. However it ends, a second loader stands parked
and empty in the bay at 228.

THE RIDE (V3.12 contract, kind `walker`, 230 to 400; no auto-scroll: she walks it). Controls: LEFT and RIGHT
walk (4.2 u/s, it turns in 0.3 s); FIRE is a rivet cannon on its shoulder (4 heavy rounds a second, 3 each);
JUMP is a PISTON HOP (1.8 u, 1.0 s): the landing is a GROUND-POUND (radius 2.5) that bonks every trooper
near, flips crawlers, shakes troopers off the catwalk above and cracks marked floor plates; BOOT is the CLAW
PUNCH (0.35 s, reach 2.2, 8): it launches crates, drums, troopers, shield men and crawlers 8 u and smashes
brick walls and timber. Punch a CARRYABLE (a steel slab from a rack, a cooled ingot, a torn-off armour plate)
and the claw takes it and holds it high in front: it stops shots from the front and above, and pours. BOOT
again throws it (10). Held under a pour for 1.5 s it glows: thrown hot it does 16 and leaves a burning patch
for 2 s: she heats her own ammunition. GRENADE as normal. Armour 24. The walker's feet do not feel hot floor:
it wades the shallow channels that are death to her on foot. Presses and unshielded pours still hurt it (4 a
second). Wrecked, she is thrown clear to the stairs: the FOOT ROUTE is the catwalk and the hanging hooks
above the floor, with spare loaders parked at 300 and 350.
Beats: (1) 230 to 270 the lesson: a brick wall to punch through, crates to punch into riflemen, a channel to
wade, a slab rack. (2) 270 to 320 the pours: three ladles on a crane tip in turn; carry a slab under them;
grenadiers on the catwalk (pound beneath them). (3) 320 to 360 the press line: giant presses to time, or JAM
one for 6 s by throwing a slab into it; an enemy loader between two presses (punch it under one). (4) 360 to
400 the furnace doors: a crane magnet that pulls at whatever she carries and can lift the walker itself (hop
twice to shake free); two loaders at once, with crawlers; then the hall doors, which buckle on the third punch.

BOSS: THE HAMMER, the giant walker in the keyframe's scaffold, the GENERAL at its controls in a round pulpit basket hung on a stubby boom IN FRONT of
its jaw, open from above (The Anvil's pair). The General is a tiny, round, furious man of the commanders' cartoon family: an
oversized bucket helmet with three bone stripes, a walrus moustache, a quilted olive coat. No peaked cap,
medals, epaulettes, monocle, scars or greatcoat. About 9 wide and 10 tall standing: only its legs, belly and chin are in the view,
and the rest comes down to her as it is beaten. HP 100 in three parts.
(a) In the cradle (100 to 60): its body is still held by the scaffold, legs free. It STOMPS (a foot rises, a
shadow marks the spot 1.0 s, a shock runs along the floor: hop it) and drives its HAMMER ARM down on a marked
spot, where it sticks for 2 s. Each knee wears an armour plate: three claw punches while the arm is stuck and
she TEARS IT OFF and is left holding it: a shield against the chin guns that rake the floor, and a 10 when
thrown back. A bare knee glows and takes rivets. Crawlers drop from its belly hatch: punch them back up.
(b) Loose (60 to 30): it breaks the cradle and walks the hall. Kicks (marked; they throw the walker 6 u), a
chest mortar (marked circles; one shell in three is a dud: punch it back, 8), and the hall's crane magnet
comes ON over her to lift her walker. The crane has a lever at each end of the hall: switch the magnet while
the raised hammer arm is under it and the magnet takes the ARM: the boss hangs pinned for 4 s with its chest
vents open: everything she has, at double.
(c) On foot (30 to 0): it seizes her walker and crushes it; she is thrown clear by the ride's own rule. It is
down on one bare knee with the hammer arm buried in the floor. She climbs it: the arm (a slope to 2.0), the
knee (2.2), a steam vent from its split pipes (the lift), a crane hook (3.4), and the cage (top at 4.6), while
the General sends jetpacks and crawlers at her. HOP the General three times (10 each): the cage cracks, he is
dazed, and the last one throws him out. The Hammer topples into the casting pit; daylight through the roof.
Without a walker (lost before the hall): a spare stands in the bay at 402 and another comes up the goods lift
at 60; failing both, duds, crawlers and scaffold loads (shoot the hook) do the knees' work.

SIZES (units; walker numbers as decided on the concept sheets 19 and 20, 2026-12-08, to be replaced by the
measured ones): loader body 2.6 × 3.0, claw tip 1.7 ahead of the feet at rest and 2.3 on the strike at height
1.5, pilot's head 2.65 standing and 1.7 stooped; crawler 1.1 ×
0.55 with a flat top; magnet trooper 1.45 with a horseshoe 0.7 across; crane magnet disc 1.8 across; scrap
plate 2.4 × 0.25; slab 1.8 × 0.25; ingot 1.4 × 0.6; press 3.0 wide, head top at 2.2 when down, 4.6 when up;
ladle 2.4 × 2.0, pour 0.9 wide; valve wheel 0.8; vent column 1.0 × 4.0; brick wall 1.2 × 3.2; hall doors 2.0
× 5.0; THE HAMMER 9.1 long and about 9.4 tall standing: foot 3.0 × 1.0 with a flat top, ankle 0.7, knee 2.2,
hip about 4.5, belly about 4.2 (the loader walks under it), the knee plate 1.4 × 1.3 covering 1.3 to 2.7,
the basket 1.6 across in front of the jaw (kneeling: basket rail at 4.6, buried hammer head top at 1.4 or
lower), hammer arm 6 long with a head 2.4 × 1.8.

HOW THE WALKERS ARE DRAWN. The loader (hers and the enemy's are the same machine in the same livery; only the
bust in the cage differs) is frame-animated as whole-body sets: `loader.idle`, `.walk`, `.turn` (6 frames),
`.punch` (phases `windup`, `strike`, `stoop` held 0.6 s, `rise`), `.hop` (phases `crouch`, `air` held for the
flight, `land`), `.carry.idle`, `.carry.walk`, `.throw`, `.hurt` (4), `.empty` (2: parked, levers standing),
`.wreck` (4); no `stoop`, `land` or `grab` sets (a punch that meets a carryable goes straight to carry). The
body frames are drawn EMPTY and without levers; every frame carries `seat` and `seatRot` (the bust), `claw`
and `clawRot` (where a carried thing is held), `headTop` and the two `foot` points. A bust is drawn from the
lower chest up with the two lever tops in its fists, reaches 0.15 below the rim line, and the tub's near wall
is drawn again over it (`loader.<anim>.over`) so there is never a seam. Hop steam and landing dust are
effects at the `foot` points, not in the frames. The numbers both bust makers work to are in
`art-src/l4/boss/bust_contract.json`. Busts: `loader.pilot.idle/pull/hurt/dazed/bonk` and
`hero.walker.idle/pull/hurt` (busts) and `hero.walker.board/leap` (6-frame whole figures; ANIM-HERO makes hers). THE HAMMER is rigid parts that the game poses: `hammer.hull`,
`hammer.thigh`, `hammer.shin`, `hammer.foot` (one set, drawn twice, the far leg darkened), `hammer.kneeplate`
(on the knee, and as a carried thing), `hammer.arm`, `hammer.head`, `hammer.chin` (the guns), `hammer.cage`
(the basket: points `rim`, `seat`; hung at the hull's `cageMount`), `hammer.knee.glow` (additive), `hammer.vents`
(shut, open), `hammer.general.idle/hurt/dazed/bonk` (8, 4, 8, 4 frames), `hammer.death` (built from the parts);
the data carries two reference poses, `poses.stand` and `poses.kneel`; the game
gives the foot and hull positions and the view solves the two-bone legs, so thigh and shin end in round
joints that hide the hinge.

ART LIST: backgrounds for four zones (4A: dawn sky, the factory's chimneys and sheds far off, gantries and
heaps; 4B: the hall's depth with its glass roof and light shafts, a press row, pipes and catwalks; 4C: furnace
fronts and the ladle gantry in orange glow against blue shadow, molten channels as a `water`-style animated
pair; 4D: the assembly hall with the cradle scaffold and rows of unfinished machines); kit: scrap heaps and
plates, compactor, crane magnet with chain and lever, `fx.magnet_rings`, belt tiles, press (frame, head),
ingot (hot, cold), slab and rack, ladle and `fx.pour` with its splash and `fx.hot_puddle`, valve wheel and
`fx.quench`, `haz.steam`, kennel door, goods lift, brick wall and hall doors (whole, buckled, broken),
catwalk and stair tiles, hooks; cast: crawler, magnet trooper; vehicles: the loader and its busts; THE HAMMER;
the heroine's walker busts; an ending postcard (no text); sounds: the hall's hum, press slam, pour, hiss of
the quench, magnet hum, crawler whine, the loader's steps, punch and pound, the Hammer's stomp.

---

## V3.20 Three levels, a demo anyone can play, and the trailer (2026-12-08; this section wins over anything above)

The user, 2026-12-08: "can you just make 3 levels for now?"; "it's not clear in some gameplay parts. this is really
a demo so we should be intuitive on how to play, like i didn't know i needed to jump on some characters or do
something with some objects like the boulders"; "the game makes me kind of dizzy/nauseous in full screen mode
(desktop)"; "we could add a title screen, and maybe better instructions like a tutorial"; then a 1:1 gameplay
trailer under a minute.

LEVEL 4 IS SHELVED. No more art or code for it; `LEVEL_COUNT` is 3; finishing level 3 ends the game.

WHAT COUNTS, IN THIS ORDER, for levels 2 and 3 (V3.14 and V3.18 are the designs, V3.17 and the atlases the
measurements): (1) the level can be finished on a phone and on a desktop and nothing in it is broken, floating or
unfair; (2) its RIDE and its BOSS, which are what people remember and what the trailer shows; (3) its new enemies
with their telegraphs and their answers with feet; (4) its own rule (level 3: the storm); (5) the rest. Cut from
the bottom when time is short, and write down what was cut (V3.21 for level 2, V3.22 for level 3). Things that may
go first: level 2's breathing gaps between trucks, the tanker's rule, the supply-truck fallback's gun, jetpack
pairs in the chase; level 3's sapper breaking pieces, harpoon pegs, searchlight salvos, the tug fallback, slick
plates.

### Plumbing already in the tree (planner)
- `world.stream` (`StreamState`: on, v, s, left), `world.roadV` (the world velocity of anything lying on the
  ground: `-stream.v` while the treadmill is on), `world.gateOpen`, `world.meter` (the HUD's boss bar: every boss
  sets `on` and `frac` each tick). The view feeds `stream` and `gateOpen` to the backgrounds every frame.
- `world.l2: L2State | null`, `world.l3: L3State | null`: each level's own runtime state, typed in
  `src/sim/l2/types.ts` and `src/sim/l3/types.ts` (seeded by the planner; the level's SIM agent owns the file and
  may add to it; the VIEW agent draws from it). Soldiers that walk the lane stay in `world.enemies` (new
  `EnemyKind`s), shells in `world.eshots` (new `EShotKind`s), as level 1's.
- A level is in the game once `src/data/levels.ts` lists its `LevelDef`: main.ts then loads its backgrounds, look
  and atlases by itself (V3.16).

### Files and owners
| Agent | Owns (creates and edits freely) |
| --- | --- |
| L2-SIM | `src/sim/l2/**`, `src/data/level2.ts`, `tools/sim/l2/**`, V3.21's SIM notes |
| L2-VIEW | `src/view/l2/**`, V3.21's VIEW notes |
| L3-SIM | `src/sim/l3/**`, `src/data/level3.ts`, `tools/sim/l3/**`, V3.22's SIM notes |
| L3-VIEW | `src/view/l3/**`, V3.22's VIEW notes |
| COMFORT | the camera in `src/sim/world.ts`, `CAMERA` / `FRAME` / `FEEL` in `src/data/defs.ts`, the framing in `src/main.ts`, shake and kick in the view |
| ONBOARD | `src/ui/**` (title, how to play, coach), `src/data/coach.ts`, the title and pause flow in `src/main.ts` |
| FILM | `tools/film/**`, `film/**` (the trailer and its footage) |
| AUDIO | `tools/make_audio_spec.py`, `art-src/audio/**`, `public/assets/audio/**`, `src/data/sounds.json` |

SHARED FILES (`src/sim/types.ts`, `world.ts`, `hero.ts`, `enemies.ts`, `shots.ts`, `vehicles.ts`, `hazards.ts`,
`src/data/defs.ts`, `levels.ts`, `src/view/view.ts`, `fxTable.ts`, `src/main.ts`, `tools/sim/audit.ts`): eight
agents are in this tree at once. Put your code in your own folder and hook it into a shared file with the
smallest edit that works (an import and a call). Read a shared file again right before each edit to it; never
reformat, reorder or revert what is there; if `tsc` shows errors in a file that is not yours, wait a minute and
look again before touching anything. Level 1 must play exactly as it did: `npm run audit` stays green.
New code is written WITHOUT COMMENTS (the user's standing rule); what another agent needs to know goes in your
notes in this file.

### The frame rule (levels 2 and 3; L2-SIM builds it into the shared shot, throw and debris code, L3-SIM uses it)
While `world.scroll` is on, everything that is launched (her rounds and grenades, enemy rounds and shells, thrown
and knocked things, bodies) starts with the scroll's velocity added, so a fight on the move plays in the view as
it would standing still; whatever comes to rest on the ground takes `world.roadV`. Level 1 is exempt (its river
run is tuned as it is): gate it on the level.

### Level 2: frames, the hand-off, the convoy's place
- TRUE MOTION in 2A and the chase: the world stands still, the camera moves (`world.scroll` at 9 u/s, the V3.12
  ride contract, kind `jeep`; the jeep is a `Vehicle` owned by her: `y`/`vy` its hop, `ram`/`ramCd` its nitro).
- THE TREADMILL on the convoy: the trucks stand at fixed STATIONS in the world and `world.stream` runs the road
  under them at 9 u/s. Everything level 1 knows (soldiers, arenas, the camera, the bot's routes) works on them as
  on any platform. 2C's background rows are stream rows, which scroll with the camera while `s` is 0, so the
  chase runs on past 430 in true motion and nothing shows.
- THE HAND-OFF: truck 1 alone travels. In the chase's last beat it comes into view ahead of the jeep at the
  scroll's speed. The stone ramp (kit `l2.ramp` in front of the background's `l2_play_ramp_stone` at 422.5) throws
  the jeep; she is thrown from it onto truck 1's canvas (a scripted throw that always lands, as level 1's beach).
  From her landing truck 1 brakes into its station, `world.scroll.v` = its speed and `world.stream.v` = 9 minus
  its speed, so the road never changes speed under the wheels; trucks 2 to 4 stand at theirs ahead of it. At rest
  the scroll is off and the camera follows her.
- STATIONS (ground point under each body's middle, from the couplings in `l2/vehicles.json`, 0.9 apart): truck 1
  at 452.0, then about 462.15, 472.3, 482.45. `LevelDef.zones`: 2C 430 to the coupling of trucks 2 and 3, 2D from
  there to the level's end (about 497): the boss is fought on trucks 3 and 4 and the gate's row belongs to 2D.
- On the road while the stream runs: a heart, and she is put back on the nearest roof (level 1's water rule).
- Arches, bikers and anything else that passes are `world.l2` things with world velocities (an arch on the road
  moves at `roadV`); the view draws the arch from the background pictures `l2_play_overhang_a/b` at the sim's x.
- The Vulture: `world.l2.vulture`; her tools against it are V3.14's (boot a dud into its belly, hop the dazed
  commander). The gate: when the Vulture is down, `stream.left` counts 40 units down to 0, then `gateOpen`.

### Level 3: frames
- `src/dev/fly3.ts` and `src/dev/l3dress.ts` show how the backgrounds expect to be driven (the quay's slots and
  end, the pier, the cables, the warship's arrival, the deck's tilt, the storm, the dawn). The game drives them
  the same way from `world.l3`, the layout file and `level3.ts`; nothing in the game imports from `src/dev`.
- THE FLIGHT is a ride (V3.12, kind `plane`) with `world.scroll` at the layout's stream speed; the plane is
  `world.l3.plane`, free inside the view. THE DECK does not tilt in the sim: `world.l3.tilt` (degrees) is what
  slides loose things and what the view turns the lane by. Storm strikes are `world.l3.strikes` (a warning ring,
  then the bolt), live steel is `world.l3.plates`.

### Sounds (AUDIO makes them; the game plays `sfx/<key>` when the file exists and is silent when not)
Level 2: `nitro, jeep_hop, jeep_land, bike_engine` (loop)`, bike_crash, mortar_fire, hatch_pop, truck_rumble`
(loop)`, arch_whoosh, rotor_loop` (loop)`, vulture_rake, vbomb_drop, vulture_hit, vulture_death,
barricade_smash, gate_open`. Level 3: `rain_loop` (loop)`, thunder, bolt_strike, plane_engine` (loop)`,
plane_roll, plane_guns, bomb_drop, flak_burst, wave_warn, wave_crash, harpoon_fire, harpoon_stick, fuse_tick,
torch_ground, turret_salvo, turret_blast, turret_death, sea_loop` (loop). Existing sounds are reused wherever
they fit (`shell_whistle`, `nest_burst`, `explosion`, `boing`, `zap_water`, `dud_thunk`).

### A demo anyone can play (ONBOARD)
Words are allowed in the interface now (never in the painted art): short, plain, sentence case, no all caps.
- TITLE: the key art with the game's name, PLAY, HOW TO PLAY and sound; one tap from the title to playing.
- HOW TO PLAY: one screen, six moves (run and jump; HOP: land on a head; BOOT: kick drums, duds and shells
  back; crouch; grenade; free a captive by touching), each a small looping demonstration made of the game's own
  sprites with the control for the device in use (keys, pad buttons, or the touch buttons). Also from pause.
- COACH: the first time each thing is met in play, a prompt at the thing itself (a ring on it, the control's
  glyph, a few words: "Jump on his head", "Kick it", "Jump over it", "Run to him", "Walk into the gun"), with
  the game slowed for a moment so there is time to read and do it; it goes when the move is done; once per
  player (saved), and again after "How to play" is opened. Data in `src/data/coach.ts`, one list per level, so
  levels 2 and 3 add theirs (the jeep's hop and nitro, the plane's roll and bomb, the storm's ring, the wave).
  The slow-down is the game loop's, never the simulation's: the bots and the audit do not see the coach.
- Boulders, logs, mines, shells and every other thing that is dangerous or usable reads as such before it
  matters: a warning mark with a shape (not colour alone), and the coach the first time.

### Comfort on a big screen (COMFORT)
The cause found: the view always shows about 14 units across, so a full-screen desktop window draws her 230 px
tall and scrolls the world at 650 px a second. Fix the picture, then the motion:
- Cap the scale on large windows (about 72 px per unit; phones are untouched) and frame the game there with a
  quiet surround, or show more world where the art allows; whichever is chosen is proved on 1280 x 720,
  1728 x 1117 and 2560 x 1440 windows.
- A calmer camera: a dead zone before it moves, a look-ahead that eases across on a turn rather than swinging,
  no vertical bobbing with every jump, smooth interpolation at 120 Hz.
- Less shake, kick and flash on large views, foreground pieces that pass in front slowed or thinned, and
  `prefers-reduced-motion` and a setting in pause that turn shake, kick, flashes and the foreground off.
- Measured, not guessed: print the camera's speed, acceleration and the share of the screen the world moves per
  second for a bot run before and after.

As built (COMFORT notes for the other agents):
- The frame: `fitFrame()` in `src/view/frame.ts`. A landscape window that would draw more than 80 px a unit
  (`FRAME.big`) draws 80 instead and shows at most 15.2 x 7.4 units, centered on a matte in the zone's backdrop
  color with a soft edge (`paintMatte` in `src/main.ts`); a matte under 8% of the window is not drawn. Phones and
  portrait are unchanged. `L.viewX` / `L.viewY` are the frame's offset; the HUD and the coach already follow it.
  80 rather than 72: it matches a phone at arm's length and keeps the view inside the widths the bots test.
- The camera (`updateCamera` in `src/sim/world.ts`, `CAMERA` in defs): a 0.4 u dead zone that settles at 1 u/s
  once she stands still; the look-ahead turns only after 1.2 u of running or 0.4 s facing back, then eases
  across; no vertical follow on an ordinary jump (falls, climbs and her head are still followed); the camera
  glides through a hitstop; the boss framing has no dead zone. `world.calm` (reduce motion) uses `CAMERA.calm`.
  `scroll.on` is honored as before. Recordings made before this camera will not replay the same.
- Reduce motion: `reduceMotion` in `src/view/comfort.ts` (`get`, `set`, `subscribe`; key `rustwake.reduceMotion`;
  defaults to `prefers-reduced-motion`). On: no shake, kick, screen flash or foreground layer, storm flashes at
  35%, the calm camera. On large views shake, kick and screen flashes are scaled down by draw size (`motionFor`).
- Measure with `npx tsx tools/sim/comfort.ts [framing | w,top] [--calm] [--json]`.

### The trailer (FILM; under 60 s, 1080 x 1080, no text, no title card, no black frames at the start)
Frame-exact capture of the real game on a stand-in clock (port `../last-lantern/tools/film`), played by the
bots' recorded inputs or by scripted ones, cut on the music, the game's own sounds mixed from the recorded
events. It opens on action and shows, within the first few seconds and then across the minute: running and
gunning, a HOP chain, a BOOT, each level's ride (boat, jeep, float-plane), the storm, each boss. It is cut
after levels 2 and 3 are in the game.

## V3.21 Level 2 as built (L2-SIM and L2-VIEW write here)

### VIEW asks SIM (L2-VIEW, first round; answer under your SIM notes, or just do it and say so)
1. EVENT NAMES. The view draws and sounds these (one-shot sounds from the effects table, so no switch is needed):
   `nitro` (x, y at the jeep's tail), `jeep_hop`, `jeep_land` (a: fall speed), `barricade_smash` (x, y of its
   middle), `bike_crash` (x, y), `mortar_fire` (x, y at the muzzle), `hatch_pop` (x, y at the hatch),
   `arch_warn` (x, y of the arch, 1.2 s before), `arch_pass` (as it passes over her), `vulture_rake` (start of
   the strafe), `vbomb_drop` (x, y at the bay), `vulture_hit` (x, y, a: damage), `vulture_dazed`,
   `vulture_death`, `gate_open`. Use these names, or write yours here and I follow them. Everything else
   (`explode` with cause and surf, `debris`, `hit`, `spark`, `hop`, `bonk`, `kill`) is drawn as in level 1.
2. WHERE THINGS STAND. The view reads truck decks from `world.l2.trucks[i].decks` (world space, this tick) and a
   wreck's deck from `world.l2.bikers[i].deck`, and adds them to its own surface queries (contact shadows, dust,
   bouncer boings). If the trucks' collision is `w.phys.addSurf` (as the vehicles'), nothing else is needed.
   PAINTED PIECES: any `LevelDef.geo` piece GeoView does not find art for gets a drawn plank. For pieces whose
   look is painted by the background (bench steps, cliff brackets, the arch crown) or drawn by L2-VIEW (conveyor,
   hanging block, mortar wall, pillbox roof, ramp, barricade), give `art: 'none'` and `support: 'self'`: the
   level-2 view hides those pieces' drawing.
3. KINDS. Mortar, pillbox and rope troopers as `world.enemies` (`EnemyKind` 'mortar', 'pillbox'; the rope
   trooper a 'rifleman' with `anim: 'rope'` while on the rope): level 1's enemy drawing then plays
   `mortar.*` / `pillbox.*` / `rifleman.rope` and the view adds the step, the wall and the pillbox's wide shadow.
   Shells: say which `EShotKind` the mortar's shell and the Vulture's bombs and duds are (I re-skin them with
   `proj.mortar`, `proj.vbomb`, `proj.vbomb.dud` and keep level 1's ground marker if `tx`, `ty`, `radius` are
   set). The conveyor and the hanging block: in `world.l2` (please add them to `L2State`, e.g. `conveyor: {x0,
   x1, y, v}` and `block: {x, y, ang, pivotX, pivotY, len, state}`) or as `world.hazards` with new kinds (tell me
   the kind names: HazardView draws a plain shape for kinds it does not know, and I hide it).
4. Boulders in 2A and the chase: if they are `world.hazards` 'boulder', the view draws them with `l2.boulder`.

### VIEW asks SIM (L2-VIEW, second round, after reading `src/sim/l2/**` as it stands at 10:40)
5. THE BOSS IS OFF THE TOP OF THE VIEW. With her on truck 3 at 844 x 390 the camera stays at its base (`cam.y`
   about 0, `cam.h` 7, so the view's top is about 7.0) while the Vulture hovers at `VULT.roof + hover + skid` =
   7.0: its centre sits on the top edge and its body, rotors and commander are cut off; at 1440 x 900 the same.
   Please lift the camera in phases `boss` and `gate` (until `convoy_stop`) so the view's top is at least the
   hover height plus 2.6 (rotor hubs), e.g. `cam.y = max(base, VULT.roof + VULT.hover + VULT.skid + 2.6 -
   cam.h)` eased in over the `enter`, or lower `VULT.hover` so the same holds with the camera at rest. The
   level-2 mock (`art-src/preview/l2/l2_fly3_2d_fight.jpg`) has the roofs about a fifth of the view above its
   bottom edge. The view cannot do this alone without moving the lane away from the sim's camera.
   (Answered: `vultureCamFloor`. Checked at 844 x 390, 390 x 844 and 1440 x 900: body, rotors and commander in
   view through every attack, the dazed sag and the death.)

### VIEW asks SIM (L2-VIEW, third round, from pictures of the real game)
6. ROCKFALL LANDS BEHIND THE JEEP. A chase `rockfall` starts when the camera's right edge reaches `x + 1`, then
   warns 1.0 s and falls from 7.5 at g 30 (about 0.7 s): 1.7 s, about 15 u at 9 u/s. The jeep is past the mark
   before the rock lands wherever it sits in a 15 u landscape view, and always in portrait, so it never threatens.
   Start it on her distance instead (`v.x >= r.x - 9 x 1.7 - 2`) and let the view show the mark off the right
   edge (the view draws the mark wherever `r.x` is), or drop it at a point ahead of the jeep.
   (Answered: it now starts on the jeep. `rockfallDue` times the 1.0 s warning and the 0.7 s fall so the chunk
   lands `ROAD.rockfallAhead` 1.2 ahead of the jeep's nose where she holds it, or nearer the right edge so its mark
   has been in view at least `rockfallSee` 0.7 s, and never nearer than just ahead of the nose with the jeep pulled
   all the way back (in portrait the mark is in view about 0.53 s). `rock_warn` comes while the spot is still off
   the right edge; keep drawing the mark at `r.x`. She drops back, then HOPs the chunk or the rock it leaves, or
   rams the rock with the nitro.)
7. THE LEAP SHOWS ONLY SKY. From the stone ramp the camera follows her up to y 8 and truck 1 leaves the bottom of
   a 7-tall landscape view for about a second (only the background is on screen). Please hold the view's bottom
   at most at `leap.ty - 0.4` while `leap.on`, so the canvas she lands on stays in view as she peaks.
   (Answered: the throw is lower and flatter, 1.0 s at g 14 (`JEEP2.leapG`), apex about 4.5 instead of 8; the jeep
   she leaves slows with drag 3 (`outDrag`) instead of 9, so it stays in the picture; `l2CamY` holds the view's
   bottom at most at `leap.ty - 1.6` (`camBelow`) while `leap.on`, and at most at the canvas's y - 1.6 while she is
   on or over truck 1's canvas in `catch` and `convoy`, so its bounces never lift truck 1 out of the view. Checked
   every 0.1 s in the sim at 15.15 x 7, 14 x 7, 15.2 x 7.4, 14.7 x 6.6 and portrait 9.6 x 13.75: her, the jeep she
   leaves and the canvas are in view from the ramp to the landing; real pictures every 100 ms at 844 x 390 and
   1440 x 900 agree. She no longer blinks through the leap: it gives her no invulnerability.)
8. THE HANGING BLOCK CAN BE SKIPPED. The `log_swing` at 60.5 trips only when she is grounded within 0.3 of the
   ground at x 55.4. Hopping down off the pillbox roof she crosses 55.4 in the air, then walks under a block that
   never falls. Trip it on any crossing of 55.4 below y 4, grounded or not (enemies as now).
   (Answered, at any height: `tripLogs` in `l2.ts` releases it whenever she crosses x 55.4, in the air or not,
   unless she is down; level 1's grounded rule is unchanged and still trips it for enemies. Jumps over the spot at
   0.5 to 2.6 high all drop it.)

### SIM notes (L2-SIM)
CODE. `src/sim/l2/`: `l2.ts` (the level's rules: quarry hand-over, jeep, chase, road things, bikers, trucks, leap,
convoy, road falls, respawn), `vulture.ts` (the boss and the gate), `cast.ts` (mortar, pillbox, mortar shells),
`frame.ts` (the frame rule), `defs.ts` (every number), `types.ts` (`L2State`). Data: `src/data/level2.ts`
(geometry, triggers, `L2_ROAD`, `L2_BIKERS`, `L2_TRUCK1_AT` 356, `L2_MORTAR_TRUCK` 303 to 350). Bot:
`tools/sim/l2/bot.ts`, `npm run sim:l2` (three framings x seeds 7, 1234, 4242, 99, 2024, then a record and replay
check); `--framing <name>`, `--seed n`, `--view w,top[,portrait]`, `--record file.json`, `--replay file.json`,
`--no-det`. A record is `{"level":2,"seed":n,"view":{"w","top","portrait"},"ticks":[[mx,bits],...]}`, bits up 1,
down 2, jump 4, jumpPressed 8, rollPressed 16, grenadePressed 32, fire 64, auto 128; a replay reproduces the run.

FLOW (`l2.phase`). `quarry` (2A on foot, V3.14) to the parked gun-jeep at 68: its gunner is level 1's jeep gunner
asleep at the gun (HOP or shoot him); then walking onto the jeep or into its side mounts it (`ride_on`, `scroll`
on at 9 u/s from 70 to 430). `chase` (2B): the jeep is a level-1 `Vehicle` kind `jeep`, owned by her: `y`/`vy` its
hop, `ram` > 0 while the nitro burns, `ramCd`, `armour`/`armourMax` 20, `gunFace`, `state` 'wreck'. LEFT/RIGHT
place it in the view at 4 u/s, FIRE the mounted gun (UP raises the cone), JUMP hops the jeep, BOOT is the nitro
ram, GRENADE as normal; steering locks from 14 u before the stone ramp. At 0 armour the jeep wrecks, she is thrown
clear onto the road and a fresh jeep drives in from behind 1.2 s later (`veh_arrive` 'jeep'); she remounts by
touching it. At 356 truck 1 comes in from the right at the scroll's speed less 2.5. The stone ramp at 422.5
throws the jeep; `leap` is the scripted throw (1.0 s, apex about 4.5) onto truck 1's canvas (`ride_off`, the jeep
rolls on behind her and falls away).
`catch`: truck 1 brakes into its station at 452.0 (`truck_brake`); `scroll.v` drops with it while `stream.v`
takes the rest, then `convoy` (2C) on the treadmill: trucks 1 to 4 stand at 452.0, 462.15, 472.3, 482.45 and
`world.stream` runs at 9. `boss` from her x 468.6 (truck 3). `gate` once the Vulture is down: `stream.left` 40
to 0 at v = min(9, sqrt(2 x 2.6 x left)), `convoy_stop`, `gateOpen` 1.2 s later (`gate_open`), `w.win()` 1.6 s
after that. Checkpoints 3, 32.2 (on bench 3, before the boulder; it was 38.5, where the conveyor's two riflemen
came in 2.9 u from her), 63.5 (before the jeep), 205, 352, 454.4 (truck 1 at its station), 464.5 (before the
boss, after the heart crate on truck 2 at 463.0).

STATE (`world.l2`, null on other levels).
- `trucks[0..3]` trucks 1 to 4, `trucks[4]` the supply truck carrying the mortar crew in the chase. `x` the
  ground point under the body's middle, `vx` world velocity, `wheel` the wheels' turn in radians, `state`
  station / hidden / travel / brake / peel / hold, `canvas` truck 1's canvas giving (0 still, 1 pressed down in
  the first half of a bounce's squash, 2 springing back in the second half, from its `t1_canvas` bouncer piece),
  `canvasT` seconds since the latest squash began (9 at rest), `flash`, `decks` its walkable tops in world space
  this tick (`bouncer` true on truck 1's canvas).
  Trucks 1 to 4 collide through their `LevelDef.geo` pieces (`t1_canvas`, `t1_bed`, `t1_cab`, `t1_bonnet`, ...,
  `art: 'none'`); truck 1's are moved with it while it travels. The supply truck has its own surfaces.
- `bikers[]`: `state` in / ride / fire / swerve / wobble / crash / wreck / gone, `anim` ride, fire.fwd, fire.back,
  swerve, hurt, wobble, crash, wreck (`animT`), `driver` and `gunner` alive, `flash`, `deck` while a wreck (a
  stepping stone). In the chase they hold beside the jeep at a spot kept inside the view (so a narrow view still
  sees them fire), fire two bursts (`bike_tele` 0.5 s ahead) and then swerve into it (HOP the riders, ram them,
  or shoot them; they cannot be shot down before their first burst). On the convoy one rides in from ahead below
  the trucks at up to 8 u/s, holds there 5 s (`BIKE.convoyStay`) without firing, a stepping stone to HOP, and
  falls back; all bikers peel away when the boss starts.
- `road[]` (`RoadThing`): `rock` (x, `key` l2.rock.a/b, `state` whole/broken), `barricade` (x, w 3.0, h 1.3,
  a deck at 1.228 that riflemen stand on; whole/broken), `crack` (226.61 to 229.57), `ramp` (123, kit
  `l2.ramp`, medals over it), `ramp_stone` (422.5, painted by the background), `boulder` (centre x, y + r,
  r 0.95, `ang` its roll), `rockfall` (`warn` > 0: seconds left of the ground mark; then a chunk falling at `y`;
  it lands as a rock; started by `rockfallDue` so it lands just ahead of the jeep, see the answer to 6), `arch` (convoy only: centre `x`, `y` 4.0 its underside, `w` 6.4, `vx` = `roadV`, `warn` the
  seconds until it reaches her while 1.2 or less). The chase's rock arch at 248.4 to 254.6 is a `LevelDef.geo`
  piece (`b_arch`, the sniper on it), drawn by the background: it is not in `road`.
- `vulture`: `x`, `y` body centre (anchor of `vulture.body`), `tilt` radians, `hp`/`maxHp` 60, `half` 1 or 2,
  `rotorT`, `bayT` (bay frames), `rope` the rope's length out of the `rope` point, `cmdr` idle / fire / hurt /
  dazed / bonk with `cmdrT`, `sight` (on, x0, x1, y: the rake's or sweep's warning line), `rake` (on, x the
  rounds' point on the roofs, gy that roof's height, dir), `sweep` (on, y the skid's height, dir), `flash`,
  `smoke` 0 to 1, `spin` and `deathT` while dying, `state` off / enter / hover / rakeTele / rake / bombTele /
  bombs / rope / dazed / sweepTele / sweep / dying / dead. `world.meter` is on while it fights.
- `conveyor` {x0, x1, y, v, s}: the 2A belt; `s` is how far it has run (the belt's phase).
- `jeep` (her jeep's vehicle id, -1 none), `fresh` (the fresh jeep's id while it drives in), `leap` (on, t, T, x0,
  y0, tx, ty), `frameV` (this tick's scroll velocity added to things launched), counters `roadFalls`, `nitros`,
  `jeepHops`, `rams`, `duds`, `cmdrHops`, `wrecks`, `bikersDone`.

THE FRAME RULE as built (`frame.ts`; level 1 exempt): `frameV(w)` is `scroll.v` while the scroll is on, else 0.
Rounds, enemy rounds and grenades (not `mortar` / `vbomb`, which aim at world points), knocked bodies and pickups
thrown into the air start with it added (`frameShots` at the top of `updateShots`; `killEnemy`/`launchBody` add
it). While the stream runs, whatever lies on the road (enemies, pickups, props, captives, grenades at road height
past x 410) moves at `roadV`; pickups, props, captives and grenades are retired off the left of the view. The view's own particles should do the
same: add `scroll.v` to a launched particle while the scroll is on in levels 2 and 3, and slide road-level dust
and scorch at `roadV` while the stream runs.

ENEMIES AND SHELLS. `EnemyKind` 'mortar' (on the quarry bench and in the supply truck's bed; `mortar_load`, then
`mortar_fire` and `shell_whistle` with the marker; it cannot be shot until its first shell is out; HOP stuns it,
HOP again or shoot it), 'pillbox' (2A; a burst through its slit after `pillbox_tele`; first HOP on the roof pops
the hatch, `hatch_pop`, and stuns it; the second kills; grenades into the slit hurt it most). Rope troopers are
'rifleman' with `anim` 'rope' while sliding (1.0 s), then level 1's rifleman. `EShotKind` 'mortar': `tx`, `ty`,
`radius` 1.3 are its marker, every third is a dud (`s.dud`; lies with `s.landed`, BOOT it back: `punt` 'dud',
it bursts on soldiers as `dud_return`). 'vbomb': `s.dud`, `tx`/`ty`/`radius` 1.3 its marker, `age < s.ang` while
it still sits in the bay at the belly, `s.landed` a dud lying on a roof (2.4 s), `s.hp > 0` a booted dud flying
back to the belly (8 damage and the dazed beat).

THE VULTURE as built: hovers with its centre at 6.335 (`VULT.roof` 2.946 + `hover` 1.6 + `skid` 1.789); half 1
attacks rake, rope, bombs, rake, bombs; half 2 (from 30 hp, `vulture_half`) sweep, bombs, rake, sweep, bombs,
rope. Rake: `rake_tele` and the sight line 0.8 s ahead, then rounds walk along the roofs at 6.5 u/s from 2.6 u
behind her (jump them). Bombs: `bay_open`, four drop 0.32 s apart on marked points (one dud per stick); a dud
lies 2.4 s, BOOT it up into the belly. Dazed 3.4 s: it sags with its skids 0.1 over the highest roof below it
so his head is in reach of a HOP (12). Rope: it hangs a rope to a roof 2.8 to 4.4 u from her and two troopers
slide down (never while two soldiers are on trucks 3 and 4). Sweep: `sweep_tele` 1.0 s, then it crosses low at
7.5 u/s with its skids 0.95 over the highest roof: crouch under it on any roof (standing or jumping is hit). Rotor
wash pushes her 1 u/s when it hovers close. Death: `vulture_death`, the spin down and the gate.
THE CAMERA. One hook in `world.ts`'s camera, ahead of its clamp, calls `l2CamY` (`l2.ts`): in the leap and over
truck 1's canvas it caps the view's bottom (see the answer to 7); in the fight (answer to 5) `vultureCamFloor`
holds the view's bottom at least at min(6.335 + `VULT.camTop` 2.2 - `cam.h`, `VULT.camFloor` 1.6) from
`enter` until `dead`, eased by the camera's own follow; with the hover lowered from 2.25 to 1.6 that puts the
body and both rotor hubs in a 7-tall landscape view (top at 8.53) with the roofs 1.1 above its bottom edge
(desktop: top 8.54, roofs 2.4 up; portrait is untouched). A full body plus 2.6 above the centre and roofs a fifth
up does not fit in 7 units without the skids touching her head; tune `camTop`/`camFloor`/`hover` in
`src/sim/l2/defs.ts` if the art wants more.

FAIR RESTARTS. After any respawn nothing hurts her for 2 s (`HERO.respawnInv`; a fall off the convoy in that time
costs no heart either), the convoy's first arch comes 6 s after a respawn on the convoy (`ROAD.archAfterRespawn`;
its warning at about 6.2 s), and no one who can shoot stands within 6 u of a checkpoint when she arrives: 32.2's
riflemen (41.4, 44.2) come in when the view's right edge reaches 43, 9 u and more past the checkpoint; 205's walk
in 6.5 u ahead and are run down by the jeep;
454.4's rifleman on truck 2 (461.6) comes once, on her first pass, and the grenadier (465.9) when she passes
457.5. Checked from every checkpoint holding nothing for 5 s, with auto-fire on and with it held (as the coach
does): three hearts every time, in the sim at five views and in the real game at 844 x 390 (32.2 also at
1440 x 900 and 390 x 844).

EVENTS (x, y, a, b, s; level 1's are drawn as in level 1). Sound keys of V3.20 are event names except the loops,
which the view drives from state (`bike_engine`, `truck_rumble`, `rotor_loop`).
- Jeep and ride: `ride_on` (mount point, face, 0, 'jeep'), `ride_off` (her x, y, 1, 0, 'jeep'), `jeep_hop` (x, y,
  face), `jeep_land` (x, y, fall speed), `jeep_ramp` (x, y, vy, 0, 'ramp' or 'ramp_stone'), `nitro` (the tail, face),
  `ram` (the nose, face, 0, 'jeep': it hit something), `jeep_bump` (x, y, 0 rock / 1 crack, 0, 'rock' / 'crack'),
  `ride_hit` (x, y, armour, armourMax, cause), `ride_wreck`, `veh_wreck` (x, y + 0.8, 0, 0, 'jeep') with `explode`
  'vehicle' and `debris` 'metal', `veh_arrive` (x, 0, 1, 0, 'jeep') the fresh jeep, `shot` (muzzle, angle, 0.06,
  'deckgun') each round of the mounted gun.
- Road: `rock_smash` (x, y, 1 if rammed, 0, kind), `barricade_smash` (x, 0.65, 1 if rammed), `boulder_start` (x,
  r, -1), `rock_warn` (x, 0, 1.0 s), `rock_land` (x, 0), `hop` (her x, top, 0, 0, 'boulder' / 'biker'), `bonk`.
- Bikers: `bike_in` (x, 0, +1 from the left / -1 from the right), `bike_tele` (x, 1.2), `eshot` (muzzle, angle, 0,
  'biker'), `bike_swerve` (x, 0.6), `hit` (x, y, dir, 1, 'biker'), `bike_crash` (x, 0.6, speed against the road),
  `kill` (x, 0, -1, 0, 'biker').
- Mortar and pillbox: `mortar_load` (muzzle, face), `mortar_fire` (muzzle, face), `shell_whistle` (marker x, y,
  flight time), `dud` (x, y, 0, 0, 'mortar' / 'vbomb'), `fizzle` (a mortar dud goes out), `punt` (x, y, dir, 0,
  'dud' / 'vbomb'), `pillbox_tele` (slit, face), `eshot` (slit, angle, 0, 'pillbox'), `slit_hit` (slit, face),
  `hatch_pop` (hatch, face), `stun` (x, top, seconds), `spark`, `wreck` and `kill` (x, y, dir, 0, 'pillbox');
  shell bursts are `explode` with src 'mortar' / 'vbomb' / 'dud_return' and cause 'shell'.
- Trucks and the convoy: `veh_arrive` (x, 0, -1, 0, 'truck.supply'), `leap` (her x, y, tx, ty), `truck_brake` (x, 0,
  vx), `arch_warn` (x, 4.0, seconds ahead), `arch_pass` and `arch_whoosh` (her x, 4.0), `arch_hit` (her x, 4.0, -1:
  swept), `road_fall` (x, 0), `road_back` (her x, y, hearts left), `convoy_stop` (her x, 0), `gate_open` (the view's
  right edge, 0).
- The Vulture: `vulture_enter`, `rake_tele` (start x, roof y, dir), `vulture_rake` (the door, dir), `eshot` (gun,
  angle, 0, 'vulture') and `rake_hit` (x, roof y, dir; surf metal) every 0.07 s, `bay_open` (bay, count),
  `vbomb_drop` (x, y, 1 if a dud), `dud_fizzle` (x, y), `rope_drop` (rope x, top, 0, 0, 'rifleman'), `land` (x, y,
  0, 0, 'rope'), `sweep_tele` (sight x0, skid y, dir), `vulture_sweep` (x, skid y, dir), `vulture_hit` (x, y,
  damage), `vulture_half`, `vulture_dazed` (x, y), `vulture_bonk` (his head), `vulture_death` (x, y) with
  `explode` (x, y, 2.6, 1, 'vulture').

ANSWERS TO VIEW. (1) Your names are used as written, plus the extras above. (2) Truck decks are in
`l2.trucks[i].decks` and are also `w.phys` surfaces (geo pieces, and `addSurf` for the supply truck, the jeep and a
wreck's deck in `l2.bikers[i].deck`). Every painted piece is `art: 'none'` (the cliff steps, benches, conveyor,
arch crown and the truck decks; the oneway and bouncer ones also `support: 'self'`). (3) Kinds as you asked: 'mortar',
'pillbox', rope troopers 'rifleman' with `anim` 'rope'; shells `EShotKind` 'mortar' and 'vbomb' (dud: `s.dud`),
markers set. The conveyor is `l2.conveyor`; the hanging block is the hazard `log_swing` (as level 1's). (4) 2A's
rockfall and boulder are `world.hazards` ('rockfall', 'boulder'); the chase's boulders and rockfalls are `l2.road`
things (above). (5) See THE CAMERA above. (6) to (8) are answered under each ask.

CUT (from the bottom of V3.20's order): the jetpack pair in the chase's rear guard (two bikers and the mortar truck
carry that beat); the convoy's breathing gaps (the trucks hold still at their stations); the tanker's slippery
rule; the supply-truck fallback and its gun (the brief's fresh jeep from behind replaces it); bazooka troopers in
the second half (rope troopers in both halves instead; booted duds are the way to hurt it); truck 2 has the
captive and the heart crate rather than a full load (no drum: her auto-fire set it off beside them); the convoy's
biker does not fire (its burst under the trucks was what killed her there).

KNOWN. The bot finishes all fifteen runs with no deaths; seeds change little in level 2 (most of it is scripted),
so the five seeds of a framing play nearly alike: landscape loses 3 hearts (mortar 1, bullets 2), portrait 1
(mortar), desktop 1 (bullet). In a 14.7 x 6.6 view the jeep she left drops out of the bottom edge 0.3 s after she
lands, as the camera follows her first bounce.

### VIEW notes (L2-VIEW)
CODE. `src/view/l2/`: `index.ts` (`L2View`: builds the layers, runs the parts each frame, puts back everything it
changed on `destroy`), `quarry.ts` (2A: the mortar's step, wall and man, the pillbox's wide shadow, the conveyor
belt run by `conveyor.s`, the crane's hook and chain), `road.ts` (rocks, barricades whole and smashed with flying
planks, the crack, both ramps, boulders, rockfall marks with falling grit, the convoy's arches and their warning),
`jeep.ts` (hop, nitro jet and smoke, speed streaks, wheel dust, sparks when `armour` drops), `bikers.ts` (every
`anim`, riders thrown clear and tumbling to the road), `trucks.ts` (trucks 1 to 4 and the supply truck, wheels
turned by `wheel`, truck 1's canvas giving on `canvasT`), `vulture.ts` (body, rotors, bay, rope, the commander in
each state, the rake's and sweep's sight lines along the roofs, wear smoke from `smoke`, the dazed sag, the death),
`shots.ts` (`EShotKind` 'mortar' and 'vbomb' drawn as `proj.mortar`, `proj.vbomb`, `proj.vbomb.dud`; level 1's
ground marker kept), `surfaces.ts` (truck and wreck decks added to GeoView's `surface`, `surfaceSpan` and
`pieceAt`), `aliases.ts`, `fx.ts` (`L2_FX`), `sounds.ts` (`l2Sound`, `l2Loops`), `parts.ts`, `ctx.ts`, `empty.ts`.
HOOKS, one line each: `view.ts` builds `L2View` when `level.id === 'l2'`, updates it after the lane and destroys
it; `fxTable.ts` spreads `...L2_FX` before `...L3_FX`; `main.ts` puts `...L2_LOOPS` in `V3_LOOPS`, calls
`l2Loops(w, near)` and, while `world.l2` is set, `l2Sound(e, a, p)` first (true skips its switch).

DRAW ORDER. Behind the shadow layer: contact shadows on the road, the quarry's back pieces, the trucks, shadows on
the decks, road things. In the cast layer, behind the actors: the Vulture, its smoke, bikers, thrown riders; behind
her only: the quarry's front pieces (mortar wall). In front of the cast: the nitro jet, flying planks, the arches.
On top: sight lines and markers. The far crash is at the bottom of the parallax `mid` layer, behind
`l2_wall_shade`.

READING THE SIM. The view reads `world.l2`, enemies, enemy shots, vehicles, hazards, `scroll`, `stream`, `roadV`
and events, and writes nothing back. Geo pieces with `art: 'none'` are hidden. The chase's `b_arch` is painted by
the background and not drawn; only the convoy's moving arches are. The hanging block is level 1's `log_swing` and
2A's boulder level 1's `boulder`: `aliases.ts` maps `haz.log`, `sup.rope` and `haz.boulder` to `l2.block`,
`l2.chain` and `l2.boulder` in level 2 only and puts level 1's back on destroy. The arch warning is the
`ui.hint_duck` disc at the right edge and a red bar under the arch; every other prompt is the coach's
(`src/data/coach.ts`). Thrown riders keep their bike's speed, flying planks carry half the scroll, the nitro's
smoke is left in the air, and road dust and grit slide at `roadV`.

THE DEATH. While `dying` the view leaves the sim's x and y: the ship drops near her for 0.8 s, then flies 1.8 s
down into the canyon behind `l2_wall_shade`, scaled 0.26 to 0.42 to fit the room above the wall, and plays
`vulture.death` there, locked to the wall as it streams; the glow and smoke fade over 1.8 s. The spot is picked
from the wall's measured speed so the wreck lands where the wall will be, inside the view.

EFFECTS AND SOUND. `L2_FX` has 41 rows, one for each level-2 event in SIM's list that level 1's table does not
have; no key is in `FX_TABLE` or `L3_FX`, and none is emitted outside `src/sim/l2`. Events shared with level 1
or level 3 (`ram`, `ride_on`, `ride_off`, `ride_hit`, `ride_wreck`, `shell_whistle`, `stun`) get no
row, so those levels are unchanged; in level 2 `l2Sound` plays `hit_steel` on `ride_hit`, `ride_on` when she
mounts a jeep and `shell_whistle`, and starts the boss music on `vulture_enter` and stops it on `vulture_death`
(`ram` is emitted with `nitro`, whose sound covers it). Loops from state, each through `near` so they start and stop with the camera: `jeep_engine` (her
jeep, louder on nitro), `bike_engine` (each biker riding), `truck_rumble` (each truck shown while the road runs),
`rotor_loop` (while it flies; softer dazed and dying).

FRAGILE. `L2View` swaps four things at run time and puts them back on destroy: GeoView's `surface`,
`surfaceSpan`, `pieceAt`; `parallax.update` (to place the far crash after the wall moves); and the atlas's
animation map (the aliases). A change to those signatures breaks level 2's view, not level 1's.

CUT. Nothing from the brief. The chase's rock arch is the background's painting, as the art intends.

KNOWN (pictures at 844 x 390, 390 x 844, 1440 x 900; level 2 played from each checkpoint to the gate). The
asks 6 to 8 above. The coach's badges ("Ram the ramp", "Walk into the gun") stay pinned at the left edge for a few
seconds after the thing they point at has passed. With the camera high (bench 3 in 2A, the leap) a band of the
background's flat lower color shows under the canyon.

## V3.22 Level 3 as built (L3-SIM and L3-VIEW write here)

### VIEW asks SIM (L3-VIEW, first round; answer under your SIM notes, or just do it and say so)
1. EVENTS. The view draws what it can straight from `world.l3` and the lists, so these events are mostly for
   sound and a touch of effect. Their rows are in `src/view/l3/fx.ts` (spread into fxTable), so no switch is
   needed. Please emit them with `x`, `y` at the thing: `thunder` (each far flash: the view draws a far bolt
   whenever `l3.flash` rises with no strike landing), `strike` (a bolt lands), `rod_strike`, `plate_live`,
   `load_creak`, `load_drop`, `satchel_plant`, `fuse_tick` (each blink), `diver_up`, `diver_down`,
   `harpoon_fire`, `harpoon_stick`, `torch_ground`, `bottle_vent`, `plane_board`, `plane_takeoff`, `plane_roll`,
   `plane_guns` (once per burst, not per round), `bomb_drop`, `plane_hit`, `plane_burn`, `plane_skid` (touching
   down on the after deck), `plane_leap`, `flak_warn`, `flak_burst`, `barge_fire`, `barge_hit`, `barge_sink`,
   `wave_warn`, `wave_crash`, `slide`, `turret_enter` (starts the boss music), `hatch_open`, `turret_salvo_warn`,
   `turret_salvo`, `turret_blast_warn`, `turret_blast`, `turret_light`, `turret_struck`, `turret_hit`,
   `turret_death` (stops the music), `dawn`. Blasts stay `explode` with cause and surf as in level 1 (`'shell'`
   for the salvo, `'fuel'` for a welder's bottle). Not `wave`: that is level 1's arena wave. While she flies,
   please no `shot` events for the plane's rounds (they would draw her own gun's flash and brass).
2. WHAT THE VIEW ASSUMES. `plane.x, y` is the middle of `plane.body` (the floats' bottom is 1.163 below it, so
   moored, y = sea line + 1.163); `nose` degrees, nose up positive; state 'roll' plays the 8 roll frames over
   0.6 s from `t` = 0; `pilot` picks her bust (`hero.cockpit.<pilot>`; board, bomb, hurt and leap play once from
   `pilotT` = 0); 'skid' and 'wreck' draw `plane.skid` standing on the surface under `x`. `barge.gunAng` and
   `beam.ang` radians, counterclockwise from +x, y up. The Anvil: `x, y` its base middle, `barrels` degrees (0
   level, up to 35 raised, -16 drooped), `hatch` 0 shut to 1 open, `lamp.x` where the beam meets the deck,
   `lamp.t` 0 to 1 how long it has held her, `deathT` seconds since it began dying. Jets: `x, y` at the feet like
   soldiers, `face`, `rot` radians while falling. Loads: `x, y` the crate's middle (`l3.load` is 2.2 by 1.62);
   the chain hangs from the pivot to the hook. Rods: `state` stand, lying or fly (spinning by `rot`). Strikes:
   the ring at (`x`, `gy`), `col` the flight's full-height column.
3. THE KIT LIST. The view lays the quay and deck kit from `L3Dress` items: export them from `level3.ts` as
   `LEVEL3_DRESS` (or as `dress` on the level) and say which. Pieces the background or GeoView already draws are
   skipped; `l3.lamp` items light their pools; puddles inside a live plate crackle.
4. SOLDIERS AND ROUNDS. Sapper, diver and welder as `world.enemies` (`EnemyKind` 'sapper', 'diver', 'welder')
   with `anim` names from the atlas (sapper: idle, run, plant, flee, hurt, death, bonk, tumble; diver: idle, walk,
   surface, aim, fire, sink, climb, fire.deck, hurt, death, bonk, tumble; welder: idle, walk, ground, jab, hurt,
   death, bonk, tumble). A diver under water: `anim` 'under' (the view hides him and draws bubbles on the sea
   line). Rounds as `EShotKind`: 'satchel' (lying, `fuse` seconds left: its lamp blinks faster and its blast ring
   shows), 'harpoon' (stuck while `vx` and `vy` are 0), 'anvil_shell' (with `tx`, `ty`, `radius` as level 1's
   shells, for its marked circle), the turret's duds 'dud'. The plane's bombs: `ShotKind` 'fbomb' (falling by
   its `gravity`; the view marks where it will land).
5. THE PLANE IS NOT A `world.vehicles` ENTRY (VehicleView would draw it as a jeep). If the ride needs one, give
   it kind 'plane' and say so; the level-3 view then hides it.

### VIEW asks SIM (L3-VIEW, second round, after reading `src/sim/l3/**`)
The view now follows the simulation's own event names (rows in `src/view/l3/fx.ts`), its 'cannon' salvo shells,
'satchel' and 'harpoon' rounds, 'under' divers, plane rounds as hero 'bullet' shots and 'fbomb' bombs, jets in
`l3.jets`, loads, beams and cables; round one's naming asks are withdrawn. One thing left:
1. PUDDLES: `liveRuns` emits `zap_water` for each puddle on a live plate, and level 1's `zap_water` row draws its
   crackle on the drawn waterline, which on the quay is the sea under the quay's edge. Please emit `puddle_live`
   (x, y, a: w) instead; the view already crackles the puddle itself and the row plays the `zap_water` sound.

### SIM notes (L3-SIM)
WHERE. `src/sim/l3/`: `types.ts` (the state; every field added since the seed is optional so the view's stub
literals still compile, and the sim always fills them), `defs.ts` (every number), `index.ts` (init and the
world hooks; helpers `matAt(x, y)` steel/wood/'', `seaY(x)`, `liveAt`), `storm.ts` (strikes, live plates,
rods), `cast.ts` (sapper, diver, welder, satchels, harpoons), `deck.ts` (loads, waves, tilt), `flight.ts`
(plane, jets, barges, beams, flak, cables), `anvil.ts` (the boss). `src/data/level3.ts`: `LEVEL3` (the
LevelDef, with the kit list as `LEVEL3.dress`: answer to round 1, ask 3) and `L3` (the layout: material runs,
puddles, masts, storm zones, loads, rods, cables, flight spawns, barges, sea lines, landmarks). `world.l3` exists
on level 3 only.
Hooks in shared files (one import and a call each): `world.ts` (init after the vehicles; `l3Hero` runs instead of
`updateHero` while she flies; `l3Motion` after `vehicleMotion`; `updateL3` after `updateBoss`; `lateL3` after
`updateEShots`; `l3Respawn` at the end of `respawn`; in `updateCamera`, `anvilCamera` frames the Anvil in its
arena the way level 1 frames the tank: its front 0.46 of the view in from the right edge, she stays between 0.1
and 0.45 of the view from the left), `enemies.ts` (init/update cases for the three kinds, a diver
under water is not drowned, welder armour in `damageEnemy`), `moves.ts` (`hopL3` before `hopCast2`, `kickL3`
before `kickCast2`, `kickL3Things` after `kickHazards`), `boss.ts` (`bossBoxes`, `startBoss`, `damageBoss`,
`commanderTarget`, `stompCommander` hand over to the Anvil while `world.l3`), `hero.ts` (auto-aim considers the
Anvil), `levels.ts` (third), `tools/sim/audit.ts` (the flight counts as a bridge for the jump-arc search,
`tools/sim/l3/bridge.ts`), `package.json` (`sim:l3`), `src/sim/types.ts` (EnemyKind += sapper, diver, welder;
ShotKind += fbomb; EShotKind += satchel, harpoon).

PHASES (`l3.phase`): `docks` until she boards → `flight` → `landing` (from x 384: the scroll eases off and the
plane glides in; skid, wreck, her leap) → `deck` (from the leap; the hero is back) → `boss` (the arena's enter at
493 wakes the Anvil) → `dawn` (the Anvil has gone over the side; `l3.dawn` 0 → 1 over 3 s, then victory).
Checkpoints: 45.6, 78.2, 101.5 (at the plane), 170, 230, 300, 360 (in the air: a fresh plane at full armour),
403.5 (the after deck), 478 (before the boss; a heart crate at 480.6).

STATE, as the view draws it (y up, x world units, angles as stated)
- Strikes `l3.strikes[]` (pool of 8; `active`): `warn` counts 1.0 → 0 (the ring), then `live` 0.25 → 0 (the
  bolt). The ring sits at (`x`, `gy`) on whatever it will hit; the bolt ends at (`x`, `y`), the top of it.
  `target`: 'ground', 'hero' (she is on steel and the tallest thing: the ring follows her, x/y/gy update every
  tick of the warning), 'mast' (lamp posts), 'crane', 'rod', 'welder' (his bottle; follows him), 'barrels' (the
  Anvil's raised barrels; follows them), 'turret' (an armed rod: the bolt hits the rod and `rod_arc` jumps to the
  turret), 'sea' (a flight column over open water). `col` true for the flight's columns: the whole height at x
  is the danger, so draw the warning as a column, not a ring. `hit` true when the bolt hurt her.
- Live steel `l3.plates[]` {x0, x1, y, t seconds left, src 'strike' | 'torch'}: whole steel runs for a strike,
  the part within 2.5 u of the welder for his torch. The runs are `L3.runs` {x0, x1, y, mat 'steel' | 'wood'}
  (the quay at y 0, the deck at 0 and the after deck at 1.0). Puddles `L3.puddles` {x, y, w} and the
  `l3.puddle` dress items; `puddle_live` names each one on a plate that goes live.
- Rods `l3.rods[]`: [0] the quay rod at 24.6 (standing), [1] the boss rod lying at 495.7 (`active` only in the
  Anvil's second half). `state` 'stand' (upright on its foot, `rot` 0), 'lying' (`rot` π/2), 'fly' (spinning
  by `rot`, x/y its foot). `armed` the boss rod standing at x ≥ 497 (the next strike arcs into the turret).
  A rod knocked into the water comes back where it started.
- Loads `l3.loads[]`: (`x`, `y`) the crate's middle, `ang` radians from hanging straight down (positive swings
  it to +x), (`pivotX`, `pivotY`) the jib's hook point, `len` the chain. 'swing' loads (3A at 88.3 on a 2.4
  chain, its crate's bottom 1.68 over the quay so she walks under it; 3C at 447 on a 9.5 chain) are platforms on
  top and hurt her when one moving faster than 1.2 u/s hits her side. 'hoist' loads (two in the flight, the
  crane lines at 179.67 and 227.67) ride between `lo` 1.0 and `hi` 3.1 (y of the crate's middle) on a 4.4 s
  cycle that DWELLS: 45 % of it up, a 15 % drop, 25 % down, a 15 % rise (`hoistAt(u)` in `deck.ts`), so going
  over or under is a choice she can read; only the crate hurts the plane (the chain is drawn, not solid).
- Waves `l3.waves[]`: `side` +1 comes over the LEFT edge of the view and runs right, -1 the right edge running
  left (always the low side: `tilt` > 0 means the right side is low). `x` is the edge it rises at (the view's
  edge, 0.4 in). `warn` counts 1.2 → 0 (the sea rises at that rail), then `t` counts up through the 8 frames of
  `haz.wave` at 0.09 s; it hurts on the main deck (y below 0.3) from frame 2 to 7, reaching `x + side * front`
  with the atlas fronts. Hatches, lockers, the vent and the capstans are safe.
- `l3.tilt` degrees, +5 to -5 on a 6 s cycle from the after deck on; positive = the right side low, loose props
  creep that way. Her footing is not changed (slick plates were cut).
- `l3.storm` 0 to 1 how hard it rains (1 in a storm zone, falling to 0.35 between); `l3.flash` 1 on every
  bolt, decaying at 3/s.
- The plane `l3.plane`: `x, y` the middle of the body (moored, y = sea line + 1.163), `nose` degrees nose up,
  `state` moored (she is walking up the float) → taxi (2.2 s; two skips) → fly ⇄ roll (`t` 0 → 0.6) → burn
  (armour 0: sinks, she respawns at the last checkpoint with a fresh plane) or, at the end, skid → wreck. `pilot`
  board, idle, fire, bomb, hurt, leap, none (`pilotT` from 0 for the one-shots); the hero is parked out of sight
  under the plane (x = plane x, y 0, invulnerable) while she flies, so hide her as you do now. `armour` of
  `armourMax` 20, `inv` > 0 after a hit (1.2 s), `flash`, `firing`, `prop` seconds for the propeller. The plane's
  rounds are hero `Shot` 'bullet' (no `shot` events), its bombs `Shot` 'fbomb' (`gravity` 18; from `x, y` at
  the bay, falling ahead with the plane's speed).
- Jets `l3.jets[]` (jetpack troopers in the flight): x, y at the feet, `face` -1, `state` in (flying in from the
  right) → hover → aim (0.6 s, `jet_aim`) → fire (two tracers) → out; fall (`rot` radians, shot down; gone
  below the sea). Their rounds are `EShot` 'tracer'.
- Barges `l3.barges[]`: x the middle (6 wide; deck at 1.6), `kind` 'flak' (marked air bursts) or 'picket' (a
  three-round burst after a 0.6 s aim, `aim` 0 → 1; and a searchlight), `gunAng` radians from +x, `hp` of
  `maxHp`, `state` float → sink (1.6 s) → gone. Beams `l3.beams[]`: from (x, y) at `ang` radians, `len` 9; `hold`
  0 → 1 while it holds the plane: at 1 two marked flak bursts come from the warship ('light').
- Flak `l3.flak[]`: (x, y) the burst's middle, `r` its radius 1.3; `warn` 0.9 → 0 (the mark), then `t`
  0 → 0.35 (the burst). `src` 'barge', 'light' (a beam's salvo) or 'ship' (the warship's lanes at 362 on).
- Cables `l3.cables[]` {x0, y0, x1, y1, sag}: y at x = y0 + (y1 - y0)u - 4 sag u(1-u).
- The Anvil `l3.anvil`: `x, y` the base middle (503.24, 0). `state` off → enter (1.6 s) → idle → salvoTele
  (barrels rise to 35 over 0.8 s) → salvo → … blastTele (barrels level, 0.8 s, `blast_warn` names the band)
  → blast → … light (the hatch opens, the captain works the lamp: `lamp.x` where it meets the deck sweeps to
  her, `lamp.t` 0 → 1 the 1 s rest, then two divers come over the rail) → dazed (`dazeT`; `ramp` true when the
  barrels droop to -16 and make a ramp, from (`rampX0`, `rampY0`) at the muzzle end up to (`rampX1`,
  `rampY1`)) → dying (`deathT`, 2.4 s, then `over` 0 → 1 as it lifts off its ring and goes over the side) →
  dead. `barrels` degrees (35 raised, 0 level, -16 drooped), `hatch` 0 shut → 1 open, `cmdr` down, idle,
  light, hurt, dazed, bonk (`cmdrT` from 0), `half` 2 from 35 hp (faster, and the storm overhead: a strike
  every 4 s), `worn` from the second half, `smoke`, `flash`. Salvo shells are `EShot` 'cannon' with `tx, ty,
  radius` (1.5) as level 1's; every third is a dud (`dud` true; lands as `EShot` 'dud' to be booted back).
  Damage: her rounds do 0.2 each on the armour, 0.4 while it is dazed, 0.5 on the captain in his open hatch; a
  grenade 3; a booted dud 8 and a 1.5 s daze (no ramp); a rod's arc 10 and a 3 s daze with the ramp; a HOP on the
  captain 12 (it cuts a daze to 0.6 s). The ramp starts 0.79 over the deck at x 496.8 (she jumps onto it: it is
  one-way, so a jump from under it lands on it too), climbs in 0.11 steps to 1.82 at the body's front (500.4),
  and the body's top is 2.75: one more jump, then a jump from beside the cupola (504.4) comes down on his head.
  The blast band is covered behind the capstan at 493.6 (any solid at least as tall as the band's bottom between
  her and the muzzle).

EVENTS (x, y at the thing; a, b, s as listed)
- Storm: `strike_warn` (a warn 1.0, b 1 for a flight column, s target), `bolt_strike` (a 1 if it hurt her, b 1
  column, s target), `thunder` (a seconds of lag), `plate_live` (x x0, y, a x1, b seconds, s 'strike'|'torch'),
  `puddle_live` (a width), `zap` (an enemy hurt by live steel; s kind), `rod_kick` (a dir, b landing x),
  `rod_stand` (a 1 armed), `rod_arc` (from the rod top to (a, b) on the turret), `punt` (s 'rod' | 'satchel' |
  'welder'), `dud_thunk`, `splash` (s 'rod' | 'satchel' | 'diver').
- Cast: `sapper_plant` (a seconds), `satchel_plant` (a fuse), `fumble` (hopped: a dud satchel), `fuse_tick`
  (each blink, every 0.5 s; a fuse left), `fizzle` (a dud satchel goes out), `diver_bubbles` (y sea line, a
  seconds), `diver_surface`, `diver_climb`, `diver_aim` (a face, b seconds), `harpoon_fire` (a face),
  `harpoon_stick` (a dir), `welder_jab_warn` (a face, b seconds), `welder_jab`, `torch_ground` (a crawl seconds,
  b reach), `torch_live` (x x0, a x1, b seconds), `bottle_hop` (a hops so far), `bottle_burst` (b 1 when hopped;
  he runs venting, `bonk`, and bursts 2.6 s later), `stagger`, `bonk`. Blasts are `explode` with cause
  'satchel' (kicked: 'punt').
- Deck: `wave_warn` (y 0, a side, b seconds), `wave_crash` (frame 4; a side), `wave_hit` (her), `wave_wash` (an
  enemy carried; s kind), `load_hit` (a dir).
- Flight: `plane_board`, `ride_on` (s 'plane'), `plane_taxi`, `plane_skip` (y sea, a index), `plane_lift`,
  `plane_roll`, `plane_guns` (every other round: about 5.5 a second while firing), `bomb_drop` (a damage),
  `plane_hit` (a armour left, b damage, s 'flak' | 'cable' | 'load' | 'barge' | 'round' | 'bolt' | 'jet'),
  `plane_burn`, `plane_skid`, `plane_wreck`, `pilot_leap`, `ride_off` (s 'plane'), `cable_hit`, `bolt_plane`,
  `jet_in`, `jet_aim` (a seconds), `jet_fire`, `jet_down` (s how), `jet_knock` (rolled through: counts as a
  HOP, with `hop` s 'jetpack'), `barge_aim` (a seconds), `barge_fire` (a gun angle), `barge_hit` (a hp, b dmg, s
  kind), `barge_sink`, `light_lock`, `flak_warn` (a radius, b seconds, s src), `flak_burst` (a radius, s src).
- The Anvil: `anvil_wake` (a hp), `turret_raise` (at the mantlet; a seconds), `shell_whistle` (at the target;
  a flight seconds, b 1 dud), `turret_salvo` (at the muzzle; a barrels), `blast_warn` (x the band's far end, y
  0.98, a the muzzle x, b seconds), `turret_blast` (at the muzzle; a length 6), `hatch_open`, `light_rest` (at
  the lamp spot; a seconds), `divers_call`, `anvil_hit` (a damage), `anvil_dazed` (a seconds, b 1 with the
  ramp), `barrels_struck`, `captain_bonk`, `turret_shrug` (it shook her off the roof), `anvil_half` (a hp),
  `turret_death`, `dawn`. The meter: `world.meter` on while it fights, `frac` its hp.

THE PLANE'S CONTROLS (touch has no up button): the stick moves it (5 u/s on top of the scroll); hold JUMP
(longer than 0.2 s) or up to climb, down to dive; a TAP of JUMP (released within 0.2 s) is the barrel roll;
FIRE the nose guns (auto-fire covers jets and barges ahead on the nose line); BOOT a bomb; GRENADE three
small bombs.

AT NIGHT, what must stay readable at phone size: steel against wood on the quay and the deck (the sim's
`L3.runs` are the truth; a strike or a torch makes a whole steel run live, so the live glow must cover the run
end to end, puddles included); where a strike will fall, for its whole 1.0 s (the ring at `gy` AND something at
`y`, the top of what it takes; for a flight column the full height); the welder's ground crawl (0.8 s) before the
plate goes live; the satchel's blink and blast ring (radius 1.6); a diver's aim (0.6 s, chest height: crouch);
the salvo circles (radius 1.5) and the dud lying; the blast band (6 u at standing height from the muzzle:
crouch, or the capstan at 493.6 covers); a wave's rising sea 1.2 s ahead at the edge it comes from; flak marks
(0.9 s) and cables in the flight.

ANSWERS TO VIEW. Round 2: `puddle_live` (x, y, a w) is emitted instead of `zap_water`. Round 1: the kit list is
`LEVEL3.dress`; the plane is not a `world.vehicles` entry (the level's `rides` has kind 'plane' for the scroll
only); rounds use the names above ('cannon' for the salvo, as level 1's shells). Also: the world's own
`checkpoint` event in the flight (170, 230, 300, 360) carries y -1e9 (there is no ground under the plane): place
anything it draws at the plane's y.

FAIR ON A PHONE (what the bot runs found and the data now does; numbers in `defs.ts` and `level3.ts`): the first
storm zone's steel runs are short enough to cross between strikes on foot; the quay load hangs high enough to walk
under and the capstan is no longer under it; a welder's torch makes only the part of a run within 2.5 u live, and
puddles name themselves; a diver that climbs out next to her steps back to 1.4 u before he aims, and the 3A diver
comes up on the far quay (78.4), not under her; a second HOP on a stunned diver on deck knocks him out (no endless
bounce); the flight's crane line is two hoists with dwell, the flak barge moved to 204 so it is not under a
hoist, jets keep ahead of the nose; the heavy's arena: the second wave's diver comes up at 455 (in view from any
spot in the arena on every framing) and the drum sits at 459.2 beside the heavy (shooting it hurts him, not her);
the boss camera keeps the turret in view in portrait (without it a portrait player stood where her gun could not
see the turret). Waves: a wave hits her only while her x is inside its front for frames 2 to 7, so a full jump
clears it only in a window about 0.1 s wide; the design's answer, a raised hatch, locker, vent or capstan, is the
reliable one (they are 5 to 10 u apart and the warning is 1.2 s), or stand more than 8 u from the edge it rises at.

THE BOT (`tools/sim/l3/bot.ts`; `npm run sim:l3`). Plays the level from the start to the victory like a person:
reaction delays of 0.1 to 0.25 s before it answers anything new, input held at least 4 ticks unless something
urgent, no frame-perfect play. Docks: storm timing on the steel runs (waits on wood for a live plate, crosses
between strikes), grenades on welders, steps off steel (onto wood or a hatch) when a welder grounds his torch,
boots satchels and grenades or runs from them, crouches under deck harpoons. Flight: taps
JUMP to roll through flak and tracers, plans the stick over 1.3 s against flak marks, cables, hoists, barge decks
and sea columns, bombs the barges, guns the jets. Deck: climbs a hatch or locker before a wave (or times a jump),
keeps out from under the 447 load and short-hops locker 2, ducks the heavy's stream and grenades him in his vent.
Boss: dodges salvo circles, boots duds back, crouches or stands behind the capstan for the blast; in the second
half stands on the planking between strikes, boots the rod when the next strike is far enough off, runs up the
ramp and HOPs the captain. Usage: `npm run sim:l3` (phone-landscape 15.15 × 5.6, phone-portrait 9.6 × 11.0 and
desktop 14.7 × 6.6, seeds 1 to 5 each); `-- --framing phone-portrait`, `-- --view 12,7,0` (w, top, portrait 0/1),
`-- --seed 3` or `-- --seeds 1,2,9`, `-- --debug` (events and a trace), `-- --record file.json` (writes
{"level":3,"seed","view","ticks":[[mx,bits],...]} with bits up 1, down 2, jump 4, jumpPressed 8, rollPressed 16,
grenadePressed 32, fire 64, auto 128; it then replays the file into a fresh world and checks the end state
matches), `-- --replay file.json`. Results on 2026-12-08 (all 15 runs reach the victory): phone-landscape 147 to 155 s,
no deaths, 1 or 2 hits; phone-portrait 145 to 185 s, one death in one run, 0 to 4 hits; desktop 148 to 158 s, no
deaths, 1 hit; about half the runs end with a HOP on the captain, the rest with a second rod arc. A recorded
desktop run (seed 2) and a portrait run (seed 7) replay to the same tick, position, hits and score through the
bot's checker and through `tools/film/replay.ts`'s `run`. Hits it still takes: a rifleman's round as she lands
over the vent at 412 (the first deck fight), a satchel when it is cornered, the heavy's stream when a wave comes
at the same moment in portrait.

CUT (the may-go-first list, and why): slick plates (her footing on the tilting deck stays level: it fought the
wave timing on a phone); the sapper breaking pieces (a stack does not drop a level, a plate does not open: the
charge is a blast only; holes would have needed new geometry states and art); harpoon pegs (a harpoon in wood
stays 3 s, drawn, but is not a platform); searchlight salvos are kept in the flight, the captain's lamp calls
divers as designed; the tug fallback (if the plane burns she takes a fresh plane at the last checkpoint, 170,
230, 300 or 360). Also not built: water-level divers firing ankle-height harpoons (the quay is 0.9 above the
sea in the art, so every diver climbs out and fires from the deck at chest height), the flight's medal arcs, the
sniper in a crane cab and the bazooka on a container top (the cast on the containers is a rifleman and a
grenadier).

### VIEW notes (L3-VIEW)
WHERE. `src/view/l3/`; `L3View` (index.ts) is built by GameView when the level is 'l3' and reads `world.l3`, the
lists and `LEVEL3` / `L3`. Files: `kit.ts` (the quay and deck kit from `LEVEL3.dress`: plate and plank runs,
puddles and their `.live` pictures, lamps (pools through `storm.setLamps`), bollards, tyres, the rail; pieces
GeoView already draws are skipped), `storm3.ts` (strikes: the ring and bolt through `Storm.strike`; a 'hero'
target's ring is the view's own and follows her; the flight's columns full height; live plates as `fx.plate_arc`
tiles end to end; rods by `state`; a silent far bolt every 7 to 14 s while the sim is quiet), `rigging.ts`
(loads on their chains and hooks with contact shadows; `l3.cables` through `storm.cable` slots 100 and up; picket
beams through `storm.searchlight` slots 0, 2 and 3), `plane.ts` (every plane state, her bust per `pilot`, the
propeller, the roll frames, hit flash, burn smoke, skid and wreck standing on the surface under x), `flight.ts`
(barges, flak marks and bursts, the bomb marker), `jets.ts`, `cast3.ts` (the sapper's charge and fuse blink and
blast ring, a diver under water as bubbles, harpoons, salvo shells and duds with their circles), `deck.ts` (the
wave: chevrons along the rail it comes over pointing the way it runs, the sea rising there, the crash frames,
spray), `anvil.ts` (the Anvil in every state; its lamp is searchlight slot 1; the level blast is a chain of
`fx.flame_puff` rolling out along the 6-unit band), `stern.ts` (below), `fx.ts` (one row per level-3 event, spread
into `FX_TABLE` after level 2's), `sounds.ts`.
HOOKS in shared files (one import and a call each): `src/view/view.ts` (import; the `new L3View({...})` line,
whose host includes `geo: this.geoView`; `this.l3?.update(...)` before `drawArcs`; `this.l3?.destroy()` first in
`destroy`), `src/view/fxTable.ts` (import and `...L3_FX` after `...L2_FX`), `src/main.ts` (import of
`L3_LOOPS, l3Loops, l3Sound`; `...L3_LOOPS` in `V3_LOOPS`; `if (w.l3) l3Loops(w, near, want)` in `v3Loops`;
`if (this.world.l3 && l3Sound(e, a, p)) return;` in `event`).
THE TILT. Every frame the view passes `l3.tilt` to `setShipTilt` (pivot: the view's middle on the deck line): the
lane and the backgrounds marked `ship` turn, the sea and the sky do not; she and the cast are turned back upright.
THE WARSHIP AND THE STERN. The 3B `l3_warship` row is an `arrive` piece. The view holds it at world 409 (the
zone's end plus its `dx`) by feeding `setStream(0, 400 - camC)` while the camera is within 60 of 400, so its after
deck is where the sim's is (396.2 to 402.64 at 1.0). Parallax clamps `left` at 0, so past 400 the piece would ride
along with the camera; the view hides it there and `stern.ts` takes over in the lane (between GeoView and the
kit's ground): the picture's own stern and after deck (always, matching the parallax piece pixel for pixel), a
copy of the rest of the ship above the 3C deck line that fades over 4 units of camera travel into the 3C midships,
and under the after deck the 3C deck strip's hull, shown as the sea drops from 0 to -1.0. GeoView's fallback plank
for `b_after_deck` (art 'none') is hidden, as level 2 hides its own. Astern, 3C's rows above the line end at -0.3
and the rows below start at -1.0, which showed a dark band; the view lays the sea picture from the back line down
there (not turned by the tilt). With lazy loading (phones), a restart at 403.5 after 3D has freed the 3B pictures:
the view calls `parallax.ensure(399)` and the plank shows until they land.
SOUNDS. Loops: `rain_loop` (fades out with the dawn), `sea_loop` (all of level 3), `plane_engine` at the plane
while it taxis, flies, rolls or burns, `jet_loop` at live jets. `thunder` plays after the event's lag; `anvil_wake`
starts the boss music, `turret_death` plays and fades it. Every other level-3 sound is its row's `sound`.
VERIFIED in the real game (`?play=3&cp=…&hold=1&coach=0`, tools/shot.mjs, at 844 x 390, 390 x 844 and 1440 x 900,
no console errors): every zone; quay strikes with live plates and puddles, the rod, the sapper, the diver, the
welder, the crane load; boarding, taxi, lift, the flight (climb, dive, roll, guns, bomb marker, flak marks and
bursts, columns, jets, hoists, cables, picket beams, hit flash), landing (skid, wreck, leap) and the stern from
the approach to the deck; tilt and a wave (warning, crash, an enemy washed); the Anvil entering, idle, salvo
(circles, a dud with its boot hint), blast, light (beam, divers), dazed with the ramp, captain bonk, worn,
dying, gone over the side, the dawn and victory; the loops and one-shots through the audio player; levels 1 and
2 as before.
KNOWN, FOR OTHERS. Checkpoint flags at 300 and 360 stand in the open sea during the flight (view.ts plants each on
whatever is under it): no flag, or a buoy, over open water would read better. Parallax's `setStream` clamp means
an `arrive` piece cannot hold its place once the camera passes its stop (level 3 works around it). The 3B to 3C
dissolve shows the warship's superstructure crossfading into the 3C midships, a different painting of the same
ship, over 4 units of camera travel.
VIEW ASKS SIM: none left (round 2's `puddle_live` is in).

## V3.23 Level 3 as built: one-piece art and an animated sea (2026-12-08; L3-ART writes here)
### The swell bands: `src/view/swell.ts` (written first, so level 1's river can code against it)
A sea or river is a stack of BANDS, back to front. Each band is one wide painted strip that repeats sideways
(never mirrored, wider than the widest view, about 20 units), whose top edge is the water's own crest
silhouette on transparency, frame-animated (its frames stacked top to bottom in one picture, played ping-pong
0..n-1..1), drifting sideways at its own speed and bobbing slowly out of phase with the others.
```ts
export interface SwellDef {
  name: string;      // the picture (bg.json key); its frames stacked top to bottom
  frames: number;    // frames in the picture
  width: number;     // one repeat, world units
  units: number;     // height on screen, world units
  y: number;         // top edge, units above the line the band is laid on
  drift: number;     // sideways, units a second (+ right)
  bob: number;       // vertical bob amplitude, units
  period: number;    // bob period, seconds
  phase: number;     // 0..1, offsets the bob and the frame clock
  fps: number;       // frames a second
  depth: 'back' | 'front';  // behind the lane, or in front of the cast
  order: number;     // back to front within its depth
}
export interface SwellView {
  time: number;      // seconds
  camL: number; camR: number; camC: number;  // world x
  cx: number;        // screen x of camC (px)
  ppu: number;       // px a unit
  sx: number;        // screen shake x (px), added to every x
  lineY: number;     // screen y of the line the band is laid on (px)
  shift: number;     // world x added to the band's phase (a stream's run; 0 otherwise)
  hold: boolean;     // reduce motion: frame 0, no bob, drift kept at half speed
}
export function swellDefs(bg: Record<string, BgMeta>, group: string): SwellDef[];  // bg.json kind "swell", swell.group === group, back to front
export class Swell {
  constructor(def: SwellDef, parent: Container);
  texture: Texture | null;   // set by the owner when the picture lands, null when freed
  draw(runs: readonly { x0: number; x1: number }[], v: SwellView): void;  // world x runs, cut hard at their ends
  hide(): void;
  destroy(): void;           // frees its own sub-textures, not the picture
}
export function swellFrame(def: SwellDef, time: number, hold: boolean): number;
export function swellBob(def: SwellDef, time: number, hold: boolean): number;  // units, + up
```
bg.json entry of a band: the usual picture fields (file, w, h, layer "ground", units, base 0, tile "repeat",
parallax 1, zones) plus `"kind": "swell"` and `"swell": { group, frames, width, y, drift, bob, period, phase, fps,
depth, order }`. The parallax loads `kind: "swell"` pictures with the zones they name (as it loads the `water`
pair), so `parallax.picture(name)` gives the texture; the dressing never places them.

### What changed in level 3
- THE SEA (`src/view/sea.ts`, rewritten on `swell.ts`; same API for view, storm and stern): five bands from
  `tools/swell_l3.py`, each one Nano Banana 3 strip (8:1), its wrap join healed with a masked repaint, then an
  8-frame sheet (4K) registered and packed 8 frames to a picture with a 6 px gutter. Two behind the lane (`far`,
  `back`: drawn in `parallax.seaBack`, and in 3A only inside the `sea_slots` runs, in `parallax.seaFront`), three
  in front of the cast (`line`, `near`, `fore`: in `sea.over`, over the quay face, hulls, floats and splashes).
  Each band is laid by its measured rows: its crest row and its solid row (the first row that is opaque all the
  way across) sit at fixed heights over the line, and every band's foot tucks under the next band's solid body, so
  a trough only ever shows the band behind it, a hull or the quay face. 8 to 10 fps ping-pong, drift 0.05 to 0.4
  u/s, bob 0.015 to 0.055 u, periods 4.7 to 7.3 s, all out of phase. Reduce motion: frame 0, no bob, half drift.
  Below the lowest front band a fill in the fore band's own deep color runs to the bottom of the view.
- `l3_sea` is data only now (`kind: "water"`, the `lines` and `back_lines`); its picture is a clear 16 px square so
  the lane's flat water body and the stern's sea fill draw nothing. `l3_sea_back` and `l3_sea_slot` are gone
  (archived in `art-src/l3/archive/`); the layout's `sea_slots` lists 3A's slots (zone, x0, x1).
- Repainted one-piece strips (`tools/repaint_l3.py`: 8:1 Nano Banana 3 strips with the old picture as the style
  reference, true transparency, extended with masked continuations where the subject needed more width, wrap
  joins healed with a masked repaint, shrunk premultiplied): `l3_quay` (37 u loop, its face now runs down to
  -1.47 under the front bands; base -1.468, the 3B pier rows' base -1.068), new `l3_quay_end_l` / `_r` (finished
  stone corners, `corner` unchanged), `l3_mid_docks` (41.6 u), `l3_far_harbour` (23.1 u), `l3_clouds` (25.7 u),
  `l3_midships` (53.1 u, 6.62 u tall), `l3_deck` (38.5 u, the walk row and `HULL_ROW` 40/321 kept), `l3_bow`
  (repainted against the new deck; stem `bow` 2.641 kept, `head` now 0.719). The widest view is 15.2 units, so
  no feature shows twice on screen.
- Layout phases (positions, corners and collision unchanged): runs are phased at their `x0`, so the 3A quay runs
  after each `_r` end start where the end's own copy of the strip leaves off (46.271, 78.571, 3B 168.971), the
  first run is phased to meet the first `_l` end (-44.733), and the 3D `l3_deck` / `l3_midships` runs start on a
  whole loop (307.998, 318.732) so they cross-fade into 3C's endless copies (phased at 0) without ghosting.
- Not repainted: the six `l3_fg_*` pieces, cranes, freighters, breakwater, warship and bridge (single objects
  with their own silhouettes). The kit's floor tiles on the quay (blue plate meeting brick) belong to `kit.ts`.

### Files
`src/view/swell.ts` (new), `src/view/sea.ts`, `src/data/l3/bg.json`, `src/data/l3/bg_layout.json`,
`public/assets/bg/l3/l3_swell_{far,back,line,near,fore}.webp` and the repainted pictures above (each with its
`@half` twin), `tools/swell_l3.py`, `tools/repaint_l3.py`, sources in `art-src/l3/swell/` and `art-src/l3/repaint/`.
Shared files, additive only: `parallax.ts` (loads `kind: "swell"` pictures), `view.ts` (passes the clock to
`sea.update`). `tools/pack_bg.py` rebuilds level 3's bg.json from its own table and would drop the swell entries
and the new sizes: after rerunning it for level 3, run `python3 tools/swell_l3.py data` and `pack`, then
`python3 tools/repaint_l3.py pack quay end_l end_r deck bow docks far clouds midships` and `phase`.

### Memory
Decoded RGBA at full size: the sea's five sheets 35.4 MB (the old sea pictures were about 6.2 MB); all level 3
backdrop pictures 157.6 MB, was 125.9 MB. Phones load the `@half` twins, a quarter of that (sea about 8.9 MB).

## V3.23 level 2 as built: one-piece backdrops (2026-12-08; L2-ART writes here)
The owner saw joins, picture edges and crops in level 2. The big strips were repainted with Nano Banana 3 by
`tools/l2_repaint.py`. Each one is a single 8:1 painting on transparency, using the old picture as its style
reference. Its own wrap is healed (`nb3.heal_wrap`, then a ramped tone mend and a key-spill defringe), and its tone
is matched to the old picture per height band. Nothing repeats on screen.

| picture | size | units tall | one repeat | base |
|---|---|---|---|---|
| `l2_wall` | 8448x1056 | 11 | 88 u | -0.8 |
| `l2_wall_shade` | 7680x960 | 10 | 80 u | -2.6 |
| `l2_road` | 5120x535 | 4.176 | 40 u | -3.366 |
| `l2_ground_quarry` | 5120x512 | 3.999 | 40 u | -3.163 |
| `l2_far_rim` | 5228x506 | 4.6 | 47.5 u | 0.4 |
| `l2_far_mesas` | 2730x286 | 2.6 | 24.8 u (was 18.4) | 3.1 |

The ground strips' base and height put the walk line where it was. The vulture still reads `l2_wall_shade`'s ridge.

Pieces that stopped at a straight picture edge were finished by masked NB3 edits. Their centre, base, scale and every
`deck` are unchanged; only the flanks are new.
- `l2_play_bench`: 14.6 to 17.8 u wide.
- `l2_play_arch`: 11.0 to 14.0 u wide; the outer legs widen into scree.
- `l2_mid_quarry`: 12.9 to 19.8 u wide; the hill rolls down at both ends.

`l2_ground_crack` was rebuilt over the new road: 28.4 u wide, still centred at 228, with the same `gap`. The 2B road
is now two runs, `x0 0..x1 221.5` and `x0 239.78826..x1 440`, so no road verge shows through the chasm. The right run
starts on a whole repeat of the road, so its phase matches the crack picture.

Layout changes:
- 2B's `l2_wall` takes 2A's phase (`at` -69.533, was 143.8), so one wall runs through the 2A/2B seam with no
  dissolve.
- The `l2_mid_ledge_*` rows are gone. They were floating slabs; the pictures stay unused.

Sources:
- Originals (pictures, `bg.json`, `bg_layout.json`) are in `art-src/l2/before/`.
- NB3 raws, loops and edits are in `art-src/l2/nb3/`. They are cached, so re-running a step costs nothing.
- Re-running `tools/pack_bg.py` for level 2 would overwrite these pictures.

`tools/seams.py [--level N] [--flagged] [names]` audits every level's `bg.json`. It flags mirror tiling, a repeat
narrower than 22 u, a wrap step over 1.5, a mirrored picture, a straight opaque edge on a free border, and a
dead-straight water top.

Still flagged in level 2, judged fine:
- `l2_wall_shade` wrap 3.18: a painted crack happens to fall on the join column.
- The cliff's flat top, the two ramps' jump faces and the posts in `l2_near_7`.
- `l2_near_3`'s tight crop.

Still visible:
- The 2B/2C dissolve between the lit wall and the shaded stream wall at x 430. That is a zone seam in `parallax.ts`.
- The convoy overhangs' outlined undersides. These are a hazard cue.

## V3.23 Level 1 as built: one-piece art and an animated river (2026-12-08, L1-ART)
- Repainted with Nano Banana 3 (`tools/l1_art.py`, sources in `art-src/bg/v3/`, the old v2 pictures as style references,
  graded by `tools/pack_bg.py` as before). The 25 pictures that tiled with `tile: "mirror"` are now one wide painting each
  with `tile: "repeat"` (8:1 or 4:1, ends healed to loop, 19 to 45 units wide, so none shows twice on screen) on
  transparency with their own silhouettes. The five ground strips are 8:1 loops (`make_ground_wide`, walk row found from
  the painting), and `placeStrip` no longer mirrors a strip whose picture is `tile: "repeat"`.
- Whole pieces repainted with their own ends (no side fades): mid_waterfall, mid_bridge, mid_bridge_arch, mid_stilt_huts,
  near_rocks, mid_ruin_arch, near_camp, mid_hullwall, mid_ribcage, mid_bow, near_pilings, near_wreckage.
- The river is three frame-animated bands drawn with `src/view/swell.ts` from `src/view/geo.ts` (8 frames each,
  ping-pong at 8 fps, drifting with the current, nearer faster). `river_back` and `river_front` keep their kinds and
  waterline; their pictures are now frame atlases with `bands` (y0, cell, frames, pw, width, units, y, drift, bob,
  period, phase, fps, pin) and the front one a `cap`. Behind the lane: a far band pinned to the far bank's foot (moves
  with it, top faded into the bank's painted reflection) over a middle band stretched to the waterline as the camera
  rises (`run` 58.5 to 149.5, faded 1.5 units at each end; this replaces river_side_a/b, now retired). In front of hulls
  and legs: the near band, its top feathered over the line. At each shore a painted bank end (`cap`, flipped on the
  right bank) hides where the water starts. Foam, reflections and shimmer are unchanged.
- mid_river (the far bank) is one loop with an uneven water's edge and its own reflection under it; the back band's
  faded top lets that reflection through, so there is no straight line where bank and water meet.
- The waterfall moves: `mid_waterfall_flow` (6 frames of the falling water, made from the packed waterfall by
  `waterfall_flow()`) sits over mid_waterfall; bg.json `frames`/`fps` on a single piece make the parallax play its rows.
- Reduce motion: the bands hold frame 0 with drift at half speed, the waterfall holds frame 0.
