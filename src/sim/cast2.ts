import { BOMBLET, BAZOOKA, BOSS, FLAMER, GEO, HEAVY, HERO, JETPACK, ROCKET, SNIPER } from '../data/defs';
import { clamp, distBox, segBox } from './core';
import { alive, enemyBox, faceHero, killEnemy, physics, stunEnemy, walkTo } from './enemies';
import { heroBox, hurtHero } from './hero';
import { DUCK_Y } from './heroAtlas';
import { fireFrame, frameAt, handAt, muzzleAt, ventAt } from './actorAtlas';
import { explode } from './shots';
import { spawnFirepatch } from './hazards';
import { bossBoxes, damageBoss } from './boss';
import type { Enemy, EShot, Shot } from './types';
import type { World } from './world';

const DEG = Math.PI / 180;
const JUMP_APEX = (HERO.launch * HERO.launch) / (2 * HERO.gravity);
const hb = { x0: 0, y0: 0, x1: 0, y1: 0 };
const eb = { x0: 0, y0: 0, x1: 0, y1: 0 };

export function initCast2(w: World, e: Enemy, k: Enemy['ek']): void {
  e.aimAng = 0;
  e.sight = 0;
  e.sightX = e.x;
  e.sightY = e.y;
  e.spray = 0;
  e.tank = false;
  e.vent = false;
  e.spinT = 0;
  e.firebomb = false;
  switch (k) {
    case 'bazooka':
      e.hp = BAZOOKA.hp;
      e.w = BAZOOKA.w;
      e.h = BAZOOKA.h;
      e.score = BAZOOKA.score;
      e.cd = BAZOOKA.firstDelay;
      e.spot = w.rng.range(BAZOOKA.rangeMin, BAZOOKA.rangeMax);
      e.anim = 'walk';
      break;
    case 'sniper':
      e.hp = SNIPER.hp;
      e.w = SNIPER.w;
      e.h = SNIPER.h;
      e.score = SNIPER.score;
      e.cd = SNIPER.firstDelay + w.rng.next() * 0.4;
      e.hold = true;
      e.state = 'idle';
      e.anim = 'idle';
      break;
    case 'flamer':
      e.hp = FLAMER.hp;
      e.w = FLAMER.w;
      e.h = FLAMER.h;
      e.score = FLAMER.score;
      e.tankHp = FLAMER.tankHp;
      e.spot = w.rng.range(2.2, 2.8);
      e.anim = 'walk';
      break;
    case 'jetpack': {
      e.hp = JETPACK.hp;
      e.w = JETPACK.w;
      e.h = JETPACK.h;
      e.score = JETPACK.score;
      e.state = 'air';
      e.hover = w.rng.range(JETPACK.hoverMin, JETPACK.hoverMax);
      e.cd = JETPACK.firstDelay + w.rng.next() * 0.6;
      e.burstT = 0;
      e.grounded = false;
      e.on = -1;
      e.plat = -1;
      const g = Math.max(GEO.waterY, w.phys.supportY(e.x, e.y + 0.05, false));
      if (e.y < g + 1) e.y = e.py = g + 1;
      e.anim = 'hover';
      break;
    }
    case 'heavy':
      e.hp = HEAVY.hp;
      e.w = HEAVY.w;
      e.h = HEAVY.h;
      e.score = HEAVY.score;
      e.cd = HEAVY.firstDelay + w.rng.next() * 0.5;
      e.spot = w.rng.range(HEAVY.rangeMin, HEAVY.rangeMax);
      e.anim = 'walk';
      break;
  }
}

export function cast2BoxDx(e: Enemy): number {
  return e.ek === 'jetpack' ? e.face * JETPACK.dx : 0;
}

function atPt(e: Enemy, p: [number, number] | undefined, dx: number, dy: number, out: { x: number; y: number }): { x: number; y: number } {
  out.x = e.x + e.face * (p ? p[0] : dx);
  out.y = e.y + (p ? p[1] : dy);
  return out;
}
const mp = { x: 0, y: 0 };

export function updateCast2(w: World, e: Enemy, dt: number): void {
  switch (e.ek) {
    case 'bazooka':
      bazooka(w, e, dt);
      break;
    case 'sniper':
      sniper(w, e, dt);
      break;
    case 'flamer':
      flamer(w, e, dt);
      break;
    case 'jetpack':
      jetpack(w, e, dt);
      break;
    case 'heavy':
      heavy(w, e, dt);
      break;
  }
}

const BAZ_FIRE = (): number => fireFrame('bazooka.fire') ?? 4;

