import { GEO } from '../../data/defs';
import { clamp } from '../core';
import { alive, dropMedal, enemyBox, killEnemy, physics, stunEnemy } from '../enemies';
import { heroBox, hurtHero } from '../hero';
import { explode } from '../shots';
import { bossBoxes } from '../boss';
import type { Enemy, EnemyKind, EShot } from '../types';
import type { World } from '../world';
import { DIVER, SAPPER, WELDER } from './defs';
import { matAt, seaY } from './index';
import { liveRuns, rodKick } from './storm';

const hb = { x0: 0, y0: 0, x1: 0, y1: 0 };
const eb = { x0: 0, y0: 0, x1: 0, y1: 0 };

function distBox(x: number, y: number, b: { x0: number; y0: number; x1: number; y1: number }): number {
  const dx = Math.max(b.x0 - x, 0, x - b.x1);
  const dy = Math.max(b.y0 - y, 0, y - b.y1);
  return Math.sqrt(dx * dx + dy * dy);
}

function isL3Kind(k: EnemyKind): boolean {
  return k === 'sapper' || k === 'diver' || k === 'welder';
}

export function initL3Enemy(w: World, e: Enemy, k: EnemyKind): void {
  e.w = 0.7;
  e.h = 1.45;
  e.st = 0;
  e.cd = 0;
  e.burst = 0;
  e.acts = 0;
  e.hover = 0;
  e.vent = false;
  if (k === 'sapper') {
    e.hp = SAPPER.hp;
    e.score = 150;
    e.burst = 1;
    e.cd = SAPPER.charges;
    e.state = 'walk';
    e.restartAnim('run');
  } else if (k === 'welder') {
    e.hp = WELDER.hp;
    e.w = WELDER.w;
    e.h = WELDER.h;
    e.score = 300;
    e.cd = 1.2;
    e.state = 'walk';
    e.restartAnim('walk');
  } else {
    e.hp = DIVER.hp;
    e.score = 150;
    e.baseX = e.x;
    e.phase = 0;
    let wx = e.x;
    for (let d = 0.5; d <= 3.5; d += 0.25) {
      if (w.phys.pit(e.x + d) && !w.phys.pit(e.x + d - 0.25)) {
        wx = e.x + d + 0.7;
        e.phase = 1;
        break;
      }
      if (w.phys.pit(e.x - d) && !w.phys.pit(e.x - d + 0.25)) {
        wx = e.x - d - 0.7;
        e.phase = -1;
        break;
      }
    }
    e.x = e.px = wx;
    e.y = e.py = DIVER.underY;
    e.grounded = false;
    e.on = -1;
    e.hover = 1;
    e.perch = true;
    e.spot = 0;
    e.state = 'air';
    e.restartAnim('under');
    e.face = w.hero.x >= e.baseX ? 1 : -1;
    w.events.emit('diver_bubbles', e.x, seaY(e.x), DIVER.bubbles);
  }
}

function dropSatchel(w: World, e: Enemy, dud: boolean): void {
  const s = w.allocEShot();
  if (!s) return;
  const x = e.x + e.face * 0.53;
  const y = Math.max(GEO.waterY, w.phys.supportY(x, e.y + 0.4));
  s.active = true;
  s.kind = 'satchel';
  s.x = s.px = x;
  s.y = s.py = e.grounded ? y : e.y + 0.5;
  s.vx = 0;
  s.vy = 0;
  s.r = 0.25;
  s.age = 0;
  s.life = 60;
  s.landed = e.grounded;
  s.fuse = dud ? SAPPER.dudLie : SAPPER.fuse;
  s.dud = dud;
  s.radius = SAPPER.radius;
  s.tx = x;
  s.ty = y;
  s.owner = e.id;
  s.mark = 0;
  s.hp = 0;
  s.ang = 0;
  s.rot = 0;
  s.gravity = 20;
  w.events.emit(dud ? 'fumble' : 'satchel_plant', x, s.y, s.fuse, dud ? 1 : 0);
  if (!dud) w.events.emit('fuse_tick', x, s.y, s.fuse);
}

