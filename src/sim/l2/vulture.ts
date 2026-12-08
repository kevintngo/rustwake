import { HERO } from '../../data/defs';
import { clamp, distBox } from '../core';
import type { Enemy, EShot } from '../types';
import type { World } from '../world';
import type { BossBox } from '../boss';
import { alive, killEnemy } from '../enemies';
import { explode } from '../shots';
import { heroBox, hurtHero } from '../hero';
import { L2, VULT } from './defs';
import type { L2State, Vulture } from './types';

type Attack = 'rake' | 'bombs' | 'rope' | 'sweep';

const H1: Attack[] = ['rake', 'rope', 'bombs', 'rake', 'bombs'];
const H2: Attack[] = ['sweep', 'bombs', 'rake', 'sweep', 'bombs', 'rope'];
const OFFS = [
  [0, 2.2, 4.4, 6.6],
  [1.9, 4.1, 6.3, 8.5],
];
const DUD = [1, 0];

const boxes: BossBox[] = [0, 1, 2, 3].map(() => ({ on: false, x0: 0, y0: 0, x1: 0, y1: 0 }));
const hb = { x0: 0, y0: 0, x1: 0, y1: 0 };
const cmd = { x: 0, y: 0, hw: 0 };
const aimPt = { x: 0, y: 0 };

interface Slider {
  e: Enemy;
  id: number;
  t: number;
}

const sliders = new WeakMap<World, Slider[]>();
const sweepFrom = new WeakMap<World, { x: number; y: number; sag: number; end: number }>();

function l2Of(w: World): L2State {
  return w.l2 as L2State;
}

function slidersOf(w: World): Slider[] {
  let s = sliders.get(w);
  if (!s) {
    s = [];
    sliders.set(w, s);
  }
  return s;
}

function memo(w: World): { x: number; y: number; sag: number; end: number } {
  let m = sweepFrom.get(w);
  if (!m) {
    m = { x: 0, y: 0, sag: 0, end: 0 };
    sweepFrom.set(w, m);
  }
  return m;
}

export function newVulture(): Vulture {
  return {
    state: 'off',
    t: 0,
    x: 0,
    y: 0,
    px: 0,
    py: 0,
    tilt: 0,
    hp: VULT.hp,
    maxHp: VULT.hp,
    half: 1,
    spin: 0,
    rotorT: 0,
    bayT: 0,
    rope: 0,
    cmdr: 'idle',
    cmdrT: 0,
    sight: { on: false, x0: 0, x1: 0, y: 0 },
    flash: 0,
    smoke: 0,
    deathT: 0,
    rake: { on: false, x: 0, y: 0, gx: 0, gy: 0, dir: -1, hit: false },
    sweep: { on: false, y: 0, dir: -1 },
    next: 0,
    bombs: 0,
    dropX: 0,
    dir: -1,
    tx: 0,
    ty: 0,
    troopers: 0,
    cmdSpent: false,
  };
}

function live(v: Vulture): boolean {
  return v.state !== 'off' && v.state !== 'dying' && v.state !== 'dead';
}

export function resetVulture(w: World): void {
  const l2 = l2Of(w);
  const v = l2.vulture;
  slidersOf(w).length = 0;
  for (const s of w.eshots) if (s.active && s.kind === 'vbomb') s.active = false;
  if (v.state === 'dead' || v.state === 'dying') return;
  Object.assign(v, newVulture());
}

export function vultureCamFloor(w: World): number {
  const v = l2Of(w).vulture;
  if (v.state === 'off' || v.state === 'dead') return -Infinity;
  return Math.min(hoverY() + VULT.camTop - w.cam.h, VULT.camFloor);
}

function hoverY(): number {
  return VULT.roof + VULT.hover + VULT.skid;
}

function roofAt(w: World, x: number): number {
  return w.phys.supportY(x, 4.2);
}

function maxRoof(w: World, x0: number, x1: number): number {
  let m = 0;
  for (let x = x0; x <= x1 + 1e-6; x += 0.25) m = Math.max(m, roofAt(w, x));
  return m;
}

