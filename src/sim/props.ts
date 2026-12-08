import { AMMO, BOOT, CAPTIVE, CHAIN, CRATE, DRUM, GEO, GRENADE, HEAVY, HERO, PICKUP, SANDBAGS } from '../data/defs';
import { explode } from './shots';
import { heroBox, hurtHero } from './hero';
import { alive, damageEnemy, enemyBox } from './enemies';
import { bossBoxes } from './boss';
import { Captive, Prop, type PickupKind } from './types';
import type { World } from './world';

const hb = { x0: 0, y0: 0, x1: 0, y1: 0 };
const eb = { x0: 0, y0: 0, x1: 0, y1: 0 };

export function initProps(w: World): void {
  const L = w.level;
  L.props.forEach((d, i) => {
    const p = new Prop();
    p.active = !d.low && !d.half;
    p.low = !!d.low;
    p.half = !!d.half;
    p.kind = d.k;
    p.x = p.px = d.x;
    p.y = p.py = d.y ?? 0;
    p.idx = i;
    p.drop = d.drop ?? '';
    p.grounded = true;
    p.on = w.phys.surfAt(p.x, p.y);
    if (d.k === 'drum') {
      p.w = DRUM.w;
      p.h = DRUM.h;
      p.hp = DRUM.hp;
    } else if (d.k === 'crate') {
      p.w = CRATE.w;
      p.h = CRATE.h;
      p.hp = CRATE.hp;
    } else {
      p.w = SANDBAGS.w;
      p.h = SANDBAGS.h;
      p.hp = 999;
      w.phys.addSurf('solid', p.x - p.w / 2 + 0.1, p.x + p.w / 2 - 0.1, p.y, p.y + p.h - 0.05, true, false);
    }
    w.props.push(p);
  });
  for (const d of L.captives) {
    const c = new Captive();
    c.active = true;
    c.kind = 'captive';
    c.x = c.px = c.postX = d.x;
    c.y = c.py = c.postY = d.y ?? 0;
    c.grounded = true;
    c.on = w.phys.surfAt(c.x, c.y);
    c.gives = d.gives;
    c.state = 'tied';
    c.anim = 'tied';
    c.face = -1;
    c.w = 0.7;
    c.h = 1.4;
    w.captives.push(c);
  }
}

export function spawnPickup(w: World, kind: PickupKind, x: number, y: number, vx: number, vy: number, n = 0): void {
  for (const p of w.pickups) {
    if (p.active) continue;
    p.active = true;
    p.kind = kind;
    p.x = p.px = x;
    p.y = p.py = y;
    p.vx = vx;
    p.vy = vy;
    p.grounded = false;
    p.on = -1;
    p.age = 0;
    p.n = n;
    p.bounces = 0;
    return;
  }
}

export function damageProp(w: World, p: Prop, dmg: number, dirX: number): void {
  if (!p.active || p.dead || p.kind === 'sandbags') return;
  p.hp -= dmg;
  p.flash = 1;
  if (p.kind === 'drum') {
    w.events.emit('drum_hit', p.x, p.y + 0.6);
    if (p.hp <= 0 && p.fuse < 0) p.fuse = 0.001;
  } else if (p.hp <= 0) breakCrate(w, p, dirX);
}

function breakCrate(w: World, p: Prop, dirX: number): void {
  p.dead = true;
  w.events.emit('crate_break', p.x, p.y + 0.4, dirX);
  w.events.emit('debris', p.x, p.y + 0.4, 0, 0, 'wood');
  if (p.drop) spawnPickup(w, p.drop, p.x, p.y + 0.5, dirX * 0.6, 5);
}

export function puntProp(w: World, p: Prop, dir: number): void {
  if (!p.active || p.dead || p.kind === 'sandbags') return;
  w.puntCount++;
  if (p.kind === 'crate') {
    w.events.emit('punt', p.x, p.y + 0.4, dir, 0, 'crate');
    breakCrate(w, p, dir);
    return;
  }
  p.flying = true;
  p.grounded = false;
  p.on = -1;
  p.vx = dir * BOOT.drumVx;
  p.vy = BOOT.drumVy;
  p.bounces = 0;
  p.puntT = 0;
  p.dropT = 0.12;
  w.events.emit('punt', p.x, p.y + 0.5, dir, 0, 'drum');
}

function blowDrum(w: World, p: Prop): void {
  p.dead = true;
  p.fuse = -1;
  p.flying = false;
  explode(w, p.x, p.y + 0.5, DRUM.radius, DRUM.dmg, true, true, 'drum', p.puntT < 9 ? 'punt' : '');
}

