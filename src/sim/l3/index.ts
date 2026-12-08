import { DT } from '../../data/defs';
import { L3 as D } from '../../data/level3';
import type { Surf } from '../geom';
import type { InputFrame } from '../types';
import type { World } from '../world';
import type { Anvil, Barge, Beam, Flak, Jet, L3State, Load, Plane, Rod, Strike, Wave } from './types';
import { ANVIL, PLANE } from './defs';
import { anvilCamera, initAnvil, resetAnvil, updateAnvil } from './anvil';
import { lateCast, updateCastL3 } from './cast';
import { deckMotion, updateDeck } from './deck';
import { flightHero, flightLate, flightMotion, flightRespawn, updateFlight } from './flight';
import { updateRods, updateStorm } from './storm';

export { anvilCamera };

type L3 = Required<L3State>;
export type PlaneX = Required<Plane>;
export type StrikeX = Required<Strike>;
export type AnvilX = Required<Anvil>;
export type RodX = Required<Rod>;
export type BargeX = Required<Barge>;
export type FlakX = Required<Flak>;
export type WaveX = Required<Wave>;

interface Rt {
  loadSurf: Surf[];
  body: Surf;
  ramp: Surf[];
  rodHit: number;
  stormOn: boolean;
  wreck: Surf;
  tapT: number;
  gunsN: number;
  laneN: number;
  laneT: number;
  colT: number;
  burstQ: { t: number; x: number; y: number; owner: number }[];
  enemyCd: Map<number, number>;
  called: boolean;
}

const RT = new WeakMap<World, Rt>();

export function L(w: World): L3 {
  return w.l3 as L3;
}

export function rt(w: World): Rt {
  return RT.get(w) as Rt;
}

export function newPlane(): PlaneX {
  return {
    state: 'moored',
    t: 0,
    x: D.moorX,
    y: -0.9 - PLANE.waterline,
    px: D.moorX,
    py: -0.9 - PLANE.waterline,
    vx: 0,
    vy: 0,
    nose: 0,
    roll: 0,
    rollCd: 0,
    bombCd: 0,
    prop: 0,
    armour: PLANE.armour,
    armourMax: PLANE.armour,
    flash: 0,
    firing: false,
    pilot: 'none',
    pilotT: 0,
    inv: 0,
    gun: 0,
    fireCd: 0,
    auto: true,
  };
}

function newStrike(): StrikeX {
  return { id: 0, active: false, x: 0, y: 0, warn: 0, live: 0, rod: false, target: 'ground', gy: 0, col: false, hit: false, ref: -1 };
}

function newLoad(i: number): Required<Load> {
  const d = D.loads[i];
  return {
    id: i + 1,
    active: true,
    kind: d.kind,
    pivotX: d.pivotX,
    pivotY: d.pivotY,
    len: d.len,
    ang: 0,
    x: d.pivotX,
    y: d.pivotY - d.len,
    px: d.pivotX,
    py: d.pivotY - d.len,
    w: 2.2,
    h: 1.62,
    t: d.phase,
    amp: d.amp,
    period: d.period,
    lo: d.lo ?? 0,
    hi: d.hi ?? 0,
  };
}

export function initL3(w: World): L3State {
  const P = w.phys;
  const s: L3 = {
    phase: 'docks',
    plane: newPlane(),
    strikes: Array.from({ length: 8 }, newStrike),
    plates: [],
    waves: Array.from({ length: 2 }, (): WaveX => ({ active: false, side: 1, x: 0, warn: 0, t: 0, hit: false })),
    flak: Array.from({ length: 16 }, (): FlakX => ({ id: 0, active: false, x: 0, y: 0, warn: 0, t: 0, r: 0, src: 'barge' })),
    barges: D.barges.map((b, i): BargeX => ({ id: i + 1, active: true, x: b.x, px: b.x, hp: 0, gunAng: 0, cd: 0, flash: 0, state: 'float', t: 0, kind: b.kind, aim: 0, maxHp: 0 })),
    rods: D.rods.map((r): RodX => ({ active: true, x: r.x, y: r.y, px: r.x, py: r.y, vx: 0, vy: 0, rot: r.standing ? 0 : Math.PI / 2, standing: r.standing, state: r.standing ? 'stand' : 'lying', home: r.x, homeY: r.y, armed: false })),
    anvil: initAnvil(),
    tilt: 0,
    dawn: 0,
    flash: 0,
    loads: D.loads.map((_, i) => newLoad(i)),
    jets: Array.from({ length: 8 }, (): Required<Jet> => ({ id: 0, active: false, x: 0, y: 0, px: 0, py: 0, vx: 0, vy: 0, hp: 0, face: -1, state: 'in', t: 0, rx: 0, ry: 0, shots: 0, flash: 0, rot: 0 })),
    beams: Array.from({ length: 4 }, (): Required<Beam> => ({ id: 0, active: false, x: 0, y: 0, ang: 0, len: 0, hold: 0, t: 0, owner: -1 })),
    cables: D.cables.map((c) => ({ ...c })),
    storm: 0,
    stormNext: 0,
    waveNext: 0,
    waveSide: 1,
    tiltT: 0,
    boarded: false,
    scrollV: 0,
    dawnT: 0,
    nextId: 1,
    fired: D.flight.map(() => false),
  };
  const loadSurf: Surf[] = [];
  for (const l of s.loads) {
    const sf = P.addSurf('oneway', l.x - l.w / 2, l.x + l.w / 2, l.y + l.h / 2, l.y + l.h / 2, false, false);
    sf.on = l.kind === 'swing';
    loadSurf.push(sf);
  }
  const body = P.addSurf('solid', ANVIL.bodyX0, ANVIL.bodyX1, ANVIL.y, ANVIL.y + ANVIL.bodyTop, true, false);
  const ramp: Surf[] = [];
  for (let i = 0; i < 9; i++) {
    const sf = P.addSurf('oneway', 0, 0.4, 0, 0, true, false);
    sf.on = false;
    ramp.push(sf);
  }
  const wreck = P.addSurf('oneway', 0, 0, 0, 0, true, false);
  wreck.on = false;
  RT.set(w, { loadSurf, body, ramp, rodHit: 0, stormOn: false, wreck, tapT: -1, gunsN: 0, laneN: 0, laneT: 0, colT: 0.6, burstQ: [], enemyCd: new Map() , called: false });
  resetBarges(s, -1);
  return s;
}

