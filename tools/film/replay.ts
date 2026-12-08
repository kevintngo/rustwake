import { World } from '../../src/sim/world';
import { LEVELS } from '../../src/data/levels';
import { emptyInput } from '../../src/sim/types';
import { writeFileSync } from 'node:fs';
import { build, readJson, ROOT } from './script.mjs';

export interface Replay {
  level: number;
  seed: number;
  view: { w: number; top: number; portrait: boolean };
  cp: number;
  ticks: [number, number][];
}

const BITS = ['up', 'down', 'jump', 'jumpPressed', 'rollPressed', 'grenadePressed', 'fire', 'auto'] as const;

const LOUD = new Set([
  'hop', 'boot', 'punt', 'return', 'dive', 'ride_on', 'ride_off', 'beach', 'ram_hit', 'ram', 'boss_enter', 'boss_phase', 'boss_death', 'boss_cannon', 'boss_shove',
  'herodown', 'hurt', 'captive_free', 'pickup_weapon', 'log_hit', 'boulder_crush', 'mine_kick', 'veh_wreck', 'chain', 'commander_out', 'victory', 'checkpoint',
  'rocket_back', 'rocket_dud', 'tank_burst', 'drum_hit', 'gate_break', 'interrupt', 'arena_lock', 'go', 'throw', 'zap_water', 'arc',
]);

export function makeWorld(r: Replay): World {
  const def = LEVELS[r.level - 1];
  if (!def) throw new Error(`level ${r.level} is not in LEVELS`);
  const w = new World(def, r.seed);
  w.setView(r.view.w, r.view.top, !!r.view.portrait);
  w.snapCamera();
  if (r.cp > 0) {
    w.checkpoint = r.cp;
    def.triggers.forEach((t, i) => (w.triggerDone[i] = t.at <= r.cp + 0.5));
    w.respawn();
    w.events.clear();
  }
  return w;
}

export interface RunOut {
  samples: Record<number, [number, number]>;
  events: { tick: number; type: string; x: number; y: number; a: number; b: number; s: string; cause: string; hx: number; hy: number }[];
  ticks: number;
  phase: string;
  deaths: number;
  hits: number;
}

export function run(r: Replay, want: number[] = [], stop = Infinity): RunOut {
  const w = makeWorld(r);
  const f = emptyInput();
  const set = new Set(want);
  const out: RunOut = { samples: {}, events: [], ticks: 0, phase: '', deaths: 0, hits: 0 };
  const n = Math.min(stop, r.ticks.length);
  for (let i = 0; i < n; i++) {
    const t = r.ticks[i];
    f.mx = t[0];
    for (let k = 0; k < BITS.length; k++) (f as unknown as Record<string, boolean>)[BITS[k]] = (t[1] & (1 << k)) !== 0;
    w.step(f);
    for (let k = 0; k < w.events.n; k++) {
      const e = w.events.items[k];
      out.events.push({ tick: w.ticks, type: e.type, x: e.x, y: e.y, a: e.a, b: e.b, s: e.s, cause: e.cause, hx: w.hero.x, hy: w.hero.y });
    }
    w.events.clear();
    if (set.has(w.ticks)) out.samples[w.ticks] = [w.hero.x, w.hero.y];
  }
  out.ticks = w.ticks;
  out.phase = w.phase;
  out.deaths = w.deaths;
  out.hits = w.hitsTaken;
  return out;
}

export function stamp(file: string): { ticks: number; phase: string; deaths: number; hits: number } {
  const r = build(file) as Replay;
  const marks = Array.from({ length: Math.floor(r.ticks.length / 500) }, (_, i) => (i + 1) * 500);
  const s = run(r, marks);
  const json = readJson(file);
  json.check = s.samples;
  json.end = { ticks: s.ticks, phase: s.phase, deaths: s.deaths, hits: s.hits };
  writeFileSync(file.startsWith('/') ? file : `${ROOT}/${file}`, JSON.stringify(json));
  return json.end;
}

export interface Anchor {
  event: string;
  s?: string;
  cause?: string;
  nth?: number;
  after?: number;
  offset?: number;
}

export function resolve(events: RunOut['events'], a: Anchor): number {
  const hits = events.filter((e) => e.type === a.event && (a.s === undefined || e.s === a.s) && (a.cause === undefined || e.cause === a.cause) && e.tick >= (a.after ?? 0));
  const e = hits[a.nth ?? 0];
  if (!e) throw new Error(`no event ${JSON.stringify(a)} in this run (${hits.length} matches)`);
  return e.tick + (a.offset ?? 0);
}

function main(): void {
  const args = process.argv.slice(2);
  const opt = (k: string, d: string): string => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
  const src = args[0];
  let spec: unknown = src;
  if (src.includes('#')) {
    const [file, shot] = src.split('#');
    const list = readJson(file);
    spec = list.shots[shot].replay;
  }
  const r = build(spec) as Replay;
  const every = Number(opt('--every', '0'));
  const want = every ? Array.from({ length: Math.floor(r.ticks.length / every) }, (_, i) => (i + 1) * every) : [];
  const o = run(r, want);
  if (args.includes('--stamp')) console.log(`stamped ${src}: ${JSON.stringify(stamp(src))}`);
  console.log(`level ${r.level} seed ${r.seed} view ${r.view.w},${r.view.top},${r.view.portrait ? 1 : 0} cp ${r.cp}: ${r.ticks.length} ticks (${(r.ticks.length / 60).toFixed(1)} s), phase ${o.phase}, deaths ${o.deaths}, hits ${o.hits}`);
  if (every) for (const [t, p] of Object.entries(o.samples)) console.log(`  tick ${t}: ${p[0].toFixed(4)}, ${p[1].toFixed(4)}`);
  if (args.includes('--events')) {
    const from = Number(opt('--from', '0'));
    const to = Number(opt('--to', '1e9'));
    const all = args.includes('--all');
    let kills = 0;
    let shots = 0;
    let booms = 0;
    let lastSec = -1;
    const flush = (sec: number): void => {
      if (lastSec >= 0 && (kills || booms)) console.log(`        ${(lastSec).toString().padStart(4)} s: kills ${kills} explosions ${booms} shots ${shots}`);
      kills = shots = booms = 0;
      lastSec = sec;
    };
    for (const e of o.events) {
      if (e.tick < from || e.tick > to) continue;
      const sec = Math.floor(e.tick / 60);
      if (sec !== lastSec) flush(sec);
      if (e.type === 'kill') kills++;
      if (e.type === 'shot') shots++;
      if (e.type === 'explode') booms++;
      if (!all && !LOUD.has(e.type) && !(e.type === 'explode' && e.b > 0)) continue;
      console.log(`  tick ${String(e.tick).padStart(6)}  ${(e.tick / 60).toFixed(2).padStart(7)} s  hero ${e.hx.toFixed(1).padStart(6)},${e.hy.toFixed(1).padStart(5)}  ${e.type} ${e.s}${e.cause ? ' ' + e.cause : ''} a=${+e.a.toFixed(2)} b=${+e.b.toFixed(2)} at ${e.x.toFixed(1)},${e.y.toFixed(1)}`);
    }
    flush(-1);
  }
  if (args.includes('--json')) console.log(JSON.stringify(o.samples));
}

if ((process.argv[1] ?? '').replace(/\\/g, '/').endsWith('tools/film/replay.ts')) main();