function flyDrum(w: World, p: Prop, dt: number): void {
  p.puntT += dt;
  p.vy -= BOOT.gravity * dt;
  p.rot += p.vx * dt * 1.6;
  if (p.dropT > 0) p.dropT -= dt;
  const r = w.phys.move(p, dt, false, true);
  if (p.y < GEO.waterY) {
    w.events.emit('splash', p.x, GEO.waterY, 1, 0, 'drum');
    p.dead = true;
    p.flying = false;
    return;
  }
  let boom = r.hitWall;
  if (!boom && p.puntT > 0.05) {
    for (const e of w.enemies) {
      if (!alive(e)) continue;
      enemyBox(e, eb);
      if (p.x + p.w / 2 > eb.x0 && p.x - p.w / 2 < eb.x1 && p.y + p.h > eb.y0 && p.y < eb.y1) {
        boom = true;
        if (e.ek === 'heavy') damageEnemy(w, e, HEAVY.drumDmg - DRUM.dmg, p.vx >= 0 ? 1 : -1, 'kick', 0, 'punt');
        break;
      }
    }
    if (!boom) {
      for (const b of bossBoxes(w)) {
        if (b.on && p.x + p.w / 2 > b.x0 && p.x - p.w / 2 < b.x1 && p.y + p.h > b.y0 && p.y < b.y1) boom = true;
      }
    }
    if (!boom) {
      for (const q of w.props) {
        if (q === p || !q.active || q.dead || q.kind !== 'drum') continue;
        if (Math.abs(q.x - p.x) < 0.7 && p.y < q.y + q.h && p.y + p.h > q.y) boom = true;
      }
    }
  }
  if (!boom && (p.grounded || r.bounced >= 0)) {
    p.bounces++;
    if (p.bounces >= 2) boom = true;
    else {
      p.vy = 5;
      p.vx *= 0.7;
      p.grounded = false;
      p.on = -1;
      w.events.emit('drum_hit', p.x, p.y + 0.3);
    }
  }
  if (boom) blowDrum(w, p);
}

export function updateProps(w: World, dt: number): void {
  for (const p of w.props) {
    if (!p.active || p.dead) continue;
    p.px = p.x;
    p.py = p.y;
    if (p.flash > 0) p.flash = Math.max(0, p.flash - dt * 8);
    if (p.flying) {
      flyDrum(w, p, dt);
      if (p.dead) continue;
    } else if (p.kind !== 'sandbags' && (!p.grounded || (p.on >= 0 && (!w.phys.surfs[p.on].on || p.y > w.phys.surfs[p.on].y + 0.01)))) {
      p.grounded = false;
      p.vy -= BOOT.gravity * dt;
      w.phys.move(p, dt, false, true);
      if (p.y < GEO.waterY) {
        w.events.emit('splash', p.x, GEO.waterY, 1, 0, p.kind);
        p.dead = true;
        continue;
      }
    }
    if (p.fuse >= 0) {
      p.fuse -= dt;
      if (p.fuse <= 0) blowDrum(w, p);
    }
  }
}

function freeCaptive(w: World, c: Captive): void {
  if (c.state !== 'tied') return;
  c.state = 'freed';
  c.st = 0;
  c.tossed = false;
  c.face = w.hero.x >= c.x ? 1 : -1;
  c.restartAnim('freed');
  w.captivesFreed++;
  w.addScore(CAPTIVE.score, c.x, c.y + 1.7);
  w.events.emit('captive_free', c.x, c.y + 0.8);
  if (w.chain.t > 0) w.chain.t = Math.min(CHAIN.lapse, w.chain.t + 1);
}

