import { L3 as D } from '../../data/level3';
import { clamp } from '../core';
import { explode } from '../shots';
import type { InputFrame, Shot } from '../types';
import type { World } from '../world';
import { BARGE, BEAM, CABLE, COLUMN, FLAK, JET, PLANE, STORM } from './defs';
import { L, heroParked, newPlane, nid, rt, type BargeX, type FlakX, type PlaneX, type StrikeX } from './index';
import { startColumn } from './storm';
import type { Jet, Load } from './types';

type JetX = Required<Jet>;
type LoadX = Required<Load>;


function P(w: World): PlaneX {
  return L(w).plane as PlaneX;
}

function maxY(w: World): number {
  return Math.min(w.camTop - PLANE.topPad, 6.0);
}

function inPlane(p: PlaneX, x: number, y: number, r: number): boolean {
  const a = x >= p.x - PLANE.hw - r && x <= p.x + PLANE.hw + r && y >= p.y + PLANE.hy0 - r && y <= p.y + PLANE.hy1 + r;
  const b = x >= p.x - 2.2 - r && x <= p.x + 2.2 + r && y >= p.y + PLANE.fy0 - r && y <= p.y + PLANE.fy1 + r;
  return a || b;
}

function boxHitsPlane(p: PlaneX, x0: number, y0: number, x1: number, y1: number): boolean {
  const a = x1 >= p.x - PLANE.hw && x0 <= p.x + PLANE.hw && y1 >= p.y + PLANE.hy0 && y0 <= p.y + PLANE.hy1;
  const b = x1 >= p.x - 2.2 && x0 <= p.x + 2.2 && y1 >= p.y + PLANE.fy0 && y0 <= p.y + PLANE.fy1;
  return a || b;
}

function hitPlane(w: World, dmg: number, x: number, y: number, src: string): boolean {
  const p = P(w);
  if (p.state !== 'fly' && p.state !== 'taxi') return false;
  if (p.inv > 0 || L(w).phase !== 'flight') return false;
  p.armour = Math.max(0, p.armour - dmg);
  p.inv = PLANE.hurtInv;
  p.flash = 1;
  p.pilot = 'hurt';
  p.pilotT = 0;
  w.hitsTaken++;
  w.chainEnd();
  w.hitstop = Math.max(w.hitstop, 0.06);
  w.events.emit('plane_hit', x, y, p.armour, dmg, src);
  if (p.armour <= 0) {
    p.state = 'burn';
    p.t = 0;
    w.events.emit('plane_burn', p.x, p.y);
    w.heroDown();
  }
  return true;
}

export function flightMotion(w: World, dt: number): void {
  const s = L(w);
  if (s.phase !== 'flight' && s.phase !== 'landing') return;
  if (s.scrollV <= 0) return;
  w.scroll.on = true;
  w.scroll.v = s.scrollV;
  w.scrollDx = s.scrollV * dt;
}

function board(w: World): void {
  const s = L(w);
  const p = P(w);
  s.phase = 'flight';
  s.boarded = true;
  p.state = 'moored';
  p.t = 0;
  p.pilot = 'board';
  p.pilotT = 0;
  rt(w).tapT = -1;
  w.events.emit('plane_board', p.x, p.y);
  w.events.emit('ride_on', p.x, p.y, 0, 0, 'plane');
}

function shoot(w: World, p: PlaneX): void {
  const s = w.allocShot();
  if (!s) return;
  const g = p.gun === 0 ? PLANE.gunA : PLANE.gunB;
  p.gun = p.gun === 0 ? 1 : 0;
  const r = (p.nose * Math.PI) / 180;
  const c = Math.cos(r);
  const sn = Math.sin(r);
  const sc = L(w).scrollV;
  s.active = true;
  s.kind = 'bullet';
  s.ammo = 'carbine';
  s.x = s.px = p.x + g[0] * c - g[1] * sn;
  s.y = s.py = p.y + g[0] * sn + g[1] * c;
  s.vx = PLANE.roundV * c + sc;
  s.vy = PLANE.roundV * sn;
  s.dmg = PLANE.roundDmg;
  s.life = PLANE.roundLife;
  s.age = 0;
  s.knock = 0;
  s.gravity = 0;
  s.ret = false;
  s.bounces = 0;
  s.rot = r;
  if (rt(w).gunsN++ % 2 === 0) w.events.emit('plane_guns', s.x, s.y, p.nose);
}

