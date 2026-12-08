import { AIM, AMMO, BOOT, BOSS, DRUM, GEO, GRENADE, HAZ, HERO, NEST } from '../data/defs';
import { DEG, approach, clamp } from './core';
import { alive } from './enemies';
import { clearPastBags, gateBlocks, wireSlow } from './hazards';

import { gunnerHead, rideAbsorbs, rideInput, shieldedGunner } from './vehicles';
import { diveKicks, findDiveHit, findHop, doHop, slideKicks, startSlide } from './moves';
import { fireArc } from './arc';
import { jetGuarded, sniperGuarded } from './cast2';
import { CROUCH_H, THROW_RELEASE, THROW_TIME, crouchMuzzle, handPoint, legsFrame, muzzlePoint, torsoCycle } from './heroAtlas';
import type { HeroFull, HeroLegs, InputFrame } from './types';
import type { World } from './world';
import { anvilAim } from './l3/anvil';
import { vultureAim } from './l2/vulture';

const lim = { l: 0, r: 0 };

const aim = { found: false, x: 0, y: 0, up: false, dist: 0 };
const cand = { fd: 1e9, fx: 0, fy: 0, ud: 1e9, ux: 0, uy: 0 };
const bags = { fd: 1e9, fx: 0, fy: 0, ud: 1e9, ux: 0, uy: 0 };
const LEVEL_REACH_UP = 0.62;
const LEVEL_REACH_DOWN = 0.45;

function heroVulnerable(w: World): boolean {
  const h = w.hero;
  if (h.down || h.victory || h.inv > 0) return false;
  if (h.rolling && h.rollT < HERO.rollInv) return false;
  return true;
}

export function heroBox(w: World, out: { x0: number; y0: number; x1: number; y1: number }): typeof out {
  const h = w.hero;
  out.x0 = h.x - HERO.hurtHalfW;
  out.x1 = h.x + HERO.hurtHalfW;
  out.y0 = h.y + 0.05;
  out.y1 = h.y + (h.crouch ? CROUCH_H : (h.rolling ? HERO.hLow : HERO.h) - HERO.hurtTopInset);
  return out;
}

export function hurtHero(w: World, fromX: number, src: string, knock = HERO.knockX): boolean {
  if (!heroVulnerable(w)) return false;
  if (rideAbsorbs(w)) return true;
  const h = w.hero;
  h.hp--;
  w.hitsTaken++;
  h.inv = HERO.hurtInv;
  h.hurtT = HERO.hurtTime;
  h.rolling = false;
  h.diving = false;
  h.diveLand = 0;
  h.throwT = 0;
  const dir = h.x >= fromX ? 1 : -1;
  h.vx = dir * knock;
  h.vy = HERO.knockY;
  h.grounded = false;
  h.on = -1;
  h.flash = 1;
  w.hitstop = Math.max(w.hitstop, 0.08);
  w.chainEnd();
  w.events.emit('hurt', h.x, h.y + 0.9, dir, h.hp, src);
  if (h.hp <= 0) w.heroDown();
  return true;
}

function drumNearInLine(w: World, ox: number, oy: number, tx: number, ty: number): boolean {
  for (const p of w.props) {
    if (!p.active || p.dead || p.kind !== 'drum' || Math.abs(p.x - ox) > DRUM.radius + 0.4) continue;
    const x0 = p.x - p.w / 2;
    const x1 = p.x + p.w / 2;
    if (Math.max(x0, Math.min(ox, tx)) > Math.min(x1, Math.max(ox, tx))) continue;
    const f = clamp((p.x - ox) / (tx - ox || 1e-6), 0, 1);
    const y = oy + (ty - oy) * f;
    if (y >= p.y - 0.1 && y <= p.y + p.h + 0.1) return true;
  }
  return false;
}

