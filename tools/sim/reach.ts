import { DT, GEO, HERO, HOP } from '../../src/data/defs';
import { Geometry } from '../../src/sim/geom';
import { KIT } from '../../src/sim/kitAtlas';
import type { GeoDef, LevelDef } from '../../src/sim/types';
import { flightIn, Predictor, type FlightIn } from './predict';

export function staticLevel(level: LevelDef): LevelDef {
  const geo: GeoDef[] = level.geo.slice();
  const add = (id: string, kind: 'solid' | 'oneway', x0: number, x1: number, y: number, h?: number): void => {
    geo.push({ id: `~${id}`, kind, x0, x1, y, h, art: '~', support: kind === 'oneway' ? 'self' : undefined });
  };
  const W = GEO.waterY;
  for (const z of level.hazards) {
    const y = z.y ?? 0;
    switch (z.kind) {
      case 'spikes':
        add(`spikes${z.x}`, 'solid', z.x - KIT.spikes[0] / 2 + 0.1, z.x + KIT.spikes[0] / 2 - 0.1, y + KIT.spikes[1], KIT.spikes[1]);
        break;
      case 'sandbags':
        add(`sandbags${z.x}`, 'solid', z.x - KIT.sandbags[0] / 2 + 0.05, z.x + KIT.sandbags[0] / 2 - 0.05, y + KIT.sandbags[1], KIT.sandbags[1]);
        break;
      case 'boulder':
        add(`boulder${z.x}`, 'solid', z.x - KIT.boulderR * 0.6, z.x + KIT.boulderR * 0.6, y + KIT.boulderR * 2 - 0.05, KIT.boulderR * 2 - 0.05);
        break;
      case 'boom':
        add(`boom${z.x}`, 'oneway', z.x, z.x + (z.w ?? 3), W + KIT.boom.top);
        break;
      case 'gate':
        add(`gate${z.x}`, 'solid', z.x + KIT.gate.deck[0], z.x + KIT.gate.deck[1], W + KIT.gate.deck[2], KIT.gate.deck[2] + KIT.gate.below);
        break;
      case 'drift_log':
        add(`logs${z.x}`, 'oneway', z.x, z.x + (z.w ?? 30), W + KIT.driftTop);
        break;
    }
  }
  for (const v of level.vehicles ?? []) {
    if (!v.moor || v.kind !== 'boat' || v.x === undefined) continue;
    for (const d of KIT.boat.decks) add(`boat${v.x}`, 'oneway', v.x + d[0], v.x + d[1], W + d[2]);
  }
  return { ...level, geo };
}

export interface Stretch {
  id: number;
  y: number;
  x0: number;
  x1: number;
  geos: number[];
  moving: number;
}

export interface ReachResult {
  stretches: Stretch[];
  touched: Map<number, 'jump' | 'hop'>;
  goalWithoutHops: boolean;
  softlocks: Stretch[];
  sims: number;
  ms: number;
}

const HW = HERO.w / 2;

