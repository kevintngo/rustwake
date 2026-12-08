import { BOOT, GEO, HERO, HOP, RIDE } from '../../data/defs';
import { DEG, clamp, distBox, segBox } from '../core';
import { KIT } from '../kitAtlas';
import { Vehicle, type EShot, type InputFrame } from '../types';
import type { Surf } from '../geom';
import type { World } from '../world';
import { alive, enemyBox, enemyShot, launchBody } from '../enemies';
import { heroBox, hurtHero } from '../hero';
import { releaseLog } from '../hazards';
import { jeepBody } from '../vehicles';
import { L2_BIKERS, L2_MORTAR_TRUCK, L2_ROAD, L2_TRUCK1_AT } from '../../data/level2';
import { BIKE, JEEP2, L2, ROAD, SUPPLY, TRUCKS } from './defs';
import type { Biker, L2State, RoadThing, Truck } from './types';
import { keepWrecks, kickL2Shells, syncBodies, updateL2Shot as castShot } from './cast';
import { frameV } from './frame';
import { kickVDuds, newVulture, resetVulture, updateVBomb, updateVulture, vultureCamFloor } from './vulture';

const J = KIT.jeep;
const hb = { x0: 0, y0: 0, x1: 0, y1: 0 };
const eb = { x0: 0, y0: 0, x1: 0, y1: 0 };
const jb = { x0: 0, y0: 0, x1: 0, y1: 0 };
const mp = { x: 0, y: 0 };
const PREFIX = ['t1_', 't2_', 't3_', 't4_'];

function l2Of(w: World): L2State {
  return w.l2 as L2State;
}

export function l2CamY(w: World, ty: number): number {
  const l2 = l2Of(w);
  const h = w.hero;
  const y = Math.max(ty, vultureCamFloor(w));
  if (l2.phase === 'leap') return Math.min(y, l2.leap.ty - JEEP2.camBelow);
  if (l2.phase !== 'catch' && l2.phase !== 'convoy') return y;
  const cv = l2.trucks[0].decks[0];
  if (h.x < cv.x0 - 1 || h.x > cv.x1 + 1 || h.y < cv.y - 0.1) return y;
  return Math.min(y, cv.y - JEEP2.camBelow);
}

export function initL2(w: World): L2State {
  const l2: L2State = {
    phase: 'quarry',
    trucks: [],
    bikers: [],
    road: [],
    vulture: newVulture(),
    t: 0,
    conveyor: { x0: 0, x1: 0, y: 0, v: -1.3, s: 0 },
    jeep: 0,
    fresh: -1,
    leap: { on: false, t: 0, T: 1.0, x0: 0, y0: 0, tx: 0, ty: 0 },
    frameV: 0,
    brakeV: 0,
    archT: 3,
    gateT: -1,
    roadFalls: 0,
    nitros: 0,
    jeepHops: 0,
    rams: 0,
    duds: 0,
    cmdrHops: 0,
    wrecks: 0,
    bikersDone: 0,
  };
  w.l2 = l2;
  const L = w.level;
  TRUCKS.forEach((d, i) => {
    const surfs: number[] = [];
    L.geo.forEach((g, gi) => {
      if (g.id.startsWith(PREFIX[i])) surfs.push(gi);
    });
    l2.trucks.push({
      id: w.newId(),
      active: true,
      key: d.key,
      x: d.station,
      px: d.station,
      vx: 0,
      station: d.station,
      wheel: i * 0.7,
      canvas: 0,
      canvasT: 9,
      flash: 0,
      decks: d.decks.map((k) => ({ x0: d.station + k[0], x1: d.station + k[1], y: k[2], bouncer: k[3] === 1 })),
      state: 'station',
      t: 0,
      surfs,
    });
  });
  const sup: number[] = [];
  for (const d of SUPPLY.decks) {
    const s = w.phys.addSurf('oneway', d[0], d[1], d[2], d[2], false, false);
    s.on = false;
    sup.push(w.phys.surfs.length - 1);
  }
  l2.trucks.push({ id: w.newId(), active: false, key: 'truck.supply', x: -50, px: -50, vx: 0, station: 0, wheel: 0, canvas: 0, canvasT: 9, flash: 0, decks: SUPPLY.decks.map((k) => ({ x0: k[0], x1: k[1], y: k[2], bouncer: false })), state: 'hidden', t: 0, surfs: sup });
  for (let i = 0; i < 4; i++) {
    const s = w.phys.addSurf('oneway', 0, 1, 0.561, 0.561, false, false);
    s.on = false;
    l2.bikers.push({ id: 0, active: false, x: 0, y: 0, px: 0, py: 0, vx: 0, vy: 0, state: 'gone', t: 0, anim: 'ride', animT: 0, driver: true, gunner: true, hp: 0, driverHp: 0, gunnerHp: 0, flash: 0, deck: null, station: 0, cd: 0, burst: 0, bursts: 0, surf: w.phys.surfs.length - 1, hit: false });
  }
  for (const d of L2_ROAD) l2.road.push(roadThing(w, d.kind, d.x, d.key ?? ''));
  for (let i = 0; i < 2; i++) {
    const r = roadThing(w, 'arch', 0, i ? 'l2_play_overhang_b' : 'l2_play_overhang_a');
    r.active = false;
    l2.road.push(r);
  }
  const ci = L.geo.findIndex((g) => g.id === 'a_conveyor');
  if (ci >= 0) {
    l2.conveyor.x0 = L.geo[ci].x0;
    l2.conveyor.x1 = L.geo[ci].x1;
    l2.conveyor.y = L.geo[ci].y;
  }
  makeJeep(w, JEEP2.x, true);
  return l2;
}

function roadThing(w: World, kind: RoadThing['kind'], x: number, key: string): RoadThing {
  const r: RoadThing = { id: w.newId(), active: true, kind, key, x, px: x, y: 0, w: 1, h: 1, state: 'whole', t: 0, warn: 0, py: 0, vx: 0, vy: 0, ang: 0, r: 0, surf: -1, hit: false };
  resetRoad(w, r, x);
  return r;
}

function resetRoad(w: World, r: RoadThing, x: number): void {
  r.x = r.px = x;
  r.y = r.py = 0;
  r.vx = r.vy = 0;
  r.ang = 0;
  r.t = 0;
  r.warn = 0;
  r.hit = false;
  r.state = 'whole';
  switch (r.kind) {
    case 'rock':
      r.w = ROAD.rockW;
      r.h = r.key === 'l2.rock.b' ? ROAD.rockTops[1] : ROAD.rockTops[0];
      break;
    case 'barricade': {
      r.w = ROAD.barricadeW;
      r.h = ROAD.barricadeH;
      if (r.surf < 0) {
        w.phys.addSurf('oneway', 0, 1, 0, 0, false, false);
        r.surf = w.phys.surfs.length - 1;
      }
      const s = w.phys.surfs[r.surf];
      s.x0 = x + ROAD.barricadeDeck[0];
      s.x1 = x + ROAD.barricadeDeck[1];
      s.y = s.py = s.y0 = ROAD.barricadeDeck[2];
      s.on = true;
      break;
    }
    case 'crack':
      r.w = ROAD.crack[1] - ROAD.crack[0];
      r.h = 0;
      break;
    case 'ramp':
    case 'ramp_stone':
      r.w = ROAD.rampW;
      r.h = ROAD.ramp[3];
      break;
    case 'boulder':
      r.r = ROAD.boulderR;
      r.w = r.h = ROAD.boulderR * 2;
      r.state = 'gone';
      r.t = -1;
      break;
    case 'rockfall':
      r.w = ROAD.rockW;
      r.h = ROAD.rockTops[0];
      r.state = 'gone';
      r.t = -1;
      break;
    case 'arch':
      r.w = ROAD.archW;
      r.h = 3;
      r.y = r.py = ROAD.archUnder;
      break;
  }
}

