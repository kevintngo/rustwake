import { GEO, HAZ } from '../data/defs';
import { KIT } from './kitAtlas';
import { distBox, segBox } from './core';
import { alive, damageEnemy, enemyBox, killEnemy, launchBody } from './enemies';
import { heroBox, hurtHero } from './hero';
import { explode } from './shots';
import { Hazard, type HazardDef, type HazardKind } from './types';
import type { Surf } from './geom';
import type { World } from './world';

const hb = { x0: 0, y0: 0, x1: 0, y1: 0 };
const eb = { x0: 0, y0: 0, x1: 0, y1: 0 };

const LOG_HW = KIT.log.size[0] / 2;
const LOG_HH = KIT.log.size[1] / 2;
const LOG_TOP = KIT.log.top;
const CHUNK_HW = KIT.chunk[0] / 2;
const CHUNK_HH = KIT.chunk[1] / 2;
const RUBBLE_HW = KIT.rubble[0] / 2;
const RUBBLE_H = KIT.rubble[1];
const BOULDER_R = KIT.boulderR;
const DRIFT_TOP = KIT.driftTop;
const BOOM_TOP = KIT.boom.top;
const GATE = KIT.gate;
const FMINE_R = KIT.floatMine.r;
const DRIFT_RISE = 0.6;
const FMINE_DUCK = 0.5;

export interface DriftLane {
  def: number;
  x0: number;
  x1: number;
  t: number;
  every: number;
}

function alloc(w: World, kind: HazardKind | 'firepatch'): Hazard {
  let z = w.hazards.find((q) => !q.active && q.def < 0 && q.kind === kind);
  if (!z) {
    z = new Hazard();
    w.hazards.push(z);
  }
  const surf = z.surf;
  Object.assign(z, new Hazard());
  z.surf = surf;
  z.active = true;
  z.kind = kind;
  z.id = w.newId();
  return z;
}

function surfOf(w: World, z: Hazard): Surf | null {
  return z.surf >= 0 ? w.phys.surfs[z.surf] : null;
}

function giveSurf(w: World, z: Hazard, kind: 'solid' | 'oneway', x0: number, x1: number, y0: number, y1: number, blocksShots: boolean): Surf {
  let s = surfOf(w, z);
  if (!s) {
    s = w.phys.addSurf(kind, x0, x1, y0, y1, false, blocksShots);
    z.surf = w.phys.surfs.length - 1;
  }
  s.kind = kind;
  s.x0 = x0;
  s.x1 = x1;
  s.y0 = y0;
  s.y = s.py = y1;
  s.on = true;
  s.blocksShots = blocksShots;
  s.heroOnly = false;
  s.vx = s.vy = 0;
  return s;
}

function surfOff(w: World, z: Hazard): void {
  const s = surfOf(w, z);
  if (s) s.on = false;
}

export function initHazards(w: World): void {
  const L = w.level;
  L.hazards.forEach((d, i) => {
    if (d.kind === 'drift_log') {
      const lane: DriftLane = { def: i, x0: d.x, x1: d.x + (d.w ?? 30), t: 0, every: d.trig ?? HAZ.drift.every };
      w.driftLanes.push(lane);
      const gap = HAZ.drift.v * lane.every;
      const half = KIT.boat.size[0] / 2;
      const moored = (L.vehicles ?? []).filter((v) => v.moor && v.x !== undefined);
      for (let x = lane.x1 - HAZ.drift.w - 0.5; x >= lane.x0; x -= gap) {
        if (moored.some((v) => x < v.x! + half && x + HAZ.drift.w > v.x! - half)) continue;
        spawnDriftLog(w, lane, x);
      }
      return;
    }
    const z = new Hazard();
    w.hazards.push(z);
    z.active = true;
    z.kind = d.kind;
    z.id = w.newId();
    z.def = i;
    z.dir = d.dir ?? 1;
    setup(w, z, d);
  });
}

export function resetHazards(w: World, cp: number): void {
  const L = w.level;
  for (const z of w.hazards) {
    if (z.def < 0 && z.kind === 'sandbags' && z.active && z.x > cp + 0.5) {
      surfOff(w, z);
      z.active = false;
      continue;
    }
    if (z.def < 0) continue;
    const d = L.hazards[z.def];
    if (!d || d.kind === 'drift_log') continue;
    const x = d.kind === 'log_swing' ? Math.min(d.trig ?? d.x, d.x) : d.x;
    if (x <= cp + 0.5) continue;
    surfOff(w, z);
    const surf = z.surf;
    const def = z.def;
    Object.assign(z, new Hazard());
    z.surf = surf;
    z.def = def;
    z.active = true;
    z.kind = d.kind;
    z.id = w.newId();
    z.dir = d.dir ?? 1;
    setup(w, z, d);
  }
  clearSolid(w);
}

