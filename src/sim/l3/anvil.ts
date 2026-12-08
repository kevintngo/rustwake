import { CAMERA } from '../../data/defs';
import { L3 as D } from '../../data/level3';
import { clamp } from '../core';
import { alive, releaseEnemy } from '../enemies';
import { heroBox, hurtHero } from '../hero';
import type { BossBox } from '../boss';
import type { World } from '../world';
import { ANVIL } from './defs';
import { L, rt, type AnvilX, type RodX } from './index';
import { startStrike } from './storm';

const hb = { x0: 0, y0: 0, x1: 0, y1: 0 };
const boxes: BossBox[] = [0, 1, 2].map(() => ({ on: false, x0: 0, y0: 0, x1: 0, y1: 0 }));
const CYCLE = ['salvoTele', 'blastTele', 'salvoTele', 'light'] as const;

export function initAnvil(): AnvilX {
  return {
    state: 'off',
    t: 0,
    x: ANVIL.x,
    y: ANVIL.y,
    hp: ANVIL.hp,
    maxHp: ANVIL.hp,
    half: 1,
    barrels: 0,
    hatch: 0,
    cmdr: 'down',
    cmdrT: 0,
    lamp: { on: false, x: ANVIL.x - 8, t: 0 },
    ramp: false,
    flash: 0,
    smoke: 0,
    worn: false,
    deathT: 0,
    next: 'idle',
    cycle: 0,
    shots: 0,
    dazeT: 0,
    stormT: 0,
    bonked: false,
    rampX0: 0,
    rampY0: 0,
    rampX1: 0,
    rampY1: 0,
    over: 0,
  };
}

function A(w: World): AnvilX {
  return L(w).anvil as AnvilX;
}

function rot(dx: number, dy: number, deg: number): [number, number] {
  const r = (deg * Math.PI) / 180;
  const c = Math.cos(r);
  const s = Math.sin(r);
  return [dx * c + dy * s, -dx * s + dy * c];
}

function pivot(): [number, number] {
  return [ANVIL.x + ANVIL.pivot[0], ANVIL.y + ANVIL.pivot[1]];
}

function muzzle(a: AnvilX, which: 0 | 1): [number, number] {
  const p = pivot();
  const m = which === 0 ? ANVIL.muzzleA : ANVIL.muzzleB;
  const o = rot(m[0], m[1], a.barrels);
  return [p[0] + o[0], p[1] + o[1]];
}

export function anvilStrikePoint(): [number, number] {
  return [ANVIL.x + ANVIL.strike[0], ANVIL.y + ANVIL.strike[1]];
}

function fighting(a: AnvilX): boolean {
  return a.state !== 'off' && a.state !== 'dying' && a.state !== 'dead';
}

export function barrelTip(w: World): [number, number] | null {
  if (!w.l3) return null;
  const a = A(w);
  if (!fighting(a) || a.barrels < 20) return null;
  const m0 = muzzle(a, 0);
  const m1 = muzzle(a, 1);
  return [(m0[0] + m1[0]) / 2, Math.max(m0[1], m1[1])];
}

function go(w: World, a: AnvilX, st: AnvilX['state']): void {
  a.state = st;
  a.t = 0;
}

function speed(a: AnvilX): number {
  return a.half === 2 ? ANVIL.fast : 1;
}

export function startAnvil(w: World): void {
  const a = A(w);
  if (a.state === 'dead' || a.state === 'dying') return;
  const s = L(w);
  s.phase = 'boss';
  go(w, a, 'enter');
  a.cycle = 0;
  a.shots = 0;
  a.stormT = 2;
  w.events.emit('anvil_wake', ANVIL.x, ANVIL.y + 2, ANVIL.hp);
}

export function resetAnvil(w: World): void {
  if (!w.l3) return;
  const a = A(w);
  if (a.state === 'dead' || a.state === 'dying') return;
  const fresh = initAnvil();
  Object.assign(a, fresh, { lamp: { on: false, x: ANVIL.x - 8, t: 0 } });
  setRamp(w, a, false);
  const s = L(w);
  for (const r of s.rods as RodX[]) if (r.home > D.bossX0) r.active = false;
  w.meter.on = false;
}