function viewClamp(w: World, x: number): number {
  const c = w.cam;
  const lo = c.x + 1.2 - VULT.door[0];
  const hi = c.x + c.w - 1.2 - VULT.door[0];
  return hi < lo ? (lo + hi) / 2 : clamp(x, lo, hi);
}

function hoverX(w: World): number {
  const h = w.hero;
  const side = h.x > VULT.x1 - 1.5 ? -1 : 1;
  return viewClamp(w, clamp(h.x + side * 3.0, VULT.x0, VULT.x1));
}

function moveTo(v: Vulture, tx: number, ty: number, rate: number, maxV: number, dt: number): void {
  const vx = clamp((tx - v.x) * rate, -maxV, maxV);
  const vy = clamp((ty - v.y) * rate, -maxV, maxV);
  v.x += vx * dt;
  v.y += vy * dt;
  v.tilt += (clamp(-vx * 0.035, -0.22, 0.22) - v.tilt) * Math.min(1, dt * 5);
}

function setCmdr(v: Vulture, a: Vulture['cmdr']): void {
  if (v.cmdr === a) return;
  v.cmdr = a;
  v.cmdrT = 0;
}

function headPt(v: Vulture): { x: number; y: number } {
  cmd.x = v.x + VULT.door[0] + VULT.cmdHead[0];
  cmd.y = v.y + VULT.door[1] + VULT.cmdHead[1];
  return cmd;
}

export function vultureBoxes(w: World): BossBox[] {
  const v = l2Of(w).vulture;
  const on = live(v) && v.state !== 'enter';
  for (const b of boxes) b.on = false;
  const body = boxes[1];
  body.on = on;
  body.x0 = v.x - VULT.halfW;
  body.x1 = v.x + VULT.halfW - 0.5;
  body.y0 = v.y + VULT.bodyH[0];
  body.y1 = v.y + 1.2;
  const c = boxes[3];
  const t = vultureCmd(w);
  c.on = on && !!t;
  if (t) {
    c.x0 = t.x - t.hw;
    c.x1 = t.x + t.hw;
    c.y0 = t.y - 0.8;
    c.y1 = t.y;
  }
  return boxes;
}

export function vultureAim(w: World): { x: number; y: number } | null {
  const v = l2Of(w).vulture;
  if (!live(v) || v.state === 'enter') return null;
  aimPt.x = v.x + VULT.door[0];
  aimPt.y = v.y + VULT.bodyH[0] + 0.5;
  if (!w.inView(aimPt.x, aimPt.y)) return null;
  return aimPt;
}

export function vultureCmd(w: World): { x: number; y: number; hw: number } | null {
  const v = l2Of(w).vulture;
  if (v.state !== 'dazed' || v.cmdSpent) return null;
  if (Math.abs(v.y - memo(w).sag) > 0.2) return null;
  const p = headPt(v);
  cmd.hw = VULT.cmdHW;
  return { x: p.x, y: p.y, hw: cmd.hw };
}

export function damageVulture(w: World, dmg: number, x: number, y: number, part: number): 'hit' | 'block' | 'none' {
  const l2 = l2Of(w);
  const v = l2.vulture;
  if (!live(v) || v.state === 'enter' || dmg <= 0) return 'none';
  const mult = part === -2 ? 1 : part === -1 ? VULT.blastMul : VULT.bulletDmg;
  const d = dmg * mult;
  v.hp -= d;
  v.flash = 1;
  w.score += Math.round(10 * d);
  if (d >= 1) w.events.emit('vulture_hit', x, y, d);
  if (v.state !== 'dazed' && d >= 1) setCmdr(v, 'hurt');
  if (v.half === 1 && v.hp <= v.maxHp / 2 && v.hp > 0) {
    v.half = 2;
    v.next = 0;
    v.smoke = 1;
    w.events.emit('vulture_half', v.x, v.y);
  }
  if (v.hp <= 0) die(w);
  return 'hit';
}