function sapper(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  e.st += dt;
  if (e.state === 'walk') {
    const dir = h.x >= e.x ? 1 : -1;
    e.face = dir;
    const want = h.x - dir * SAPPER.plantDist;
    const d = want - e.x;
    if (e.cd <= 0 || e.burst === 0) {
      e.state = 'recover';
      e.st = 0;
      e.face = (-dir) as 1 | -1;
      e.restartAnim('flee');
    } else if ((Math.abs(d) < 0.3 || Math.sign(d) !== dir || Math.abs(h.x - e.x) < SAPPER.plantDist) && e.grounded && w.inView(e.x, 0.6) && Math.abs(h.y - e.y) < 2) {
      e.vx = 0;
      e.state = 'aim';
      e.st = 0;
      e.restartAnim('plant');
      w.events.emit('sapper_plant', e.x, e.y, SAPPER.plantT);
    } else {
      e.vx = dir * SAPPER.speed;
      e.setAnim('run');
    }
  } else if (e.state === 'aim') {
    e.vx = 0;
    if (e.st >= SAPPER.plantT) {
      dropSatchel(w, e, false);
      e.cd--;
      e.burst = 0;
      e.state = 'recover';
      e.st = 0;
      e.face = (w.hero.x >= e.x ? -1 : 1) as 1 | -1;
      e.restartAnim('flee');
    }
  } else if (e.state === 'recover') {
    e.vx = e.face * SAPPER.fleeSpeed;
    if (Math.abs(e.x - e.px) < 0.001 && e.st > 0.3) e.vx = 0;
    if (e.st >= SAPPER.fleeT && e.cd > 0) {
      e.burst = 1;
      e.state = 'walk';
      e.st = 0;
      e.restartAnim('run');
    }
  } else if (e.state === 'stagger') {
    e.vx *= Math.max(0, 1 - dt * 8);
    if (e.st > 0.4) {
      e.state = 'walk';
      e.st = 0;
    }
  } else {
    e.state = 'walk';
  }
  physics(w, e, dt, false);
}

function harpoon(w: World, e: Enemy): void {
  const s = w.allocEShot();
  if (!s) return;
  const x = e.x + e.face * DIVER.muzzleX;
  const y = e.y + DIVER.muzzleY;
  s.active = true;
  s.kind = 'harpoon';
  s.x = s.px = x;
  s.y = s.py = y;
  s.vx = e.face * DIVER.harpoonV;
  s.vy = 0;
  s.r = 0.14;
  s.age = 0;
  s.life = DIVER.harpoonLife;
  s.landed = false;
  s.fuse = 0;
  s.ang = e.face > 0 ? 0 : Math.PI;
  s.tx = e.face;
  s.owner = e.id;
  s.dud = false;
  s.hp = 0;
  w.events.emit('harpoon_fire', x, y, e.face);
}

