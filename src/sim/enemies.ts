import { BOOT, FEEL, FLAMER, GEO, GRENADIER, HEAVY, HOP, NEST, PARA, RIFLEMAN, RUSHER, SHIELD, ENEMY_BULLET } from '../data/defs';
import { clamp } from './core';
import { hurtHero, heroBox } from './hero';
import { spawnPickup } from './props';
import { damageBoss, bossBoxes } from './boss';
import type { Enemy, EnemyKind } from './types';
import type { World } from './world';
import { fireFrame, frameAt, handAt, muzzleAt } from './actorAtlas';
import { DUCK_Y } from './heroAtlas';
import { cast2BoxDx, firebombHit, flamerTank, initCast2, jetGuarded, updateCast2 } from './cast2';
import { initL3Enemy, updateL3Enemy, welderArmour } from './l3/cast';
import { damageL2, initL2Enemy, isL2Kind, updateL2Enemy } from './l2/cast';
import { frameV } from './l2/frame';

const box = { x0: 0, y0: 0, x1: 0, y1: 0 };
const ob = { x0: 0, y0: 0, x1: 0, y1: 0 };
const span = { x0: 0, x1: 0 };
const GRAV = 41.7;

export function initEnemy(w: World, e: Enemy, k: EnemyKind, x: number, y: number, hold: boolean, wave: number): void {
  e.active = true;
  e.id = w.newId();
  e.ek = k;
  e.kind = k;
  e.x = e.px = x;
  e.y = e.py = y;
  e.vx = e.vy = 0;
  e.face = x > w.hero.x ? -1 : 1;
  e.flash = 0;
  e.alpha = 1;
  e.hold = hold;
  e.wave = wave;
  e.src = null;
  e.state = 'walk';
  e.st = 0;
  e.deathT = 0;
  e.knock = 0;
  e.stagger = 0;
  e.burst = 0;
  e.burstT = 0;
  e.acts = 0;
  e.seen = false;
  e.dropIn = false;
  e.wasAir = false;
  e.shieldUp = true;
  e.dropT = 0;
  e.stunT = 0;
  e.hits = 0;
  e.perch = false;
  e.hover = 0;
  e.spin = 0;
  e.awayT = 0;
  e.hurtT = 0;
  e.dbl = false;
  e.hitIds[0] = e.hitIds[1] = e.hitIds[2] = 0;
  e.spanOn = -9;
  e.shotAt = -1;
  const sup = w.phys.supportY(x, y + 0.05);
  e.grounded = Math.abs(sup - y) < 0.08 && sup > GEO.waterY;
  e.on = e.grounded ? w.phys.surfAt(x, sup) : -1;
  if (e.grounded) e.y = e.py = sup;
  e.plat = e.on;
  e.windup = 0;
  e.animT = 0;
  e.phase = w.rng.next() * 6.28;
  e.baseX = x;
  switch (k) {
    case 'rifleman':
      e.hp = RIFLEMAN.hp;
      e.w = RIFLEMAN.w;
      e.h = RIFLEMAN.h;
      e.score = RIFLEMAN.score;
      e.cd = RIFLEMAN.firstDelay + w.rng.next() * 0.6;
      e.spot = w.rng.range(RIFLEMAN.rangeMin, RIFLEMAN.rangeMax);
      e.anim = 'walk';
      break;
    case 'rusher':
      e.hp = RUSHER.hp;
      e.w = RUSHER.w;
      e.h = RUSHER.h;
      e.score = RUSHER.score;
      e.anim = 'run';
      break;
    case 'shield':
      e.hp = SHIELD.hp;
      e.w = SHIELD.w;
      e.h = SHIELD.h;
      e.score = SHIELD.score;
      e.cd = 1.4 + w.rng.next();
      e.anim = 'walk';
      break;
    case 'grenadier':
      e.hp = GRENADIER.hp;
      e.w = GRENADIER.w;
      e.h = GRENADIER.h;
      e.score = GRENADIER.score;
      e.cd = GRENADIER.firstDelay + w.rng.next() * 0.8;
      e.anim = 'walk';
      break;
    case 'para':
      e.hp = PARA.hp;
      e.w = PARA.w;
      e.h = PARA.h;
      e.score = PARA.score;
      e.state = 'air';
      e.grounded = false;
      e.on = -1;
      e.burst = PARA.burst;
      e.cd = 0.9 + w.rng.next() * 0.9;
      e.anim = 'descend';
      break;
    case 'nest': {
      e.hp = NEST.hp;
      e.w = NEST.w;
      e.h = NEST.h;
      e.score = NEST.score;
      e.face = -1;
      e.cd = 0.8;
      e.anim = 'idle';
      e.state = 'idle';
      const ny = Math.max(0, w.phys.supportY(x, y + 0.05));
      e.y = e.py = ny;
      e.grounded = true;
      setNestSolid(w, e, true);
      break;
    }
    case 'sapper':
    case 'diver':
    case 'welder':
      initL3Enemy(w, e, k);
      break;
    case 'mortar':
    case 'pillbox':
      initL2Enemy(w, e);
      break;
    default:
      initCast2(w, e, k);
  }
  e.maxHp = e.hp;
}

