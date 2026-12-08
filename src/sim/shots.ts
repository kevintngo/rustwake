import { BOSS, DRUM, FEEL, GEO, GRENADE, HAZ, ROCKET } from '../data/defs';
import { distBox, segBox } from './core';
import { alive, damageEnemy, enemyBox, type KillHow } from './enemies';
import { damageBoss, bossBoxes, knockBlade } from './boss';
import { damageProp } from './props';
import { heroBox, hurtHero } from './hero';
import { bagsAt, blastHazards, shootHazard, shootSandbags, traceHazards } from './hazards';
import { blastVehicles, jeepCover, shieldedGunner, shootVehicle, traceVehicles } from './vehicles';
import { causeOf, heroSource, matAt } from './materials';
import type { ExplodeCause } from './core';
import { isShell, popRocket, rocketBox, shootRocket, sniperGuarded, updateCast2Shot, updateRocketBack } from './cast2';
import type { EShot, Hazard, Shot, Vehicle } from './types';
import type { World } from './world';
import { frameShots, noteBlast } from './l2/frame';
import { updateL2Shot } from './l2/l2';

const hb = { x0: 0, y0: 0, x1: 0, y1: 0 };

const hit = { t: 2, type: 0, idx: 0, part: 0 };
const T_SOLID = 1;
const T_ENEMY = 2;
const T_BOSS = 3;
const T_PROP = 4;
const T_HAZ = 5;
const T_VEH = 6;
const T_ROCKET = 7;
let hitHaz: Hazard | null = null;
let hitVeh: Vehicle | null = null;
let hitRocket: EShot | null = null;
const rb = { x0: 0, y0: 0, x1: 0, y1: 0 };

const eb = { x0: 0, y0: 0, x1: 0, y1: 0 };

function trace(w: World, x0: number, y0: number, x1: number, y1: number): void {
  hit.t = 2;
  hit.type = 0;
  const ts = w.phys.shotBlocked(x0, y0, x1, y1);
  if (ts >= 0) {
    hit.t = ts;
    hit.type = T_SOLID;
  }
  for (let i = 0; i < w.enemies.length; i++) {
    const e = w.enemies[i];
    if (!alive(e)) continue;
    enemyBox(e, eb);
    const t = segBox(x0, y0, x1, y1, eb.x0, eb.y0, eb.x1, eb.y1);
    if (t >= 0 && t < hit.t) {
      hit.t = t;
      hit.type = T_ENEMY;
      hit.idx = i;
    }
  }
  const boxes = bossBoxes(w);
  for (let i = 0; i < boxes.length; i++) {
    const b = boxes[i];
    if (!b.on) continue;
    const t = segBox(x0, y0, x1, y1, b.x0, b.y0, b.x1, b.y1);
    if (t >= 0 && t < hit.t) {
      hit.t = t;
      hit.type = T_BOSS;
      hit.part = i;
    }
  }
  for (let i = 0; i < w.props.length; i++) {
    const p = w.props[i];
    if (!p.active || p.dead || p.kind === 'sandbags') continue;
    const t = segBox(x0, y0, x1, y1, p.x - p.w / 2, p.y, p.x + p.w / 2, p.y + p.h);
    if (t >= 0 && t < hit.t) {
      hit.t = t;
      hit.type = T_PROP;
      hit.idx = i;
    }
  }
  const hz = traceHazards(w, x0, y0, x1, y1, segBox, hit.t);
  if (hz.z) {
    hit.t = hz.t;
    hit.type = T_HAZ;
    hitHaz = hz.z;
  }
  const vh = traceVehicles(w, x0, y0, x1, y1, hit.t);
  if (vh.v) {
    hit.t = vh.t;
    hit.type = T_VEH;
    hitVeh = vh.v;
    hit.part = vh.part;
  }
  for (const r of w.eshots) {
    if (!r.active || r.kind !== 'rocket' || r.dud) continue;
    rocketBox(r, rb);
    const t = segBox(x0, y0, x1, y1, rb.x0, rb.y0, rb.x1, rb.y1);
    if (t >= 0 && t < hit.t) {
      hit.t = t;
      hit.type = T_ROCKET;
      hitRocket = r;
    }
  }
}