function bazooka(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  if (e.state === 'walk') {
    faceHero(w, e);
    let moving = false;
    if (!e.hold && e.grounded) {
      const side = e.x >= h.x ? 1 : -1;
      let tx = clamp(h.x + side * Math.min(e.spot, w.engage), w.holdLo(1.4), w.holdHi(1.4));
      const b = w.boss;
      if (b.state !== 'off' && b.state !== 'dead' && b.state !== 'dying') tx = Math.min(tx, b.x - BOSS.len / 2 - 0.7);
      moving = walkTo(e, tx, BAZOOKA.speed, dt);
    } else e.vx *= Math.max(0, 1 - dt * 14);
    if (moving && Math.abs(e.vx) > 0.3) e.setAnim('walk');
    else e.setAnim(e.hurtT > 0 ? 'hurt' : 'idle');
    const seen = w.canAttack(e.x, e.y, e.h);
    if (seen) e.cd -= dt;
    const far = Math.abs(h.x - e.x);
    if (e.cd <= 0 && e.grounded && seen && w.holdOk(e) && far <= BAZOOKA.range && far >= BAZOOKA.near + 0.56 && Math.abs(bazookaTilt(w, e)) <= BAZOOKA.tilt * DEG) {
      e.state = 'aim';
      e.st = 0;
      e.vx = 0;
      e.restartAnim('fire', BAZOOKA.windup);
      atPt(e, muzzleAt('bazooka.fire', BAZ_FIRE()), 0.56, 0.93, mp);
      w.events.emit('glint', mp.x, mp.y, e.face, BAZOOKA.windup);
    }
  } else if (e.state === 'aim') {
    e.vx *= Math.max(0, 1 - dt * 14);
    e.st += dt;
    if (e.st >= BAZOOKA.windup) {
      atPt(e, muzzleAt('bazooka.fire', BAZ_FIRE()), 0.56, 0.93, mp);
      fireRocket(w, mp.x, mp.y, e.face, clamp(bazookaTilt(w, e), -BAZOOKA.tilt * DEG, BAZOOKA.tilt * DEG));
      e.acts++;
      e.state = 'recover';
      e.st = 0;
    }
  } else if (e.state === 'recover') {
    e.vx *= Math.max(0, 1 - dt * 14);
    e.st += dt;
    if (e.st >= BAZOOKA.recover) {
      e.state = 'walk';
      faceHero(w, e);
      e.cd = BAZOOKA.cycle - BAZOOKA.windup - BAZOOKA.recover + w.rng.next() * 0.4;
    }
  }
  physics(w, e, dt, false);
}

function bazookaTilt(w: World, e: Enemy): number {
  const h = w.hero;
  atPt(e, muzzleAt('bazooka.fire', BAZ_FIRE()), 0.56, 0.93, mp);
  return Math.atan2(h.y - e.y, Math.max(0.5, Math.abs(h.x - mp.x)));
}

function fireRocket(w: World, x: number, y: number, face: number, tilt: number): void {
  const s = w.allocEShot();
  if (!s) return;
  s.active = true;
  s.kind = 'rocket';
  s.x = s.px = x;
  s.y = s.py = y;
  s.vx = face * ROCKET.speed * Math.cos(tilt);
  s.vy = ROCKET.speed * Math.sin(tilt);
  s.ang = Math.atan2(s.vy, s.vx);
  s.rot = s.ang;
  s.hp = ROCKET.hp;
  s.r = ROCKET.r;
  s.age = 0;
  s.life = ROCKET.life;
  s.gravity = 0;
  s.landed = false;
  s.dud = false;
  s.radius = ROCKET.blast;
  s.fuse = 0;
  s.tx = x;
  s.ty = y;
  w.events.emit('rocket_fire', x, y, face);
}

export function rocketBox(s: EShot, out: { x0: number; y0: number; x1: number; y1: number }): typeof out {
  out.x0 = s.x - ROCKET.len / 2;
  out.x1 = s.x + ROCKET.len / 2;
  out.y0 = s.y - ROCKET.r;
  out.y1 = s.y + ROCKET.r;
  return out;
}

function rocketBurst(w: World, s: EShot, x: number, y: number, byHero: boolean): void {
  s.active = false;
  explode(w, x, y, ROCKET.blast, byHero ? 3 : 0, true, false, byHero ? 'popped' : 'rocket', byHero ? 'punt' : '', 'shell');
}

export function shootRocket(w: World, s: EShot, dir: number): void {
  const nx = s.x + Math.cos(s.ang) * (ROCKET.len / 2);
  const ny = s.y + Math.sin(s.ang) * (ROCKET.len / 2);
  w.events.emit('spark', nx, ny, -dir).surf = 'metal';
}

export function popRocket(w: World, s: EShot, byHero: boolean): void {
  if (!s.active) return;
  rocketBurst(w, s, s.x, s.y + (s.kind === 'dud' ? 0.2 : 0), byHero);
}

export function isShell(s: EShot): boolean {
  return s.active && ((s.kind === 'rocket' && !s.dud) || (s.kind === 'dud' && s.hp > 0));
}

function shellBlocked(w: World, x0: number, y0: number, x1: number, y1: number, own: boolean): number {
  const off: number[] = [];
  for (const z of w.hazards) {
    if (!z.active || z.kind !== 'sandbags' || z.surf < 0) continue;
    const s = w.phys.surfs[z.surf];
    if (!s.on || !s.blocksShots) continue;
    if (own || Math.min(y0, y1) > s.y - ROCKET.skim) {
      s.blocksShots = false;
      off.push(z.surf);
    }
  }
  const t = w.phys.shotBlocked(x0, y0, x1, y1);
  for (const i of off) w.phys.surfs[i].blocksShots = true;
  return t;
}