function setNestSolid(w: World, e: Enemy, on: boolean): void {
  let s = w.nestSolids.find((n) => !n.on);
  if (on) {
    if (!s) {
      s = w.phys.addSurf('solid', 0, 0, 0, 0, true, false);
      w.nestSolids.push(s);
    }
    s.x0 = e.x - 0.9;
    s.x1 = e.x + 0.9;
    s.y0 = e.y;
    s.y = s.py = e.y + 1.2;
    s.on = true;
    e.solid = w.nestSolids.indexOf(s);
  } else {
    if (e.solid >= 0 && w.nestSolids[e.solid]) w.nestSolids[e.solid].on = false;
    e.solid = -1;
  }
}

export function releaseEnemy(w: World, e: Enemy): void {
  if (e.ek === 'nest' && e.state !== 'dead') setNestSolid(w, e, false);
  e.active = false;
}

export function alive(e: Enemy): boolean {
  return e.active && e.state !== 'dead' && e.state !== 'tumble';
}

export function enemyBox(e: Enemy, out: { x0: number; y0: number; x1: number; y1: number }): typeof out {
  if (e.ek === 'nest') {
    out.x0 = e.x - NEST.w / 2;
    out.x1 = e.x + NEST.w / 2;
    out.y0 = e.y;
    out.y1 = e.y + NEST.h;
  } else {
    const low = e.state === 'stun' || e.state === 'tumble' ? 0.6 : 1;
    const dx = cast2BoxDx(e);
    out.x0 = e.x + dx - e.w / 2;
    out.x1 = e.x + dx + e.w / 2;
    out.y0 = e.y;
    out.y1 = e.y + e.h * low;
  }
  return out;
}

export type DamageSrc = 'bullet' | 'pellet' | 'explosion' | 'kick' | 'arc';
export type KillHow = '' | 'hop' | 'punt' | 'ret' | 'water' | 'crush';

export function damageEnemy(w: World, e: Enemy, dmg: number, dirX: number, src: DamageSrc, knock: number, how: KillHow = ''): 'hit' | 'block' | 'none' | 'armour' {
  if (!alive(e)) return 'none';
  if (isL2Kind(e.ek)) return damageL2(w, e, dmg, dirX, src, how);
  if (e.ek === 'shield' && (src === 'bullet' || src === 'pellet') && e.shieldUp && e.state !== 'stagger' && e.state !== 'stun' && Math.sign(dirX) === -e.face) {
    if (src === 'pellet') {
      e.state = 'stagger';
      e.st = 0;
      e.shieldUp = false;
      e.vx = dirX * 2.5;
      e.setAnim('hurt');
      w.events.emit('stagger', e.x, e.y + 1.2, dirX);
    }
    return 'block';
  }
  if (jetGuarded(e)) return 'armour';
  if (src === 'explosion' && dmg <= 0) return 'none';
  if (e.ek === 'nest' && src === 'explosion') dmg *= NEST.explosiveMul;
  if (e.ek === 'heavy') {
    if (e.vent) dmg *= HEAVY.ventMul;
    else if (src === 'bullet' || src === 'pellet') dmg *= HEAVY.armour;
    knock *= 0.15;
  }
  if (e.ek === 'flamer' && flamerTank(w, e, dmg, dirX, src)) return 'hit';
  let armour = false;
  if (e.ek === 'flamer' && (src === 'bullet' || src === 'pellet' || src === 'arc') && !e.tank && Math.sign(dirX) === -e.face) {
    dmg *= src === 'arc' ? FLAMER.arcFront : FLAMER.front;
    armour = true;
  }
  if (e.ek === 'welder') {
    const d3 = welderArmour(e, dmg, dirX, src);
    armour = d3 < dmg;
    dmg = d3;
  }
  e.hp -= dmg;
  e.flash = 1;
  if (knock > 0 && e.ek !== 'nest' && e.state !== 'stun') {
    e.knock = dirX * knock;
    if (e.ek === 'shield') {
      if (e.state !== 'stagger') {
        e.state = 'stagger';
        e.st = 0;
      }
      e.shieldUp = false;
    }
  }
  if (e.hp <= 0) killEnemy(w, e, dirX, src, how);
  else if (e.ek !== 'nest' && e.state !== 'stun') e.hurtT = 0.16;
  return armour && alive(e) ? 'armour' : 'hit';
}

