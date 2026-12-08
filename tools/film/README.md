# Film tools

The trailer is made from the real game, played by its bots inside the page, filmed frame by frame in headless Chrome, and cut on the music's beat grid with the game's own sounds mixed under it.

Everything big goes in `film/` (ignored by git): runs, snapshots, frames and finished videos.

## The chain

1. `snap.mjs` freezes the game's code, so a run replays exactly while others keep editing: `film/snap/<id>/`. Its `index.html` loads `./src/main.ts`, so the page runs the frozen code and not the live tree. The bots' copies in a snapshot are made loadable in the page (`node:fs` read lazily, `main()` only from the command line, `Bot` exported); the bots themselves are not touched. `node tools/film/snap.mjs --page-bots <id>` redoes that for an older snapshot.
2. `play.mjs` opens the snapshot's page and lets a bot play a level there, recording its inputs and every game event: `film/runs/*.json`.
3. `record.mjs` opens the same page, replays the run up to each shot and films it: `film/shots/<list>/<shot>/`.
4. `cut.py` lays the shots on the beat grid, mixes the music with the sounds each shot heard, and encodes the mp4. `--check` checks the framing first.
5. `look.py` measures the result and makes a contact sheet.

Runs are recorded in the page, not in Node: Chrome and Node round one float differently, and the difference grows until a Node run no longer replays in the page.

## Commands

```sh
node tools/film/snap.mjs [id]
npx tsx tools/film/play.mjs --out film/runs/l1-w15-s7-high.json --view 15,6.75,0 [--ppu 128] --seed 7 --variant high --snap <id> [--level 1] [--stuck 90]
npx tsx tools/film/play.mjs --out film/runs/p2/l2-w15-s7.json --level 2 --bot tools/sim/l2/bot.ts --view 15,6.75,0 --ppu 128 --seed 7 --snap <id> [--cp 454.4] [--hand tools/film/lists/hands/l2-arch.json] [--ticks n]
npx tsx tools/film/record.mjs tools/film/lists/test-level1-c.json [shot,shot] [--fresh] [--snap <id>|new] [--every n | --peek] [--out dir] [--scale n]
python3 tools/film/cut.py tools/film/lists/test-level1-c.cut.json out.jpg --check [--step 0.5]
python3 tools/film/cut.py tools/film/lists/test-level1-c.cut.json film/test-level1-c.mp4 [--wav]
python3 tools/film/look.py film/test-level1-c.mp4 <dir> [step]
python3 tools/film/sheet.py --shot film/shots/test-level1-c/finale out.jpg [frame,frame,...]
python3 tools/film/sheet.py <dir | a.jpg,b.jpg> out.jpg [cols] [cell]
python3 tools/film/beats.py public/assets/audio/music/level.mp3 75 0.775 [from] [to]
python3 tools/film/tempo.py public/assets/audio/music/level.mp3
```

- `play.mjs` prints `PASS` when the bot finishes the level, `FAIL` when it makes no progress for `--stuck` seconds (90 by default; a boss fight can hold her still for a long time), and `CUT` when `--ticks` runs out. It takes level 1's `Bot`, level 2's `Bot` and level 3's `L3Bot`; `--cp` starts from a checkpoint.
- `--hand` plays by hand where a bot would be dull. The script is a list of steps, each held until it ends: `{ "mx": 0, "hold": ["down", "auto"], "tap": ["jumpPressed"], "every": 0.5, "until": "arch_pass", "t": 0.35, "x": 470 }` (`until` an event type or `type/s`, `t` seconds, `x` her position in the direction of `mx`), or `{ "bot": true }` to hand back to the bot. `l2-arch.json` stands her on the convoy until an arch comes, ducks it, then lets the bot finish.
- `--base run.json --from tick` plays a recorded run's own inputs up to `tick`, then the `--hand` script: the way to change only the end of a bot's run (`l1-breaker.json`, `l2-dud.json`: one calm slide-kick on a dud; `l3-anvil.json`: a low hop on the captain and a still finish). Check that the events before `tick` match the base run.
- `--cam` adds the game camera's `[tick, x, y]` for every tick to the run file, to see where the game's own camera moves before filming.
- `--fresh` on `record.mjs` records each run its shots need again with `play.mjs`, trying the list's seeds until one passes (or any, with `"partial": true`).
- `--every 10` or `--peek` saves only some frames, for a quick look at framing.
- `sheet.py --shot` draws what must stay in frame on a shot's saved frames: her (green), the boss (yellow), events (pink).
- To find moments, read a run's `events` (`tick`, `type`, `s`, `x`, `y`, `a`, `cause`, and her position `hx`, `hy`).

## Pages, views and the frame

A view is `[w, top, portrait]`: `w` units across and the ground line `top` units below the top edge (`?film=w,top`).
The page is `w x top / 0.8` units at `ppu` CSS px a unit; by default `ppu` makes the page 1080 px tall. Both sides must come out whole.
The bot plays with exactly the page's view, so its enemies engage at the distances the picture shows.

