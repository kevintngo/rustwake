import { Container, Graphics, Rectangle, Sprite, Texture, type TextureSource } from 'pixi.js';
import { GEO } from '../data/defs';
import type { Anim, Atlas } from './atlas';
import { reduceMotion } from './comfort';
import { BG, riverBackName, riverName } from './dressing';
import { Swell, type SwellDef, type SwellView } from './swell';
import type { WaterFx } from './water';

interface GeoDef {
  id: string;
  kind: string;
  x0: number;
  x1: number;
  y: number;
  h?: number;
  art: string;
  to?: { x: number; y: number };
  speed?: number;
  pause?: number;
  support?: string;
}

export interface GeoLive {
  x0: number;
  x1: number;
  y: number;
  state?: string;
  t?: number;
  px0?: number;
  py?: number;
  on?: boolean;
  support?: string;
}

interface LevelLike {
  geo?: GeoDef[];
  water?: { x0: number; x1: number }[];
  ground: { x0: number; x1: number; kind: string }[];
  platforms?: { x0: number; x1: number; y: number }[];
  solids?: { x0: number; x1: number; y0: number; y1: number; art: string }[];
  zones?: { id: string; x0: number; x1: number }[];
}

const INK = 0x2a1630;
const EDGE = 0.2;
const RIVER = riverName();
const RIVER_BACK = riverBackName();
export const WATER_Y = (RIVER ? BG[RIVER].waterline : undefined) ?? GEO.waterY;
export const RIVER_BACK_H = RIVER_BACK ? BG[RIVER_BACK].units : 0;
export const RIVER_FRONT_H = RIVER ? Math.max(0.5, WATER_Y - (BG[RIVER].base ?? WATER_Y - BG[RIVER].units)) : 2.6;

function levelGeo(level: LevelLike): GeoDef[] {
  if (Array.isArray(level.geo) && level.geo.length) return level.geo;
  const out: GeoDef[] = [];
  (level.platforms ?? []).forEach((p, i) => out.push({ id: 'p' + i, kind: 'oneway', x0: p.x0, x1: p.x1, y: p.y, art: 'plat.walkway' }));
  (level.solids ?? []).forEach((s, i) => {
    if (s.art === '' && s.y0 > -1) out.push({ id: 's' + i, kind: 'solid', x0: s.x0, x1: s.x1, y: s.y1, h: s.y1 - s.y0, art: 'block.step' });
    else out.push({ id: 's' + i, kind: 'solid', x0: s.x0, x1: s.x1, y: s.y1, h: s.y1 - s.y0, art: s.art || 'block.step' });
  });
  return out;
}

interface PieceView {
  def: GeoDef;
  c: Container;
  content: Container;
  frames: Sprite[][];
  frame: number;
  fallback: Graphics | null;
  w: number;
  h: number;
  state: string;
  st: number;
  ax0: number;
  ay: number;
  bx0: number;
  by: number;
  fallY: number;
  alpha: number;
  support: Support;
  supKey: string;
  sup: Container | null;
  bob: number;
  dip: number;
  line: Graphics | null;
  wet: number[];
}

type Support = 'legs' | 'ropes' | 'bracket' | 'trunk' | 'float' | 'self' | 'none';

const DEFAULT_SUPPORT: [string, Support][] = [
  ['plat.bough', 'trunk'],
  ['plat.fungus', 'bracket'],
  ['plat.ledge', 'bracket'],
  ['plat.slab', 'bracket'],
  ['plat.raft', 'float'],
  ['haz.drift_log', 'float'],
  ['plat.watchtower', 'self'],
  ['plat.mast', 'self'],
  ['plat.lookout', 'self'],
  ['plat.scaffold', 'self'],
  ['plat.lift', 'self'],
  ['bouncer.tent', 'self'],
  ['bouncer.canopy', 'self'],
  ['plat.', 'legs'],
  ['bouncer.', 'legs'],
];

const SHORE_FADE = 0.6;
const RAMP = 16;

const TIMBER = 0x4e3626;
const TIMBER_LIT = 0x7a5838;
const ROPE = 0x9a7a50;
const STONE = 0x6e6658;
const BOB_T = 2.6;
const BOB_A = 0.035;
const DIP = 0.08;

function pair(v: unknown): [number, number] {
  if (Array.isArray(v) && typeof v[0] === 'number' && typeof v[1] === 'number') return [v[0], v[1]];
  return [0, 0];
}

const cutPieces: Texture[] = [];

function cut(source: TextureSource, frame: Rectangle): Texture {
  const t = new Texture({ source, frame });
  cutPieces.push(t);
  return t;
}

export function releasePieces(): void {
  for (const t of cutPieces) if (!t.destroyed) t.destroy(false);
  cutPieces.length = 0;
}

export function stripSprites(a: Anim, len: number, add: (s: Sprite) => void): void {
  const [fx, fy, fw, fh, ox] = a.rects[0];
  const k = a.scale;
  const has = Array.isArray(a.meta.vslice);
  const vs = pair(a.meta.vslice);
  const T = has ? Math.max(0, Math.min(vs[0], fh)) : 0;
  const B = has ? Math.max(0, Math.min(vs[1], fh - T)) : 0;
  const vt = typeof a.meta.vtile === 'number' && a.meta.vtile > 0 ? Math.min(a.meta.vtile as number, fh - T - B) : fh - T - B;
  const total = Math.max(1, len / k);
  const tH = Math.min(T, total);
  const bH = Math.min(B, total);
  const rows: [number, number, number, number][] = [[0, tH, 0, tH]];
  const need = Math.max(0, total - T - B);
  const n = vt > 0 && need > 0 ? Math.max(1, Math.round(need / vt)) : 0;
  for (let j = 0; j < n; j++) rows.push([T, vt, T + (j * need) / n, need / n]);
  rows.push([fh - bH, bH, total - bH, bH]);
  const cx = typeof ox === 'number' ? ox : fw / 2;
  for (const [sy0, sh, dy0, dh] of rows) {
    if (sh <= 0 || dh <= 0) continue;
    const t = cut(a.frames[0].source, new Rectangle(fx, fy + sy0, fw, sh));
    const s = new Sprite(t);
    s.x = -cx * k;
    s.y = dy0 * k - 0.004;
    s.scale.set(k, (dh / sh) * k + 0.008 / sh);
    add(s);
  }
}

