import { Container, Graphics, Rectangle, Sprite, Texture } from 'pixi.js';
import { L3 } from '../../data/level3';
import { BG, layoutRows } from '../dressing';
import type { L3Host } from './host';
import { clamp } from './util';

interface Cut {
  s: Sprite;
  own: Texture | null;
}

const SHIP = 'l3_warship';
const DECK = 'l3_deck';
const SEA = 'l3_sea';
const RAIL = 0.72;
const PLAIN_TOP = 0.33;
const PLAIN_BOTTOM = 0.72;
const HULL_ROW = 40 / 321;
const FADE = 4;

function cut(parent: Container): Cut {
  const s = new Sprite(Texture.EMPTY);
  s.visible = false;
  parent.addChild(s);
  return { s, own: null };
}

function place(c: Cut, t: Texture, fx: number, fy: number, fw: number, fh: number, x: number, top: number, w: number, h: number, alpha: number): void {
  if (alpha <= 0.003 || fw < 1 || fh < 1 || w <= 0 || h <= 0) {
    c.s.visible = false;
    return;
  }
  const X = t.frame.x + fx;
  const Y = t.frame.y + fy;
  let own = c.own;
  if (!own || own.source !== t.source) {
    own?.destroy(false);
    own = new Texture({ source: t.source, frame: new Rectangle(X, Y, fw, fh), dynamic: true });
    c.own = own;
  } else {
    const f = own.frame;
    if (f.x !== X || f.y !== Y || f.width !== fw || f.height !== fh) {
      f.x = X;
      f.y = Y;
      f.width = fw;
      f.height = fh;
      own.update();
    }
  }
  if (c.s.texture !== own) c.s.texture = own;
  c.s.x = x;
  c.s.y = -top;
  c.s.width = w;
  c.s.height = h;
  c.s.alpha = alpha;
  c.s.visible = true;
}

function drop(c: Cut): void {
  c.s.visible = false;
  c.s.texture = Texture.EMPTY;
  c.own?.destroy(false);
  c.own = null;
}

export class SternView {
  readonly root = new Container();
  private readonly fill = new Container();
  private readonly seaCuts: Cut[] = [];
  private readonly copy: Cut;
  private readonly stern: Cut;
  private readonly skirt: Cut;
  private readonly hull: Cut[] = [];
  private readonly edge = new Graphics();
  private readonly hidden: number[] = [];
  private readonly cx: number;
  private readonly z1: number;
  private readonly i3C: number;
  private readonly ok: boolean;
  private asked = false;
  private live = false;

  constructor(
    private readonly h: L3Host,
    zone: { x0: number; x1: number } | null,
  ) {
    h.lane.addChildAt(this.root, h.lane.getChildIndex(h.below));
    this.root.addChild(this.fill);
    for (let i = 0; i < 3; i++) this.seaCuts.push(cut(this.fill));
    this.copy = cut(this.root);
    this.stern = cut(this.root);
    this.skirt = cut(this.root);
    for (let i = 0; i < 2; i++) this.hull.push(cut(this.root));
    this.root.addChild(this.edge);
    const row = layoutRows(SHIP).find((r) => r.arrive);
    this.z1 = zone ? zone.x1 : NaN;
    this.cx = this.z1 + (row?.arrive?.dx ?? 9);
    this.i3C = h.level.zones.findIndex((z) => z.id === '3C');
    this.ok = !!zone && !!BG[SHIP] && !!BG[DECK] && this.i3C >= 0;
    h.geo.defs.forEach((d, i) => {
      if (d.art === 'none' && d.kind === 'solid' && d.x0 >= L3.afterDeck.x0 - 0.5 && d.x1 <= L3.afterDeck.x1 + 0.5) this.hidden.push(i);
    });
  }

