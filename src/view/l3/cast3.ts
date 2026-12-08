import { Container, Sprite } from 'pixi.js';
import type { World } from '../../sim/world';
import { frameIndex, type Anim } from '../atlas';
import type { Frame, L3Host } from './host';
import { clamp, framePt, loopIndex, pt, setFrame, type Pt } from './util';

const L3_KINDS = new Set(['sapper', 'diver', 'welder']);
const SATCHEL = new Set(['satchel', 'charge']);
const HARPOON = new Set(['harpoon']);
const SHELL = new Set(['anvil_shell', 'salvo']);
const BOMB = new Set(['fbomb', 'bomb', 'float_bomb']);

interface Glow {
  s: Sprite;
}

interface Crawl {
  x: number;
  y: number;
  t: number;
  on: boolean;
}

export class CastView {
  private readonly glows: Glow[] = [];
  private readonly layer = new Container();
  private readonly marks: Sprite[] = [];
  private readonly crawls = new Map<number, Crawl>();
  private readonly bubbleT = new Map<number, number>();
  private readonly ventT = new Map<number, number>();
  private readonly sparkT = new Map<number, number>();
  private time = 0;
  private nGlow = 0;
  private nMark = 0;

  constructor(private readonly h: L3Host) {
    h.above.addChild(this.layer);
  }

  private glow(): Sprite {
    let g = this.glows[this.nGlow];
    if (!g) {
      const s = new Sprite(this.h.tex.dot);
      s.anchor.set(0.5);
      s.blendMode = 'add';
      this.layer.addChild(s);
      g = { s };
      this.glows[this.nGlow] = g;
    }
    this.nGlow++;
    g.s.visible = true;
    return g.s;
  }

  private mark(tex: Sprite['texture']): Sprite {
    let m = this.marks[this.nMark];
    if (!m) {
      m = new Sprite(tex);
      m.anchor.set(0.5);
      this.layer.addChildAt(m, 0);
      this.marks[this.nMark] = m;
    }
    m.texture = tex;
    this.nMark++;
    m.visible = true;
    m.rotation = 0;
    return m;
  }

  update(w: World, f: Frame, seaLine: number, tilt: number): void {
    this.time += f.dt;
    this.nGlow = 0;
    this.nMark = 0;
    this.enemies(w, f, seaLine, tilt);
    this.eshots(w, f);
    this.shots(w, f, seaLine);
    for (let i = this.nGlow; i < this.glows.length; i++) this.glows[i].s.visible = false;
    for (let i = this.nMark; i < this.marks.length; i++) this.marks[i].visible = false;
  }

  private enemies(w: World, f: Frame, seaLine: number, tilt: number): void {
    const F = this.h.fx;
    const A = (k: string): Anim | undefined => this.h.atlas.get(k);
    const views = this.h.actors;
    for (let i = 0; i < views.length; i++) {
      const e = w.enemies[i];
      const v = views[i];
      if (!e || !e.active || !v.root.visible) continue;
      if (tilt !== 0 && v.root.rotation === 0) v.root.rotation = tilt;
      const ek = e.ek as string;
      if (!L3_KINDS.has(ek)) continue;
      const x = v.root.x;
      const y = -v.root.y;
      const an = A(ek + '.' + e.anim);
      const face = e.face < 0 ? -1 : 1;
      if (ek === 'diver') {
        const under = (!an && (e.anim === 'bubbles' || e.anim === 'under' || e.anim === 'swim' || (e.state as string) === 'under')) || (Number.isFinite(seaLine) && y < seaLine - 0.8);
        const wet = !an || ['surface', 'aim', 'fire', 'sink', 'bonk'].includes(e.anim);
        if (wet) {
          v.shadow.visible = false;
          v.refl.visible = false;
        }
        if (under || !an) {
          v.root.visible = false;
          v.shadow.visible = false;
          v.star.visible = false;
          const fb = A('fx.bubbles');
          let t = this.bubbleT.get(e.id) ?? 0;
          t += f.dt;
          this.bubbleT.set(e.id, t);
          if (fb && Number.isFinite(seaLine)) {
            const g = this.glow();
            g.blendMode = 'normal';
            g.tint = 0xffffff;
            setFrame(g, fb, loopIndex(fb, t));
            g.x = x;
            g.y = -seaLine;
            g.alpha = 1;
          }
          continue;
        }
        this.bubbleT.delete(e.id);
        continue;
      }
      if (ek === 'welder') {
        const fi = an ? frameIndex(an, e.animT, e.windup) : 0;
        const crawl = this.crawls.get(e.id);
        if (e.anim === 'ground' && an) {
          const tip = framePt(an, 'tip', fi, [0.62, 0.097]);
          const tx = x + tip[0] * face;
          const ty = y + tip[1];
          if (fi >= an.fire) {
            if (!crawl || !crawl.on) this.crawls.set(e.id, { x: tx, y, t: 0, on: true });
            this.arcGlow(tx, ty, 0.9);
          } else this.arcGlow(tx, ty, 0.35);
        } else if (e.anim === 'jab' && an) {
          const tip = framePt(an, 'tip', fi, [0.984, 1.107]);
          this.arcGlow(x + tip[0] * face, y + tip[1], fi >= an.fire ? 1 : 0.4);
          if (crawl) crawl.on = false;
        } else if (crawl) crawl.on = false;
        if (e.anim === 'bonk' && an) {
          let t = (this.ventT.get(e.id) ?? 0) - f.dt;
          if (t <= 0) {
            t = 0.05;
            const b = framePt(an, 'bottle', fi, [-0.308, 1.818]);
            F.puff(x + b[0] * face, y + b[1], 0.35 + Math.random() * 0.2, 0xe8eef0, 0.35);
          }
          this.ventT.set(e.id, t);
        }
        continue;
      }
      if (ek === 'sapper') {
        if (e.anim === 'plant' && an) {
          const fi = frameIndex(an, e.animT, e.windup);
          if (fi >= an.fire) {
            const d = pt(an.meta.drop, [0.533, 0.009]);
            this.fuseGlow(x + d[0] * face, y + d[1] + 0.455, 1);
          }
        }
      }
    }
    for (const [id, c] of this.crawls) {
      c.t += f.dt;
      if (c.t > 0.8 || !w.enemies.some((q) => q.active && q.id === id)) {
        this.crawls.delete(id);
        continue;
      }
      let st = (this.sparkT.get(id) ?? 0) - f.dt;
      if (st <= 0) {
        st = 0.035;
        const d = (c.t / 0.8) * 2.5;
        for (const s of [-1, 1]) {
          const sx = c.x + s * d;
          const sy = this.h.surface(sx, c.y + 0.3);
          if (Number.isFinite(sy) && Math.abs(sy - c.y) < 0.3) F.sparks(sx, sy + 0.04, s, 2, 0xb8e0ff);
        }
      }
      this.sparkT.set(id, st);
    }
  }

