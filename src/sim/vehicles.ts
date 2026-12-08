import { GEO, HERO, JEEP, RIDE } from '../data/defs';
import { DEG, clamp, distBox, segBox } from './core';
import { DUCK_Y } from './heroAtlas';
import { alive, enemyBox, initEnemy, launchBody } from './enemies';
import { burstGate, smashBoom } from './hazards';
import { explode } from './shots';
import { KIT } from './kitAtlas';
import { Vehicle, type Enemy, type InputFrame, type VehicleDef } from './types';
import type { Surf } from './geom';
import type { World } from './world';
import { l2Absorbs, l2Motion, l2RideInput, updateL2 } from './l2/l2';

const B = KIT.boat;
const J = KIT.jeep;
const eb = { x0: 0, y0: 0, x1: 0, y1: 0 };
const hb = { x0: 0, y0: 0, x1: 0, y1: 0 };

export function bowX(v: Vehicle): number {
  return v.x + v.face * B.bow[0];
}
function sternX(v: Vehicle): number {
  return v.x - v.face * B.size[0] * 0.5;
}

export function mountAt(v: Vehicle, out: { x: number; y: number }): { x: number; y: number } {
  const m = v.kind === 'jeep' ? J.mount : B.mount;
  out.x = v.x + v.face * m[0];
  out.y = v.y + m[1];
  return out;
}
const mp = { x: 0, y: 0 };

export function gunnerHead(v: Vehicle): { x: number; y: number; hw: number } | null {
  if (!v.active || v.gunner === 0 || v.owner !== 'enemy' || v.state === 'sink' || v.state === 'gone' || v.state === 'wreck') return null;
  mountAt(v, mp);
  return { x: mp.x + v.gunFace * KIT.gunner.head[0], y: mp.y + KIT.gunner.head[1], hw: KIT.gunner.headW / 2 + 0.1 };
}

function boatSurfs(w: World, v: Vehicle): void {
  v.surfs.length = 0;
  for (let i = 0; i < B.decks.length; i++) {
    w.phys.addSurf('oneway', 0, 1, 0, 0, false, false);
    v.surfs.push(w.phys.surfs.length - 1);
  }
  v.decks = B.decks.map(() => ({ x0: 0, x1: 0, y: 0 }));
}

function newBoat(w: World, x: number, face: 1 | -1): Vehicle {
  let v = w.vehicles.find((q) => !q.active && q.kind === 'boat');
  if (!v) {
    v = new Vehicle();
    w.vehicles.push(v);
    boatSurfs(w, v);
  }
  const surfs = v.surfs;
  const decks = v.decks;
  Object.assign(v, new Vehicle());
  v.surfs = surfs;
  v.decks = decks;
  v.active = true;
  v.id = w.newId();
  v.kind = 'boat';
  v.x = v.px = x;
  v.y = v.py = GEO.waterY;
  v.face = face;
  v.gunFace = -face as 1 | -1;
  v.hp = v.maxHp = RIDE.boatHp;
  v.gunHp = RIDE.gunnerHp;
  v.gunner = 1;
  v.owner = 'enemy';
  v.cd = 1.2;
  for (const i of v.surfs) w.phys.surfs[i].on = true;
  placeDecks(w, v, 1 / 60, true);
  return v;
}

function newJeep(w: World, x: number, y: number, face: 1 | -1): Vehicle {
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
  v.y = v.py = y;
  v.face = face;
  v.gunFace = face;
  v.hp = v.maxHp = JEEP.hp;
  v.gunHp = JEEP.gunnerHp;
  v.gunner = 1;
  v.driver = true;
  v.owner = 'enemy';
  v.cd = 0.8;
  for (const i of v.surfs) w.phys.surfs[i].on = true;
  w.phys.surfs[v.body].on = true;
  placeDecks(w, v, 1 / 60, true);
  return v;
}

export function initVehicles(w: World): void {
  (w.level.vehicles ?? []).forEach((d, i) => {
    if (!d.moor) return;
    const v = newBoat(w, d.x ?? 0, 1);
    v.def = i;
    v.state = 'stop';
    v.moored = true;
  });
}

function placeDecks(w: World, v: Vehicle, dt: number, snap: boolean): void {
  const P = w.phys;
  for (let i = 0; i < v.surfs.length; i++) {
    const s: Surf = P.surfs[v.surfs[i]];
    const d = v.decks[i];
    if (v.kind === 'jeep') {
      const dk = J.decks[i];
      d.x0 = v.x + Math.min(v.face * dk[0], v.face * dk[1]);
      d.x1 = v.x + Math.max(v.face * dk[0], v.face * dk[1]);
      d.y = v.y + dk[2] - (v.state === 'wreck' ? 0.12 : 0);
    } else if (v.state === 'wreck' && i === 0) {
      const bd = B.beachDeck;
      d.x0 = v.x + Math.min(v.face * bd[0], v.face * bd[1]);
      d.x1 = v.x + Math.max(v.face * bd[0], v.face * bd[1]);
      d.y = v.y + (bd[2] + bd[3]) / 2;
    } else if (v.state === 'wreck') {
      d.x0 = d.x1 = v.x;
      d.y = -10;
      s.on = false;
      continue;
    } else {
      const dk = B.decks[i];
      d.x0 = v.x + Math.min(v.face * dk[0], v.face * dk[1]);
      d.x1 = v.x + Math.max(v.face * dk[0], v.face * dk[1]);
      d.y = v.y + dk[2];
    }
    if (snap) {
      s.x0 = d.x0;
      s.x1 = d.x1;
      s.y = s.py = s.y0 = d.y;
    } else P.place(s, d.x0, d.y, dt);
  }
  if (v.body >= 0) {
    const s: Surf = P.surfs[v.body];
    jeepBody(v, hb);
    if (snap) {
      s.x0 = hb.x0;
      s.x1 = hb.x1;
      s.y = s.py = hb.y1;
      s.y0 = v.y;
    } else {
      s.y0 = s.y - (hb.y1 - v.y);
      P.place(s, hb.x0, hb.y1, dt);
    }
  }
}