export function updateCast2Shot(w: World, s: EShot, dt: number): void {
  heroBox(w, hb);
  if (s.kind === 'rocket') {
    if (s.dud) {
      s.vy -= ROCKET.dudGravity * dt;
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      s.vx *= Math.max(0, 1 - dt * 2);
      const floor = w.phys.supportY(s.x, s.py);
      if (s.y <= floor && s.vy < 0) {
        if (floor <= GEO.waterY + 0.01 && w.phys.pit(s.x)) {
          w.events.emit('splash', s.x, GEO.waterY, 0, 0, 'rocket');
          w.events.emit('rocket_dud', s.x, GEO.waterY).surf = 'water';
          s.active = false;
          return;
        }
        s.kind = 'dud';
        s.x = s.tx = s.x;
        s.y = s.ty = floor;
        s.vx = s.vy = 0;
        s.landed = true;
        s.fuse = ROCKET.dudLie;
        s.rot = 0;
        w.events.emit('rocket_dud', s.x, s.y);
      }
      return;
    }
    s.x += s.vx * dt;
    s.y += s.vy * dt;
    if (distBox(s.x, s.y, hb.x0, hb.y0, hb.x1, hb.y1) < s.r + 0.1 && !w.hero.down) {
      rocketBurst(w, s, s.x, s.y, false);
      return;
    }
    const t = shellBlocked(w, s.px, s.py, s.x, s.y, s.age * ROCKET.speed < ROCKET.ownBags);
    if (t >= 0) {
      rocketBurst(w, s, s.px + (s.x - s.px) * t, s.py + (s.y - s.py) * t, false);
      return;
    }
    for (const b of bossBoxes(w)) {
      if (b.on && distBox(s.x, s.y, b.x0, b.y0, b.x1, b.y1) < s.r) {
        rocketBurst(w, s, s.x, s.y, false);
        return;
      }
    }
    const c = w.cam;
    if (s.age > s.life || s.x < c.x - 4 || s.x > c.x + c.w + 4) s.active = false;
    return;
  }
  if (s.kind === 'bomblet') {
    s.vy -= s.gravity * dt;
    s.x += s.vx * dt;
    s.y += s.vy * dt;
    s.rot += dt * 6;
    if (distBox(s.x, s.y, hb.x0, hb.y0, hb.x1, hb.y1) < s.r && !w.hero.down) {
      s.active = false;
      explode(w, s.x, s.y, s.radius, 0, true, false, 'bomblet', '', 'grenade');
      return;
    }
    const floor = bombletFloor(w, s.x, s.py);
    if (s.y <= floor && s.vy < 0) {
      s.active = false;
      if (floor <= GEO.waterY + 0.01 && w.phys.pit(s.x)) {
        w.events.emit('splash', s.x, GEO.waterY, 0, 0, 'bomblet');
        return;
      }
      const n0 = w.events.n;
      explode(w, s.x, floor + 0.1, s.radius, 0, true, false, 'bomblet', '', 'grenade');
      for (let i = n0; i < w.events.n; i++) {
        const ev = w.events.items[i];
        if (ev.type !== 'explode') continue;
        ev.sy = floor;
        ev.g = 1;
        break;
      }
      return;
    }
    if (s.age > s.life) s.active = false;
  }
}

function bombletFloor(w: World, x: number, y: number): number {
  const off: number[] = [];
  for (const z of w.hazards) {
    if (!z.active || z.kind !== 'spikes' || z.surf < 0) continue;
    const sf = w.phys.surfs[z.surf];
    if (!sf.on) continue;
    sf.on = false;
    off.push(z.surf);
  }
  const f = w.phys.supportY(x, y);
  for (const i of off) w.phys.surfs[i].on = true;
  return f;
}

export function hopRocket(w: World, s: EShot): void {
  s.dud = true;
  s.vy = 1.5;
  s.vx *= 0.25;
  s.gravity = ROCKET.dudGravity;
  w.addChain(s.x, s.y + 0.3);
}

export function kickRocket(w: World, s: EShot, dir: number): void {
  const k = w.allocShot();
  const x = s.x;
  const y = s.kind === 'dud' ? s.y + 0.45 : s.y;
  const sp = Math.hypot(s.vx, s.vy);
  const back = s.kind === 'rocket' && !s.dud && sp > 0.1 && Math.sign(s.vx) === -dir;
  const ux = back ? -s.vx / sp : dir;
  const uy = back ? -s.vy / sp : 0;
  s.active = false;
  if (!k) return;
  k.active = true;
  k.kind = 'rocket_back';
  k.ammo = 'launcher';
  k.x = k.px = x;
  k.y = k.py = y;
  k.vx = ux * ROCKET.backSpeed;
  k.vy = uy * ROCKET.backSpeed;
  k.dmg = ROCKET.backDmg;
  k.life = ROCKET.backLife;
  k.age = 0;
  k.rot = Math.atan2(uy, ux);
  k.gravity = 0;
  k.ret = false;
  k.bounces = 0;
  k.fuse = 0;
  k.knock = 0;
  w.puntCount++;
  w.events.emit('rocket_back', x, y, dir);
  w.events.emit('punt', x, y, dir, 0, 'rocket');
}

export function updateRocketBack(w: World, k: Shot, dt: number): void {
  k.x += k.vx * dt;
  k.y += k.vy * dt;
  let boom = false;
  let bx = k.x;
  const by = k.y;
  for (const e of w.enemies) {
    if (!alive(e)) continue;
    enemyBox(e, eb);
    if (distBox(k.x, k.y, eb.x0, eb.y0, eb.x1, eb.y1) < 0.2) {
      boom = true;
      break;
    }
  }
  let boss = false;
  if (!boom) {
    for (const b of bossBoxes(w)) {
      if (b.on && distBox(k.x, k.y, b.x0, b.y0, b.x1, b.y1) < 0.2) {
        boom = true;
        boss = true;
        break;
      }
    }
  }
  if (!boom) {
    for (const p of w.props) {
      if (!p.active || p.dead || p.kind === 'sandbags') continue;
      if (distBox(k.x, k.y, p.x - p.w / 2, p.y, p.x + p.w / 2, p.y + p.h) < 0.15) boom = true;
    }
  }
  if (!boom) {
    const t = shellBlocked(w, k.px, k.py, k.x, k.y, false);
    if (t >= 0) {
      boom = true;
      bx = k.px + (k.x - k.px) * t;
    }
  }
  if (boss) {
    damageBoss(w, ROCKET.bossDmg, bx, by, -2);
    const b = w.boss;
    if (b.state !== 'dying' && b.state !== 'dead') b.dazedT = Math.max(b.dazedT, ROCKET.bossDaze);
    w.addChain(bx, by + 0.6);
  }
  if (boom) {
    k.active = false;
    explode(w, bx, by, ROCKET.blast, ROCKET.backDmg, false, true, 'rocket_back', 'punt', 'shell', boss ? 0 : -1);
    return;
  }
  const c = w.cam;
  if (k.age > k.life || k.x < c.x - 3 || k.x > c.x + c.w + 3) k.active = false;
}