function buildStretches(level: LevelDef, geo: Geometry): Stretch[] {
  interface Seg {
    y: number;
    x0: number;
    x1: number;
    geo: number;
  }
  const segs: Seg[] = [];
  for (const g of level.ground) segs.push({ y: 0, x0: g.x0 - 0.15, x1: g.x1 + 0.15, geo: -1 });
  level.geo.forEach((d, i) => {
    if (d.kind === 'solid') segs.push({ y: d.y, x0: d.x0 - HW * 0.8, x1: d.x1 + HW * 0.8, geo: i });
    else if (d.kind === 'oneway' || d.kind === 'crumble') segs.push({ y: d.y, x0: d.x0 - 0.15, x1: d.x1 + 0.15, geo: i });
  });
  const cut: Seg[] = [];
  for (const s of segs) {
    let parts: [number, number][] = [[s.x0, s.x1]];
    for (let i = 0; i < level.geo.length; i++) {
      if (i === s.geo) continue;
      const d = level.geo[i];
      if (d.kind !== 'solid') continue;
      const y0 = geo.surfs[i].y0;
      if (!(y0 < s.y + HERO.h - 0.05 && d.y > s.y + 0.06)) continue;
      const a = d.x0 - HW;
      const b = d.x1 + HW;
      const next: [number, number][] = [];
      for (const [p, q] of parts) {
        if (b <= p || a >= q) next.push([p, q]);
        else {
          if (a > p) next.push([p, a]);
          if (b < q) next.push([b, q]);
        }
      }
      parts = next;
    }
    for (const [p, q] of parts) if (q - p > 0.05) cut.push({ y: s.y, x0: p, x1: q, geo: s.geo });
  }
  const tier = (y: number): number => Math.round(y / 0.05);
  cut.sort((a, b) => tier(a.y) - tier(b.y) || a.x0 - b.x0);
  const out: Stretch[] = [];
  for (const s of cut) {
    const last = out.length ? out[out.length - 1] : null;
    if (last && tier(last.y) === tier(s.y) && s.x0 <= last.x1 + 0.05) {
      last.x1 = Math.max(last.x1, s.x1);
      if (!last.geos.includes(s.geo)) last.geos.push(s.geo);
    } else out.push({ id: out.length, y: s.y, x0: s.x0, x1: s.x1, geos: [s.geo], moving: -1 });
  }
  level.geo.forEach((d, i) => {
    if (d.kind === 'moving') out.push({ id: out.length, y: d.y, x0: d.x0, x1: d.x1, geos: [i], moving: i });
  });
  return out;
}

interface PlanDef {
  mx: number;
  mx2: number;
  switchAt: number;
  jump: boolean;
  hold: number;
  drop: boolean;
  walk: boolean;
}

function plans(): PlanDef[] {
  const p: PlanDef[] = [];
  for (const mx of [-1, 0, 1]) for (const hold of [1, 6, 11, 999]) p.push({ mx, mx2: mx, switchAt: 1e9, jump: true, hold, drop: false, walk: false });
  for (const mx of [-1, 1]) for (const hold of [6, 999]) for (const sw of [8, 16, 26]) p.push({ mx, mx2: 0, switchAt: sw, jump: true, hold, drop: false, walk: false });
  for (const mx of [-1, 1]) p.push({ mx, mx2: mx, switchAt: 1e9, jump: false, hold: 0, drop: false, walk: true });
  for (const mx of [-1, 0, 1]) p.push({ mx, mx2: mx, switchAt: 1e9, jump: true, hold: 0, drop: true, walk: false });
  return p;
}

export interface Graph {
  stretches: Stretch[];
  edges: Map<number, Map<number, number[]>>;
  find(x: number, y: number, geo: number): number;
  touched: Map<number, 'jump' | 'hop'>;
  sims: number;
}