export function updateCaptives(w: World, dt: number): void {
  const h = w.hero;
  for (const c of w.captives) {
    if (!c.active) continue;
    c.px = c.x;
    c.py = c.y;
    c.animT += dt;
    if (c.state !== 'run' && (!c.grounded || (c.on >= 0 && !w.phys.surfs[c.on].on))) {
      c.grounded = false;
      c.vx = 0;
      c.vy -= 41.7 * dt;
      w.phys.move(c, dt, false, true);
      c.postX = c.x;
      c.postY = c.y;
      if (c.y < GEO.waterY) {
        w.events.emit('splash', c.x, GEO.waterY, 1, 0, 'captive');
        c.state = 'gone';
        c.active = false;
        continue;
      }
    }
    if (c.state === 'tied') {
      c.setAnim('tied');
      if (!h.down && Math.abs(h.x - c.x) < CAPTIVE.touch && Math.abs(h.y - c.y) < 1.2) freeCaptive(w, c);
    } else if (c.state === 'freed') {
      c.st += dt;
      if (!c.tossed && c.st >= CAPTIVE.tossAt) {
        c.tossed = true;
        c.gives.forEach((k, i) => {
          const dir = h.x >= c.x ? 1 : -1;
          spawnPickup(w, k, c.x + dir * 0.3, c.y + 1.1, dir * (1.2 + i * 0.9), 6.5 + i * 0.8);
        });
        w.events.emit('captive_thanks', c.x, c.y + 1.2);
      }
      if (c.st >= CAPTIVE.salute) {
        c.state = 'run';
        c.face = -1;
        c.restartAnim('run');
      }
    } else if (c.state === 'run') {
      c.vx = -CAPTIVE.runSpeed;
      c.vy -= 41.7 * dt;
      w.phys.move(c, dt, false, true);
      if (c.x < w.cam.x - 2 || c.y < GEO.waterY) {
        if (c.y < GEO.waterY) w.events.emit('splash', c.x, GEO.waterY, 1, 0, 'captive');
        c.state = 'gone';
        c.active = false;
      }
    }
  }
}

function collect(w: World, kind: PickupKind, n: number, x: number, y: number): void {
  const h = w.hero;
  switch (kind) {
    case 'mg':
    case 'shotgun':
    case 'launcher':
    case 'arc':
      h.ammo = kind;
      h.rounds = AMMO[kind].rounds;
      w.events.emit('pickup_weapon', x, y, 0, 0, kind);
      break;
    case 'grenades':
      h.grenades = Math.min(GRENADE.max, h.grenades + (n > 0 ? n : PICKUP.grenades));
      w.events.emit('pickup', x, y, 0, 0, kind);
      break;
    case 'heart':
      if (h.hp < HERO.hearts) h.hp++;
      else w.addScore(PICKUP.medalScore, x, y + 0.6);
      w.events.emit('pickup', x, y, 0, 0, kind);
      break;
    case 'medal':
      w.addScore(PICKUP.medalScore, x, y + 0.6);
      w.events.emit('pickup', x, y, 0, 0, kind);
      break;
  }
}

export function updatePickups(w: World, dt: number): void {
  const h = w.hero;
  heroBox(w, hb);
  for (const p of w.pickups) {
    if (!p.active) continue;
    p.px = p.x;
    p.py = p.y;
    p.age += dt;
    const under = p.grounded && p.on >= 0 ? w.phys.surfs[p.on] : null;
    if (!p.grounded || (under && (!under.on || p.y > under.y + 0.01))) {
      p.grounded = false;
      p.vy -= PICKUP.gravity * dt;
      const fv = p.vy;
      const r = w.phys.move(p, dt, false, true);
      p.x = Math.max(w.cam.x + 0.4, Math.min(w.cam.x + w.cam.w - 0.4, p.x));
      if (r.bounced >= 0) {
        if (p.bounces >= 1) {
          p.vy = 0;
          p.grounded = true;
          p.on = r.bounced;
        }
        p.bounces++;
      } else if (p.grounded && fv < -4 && p.bounces < 1) {
        p.bounces++;
        p.vy = -fv * 0.3;
        p.vx *= 0.5;
        p.grounded = false;
        p.on = -1;
      } else if (p.grounded) p.vx = 0;
      if (p.y < GEO.waterY) {
        w.events.emit('splash', p.x, GEO.waterY, 0, 0, 'pickup');
        p.active = false;
        continue;
      }
    }
    if (p.age > 0.3 && !h.down && hb.x1 + 0.2 > p.x - PICKUP.w / 2 && hb.x0 - 0.2 < p.x + PICKUP.w / 2 && hb.y0 < p.y + PICKUP.h + 0.2 && hb.y1 > p.y - 0.2) {
      p.active = false;
      collect(w, p.kind, p.n, p.x, p.y + 0.3);
    }
  }
}

export function updateScrap(w: World, dt: number): void {
  heroBox(w, hb);
  for (const z of w.scrap) {
    if (!z.active) continue;
    z.px = z.x;
    z.age += dt;
    if (!z.attached) {
      const step = z.vx * dt;
      z.x += step;
      z.left -= Math.abs(step);
      if (z.left <= 0 || z.x < w.lockX0 - 0.5) {
        z.active = false;
        w.events.emit('scrap_break', z.x, 0.4);
        continue;
      }
    }
    if (!z.hit && hb.x1 > z.x - z.w / 2 && hb.x0 < z.x + z.w / 2 && hb.y0 < z.h - 0.05) {
      if (hurtHero(w, z.x + 1, 'scrap')) z.hit = true;
    }
  }
}
