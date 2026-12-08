import propsAtlas from '../../src/data/atlas/props.json';
import { BAZOOKA, FLAMER, GEO, HEAVY, JETPACK, SNIPER } from '../../src/data/defs';
import { drawnExtents } from '../../src/sim/actorAtlas';
import { LEVELS } from '../../src/data/levels';
import { Geometry } from '../../src/sim/geom';
import { KIT } from '../../src/sim/kitAtlas';
import type { HazardDef, LevelDef, SpawnDef } from '../../src/sim/types';
import { World } from '../../src/sim/world';
import { emptyInput } from '../../src/sim/types';
import { gunnerOut, mountAt } from '../../src/sim/vehicles';
import { FRAMINGS, VARIANTS, play } from './bot';
import { reachability } from './reach';
import { withRides } from './l3/bridge';
import { Staging } from './staging';
import { wideReport, wideRuns } from './wide';

interface ArtInfo {
  hang?: number;
  under?: number;
  vtile?: number;
  vslice?: [number, number];
  ppm?: number;
  support?: string;
}
const ART = (propsAtlas as unknown as { anims: Record<string, ArtInfo> }).anims;

const errors: string[] = [];
const notes: string[] = [];
const feet: string[] = [];
const fail = (s: string): void => {
  errors.push(s);
};

function below(level: LevelDef, phys: Geometry, x: number, y: number, skip = -1): number {
  let best = phys.groundAt(x, 0) ? 0 : phys.waterAt(x) ? GEO.waterY : -1e9;
  level.geo.forEach((d, i) => {
    if (i === skip || x < d.x0 || x > d.x1) return;
    if (d.y < y - 0.05 && d.y > best) best = d.y;
  });
  return best;
}

const fmt = (n: number): string => n.toFixed(2);