export function explode(w: World, x: number, y: number, r: number, dmg: number, heroHurts: boolean, big: boolean, src: string, how: KillHow = '', cause: ExplodeCause | '' = '', bossDmg = -1): void {
  const sy = w.phys.supportY(x, y + 0.3);
  const ev = w.events.emit('explode', x, y, r, big ? 1 : 0, src);
  ev.sy = sy;
  ev.g = y - sy < 0.75 ? 1 : 0;
  ev.cause = cause || causeOf(src);
  ev.surf = ev.g ? matAt(w, x, sy + 0.02, 0.2) : 'air';
  const hz = src === 'bomblet' ? 2 : src === 'rocket_back' ? Math.max(dmg, ROCKET.bagDmg) : Math.max(dmg, big ? 6 : 4);
  const mine = heroSource(src) || how === 'punt' || how === 'ret';
  noteBlast(w, x, y, r, dmg, mine);
  blastHazards(w, x, y, r, hz, mine);
  for (const q of w.eshots) {
    if (!isShell(q)) continue;
    rocketBox(q, rb);
    if (distBox(x, y, rb.x0, rb.y0, rb.x1, rb.y1) <= r) popRocket(w, q, mine);
  }
  for (const e of w.enemies) {
    if (!alive(e)) continue;
    enemyBox(e, eb);
    if (distBox(x, y, eb.x0, eb.y0, eb.x1, eb.y1) <= r) {
      const res = damageEnemy(w, e, dmg, e.x >= x ? 1 : -1, 'explosion', 0, how === 'ret' ? 'ret' : how === 'punt' ? 'punt' : '');
      if (res === 'hit' && how === 'punt') w.addChain(e.x, e.y + e.h);
    }
  }
  if (mine && dmg > 0) blastVehicles(w, x, y, r, dmg);
  const bd = bossDmg >= 0 ? bossDmg : dmg;
  if (bd > 0) {
    const boxes = bossBoxes(w);
    for (let i = 0; i < boxes.length; i++) {
      const b = boxes[i];
      if (!b.on) continue;
      if (distBox(x, y, b.x0, b.y0, b.x1, b.y1) <= r) {
        damageBoss(w, bd, x, y, -1);
        break;
      }
    }
  }
  for (const p of w.props) {
    if (!p.active || p.dead || p.kind === 'sandbags') continue;
    if (distBox(x, y, p.x - p.w / 2, p.y, p.x + p.w / 2, p.y + p.h) > r) continue;
    if (p.kind === 'drum') {
      if (p.fuse < 0) p.fuse = DRUM.chainDelay;
    } else damageProp(w, p, 99, x < p.x ? 1 : -1);
  }
  if (heroHurts) {
    heroBox(w, hb);
    if (distBox(x, y, hb.x0, hb.y0, hb.x1, hb.y1) <= r * 0.85) hurtHero(w, x, src);
  }
  w.hitstop = Math.max(w.hitstop, big ? FEEL.hitstopBig : FEEL.hitstopKill * 0.7);
}