const sl = { x: 0, y: 0, t: 1, hero: false };

export function sniperGuarded(e: Enemy, fromY: number): boolean {
  return fromY < e.y - SNIPER.guard;
}

function sightLine(w: World, x: number, y: number, dx: number, dy: number): void {
  const R = SNIPER.range;
  const x1 = x + dx * R;
  const y1 = y + dy * R;
  let t = 1;
  const ts = w.phys.shotBlocked(x, y, x1, y1);
  if (ts >= 0) t = ts;
  const td = deckCross(w, x, y, x1, y1);
  if (td >= 0 && td < t) t = td;
  const c = w.cam;
  if (dx > 1e-6) t = Math.min(t, (c.x + c.w - x) / (dx * R));
  else if (dx < -1e-6) t = Math.min(t, (c.x - x) / (dx * R));
  if (dy < -1e-6) t = Math.min(t, (c.y - y) / (dy * R));
  else if (dy > 1e-6) t = Math.min(t, (w.camTop - y) / (dy * R));
  t = clamp(t, 0, 1);
  sl.hero = false;
  if (!w.hero.down) {
    heroBox(w, hb);
    const th = segBox(x, y, x1, y1, hb.x0, hb.y0, hb.x1, hb.y1);
    if (th >= 0 && th <= t) {
      t = th;
      sl.hero = true;
    }
  }
  sl.t = t;
  sl.x = x + (x1 - x) * t;
  sl.y = y + (y1 - y) * t;
}

function sniperClear(w: World, x: number, y: number): boolean {
  const h = w.hero;
  const tx = h.x;
  const ty = h.y + DUCK_Y;
  return w.phys.shotBlocked(x, y, tx, ty) < 0 && deckCross(w, x, y, tx, ty) < 0;
}

export function sniperMuzzle(e: Enemy, out: { x: number; y: number }): { x: number; y: number } {
  return atPt(e, muzzleAt('sniper.aim', frameAt('sniper.aim', e.animT, 0)), 0.82, 0.8, out);
}

export function deckCross(w: World, x0: number, y0: number, x1: number, y1: number): number {
  let best = -1;
  if (Math.abs(y1 - y0) < 1e-6) return -1;
  for (const s of w.phys.surfs) {
    if (!s.on || s.kind === 'solid' || s.kind === 'bouncer' || s.heroOnly) continue;
    for (const sy of [s.y, s.y - DECK_T]) {
      if ((sy - y0) * (sy - y1) >= 0) continue;
      const t = (sy - y0) / (y1 - y0);
      const x = x0 + (x1 - x0) * t;
      if (x < s.x0 || x > s.x1) continue;
      if (best < 0 || t < best) best = t;
    }
  }
  return best;
}

function sniper(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  e.vx = 0;
  atPt(e, muzzleAt('sniper.aim', frameAt('sniper.aim', e.animT, 0)), 0.82, 0.8, mp);
  if (e.state === 'idle' || e.state === 'walk') {
    e.state = 'idle';
    e.sight = 0;
    faceHero(w, e);
    e.setAnim(e.hurtT > 0 ? 'hurt' : 'idle');
    e.cd -= dt;
    const d = Math.hypot(h.x - e.x, h.y - e.y);
    if (e.cd <= 0 && d <= SNIPER.range && Math.abs(h.x - e.x) > 0.8 && w.canAttackAt(mp.x, mp.y) && sniperClear(w, mp.x, mp.y) && w.claimSpecial(e)) {
      e.state = 'aim';
      e.st = 0;
      e.sight = 1;
      e.setAnim('aim');
      atPt(e, muzzleAt('sniper.aim', 0), 0.82, 0.8, mp);
      e.aimAng = Math.atan2(h.y + DUCK_Y - mp.y, Math.abs(h.x - mp.x));
    }
  } else if (e.state === 'aim') {
    e.st += dt;
    e.setAnim('aim');
    const off = !w.inView(mp.x, 0.2) || mp.y < w.cam.y + 0.1 || mp.y > w.camTop - 0.1;
    if (off || (Math.sign(h.x - e.x) !== e.face && Math.abs(h.x - e.x) > 0.6)) {
      e.state = 'idle';
      e.sight = 0;
      e.cd = 0.6;
      faceHero(w, e);
      return physics(w, e, dt, false);
    }
    if (e.sight === 1) {
      const want = Math.atan2(h.y + DUCK_Y - mp.y, Math.max(0.2, Math.abs(h.x - mp.x)));
      const step = SNIPER.turn * dt;
      e.aimAng += clamp(want - e.aimAng, -step, step);
      if (e.st >= SNIPER.track) {
        e.sight = 2;
        e.st = 0;
        w.events.emit('sniper_lock', mp.x, mp.y, e.face);
      }
    } else if (e.st >= SNIPER.lock) {
      const dx = Math.cos(e.aimAng) * e.face;
      const dy = Math.sin(e.aimAng);
      sightLine(w, mp.x, mp.y, dx, dy);
      const len = Math.hypot(sl.x - mp.x, sl.y - mp.y);
      w.events.emit('sniper_fire', mp.x, mp.y, Math.atan2(dy, dx), len, String(Math.round(len * 100) / 100));
      e.acts++;
      if (sl.hero) hurtHero(w, mp.x, 'sniper');
      else w.events.emit('spark', sl.x, sl.y, -Math.sign(dx) || 1);
      e.restartAnim('fire');
      e.state = 'recover';
      e.st = 0;
      e.sight = 0;
    }
  } else if (e.state === 'recover') {
    e.st += dt;
    if (e.anim === 'fire' && e.animT > 0.6) e.setAnim('aim');
    if (e.st >= SNIPER.rest) {
      e.state = 'idle';
      e.cd = 0.4 + w.rng.next() * 0.4;
    }
  }
  if (e.sight) {
    sightLine(w, mp.x, mp.y, Math.cos(e.aimAng) * e.face, Math.sin(e.aimAng));
    e.sightX = sl.x;
    e.sightY = sl.y;
  } else {
    e.sightX = mp.x;
    e.sightY = mp.y;
  }
  physics(w, e, dt, false);
}

