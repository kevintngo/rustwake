import { BOOT, HERO, HOP, NEST, ROCKET } from '../data/defs';
import { alive, damageEnemy, dropMedal, enemyBox, killEnemy, launchBody, stunEnemy } from './enemies';
import { puntProp } from './props';
import { kickDud, returnGrenade } from './shots';
import { hopCast2, hopRocket, kickCast2, kickRocket } from './cast2';
import { commanderTarget, stompCommander } from './boss';
import { hopHazard, kickHazards } from './hazards';
import { gunnerGuarded, gunnerOut, hopVehicle } from './vehicles';
import type { Enemy, EShot, Hazard, Prop, Vehicle } from './types';
import type { World } from './world';
import { hopL3, kickL3, kickL3Things } from './l3/cast';
import { hopL2, kickL2 } from './l2/cast';

const eb = { x0: 0, y0: 0, x1: 0, y1: 0 };

const tgt = { kind: 0, e: null as Enemy | null, p: null as Prop | null, z: null as Hazard | null, v: null as Vehicle | null, s: null as EShot | null, top: 0, x: 0 };
const K_NONE = 0;
const K_ENEMY = 1;
const K_PROP = 2;
const K_CMD = 3;
const K_HAZ = 4;
const K_VEH = 5;
const K_LATE = 6;
const K_ROCKET = 7;
const LATE_HOP = 0.2;

function stompable(e: Enemy, out: { top: number; hw: number }): boolean {
  if (!alive(e)) return false;
  if (e.ek === 'para' && e.state === 'air') {
    out.top = e.y + HOP.canopyTop;
    out.hw = HOP.canopyHalfW;
    return true;
  }
  if (e.state === 'fall') return false;
  if (e.ek === 'nest') {
    out.top = e.y + NEST.h;
    out.hw = NEST.w / 2;
    return true;
  }
  out.top = e.y + (e.state === 'stun' ? e.h * 0.8 : e.h);
  out.hw = e.w / 2;
  return true;
}
const st = { top: 0, hw: 0 };

export function findHop(w: World, fallV: number): boolean {
  const h = w.hero;
  tgt.kind = K_NONE;
  if (fallV >= HOP.minFall) return false;
  const feet = h.y;
  const prev = h.py;
  let best = -1e9;
  for (const e of w.enemies) {
    if (!stompable(e, st)) continue;
    if (Math.abs(h.x - e.x) > st.hw + HOP.sideGrace) continue;
    if (prev >= st.top - HOP.band && feet <= st.top + HOP.band && st.top > best) {
      best = st.top;
      tgt.kind = K_ENEMY;
      tgt.e = e;
      tgt.top = st.top;
      tgt.x = e.x;
    }
  }
  if (tgt.kind === K_NONE) {
    for (const e of w.enemies) {
      if (!e.active || e.state !== 'dead' || e.shotAt < 0 || w.elapsed - e.shotAt > LATE_HOP) continue;
      if (Math.abs(h.x - e.shotX) > e.w / 2 + HOP.sideGrace) continue;
      if (prev >= e.shotTop - HOP.band && feet <= e.shotTop + HOP.band && e.shotTop > best) {
        best = e.shotTop;
        tgt.kind = K_LATE;
        tgt.e = e;
        tgt.top = e.shotTop;
        tgt.x = e.shotX;
      }
    }
  }
  for (const p of w.props) {
    if (!p.active || p.dead || p.flying || p.kind === 'sandbags') continue;
    const top = p.y + p.h;
    if (Math.abs(h.x - p.x) > p.w / 2 + HOP.sideGrace) continue;
    if (prev >= top - HOP.band && feet <= top + HOP.band && top > best) {
      best = top;
      tgt.kind = K_PROP;
      tgt.p = p;
      tgt.top = top;
      tgt.x = p.x;
    }
  }
  const c = commanderTarget(w);
  if (c && Math.abs(h.x - c.x) <= c.hw + HOP.sideGrace && prev >= c.y - HOP.band && feet <= c.y + HOP.band && c.y > best) {
    tgt.kind = K_CMD;
    tgt.top = c.y;
    tgt.x = c.x;
    best = c.y;
  }
  const z = hopHazard(w, h.x, feet, prev, HOP.band, HOP.sideGrace, best);
  if (z) {
    tgt.kind = K_HAZ;
    tgt.z = z;
    tgt.top = z.y + z.h / 2;
    tgt.x = z.x;
    best = tgt.top;
  }
  const g = hopVehicle(w, h.x, feet, prev, HOP.band, HOP.sideGrace, best);
  if (g) {
    tgt.kind = K_VEH;
    tgt.v = g.v;
    tgt.top = g.top;
    tgt.x = g.x;
    best = g.top;
  }
  for (const r of w.eshots) {
    if (!r.active || r.kind !== 'rocket' || r.dud) continue;
    const top = r.y + ROCKET.r;
    if (Math.abs(h.x - r.x) > ROCKET.len / 2 + HOP.sideGrace) continue;
    if (prev >= top - HOP.band && feet <= top + HOP.band && top > best) {
      best = top;
      tgt.kind = K_ROCKET;
      tgt.s = r;
      tgt.top = top;
      tgt.x = r.x;
    }
  }
  return tgt.kind !== K_NONE;
}