The list's `frame` is the picture, `[1920, 1080]` for 16:9 or `[1080, 1080]` for a square.
When the page is the frame's size the picture is the game's own camera. When the page is bigger, a frame-sized window pans inside it:
it holds still if one place keeps everything in, and otherwise glides (a smoothed path that keeps her, the boss and each event's keep box at least 0.6 units, at worst 0.3, inside), never zooming.
Vertically it keeps the ground line where the game puts it unless something would leave the top.

Views used for level 1 at 16:9:

| shots | view | ppu | page | picture |
| --- | --- | --- | --- | --- |
| on foot | 15, 6.75 | 128 | 1920 x 1080 | the game's camera, 15 x 8.44 units |
| the ride | 16, 7.2 | 120 | 1920 x 1080 | the game's camera, 16 x 9 units |
| the boss | 20, 8.4 | 120 | 2400 x 1260 | a 16 x 9 unit window panning in 20 x 10.5 (with `zoom` 0.9, a 17.8 x 10 window) |

The same views serve levels 2 and 3: on foot (the quarry, the convoy roofs, the docks, the deck), the rides (the jeep, the float-plane) and the bosses (the Vulture, the Anvil).
The boss page is taller so the game's camera does not climb after her when she bounces off the commander; the window tilts with her instead and the tank stays whole.
A `zoom` under 1 widens the window up to the whole page height: the Anvil and her together are wider than 16 units, so its shots use 0.875 to 0.9 and the window holds still.
What must stay in: her (during the flight, the float-plane, 6.6 x 2.5), the boss (the Breaker, the Vulture 8 x 3.9, the Anvil from the barrels' tips to its stern, 10.1 x 5.1), and each event's keep box.

## Shot list

```json
{
  "out": "film/shots/test-level1-c",
  "frame": [1920, 1080],
  "scale": 2,
  "flash": 0.15,
  "snap": "20261208-191439",
  "runs": { "film/runs/l1-w20t-s4242-low.json": { "bot": "tools/sim/bot.ts", "view": [20, 8.4, 0], "ppu": 120, "seeds": [4242], "args": ["--variant", "low"] } },
  "shots": {
    "finale": { "replay": "film/runs/l1-w20t-s4242-low.json", "at": { "event": "boss_death", "offset": -200 }, "frames": 440, "smooth": 2.0 }
  }
}
```

A shot has:

- `replay`: a run file, or `{ "base": run, "from": tick, "script": [...], "len": n }` to play by hand from a tick.
  - Script entries are `[tick, { "mx": 1, "fire": true, "auto": true, "jump": holdTicks, "boot": true, "grenade": true, "up": true, "down": true }]`. Each entry holds until the next.
- `at`: the tick of the first frame, or an anchor `{ "event", "s", "cause", "nth", "after", "offset" }`.
- `frames`: how many frames to film. Take spare frames at each end.
- `pre`: ticks of normal play before the first frame (default 90).
- `slow`: `[[frame, speed], ...]`. It uses the game's own drawing between ticks.
- `margin` (0.6), `smooth` (seconds, 1.2) and `still` (`"auto"`, `true`, `false`) for the window; `keep` (event types) and `extra` (boxes) for what must stay in.
- `zoom` over 1, `center`, `move` and `follow` set the window by hand instead (a punch-in: not for trailer shots). `zoom` under 1 widens the panning window. `whole` turns the panning off.
- `flash`: the most the whole-screen flash may show.

Each shot folder has the frames, `sfx.json` (every sound the game played), `meta.json` (each frame's tick, speed, window and where she and the boss are), `keep.json` (each frame's boxes in page px) and `shot.json`.
`record.mjs` ends with the least room each thing had inside the picture; anything under 0.3 units is marked, with how much of it lay outside the game's own camera.

## Clean frames

The rig hides everything in `#game` except the canvas, the score popups, the hints, the aim hint, level 2's road warning and the chevrons of level 3's wave warning, and keeps the screen flash under `flash`.
Setting a bot and `coach=0` turn the coach off; `?film` turns off the large-window inset, so the picture fills the page edge to edge.

## Cut list

```json
{
  "shots": "film/shots/test-level1-c",
  "size": [1920, 1080],
  "music": [{ "file": "public/assets/audio/music/level.mp3", "bpm": 75, "first": 0.775, "from": 11, "beats": 20 }],
  "edit": [{ "shot": "rocket_boot", "beats": 4, "first": 35 }],
  "sfx": { "under": -9, "trim": 18, "lid": -2, "level": 0, "skip": [], "width": 1 },
  "tail": 0.5,
  "music_end": { "at": 16.12, "fade": 0.38 },
  "lufs": -14
}
```

- `music` segments play one after another. `first` is the time of a beat, `from` the beat to start on.
- `edit` cuts are laid end to end. `beats` is the length and `first` the shot's first frame. A cut may set `sfx` (dB) or its own `under`.
- `sfx.under` sets each cut's sounds that many dB under the music, within `trim` dB.
- `sfx.lid` keeps the sounds' short-term level at most that many dB over the music's, by turning the sounds down only, so the music never pumps.
- `tail` adds seconds after the last beat; `music_end` fades the music out from `at` over `fade` seconds.
- The mix is brought to `lufs` and limited to -2 dBTP. The video is `size`, H.264 High, yuv420p, BT.709, 60 fps, with AAC 192k.
- `--check` prints each cut's least room per thing and draws every cut's first, middle and last frame and one every `--step` seconds, with the boxes.

## Music

- `level.mp3`: 75 bpm, first beat 0.775 s, 89.6 s, looped by the game, even in level (no quiet passages). Bars start about every 3.2 s from 0; the drums phrase in 8 bars, with a fill in the 7th (22.4 to 25.6 s), so 25.575 s (beat 31) ends a phrase. Bar 3 (9.575 s, beat 11) is one of the strongest early downbeats.
- `boss.mp3`: 85 bpm, first beat 0.350 s. Beat 16 (11.64 s) starts a section. Beats 28 and 29 are a near-silent break, and beat 30 (21.53 s) slams back in.