function bomb(w: World, p: PlaneX, dvx: number, dmg: number): void {
  const s = w.allocShot();
  if (!s) return;
  const sc = L(w).scrollV;
  s.active = true;
  s.kind = 'fbomb';
  s.ammo = 'carbine';
  s.x = s.px = p.x + PLANE.bay[0];
  s.y = s.py = p.y + PLANE.bay[1];
  s.vx = sc + (p.vx - sc) * 0.6 + dvx;
  s.vy = Math.min(0, p.vy * 0.5);
  s.gravity = PLANE.bombG;
  s.dmg = dmg;
  s.life = 4;
  s.age = 0;
  s.rot = 0;
  s.ret = false;
  s.bounces = 0;
  w.events.emit('bomb_drop', s.x, s.y, dmg);
}

function targetAhead(w: World, p: PlaneX): boolean {
  const s = L(w);
  const r = (p.nose * Math.PI) / 180;
  const t = Math.tan(r);
  const line = (x: number): number => p.y + 0.7 + (x - p.x) * t;
  const near = (x: number, y: number, band: number): boolean => x > p.x + 1 && x < p.x + PLANE.autoRange && Math.abs(line(x) - y) < band && w.inView(x, -0.5);
  for (const j of s.jets as JetX[]) if (j.active && j.state !== 'fall' && near(j.x, j.y + 0.7, PLANE.autoBand)) return true;
  for (const b of s.barges as BargeX[]) if (b.active && b.state === 'float' && near(b.x, 1.2, 1.2)) return true;
  return false;
}

function control(w: World, inp: InputFrame, dt: number): void {
  const s = L(w);
  const p = P(w);
  const c = w.cam;
  const camX = c.x + s.scrollV * dt;
  const R = rt(w);
  if (inp.jumpPressed) R.tapT = 0;
  else if (R.tapT >= 0) R.tapT += dt;
  let climb = 0;
  if (inp.up || (inp.jump && (R.tapT < 0 || R.tapT > 0.2))) climb = 1;
  if (inp.down) climb = -1;
  if (R.tapT >= 0 && !inp.jump) {
    if (R.tapT <= 0.2 && p.rollCd <= 0 && p.state === 'fly') {
      p.state = 'roll';
      p.t = 0;
      p.rollCd = PLANE.rollCd;
      w.events.emit('plane_roll', p.x, p.y);
    }
    R.tapT = -1;
  }
  const vx = s.scrollV + inp.mx * PLANE.speed;
  const vy = climb * PLANE.speed;
  p.vx = vx;
  p.vy = vy;
  p.x = clamp(p.x + vx * dt, camX + PLANE.marginX, camX + c.w - PLANE.marginX);
  p.y = clamp(p.y + vy * dt, PLANE.minY, Math.max(PLANE.minY, maxY(w)));
  const want = PLANE.noseMax * climb;
  p.nose += clamp(want - p.nose, -PLANE.noseRate * dt, PLANE.noseRate * dt);
  p.firing = p.state !== 'roll' && (inp.fire || (inp.auto && targetAhead(w, p)));
  if (p.firing) {
    p.fireCd -= dt;
    if (p.fireCd <= 0) {
      p.fireCd = PLANE.fireCd;
      shoot(w, p);
    }
  } else p.fireCd = Math.max(0, p.fireCd - dt);
  if (inp.rollPressed && p.bombCd <= 0 && p.state === 'fly') {
    p.bombCd = PLANE.bombCd;
    bomb(w, p, 0, PLANE.bombDmg);
    p.pilot = 'bomb';
    p.pilotT = 0;
  }
  const h = w.hero;
  if (inp.grenadePressed && h.grenades > 0 && p.state === 'fly') {
    h.grenades--;
    for (const d of [-1.6, 0, 1.6]) bomb(w, p, d, 3);
    p.pilot = 'bomb';
    p.pilotT = 0;
  }
  if (p.pilot !== 'hurt' && p.pilot !== 'bomb') p.pilot = p.firing ? 'fire' : 'idle';
  else if (p.pilotT > 0.5) p.pilot = 'idle';
}