export function stompVulture(w: World): void {
  const l2 = l2Of(w);
  const v = l2.vulture;
  if (!live(v)) return;
  const p = headPt(v);
  const hx = p.x;
  const hy = p.y;
  v.cmdSpent = true;
  l2.cmdrHops++;
  damageVulture(w, VULT.cmdDmg, hx, hy, -2);
  if (!live(v)) return;
  setCmdr(v, 'bonk');
  v.t = Math.max(v.t, VULT.dazedT - 0.9);
  w.events.emit('vulture_bonk', hx, hy);
}

function die(w: World): void {
  const l2 = l2Of(w);
  const v = l2.vulture;
  v.state = 'dying';
  v.t = 0;
  v.hp = 0;
  v.sight.on = false;
  v.rake.on = false;
  v.sweep.on = false;
  v.rope = 0;
  v.bayT = 0;
  setCmdr(v, 'hurt');
  slidersOf(w).length = 0;
  w.events.emit('vulture_death', v.x, v.y);
  const ev = w.events.emit('explode', v.x, v.y, 2.6, 1, 'vulture');
  ev.cause = 'vehicle';
  ev.g = 0;
  ev.surf = 'air';
  w.addScore(5000, v.x, v.y);
  for (const s of w.eshots) {
    if (!s.active || s.kind !== 'vbomb') continue;
    if (s.landed) w.events.emit('dud_fizzle', s.x, s.y);
    s.active = false;
  }
  for (const e of w.enemies) if (alive(e) && e.x > L2.convoyX) killEnemy(w, e, e.x >= v.x ? 1 : -1, 'explosion');
  l2.phase = 'gate';
  w.stream.left = VULT.leftRun;
  l2.gateT = -1;
  w.chainEnd();
}

function startAttack(w: World): void {
  const v = l2Of(w).vulture;
  const h = w.hero;
  const c = w.cam;
  const list = v.half === 1 ? H1 : H2;
  let a = list[v.next % list.length];
  v.next++;
  if (a === 'rope' && !ropeRoom(w)) a = 'rake';
  v.t = 0;
  switch (a) {
    case 'rake': {
      const dir: 1 | -1 = h.x < v.x ? -1 : 1;
      const x0 = clamp(h.x - dir * 2.6, c.x + 0.3, c.x + c.w - 0.3);
      v.rake.on = false;
      v.rake.dir = dir;
      v.rake.x = x0;
      v.rake.gy = roofAt(w, x0);
      v.rake.gx = h.x + dir * 3.0;
      v.rake.hit = false;
      v.state = 'rakeTele';
      setCmdr(v, 'idle');
      sightRake(w, v);
      w.events.emit('rake_tele', x0, v.rake.gy, dir);
      break;
    }
    case 'bombs':
      v.state = 'bombTele';
      v.bayT = 1e-4;
      layBombs(w, v);
      break;
    case 'rope':
      v.state = 'rope';
      v.troopers = 0;
      v.rope = 0;
      break;
    case 'sweep':
      startSweep(w, v);
      break;
  }
}

function sightRake(w: World, v: Vulture): void {
  const c = w.cam;
  const r = v.rake;
  v.sight.on = true;
  v.sight.x0 = r.x;
  v.sight.x1 = clamp(r.x + r.dir * VULT.rakeV * VULT.rakeLead, c.x, c.x + c.w);
  v.sight.y = roofAt(w, v.sight.x1) + 0.05;
}

function updateRake(w: World, v: Vulture, dt: number): void {
  const h = w.hero;
  const r = v.rake;
  r.on = true;
  r.x += r.dir * VULT.rakeV * dt;
  r.gy = roofAt(w, r.x);
  r.y = r.gy;
  sightRake(w, v);
  setCmdr(v, 'fire');
  const k = Math.floor(v.t / 0.07);
  const was = Math.floor((v.t - dt) / 0.07);
  if (k !== was) {
    const mx = v.x + VULT.door[0] - 0.877;
    const my = v.y + VULT.door[1] + 0.212;
    w.events.emit('eshot', mx, my, Math.atan2(r.gy - my, r.x - mx), 0, 'vulture');
    w.events.emit('rake_hit', r.x, r.gy, r.dir).surf = 'metal';
  }
  if (!r.hit && !h.down && Math.abs(h.x - r.x) < VULT.rakeHalf + HERO.hurtHalfW && h.y < r.gy + VULT.rakeHalf && h.y > r.gy - 1.2) {
    r.hit = true;
    hurtHero(w, v.x + VULT.door[0], 'vulture');
  }
  if ((r.x - r.gx) * r.dir >= 0 || r.x < w.cam.x - 0.5 || r.x > w.cam.x + w.cam.w + 0.5) {
    r.on = false;
    v.sight.on = false;
    v.state = 'hover';
    v.t = 0;
    setCmdr(v, 'idle');
  }
}