function setup(w: World, z: Hazard, d: HazardDef): void {
  const P = w.phys;
  const y = d.y ?? P.staticSupportY(d.x, 30);
  z.x = z.px = d.x;
  z.y = z.py = y;
  z.w = d.w ?? 1;
  switch (d.kind) {
    case 'log_swing': {
      z.state = 'set';
      z.pivotX = d.x;
      z.pivotY = d.y ?? 6;
      z.len = d.len ?? 4.8;
      z.ang = -z.dir * HAZ.log.setAng;
      z.w = LOG_HW * 2;
      z.h = LOG_HH * 2;
      placeLog(z);
      z.px = z.x;
      z.py = z.y;
      const s = giveSurf(w, z, 'oneway', z.x - LOG_HW + 0.1, z.x + LOG_HW - 0.1, z.y + LOG_TOP, z.y + LOG_TOP, false);
      s.on = false;
      break;
    }
    case 'spikes':
      z.state = 'whole';
      z.w = KIT.spikes[0];
      z.h = KIT.spikes[1];
      z.hp = 1;
      giveSurf(w, z, 'solid', z.x - z.w / 2 + 0.1, z.x + z.w / 2 - 0.1, y, y + z.h, false);
      break;
    case 'mine':
      z.state = 'idle';
      z.w = KIT.mine[0];
      z.h = 0.17;
      z.hp = HAZ.mine.hp;
      break;
    case 'wire':
      z.state = 'whole';
      z.w = d.w ?? 2;
      z.h = KIT.wire[1];
      break;
    case 'rockfall':
      z.state = 'idle';
      z.w = RUBBLE_HW * 2;
      z.h = RUBBLE_H;
      break;
    case 'boulder':
      z.state = 'idle';
      z.y = z.py = y + BOULDER_R;
      z.w = BOULDER_R * 2;
      z.h = BOULDER_R * 2;
      z.len = d.len ?? HAZ.boulder.len;
      giveSurf(w, z, 'solid', z.x - BOULDER_R * 0.6, z.x + BOULDER_R * 0.6, y, y + BOULDER_R * 2 - 0.05, true);
      break;
    case 'barrage':
      z.state = 'idle';
      z.w = d.w ?? HAZ.barrage.w;
      break;
    case 'sandbags':
      z.state = 'whole';
      z.w = KIT.sandbags[0];
      z.h = KIT.sandbags[1];
      z.hp = HAZ.sandbags.hp;
      giveSurf(w, z, 'solid', z.x - z.w / 2 + 0.05, z.x + z.w / 2 - 0.05, y, y + z.h, true);
      break;
    case 'float_mine':
      z.state = 'float';
      z.y = z.py = GEO.waterY + KIT.floatMine.above;
      z.w = FMINE_R * 2;
      z.hp = HAZ.floatMine.hp;
      z.phase = d.x * 0.9;
      break;
    case 'boom': {
      z.state = 'whole';
      z.y = z.py = GEO.waterY;
      z.w = d.w ?? HAZ.boom.w;
      z.hp = HAZ.boom.hp;
      z.phase = d.x * 0.5;
      giveSurf(w, z, 'oneway', z.x, z.x + z.w, z.y + BOOM_TOP, z.y + BOOM_TOP, false);
      break;
    }
    case 'gate':
      z.state = 'whole';
      z.y = z.py = GEO.waterY;
      z.w = (GATE.w / 2) * 2;
      z.h = GATE.above;
      z.hp = HAZ.gate.hp;
      giveSurf(w, z, 'solid', z.x + GATE.deck[0], z.x + GATE.deck[1], z.y - GATE.below, z.y + GATE.deck[2], true);
      break;
    default:
      break;
  }
}

export function placeSandbags(w: World, x: number, y: number): Hazard {
  const z = alloc(w, 'sandbags');
  z.x = z.px = x;
  z.y = z.py = y;
  z.state = 'whole';
  z.w = KIT.sandbags[0];
  z.h = KIT.sandbags[1];
  z.hp = HAZ.sandbags.hp;
  giveSurf(w, z, 'solid', x - z.w / 2 + 0.05, x + z.w / 2 - 0.05, y, y + z.h, true);
  clearSolid(w);
  w.events.emit('cover', x, y, 0, 0, 'sandbags');
  return z;
}

function spawnDriftLog(w: World, lane: DriftLane, x: number, rise = false): Hazard {
  const z = alloc(w, 'drift_log');
  z.state = 'float';
  z.x = z.px = x;
  z.w = HAZ.drift.w;
  z.h = KIT.driftHang;
  z.phase = x * 0.7 + lane.def;
  z.vx = HAZ.drift.v;
  z.dir = 1;
  z.load = 0;
  z.dip = rise ? DRIFT_RISE : 0;
  z.y = z.py = GEO.waterY + DRIFT_TOP - z.dip;
  z.len = lane.x1;
  giveSurf(w, z, 'oneway', z.x, z.x + z.w, z.y, z.y, false);
  if (z.dip >= DRIFT_TOP) w.phys.surfs[z.surf].on = false;
  return z;
}

export function spawnFirepatch(w: World, x: number, y: number, width: number): void {
  const z = alloc(w, 'firepatch');
  z.state = 'burn';
  z.x = z.px = x;
  z.y = z.py = y;
  z.w = width;
  z.h = HAZ.fire.h;
  z.t = HAZ.fire.t;
  z.byHero = true;
  w.events.emit('fire_start', x, y, width);
}

function placeLog(z: Hazard): void {
  const r = z.len + KIT.log.ringY;
  z.x = z.pivotX + r * Math.sin(z.ang);
  z.y = z.pivotY - r * Math.cos(z.ang);
}

function hullOver(w: World, x0: number, x1: number, inset = 0): boolean {
  const half = KIT.boat.size[0] / 2 - inset;
  for (const v of w.vehicles) {
    if (!v.active || v.state === 'gone' || v.state === 'wreck') continue;
    if (v.x + half > x0 && v.x - half < x1) return true;
  }
  return false;
}

function underHull(w: World, z: Hazard): boolean {
  return hullOver(w, z.x, z.x + z.w, 0.4);
}

