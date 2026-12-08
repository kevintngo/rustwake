import { Container, Graphics, Sprite } from 'pixi.js';
import { STORM } from '../../sim/l3/defs';
import type { LivePlate, Rod, Strike } from '../../sim/l3/types';
import type { Anim } from '../atlas';
import type { Frame, L3Host } from './host';
import { clamp, loopIndex, setFrame, sprite } from './util';

export interface Puddle {
  s: Sprite;
  x: number;
  y: number;
  w: number;
  dry: Anim;
  live: Anim | undefined;
}

interface ColSprites {
  c: Container;
  body: Sprite;
  l: Sprite;
  r: Sprite;
}

interface RodSprites {
  s: Sprite;
  shadow: Sprite;
}

export class StormView {
  private readonly seen = new Map<number, number>();
  private readonly hotT = new Map<number, number>();
  private readonly arcs: Sprite[] = [];
  private readonly arcLayer = new Container();
  private readonly cols: ColSprites[] = [];
  private readonly colLayer = new Container();
  private readonly rods: RodSprites[] = [];
  private readonly rodLayer = new Container();
  private readonly follow: Sprite[] = [];
  private readonly crackle = new Graphics();
  private crackleT = 0;
  private puddles: Puddle[] = [];
  private lastFlash = 0;
  private landed = false;
  private quiet = 0;
  private time = 0;
  private boltNext = 3;
  readonly tileU: number;

  constructor(private readonly h: L3Host) {
    const arc = h.atlas.get('fx.plate_arc');
    this.tileU = typeof arc?.meta.tileU === 'number' ? arc.meta.tileU : 1.163;
    h.below.parent?.addChildAt(this.arcLayer, h.below.parent.getChildIndex(h.below) + 1);
    this.rodLayer.label = 'l3view';
    h.back.addChild(this.rodLayer);
    h.above.addChildAt(this.colLayer, 0);
    this.crackle.blendMode = 'add';
    h.above.addChild(this.crackle);
  }

  setPuddles(list: Puddle[]): void {
    this.puddles = list;
  }

  private rod(i: number): RodSprites {
    let r = this.rods[i];
    if (r) return r;
    const s = sprite(this.h.atlas.get('prop.rod'), 0, this.rodLayer);
    const shadow = new Sprite(this.h.tex.shadow);
    shadow.anchor.set(0.5);
    shadow.visible = false;
    this.h.shadows.addChild(shadow);
    r = { s, shadow };
    this.rods[i] = r;
    return r;
  }

  update(strikes: readonly Strike[], plates: readonly LivePlate[], rods: readonly Rod[], flash: number, flight: boolean, f: Frame): void {
    this.time += f.dt;
    this.landed = false;
    this.strikes(strikes, flight, f);
    this.plates(plates, f);
    this.drawRods(rods, f);
    if (flash > this.lastFlash + 0.15 && !this.landed) this.h.bolt(clamp(flash, 0.3, 1));
    if (flash > 0.05 || this.landed) this.quiet = 4;
    this.lastFlash = flash;
    if (this.seen.size > 64)
      for (const [id] of this.seen)
        if (!strikes.some((s) => s.id === id && s.active)) {
          this.seen.delete(id);
          this.hotT.delete(id);
        }
  }

  ambient(f: Frame, on: boolean): void {
    if (f.dt <= 0) return;
    this.quiet -= f.dt;
    if (!on) return;
    this.boltNext -= f.dt;
    if (this.quiet > 0) this.boltNext = Math.max(this.boltNext, 2);
    if (this.boltNext <= 0) {
      this.boltNext = 7 + Math.random() * 7;
      this.h.bolt(0.45 + Math.random() * 0.25);
    }
  }