function setRamp(w: World, a: AnvilX, on: boolean): void {
  const R = rt(w);
  a.ramp = on;
  if (!on) {
    for (const sf of R.ramp) sf.on = false;
    return;
  }
  const p = pivot();
  const r0 = rot(ANVIL.ramp0[0], ANVIL.ramp0[1], a.barrels);
  const r1 = rot(ANVIL.ramp1[0], ANVIL.ramp1[1], a.barrels);
  a.rampX0 = p[0] + r0[0];
  a.rampY0 = p[1] + r0[1];
  a.rampX1 = p[0] + r1[0];
  a.rampY1 = p[1] + r1[1];
  const n = R.ramp.length;
  const dx = (a.rampX1 - a.rampX0) / n;
  R.ramp.forEach((sf, i) => {
    const x0 = a.rampX0 + dx * i;
    const y = a.rampY0 + ((a.rampY1 - a.rampY0) * (i + 1)) / n;
    sf.x0 = x0;
    sf.x1 = i === n - 1 ? ANVIL.bodyX0 + 0.05 : x0 + dx + 0.02;
    sf.y = sf.py = y;
    sf.y0 = y;
    sf.on = true;
  });
}

function daze(w: World, a: AnvilX, t: number, ramp: boolean): void {
  go(w, a, 'dazed');
  a.dazeT = t;
  a.bonked = false;
  a.lamp.on = false;
  a.cmdr = 'dazed';
  a.cmdrT = 0;
  a.ramp = ramp;
  w.events.emit('anvil_dazed', ANVIL.x + ANVIL.cupola[0], ANVIL.y + ANVIL.cupola[1], t, ramp ? 1 : 0);
}

function hurt(w: World, a: AnvilX, dmg: number, x: number, y: number, big: boolean): void {
  if (!fighting(a) || dmg <= 0) return;
  a.hp = Math.max(0, a.hp - dmg);
  a.flash = 1;
  if (big) w.events.emit('anvil_hit', x, y, dmg);
  if (a.half === 1 && a.hp <= a.maxHp / 2) {
    a.half = 2;
    a.worn = true;
    a.stormT = 1.5;
    const s = L(w);
    for (const r of s.rods as RodX[]) {
      if (r.home <= D.bossX0) continue;
      r.active = true;
      r.x = r.px = r.home;
      r.y = r.py = r.homeY;
      r.state = 'lying';
      r.standing = false;
      r.armed = false;
      r.rot = Math.PI / 2;
    }
    w.events.emit('anvil_half', ANVIL.x, ANVIL.y + 3, a.hp);
  }
  if (a.hp <= 0) {
    go(w, a, 'dying');
    a.deathT = 0;
    a.lamp.on = false;
    a.ramp = false;
    setRamp(w, a, false);
    w.events.emit('turret_death', ANVIL.x, ANVIL.y + 1.5);
  }
}

export function rodArcs(w: World): void {
  const a = A(w);
  if (!fighting(a)) return;
  const p = anvilStrikePoint();
  hurt(w, a, ANVIL.arcDmg, p[0], p[1], true);
  if (fighting(a)) daze(w, a, ANVIL.dazeT, true);
}

export function strikeBarrels(w: World): void {
  const a = A(w);
  if (!fighting(a)) return;
  w.events.emit('barrels_struck', ANVIL.x + ANVIL.pivot[0], ANVIL.y + ANVIL.pivot[1]);
  daze(w, a, ANVIL.dazeT, false);
}

export function anvilBoxes(w: World): BossBox[] {
  const a = A(w);
  const on = fighting(a);
  const b0 = boxes[0];
  b0.on = on;
  b0.x0 = ANVIL.bodyX0;
  b0.x1 = ANVIL.bodyX1;
  b0.y0 = ANVIL.y;
  b0.y1 = ANVIL.y + ANVIL.bodyTop;
  const p = pivot();
  const m = muzzle(a, 0);
  const n = muzzle(a, 1);
  const b1 = boxes[1];
  b1.on = on;
  b1.x0 = Math.min(m[0], n[0]);
  b1.x1 = p[0];
  b1.y0 = Math.min(m[1], n[1], p[1]) - 0.2;
  b1.y1 = Math.max(m[1], n[1], p[1]) + 0.2;
  const c = boxes[2];
  c.on = on && a.cmdr !== 'down' && a.hatch > 0.6;
  c.x0 = ANVIL.x + ANVIL.cupola[0] - 0.6;
  c.x1 = ANVIL.x + ANVIL.cupola[0] + 0.6;
  c.y0 = ANVIL.y + ANVIL.cupola[1];
  c.y1 = ANVIL.y + ANVIL.cupola[1] + ANVIL.cmdrHead;
  return boxes;
}