function hitWith(w: World, s: Shot, x: number, y: number): boolean {
  const dir = s.vx >= 0 ? 1 : -1;
  const src = s.kind === 'pellet' ? 'pellet' : 'bullet';
  switch (hit.type) {
    case T_SOLID: {
      const bags = bagsAt(w, x + dir * 0.03, y);
      if (bags) {
        shootSandbags(w, bags);
        w.events.emit('hit', x, y, dir, 2, 'sandbags').surf = 'sand';
        return true;
      }
      const ev = w.events.emit('spark', x, y, -dir);
      ev.surf = matAt(w, x - dir * 0.02, y, 0.3);
      return true;
    }
    case T_VEH: {
      if (!hitVeh) return true;
      if (shieldedGunner(hitVeh)) {
        w.events.emit('spark', x, y, -dir).surf = 'metal';
        return true;
      }
      const part = hit.part;
      shootVehicle(w, hitVeh, part, s.dmg, dir);
      const ev = w.events.emit('hit', x, y, dir, part === 1 ? 0 : 1, part === 1 ? 'gunner' : hitVeh.kind);
      if (part !== 1) ev.surf = hitVeh.kind === 'jeep' ? 'metal' : 'wood';
      return true;
    }
    case T_HAZ: {
      if (!hitHaz) return true;
      const mat = shootHazard(w, hitHaz, s.dmg);
      const ev = w.events.emit('hit', x, y, dir, 2, hitHaz.kind);
      ev.surf = mat;
      return true;
    }
    case T_ENEMY: {
      const e = w.enemies[hit.idx];
      if (e.ek === 'sniper' && sniperGuarded(e, s.y - s.vy * s.age)) {
        const lx = Math.abs(s.vy) > 1e-3 ? s.x - ((s.y - e.y) * s.vx) / s.vy : x;
        const sx = Math.max(e.x - 0.6, Math.min(e.x + 0.6, lx));
        w.events.emit('spark', sx, e.y, -dir).surf = matAt(w, sx, e.y - 0.02, 0.3);
        return true;
      }
      const r = damageEnemy(w, e, s.dmg, dir, src, s.knock);
      if (r === 'block') w.events.emit('ricochet', x, y, -dir).surf = 'metal';
      else if (r === 'armour') w.events.emit('spark', x, y, -dir).surf = 'metal';
      else if (r === 'hit') {
        const ev = w.events.emit('hit', x, y, dir, e.ek === 'nest' ? 1 : 0);
        if (e.ek === 'nest') ev.surf = 'metal';
      }
      return true;
    }
    case T_BOSS: {
      const r = damageBoss(w, s.dmg, x, y, hit.part);
      if (r === 'block') w.events.emit('ricochet', x, y, -dir).surf = 'metal';
      else w.events.emit('hit', x, y, dir, 1).surf = 'metal';
      return true;
    }
    case T_ROCKET: {
      if (hitRocket) shootRocket(w, hitRocket, dir);
      return true;
    }
    case T_PROP: {
      const p = w.props[hit.idx];
      damageProp(w, p, s.dmg, dir);
      w.events.emit('hit', x, y, dir, p.kind === 'drum' ? 1 : 2).surf = p.kind === 'drum' ? 'metal' : p.kind === 'sandbags' ? 'sand' : 'wood';
      return true;
    }
  }
  return false;
}

function touching(w: World, x: number, y: number, r: number): boolean {
  for (const e of w.enemies) {
    if (!alive(e)) continue;
    enemyBox(e, eb);
    if (distBox(x, y, eb.x0, eb.y0, eb.x1, eb.y1) < r) return true;
  }
  for (const b of bossBoxes(w)) if (b.on && distBox(x, y, b.x0, b.y0, b.x1, b.y1) < r) return true;
  return false;
}