export function sliceSprites(a: Anim, i: number, w: number, solidH: number, solid: boolean): Sprite[] {
  const [fx, fy, fw, fh] = a.rects[i];
  const src = a.frames[i].source;
  const k = a.scale;
  const meta = a.meta as { inset?: unknown; mid?: unknown; mirror?: unknown; vslice?: unknown; vtile?: unknown };
  const [L0, R0] = a.slice ?? [Math.round(fw * 0.12), Math.round(fw * 0.12)];
  const L = Math.max(0, Math.min(L0, fw / 2));
  const R = Math.max(0, Math.min(R0, fw - L));
  const top = a.top >= 0 ? a.top : 0;
  const inset = pair(meta.inset);
  const iL = Math.max(0, inset[0]) * k;
  const iR = Math.max(0, inset[1]) * k;
  const x0 = -iL;
  const W = w + iL + iR;

  const rows: [number, number, number, number][] = [];
  const vs = pair(meta.vslice);
  if (solid && solidH > 0 && Array.isArray(meta.vslice) && vs[0] + vs[1] < fh) {
    const T = Math.max(0, vs[0]);
    const B = Math.max(0, Math.min(vs[1], fh - T));
    const vt = typeof meta.vtile === 'number' && meta.vtile > 0 ? Math.min(meta.vtile, fh - T - B) : fh - T - B;
    const total = top + solidH / k;
    const need = total - T - B;
    const n = vt > 0 ? Math.max(0, Math.round(need / vt)) : 0;
    rows.push([0, T, 0, T]);
    if (n > 0) {
      const each = need / n;
      for (let j = 0; j < n; j++) rows.push([T, vt, T + j * each, each]);
    }
    if (B > 0) rows.push([fh - B, B, total - B, B]);
  } else rows.push([0, fh, 0, fh]);

  const out: Sprite[] = [];
  let capW = (L + R) * k;
  let capScale = 1;
  if (capW > W * 0.9) {
    capScale = (W * 0.9) / capW;
    capW = W * 0.9;
  }
  const midPx = fw - L - R;
  const midW = W - capW;
  const stretch = meta.mid === 'stretch';
  const mirror = meta.mirror === true;
  const SEAM = 0.004;
  for (let r = 0; r < rows.length; r++) {
    const [sy0, sh, dy0, dh] = rows[r];
    const ky = (dh / sh) * k;
    const y = (dy0 - top) * k - (r > 0 ? SEAM : 0);
    const kyS = r > 0 ? ky + SEAM / sh : ky;
    const mk = (x: number, wpx: number): Texture => cut(src, new Rectangle(fx + x, fy + sy0, Math.max(1, wpx), Math.max(1, sh)));
    if (L > 0) {
      const s = new Sprite(mk(0, L));
      s.x = x0;
      s.y = y;
      s.scale.set(k * capScale, kyS);
      out.push(s);
    }
    if (midPx > 0 && midW > 0.001) {
      const n = stretch ? 1 : Math.max(1, Math.round(midW / (midPx * k)));
      const each = midW / n;
      const t = mk(L, midPx);
      for (let j = 0; j < n; j++) {
        const s = new Sprite(t);
        const x = x0 + L * k * capScale + j * each - (j > 0 ? SEAM : 0);
        const sx = (each + (j > 0 ? SEAM : 0)) / midPx;
        const flip = mirror && (j & 1) === 1;
        s.x = flip ? x + sx * midPx : x;
        s.y = y;
        s.scale.set(flip ? -sx : sx, kyS);
        out.push(s);
      }
    }
    if (R > 0) {
      const s = new Sprite(mk(fw - R, R));
      s.x = x0 + W - R * k * capScale;
      s.y = y;
      s.scale.set(k * capScale, kyS);
      out.push(s);
    }
  }
  return out;
}

const trimCache = new WeakMap<object, number>();
function highlightRows(t: Texture): number {
  const src = t.source as unknown as object;
  const hit = trimCache.get(src);
  if (hit !== undefined) return hit;
  let n = 0;
  try {
    const res = t.source.resource as CanvasImageSource | undefined;
    const H = 10;
    if (res && typeof document !== 'undefined' && t.frame.height > 40) {
      const c = document.createElement('canvas');
      c.width = 256;
      c.height = H;
      const g = c.getContext('2d', { willReadFrequently: true })!;
      const k = t.source.pixelHeight / Math.max(1, t.source.height);
      g.drawImage(res, t.frame.x * k, t.frame.y * k, t.frame.width * k, H, 0, 0, 256, H);
      const px = g.getImageData(0, 0, 256, H).data;
      const row = (y: number): number => {
        let sum = 0;
        for (let x = 0; x < 256; x++) {
          const i = (y * 256 + x) * 4;
          sum += 0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2];
        }
        return sum / 256;
      };
      let base = 0;
      for (let y = 5; y < H; y++) base += row(y) / (H - 5);
      while (n < 4 && row(n) > base + 25) n++;
      n = Math.round(n / k);
    }
  } catch {
    n = 0;
  }
  trimCache.set(src, n);
  return n;
}

function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return (h >>> 0) / 4294967296;
}

interface BandMeta {
  y0: number;
  cell: number;
  frames: number;
  pw: number;
  width: number;
  units: number;
  y: number;
  drift: number;
  bob?: number;
  period?: number;
  phase?: number;
  fps?: number;
  pin?: string;
}

interface CapMeta {
  y0: number;
  w: number;
  h: number;
  units: number;
  top: number;
  at: number;
}

interface BandRun {
  x0: number;
  x1: number;
  fade: number;
}

const SW_PPU = 100;
const FADE_STEPS = 8;

function bandsOf(name: string | null): BandMeta[] {
  const b = name ? (BG[name] as { bands?: unknown } | undefined)?.bands : undefined;
  return Array.isArray(b) ? (b as BandMeta[]) : [];
}

class RiverBands {
  readonly root = new Container();
  private readonly inner = new Container();
  private readonly parts: { s: Swell; run: BandRun[]; sub: number }[] = [];
  private readonly subs: (Texture | null)[];
  private readonly view: SwellView = { time: 0, camL: 0, camR: 0, camC: 0, cx: 0, ppu: SW_PPU, sx: 0, lineY: -WATER_Y * SW_PPU, shift: 0, hold: false };
  private tex: Texture | null = null;

  constructor(
    private readonly name: string,
    private readonly metas: BandMeta[],
    runs: BandRun[],
  ) {
    this.inner.scale.set(1 / SW_PPU);
    this.root.addChild(this.inner);
    this.subs = metas.map(() => null);
    metas.forEach((m, i) => {
      const def: SwellDef = {
        name,
        frames: m.frames,
        width: m.width,
        units: m.units,
        y: m.y,
        drift: m.drift,
        bob: m.bob ?? 0,
        period: m.period ?? 6,
        phase: m.phase ?? 0,
        fps: m.fps ?? 8,
        depth: 'back',
        order: i,
      };
      const layer = (alpha: number, run: BandRun[]): void => {
        const c = new Container();
        c.alpha = alpha;
        this.inner.addChild(c);
        this.parts.push({ s: new Swell(def, c), run, sub: i });
      };
      for (const r of runs) {
        const F = Math.min(r.fade, (r.x1 - r.x0) / 3);
        if (F <= 0) continue;
        const d = F / FADE_STEPS;
        for (let k = 1; k <= FADE_STEPS; k++) {
          const a = 1 / (FADE_STEPS - k + 1);
          layer(a, [{ x0: r.x0 + (k - 1) * d, x1: r.x0 + F + 0.02, fade: 0 }]);
          layer(a, [{ x0: r.x1 - F - 0.02, x1: r.x1 - (k - 1) * d, fade: 0 }]);
        }
      }
      layer(
        1,
        runs.map((r) => {
          const F = Math.min(r.fade, (r.x1 - r.x0) / 3);
          return { x0: r.x0 + F, x1: r.x1 - F, fade: 0 };
        }),
      );
    });
  }

  setTexture(t: Texture | null): void {
    if (t === this.tex) return;
    this.tex = t;
    this.subs.forEach((s, i) => {
      s?.destroy(false);
      this.subs[i] = null;
    });
    if (!t) return;
    const k = t.frame.height / Math.max(1, BG[this.name]?.h ?? t.frame.height);
    this.metas.forEach((m, i) => {
      const fx = t.frame.x;
      const fy = t.frame.y + m.y0 * k;
      const w = Math.min(t.frame.width, m.pw * k);
      const h = Math.min(t.frame.height - m.y0 * k, m.cell * m.frames * k);
      this.subs[i] = new Texture({ source: t.source, frame: new Rectangle(fx, fy, w, h) });
    });
  }