function makeJeep(w: World, x: number, sleeping: boolean): Vehicle {
  let v = w.vehicles.find((q) => !q.active && q.kind === 'jeep');
  if (!v) {
    v = new Vehicle();
    w.vehicles.push(v);
    v.surfs.length = 0;
    for (let i = 0; i < J.decks.length; i++) {
      w.phys.addSurf('oneway', 0, 1, 0, 0, false, false);
      v.surfs.push(w.phys.surfs.length - 1);
    }
    v.decks = J.decks.map(() => ({ x0: 0, x1: 0, y: 0 }));
    w.phys.addSurf('solid', 0, 1, 0, 0, true, false);
    v.body = w.phys.surfs.length - 1;
  }
  const surfs = v.surfs;
  const decks = v.decks;
  const body = v.body;
  Object.assign(v, new Vehicle());
  v.surfs = surfs;
  v.decks = decks;
  v.body = body;
  v.active = true;
  v.id = w.newId();
  v.kind = 'jeep';
  v.x = v.px = x;
  v.y = v.py = 0;
  v.face = 1;
  v.gunFace = 1;
  v.hp = v.maxHp = 1e6;
  v.gunHp = 3;
  v.gunner = sleeping ? 1 : 0;
  v.driver = sleeping;
  v.owner = sleeping ? 'enemy' : 'none';
  v.state = sleeping ? 'stop' : 'free';
  v.bursts = 1;
  v.cd = 99;
  v.armour = v.armourMax = JEEP2.armour;
  for (const i of v.surfs) w.phys.surfs[i].on = true;
  w.phys.surfs[v.body].on = true;
  placeJeep(w, v, 1 / 60, true);
  return v;
}

function placeJeep(w: World, v: Vehicle, dt: number, snap: boolean): void {
  const P = w.phys;
  for (let i = 0; i < v.surfs.length; i++) {
    const s: Surf = P.surfs[v.surfs[i]];
    const d = v.decks[i];
    const dk = J.decks[i];
    d.x0 = v.x + Math.min(v.face * dk[0], v.face * dk[1]);
    d.x1 = v.x + Math.max(v.face * dk[0], v.face * dk[1]);
    d.y = v.y + dk[2] - (v.state === 'wreck' ? 0.12 : 0);
    if (snap) {
      s.x0 = d.x0;
      s.x1 = d.x1;
      s.y = s.py = s.y0 = d.y;
    } else P.place(s, d.x0, d.y, dt);
  }
  const s: Surf = P.surfs[v.body];
  jeepBody(v, jb);
  if (snap) {
    s.x0 = jb.x0;
    s.x1 = jb.x1;
    s.y = s.py = jb.y1;
    s.y0 = v.y;
  } else {
    s.y0 = s.y - (jb.y1 - v.y);
    P.place(s, jb.x0, jb.y1, dt);
  }
}

function killJeep(w: World, v: Vehicle): void {
  v.active = false;
  for (const i of v.surfs) w.phys.surfs[i].on = false;
  if (v.body >= 0) w.phys.surfs[v.body].on = false;
}

export function heroJeep(w: World): Vehicle | null {
  const id = l2Of(w).jeep;
  for (const v of w.vehicles) if (v.active && v.id === id && v.kind === 'jeep') return v;
  return null;
}

function mountJeep(w: World, v: Vehicle): void {
  const l2 = l2Of(w);
  const h = w.hero;
  v.owner = 'hero';
  v.state = 'free';
  v.gunner = 0;
  v.driver = false;
  v.gunFace = 1;
  v.steer = 0;
  if (v.armourMax === 0) v.armour = v.armourMax = JEEP2.armour;
  l2.jeep = v.id;
  l2.fresh = -1;
  h.ride = v.id;
  h.face = 1;
  h.rolling = false;
  h.diving = false;
  h.crouch = false;
  h.vx = 0;
  h.vy = 0;
  w.hintsDone.ride = true;
  w.scroll.on = true;
  w.scroll.v = L2.speed;
  w.scroll.x0 = L2.chaseX0;
  w.scroll.x1 = L2.convoyX;
  w.rideAway = 0;
  if (l2.phase === 'quarry') l2.phase = 'chase';
  mountAt(v, mp);
  h.x = h.px = mp.x;
  h.y = h.py = mp.y;
  w.events.emit('ride_on', mp.x, mp.y, v.face, 0, 'jeep');
}

function mountAt(v: Vehicle, out: { x: number; y: number }): { x: number; y: number } {
  out.x = v.x + v.face * J.mount[0];
  out.y = v.y + J.mount[1];
  return out;
}

function wreckJeep(w: World, v: Vehicle): void {
  const l2 = l2Of(w);
  const h = w.hero;
  v.state = 'wreck';
  v.t = 0;
  v.ram = 0;
  v.vx = 0;
  v.vy = 0;
  v.y = 0;
  v.flash = 1;
  l2.wrecks++;
  w.scroll.on = false;
  w.events.emit('ride_wreck', v.x, v.y + 0.8, 0, 0, 'jeep');
  w.events.emit('veh_wreck', v.x, v.y + 0.8, 0, 0, 'jeep');
  const ev = w.events.emit('explode', v.x, v.y + 0.8, 2.2, 1, 'vehicle');
  ev.cause = 'vehicle';
  ev.g = 1;
  ev.sy = 0;
  ev.surf = 'stone';
  w.events.emit('debris', v.x, v.y + 1.0, 0, 0, 'metal');
  if (h.ride === v.id) {
    h.ride = 0;
    h.grounded = false;
    h.on = -1;
    h.vy = RIDE.beachVy;
    h.vx = 3;
    h.inv = Math.max(h.inv, JEEP2.grace);
    h.cut = true;
    w.events.emit('ride_off', h.x, h.y, 1, 0, 'jeep');
  }
  l2.fresh = JEEP2.freshIn;
  placeJeep(w, v, 1 / 60, false);
}

function jeepHit(w: World, v: Vehicle, n: number, x: number, y: number, src: string): void {
  if (v.state === 'wreck' || n <= 0) return;
  const floor = v.x >= 398 ? 1 : 0;
  v.armour = Math.max(floor, v.armour - n);
  v.flash = 1;
  w.events.emit('ride_hit', x, y, v.armour, v.armourMax, src);
  w.chainEnd();
  if (v.armour <= 0) wreckJeep(w, v);
}

export function l2Absorbs(w: World): boolean {
  const h = w.hero;
  if (!h.ride) return false;
  const v = heroJeep(w);
  if (!v || v.state === 'wreck') return false;
  jeepHit(w, v, 1, v.x, v.y + 1, 'jeep');
  h.inv = Math.max(h.inv, 0.25);
  return true;
}

const cone = { found: false, x: 0, y: 0, d: 1e9 };

function aimCone(w: World, ox: number, oy: number, face: number, up: boolean): void {
  cone.found = false;
  cone.d = 1e9;
  const lo = up ? RIDE.gunUp - RIDE.gunCone / 2 : -RIDE.gunCone / 2;
  const hi = up ? RIDE.gunUp + RIDE.gunCone / 2 : RIDE.gunCone / 2;
  const look = (tx: number, ty: number): void => {
    const dx = (tx - ox) * face;
    if (dx < 0.3) return;
    const dy = ty - oy;
    const d = Math.hypot(dx, dy);
    if (d > RIDE.gunRange || d >= cone.d) return;
    const a = Math.atan2(dy, dx) / DEG;
    if (a < lo || a > hi) return;
    if (!w.inView(tx, 0) || !w.phys.clear(ox, oy, tx, ty)) return;
    cone.found = true;
    cone.x = tx;
    cone.y = ty;
    cone.d = d;
  };
  for (const e of w.enemies) {
    if (!alive(e) || e.state === 'fall') continue;
    if (e.ek === 'mortar' && (e.acts === 0 || oy - KIT.gunner.muzzleFire[1] < e.y + 0.25)) continue;
    enemyBox(e, eb);
    look(e.x, (eb.y0 + eb.y1) / 2);
  }
  for (const b of l2Of(w).bikers) {
    if (!b.active || b.state === 'crash' || b.state === 'wreck' || b.state === 'gone' || bikerGuarded(b)) continue;
    look(b.x, b.y + 1.1);
  }
}

