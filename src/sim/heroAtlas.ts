import heroJson from '../data/atlas/hero.json';
import { HERO } from '../data/defs';
import type { AmmoKind } from '../data/defs';
import type { HeroLegs } from './types';

type Pt = [number, number];

interface AnimJson {
  dur?: number;
  frames?: unknown[];
  loop?: boolean;
  fire?: number;
  hip?: unknown;
  muzzle?: unknown;
  shoulder?: unknown;
  angle?: number;
  hand?: unknown;
}

const anims: Record<string, AnimJson> = ((heroJson as unknown as { anims?: Record<string, AnimJson> }).anims ?? {}) as Record<string, AnimJson>;

function isPt(v: unknown): v is Pt {
  return Array.isArray(v) && v.length >= 2 && typeof v[0] === 'number' && typeof v[1] === 'number' && Number.isFinite(v[0]) && Number.isFinite(v[1]);
}

function pointAt(v: unknown, frame: number): Pt | null {
  if (isPt(v)) return v;
  if (Array.isArray(v) && v.length > 0) {
    const p = v[Math.max(0, Math.min(v.length - 1, frame))];
    if (isPt(p)) return p;
  }
  return null;
}

function nFrames(a: AnimJson | undefined): number {
  return a && Array.isArray(a.frames) && a.frames.length > 0 ? a.frames.length : 8;
}

function dur(a: AnimJson | undefined, fallback: number): number {
  return a && typeof a.dur === 'number' && a.dur > 0 ? a.dur : fallback;
}

interface LegsInfo {
  n: number;
  dur: number;
}

const legsInfo: Record<HeroLegs, LegsInfo> = {
  idle: { n: nFrames(anims['hero.legs.idle']), dur: dur(anims['hero.legs.idle'], 0.11) },
  run: { n: nFrames(anims['hero.legs.run']), dur: dur(anims['hero.legs.run'], 0.065) },
  air: { n: nFrames(anims['hero.legs.air']), dur: dur(anims['hero.legs.air'], 0.08) },
  crouch: { n: nFrames(anims['hero.legs.crouch']), dur: dur(anims['hero.legs.crouch'], 0.11) },
};

export function legsFrame(legs: HeroLegs, legsT: number, airPhase: number): number {
  const L = legsInfo[legs];
  if (legs === 'air') return Math.max(0, Math.min(L.n - 1, Math.floor(airPhase * L.n)));
  return Math.floor(legsT / L.dur) % L.n;
}

function hipAt(legs: HeroLegs, frame: number): Pt | null {
  return pointAt(anims[`hero.legs.${legs}`]?.hip, frame);
}

const ZERO: Pt = [0, 0];

export function torsoCycle(weapon: AmmoKind, up: boolean): number {
  const a = anims[`hero.torso.${weapon}.${up ? 'up' : 'fwd'}`];
  if (!a) return HERO.fireCycle;
  return dur(a, 0.04) * Math.max(1, nFrames(a) - 1);
}

const out = { x: 0, y: 0, ok: false };

export function muzzlePoint(weapon: AmmoKind, up: boolean, crouch: boolean, legs: HeroLegs, legsF: number, aimDeg: number): typeof out {
  const set = anims[`hero.torso.${weapon}.${up ? 'up' : 'fwd'}`] ?? anims[`hero.torso.carbine.${up ? 'up' : 'fwd'}`];
  const hip = hipAt(legs, legsF);
  const fireF = set && typeof set.fire === 'number' ? set.fire : 1;
  const m = set ? pointAt(set.muzzle, fireF) : null;
  if (!set || !hip || !m) {
    const c = up ? HERO.muzzleUp : crouch ? HERO.muzzleLow : HERO.muzzleFwd;
    out.x = c[0];
    out.y = c[1];
    out.ok = false;
    return out;
  }
  const sh = isPt(set.shoulder) ? set.shoulder : ZERO;
  const base = typeof set.angle === 'number' ? set.angle : up ? 55 : 0;
  const d = (Math.max(-25, Math.min(25, aimDeg - base)) * Math.PI) / 180;
  const rx = m[0] - sh[0];
  const ry = m[1] - sh[1];
  const c = Math.cos(d);
  const s = Math.sin(d);
  out.x = hip[0] + sh[0] + rx * c - ry * s;
  out.y = hip[1] + sh[1] + rx * s + ry * c;
  out.ok = true;
  return out;
}

const CROUCH_SETS: AmmoKind[] = ['carbine', 'mg', 'shotgun', 'launcher', 'arc'];

const CROUCH_HEAD_TOP = (() => {
  let top = 0;
  for (const k of CROUCH_SETS) {
    const v = (anims[`hero.crouch.${k}`] as { headTop?: unknown } | undefined)?.headTop;
    if (typeof v === 'number' && Number.isFinite(v)) top = Math.max(top, v);
  }
  return top > 0 ? top : 0.976;
})();
export const CROUCH_H = CROUCH_HEAD_TOP - 0.06;
export const DUCK_Y = CROUCH_HEAD_TOP + 0.12;

export function crouchMuzzle(weapon: AmmoKind, frame?: number): typeof out {
  const set = anims[`hero.crouch.${weapon}`] ?? anims['hero.crouch.carbine'];
  const f = typeof frame === 'number' ? frame : set && typeof set.fire === 'number' ? set.fire : 1;
  const m = set ? pointAt(set.muzzle, f) : null;
  out.x = m ? m[0] : HERO.muzzleLow[0];
  out.y = m ? m[1] : HERO.muzzleLow[1];
  out.ok = !!m;
  return out;
}

const throwSet = anims['hero.torso.throw'];

export const THROW_RELEASE = throwSet && typeof throwSet.fire === 'number' ? throwSet.fire * dur(throwSet, 0.06) : HERO.throwRelease;
export const THROW_TIME = throwSet ? Math.max(THROW_RELEASE + 0.1, nFrames(throwSet) * dur(throwSet, 0.06)) : HERO.throwTime;

export function handPoint(legs: HeroLegs, legsF: number): typeof out {
  const hip = hipAt(legs, legsF);
  const hand = throwSet ? pointAt(throwSet.hand, typeof throwSet.fire === 'number' ? throwSet.fire : 3) : null;
  if (!hip || !hand) {
    out.x = HERO.throwHand[0];
    out.y = HERO.throwHand[1];
    out.ok = false;
    return out;
  }
  out.x = hip[0] + hand[0];
  out.y = hip[1] + hand[1];
  out.ok = true;
  return out;
}