function consider(w: World, tx: number, ty: number, range: number, allowUp: boolean, ox: number, oy: number, onScreen: boolean): void {
  const h = w.hero;
  const dx = (tx - ox) * h.face;
  if (dx < 0.15) return;
  if (h.crouch && (ty - oy > LEVEL_REACH_UP || oy - ty > LEVEL_REACH_DOWN)) return;
  if (onScreen) {
    const c = w.cam;
    if (tx < c.x - 0.2 || tx > c.x + c.w + 0.2 || ty > w.camTop + 0.6 || ty < c.y - 0.6) return;
  }
  const dy = ty - oy;
  const d0 = Math.sqrt(dx * dx + dy * dy);
  if (d0 > range) return;
  const ang = Math.atan2(dy, dx) / DEG;
  if (ang < AIM.fwdMin) return;
  if (ang <= AIM.fwdMax) {
    if ((d0 < cand.fd || d0 < bags.fd) && !gateBlocks(w, ox, oy, tx, ty)) {
      if (w.phys.clear(ox, oy, tx, ty)) {
        if (d0 < cand.fd) {
          cand.fd = d0;
          cand.fx = tx;
          cand.fy = ty;
        }
      } else if (d0 < bags.fd && clearPastBags(w, ox, oy, tx, ty) && !drumNearInLine(w, ox, oy, tx, ty)) {
        bags.fd = d0;
        bags.fx = tx;
        bags.fy = ty;
      }
    }
  } else if (allowUp && ang <= AIM.upMax) {
    if ((d0 < cand.ud || d0 < bags.ud) && !gateBlocks(w, ox, oy, tx, ty)) {
      if (w.phys.clear(ox, oy, tx, ty)) {
        if (d0 < cand.ud) {
          cand.ud = d0;
          cand.ux = tx;
          cand.uy = ty;
        }
      } else if (d0 < bags.ud && clearPastBags(w, ox, oy, tx, ty) && !drumNearInLine(w, ox, oy, tx, ty)) {
        bags.ud = d0;
        bags.ux = tx;
        bags.uy = ty;
      }
    }
  }
}