export function findDiveHit(w: World): boolean {
  const h = w.hero;
  tgt.kind = K_NONE;
  const x0 = h.x - 0.35 + (h.face > 0 ? 0.2 : -0.2);
  const x1 = h.x + 0.35 + (h.face > 0 ? 0.2 : -0.2);
  const y0 = h.y - 0.1;
  const y1 = h.y + 0.95;
  for (const e of w.enemies) {
    if (!alive(e) || e.state === 'fall') continue;
    if (e.ek === 'para' && e.state === 'air') {
      eb.x0 = e.x - HOP.canopyHalfW;
      eb.x1 = e.x + HOP.canopyHalfW;
      eb.y0 = e.y;
      eb.y1 = e.y + HOP.canopyTop;
    } else enemyBox(e, eb);
    if (eb.x1 < x0 || eb.x0 > x1 || eb.y1 < y0 || eb.y0 > y1) continue;
    tgt.kind = K_ENEMY;
    tgt.e = e;
    tgt.top = Math.max(h.y, e.ek === 'para' && e.state === 'air' ? e.y + HOP.canopyTop : eb.y1);
    tgt.x = e.x;
    return true;
  }
  for (const p of w.props) {
    if (!p.active || p.dead || p.flying || p.kind === 'sandbags') continue;
    if (p.x + p.w / 2 < x0 || p.x - p.w / 2 > x1 || p.y + p.h < y0 || p.y > y1) continue;
    tgt.kind = K_PROP;
    tgt.p = p;
    tgt.top = Math.max(h.y, p.y + p.h);
    tgt.x = p.x;
    return true;
  }
  const c = commanderTarget(w);
  if (c && Math.abs(h.x - c.x) <= c.hw + 0.4 && y0 < c.y && y1 > c.y - 0.8) {
    tgt.kind = K_CMD;
    tgt.top = Math.max(h.y, c.y);
    tgt.x = c.x;
    return true;
  }
  return false;
}

export function doHop(w: World, held: boolean, dive: boolean): void {
  const h = w.hero;
  const tall = dive || held || h.jumpAgo < HOP.heldWindow;
  h.y = Math.max(h.y, tgt.top);
  h.vy = tall ? HOP.bounceHeld : HOP.bounce;
  h.grounded = false;
  h.on = -1;
  h.coyote = 0;
  h.cut = !tall;
  h.inv = Math.max(h.inv, HOP.inv);
  h.airBoot = true;
  h.diving = false;
  h.hopT = 0;
  h.squash = HERO.squash;
  h.airV0 = h.vy;
  h.apexH = -1;
  w.hitstop = Math.max(w.hitstop, HOP.hitstop);
  w.hopCount++;
  let kind = 'prop';
  if (tgt.kind === K_ENEMY && tgt.e) {
    const e = tgt.e;
    kind = e.ek;
    if (e.ek === 'para' && e.state === 'air') {
      e.state = 'fall';
      e.vy = 0;
      e.vx = 0;
      e.dbl = true;
      e.restartAnim('fall');
      w.events.emit('pop', e.x, e.y + HOP.canopyTop - 0.4);
      w.addChain(e.x, e.y + HOP.canopyTop);
    } else if (e.ek === 'nest') {
      damageEnemy(w, e, HOP.nestDmg, h.face, 'kick', 0, 'hop');
      if (alive(e)) stunEnemy(w, e, HOP.nestDaze);
      w.events.emit('bonk', e.x, tgt.top);
      w.addChain(e.x, tgt.top);
    } else if (hopL2(w, e, dive, tgt.top) || hopL3(w, e, tgt.top) || hopCast2(w, e, dive, tgt.top)) {
    } else if (e.ek === 'shield' && e.state !== 'stun') {
      damageEnemy(w, e, dive ? BOOT.diveDmg : HOP.shieldDmg, h.face, 'kick', 0, 'hop');
      if (alive(e)) stunEnemy(w, e, HOP.shieldStun);
      w.events.emit('bonk', e.x, tgt.top);
      w.addChain(e.x, tgt.top);
    } else {
      killEnemy(w, e, h.face, 'kick', 'hop');
      dropMedal(w, e);
      w.events.emit('bonk', e.x, tgt.top);
      w.addChain(e.x, tgt.top);
    }
  } else if (tgt.kind === K_LATE && tgt.e) {
    kind = tgt.e.ek;
    tgt.e.shotAt = -1;
    w.events.emit('bonk', tgt.x, tgt.top);
    w.addChain(tgt.x, tgt.top);
  } else if (tgt.kind === K_PROP && tgt.p) {
    kind = tgt.p.kind;
  } else if (tgt.kind === K_ROCKET && tgt.s) {
    kind = 'rocket';
    hopRocket(w, tgt.s);
    w.events.emit('bonk', tgt.x, tgt.top);
  } else if (tgt.kind === K_VEH && tgt.v) {
    kind = 'gunner';
    if (!gunnerGuarded(tgt.v)) gunnerOut(w, tgt.v, h.face, 'hop');
    w.events.emit('bonk', tgt.x, tgt.top);
    w.addChain(tgt.x, tgt.top);
  } else if (tgt.kind === K_HAZ && tgt.z) {
    kind = tgt.z.kind;
    w.events.emit('bonk', tgt.x, tgt.top);
  } else if (tgt.kind === K_CMD) {
    kind = 'commander';
    stompCommander(w);
    w.events.emit('bonk', tgt.x, tgt.top);
    w.addChain(tgt.x, tgt.top);
  }
  w.events.emit('hop', h.x, tgt.top, dive ? 1 : 0, 0, kind);
}