export function l2RideInput(w: World, inp: InputFrame, dt: number): boolean {
  const h = w.hero;
  const l2 = l2Of(w);
  const v = heroJeep(w);
  if (!v || v.state === 'wreck' || h.ride !== v.id) {
    h.ride = 0;
    return false;
  }
  const lock = v.x >= L2.rampX - 14;
  v.steer = lock ? 0 : Math.abs(inp.mx) > 0.05 ? Math.sign(inp.mx) : 0;
  if (inp.jumpPressed && v.y <= 0.001 && v.vy <= 0 && !onRamp(w, v.x)) {
    v.vy = JEEP2.hopV;
    l2.jeepHops++;
    w.events.emit('jeep_hop', v.x, v.y, v.face);
  }
  if (inp.rollPressed && v.ramCd <= 0) {
    v.ram = JEEP2.nitroT;
    v.ramCd = JEEP2.nitroCd;
    l2.nitros++;
    w.events.emit('nitro', v.x - v.face * (J.size[0] / 2), v.y + 0.5, v.face);
    w.events.emit('ram', v.x + v.face * (J.size[0] / 2), v.y + 0.5, v.face, 0, 'jeep');
  }
  mountAt(v, mp);
  h.x = mp.x;
  h.y = mp.y;
  h.vx = v.vx;
  h.vy = v.vy;
  h.grounded = true;
  h.on = v.surfs[0];
  h.crouch = false;
  const ox = mp.x + v.gunFace * KIT.gunner.muzzleFire[0];
  const oy = mp.y + KIT.gunner.muzzleFire[1];
  const up = inp.up;
  aimCone(w, ox, oy, v.gunFace, up);
  if (!cone.found) {
    aimCone(w, ox, oy, -v.gunFace, up);
    if (cone.found) v.gunFace = -v.gunFace as 1 | -1;
  }
  h.face = v.gunFace;
  const wants = inp.auto ? cone.found : inp.fire;
  if (wants && h.fireCd <= 0) {
    const s = w.allocShot();
    if (s) {
      let ang = up ? RIDE.gunUp * DEG : 0;
      if (cone.found) ang = Math.atan2(cone.y - oy, (cone.x - ox) * v.gunFace);
      s.active = true;
      s.kind = 'bullet';
      s.ammo = 'mg';
      s.x = s.px = ox;
      s.y = s.py = oy;
      s.vx = Math.cos(ang) * RIDE.gunSpeed * v.gunFace;
      s.vy = Math.sin(ang) * RIDE.gunSpeed;
      s.dmg = RIDE.gunDmg;
      s.life = RIDE.gunRange / RIDE.gunSpeed;
      s.age = 0;
      s.knock = 0;
      s.bounces = 0;
      s.fuse = 0;
      s.ret = false;
      s.gravity = 0;
      s.rot = Math.atan2(s.vy, s.vx);
      h.aimAng = ang / DEG;
      h.fireCd += 1 / RIDE.gunRate;
      h.shotT = 0;
      w.events.emit('shot', ox, oy, v.gunFace > 0 ? ang : Math.PI - ang, 0.06, 'deckgun');
    }
  }
  void dt;
  return true;
}

function rampAt(w: World, x: number): RoadThing | null {
  for (const r of l2Of(w).road) {
    if (!r.active || (r.kind !== 'ramp' && r.kind !== 'ramp_stone')) continue;
    if (x >= r.x + ROAD.ramp[0] && x <= r.x + ROAD.ramp[2] + 0.05) return r;
  }
  return null;
}

function onRamp(w: World, x: number): boolean {
  return rampAt(w, x) !== null;
}

function rampY(r: RoadThing, x: number): number {
  const k = clamp((x - (r.x + ROAD.ramp[0])) / (ROAD.ramp[2] - ROAD.ramp[0]), 0, 1);
  return ROAD.ramp[1] + (ROAD.ramp[3] - ROAD.ramp[1]) * k;
}

function jeepMotion(w: World, v: Vehicle, dt: number, cx: number): void {
  const l2 = l2Of(w);
  const c = w.cam;
  const mine = v.owner === 'hero' && w.hero.ride === v.id;
  if (v.state === 'wreck') {
    v.vx = 0;
    if (v.x < c.x - 8) killJeep(w, v);
    else placeJeep(w, v, dt, false);
    return;
  }
  let want = 0;
  if (mine) {
    const base = l2.frameV;
    const lock = v.x >= L2.rampX - 14;
    if (lock) {
      const hold = cx + J.size[0] / 2 + JEEP2.margin * 0.4;
      want = base + clamp((hold - v.x) * 2, -JEEP2.steer, JEEP2.steer);
    } else want = base + v.steer * JEEP2.steer + (v.ram > 0 ? JEEP2.nitroV : 0);
    v.vx += clamp(want - v.vx, -14 * dt, 14 * dt);
    if (v.ram > 0 && !lock) v.vx = Math.max(v.vx, want);
  } else if (v.owner === 'none' && l2.fresh === -2) {
    want = w.hero.down ? 0 : clamp((w.hero.x - J.mount[0] - v.x) * 3, -2, JEEP2.freshV + 5);
    v.vx += clamp(want - v.vx, -14 * dt, 14 * dt);
  } else if (v.state === 'out') {
    const drag = l2.phase === 'leap' ? JEEP2.outDrag : 9;
    v.vx += clamp(0 - v.vx, -drag * dt, drag * dt);
    if (v.x < c.x - 8) {
      killJeep(w, v);
      return;
    }
  } else v.vx = 0;
  let nx = v.x + v.vx * dt;
  if (mine) {
    const half = J.size[0] / 2;
    const lo = cx + half + 0.35;
    const hi = Math.max(lo, cx + c.w - half - JEEP2.margin * 0.5);
    nx = clamp(nx, lo, hi);
  }
  const before = v.x;
  v.vx = (nx - v.x) / dt;
  v.x = nx;
  const ramp = rampAt(w, v.x);
  const was = rampAt(w, before);
  const g = ramp ? rampY(ramp, v.x) : 0;
  const top = was ? was.x + ROAD.ramp[2] : 0;
  const onSlope = !!was && v.vy <= 0 && v.y <= rampY(was, before) + 0.03;
  let air = false;
  if (was && onSlope && before < top && v.x >= top) {
    v.y = ROAD.ramp[3];
    air = true;
    if (was.kind === 'ramp_stone' && mine && l2.phase === 'chase') startLeap(w, v);
    else v.vy = ROAD.rampVy;
    w.events.emit('jeep_ramp', v.x, v.y, v.vy, 0, was.kind);
  } else if (v.vy > 0 || v.y > g + 0.03) {
    air = true;
    v.vy -= JEEP2.hopG * dt;
    v.y += v.vy * dt;
    if (v.y <= g && v.vy <= 0) {
      const fall = -v.vy;
      v.y = g;
      v.vy = 0;
      w.events.emit('jeep_land', v.x, v.y, fall);
    }
  } else {
    v.y = g;
    v.vy = 0;
  }
  const slope = ramp && !air ? Math.atan2(ROAD.ramp[3] - ROAD.ramp[1], ROAD.ramp[2] - ROAD.ramp[0]) : air ? clamp(v.vy * 0.02, -0.12, 0.12) : 0;
  v.tilt += (slope * v.face - v.tilt) * Math.min(1, dt * 10);
  v.wheel += ((v.vx - w.roadV) * dt) / JEEP2.wheelR;
  placeJeep(w, v, dt, false);
}

const truckOffs = new WeakMap<Truck, number[]>();

function placeTruck(w: World, t: Truck, dt: number, snap: boolean): void {
  const P = w.phys;
  let offs = truckOffs.get(t);
  if (!offs) {
    offs = t.key === 'truck.supply' ? SUPPLY.decks.map((d) => d[0]) : t.surfs.map((i) => P.surfs[i].x0 - t.station);
    truckOffs.set(t, offs);
  }
  for (let i = 0; i < t.surfs.length; i++) {
    const s = P.surfs[t.surfs[i]];
    const x0 = t.x + offs[i];
    if (snap) {
      const wd = s.x1 - s.x0;
      s.x0 = x0;
      s.x1 = x0 + wd;
      s.py = s.y;
    } else P.place(s, x0, s.y, dt);
    if (s.geo >= 0) {
      const g = w.geo[s.geo];
      g.x0 = s.x0;
      g.x1 = s.x1;
    }
    const k = t.decks[i];
    if (!k) continue;
    k.x0 = s.x0;
    k.x1 = s.x1;
    k.y = s.y;
  }
}

