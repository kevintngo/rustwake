import { CAMERA, DT } from '../../src/data/defs';
import type { World } from '../../src/sim/world';
import { FRAMINGS, VARIANTS, WIDE_SEEDS, play } from './bot';

interface Runs {
  len: number[];
  dir: number;
  anchor: number;
  start: number;
}

interface Tally {
  secs: number;
  v: number[];
  a: number[];
  share: number[];
  vy: number[];
  hRev: Runs;
  vRev: Runs;
  leftTravel: number;
  vTravel: number;
  turns: number;
  snaps: number;
  ok: number;
  runs: number;
  events: Map<string, number>;
}

const SHAKY = ['explode', 'hurt', 'hop', 'punt', 'return', 'dive', 'dive_land', 'boss_shove', 'boss_stop', 'boss_cannon', 'boss_phase', 'boss_death', 'land', 'chain', 'roll', 'boot'];

function runs(): Runs {
  return { len: [], dir: 0, anchor: NaN, start: NaN };
}

function track(r: Runs, x: number, eps: number): void {
  if (Number.isNaN(r.anchor)) {
    r.anchor = r.start = x;
    return;
  }
  if (r.dir === 0) {
    if (Math.abs(x - r.start) > eps) {
      r.dir = Math.sign(x - r.start);
      r.anchor = x;
    }
    return;
  }
  if ((x - r.anchor) * r.dir > 0) {
    r.anchor = x;
    return;
  }
  if (Math.abs(x - r.anchor) > eps) {
    r.len.push(r.dir * (r.anchor - r.start));
    r.start = r.anchor;
    r.anchor = x;
    r.dir = -r.dir;
  }
}

function pct(a: number[], p: number): number {
  if (!a.length) return 0;
  const s = [...a].sort((x, y) => x - y);
  return s[Math.min(s.length - 1, Math.floor(p * (s.length - 1)))];
}

function mean(a: number[]): number {
  return a.length ? a.reduce((s, x) => s + x, 0) / a.length : 0;
}

function measure(framing: string, seeds: number[], calm: boolean): Tally {
  const custom = framing.split(',').map(Number);
  const f = custom.length === 2 && custom.every((n) => n > 0) ? { name: framing, w: custom[0], top: custom[1], portrait: false } : (FRAMINGS.find((x) => x.name === framing) ?? FRAMINGS[2]);
  const t: Tally = { secs: 0, v: [], a: [], share: [], vy: [], hRev: runs(), vRev: runs(), leftTravel: 0, vTravel: 0, turns: 0, snaps: 0, ok: 0, runs: 0, events: new Map() };
  for (const seed of seeds) {
    const v = VARIANTS[Math.max(0, WIDE_SEEDS.indexOf(seed)) % VARIANTS.length];
    let x0 = NaN;
    let y0 = NaN;
    let v0 = NaN;
    let face = 0;
    t.hRev.dir = 0;
    t.hRev.anchor = NaN;
    t.vRev.dir = 0;
    t.vRev.anchor = NaN;
    const r = play(f, seed, { variant: v, bulletsOnly: false }, 0, (w: World) => {
      w.calm = calm;
      const c = w.cam;
      for (let i = 0; i < w.events.n; i++) {
        const e = w.events.items[i];
        if (SHAKY.includes(e.type)) t.events.set(e.type, (t.events.get(e.type) ?? 0) + 1);
      }
      if (face !== 0 && w.hero.face !== face) t.turns++;
      face = w.hero.face;
      if (!Number.isNaN(x0)) {
        const dx = c.x - x0;
        const dy = c.y - y0;
        if (Math.abs(dx) > 0.5 || Math.abs(dy) > 0.5) {
          t.snaps++;
          v0 = NaN;
          t.hRev.dir = 0;
          t.hRev.anchor = NaN;
          t.vRev.dir = 0;
          t.vRev.anchor = NaN;
        } else {
          const vel = dx / DT;
          t.v.push(Math.abs(vel));
          t.share.push(Math.abs(vel) / c.w);
          t.vy.push(Math.abs(dy / DT));
          if (!Number.isNaN(v0)) t.a.push(Math.abs((vel - v0) / DT));
          v0 = vel;
          if (dx < 0) t.leftTravel -= dx;
          t.vTravel += Math.abs(dy);
        }
      }
      track(t.hRev, c.x, 0.05);
      track(t.vRev, c.y, 0.05);
      x0 = c.x;
      y0 = c.y;
      t.secs += DT;
      return '';
    });
    t.runs++;
    if (r.ok) t.ok++;
  }
  return t;
}