  draw(time: number, camL: number, camR: number): void {
    const v = this.view;
    v.time = time;
    v.camL = camL;
    v.camR = camR;
    v.hold = reduceMotion.get();
    for (const p of this.parts) {
      p.s.texture = this.subs[p.sub];
      if (p.s.texture) p.s.draw(p.run, v);
      else p.s.hide();
    }
  }

  destroy(): void {
    for (const p of this.parts) p.s.destroy();
    this.parts.length = 0;
    for (const s of this.subs) s?.destroy(false);
    this.subs.length = 0;
    this.tex = null;
  }
}

export class GeoView {
  readonly back = new Container();
  private readonly backRoot = new Container();
  private backTex: Texture | null = null;
  private readonly backSubs: Texture[] = [];
  readonly root = new Container();
  readonly front = new Container();
  private readonly riverRoot = new Container();
  private readonly bodyRoot = new Container();
  private riverTex: Texture | null = null;
  private readonly riverSubs: Texture[] = [];
  private bandsBack: RiverBands | null = null;
  private bandsFront: RiverBands | null = null;
  private bandsPinned: RiverBands | null = null;
  private readonly bandsBackRoot = new Container();
  private readonly bandsPinnedRoot = new Container();
  private readonly caps = new Container();
  private readonly capSubs: Texture[] = [];
  readonly defs: GeoDef[];
  private readonly pieces: PieceView[] = [];
  private readonly water: { x0: number; x1: number; body: Graphics }[] = [];
  private readonly ground: { x0: number; x1: number }[];
  private readonly waterSpans: { x0: number; x1: number }[];
  private readonly zones: { id: string; x0: number; x1: number }[];
  private lastTick = -1;
  private time = 0;
  readonly supports = new Container();
  private readonly trunks: { pv: PieceView; s: Sprite; g: Graphics; rootX: number; dir: number }[] = [];
  private trunkTex: Texture | null = null;
  private riders: number[] = [];
  private nRiders = 0;

  constructor(
    private readonly atlas: Atlas,
    level: LevelLike,
    _white: Texture,
  ) {
    this.defs = levelGeo(level);
    this.ground = level.ground.map((g) => ({ x0: g.x0, x1: g.x1 }));
    this.waterSpans = (level.water ?? []).map((w) => ({ x0: w.x0, x1: w.x1 }));
    this.zones = (level.zones ?? []).map((z) => ({ id: z.id, x0: z.x0, x1: z.x1 }));
    for (const d of this.defs) this.pieces.push(this.build(d));
    this.front.addChild(this.bodyRoot, this.riverRoot);
    this.back.addChild(this.backRoot);
    const backBands = bandsOf(RIVER_BACK);
    if (RIVER_BACK && backBands.length) {
      const bd = (BG[RIVER_BACK] as { run?: number[]; fade?: number } | undefined) ?? {};
      const runs: BandRun[] = Array.isArray(bd.run) && bd.run.length === 2 ? [{ x0: bd.run[0], x1: bd.run[1], fade: bd.fade ?? 1.5 }] : this.waterSpans.map((w) => ({ ...w, fade: 0 }));
      const stretched = backBands.filter((b) => !b.pin);
      const pinned = backBands.filter((b) => b.pin);
      this.bandsBack = new RiverBands(RIVER_BACK, stretched, runs);
      this.bandsBackRoot.addChild(this.bandsBack.root);
      this.back.addChild(this.bandsBackRoot);
      if (pinned.length) {
        this.bandsPinned = new RiverBands(RIVER_BACK, pinned, runs);
        this.bandsPinnedRoot.addChild(this.bandsPinned.root);
        this.back.addChild(this.bandsPinnedRoot);
      }
    }
    const frontBands = bandsOf(RIVER);
    if (RIVER && frontBands.length) {
      this.bandsFront = new RiverBands(RIVER, frontBands, this.waterSpans.map((w) => ({ ...w, fade: 0 })));
      this.front.addChild(this.bandsFront.root, this.caps);
    }
    for (const wtr of level.water ?? []) this.buildWater(wtr.x0, wtr.x1);
    for (const pv of this.pieces) this.buildSupport(pv, null);
  }

  supportOf(d: GeoDef, L: GeoLive | null): Support {
    const ok = (s: unknown): s is Support => s === 'legs' || s === 'ropes' || s === 'bracket' || s === 'trunk' || s === 'float' || s === 'self';
    let s: unknown = (L && L.support) || d.support;
    if (!ok(s) && d.kind !== 'solid') s = this.atlas.get(d.art)?.meta.support;
    if (ok(s)) return s;
    if (d.kind === 'solid') return 'none';
    for (const [k, v] of DEFAULT_SUPPORT) if (d.art.startsWith(k)) return v;
    return 'legs';
  }

  private underOf(d: GeoDef): number {
    const u = this.atlas.get(d.art)?.meta.under;
    return typeof u === 'number' && u > 0.08 ? u - 0.06 : 0.08;
  }

  private steelFor(d: GeoDef): boolean {
    if (d.art === 'plat.deck') return true;
    const z = this.zones.find((zz) => zz.id === 'E');
    return !!z && d.x0 + 0.01 >= z.x0 && d.x0 < z.x1;
  }

  private backdrop: ((x: number, y: number) => boolean) | null = null;
  private planned: ((x: number, y: number) => boolean) | null = null;

  setBackdrop(fn: ((x: number, y: number) => boolean) | null, planned: ((x: number, y: number) => boolean) | null = null): void {
    this.backdrop = fn;
    this.planned = planned;
    if (!planned) return;
    for (const pv of this.pieces) {
      const d = pv.def;
      if (this.supportOf(d, null) !== 'trunk' || this.atlas.get(d.art)?.meta.flip !== true) continue;
      const l = planned(d.x0, d.y);
      const r = planned(d.x1, d.y);
      if (l === r) continue;
      pv.content.scale.x = r ? -1 : 1;
      pv.content.x = r ? pv.w : 0;
    }
  }

  private supportKey(pv: PieceView, L: GeoLive | null): string {
    const k = this.drawnSupport(pv, L);
    if (k === 'trunk') return k + (pv.content.scale.x < 0 ? 'R' : 'L');
    if (k !== 'bracket') return k;
    const [l, r] = this.wallEnds(pv.def);
    return k + (l ? 'L' : '') + (r ? 'R' : '');
  }

  private drawnSupport(pv: PieceView, L: GeoLive | null): Support {
    const s = this.supportOf(pv.def, L);
    const bd = this.backdrop;
    if (!bd) return s;
    const d = pv.def;
    if (s === 'bracket') {
      const [l, r] = this.wallEnds(d);
      return l || r ? 'bracket' : 'legs';
    }
    if (s === 'trunk') {
      const rx = pv.content.scale.x < 0 ? d.x1 : d.x0;
      return (this.planned ?? bd)(rx, d.y) ? 'self' : 'trunk';
    }
    return s;
  }

  private wallEnds(d: GeoDef): [boolean, boolean] {
    const bd = this.backdrop;
    if (!bd) return [true, true];
    const y = d.y - 0.4;
    return [bd(d.x0 - 0.25, y) || bd(d.x0 + 0.25, y), bd(d.x1 + 0.25, y) || bd(d.x1 - 0.25, y)];
  }