export function hazardMotion(w: World, dt: number): void {
  const P = w.phys;
  const t = P.clock;
  for (const z of w.hazards) {
    if (!z.active) continue;
    z.px = z.x;
    z.py = z.y;
    const s = surfOf(w, z);
    switch (z.kind) {
      case 'log_swing': {
        if (z.state === 'swing' || z.state === 'hang') {
          const g = 41.7 / (z.len + KIT.log.ringY);
          if (z.state === 'swing') {
            const before = z.av;
            z.av += (-g * Math.sin(z.ang) - HAZ.log.damp * z.av) * dt;
            if (before * z.dir > 0 && z.av * z.dir <= 0) {
              z.state = 'hang';
              z.t = 0;
            }
          } else {
            const target = HAZ.log.sway * Math.sin((z.t / HAZ.log.swayPer) * Math.PI * 2);
            z.av += (-g * Math.sin(z.ang - target) - HAZ.log.hangDamp * z.av) * dt;
          }
          z.ang += z.av * dt;
          placeLog(z);
          if (s) {
            s.on = z.state === 'hang';
            if (s.on && s.kind !== 'solid' && Math.abs(z.av) < 0.25 && Math.abs(z.ang) < 0.15) {
              s.kind = 'solid';
              s.y0 = s.y - LOG_TOP - LOG_HH;
            }
            P.place(s, z.x - LOG_HW + 0.1, z.y + LOG_TOP, dt);
          }
        }
        break;
      }
      case 'drift_log': {
        if (!s) break;
        const loaded = P.load[z.surf] === true;
        if (z.state === 'float') {
          if (loaded) z.load += dt;
          z.dip = loaded ? Math.min(HAZ.drift.dip, z.dip + 0.5 * dt) : Math.max(0, z.dip - 0.5 * dt);
          if (z.load >= HAZ.drift.sinkAfter || z.x + z.w >= z.len || underHull(w, z)) {
            z.state = 'sink';
            z.t = 0;
            w.events.emit('bubble', z.x + z.w / 2, GEO.waterY);
          }
        } else if (z.state === 'sink') {
          z.dip += HAZ.drift.sinkV * dt;
          if (z.dip > DRIFT_TOP + 0.45) {
            z.state = 'gone';
            z.active = false;
            s.on = false;
            break;
          }
        }
        z.x += z.vx * dt;
        z.y = GEO.waterY + DRIFT_TOP + 0.04 * Math.sin((t / 2.6) * Math.PI * 2 + z.phase) - z.dip;
        P.place(s, z.x, z.y, dt);
        s.on = z.dip < DRIFT_TOP;
        break;
      }
      case 'boom': {
        if (!s || z.state !== 'whole') break;
        const loaded = P.load[z.surf] === true;
        z.dip = loaded ? Math.min(0.05, z.dip + 0.4 * dt) : Math.max(0, z.dip - 0.4 * dt);
        z.y = GEO.waterY + 0.025 * Math.sin((t / 2.8) * Math.PI * 2 + z.phase) - z.dip;
        P.place(s, z.x, z.y + BOOM_TOP, dt);
        break;
      }
      case 'float_mine':
        if (z.state === 'float') {
          let under = false;
          for (const q of w.hazards) {
            if (q.active && q.kind === 'drift_log' && z.x > q.x - 0.3 && z.x < q.x + q.w + 0.3) under = true;
          }
          for (const v of w.vehicles) {
            if (v.active && v.owner !== 'hero' && v.state !== 'gone' && Math.abs(v.x - z.x) < KIT.boat.size[0] / 2 + 0.3) under = true;
          }
          z.dip = under ? Math.min(FMINE_DUCK, z.dip + 1.5 * dt) : Math.max(0, z.dip - 1.5 * dt);
          z.y = GEO.waterY + KIT.floatMine.above + 0.04 * Math.sin((t / 2.4) * Math.PI * 2 + z.phase) - z.dip;
        }
        break;
    }
  }
}

function ko(w: World, z: Hazard, e: World['enemies'][number], dir: number, launch: boolean): void {
  if (!alive(e)) return;
  if (launch && e.ek !== 'nest') launchBody(w, e, dir);
  else killEnemy(w, e, dir, 'explosion', 'punt');
  if (z.byHero) w.addChain(e.x, e.y + e.h);
}

function heroIn(w: World, x0: number, y0: number, x1: number, y1: number): boolean {
  heroBox(w, hb);
  return !w.hero.down && hb.x1 > x0 && hb.x0 < x1 && hb.y1 > y0 && hb.y0 < y1;
}

function clearSolid(w: World): void {
  const P = w.phys;
  P.unstick(w.hero, true);
  for (const e of w.enemies) if (e.active) P.unstick(e, false);
  for (const p of w.props) if (p.active && !p.dead) P.unstick(p, false);
  for (const p of w.pickups) if (p.active) P.unstick(p, false);
  for (const c of w.captives) if (c.active) P.unstick(c, false);
}