const nz = { x: 0, y: 0 };

function nozzle(e: Enemy): { x: number; y: number } {
  return atPt(e, muzzleAt('flamer.spray', frameAt('flamer.spray', e.animT, 0)), 0.7, 0.68, nz);
}

function flamer(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  const dx = h.x - e.x;
  if (e.state === 'walk') {
    e.spray = 0;
    faceHero(w, e);
    let moving = false;
    if (!e.hold && e.grounded) {
      const side = e.x >= h.x ? 1 : -1;
      const spot = w.specialNext(e) ? e.spot : Math.max(e.spot, FLAMER.reach + 0.6);
      const tx = clamp(h.x + side * spot, w.holdLo(1.0), w.holdHi(1.0));
      moving = walkTo(e, tx, FLAMER.speed, dt);
    } else e.vx *= Math.max(0, 1 - dt * 14);
    e.setAnim(moving && Math.abs(e.vx) > 0.3 ? 'walk' : e.hurtT > 0 ? 'hurt' : 'idle');
    if (Math.abs(dx) <= FLAMER.reach + 1.0 && Math.abs(h.y - e.y) < 1.2 && e.grounded && w.canAttack(e.x, e.y, e.h)) w.askSpecial(e);
    if (Math.abs(dx) <= FLAMER.reach && Math.abs(h.y - e.y) < 1.2 && e.grounded && w.canAttack(e.x, e.y, e.h) && w.claimSpecial(e)) {
      e.state = 'aim';
      e.st = 0;
      e.vx = 0;
      e.aimAng = 0;
      e.restartAnim('spray');
      nozzle(e);
      w.events.emit('glint', nz.x, nz.y, e.face, FLAMER.flare);
    }
  } else if (e.state === 'aim') {
    e.st += dt;
    closeIn(w, e, dt);
    e.setAnim('spray');
    e.spray = FLAMER.pilot;
    if (e.st >= FLAMER.flare) {
      e.state = 'swing';
      e.st = 0;
      nozzle(e);
      w.events.emit('flame_on', nz.x, nz.y, e.face, FLAMER.len);
      e.acts++;
    }
  } else if (e.state === 'swing') {
    e.st += dt;
    closeIn(w, e, dt);
    e.setAnim('spray');
    e.spray = Math.min(FLAMER.len, FLAMER.pilot + (FLAMER.len - FLAMER.pilot) * (e.st / 0.15));
    burnCone(w, e);
    if (e.st >= FLAMER.spray) {
      e.spray = 0;
      e.state = 'recover';
      e.st = 0;
      nozzle(e);
      w.events.emit('flame_off', nz.x, nz.y, e.face);
    }
  } else if (e.state === 'recover') {
    e.st += dt;
    e.spray = 0;
    e.vx *= Math.max(0, 1 - dt * 14);
    e.setAnim('idle');
    if (e.st >= FLAMER.rest) {
      e.state = 'walk';
      faceHero(w, e);
    }
  }
  physics(w, e, dt, false);
}

function closeIn(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  const gap = (h.x - e.x) * e.face;
  if (!e.hold && e.grounded && gap > 0.9 && Math.abs(h.y - e.y) < 1.2) walkTo(e, h.x - e.face * 0.9, FLAMER.close, dt);
  else e.vx *= Math.max(0, 1 - dt * 14);
}

function burnCone(w: World, e: Enemy): void {
  const h = w.hero;
  if (h.down) return;
  nozzle(e);
  heroBox(w, hb);
  const near = e.face > 0 ? hb.x0 : hb.x1;
  const far = e.face > 0 ? hb.x1 : hb.x0;
  const dNear = (near - nz.x) * e.face;
  const dFar = (far - nz.x) * e.face;
  if (dFar < 0 || dNear > e.spray) return;
  const d = clamp(dFar, 0, e.spray);
  const hh = FLAMER.coneY0 + ((FLAMER.coneY1 - FLAMER.coneY0) * d) / FLAMER.len;
  if (hb.y0 < nz.y + hh && hb.y1 > nz.y - hh) hurtHero(w, e.x, 'fire');
}