export function vehicleMotion(w: World, dt: number): void {
  if (w.l2) {
    l2Motion(w, dt);
    return;
  }
  const P = w.phys;
  const h = w.hero;
  const t = P.clock;
  w.scrollDx = 0;
  for (const v of w.vehicles) {
    if (!v.active) continue;
    v.px = v.x;
    v.py = v.y;
    if (v.state === 'gone') continue;
    if (v.kind === 'jeep') {
      jeepMotion(w, v, dt);
      jeepClear(w, v);
      continue;
    }
    if (v.state === 'wreck') {
      if (v.t < RIDE.beachT) {
        const k = Math.min(1, (v.t + dt) / RIDE.beachT);
        const e = 1 - (1 - k) * (1 - k);
        v.x = v.skidX0 + (v.skidX1 - v.skidX0) * e;
        v.y = GEO.waterY + (0 - GEO.waterY) * e;
        v.tilt = B.beachTilt * e * v.face;
      }
      placeDecks(w, v, dt, false);
      continue;
    }
    let want = 0;
    if (v.owner === 'hero') {
      const base = w.scroll.on ? w.scroll.v : 0;
      want = base + (h.ride === v.id ? v.steer * RIDE.steer : 0) + (v.ram > 0 ? RIDE.ramV : 0);
    } else if (v.owner === 'enemy' && v.state !== 'sink' && v.def >= 0 && !(w.level.vehicles ?? [])[v.def]?.moor) {
      const ref = heroBoat(w);
      const refX = ref ? ref.x : h.x;
      const refV = w.scroll.on ? w.scroll.v : 0;
      if (v.state === 'out') want = (v.station < 0 ? -1 : 1) * RIDE.enemyV;
      else want = clamp((refX + v.station - v.x) * 1.6 + refV, -RIDE.enemyV, RIDE.enemyV);
    } else if (v.owner === 'none' || v.state === 'sink') {
      const tied = v.def >= 0 && !!(w.level.vehicles ?? [])[v.def]?.moor;
      want = v.state === 'sink' || tied ? 0 : RIDE.current;
    }
    v.vx += clamp(want - v.vx, -8 * dt, 8 * dt);
    if (v.ram > 0 && v.owner === 'hero') v.vx = Math.max(v.vx, want);
    let nx = v.x + v.vx * dt;
    nx = blockAhead(w, v, nx);
    if (v.owner === 'hero' && w.scroll.on) {
      const c = w.cam;
      nx = clamp(nx, c.x + RIDE.margin, Math.max(c.x + RIDE.margin, c.x + c.w - RIDE.margin));
    }
    v.vx = (nx - v.x) / dt;
    v.x = nx;
    const loaded = v.surfs.some((i) => P.load[i] === true);
    const dip = loaded ? RIDE.dip : 0;
    v.tilt = 0.02 * Math.sin((t / RIDE.bobPer) * Math.PI * 2 + v.id);
    let y = GEO.waterY + RIDE.bob * Math.sin((t / RIDE.bobPer) * Math.PI * 2 + v.id * 1.3) - dip;
    if (v.state === 'sink') {
      const k = Math.min(1, v.t / RIDE.sinkT);
      y -= RIDE.sinkDepth * k;
      v.tilt = 0.12 * k * v.face;
    }
    v.y += clamp(y - v.y, -0.6 * dt - (v.state === 'sink' ? 1 : 0), 0.6 * dt);
    placeDecks(w, v, dt, false);
  }
  const s = w.scroll;
  if (s.on) {
    const b = heroBoat(w);
    const c = w.cam;
    if (b && (h.ride === b.id || (h.grounded && b.surfs.includes(h.on)))) w.rideAway = 0;
    else if (h.grounded || h.down) w.rideAway += dt;
    if (!b || w.rideAway > RIDE.awayT) s.on = false;
    else if (b.x - c.x > RIDE.margin + 0.6) w.scrollDx = s.v * dt;
  }
}