function report(name: string, t: Tally): Record<string, number | string> {
  const min = t.secs / 60;
  const left = t.hRev.len.filter((_, i) => i % 2 === 1);
  const hr = t.hRev.len.length;
  const smallV = t.vRev.len.filter((l) => l < 1.5).length;
  const row: Record<string, number | string> = {
    framing: name,
    runs: `${t.ok}/${t.runs}`,
    minutes: +min.toFixed(1),
    'speed mean u/s': +mean(t.v).toFixed(2),
    'speed p95 u/s': +pct(t.v, 0.95).toFixed(2),
    'speed max u/s': +pct(t.v, 1).toFixed(2),
    'accel mean u/s2': +mean(t.a).toFixed(1),
    'accel p95 u/s2': +pct(t.a, 0.95).toFixed(1),
    'accel p99 u/s2': +pct(t.a, 0.99).toFixed(1),
    'accel max u/s2': +pct(t.a, 1).toFixed(1),
    'view/s mean': +mean(t.share).toFixed(3),
    'view/s p95': +pct(t.share, 0.95).toFixed(3),
    'view/s max': +pct(t.share, 1).toFixed(3),
    'reversals /min': +(hr / min).toFixed(1),
    'back run p50 u': +pct(left, 0.5).toFixed(2),
    'back run p95 u': +pct(left, 0.95).toFixed(2),
    'back run max u': +pct(left, 1).toFixed(2),
    'back travel u/min': +(t.leftTravel / min).toFixed(1),
    'turns /min': +(t.turns / min).toFixed(1),
    'vert travel u/min': +(t.vTravel / min).toFixed(1),
    'vert moves /min': +(t.vRev.len.length / min).toFixed(1),
    'vert bobs<1.5u /min': +(smallV / min).toFixed(1),
    'vert speed p95 u/s': +pct(t.vy, 0.95).toFixed(2),
    'vert speed max u/s': +pct(t.vy, 1).toFixed(2),
    snaps: t.snaps,
  };
  const ev = [...t.events].sort((a, b) => b[1] - a[1]).map(([k, n]) => `${k} ${(n / min).toFixed(1)}`);
  row['shake/kick events /min'] = ev.join(', ');
  return row;
}

function main(): void {
  const args = process.argv.slice(2);
  const set = args.indexOf('--set');
  if (set >= 0) {
    for (const kv of args[set + 1].split(',')) {
      const [k, v] = kv.split('=');
      (CAMERA as unknown as Record<string, number>)[k] = Number(v);
    }
  }
  const which = args.filter((a, i) => !a.startsWith('--') && !/^\d+(,\d+)*$/.test(a) && args[i - 1] !== '--set');
  const seeds = (args.find((a) => /^\d+(,\d+)*$/.test(a)) ?? '7,1234,4242').split(',').map(Number);
  const calm = args.includes('--calm');
  const names = which.length ? which : ['desktop'];
  const out: Record<string, number | string>[] = [];
  for (const n of names) out.push(report(n, measure(n, seeds, calm)));
  if (args.includes('--json')) {
    console.log(JSON.stringify(out));
    return;
  }
  const keys = Object.keys(out[0]);
  const wk = Math.max(...keys.map((k) => k.length));
  for (const k of keys) console.log(k.padEnd(wk), ...out.map((o) => String(o[k]).padStart(10)));
}

main();