function landing(w: World, dt: number): void {
  const s = L(w);
  const p = P(w);
  const c = w.cam;
  const end = D.sternX - 0.42 * c.w;
  if (c.x >= end - 0.05) s.scrollV = Math.max(0, s.scrollV - dt * 14);
  if (s.scrollV <= 0.01) {
    s.scrollV = 0;
    w.scroll.on = false;
  }
  if (p.state === 'fly' || p.state === 'roll') {
    p.state = 'fly';
    const tx = D.sternX + 1.2;
    const ty = D.afterDeck.y - PLANE.waterline;
    const vx = Math.max(s.scrollV, 6);
    p.vx = vx;
    p.x = Math.min(p.x + vx * dt, tx);
    const k = clamp((tx - p.x) / 10, 0, 1);
    const yy = ty + 0.6 * k;
    p.vy = clamp((yy - p.y) * 3, -4, 4);
    p.y += p.vy * dt;
    p.nose = clamp(p.vy * 3, -8, 8);
    p.pilot = 'idle';
    p.firing = false;
    if (p.x >= tx - 0.01) {
      p.state = 'skid';
      p.t = 0;
      p.y = D.afterDeck.y - PLANE.waterline;
      p.vx = (D.wreckX - p.x) / PLANE.skidT * 1.6;
      p.nose = 0;
      w.events.emit('plane_skid', p.x, p.y);
    }
  } else if (p.state === 'skid') {
    p.t += dt;
    const k = clamp(p.t / PLANE.skidT, 0, 1);
    p.x += Math.max(0, D.wreckX - p.x) * Math.min(1, dt * 4);
    p.y = D.afterDeck.y - PLANE.waterline;
    if (k >= 1) {
      p.state = 'wreck';
      p.t = 0;
      p.pilot = 'leap';
      p.pilotT = 0;
      w.events.emit('plane_wreck', p.x, p.y);
      w.events.emit('pilot_leap', p.x, p.y + 1.2);
    }
  } else if (p.state === 'wreck') {
    p.t += dt;
    if (p.t >= PLANE.leapT && p.pilot === 'leap') {
      p.pilot = 'none';
      s.phase = 'deck';
      s.scrollV = 0;
      w.scroll.on = false;
      const h = w.hero;
      h.x = h.px = D.afterDeck.x1 - 1.0;
      h.y = h.py = D.afterDeck.y + 0.6;
      h.vx = 3.2;
      h.vy = 6;
      h.grounded = false;
      h.on = -1;
      h.face = 1;
      h.inv = Math.max(h.inv, 0.6);
      h.safeX = D.afterDeck.x1 + 1.5;
      h.safeY = 0;
      w.events.emit('ride_off', h.x, h.y, 0, 0, 'plane');
      return;
    }
  }
}

export function flightHero(w: World, inp: InputFrame, dt: number): boolean {
  const s = L(w);
  const h = w.hero;
  const p = P(w);
  if (s.phase === 'docks') {
    if (h.down || !h.grounded || h.x < D.boardX || w.phase !== 'play') return false;
    board(w);
  }
  if (s.phase !== 'flight' && s.phase !== 'landing') return false;
  if (p.state === 'wreck' && p.pilot === 'none') return false;
  p.pilotT += dt;
  if (h.down) {
    h.downT -= dt;
    heroParked(w, p.x);
    if (h.downT <= 0) w.respawn();
    return true;
  }
  if (p.rollCd > 0) p.rollCd -= dt;
  if (p.bombCd > 0) p.bombCd -= dt;
  if (p.inv > 0) p.inv -= dt;
  p.flash = Math.max(0, p.flash - dt * 5);
  p.px = p.x;
  p.py = p.y;
  p.prop += dt;
  if (s.phase === 'landing') {
    landing(w, dt);
    if ((s.phase as string) === 'deck') return false;
    heroParked(w, p.x);
    return true;
  }
  switch (p.state) {
    case 'moored':
      p.t += dt;
      p.y = -0.9 - PLANE.waterline;
      if (p.t >= PLANE.boardT) {
        p.state = 'taxi';
        p.t = 0;
        p.pilot = 'idle';
        w.events.emit('plane_taxi', p.x, p.y);
      }
      break;
    case 'taxi': {
      p.t += dt;
      const k = clamp(p.t / PLANE.taxiT, 0, 1);
      s.scrollV = PLANE.stream * Math.min(1, k * 1.4);
      p.vx = s.scrollV + 2.2 * (1 - k);
      p.x += p.vx * dt;
      const sea = -0.9 + 0.9 * clamp((p.x - D.moorX) / 6, 0, 1);
      let hop = 0;
      for (const at of PLANE.skipAt) {
        const u = (p.t - at) / 0.35;
        if (u > 0 && u < 1) hop = Math.max(hop, 0.45 * Math.sin(Math.PI * u));
        if (p.t - dt < at && p.t >= at) w.events.emit('plane_skip', p.x, sea, at);
      }
      const lift = clamp((p.t - 1.6) / 0.6, 0, 1);
      p.y = sea - PLANE.waterline + hop + lift * (PLANE.liftY - (sea - PLANE.waterline));
      p.nose = lift > 0 && lift < 1 ? 10 : hop * 8;
      p.firing = false;
      if (p.t >= PLANE.taxiT) {
        p.state = 'fly';
        p.t = 0;
        s.scrollV = PLANE.stream;
        w.events.emit('plane_lift', p.x, p.y);
      }
      break;
    }
    case 'fly':
    case 'roll':
      if (p.state === 'roll') {
        p.t += dt;
        p.roll = clamp(p.t / PLANE.rollT, 0, 1);
        if (p.t >= PLANE.rollT) {
          p.state = 'fly';
          p.t = 0;
          p.roll = 0;
        }
      }
      control(w, inp, dt);
      if (p.x >= PLANE.landAt) {
        s.phase = 'landing';
        p.state = 'fly';
        p.roll = 0;
        p.firing = false;
      }
      break;
    case 'burn':
      p.t += dt;
      p.vx = s.scrollV;
      p.x += p.vx * dt;
      p.vy = -1.4;
      p.y = Math.max(0.5, p.y + p.vy * dt);
      p.nose = Math.max(-14, p.nose - dt * 20);
      p.firing = false;
      p.pilot = 'hurt';
      break;
  }
  heroParked(w, p.x);
  return true;
}