function jeepMotion(w: World, v: Vehicle, dt: number): void {
  const h = w.hero;
  const d = v.def >= 0 ? (w.level.vehicles ?? [])[v.def] : null;
  let want = 0;
  if (v.state === 'in') {
    let stop = d?.x ?? v.x;
    const front = v.x + v.face * (J.size[0] / 2);
    if (!h.down && (h.x - front) * v.face > -0.5 && (h.x - front) * v.face < 1.5 && h.y < v.y + 1.8) stop = v.x;
    const left = (stop - v.x) * v.face;
    want = left > 0.05 ? v.face * Math.min(JEEP.speed, Math.sqrt(2 * JEEP.brake * left)) : 0;
  } else if (v.state === 'out') want = -v.face * JEEP.speed * 0.7;
  const acc = (Math.abs(want) < Math.abs(v.vx) ? JEEP.brake : JEEP.brake * 0.8) * dt;
  v.vx += clamp(want - v.vx, -acc, acc);
  v.x += v.vx * dt;
  v.wheel += (v.vx * dt) / J.wheelR;
  const brake = v.state === 'in' && Math.abs(want) < Math.abs(v.vx) - 0.2;
  v.tilt += ((brake ? -0.05 * v.face : 0) - v.tilt) * Math.min(1, dt * 8);
  const g = w.phys.staticSupportY(v.x, v.y + 0.5);
  v.y = g > -1e8 ? g : v.y;
  placeDecks(w, v, dt, false);
}

function heroBoat(w: World): Vehicle | null {
  for (const v of w.vehicles) if (v.active && v.owner === 'hero' && v.state !== 'gone' && v.state !== 'wreck') return v;
  return null;
}

function blockAhead(w: World, v: Vehicle, nx: number): number {
  const dir = nx >= v.x ? 1 : -1;
  const reach = dir === v.face ? B.bow[0] : B.size[0] / 2;
  const front = nx + dir * reach;
  let lim = nx;
  const ram = v.owner === 'hero' && v.ram > 0;
  for (const z of w.hazards) {
    if (!z.active) continue;
    let x0 = 0;
    let x1 = 0;
    if (z.kind === 'boom' && z.state === 'whole') {
      x0 = z.x;
      x1 = z.x + z.w;
    } else if (z.kind === 'gate' && z.state === 'whole') {
      x0 = z.x - KIT.gate.w / 2;
      x1 = z.x + KIT.gate.w / 2;
    } else continue;
    if (dir > 0 && front > x0 && v.x + reach <= x0 + 0.05) {
      if (ram && v.vx >= (z.kind === 'gate' ? RIDE.gateMin : RIDE.ramMin)) continue;
      lim = Math.min(lim, x0 - reach);
    } else if (dir < 0 && front < x1 && v.x - reach >= x1 - 0.05) lim = Math.max(lim, x1 + reach);
  }
  for (const o of w.vehicles) {
    if (o === v || !o.active || o.kind !== 'boat' || o.state === 'gone' || o.state === 'wreck' || o.state === 'sink') continue;
    const half = B.size[0] / 2;
    if (dir > 0 && o.x > v.x && front > o.x - half) {
      if (ram && v.vx >= RIDE.ramMin) continue;
      if (v.owner === 'hero' && o.owner === 'none' && shoveSpare(w, v, o, front, dir)) continue;
      lim = Math.min(lim, o.x - half - reach - 0.05);
    } else if (dir < 0 && o.x < v.x && front < o.x + half) {
      if (v.owner === 'hero' && o.owner === 'none' && shoveSpare(w, v, o, front, dir)) continue;
      lim = Math.max(lim, o.x + half + reach + 0.05);
    }
  }
  return dir > 0 ? Math.max(v.x, lim) : Math.min(v.x, lim);
}

function shoveSpare(w: World, v: Vehicle, o: Vehicle, front: number, dir: number): boolean {
  const want = front + dir * (B.size[0] / 2 + 0.05);
  const got = blockAhead(w, o, want);
  if (Math.abs(got - want) < 0.01) {
    o.x = want;
    o.vx = dir > 0 ? Math.max(o.vx, v.vx) : Math.min(o.vx, v.vx);
    return true;
  }
  o.state = 'sink';
  o.t = 0;
  w.events.emit('veh_sink', o.x, o.y + 0.5, dir, 0, 'boat');
  return true;
}