function solveAim(w: World, range: number, allowUp: boolean, preferUp: boolean): boolean {
  const h = w.hero;
  const ox = h.x;
  const oy = h.y + (h.crouch ? crouchMuzzle(h.ammo).y : 1.0);
  cand.fd = cand.ud = 1e9;
  bags.fd = bags.ud = 1e9;
  const falling = !h.grounded && h.vy < 0;
  const G = HERO.gravity * HERO.fallMul;
  for (const e of w.enemies) {
    if (!alive(e) || e.state === 'fall') continue;
    if (e.perch && e.state === 'air') continue;
    if (falling && e.ek !== 'nest') {
      const drop = h.y - (e.y + e.h);
      if (drop > -0.2) {
        const v = -h.vy;
        const t = (-v + Math.sqrt(v * v + 2 * G * Math.max(0, drop))) / G;
        const lx = h.x + h.vx * t;
        if (Math.abs(e.x - h.x) < 1.2 || Math.abs(e.x - lx) < 1.2) continue;
      }
    }
    if (e.ek === 'sniper' && sniperGuarded(e, oy)) continue;
    if (jetGuarded(e)) continue;
    if (e.ek === 'nest') consider(w, e.x + NEST.aimDx, e.y + NEST.aimY, range, allowUp, ox, oy, true);
    else consider(w, e.x, e.y + e.h * (e.state === 'stun' ? 0.4 : 0.62), range, allowUp, ox, oy, true);
  }
  const b = w.boss;
  if (bossTargetable(w)) {
    const ty = Math.max(BOSS.turretAim[1], Math.min(oy - 0.3, BOSS.turret.y1 - 0.25));
    consider(w, b.x + BOSS.turretAim[0], ty, range, allowUp, ox, oy, false);
    if (b.bladeUp) consider(w, b.x - BOSS.len / 2 + 1.2, 1.3, range, allowUp, ox, oy, false);
  }
  const av = anvilAim(w);
  if (av) consider(w, av[0], av[1], range, allowUp, ox, oy, false);
  const vt = w.l2 ? vultureAim(w) : null;
  if (vt) consider(w, vt.x, vt.y, range, allowUp, ox, oy, false);
  for (const v of w.vehicles) {
    const g = gunnerHead(v);
    if (g && !shieldedGunner(v)) consider(w, g.x, g.y - 0.45, range, allowUp, ox, oy, true);
  }
  for (const z of w.hazards) {
    if (!z.active) continue;
    if (z.kind === 'log_swing' && z.state === 'set') {
      const d = w.level.hazards[z.def];
      const px = d.trig ?? z.pivotX;
      if (Math.abs(h.x - z.pivotX) < 5.5) continue;
      let n = 0;
      for (const e of w.enemies) if (alive(e) && Math.abs(e.x - z.pivotX) < 3.5 && e.y < z.pivotY - z.len) n++;
      if (n) consider(w, px, w.phys.staticSupportY(px, z.pivotY) + 0.3, range, allowUp, ox, oy, true);
    } else if (z.kind === 'mine' && z.state === 'idle') {
      if (Math.abs(h.x - z.x) < HAZ.mine.r + 0.6 && Math.abs(h.y - z.y) < 1.5) continue;
      let caught = false;
      for (const e of w.enemies) if (alive(e) && Math.abs(e.x - z.x) < HAZ.mine.r - 0.2 && Math.abs(e.y - z.y) < 1.2) caught = true;
      if (caught) consider(w, z.x, z.y + 0.12, range, allowUp, ox, oy, true);
    } else if (z.kind === 'float_mine' && z.state === 'float' && z.dip < 0.2) {
      if (Math.abs(h.x - z.x) > 1.6) consider(w, z.x, z.y + 0.05, Math.min(range, 8), allowUp, ox, oy, true);
    }
  }
  for (const p of w.props) {
    if (!p.active || p.dead || p.kind !== 'drum') continue;
    const cx = p.x;
    const cy = p.y + 0.5;
    if (Math.abs(h.x - cx) < DRUM.radius + 0.4 && Math.abs(h.y - p.y) < DRUM.radius + 0.4) continue;
    let caught = false;
    for (const e of w.enemies) {
      if (alive(e) && Math.abs(e.x - cx) < DRUM.radius && Math.abs(e.y - p.y) < 1.5) {
        caught = true;
        break;
      }
    }
    if (caught) consider(w, cx, cy, range, allowUp, ox, oy, true);
  }
  if (cand.fd > 1e8 && cand.ud > 1e8) {
    cand.fd = bags.fd;
    cand.fx = bags.fx;
    cand.fy = bags.fy;
    cand.ud = bags.ud;
    cand.ux = bags.ux;
    cand.uy = bags.uy;
  }
  if (cand.fd > 1e8 && cand.ud > 1e8) {
    const r2 = Math.min(range, AIM.propRange);
    for (const p of w.props) {
      if (!p.active || p.dead || p.kind !== 'crate') continue;
      consider(w, p.x, p.y + 0.42, r2, allowUp, ox, oy, true);
    }
  }
  const fwdOk = cand.fd < 1e8;
  const upOk = cand.ud < 1e8;
  if (preferUp && upOk) {
    aim.found = true;
    aim.up = true;
    aim.x = cand.ux;
    aim.y = cand.uy;
    aim.dist = cand.ud;
  } else if (fwdOk) {
    aim.found = true;
    aim.up = false;
    aim.x = cand.fx;
    aim.y = cand.fy;
    aim.dist = cand.fd;
  } else if (upOk) {
    aim.found = true;
    aim.up = true;
    aim.x = cand.ux;
    aim.y = cand.uy;
    aim.dist = cand.ud;
  } else aim.found = false;
  return aim.found;
}

export function bossTargetable(w: World): boolean {
  const b = w.boss;
  if (b.state === 'off' || b.state === 'dying' || b.state === 'dead') return false;
  const x0 = b.x - BOSS.len / 2;
  const x1 = b.x + BOSS.len / 2;
  return x1 > w.cam.x + 0.3 && x0 < w.cam.x + w.cam.w - 0.3;
}

function legsNow(w: World): HeroLegs {
  const h = w.hero;
  if (!h.grounded) return 'air';
  if (h.crouch) return 'crouch';
  return Math.abs(h.vx) > 0.6 ? 'run' : 'idle';
}

function angleTo(w: World, mx: number, my: number, up: boolean): number {
  const h = w.hero;
  if (!aim.found) return up ? HERO.upDefaultDeg : 0;
  const dx = Math.max(0.05, (aim.x - mx) * h.face);
  const a = Math.atan2(aim.y - my, dx) / DEG;
  return up ? clamp(a, AIM.fwdMax, AIM.upMax) : clamp(a, AIM.fwdMin, AIM.fwdMax);
}

