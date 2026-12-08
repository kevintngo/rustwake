import { BOOT } from '../../data/defs';
import { clamp, distBox } from '../core';
import { DUCK_Y } from '../heroAtlas';
import { alive, dropMedal, enemyBox, killEnemy, physics, type DamageSrc, type KillHow } from '../enemies';
import { explode } from '../shots';
import type { Surf } from '../geom';
import type { Enemy, EShot } from '../types';
import type { World } from '../world';
import { MORTAR, PILLBOX } from './defs';
import { lastBlast } from './frame';

const bodies = new WeakMap<Enemy, Surf>();
const eb = { x0: 0, y0: 0, x1: 0, y1: 0 };

export function isL2Kind(k: string): boolean {
  return k === 'mortar' || k === 'pillbox';
}

export function initL2Enemy(w: World, e: Enemy): void {
  e.aimAng = 0;
  e.sight = 0;
  e.spray = 0;
  e.tank = false;
  e.vent = false;
  e.spinT = 0;
  e.tankHp = 0;
  e.firebomb = false;
  e.stunT = 0;
  e.hold = true;
  if (e.ek === 'mortar') {
    e.hp = MORTAR.hp;
    e.w = MORTAR.w;
    e.h = MORTAR.h;
    e.score = 400;
    e.cd = 0.5;
    e.state = 'idle';
    e.anim = 'idle';
    e.burst = 0;
    return;
  }
  e.hp = PILLBOX.hp;
  e.w = PILLBOX.w;
  e.h = PILLBOX.h;
  e.score = 1200;
  e.cd = 1.0;
  e.state = 'idle';
  e.anim = 'idle';
  e.burst = 0;
  e.tankHp = 0;
  let s = bodies.get(e);
  if (!s) {
    s = w.phys.addSurf('solid', 0, 0, 0, 0, true, false);
    bodies.set(e, s);
  }
  s.x0 = e.x - PILLBOX.w / 2 + 0.12;
  s.x1 = e.x + PILLBOX.w / 2 - 0.12;
  s.y0 = e.y;
  s.y = s.py = e.y + PILLBOX.h;
  s.on = true;
}

function releaseL2(e: Enemy): void {
  const s = bodies.get(e);
  if (s) s.on = false;
}

function muzzle(e: Enemy, p: [number, number], out: { x: number; y: number }): { x: number; y: number } {
  out.x = e.x + e.face * p[0];
  out.y = e.y + p[1];
  return out;
}
const mp = { x: 0, y: 0 };

export function updateL2Enemy(w: World, e: Enemy, dt: number): void {
  if (e.ek === 'mortar') mortar(w, e, dt);
  else pillbox(w, e, dt);
}

function mortar(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  e.vx = 0;
  physics(w, e, dt, false);
  if (e.stunT > 0) {
    e.stunT -= dt;
    e.setAnim('bonk');
    if (e.stunT <= 0) {
      e.stunT = 0;
      e.setAnim('idle');
      e.cd = Math.max(e.cd, 0.8);
    }
    return;
  }
  if (e.state === 'aim') {
    e.st += dt;
    if (e.anim === 'load' && e.st >= MORTAR.loadT) {
      e.restartAnim('fire');
      lob(w, e);
    }
    if (e.st >= MORTAR.loadT + MORTAR.fireT) {
      e.state = 'idle';
      e.st = 0;
      e.cd = MORTAR.every - MORTAR.loadT - MORTAR.fireT;
      e.setAnim('idle');
    }
    return;
  }
  e.face = h.x >= e.x ? 1 : -1;
  e.setAnim(e.hurtT > 0 ? 'hurt' : 'idle');
  const dx = Math.abs(h.x - e.x);
  if (dx < MORTAR.minRange || dx > MORTAR.maxRange || h.down) return;
  e.cd -= dt;
  muzzle(e, MORTAR.muzzle, mp);
  if (e.cd <= 0 && w.canAttackAt(mp.x, mp.y) && w.inView(h.x, 0.5)) {
    e.state = 'aim';
    e.st = 0;
    e.restartAnim('load');
    w.events.emit('mortar_load', mp.x, mp.y, e.face);
  }
}