  private strikes(list: readonly Strike[], flight: boolean, f: Frame): void {
    let n = 0;
    let nf = 0;
    this.crackleT -= f.dt;
    const redraw = this.crackleT <= 0;
    if (redraw) {
      this.crackleT = 1 / 20;
      this.crackle.clear();
    }
    for (const s of list) {
      if (!s.active) continue;
      const gy = typeof s.gy === 'number' && Number.isFinite(s.gy) ? s.gy : s.y;
      const col = s.col ?? flight;
      if (s.target === 'hero' && !col) {
        if (s.warn > 0) {
          if (!this.seen.has(s.id)) this.seen.set(s.id, s.warn);
          const hx = this.h.hero.x;
          const hy = -this.h.hero.y + 1.55;
          const k = 1 - clamp(s.warn / STORM.warn, 0, 1);
          const r = this.ring(nf++);
          r.visible = true;
          r.x = hx;
          r.y = -hy;
          r.width = r.height = 1.5 - 0.45 * k;
          r.alpha = (0.55 + 0.45 * Math.abs(Math.sin(this.time * (14 + k * 30)))) * 0.85;
          if (redraw) this.sparkRing(hx, hy, 0.7 - 0.2 * k);
          continue;
        }
        if ((this.seen.get(s.id) ?? 1) > 0) {
          this.seen.set(s.id, 0);
          this.hotT.set(s.id, this.time);
          this.landed = true;
          this.h.strike(s.x, s.y, 0.05, s.live > 0 ? s.live : 1.5);
        }
        continue;
      }
      if (!this.seen.has(s.id) && (!col || s.warn <= 0)) {
        this.seen.set(s.id, s.warn);
        this.hotT.set(s.id, this.time);
        this.h.strike(s.x, col ? gy : s.y, col ? 0.05 : Math.max(0.05, s.warn), col ? 0.3 : s.live > 0 ? s.live : 1.5);
        if (s.warn <= 0) this.landed = true;
      } else if (s.warn <= 0 && (this.seen.get(s.id) ?? 0) > 0) {
        this.seen.set(s.id, 0);
        this.landed = true;
      }
      if (!col) continue;
      const since = s.warn > 0 ? 0 : this.time - (this.hotT.get(s.id) ?? this.time);
      if (s.warn <= 0 && since > 0.4) continue;
      const c = this.col(n++);
      const k = s.warn > 0 ? 1 - clamp(s.warn / STORM.warn, 0, 1) : 1;
      const hot = s.warn <= 0;
      const fade = hot ? 1 - since / 0.4 : 1;
      const top = f.camT + 1;
      const half = STORM.colHalf;
      const pm = 0.5 + 0.5 * Math.sin(this.time * (10 + 22 * k));
      c.c.visible = true;
      c.c.x = s.x;
      c.c.y = -top;
      const hgt = Math.max(0.5, top - gy);
      c.body.width = half * 2;
      c.body.height = hgt;
      c.body.x = -half;
      c.body.alpha = hot ? 0.4 * fade : 0.07 + 0.16 * k + 0.05 * pm;
      for (const e of [c.l, c.r]) {
        e.height = hgt;
        e.width = 0.08;
        e.alpha = hot ? 0.9 * fade : 0.35 + 0.55 * pm * (0.4 + 0.6 * k);
      }
      c.l.x = -half;
      c.r.x = half;
    }
    for (let i = n; i < this.cols.length; i++) this.cols[i].c.visible = false;
    for (let i = nf; i < this.follow.length; i++) this.follow[i].visible = false;
  }

  private ring(i: number): Sprite {
    let r = this.follow[i];
    if (r) return r;
    r = new Sprite(this.h.tex.ring);
    r.anchor.set(0.5);
    r.blendMode = 'add';
    r.tint = 0xe4f0ff;
    this.h.above.addChild(r);
    this.follow[i] = r;
    return r;
  }

  private sparkRing(x: number, y: number, r: number): void {
    const g = this.crackle;
    for (let k = 0; k < 3; k++) {
      const a0 = Math.random() * Math.PI * 2;
      const span = 0.5 + Math.random() * 0.6;
      for (let j = 0; j <= 5; j++) {
        const a = a0 + (span * j) / 5;
        const rr = r * (0.85 + Math.random() * 0.3);
        const px = x + Math.cos(a) * rr;
        const py = -(y + Math.sin(a) * rr * 0.75);
        if (j === 0) g.moveTo(px, py);
        else g.lineTo(px, py);
      }
      g.stroke({ width: 0.035, color: 0xe8f4ff, alpha: 0.9 });
    }
  }

  private col(i: number): ColSprites {
    let c = this.cols[i];
    if (c) return c;
    const root = new Container();
    const mk = (anchorX: number, tint: number): Sprite => {
      const q = new Sprite(this.h.tex.white);
      q.anchor.set(anchorX, 0);
      q.blendMode = 'add';
      q.tint = tint;
      root.addChild(q);
      return q;
    };
    c = { c: root, body: mk(0, 0xb8b0ff), l: mk(0.5, 0xe8e4ff), r: mk(0.5, 0xe8e4ff) };
    this.colLayer.addChild(root);
    this.cols[i] = c;
    return c;
  }