function newFlak(w: World, x: number, y: number, src: FlakX['src']): void {
  const s = L(w);
  const f = (s.flak as FlakX[]).find((q) => !q.active);
  if (!f) return;
  f.active = true;
  f.id = nid(w);
  f.x = x;
  f.y = y;
  f.warn = FLAK.warn;
  f.t = 0;
  f.r = FLAK.r;
  f.src = src;
  w.events.emit('flak_warn', x, y, f.r, f.warn, src);
}

function predictX(w: World, p: PlaneX, t: number): number {
  return p.x + L(w).scrollV * t;
}

function spawnJets(w: World, y: number, n: number): void {
  const s = L(w);
  const c = w.cam;
  for (let i = 0; i < n; i++) {
    const j = (s.jets as JetX[]).find((q) => !q.active);
    if (!j) return;
    j.active = true;
    j.id = nid(w);
    j.x = j.px = c.x + c.w + 1 + i * 1.4;
    j.y = j.py = clamp(y + i * 1.1, PLANE.minY, Math.max(PLANE.minY, maxY(w) - 0.6));
    j.vx = s.scrollV;
    j.vy = 0;
    j.hp = JET.hp;
    j.face = -1;
    j.state = 'in';
    j.t = 0;
    j.rx = c.w * (0.7 + 0.14 * i);
    j.ry = j.y;
    j.shots = 0;
    j.flash = 0;
    j.rot = 0;
    w.events.emit('jet_in', j.x, j.y, i);
  }
}

function jetDown(w: World, j: JetX, how: string): void {
  j.state = 'fall';
  j.t = 0;
  j.vy = 2;
  w.addKill(200, j.x, j.y + 1.4);
  w.events.emit('jet_down', j.x, j.y + 0.7, 0, 0, how);
}

function tracer(w: World, x: number, y: number, tx: number, ty: number, v: number, owner: number): void {
  const e = w.allocEShot();
  if (!e) return;
  const sc = L(w).scrollV;
  const dx = tx - x;
  const dy = ty - y;
  const d = Math.max(0.1, Math.hypot(dx, dy));
  e.active = true;
  e.kind = 'tracer';
  e.x = e.px = x;
  e.y = e.py = y;
  e.vx = (dx / d) * v + sc;
  e.vy = (dy / d) * v;
  e.r = 0.16;
  e.age = 0;
  e.life = 3;
  e.ang = Math.atan2(dy, dx);
  e.owner = owner;
  e.rake = false;
  e.fuse = 0;
  e.landed = false;
  e.dud = false;
}