function layBombs(w: World, v: Vulture): void {
  const h = w.hero;
  const c = w.cam;
  const lo = Math.max(c.x + 0.5, VULT.arena[0]);
  const hi = Math.min(c.x + c.w - 0.5, VULT.arena[1]);
  const side = hi - h.x >= h.x - lo ? 1 : -1;
  const pat = v.bombs % 2;
  v.bombs++;
  v.dir = side;
  const bx = v.x + VULT.belly[0];
  const by = v.y + VULT.belly[1];
  let n = 0;
  OFFS[pat].forEach((off, i) => {
    let tx = h.x + side * off;
    if (tx < lo || tx > hi) return;
    let ty = roofAt(w, tx);
    if (ty < 1.2) {
      let found = false;
      for (let d = 0.25; d <= 1.0 && !found; d += 0.25) {
        const x2 = tx - side * d;
        if (roofAt(w, x2) >= 1.2) {
          tx = x2;
          found = true;
        }
      }
      if (!found) return;
      ty = roofAt(w, tx);
    }
    const s = w.allocEShot();
    if (!s) return;
    const rel = VULT.bombTele + n * VULT.bombGap;
    n++;
    const T = Math.sqrt((2 * Math.max(0.3, by - ty)) / VULT.bombG);
    s.active = true;
    s.kind = 'vbomb';
    s.x = s.px = bx;
    s.y = s.py = by;
    s.vx = 0;
    s.vy = 0;
    s.r = 0.22;
    s.age = 0;
    s.life = 12;
    s.fuse = rel + T;
    s.ang = rel;
    s.landed = false;
    s.tx = tx;
    s.ty = ty;
    s.radius = VULT.bombR;
    s.rot = 0;
    s.gravity = 0;
    s.dud = i === DUD[pat];
    s.hp = 0;
    s.mark = tx;
    s.rake = false;
    s.owner = -2;
  });
  w.events.emit('bay_open', bx, by, n);
}

function bombsLeft(w: World): number {
  let n = 0;
  for (const s of w.eshots) if (s.active && s.kind === 'vbomb' && s.gravity === 0 && !s.landed && s.hp === 0) n++;
  return n;
}

export function updateVBomb(w: World, s: EShot, dt: number): void {
  const v = l2Of(w).vulture;
  if (s.hp > 0) {
    flyDud(w, s, dt);
    return;
  }
  if (s.landed) {
    s.fuse -= dt;
    if (s.fuse <= 0) {
      w.events.emit('dud_fizzle', s.x, s.y);
      s.active = false;
    }
    return;
  }
  s.fuse -= dt;
  if (s.gravity === 0) {
    if (!live(v)) {
      s.active = false;
      return;
    }
    s.x = v.x + VULT.belly[0];
    s.y = v.y + VULT.belly[1];
    s.vx = (s.x - s.px) / Math.max(dt, 1e-6);
    if (s.age >= s.ang) {
      const T = Math.max(0.15, Math.sqrt((2 * Math.max(0.3, s.y - s.ty)) / VULT.bombG));
      s.gravity = VULT.bombG;
      s.vx = (s.tx - s.x) / T;
      s.vy = 0;
      s.fuse = T;
      w.events.emit('vbomb_drop', s.x, s.y, s.dud ? 1 : 0);
    }
    return;
  }
  s.vy -= s.gravity * dt;
  s.x += s.vx * dt;
  s.y += s.vy * dt;
  if (s.fuse <= 0 || s.y <= s.ty) {
    s.x = s.tx;
    s.y = s.ty;
    s.vx = 0;
    s.vy = 0;
    if (s.dud) {
      s.landed = true;
      s.fuse = VULT.dudLie;
      s.radius = 0;
      s.age = 0;
      w.events.emit('dud', s.x, s.y, 0, 0, 'vbomb');
    } else {
      s.active = false;
      explode(w, s.tx, s.ty + 0.12, VULT.bombR, VULT.bombDmg, true, false, 'vbomb', '', 'shell', 0);
    }
  }
}

