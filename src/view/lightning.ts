import { Container, Graphics, Sprite, type Texture } from 'pixi.js';
import type { Anim, Atlas } from './atlas';

export interface Arc {
  pts: [number, number][];
  t: number;
  seed: number;
}

interface Piece {
  t: Texture;
  ax: number;
  ay: number;
  k: number;
  len: number;
}

const GLOW = 0x9a7cff;
const GLOW2 = 0x7fd8ff;
const SPLIT = 4;
const MAX_SPR = 96;

function rng(seed: number): () => number {
  let s = seed >>> 0 || 1;
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export class Lightning {
  readonly root = new Container();
  private readonly g = new Graphics();
  private readonly glowSpr: Sprite[] = [];
  private readonly coreSpr: Sprite[] = [];
  private readonly pieces: Piece[] = [];
  private nUsed = 0;
  private seen: number[] = [];
  readonly fresh: Arc[] = [];

  constructor(atlas: Atlas) {
    this.g.blendMode = 'add';
    this.root.addChild(this.g);
    const add = (a: Anim | undefined, i: number): void => {
      if (!a) return;
      const len = Array.isArray(a.meta.len) ? Number((a.meta.len as number[])[i]) : Number(a.meta.len);
      this.pieces.push({ t: a.frames[i], ax: a.ax[i], ay: a.ay[i], k: a.scale, len: len > 0 ? len : 3.5 });
    };
    for (const k of ['fx.bolt_fork_a', 'fx.bolt_fork_b', 'fx.bolt_fork_c']) add(atlas.get(k), 0);
    if (!this.pieces.length) {
      const a = atlas.get('fx.bolt_fork');
      if (a) for (let i = 0; i < a.n; i++) add(a, i);
    }
    if (this.pieces.length) {
      for (let i = 0; i < MAX_SPR; i++) {
        const gl = new Sprite();
        gl.blendMode = 'add';
        gl.visible = false;
        gl.tint = GLOW;
        const co = new Sprite();
        co.blendMode = 'add';
        co.visible = false;
        this.glowSpr.push(gl);
        this.coreSpr.push(co);
      }
      this.root.addChild(...this.glowSpr, ...this.coreSpr);
    }
  }

  draw(arcs: readonly Arc[] | undefined, frame: number, ppu: number): void {
    this.fresh.length = 0;
    this.g.clear();
    this.nUsed = 0;
    const list = Array.isArray(arcs) ? arcs : [];
    const seen: number[] = [];
    const step = Math.floor(frame / 2);
    for (const arc of list) {
      if (!arc || !Array.isArray(arc.pts) || arc.pts.length < 2) continue;
      seen.push(arc.seed);
      if (!this.seen.includes(arc.seed)) this.fresh.push(arc);
      const r = rng((arc.seed * 7919) ^ (step * 104729));
      const alpha = step % 2 === 0 ? 1 : 0.8;
      if (this.pieces.length) this.drawPainted(arc, r, alpha);
      else this.drawLines(arc, r, alpha, ppu);
    }
    this.seen = seen;
    for (let i = this.nUsed; i < this.glowSpr.length; i++) {
      if (!this.glowSpr[i].visible) break;
      this.glowSpr[i].visible = false;
      this.coreSpr[i].visible = false;
    }
  }

  clear(): void {
    this.draw([], 0, 48);
    this.seen = [];
  }

  private drawPainted(arc: Arc, r: () => number, alpha: number): void {
    const pts = arc.pts;
    const links: [number, number, number, number, number][] = [];
    for (let i = 0; i + 1 < pts.length; i++) {
      const [x0, y0] = pts[i];
      const [x1, y1] = pts[i + 1];
      const h = i === 0 ? 1 : 0.8;
      const d = Math.hypot(x1 - x0, y1 - y0);
      if (d > SPLIT) {
        const nx = -(y1 - y0) / d;
        const ny = (x1 - x0) / d;
        const j = (r() - 0.5) * d * 0.22;
        const mx = (x0 + x1) / 2 + nx * j;
        const my = (y0 + y1) / 2 + ny * j;
        links.push([x0, y0, mx, my, h], [mx, my, x1, y1, h]);
      } else links.push([x0, y0, x1, y1, h]);
    }
    for (const [x0, y0, x1, y1, h] of links) this.piece(x0, y0, x1, y1, h, r, alpha);
    const nf = 1 + (r() < 0.5 ? 1 : 0);
    for (let f = 0; f < nf && links.length; f++) {
      const [x0, y0, x1, y1] = links[Math.floor(r() * links.length)];
      const t = 0.3 + r() * 0.4;
      const sx = x0 + (x1 - x0) * t;
      const sy = y0 + (y1 - y0) * t;
      const ang = Math.atan2(y1 - y0, x1 - x0) + (r() < 0.5 ? -1 : 1) * (0.5 + r() * 0.5);
      const l = 3.5 * 0.4 * (0.6 + r() * 0.5);
      this.piece(sx, sy, sx + Math.cos(ang) * l, sy + Math.sin(ang) * l, 0.4, r, alpha * 0.85);
    }
  }

  private piece(x0: number, y0: number, x1: number, y1: number, h: number, r: () => number, alpha: number): void {
    if (this.nUsed >= this.glowSpr.length) return;
    const p = this.pieces[Math.floor(r() * this.pieces.length)];
    const d = Math.hypot(x1 - x0, y1 - y0);
    if (d < 0.05) return;
    const ang = Math.atan2(y1 - y0, x1 - x0);
    const sx = (d / p.len) * p.k;
    const sy = p.k * h * (r() < 0.5 ? -1 : 1);
    const gl = this.glowSpr[this.nUsed];
    const co = this.coreSpr[this.nUsed];
    this.nUsed++;
    for (const s of [gl, co]) {
      s.texture = p.t;
      s.anchor.set(p.ax, p.ay);
      s.x = x0;
      s.y = -y0;
      s.rotation = -ang;
      s.visible = true;
    }
    co.scale.set(sx, sy);
    co.alpha = alpha;
    gl.scale.set(sx * 1.02, sy * 1.7);
    gl.alpha = 0.4 * alpha;
  }

  private drawLines(arc: Arc, r: () => number, alpha: number, ppu: number): void {
    const g = this.g;
    const pts = arc.pts;
    const paths: number[][] = [];
    for (let i = 0; i + 1 < pts.length; i++) {
      const path = this.jag(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], r, 4);
      paths.push(path);
    }
    const nf = 1 + Math.floor(r() * 3);
    for (let f = 0; f < nf && paths.length; f++) {
      const p = paths[Math.floor(r() * paths.length)];
      const k = 2 * (1 + Math.floor(r() * (p.length / 2 - 2)));
      const sx = p[k];
      const sy = p[k + 1];
      const ang = Math.atan2(p[p.length - 1] - p[1], p[p.length - 2] - p[0]) + (r() < 0.5 ? -1 : 1) * (0.5 + r() * 0.6);
      const l = 0.6 + r() * 0.8;
      paths.push(this.jag(sx, sy, sx + Math.cos(ang) * l, sy + Math.sin(ang) * l, r, 3));
    }
    const pass = (width: number, color: number, a: number): void => {
      for (const p of paths) {
        g.moveTo(p[0], -p[1]);
        for (let i = 2; i < p.length; i += 2) g.lineTo(p[i], -p[i + 1]);
      }
      g.stroke({ width, color, alpha: a * alpha, join: 'round', cap: 'round' });
    };
    pass(0.42, GLOW, 0.28);
    pass(0.2, GLOW2, 0.45);
    pass(3 / Math.max(1, ppu), 0xffffff, 1);
  }

  private jag(x0: number, y0: number, x1: number, y1: number, r: () => number, depth: number): number[] {
    let pts = [x0, y0, x1, y1];
    let amp = Math.hypot(x1 - x0, y1 - y0) * 0.18;
    for (let d = 0; d < depth; d++) {
      const out: number[] = [pts[0], pts[1]];
      for (let i = 0; i + 2 < pts.length; i += 2) {
        const ax = pts[i];
        const ay = pts[i + 1];
        const bx = pts[i + 2];
        const by = pts[i + 3];
        const l = Math.hypot(bx - ax, by - ay) || 1;
        const j = (r() - 0.5) * 2 * amp;
        out.push((ax + bx) / 2 - ((by - ay) / l) * j, (ay + by) / 2 + ((bx - ax) / l) * j, bx, by);
      }
      pts = out;
      amp *= 0.55;
    }
    return pts;
  }
}
