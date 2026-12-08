import { ARC, GEO, NEST } from '../data/defs';
import { alive, damageEnemy, enemyBox, stunEnemy } from './enemies';
import { bossBoxes, damageBoss } from './boss';
import { bossTargetable } from './hero';
import { damageProp } from './props';
import { shootHazard } from './hazards';
import { gunnerHead, hurtBoat, shootVehicle } from './vehicles';
import { isShell, jetGuarded, popRocket } from './cast2';
import type { Enemy, EShot, Hazard, Prop, Vehicle } from './types';
import type { World } from './world';

const DEG = Math.PI / 180;

interface Node {
  x: number;
  y: number;
  e: Enemy | null;
  p: Prop | null;
  z: Hazard | null;
  v: Vehicle | null;
  r: EShot | null;
  boss: boolean;
  used: boolean;
}
const pool: Node[] = [];
let nPool = 0;
const spare: Node = { x: 0, y: 0, e: null, p: null, z: null, v: null, r: null, boss: false, used: true };
const eb = { x0: 0, y0: 0, x1: 0, y1: 0 };

let view = { x0: 0, x1: 0, y0: 0, y1: 0 };

function add(x: number, y: number): Node {
  if (x < view.x0 || x > view.x1 || y < view.y0 || y > view.y1) return spare;
  let n = pool[nPool];
  if (!n) {
    n = { x: 0, y: 0, e: null, p: null, z: null, v: null, r: null, boss: false, used: false };
    pool.push(n);
  }
  nPool++;
  n.x = x;
  n.y = y;
  n.e = null;
  n.p = null;
  n.z = null;
  n.v = null;
  n.r = null;
  n.boss = false;
  n.used = false;
  return n;
}

function gather(w: World): void {
  nPool = 0;
  const c = w.cam;
  view = { x0: c.x + 0.2, x1: c.x + c.w - 0.2, y0: c.y + 0.2, y1: w.camTop - 0.2 };
  for (const e of w.enemies) {
    if (!alive(e) || e.state === 'fall' || jetGuarded(e)) continue;
    if (e.ek === 'flamer' && !e.tank && Math.sign(w.hero.x - e.x) === e.face) continue;
    if (e.ek === 'nest') add(e.x + NEST.aimDx, e.y + NEST.aimY).e = e;
    else {
      enemyBox(e, eb);
      add((eb.x0 + eb.x1) / 2, (eb.y0 + eb.y1) / 2).e = e;
    }
  }
  if (bossTargetable(w)) {
    const hull = bossBoxes(w)[1];
    if (hull.on) add(hull.x0 + 0.2, Math.min(hull.y1 - 0.3, 1.4)).boss = true;
  }
  for (const v of w.vehicles) {
    const g = gunnerHead(v);
    if (g) add(g.x, g.y - 0.45).v = v;
  }
  for (const p of w.props) {
    if (!p.active || p.dead || p.kind !== 'drum') continue;
    add(p.x, p.y + p.h * 0.5).p = p;
  }
  for (const s of w.eshots) if (isShell(s)) add(s.x, s.y).r = s;
  for (const z of w.hazards) {
    if (!z.active) continue;
    if ((z.kind === 'mine' && (z.state === 'idle' || z.state === 'armed')) || (z.kind === 'float_mine' && z.state === 'float')) add(z.x, z.y + 0.12).z = z;
  }
}