export function updateShots(w: World, dt: number): void {
  frameShots(w);
  for (const s of w.shots) {
    if (!s.active) continue;
    s.px = s.x;
    s.py = s.y;
    s.age += dt;
    if (s.kind === 'bullet' || s.kind === 'pellet') {
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      trace(w, s.px, s.py, s.x, s.y);
      if (hit.type) {
        const hx = s.px + (s.x - s.px) * hit.t;
        const hy = s.py + (s.y - s.py) * hit.t;
        hitWith(w, s, hx, hy);
        s.active = false;
        continue;
      }
      if (s.age >= s.life) s.active = false;
    } else if (s.kind === 'shell') {
      s.vy -= 16 * dt;
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      s.rot = Math.atan2(s.vy, s.vx);
      trace(w, s.px, s.py, s.x, s.y);
      let boom = hit.type !== 0;
      let bx = s.x;
      let by = s.y;
      if (boom) {
        bx = s.px + (s.x - s.px) * hit.t;
        by = s.py + (s.y - s.py) * hit.t;
      } else {
        const floor = w.phys.supportY(s.x, s.py);
        if (s.y <= floor && s.vy < 0) {
          boom = true;
          by = floor;
        }
      }
      if (boom || s.age > s.life) {
        if (by <= GEO.waterY + 0.02 && w.phys.pit(bx)) {
          w.events.emit('splash', bx, GEO.waterY, 1, 0, 'shell');
          s.active = false;
          continue;
        }
        explode(w, bx, by + 0.05, 1.9, 7, false, false, 'launcher');
        s.active = false;
      }
    } else if (s.kind === 'grenade') {
      s.vy -= (s.gravity || GRENADE.gravity) * dt;
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      s.rot += s.vx * dt * 2.2;
      s.fuse -= dt;
      if (!w.phys.clear(s.px, s.py, s.x, s.py)) {
        s.x = s.px;
        s.vx = -s.vx * 0.5;
      }
      const floor = w.phys.supportY(s.x, s.py);
      if (s.y <= floor && s.vy < 0) {
        if (floor <= GEO.waterY + 0.01 && w.phys.pit(s.x)) {
          w.events.emit('splash', s.x, GEO.waterY, 0, 0, 'grenade');
          s.active = false;
          continue;
        }
        s.y = floor;
        if (s.ret) s.fuse = 0;
        else if (s.bounces === 0) {
          s.vy = -s.vy * GRENADE.bounceY;
          s.vx *= GRENADE.bounceX;
          s.bounces = 1;
          s.fuse = Math.min(s.fuse, 0.32);
          w.events.emit('grenade_bounce', s.x, s.y);
        } else {
          s.vy = 0;
          s.vx *= Math.max(0, 1 - dt * 10);
        }
      }
      if (touching(w, s.x, s.y, GRENADE.r + (s.ret ? 0.15 : 0)) || s.fuse <= 0) {
        explode(w, s.x, s.y + 0.15, GRENADE.radius, GRENADE.dmg, false, false, s.ret ? 'returned' : 'grenade', s.ret ? 'ret' : '');
        s.active = false;
      }
    } else if (s.kind === 'mine') {
      const dir = s.vx >= 0 ? 1 : -1;
      s.vx -= dir * HAZ.mine.friction * dt;
      if (s.vx * dir < 1) s.age = s.life;
      s.x += s.vx * dt;
      s.rot += s.vx * dt * 3;
      const floor = w.phys.supportY(s.x, s.y + 0.3);
      if (floor < s.y - 0.05) {
        s.vy -= 30 * dt;
        s.y = Math.max(floor, s.y + s.vy * dt);
      } else {
        s.y = floor;
        s.vy = 0;
      }
      const wall = !w.phys.clear(s.px, s.py + 0.15, s.x + dir * 0.3, s.y + 0.15);
      if (s.y <= GEO.waterY + 0.02 && w.phys.pit(s.x)) {
        w.events.emit('splash', s.x, GEO.waterY, 0, 0, 'mine');
        s.active = false;
      } else if (wall || touching(w, s.x, s.y + 0.2, 0.45) || s.age >= s.life) {
        explode(w, s.x, s.y + 0.2, HAZ.mine.r, HAZ.mine.dmg, false, false, 'mine', 'punt', 'mine');
        s.active = false;
      }
    } else if (s.kind === 'rocket_back') {
      updateRocketBack(w, s, dt);
    } else if (s.kind === 'dud') {
      s.vy -= s.gravity * dt;
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      s.rot += dt * 14;
      let boom = false;
      const boxes = bossBoxes(w);
      for (const b of boxes) if (b.on && distBox(s.x, s.y, b.x0, b.y0, b.x1, b.y1) < 0.25) boom = true;
      if (boom) {
        damageBoss(w, BOSS.dud.dmg, s.x, s.y, -2);
        knockBlade(w);
        explode(w, s.x, s.y, BOSS.dud.radius, 0, false, true, 'dud_return');
        w.addChain(s.x, s.y + 1);
        s.active = false;
        continue;
      }
      const floor = w.phys.supportY(s.x, s.py);
      if ((s.y <= floor && s.vy < 0) || s.age > 3 || !w.phys.clear(s.px, s.py, s.x, s.y)) {
        explode(w, s.x, Math.max(s.y, floor) + 0.1, BOSS.dud.radius, 8, false, false, 'dud_return', 'punt');
        s.active = false;
      }
    }
  }
}