export function kickVDuds(w: World, x0: number, x1: number, y0: number, y1: number, dir: number): boolean {
  const v = l2Of(w).vulture;
  let any = false;
  for (const s of w.eshots) {
    if (!s.active || s.kind !== 'vbomb' || !s.landed) continue;
    if (s.x + 0.3 < x0 || s.x - 0.3 > x1 || s.y + 0.4 < y0 || s.y > y1) continue;
    s.landed = false;
    s.hp = 1;
    s.age = 0;
    s.gravity = VULT.dudG;
    s.fuse = VULT.dudFly;
    s.rot = 0;
    const T = VULT.dudFly;
    const tx = live(v) ? v.x + VULT.belly[0] : s.x + dir * 6;
    const ty = live(v) ? v.y + VULT.belly[1] : s.y + 3;
    s.y += 0.3;
    s.vx = (tx - s.x) / T;
    s.vy = (ty - s.y + 0.5 * VULT.dudG * T * T) / T;
    w.bootCount++;
    w.puntCount++;
    w.addChain(s.x, s.y + 0.4);
    w.events.emit('punt', s.x, s.y, dir, 0, 'vbomb');
    any = true;
  }
  return any;
}

function flyDud(w: World, s: EShot, dt: number): void {
  const l2 = l2Of(w);
  const v = l2.vulture;
  s.fuse -= dt;
  if (live(v) && s.fuse > 0.04) {
    const bx = v.x + VULT.belly[0];
    s.vx += ((bx - s.x) / s.fuse - s.vx) * Math.min(1, dt * 8);
  }
  s.vy -= s.gravity * dt;
  s.x += s.vx * dt;
  s.y += s.vy * dt;
  s.rot += dt * 14;
  const b = vultureBoxes(w)[1];
  if (b.on && distBox(s.x, s.y, b.x0, b.y0, b.x1, b.y1) < 0.3) {
    s.active = false;
    l2.duds++;
    explode(w, s.x, s.y, 1.0, 0, false, true, 'dud_return', 'punt', 'shell', 0);
    damageVulture(w, VULT.dudDmg, s.x, s.y, -2);
    if (live(v)) daze(w, v);
    w.addChain(s.x, s.y + 1);
    return;
  }
  if (s.age > 2 || (s.vy < 0 && s.y < w.phys.supportY(s.x, s.py))) {
    s.active = false;
    explode(w, s.x, Math.max(s.y, 0) + 0.1, 1.0, 4, false, false, 'dud_return', 'punt', 'shell', 0);
  }
}

function daze(w: World, v: Vulture): void {
  const m = memo(w);
  v.state = 'dazed';
  v.t = 0;
  v.cmdSpent = false;
  v.sight.on = false;
  v.rake.on = false;
  v.sweep.on = false;
  v.bayT = 0;
  v.rope = 0;
  slidersOf(w).length = 0;
  for (const s of w.eshots) if (s.active && s.kind === 'vbomb' && s.gravity === 0 && s.hp === 0 && !s.landed) s.active = false;
  setCmdr(v, 'dazed');
  let x = v.x;
  const hx = (q: number): number => q + VULT.door[0] + VULT.cmdHead[0];
  if (roofAt(w, hx(x)) < 2.5) {
    let best = x;
    let bd = 1e9;
    for (let d = -3; d <= 3; d += 0.25) {
      const q = x + d;
      if (roofAt(w, hx(q)) >= 2.5 && roofAt(w, hx(q) - 0.5) >= 2.5 && roofAt(w, hx(q) + 0.5) >= 2.5 && Math.abs(d) < bd) {
        bd = Math.abs(d);
        best = q;
      }
    }
    x = best;
  }
  m.x = viewClamp(w, clamp(x, VULT.x0, VULT.x1));
  m.sag = maxRoof(w, m.x + VULT.skidX[0], m.x + VULT.skidX[1]) + VULT.dazedSkid + VULT.skid;
  w.events.emit('vulture_dazed', v.x, v.y);
}