function tankBurst(w: World, e: Enemy, dir: number): void {
  const x = e.x - e.face * 0.3;
  const y = e.y + (e.state === 'tumble' ? 0.5 : 1.0);
  e.tank = false;
  e.firebomb = false;
  e.spray = 0;
  if (alive(e)) killEnemy(w, e, dir, 'explosion', 'punt');
  else {
    e.state = 'dead';
    e.deathT = 0.3;
    e.restartAnim('death');
  }
  w.events.emit('tank_burst', x, y, dir);
  explode(w, x, y, FLAMER.blast, FLAMER.blastDmg, true, true, 'fuel', 'punt', 'fuel');
  const fy = w.phys.supportY(x, y);
  if (fy > GEO.waterY + 0.01) spawnFirepatch(w, x, fy, FLAMER.blast);
}

export function flamerTank(w: World, e: Enemy, dmg: number, dirX: number, src: string): boolean {
  if (src === 'explosion') {
    tankBurst(w, e, dirX);
    return true;
  }
  if (src !== 'bullet' && src !== 'pellet' && src !== 'arc') return false;
  const behind = Math.sign(dirX) === e.face;
  if (!behind && !e.tank) return false;
  e.tankHp -= e.tank ? 99 : dmg;
  if (e.tankHp <= 0) {
    tankBurst(w, e, dirX);
    return true;
  }
  return false;
}

function jetpack(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  const c = w.cam;
  if (e.state === 'fall') {
    e.st += dt;
    e.setAnim('spin');
    e.spin += dt * 14 * (e.vx >= 0 ? 1 : -1);
    e.vy -= 9 * dt;
    e.x += e.vx * dt;
    e.y += e.vy * dt;
    const floor = w.phys.supportY(e.x, e.y + 0.3);
    if (e.st >= JETPACK.spinT || e.y <= floor + 0.2) {
      const dir = e.vx >= 0 ? 1 : -1;
      const bx = e.x;
      const by = e.y + JETPACK.h * 0.5;
      killEnemy(w, e, dir, 'kick', 'hop');
      w.events.emit('airburst', bx, by, dir);
      explode(w, bx, by, JETPACK.burst, JETPACK.burstDmg, false, false, 'air', 'punt', 'air');
    }
    return;
  }
  e.phase += dt;
  hoverBand(w, e, e.x, band);
  const g = band.below;
  const lo = band.lo;
  const hi = band.hi;
  const firm = band.solid;
  const tx = clamp(h.x + JETPACK.strafe * Math.sin(e.phase * 0.8 + e.id), c.x + 1.2, c.x + c.w - 1.2);
  let want = clamp((tx - e.x) * 2, -JETPACK.speed, JETPACK.speed);
  let need = NaN;
  if (Math.abs(want) > 0.05) {
    hoverBand(w, e, e.x + Math.sign(want) * JETPACK.look, band);
    if (e.y < band.lo - JETPACK.bob - 0.2 || e.y > band.hi + JETPACK.bob + 0.2 || (band.lo > band.hi && lo <= hi)) {
      want = 0;
      e.vx = 0;
      const a = Math.max(lo, band.lo);
      const b = Math.min(hi, band.hi);
      if (a <= b) need = clamp(e.y, a, b);
    }
  }
  const bob = JETPACK.bob * Math.sin(e.phase * Math.PI * 2 * JETPACK.bobHz);
  let ty = (Number.isFinite(need) ? need : lo <= hi ? clamp(g + e.hover, lo, hi) : firm ? lo : hi) + bob;
  if (e.st > 0) {
    e.st = Math.max(0, e.st - dt);
    ty = Math.min(ty, g + JUMP_APEX - JETPACK.dipPad - e.h);
    if (lo <= hi) ty = clamp(ty, lo - JETPACK.bob, hi + JETPACK.bob);
    e.vy = clamp((ty - e.y) * 14, -JETPACK.dipV, JETPACK.dipV);
  } else e.vy = clamp((ty - e.y) * 3, -3.5, 3.5);
  e.y += e.vy * dt;
  e.vx += (want - e.vx) * Math.min(1, dt * 4);
  e.x += e.vx * dt;
  if (Math.abs(h.x - e.x) > 0.3) e.face = h.x >= e.x ? 1 : -1;
  if (e.burstT > 0) {
    e.burstT -= dt;
    if (e.burstT <= 0) {
      e.burstT = 0;
      dropBomblet(w, e);
    }
  } else {
    e.cd -= dt;
    if (e.cd <= 0 && Math.abs(h.x - e.x) < 2.6 && e.y > h.y + 1.6 && w.canAttack(e.x, e.y, e.h) && w.claimSpecial(e)) {
      e.burstT = JETPACK.dropWindup;
      e.st = JETPACK.dip;
      e.restartAnim('drop', JETPACK.dropWindup);
      atPt(e, handAt('jetpack.drop', 3), 0.3, 0.4, mp);
      w.events.emit('glint', mp.x, mp.y, e.face, JETPACK.dropWindup);
      e.cd = JETPACK.cycle;
    }
  }
  if (e.anim === 'drop' && e.animT < 0.8) return;
  e.setAnim(e.hurtT > 0 ? 'hurt' : 'hover');
}

const band = { lo: 0, hi: 0, below: 0, solid: false };
const DECK_T = 0.25;

