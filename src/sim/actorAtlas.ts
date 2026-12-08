import bossJson from '../data/atlas/boss.json';
import cast2Json from '../data/atlas/cast2.json';
import enemiesJson from '../data/atlas/enemies.json';

type Pt = [number, number];

interface AnimJson {
  dur?: number;
  frames?: unknown[];
  loop?: boolean;
  fire?: number;
  headTop?: unknown;
  muzzle?: unknown;
  muzzleF?: unknown;
  hand?: unknown;
  vent?: unknown;
  ventF?: unknown;
  ppm?: number;
  origin?: string;
}

function animsOf(j: unknown): Record<string, AnimJson> {
  return ((j as { anims?: Record<string, AnimJson> }).anims ?? {}) as Record<string, AnimJson>;
}

const anims: Record<string, AnimJson> = { ...animsOf(enemiesJson), ...animsOf(bossJson), ...animsOf(cast2Json) };

function isPt(v: unknown): v is Pt {
  return Array.isArray(v) && v.length >= 2 && typeof v[0] === 'number' && typeof v[1] === 'number' && Number.isFinite(v[0]) && Number.isFinite(v[1]);
}

function nFrames(a: AnimJson): number {
  return Array.isArray(a.frames) && a.frames.length > 0 ? a.frames.length : 8;
}

export function frameAt(key: string, t: number, windup: number): number {
  const a = anims[key];
  if (!a) return 0;
  const n = nFrames(a);
  const dur = typeof a.dur === 'number' && a.dur > 0 ? a.dur : 0.1;
  const fire = typeof a.fire === 'number' ? a.fire : 0;
  if (windup > 0 && fire > 0) {
    if (t < windup) return Math.min(fire - 1, Math.floor((t / windup) * fire));
    return Math.min(n - 1, fire + Math.floor((t - windup) / dur));
  }
  const f = Math.floor(t / dur);
  return a.loop ? f % n : Math.min(f, n - 1);
}

export function lastFrame(key: string): number {
  const a = anims[key];
  return a ? nFrames(a) - 1 : 0;
}

function perFrame(v: unknown, frame: number): Pt | null | undefined {
  if (!Array.isArray(v) || v.length === 0 || isPt(v)) return undefined;
  const p = v[Math.max(0, Math.min(v.length - 1, frame))];
  if (p === null) return null;
  return isPt(p) ? p : undefined;
}

export function bossHeadTop(anim: string, frame: number): Pt | null | undefined {
  return perFrame(anims[`boss.${anim}`]?.headTop, frame);
}

export function muzzleAt(key: string, frame: number): Pt | undefined {
  const a = anims[key];
  if (!a) return undefined;
  const p = perFrame(a.muzzleF, frame);
  if (p) return p;
  return isPt(a.muzzle) ? a.muzzle : undefined;
}

export function fireFrame(key: string): number | undefined {
  const a = anims[key];
  return a && typeof a.fire === 'number' ? a.fire : undefined;
}

export function handAt(key: string, frame: number): Pt | undefined {
  const a = anims[key];
  if (!a) return undefined;
  if (isPt(a.hand)) return a.hand;
  return perFrame(a.hand, frame) ?? undefined;
}

export function ventAt(key: string, frame: number): Pt | undefined {
  const a = anims[key];
  if (!a) return undefined;
  const p = perFrame(a.ventF, frame);
  if (p) return p;
  return isPt(a.vent) ? a.vent : undefined;
}

export function drawnExtents(key: string): { left: number; right: number; bottom: number; top: number } | undefined {
  const a = anims[key];
  if (!a || !Array.isArray(a.frames) || a.frames.length === 0) return undefined;
  const ppm = typeof a.ppm === 'number' && a.ppm > 0 ? a.ppm : 160;
  const L: number[] = [];
  const R: number[] = [];
  const B: number[] = [];
  const T: number[] = [];
  for (const f of a.frames) {
    if (!Array.isArray(f) || f.length < 6) continue;
    const [, , fw, fh, ax, ay] = f as number[];
    L.push(-ax / ppm);
    R.push((fw - ax) / ppm);
    T.push(ay / ppm);
    B.push((ay - fh) / ppm);
  }
  if (!L.length) return undefined;
  const med = (v: number[]): number => {
    const s = [...v].sort((p, q) => p - q);
    return s[Math.floor(s.length / 2)];
  };
  return { left: med(L), right: med(R), bottom: med(B), top: med(T) };
}