function ropeSpot(w: World): number | null {
  const c = w.cam;
  const h = w.hero;
  const v = l2Of(w).vulture;
  const first = v.x >= h.x ? 1 : -1;
  for (const d of [3.6, 3.2, 4.0, 2.8, 4.4]) {
    for (const side of [first, -first]) {
      const rx = h.x + side * d;
      if (rx < c.x + 1 || rx > c.x + c.w - 1) continue;
      if (roofAt(w, rx - 0.35) < 2.5 || roofAt(w, rx) < 2.5 || roofAt(w, rx + 0.35) < 2.5) continue;
      return rx;
    }
  }
  return null;
}

function ropeRoom(w: World): boolean {
  let n = 0;
  for (const e of w.enemies) if (alive(e) && e.x > VULT.arena[0] - 0.5) n++;
  if (n >= 2) return false;
  return ropeSpot(w) !== null;
}

function ropeX(w: World): number {
  const h = w.hero;
  const v = l2Of(w).vulture;
  return ropeSpot(w) ?? h.x + (v.x >= h.x ? 3.6 : -3.6);
}

function updateRope(w: World, v: Vulture, dt: number): void {
  const m = memo(w);
  if (v.t <= dt + 1e-6) {
    const rx = ropeX(w);
    m.x = rx - VULT.rope[0];
    m.y = roofAt(w, rx);
  }
  moveTo(v, m.x, hoverY(), 3, 9, dt);
  const top = v.y + VULT.rope[1];
  const full = Math.max(0, top - m.y);
  const t0 = 0.6;
  const t1 = t0 + VULT.ropeT;
  const tEnd = t1 + 0.8 + VULT.slideT + 0.3;
  if (v.t < t0) v.rope = 0;
  else if (v.t < t1) v.rope = (full * (v.t - t0)) / VULT.ropeT;
  else if (v.t < tEnd) v.rope = full;
  else v.rope = Math.max(0, full * (1 - (v.t - tEnd) / 0.5));
  const list = slidersOf(w);
  const rx = v.x + VULT.rope[0];
  for (const k of [0, 1]) {
    const at = t1 + k * 0.8;
    if (v.troopers === k && v.t >= at) {
      v.troopers++;
      const e = w.spawn({ k: 'rifleman', x: rx, y: m.y }, -1);
      if (e) {
        e.y = e.py = top - 1.0;
        e.face = w.hero.x < rx ? -1 : 1;
        list.push({ e, id: e.id, t: 0 });
        w.events.emit('rope_drop', rx, top, 0, 0, 'rifleman');
      }
    }
  }
  if (v.t >= tEnd + 0.5) {
    v.rope = 0;
    v.state = 'hover';
    v.t = 0;
  }
}

function slide(w: World, dt: number): void {
  const list = slidersOf(w);
  const v = l2Of(w).vulture;
  const rx = v.x + VULT.rope[0];
  const top = v.y + VULT.rope[1];
  const m = memo(w);
  for (let i = list.length - 1; i >= 0; i--) {
    const q = list[i];
    const e = q.e;
    if (!e.active || e.id !== q.id || !alive(e)) {
      list.splice(i, 1);
      continue;
    }
    q.t += dt;
    const k = Math.min(1, q.t / VULT.slideT);
    e.x = e.px = rx;
    e.y = top - 1.0 + (m.y - (top - 1.0)) * k;
    e.vx = 0;
    e.vy = 0;
    e.grounded = false;
    e.cd = Math.max(e.cd, 0.7);
    if (e.anim !== 'rope') e.restartAnim('rope');
    if (k >= 1) {
      e.y = m.y;
      e.vy = -0.5;
      e.restartAnim('idle');
      list.splice(i, 1);
      w.events.emit('land', e.x, e.y, 0, 0, 'rope');
    }
  }
}