export function updateVehicles(w: World, dt: number): void {
  if (w.l2) {
    updateL2(w, dt);
    return;
  }
  const h = w.hero;
  const c = w.cam;
  (w.level.vehicles ?? []).forEach((d: VehicleDef, i) => {
    if (d.moor || w.vehicleDone[i]) return;
    if (d.kind === 'jeep') {
      if (w.camRight < (d.at ?? 0) || h.down) return;
      w.vehicleDone[i] = true;
      const fromL = d.from === 'L';
      const x = fromL ? c.x - J.size[0] : c.x + c.w + J.size[0];
      const v = newJeep(w, x, Math.max(0, w.phys.staticSupportY(x, 0.5)), fromL ? 1 : -1);
      v.def = i;
      v.state = 'in';
      v.t = 0;
      v.vx = v.face * JEEP.speed;
      w.events.emit('veh_arrive', v.x, v.y, v.face, 0, 'jeep');
      return;
    }
    if (h.x < (d.at ?? 0) || !h.ride) return;
    w.vehicleDone[i] = true;
    const fromL = d.from === 'L';
    const v = newBoat(w, fromL ? c.x - 3.2 : c.x + c.w + 3.2, fromL ? 1 : -1);
    v.def = i;
    v.state = 'in';
    v.station = d.station ?? (fromL ? -6.6 : 6.6);
    v.t = 0;
    v.vx = w.scroll.on ? w.scroll.v : 0;
    w.events.emit('veh_arrive', v.x, v.y, fromL ? 1 : -1, 0, 'boat');
  });
  if (w.rideHint) w.rideHint.on = false;
  for (const v of w.vehicles) {
    if (!v.active) continue;
    v.t += dt;
    if (v.flash > 0) v.flash = Math.max(0, v.flash - dt * 6);
    if (v.mountCd > 0) v.mountCd -= dt;
    if (v.ramCd > 0) v.ramCd -= dt;
    if (v.ram > 0) v.ram -= dt;
    if (v.state === 'gone') {
      v.active = false;
      continue;
    }
    if (v.state === 'sink') {
      if (v.t >= RIDE.sinkT) {
        v.state = 'gone';
        for (const i of v.surfs) w.phys.surfs[i].on = false;
        if (v.body >= 0) w.phys.surfs[v.body].on = false;
        if (h.ride === v.id) h.ride = 0;
      }
      continue;
    }
    if (v.kind === 'jeep') jeepClear(w, v);
    if (v.state === 'wreck') continue;
    if (v.kind === 'jeep') {
      jeepRules(w, v);
      gunner(w, v, dt);
      continue;
    }
    if (v.owner === 'enemy' && v.state === 'in' && Math.abs(v.vx - (w.scroll.on ? w.scroll.v : 0)) < 0.6 && v.t > 1) {
      v.state = 'stop';
      v.t = 0;
    }
    const d = v.def >= 0 ? (w.level.vehicles ?? [])[v.def] : null;
    if (v.owner === 'enemy' && v.state === 'stop' && d && !d.moor && v.t > (d.hold ?? 10)) {
      v.state = 'out';
      v.station = v.station < 0 ? -40 : 40;
    }
    if (v.state === 'out' && (v.x < c.x - 6 || v.x > c.x + c.w + 6)) {
      v.active = false;
      for (const i of v.surfs) w.phys.surfs[i].on = false;
      if (v.body >= 0) w.phys.surfs[v.body].on = false;
      continue;
    }
    gunner(w, v, dt);
    ramming(w, v);
    if (v.kind === 'boat' && v.owner === 'none' && v.gunner === 0 && !w.hintsDone.ride && !(w.rideHint && w.rideHint.on)) {
      mountAt(v, mp);
      if (mp.x >= c.x - 0.5) {
        if (!w.rideHint) w.rideHint = w.hintAt(mp.x, mp.y + 1.6, 'ride');
        w.rideHint.x = mp.x;
        w.rideHint.y = mp.y + 1.6;
        w.rideHint.on = true;
      }
    }
    if (v.kind === 'boat' && v.owner !== 'enemy' && v.gunner === 0 && h.ride === 0 && v.mountCd <= 0 && !h.down && h.grounded && v.surfs.includes(h.on)) {
      mountAt(v, mp);
      if (Math.abs(h.x - mp.x) < 0.45) mount(w, v);
    }
    const ride = w.level.rides.find((r) => r.kind === 'boat');
    if (ride && v.owner === 'hero' && bowX(v) >= ride.x1) beach(w, v, ride.x1);
  }
  if (w.rideHint && w.hintsDone.ride) w.rideHint.on = false;
}

function jeepRules(w: World, v: Vehicle): void {
  const c = w.cam;
  if (v.state === 'in' && Math.abs(v.vx) < 0.05 && v.t > 0.5) {
    v.state = 'stop';
    v.t = 0;
  }
  if (v.state === 'stop' && v.owner === 'enemy' && v.t > JEEP.stay) {
    v.state = 'out';
    v.t = 0;
  }
  if (v.state === 'out' && (v.x < c.x - 6 || v.x > c.x + c.w + 6)) {
    v.active = false;
    for (const i of v.surfs) w.phys.surfs[i].on = false;
    if (v.body >= 0) w.phys.surfs[v.body].on = false;
  }
}

function mount(w: World, v: Vehicle): void {
  const h = w.hero;
  v.owner = 'hero';
  v.state = 'free';
  if (v.armourMax === 0) v.armour = v.armourMax = RIDE.armour;
  v.gunFace = v.face;
  v.steer = 0;
  h.ride = v.id;
  h.face = v.face;
  h.rolling = false;
  h.diving = false;
  h.crouch = false;
  w.hintsDone.ride = true;
  const ride = w.level.rides.find((r) => r.kind === 'boat' && v.x >= r.x0 - 3 && v.x <= r.x1);
  if (ride) {
    w.scroll.on = true;
    w.rideAway = 0;
    w.scroll.v = ride.v;
    w.scroll.x0 = ride.x0;
    w.scroll.x1 = ride.x1;
  }
  mountAt(v, mp);
  w.events.emit('ride_on', mp.x, mp.y, v.face, 0, 'boat');
}

function dismount(w: World, v: Vehicle | null, thrown: boolean): void {
  const h = w.hero;
  h.ride = 0;
  if (v) {
    v.mountCd = RIDE.remount;
    v.steer = 0;
    v.ram = 0;
  }
  h.grounded = false;
  h.on = -1;
  if (thrown) {
    h.vy = RIDE.beachVy;
    h.vx = (v ? v.face : 1) * 3;
    h.inv = Math.max(h.inv, RIDE.wreckInv);
    h.cut = true;
  }
  w.events.emit('ride_off', h.x, h.y, thrown ? 1 : 0, 0, 'boat');
}