function updateJets(w: World, dt: number): void {
  const s = L(w);
  const p = P(w);
  const c = w.cam;
  for (const j of s.jets as JetX[]) {
    if (!j.active) continue;
    j.px = j.x;
    j.py = j.y;
    j.t += dt;
    j.flash = Math.max(0, j.flash - dt * 6);
    if (j.state === 'fall') {
      j.vy -= 20 * dt;
      j.x += (s.scrollV * 0.6) * dt;
      j.y += j.vy * dt;
      j.rot += dt * 9;
      if (j.y < 0) {
        w.events.emit('splash', j.x, 0, 1, 0, 'jetpack');
        j.active = false;
      }
      continue;
    }
    if (j.state === 'out') {
      j.x += (s.scrollV - 4) * dt;
      j.y += 4 * dt;
      if (j.y > w.camTop + 2 || j.x < c.x - 2) j.active = false;
      continue;
    }
    const tx = c.x + Math.min(c.w - 0.6, Math.max(j.rx, p.x - c.x + PLANE.hw + 1.0));
    const ty = j.ry + 0.25 * Math.sin(j.t * 3 + j.id);
    j.vx = s.scrollV + clamp((tx - j.x) * 2, -6, 6);
    j.vy = clamp((ty - j.y) * 3, -4, 4);
    j.x += j.vx * dt;
    j.y += j.vy * dt;
    if (j.state === 'in' && j.t >= JET.inT) {
      j.state = 'hover';
      j.t = 0;
    } else if (j.state === 'hover' && j.t >= 0.5 && w.inView(j.x, 0.8)) {
      j.state = 'aim';
      j.t = 0;
      w.events.emit('jet_aim', j.x, j.y + 0.9, JET.aimT);
    } else if (j.state === 'aim' && j.t >= JET.aimT) {
      j.state = 'fire';
      j.t = 0;
      tracer(w, j.x - 0.4, j.y + 0.9, predictX(w, p, 0.4), p.y, JET.roundV, j.id);
      j.shots++;
      w.events.emit('jet_fire', j.x - 0.4, j.y + 0.9, -1);
    } else if (j.state === 'fire' && j.t >= JET.fireT) {
      j.state = j.shots >= JET.shots ? 'out' : 'hover';
      j.t = 0;
      if (j.state === 'hover') j.ry = clamp(p.y + (j.ry > p.y ? 0.8 : -0.8), PLANE.minY, Math.max(PLANE.minY, maxY(w) - 0.4));
    }
    if (p.state === 'fly' || p.state === 'roll') {
      if (boxHitsPlane(p, j.x - JET.w / 2, j.y, j.x + JET.w / 2, j.y + JET.h)) {
        if (p.state === 'roll') {
          w.hopCount++;
          w.addChain(j.x, j.y + JET.h);
          w.events.emit('hop', j.x, j.y + JET.h, 0, 0, 'jetpack');
          w.events.emit('jet_knock', j.x, j.y + 0.7);
          jetDown(w, j, 'roll');
        } else {
          hitPlane(w, JET.touch, j.x, j.y + 0.7, 'jet');
          jetDown(w, j, 'ram');
        }
      }
    }
  }
}