function lob(w: World, e: Enemy): void {
  const s = w.allocEShot();
  if (!s) return;
  const h = w.hero;
  muzzle(e, MORTAR.muzzle, mp);
  const c = w.cam;
  const T = MORTAR.lead;
  const fv = w.l2 ? w.l2.frameV : 0;
  const ride = h.ride ? fv : 0;
  let tx = h.x + ride * T + (h.ride ? 0 : clamp(h.vx, -3, 3) * 0.25);
  tx = clamp(tx, c.x + 0.8 + fv * T, c.x + c.w - 0.8 + fv * T);
  if (Math.abs(tx - e.x) < MORTAR.minRange) tx = e.x + e.face * MORTAR.minRange;
  const ty = Math.max(0, w.phys.supportY(tx, Math.max(h.y, 0) + 0.3));
  const g = MORTAR.shellG;
  e.burst++;
  s.active = true;
  s.kind = 'mortar';
  s.x = s.px = mp.x;
  s.y = s.py = mp.y;
  s.vx = (tx - mp.x) / T;
  s.vy = (ty - mp.y + 0.5 * g * T * T) / T;
  s.gravity = g;
  s.r = 0.2;
  s.age = 0;
  s.life = T + 0.5;
  s.fuse = T;
  s.landed = false;
  s.tx = tx;
  s.ty = ty;
  s.radius = MORTAR.radius;
  s.rot = Math.atan2(s.vy, s.vx);
  s.ang = s.rot;
  s.dud = e.burst % MORTAR.dudEvery === 0;
  s.hp = 0;
  s.owner = e.id;
  w.events.emit('mortar_fire', mp.x, mp.y, e.face);
  w.events.emit('shell_whistle', tx, ty, T);
  e.acts++;
}

function pillbox(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  e.vx = 0;
  e.vy = 0;
  e.grounded = true;
  const s = bodies.get(e);
  if (s) {
    s.x0 = e.x - PILLBOX.w / 2 + 0.12;
    s.x1 = e.x + PILLBOX.w / 2 - 0.12;
    s.on = true;
  }
  if (e.stunT > 0) {
    e.stunT -= dt;
    e.state = 'idle';
    e.burst = 0;
    e.setAnim(e.tankHp > 0 ? 'open' : 'idle');
    if (e.stunT <= 0) {
      e.stunT = 0;
      e.cd = Math.max(e.cd, 0.9);
    }
    return;
  }
  e.setAnim(e.tankHp > 0 ? 'open' : e.state === 'aim' ? 'fire' : 'idle');
  const front = (h.x - e.x) * e.face > PILLBOX.w / 2 - 0.2;
  if (e.state === 'aim') {
    e.st += dt;
    const k = Math.floor((e.st - PILLBOX.tele) / PILLBOX.gap);
    if (e.st >= PILLBOX.tele && e.burst > 0 && k >= PILLBOX.rounds - e.burst) {
      e.burst--;
      fireSlit(w, e);
    }
    if (e.burst <= 0 && e.st >= PILLBOX.tele + PILLBOX.rounds * PILLBOX.gap) {
      e.state = 'idle';
      e.st = 0;
      e.cd = PILLBOX.rest;
      e.acts++;
    }
    return;
  }
  if (!front || h.down) return;
  e.cd -= dt;
  muzzle(e, PILLBOX.muzzle, mp);
  if (e.cd <= 0 && Math.abs(h.x - e.x) < PILLBOX.reach && w.canAttackAt(mp.x, mp.y)) {
    e.state = 'aim';
    e.st = 0;
    e.burst = PILLBOX.rounds;
    e.restartAnim('fire');
    w.events.emit('pillbox_tele', mp.x, mp.y, e.face);
  }
}

function fireSlit(w: World, e: Enemy): void {
  const s = w.allocEShot();
  if (!s) return;
  muzzle(e, PILLBOX.muzzle, mp);
  const y = Math.max(e.y + PILLBOX.shotY, e.y + DUCK_Y + 0.04);
  const sp = w.bulletSpeed;
  s.active = true;
  s.kind = 'bullet';
  s.x = s.px = mp.x;
  s.y = s.py = y;
  s.vx = e.face * sp;
  s.vy = 0;
  s.r = 0.16;
  s.age = 0;
  s.life = PILLBOX.reach / sp + 0.4;
  s.gravity = 0;
  s.landed = false;
  s.radius = 0;
  s.rot = 0;
  s.dud = false;
  s.fuse = 0;
  w.events.emit('eshot', mp.x, y, e.face > 0 ? 0 : Math.PI, 0, 'pillbox');
}