function beach(w: World, v: Vehicle, x1: number): void {
  const h = w.hero;
  v.state = 'wreck';
  v.t = 0;
  v.ram = 0;
  v.skidX0 = v.x;
  v.skidX1 = x1 + 4.4;
  v.vx = 0;
  w.scroll.on = false;
  w.events.emit('beach', bowX(v), 0, v.face, 0, 'boat');
  if (h.ride === v.id) {
    dismount(w, v, false);
    h.vy = RIDE.beachVy;
    h.vx = v.face * RIDE.beachVx;
    h.inv = Math.max(h.inv, RIDE.wreckInv);
    h.cut = true;
    const sx = x1 + v.face * 3;
    h.safeX = sx;
    h.safeY = w.phys.staticSupportY(sx, 1);
  }
  w.hitstop = Math.max(w.hitstop, 0.06);
}

function gunner(w: World, v: Vehicle, dt: number): void {
  const h = w.hero;
  v.gunT += dt;
  if (v.owner !== 'enemy' || v.gunner === 0) return;
  const G = v.kind === 'jeep' ? JEEP : RIDE;
  mountAt(v, mp);
  if (Math.abs(h.x - mp.x) > 0.6) v.gunFace = h.x >= mp.x ? 1 : -1;
  const near = !h.down && Math.abs(h.x - mp.x) < G.reach && w.inView(mp.x, 0.5) && (v.kind !== 'jeep' || v.state === 'stop');
  if (v.gunner === 1) {
    v.cd -= dt;
    if (v.cd <= 0 && near && w.canAttack(mp.x, mp.y, 1)) {
      v.gunner = 2;
      v.gunT = 0;
      v.burst = G.rounds;
    }
    return;
  }
  if (v.gunT < G.tele) return;
  const k = Math.floor((v.gunT - G.tele) / G.gap);
  const fired = G.rounds - v.burst;
  if (k >= fired && v.burst > 0) {
    v.burst--;
    const mx = mp.x + v.gunFace * KIT.gunner.muzzleFire[0];
    const my = mp.y + KIT.gunner.muzzleFire[1];
    const s = w.allocEShot();
    if (s) {
      const first = v.kind === 'jeep' && v.bursts === 0;
      const ty = first ? h.y + DUCK_Y + 0.14 : h.y + (h.crouch ? 0.5 : 0.9);
      const tx = first ? h.x + v.gunFace * (HERO.w / 2) * (ty < my ? 1 : -1) : h.x;
      let ang = Math.atan2(ty - my, (tx - mx) * v.gunFace);
      ang = clamp(ang, -40 * DEG, 40 * DEG);
      const sp = w.bulletSpeed * RIDE.tracerSpeedMul;
      s.active = true;
      s.kind = 'tracer';
      s.x = s.px = mx;
      s.y = s.py = my;
      s.vx = Math.cos(ang) * sp * v.gunFace;
      s.vy = Math.sin(ang) * sp;
      s.ang = Math.atan2(s.vy, s.vx);
      s.r = 0.16;
      s.age = 0;
      s.life = G.reach / sp + 0.5;
      s.fuse = 0;
      s.dud = false;
      s.landed = false;
      s.gravity = 0;
      s.radius = 0;
      s.rot = s.ang;
      w.events.emit('eshot', mx, my, s.ang, 0, 'tracer');
    }
  }
  if (v.burst <= 0 && v.gunT > G.tele + G.rounds * G.gap) {
    v.gunner = 1;
    v.gunT = 0;
    v.cd = G.rest;
    v.bursts++;
  }
}

function ramming(w: World, v: Vehicle): void {
  if (v.state === 'sink') return;
  const front = bowX(v);
  const ram = v.owner === 'hero' && v.ram > 0;
  for (const z of w.hazards) {
    if (!z.active) continue;
    if (z.kind === 'float_mine' && z.state === 'float') {
      if (Math.abs(z.x - front) < KIT.floatMine.r + 0.2 || (z.x > Math.min(sternX(v), front) && z.x < Math.max(sternX(v), front))) {
        if (ram) {
          z.state = 'gone';
          z.active = false;
          const s = w.allocShot();
          if (s) {
            s.active = true;
            s.kind = 'mine';
            s.x = s.px = z.x + v.face * 0.6;
            s.y = s.py = GEO.waterY + 0.05;
            s.vx = v.face * (v.vx + 5);
            s.vy = 0;
            s.age = 0;
            s.life = 1.6;
            s.dmg = 8;
            s.rot = 0;
            s.ret = false;
            s.gravity = 0;
          }
          w.events.emit('ram_hit', z.x, z.y, v.face, 0, 'float_mine');
        } else if (v.owner === 'hero') {
          z.byHero = true;
          z.hp = 0;
          armourHit(w, v, RIDE.mineArmour);
          w.events.emit('ride_hit', z.x, z.y, 0, 0, 'mine');
          z.state = 'gone';
          z.active = false;
          explode(w, z.x, z.y, 1.6, 8, false, false, 'mine', 'punt', 'mine');
        }
      }
    }
    if (!ram || v.vx < RIDE.ramMin) continue;
    if (z.kind === 'boom' && z.state === 'whole' && front >= z.x - 0.1 && front <= z.x + z.w) {
      smashBoom(w, z, true);
      w.events.emit('ram_hit', z.x, z.y + 0.6, v.face, 0, 'boom');
      w.hitstop = Math.max(w.hitstop, 0.05);
    }
    if (z.kind === 'gate' && z.state === 'whole' && v.vx >= RIDE.gateMin && front >= z.x - KIT.gate.w / 2 - 0.1) {
      burstGate(w, z, true);
      w.events.emit('ram_hit', z.x, z.y + 1.2, v.face, 1, 'gate');
      w.hitstop = Math.max(w.hitstop, 0.08);
    }
  }
  if (!ram || v.vx < RIDE.ramMin) return;
  for (const o of w.vehicles) {
    if (o === v || !o.active || o.kind !== 'boat' || o.state === 'sink' || o.state === 'gone' || o.state === 'wreck' || o.owner === 'hero') continue;
    const half = B.size[0] / 2;
    if (front >= o.x - half - 0.1 && front <= o.x + half && v.x < o.x) {
      w.events.emit('ram_hit', o.x - half, o.y + 0.5, v.face, 0, 'boat');
      if (o.gunner > 0) gunnerOut(w, o, v.face, 'ram');
      hurtBoat(w, o, 99);
      w.addChain(o.x, o.y + 1);
      w.hitstop = Math.max(w.hitstop, 0.06);
    }
  }
}