function staticChecks(level: LevelDef): void {
  const phys = new Geometry(level);
  const on = (x: number, y: number): boolean => Math.abs(phys.supportY(x, y + 0.02) - y) <= 0.02;
  const tag = level.id;

  level.geo.forEach((d, i) => {
    const art = ART[d.art];
    const where = `${tag} geo ${d.id} (${d.kind}, x ${fmt(d.x0)}-${fmt(d.x1)}, y ${fmt(d.y)})`;
    if (d.kind !== 'solid' && !d.support) fail(`${where}: no support declared`);
    if (!art) {
      notes.push(`${where}: art ${d.art} not in props.json (not checked)`);
      return;
    }
    const cx = (d.x0 + d.x1) / 2;
    const hang = art.hang ?? 0;
    const ppm = art.ppm ?? 160;
    const tile = art.vtile ? art.vtile / ppm : 0;
    if (d.kind === 'solid') {
      if (art.vtile || !phys.groundAt(cx, 0)) return;
      const base = below(level, phys, cx, d.y, i);
      if (Math.abs(d.y - hang - base) > 0.05) fail(`${where}: block art (hang ${fmt(hang)}) has its foot at ${fmt(d.y - hang)}, the surface under it is ${fmt(base)}`);
      return;
    }
    if (d.support === 'self') {
      const base = below(level, phys, cx, d.y, i);
      if (base < -1e8) {
        fail(`${where}: support self over nothing`);
        return;
      }
      if (base === GEO.waterY && !phys.groundAt(cx, 0)) {
        const foot = d.y - hang;
        const ok = foot <= GEO.waterY + 0.05;
        feet.push(`${tag} ${d.id.padEnd(12)} ${d.art.padEnd(16)} hang ${fmt(hang)}${''.padEnd(11)}  in the river: feet at ${fmt(foot)}, waterline ${fmt(GEO.waterY)}${ok ? '' : '  <-- OFF'}`);
        if (!ok) fail(`${where}: stands in the river but its legs (hang ${fmt(hang)}) end ${fmt(foot - GEO.waterY)} above the waterline`);
        return;
      }
      const gap = d.y - base;
      const n = tile ? Math.max(0, Math.round((gap - hang) / tile)) : 0;
      const want = hang + n * tile;
      const diff = gap - want;
      feet.push(`${tag} ${d.id.padEnd(12)} ${d.art.padEnd(16)} hang ${fmt(hang)}${tile ? ` + ${n} x ${fmt(tile)}` : ''.padEnd(11)}  gap ${fmt(gap)}  diff ${diff >= 0 ? '+' : ''}${fmt(diff)}${Math.abs(diff) > 0.05 ? '  <-- OFF' : ''}`);
      if (gap < hang - 0.05) fail(`${where}: the gap to the surface below (${fmt(gap)}) is shorter than the art's legs (hang ${fmt(hang)}); it cannot be shortened`);
      else if (Math.abs(diff) > 0.05) fail(`${where}: art feet off the surface below by ${fmt(diff)} (hang ${fmt(hang)}${tile ? ` + ${n} tiles of ${fmt(tile)}` : ''}, gap ${fmt(gap)})`);
      if (art.support && art.support !== 'self') notes.push(`${where}: declared self but the art suggests ${art.support}`);
    } else if (d.support === 'legs') {
      const under = art.under ?? 0;
      for (const px of [d.x0 + 0.25, d.x1 - 0.25]) {
        const base = below(level, phys, px, d.y, i);
        if (base < -1e8) fail(`${where}: a leg at x ${fmt(px)} has nothing under it`);
        else if (d.y - under < base - 0.05) fail(`${where}: the deck's underside (${fmt(d.y - under)}) is below the surface at x ${fmt(px)} (${fmt(base)})`);
      }
      if (art.support === 'self') fail(`${where}: legs declared, but ${d.art} draws its own legs (support self): use a plain deck`);
    } else if (d.support === 'float') {
      const under = art.under ?? hang;
      if (!phys.waterAt(cx)) fail(`${where}: float support but not over water`);
      else if (!(d.y - under < GEO.waterY && d.y > GEO.waterY)) fail(`${where}: floating art (underside ${fmt(d.y - under)}) does not cross the waterline ${GEO.waterY}`);
    }
  });

  interface Box {
    what: string;
    x0: number;
    x1: number;
    y0: number;
    y1: number;
  }
  const solids: Box[] = [];
  level.geo.forEach((d, i) => {
    if (d.kind !== 'solid') return;
    const s = phys.surfs[i];
    solids.push({ what: `geo ${d.id}`, x0: s.x0, x1: s.x1, y0: s.y0, y1: s.y });
  });
  level.props.forEach((p, i) => {
    if (p.k === 'sandbags') solids.push({ what: `prop ${i} sandbags`, x0: p.x - 0.9, x1: p.x + 0.9, y0: p.y ?? 0, y1: (p.y ?? 0) + 1.05 });
  });
  level.hazards.forEach((h, i) => {
    const y = h.y ?? 0;
    const what = `hazard ${i} ${h.kind}`;
    if (h.kind === 'spikes') solids.push({ what, x0: h.x - KIT.spikes[0] / 2 + 0.1, x1: h.x + KIT.spikes[0] / 2 - 0.1, y0: y, y1: y + KIT.spikes[1] });
    if (h.kind === 'sandbags') solids.push({ what, x0: h.x - KIT.sandbags[0] / 2 + 0.05, x1: h.x + KIT.sandbags[0] / 2 - 0.05, y0: y, y1: y + KIT.sandbags[1] });
    if (h.kind === 'gate') solids.push({ what, x0: h.x + KIT.gate.deck[0], x1: h.x + KIT.gate.deck[1], y0: GEO.waterY - KIT.gate.below, y1: GEO.waterY + KIT.gate.deck[2] });
    if (h.kind === 'boulder') solids.push({ what: `${what} (waiting)`, x0: h.x - KIT.boulderR * 0.6, x1: h.x + KIT.boulderR * 0.6, y0: y, y1: y + KIT.boulderR * 2 - 0.05 });
    if (h.kind === 'rockfall') {
      const base = phys.supportY(h.x, (h.y ?? 4) - 0.1);
      solids.push({ what: `${what} (the rubble it leaves)`, x0: h.x - KIT.rubble[0] / 2, x1: h.x + KIT.rubble[0] / 2, y0: base, y1: base + KIT.rubble[1] });
    }
  });
  for (let a = 0; a < solids.length; a++) {
    for (let b = a + 1; b < solids.length; b++) {
      const p = solids[a];
      const q = solids[b];
      if (p.x0 < q.x1 - 0.01 && q.x0 < p.x1 - 0.01 && p.y0 < q.y1 - 0.01 && q.y0 < p.y1 - 0.01) {
        fail(`${tag}: solids overlap: ${p.what} (${fmt(p.x0)}-${fmt(p.x1)} x ${fmt(p.y0)}-${fmt(p.y1)}) and ${q.what} (${fmt(q.x0)}-${fmt(q.x1)} x ${fmt(q.y0)}-${fmt(q.y1)})`);
      }
    }
  }

  const onHazard = (x: number, y: number): boolean =>
    level.hazards.some((h) => {
      if (h.kind === 'boom') return x >= h.x && x <= h.x + (h.w ?? 3) && Math.abs(y - (GEO.waterY + KIT.boom.top)) <= 0.03;
      if (h.kind === 'gate') return x >= h.x + KIT.gate.deck[0] && x <= h.x + KIT.gate.deck[1] && Math.abs(y - (GEO.waterY + KIT.gate.deck[2])) <= 0.02;
      return false;
    });
  const spawnCheck = (s: SpawnDef, where: string): void => {
    if (s.side === 'L' || s.side === 'R' || s.side === 'T' || s.perch) return;
    if (s.k === 'para' || s.k === 'jetpack') return;
    if (s.x === undefined) return;
    const y = s.y ?? 0;
    if (onHazard(s.x, y)) return;
    if (!on(s.x, y)) fail(`${tag} ${where} ${s.k} at (${fmt(s.x)}, ${fmt(y)}): not on a surface (support under it ${fmt(phys.supportY(s.x, y + 0.02))})`);
  };
  level.triggers.forEach((t, i) => t.spawns.forEach((s) => spawnCheck(s, `trigger ${i} (at ${t.at})`)));
  level.arenas.forEach((a, i) => a.waves.forEach((wv, j) => wv.forEach((s) => spawnCheck(s, `arena ${i} wave ${j}`))));
  level.props.forEach((p, i) => {
    const y = p.y ?? 0;
    const hw = p.k === 'sandbags' ? 0.9 : 0.35;
    for (const x of [p.x - hw * 0.7, p.x, p.x + hw * 0.7]) {
      if (!on(x, y)) {
        fail(`${tag} prop ${i} ${p.k} at (${fmt(p.x)}, ${fmt(y)}): not on a surface at x ${fmt(x)} (support ${fmt(phys.supportY(x, y + 0.02))})`);
        break;
      }
    }
  });
  level.captives.forEach((c, i) => {
    const y = c.y ?? 0;
    if (!on(c.x, y)) fail(`${tag} captive ${i} at (${fmt(c.x)}, ${fmt(y)}): not on a surface`);
  });
  let trail = 0;
  let resting = 0;
  const caches: [number, number][] = [];
  for (const m of level.medals ?? []) {
    if (on(m[0], m[1]) || on(m[0], m[1] - 0.25)) {
      resting++;
      const c = caches.find((q) => Math.abs(q[0] - m[0]) < 1.5 && Math.abs(q[1] - m[1]) < 0.1);
      if (c) c[0] = m[0];
      else caches.push([m[0], m[1]]);
    } else trail++;
  }
  notes.push(`${tag}: medals: ${resting} resting on surfaces in ${caches.length} caches (${caches.map((c) => `x ${fmt(c[0])} y ${fmt(c[1] - 0.25)}`).join('; ')}), ${trail} in the air as M trails (exempt: they are the arcs to jump for)`);
  if (caches.length < 3) fail(`${tag}: ${caches.length} medal caches; V3.1 asks for three`);
  const hazardCheck = (h: HazardDef, i: number): void => {
    const where = `${tag} hazard ${i} ${h.kind} at x ${fmt(h.x)}`;
    const y = h.y ?? 0;
    switch (h.kind) {
      case 'barrage':
        break;
      case 'spikes':
      case 'mine':
      case 'sandbags':
      case 'boulder':
        if (!on(h.x, y)) fail(`${where}, y ${fmt(y)}: not on a surface (support ${fmt(phys.supportY(h.x, y + 0.02))})`);
        break;
      case 'wire': {
        const w = h.w ?? 2;
        for (const x of [h.x + 0.1, h.x + w / 2, h.x + w - 0.1]) if (!on(x, y)) fail(`${where}: the coil is not on a surface at x ${fmt(x)}`);
        break;
      }
      case 'drift_log':
      case 'float_mine':
      case 'boom':
      case 'gate':
        if (!phys.waterAt(h.x)) fail(`${where}: floats but is not over water`);
        break;
      case 'log_swing': {
        const top = (h.y ?? 6) - (h.len ?? 4.8) - KIT.log.ringY + KIT.log.top;
        const base = phys.supportY(h.x, top - 0.1);
        if (top - base > 2.6) fail(`${where}: the hanging log's top (${fmt(top)}) is out of jump reach from ${fmt(base)}`);
        if (top - base < 0.9) fail(`${where}: the hanging log (top ${fmt(top)}) would rest on the ground at ${fmt(base)}`);
        break;
      }
      case 'rockfall': {
        const base = phys.supportY(h.x, (h.y ?? 4) - 0.1);
        if (!on(h.x, base)) fail(`${where}: nothing under the masonry for the rubble to land on`);
        break;
      }
    }
  };
  level.hazards.forEach(hazardCheck);
  for (const r of level.rides) if (r.kind === 'boat' && !phys.waterAt(r.x0)) fail(`${tag} ride ${r.kind} at x ${fmt(r.x0)}: not on water`);
  for (const v of level.vehicles ?? []) {
    if (v.moor && v.kind === 'boat' && v.x !== undefined) {
      const half = KIT.boat.size[0] / 2;
      if (!phys.waterAt(v.x - half) || !phys.waterAt(v.x + half)) fail(`${tag} moored ${v.kind} at x ${fmt(v.x)}: the hull (${fmt(v.x - half)}-${fmt(v.x + half)}) is not all on water`);
      level.geo.forEach((d) => {
        if (d.kind === 'solid' && d.x1 > v.x! - half && d.x0 < v.x! + half) fail(`${tag} moored ${v.kind} at x ${fmt(v.x!)}: overlaps ${d.id}`);
      });
    }
  }

  const goalX = level.arenas.find((a) => a.boss)?.x0 ?? level.length - 10;
  const reach = reachability(withRides(level), goalX + 4);
  if (!reach.goalWithoutHops) fail(`${tag}: the end (x ${goalX + 4}) cannot be reached from the start without an enemy's help`);
  for (const s of reach.softlocks) fail(`${tag}: dead end: y ${s.y} x ${fmt(s.x0)}-${fmt(s.x1)}`);
  const unreached = level.geo.filter((d, i) => d.kind !== 'solid' && !reach.touched.has(i)).map((d) => d.id);
  if (unreached.length) notes.push(`${tag}: pieces the jump-arc search does not reach on foot (the bot must touch them, or they are overhead perches she shoots up at, like b_bridge): ${unreached.join(', ')}`);
  notes.push(`${tag}: jump-arc search ${reach.sims} flights in ${reach.ms} ms, ${level.geo.filter((d, i) => d.kind !== 'solid' && reach.touched.has(i)).length} pieces proven`);
}