function fire(w: World, up: boolean): void {
  const h = w.hero;
  const def = AMMO[h.ammo];
  const legs = legsNow(w);
  const lf = legsFrame(legs, h.legs === legs ? h.legsT : 0, h.airPhase);
  let m: { x: number; y: number; ok: boolean };
  let deg = 0;
  if (h.crouch) {
    m = crouchMuzzle(h.ammo);
    up = false;
  } else {
    m = muzzlePoint(h.ammo, up, false, legs, lf, up ? HERO.upDefaultDeg : 0);
    deg = angleTo(w, h.x + h.face * m.x, h.y + m.y, up);
    if (m.ok) {
      m = muzzlePoint(h.ammo, up, false, legs, lf, deg);
      deg = angleTo(w, h.x + h.face * m.x, h.y + m.y, up);
    }
  }
  const mx = h.x + h.face * m.x;
  const my = h.y + m.y;
  let ang = deg * DEG;
  if (h.ammo === 'launcher') {
    let el = 10 * DEG;
    if (aim.found) {
      const dx = Math.max(0.3, (aim.x - mx) * h.face);
      const dy = aim.y - my;
      const v = def.speed;
      const g = def.gravity;
      const disc = v * v * v * v - g * (g * dx * dx + 2 * dy * v * v);
      el = disc >= 0 ? Math.atan((v * v - Math.sqrt(disc)) / (g * dx)) : 45 * DEG;
      el = clamp(el, -8 * DEG, (h.crouch ? 12 : 70) * DEG);
    } else if (up) el = 50 * DEG;
    ang = el;
  }
  if (h.ammo === 'arc') fireArc(w, mx, my, deg, up);
  for (let i = 0; i < def.pellets; i++) {
    const s = w.allocShot();
    if (!s) break;
    let a = ang;
    if (def.pellets > 1) a += (-0.5 + (i + 0.5) / def.pellets) * def.spread * DEG + (w.rng.next() - 0.5) * 2 * DEG;
    else if (def.spread > 0) a += (w.rng.next() - 0.5) * def.spread * DEG;
    s.active = true;
    s.ammo = h.ammo;
    s.kind = h.ammo === 'launcher' ? 'shell' : h.ammo === 'shotgun' ? 'pellet' : 'bullet';
    s.x = s.px = mx;
    s.y = s.py = my;
    const sp = def.speed * (def.pellets > 1 ? 0.9 + w.rng.next() * 0.2 : 1);
    s.vx = Math.cos(a) * sp * h.face;
    s.vy = Math.sin(a) * sp;
    s.dmg = def.dmg;
    s.life = s.kind === 'shell' ? 3 : def.range / sp;
    s.age = 0;
    s.knock = def.knock;
    s.bounces = 0;
    s.fuse = 0;
    s.ret = false;
    s.gravity = 0;
    s.rot = Math.atan2(s.vy, s.vx);
  }
  h.aimAng = h.ammo === 'launcher' ? Math.max(deg, ang / DEG) : deg;
  h.fireCd += 1 / def.rate;
  h.shotT = 0;
  h.torso = 'fire';
  h.torsoT = 0;
  w.events.emit('shot', mx, my, h.face > 0 ? ang : Math.PI - ang, def.shake, h.ammo);
  h.aimUp = up;
  if (up) h.aimHold = HERO.aimHold;
  if (h.rounds > 0) {
    h.rounds--;
    if (h.rounds === 0) {
      h.ammo = 'carbine';
      h.rounds = -1;
      w.events.emit('ammo_out', h.x, h.y + 1);
    }
  }
}