  private arcGlow(x: number, y: number, k: number): void {
    const g = this.glow();
    g.blendMode = 'add';
    g.texture = this.h.tex.dot;
    g.anchor.set(0.5);
    g.tint = 0xcfe8ff;
    g.x = x;
    g.y = -y;
    const fl = 0.75 + 0.25 * Math.sin(this.time * 61);
    g.width = g.height = (0.45 + 0.6 * k) * fl;
    g.alpha = 0.55 + 0.4 * k;
    if (k > 0.8 && Math.random() < 0.35) this.h.fx.sparks(x, y, Math.random() < 0.5 ? -1 : 1, 1, 0xd8f0ff);
  }

  private fuseGlow(x: number, y: number, k: number): void {
    const period = 0.09 + 0.45 * clamp(k, 0, 1);
    const on = (this.time % period) < period * 0.45;
    const g = this.glow();
    g.blendMode = 'add';
    g.texture = this.h.tex.dot;
    g.anchor.set(0.5);
    g.tint = 0xff3a28;
    g.x = x;
    g.y = -y;
    g.width = g.height = on ? 0.42 : 0.16;
    g.alpha = on ? 1 : 0.45;
  }

  private eshots(w: World, f: Frame): void {
    const A = (k: string): Anim | undefined => this.h.atlas.get(k);
    const views = this.h.eshots;
    for (let i = 0; i < views.length; i++) {
      const s = w.eshots[i];
      const v = views[i];
      if (!s || !s.active) continue;
      const kind = s.kind as string;
      const x = s.px + (s.x - s.px) * f.alpha;
      const y = s.py + (s.y - s.py) * f.alpha;
      if (SATCHEL.has(kind)) {
        const a = A('proj.satchel');
        v.tr.visible = v.ring.visible = v.fill.visible = false;
        if (!a) continue;
        const lying = s.landed || (Math.abs(s.vx) + Math.abs(s.vy) < 0.2);
        if (lying) {
          setFrame(v.s, a, Math.floor(this.time * 4) % 2);
          v.s.x = x;
          v.s.y = -y;
          v.s.rotation = 0;
          const lamp = pt(a.meta.lamp, [-0.007, 0.455]);
          if (s.dud) {
            if (f.dt > 0 && Math.random() < f.dt * 3) this.h.fx.puff(x + lamp[0], y + lamp[1], 0.3, 0x9a9496, 0.35);
            continue;
          }
          this.fuseGlow(x + lamp[0], y + lamp[1], s.fuse / 2.2);
          this.ringMark(x, y, s.radius > 0 ? s.radius : 1.6, 1 - clamp(s.fuse / 2.2, 0, 1));
        } else {
          const fl = Array.isArray(a.meta.flight) ? (a.meta.flight as number[]) : [2, 3, 4, 5];
          setFrame(v.s, a, fl[Math.floor(s.age / a.dur) % fl.length] ?? 2);
          v.s.x = x;
          v.s.y = -y;
          v.s.rotation = 0;
        }
        continue;
      }
      if (HARPOON.has(kind)) {
        const a = A('proj.harpoon');
        v.tr.visible = v.ring.visible = v.fill.visible = false;
        if (!a) continue;
        const stuck = s.landed || (Math.abs(s.vx) < 0.05 && Math.abs(s.vy) < 0.05);
        const dir = stuck ? (Number.isFinite(s.ang) && Math.cos(s.ang) < 0 ? -1 : s.tx < 0 ? -1 : 1) : s.vx < 0 ? -1 : 1;
        setFrame(v.s, a, stuck ? Math.min(a.n - 1, 1) : 0, dir, 1);
        v.s.x = x;
        v.s.y = -y;
        v.s.rotation = stuck ? 0 : dir > 0 ? Math.atan2(-s.vy, s.vx) : Math.atan2(-s.vy, s.vx) - Math.PI;
        continue;
      }
      if (SHELL.has(kind) || (kind === 'cannon' && w.l3 && w.l3.anvil.state !== 'off')) {
        const a = A('proj.anvil_shell');
        if (!a) continue;
        setFrame(v.s, a, loopIndex(a, s.age));
        v.s.x = x;
        v.s.y = -y;
        v.s.rotation = Math.atan2(-s.vy, s.vx);
        continue;
      }
      if (kind === 'dud' && !(s.hp > 0) && w.l3 && w.l3.anvil.state !== 'off') {
        const a = A('proj.anvil_shell.dud');
        v.tr.visible = v.ring.visible = v.fill.visible = false;
        if (!a) continue;
        const fi = loopIndex(a, s.age);
        setFrame(v.s, a, fi);
        v.s.x = x;
        v.s.y = -y;
        v.s.rotation = 0;
        const fuse = framePt(a, 'fuse', fi, [-0.333, 0.218]);
        this.fuseGlow(x + fuse[0], y + fuse[1], clamp(s.fuse / 2, 0, 1));
      }
    }
  }

