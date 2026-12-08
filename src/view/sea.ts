import { Container, Sprite, Texture } from 'pixi.js';
import type { LevelDef } from '../sim/types';
import { reduceMotion } from './comfort';
import { BG, layoutExtra, layoutRows, type BgMeta } from './dressing';
import type { Parallax } from './parallax';
import { Swell, swellDefs, type SwellView } from './swell';

interface Run {
  x0: number;
  x1: number;
}

const FAR = 1e5;

export class SeaView {
  readonly over = new Container();
  readonly on: boolean;
  line = 0;
  backLine = 0;
  private readonly lines: number[];
  private readonly backLines: number[];
  private readonly runsFront: Run[] = [];
  private readonly runsBack: Run[] = [];
  private readonly runsSlot: Run[] = [];
  private readonly backs: Swell[] = [];
  private readonly slots: Swell[] = [];
  private readonly fronts: Swell[] = [];
  private readonly fill: Sprite;
  private readonly view: SwellView = { time: 0, camL: 0, camR: 0, camC: 0, cx: 0, ppu: 1, sx: 0, lineY: 0, shift: 0, hold: false };
  private deep = -1;
  private deepOf: Texture | null = null;
  private clock = 0;

  constructor(
    level: LevelDef,
    private readonly parallax: Parallax,
    white: Texture,
  ) {
    let name = '';
    for (const [n, d] of Object.entries(BG)) if (d.kind === 'water' && d.lines) name = n;
    const fd: BgMeta | null = name ? BG[name] : null;
    const defs = name ? swellDefs(BG, name) : [];
    this.on = !!fd && defs.length > 0;
    const zones = level.zones;
    const rowLine = new Map<string, number>();
    const rowBack = new Map<string, number>();
    for (const p of layoutRows(name)) {
      const r = p as typeof p & { back_line?: number };
      for (const z of p.zones ?? []) {
        if (typeof p.waterline === 'number') rowLine.set(z, p.waterline);
        if (typeof r.back_line === 'number') rowBack.set(z, r.back_line);
      }
    }
    this.lines = zones.map((z) => rowLine.get(z.id) ?? fd?.lines?.[z.id] ?? fd?.waterline ?? 0);
    this.backLines = zones.map((z, i) => rowBack.get(z.id) ?? fd?.back_lines?.[z.id] ?? this.lines[i]);
    const slotList = layoutExtra('sea_slots');
    const slotted = new Set<string>();
    for (const s of Array.isArray(slotList) ? (slotList as { zone?: string }[]) : []) if (typeof s?.zone === 'string') slotted.add(s.zone);
    const has = (id: string): boolean => !!fd && (!fd.zones || fd.zones.includes(id));
    const add = (runs: Run[], x0: number, x1: number): void => {
      const last = runs[runs.length - 1];
      if (last && Math.abs(last.x1 - x0) < 1e-6) last.x1 = x1;
      else runs.push({ x0, x1 });
    };
    const span = (i: number): Run => ({ x0: i === 0 ? -FAR : zones[i].x0, x1: i === zones.length - 1 ? FAR : zones[i].x1 });
    zones.forEach((z, i) => {
      if (!has(z.id)) return;
      const r = span(i);
      add(this.runsFront, r.x0, r.x1);
      if (!slotted.has(z.id)) add(this.runsBack, r.x0, r.x1);
    });
    for (const s of Array.isArray(slotList) ? (slotList as { zone?: string; x0?: number; x1?: number }[]) : []) {
      const i = zones.findIndex((z) => z.id === s?.zone);
      if (i < 0 || typeof s.x0 !== 'number' || typeof s.x1 !== 'number') continue;
      const r = span(i);
      const x0 = Math.max(s.x0, r.x0);
      const x1 = Math.min(s.x1, r.x1);
      if (x1 > x0) this.runsSlot.push({ x0, x1 });
    }
    this.fill = new Sprite(white);
    this.fill.visible = false;
    this.over.addChild(this.fill);
    const slot = (parent: Container): Container => {
      const c = new Container();
      parent.addChild(c);
      return c;
    };
    for (const d of defs) {
      if (d.depth === 'back') {
        this.backs.push(new Swell(d, slot(parallax.seaBack)));
        if (this.runsSlot.length) this.slots.push(new Swell(d, slot(parallax.seaFront)));
      } else this.fronts.push(new Swell(d, slot(this.over)));
    }
    parallax.seaFills = this.on;
  }