export function damageL2(w: World, e: Enemy, dmg: number, dirX: number, src: DamageSrc, how: KillHow): 'hit' | 'block' | 'none' | 'armour' {
  if (!alive(e)) return 'none';
  if (src === 'explosion' && dmg <= 0) return 'none';
  const h = w.hero;
  if (e.ek === 'mortar') {
    const front = Math.sign(dirX) === -e.face;
    if ((src === 'bullet' || src === 'pellet') && front && h.y < e.y + 0.25 && Math.abs(h.x - e.x) > 1.0) return 'block';
    if ((src === 'bullet' || src === 'pellet') && e.acts === 0) return 'block';
  } else {
    if (src === 'kick') return 'none';
    const front = Math.sign(dirX) === -e.face;
    if ((src === 'bullet' || src === 'pellet' || src === 'arc') && front) return 'block';
    if (src === 'explosion') {
      const b = lastBlast;
      muzzle(e, PILLBOX.slit, mp);
      const near = b.on && Math.hypot(b.x - mp.x, b.y - mp.y) < PILLBOX.slitR;
      dmg *= near ? PILLBOX.slitMul : PILLBOX.blastMul;
      if (near) w.events.emit('slit_hit', mp.x, mp.y, e.face);
    }
  }
  e.hp -= dmg;
  e.flash = 1;
  if (e.hp <= 0) killL2(w, e, dirX, src, how);
  else e.hurtT = 0.16;
  return 'hit';
}

function killL2(w: World, e: Enemy, dirX: number, src: DamageSrc, how: KillHow): void {
  if (e.ek === 'pillbox') {
    e.hp = 0;
    e.state = 'dead';
    e.deathT = 0;
    e.flash = 1;
    e.restartAnim('wreck');
    e.vx = 0;
    e.vy = 0;
    const s = bodies.get(e);
    if (s) {
      s.y = s.py = e.y + PILLBOX.h * 0.62;
    }
    w.addKill(e.score, e.x, e.y + e.h + 0.3, how === 'hop');
    w.events.emit('kill', e.x, e.y, dirX, 0, 'pillbox');
    w.events.emit('wreck', e.x, e.y + 0.8, dirX, 0, 'pillbox');
    explode(w, e.x, e.y + 0.8, 1.6, 0, false, true, 'pillbox', '', 'vehicle');
    return;
  }
  killEnemy(w, e, dirX, src, how);
}

export function keepWrecks(w: World): void {
  const c = w.cam;
  for (const e of w.enemies) {
    if (!e.active || e.ek !== 'pillbox') continue;
    if (e.state === 'dead') {
      e.deathT = 0;
      e.alpha = 1;
      e.vx = 0;
      e.setAnim('wrecked');
      if (e.x < c.x - 8) {
        e.active = false;
        releaseL2(e);
      }
    } else if (e.x < c.x - 9) {
      e.active = false;
      releaseL2(e);
    }
  }
}

export function hopL2(w: World, e: Enemy, dive: boolean, top: number): boolean {
  if (!isL2Kind(e.ek)) return false;
  const h = w.hero;
  if (e.ek === 'mortar') {
    damageL2(w, e, dive ? BOOT.diveDmg : 2, h.face, 'kick', 'hop');
    if (alive(e)) {
      e.stunT = MORTAR.bonkT;
      e.state = 'idle';
      e.st = 0;
      e.restartAnim('bonk');
      w.events.emit('stun', e.x, e.y + e.h, MORTAR.bonkT);
    } else dropMedal(w, e);
    w.events.emit('bonk', e.x, top);
    w.addChain(e.x, top);
    return true;
  }
  muzzle(e, PILLBOX.hatch, mp);
  if (e.tankHp === 0) {
    e.tankHp = 1;
    e.hp = Math.min(e.hp, PILLBOX.hp * 0.5);
    e.stunT = PILLBOX.stun;
    e.flash = 1;
    e.state = 'idle';
    e.burst = 0;
    e.restartAnim('hatch');
    w.events.emit('hatch_pop', mp.x, mp.y, e.face);
    w.events.emit('stun', e.x, e.y + e.h, PILLBOX.stun);
  } else {
    killL2(w, e, h.face, 'kick', 'hop');
    dropMedal(w, e);
  }
  w.events.emit('bonk', mp.x, top);
  w.addChain(mp.x, top);
  return true;
}