function hoverBand(w: World, e: Enemy, x: number, out: { lo: number; hi: number; below: number; solid?: boolean }): void {
  const half = JETPACK.w / 2 + Math.abs(JETPACK.dx) + 0.1;
  const feet = Math.max(e.y, GEO.waterY) + 0.5;
  let below = GEO.waterY;
  for (const sx of [x - half, x, x + half]) below = Math.max(below, w.phys.supportY(sx, feet));
  let solid = below <= GEO.waterY + 0.01;
  for (const s of w.phys.surfs) {
    if (!s.on || s.heroOnly || s.kind !== 'solid' || s.x1 < x - half || s.x0 > x + half || s.y0 >= feet) continue;
    if (s.y > below) below = s.y;
    if (s.y >= below - 0.01) solid = true;
  }
  out.below = below;
  out.solid = solid;
  out.lo = below + 0.5 + JETPACK.bob;
  let hi = w.camTop - 0.8 - e.h - JETPACK.bob;
  for (const s of w.phys.surfs) {
    if (!s.on || s.heroOnly || s.y <= below + 0.01) continue;
    if (s.x1 < x - half || s.x0 > x + half) continue;
    hi = Math.min(hi, (s.kind === 'solid' ? s.y0 : s.y - DECK_T) - 0.5 - e.h - JETPACK.bob);
  }
  out.hi = hi;
  if (out.lo > hi && out.lo - hi <= 0.15) out.lo = out.hi = (out.lo + hi) / 2;
}

function dropBomblet(w: World, e: Enemy): void {
  const s = w.allocEShot();
  if (!s) return;
  atPt(e, handAt('jetpack.drop', 3), 0.3, 0.4, mp);
  const vx = e.vx * 0.6;
  const g = BOMBLET.gravity;
  const floor = Math.max(GEO.waterY, bombletFloor(w, mp.x, mp.y));
  const T = Math.sqrt((2 * Math.max(0.1, mp.y - floor)) / g);
  s.active = true;
  s.kind = 'bomblet';
  s.owner = e.id;
  s.x = s.px = mp.x;
  s.y = s.py = mp.y;
  s.vx = vx;
  s.vy = 0;
  s.gravity = g;
  s.r = BOMBLET.r;
  s.radius = BOMBLET.radius;
  s.age = 0;
  s.life = BOMBLET.life;
  s.mark = mp.x + vx * T;
  s.tx = s.mark;
  s.ty = Math.max(GEO.waterY, bombletFloor(w, s.mark, mp.y));
  s.landed = false;
  s.dud = false;
  s.rot = 0;
  s.fuse = 0;
  w.events.emit('enemy_throw', mp.x, mp.y, 0, 0, 'bomblet');
  e.acts++;
}

function flamerGuarded(e: Enemy): boolean {
  return e.ek === 'flamer' && (e.acts === 0 || (e.acts === 1 && e.state === 'swing'));
}

export function jetGuarded(e: Enemy): boolean {
  return e.ek === 'jetpack' && e.acts === 0 && e.state === 'air';
}

function hopJetpack(w: World, e: Enemy, dir: number): void {
  e.state = 'fall';
  e.st = 0;
  e.burstT = 0;
  e.vx = dir * 2.6;
  e.vy = 1.2;
  e.spin = 0;
  e.dbl = true;
  e.restartAnim('spin');
  w.events.emit('jet_sputter', e.x, e.y + 0.6, dir);
}

function heavyMuzzle(e: Enemy, key: string): { x: number; y: number } {
  return atPt(e, muzzleAt(key, frameAt(key, e.animT, 0)), 1.07, 0.94, mp);
}

function heavy(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  if (e.state === 'walk') {
    e.vent = false;
    e.spinT = 0;
    faceHero(w, e);
    let moving = false;
    if (!e.hold && e.grounded) {
      const side = e.x >= h.x ? 1 : -1;
      const tx = clamp(h.x + side * Math.min(e.spot, w.engage), w.holdLo(1.6), w.holdHi(1.6));
      moving = walkTo(e, tx, HEAVY.speed, dt);
    } else e.vx *= Math.max(0, 1 - dt * 14);
    e.setAnim(moving && Math.abs(e.vx) > 0.2 ? 'walk' : e.hurtT > 0 ? 'hurt' : 'idle');
    e.cd -= dt;
    if (e.cd <= 0 && e.grounded && Math.abs(h.x - e.x) <= w.engage + 0.8 && w.canAttack(e.x, e.y, e.h) && w.holdOk(e) && w.claimSpecial(e)) {
      e.state = 'aim';
      e.st = 0;
      e.vx = 0;
      e.restartAnim('spinup');
      heavyMuzzle(e, 'heavy.spinup');
      w.events.emit('glint', mp.x, mp.y, e.face, HEAVY.spinup);
      w.events.emit('heavy_spinup', mp.x, mp.y, e.face, HEAVY.spinup);
    }
  } else if (e.state === 'aim') {
    e.st += dt;
    e.vx *= Math.max(0, 1 - dt * 14);
    e.spinT = Math.min(1, e.st / HEAVY.spinup);
    if (e.st >= HEAVY.spinup) {
      e.state = 'swing';
      e.st = 0;
      e.burstT = 0;
      e.restartAnim('fire');
      heavyMuzzle(e, 'heavy.fire');
      const base = Math.atan2(h.y + DUCK_Y + HEAVY.duckPad - mp.y, Math.max(0.5, Math.abs(h.x - mp.x)));
      e.aimAng = clamp(base, -HEAVY.sweep * DEG, HEAVY.sweep * DEG);
      w.events.emit('heavy_fire', mp.x, mp.y, e.face, HEAVY.stream);
      e.acts++;
    }
  } else if (e.state === 'swing') {
    e.st += dt;
    e.vx = 0;
    e.spinT = 1;
    e.setAnim('fire');
    e.aimAng = clamp(e.aimAng + 8 * DEG * dt, -HEAVY.sweep * DEG, HEAVY.sweep * DEG);
    e.burstT -= dt;
    if (e.burstT <= 0) {
      e.burstT += 1 / HEAVY.rate;
      heavyRound(w, e);
    }
    if (e.st >= HEAVY.stream) {
      e.state = 'recover';
      e.st = 0;
      e.vent = true;
      e.spinT = 0;
      e.restartAnim('vent');
      const v = ventAt('heavy.vent', 0);
      atPt(e, v, 0.88, 0.23, mp);
      w.events.emit('heavy_vent', mp.x, mp.y, e.face, HEAVY.vent);
    }
  } else if (e.state === 'recover') {
    e.st += dt;
    e.vx *= Math.max(0, 1 - dt * 14);
    e.vent = true;
    e.setAnim('vent');
    if (e.st >= HEAVY.vent) {
      e.vent = false;
      e.state = 'walk';
      faceHero(w, e);
      e.cd = HEAVY.rest + w.rng.next() * 0.5;
    }
  } else if (e.state === 'stagger') {
    e.st += dt;
    e.vent = false;
    e.spinT = 0;
    e.vx *= Math.max(0, 1 - dt * 8);
    e.setAnim('bonk');
    if (e.st >= HEAVY.stagger) {
      e.state = 'walk';
      faceHero(w, e);
      e.cd = Math.max(e.cd, 1.0);
    }
  }
  physics(w, e, dt, false);
}