export function updateHazards(w: World, dt: number): void {
  const h = w.hero;
  for (const lane of w.driftLanes) {
    lane.t += dt;
    if (lane.t >= lane.every) {
      if (hullOver(w, lane.x0, lane.x0 + HAZ.drift.w)) continue;
      lane.t -= lane.every;
      spawnDriftLog(w, lane, lane.x0, true);
    }
  }
  let inWire = false;
  for (const z of w.hazards) {
    if (!z.active) continue;
    z.t += dt;
    switch (z.kind) {
      case 'log_swing':
        logRules(w, z);
        break;
      case 'spikes':
        if (z.state === 'whole') {
          if (heroIn(w, z.x - z.w / 2 - 0.06, z.y, z.x + z.w / 2 + 0.06, z.y + z.h + 0.06)) {
            if (hurtHero(w, z.x, 'spikes', 3)) h.vy = 7;
          }
          for (const e of w.enemies) {
            if (!e.active || e.state !== 'tumble') continue;
            if (Math.abs(e.x - z.x) < z.w / 2 + 0.3 && e.y < z.y + z.h) breakSpikes(w, z);
          }
        }
        break;
      case 'mine':
        mineRules(w, z);
        break;
      case 'wire':
        if (z.state !== 'whole') break;
        if (!h.down && h.x > z.x && h.x < z.x + z.w && h.y - z.y < 0.5) {
          inWire = true;
          const before = h.wireT;
          h.wireT += dt;
          const tick = (tt: number): number => (tt < HAZ.wire.first ? -1 : Math.floor((tt - HAZ.wire.first) / HAZ.wire.every));
          if (tick(h.wireT) > tick(before)) hurtHero(w, h.x - h.face, 'wire', HAZ.wire.knock);
        }
        for (const e of w.enemies) {
          if (!alive(e) || e.state === 'air' || e.ek === 'nest') continue;
          if (e.x > z.x && e.x < z.x + z.w && e.y - z.y < 0.5) {
            e.x = e.px + (e.x - e.px) * HAZ.wire.slow;
            e.hazT += dt;
            if (e.hazT >= HAZ.wire.every) {
              e.hazT = 0;
              damageEnemy(w, e, HAZ.wire.enemyDmg, 0, 'kick', 0);
            }
          }
        }
        break;
      case 'rockfall':
        rockRules(w, z, dt);
        break;
      case 'boulder':
        boulderRules(w, z, dt);
        break;
      case 'barrage':
        barrageRules(w, z, dt);
        break;
      case 'firepatch':
        z.t -= 2 * dt;
        if (z.t <= 0) {
          z.active = false;
          break;
        }
        if (heroIn(w, z.x - z.w / 2, z.y, z.x + z.w / 2, z.y + z.h)) hurtHero(w, z.x, 'fire');
        for (const e of w.enemies) {
          if (!alive(e) || e.ek === 'nest') continue;
          if (Math.abs(e.x - z.x) < z.w / 2 && e.y < z.y + z.h) ko(w, z, e, e.x >= z.x ? 1 : -1, false);
        }
        break;
      case 'drift_log':
        break;
      case 'float_mine':
        if (z.state === 'float' && !h.down && Math.abs(h.x - z.x) < FMINE_R + 0.2 && h.y < z.y + FMINE_R && h.y > z.y - 0.6) {
          z.byHero = true;
          burstFloatMine(w, z);
        }
        break;
      case 'sandbags':
        if (z.state === 'burst') break;
        for (const e of w.enemies) {
          if (!e.active || e.state !== 'tumble' || Math.abs(e.vx) < 2.5) continue;
          if (Math.abs(e.x - z.x) < z.w / 2 + 0.45 && e.y < z.y + z.h && e.y + 1 > z.y) {
            hurtSandbags(w, z, 4);
            e.vx = -e.vx * 0.25;
          }
        }
        break;
      case 'boom':
      case 'gate':
        break;
    }
  }
  if (!inWire) h.wireT = 0;
}

function logRules(w: World, z: Hazard): void {
  const h = w.hero;
  if (z.state === 'set') {
    const d = w.level.hazards[z.def];
    const tx = d.trig ?? z.pivotX - z.dir * 1.5;
    const gy = w.phys.staticSupportY(tx, z.pivotY);
    const trips = (x: number, px: number, y: number, grounded: boolean): boolean =>
      grounded && y - gy < 0.3 && ((px - tx) * (x - tx) <= 0 || Math.abs(x - tx) < 0.05);
    let by = 0;
    if (!h.down && trips(h.x, h.px, h.y, h.grounded)) by = 1;
    for (const e of w.enemies) if (!by && alive(e) && trips(e.x, e.px, e.y, e.grounded)) by = 2;
    if (by) releaseLog(w, z, by === 1);
    return;
  }
  if (z.state === 'creak') {
    if (z.t >= HAZ.log.creak) {
      z.state = 'swing';
      z.t = 0;
      z.av = 0;
      w.events.emit('log_swing', z.x, z.y, z.dir);
    }
    return;
  }
  if (z.state !== 'swing') return;
  const speed = Math.abs(z.av) * z.len;
  if (speed < HAZ.log.hitSpeed) return;
  const dir = z.av >= 0 ? 1 : -1;
  const x0 = z.x - LOG_HW;
  const x1 = z.x + LOG_HW;
  const y0 = z.y - LOG_HH - 0.1;
  const y1 = z.y + LOG_HH + 0.1;
  for (const e of w.enemies) {
    if (!alive(e) || e.ek === 'nest') continue;
    enemyBox(e, eb);
    if (eb.x1 < x0 || eb.x0 > x1 || eb.y1 < y0 || eb.y0 > y1) continue;
    w.events.emit('log_hit', e.x, e.y + 0.8, dir, 0, e.ek);
    ko(w, z, e, dir, true);
  }
  if (heroIn(w, x0, y0, x1, y1)) {
    if (hurtHero(w, z.x - dir * 3, 'log', HAZ.log.heroKnock)) {
      h.vy = HAZ.log.heroVy;
      w.events.emit('log_hit', h.x, h.y + 0.8, dir, 1, 'hero');
    }
  }
}