export function buildGraph(source: LevelDef, withHops: boolean): Graph {
  const level = staticLevel(source);
  const base = new Geometry(level);
  const pred = new Predictor(level);
  const st = buildStretches(level, base);
  const PLANS = plans();
  const perch: { x: number; top: number }[] = [];
  for (const tr of level.triggers) for (const s of tr.spawns) if (s.perch && s.k === 'para' && s.x !== undefined) perch.push({ x: s.x, top: s.y ?? 3 });
  const periods = new Map<number, number>();
  level.geo.forEach((d, i) => {
    if (d.kind !== 'moving' || !d.to) return;
    const dist = Math.hypot(d.to.x - d.x0, d.to.y - d.y);
    const travel = dist / Math.max(0.1, d.speed ?? 1.6);
    periods.set(i, 2 * (travel + (d.pause ?? 0.8)));
  });
  const movingNear = (x: number): number => {
    let best = 0;
    level.geo.forEach((d, i) => {
      if (d.kind !== 'moving' || !d.to) return;
      const lo = Math.min(d.x0, d.to.x) - 10;
      const hi = Math.max(d.x1, d.to.x + (d.x1 - d.x0)) + 10;
      if (x >= lo && x <= hi) best = Math.max(best, periods.get(i) ?? 0);
    });
    return best;
  };
  const findStretch = (x: number, y: number, surfGeo: number): number => {
    if (surfGeo >= 0 && level.geo[surfGeo].kind === 'moving') return st.find((s) => s.moving === surfGeo)?.id ?? -1;
    let best = -1;
    let bd = 1e9;
    for (const s of st) {
      if (s.moving >= 0 || Math.abs(s.y - y) > 0.06) continue;
      const d = x < s.x0 ? s.x0 - x : x > s.x1 ? x - s.x1 : 0;
      if (d < bd) {
        bd = d;
        best = s.id;
      }
    }
    return bd < 0.4 ? best : -1;
  };

  const touched = new Map<number, 'jump' | 'hop'>();
  const seen = new Set<number>();
  const edges = new Map<number, Map<number, number[]>>();
  let sims = 0;
  const startId = findStretch(level.start, base.staticSupportY(level.start, 13), -1);
  const queue = [startId];
  seen.add(startId);
  pred.pads.length = 0;
  if (withHops) for (const p of perch) pred.pads.push({ x: p.x, top: p.top, hw: HOP.canopyHalfW, id: 0, used: false });
  const p: FlightIn = flightIn();
  const visit = (from: number, landingGeo: number, x: number, y: number, viaPad: boolean, bounced: number[], tx: number) => {
    for (const g of bounced) if (g >= 0 && !touched.has(g)) touched.set(g, viaPad ? 'hop' : 'jump');
    const to = findStretch(x, y, landingGeo);
    if (to < 0) return;
    for (const g of st[to].geos) if (g >= 0 && !touched.has(g)) touched.set(g, viaPad ? 'hop' : 'jump');
    if (to === from) return;
    let e = edges.get(from);
    if (!e) edges.set(from, (e = new Map()));
    let xs = e.get(to);
    if (!xs) e.set(to, (xs = []));
    const r = Math.round(tx * 20) / 20;
    if (!xs.includes(r)) xs.push(r);
    if (!seen.has(to)) {
      seen.add(to);
      queue.push(to);
    }
  };
  while (queue.length) {
    const id = queue.shift()!;
    const s = st[id];
    if (s.moving >= 0) {
      const per = periods.get(s.moving) ?? 4;
      const w = s.x1 - s.x0;
      const pos = { x: 0, y: 0 };
      for (let k = 0; k < 16; k++) {
        const tc = (k / 16) * per;
        base.clock = tc - DT;
        base.update(DT);
        base.movingAt(s.moving, tc, pos);
        for (let u = 0.1; u <= w - 0.1 + 1e-6; u += 0.35) {
          for (const pl of PLANS) {
            if (pl.drop) continue;
            if (pl.walk && !(pl.mx < 0 ? u < 0.2 : u > w - 0.2)) continue;
            setPlan(p, pl, pos.x + u, pos.y, s.moving, Math.min(u, w - u));
            const o = pred.run(p, base);
            sims++;
            if (o.landed) visit(id, o.geo, o.x, o.y, o.pad !== -2, o.touched, u);
          }
        }
      }
      continue;
    }
    const per = movingNear((s.x0 + s.x1) / 2) || 0;
    const phases = per > 0 ? 12 : 1;
    const surfOf = (x: number): number => {
      for (const g of s.geos) {
        if (g < 0) continue;
        const d = level.geo[g];
        if (x >= d.x0 - 0.15 && x <= d.x1 + 0.15) return g;
      }
      return -1;
    };
    for (let k = 0; k < phases; k++) {
      const tc = (k / phases) * per;
      base.clock = tc - DT;
      base.update(DT);
      const xs: number[] = [];
      for (let x = s.x0 + 0.05; x < s.x1 - 0.05; x += 0.35) xs.push(x);
      xs.push(s.x1 - 0.05);
      for (const x of xs) {
        const on = surfOf(x);
        for (const pl of PLANS) {
          if (pl.drop && (on < 0 || level.geo[on].kind === 'solid')) continue;
          if (pl.walk && !(pl.mx < 0 ? x < s.x0 + 0.1 : x > s.x1 - 0.1)) continue;
          setPlan(p, pl, x, s.y, on, pl.mx < 0 ? x - s.x0 : s.x1 - x);
          const o = pred.run(p, base);
          sims++;
          if (o.landed) visit(id, o.geo, o.x, o.y, o.pad !== -2, o.touched, x);
        }
      }
    }
  }
  return { stretches: st, edges, find: (x: number, y: number, geo: number) => findStretch(x, y, geo), touched, sims };

  function setPlan(p: FlightIn, pl: PlanDef, x: number, y: number, on: number, runUp: number): void {
    p.x = x;
    p.y = y;
    p.vx = pl.mx !== 0 && runUp > 0.3 ? pl.mx * HERO.run : 0;
    p.vy = 0;
    p.grounded = true;
    p.on = on;
    p.coyote = HERO.coyote;
    p.cut = false;
    p.airBoot = true;
    p.mx = pl.mx;
    p.mx2 = pl.mx2;
    p.switchAt = pl.switchAt;
    p.jump = pl.jump;
    p.jumpAt = 0;
    p.hold = pl.hold;
    p.drop = pl.drop;
    p.dive = false;
    p.jumpAgo = 99;
    p.maxTicks = pl.walk ? 150 : 200;
  }
}