function heavyRound(w: World, e: Enemy): void {
  const s = w.allocEShot();
  if (!s) return;
  heavyMuzzle(e, 'heavy.fire');
  const sp = w.bulletSpeed * 1.25;
  s.active = true;
  s.kind = 'tracer';
  s.x = s.px = mp.x;
  s.y = s.py = mp.y;
  s.vx = Math.cos(e.aimAng) * sp * e.face;
  s.vy = Math.sin(e.aimAng) * sp;
  s.ang = Math.atan2(s.vy, s.vx);
  s.rot = s.ang;
  s.r = 0.16;
  s.age = 0;
  s.life = 10 / sp + 0.3;
  s.fuse = 0;
  s.dud = false;
  s.landed = false;
  s.gravity = 0;
  s.radius = 0;
  w.events.emit('eshot', mp.x, mp.y, s.ang, 0, 'tracer');
}

function staggerHeavy(w: World, e: Enemy, dir: number): void {
  if (!alive(e)) return;
  const was = e.state;
  e.state = 'stagger';
  e.st = 0;
  e.vent = false;
  e.spinT = 0;
  e.vx = dir * 0.8;
  e.restartAnim('bonk');
  w.events.emit('stagger', e.x, e.y + HEAVY.h * 0.6, dir, was === 'aim' ? 1 : 0, 'heavy');
}

export function hopCast2(w: World, e: Enemy, dive: boolean, top: number): boolean {
  const h = w.hero;
  if (e.ek === 'jetpack' && jetGuarded(e)) {
    w.events.emit('spark', e.x, top, h.face).surf = 'metal';
    w.events.emit('bonk', e.x, top);
    return true;
  }
  if (e.ek === 'jetpack') {
    hopJetpack(w, e, h.face);
    w.events.emit('bonk', e.x, top);
    w.addChain(e.x, top);
    return true;
  }
  if (e.ek === 'heavy') {
    const spinning = e.state === 'aim';
    e.hp -= HEAVY.hopDmg * (e.vent ? HEAVY.ventMul : 1);
    e.flash = 1;
    if (e.hp <= 0) killEnemy(w, e, h.face, 'kick', 'hop');
    else staggerHeavy(w, e, h.face);
    if (spinning) w.events.emit('interrupt', e.x, top, h.face, 0, 'heavy');
    w.events.emit('bonk', e.x, top);
    w.addChain(e.x, top);
    return true;
  }
  if (e.ek === 'flamer' && flamerGuarded(e)) {
    w.events.emit('spark', e.x, top, h.face).surf = 'metal';
    w.events.emit('bonk', e.x, top);
    return true;
  }
  if (e.ek === 'flamer') {
    if (e.state === 'stun') killEnemy(w, e, h.face, 'kick', 'hop');
    else {
      e.hp -= dive ? Math.max(FLAMER.hopDmg, 4) : FLAMER.hopDmg;
      e.flash = 1;
      e.spray = 0;
      if (e.hp <= 0) killEnemy(w, e, h.face, 'kick', 'hop');
      else {
        stunEnemy(w, e, FLAMER.hopStun);
        e.tank = true;
      }
    }
    w.events.emit('bonk', e.x, top);
    w.addChain(e.x, top);
    return true;
  }
  return false;
}

export function kickCast2(w: World, e: Enemy, dir: number): boolean {
  if (e.ek === 'heavy') {
    w.events.emit('punt', e.x, e.y + 0.6, dir, 0, 'heavy');
    staggerHeavy(w, e, dir);
    return true;
  }
  if (e.ek === 'flamer' && e.state === 'stun') e.firebomb = true;
  else if (e.ek === 'flamer' && dir === -e.face) {
    w.events.emit('punt', e.x, e.y + 0.6, dir, 0, 'flamer');
    w.events.emit('spark', e.x - e.face * 0.4, e.y + 0.5, -dir).surf = 'metal';
    e.knock = dir * 2.5;
    return true;
  }
  return false;
}

export function firebombHit(w: World, e: Enemy): void {
  if (!e.firebomb) return;
  tankBurst(w, e, e.vx >= 0 ? 1 : -1);
}
