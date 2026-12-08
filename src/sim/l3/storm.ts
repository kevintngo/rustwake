import { HERO } from '../../data/defs';
import { L3 as D } from '../../data/level3';
import { clamp } from '../core';
import { alive, damageEnemy } from '../enemies';
import { hurtHero } from '../hero';
import type { World } from '../world';
import { ROD, STORM, WELDER } from './defs';
import { L, heroOnSteel, liveAt, matAt, nid, rt, type RodX, type StrikeX } from './index';
import { anvilStrikePoint, barrelTip, rodArcs, strikeBarrels } from './anvil';
import type { StrikeTarget } from './types';

interface Cand {
  target: StrikeTarget;
  x: number;
  y: number;
  gy: number;
  x0: number;
  x1: number;
  ref: number;
}

const cand: Cand = { target: 'ground', x: 0, y: 0, gy: 0, x0: 0, x1: 0, ref: -1 };

function tallest(w: World, cx: number, reach: number): Cand | null {
  let best = -1e9;
  let found = false;
  const s = L(w);
  const take = (t: StrikeTarget, x: number, top: number, gy: number, x0: number, x1: number, ref: number): void => {
    if (Math.abs(x - cx) > reach || top <= best) return;
    best = top;
    found = true;
    cand.target = t;
    cand.x = x;
    cand.y = top;
    cand.gy = gy;
    cand.x0 = x0;
    cand.x1 = x1;
    cand.ref = ref;
  };
  for (const m of D.masts) take(m.kind === 'crane' ? 'crane' : 'mast', m.x, m.y + m.top, m.y, m.x0, m.x1, -1);
  s.rods.forEach((r, i) => {
    if (r.active && r.state === 'stand') take('rod', r.x, r.y + ROD.h, r.y, r.x - 0.2, r.x + 0.2, i);
  });
  for (const e of w.enemies) {
    if (!alive(e) || e.ek !== 'welder' || !e.grounded) continue;
    take('welder', e.x - e.face * 0.3, e.y + WELDER.bottleTop, e.y, e.x - 0.3, e.x + 0.3, e.id);
  }
  const tip = barrelTip(w);
  if (tip) take('barrels', tip[0], tip[1], 0, tip[0], tip[0], -1);
  return found ? cand : null;
}

function slot(w: World): StrikeX | null {
  for (const k of L(w).strikes as StrikeX[]) if (!k.active) return k;
  return null;
}

export function startStrike(w: World, cx: number): StrikeX | null {
  const k = slot(w);
  if (!k) return null;
  const h = w.hero;
  const t = tallest(w, cx, STORM.reach);
  k.active = true;
  k.id = nid(w);
  k.warn = STORM.warn;
  k.live = 0;
  k.col = false;
  k.hit = false;
  k.rod = false;
  k.ref = -1;
  const heroTop = h.y + HERO.h;
  const heroNear = Math.abs(h.x - cx) <= STORM.reach && heroOnSteel(w);
  if (t && !(heroNear && heroTop > t.y)) {
    k.target = t.target;
    k.x = t.x;
    k.y = t.y;
    k.gy = t.gy;
    k.ref = t.ref;
    k.rod = t.target === 'rod';
    if (k.rod) {
      const r = L(w).rods[t.ref] as RodX;
      if (r.armed && L(w).anvil.state !== 'off' && L(w).anvil.state !== 'dying' && L(w).anvil.state !== 'dead') k.target = 'turret';
    }
  } else if (heroNear) {
    k.target = 'hero';
    k.x = h.x;
    k.y = heroTop;
    k.gy = h.y;
  } else {
    k.target = 'ground';
    k.x = cx;
    k.gy = Math.max(0, w.phys.supportY(cx, h.y + 1));
    k.y = k.gy;
  }
  w.events.emit('strike_warn', k.x, k.y, STORM.warn, 0, k.target);
  return k;
}

export function startColumn(w: World, cx: number): StrikeX | null {
  const k = slot(w);
  if (!k) return null;
  const t = tallest(w, cx, STORM.reach);
  k.active = true;
  k.id = nid(w);
  k.warn = STORM.warn;
  k.live = 0;
  k.col = true;
  k.hit = false;
  k.rod = false;
  k.ref = -1;
  if (t && t.target === 'crane') {
    k.target = 'crane';
    k.x = t.x;
    k.y = t.y;
    k.gy = t.gy;
  } else {
    k.target = 'sea';
    k.x = cx;
    k.y = 0;
    k.gy = 0;
  }
  w.events.emit('strike_warn', k.x, k.y, STORM.warn, 1, k.target);
  return k;
}