export function damageAnvil(w: World, dmg: number, x: number, y: number, part: number): 'hit' | 'block' | 'none' {
  const a = A(w);
  if (!fighting(a)) return 'none';
  if (part === -2) {
    hurt(w, a, ANVIL.dudDmg, x, y, true);
    if (fighting(a) && a.state !== 'dazed') daze(w, a, ANVIL.dudDaze, false);
    w.addChain(x, y);
    return 'hit';
  }
  if (part === -1) {
    hurt(w, a, dmg, x, y, dmg >= 3);
    return dmg > 0 ? 'hit' : 'none';
  }
  const k = part === 2 ? ANVIL.roundCaptain : a.state === 'dazed' ? ANVIL.roundDazed : ANVIL.roundDmg;
  hurt(w, a, dmg * k, x, y, false);
  return k < 0.3 ? 'block' : 'hit';
}

export function captainTarget(w: World): { x: number; y: number; hw: number } | null {
  const a = A(w);
  if (!fighting(a) || a.cmdr === 'down' || a.cmdr === 'bonk' || a.hatch < 0.6) return null;
  return { x: ANVIL.x + ANVIL.cupola[0], y: ANVIL.y + ANVIL.cupola[1] + ANVIL.cmdrHead, hw: ANVIL.cmdrHw };
}

export function stompCaptain(w: World): void {
  const a = A(w);
  if (!fighting(a)) return;
  const c = captainTarget(w);
  const x = c ? c.x : ANVIL.x + ANVIL.cupola[0];
  const y = c ? c.y : ANVIL.y + ANVIL.cupola[1] + 1;
  a.cmdr = 'bonk';
  a.cmdrT = 0;
  a.bonked = true;
  w.events.emit('captain_bonk', x, y);
  hurt(w, a, ANVIL.hopDmg, x, y, true);
  if (a.state === 'dazed') a.dazeT = Math.min(a.dazeT, 0.6);
  else if (a.state === 'light') {
    a.lamp.on = false;
    go(w, a, 'idle');
  }
}

export function anvilCamera(w: World): number | null {
  if (!w.l3 || w.arena < 0 || !w.level.arenas[w.arena].boss) return null;
  const a = A(w);
  if (a.state === 'off' || a.state === 'dead') return null;
  const c = w.cam;
  const h = w.hero;
  const show = clamp(c.w * CAMERA.bossShowFrac, CAMERA.bossShow, CAMERA.bossShowMax);
  return clamp(ANVIL.bodyX0 + show - c.w, h.x - CAMERA.bossHeroMax * c.w, h.x - CAMERA.bossHeroMin * c.w);
}

export function anvilAim(w: World): [number, number] | null {
  if (!w.l3) return null;
  const a = A(w);
  if (!fighting(a) || a.state === 'enter' || ANVIL.bodyX0 > w.cam.x + w.cam.w - 0.3) return null;
  const c = captainTarget(w);
  if (c && a.state === 'dazed') return [c.x, c.y - 0.5];
  return [ANVIL.bodyX0 + 0.6, ANVIL.y + 1.6];
}

function salvo(w: World, a: AnvilX): void {
  const h = w.hero;
  const lo = D.bossX0 + 0.8;
  const hi = ANVIL.bodyX0 - 1.4;
  const x0 = clamp(h.x, lo, hi);
  const side = x0 - ANVIL.spread < lo ? 1 : x0 + ANVIL.spread > hi ? -1 : h.face > 0 ? 1 : -1;
  const targets = [x0, clamp(x0 + side * ANVIL.spread, lo, hi)];
  targets.forEach((tx, i) => {
    const s = w.allocEShot();
    if (!s) return;
    const m = muzzle(a, i === 0 ? 0 : 1);
    const ty = Math.max(0, w.phys.supportY(tx, 3));
    const T = ANVIL.shellT;
    const g = 16;
    a.shots++;
    s.active = true;
    s.kind = 'cannon';
    s.x = s.px = m[0];
    s.y = s.py = m[1];
    s.vx = (tx - m[0]) / T;
    s.vy = (ty - m[1] + 0.5 * g * T * T) / T;
    s.gravity = g;
    s.fuse = T;
    s.tx = tx;
    s.ty = ty;
    s.radius = ANVIL.shellR;
    s.dud = a.shots % ANVIL.dudEvery === 0;
    s.landed = false;
    s.age = 0;
    s.life = 4;
    s.r = 0.2;
    s.hp = 0;
    s.owner = -1;
    s.rake = false;
    s.rot = Math.atan2(s.vy, s.vx);
    w.events.emit('shell_whistle', tx, ty, T, s.dud ? 1 : 0);
  });
  const m = muzzle(a, 0);
  w.events.emit('turret_salvo', m[0], m[1], a.barrels);
}