export function fireArc(w: World, mx: number, my: number, deg: number, up: boolean): void {
  const h = w.hero;
  const face = h.face;
  gather(w);
  const lo = up ? 20 : -30;
  const hi = up ? 80 : 32;
  const pts: [number, number][] = [[mx, my]];
  let first: Node | null = null;
  let best = ARC.reach;
  for (let i = 0; i < nPool; i++) {
    const n = pool[i];
    const dx = (n.x - mx) * face;
    if (dx < 0.1) continue;
    const dy = n.y - my;
    const d = Math.hypot(dx, dy);
    if (d > best) continue;
    const a = Math.atan2(dy, dx) / DEG;
    if (a < lo || a > hi) continue;
    if (!w.phys.clear(mx, my, n.x, n.y)) continue;
    best = d;
    first = n;
  }
  const hit: Node[] = [];
  if (first) {
    first.used = true;
    hit.push(first);
    let last = first;
    for (let k = 0; k < ARC.links; k++) {
      let next: Node | null = null;
      let bd = ARC.hop;
      for (let i = 0; i < nPool; i++) {
        const n = pool[i];
        if (n.used) continue;
        const d = Math.hypot(n.x - last.x, n.y - last.y);
        if (d > bd || !w.phys.clear(last.x, last.y, n.x, n.y)) continue;
        bd = d;
        next = n;
      }
      if (!next) break;
      next.used = true;
      hit.push(next);
      last = next;
    }
  }
  for (const n of hit) pts.push([n.x, n.y]);
  const lx = hit.length ? hit[hit.length - 1].x : mx + face * Math.min(2.5, ARC.hop);
  const ly = hit.length ? hit[hit.length - 1].y : my;
  let zapX = NaN;
  if (w.phys.waterAt(lx) && w.phys.pit(lx) && ly - GEO.waterY <= ARC.hop && w.phys.supportY(lx, ly) <= GEO.waterY + 0.01) {
    zapX = lx;
    pts.push([lx, GEO.waterY]);
  }
  w.arcs.push({ pts, t: ARC.life, seed: (w.rng.next() * 1e6) | 0 });
  w.events.emit('arc', mx, my, pts.length - 1, face);
  hit.forEach((n, i) => strike(w, n, i > 0, n.x >= mx ? 1 : -1));
  if (!Number.isNaN(zapX)) {
    const zap: Zap = { x0: zapX - ARC.zapW / 2, x1: zapX + ARC.zapW / 2, y: GEO.waterY, t: ARC.zapT, next: 0 };
    w.zaps.push(zap);
    w.events.emit('zap_water', zapX, GEO.waterY, ARC.zapW);
  }
}

function strike(w: World, n: Node, chained: boolean, dir: number): void {
  w.events.emit('arc_hit', n.x, n.y, dir);
  if (n.e) {
    const e = n.e;
    const r = damageEnemy(w, e, ARC.dmg, dir, 'arc', 0);
    if (r === 'hit' && alive(e)) stunEnemy(w, e, ARC.stun);
    else if (r === 'hit' && chained) w.addChain(e.x, e.y + e.h);
    else if (r === 'armour') w.events.emit('spark', n.x, n.y, -dir).surf = 'metal';
  } else if (n.boss) damageBoss(w, ARC.dmg, n.x, n.y, -1);
  else if (n.v) shootVehicle(w, n.v, 1, ARC.dmg, dir);
  else if (n.p) damageProp(w, n.p, 99, dir);
  else if (n.z) shootHazard(w, n.z, 99);
  else if (n.r) popRocket(w, n.r, true);
}

interface Zap {
  x0: number;
  x1: number;
  y: number;
  t: number;
  next: number;
}

export function updateArcs(w: World, dt: number): void {
  for (let i = w.arcs.length - 1; i >= 0; i--) {
    w.arcs[i].t -= dt;
    if (w.arcs[i].t <= 0) w.arcs.splice(i, 1);
  }
  for (let i = w.zaps.length - 1; i >= 0; i--) {
    const z = w.zaps[i] as Zap;
    z.t -= dt;
    z.next = (z.next ?? 0) - dt;
    if (z.next <= 0) {
      z.next += ARC.zapEvery;
      zapHit(w, z);
    }
    if (z.t <= 0) w.zaps.splice(i, 1);
  }
}

function zapHit(w: World, z: { x0: number; x1: number; y: number }): void {
  for (const e of w.enemies) {
    if (!alive(e) || e.state === 'air') continue;
    if (e.x < z.x0 || e.x > z.x1 || e.y - z.y > 1.3) continue;
    damageEnemy(w, e, ARC.zapDmg, e.x >= (z.x0 + z.x1) / 2 ? 1 : -1, 'arc', 0);
    if (alive(e)) stunEnemy(w, e, ARC.stun);
    else w.addChain(e.x, e.y + e.h);
  }
  for (const v of w.vehicles) {
    if (!v.active || v.kind !== 'boat' || v.owner === 'hero' || v.state === 'sink' || v.state === 'gone' || v.state === 'wreck') continue;
    if (v.x + 2.6 < z.x0 || v.x - 2.6 > z.x1) continue;
    hurtBoat(w, v, ARC.zapDmg);
    if (v.gunner > 0) shootVehicle(w, v, 1, ARC.zapDmg, 1);
  }
}

export function clearArcs(w: World): void {
  w.arcs.length = 0;
  w.zaps.length = 0;
}