interface Rider {
  surf: number;
  dx: number;
  dy: number;
}

function dynamicChecks(level: LevelDef): void {
  if (level !== LEVELS[0] || process.env.AUDIT_STATIC) return;
  const runs = [FRAMINGS[0], FRAMINGS[1], FRAMINGS[2]];
  for (const f of runs) {
    const riders = new Map<object, Rider>();
    const trail = new Set<object>();
    let first = true;
    let bad = '';
    const st = new Staging(`${level.id} bot ${f.name}`, !f.portrait);
    const r = play(f, 7, { variant: VARIANTS[0], bulletsOnly: false }, 0, (w: World) => {
      st.tick(w);
      if (first) {
        first = false;
        for (const p of w.pickups) if (p.active && p.kind === 'medal') trail.add(p);
      }
      const P = w.phys;
      const check = (b: { x: number; y: number; w: number; h: number; grounded: boolean; on: number; vx: number }, what: string, isHero: boolean): string => {
        if (!b.grounded) {
          riders.delete(b);
          return '';
        }
        const at = `${what} at (${fmt(b.x)}, ${fmt(b.y)})`;
        if (b.on >= 0) {
          const s = P.surfs[b.on];
          if (!s) return `${at} stands on surface ${b.on}, which does not exist`;
          if (!s.on) return '';
          if (Math.abs(b.y - s.y) > 0.01) return `${at} is ${fmt(b.y - s.y)} off the surface it stands on (y ${fmt(s.y)})`;
          const reach = s.kind === 'solid' ? b.w * 0.5 : GEO.ledge + 0.02;
          if (b.x < s.x0 - reach - 0.02 || b.x > s.x1 + reach + 0.02) return `${at} stands on surface ${b.on} (${fmt(s.x0)}-${fmt(s.x1)}) but is not over it`;
          if (s.dx !== 0 || s.dy !== 0) {
            const prev = riders.get(b);
            const dx = b.x - s.x0;
            const dy = b.y - s.y;
            if (prev && prev.surf === b.on && b.vx === 0 && Math.abs(dx - prev.dx) > 0.01) return `${at}: rider slipped ${fmt(dx - prev.dx)} on moving piece ${b.on}`;
            if (Math.abs(dy) > 0.01) return `${at}: rider ${fmt(dy)} off moving piece ${b.on}`;
            riders.set(b, { surf: b.on, dx, dy });
          } else riders.delete(b);
        } else {
          riders.delete(b);
          if (Math.abs(b.y) > 0.01) {
            return `${at} is grounded on nothing at y ${fmt(b.y)}`;
          }
          if (!P.groundAt(b.x, GEO.ledge + b.w * 0.5 + 0.05)) return `${at} stands on the ground over a pit`;
        }
        for (const s of P.surfs) {
          if (s.kind !== 'solid' || !s.on || (s.heroOnly && !isHero)) continue;
          if (b.x + b.w * 0.3 > s.x0 && b.x - b.w * 0.3 < s.x1 && b.y < s.y - 0.05 && b.y + Math.min(b.h, 0.6) > s.y0 + 0.05) return `${at} rests inside a solid (${fmt(s.x0)}-${fmt(s.x1)} x ${fmt(s.y0)}-${fmt(s.y)})`;
        }
        return '';
      };
      const h = w.hero;
      let e = h.active && !h.down ? check(h, 'hero', true) : '';
      if (!e && h.y < -0.02 && P.groundAt(h.x, 0) && h.y > GEO.waterY) e = `hero at (${fmt(h.x)}, ${fmt(h.y)}) is below the ground`;
      for (const q of w.enemies) {
        if (e) break;
        if (!q.active || q.ek === 'nest') continue;
        if (q.ek === 'jetpack' && (q.state === 'air' || q.state === 'fall')) continue;
        e = check(q, `${q.ek} #${q.id} (${q.state})`, false);
        if (!e && q.y < -0.05 && P.groundAt(q.x, 0) && q.y > GEO.waterY && q.state !== 'tumble') e = `${q.ek} #${q.id} at (${fmt(q.x)}, ${fmt(q.y)}) is below the ground`;
      }
      for (const c of w.captives) if (!e && c.active) e = check(c, `captive #${c.id} (${c.state})`, false);
      for (const p of w.props) if (!e && p.active && !p.dead && !p.flying && p.kind !== 'sandbags') e = check(p, `prop ${p.kind} ${p.idx}`, false);
      for (const p of w.pickups) {
        if (e || !p.active) continue;
        if (trail.has(p) && p.age > 0.5 && p.vx === 0 && p.vy === 0) continue;
        trail.delete(p);
        e = check(p, `pickup ${p.kind}`, false);
      }
      if (e && !bad) bad = e;
      return e ? `AUDIT ${e}` : '';
    });
    const tagged = `${level.id} bot ${f.name}`;
    if (bad) fail(`${tagged}: ${bad} (tick ${r.ticks}, ${r.time.toFixed(1)} s)`);
    else if (!r.ok) fail(`${tagged}: the bot did not finish: ${r.msg}`);
    else notes.push(`${tagged}: finished in ${r.time.toFixed(0)} s; every grounded body on its surface, riders steady`);
    for (const x of st.fails) fail(x);
    notes.push(`${tagged} staging (round E): ${st.summary()}`);
  }
}