  slotAt(x: number): 'under' | 'over' {
    for (const r of this.runsFront) if (x >= r.x0 && x < r.x1) return 'over';
    return 'under';
  }

  update(camC: number, viewW: number, viewH: number, ppu: number, gy: number, sx: number, sy: number, weights: ArrayLike<number>, S = 0, time?: number): void {
    if (!this.on) return;
    let tw = 0;
    let l = 0;
    let bl = 0;
    for (let i = 0; i < this.lines.length; i++) {
      const w = weights[i] ?? 0;
      tw += w;
      l += this.lines[i] * w;
      bl += this.backLines[i] * w;
    }
    if (tw > 0) {
      this.line = l / tw;
      this.backLine = bl / tw;
    }
    if (typeof time === 'number' && Number.isFinite(time)) this.clock = time;
    else this.clock += 1 / 60;
    const v = this.view;
    v.time = this.clock;
    v.camL = camC - viewW / 2 / ppu - 1;
    v.camR = camC + viewW / 2 / ppu + 1;
    v.camC = camC;
    v.cx = viewW / 2;
    v.ppu = ppu;
    v.sx = sx;
    v.shift = S;
    v.hold = reduceMotion.get();
    const base = gy + sy;
    v.lineY = base - this.backLine * ppu;
    for (const b of this.backs) {
      b.texture = this.parallax.picture(b.def.name);
      b.draw(this.runsBack, v);
    }
    for (const b of this.slots) {
      b.texture = this.parallax.picture(b.def.name);
      b.draw(this.runsSlot, v);
    }
    v.lineY = base - this.line * ppu;
    let bottom = -Infinity;
    let last: Swell | null = null;
    for (const b of this.fronts) {
      b.texture = this.parallax.picture(b.def.name);
      b.draw(this.runsFront, v);
      bottom = Math.max(bottom, v.lineY - (b.def.y + Math.abs(b.def.bob) - b.def.units) * ppu - 2);
      if (b.texture) last = b;
    }
    const ft = last?.texture ?? null;
    if (ft && ft !== this.deepOf) {
      this.deepOf = ft;
      this.deep = deepColour(ft);
    }
    const f = this.fill;
    f.visible = !!ft && Number.isFinite(bottom) && bottom < viewH + 2;
    if (f.visible) {
      let a = Infinity;
      let b = -Infinity;
      for (const r of this.runsFront) {
        const x0 = Math.max(r.x0, v.camL);
        const x1 = Math.min(r.x1, v.camR);
        if (x1 <= x0) continue;
        a = Math.min(a, x0);
        b = Math.max(b, x1);
      }
      f.visible = b > a;
      f.tint = this.deep >= 0 ? this.deep : 0x0a1a1e;
      f.x = v.cx + (a - camC) * ppu + sx;
      f.width = (b - a) * ppu;
      f.y = bottom;
      f.height = viewH - bottom + 20;
    }
  }

  destroy(): void {
    for (const b of [...this.backs, ...this.slots, ...this.fronts]) b.destroy();
    this.over.destroy({ children: true });
  }
}

function deepColour(t: Texture): number {
  const res = t.source.resource as CanvasImageSource | undefined;
  if (!res || typeof document === 'undefined') return -1;
  try {
    const c = document.createElement('canvas');
    c.width = 32;
    c.height = 1;
    const g = c.getContext('2d');
    if (!g) return -1;
    const h = t.source.pixelHeight || t.height;
    const w = t.source.pixelWidth || t.width;
    g.drawImage(res, 0, Math.max(0, h - 6), w, 4, 0, 0, 32, 1);
    const d = g.getImageData(0, 0, 32, 1).data;
    let r = 0;
    let gg = 0;
    let b = 0;
    let n = 0;
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] < 128) continue;
      r += d[i];
      gg += d[i + 1];
      b += d[i + 2];
      n++;
    }
    if (!n) return -1;
    return (Math.round(r / n) << 16) | (Math.round(gg / n) << 8) | Math.round(b / n);
  } catch {
    return -1;
  }
}