function truckMotion(w: World, t: Truck, dt: number, cx: number): void {
  const l2 = l2Of(w);
  const c = w.cam;
  t.px = t.x;
  if (!t.active) return;
  const r = t.key === 'truck.supply' ? SUPPLY.wheelR : TRUCKS.find((d) => d.key === t.key)!.wheelR;
  if (t.state === 'travel') {
    const j = heroJeep(w);
    let target: number;
    if (t.key === 'truck.supply') target = cx + c.w - (c.portrait ? 1.4 : 3.2);
    else target = j && j.state !== 'wreck' ? j.x + 7.4 : t.x;
    const want = l2.frameV + clamp((target - t.x) * 1.4, -3.5, 3.5);
    t.vx += clamp(want - t.vx, -8 * dt, 8 * dt);
  } else if (t.state === 'peel') {
    t.vx += clamp(l2.frameV + 7 - t.vx, -6 * dt, 6 * dt);
    if (t.x - 4 > c.x + c.w + 3) {
      t.active = false;
      t.state = 'hidden';
      for (const i of t.surfs) w.phys.surfs[i].on = false;
      return;
    }
  } else if (t.state === 'brake') {
    const left = t.station - t.x;
    const a = left > 0.02 ? (t.vx * t.vx) / (2 * left) : 99;
    t.vx = Math.max(0, t.vx - a * dt);
    if (t.x + t.vx * dt >= t.station - 0.005 || t.vx <= 0.02) {
      t.vx = (t.station - t.x) / dt;
      t.state = 'station';
      t.t = 0;
    }
  } else t.vx = 0;
  t.x += t.vx * dt;
  if (t.state === 'station') {
    t.x = t.station;
    t.vx = 0;
  }
  t.wheel += ((t.vx - w.roadV) * dt) / r;
  t.t += dt;
  placeTruck(w, t, dt, false);
}

export function l2Motion(w: World, dt: number): void {
  const l2 = l2Of(w);
  const P = w.phys;
  const c = w.cam;
  const t1 = l2.trucks[0];
  if (l2.phase === 'catch' && t1.state === 'brake') {
    w.scroll.v = Math.max(0, t1.vx);
    w.stream.v = L2.speed - w.scroll.v;
  }
  w.scrollDx = w.scroll.on ? w.scroll.v * dt : 0;
  l2.frameV = frameV(w);
  const cx = Math.min(c.x + w.scrollDx, w.level.length - c.w);
  const ci = w.level.geo.findIndex((g) => g.id === 'a_conveyor');
  if (ci >= 0) {
    const s = P.surfs[ci];
    s.dx = l2.conveyor.v * dt;
    l2.conveyor.s += Math.abs(l2.conveyor.v) * dt;
  }
  for (const t of l2.trucks) truckMotion(w, t, dt, cx);
  for (const v of w.vehicles) {
    if (!v.active || v.kind !== 'jeep') continue;
    v.px = v.x;
    v.py = v.y;
    jeepMotion(w, v, dt, cx);
  }
  for (const b of l2.bikers) bikerMotion(w, b, dt, cx);
  for (const r of l2.road) roadMotion(w, r, dt);
}

export function updateL2(w: World, dt: number): void {
  const l2 = l2Of(w);
  const h = w.hero;
  l2.t += dt;
  for (const v of w.vehicles) {
    if (!v.active) continue;
    v.t += dt;
    if (v.flash > 0) v.flash = Math.max(0, v.flash - dt * 6);
    if (v.mountCd > 0) v.mountCd -= dt;
    if (v.ramCd > 0) v.ramCd -= dt;
    if (v.ram > 0) v.ram -= dt;
  }
  for (const t of l2.trucks) {
    if (t.flash > 0) t.flash = Math.max(0, t.flash - dt * 6);
    t.canvasT += dt;
  }
  const cg = w.level.geo.findIndex((g) => g.id === 't1_canvas');
  if (cg >= 0) {
    const g = w.geo[cg];
    if (g.state === 'squash' && g.t <= dt + 1e-6) l2.trucks[0].canvasT = 0;
    l2.trucks[0].canvas = g.state === 'squash' ? (g.t < GEO.squashTime / 2 ? 1 : 2) : 0;
  }
  syncBodies(w);
  keepWrecks(w);
  frameDrag(w, dt);
  switch (l2.phase) {
    case 'quarry':
      quarry(w);
      break;
    case 'chase':
      chase(w, dt);
      break;
    case 'leap':
      leap(w, dt);
      break;
    case 'catch':
      if (l2.trucks[0].state === 'station') toConvoy(w);
      break;
    case 'convoy':
      convoy(w, dt);
      break;
    case 'boss':
    case 'gate':
      break;
  }
  if (l2.phase === 'convoy' || l2.phase === 'boss' || l2.phase === 'gate') {
    updateVulture(w, dt);
    if (l2.phase !== 'convoy' || h.x >= L2.bossX) roadRule(w);
    else roadRule(w);
  }
  fresh(w, dt);
  bikers(w, dt);
  roadRules(w, dt);
  shotsVsBikers(w);
  kicks(w);
  settle(w, dt);
  if (w.stream.on) w.stream.s += w.stream.v * dt;
  if (!w.meter.on && l2.vulture.state === 'off') w.meter.frac = 0;
}

function tripLogs(w: World): void {
  const h = w.hero;
  if (h.down) return;
  for (const z of w.hazards) {
    if (!z.active || z.kind !== 'log_swing' || z.state !== 'set') continue;
    const d = w.level.hazards[z.def];
    const tx = d.trig ?? z.pivotX;
    if ((h.px - tx) * (h.x - tx) <= 0) releaseLog(w, z, true);
  }
}

function quarry(w: World): void {
  const h = w.hero;
  tripLogs(w);
  for (const v of w.vehicles) {
    if (!v.active || v.kind !== 'jeep' || v.owner === 'enemy' || v.gunner > 0 || v.state === 'wreck') continue;
    if (h.ride || h.down || v.mountCd > 0) continue;
    mountAt(v, mp);
    jeepBody(v, jb);
    const onIt = h.grounded && (h.on === v.body || v.surfs.includes(h.on)) && Math.abs(h.x - mp.x) < 0.6;
    const into = h.grounded && h.y < 0.3 && h.x < jb.x0 && h.x > jb.x0 - HERO.w / 2 - 0.25;
    if (onIt || into) mountJeep(w, v);
  }
}

function frameDrag(w: World, dt: number): void {
  const h = w.hero;
  const l2 = l2Of(w);
  if (!w.scroll.on || h.ride || h.down || l2.leap.on) return;
  if (h.grounded && h.on >= 0 && w.phys.surfs[h.on].vx !== 0) return;
  h.x += l2.frameV * dt;
}

function chase(w: World, dt: number): void {
  const l2 = l2Of(w);
  const c = w.cam;
  const j = heroJeep(w);
  const jx = j ? j.x : w.hero.x;
  const t1 = l2.trucks[0];
  if (jx >= L2_TRUCK1_AT && t1.state === 'station' && j && j.state !== 'wreck') {
    t1.state = 'travel';
    t1.x = t1.px = c.x + c.w + 6;
    t1.vx = l2.frameV - 2.5;
    placeTruck(w, t1, dt, true);
  }
  const mt = l2.trucks[4];
  if (jx >= L2_MORTAR_TRUCK.at && jx < L2_MORTAR_TRUCK.until && mt.state === 'hidden' && mt.t >= 0 && j && j.state !== 'wreck') {
    mt.active = true;
    mt.state = 'travel';
    mt.t = 0;
    mt.x = mt.px = c.x + c.w + 4.2;
    mt.vx = l2.frameV - 2;
    for (const i of mt.surfs) {
      const s = w.phys.surfs[i];
      s.on = true;
    }
    placeTruck(w, mt, dt, true);
    const e = w.spawn({ k: 'mortar', x: mt.x + SUPPLY.crew, y: SUPPLY.decks[0][2], hold: true }, -1);
    if (e) e.cd = 1.4;
    w.events.emit('veh_arrive', mt.x, 0, -1, 0, 'truck.supply');
  }
  if (mt.state === 'travel') {
    let crew = false;
    for (const e of w.enemies) if (alive(e) && e.ek === 'mortar' && e.on >= 0 && mt.surfs.includes(e.on)) crew = true;
    if ((!crew && mt.t > 0.5) || jx >= L2_MORTAR_TRUCK.until) {
      mt.state = 'peel';
      mt.t = -99;
    }
  }
}

function startLeap(w: World, v: Vehicle): void {
  const l2 = l2Of(w);
  const h = w.hero;
  const t1 = l2.trucks[0];
  const L = l2.leap;
  mountAt(v, mp);
  L.on = true;
  L.t = 0;
  L.T = JEEP2.leapT;
  L.x0 = mp.x;
  L.y0 = mp.y;
  const canvas = TRUCKS[0].decks[0];
  L.tx = t1.x + t1.vx * L.T + canvas[0] + 1.9;
  L.ty = canvas[2];
  h.ride = 0;
  h.grounded = false;
  h.on = -1;
  h.rolling = false;
  h.diving = false;
  v.owner = 'none';
  v.state = 'out';
  v.vy = ROAD.rampVy;
  v.gunner = 0;
  l2.phase = 'leap';
  w.events.emit('ride_off', h.x, h.y, 1, 0, 'jeep');
  w.events.emit('leap', h.x, h.y, L.tx, L.ty);
}