function throwGrenade(w: World): void {
  const h = w.hero;
  const s = w.allocShot();
  if (!s) return;
  const c = w.cam;
  const legs = legsNow(w);
  const hp = handPoint(legs, legsFrame(legs, h.legsT, h.airPhase));
  const sx = h.x + h.face * hp.x;
  const sy = h.y + hp.y;
  const reachE = Math.min(HERO.throwEnemyMax, HERO.throwEnemyFrac * c.w);
  let tx = h.x + h.face * Math.min(HERO.throwPlainMax, HERO.throwPlainFrac * c.w);
  let ty = -1e9;
  let best = 1e9;
  for (const e of w.enemies) {
    if (!alive(e) || e.state === 'fall') continue;
    const dx = (e.x - h.x) * h.face;
    if (dx < 0.4 || dx > reachE || !w.inView(e.x, 0.3)) continue;
    if (Math.abs(e.y - h.y) > 4.5) continue;
    if (dx < best) {
      best = dx;
      tx = e.x;
      ty = e.state === 'air' ? e.y + 0.5 : e.y + 0.1;
    }
  }
  if (h.face > 0) tx = Math.min(tx, c.x + c.w - 0.7);
  else tx = Math.max(tx, c.x + 0.7);
  tx = clamp(tx, c.x + 0.7, c.x + c.w - 0.7);
  if (ty < -1e8) {
    ty = w.phys.supportY(tx, Math.max(h.y, sy - 0.2));
    if (ty < GEO.waterY + 0.01) ty = GEO.waterY;
  }
  const dist = Math.abs(tx - sx);
  const T = clamp(0.42 + dist * 0.06, 0.45, 0.85);
  const g = GRENADE.gravity;
  s.active = true;
  s.kind = 'grenade';
  s.ammo = 'carbine';
  s.ret = false;
  s.x = s.px = sx;
  s.y = s.py = sy;
  s.vx = (tx - sx) / T;
  s.vy = (ty - sy + 0.5 * g * T * T) / T;
  s.gravity = g;
  s.dmg = GRENADE.dmg;
  s.life = 6;
  s.age = 0;
  s.fuse = T + 0.45;
  s.bounces = 0;
  s.rot = 0;
  w.events.emit('throw', s.x, s.y, tx, ty);
}