export function releaseLog(w: World, z: Hazard, byHero: boolean): void {
  if (z.state !== 'set') return;
  z.state = 'creak';
  z.t = 0;
  z.byHero = byHero;
  const d = w.level.hazards[z.def];
  w.events.emit('log_creak', d.trig ?? z.pivotX, w.phys.staticSupportY(d.trig ?? z.pivotX, z.pivotY), z.dir);
}

function breakSpikes(w: World, z: Hazard): void {
  if (z.state !== 'whole') return;
  z.state = 'broken';
  z.h = 0.25;
  surfOff(w, z);
  w.events.emit('spike_break', z.x, z.y + 0.4);
  w.events.emit('debris', z.x, z.y + 0.5, 0, 0, 'wood');
}

function mineRules(w: World, z: Hazard): void {
  const h = w.hero;
  if (z.state === 'idle') {
    const on = (x: number, y: number, g: boolean): boolean => g && Math.abs(x - z.x) < HAZ.mine.step && Math.abs(y - z.y) < 0.15;
    let by = 0;
    if (!h.down && on(h.x, h.y, h.grounded)) by = 1;
    for (const e of w.enemies) if (!by && alive(e) && e.ek !== 'nest' && on(e.x, e.y, e.grounded)) by = 2;
    if (by) {
      z.state = 'armed';
      z.t = 0;
      z.byHero = by === 1;
      w.events.emit('mine_arm', z.x, z.y);
    }
  } else if (z.state === 'armed' && z.t >= HAZ.mine.arm) burstMine(w, z);
}

function burstMine(w: World, z: Hazard): void {
  if (z.state === 'gone') return;
  z.state = 'gone';
  z.active = false;
  explode(w, z.x, z.y + 0.2, HAZ.mine.r, HAZ.mine.dmg, true, false, 'mine', z.byHero ? 'punt' : '', 'mine');
}

function burstFloatMine(w: World, z: Hazard): void {
  if (z.state !== 'float') return;
  z.state = 'gone';
  z.active = false;
  explode(w, z.x, z.y, HAZ.floatMine.blast, HAZ.floatMine.dmg, true, false, 'mine', z.byHero ? 'punt' : '', 'mine');
}

function rockRules(w: World, z: Hazard, dt: number): void {
  const h = w.hero;
  const d = w.level.hazards[z.def];
  if (z.state === 'idle') {
    const tx = d.trig ?? z.x;
    if (!h.down && h.x > tx - HAZ.rock.back && h.x < tx + HAZ.rock.ahead && h.y < z.y) {
      z.state = 'warn';
      z.t = 0;
      z.byHero = true;
      const ground = w.phys.staticSupportY(z.x, z.y - 0.5);
      w.events.emit('rock_warn', z.x, ground, HAZ.rock.warn);
    }
  } else if (z.state === 'warn') {
    if (z.t >= HAZ.rock.warn) {
      z.state = 'fall';
      z.t = 0;
      z.y = z.py = z.y - CHUNK_HH;
      z.vy = 0;
    }
  } else if (z.state === 'fall') {
    z.vy -= HAZ.rock.gravity * dt;
    z.y += z.vy * dt;
    const ground = w.phys.staticSupportY(z.x, z.py - CHUNK_HH + 0.05);
    const x0 = z.x - CHUNK_HW;
    const x1 = z.x + CHUNK_HW;
    const y0 = z.y - CHUNK_HH;
    for (const e of w.enemies) {
      if (!alive(e)) continue;
      enemyBox(e, eb);
      if (eb.x1 < x0 || eb.x0 > x1 || eb.y1 < y0 || eb.y0 > z.y + CHUNK_HH) continue;
      w.events.emit('boulder_crush', e.x, e.y + 0.5, 0, 0, e.ek);
      ko(w, z, e, e.x >= z.x ? 1 : -1, false);
    }
    if (heroIn(w, x0, y0, x1, z.y + CHUNK_HH)) hurtHero(w, z.x, 'rock');
    if (y0 <= ground) {
      z.state = 'rubble';
      z.t = 0;
      z.vy = 0;
      z.h = RUBBLE_H;
      z.y = ground + z.h;
      giveSurf(w, z, 'solid', z.x - RUBBLE_HW, z.x + RUBBLE_HW, ground, z.y, true);
      clearSolid(w);
      w.events.emit('rock_land', z.x, ground);
      w.events.emit('debris', z.x, ground + 0.5, 0, 0, 'stone');
      w.hitstop = Math.max(w.hitstop, 0.05);
    }
  }
}