function blast(w: World, a: AnvilX): void {
  const m = muzzle(a, 0);
  const n = muzzle(a, 1);
  const mx = Math.min(m[0], n[0]);
  const x0 = mx - ANVIL.blastLen;
  w.events.emit('turret_blast', mx, (m[1] + n[1]) / 2, ANVIL.blastLen);
  heroBox(w, hb);
  const h = w.hero;
  if (hb.x1 > x0 && hb.x0 < mx && hb.y1 > ANVIL.blastY0 && hb.y0 < ANVIL.blastY1) {
    const cover = w.level.geo.some((g) => g.kind === 'solid' && g.y >= ANVIL.blastY0 && g.x1 < mx && h.x < g.x0 + 0.2 && h.y < g.y - 0.1);
    if (!cover) hurtHero(w, mx, 'blast', 7);
  }
}

function divers(w: World, a: AnvilX): void {
  let n = 0;
  for (const e of w.enemies) if (alive(e) && e.ek === 'diver') n++;
  const lo = D.bossX0 + 0.6;
  const hi = ANVIL.bodyX0 - 2.2;
  for (const dx of [-1.3, 1.3]) {
    if (n >= 3) break;
    const x = clamp(a.lamp.x + dx, lo, hi);
    const e = w.spawn({ k: 'diver', x }, -1);
    if (e) n++;
  }
  w.events.emit('divers_call', a.lamp.x, 0);
}