function startSweep(w: World, v: Vulture): void {
  const h = w.hero;
  const c = w.cam;
  const m = memo(w);
  const right = h.x + 2.0 - VULT.skidX[0];
  const left = h.x - 2.0 - VULT.skidX[1];
  const fromRight = right + VULT.skidX[0] <= c.x + c.w - 0.6 || left + VULT.skidX[1] < c.x + 0.6;
  v.sweep.dir = fromRight ? -1 : 1;
  m.x = fromRight ? right : left;
  v.sweep.y = maxRoof(w, VULT.arena[0], VULT.arena[1]) + VULT.sweepSkid;
  m.y = v.sweep.y + VULT.skid;
  m.end = h.x;
  v.sweep.on = false;
  v.state = 'sweepTele';
  setCmdr(v, 'idle');
  sightSweep(v);
  w.events.emit('sweep_tele', v.sight.x0, v.sweep.y, v.sweep.dir);
}

function sightSweep(v: Vulture): void {
  const d = v.sweep.dir;
  const lead = v.x + (d < 0 ? VULT.skidX[0] : VULT.skidX[1]);
  v.sight.on = true;
  v.sight.y = v.sweep.y;
  v.sight.x0 = lead;
  v.sight.x1 = lead + d * VULT.sweepV * VULT.rakeLead;
}

function updateSweep(w: World, v: Vulture, dt: number): void {
  const h = w.hero;
  const m = memo(w);
  v.sweep.on = true;
  v.x += v.sweep.dir * VULT.sweepV * dt;
  v.y += (m.y - v.y) * Math.min(1, dt * 8);
  v.tilt += (-v.sweep.dir * 0.18 - v.tilt) * Math.min(1, dt * 5);
  sightSweep(v);
  heroBox(w, hb);
  const x0 = v.x + VULT.skidX[0];
  const x1 = v.x + VULT.skidX[1];
  if (!h.down && hb.x1 > x0 && hb.x0 < x1 && hb.y1 > v.sweep.y && hb.y0 < v.y + 1.2) hurtHero(w, v.x, 'vulture');
  const trail = v.sweep.dir < 0 ? x1 : x0;
  const past = (m.end - trail) * v.sweep.dir < -1.5;
  const c = w.cam;
  const gone = v.sweep.dir < 0 ? trail < c.x + 0.5 : trail > c.x + c.w - 0.5;
  if (past || gone || v.t > 3.2) {
    v.sweep.on = false;
    v.sight.on = false;
    v.state = 'hover';
    v.t = 0;
  }
}

function wash(w: World, v: Vulture, dt: number): void {
  const h = w.hero;
  if (!h.grounded || h.down || h.ride) return;
  const skid = v.y - VULT.skid;
  if (Math.abs(h.x - v.x) > 3.5 || skid - h.y > 3.2 || skid < h.y) return;
  h.x += Math.sign(h.x - v.x || 1) * VULT.wash * dt;
}

function gate(w: World, dt: number): void {
  const l2 = l2Of(w);
  const S = w.stream;
  if (S.left > 0 && S.on) {
    S.left = Math.max(0, S.left - S.v * dt);
    S.v = Math.min(L2.speed, Math.sqrt(2 * VULT.brake * S.left));
    if (S.left <= 1e-3 || S.v < 0.05) {
      S.left = 0;
      S.v = 0;
      S.on = false;
      l2.gateT = 0;
      w.events.emit('convoy_stop', w.hero.x, 0);
    }
    return;
  }
  if (l2.gateT < 0) return;
  const was = l2.gateT;
  l2.gateT += dt;
  if (was < VULT.gateHold && l2.gateT >= VULT.gateHold) {
    w.gateOpen = true;
    w.events.emit('gate_open', w.cam.x + w.cam.w, 0);
  }
  if (was < VULT.gateHold + VULT.winAfter && l2.gateT >= VULT.gateHold + VULT.winAfter) w.win();
}