  private buildSupport(pv: PieceView, L: GeoLive | null): void {
    const d = pv.def;
    const kind = this.drawnSupport(pv, L);
    pv.support = kind;
    pv.supKey = this.supportKey(pv, L);
    for (let i = this.trunks.length - 1; i >= 0; i--) if (this.trunks[i].pv === pv) this.trunks.splice(i, 1);
    if (pv.sup) {
      pv.sup.destroy({ children: true });
      pv.sup = null;
    }
    if (pv.line) {
      pv.line.destroy();
      pv.line = null;
    }
    pv.wet.length = 0;
    if (kind === 'none' || kind === 'self') return;
    const c = new Container();
    pv.sup = c;
    this.supports.addChild(c);
    c.x = d.x0;
    c.y = -d.y;
    const w = pv.w;
    const g = new Graphics();
    c.addChild(g);
    const ink = { width: 0.035, color: INK } as const;
    const top = this.underOf(d);
    if (kind === 'legs') {
      const steel = this.steelFor(d);
      const key = steel ? 'sup.strut_steel' : 'sup.post';
      const legLen = (lx: number): number => Math.min(12, d.y - this.surfaceUnder(d.x0 + lx, d.y, pv) - top + 0.05);
      const post = (lx: number, len: number): void => {
        if (len < 0.15) return;
        if (d.kind !== 'moving' && this.surfaceUnder(d.x0 + lx, d.y, pv) === WATER_Y && this.isWater(d.x0 + lx)) pv.wet.push(d.x0 + lx);
        if (this.artStrip(c, key, lx, top, len)) return;
        g.rect(lx - 0.11, top, 0.22, len).fill(steel ? 0x5a5650 : TIMBER).stroke(ink);
        g.rect(lx - 0.09, top + 0.02, 0.05, len - 0.04).fill(steel ? 0x8a8478 : TIMBER_LIT);
      };
      const PAIR = 1.13;
      const braced = !steel && w >= 2 * PAIR + 0.6 && Math.max(legLen(0.25), legLen(w - 0.25)) > 2.4;
      if (braced) {
        const m = Math.max(2, Math.ceil(w / 6) + 1);
        const h0 = 0.25 + PAIR / 2;
        for (let i = 0; i < m; i++) {
          const cx = h0 + ((w - 2 * h0) * i) / (m - 1);
          const outer = i === 0 ? cx - PAIR / 2 : i === m - 1 ? cx + PAIR / 2 : cx;
          if (legLen(outer) <= 2.4) {
            post(outer, legLen(outer));
            continue;
          }
          const la = legLen(cx - PAIR / 2);
          const lb = legLen(cx + PAIR / 2);
          post(cx - PAIR / 2, la);
          post(cx + PAIR / 2, lb);
          const short = Math.min(la, lb);
          if (short < PAIR + 0.3) continue;
          const nx = Math.max(1, Math.round(short / 3.2));
          for (let j = 0; j < nx; j++) {
            const yLow = top + (short * (j + 0.5)) / nx + PAIR / 2;
            if (!this.artBrace(c, cx - PAIR / 2, yLow, false) || !this.artBrace(c, cx + PAIR / 2, yLow, true)) {
              g.moveTo(cx - PAIR / 2, yLow).lineTo(cx + PAIR / 2, yLow - PAIR).stroke({ width: 0.09, color: TIMBER });
              g.moveTo(cx + PAIR / 2, yLow).lineTo(cx - PAIR / 2, yLow - PAIR).stroke({ width: 0.09, color: TIMBER });
            }
          }
        }
      } else {
        const n = Math.max(2, Math.ceil(w / 3) + 1);
        for (let i = 0; i < n; i++) {
          const lx = 0.25 + ((w - 0.5) * i) / (n - 1);
          post(lx, legLen(lx));
        }
      }
    } else if (kind === 'ropes') {
      const n = Math.max(2, Math.ceil(w / 6) + 1);
      for (let i = 0; i < n; i++) {
        const lx = 0.12 + ((w - 0.24) * i) / (n - 1);
        if (!this.artStrip(c, 'sup.rope', lx, -24 + 0.08, 24)) {
          g.moveTo(lx, 0).lineTo(lx, -24).stroke({ width: 0.075, color: ROPE });
          g.moveTo(lx + 0.02, 0).lineTo(lx + 0.02, -24).stroke({ width: 0.02, color: INK, alpha: 0.6 });
          g.circle(lx, -0.05, 0.07).fill(ROPE).stroke(ink);
        }
      }
    } else if (kind === 'bracket') {
      const stone = d.art.includes('ledge') || d.art.includes('slab') || d.art.includes('stair');
      const key = stone ? 'sup.bracket_stone' : 'sup.bracket_wood';
      const [wl, wr] = this.wallEnds(d);
      for (const [lx, flip, on] of [[0, false, wl], [w, true, wr]] as [number, boolean, boolean][]) {
        if (!on) continue;
        if (!this.artPiece(c, key, lx, top, flip)) {
          const s = stone ? 0.6 : 0.8;
          const dir = flip ? -1 : 1;
          g.moveTo(lx, top).lineTo(lx + dir * s, top).lineTo(lx, top + s).closePath().fill(stone ? STONE : TIMBER).stroke(ink);
        }
      }
    } else if (kind === 'trunk') {
      const rootRight = pv.content.scale.x < 0;
      const tx = rootRight ? w + 0.25 : -0.25;
      const tr = new Sprite(Texture.EMPTY);
      tr.visible = false;
      c.addChild(tr);
      const tk = { pv, s: tr, g, rootX: rootRight ? w - 0.3 : 0.3, dir: rootRight ? 1 : -1 };
      this.trunks.push(tk);
      if (this.trunkTex) this.placeTrunk(tk, this.trunkTex);
      const below = this.surfaceUnder(d.x0 + tx, d.y, pv);
      const up = 10;
      const len = d.y - below + up;
      const tw = 1.0;
      g.rect(tx - tw / 2, -up, tw, len).fill(0x5a4030).stroke(ink);
      g.rect(tx - tw / 2 + 0.06, -up, 0.18, len).fill({ color: 0x86684a, alpha: 0.8 });
      g.rect(tx + tw / 2 - 0.22, -up, 0.16, len).fill({ color: 0x2e2018, alpha: 0.7 });
      for (let y = -up + 0.4; y < len - up - 0.2; y += 0.55) g.moveTo(tx - 0.2, y).lineTo(tx - 0.12, y + 0.35).stroke({ width: 0.03, color: 0x3a2a1e });
      g.ellipse(tx + (rootRight ? -0.3 : 0.3), 0.05, 0.4, 0.14).fill({ color: 0x6e8a3a, alpha: 0.9 });
    } else if (kind === 'float') {
      c.visible = false;
    }
  }

  private surfaceUnder(x: number, y: number, pv: PieceView | GeoDef): number {
    const self = 'def' in pv ? pv.def : pv;
    let best = -3;
    for (const g of this.ground) if (x >= g.x0 && x <= g.x1) best = 0;
    if (best < 0 && this.isWater(x)) best = WATER_Y;
    for (const d of this.defs) {
      if (d === self || d.kind === 'moving' || d.kind === 'crumble') continue;
      if (x >= d.x0 && x <= d.x1 && d.y < y - 0.1 && d.y > best) best = d.y;
    }
    return best;
  }

  private artStrip(c: Container, key: string, x: number, y0: number, len: number): boolean {
    const a = this.atlas.get(key);
    if (!a) return false;
    stripSprites(a, len, (s) => {
      s.x += x;
      s.y += y0;
      c.addChild(s);
    });
    return true;
  }

  private artPiece(c: Container, key: string, x: number, y0: number, flip: boolean): boolean {
    const a = this.atlas.get(key);
    if (!a) return false;
    const s = new Sprite(a.frames[0]);
    s.anchor.set(a.ax[0], a.ay[0]);
    s.x = x;
    s.y = y0;
    s.scale.set(a.scale * (flip ? -1 : 1), a.scale);
    c.addChild(s);
    return true;
  }

