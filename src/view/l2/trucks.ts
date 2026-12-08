import { Container, Sprite } from 'pixi.js';
import type { Truck } from '../../sim/l2/types';
import type { Anim } from '../atlas';
import { spinStep } from '../chaseFx';
import type { L2Frame, L2Host } from './ctx';
import { mk, num, pt, pts, setFrame, type Shadows } from './parts';

interface TV {
  key: string;
  id: number;
  c: Container;
  wheels: Sprite[];
  wr: number[];
  wx: number[];
  body: Sprite;
  flash: Sprite;
  canvas: Sprite | null;
  canvasFlash: Sprite | null;
  smokeT: number;
}

export class TruckLayer {
  readonly root = new Container();
  private readonly views: (TV | null)[] = [];
  private readonly lugs: number;

  constructor(private readonly host: L2Host) {
    this.lugs = num(host.atlas.get('truck.wheel')?.meta.lugs, 19);
  }

  private build(t: Truck): TV {
    const A = this.host.atlas;
    const a = A.get(t.key);
    const wa = A.get('truck.wheel');
    const c = new Container();
    this.root.addChild(c);
    const wheels: Sprite[] = [];
    const wr: number[] = [];
    const wx: number[] = [];
    for (const [x, y, r] of pts(a?.meta.wheels)) {
      const s = mk(c, wa, 0);
      if (wa) s.scale.set(wa.scale * ((2 * r) / Math.max(0.05, wa.maxW)));
      s.x = x;
      s.y = -y;
      s.rotation = x * 1.7;
      wheels.push(s);
      wr.push(r);
      wx.push(x);
    }
    const body = mk(c, a, 0);
    const flash = mk(c, a, 0);
    flash.blendMode = 'add';
    flash.visible = false;
    let canvas: Sprite | null = null;
    let canvasFlash: Sprite | null = null;
    const ck = typeof a?.meta.canvas === 'string' ? A.get(a.meta.canvas) : undefined;
    if (ck) {
      canvas = mk(c, ck, 0);
      canvasFlash = mk(c, ck, 0);
      canvasFlash.blendMode = 'add';
      canvasFlash.visible = false;
    }
    return { key: t.key, id: t.id, c, wheels, wr, wx, body, flash, canvas, canvasFlash, smokeT: 0 };
  }

  update(f: L2Frame, shadows: Shadows): void {
    const list = f.l2.trucks;
    for (let i = 0; i < Math.max(list.length, this.views.length); i++) {
      const t = list[i];
      let v = this.views[i] ?? null;
      if (!t || !t.active || t.state === 'hidden') {
        if (v) v.c.visible = false;
        continue;
      }
      if (!v || v.key !== t.key) {
        v?.c.destroy({ children: true });
        v = this.build(t);
        this.views[i] = v;
      }
      const a = this.host.atlas.get(t.key);
      const x = t.px + (t.x - t.px) * f.alpha;
      const half = pt(a?.meta.size, [9, 3])[0] / 2;
      const vis = x + half + 1 > f.camL && x - half - 1 < f.camR;
      v.c.visible = vis;
      if (!vis) continue;
      v.c.x = x;
      v.c.y = 0;
      shadows.add(x, 0, half * 2 * 1.04, 1, 0.5, true);
      const rel = t.vx - f.roadV;
      for (let k = 0; k < v.wheels.length; k++) {
        const r = v.wr[k];
        v.wheels[k].rotation += spinStep(rel / Math.max(0.1, r), f.dt, this.lugs);
        if (Math.abs(rel) > 1.5) this.host.chase.wheel(x + v.wx[k], 0, r);
      }
      if (a) {
        v.flash.visible = t.flash > 0.02;
        if (v.flash.visible) {
          setFrame(v.flash, a, 0);
          v.flash.alpha = Math.min(1, t.flash) * 0.7;
        }
      }
      if (v.canvas) {
        const ck = this.host.atlas.get(String(a?.meta.canvas ?? ''));
        if (ck) this.drawCanvas(v, ck, t);
      }
    }
  }

  private drawCanvas(v: TV, ck: Anim, t: Truck): void {
    const s = v.canvas!;
    const fl = v.canvasFlash!;
    let fr: number = t.canvas;
    let sy = 1;
    if (t.canvasT < 0.24 && t.canvas === 0) {
      const k = t.canvasT / 0.24;
      sy = 1 + Math.sin(k * Math.PI) * 0.05 * (1 - k);
    }
    fr = Math.max(0, Math.min(ck.n - 1, fr));
    setFrame(s, ck, fr, 1, sy);
    fl.visible = t.flash > 0.02;
    if (fl.visible) {
      setFrame(fl, ck, fr, 1, sy);
      fl.alpha = Math.min(1, t.flash) * 0.7;
    }
  }

  destroy(): void {
    this.root.destroy({ children: true });
  }
}