export function updateAnvil(w: World, dt: number): void {
  const s = L(w);
  const a = A(w);
  const R = rt(w);
  a.flash = Math.max(0, a.flash - dt * 6);
  a.cmdrT += dt;
  a.t += dt;
  if (a.state === 'off') {
    R.body.on = true;
    return;
  }
  if (a.state === 'dead') {
    a.over = Math.min(1, a.over + dt / ANVIL.overT);
    R.body.on = a.over < 0.5;
    if (s.phase === 'dawn') {
      s.dawnT += dt;
      s.dawn = clamp(s.dawnT / ANVIL.dawnT, 0, 1);
      if (s.dawn >= 1 && w.phase === 'play') w.win();
    }
    w.meter.on = false;
    return;
  }
  if (a.state === 'dying') {
    a.deathT += dt;
    a.smoke = 1;
    w.meter.on = true;
    w.meter.frac = 0;
    if (a.deathT >= ANVIL.dyingT) {
      go(w, a, 'dead');
      for (const e of w.enemies) {
        if (!e.active || e.state === 'dead') continue;
        w.events.emit('poof', e.x, e.y + e.h * 0.5);
        releaseEnemy(w, e);
      }
      for (const q of w.eshots) if (q.active && (q.kind === 'cannon' || q.kind === 'harpoon' || q.kind === 'dud')) q.active = false;
      w.clearArena();
      s.phase = 'dawn';
      s.dawnT = 0;
      w.events.emit('dawn', ANVIL.x, 4);
    }
    return;
  }
  w.meter.on = true;
  w.meter.frac = a.hp / a.maxHp;
  const sp = speed(a);
  const hatchUp = a.cmdr !== 'down';
  a.hatch = clamp(a.hatch + (hatchUp ? 1 : -1) * dt * 2.5, 0, 1);
  if (a.cmdr === 'bonk' && a.cmdrT > 0.5) a.cmdr = a.state === 'dazed' ? 'dazed' : 'down';
  if (a.half === 2 && a.state !== 'enter') {
    a.stormT -= dt;
    if (a.stormT <= 0) {
      a.stormT = ANVIL.stormEvery;
      const h = w.hero;
      const rod = (s.rods as RodX[]).find((r) => r.active && r.state === 'stand' && r.armed);
      startStrike(w, rod ? rod.x : clamp(h.x + clamp(h.vx * 0.4, -2, 2), D.bossX0, ANVIL.bodyX0));
    }
  }
  const onRoof = (): boolean => {
    const h = w.hero;
    return h.grounded && h.x > ANVIL.bodyX0 - 0.3 && h.y > ANVIL.bodyTop - 0.1;
  };
  switch (a.state) {
    case 'enter':
      a.barrels = -6 * (1 - clamp(a.t / ANVIL.enterT, 0, 1));
      if (a.t >= ANVIL.enterT) go(w, a, 'idle');
      break;
    case 'idle': {
      a.barrels += (0 - a.barrels) * Math.min(1, dt * 6);
      a.cmdr = a.cmdr === 'bonk' ? 'bonk' : 'down';
      a.lamp.on = false;
      if (onRoof()) {
        const h = w.hero;
        h.vx = -7;
        h.vy = 9;
        h.grounded = false;
        h.on = -1;
        w.events.emit('turret_shrug', h.x, h.y);
      }
      if (a.t >= ANVIL.idle[a.half - 1]) {
        let next = CYCLE[a.cycle % CYCLE.length] as AnvilX['state'];
        a.cycle++;
        if (next === 'light') {
          let n = 0;
          for (const e of w.enemies) if (alive(e) && e.ek === 'diver') n++;
          if (n >= 2) next = 'salvoTele';
        }
        go(w, a, next);
        if (next === 'salvoTele') w.events.emit('turret_raise', ANVIL.x + ANVIL.pivot[0], ANVIL.y + ANVIL.pivot[1], ANVIL.tele * sp);
        if (next === 'blastTele') {
          const m = muzzle(a, 0);
          w.events.emit('blast_warn', m[0] - ANVIL.blastLen, ANVIL.blastY0, m[0], ANVIL.tele * sp);
        }
        if (next === 'light') {
          a.cmdr = 'light';
          a.cmdrT = 0;
          a.lamp.on = true;
          a.lamp.t = 0;
          R.called = false;
          a.lamp.x = ANVIL.bodyX0 - 3;
          w.events.emit('hatch_open', ANVIL.x + ANVIL.cupola[0], ANVIL.y + ANVIL.cupola[1]);
        }
      }
      break;
    }
    case 'salvoTele':
      a.barrels = ANVIL.raise * clamp(a.t / (ANVIL.tele * sp), 0, 1);
      if (a.t >= ANVIL.tele * sp) {
        go(w, a, 'salvo');
        salvo(w, a);
      }
      break;
    case 'salvo':
      if (a.t >= ANVIL.salvoT * sp) {
        a.barrels += (0 - a.barrels) * Math.min(1, dt * 5);
        if (a.barrels < 3) go(w, a, 'idle');
      }
      break;
    case 'blastTele':
      a.barrels += (0 - a.barrels) * Math.min(1, dt * 10);
      if (a.t >= ANVIL.tele * sp) {
        a.barrels = 0;
        go(w, a, 'blast');
        blast(w, a);
      }
      break;
    case 'blast':
      if (a.t >= ANVIL.blastT) go(w, a, 'idle');
      break;
    case 'light': {
      const h = w.hero;
      const rest = 0.9;
      if (a.t < rest) {
        a.lamp.x += (clamp(h.x, D.bossX0 + 0.6, ANVIL.bodyX0 - 1.5) - a.lamp.x) * Math.min(1, dt * 5);
        a.lamp.t = 0;
      } else {
        if (a.lamp.t === 0) w.events.emit('light_rest', a.lamp.x, 0, ANVIL.lightRest);
        a.lamp.t = Math.min(1, a.lamp.t + dt / ANVIL.lightRest);
        if (a.lamp.t >= 1 && !R.called) {
          R.called = true;
          divers(w, a);
        }
      }
      if (a.t >= ANVIL.lightT) {
        a.lamp.on = false;
        a.cmdr = 'down';
        go(w, a, 'idle');
      }
      break;
    }
    case 'dazed': {
      a.dazeT -= dt;
      a.barrels += (ANVIL.droop - a.barrels) * Math.min(1, dt * 8);
      if (a.ramp && !R.ramp[0].on && Math.abs(a.barrels - ANVIL.droop) < 1) setRamp(w, a, true);
      if (a.cmdr !== 'bonk') a.cmdr = 'dazed';
      if (a.dazeT <= 0) {
        setRamp(w, a, false);
        a.cmdr = 'down';
        go(w, a, 'idle');
      }
      break;
    }
  }
}