  private artBrace(c: Container, x: number, y: number, flip: boolean): boolean {
    return this.artPiece(c, 'sup.brace', x, y, flip);
  }

  setTrunk(t: Texture | null, units: number, base: number): void {
    if (t === this.trunkTex) return;
    this.trunkTex = t;
    this.trunkUnits = units;
    this.trunkBase = base;
    for (const tk of this.trunks) this.placeTrunk(tk, t);
  }

  private trunkUnits = 15;
  private trunkBase = 0;

  private placeTrunk(tk: { pv: PieceView; s: Sprite; g: Graphics; rootX: number; dir: number }, t: Texture | null): void {
    tk.s.visible = !!t;
    tk.g.visible = !t;
    if (!t) {
      tk.s.texture = Texture.EMPTY;
      return;
    }
    tk.s.texture = t;
    const k = (this.trunkUnits * 0.8) / t.height;
    tk.s.anchor.set(0.466, 1);
    tk.s.scale.set(k);
    const bodyW = t.width * k * 0.74;
    tk.s.x = tk.rootX + tk.dir * (bodyW / 2 - 0.35);
    const below = this.surfaceUnder(tk.pv.def.x0 + tk.rootX, tk.pv.def.y, tk.pv);
    tk.s.y = tk.pv.def.y - below - this.trunkBase * 0.8;
  }

  setRiders(xy: number[], n: number): void {
    this.riders = xy;
    this.nRiders = n;
  }

  floatOffset(x: number, y: number): number {
    for (const p of this.pieces) {
      if (p.support !== 'float') continue;
      if (x >= p.bx0 - 0.05 && x <= p.bx0 + p.w + 0.05 && Math.abs(y - p.by) < 0.12) return p.bob - p.dip;
    }
    return 0;
  }

  private build(d: GeoDef): PieceView {
    const c = new Container();
    const content = new Container();
    c.addChild(content);
    this.root.addChild(c);
    const w = Math.max(0.2, d.x1 - d.x0);
    const h = d.kind === 'solid' ? Math.max(0.2, d.h ?? (d.y > 0.01 ? d.y : GEO.pierDepth)) : 0;
    const pv: PieceView = { def: d, c, content, frames: [], frame: 0, fallback: null, w, h, state: 'idle', st: 9, ax0: d.x0, ay: d.y, bx0: d.x0, by: d.y, fallY: 0, alpha: 1, support: 'none', supKey: '', sup: null, bob: 0, dip: 0, line: null, wet: [] };
    const a = this.atlas.get(d.art);
    if (a) {
      let legs = 0;
      if (d.kind !== 'solid' && Array.isArray(a.meta.vslice) && typeof a.meta.hang === 'number' && this.supportOf(d, null) === 'self') {
        const below = this.surfaceUnder((d.x0 + d.x1) / 2, d.y, d);
        const depth = d.y - below;
        if (below > -2.5 && depth > 0.3 && Math.abs(depth - (a.meta.hang as number)) > 0.04) legs = depth;
      }
      for (let i = 0; i < a.n; i++) {
        const row = legs > 0 ? this.threeSlice(a, i, w, legs, true) : this.threeSlice(a, i, w, h, d.kind === 'solid');
        for (const s of row) {
          s.visible = i === 0;
          content.addChild(s);
        }
        pv.frames.push(row);
      }
      if (a.meta.flip === true && hash(d.id + ':flip') >= 0.5) {
        content.scale.x = -1;
        content.x = w;
      }
    } else {
      pv.fallback = new Graphics();
      drawFallback(pv.fallback, d, w, h);
      content.addChild(pv.fallback);
    }
    c.x = d.x0;
    c.y = -d.y;
    return pv;
  }

  private threeSlice(a: Anim, i: number, w: number, solidH: number, solid: boolean): Sprite[] {
    return sliceSprites(a, i, w, solidH, solid);
  }

  private shoreRuns(x0: number, x1: number): [number, number, number][] {
    const left = this.ground.some((g) => Math.abs(g.x1 - x0) < 0.05);
    const right = this.ground.some((g) => Math.abs(g.x0 - x1) < 0.05);
    const F = SHORE_FADE;
    const out: [number, number, number][] = [];
    if (left) for (let k = 0; k < RAMP; k++) out.push([x0 - F + (k * F) / RAMP, x0 - F + ((k + 1) * F) / RAMP, (k + 0.5) / RAMP]);
    out.push([x0, x1, 1]);
    if (right) for (let k = RAMP - 1; k >= 0; k--) out.push([x1 + F - ((k + 1) * F) / RAMP, x1 + F - (k * F) / RAMP, (k + 0.5) / RAMP]);
    return out;
  }

  private buildWater(x0: number, x1: number): void {
    const w = x1 - x0;
    const body = new Graphics();
    const steps = 6;
    for (let i = 0; i < steps; i++) {
      const k = i / (steps - 1);
      const col = mix(0x3f8c94, 0x1d2a44, k);
      body.rect(x0, -WATER_Y + i * 0.5, w, 0.52).fill(col);
    }
    body.rect(x0, -WATER_Y + steps * 0.5, w, 20).fill(0x1d2a44);
    this.bodyRoot.addChild(body);
    this.water.push({ x0, x1, body });
  }

  setRiver(t: Texture | null): void {
    if (t === this.riverTex) return;
    this.riverTex = t;
    this.bodyRoot.visible = !t;
    if (this.bandsFront) {
      this.bandsFront.setTexture(t);
      this.layCaps(t);
      return;
    }
    const d = RIVER ? BG[RIVER] : undefined;
    this.layRiver(this.riverRoot, this.riverSubs, t, d, d && Number.isFinite(d.base) ? d.base + d.units : WATER_Y, t ? highlightRows(t) : 0);
  }

  setRiverBack(t: Texture | null): void {
    if (t === this.backTex) return;
    this.backTex = t;
    if (this.bandsBack) {
      this.bandsBack.setTexture(t);
      this.bandsPinned?.setTexture(t);
      return;
    }
    const d = RIVER_BACK ? BG[RIVER_BACK] : undefined;
    const base = d && Number.isFinite(d.base) ? d.base : WATER_Y;
    this.layRiver(this.backRoot, this.backSubs, t, d, d ? base + d.units : WATER_Y);
  }