function leap(w: World, dt: number): void {
  const l2 = l2Of(w);
  const h = w.hero;
  const L = l2.leap;
  const t1 = l2.trucks[0];
  L.t += dt;
  const k = Math.min(1, L.t / L.T);
  const g = JEEP2.leapG;
  const vy0 = (L.ty - L.y0 + 0.5 * g * L.T * L.T) / L.T;
  const tt = k * L.T;
  h.x = L.x0 + (L.tx - L.x0) * k;
  h.y = L.y0 + vy0 * tt - 0.5 * g * tt * tt;
  h.vx = (L.tx - L.x0) / L.T;
  h.vy = vy0 - g * tt;
  h.grounded = false;
  h.on = -1;
  if (k >= 1) {
    L.on = false;
    h.y = L.ty + 0.001;
    h.vy = -2;
    h.vx = t1.vx;
    t1.state = 'brake';
    l2.phase = 'catch';
    w.stream.on = true;
    w.stream.left = Infinity;
    w.stream.v = L2.speed - t1.vx;
    w.events.emit('truck_brake', t1.x, 0, t1.vx);
  }
}

function toConvoy(w: World): void {
  const l2 = l2Of(w);
  l2.phase = 'convoy';
  w.scroll.on = false;
  w.scroll.v = 0;
  w.scrollDx = 0;
  w.stream.on = true;
  w.stream.v = L2.speed;
  l2.archT = 3.5;
  w.cam.maxX = Math.max(w.cam.maxX, w.cam.x);
}

function convoy(w: World, dt: number): void {
  const l2 = l2Of(w);
  const h = w.hero;
  const c = w.cam;
  if (h.x >= L2.bossX && !h.down) {
    l2.phase = 'boss';
    return;
  }
  l2.archT -= dt;
  if (l2.archT <= 0) {
    const a = l2.road.find((r) => r.kind === 'arch' && !r.active);
    if (a) {
      const speed = -w.roadV || L2.speed;
      resetRoad(w, a, Math.max(c.x + c.w + ROAD.archW / 2 + 0.5, h.x + speed * (ROAD.archWarn + 0.15) + ROAD.archW / 2 + 0.6));
      a.active = true;
      a.vx = w.roadV;
      a.t = 0;
    }
    l2.archT = ROAD.archEvery;
  }
}

function archSafe(w: World, x: number): boolean {
  for (const r of l2Of(w).road) {
    if (!r.active || r.kind !== 'arch') continue;
    const x0 = r.x - r.w / 2;
    const x1 = r.x + r.w / 2;
    if (x > x1 + 0.4) continue;
    if (x < x0 - Math.max(0.1, -r.vx) * (ROAD.archWarn + 0.2)) continue;
    return false;
  }
  return true;
}

function backOn(w: World, fx: number): { x: number; y: number; s: number } | null {
  const l2 = l2Of(w);
  let best: { x: number; y: number; s: number } | null = null;
  let bd = 1e9;
  for (const t of l2.trucks) {
    if (!t.active || t.key === 'truck.supply') continue;
    for (const si of t.surfs) {
      const s = w.phys.surfs[si];
      if (!s.on || s.kind === 'bouncer' || s.x1 - s.x0 < 1.0) continue;
      if (s.geo >= 0 && w.level.geo[s.geo].id === 't1_bed') continue;
      for (const x of [clamp(fx, s.x0 + 0.5, s.x1 - 0.5), s.x1 - 0.5, s.x0 + 0.5]) {
        if (!archSafe(w, x)) continue;
        const d = Math.abs(x - fx) - (s.y > 2.5 ? 0.3 : 0);
        if (d < bd) {
          bd = d;
          best = { x, y: s.y, s: si };
        }
      }
    }
  }
  return best;
}

function roadRule(w: World): void {
  const l2 = l2Of(w);
  const h = w.hero;
  if (!w.stream.on || h.down || h.ride || !h.grounded || h.on >= 0 || h.y > 0.05) return;
  if (h.x < L2.convoyX + 8) return;
  const fx = h.x;
  l2.roadFalls++;
  w.events.emit('road_fall', fx, 0);
  if (h.hp > 1 && h.inv <= 0) {
    h.hp--;
    w.hitsTaken++;
  }
  w.chainEnd();
  const best = backOn(w, fx);
  if (!best) return;
  h.x = h.px = best.x;
  h.y = h.py = best.y;
  h.on = best.s;
  h.grounded = true;
  h.vx = 0;
  h.vy = 0;
  h.inv = Math.max(h.inv, GEO.waterInv);
  h.rolling = false;
  h.diving = false;
  h.hurtT = 0;
  h.airBoot = true;
  w.events.emit('road_back', h.x, h.y, h.hp);
}

function fresh(w: World, dt: number): void {
  const l2 = l2Of(w);
  const h = w.hero;
  const c = w.cam;
  if (l2.phase !== 'chase') return;
  if (l2.fresh > 0) {
    l2.fresh -= dt;
    if (l2.fresh <= 0 && !h.down) {
      const v = makeJeep(w, c.x - J.size[0] / 2 - 0.5, false);
      v.vx = JEEP2.freshV + 5;
      l2.fresh = -2;
      l2.jeep = v.id;
      w.events.emit('veh_arrive', v.x, 0, 1, 0, 'jeep');
    }
    return;
  }
  if (l2.fresh !== -2) return;
  const v = heroJeep(w);
  if (!v) {
    l2.fresh = JEEP2.freshIn;
    return;
  }
  mountAt(v, mp);
  const onIt = h.on >= 0 && (h.on === v.body || v.surfs.includes(h.on));
  if (!h.down && h.grounded && (onIt || (h.y < 1.6 && Math.abs(h.x - mp.x) < 0.9))) {
    v.vx = 0;
    mountJeep(w, v);
  }
}

function roadMotion(w: World, r: RoadThing, dt: number): void {
  r.px = r.x;
  r.py = r.y;
  if (!r.active) return;
  if (r.kind === 'boulder' && r.state === 'whole') {
    r.x += r.vx * dt;
    r.ang += (r.vx / r.r) * dt;
  } else if (r.kind === 'rockfall' && r.state === 'whole' && r.t >= 0 && r.warn <= 0) {
    r.vy -= ROAD.rockfallG * dt;
    r.y += r.vy * dt;
    r.ang += dt * 3;
  } else if (r.kind === 'arch') {
    r.vx = w.roadV;
    r.x += r.vx * dt;
  }
  if (r.kind === 'barricade' && r.surf >= 0) w.phys.surfs[r.surf].on = r.state === 'whole';
}

function smashRoad(w: World, r: RoadThing, byRam: boolean): void {
  if (r.state !== 'whole') return;
  r.state = r.kind === 'barricade' ? 'broken' : 'gone';
  r.t = 0;
  if (r.kind === 'barricade') {
    if (r.surf >= 0) w.phys.surfs[r.surf].on = false;
    for (const e of w.enemies) if (alive(e) && e.on === r.surf) launchBody(w, e, 1);
    w.events.emit('barricade_smash', r.x, ROAD.barricadeH * 0.5, byRam ? 1 : 0);
    w.events.emit('debris', r.x, 0.8, 0, 0, 'wood');
  } else {
    w.events.emit('rock_smash', r.x, r.y + Math.max(0.3, r.h * 0.5), byRam ? 1 : 0, 0, r.kind);
    w.events.emit('debris', r.x, r.y + 0.5, 0, 0, 'stone');
  }
  if (byRam) {
    l2Of(w).rams++;
    w.addChain(r.x, r.y + 1.2);
    w.addScore(100, r.x, r.y + 1.6);
    w.hitstop = Math.max(w.hitstop, 0.05);
  }
}

function wheelsIn(v: Vehicle, x0: number, x1: number): boolean {
  for (const wx of JEEP2.wheels) {
    const x = v.x + v.face * wx;
    if (x + JEEP2.wheelR * 0.6 > x0 && x - JEEP2.wheelR * 0.6 < x1) return true;
  }
  return false;
}