function diver(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  e.st += dt;
  const sea = seaY(e.x);
  if (e.spot === 0) {
    e.state = 'air';
    e.perch = true;
    e.hover = 1;
    e.y = DIVER.underY;
    e.vx = e.vy = 0;
    e.setAnim('under');
    if (e.st >= DIVER.bubbles && w.inView(e.baseX, 0.8)) {
      e.spot = 1;
      e.st = 0;
      e.state = 'idle';
      e.perch = false;
      e.y = e.py = sea;
      e.restartAnim('surface');
      w.events.emit('diver_surface', e.x, sea);
    }
    return;
  }
  if (e.spot === 1) {
    e.vx = 0;
    e.y = sea;
    e.face = h.x >= e.x ? 1 : -1;
    if (e.st >= DIVER.surfaceT) {
      e.spot = 2;
      e.st = 0;
      e.restartAnim('climb');
      if (e.phase !== 0) {
        e.x = e.px = e.baseX + e.phase * 0.35;
        e.face = (-e.phase) as 1 | -1;
      }
      w.events.emit('diver_climb', e.x, sea);
    }
    return;
  }
  if (e.spot === 2) {
    e.vx = 0;
    const top = Math.max(0, w.phys.staticSupportY(e.baseX, 3));
    e.y = sea + (top - sea) * clamp(e.st / DIVER.climbT, 0, 1);
    if (e.st >= DIVER.climbT) {
      e.spot = 3;
      e.st = 0;
      e.x = e.px = e.baseX;
      e.y = e.py = top;
      e.hover = 0;
      e.grounded = true;
      e.on = w.phys.surfAt(e.x, top);
      e.state = 'walk';
      e.cd = 0.7;
      e.restartAnim('idle');
    }
    return;
  }
  e.cd -= dt;
  if (e.state === 'aim') {
    e.vx = 0;
    if (e.burst === 0 && e.st >= DIVER.aimT) {
      e.burst = 1;
      harpoon(w, e);
    }
    if (e.st >= DIVER.aimT + DIVER.fireT) {
      e.state = 'walk';
      e.st = 0;
      e.cd = DIVER.cycle;
      e.restartAnim('idle');
    }
  } else if (e.state === 'stagger') {
    e.vx *= Math.max(0, 1 - dt * 8);
    if (e.st > 0.4) {
      e.state = 'walk';
      e.st = 0;
    }
  } else {
    e.state = 'walk';
    e.face = h.x >= e.x ? 1 : -1;
    const d = Math.abs(h.x - e.x);
    if (d > DIVER.fight + 0.5) {
      e.vx = e.face * DIVER.speed;
      e.setAnim('walk');
    } else if (d < 1.4 && !w.phys.pit(e.x - e.face * 0.7)) {
      e.vx = -e.face * DIVER.speed;
      e.setAnim('walk');
    } else {
      e.vx = 0;
      e.setAnim('idle');
    }
    if (e.cd <= 0 && w.canAttack(e.x, e.y, e.h) && Math.abs(h.y - e.y) < 1.4 && d > 0.9) {
      e.state = 'aim';
      e.st = 0;
      e.burst = 0;
      e.vx = 0;
      e.restartAnim('fire.deck', DIVER.aimT - 0.1);
      w.events.emit('diver_aim', e.x, e.y + DIVER.muzzleY, e.face, DIVER.aimT);
    }
  }
  physics(w, e, dt, false);
}

function welder(w: World, e: Enemy, dt: number): void {
  const h = w.hero;
  e.st += dt;
  e.cd -= dt;
  const d = h.x - e.x;
  const ad = Math.abs(d);
  if (e.state === 'aim') {
    e.vx = 0;
    if (e.burst === 0 && e.st >= WELDER.jabWind) {
      e.burst = 1;
      heroBox(w, hb);
      const x0 = e.face > 0 ? e.x + 0.2 : e.x - 1.45;
      const x1 = e.face > 0 ? e.x + 1.45 : e.x - 0.2;
      w.events.emit('welder_jab', e.x + e.face * 0.98, e.y + 1.1, e.face);
      if (hb.x1 > x0 && hb.x0 < x1 && hb.y1 > e.y + 0.5 && hb.y0 < e.y + 1.6) hurtHero(w, e.x, 'torch');
    }
    if (e.st >= WELDER.jabWind + WELDER.jabT) {
      e.state = 'walk';
      e.st = 0;
      e.burst = 0;
      e.cd = Math.max(e.cd, 0.8);
      e.restartAnim('walk');
    }
  } else if (e.state === 'swing') {
    e.vx = 0;
    if (e.burst === 0 && e.st >= WELDER.crawl) {
      e.burst = 1;
      liveRuns(w, e.x - WELDER.reach, e.x + WELDER.reach, e.y, WELDER.live, 'torch', true);
      w.events.emit('torch_live', e.x - WELDER.reach, e.y, e.x + WELDER.reach, WELDER.live);
    }
    if (e.st >= WELDER.crawl + 0.35) {
      e.state = 'walk';
      e.st = 0;
      e.burst = 0;
      e.cd = WELDER.groundCd;
      e.restartAnim('walk');
    }
  } else if (e.state === 'recover') {
    e.vent = true;
    if (e.st % 0.7 < dt) e.face = (-e.face) as 1 | -1;
    e.vx = e.face * 3;
    e.setAnim('bonk');
    if (e.st >= WELDER.bonkT) {
      w.events.emit('bottle_burst', e.x - e.face * 0.3, e.y + 1.5);
      killEnemy(w, e, e.face, 'explosion');
      return;
    }
  } else if (e.state === 'stagger') {
    e.vx *= Math.max(0, 1 - dt * 8);
    if (e.st > 0.5) {
      e.state = 'walk';
      e.st = 0;
      e.restartAnim('walk');
    }
  } else {
    e.state = 'walk';
    e.face = d >= 0 ? 1 : -1;
    const level = Math.abs(h.y - e.y) < 1.2;
    if (ad < WELDER.jabRange + 0.15 && level && w.canAttack(e.x, e.y, e.h)) {
      e.state = 'aim';
      e.st = 0;
      e.burst = 0;
      e.vx = 0;
      e.restartAnim('jab', WELDER.jabWind - 0.15);
      w.events.emit('welder_jab_warn', e.x + e.face * 0.98, e.y + 1.1, e.face, WELDER.jabWind);
    } else if (ad < WELDER.groundRange && e.cd <= 0 && e.grounded && matAt(e.x, e.y) === 'steel' && w.inView(e.x, 0.5)) {
      e.state = 'swing';
      e.st = 0;
      e.burst = 0;
      e.vx = 0;
      e.restartAnim('ground');
      w.events.emit('torch_ground', e.x + e.face * 0.62, e.y + 0.1, WELDER.crawl, WELDER.reach);
    } else if (ad > 1.0) {
      e.vx = e.face * WELDER.speed;
      e.setAnim('walk');
    } else {
      e.vx = 0;
      e.setAnim('idle');
    }
  }
  physics(w, e, dt, false);
}