  private layRiver(root: Container, subs: Texture[], t: Texture | null, d: { units: number; w: number; h: number; tile?: string } | undefined, topY: number, trim = 0): void {
    for (const c of root.removeChildren()) c.destroy();
    for (const st of subs) st.destroy(false);
    subs.length = 0;
    if (!t || !d) return;
    const units = d.units;
    const wU = (units * d.w) / d.h;
    const W = t.width;
    const k = units / t.height;
    const x0 = (d as { x0?: unknown }).x0;
    const P0 = d.tile === 'none' && typeof x0 === 'number' && Number.isFinite(x0) ? x0 : NaN;
    const put = (left: number, a: number, b: number, al: number, mirror: boolean, exact: boolean): void => {
      const uf = ((mirror ? left + wU - b : a - left) / wU) * W;
      const pf = ((b - a) / wU) * W;
      const u0 = exact ? Math.max(0, Math.min(W - 0.5, uf)) : Math.max(0, Math.min(W - 1, Math.round(uf)));
      const px = exact ? Math.max(0.5, Math.min(W - u0, pf)) : Math.max(1, Math.min(W - u0, Math.round(pf)));
      let tex = t;
      if (px < W || trim > 0) {
        tex = new Texture({ source: t.source, frame: new Rectangle(t.frame.x + u0, t.frame.y + trim, px, t.height - trim) });
        subs.push(tex);
      }
      const s = new Sprite(tex);
      const ov = exact ? 0 : 0.005;
      const sx = (b - a + 2 * ov) / px;
      s.scale.set(mirror ? -sx : sx, k);
      s.x = mirror ? b + ov : a - ov;
      s.y = -topY;
      s.alpha = al;
      root.addChild(s);
    };
    for (const w of this.water) {
      if (Number.isFinite(P0) && P0 <= w.x0 + 0.05 && P0 + wU >= w.x1 - 0.05) {
        const sL = this.ground.some((g) => Math.abs(g.x1 - w.x0) < 0.05);
        const sR = this.ground.some((g) => Math.abs(g.x0 - w.x1) < 0.05);
        const lo = Math.max(P0, sL ? w.x0 - SHORE_FADE : w.x0);
        const hi = Math.min(P0 + wU, sR ? w.x1 + SHORE_FADE : w.x1);
        const fl = sL ? Math.min(SHORE_FADE, (hi - lo) / 3) : 0;
        const fr = sR ? Math.min(SHORE_FADE, (hi - lo) / 3) : 0;
        for (let i = 0; fl > 0 && i < RAMP; i++) put(P0, lo + (i * fl) / RAMP, lo + ((i + 1) * fl) / RAMP, (i + 0.5) / RAMP, false, true);
        put(P0, lo + fl, hi - fr, 1, false, true);
        for (let i = RAMP - 1; fr > 0 && i >= 0; i--) put(P0, hi - ((i + 1) * fr) / RAMP, hi - (i * fr) / RAMP, (i + 0.5) / RAMP, false, true);
        continue;
      }
      for (const [ra, rb, al] of this.shoreRuns(w.x0, w.x1)) {
        for (let i = Math.floor((ra - w.x0) / wU); w.x0 + i * wU < rb - 1e-4; i++) {
          const left = w.x0 + i * wU;
          const a = Math.max(ra, left);
          const b = Math.min(rb, left + wU);
          if (b <= a + 1e-4) continue;
          put(left, a, b, al, (i & 1) === 1, al < 1);
        }
      }
    }
  }

  setBackTop(topLane: number): number {
    const d = RIVER_BACK ? BG[RIVER_BACK] : undefined;
    if (!d) return 1;
    const base = Number.isFinite(d.base) ? d.base : WATER_Y;
    const bottom = -base;
    const top0 = -(base + d.units);
    const s = Math.max(0.5, Math.min(3, (bottom - topLane) / (bottom - top0)));
    this.backRoot.scale.y = s;
    this.backRoot.y = bottom * (1 - s);
    this.bandsBackRoot.scale.y = s;
    this.bandsBackRoot.y = bottom * (1 - s);
    this.bandsPinnedRoot.y = (top0 - bottom) * (s - 1);
    return s;
  }

  private layCaps(t: Texture | null): void {
    for (const c of this.caps.removeChildren()) c.destroy();
    for (const st of this.capSubs) st.destroy(false);
    this.capSubs.length = 0;
    const cap = RIVER ? (BG[RIVER] as { cap?: CapMeta } | undefined)?.cap : undefined;
    if (!t || !cap || !RIVER) return;
    const k = t.frame.height / Math.max(1, BG[RIVER]?.h ?? t.frame.height);
    const tex = new Texture({ source: t.source, frame: new Rectangle(t.frame.x, t.frame.y + cap.y0 * k, Math.min(t.frame.width, cap.w * k), cap.h * k) });
    this.capSubs.push(tex);
    const wU = (cap.units * cap.w) / cap.h;
    const put = (x: number, flip: boolean): void => {
      const s = new Sprite(tex);
      const sc = cap.units / tex.height;
      s.scale.set(flip ? -sc : sc, sc);
      s.x = flip ? x + cap.at * wU : x - cap.at * wU;
      s.y = -cap.top;
      this.caps.addChild(s);
    };
    for (const w of this.waterSpans) {
      if (this.ground.some((g) => Math.abs(g.x1 - w.x0) < 0.05)) put(w.x0, false);
      if (this.ground.some((g) => Math.abs(g.x0 - w.x1) < 0.05)) put(w.x1, true);
    }
  }

  waterContacts(fx: WaterFx, camL: number, camR: number): void {
    for (const p of this.pieces) {
      const d = p.def;
      if (p.support === 'float') {
        if (!p.c.visible) continue;
        const x = p.c.x;
        if (x + p.w < camL - 1 || x > camR + 1) continue;
        fx.contact(x + 0.04, x + p.w - 0.04);
        continue;
      }
      for (const lx of p.wet) if (lx > camL - 1 && lx < camR + 1) fx.contact(lx - 0.13, lx + 0.13);
      if (this.standsInWater(d) && d.x1 > camL - 1 && d.x0 < camR + 1) {
        for (const w of this.waterSpans) {
          const a = Math.max(d.x0, w.x0);
          const b = Math.min(d.x1, w.x1);
          if (b > a + 0.05) fx.contact(a, b);
        }
      }
    }
  }

  private standsInWater(d: GeoDef): boolean {
    if (d.y <= WATER_Y || !this.isWater((d.x0 + d.x1) / 2)) return false;
    if (d.kind === 'solid') return d.h === undefined || d.y - d.h <= WATER_Y + 0.05;
    return d.kind !== 'moving' && d.kind !== 'crumble' && d.y - WATER_Y < 0.7 && this.supportOf(d, null) === 'self';
  }

  reflectSources(fx: WaterFx, lane: Container, camL: number, camR: number): void {
    for (const p of this.pieces) {
      if (p.c.x + p.w < camL - 1 || p.c.x > camR + 1) continue;
      if (p.support === 'float') fx.reflect(p.c, lane);
      else if (p.wet.length && p.sup) fx.reflect(p.sup, lane);
      else if (this.standsInWater(p.def) && p.def.y - WATER_Y < 2.2) fx.reflect(p.c, lane);
    }
  }

  destroy(): void {
    for (const t of this.riverSubs) t.destroy(false);
    for (const t of this.backSubs) t.destroy(false);
    this.riverSubs.length = 0;
    this.backSubs.length = 0;
    this.trunkTex = null;
    this.backTex = null;
    this.bandsBack?.destroy();
    this.bandsPinned?.destroy();
    this.bandsFront?.destroy();
    for (const t of this.capSubs) t.destroy(false);
    this.capSubs.length = 0;
  }