export function returnGrenade(w: World, g: EShot, dir: number): void {
  const s = w.allocShot();
  g.active = false;
  if (!s) return;
  const h = w.hero;
  let tx = g.x + dir * 6;
  let ty = g.y + 0.6;
  let best = 1e9;
  for (const e of w.enemies) {
    if (!alive(e) || e.state === 'air') continue;
    const dx = (e.x - g.x) * dir;
    const d = Math.abs(e.x - g.x) + Math.abs(e.y - g.y) * 0.5;
    if (dx > 0.3 && d < 9 && d < best) {
      best = d;
      tx = e.x;
      ty = e.y + 0.7;
    }
  }
  const sx = g.x;
  const sy = Math.max(g.y, h.y) + 0.35;
  const dist = Math.max(0.5, Math.abs(tx - sx));
  const T = Math.max(0.18, dist / 13);
  const grav = 18;
  s.active = true;
  s.kind = 'grenade';
  s.ret = true;
  s.ammo = 'carbine';
  s.x = s.px = sx;
  s.y = s.py = sy;
  s.vx = (tx - sx) / T;
  s.vy = (ty - sy + 0.5 * grav * T * T) / T;
  s.gravity = grav;
  s.dmg = GRENADE.dmg;
  s.life = 4;
  s.age = 0;
  s.fuse = T + 0.6;
  s.bounces = 1;
  s.rot = 0;
  w.events.emit('return', sx, sy, dir);
}

export function kickDud(w: World, d: EShot, dir: number): void {
  const s = w.allocShot();
  d.active = false;
  if (!s) return;
  const b = w.boss;
  const tx = b.state !== 'off' ? b.x - BOSS.len / 2 + 1.4 : d.x + dir * 8;
  const ty = 1.6;
  const sx = d.x;
  const sy = d.y + 0.4;
  const dist = Math.max(0.6, Math.abs(tx - sx));
  const T = Math.max(0.2, dist / BOSS.dud.speed);
  const grav = 16;
  s.active = true;
  s.kind = 'dud';
  s.ret = false;
  s.x = s.px = sx;
  s.y = s.py = sy;
  s.vx = (tx - sx) / T;
  s.vy = (ty - sy + 0.5 * grav * T * T) / T;
  s.gravity = grav;
  s.dmg = BOSS.dud.dmg;
  s.age = 0;
  s.life = 3;
  s.rot = 0;
  w.events.emit('punt', sx, sy, dir, 0, 'dud');
}