function boulderRules(w: World, z: Hazard, dt: number): void {
  const h = w.hero;
  const d = w.level.hazards[z.def];
  const r = BOULDER_R;
  if (z.state === 'idle') {
    const tx = d.trig ?? z.x + z.dir * 4;
    if (!h.down && (h.x - tx) * z.dir >= 0) {
      z.state = 'warn';
      z.t = 0;
      z.byHero = true;
      w.events.emit('boulder_start', z.x, z.y, z.dir);
    }
    return;
  }
  if (z.state === 'warn') {
    if (z.t >= HAZ.boulder.warn) {
      surfOff(w, z);
      z.state = 'roll';
      z.t = 0;
      z.vx = z.dir * HAZ.boulder.speed;
      z.vy = 0;
      z.load = 0;
    }
    return;
  }
  if (z.state !== 'roll') return;
  const P = w.phys;
  const nx = z.x + z.vx * dt;
  const bottom = z.y - r;
  const ground = P.staticSupportY(nx, bottom + HAZ.boulder.stepUp);
  if (ground > bottom + 0.02 && ground - bottom > HAZ.boulder.stepUp - 0.01) {
    boulderGone(w, z);
    return;
  }
  for (const q of w.hazards) {
    if (!q.active || q === z) continue;
    const front = nx + z.dir * r;
    const solid = (q.kind === 'spikes' && q.state === 'whole') || (q.kind === 'sandbags' && q.state !== 'burst') || (q.kind === 'rockfall' && q.state === 'rubble');
    if (!solid) continue;
    const qx0 = q.kind === 'rockfall' ? q.x - RUBBLE_HW : q.x - q.w / 2;
    const qx1 = q.kind === 'rockfall' ? q.x + RUBBLE_HW : q.x + q.w / 2;
    const qy0 = q.kind === 'rockfall' ? q.y - q.h : q.y;
    if (front < qx0 || front > qx1 || bottom > qy0 + q.h - 0.05 || bottom + 2 * r < qy0) continue;
    if (q.kind === 'spikes') breakSpikes(w, q);
    else {
      if (q.kind === 'sandbags') hurtSandbags(w, q, HAZ.sandbags.hp);
      boulderGone(w, z);
      return;
    }
  }
  z.load += Math.abs(nx - z.x);
  z.x = nx;
  z.ang += (z.vx / r) * dt;
  if (bottom > ground + 0.01) {
    z.vy -= HAZ.boulder.gravity * dt;
    z.y = Math.max(ground + r, z.y + z.vy * dt);
    if (z.y - r <= ground + 0.001) {
      z.vy = 0;
      w.events.emit('land', z.x, ground, 8, 0, 'boulder');
    }
  } else {
    z.y = ground + r;
    z.vy = 0;
  }
  if (z.y - r < GEO.waterY + 0.1 && P.pit(z.x)) {
    w.events.emit('splash', z.x, GEO.waterY, 1, 0, 'boulder');
    boulderGone(w, z);
    return;
  }
  for (const e of w.enemies) {
    if (!alive(e)) continue;
    enemyBox(e, eb);
    if (distBox(z.x, z.y, eb.x0, eb.y0, eb.x1, eb.y1) > r) continue;
    w.events.emit('boulder_crush', e.x, e.y + 0.4, z.dir, 0, e.ek);
    ko(w, z, e, z.dir, false);
  }
  heroBox(w, hb);
  if (!h.down && distBox(z.x, z.y, hb.x0, hb.y0, hb.x1, hb.y1) < r - 0.05 && h.y < z.y + r * 0.55) {
    if (hurtHero(w, z.x - z.dir * 2, 'boulder', HAZ.boulder.heroKnock)) h.vy = 7;
  }
  if (z.load >= z.len) boulderGone(w, z);
}

function boulderGone(w: World, z: Hazard): void {
  z.state = 'gone';
  z.active = false;
  w.events.emit('debris', z.x, z.y, 0, 0, 'stone');
}

const PATTERN = [0, -2.1, 1.7, -0.6, 2.6, -1.5, 0.9];

function barrageRules(w: World, z: Hazard, dt: number): void {
  const h = w.hero;
  const B = HAZ.barrage;
  const inside = !h.down && h.x > z.x && h.x < z.x + z.w;
  if (inside && z.state === 'idle') {
    z.state = 'active';
    z.t = B.every;
    z.load = 0;
  }
  if (z.state === 'active') {
    if (!inside && z.marks.length === 0) {
      z.state = 'idle';
      z.t = 0;
    } else if (inside && z.t >= B.every) {
      z.t = 0;
      const k = Math.floor(z.load) % PATTERN.length;
      z.load++;
      let mx = h.x + h.vx * B.lead * 0.8 + PATTERN[k];
      mx = Math.max(z.x + 0.5, Math.min(z.x + z.w - 0.5, mx));
      const my = w.phys.staticSupportY(mx, Math.max(0, h.grounded ? h.y : h.y - 0.5) + 0.1);
      z.marks.push({ x: mx, y: my, t: B.lead, r: B.r });
      w.events.emit('barrage_mark', mx, my, B.lead);
    }
  }
  for (let i = z.marks.length - 1; i >= 0; i--) {
    const m = z.marks[i];
    const before = m.t;
    m.t -= dt;
    const gy = m.y;
    if (before > B.fall && m.t <= B.fall) {
      const s = w.allocEShot();
      if (s) {
        s.active = true;
        s.kind = 'arty';
        s.x = s.px = m.x;
        s.y = s.py = gy + B.fallH;
        s.vx = 0;
        s.vy = -B.fallH / B.fall;
        s.ang = -Math.PI / 2;
        s.age = 0;
        s.life = B.fall + 0.05;
        s.tx = m.x;
        s.ty = gy;
        s.radius = m.r;
        s.landed = false;
      }
    }
    if (m.t <= 0) {
      z.marks.splice(i, 1);
      explode(w, m.x, gy + 0.1, m.r, B.dmg, true, false, 'shell', 'punt', 'shell');
    }
  }
}

export function gateBlocks(w: World, x0: number, y0: number, x1: number, y1: number): boolean {
  for (const z of w.hazards) {
    if (!z.active || z.kind !== 'gate' || z.state !== 'whole') continue;
    if (segBox(x0, y0, x1, y1, z.x + GATE.deck[0], z.y, z.x + GATE.deck[1], z.y + GATE.top) >= 0) return true;
  }
  return false;
}