export function liveRuns(w: World, x0: number, x1: number, y: number, t: number, src: 'strike' | 'torch', clip = false): void {
  const s = L(w);
  for (const r of D.runs) {
    if (r.mat !== 'steel' || Math.abs(r.y - y) > 0.15 || r.x1 < x0 - 0.05 || r.x0 > x1 + 0.05) continue;
    const a = clip ? Math.max(r.x0, x0) : r.x0;
    const b = clip ? Math.min(r.x1, x1) : r.x1;
    if (b - a < 0.05) continue;
    const old = s.plates.find((p) => Math.abs(p.x0 - a) < 0.01 && Math.abs(p.x1 - b) < 0.01 && p.y === r.y);
    if (old) {
      old.t = Math.max(old.t, t);
      old.src = src;
    } else s.plates.push({ x0: a, x1: b, y: r.y, t, src });
    w.events.emit('plate_live', a, r.y, b, t, src);
    for (const p of D.puddles) if (p.x >= a && p.x <= b && Math.abs(p.y - r.y) < 0.15) w.events.emit('puddle_live', p.x, p.y, p.w);
  }
}

function bolt(w: World, k: StrikeX): void {
  const s = L(w);
  const h = w.hero;
  s.flash = 1;
  let hitHero = 0;
  switch (k.target) {
    case 'hero': {
      if (heroOnSteel(w)) {
        if (hurtHero(w, h.x - h.face * 0.2, 'bolt', 3)) hitHero = 1;
        liveRuns(w, h.x, h.x, h.y, STORM.live, 'strike');
        k.x = h.x;
        k.y = h.y + HERO.h;
      } else {
        k.x = h.x;
        k.gy = Math.max(0, w.phys.supportY(h.x, h.y + 0.1));
        k.y = k.gy;
        if (matAt(k.x, k.gy) === 'steel') liveRuns(w, k.x, k.x, k.gy, STORM.live, 'strike');
      }
      break;
    }
    case 'mast':
    case 'crane': {
      const m = D.masts.find((q) => Math.abs(q.x - k.x) < 0.01);
      if (m && !k.col) liveRuns(w, m.x0, m.x1, m.y, STORM.live, 'strike');
      break;
    }
    case 'rod': {
      const r = s.rods[k.ref] as RodX | undefined;
      if (r && r.active && r.state === 'stand') liveRuns(w, r.x - 0.2, r.x + 0.2, r.y, STORM.live, 'strike');
      break;
    }
    case 'turret': {
      const r = s.rods[k.ref] as RodX | undefined;
      if (r && r.active && r.state === 'stand') {
        const p = anvilStrikePoint();
        w.events.emit('rod_arc', r.x, r.y + ROD.h, p[0], p[1]);
        rodArcs(w);
        r.state = 'lying';
        r.standing = false;
        r.armed = false;
        r.rot = Math.PI / 2;
        rt(w).rodHit++;
      }
      break;
    }
    case 'welder': {
      const e = w.enemies.find((q) => q.id === k.ref);
      if (e && alive(e)) {
        k.x = e.x - e.face * 0.3;
        k.y = e.y + WELDER.bottleTop;
        damageEnemy(w, e, STORM.enemyDmg, e.face, 'arc', 0);
        liveRuns(w, e.x - 0.3, e.x + 0.3, e.y, STORM.live, 'strike');
      }
      break;
    }
    case 'barrels':
      strikeBarrels(w);
      break;
    case 'ground':
      if (matAt(k.x, k.gy) === 'steel') liveRuns(w, k.x, k.x, k.gy, STORM.live, 'strike');
      break;
    case 'sea':
    case 'plane':
    case 'jet':
      break;
  }
  k.hit = hitHero > 0;
  w.events.emit('bolt_strike', k.x, k.y, hitHero, k.col ? 1 : 0, k.target);
  w.events.emit('thunder', k.x, k.y, STORM.thunderLag);
}