function updateBarges(w: World, dt: number): void {
  const s = L(w);
  const p = P(w);
  const c = w.cam;
  const flying = p.state === 'fly' || p.state === 'roll';
  (s.barges as BargeX[]).forEach((b, i) => {
    if (!b.active) return;
    b.px = b.x;
    b.flash = Math.max(0, b.flash - dt * 6);
    if (b.state === 'sink') {
      b.t += dt;
      if (b.t >= BARGE.sinkT) {
        b.state = 'gone';
        b.active = false;
      }
      return;
    }
    const near = b.x > c.x - 1 && b.x < c.x + c.w + 1 && flying && s.phase === 'flight';
    if (!near) {
      b.aim = 0;
      return;
    }
    b.gunAng = Math.atan2(p.y - BARGE.h, p.x - b.x);
    b.cd -= dt;
    if (b.kind === 'flak') {
      if (b.cd <= 0 && Math.abs(b.x - p.x) < FLAK.range) {
        b.cd = FLAK.bargeCd;
        newFlak(w, predictX(w, p, FLAK.warn), p.y + 0.1, 'barge');
        w.events.emit('barge_fire', b.x, BARGE.h + 0.2, b.gunAng);
      }
    } else {
      if (b.cd <= BARGE.aimT && b.aim === 0) w.events.emit('barge_aim', b.x, BARGE.h + 0.2, BARGE.aimT);
      if (b.cd <= BARGE.aimT) b.aim = clamp(1 - b.cd / BARGE.aimT, 0, 1);
      if (b.cd <= 0) {
        b.cd = BARGE.picketCd;
        b.aim = 0;
        for (let k = 0; k < 3; k++) rt(w).burstQ.push({ t: k * 0.15, x: b.x, y: BARGE.h + 0.2, owner: b.id });
        w.events.emit('barge_fire', b.x, BARGE.h + 0.2, b.gunAng);
      }
      const beam = s.beams[i % s.beams.length] as Required<(typeof s.beams)[number]>;
      if (!beam.active || beam.owner !== b.id) {
        beam.active = true;
        beam.owner = b.id;
        beam.id = nid(w);
        beam.t = i;
        beam.hold = 0;
        beam.len = BEAM.len;
      }
      beam.t += dt;
      beam.x = b.x;
      beam.y = BARGE.h;
      beam.ang = Math.PI / 2 + BEAM.sweep * Math.sin(beam.t * BEAM.rate);
      const dx = p.x - beam.x;
      const dy = p.y - beam.y;
      const along = dx * Math.cos(beam.ang) + dy * Math.sin(beam.ang);
      const across = Math.abs(-dx * Math.sin(beam.ang) + dy * Math.cos(beam.ang));
      const inside = along > 0 && along < beam.len && across < BEAM.half + 0.4 && p.state === 'fly';
      if (beam.hold < 0) beam.hold = Math.min(0, beam.hold + dt);
      else if (inside) {
        beam.hold += dt;
        if (beam.hold >= BEAM.lock) {
          beam.hold = -0.8;
          w.events.emit('light_lock', p.x, p.y);
          newFlak(w, predictX(w, p, FLAK.warn), p.y, 'light');
          newFlak(w, predictX(w, p, FLAK.warn) + 1.6, p.y + 0.9, 'light');
        }
      } else beam.hold = Math.max(0, beam.hold - dt * 2);
    }
  });
  for (const beam of s.beams) {
    const b = s.barges.find((q) => q.id === beam.owner);
    if (beam.active && (!b || b.state !== 'float' || !(b.x > c.x - 4 && b.x < c.x + c.w + 4))) beam.active = false;
  }
  const burstQ = rt(w).burstQ;
  for (let k = burstQ.length - 1; k >= 0; k--) {
    const q = burstQ[k];
    q.t -= dt;
    if (q.t > 0) continue;
    burstQ.splice(k, 1);
    if (!flying) continue;
    tracer(w, q.x, q.y, predictX(w, p, 0.3), p.y, BARGE.roundV, q.owner);
  }
}

function hurtBarge(w: World, b: BargeX, dmg: number, x: number, y: number): void {
  if (b.state !== 'float') return;
  b.hp -= dmg;
  b.flash = 1;
  w.events.emit('barge_hit', x, y, b.hp, dmg, b.kind);
  if (b.hp <= 0) {
    b.state = 'sink';
    b.t = 0;
    w.addKill(b.kind === 'flak' ? 400 : 300, b.x, BARGE.h + 0.5);
    w.events.emit('barge_sink', b.x, BARGE.h, 0, 0, b.kind);
    explode(w, b.x, BARGE.h, 1.8, 0, false, true, 'barge');
  }
}

function updateFlak(w: World, dt: number): void {
  const s = L(w);
  const p = P(w);
  for (const f of s.flak as FlakX[]) {
    if (!f.active) continue;
    if (f.warn > 0) {
      f.warn -= dt;
      if (f.warn <= 0) {
        f.warn = 0;
        f.t = 0;
        w.events.emit('flak_burst', f.x, f.y, f.r, 0, f.src);
        if (inPlane(p, f.x, f.y, f.r * 0.75) && p.state === 'fly') hitPlane(w, FLAK.dmg, f.x, f.y, 'flak');
        for (const j of s.jets as JetX[]) if (j.active && j.state !== 'fall' && Math.hypot(j.x - f.x, j.y + 0.7 - f.y) < f.r) jetDown(w, j, 'flak');
      }
      continue;
    }
    f.t += dt;
    if (f.t >= FLAK.burst) f.active = false;
  }
}

function cableY(cb: { x0: number; y0: number; x1: number; y1: number; sag: number }, x: number): number {
  const u = (x - cb.x0) / (cb.x1 - cb.x0);
  return cb.y0 + (cb.y1 - cb.y0) * u - cb.sag * 4 * u * (1 - u);
}

