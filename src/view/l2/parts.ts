import { Container, Sprite, Texture } from 'pixi.js';
import type { Anim } from '../atlas';
import type { Tex } from '../textures';

export type Pt = [number, number];

export function pts(v: unknown): number[][] {
  return Array.isArray(v) ? (v.filter((p) => Array.isArray(p) && p.every((n: unknown) => typeof n === 'number')) as number[][]) : [];
}

export function pt(v: unknown, d: Pt): Pt {
  return Array.isArray(v) && typeof v[0] === 'number' && typeof v[1] === 'number' ? [v[0], v[1]] : d;
}

export function num(v: unknown, d: number): number {
  return typeof v === 'number' && Number.isFinite(v) ? v : d;
}

export function point(a: Anim | undefined, name: string, d: Pt): Pt {
  const p = (a?.meta.points ?? {}) as Record<string, unknown>;
  return pt(p[name], d);
}

export function framePt(a: Anim, key: string, f: number, d: Pt): Pt {
  const v = a.meta[key];
  if (Array.isArray(v) && Array.isArray(v[0])) return pt(v[Math.max(0, Math.min(v.length - 1, f))], d);
  return pt(v, d);
}

export function setFrame(s: Sprite, a: Anim, f: number, sx = 1, sy = 1): void {
  const i = Math.max(0, Math.min(a.n - 1, f | 0));
  if (s.texture !== a.frames[i]) s.texture = a.frames[i];
  s.anchor.set(a.ax[i], a.ay[i]);
  s.scale.set(a.scale * sx, a.scale * sy);
}

export function loopFrame(a: Anim, t: number): number {
  const f = Math.floor(Math.max(0, t) / a.dur);
  return a.loop ? f % a.n : Math.min(a.n - 1, f);
}

export function onceFrame(a: Anim, t: number): number {
  return Math.min(a.n - 1, Math.floor(Math.max(0, t) / a.dur));
}

export function mk(parent: Container, a?: Anim, f = 0): Sprite {
  const s = new Sprite(Texture.EMPTY);
  if (a) setFrame(s, a, f);
  parent.addChild(s);
  return s;
}

export class Shadows {
  readonly low = new Container();
  readonly high = new Container();
  private readonly list: Sprite[] = [];
  private n = 0;

  constructor(private readonly tex: Tex) {}

  begin(): void {
    this.n = 0;
  }

  add(x: number, y: number, w: number, k = 1, h = 0, under = false): void {
    if (!(k > 0.03) || !(w > 0.05) || !Number.isFinite(x) || !Number.isFinite(y)) return;
    let s = this.list[this.n];
    if (!s) {
      s = new Sprite(this.tex.shadow);
      s.anchor.set(0.5);
      this.list.push(s);
    }
    this.n++;
    const want = under ? this.low : this.high;
    if (s.parent !== want) want.addChild(s);
    s.visible = true;
    s.x = x;
    s.y = -y - 0.02;
    s.width = w * (0.45 + 0.55 * k);
    s.height = (h > 0 ? h : Math.max(0.14, w * 0.11)) * (0.45 + 0.55 * k);
    s.alpha = 0.85 * k;
  }

  end(): void {
    for (let i = this.n; i < this.list.length; i++) this.list[i].visible = false;
  }
}

export function rand(seed: number): number {
  const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
}