export function traceHazards(w: World, x0: number, y0: number, x1: number, y1: number, segBox: (a: number, b: number, c: number, d: number, e: number, f: number, g: number, h: number) => number, best: number): { t: number; z: Hazard | null } {
  let t = best;
  let hit: Hazard | null = null;
  for (const z of w.hazards) {
    if (!z.active) continue;
    let bx0 = 0;
    let by0 = 0;
    let bx1 = 0;
    let by1 = 0;
    if (z.kind === 'log_swing' && z.state === 'set') {
      const d = w.level.hazards[z.def];
      const px = d.trig ?? z.pivotX;
      const gy = w.phys.staticSupportY(px, z.pivotY);
      bx0 = px - 0.15;
      bx1 = px + 0.15;
      by0 = gy;
      by1 = gy + 0.55;
    } else if (z.kind === 'mine' && z.state !== 'gone') {
      bx0 = z.x - 0.35;
      bx1 = z.x + 0.35;
      by0 = z.y;
      by1 = z.y + 0.25;
    } else if (z.kind === 'float_mine' && z.state === 'float') {
      bx0 = z.x - 0.4;
      bx1 = z.x + 0.4;
      by0 = z.y - 0.3;
      by1 = z.y + 0.4;
    } else if (z.kind === 'boom' && z.state === 'whole') {
      bx0 = z.x + z.w / 2 - 0.35;
      bx1 = z.x + z.w / 2 + 0.35;
      by0 = z.y;
      by1 = z.y + BOOM_TOP;
    } else if (z.kind === 'gate' && z.state === 'whole') {
      bx0 = z.x + GATE.deck[0];
      bx1 = z.x + GATE.deck[1];
      by0 = z.y;
      by1 = z.y + GATE.top;
    } else continue;
    const tt = segBox(x0, y0, x1, y1, bx0, by0, bx1, by1);
    if (tt >= 0 && tt < t) {
      t = tt;
      hit = z;
    }
  }
  return { t, z: hit };
}

export function shootHazard(w: World, z: Hazard, dmg: number): 'wood' | 'metal' | 'water' {
  switch (z.kind) {
    case 'log_swing':
      releaseLog(w, z, true);
      return 'wood';
    case 'mine':
      z.hp -= dmg;
      if (z.hp <= 0) {
        z.byHero = true;
        burstMine(w, z);
      }
      return 'metal';
    case 'float_mine':
      z.hp -= dmg;
      if (z.hp <= 0) {
        z.byHero = true;
        burstFloatMine(w, z);
      }
      return 'metal';
    case 'boom':
      z.hp -= dmg;
      if (z.hp <= 0) smashBoom(w, z, true);
      return 'wood';
    case 'gate':
      return 'wood';
    default:
      return 'wood';
  }
}

export function smashBoom(w: World, z: Hazard, byHero: boolean): void {
  if (z.state !== 'whole') return;
  z.state = 'smashed';
  z.byHero = byHero;
  surfOff(w, z);
  w.events.emit('debris', z.x + z.w / 2, z.y + 0.6, 0, 0, 'wood');
  w.events.emit('splash', z.x + z.w / 2, GEO.waterY, 1, 0, 'boom');
}

export function burstGate(w: World, z: Hazard, byHero: boolean): void {
  if (z.state !== 'whole') return;
  z.state = 'burst';
  z.byHero = byHero;
  const top = z.y + GATE.deck[2];
  giveSurf(w, z, 'oneway', z.x + GATE.deck[0], z.x + GATE.deck[1], top, top, false);
  w.events.emit('debris', z.x, z.y + 1.6, 0, 0, 'wood');
  w.events.emit('splash', z.x, GEO.waterY, 2, 0, 'gate');
  for (const e of w.enemies) {
    if (!alive(e)) continue;
    if (Math.abs(e.x - z.x) < (GATE.w / 2) + 0.5 && e.y > z.y + 1) ko(w, z, e, 1, e.ek !== 'nest');
  }
}

export function blastHazards(w: World, x: number, y: number, r: number, dmg: number, byHero: boolean): void {
  for (const z of w.hazards) {
    if (!z.active) continue;
    switch (z.kind) {
      case 'spikes':
        if (z.state === 'whole' && dmg >= 4 && distBox(x, y, z.x - z.w / 2, z.y, z.x + z.w / 2, z.y + z.h) <= r) breakSpikes(w, z);
        break;
      case 'wire':
        if (z.state === 'whole' && dmg >= 4 && distBox(x, y, z.x, z.y, z.x + z.w, z.y + z.h) <= r) {
          z.state = 'flat';
          z.h = 0.15;
          w.events.emit('wire_cut', Math.max(z.x, Math.min(z.x + z.w, x)), z.y + 0.3);
        }
        break;
      case 'sandbags':
        if (z.state !== 'burst' && distBox(x, y, z.x - z.w / 2, z.y, z.x + z.w / 2, z.y + z.h) <= r) hurtSandbags(w, z, dmg);
        break;
      case 'mine':
        if ((z.state === 'idle' || z.state === 'armed') && distBox(x, y, z.x - 0.35, z.y, z.x + 0.35, z.y + 0.2) <= r) {
          z.state = 'armed';
          z.byHero = z.byHero || byHero;
          z.t = Math.max(z.t, HAZ.mine.arm - 0.1);
        }
        break;
      case 'float_mine':
        if (z.state === 'float' && Math.hypot(x - z.x, y - z.y) <= r + FMINE_R) {
          z.byHero = byHero;
          burstFloatMine(w, z);
        }
        break;
      case 'boom':
        if (z.state === 'whole' && dmg >= 4 && distBox(x, y, z.x, z.y, z.x + z.w, z.y + BOOM_TOP) <= r) smashBoom(w, z, byHero);
        break;
      case 'gate':
        if (z.state === 'whole' && dmg >= 4 && distBox(x, y, z.x - (GATE.w / 2), z.y, z.x + (GATE.w / 2), z.y + GATE.top) <= r) {
          z.hp -= dmg;
          if (z.hp <= 0) burstGate(w, z, byHero);
        }
        break;
    }
  }
}

