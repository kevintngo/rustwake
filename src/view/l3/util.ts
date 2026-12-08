import { Container, Sprite, Texture } from 'pixi.js';
import type { Anim } from '../atlas';

export type Pt = [number, number];

export const DEG = Math.PI / 180;

export function sprite(a: Anim | undefined | null, f = 0, parent?: Container): Sprite {
  const s = new Sprite(Texture.EMPTY);
  if (a) setFrame(s, a, f);
  if (parent) parent.addChild(s);
  return s;
}

export function setFrame(s: Sprite, a: Anim, f: number, sx = 1, sy = 1): void {
  const i = Math.max(0, Math.min(a.n - 1, f | 0));
  s.texture = a.frames[i];
  s.anchor.set(a.ax[i], a.ay[i]);
  s.scale.set(a.scale * sx, a.scale * sy);
}

export function loopIndex(a: Anim, t: number): number {
  return ((Math.floor(Math.max(0, t) / Math.max(0.001, a.dur)) % a.n) + a.n) % a.n;
}

export function onceIndex(a: Anim, t: number): number {
  return Math.max(0, Math.min(a.n - 1, Math.floor(Math.max(0, t) / Math.max(0.001, a.dur))));
}

export function pt(v: unknown, d: Pt): Pt {
  return Array.isArray(v) && typeof v[0] === 'number' && typeof v[1] === 'number' ? [v[0], v[1]] : d;
}

export function num(v: unknown, d: number): number {
  return typeof v === 'number' && Number.isFinite(v) ? v : d;
}

export function framePt(a: Anim | undefined | null, key: string, f: number, d: Pt): Pt {
  if (!a) return d;
  const list = a.meta[key + 'F'];
  if (Array.isArray(list)) {
    const p = list[Math.max(0, Math.min(list.length - 1, f))];
    if (Array.isArray(p) && typeof p[0] === 'number') return [p[0], p[1]];
  }
  return pt(a.meta[key], d);
}

export function smooth(k: number): number {
  const t = Math.max(0, Math.min(1, k));
  return t * t * (3 - 2 * t);
}

export function clamp(v: number, a: number, b: number): number {
  return v < a ? a : v > b ? b : v;
}