export function updateL3Enemy(w: World, e: Enemy, dt: number): void {
  if (e.ek === 'sapper') sapper(w, e, dt);
  else if (e.ek === 'diver') diver(w, e, dt);
  else welder(w, e, dt);
}

export function hopL3(w: World, e: Enemy, top: number): boolean {
  if (!isL3Kind(e.ek)) return false;
  const h = w.hero;
  if (e.ek === 'sapper') {
    if (e.burst === 1) {
      e.burst = 0;
      dropSatchel(w, e, true);
    }
    killEnemy(w, e, h.face, 'kick', 'hop');
    dropMedal(w, e);
  } else if (e.ek === 'diver') {
    if (e.hover > 0) {
      e.spot = 0;
      e.st = DIVER.bubbles - DIVER.stun;
      e.state = 'air';
      e.perch = true;
      e.y = DIVER.underY;
      w.events.emit('splash', e.x, seaY(e.x), 1, 0, 'diver');
    } else if (e.state === 'stun') {
      killEnemy(w, e, h.face, 'kick', 'hop');
      dropMedal(w, e);
    } else stunEnemy(w, e, DIVER.stun);
  } else {
    e.acts++;
    if (e.acts >= 2) {
      e.state = 'recover';
      e.st = 0;
      e.vent = true;
      e.restartAnim('bonk');
      w.events.emit('bottle_burst', e.x - e.face * 0.3, e.y + 1.5, 0, 1);
    } else {
      e.state = 'stagger';
      e.st = 0;
      e.vx = 0;
      e.restartAnim('hurt');
      w.events.emit('bottle_hop', e.x - e.face * 0.3, e.y + 1.5, e.acts);
    }
  }
  w.events.emit('bonk', e.x, top);
  w.addChain(e.x, top);
  return true;
}

export function welderArmour(e: Enemy, dmg: number, dirX: number, src: string): number {
  if (e.vent) return dmg * 2;
  if (src === 'arc') return dmg * WELDER.arcMul;
  if ((src === 'bullet' || src === 'pellet') && e.state !== 'stun' && Math.sign(dirX) === -e.face) return dmg * WELDER.front;
  return dmg;
}

export function kickL3(w: World, e: Enemy, f: number): boolean {
  if (e.ek !== 'welder' || e.state === 'recover') return false;
  e.state = 'stagger';
  e.st = 0;
  e.vx = f * 2;
  e.restartAnim('hurt');
  w.events.emit('punt', e.x, e.y + 0.6, f, 0, 'welder');
  w.events.emit('stagger', e.x, e.y + 1.2, f);
  return true;
}

export function kickL3Things(w: World, x0: number, x1: number, y0: number, y1: number, f: number): void {
  if (!w.l3) return;
  rodKick(w, x0, x1, y0, y1, f);
  const h = w.hero;
  for (const s of w.eshots) {
    if (!s.active || s.kind !== 'satchel' || !s.landed) continue;
    if (s.x < x0 - 0.3 || s.x > x1 + 0.3 || Math.abs(s.y - h.y) > 0.7) continue;
    s.landed = false;
    s.owner = -2;
    s.dud = false;
    s.vx = (f * SAPPER.kickDist) / SAPPER.kickT;
    s.vy = 0.5 * 20 * SAPPER.kickT;
    s.y += 0.3;
    s.age = 0;
    w.puntCount++;
    w.events.emit('punt', s.x, s.y, f, 0, 'satchel');
  }
}