function jeepClear(w: World, v: Vehicle): void {
  const h = w.hero;
  if (h.ride !== 0 || h.down || v.body < 0) return;
  const s = w.phys.surfs[v.body];
  if (!s.on) return;
  const hw = HERO.w / 2;
  if (h.x + hw <= s.x0 + 0.02 || h.x - hw >= s.x1 - 0.02 || h.y >= s.y - 0.02 || h.y + HERO.h <= s.y0) return;
  const side = Math.abs(v.vx) > 0.3 ? Math.sign(v.vx) : h.x < (s.x0 + s.x1) / 2 ? -1 : 1;
  const tx = side < 0 ? s.x0 - hw - 0.01 : s.x1 + hw + 0.01;
  w.limits(lim);
  const c = w.cam;
  const lo = Math.max(lim.l, c.x) + 0.35;
  const hi = Math.min(lim.r, c.x + c.w) - 0.35;
  if (tx >= lo && tx <= hi && !solidAt(w, tx, h.y, v.body)) {
    h.x = tx;
    if (h.vx * side < 0) h.vx = 0;
    return;
  }
  h.x = clamp(h.x, s.x0 + hw + 0.01, s.x1 - hw - 0.01);
  let top = s.y;
  let on = v.body;
  for (let i = 0; i < v.surfs.length; i++) {
    const d = w.phys.surfs[v.surfs[i]];
    if (h.x >= d.x0 && h.x <= d.x1 && d.y > top) {
      top = d.y;
      on = v.surfs[i];
    }
  }
  h.y = top;
  h.vy = 0;
  h.grounded = true;
  h.on = on;
}
const lim = { l: 0, r: 0 };

function solidAt(w: World, x: number, y: number, skip: number): boolean {
  const hw = HERO.w / 2 - 0.02;
  const P = w.phys;
  for (let i = 0; i < P.surfs.length; i++) {
    const s = P.surfs[i];
    if (i === skip || !s.on || s.kind !== 'solid') continue;
    if (x + hw > s.x0 && x - hw < s.x1 && s.y0 < y + HERO.h - 0.1 && s.y > y + 0.1) return true;
  }
  return false;
}

export function gunnerOut(w: World, v: Vehicle, dir: number, how: 'hop' | 'shot' | 'ram'): void {
  if (v.gunner === 0) return;
  mountAt(v, mp);
  v.gunner = 0;
  v.gunT = 0;
  v.burst = 0;
  if (v.owner === 'enemy') {
    v.owner = 'none';
    if (v.state !== 'sink') v.state = 'free';
  }
  w.events.emit('gunner_out', mp.x, mp.y + 0.6, dir, 0, how);
  const e = w.allocEnemy();
  if (e) {
    initEnemy(w, e, 'rifleman', mp.x, mp.y, false, -1);
    if (how === 'shot') {
      launchBody(w, e, dir);
      e.vx *= 0.4;
      e.vy = 4;
    } else launchBody(w, e, dir);
  }
  if (v.kind === 'jeep') {
    if (v.state === 'in' || v.state === 'out') v.state = 'stop';
    v.state = v.state === 'wreck' ? 'wreck' : 'free';
    if (v.driver) bailDriver(w, v, e);
  }
}

function bailDriver(w: World, v: Vehicle, gunner: Enemy | null): void {
  v.driver = false;
  const e = w.allocEnemy();
  if (!e) return;
  const h = w.hero;
  const half = J.size[0] / 2;
  let dir = h.x < v.x ? 1 : -1;
  let tx = v.x + dir * (half + 0.8);
  const okAt = (x: number): boolean => w.inView(x, 0.8) && w.phys.groundAt(x, 0.4) && Math.abs(w.phys.staticSupportY(x, v.y + 0.5) - v.y) < 0.3;
  let vy = 4.5;
  if (!okAt(tx)) {
    dir = -dir;
    tx = v.x + dir * (half + 0.8);
    vy = 7;
    const far = h.x + dir * 1.0;
    if (Math.abs(tx - h.x) < 0.9 && h.y < v.y + 0.5 && okAt(far)) tx = far;
  }
  const x = v.x + dir * 0.4;
  const y = v.y + 1.3;
  initEnemy(w, e, 'rifleman', x, y, false, -1);
  e.grounded = false;
  e.on = -1;
  const g = 41.7;
  const T = (vy + Math.sqrt(vy * vy + 2 * g * (y - v.y))) / g;
  e.vx = (tx - x) / T;
  e.vy = vy;
  e.dropIn = true;
  e.face = h.x >= tx ? 1 : -1;
  e.cd = 1.4;
  if (gunner && gunner.active && gunner.state === 'tumble') gunner.hitIds[gunner.hitIds.length - 1] = e.id;
  w.events.emit('bail', x, y, dir, 0, 'jeep');
}

