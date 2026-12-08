import { Container, Rectangle, Sprite, Texture } from 'pixi.js';
import type { BgMeta } from './dressing';

export interface SwellDef {
  name: string;
  frames: number;
  width: number;
  units: number;
  y: number;
  drift: number;
  bob: number;
  period: number;
  phase: number;
  fps: number;
  depth: 'back' | 'front';
  order: number;
}

export interface SwellView {
  time: number;
  camL: number;
  camR: number;
  camC: number;
  cx: number;
  ppu: number;
  sx: number;
  lineY: number;
  shift: number;
  hold: boolean;
}

interface RawSwell {
  group?: string;
  frames?: number;
  width?: number;
  y?: number;
  drift?: number;
  bob?: number;
  period?: number;
  phase?: number;
  fps?: number;
  depth?: string;
  order?: number;
}

const num = (v: unknown, d: number): number => (typeof v === 'number' && Number.isFinite(v) ? v : d);

export function swellDefs(bg: Record<string, BgMeta>, group: string): SwellDef[] {
  const out: SwellDef[] = [];
  for (const [name, d] of Object.entries(bg)) {
    if (d.kind !== 'swell') continue;
    const s = (d as BgMeta & { swell?: RawSwell }).swell ?? {};
    if ((s.group ?? '') !== group) continue;
    const frames = Math.max(1, Math.round(num(s.frames, 1)));
    const units = num(d.units, 1);
    out.push({
      name,
      frames,
      units,
      width: Math.max(0.5, num(s.width, (units * d.w * frames) / Math.max(1, d.h))),
      y: num(s.y, 0),
      drift: num(s.drift, 0),
      bob: num(s.bob, 0),
      period: Math.max(0.5, num(s.period, 6)),
      phase: num(s.phase, 0),
      fps: Math.max(0, num(s.fps, 8)),
      depth: s.depth === 'back' ? 'back' : 'front',
      order: num(s.order, 0),
    });
  }
  return out.sort((a, b) => (a.depth === b.depth ? a.order - b.order : a.depth === 'back' ? -1 : 1));
}

function swellFrame(def: SwellDef, time: number, hold: boolean): number {
  const n = def.frames;
  if (hold || n < 2 || def.fps <= 0) return 0;
  const cycle = 2 * n - 2;
  const k = (((Math.floor(time * def.fps + def.phase * cycle) % cycle) + cycle) % cycle) | 0;
  return k < n ? k : cycle - k;
}

function swellBob(def: SwellDef, time: number, hold: boolean): number {
  if (hold || def.bob === 0) return 0;
  return def.bob * Math.sin((time / def.period + def.phase) * Math.PI * 2);
}

const MAX_TILES = 8;

export class Swell {
  texture: Texture | null = null;
  private readonly sprites: Sprite[] = [];
  private readonly own: Texture[] = [];

  constructor(
    readonly def: SwellDef,
    private readonly parent: Container,
  ) {}

  draw(runs: readonly { x0: number; x1: number }[], v: SwellView): void {
    const t = this.texture;
    const d = this.def;
    let n = 0;
    if (t && runs.length && v.ppu > 0) {
      const W = d.width;
      const cell = Math.floor(t.frame.height / d.frames);
      const fy = t.frame.y + swellFrame(d, v.time, v.hold) * cell;
      const off = v.shift - d.drift * v.time * (v.hold ? 0.5 : 1);
      const top = v.lineY - (d.y + swellBob(d, v.time, v.hold)) * v.ppu;
      const hPx = d.units * v.ppu;
      for (const r of runs) {
        const a = Math.max(r.x0, v.camL);
        const b = Math.min(r.x1, v.camR);
        if (b <= a) continue;
        for (let k = Math.floor((a + off) / W); k * W - off < b && n < MAX_TILES; k++) {
          const t0 = k * W - off;
          const x0 = Math.max(t0, a);
          const x1 = Math.min(t0 + W, b);
          if (x1 <= x0) continue;
          const s = this.sprite(n, t, (x0 - t0) / W, (x1 - t0) / W, fy, cell);
          s.x = v.cx + (x0 - v.camC) * v.ppu + v.sx - 0.3;
          s.y = top;
          s.width = (x1 - x0) * v.ppu + 0.6;
          s.height = hPx;
          n++;
        }
      }
    }
    for (let i = n; i < this.sprites.length; i++) this.sprites[i].visible = false;
  }

  hide(): void {
    for (const s of this.sprites) s.visible = false;
  }

  destroy(): void {
    for (const t of this.own) t.destroy(false);
    this.own.length = 0;
    for (const s of this.sprites) s.destroy();
    this.sprites.length = 0;
  }

  private sprite(i: number, t: Texture, u0: number, u1: number, fy: number, fh: number): Sprite {
    let own = this.own[i];
    if (!own || own.source !== t.source) {
      own?.destroy(false);
      own = new Texture({ source: t.source, frame: new Rectangle(t.frame.x, fy, t.frame.width, fh), dynamic: true });
      this.own[i] = own;
    }
    let s = this.sprites[i];
    if (!s) {
      s = new Sprite(own);
      this.parent.addChild(s);
      this.sprites.push(s);
    } else if (s.texture !== own) s.texture = own;
    s.visible = true;
    const W = t.frame.width;
    const px0 = Math.max(0, Math.min(W - 1, Math.round(u0 * W)));
    const px1 = Math.min(W, Math.max(px0 + 1, Math.round(u1 * W)));
    const f = own.frame;
    if (f.x !== t.frame.x + px0 || f.width !== px1 - px0 || f.y !== fy || f.height !== fh) {
      f.x = t.frame.x + px0;
      f.width = px1 - px0;
      f.y = fy;
      f.height = fh;
      own.update();
    }
    return s;
  }
}