const kicked: number[] = [];

export function startSlide(): void {
  kicked.length = 0;
}

export function slideKicks(w: World): void {
  const h = w.hero;
  const f = h.face;
  const x0 = f > 0 ? h.x - 0.2 : h.x - BOOT.reach;
  const x1 = f > 0 ? h.x + BOOT.reach : h.x + 0.2;
  const y0 = h.y - 0.05;
  const y1 = h.y + BOOT.kickH;
  for (const e of w.enemies) {
    if (!alive(e) || e.state === 'air' || e.state === 'fall' || e.ek === 'nest') continue;
    if (kicked.includes(e.id)) continue;
    enemyBox(e, eb);
    if (eb.x1 < x0 || eb.x0 > x1 || eb.y1 < y0 || eb.y0 > y1) continue;
    kicked.push(e.id);
    w.puntCount++;
    if (kickL2(w, e, f) || kickL3(w, e, f) || kickCast2(w, e, f)) {
    } else if (e.ek === 'shield' && e.state !== 'stun') {
      e.state = 'stagger';
      e.st = 0;
      e.stagger = BOOT.shieldStagger;
      e.shieldUp = false;
      e.vx = f * 2;
      e.setAnim('hurt');
      w.events.emit('punt', e.x, e.y + 0.6, f, 0, 'shield');
      w.events.emit('stagger', e.x, e.y + 1.2, f);
    } else {
      w.events.emit('punt', e.x, e.y + 0.6, f, 0, e.ek);
      launchBody(w, e, f);
    }
  }
  for (const p of w.props) {
    if (!p.active || p.dead || p.flying || p.kind === 'sandbags') continue;
    const id = 1e6 + p.idx;
    if (kicked.includes(id)) continue;
    if (p.x + p.w / 2 < x0 || p.x - p.w / 2 > x1 || p.y + p.h < y0 || p.y > y1) continue;
    kicked.push(id);
    puntProp(w, p, f);
  }
  if (kickHazards(w, x0, x1, y0, y1, f)) w.puntCount++;
  kickL3Things(w, x0, x1, y0, y1, f);
  for (let i = 0; i < w.eshots.length; i++) {
    const s = w.eshots[i];
    if (!s.active) continue;
    if (s.kind === 'grenade') {
      const near = s.landed ? s.x > x0 - 0.15 && s.x < x1 + 0.15 && Math.abs(s.y - h.y) < 0.6 : Math.abs(s.x - h.x) < BOOT.grenadeReach + 0.3 && s.y - h.y < BOOT.grenadeReach && s.y > h.y - 0.3;
      if (near) {
        w.puntCount++;
        returnGrenade(w, s, f);
      }
    } else if (s.kind === 'dud') {
      if (s.x > x0 - 0.2 && s.x < x1 + 0.2 && Math.abs(s.y - h.y) < 0.7) {
        w.puntCount++;
        if (s.hp > 0) kickRocket(w, s, f);
        else kickDud(w, s, f);
      }
    } else if (s.kind === 'rocket' && !s.dud) {
      if (s.x + ROCKET.len / 2 > x0 - 0.1 && s.x - ROCKET.len / 2 < x1 + 0.1 && s.y - ROCKET.r < y1 && s.y + ROCKET.r > y0) kickRocket(w, s, f);
    }
  }
}

export function diveKicks(w: World): void {
  const h = w.hero;
  const f = h.face;
  const x0 = h.x - 0.4 + f * 0.2;
  const x1 = h.x + 0.4 + f * 0.2;
  const y0 = h.y - 0.15;
  const y1 = h.y + 1.0;
  for (const s of w.eshots) {
    if (!s.active) continue;
    if ((s.kind === 'rocket' && !s.dud) || (s.kind === 'dud' && s.hp > 0)) {
      const sy = s.kind === 'dud' ? s.y + 0.2 : s.y;
      if (s.x + ROCKET.len / 2 > x0 && s.x - ROCKET.len / 2 < x1 && sy - ROCKET.r < y1 && sy + ROCKET.r > y0) kickRocket(w, s, f);
    }
  }
}