  private plates(list: readonly LivePlate[], f: Frame): void {
    const arc = this.h.atlas.get('fx.plate_arc');
    let n = 0;
    const L = f.camL - 1;
    const R = f.camL + f.viewU + 1;
    for (const p of list) {
      if (!(p.t > 0) || !arc) continue;
      const x0 = Math.max(p.x0, L);
      const x1 = Math.min(p.x1, R);
      if (x1 <= x0) continue;
      const tu = this.tileU;
      const k0 = Math.floor((x0 - p.x0) / tu);
      const k1 = Math.ceil((x1 - p.x0) / tu);
      const fade = clamp(p.t / 0.25, 0, 1);
      for (let k = k0; k < k1; k++) {
        const a0 = p.x0 + k * tu;
        const a1 = Math.min(p.x1, a0 + tu);
        if (a1 - a0 < 0.15) continue;
        const s = this.arc(n++);
        setFrame(s, arc, loopIndex(arc, this.time + k * 0.13));
        s.scale.x *= (a1 - a0) / tu;
        s.x = a0;
        s.y = -p.y;
        s.alpha = fade;
        s.visible = true;
      }
    }
    for (let i = n; i < this.arcs.length; i++) this.arcs[i].visible = false;
    for (const q of this.puddles) {
      let live = false;
      for (const p of list) if (p.t > 0 && Math.abs(p.y - q.y) < 0.3 && q.x + q.w / 2 > p.x0 && q.x - q.w / 2 < p.x1) live = true;
      const a = live && q.live ? q.live : q.dry;
      setFrame(q.s, a, live ? loopIndex(a, this.time + q.x * 0.1) : 0);
      q.s.blendMode = 'normal';
    }
  }

  private arc(i: number): Sprite {
    let s = this.arcs[i];
    if (s) return s;
    s = new Sprite();
    s.blendMode = 'add';
    this.arcLayer.addChild(s);
    this.arcs[i] = s;
    return s;
  }

  private drawRods(list: readonly Rod[], f: Frame): void {
    const A = (k: string): Anim | undefined => this.h.atlas.get(k);
    for (let i = 0; i < Math.max(list.length, this.rods.length); i++) {
      const r = list[i];
      if (!r || !r.active) {
        if (this.rods[i]) {
          this.rods[i].s.visible = false;
          this.rods[i].shadow.visible = false;
        }
        continue;
      }
      const v = this.rod(i);
      const x = r.px + (r.x - r.px) * f.alpha;
      const y = r.py + (r.y - r.py) * f.alpha;
      const vis = x > f.camL - 3 && x < f.camL + f.viewU + 3;
      v.s.visible = vis;
      if (!vis) {
        v.shadow.visible = false;
        continue;
      }
      const ground = this.h.surface(x, y + 0.2);
      const air = r.state ? r.state === 'fly' : !Number.isFinite(ground) || y - ground > 0.08 || Math.abs(r.vx) + Math.abs(r.vy) > 0.3;
      const standing = r.state ? r.state === 'stand' : r.standing;
      v.s.rotation = 0;
      if (standing && !air) {
        const a = A('prop.rod');
        if (a) setFrame(v.s, a, 0);
        v.s.x = x;
        v.s.y = -y;
      } else if (air) {
        const a = A('prop.rod.spin');
        if (a) {
          const q = (((r.rot % (Math.PI * 2)) + Math.PI * 2) % (Math.PI * 2)) / (Math.PI * 2);
          setFrame(v.s, a, Math.floor(q * a.n) % a.n);
        }
        v.s.x = x;
        v.s.y = -(y + 0.4);
      } else {
        const a = A('prop.rod.lying');
        if (a) setFrame(v.s, a, 0);
        v.s.x = x;
        v.s.y = -y;
      }
      const sh = v.shadow;
      if (Number.isFinite(ground) && ground > -2) {
        const hgt = Math.max(0, y - ground);
        const k = Math.max(0, 1 - hgt / 5);
        sh.visible = k > 0.05;
        sh.x = x;
        sh.y = -ground - 0.02;
        sh.width = (standing && !air ? 0.9 : 2.2) * (0.4 + 0.6 * k);
        sh.height = 0.16 * (0.4 + 0.6 * k);
        sh.alpha = k;
      } else sh.visible = false;
    }
  }

  clear(): void {
    this.seen.clear();
    this.hotT.clear();
    this.lastFlash = 0;
    this.quiet = 0;
  }

  destroy(): void {
    this.arcLayer.destroy({ children: true });
    this.colLayer.destroy({ children: true });
    this.crackle.destroy();
    for (const r of this.follow) r.destroy();
    this.rodLayer.destroy({ children: true });
    for (const r of this.rods) r.shadow.destroy();
  }
}