function roadRules(w: World, dt: number): void {
  const l2 = l2Of(w);
  const h = w.hero;
  const c = w.cam;
  const v = heroJeep(w);
  const riding = !!v && h.ride === v.id && v.state !== 'wreck';
  if (v) jeepBox(v, jb);
  heroBox(w, hb);
  for (const r of l2.road) {
    if (!r.active) continue;
    if (r.t >= 0) r.t += dt;
    switch (r.kind) {
      case 'rock': {
        if (r.state !== 'whole' || !riding || !v) break;
        if (v.y < r.h - ROAD.forgive && wheelsIn(v, r.x - r.w / 2, r.x + r.w / 2)) {
          if (v.ram > 0) smashRoad(w, r, true);
          else {
            smashRoad(w, r, false);
            jeepHit(w, v, JEEP2.rockHit, r.x, r.h, 'rock');
            if (v.state !== 'wreck') {
              v.vy = 3.2;
              w.events.emit('jeep_bump', v.x, v.y, 0, 0, 'rock');
            }
          }
        }
        break;
      }
      case 'crack': {
        if (r.hit || !riding || !v) break;
        if (v.y <= 0.02 && wheelsIn(v, ROAD.crack[0] + 0.15, ROAD.crack[1] - 0.15)) {
          r.hit = true;
          jeepHit(w, v, JEEP2.crackHit, v.x, 0.2, 'crack');
          if (v.state !== 'wreck') {
            v.vy = 4.5;
            w.events.emit('jeep_bump', v.x, v.y, 1, 0, 'crack');
          }
        }
        break;
      }
      case 'barricade': {
        if (r.state === 'whole' && !r.hit && c.x + c.w >= r.x - 1.2 && r.x > c.x + 2) {
          r.hit = true;
          const a = w.spawn({ k: 'rifleman', x: r.x - 0.5, y: ROAD.barricadeDeck[2], hold: true }, -1);
          const b = w.spawn({ k: 'rifleman', x: r.x + 0.7, y: ROAD.barricadeDeck[2], hold: true }, -1);
          if (a) a.cd = 0.9;
          if (b) b.cd = 1.5;
        }
        if (r.state !== 'whole' || !riding || !v) break;
        if (jb.x1 >= r.x - r.w / 2 && jb.x0 <= r.x + r.w / 2 && v.y < r.h - 0.2) {
          const ram = v.ram > 0;
          smashRoad(w, r, ram);
          if (!ram) jeepHit(w, v, JEEP2.barricadeHit, r.x - r.w / 2, 1, 'barricade');
        }
        break;
      }
      case 'boulder': {
        if (r.state !== 'whole') {
          if (r.t < 0 && c.x + c.w >= r.x - 0.5) {
            r.t = 0;
            r.state = 'whole';
            r.x = r.px = c.x + c.w + r.r + 0.3;
            r.vx = ROAD.boulderV;
            r.y = r.py = 0;
            w.events.emit('boulder_start', r.x, r.r, -1);
          }
          break;
        }
        if (r.x < c.x - 3) {
          r.state = 'gone';
          r.active = false;
          break;
        }
        if (riding && v) {
          if (distBox(r.x, r.y + r.r, jb.x0, jb.y0, jb.x1, jb.y1) < r.r - 0.1) {
            const ram = v.ram > 0;
            smashRoad(w, r, ram);
            if (!ram) jeepHit(w, v, JEEP2.boulderHit, r.x, r.r, 'boulder');
          }
        } else if (!h.down && distBox(r.x, r.y + r.r, hb.x0, hb.y0, hb.x1, hb.y1) < r.r - 0.05) {
          if (h.vy < -1 && h.y > r.y + r.r * 1.4) {
            h.vy = HOP.bounce;
            h.grounded = false;
            h.on = -1;
            w.events.emit('bonk', r.x, r.y + 2 * r.r);
            w.events.emit('hop', h.x, r.y + 2 * r.r, 0, 0, 'boulder');
            w.hopCount++;
          } else hurtHero(w, r.x, 'boulder');
        }
        for (const e of w.enemies) {
          if (!alive(e)) continue;
          enemyBox(e, eb);
          if (distBox(r.x, r.y + r.r, eb.x0, eb.y0, eb.x1, eb.y1) < r.r) launchBody(w, e, -1);
        }
        break;
      }
      case 'rockfall': {
        if (r.t < 0 && r.state !== 'whole') {
          if (riding && v && rockfallDue(w, r, v)) {
            r.state = 'whole';
            r.t = 0;
            r.warn = ROAD.rockfallWarn;
            r.y = r.py = ROAD.rockfallFrom;
            r.vy = 0;
            w.events.emit('rock_warn', r.x, 0, ROAD.rockfallWarn);
          }
          break;
        }
        if (r.state !== 'whole') break;
        if (r.warn > 0) {
          r.warn = Math.max(0, r.warn - dt);
          break;
        }
        if (riding && v && r.y < jb.y1 && r.x + r.w / 2 > jb.x0 && r.x - r.w / 2 < jb.x1) {
          smashRoad(w, r, false);
          jeepHit(w, v, JEEP2.rockHit, r.x, r.y, 'rockfall');
          break;
        }
        if (!riding && !h.down && r.y < hb.y1 && r.x + r.w / 2 > hb.x0 && r.x - r.w / 2 < hb.x1) {
          smashRoad(w, r, false);
          hurtHero(w, r.x, 'rock');
          break;
        }
        if (r.y <= 0) {
          r.kind = 'rock';
          r.y = r.py = 0;
          r.vy = 0;
          r.key = 'l2.rock.a';
          r.h = ROAD.rockTops[0];
          w.events.emit('rock_land', r.x, 0);
          w.events.emit('debris', r.x, 0.4, 0, 0, 'stone');
        }
        break;
      }
      case 'arch':
        archRules(w, r, dt);
        break;
    }
  }
}

function rockfallDue(w: World, r: RoadThing, v: Vehicle): boolean {
  const c = w.cam;
  const sp = Math.max(1, w.scroll.v);
  const T = ROAD.rockfallWarn + Math.sqrt((2 * ROAD.rockfallFrom) / ROAD.rockfallG);
  const back = J.size[0] / 2 + 0.35 + JEEP2.box[1] + r.w / 2 + 0.1;
  const land = Math.max(back, Math.min(v.x - c.x + JEEP2.box[1] + ROAD.rockfallAhead, c.w - sp * ROAD.rockfallSee));
  return r.x - c.x - sp * T <= land;
}

function jeepBox(v: Vehicle, out: typeof jb): typeof jb {
  out.x0 = v.x + JEEP2.box[0];
  out.x1 = v.x + JEEP2.box[1];
  out.y0 = v.y + JEEP2.box[2];
  out.y1 = v.y + JEEP2.box[3];
  return out;
}

function archRules(w: World, r: RoadThing, dt: number): void {
  const h = w.hero;
  const c = w.cam;
  const x0 = r.x - r.w / 2;
  const x1 = r.x + r.w / 2;
  if (x1 < c.x - 2) {
    r.active = false;
    return;
  }
  const speed = Math.max(0.1, -r.vx);
  const lead = (x0 - (h.x + HERO.w / 2)) / speed;
  const was = r.warn;
  r.warn = lead > 0 && lead <= ROAD.archWarn ? lead : 0;
  if (was <= 0 && r.warn > 0) w.events.emit('arch_warn', r.x, r.y, r.warn);
  if (!r.hit && r.x <= h.x) {
    r.hit = true;
    w.events.emit('arch_pass', h.x, r.y);
    w.events.emit('arch_whoosh', h.x, r.y);
  }
  heroBox(w, hb);
  if (!h.down && !h.ride && hb.x1 > x0 && hb.x0 < x1 && hb.y1 > r.y && h.y < r.y + r.h) {
    if (r.vy === 0) {
      r.vy = 1;
      w.chainEnd();
      w.events.emit('arch_hit', h.x, r.y, -1);
    }
    h.x = Math.min(h.x, h.px + r.vx * dt);
    if (h.vy > 0) h.vy = 0;
    h.rolling = false;
  }
  for (const e of w.enemies) {
    if (!alive(e) || e.state === 'tumble') continue;
    enemyBox(e, eb);
    if (eb.x1 > x0 && eb.x0 < x1 && eb.y1 > r.y && e.y < r.y) launchBody(w, e, -1);
  }
}