function touching(w: World, x: number, y: number, r: number): boolean {
  for (const e of w.enemies) {
    if (!alive(e) || e.state === 'air') continue;
    enemyBox(e, eb);
    if (distBox(x, y, eb) < r) return true;
  }
  for (const b of bossBoxes(w)) if (b.on && distBox(x, y, b) < r) return true;
  return false;
}

function satchelBurst(w: World, s: EShot, kicked: boolean): void {
  s.active = false;
  explode(w, s.x, s.y + 0.2, SAPPER.radius, SAPPER.dmg, !kicked, false, 'satchel', kicked ? 'punt' : '', '', SAPPER.bossDmg);
}

function satchel(w: World, s: EShot, dt: number): void {
  s.px = s.x;
  s.py = s.y;
  if (!s.landed) {
    s.vy -= 20 * dt;
    s.x += s.vx * dt;
    s.y += s.vy * dt;
    s.rot += dt * 10;
    const kicked = s.owner === -2;
    if (kicked && (touching(w, s.x, s.y + 0.2, 0.35) || !w.phys.clear(s.px, s.py + 0.2, s.x, s.y + 0.2))) {
      satchelBurst(w, s, true);
      return;
    }
    const floor = w.phys.supportY(s.x, s.py);
    if (s.y <= floor && s.vy < 0) {
      if (floor <= GEO.waterY + 0.01 && w.phys.pit(s.x)) {
        w.events.emit('splash', s.x, GEO.waterY, 0, 0, 'satchel');
        s.active = false;
        return;
      }
      if (kicked) {
        s.y = floor;
        satchelBurst(w, s, true);
        return;
      }
      s.y = floor;
      s.vx = s.vy = 0;
      s.landed = true;
    }
    if (s.age > 4) s.active = false;
    return;
  }
  const sf = w.phys.supportY(s.x, s.y + 0.05);
  if (sf < s.y - 0.05) {
    s.landed = false;
    s.vy = 0;
    return;
  }
  s.fuse -= dt;
  if (s.dud) {
    if (s.fuse <= 0) {
      w.events.emit('fizzle', s.x, s.y);
      s.active = false;
    }
    return;
  }
  const tick = Math.floor(s.fuse / SAPPER.tick);
  if (tick !== s.mark) {
    s.mark = tick;
    if (s.fuse > 0) w.events.emit('fuse_tick', s.x, s.y, s.fuse);
  }
  if (s.fuse <= 0) satchelBurst(w, s, false);
}

function harpoonShot(w: World, s: EShot, dt: number): void {
  s.px = s.x;
  s.py = s.y;
  if (s.landed) {
    s.fuse -= dt;
    if (s.fuse <= 0) s.active = false;
    return;
  }
  s.x += s.vx * dt;
  heroBox(w, hb);
  if (distBox(s.x, s.y, hb) < s.r && hurtHero(w, s.px, 'harpoon')) {
    s.active = false;
    return;
  }
  const t = w.phys.shotBlocked(s.px, s.py, s.x, s.y);
  if (t >= 0) {
    s.x = s.px + (s.x - s.px) * t;
    s.landed = true;
    s.vx = 0;
    s.fuse = DIVER.stuck;
    w.events.emit('harpoon_stick', s.x, s.y, s.tx);
    return;
  }
  const c = w.cam;
  if (s.age > s.life || s.x < c.x - 2 || s.x > c.x + c.w + 2) s.active = false;
}

export function updateCastL3(w: World): void {
  for (const e of w.enemies) {
    if (!e.active || e.ek !== 'sapper' || e.burst !== 1) continue;
    if (e.state === 'dead' || e.state === 'tumble') {
      e.burst = 0;
      dropSatchel(w, e, e.state === 'tumble');
    }
  }
}

export function lateCast(w: World, dt: number): void {
  for (const s of w.eshots) {
    if (!s.active) continue;
    if (s.kind === 'satchel') satchel(w, s, dt);
    else if (s.kind === 'harpoon') harpoonShot(w, s, dt);
  }
}