export function updateEShots(w: World, dt: number): void {
  heroBox(w, hb);
  const c = w.cam;
  for (const s of w.eshots) {
    if (!s.active) continue;
    s.px = s.x;
    s.py = s.y;
    s.age += dt;
    if (s.kind === 'bullet' || s.kind === 'tracer') {
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      if (distBox(s.x, s.y, hb.x0, hb.y0, hb.x1, hb.y1) < s.r && !(s.rake && w.boss.rakeHit)) {
        if (hurtHero(w, s.x, 'bullet')) {
          if (s.rake) w.boss.rakeHit = true;
          s.active = false;
          continue;
        }
      }
      let t = w.phys.shotBlocked(s.px, s.py, s.x, s.y);
      const jt = jeepCover(w, s.px, s.py, s.x, s.y);
      if (jt >= 0 && (t < 0 || jt < t)) t = jt;
      if (t >= 0) {
        const hx = s.px + (s.x - s.px) * t;
        const hy = s.py + (s.y - s.py) * t;
        const mat = jt >= 0 && t === jt ? 'metal' : matAt(w, hx - Math.sign(s.vx) * 0.02, hy, 0.3);
        w.events.emit('spark', hx, hy, s.vx > 0 ? -1 : 1).surf = mat;
        if (s.fuse > 0) w.events.emit('hit', hx, hy, s.vx > 0 ? 1 : -1, 3, 'boss_mg').surf = mat;
        s.active = false;
        continue;
      }
      if (s.age > s.life || s.x < c.x - 3 || s.x > c.x + c.w + 3) s.active = false;
    } else if (s.kind === 'grenade') {
      if (!s.landed) {
        s.vy -= s.gravity * dt;
        s.x += s.vx * dt;
        s.y += s.vy * dt;
        s.rot += dt * 9;
        const floor = w.phys.supportY(s.x, s.py);
        if (s.y <= floor && s.vy < 0) {
          if (floor <= GEO.waterY + 0.01 && w.phys.pit(s.x)) {
            w.events.emit('splash', s.x, GEO.waterY, 0, 0, 'grenade');
            s.active = false;
            continue;
          }
          s.y = floor;
          s.landed = true;
          s.vx = 0;
          s.vy = 0;
          s.tx = s.x;
          s.ty = floor;
          w.events.emit('grenade_bounce', s.x, s.y);
        }
      } else {
        const sf = w.phys.supportY(s.x, s.y + 0.05);
        if (sf < s.y - 0.05) {
          s.landed = false;
          s.vy = 0;
        }
        s.fuse -= dt;
        if (s.fuse <= 0) {
          explode(w, s.x, s.y + 0.15, s.radius, 0, true, false, 'enemy_grenade');
          s.active = false;
        }
      }
      if (s.age > s.life) s.active = false;
    } else if (s.kind === 'cannon') {
      s.vy -= s.gravity * dt;
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      s.rot = Math.atan2(s.vy, s.vx);
      s.fuse -= dt;
      if (s.fuse <= 0 || (s.y <= s.ty && s.vy < 0)) {
        if (s.dud) {
          s.kind = 'dud';
          s.x = s.tx;
          s.y = s.ty;
          s.vx = s.vy = 0;
          s.landed = true;
          s.fuse = BOSS.dud.lie;
          s.rot = 0;
          w.events.emit('dud', s.x, s.y);
          if (!w.hintsDone.boot && !w.dudHinted) {
            w.dudHinted = true;
            w.dudHint = w.hintAt(s.x, s.y + 1.2, 'boot');
          }
        } else {
          explode(w, s.tx, s.ty + 0.15, s.radius, 0, true, false, 'cannon');
          s.active = false;
        }
      }
    } else if (s.kind === 'rocket' || s.kind === 'bomblet') {
      updateCast2Shot(w, s, dt);
    } else if (s.kind === 'mortar' || s.kind === 'vbomb') {
      updateL2Shot(w, s, dt);
    } else if (s.kind === 'arty') {
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      if (s.y <= s.ty || s.age > s.life) s.active = false;
    } else if (s.kind === 'dud') {
      s.fuse -= dt;
      if (w.dudHint && w.dudHint.on) {
        w.dudHint.x = s.x;
        w.dudHint.y = s.y + 1.2;
      }
      if (s.fuse <= 0) {
        w.events.emit('fizzle', s.x, s.y);
        s.active = false;
      }
    }
  }
  if (w.dudHint && w.dudHint.on) {
    let any = false;
    for (const s of w.eshots) if (s.active && s.kind === 'dud') any = true;
    if (!any) w.dudHint.on = false;
  }
}