  update(live: GeoLive[] | null, tick: number, alpha: number, dt: number, camL: number, camR: number): void {
    this.time += dt;
    this.bandsBack?.draw(this.time, camL - 1, camR + 1);
    this.bandsPinned?.draw(this.time, camL - 1, camR + 1);
    this.bandsFront?.draw(this.time, camL - 1, camR + 1);
    const newTick = tick !== this.lastTick;
    this.lastTick = tick;
    for (let i = 0; i < this.pieces.length; i++) {
      const p = this.pieces[i];
      const L = live ? live[i] : null;
      const x0 = L ? L.x0 : p.def.x0;
      const y = L ? L.y : p.def.y;
      const simPrev = !!L && L.px0 !== undefined && L.py !== undefined;
      if (simPrev) {
        p.ax0 = L!.px0!;
        p.ay = L!.py!;
        p.bx0 = x0;
        p.by = y;
      } else if (newTick) {
        p.ax0 = p.bx0;
        p.ay = p.by;
        p.bx0 = x0;
        p.by = y;
      }
      if (Math.abs(p.bx0 - p.ax0) > 2 || Math.abs(p.by - p.ay) > 2) {
        p.ax0 = p.bx0;
        p.ay = p.by;
      }
      const ix = p.ax0 + (p.bx0 - p.ax0) * alpha;
      const iy = p.ay + (p.by - p.ay) * alpha;
      if ((L && L.support && L.support !== p.support) || this.backdrop) {
        if (this.supportKey(p, L) !== p.supKey) this.buildSupport(p, L);
      }
      const vis = ix + p.w > camL - 1 && ix < camR + 1;
      p.c.visible = vis;
      if (p.sup) p.sup.visible = vis && p.support !== 'float';
      const state = (L && L.state) || 'idle';
      if (state !== p.state) {
        p.state = state;
        p.st = 0;
      } else p.st += dt;
      if (!vis) continue;
      let shake = 0;
      let frame = 0;
      let squashY = 1;
      let a = 1;
      let fall = 0;
      if (p.def.kind === 'bouncer') {
        if (state === 'squash') {
          if (p.st < 0.08) {
            frame = 1;
            squashY = 0.72;
          } else if (p.st < 0.22) {
            frame = 2;
            squashY = 1.12;
          }
        }
      } else if (p.def.kind === 'crumble') {
        if (state === 'shake') {
          frame = 1;
          shake = Math.sin(this.time * 70 + i) * 0.035;
        } else if (state === 'fallen') {
          frame = 1;
          const t = p.st;
          fall = simPrev ? 0 : 0.5 * 26 * t * t;
          a = Math.max(0, 1 - t / (simPrev ? 0.9 : 0.55));
        } else if (p.st < 0.35 && p.alpha < 1) {
          a = p.st / 0.35;
        }
      }
      if (p.support === 'float') {
        let ridden = false;
        for (let r = 0; r < this.nRiders; r++) {
          const rx = this.riders[r * 2];
          const ry = this.riders[r * 2 + 1];
          if (rx >= ix - 0.05 && rx <= ix + p.w + 0.05 && Math.abs(ry - iy) < 0.12) ridden = true;
        }
        p.dip += ((ridden ? DIP : 0) - p.dip) * Math.min(1, dt * 10);
        p.bob = Math.sin((this.time * Math.PI * 2) / BOB_T + i * 1.7) * BOB_A;
        fall -= p.bob - p.dip;
      }
      p.alpha = a;
      p.c.x = ix + shake;
      p.c.y = -(iy - fall);
      if (p.sup && p.def.kind === 'moving') {
        p.sup.x = ix;
        p.sup.y = -iy;
      }
      p.c.alpha = a;
      p.c.visible = a > 0.01;
      if (p.frames.length) {
        const f = Math.min(frame, p.frames.length - 1);
        if (f !== p.frame) {
          for (const s of p.frames[p.frame]) s.visible = false;
          for (const s of p.frames[f]) s.visible = true;
          p.frame = f;
        }
        p.content.scale.y = p.frames.length === 1 ? squashY : 1;
      } else if (p.fallback) {
        p.content.scale.y = squashY;
        if (p.def.kind === 'crumble') p.fallback.tint = frame === 1 ? 0xd8c8b8 : 0xffffff;
      }
    }
  }

  surface(x: number, y: number, live: GeoLive[] | null, edge = EDGE): number {
    let best = -3;
    for (const g of this.ground) if (x >= g.x0 && x <= g.x1) {
      best = 0;
      break;
    }
    if (best < 0 && this.isWater(x)) best = WATER_Y;
    for (let i = 0; i < this.defs.length; i++) {
      const d = this.defs[i];
      const L = live ? live[i] : null;
      if (L && (L.state === 'fallen' || L.on === false)) continue;
      const x0 = L ? L.x0 : d.x0;
      const x1 = L ? L.x1 : d.x1;
      const top = L ? L.y : d.y;
      if (x >= x0 - edge && x <= x1 + edge && top <= y + 0.05 && top > best) best = top;
    }
    return best;
  }

  surfaceSpan(x: number, y: number, live: GeoLive[] | null): { y: number; x0: number; x1: number } | null {
    let best = -3;
    let x0 = 0;
    let x1 = 0;
    for (let i = 0; i < this.ground.length; i++) {
      const g = this.ground[i];
      if (x < g.x0 || x > g.x1) continue;
      best = 0;
      x0 = g.x0;
      x1 = g.x1;
      for (let j = i - 1; j >= 0 && Math.abs(this.ground[j].x1 - x0) < 0.02; j--) x0 = this.ground[j].x0;
      for (let j = i + 1; j < this.ground.length && Math.abs(this.ground[j].x0 - x1) < 0.02; j++) x1 = this.ground[j].x1;
      break;
    }
    for (let i = 0; i < this.defs.length; i++) {
      const d = this.defs[i];
      const L = live ? live[i] : null;
      if (L && (L.state === 'fallen' || L.on === false)) continue;
      const px0 = L ? L.x0 : d.x0;
      const px1 = L ? L.x1 : d.x1;
      const top = L ? L.y : d.y;
      if (x >= px0 && x <= px1 && top <= y + 0.05 && top > best) {
        best = top;
        x0 = px0;
        x1 = px1;
      }
    }
    if (best <= -3 + 1e-6) return null;
    if (best === 0 && this.isWater(x)) return null;
    return { y: best, x0, x1 };
  }

  isWater(x: number): boolean {
    for (const w of this.waterSpans) if (x >= w.x0 && x <= w.x1) return true;
    return false;
  }

  pieceAt(x: number, y: number, kind: string, live: GeoLive[] | null): number {
    for (let i = 0; i < this.defs.length; i++) {
      const d = this.defs[i];
      if (d.kind !== kind) continue;
      const L = live ? live[i] : null;
      const x0 = L ? L.x0 : d.x0;
      const x1 = L ? L.x1 : d.x1;
      const top = L ? L.y : d.y;
      if (x >= x0 - 0.4 && x <= x1 + 0.4 && Math.abs(top - y) < 0.6) return i;
    }
    return -1;
  }
}

function mix(a: number, b: number, k: number): number {
  const r = ((a >> 16) & 255) + ((((b >> 16) & 255) - ((a >> 16) & 255)) * k);
  const g = ((a >> 8) & 255) + ((((b >> 8) & 255) - ((a >> 8) & 255)) * k);
  const bl = (a & 255) + (((b & 255) - (a & 255)) * k);
  return (Math.round(r) << 16) | (Math.round(g) << 8) | Math.round(bl);
}

type Style = 'plank' | 'log' | 'shelf' | 'raft' | 'stone' | 'slab' | 'earth' | 'canvas' | 'iron';

function styleOf(d: GeoDef): Style {
  const a = d.art;
  if (d.kind === 'bouncer' || a.startsWith('bouncer.')) return 'canvas';
  if (a.includes('bough') || a === 'block.log') return 'log';
  if (a.includes('fungus')) return 'shelf';
  if (a.includes('raft')) return 'raft';
  if (a.includes('terrace')) return 'earth';
  if (a.includes('gantry') || a.includes('lift')) return 'iron';
  if (a.includes('slab') || a.includes('stair') || a.includes('ledge')) return 'slab';
  if (a.startsWith('block.')) return 'stone';
  return 'plank';
}