  private ringMark(x: number, y: number, r: number, k: number): void {
    const ring = this.mark(this.h.tex.ring);
    const pm = 1 + Math.sin(this.time * (8 + k * 16)) * 0.08;
    ring.tint = 0xff5a4a;
    ring.x = x;
    ring.y = -y - 0.03;
    ring.width = r * 2 * pm;
    ring.height = r * 0.5 * pm;
    ring.alpha = 0.35 + 0.4 * k;
  }

  private shots(w: World, f: Frame, seaLine: number): void {
    const A = (k: string): Anim | undefined => this.h.atlas.get(k);
    const views = this.h.shots;
    for (let i = 0; i < views.length; i++) {
      const s = w.shots[i];
      const v = views[i];
      if (!s || !s.active) continue;
      if (!BOMB.has(s.kind as string)) continue;
      const a = A('proj.fbomb');
      v.tr.visible = false;
      if (!a) continue;
      const x = s.px + (s.x - s.px) * f.alpha;
      const y = s.py + (s.y - s.py) * f.alpha;
      setFrame(v.s, a, loopIndex(a, s.age));
      v.s.x = x;
      v.s.y = -y;
      v.s.rotation = Math.atan2(-s.vy, Math.abs(s.vx) + 0.01) * (s.vx < 0 ? -1 : 1);
      const land = this.landing(x, y, s.vx, s.vy, s.gravity > 0 ? s.gravity : 18, seaLine);
      if (land) this.target(land[0], land[1]);
    }
  }

  private landing(x: number, y: number, vx: number, vy: number, g: number, seaLine: number): Pt | null {
    let px = x;
    let py = y;
    let qy = vy;
    for (let k = 0; k < 240; k++) {
      const dt = 1 / 60;
      qy -= g * dt;
      px += vx * dt;
      py += qy * dt;
      const s = this.h.surface(px, py + 0.2);
      const floor = Math.max(Number.isFinite(s) && s > -3 ? s : -Infinity, Number.isFinite(seaLine) ? seaLine : -Infinity);
      if (py <= floor) return [px, floor];
    }
    return null;
  }

  private target(x: number, y: number): void {
    const ring = this.mark(this.h.tex.ring);
    const pm = 1 + Math.sin(this.time * 16) * 0.1;
    ring.tint = 0xffd060;
    ring.x = x;
    ring.y = -y - 0.03;
    ring.width = 1.8 * pm;
    ring.height = 0.5 * pm;
    ring.alpha = 0.9;
    for (const r of [Math.PI / 4, -Math.PI / 4]) {
      const c = this.mark(this.h.tex.white);
      c.tint = 0xffd060;
      c.x = x;
      c.y = -y - 0.03;
      c.width = 0.55;
      c.height = 0.06;
      c.rotation = r;
      c.alpha = 0.9;
    }
  }

  clear(): void {
    this.crawls.clear();
    this.bubbleT.clear();
    this.ventT.clear();
    this.sparkT.clear();
  }

  destroy(): void {
    this.layer.destroy({ children: true });
  }
}