export function reachability(level: LevelDef, goalX: number): ReachResult {
  const t0 = Date.now();
  const plainG = buildGraph(level, false);
  const hopsG = buildGraph(level, true);
  const deadEnds = (g: Graph): Stretch[] => {
    const goal = g.find(goalX, 0, -1);
    const can = new Set<number>([goal]);
    let changed = true;
    while (changed) {
      changed = false;
      for (const [a, outs] of g.edges) {
        if (can.has(a)) continue;
        for (const b of outs.keys()) {
          if (can.has(b)) {
            can.add(a);
            changed = true;
            break;
          }
        }
      }
    }
    const seen = new Set<number>([g.find(level.start, 0, -1)]);
    for (const [a, outs] of g.edges) {
      seen.add(a);
      for (const b of outs.keys()) seen.add(b);
    }
    return [...seen].filter((i) => !can.has(i)).map((i) => g.stretches[i]);
  };
  const reached = (g: Graph): boolean => {
    const goal = g.find(goalX, 0, -1);
    for (const outs of g.edges.values()) if (outs.has(goal)) return true;
    return false;
  };
  const touched = new Map(plainG.touched);
  for (const [k, how] of hopsG.touched) if (!touched.has(k)) touched.set(k, how === 'jump' ? 'hop' : how);
  const soft = deadEnds(plainG);
  for (const s of deadEnds(hopsG)) if (!soft.some((o) => o.id === s.id)) soft.push(s);
  return {
    stretches: plainG.stretches,
    touched,
    goalWithoutHops: reached(plainG),
    softlocks: soft,
    sims: plainG.sims + hopsG.sims,
    ms: Date.now() - t0,
  };
}

function main(): void {
  void import('../../src/data/level1').then(({ LEVEL1 }) => {
    const r = reachability(LEVEL1, (LEVEL1.arenas.find((a) => a.boss)?.x0 ?? 258) + 4);
    for (let i = 0; i < LEVEL1.geo.length; i++) {
      const d = LEVEL1.geo[i];
      console.log(`${d.id.padEnd(12)} ${d.kind.padEnd(8)} ${r.touched.get(i) ?? 'UNREACHED'}`);
    }
    console.log(`goal without hops: ${r.goalWithoutHops}; soft-locks: ${r.softlocks.map((s) => `y${s.y} ${s.x0.toFixed(1)}-${s.x1.toFixed(1)}`).join(', ') || 'none'}; ${r.sims} flights in ${r.ms} ms`);
  });
}

if (typeof process !== 'undefined' && (process.argv?.[1] ?? '').replace(/\\/g, '/').endsWith('tools/sim/reach.ts')) main();