function drawFallback(g: Graphics, d: GeoDef, w: number, h: number): void {
  const style = styleOf(d);
  const ink = { width: 0.04, color: INK, alignment: 0.5 } as const;
  const seed = hash(d.id + d.art);
  if (style === 'plank' || style === 'iron') {
    const th = 0.28;
    const wood = style === 'iron' ? 0x5e6670 : 0x8e6542;
    const dark = style === 'iron' ? 0x3a4048 : 0x5e3f2a;
    const light = style === 'iron' ? 0xb8c0c4 : 0xdcb47e;
    const nPost = Math.max(2, Math.round(w / 2.4) + 1);
    for (let i = 0; i < nPost; i++) {
      const x = 0.25 + ((w - 0.5) * i) / (nPost - 1);
      g.rect(x - 0.06, th - 0.02, 0.12, 0.42).fill(dark).stroke(ink);
      g.moveTo(x, th + 0.36).lineTo(x + (i < nPost - 1 ? 0.35 : -0.35), th + 0.02).stroke({ width: 0.06, color: dark });
    }
    g.roundRect(0, 0, w, th, 0.04).fill(wood).stroke(ink);
    g.rect(0.02, 0.02, w - 0.04, 0.07).fill(light);
    g.rect(0.02, th - 0.07, w - 0.04, 0.05).fill(dark);
    const seam = style === 'iron' ? 0.7 : 0.85;
    for (let x = seam + seed * 0.3; x < w - 0.2; x += seam) {
      g.moveTo(x, 0.04).lineTo(x, th - 0.03).stroke({ width: 0.025, color: dark });
      g.circle(x - 0.08, 0.15, 0.022).fill(style === 'iron' ? 0xd8dcd8 : 0x3a2a20);
    }
  } else if (style === 'log') {
    const th = d.kind === 'solid' ? Math.max(0.4, h) : 0.42;
    g.roundRect(0, 0, w, th, th * 0.45).fill(0x6e4a32).stroke(ink);
    g.roundRect(0.05, 0.02, w - 0.1, th * 0.28, th * 0.14).fill(0x8aa452);
    g.rect(0.12, th * 0.32, w - 0.24, 0.035).fill(0x4e3424);
    g.rect(0.2, th * 0.6, w - 0.5, 0.03).fill(0x4e3424);
    g.ellipse(w - 0.06, th / 2, th * 0.2, th * 0.45).fill(0xc89a68).stroke(ink);
    g.ellipse(w - 0.06, th / 2, th * 0.09, th * 0.22).stroke({ width: 0.02, color: 0x8a6040 });
    if (d.kind === 'solid' && h > th) g.rect(0.1, th, w - 0.2, h - th).fill(0x4e3424);
  } else if (style === 'shelf') {
    g.moveTo(0, 0)
      .lineTo(w, 0)
      .quadraticCurveTo(w * 0.85, 0.55, w * 0.5, 0.6)
      .quadraticCurveTo(w * 0.12, 0.55, 0, 0)
      .fill(0xc69a64)
      .stroke(ink);
    g.rect(0.04, 0.0, w - 0.08, 0.07).fill(0xf0d6a0);
    for (let i = 1; i < 4; i++) g.moveTo(w * 0.15, 0.1 * i + 0.05).quadraticCurveTo(w * 0.5, 0.12 * i + 0.12, w * 0.85, 0.1 * i + 0.05).stroke({ width: 0.02, color: 0x9a6e44 });
  } else if (style === 'raft') {
    const r = 0.17;
    const n = Math.max(2, Math.round(w / (r * 2)));
    const step = w / n;
    for (let i = 0; i < n; i++) {
      g.roundRect(i * step, 0, step + 0.01, r * 2.1, r).fill(i % 2 ? 0x7a5638 : 0x86603e).stroke(ink);
      g.rect(i * step + 0.04, 0.03, step - 0.08, 0.06).fill(0xcfa676);
    }
    g.rect(0.15, r * 0.9, w - 0.3, 0.06).fill(0xb8a070).stroke({ width: 0.02, color: INK });
  } else if (style === 'stone' || style === 'slab') {
    const th = d.kind === 'solid' ? h : 0.36;
    const base = style === 'slab' ? 0x9a9286 : 0x8a8276;
    g.rect(0, 0, w, th).fill(base).stroke(ink);
    const course = 0.42;
    for (let y = course, row = 0; y < th - 0.05; y += course, row++) {
      g.moveTo(0.02, y).lineTo(w - 0.02, y).stroke({ width: 0.03, color: 0x5e584e });
      const off = (row % 2) * 0.35 + seed * 0.3;
      for (let x = 0.35 + off; x < w - 0.1; x += 0.75) g.moveTo(x, y).lineTo(x, Math.min(th, y + course)).stroke({ width: 0.025, color: 0x5e584e });
    }
    g.rect(0.02, 0.02, w - 0.04, 0.08).fill(0xe2dacb);
    g.rect(0.02, 0.1, 0.06, Math.max(0, th - 0.14)).fill({ color: 0xc8c0b0, alpha: 0.5 });
    g.rect(w - 0.1, 0.1, 0.08, Math.max(0, th - 0.14)).fill({ color: 0x4a443c, alpha: 0.45 });
    if (style === 'slab' && d.kind === 'crumble') {
      g.moveTo(w * 0.35, 0).lineTo(w * 0.42, th * 0.5).lineTo(w * 0.38, th).stroke({ width: 0.025, color: 0x4a443c });
      g.moveTo(w * 0.7, 0).lineTo(w * 0.64, th * 0.6).stroke({ width: 0.025, color: 0x4a443c });
    }
    if (d.art.includes('fortwall') && h > 2.5) {
      const gw = Math.min(w * 0.6, 1.3);
      const gx = (w - gw) / 2;
      g.roundRect(gx, h - 2.1, gw, 2.1, 0.5).fill(0x4e3a2a).stroke(ink);
      for (let x = gx + 0.22; x < gx + gw - 0.1; x += 0.26) g.moveTo(x, h - 1.9).lineTo(x, h).stroke({ width: 0.03, color: 0x2e2018 });
    }
  } else if (style === 'earth') {
    const th = Math.max(0.3, h);
    g.rect(0, 0, w, th).fill(0x8c6a48).stroke(ink);
    for (let i = 0; i < w * 2; i++) {
      const x = ((i * 0.618 + seed) % 1) * w;
      const y = 0.3 + ((i * 0.37 + seed) % 1) * Math.max(0.1, th - 0.4);
      g.ellipse(x, y, 0.09, 0.05).fill(0x6e5038);
    }
    g.roundRect(-0.03, -0.04, w + 0.06, 0.2, 0.08).fill(0x7e9c48).stroke(ink);
    g.rect(0.03, -0.02, w - 0.06, 0.05).fill(0xb8cc78);
  } else {
    const th = 0.5;
    g.rect(0.05, 0.1, 0.12, 0.9).fill(0x5e3f2a).stroke(ink);
    g.rect(w - 0.17, 0.1, 0.12, 0.9).fill(0x5e3f2a).stroke(ink);
    g.moveTo(0, 0.12).quadraticCurveTo(w / 2, -0.12, w, 0.12).lineTo(w, th).quadraticCurveTo(w / 2, th - 0.18, 0, th).closePath().fill(0xc8b07e).stroke(ink);
    for (let x = 0.35; x < w - 0.2; x += 0.55) g.moveTo(x, 0.05).lineTo(x, th - 0.08).stroke({ width: 0.05, color: 0xa8865a });
    g.moveTo(0.05, 0.06).quadraticCurveTo(w / 2, -0.14, w - 0.05, 0.06).stroke({ width: 0.06, color: 0xf4e4bc });
  }
}