export function updateVulture(w: World, dt: number): void {
  const l2 = l2Of(w);
  const v = l2.vulture;
  const c = w.cam;
  v.px = v.x;
  v.py = v.y;
  v.t += dt;
  v.cmdrT += dt;
  if (v.flash > 0) v.flash = Math.max(0, v.flash - dt * 6);
  if (v.bayT > 0) v.bayT += dt;
  if (live(v)) v.rotorT += dt;
  slide(w, dt);
  switch (v.state) {
    case 'off':
      if (l2.phase === 'boss') {
        Object.assign(v, newVulture());
        v.state = 'enter';
        v.t = 0;
        v.x = v.px = c.x + c.w + 6;
        v.y = v.py = hoverY() + 1.2;
        v.rotorT = 1e-3;
        w.events.emit('vulture_enter', v.x, v.y);
      }
      break;
    case 'enter':
      moveTo(v, hoverX(w), hoverY(), 2.2, 9, dt);
      if (v.t >= VULT.enterT) {
        v.state = 'hover';
        v.t = 0;
      }
      break;
    case 'hover':
      moveTo(v, hoverX(w), hoverY(), 2.5, 7, dt);
      if (v.cmdr === 'hurt' && v.cmdrT > 0.6) setCmdr(v, 'idle');
      if (v.cmdr === 'fire') setCmdr(v, 'idle');
      if (v.t >= (v.half === 1 ? VULT.hoverT : VULT.hoverT * 0.75)) startAttack(w);
      break;
    case 'rakeTele':
      moveTo(v, v.x, hoverY(), 2.5, 7, dt);
      sightRake(w, v);
      if (v.t >= VULT.rakeTele) {
        v.state = 'rake';
        v.t = 0;
        w.events.emit('vulture_rake', v.x + VULT.door[0], v.y + VULT.door[1], v.rake.dir);
      }
      break;
    case 'rake':
      moveTo(v, v.x, hoverY(), 2.5, 7, dt);
      updateRake(w, v, dt);
      break;
    case 'bombTele':
    case 'bombs': {
      moveTo(v, viewClamp(w, clamp(v.x + v.dir * 1.2, VULT.x0, VULT.x1)), hoverY(), 1.2, 1.6, dt);
      if (v.state === 'bombTele' && v.t >= VULT.bombTele) {
        v.state = 'bombs';
        v.t = 0;
      }
      if (v.state === 'bombs' && bombsLeft(w) === 0 && v.t > 0.35) {
        v.state = 'hover';
        v.t = 0;
        v.bayT = 0;
      }
      break;
    }
    case 'rope':
      updateRope(w, v, dt);
      break;
    case 'sweepTele': {
      const m = memo(w);
      moveTo(v, m.x, m.y, 5, 12, dt);
      v.tilt += (-v.sweep.dir * 0.12 - v.tilt) * Math.min(1, dt * 4);
      sightSweep(v);
      if (v.t >= VULT.sweepTele) {
        v.state = 'sweep';
        v.t = 0;
        v.y = m.y;
        w.events.emit('vulture_sweep', v.x, v.sweep.y, v.sweep.dir);
      }
      break;
    }
    case 'sweep':
      updateSweep(w, v, dt);
      break;
    case 'dazed': {
      const m = memo(w);
      moveTo(v, m.x, m.sag, 4, 6, dt);
      if (v.cmdr === 'bonk' && v.cmdrT > 0.8) setCmdr(v, 'dazed');
      if (v.t >= VULT.dazedT) {
        v.state = 'hover';
        v.t = 0;
        setCmdr(v, 'idle');
      }
      break;
    }
    case 'dying':
      v.x += 0.8 * dt;
      v.y -= 0.3 * dt;
      v.spin += dt * 2;
      if (v.t >= VULT.deathT) {
        v.state = 'dead';
        v.t = 0;
      }
      break;
    case 'dead':
      break;
  }
  if (live(v) && v.state !== 'sweep' && v.state !== 'sweepTele' && v.state !== 'dazed') wash(w, v, dt);
  w.meter.on = live(v);
  w.meter.frac = live(v) ? Math.max(0, v.hp / v.maxHp) : 0;
  if (l2.phase === 'gate') gate(w, dt);
}