export function hurtSandbags(w: World, z: Hazard, dmg: number): void {
  if (z.state === 'burst') return;
  z.hp -= dmg;
  const s = surfOf(w, z);
  if (z.hp <= 1e-6) {
    z.state = 'burst';
    z.h = 0.3;
    if (s) s.on = false;
    w.events.emit('debris', z.x, z.y + 0.5, 0, 0, 'sand');
  } else if (z.hp <= HAZ.sandbags.slumpAt + 1e-6 && z.state === 'whole') {
    z.state = 'slumped';
    z.h = HAZ.sandbags.slumpH;
    if (s) {
      s.y = s.py = z.y + z.h;
      const sid = z.surf;
      const settle = (b: { grounded: boolean; on: number }): void => {
        if (b.grounded && b.on === sid) {
          b.grounded = false;
          b.on = -1;
        }
      };
      settle(w.hero);
      for (const e of w.enemies) if (e.active) settle(e);
      for (const p of w.props) if (p.active && !p.dead) settle(p);
      for (const p of w.pickups) if (p.active) settle(p);
      for (const c of w.captives) if (c.active) settle(c);
    }
    w.events.emit('debris', z.x, z.y + 0.6, 0, 0, 'sand');
  }
}

export function shootSandbags(w: World, z: Hazard): void {
  const B = HAZ.sandbags;
  hurtSandbags(w, z, z.state === 'whole' ? (B.hp - B.slumpAt) / B.rounds : B.slumpAt / B.roundsSlumped);
}

export function bagsAt(w: World, x: number, y: number): Hazard | null {
  for (const z of w.hazards) {
    if (!z.active || z.kind !== 'sandbags' || z.state === 'burst') continue;
    if (x >= z.x - z.w / 2 - 0.08 && x <= z.x + z.w / 2 + 0.08 && y >= z.y - 0.05 && y <= z.y + z.h + 0.08) return z;
  }
  return null;
}

export function clearPastBags(w: World, x0: number, y0: number, x1: number, y1: number): boolean {
  const off: number[] = [];
  for (const z of w.hazards) {
    if (!z.active || z.kind !== 'sandbags' || z.surf < 0) continue;
    const s = w.phys.surfs[z.surf];
    if (!s.on || !s.blocksShots) continue;
    s.blocksShots = false;
    off.push(z.surf);
  }
  const ok = off.length > 0 && w.phys.clear(x0, y0, x1, y1);
  for (const i of off) w.phys.surfs[i].blocksShots = true;
  return ok;
}

export function kickHazards(w: World, x0: number, x1: number, y0: number, y1: number, dir: number): boolean {
  let any = false;
  for (const z of w.hazards) {
    if (!z.active) continue;
    if (z.kind === 'mine' && (z.state === 'idle' || z.state === 'armed')) {
      if (z.x + 0.35 < x0 || z.x - 0.35 > x1 || z.y + 0.25 < y0 || z.y > y1) continue;
      z.state = 'gone';
      z.active = false;
      const s = w.allocShot();
      if (s) {
        s.active = true;
        s.kind = 'mine';
        s.x = s.px = z.x;
        s.y = s.py = z.y;
        s.vx = dir * HAZ.mine.kickV;
        s.vy = 0;
        s.age = 0;
        s.life = HAZ.mine.kickLife;
        s.rot = 0;
        s.dmg = HAZ.mine.dmg;
        s.ret = false;
        s.gravity = 0;
      }
      w.events.emit('mine_kick', z.x, z.y, dir);
      w.events.emit('punt', z.x, z.y + 0.2, dir, 0, 'mine');
      any = true;
    }
  }
  return any;
}

export function hopHazard(w: World, x: number, feet: number, prev: number, band: number, grace: number, best: number): Hazard | null {
  let found: Hazard | null = null;
  let top = best;
  for (const z of w.hazards) {
    if (!z.active || z.kind !== 'boulder' || (z.state !== 'roll' && z.state !== 'warn')) continue;
    const t = z.y + BOULDER_R;
    if (Math.abs(x - z.x) > 0.7 + grace) continue;
    if (prev >= t - band && feet <= t + band && t > top) {
      top = t;
      found = z;
    }
  }
  return found;
}

export function wireSlow(w: World): number {
  return w.hero.wireT > 0 ? HAZ.wire.slow : 1;
}

export function nearestLog(w: World, x: number): Hazard | null {
  let inLane = false;
  for (const lane of w.driftLanes) if (x > lane.x0 - 0.5 && x < lane.x1 + 0.5) inLane = true;
  if (!inLane) return null;
  let best: Hazard | null = null;
  let d = 1e9;
  for (const z of w.hazards) {
    if (!z.active || z.kind !== 'drift_log' || z.state !== 'float' || z.dip > 0.15 || z.load > HAZ.drift.sinkAfter * 0.5) continue;
    const dd = Math.abs(z.x + z.w / 2 - x);
    if (dd < d && dd < 9) {
      d = dd;
      best = z;
    }
  }
  return best;
}