function boardingCheck(level: LevelDef): void {
  const dock = level.geo.find((g) => g.id === 'b_dock');
  if (!dock || !(level.vehicles ?? []).some((v) => v.moor)) return;
  for (const f of FRAMINGS) {
    const w = new World(level, 7);
    w.setView(f.w, f.top, f.portrait);
    const h = w.hero;
    h.x = h.safeX = dock.x0 + 0.3;
    h.y = h.safeY = dock.y;
    h.vx = h.vy = 0;
    w.snapCamera();
    const boat = w.vehicles.find((v) => v.active && v.def >= 0 && (level.vehicles ?? [])[v.def]?.moor);
    if (!boat) {
      fail(`${level.id} boarding: no moored boat`);
      return;
    }
    gunnerOut(w, boat, 1, 'shot');
    for (const e of w.enemies) e.active = false;
    const inp = emptyInput();
    inp.mx = 1;
    let jumps = 0;
    let wet = 0;
    let ok = false;
    let t = 0;
    for (; t < 8 / (1 / 60); t++) {
      w.step(inp);
      for (let i = 0; i < w.events.n; i++) {
        const ev = w.events.items[i];
        if (ev.type === 'jump') jumps++;
      }
      w.events.clear();
      for (const e of w.enemies) e.active = false;
      wet = w.waterFalls;
      if (h.ride === boat.id) {
        ok = true;
        break;
      }
    }
    const mp = mountAt(boat, { x: 0, y: 0 });
    const tag = `${level.id} boarding ${f.name}`;
    if (!ok) fail(`${tag}: walking right from the dock's left end (${fmt(dock.x0 + 0.3)}) did not reach the deck gun at ${fmt(mp.x)} (stopped at ${fmt(h.x)}, ${fmt(h.y)})`);
    else if (jumps || wet) fail(`${tag}: reached the gun but jumped ${jumps} time(s), water ${wet}`);
    else notes.push(`${tag}: RIGHT only from the dock's left end to the deck gun in ${(t / 60).toFixed(1)} s, no jump, no water`);
  }
}