export function updateHero(w: World, inp: InputFrame, dt: number): void {
  const h = w.hero;
  h.px = h.x;
  h.py = h.y;
  h.animT += dt;
  h.fullT += dt;
  h.legsT += dt;
  h.torsoT += dt;
  h.shotT += dt;
  h.landT += dt;
  h.hopT += dt;
  h.jumpAgo = inp.jumpPressed ? 0 : h.jumpAgo + dt;
  if (h.squash > 0) h.squash = Math.max(0, h.squash - dt);
  if (h.flash > 0) h.flash = Math.max(0, h.flash - dt * 6);
  if (h.inv > 0) h.inv -= dt;
  if (h.rollCd > 0) h.rollCd -= dt;
  if (h.grenCd > 0) h.grenCd -= dt;
  if (h.hurtT > 0) h.hurtT -= dt;
  if (h.turnT > 0) h.turnT -= dt;
  if (h.dropT > 0) h.dropT -= dt;
  if (h.aimHold > 0) {
    h.aimHold -= dt;
    if (h.aimHold <= 0) h.aimUp = false;
  }
  if (h.fireCd > 0) h.fireCd -= dt;
  else h.fireCd = 0;

  if (h.down) {
    setFull(h, 'death');
    h.setAnim('death');
    h.vx = approach(h.vx, 0, 8 * dt);
    h.vy -= HERO.gravity * dt;
    w.phys.move(h, dt, true);
    if (h.y < GEO.waterY - 0.3) {
      h.y = GEO.waterY - 0.3;
      h.vy = 0;
    }
    h.downT -= dt;
    if (h.downT <= 0) w.respawn();
    return;
  }
  if (h.victory) {
    setFull(h, 'victory');
    h.setAnim('victory');
    h.vx = approach(h.vx, 0, HERO.stopGround * dt);
    h.vy -= HERO.gravity * dt;
    h.h = HERO.h;
    w.phys.move(h, dt, true);
    return;
  }

  if (h.ride && rideInput(w, inp, dt)) {
    rideGrenade(w, inp, dt);
    setFull(h, 'mount');
    h.setAnim(h.shotT < 0.12 ? 'mount_fire' : 'mount_idle');
    return;
  }

  const mx = Math.abs(inp.mx) > 0.05 ? Math.sign(inp.mx) : 0;
  if (inp.jumpPressed) h.buffer = HERO.buffer;
  else if (h.buffer > 0) h.buffer -= dt;
  const busy = h.hurtT > 0;
  const landing = h.diveLand > 0;
  if (landing) h.diveLand -= dt;
  const surf = h.on >= 0 ? w.phys.surfs[h.on] : null;
  h.onPlat = h.grounded && !!surf && surf.kind !== 'solid';

  if (h.buffer > 0 && h.grounded && inp.down && h.onPlat && !h.rolling) {
    h.dropT = HERO.dropThrough;
    h.grounded = false;
    h.on = -1;
    h.onPlat = false;
    h.buffer = 0;
    h.y -= 0.02;
    h.vy = -1;
  }

  if (inp.rollPressed && !busy && !landing) {
    if (h.grounded && h.rollCd <= 0 && !h.rolling) {
      h.rolling = true;
      h.rollT = 0;
      h.rollDir = mx !== 0 ? (mx as 1 | -1) : h.face;
      h.face = h.rollDir;
      h.rollCd = HERO.rollCd;
      h.throwT = 0;
      h.restartAnim('roll');
      w.bootCount++;
      startSlide();
      w.events.emit('boot', h.x, h.y, 0, h.rollDir);
      w.events.emit('roll', h.x, h.y, h.rollDir);
    } else if (!h.grounded && h.airBoot && !h.diving && !h.rolling) {
      const dir = mx !== 0 ? (mx as 1 | -1) : h.face;
      h.face = dir;
      h.diving = true;
      h.airBoot = false;
      h.throwT = 0;
      h.diveT = 0;
      h.vx = dir * BOOT.diveSpeed * Math.cos(BOOT.diveDeg * DEG);
      h.vy = -BOOT.diveSpeed * Math.sin(BOOT.diveDeg * DEG);
      w.bootCount++;
      w.events.emit('dive', h.x, h.y + 0.4, dir);
      w.events.emit('boot', h.x, h.y + 0.4, 1, dir);
    }
  }

  h.crouch = h.grounded && inp.down && !h.rolling && !busy && !landing && h.throwT <= 0 && !(inp.grenadePressed && h.grenades > 0 && h.grenCd <= 0);

  if (h.rolling) {
    h.rollT += dt;
    h.vx = h.rollDir * (HERO.rollDist / HERO.rollTime);
    if (h.rollT >= HERO.rollTime || !h.grounded) {
      h.rolling = false;
      h.vx = h.rollDir * HERO.run * 0.6;
    }
  } else if (h.diving) {
    h.diveT += dt;
  } else if (landing) {
    h.vx = approach(h.vx, 0, 40 * dt);
  } else if (!busy) {
    const target = h.crouch ? 0 : mx * HERO.run * wireSlow(w);
    const acc = h.grounded ? (mx === 0 || Math.sign(target) !== Math.sign(h.vx) ? HERO.stopGround : HERO.accGround) : HERO.accAir;
    h.vx = approach(h.vx, target, acc * dt);
    if (mx !== 0) {
      h.face = mx as 1 | -1;
      h.turnT = HERO.turnHold;
    }
  } else {
    h.vx = approach(h.vx, 0, 10 * dt);
  }

  if (h.buffer > 0 && (h.grounded || h.coyote > 0) && !h.rolling && !h.diving && !landing && !busy && !(inp.down && h.onPlat)) {
    h.vy = HERO.launch;
    h.grounded = false;
    h.on = -1;
    h.coyote = 0;
    h.buffer = 0;
    h.cut = false;
    h.crouch = false;
    h.airV0 = h.vy;
    h.apexH = -1;
    h.restartAnim('jump');
    w.events.emit('jump', h.x, h.y);
  }
  if (!inp.jump && !inp.jumpPressed && h.vy > 0 && !h.cut) {
    h.vy *= HERO.cut;
    h.cut = true;
  }
  if (!h.diving) {
    h.vy -= HERO.gravity * (h.vy < 0 ? HERO.fallMul : 1) * dt;
    if (h.vy < -HERO.maxFall) h.vy = -HERO.maxFall;
  }

  h.h = h.crouch ? CROUCH_H : h.rolling ? HERO.hLow : HERO.h;
  const fallV = h.vy;
  const wasGrounded = h.grounded;
  const r = w.phys.move(h, dt, true);
  h.onPlat = h.grounded && h.on >= 0 && w.phys.surfs[h.on].kind !== 'solid';
  if (r.bounced >= 0) {
    h.vy = inp.jump ? GEO.bounceHeld : GEO.bounce;
    h.cut = !inp.jump;
    h.diving = false;
    h.airBoot = true;
    h.coyote = 0;
    h.squash = HERO.squash;
    h.airV0 = h.vy;
    h.apexH = -1;
    const g = w.phys.surfs[r.bounced];
    w.events.emit('bounce', h.x, g.y, h.vy, 0, 'hero');
  }
  if (r.landed) {
    h.landT = 0;
    if (h.diving) {
      h.diving = false;
      h.diveLand = BOOT.diveLand;
      h.vx *= 0.3;
      w.events.emit('dive_land', h.x, h.y, h.face);
    }
    if (fallV < -9) h.squash = HERO.squash;
    w.events.emit('land', h.x, h.y, -fallV);
  }
  if (h.diving && (r.hitWall || r.bumped || h.diveT > BOOT.diveMax)) {
    h.diving = false;
    h.vx *= 0.2;
  }
  if (h.grounded) {
    h.coyote = HERO.coyote;
    h.airBoot = true;
    if (h.on >= 0) {
      const gi = w.phys.surfs[h.on].geo;
      if (w.phys.touch(gi)) {
        const g = w.geo[gi];
        w.events.emit('crumble', (g.x0 + g.x1) / 2, g.y, 0);
      }
    }
    if (w.phys.safe(h.on) && Math.abs(w.phys.staticSupportY(h.x, h.y + 0.02) - h.y) < 0.02) {
      h.safeX = h.x;
      h.safeY = h.y;
    }
  } else if (h.coyote > 0) h.coyote -= dt;
  if (wasGrounded && !h.grounded && h.vy <= 0) {
    h.airV0 = 0.01;
    h.apexH = -1;
  }

  if (h.y + h.h > GEO.ceiling) {
    h.y = GEO.ceiling - h.h;
    if (h.vy > 0) h.vy = 0;
  }

  if (h.y < GEO.waterY) {
    w.waterRespawn();
    return;
  }

  w.limits(lim);
  const c = w.cam;
  const lo = Math.max(lim.l, c.x) + 0.35;
  const hi = Math.min(lim.r, c.x + c.w) - 0.35;
  if (h.x < lo) {
    h.x = lo;
    if (h.vx < 0) h.vx = 0;
  }
  if (h.x > hi && hi > lo) {
    h.x = hi;
    if (h.vx > 0) h.vx = 0;
  }

  if (h.diving) {
    diveKicks(w);
    if (findDiveHit(w)) doHop(w, true, true);
  } else if (!h.grounded && findHop(w, fallV)) doHop(w, inp.jump, false);
  if (h.rolling) slideKicks(w);

  if (h.grounded && Math.abs(h.vx) > 1 && !h.rolling) {
    h.stepT += dt;
    if (h.stepT > 0.27) {
      h.stepT = 0;
      w.events.emit('step', h.x, h.y, h.face);
    }
  } else h.stepT = 0.2;

  if (mx === 0 && inp.auto && !h.rolling && !h.diving && !busy && h.turnT <= 0) {
    let best = HERO.faceThreat;
    let dir = 0;
    for (const e of w.enemies) {
      if (!alive(e) || !w.inView(e.x, 0) || (e.perch && e.state === 'air')) continue;
      const d = Math.abs(e.x - h.x);
      if (d < best) {
        best = d;
        dir = e.x >= h.x ? 1 : -1;
      }
    }
    const b = w.boss;
    if (bossTargetable(w)) {
      const d = Math.abs(b.x - BOSS.len / 2 - h.x);
      if (d < best) dir = b.x >= h.x ? 1 : -1;
    }
    if (dir !== 0 && dir !== h.face) {
      h.face = dir as 1 | -1;
      h.turnT = HERO.turnHold;
    }
  }

  if (h.throwT > 0) {
    h.throwT -= dt;
    if (!h.thrown && THROW_TIME - h.throwT >= THROW_RELEASE) {
      h.thrown = true;
      throwGrenade(w);
    }
  } else if (inp.grenadePressed && h.grenades > 0 && h.grenCd <= 0 && !h.rolling && !h.diving && !busy) {
    h.grenades--;
    h.grenCd = GRENADE.cooldown;
    h.throwT = THROW_TIME;
    h.thrown = false;
    h.torso = 'throw';
    h.torsoT = 0;
    h.restartAnim('throw', THROW_RELEASE);
  }

  const def = AMMO[h.ammo];
  const canFire = !h.rolling && !h.diving && !landing && !busy && h.throwT <= 0;
  const allowUp = !h.crouch;
  const preferUp = !inp.auto && inp.up && allowUp;
  const has = canFire ? solveAim(w, def.range, allowUp, preferUp) : (aim.found = false);
  const wants = inp.auto ? has : inp.fire;
  if (canFire && wants && h.fireCd <= 0) {
    const up = has ? aim.up : preferUp;
    fire(w, up);
  } else if (canFire && has && h.shotT > 0.05) {
    const up = aim.up && !h.crouch;
    const m = muzzlePoint(h.ammo, up, false, legsNow(w), 0, up ? HERO.upDefaultDeg : 0);
    const want = h.crouch ? 0 : angleTo(w, h.x + h.face * m.x, h.y + m.y, up);
    h.aimAng = approach(h.aimAng, want, 360 * dt);
    if (up) {
      h.aimUp = true;
      h.aimHold = Math.max(h.aimHold, HERO.aimHold * 0.5);
    }
  } else if (!has && h.shotT > 0.4) {
    h.aimAng = approach(h.aimAng, h.aimUp ? HERO.upDefaultDeg : 0, 240 * dt);
  }
  if (!canFire || h.crouch) {
    if (!h.throwT) {
      h.aimUp = false;
      h.aimHold = 0;
    }
  }

  animate(w);
}