function resetBarges(s: L3, cp: number): void {
  for (const b of s.barges as BargeX[]) {
    if (cp >= 0 && b.x < cp + 4) continue;
    b.active = true;
    b.state = 'float';
    b.t = 0;
    b.maxHp = b.kind === 'flak' ? 6 : 4;
    b.hp = b.maxHp;
    b.cd = 1;
    b.aim = 0;
    b.flash = 0;
  }
}

export function nid(w: World): number {
  const s = L(w);
  return s.nextId++;
}

export function l3Motion(w: World, dt: number): void {
  deckMotion(w, dt);
  flightMotion(w, dt);
}

export function updateL3(w: World, dt: number): void {
  const s = L(w);
  s.flash = Math.max(0, s.flash - dt * 3);
  updateRods(w, dt);
  updateStorm(w, dt);
  updateCastL3(w);
  updateDeck(w, dt);
  updateFlight(w, dt);
  updateAnvil(w, dt);
}

export function lateL3(w: World, dt: number): void {
  lateCast(w, dt);
  flightLate(w, dt);
}

export function l3Hero(w: World, inp: InputFrame, dt: number): boolean {
  return flightHero(w, inp, dt);
}

export function l3Respawn(w: World): void {
  const s = L(w);
  const cp = w.checkpoint;
  for (const k of s.strikes) k.active = false;
  s.plates.length = 0;
  for (const q of s.waves) q.active = false;
  for (const f of s.flak) f.active = false;
  for (const j of s.jets) j.active = false;
  for (const b of s.beams) b.active = false;
  s.waveNext = 3;
  s.stormNext = 0.6;
  for (const r of s.rods as RodX[]) {
    if (cp < D.flightX0 && r.home > D.flightX0) continue;
    if (r.home > cp || (cp > D.bossX0 - 30 && r.home > D.bossX0 - 30)) {
      r.active = r.home < D.bossX0 || s.anvil.half === 2;
      r.x = r.px = r.home;
      r.y = r.py = r.homeY;
      r.vx = r.vy = 0;
      r.state = D.rods.find((q) => q.x === r.home)?.standing ? 'stand' : 'lying';
      r.standing = r.state === 'stand';
      r.rot = r.standing ? 0 : Math.PI / 2;
      r.armed = false;
    }
  }
  D.flight.forEach((f, i) => {
    if (f.at > cp + 0.5) s.fired[i] = false;
  });
  resetBarges(s, cp);
  resetAnvil(w);
  flightRespawn(w, cp);
}

export function seaY(x: number): number {
  for (const z of D.seaY) if (x >= z.x0 && x < z.x1) return z.y;
  return -0.9;
}

export function matAt(x: number, y: number): 'steel' | 'wood' | '' {
  for (const r of D.runs) if (x >= r.x0 && x <= r.x1 && Math.abs(y - r.y) < 0.12) return r.mat;
  return '';
}

export function heroOnSteel(w: World): boolean {
  const h = w.hero;
  return h.grounded && !h.down && matAt(h.x, h.y) === 'steel';
}

export function liveAt(w: World, x: number, y: number): boolean {
  for (const p of L(w).plates) if (p.t > 0 && x >= p.x0 && x <= p.x1 && Math.abs(y - p.y) < 0.12) return true;
  return false;
}

export function heroParked(w: World, x: number): void {
  const h = w.hero;
  h.px = h.x;
  h.py = h.y;
  h.x = x;
  h.y = 0;
  h.vx = 0;
  h.vy = 0;
  h.grounded = true;
  h.on = -1;
  h.crouch = false;
  h.rolling = false;
  h.diving = false;
  h.inv = Math.max(h.inv, 0.25);
  h.safeX = x;
  h.safeY = 0;
  if (h.fireCd > 0) h.fireCd -= DT;
}