function hitboxCheck(): void {
  const cast: [string, string, { w: number; h: number; dx?: number }][] = [
    ['bazooka', 'bazooka.idle', BAZOOKA],
    ['sniper', 'sniper.idle', SNIPER],
    ['flamer', 'flamer.idle', FLAMER],
    ['jetpack', 'jetpack.hover', JETPACK],
    ['heavy', 'heavy.idle', HEAVY],
  ];
  const rows: string[] = [];
  for (const [k, key, d] of cast) {
    const x = drawnExtents(key);
    if (!x) {
      fail(`hitbox ${k}: no drawing ${key}`);
      continue;
    }
    const body = k === 'jetpack' ? x.right - x.left : 2 * -x.left;
    const rh = d.h / x.top;
    const rw = d.w / body;
    rows.push(`${k} box ${fmt(d.w)} x ${fmt(d.h)} vs drawn ${fmt(body)} x ${fmt(x.top)} (${Math.round(rw * 100)}%, ${Math.round(rh * 100)}%)`);
    if (Math.abs(rh - 1) > 0.15 || Math.abs(rw - 1) > 0.15) fail(`hitbox ${k}: ${rows[rows.length - 1]} is more than 15% off`);
    if (k === 'jetpack') {
      const cx = (x.left + x.right) / 2;
      if (Math.abs((d.dx ?? 0) - cx) > 0.05) fail(`hitbox jetpack: box centre ${fmt(d.dx ?? 0)} vs drawn ${fmt(cx)}`);
    }
  }
  notes.push(`hit boxes: ${rows.join('; ')}`);
}

async function wideCheck(level: LevelDef): Promise<string[]> {
  if (level !== LEVELS[0] || process.env.AUDIT_STATIC) return [];
  const { lines, fails } = wideReport(await wideRuns(), false);
  for (const f of fails) fail(`${level.id} 27 runs: ${f}`);
  return lines;
}

async function main(): Promise<void> {
  hitboxCheck();
  const wide: string[] = [];
  for (const level of LEVELS) {
    staticChecks(level);
    boardingCheck(level);
    dynamicChecks(level);
    wide.push(...(await wideCheck(level)));
  }
  console.log('self-supported pieces (art feet vs the surface below; tolerance 0.05 u):');
  for (const f of feet) console.log(`  ${f}`);
  for (const n of notes) console.log(`  note  ${n}`);
  if (wide.length) console.log('the 27 runs (round F, tools/sim/wide.ts):');
  for (const l of wide) console.log(`  ${l}`);
  for (const e of errors) console.log(`  FAIL  ${e}`);
  console.log(errors.length ? `\naudit FAILED: ${errors.length} problem(s)` : '\naudit passed');
  if (errors.length) process.exit(1);
}

void main();