function wreckBlast(w: World, v: Vehicle): void {
  const ev = w.events.emit('explode', v.x, v.y + 0.6, 2.2, 1, 'vehicle');
  ev.cause = 'vehicle';
  ev.g = 1;
  ev.sy = GEO.waterY;
  ev.surf = 'water';
  w.events.emit('debris', v.x, v.y + 0.8, 0, 0, 'metal');
}

export function hurtBoat(w: World, v: Vehicle, dmg: number): void {
  if (v.state === 'sink' || v.state === 'gone' || v.state === 'wreck') return;
  v.hp -= dmg;
  v.flash = 1;
  if (v.hp <= 0 && v.kind === 'jeep') {
    v.state = 'wreck';
    v.t = 0;
    v.vx = 0;
    w.events.emit('veh_wreck', v.x, v.y + 0.8, 0, 0, 'jeep');
    v.driver = false;
    if (v.gunner > 0) gunnerOut(w, v, -v.face, 'shot');
    v.state = 'wreck';
    v.gunner = 0;
    explode(w, v.x, v.y + 0.8, 2.4, 6, true, true, 'vehicle', 'punt', 'vehicle');
    w.events.emit('debris', v.x, v.y + 1.0, 0, 0, 'metal');
    w.addKill(JEEP.score, v.x, v.y + 2);
    return;
  }
  if (v.hp <= 0) {
    v.state = 'sink';
    v.t = 0;
    w.events.emit('veh_sink', v.x, v.y + 0.5, 0, 0, 'boat');
    w.events.emit('veh_wreck', v.x, v.y + 0.5, 0, 0, 'boat');
    wreckBlast(w, v);
    if (v.gunner > 0) gunnerOut(w, v, -v.face, 'shot');
  }
}

function armourHit(w: World, v: Vehicle, dmg: number): boolean {
  if (v.armour <= 0) return false;
  v.armour = Math.max(0, v.armour - dmg);
  v.flash = 1;
  w.events.emit('ride_hit', v.x, v.y + 0.8, v.armour, v.armourMax, 'boat');
  if (v.armour <= 0) {
    v.state = 'sink';
    v.t = 0;
    w.scroll.on = false;
    w.events.emit('ride_wreck', v.x, v.y + 0.8, 0, 0, 'boat');
    w.events.emit('veh_sink', v.x, v.y + 0.5, 0, 0, 'boat');
    wreckBlast(w, v);
    if (w.hero.ride === v.id) dismount(w, v, true);
  }
  return true;
}

export function rideAbsorbs(w: World): boolean {
  if (w.l2) return l2Absorbs(w);
  const h = w.hero;
  if (!h.ride) return false;
  const v = w.vehicles.find((q) => q.id === h.ride);
  if (!v || !v.active) return false;
  return armourHit(w, v, 1);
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
    enemyBox(e, eb);
    look(e.x, (eb.y0 + eb.y1) / 2);
  }
  for (const o of w.vehicles) {
    const g = gunnerHead(o);
    if (g && !shieldedGunner(o)) look(g.x, g.y - 0.35);
  }
  for (const z of w.hazards) {
    if (!z.active) continue;
    if (z.kind === 'float_mine' && z.state === 'float') look(z.x, z.y + 0.1);
    else if (z.kind === 'boom' && z.state === 'whole') look(z.x + z.w / 2, z.y + KIT.boom.top * 0.5);
  }
}