function bikerMotion(w: World, b: Biker, dt: number, cx: number): void {
  b.px = b.x;
  b.py = b.y;
  if (!b.active) return;
  const l2 = l2Of(w);
  const h = w.hero;
  const c = w.cam;
  b.t += dt;
  b.animT += dt;
  if (b.flash > 0) b.flash = Math.max(0, b.flash - dt * 6);
  const base = l2.phase === 'chase' ? l2.frameV : 0;
  const s = w.phys.surfs[b.surf];
  if (b.state === 'wreck') {
    b.vx += clamp(w.roadV - b.vx, -10 * dt, 10 * dt);
    b.x += b.vx * dt;
    s.on = true;
    w.phys.place(s, b.x + BIKE.wreckDeck[0], BIKE.wreckDeck[2], dt);
    b.deck = { x0: s.x0, x1: s.x1, y: s.y, bouncer: false };
    if (b.x < c.x - 5) {
      b.active = false;
      b.state = 'gone';
      s.on = false;
      b.deck = null;
    }
    return;
  }
  s.on = false;
  b.deck = null;
  const ref = heroJeep(w);
  const refX = h.ride && ref ? ref.x : h.x;
  let want = base;
  const cap = l2.phase === 'chase' ? BIKE.approach + 2 : BIKE.convoyApproach;
  const room = BIKE.len / 2 + 0.8;
  const spot = l2.phase === 'chase' ? clamp(refX + b.station, cx + room, cx + c.w - room) : refX + b.station;
  if (b.state === 'in' || b.state === 'ride' || b.state === 'fire') want = base + clamp((spot - b.x) * 1.5, -cap, cap);
  else if (b.state === 'swerve') want = base + clamp((refX - b.x) * 3, -7, 7) * (b.t > BIKE.swerveT ? 1 : 0.2);
  else if (b.state === 'wobble') want = base - 1.5;
  else if (b.state === 'crash') want = w.roadV + (base - w.roadV) * Math.max(0, 1 - b.t / BIKE.crashT);
  else if (b.state === 'gone') want = base - 6;
  b.vx += clamp(want - b.vx, -9 * dt, 9 * dt);
  b.x += b.vx * dt;
  b.y = 0;
  void cx;
}

function spawnBiker(w: World, from: 'L' | 'R'): void {
  const l2 = l2Of(w);
  const b = l2.bikers.find((q) => !q.active);
  if (!b) return;
  const c = w.cam;
  b.id = w.newId();
  b.active = true;
  b.state = 'in';
  b.t = 0;
  b.anim = 'ride';
  b.animT = 0;
  b.driver = true;
  b.gunner = true;
  b.hp = BIKE.hp;
  b.driverHp = BIKE.hp;
  b.gunnerHp = 3;
  b.flash = 0;
  b.cd = 1.0;
  b.burst = 0;
  b.bursts = 0;
  b.hit = false;
  b.deck = null;
  const base = l2.phase === 'chase' ? l2.frameV : 0;
  b.x = b.px = from === 'L' ? c.x - BIKE.len / 2 - 0.6 : c.x + c.w + BIKE.len / 2 + 0.6;
  b.y = b.py = 0;
  b.vx = base + (from === 'L' ? 3 : -3);
  const side = l2.phase === 'chase' ? (from === 'L' ? -1 : 1) : -1;
  b.station = side * (l2.phase === 'chase' ? 4.4 + w.rng.next() * 1.2 : 1.2 + w.rng.next() * 1.4);
  w.events.emit('bike_in', b.x, 0, from === 'L' ? 1 : -1);
}

function bikers(w: World, dt: number): void {
  const l2 = l2Of(w);
  const h = w.hero;
  const c = w.cam;
  const v = heroJeep(w);
  const riding = !!v && h.ride === v.id && v.state !== 'wreck';
  const refX = riding && v ? v.x : h.x;
  L2_BIKERS.forEach((d, i) => {
    const key = 1 << i;
    if ((l2.bikersDone & key) !== 0) return;
    if (refX < d.at) return;
    if (d.at < L2.convoyX && (l2.phase !== 'chase' || !riding)) return;
    if (d.at >= L2.convoyX && l2.phase !== 'convoy') return;
    l2.bikersDone |= key;
    spawnBiker(w, d.from);
  });
  if (v) jeepBox(v, jb);
  for (const b of l2.bikers) {
    if (!b.active) continue;
    switch (b.state) {
      case 'in':
        b.anim = 'ride';
        if (Math.abs(b.x - (refX + b.station)) < 0.8 || b.t > 4 || (l2.phase === 'convoy' && w.inView(b.x, 1.6))) {
          b.state = 'ride';
          b.t = 0;
          b.cd = 0.5;
        }
        break;
      case 'ride':
        b.anim = 'ride';
        b.cd -= dt;
        if (l2.phase === 'boss' || l2.phase === 'gate') leaveBiker(b);
        else if (l2.phase === 'convoy') {
          if (b.t > BIKE.convoyStay) leaveBiker(b);
        } else if (b.cd <= 0 && b.gunner && !h.down && w.inView(b.x, 0.5) && w.canAttack(b.x, 0, 1.6)) {
          b.state = 'fire';
          b.t = 0;
          b.burst = BIKE.rounds;
          b.anim = h.x >= b.x + BIKE.muzzleFwd[0] ? 'fire.fwd' : 'fire.back';
          b.animT = 0;
          w.events.emit('bike_tele', b.x, 1.2);
        } else if (b.bursts >= (riding ? 2 : 1) && b.cd <= 0) {
          if (riding) {
            b.state = 'swerve';
            b.t = 0;
            b.anim = 'swerve';
            b.animT = 0;
            b.hit = false;
            w.events.emit('bike_swerve', b.x, 0.6);
          } else leaveBiker(b);
        }
        break;
      case 'fire': {
        const k = Math.floor((b.t - BIKE.tele) / BIKE.gap);
        if (b.t >= BIKE.tele && b.burst > 0 && k >= BIKE.rounds - b.burst) {
          b.burst--;
          const m = b.anim === 'fire.fwd' ? BIKE.muzzleFwd : BIKE.muzzleBack;
          const mx = b.x + m[0];
          const my = b.y + m[1];
          const face = h.x >= mx ? 1 : -1;
          enemyShot(w, mx, my, face, true, 70);
          w.events.emit('eshot', mx, my, face > 0 ? 0 : Math.PI, 0, 'biker');
        }
        if (b.burst <= 0 && b.t >= BIKE.tele + BIKE.rounds * BIKE.gap + 0.1) {
          b.state = 'ride';
          b.t = 0;
          b.cd = BIKE.rest;
          b.bursts++;
        }
        break;
      }
      case 'swerve':
        if (riding && v && !b.hit && b.t > BIKE.swerveT && v.y < 0.6 && Math.abs(b.x - v.x) < BIKE.len / 2 + 1.6) {
          b.hit = true;
          jeepHit(w, v, JEEP2.bikeHit, b.x, 0.8, 'biker');
          b.vx -= 4;
        }
        if (b.t > BIKE.swerveT + 0.9) leaveBiker(b);
        break;
      case 'wobble':
        b.anim = 'wobble';
        if (b.t >= BIKE.wobbleT) crashBiker(w, b);
        break;
      case 'crash':
        b.anim = 'crash';
        if (b.t >= BIKE.crashT) {
          b.state = 'wreck';
          b.anim = 'wreck';
          b.t = 0;
        }
        break;
      case 'gone':
        if (b.x < c.x - 5 || b.x > c.x + c.w + 6) {
          b.active = false;
        }
        break;
    }
    if (b.state === 'gone' || b.state === 'crash' || b.state === 'wreck' || b.state === 'wobble') continue;
    if (riding && v && v.ram > 0 && jb.x1 >= b.x + BIKE.box[0] && jb.x0 <= b.x + BIKE.box[1]) {
      w.addChain(b.x, 1.4);
      l2Of(w).rams++;
      wobbleBiker(w, b, true);
      continue;
    }
    hopBiker(w, b);
  }
}

function leaveBiker(b: Biker): void {
  b.state = 'gone';
  b.t = 0;
  b.anim = 'ride';
}

function wobbleBiker(w: World, b: Biker, now: boolean): void {
  b.state = 'wobble';
  b.t = 0;
  b.anim = 'wobble';
  b.animT = 0;
  b.flash = 1;
  w.addKill(300, b.x, 2.2);
  w.events.emit('kill', b.x, 0, -1, 0, 'biker');
  if (now) crashBiker(w, b);
}

function crashBiker(w: World, b: Biker): void {
  b.state = 'crash';
  b.t = 0;
  b.anim = 'crash';
  b.animT = 0;
  b.driver = false;
  b.gunner = false;
  w.events.emit('bike_crash', b.x, 0.6, b.vx - w.roadV);
  w.events.emit('debris', b.x, 0.8, 0, 0, 'metal');
}