export function killEnemy(w: World, e: Enemy, dirX: number, src: DamageSrc, how: KillHow = ''): void {
  const inAir = e.state === 'air' || e.state === 'fall';
  e.wasAir = inAir;
  e.shotAt = (src === 'bullet' || src === 'pellet') && e.ek !== 'nest' ? w.elapsed : -1;
  e.shotTop = e.y + (e.ek === 'para' && e.state === 'air' ? HOP.canopyTop : e.h);
  e.shotX = e.x;
  e.state = 'dead';
  e.deathT = 0;
  e.flash = 1;
  e.dropIn = false;
  e.stunT = 0;
  e.bounces = 0;
  if (e.ek === 'nest') {
    setNestSolid(w, e, false);
    e.restartAnim('wreck');
    w.events.emit('wreck', e.x, e.y + 0.8, dirX, 0, 'nest');
  } else if (how === 'hop' && e.ek !== 'jetpack') {
    e.restartAnim('bonk');
    e.vx = 0;
    if (e.vy > 0) e.vy = 0;
  } else {
    e.restartAnim('death');
    const pop = src === 'explosion' ? 1.8 : 1;
    e.vx = (dirX >= 0 ? 1 : -1) * 3.2 * pop;
    e.vy = inAir ? 2 : 4.5 * pop;
    if (e.ek === 'heavy') {
      e.vx *= 0.25;
      e.vy = Math.min(e.vy, 2.5);
    } else if (e.ek === 'jetpack') {
      e.vx *= how === 'hop' ? 0.3 : 0.6;
      e.vy = how === 'hop' ? 0.5 : 1.5;
    }
    e.grounded = false;
    e.on = -1;
  }
  e.vx += frameV(w);
  const pts = (inAir || e.ek === 'para') && e.ek !== 'jetpack' ? PARA.score : e.score;
  if (how !== 'crush') w.addKill(pts, e.x, e.y + e.h + 0.2, how === 'hop' || e.dbl);
  w.events.emit('kill', e.x, e.y, dirX, inAir ? 1 : 0, e.ek);
  if (src === 'explosion') w.hitstop = Math.max(w.hitstop, FEEL.hitstopBig);
  const h = w.hero;
  if (how === '' && !h.grounded && !h.down) w.addChain(e.x, e.y + e.h);
  else if (how === 'ret') w.addChain(e.x, e.y + e.h);
}

export function stunEnemy(w: World, e: Enemy, t: number): void {
  if (!alive(e)) return;
  if (e.ek === 'nest') {
    e.stunT = Math.max(e.stunT, t);
    e.state = 'idle';
    e.burst = 0;
    e.setAnim('dazed');
    w.events.emit('stun', e.x, e.y + NEST.h, t);
    return;
  }
  if (e.state === 'air') return;
  e.state = 'stun';
  e.stunT = Math.max(e.stunT, t);
  e.shieldUp = false;
  e.vx *= 0.3;
  e.restartAnim('bonk');
  w.events.emit('stun', e.x, e.y + e.h, t);
}

export function launchBody(w: World, e: Enemy, dir: number): void {
  if (!alive(e) || e.ek === 'nest' || e.ek === 'heavy' || (e.ek === 'jetpack' && e.state === 'air')) return;
  e.state = 'tumble';
  e.st = 0;
  e.hits = BOOT.bodyHits;
  e.hitIds[0] = e.hitIds[1] = e.hitIds[2] = 0;
  e.vx = dir * BOOT.bodyVx + frameV(w);
  e.vy = BOOT.bodyVy;
  e.grounded = false;
  e.on = -1;
  e.dropT = 0.1;
  e.face = (dir > 0 ? -1 : 1) as 1 | -1;
  e.flash = 1;
  e.stunT = 0;
  e.spin = 0;
  e.bounces = 0;
  e.restartAnim('tumble');
  w.addKill(e.score, e.x, e.y + e.h + 0.2);
  w.events.emit('kill', e.x, e.y, dir, 0, e.ek);
}

export function enemyShot(w: World, x: number, y: number, face: number, aimAtHero: boolean, maxDeg = 35): void {
  const s = w.allocEShot();
  if (!s) return;
  const h = w.hero;
  let ang = 0;
  if (aimAtHero) {
    const tx = h.x;
    const ty = h.y + (h.crouch ? 0.55 : 0.95);
    const dx = (tx - x) * face;
    if (dx > 0.5) ang = clamp(Math.atan2(ty - y, dx), (-maxDeg * Math.PI) / 180, (maxDeg * Math.PI) / 180);
  }
  const sp = w.bulletSpeed;
  s.active = true;
  s.kind = 'bullet';
  s.x = s.px = x;
  s.y = s.py = y;
  s.vx = Math.cos(ang) * sp * face;
  s.vy = Math.sin(ang) * sp;
  s.r = ENEMY_BULLET.r;
  s.age = 0;
  s.life = ENEMY_BULLET.life * (7.5 / sp);
  s.gravity = 0;
  s.landed = false;
  s.radius = 0;
  s.rot = 0;
  s.dud = false;
  s.fuse = 0;
}

function rifleMuzzle(): [number, number] {
  const m = muzzleAt('rifleman.shoot', fireFrame('rifleman.shoot') ?? 3);
  return m ? [m[0], Math.max(m[1], DUCK_Y)] : [RIFLEMAN.muzzleDx, Math.max(RIFLEMAN.shotY, DUCK_Y)];
}