export function kickL2(w: World, e: Enemy, dir: number): boolean {
  if (e.ek !== 'pillbox') return false;
  w.events.emit('spark', e.x - dir * 1.4, e.y + 0.4, -dir).surf = 'metal';
  return true;
}

export function updateL2Shot(w: World, s: EShot, dt: number): void {
  if (s.kind === 'mortar') mortarShell(w, s, dt);
}

function mortarShell(w: World, s: EShot, dt: number): void {
  if (s.landed) {
    s.fuse -= dt;
    if (w.stream.on && s.y < 0.05) s.x += w.roadV * dt;
    if (s.fuse <= 0) {
      w.events.emit('fizzle', s.x, s.y);
      s.active = false;
    }
    return;
  }
  if (s.hp > 0) {
    s.vy -= s.gravity * dt;
    s.x += s.vx * dt;
    s.y += s.vy * dt;
    s.rot += dt * 14;
    for (const e of w.enemies) {
      if (!alive(e)) continue;
      enemyBox(e, eb);
      if (distBox(s.x, s.y, eb.x0, eb.y0, eb.x1, eb.y1) < 0.35) {
        explode(w, s.x, s.y, MORTAR.radius, MORTAR.kickDmg, false, true, 'dud_return', 'punt');
        s.active = false;
        return;
      }
    }
    const floor = w.phys.supportY(s.x, s.py);
    if ((s.y <= floor && s.vy < 0) || s.age > 3 || !w.phys.clear(s.px, s.py, s.x, s.y)) {
      explode(w, s.x, Math.max(s.y, floor) + 0.1, MORTAR.radius, MORTAR.kickDmg, false, false, 'dud_return', 'punt');
      s.active = false;
    }
    return;
  }
  s.vy -= s.gravity * dt;
  s.x += s.vx * dt;
  s.y += s.vy * dt;
  s.rot = Math.atan2(s.vy, s.vx);
  s.ang = s.rot;
  s.fuse -= dt;
  if (s.fuse <= 0 || (s.y <= s.ty && s.vy < 0)) {
    if (s.dud) {
      s.x = s.tx;
      s.y = s.ty;
      s.vx = s.vy = 0;
      s.landed = true;
      s.fuse = MORTAR.dudLie;
      s.rot = 0;
      w.events.emit('dud', s.x, s.y, 0, 0, 'mortar');
    } else {
      explode(w, s.tx, s.ty + 0.15, s.radius, 0, true, false, 'mortar', '', 'shell');
      s.active = false;
    }
  }
}

export function kickL2Shells(w: World, x0: number, x1: number, y0: number, y1: number, dir: number): boolean {
  let any = false;
  for (const s of w.eshots) {
    if (!s.active || s.kind !== 'mortar' || !s.landed) continue;
    if (s.x < x0 - 0.2 || s.x > x1 + 0.2 || s.y < y0 - 0.4 || s.y > y1) continue;
    let tx = s.x + dir * 8;
    let ty = s.y + 0.8;
    for (const e of w.enemies) {
      if (!alive(e) || e.id !== s.owner) continue;
      tx = e.x;
      ty = e.y + 0.6;
    }
    const T = Math.max(0.3, Math.abs(tx - s.x) / MORTAR.kickV);
    const g = 16;
    s.landed = false;
    s.hp = 1;
    s.gravity = g;
    s.vx = (tx - s.x) / T;
    s.vy = (ty - s.y + 0.5 * g * T * T) / T;
    s.age = 0;
    s.y += 0.15;
    w.puntCount++;
    w.events.emit('punt', s.x, s.y, dir, 0, 'dud');
    any = true;
  }
  return any;
}

export function syncBodies(w: World): void {
  for (const e of w.enemies) {
    if (e.ek !== 'pillbox') continue;
    const s = bodies.get(e);
    if (s && !e.active) s.on = false;
  }
}