function hazards(w: World): void {
  const s = L(w);
  const p = P(w);
  if (p.state !== 'fly') return;
  for (const cb of s.cables) {
    if (p.x + PLANE.hw < cb.x0 || p.x - PLANE.hw > cb.x1) continue;
    for (let x = p.x - PLANE.hw; x <= p.x + PLANE.hw; x += 0.4) {
      if (x < cb.x0 || x > cb.x1) continue;
      const y = cableY(cb, x);
      if (inPlane(p, x, y, 0.02)) {
        if (hitPlane(w, CABLE.dmg, x, y, 'cable')) w.events.emit('cable_hit', x, y);
        break;
      }
    }
  }
  for (const l of s.loads as LoadX[]) {
    if (l.kind !== 'hoist') continue;
    const hit = boxHitsPlane(p, l.x - l.w / 2, l.y - l.h / 2, l.x + l.w / 2, l.y + l.h / 2);
    if (hit && hitPlane(w, 2, l.x, l.y, 'load')) w.events.emit('load_hit', l.x, l.y, 0, 0, 'plane');
  }
  for (const b of s.barges as BargeX[]) {
    if (!b.active || b.state !== 'float') continue;
    if (boxHitsPlane(p, b.x - BARGE.hw, 0, b.x + BARGE.hw, BARGE.h)) {
      hitPlane(w, 2, b.x, BARGE.h, 'barge');
      p.y = Math.max(p.y, BARGE.h - PLANE.fy0 + 0.05);
    }
  }
  for (const e of w.eshots) {
    if (!e.active || (e.kind !== 'tracer' && e.kind !== 'bullet')) continue;
    if (inPlane(p, e.x, e.y, e.r)) {
      e.active = false;
      hitPlane(w, 1, e.x, e.y, 'round');
    }
  }
  for (const k of s.strikes as StrikeX[]) {
    if (!k.active || !k.col || k.warn > 0 || k.hit) continue;
    k.hit = true;
    if (k.target !== 'sea') continue;
    if (Math.abs(p.x - k.x) < STORM.colHalf + PLANE.hw * 0.7) {
      if (hitPlane(w, STORM.colDmg, k.x, p.y, 'bolt')) w.events.emit('bolt_plane', k.x, p.y);
    }
    for (const j of s.jets as JetX[]) if (j.active && j.state !== 'fall' && Math.abs(j.x - k.x) < STORM.colHalf) jetDown(w, j, 'bolt');
  }
}

export function updateFlight(w: World, dt: number): void {
  const s = L(w);
  const R = rt(w);
  if (s.phase !== 'flight' && s.phase !== 'landing') {
    if (R.burstQ.length) R.burstQ.length = 0;
    return;
  }
  const p = P(w);
  if (s.phase === 'flight' && (p.state === 'fly' || p.state === 'roll')) {
    D.flight.forEach((f, i) => {
      if (s.fired[i] || p.x < f.at) return;
      s.fired[i] = true;
      if (f.kind === 'jet') spawnJets(w, f.y ?? 3, f.n ?? 1);
      else if (f.kind === 'lane') {
        R.laneN = f.n ?? 10;
        R.laneT = 0.3;
      }
    });
    const z = D.storms.find((q) => q.col && p.x >= q.x0 && p.x <= q.x1);
    if (z) {
      R.colT -= dt;
      if (R.colT <= 0) {
        R.colT = COLUMN.every;
        startColumn(w, p.x + w.rng.range(COLUMN.ahead[0], COLUMN.ahead[1]));
      }
      s.storm = 1;
    } else {
      R.colT = 0.6;
      s.storm = Math.max(0.5, s.storm - dt * 0.5);
    }
    if (R.laneN > 0) {
      R.laneT -= dt;
      if (R.laneT <= 0) {
        R.laneT = FLAK.laneEvery;
        R.laneN--;
        const x = predictX(w, p, FLAK.warn) + 1.2;
        newFlak(w, x, p.y, 'ship');
        const side = R.laneN % 2 === 0 ? 1 : -1;
        const y2 = clamp(p.y + side * 1.7, PLANE.minY, Math.max(PLANE.minY, maxY(w)));
        if (Math.abs(y2 - p.y) > 1) newFlak(w, x + 0.8, y2, 'ship');
      }
    }
  }
  updateJets(w, dt);
  updateBarges(w, dt);
  updateFlak(w, dt);
  hazards(w);
}