function lob(w: World, e: Enemy): void {
  const s = w.allocEShot();
  if (!s) return;
  const h = w.hero;
  const hand = handAt('grenadier.throw', fireFrame('grenadier.throw') ?? 3);
  const sx = e.x + e.face * (hand ? hand[0] : 0.3);
  const sy = e.y + (hand ? hand[1] : 1.35);
  const c = w.cam;
  const tx = clamp(h.x + h.vx * 0.35, c.x + 0.6, c.x + c.w - 0.6);
  const ty = Math.max(GEO.waterY, w.phys.supportY(tx, h.y + 0.3));
  const T = GRENADIER.flight + Math.abs(tx - sx) * 0.03;
  const g = 24;
  s.active = true;
  s.kind = 'grenade';
  s.x = s.px = sx;
  s.y = s.py = sy;
  s.vx = (tx - sx) / T;
  s.vy = (ty - sy + 0.5 * g * T * T) / T;
  s.gravity = g;
  s.r = GRENADIER.r;
  s.age = 0;
  s.life = 8;
  s.fuse = GRENADIER.fuse;
  s.landed = false;
  s.tx = tx;
  s.ty = ty;
  s.radius = GRENADIER.radius;
  s.rot = 0;
  s.dud = false;
  w.events.emit('enemy_throw', sx, sy);
}

export function physics(w: World, e: Enemy, dt: number, mayDrop: boolean): void {
  if (e.knock !== 0) {
    e.vx += e.knock;
    e.knock = 0;
  }
  if (e.grounded && e.vx !== 0) {
    const sf = e.on >= 0 ? w.phys.surfs[e.on] : null;
    if (sf && sf.kind !== 'solid') {
      e.sx0 = sf.x0;
      e.sx1 = sf.x1;
      e.spanOn = -9;
    } else if (e.spanOn !== e.on || Math.abs(e.spanY - e.y) > 0.01 || e.x < e.sx0 - 0.5 || e.x > e.sx1 + 0.5) {
      w.phys.walkSpan(e.x, e.y, span);
      e.sx0 = span.x0;
      e.sx1 = span.x1;
      e.spanOn = e.on;
      e.spanY = e.y;
    }
    const h = w.hero;
    const below = h.y < e.y - 0.5;
    const nx = e.x + e.vx * dt;
    const m = 0.3;
    if (nx < e.sx0 + m || nx > e.sx1 - m) {
      const edgeX = nx < e.sx0 + m ? e.sx0 - 0.6 : e.sx1 + 0.6;
      const land = w.phys.supportY(edgeX, e.y);
      const ok = mayDrop && below && land > GEO.waterY + 0.01 && e.y - land < 4;
      if (!ok) {
        const tx = clamp(e.x, e.sx0 + m, e.sx1 - m);
        e.vx = clamp((tx - e.x) / dt, -2.5, 2.5);
      }
    }
  }
  e.vy -= GRAV * dt;
  if (e.dropT > 0) e.dropT -= dt;
  const r = w.phys.move(e, dt, false, true);
  if (r.bounced >= 0) w.events.emit('bounce', e.x, e.y, 0, 0, e.ek);
  e.plat = e.on;
  if (r.landed && e.dropIn) {
    e.dropIn = false;
    w.events.emit('land', e.x, e.y, 6);
  }
}

export function faceHero(w: World, e: Enemy): void {
  e.face = w.hero.x >= e.x ? 1 : -1;
}

export function walkTo(e: Enemy, tx: number, speed: number, dt: number): boolean {
  const dx = tx - e.x;
  if (Math.abs(dx) > 0.25) {
    const want = Math.sign(dx) * speed;
    e.vx += (want - e.vx) * Math.min(1, dt * 10);
    return true;
  }
  e.vx *= Math.max(0, 1 - dt * 14);
  return false;
}

function rifleman(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  if (e.state === 'walk') {
    faceHero(w, e);
    let moving = false;
    if (!e.hold && e.grounded) {
      const side = e.x >= h.x ? 1 : -1;
      const want = Math.min(e.spot, w.engage);
      let tx = h.x + side * want;
      tx = clamp(tx, w.holdLo(1.4), w.holdHi(1.4));
      moving = walkTo(e, tx, RIFLEMAN.speed, dt);
    } else if (!e.grounded && e.dropIn) {
    } else e.vx *= Math.max(0, 1 - dt * 14);
    if (moving && Math.abs(e.vx) > 0.3) e.setAnim('walk');
    else e.setAnim(e.hurtT > 0 ? 'hurt' : 'idle');
    e.cd -= dt;
    if (e.cd <= 0 && e.grounded && Math.abs(h.x - e.x) <= w.engage + 0.8 && w.canAttack(e.x, e.y, e.h) && w.holdOk(e)) {
      e.state = 'aim';
      e.st = 0;
      e.vx = 0;
      e.restartAnim('shoot', RIFLEMAN.windup);
      const m = rifleMuzzle();
      w.events.emit('glint', e.x + e.face * m[0], e.y + m[1], e.face, RIFLEMAN.windup);
    }
  } else if (e.state === 'aim') {
    e.vx *= Math.max(0, 1 - dt * 14);
    e.st += dt;
    if (e.st >= RIFLEMAN.windup) {
      const m = rifleMuzzle();
      const mx = e.x + e.face * m[0];
      const my = e.y + m[1];
      enemyShot(w, mx, my, e.face, Math.abs(h.y - e.y) > 0.7);
      w.events.emit('eshot', mx, my, e.face, 0, 'rifle');
      e.state = 'recover';
      e.st = 0;
    }
  } else if (e.state === 'recover') {
    e.vx *= Math.max(0, 1 - dt * 14);
    e.st += dt;
    if (e.st >= RIFLEMAN.recover) {
      e.state = 'walk';
      faceHero(w, e);
      e.cd = w.rng.range(RIFLEMAN.cdMin, RIFLEMAN.cdMax);
    }
  }
  physics(w, e, dt, false);
}