function rideGrenade(w: World, inp: InputFrame, dt: number): void {
  const h = w.hero;
  if (h.throwT > 0) {
    h.throwT -= dt;
    if (!h.thrown && THROW_TIME - h.throwT >= THROW_RELEASE) {
      h.thrown = true;
      throwGrenade(w);
    }
  } else if (inp.grenadePressed && h.grenades > 0 && h.grenCd <= 0) {
    h.grenades--;
    h.grenCd = GRENADE.cooldown;
    h.throwT = THROW_TIME;
    h.thrown = false;
  }
}

function setFull(h: World['hero'], f: HeroFull): void {
  if (h.pose !== 'full' || h.full !== f) {
    h.pose = 'full';
    h.full = f;
    h.fullT = 0;
  }
}

function animate(w: World): void {
  const h = w.hero;
  const busy = h.hurtT > 0;
  if (h.rolling) setFull(h, 'slide');
  else if (h.diving || h.diveLand > 0) setFull(h, 'dive');
  else if (busy) setFull(h, 'hurt');
  else h.pose = 'layered';

  const legs = legsNow(w);
  if (legs !== h.legs) {
    h.legs = legs;
    h.legsT = 0;
  }
  if (legs === 'air') {
    if (h.vy > 0) h.airPhase = clamp(0.5 * (1 - h.vy / Math.max(1, h.airV0)), 0, 0.5);
    else {
      const floor = w.phys.supportY(h.x, h.y);
      const d = Math.max(0, h.y - floor);
      if (h.apexH < 0) h.apexH = Math.max(0.6, d);
      h.airPhase = 0.5 + 0.5 * clamp(1 - d / h.apexH, 0, 1);
    }
  } else h.airPhase = 0;

  if (h.throwT > 0) {
    if (h.torso !== 'throw') {
      h.torso = 'throw';
      h.torsoT = 0;
    }
  } else if (h.torso === 'throw' || (h.torso === 'fire' && h.torsoT > torsoCycle(h.ammo, h.aimUp))) {
    h.torso = 'hold';
    h.torsoT = 0;
  }
  h.weapon = h.ammo;

  if (h.rolling) h.setAnim('roll');
  else if (busy) h.setAnim('hurt');
  else if (h.throwT > 0) h.setAnim('throw', THROW_RELEASE);
  else if (!h.grounded || h.diving || h.diveLand > 0) h.setAnim('jump');
  else if (h.crouch) h.setAnim('crouch');
  else if (Math.abs(h.vx) > 0.6) h.setAnim(h.aimUp ? 'run_up' : 'run');
  else h.setAnim(h.aimUp ? 'idle_up' : 'idle');
  if ((h.anim === 'run' || h.anim === 'run_up') && h.animT === 0) h.animT = (w.time * 1.0) % 0.56;
}