function bombLate(w: World, b: Shot, dt: number): void {
  const s = L(w);
  b.px = b.x;
  b.py = b.y;
  b.vy -= b.gravity * dt;
  b.x += b.vx * dt;
  b.y += b.vy * dt;
  b.rot = Math.atan2(b.vy, b.vx);
  let hitB: BargeX | null = null;
  for (const q of s.barges as BargeX[]) {
    if (q.active && q.state === 'float' && b.x > q.x - BARGE.hw && b.x < q.x + BARGE.hw && b.y < BARGE.h) hitB = q;
  }
  if (hitB || b.y <= 0 || b.age > b.life) {
    b.active = false;
    const y = Math.max(0, b.y);
    if (hitB) {
      explode(w, b.x, y + 0.2, PLANE.bombR * (b.dmg >= PLANE.bombDmg ? 1 : 0.7), 0, false, b.dmg >= PLANE.bombDmg, 'fbomb');
      hurtBarge(w, hitB, b.dmg, b.x, y);
    } else {
      w.events.emit('splash', b.x, 0, 1, 0, 'fbomb');
      for (const q of s.barges as BargeX[]) if (q.active && q.state === 'float' && Math.abs(q.x - b.x) < BARGE.hw + PLANE.bombR * 0.5) hurtBarge(w, q, b.dmg * 0.5, b.x, 0.5);
    }
  }
}

export function flightLate(w: World, dt: number): void {
  const s = L(w);
  for (const b of w.shots) {
    if (!b.active) continue;
    if (b.kind === 'fbomb') {
      bombLate(w, b, dt);
      continue;
    }
    if (b.kind !== 'bullet' || (s.phase !== 'flight' && s.phase !== 'landing')) continue;
    for (const j of s.jets as JetX[]) {
      if (!j.active || j.state === 'fall') continue;
      if (segBox(b.px, b.py, b.x, b.y, j.x - JET.w / 2, j.y, j.x + JET.w / 2, j.y + JET.h)) {
        b.active = false;
        j.hp -= b.dmg;
        j.flash = 1;
        w.events.emit('hit', b.x, b.y, 1, 0, 'jetpack');
        if (j.hp <= 0) jetDown(w, j, 'shot');
        break;
      }
    }
    if (!b.active) continue;
    for (const q of s.barges as BargeX[]) {
      if (!q.active || q.state !== 'float') continue;
      if (segBox(b.px, b.py, b.x, b.y, q.x - BARGE.hw, 0, q.x + BARGE.hw, BARGE.h + 0.5)) {
        b.active = false;
        hurtBarge(w, q, b.dmg * 0.5, b.x, b.y);
        break;
      }
    }
    if (!b.active) continue;
    for (const l of s.loads as LoadX[]) {
      if (l.kind !== 'hoist') continue;
      if (segBox(b.px, b.py, b.x, b.y, l.x - l.w / 2, l.y - l.h / 2, l.x + l.w / 2, l.y + l.h / 2)) {
        b.active = false;
        w.events.emit('spark', b.x, b.y, -1).surf = 'metal';
        break;
      }
    }
  }
}

function segBox(x0: number, y0: number, x1: number, y1: number, bx0: number, by0: number, bx1: number, by1: number): boolean {
  const steps = 4;
  for (let i = 0; i <= steps; i++) {
    const x = x0 + ((x1 - x0) * i) / steps;
    const y = y0 + ((y1 - y0) * i) / steps;
    if (x >= bx0 && x <= bx1 && y >= by0 && y <= by1) return true;
  }
  return false;
}

export function flightRespawn(w: World, cp: number): void {
  const s = L(w);
  const p = P(w);
  const R = rt(w);
  R.burstQ.length = 0;
  R.laneN = 0;
  R.tapT = -1;
  R.colT = 0.6;
  s.scrollV = 0;
  w.scroll.on = false;
  if (cp < D.flightX0) {
    Object.assign(p, newPlane());
    s.phase = 'docks';
    s.boarded = false;
    return;
  }
  if (cp < D.sternX) {
    Object.assign(p, newPlane());
    s.phase = 'flight';
    s.boarded = true;
    p.state = 'fly';
    p.x = p.px = cp + 1.5;
    p.y = p.py = 3.0;
    p.pilot = 'idle';
    p.inv = 1.5;
    s.scrollV = PLANE.stream;
    heroParked(w, p.x);
    w.hero.px = w.hero.x;
    w.snapCamera();
    return;
  }
  s.phase = 'deck';
  if (p.state !== 'wreck') {
    Object.assign(p, newPlane());
    p.state = 'wreck';
    p.x = p.px = D.wreckX;
    p.y = p.py = D.afterDeck.y - PLANE.waterline;
  }
  p.pilot = 'none';
}