function rusher(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  const dx = h.x - e.x;
  if (e.state === 'walk') {
    e.setAnim(e.hurtT > 0 ? 'hurt' : Math.abs(e.vx) > 0.5 ? 'run' : 'idle');
    if (!e.seen && w.inView(e.x, 0)) {
      e.seen = true;
      w.events.emit('rusher_yell', e.x, e.y + 1.2);
    }
    if (Math.sign(dx) !== e.face && Math.abs(dx) > 0.4) {
      e.state = 'skid';
      e.st = 0;
    } else if (Math.abs(dx) > 0.5) {
      e.vx += (e.face * RUSHER.speed - e.vx) * Math.min(1, dt * 8);
    } else e.vx *= Math.max(0, 1 - dt * 10);
    if (Math.abs(dx) <= RUSHER.reach + 0.15 && Math.abs(h.y - e.y) < 1.1 && !h.down && w.inView(e.x, 0.3) && w.phase === 'play') {
      e.state = 'aim';
      e.st = 0;
      e.restartAnim('attack', RUSHER.windup);
      w.events.emit('glint', e.x + e.face * 0.4, e.y + 1.4, e.face, RUSHER.windup);
    }
  } else if (e.state === 'aim') {
    e.st += dt;
    e.vx *= Math.max(0, 1 - dt * 9);
    if (e.st >= RUSHER.windup) {
      heroBox(w, box);
      const reachX0 = e.face > 0 ? e.x : e.x - RUSHER.reach - 0.2;
      const reachX1 = e.face > 0 ? e.x + RUSHER.reach + 0.2 : e.x;
      if (box.x1 > reachX0 && box.x0 < reachX1 && box.y0 < e.y + 1.4 && box.y1 > e.y + 0.2) hurtHero(w, e.x, 'shovel');
      w.events.emit('swing', e.x + e.face * 0.6, e.y + 0.9, e.face);
      e.state = 'recover';
      e.st = 0;
    }
  } else if (e.state === 'recover') {
    e.st += dt;
    e.vx *= Math.max(0, 1 - dt * 9);
    e.setAnim('idle');
    if (e.st >= RUSHER.recover) {
      e.state = 'walk';
      faceHero(w, e);
    }
  } else if (e.state === 'skid') {
    e.st += dt;
    e.vx *= Math.max(0, 1 - dt * 6);
    if (e.st >= RUSHER.turnDelay) {
      faceHero(w, e);
      e.state = 'walk';
    }
  }
  physics(w, e, dt, true);
}

function shield(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  const dx = h.x - e.x;
  if (e.state === 'walk') {
    e.shieldUp = true;
    faceHero(w, e);
    const hold = Math.min(SHIELD.hold, w.engage * 0.85);
    if (Math.abs(dx) > hold && e.grounded) {
      e.vx += (e.face * SHIELD.speed - e.vx) * Math.min(1, dt * 8);
      e.setAnim('walk');
    } else {
      e.vx *= Math.max(0, 1 - dt * 12);
      e.setAnim(e.hurtT > 0 ? 'hurt' : 'idle');
    }
    e.cd -= dt;
    if (e.cd <= 0 && Math.abs(dx) <= w.engage + 0.8 && w.canAttack(e.x, e.y, e.h)) {
      e.state = 'aim';
      e.st = 0;
      e.burst = 1;
      e.restartAnim('attack', SHIELD.fireAt);
      w.events.emit('glint', e.x + e.face * 0.7, e.y + Math.max(SHIELD.pistolY, DUCK_Y), e.face, SHIELD.fireAt);
    }
  } else if (e.state === 'aim') {
    e.st += dt;
    e.vx *= Math.max(0, 1 - dt * 12);
    e.shieldUp = e.st < 0.1;
    if (e.burst > 0 && e.st >= SHIELD.fireAt) {
      e.burst = 0;
      const mx = e.x + e.face * 0.75;
      const my = e.y + Math.max(SHIELD.pistolY, DUCK_Y);
      enemyShot(w, mx, my, e.face, Math.abs(h.y - e.y) > 0.7);
      w.events.emit('eshot', mx, my, e.face, 0, 'pistol');
    }
    if (e.st >= SHIELD.lowered) {
      e.state = 'walk';
      e.shieldUp = true;
      e.cd = SHIELD.cycle - SHIELD.lowered;
    }
  } else if (e.state === 'stagger') {
    e.st += dt;
    e.shieldUp = false;
    e.vx *= Math.max(0, 1 - dt * 6);
    e.setAnim('hurt');
    if (e.st >= (e.stagger > 0 ? e.stagger : SHIELD.stagger)) {
      e.state = 'walk';
      e.stagger = 0;
      e.shieldUp = true;
      e.cd = Math.max(e.cd, 0.6);
    }
  }
  physics(w, e, dt, true);
}