export function rideInput(w: World, inp: InputFrame, dt: number): boolean {
  if (w.l2) return l2RideInput(w, inp, dt);
  const h = w.hero;
  const v = w.vehicles.find((q) => q.id === h.ride);
  if (!v || !v.active || v.state === 'gone' || v.state === 'wreck') {
    dismount(w, v ?? null, false);
    return false;
  }
  if (inp.jumpPressed) {
    dismount(w, v, false);
    return false;
  }
  v.steer = Math.abs(inp.mx) > 0.05 ? Math.sign(inp.mx) : 0;
  if (inp.rollPressed && v.ramCd <= 0) {
    v.ram = RIDE.ramT;
    v.ramCd = RIDE.ramCd;
    w.events.emit('ram', bowX(v), v.y + 0.5, v.face, 0, 'boat');
  }
  mountAt(v, mp);
  h.x = mp.x;
  h.y = mp.y;
  h.vx = v.vx;
  h.vy = 0;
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

export function traceVehicles(w: World, x0: number, y0: number, x1: number, y1: number, best: number): { t: number; v: Vehicle | null; part: number } {
  let t = best;
  let hit: Vehicle | null = null;
  let part = 0;
  for (const v of w.vehicles) {
    if (v.active && v.kind === 'jeep' && v.state !== 'gone' && v.owner !== 'hero') {
      const g = gunnerHead(v);
      if (g) {
        const tt = segBox(x0, y0, x1, y1, g.x - 0.4, g.y - 1.0, g.x + 0.4, g.y);
        if (tt >= 0 && tt < t) {
          t = tt;
          hit = v;
          part = 1;
        }
      }
      jeepBody(v, hb);
      const tt = segBox(x0, y0, x1, y1, hb.x0, hb.y0, hb.x1, hb.y1);
      if (tt >= 0 && tt < t) {
        t = tt;
        hit = v;
        part = v.state === 'wreck' ? 2 : 0;
      }
      continue;
    }
    if (!v.active || v.owner !== 'enemy' || v.state === 'sink' || v.state === 'gone' || v.state === 'wreck') continue;
    const g = gunnerHead(v);
    if (g) {
      const tt = segBox(x0, y0, x1, y1, g.x - 0.4, g.y - 1.0, g.x + 0.4, g.y);
      if (tt >= 0 && tt < t) {
        t = tt;
        hit = v;
        part = 1;
      }
    }
    const half = B.size[0] / 2;
    const tt = segBox(x0, y0, x1, y1, v.x - half, v.y - B.draft, v.x + half, v.y + B.decks[0][2]);
    if (tt >= 0 && tt < t) {
      t = tt;
      hit = v;
      part = 0;
    }
  }
  return { t, v: hit, part };
}

export function jeepCover(w: World, x0: number, y0: number, x1: number, y1: number): number {
  let best = -1;
  for (const v of w.vehicles) {
    if (!v.active || v.kind !== 'jeep' || v.owner === 'enemy' || v.state === 'gone') continue;
    jeepBody(v, hb);
    const t = segBox(x0, y0, x1, y1, hb.x0, hb.y0, hb.x1, hb.y1);
    if (t >= 0 && (best < 0 || t < best)) best = t;
  }
  return best;
}

export function jeepBody(v: Vehicle, out: { x0: number; y0: number; x1: number; y1: number }): typeof out {
  out.x0 = v.x - J.size[0] / 2 + 0.25;
  out.x1 = v.x + J.size[0] / 2 - 0.25;
  out.y0 = v.y + 0.15;
  out.y1 = v.y + (v.state === 'wreck' ? 1.0 : 1.12);
  return out;
}

export function gunnerGuarded(v: Vehicle): boolean {
  return (v.kind === 'jeep' || (v.kind === 'boat' && !v.moored)) && v.owner === 'enemy' && v.gunner > 0 && v.bursts === 0;
}

export function shieldedGunner(v: Vehicle): boolean {
  return gunnerGuarded(v);
}

export function shootVehicle(w: World, v: Vehicle, part: number, dmg: number, dir: number): void {
  if (part === 2 || shieldedGunner(v)) return;
  if (part === 1 && v.gunner > 0) {
    v.gunHp -= dmg;
    v.flash = 1;
    if (v.gunHp <= 0) gunnerOut(w, v, dir, 'shot');
  } else hurtBoat(w, v, dmg);
}

export function blastVehicles(w: World, x: number, y: number, r: number, dmg: number): void {
  for (const v of w.vehicles) {
    if (!v.active || v.state === 'sink' || v.state === 'gone' || v.state === 'wreck') continue;
    if ((v.kind !== 'jeep' && v.owner !== 'enemy') || shieldedGunner(v)) continue;
    const dir = v.x >= x ? 1 : -1;
    const g = gunnerHead(v);
    if (g && distBox(x, y, g.x - 0.4, g.y - 1.0, g.x + 0.4, g.y) <= r) shootVehicle(w, v, 1, dmg, dir);
    if (v.kind !== 'jeep' && v.owner !== 'enemy') continue;
    if (v.kind === 'jeep') jeepBody(v, hb);
    else {
      const half = B.size[0] / 2;
      hb.x0 = v.x - half;
      hb.x1 = v.x + half;
      hb.y0 = v.y - B.draft;
      hb.y1 = v.y + B.decks[0][2];
    }
    if (distBox(x, y, hb.x0, hb.y0, hb.x1, hb.y1) <= r) hurtBoat(w, v, dmg);
  }
}

export function hopVehicle(w: World, x: number, feet: number, prev: number, band: number, grace: number, best: number): { v: Vehicle; top: number; x: number } | null {
  let found: { v: Vehicle; top: number; x: number } | null = null;
  let top = best;
  for (const v of w.vehicles) {
    const g = gunnerHead(v);
    if (!g || Math.abs(x - g.x) > g.hw + grace) continue;
    if (prev >= g.y - band && feet <= g.y + band && g.y > top) {
      top = g.y;
      found = { v, top: g.y, x: g.x };
    }
  }
  return found;
}

export function rescueBoat(w: World, x: number): { x: number; y: number; surf: number } | null {
  for (const v of w.vehicles) {
    if (!v.active || v.owner !== 'hero' || v.state === 'sink' || v.state === 'gone' || v.state === 'wreck') continue;
    if (Math.abs(v.x - x) > 12) continue;
    const d = v.decks[0];
    return { x: (d.x0 + d.x1) / 2 - v.face * 0.6, y: d.y, surf: v.surfs[0] };
  }
  return null;
}