export function updateStorm(w: World, dt: number): void {
  const s = L(w);
  const h = w.hero;
  const R = rt(w);
  if (s.phase === 'docks' || s.phase === 'deck') {
    const z = D.storms.find((q) => !q.col && h.x >= q.x0 && h.x <= q.x1);
    if (z && !h.down) {
      if (!R.stormOn) {
        R.stormOn = true;
        s.stormNext = z.first;
      }
      s.storm = Math.min(1, s.storm + dt);
      s.stormNext -= dt;
      if (s.stormNext <= 0) {
        startStrike(w, h.x + clamp(h.vx * STORM.lead, -2, 2));
        s.stormNext = z.every;
      }
    } else {
      R.stormOn = false;
      s.storm = Math.max(0.35, s.storm - dt * 0.5);
    }
  }
  for (const k of s.strikes as StrikeX[]) {
    if (!k.active) continue;
    if (k.warn > 0) {
      if (k.target === 'hero') {
        k.x = h.x;
        k.y = h.y + HERO.h;
        k.gy = h.y;
      } else if (k.target === 'welder') {
        const e = w.enemies.find((q) => q.id === k.ref);
        if (e && alive(e)) {
          k.x = e.x - e.face * 0.3;
          k.y = e.y + WELDER.bottleTop;
          k.gy = e.y;
        } else {
          k.target = 'ground';
          k.y = k.gy;
        }
      } else if (k.target === 'barrels') {
        const tip = barrelTip(w);
        if (tip) {
          k.x = tip[0];
          k.y = tip[1];
        } else {
          k.target = 'ground';
          k.y = k.gy = 0;
        }
      } else if (k.target === 'rod' || k.target === 'turret') {
        const r = s.rods[k.ref] as RodX | undefined;
        if (!r || r.state !== 'stand') {
          k.target = 'ground';
          k.y = k.gy;
        }
      }
      k.warn -= dt;
      if (k.warn <= 0) {
        k.warn = 0;
        k.live = STORM.boltLife;
        bolt(w, k);
      }
    } else {
      k.live -= dt;
      if (k.live <= 0) k.active = false;
    }
  }
  for (let i = s.plates.length - 1; i >= 0; i--) {
    s.plates[i].t -= dt;
    if (s.plates[i].t <= 0) s.plates.splice(i, 1);
  }
  if (!s.plates.length) return;
  if (h.grounded && !h.down && matAt(h.x, h.y) === 'steel' && liveAt(w, h.x, h.y)) hurtHero(w, h.x - h.face * 0.3, 'live', 3);
  const enemyCd = R.enemyCd;
  for (const e of w.enemies) {
    if (!alive(e) || !e.grounded) continue;
    let cd = enemyCd.get(e.id) ?? 0;
    if (cd > 0) {
      cd -= dt;
      enemyCd.set(e.id, cd);
      continue;
    }
    if (matAt(e.x, e.y) !== 'steel') continue;
    const p = s.plates.find((q) => e.x >= q.x0 && e.x <= q.x1 && Math.abs(e.y - q.y) < 0.12);
    if (!p || (e.ek === 'welder' && p.src === 'torch')) continue;
    damageEnemy(w, e, STORM.enemyDmg, e.face, 'arc', 0);
    w.events.emit('zap', e.x, e.y + 0.8, 0, 0, e.ek);
    enemyCd.set(e.id, STORM.enemyCd);
  }
}

export function rodKick(w: World, x0: number, x1: number, y0: number, y1: number, f: number): boolean {
  const s = L(w);
  const h = w.hero;
  let any = false;
  for (const r of s.rods as RodX[]) {
    if (!r.active || r.state === 'fly') continue;
    if (r.x + 0.4 < x0 || r.x - 0.4 > x1 || r.y > y1 || r.y + (r.state === 'stand' ? ROD.h : 0.3) < y0) continue;
    if (Math.abs(r.y - h.y) > 0.6) continue;
    let tx = r.x + f * ROD.kickDist;
    if (s.phase === 'boss' || r.home > D.bossX0) tx = Math.min(tx, ROD.maxX);
    let tries = 0;
    while (tries < 40 && !w.phys.groundAt(tx, 0) && w.phys.staticSupportY(tx, r.y + 3) < 0) {
      tx -= f * 0.25;
      tries++;
    }
    const ty = Math.max(0, w.phys.staticSupportY(tx, r.y + 3));
    const T = ROD.flyT;
    const g = 20;
    r.state = 'fly';
    r.standing = false;
    r.armed = false;
    r.vx = (tx - r.x) / T;
    r.vy = (ty - r.y + 0.5 * g * T * T) / T;
    w.events.emit('punt', r.x, r.y + 0.5, f, 0, 'rod');
    w.events.emit('rod_kick', r.x, r.y, f, tx);
    w.puntCount++;
    any = true;
  }
  return any;
}

export function updateRods(w: World, dt: number): void {
  const s = L(w);
  for (const r of s.rods as RodX[]) {
    r.px = r.x;
    r.py = r.y;
    if (!r.active || r.state !== 'fly') continue;
    const g = 20;
    r.vy -= g * dt;
    r.x += r.vx * dt;
    r.y += r.vy * dt;
    r.rot += dt * 13 * Math.sign(r.vx || 1);
    const floor = w.phys.supportY(r.x, r.py + 0.05);
    if (r.y <= floor && r.vy < 0) {
      if (floor <= -0.25 && w.phys.pit(r.x)) {
        w.events.emit('splash', r.x, -0.3, 0, 0, 'rod');
        r.x = r.px = r.home;
        r.y = r.py = r.homeY;
        r.state = 'lying';
        r.rot = Math.PI / 2;
        continue;
      }
      r.y = floor;
      r.vx = r.vy = 0;
      r.rot = 0;
      r.state = 'stand';
      r.standing = true;
      r.armed = r.home > D.bossX0 && r.x >= ROD.besideX;
      w.events.emit('rod_stand', r.x, r.y, r.armed ? 1 : 0);
      w.events.emit('dud_thunk', r.x, r.y);
    }
  }
}