function grenadier(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  if (e.state === 'walk') {
    faceHero(w, e);
    let moving = false;
    if (!e.hold && e.grounded) {
      const side = e.x >= h.x ? 1 : -1;
      const tx = clamp(h.x + side * Math.min(6, w.engage), w.holdLo(1.4), w.holdHi(1.4));
      moving = walkTo(e, tx, RIFLEMAN.speed, dt);
    } else e.vx *= Math.max(0, 1 - dt * 12);
    e.setAnim(moving && Math.abs(e.vx) > 0.3 ? 'walk' : e.hurtT > 0 ? 'hurt' : 'idle');
    e.cd -= dt;
    const range = Math.min(GRENADIER.range, Math.max(w.engage, 4.5) + 1.5);
    if (e.cd <= 0 && e.grounded && Math.abs(h.x - e.x) <= range && Math.abs(h.x - e.x) > 0.6 && w.canAttack(e.x, e.y, e.h) && w.holdOk(e)) {
      e.state = 'aim';
      e.st = 0;
      e.restartAnim('throw', GRENADIER.windup);
      w.events.emit('glint', e.x, e.y + 1.6, e.face, GRENADIER.windup);
    }
  } else if (e.state === 'aim') {
    e.st += dt;
    e.vx *= Math.max(0, 1 - dt * 12);
    if (e.st >= GRENADIER.windup) {
      lob(w, e);
      e.state = 'recover';
      e.st = 0;
    }
  } else if (e.state === 'recover') {
    e.st += dt;
    if (e.st >= 0.5) {
      e.state = 'walk';
      faceHero(w, e);
      e.cd = GRENADIER.cycle - 0.5 - GRENADIER.windup;
    }
  }
  physics(w, e, dt, false);
}

function para(w: World, e: Enemy, dt: number): void {
  if (e.state === 'fall') {
    e.setAnim('fall');
    e.vy -= GRAV * dt;
    const r = w.phys.move(e, dt, false, true);
    if (e.grounded || r.bounced >= 0) {
      e.dbl = true;
      w.events.emit('land', e.x, e.y, 8);
      killEnemy(w, e, 1, 'kick', 'hop');
    }
    return;
  }
  if (e.state !== 'air') {
    rifleman(w, e, dt);
    return;
  }
  const h = w.hero;
  e.setAnim('descend');
  e.phase += dt * Math.PI * 2 * PARA.swayHz;
  const nx = e.baseX + Math.sin(e.phase) * PARA.sway * (e.perch ? 0.5 : 1);
  e.vx = (nx - e.x) / dt;
  e.x = nx;
  let fall = PARA.fall;
  if (e.perch) {
    const top = e.y + HOP.canopyTop;
    fall = top > e.hover + 1.2 ? 6 : top > e.hover ? 1.6 : 0.22;
  }
  e.vy = -fall;
  e.y -= fall * dt;
  e.face = h.x >= e.x ? 1 : -1;
  if (!e.perch && e.burst > 0 && e.y < w.camTop - 1.7 && e.y > w.cam.y + 1.0 && e.y - h.y < 5.2 && e.y + HOP.canopyTop > h.y + 0.5 && Math.abs(e.x - h.x) <= w.engage + 1) {
    e.cd -= dt;
    if (e.cd <= 0 && e.burst === PARA.burst && e.burstT === 0 && w.canAttack(e.x, e.y, e.h)) {
      e.burstT = PARA.windup;
      w.events.emit('glint', e.x + e.face * 0.6, e.y + 0.9, e.face, PARA.windup);
    }
    if (e.burstT > 0) {
      e.burstT -= dt;
      if (e.burstT <= 0) {
        const mx = e.x + e.face * 0.6;
        const my = e.y + 0.9;
        enemyShot(w, mx, my, e.face, true, 60);
        w.events.emit('eshot', mx, my, e.face, 0, 'smg');
        e.burst--;
        e.burstT = e.burst > 0 ? PARA.burstGap : 0;
        if (e.burst <= 0) e.burstT = 0;
      }
    }
  }
  const floor = w.phys.supportY(e.x, e.y + 0.01);
  if (e.y <= floor && floor > GEO.waterY + 0.01) {
    e.y = floor;
    e.vy = 0;
    e.vx = 0;
    e.grounded = true;
    e.on = w.phys.surfAt(e.x, floor);
    e.plat = e.on;
    e.ek = 'rifleman';
    e.kind = 'rifleman';
    e.state = 'walk';
    e.perch = false;
    e.score = RIFLEMAN.score;
    e.cd = 0.9;
    e.spot = w.rng.range(RIFLEMAN.rangeMin, RIFLEMAN.rangeMax);
    e.restartAnim('walk');
    w.events.emit('canopy', e.x, e.y, e.face);
  }
}