  update(camC: number, camL: number, camR: number, pinned: boolean): void {
    const z1 = this.z1;
    const active = this.ok && camC > z1 - 41 && camC < z1 + 30 && camL < this.cx + 14;
    const ts = active ? this.h.parallax.picture(SHIP) : null;
    const td = active ? this.h.parallax.picture(DECK) : null;
    if (!ts || !td) {
      if (active && !ts && !this.asked) {
        this.asked = true;
        void this.h.parallax.ensure(z1 - 1);
      }
      if (this.live) this.release();
      return;
    }
    this.live = true;
    const ws = this.h.sea.on ? clamp(-this.h.sea.line / 0.3, 0, 1) : this.weights();
    const meta = BG[SHIP];
    const dm = BG[DECK];
    const ad = L3.afterDeck;
    const W = ts.frame.width;
    const H = ts.frame.height;
    const pu = H / meta.units;
    const left0 = this.cx - W / pu / 2;
    const top0 = meta.base + meta.units;
    const px = (x: number): number => clamp(Math.round((x - left0) * pu), 0, W);
    const row = (y: number): number => clamp(Math.round((top0 - y) * pu), 0, H);
    const wx = (p: number): number => left0 + p / pu;
    const wy = (r: number): number => top0 - r / pu;
    const deckTop = dm.base + dm.units;
    const hullTop = deckTop - HULL_ROW * dm.units;
    const sternMeta = (meta as unknown as { stern?: number }).stern;
    const sternX = this.cx + (typeof sternMeta === 'number' ? sternMeta : -13) + 0.03;
    const xb = px(ad.x1 + 0.04);
    const copyA = pinned ? 0 : camC > z1 ? clamp((z1 + FADE - camC) / FADE, 0, 1) : 0;
    const r0 = row(ad.y + RAIL);
    const rd = row(deckTop);
    place(this.copy, ts, 0, 0, W, rd, wx(0), wy(0), W / pu, rd / pu, copyA);
    place(this.stern, ts, 0, r0, xb, H - r0, wx(0), wy(r0), xb / pu, (H - r0) / pu, 1);
    const sa = row(ad.y - PLAIN_TOP);
    const sb = row(ad.y - PLAIN_BOTTOM);
    place(this.skirt, ts, 0, sa, xb, sb - sa, wx(0), wy(sa), xb / pu, wy(sa) - hullTop + 0.02, ws);
    const DW = td.frame.width;
    const DH = td.frame.height;
    const wU = (dm.units * DW) / DH;
    const hr = Math.round(HULL_ROW * DH);
    const a = sternX;
    const b = wx(xb);
    let n = 0;
    for (let k = Math.floor(a / wU); k * wU < b && n < this.hull.length; k++) {
      const t0 = k * wU;
      const x0 = Math.max(a, t0);
      const x1 = Math.min(b, t0 + wU);
      if (x1 <= x0) continue;
      const p0 = clamp(Math.round(((x0 - t0) / wU) * DW), 0, DW - 1);
      const p1 = clamp(Math.round(((x1 - t0) / wU) * DW), p0 + 1, DW);
      place(this.hull[n++], td, p0, hr, p1 - p0, DH - hr, x0, hullTop, x1 - x0, dm.units * (1 - hr / DH), ws);
    }
    for (let i = n; i < this.hull.length; i++) this.hull[i].s.visible = false;
    const g = this.edge;
    g.clear();
    if (ws > 0.01) g.rect(sternX - 0.02, -hullTop, 0.04, hullTop - dm.base).fill({ color: 0x120c0a, alpha: 0.85 * ws });
    const face = ws * (1 - copyA) * (pinned ? 0 : 1);
    if (face > 0.01) g.rect(b - 0.02, -ad.y, 0.045, ad.y - hullTop).fill({ color: 0x120c0a, alpha: 0.8 * face });
    this.seaFill(camL, sternX + 0.3);
    for (const i of this.hidden) {
      const c = this.h.geo.root.children[i];
      if (c) c.visible = false;
    }
  }

  private weights(): number {
    const w = this.h.parallax.weights;
    let t = 0;
    for (let i = 0; i < w.length; i++) t += w[i];
    return t > 0 ? clamp((w[this.i3C] ?? 0) / t, 0, 1) : 0;
  }

  private seaFill(camL: number, xr: number): void {
    const sea = this.h.sea;
    const t = sea.on ? this.h.parallax.picture(SEA) : null;
    const m = BG[SEA];
    const gap = sea.backLine - sea.line;
    const lane = this.h.lane;
    this.fill.pivot.copyFrom(lane.pivot);
    this.fill.position.copyFrom(lane.pivot);
    this.fill.rotation = -lane.rotation;
    let n = 0;
    if (t && m && gap > 0.01) {
      const W = t.frame.width;
      const H = t.frame.height;
      const wU = (m.units * m.w) / m.h;
      const a = camL - 1.5;
      for (let k = Math.floor(a / wU); k * wU < xr && n < this.seaCuts.length; k++) {
        const t0 = k * wU;
        const x0 = Math.max(a, t0);
        const x1 = Math.min(xr, t0 + wU);
        if (x1 <= x0) continue;
        const p0 = clamp(Math.round(((x0 - t0) / wU) * W), 0, W - 1);
        const p1 = clamp(Math.round(((x1 - t0) / wU) * W), p0 + 1, W);
        place(this.seaCuts[n++], t, p0, 0, p1 - p0, H, x0, sea.backLine, x1 - x0, m.units, 1);
      }
    }
    for (let i = n; i < this.seaCuts.length; i++) this.seaCuts[i].s.visible = false;
  }

  private release(): void {
    this.live = false;
    for (const c of [this.copy, this.stern, this.skirt, ...this.hull, ...this.seaCuts]) drop(c);
    this.edge.clear();
  }

  reset(): void {
    this.asked = false;
  }

  destroy(): void {
    this.release();
    this.root.destroy({ children: true });
  }
}