function hopBiker(w: World, b: Biker): void {
  const h = w.hero;
  if (h.down || h.ride || !b.driver) return;
  const hx = b.x + BIKE.head[0];
  const top = b.y + BIKE.head[1];
  const falling = (!h.grounded && h.vy < HOP.minFall) || (h.grounded && h.py > h.y + 0.02);
  if (!falling || Math.abs(h.x - hx) > BIKE.hopHW + HOP.sideGrace) return;
  if (!(h.py >= top - HOP.band && h.y <= top + HOP.band)) return;
  h.y = Math.max(h.y, top);
  h.vy = HOP.bounce;
  h.grounded = false;
  h.on = -1;
  h.coyote = 0;
  h.cut = true;
  h.inv = Math.max(h.inv, HOP.inv);
  h.airBoot = true;
  h.hopT = 0;
  h.squash = HERO.squash;
  w.hitstop = Math.max(w.hitstop, HOP.hitstop);
  w.hopCount++;
  w.events.emit('bonk', hx, top);
  w.events.emit('hop', h.x, top, 0, 0, 'biker');
  w.addChain(hx, top);
  wobbleBiker(w, b, false);
}

function bikerGuarded(b: Biker): boolean {
  return b.bursts === 0 && (b.state === 'in' || b.state === 'ride' || b.state === 'fire');
}

function shotsVsBikers(w: World): void {
  const l2 = l2Of(w);
  for (const b of l2.bikers) {
    if (!b.active || b.state === 'crash' || b.state === 'wreck' || b.state === 'gone' || b.state === 'wobble') continue;
    const x0 = b.x + BIKE.box[0];
    const x1 = b.x + BIKE.box[1];
    const y0 = b.y + BIKE.box[2];
    const y1 = b.y + BIKE.box[3];
    for (const s of w.shots) {
      if (!s.active || (s.kind !== 'bullet' && s.kind !== 'pellet')) continue;
      if (segBox(s.px, s.py, s.x, s.y, x0, y0, x1, y1) < 0) continue;
      s.active = false;
      if (bikerGuarded(b)) {
        w.events.emit('spark', s.x, s.y, s.vx >= 0 ? -1 : 1).surf = 'metal';
        continue;
      }
      b.hp -= s.dmg;
      b.flash = 1;
      w.events.emit('hit', s.x, s.y, s.vx >= 0 ? 1 : -1, 1, 'biker').surf = 'metal';
      if (b.hp <= 0) {
        wobbleBiker(w, b, false);
        break;
      }
    }
  }
}

export function blastL2(w: World, x: number, y: number, r: number, dmg: number, mine: boolean): void {
  const l2 = l2Of(w);
  if (!mine || dmg <= 0) return;
  for (const b of l2.bikers) {
    if (!b.active || b.state === 'crash' || b.state === 'wreck' || b.state === 'gone' || b.state === 'wobble') continue;
    if (distBox(x, y, b.x + BIKE.box[0], b.y + BIKE.box[2], b.x + BIKE.box[1], b.y + BIKE.box[3]) > r) continue;
    b.hp -= dmg;
    b.flash = 1;
    if (b.hp <= 0) wobbleBiker(w, b, true);
  }
  for (const q of l2.road) {
    if (!q.active || q.state !== 'whole') continue;
    if (q.kind === 'barricade' && distBox(x, y, q.x - q.w / 2, 0, q.x + q.w / 2, q.h) <= r) smashRoad(w, q, false);
    if (q.kind === 'boulder' && Math.hypot(x - q.x, y - q.y - q.r) <= r + q.r * 0.5) smashRoad(w, q, false);
  }
}

function kicks(w: World): void {
  const h = w.hero;
  if (h.down || h.ride) return;
  const f = h.face;
  if (h.rolling) {
    const x0 = f > 0 ? h.x - 0.2 : h.x - BOOT.reach;
    const x1 = f > 0 ? h.x + BOOT.reach : h.x + 0.2;
    if (kickL2Shells(w, x0, x1, h.y - 0.05, h.y + BOOT.kickH, f)) l2Of(w).duds++;
    if (kickVDuds(w, x0, x1, h.y - 0.05, h.y + BOOT.kickH, f)) l2Of(w).duds++;
  } else if (h.diving) {
    const x0 = h.x - 0.4 + f * 0.2;
    const x1 = h.x + 0.4 + f * 0.2;
    if (kickL2Shells(w, x0, x1, h.y - 0.15, h.y + 1.0, f)) l2Of(w).duds++;
    if (kickVDuds(w, x0, x1, h.y - 0.15, h.y + 1.0, f)) l2Of(w).duds++;
  }
}

function settle(w: World, dt: number): void {
  if (!w.stream.on) return;
  const d = w.roadV * dt;
  if (d === 0) return;
  const lo = L2.convoyX - 20;
  const gone = w.cam.x - 3;
  for (const e of w.enemies) {
    if (!e.active || !e.grounded || e.on >= 0 || e.y > 0.05 || e.x < lo) continue;
    e.x += d;
  }
  for (const p of w.pickups) {
    if (!p.active || !p.grounded || p.on >= 0 || p.y > 0.05 || p.x < lo) continue;
    p.x += d;
    if (p.x < gone) p.active = false;
  }
  for (const p of w.props) {
    if (!p.active || p.dead || !p.grounded || p.on >= 0 || p.y > 0.05 || p.x < lo) continue;
    p.x += d;
    if (p.x < gone) p.active = false;
  }
  for (const c of w.captives) {
    if (!c.active || !c.grounded || c.on >= 0 || c.y > 0.05 || c.x < lo) continue;
    c.x += d;
    if (c.x < gone) c.active = false;
  }
  for (const s of w.eshots) {
    if (!s.active || !s.landed || s.kind !== 'grenade' || s.y > 0.05 || s.x < lo) continue;
    s.x += d;
    if (s.x < gone) s.active = false;
  }
}

export function updateL2Shot(w: World, s: EShot, dt: number): void {
  if (s.kind === 'vbomb') updateVBomb(w, s, dt);
  else castShot(w, s, dt);
}

export function respawnL2(w: World): void {
  const l2 = l2Of(w);
  const h = w.hero;
  const cp = w.checkpoint;
  l2.bikersDone = 0;
  L2_BIKERS.forEach((d, i) => {
    if (d.at <= cp + 0.5) l2.bikersDone |= 1 << i;
  });
  for (const b of l2.bikers) {
    b.active = false;
    b.state = 'gone';
    b.deck = null;
    w.phys.surfs[b.surf].on = false;
  }
  L2_ROAD.forEach((d, i) => {
    const r = l2.road[i];
    r.kind = d.kind;
    r.key = d.key ?? '';
    r.active = true;
    if (d.x > cp + 0.5 || r.kind === 'boulder' || r.kind === 'rockfall') resetRoad(w, r, d.x);
    if (d.x <= cp + 0.5 && (d.kind === 'boulder' || d.kind === 'rockfall')) {
      r.active = false;
      r.state = 'gone';
    }
  });
  for (const r of l2.road) if (r.kind === 'arch') r.active = false;
  const mt = l2.trucks[4];
  mt.active = false;
  mt.state = 'hidden';
  mt.t = cp >= L2_MORTAR_TRUCK.until ? -1 : 0;
  for (const i of mt.surfs) w.phys.surfs[i].on = false;
  const t1 = l2.trucks[0];
  t1.state = 'station';
  t1.x = t1.px = t1.station;
  t1.vx = 0;
  placeTruck(w, t1, 1 / 60, true);
  for (const v of w.vehicles) if (v.active && v.kind === 'jeep') killJeep(w, v);
  l2.leap.on = false;
  l2.fresh = -1;
  l2.jeep = 0;
  resetVulture(w);
  w.stream.on = false;
  w.stream.v = 0;
  w.stream.left = Infinity;
  w.scroll.on = false;
  if (cp < L2.chaseX0 - 2) {
    l2.phase = 'quarry';
    makeJeep(w, JEEP2.x, cp < 60);
  } else if (cp < L2.convoyX) {
    l2.phase = 'chase';
    const v = makeJeep(w, cp + 1.05, false);
    mountJeep(w, v);
  } else {
    l2.phase = h.x >= L2.bossX ? 'boss' : 'convoy';
    w.stream.on = true;
    w.stream.v = L2.speed;
    l2.archT = ROAD.archAfterRespawn;
  }
  if (w.gateOpen) w.stream.on = false;
}