function nest(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  const dx = e.x - h.x;
  if (e.stunT > 0) {
    e.stunT -= dt;
    e.setAnim('dazed');
    e.state = 'idle';
    if (e.stunT <= 0) {
      e.stunT = 0;
      e.cd = Math.max(e.cd, 0.8);
      e.setAnim('idle');
    }
    return;
  }
  if (e.state === 'idle' || e.state === 'walk') {
    e.setAnim('idle');
    e.cd -= dt;
    if (e.cd <= 0 && dx > 0.5 && dx <= Math.max(w.engage, 5) + 1.5 && h.y < e.y + 1.4 && h.y > e.y - 2.5 && w.canAttack(e.x, e.y, NEST.h)) {
      e.state = 'aim';
      e.st = 0;
      const m = muzzleAt('nest.fire', 0);
      w.events.emit('glint', m ? e.x + e.face * m[0] : e.x + NEST.muzzleDx, e.y + Math.max(m ? m[1] : NEST.shotY, DUCK_Y), -1, NEST.windup);
    }
  } else if (e.state === 'aim') {
    e.st += dt;
    e.setAnim('idle');
    if (e.st >= NEST.windup) {
      e.state = 'recover';
      e.acts++;
      e.burst = NEST.burst;
      e.burstT = 0;
      e.st = 0;
    }
  } else if (e.state === 'recover') {
    e.st += dt;
    e.burstT -= dt;
    e.setAnim('fire');
    if (e.burst > 0 && e.burstT <= 0) {
      const m = muzzleAt('nest.fire', frameAt('nest.fire', e.animT, 0));
      const mx = m ? e.x + e.face * m[0] : e.x + NEST.muzzleDx;
      const my = e.y + Math.max(m ? m[1] : NEST.shotY, DUCK_Y);
      enemyShot(w, mx, my, -1, false);
      w.events.emit('eshot', mx, my, -1, 0, 'nest');
      e.burst--;
      e.burstT = NEST.gap;
    }
    if (e.burst <= 0 && e.burstT <= 0) {
      e.state = 'idle';
      e.cd = NEST.cycle - NEST.windup;
    }
  }
}

function stunned(w: World, e: Enemy, dt: number): void {
  e.stunT -= dt;
  e.shieldUp = false;
  e.setAnim('bonk');
  e.vx *= Math.max(0, 1 - dt * 8);
  physics(w, e, dt, false);
  if (e.stunT <= 0) {
    e.stunT = 0;
    e.state = 'walk';
    e.shieldUp = true;
    e.tank = false;
    e.cd = Math.max(e.cd, 0.5);
    faceHero(w, e);
    e.setAnim('idle');
  }
}

function tumble(w: World, e: Enemy, dt: number): void {
  e.st += dt;
  e.spin += dt * 16 * (e.vx >= 0 ? 1 : -1);
  e.setAnim('tumble');
  e.vy -= GRAV * 0.75 * dt;
  const r = w.phys.move(e, dt, false, true);
  const dir = e.vx >= 0 ? 1 : -1;
  if (e.hits > 0) {
    enemyBox(e, box);
    box.y1 = e.y + 1.0;
    for (const o of w.enemies) {
      if (o === e || !alive(o)) continue;
      if (o.id === e.hitIds[0] || o.id === e.hitIds[1] || o.id === e.hitIds[2]) continue;
      enemyBox(o, ob);
      if (ob.x1 < box.x0 || ob.x0 > box.x1 || ob.y1 < box.y0 || ob.y0 > box.y1) continue;
      e.hitIds[BOOT.bodyHits - e.hits] = o.id;
      e.hits--;
      w.events.emit('tumble_hit', (e.x + o.x) / 2, e.y + 0.6, dir);
      if (e.firebomb) {
        firebombHit(w, e);
        return;
      }
      w.addChain(o.x, o.y + o.h);
      if (damageEnemy(w, o, BOOT.bodyDmg, dir, 'kick', 0, 'punt') === 'hit' && alive(o)) stunEnemy(w, o, BOOT.bodyStun);
      if (e.hits <= 0) {
        e.vx *= 0.25;
        break;
      }
    }
    if (e.hits > 0) {
      const boxes = bossBoxes(w);
      for (const b of boxes) {
        if (!b.on || b.x1 < box.x0 || b.x0 > box.x1 || b.y1 < box.y0 || b.y0 > box.y1) continue;
        damageBoss(w, BOOT.bodyDmg, e.x, e.y + 0.6, -1);
        w.addChain(e.x, e.y + 1);
        e.hits = 0;
        if (e.firebomb) {
          firebombHit(w, e);
          return;
        }
        e.vx = -e.vx * 0.3;
        break;
      }
    }
    for (const p of w.props) {
      if (!p.active || p.dead || p.kind !== 'drum' || p.fuse >= 0) continue;
      if (Math.abs(p.x - e.x) < 0.7 && e.y < p.y + p.h && e.y + 1 > p.y) p.fuse = 0.05;
    }
  }
  if (r.hitWall) {
    e.vx = -e.vx * 0.25;
    e.hits = 0;
    if (e.firebomb) return firebombHit(w, e);
  }
  if (r.bounced >= 0) {
    if (e.bounces >= 1) restOn(e, r.bounced);
    e.bounces++;
  } else if (e.grounded) {
    if (e.firebomb) return firebombHit(w, e);
    if (e.bounces >= 1 || (e.st > 0.25 && Math.abs(e.vx) < 4)) {
      e.state = 'dead';
      e.deathT = 0.3;
      e.restartAnim('bonk');
      e.vx = 0;
    } else {
      e.bounces++;
      e.vy = 3.5;
      e.vx *= 0.55;
      e.grounded = false;
      e.on = -1;
      w.events.emit('land', e.x, e.y, 6, 0, e.ek);
    }
  }
  if (e.st > 2.5) {
    e.state = 'dead';
    e.deathT = 0.6;
  }
}

function restOn(e: Enemy, surf: number): void {
  e.vy = 0;
  e.grounded = true;
  e.on = surf;
}

function drown(w: World, e: Enemy): void {
  w.events.emit('splash', e.x, GEO.waterY, w.phys.waterAt(e.x) ? 1 : 0, 0, e.ek);
  if (alive(e)) {
    if (e.state === 'fall') e.dbl = true;
    killEnemy(w, e, 1, 'kick', 'water');
  }
  releaseEnemy(w, e);
}

const WALK_STILL = 0.25;

export function updateEnemies(w: World, dt: number): void {
  const c = w.cam;
  const h = w.hero;
  for (const e of w.enemies) {
    if (!e.active) continue;
    e.px = e.x;
    e.py = e.y;
    e.animT += dt;
    if (e.flash > 0) e.flash = Math.max(0, e.flash - dt / FEEL.flash);
    if (e.hurtT > 0) e.hurtT -= dt;
    if (e.state === 'dead') {
      e.deathT += dt;
      if (e.ek !== 'nest') {
        if (e.grounded && e.on >= 0) {
          const s = w.phys.surfs[e.on];
          if (!s.on || e.y > s.y + 0.05) {
            e.grounded = false;
            e.on = -1;
          }
        }
        e.vx *= Math.max(0, 1 - dt * (e.grounded ? 8 : 0.5));
        if (e.grounded && Math.abs(e.vx) < 0.15) e.vx = 0;
        e.vy -= GRAV * dt;
        const r = w.phys.move(e, dt, false, true);
        if (r.bounced >= 0) {
          if (e.bounces >= 1) restOn(e, r.bounced);
          e.bounces++;
        }
        const stay = e.anim === 'bonk' ? HOP.bonkTime : 1.0;
        if (e.deathT > stay) e.alpha = Math.max(0, 1 - (e.deathT - stay) / 0.5);
        if (e.deathT > stay + 0.55) e.active = false;
        if (e.y < GEO.waterY) {
          w.events.emit('splash', e.x, GEO.waterY, 1, 0, e.ek);
          e.active = false;
        }
      } else if (e.x < c.x - 6) e.active = false;
      continue;
    }
    if (e.state === 'tumble') {
      tumble(w, e, dt);
      if (e.y < GEO.waterY) drown(w, e);
      continue;
    }
    if (!e.seen && w.inView(e.x, 0)) e.seen = true;
    const a0 = e.anim;
    const t0 = e.animT;
    const x0 = e.x;
    if (e.state === 'stun' && e.ek !== 'nest') stunned(w, e, dt);
    else {
      switch (e.ek) {
        case 'rifleman':
          rifleman(w, e, dt);
          break;
        case 'rusher':
          rusher(w, e, dt);
          break;
        case 'shield':
          shield(w, e, dt);
          break;
        case 'grenadier':
          grenadier(w, e, dt);
          break;
        case 'para':
          para(w, e, dt);
          break;
        case 'nest':
          nest(w, e, dt);
          break;
        case 'sapper':
        case 'diver':
        case 'welder':
          updateL3Enemy(w, e, dt);
          break;
        case 'mortar':
        case 'pillbox':
          updateL2Enemy(w, e, dt);
          break;
        default:
          updateCast2(w, e, dt);
      }
    }
    if (!e.active) continue;
    if ((e.anim === 'walk' || e.anim === 'run') && (e.state as string) !== 'dead' && Math.abs(e.x - x0) < WALK_STILL * dt) {
      if (a0 === 'idle' || a0 === 'hurt') {
        e.anim = a0;
        e.animT = t0;
      } else e.setAnim(e.hurtT > 0 ? 'hurt' : 'idle');
    }
    if (e.y < GEO.waterY && !(e.ek === 'diver' && e.hover > 0)) {
      drown(w, e);
      continue;
    }
    const canTurn = e.ek !== 'nest' && e.state !== 'aim' && e.state !== 'air' && e.state !== 'stun' && e.state !== 'skid' && e.state !== 'fall' && e.state !== 'swing' && !(e.ek === 'heavy' && e.state === 'recover');
    if (canTurn && !h.down && Math.abs(h.x - e.x) > 0.6 && Math.sign(h.x - e.x) !== e.face) e.awayT += dt;
    else e.awayT = 0;
    if (e.awayT > 0.5 && e.state !== 'stagger') {
      faceHero(w, e);
      e.awayT = 0;
    }
    if (e.wave < 0 && (e.x < c.x - 7 || e.x > c.x + c.w + 22)) releaseEnemy(w, e);
  }
}

export function dropMedal(w: World, e: Enemy): void {
  spawnPickup(w, 'medal', e.x, e.y + e.h, -e.face * 0.8, 6.5);
}
