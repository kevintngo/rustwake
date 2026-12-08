import { Container, Sprite } from 'pixi.js';
import type { Biker } from '../../sim/l2/types';
import type { L2Frame, L2Host } from './ctx';
import { mk, onceFrame, loopFrame, pt, pts, rand, setFrame, type Shadows } from './parts';

interface BV {
  id: number;
  c: Container;
  s: Sprite;
  flash: Sprite;
  thrown: boolean;
  anim: string;
  smokeT: number;
}

interface Rider {
  s: Sprite;
  x: number;
  y: number;
  vx: number;
  vy: number;
  t: number;
  rot: number;
  vr: number;
  rest: boolean;
  bounced: boolean;
  fade: number;
}

const REAR: [number, number, number] = [-0.959, 0.35, 0.358];
const FRONT: [number, number, number] = [1.121, 0.456, 0.403];

export class BikerLayer {
  readonly root = new Container();
  readonly riders = new Container();
  private readonly views: (BV | null)[] = [];
  private readonly flying: Rider[] = [];

  constructor(private readonly host: L2Host) {}

  private build(b: Biker): BV {
    const c = new Container();
    this.root.addChild(c);
    const s = mk(c);
    const flash = mk(c);
    flash.blendMode = 'add';
    flash.visible = false;
    return { id: b.id, c, s, flash, thrown: false, anim: '', smokeT: 0 };
  }

  private surface(f: L2Frame, x: number, y: number): number {
    let best = 0;
    for (const t of f.l2.trucks) {
      if (!t.active) continue;
      for (const d of t.decks) if (x >= d.x0 && x <= d.x1 && d.y <= y + 0.05 && d.y > best) best = d.y;
    }
    return best;
  }

  update(f: L2Frame, shadows: Shadows): void {
    const A = this.host.atlas;
    const list = f.l2.bikers;
    for (let i = 0; i < Math.max(list.length, this.views.length); i++) {
      const b = list[i];
      let v = this.views[i] ?? null;
      if (!b || !b.active || b.state === 'gone') {
        if (v) v.c.visible = false;
        continue;
      }
      if (!v || v.id !== b.id) {
        v?.c.destroy({ children: true });
        v = this.build(b);
        this.views[i] = v;
      }
      const x = b.px + (b.x - b.px) * f.alpha;
      const y = b.py + (b.y - b.py) * f.alpha;
      const vis = x + 2.5 > f.camL && x - 2.5 < f.camR;
      v.c.visible = vis;
      const name = b.state === 'wreck' || b.anim === 'wreck' ? 'wreck' : b.anim;
      if (name !== v.anim) {
        if (name !== 'crash') v.thrown = name === 'wreck';
        v.anim = name;
      }
      const a = A.get('biker.' + name) ?? A.get('biker.ride');
      if (!a) {
        v.c.visible = false;
        continue;
      }
      const fi = name === 'crash' || name === 'swerve' || name === 'hurt' ? onceFrame(a, b.animT) : name === 'wreck' ? 0 : loopFrame(a, b.animT);
      if (name === 'crash' && !v.thrown) {
        const sf = typeof a.meta.spawnFrame === 'number' ? (a.meta.spawnFrame as number) : 2;
        if (fi >= sf) {
          v.thrown = true;
          this.throwRiders(b, x, y, a.meta.spawn, f);
        }
      }
      if (!vis) continue;
      v.c.x = x;
      v.c.y = -y;
      setFrame(v.s, a, fi);
      v.flash.visible = b.flash > 0.02;
      if (v.flash.visible) {
        setFrame(v.flash, a, fi);
        v.flash.alpha = Math.min(1, b.flash) * 0.8;
      }
      const sy = this.surface(f, x, y);
      const k = Math.max(0, 1 - (y - sy) / 4);
      shadows.add(x - 0.05, sy, name === 'wreck' ? 3.2 : 3.0, k, 0.42);
      const rel = b.vx - f.roadV;
      if (name !== 'wreck' && y - sy < 0.08 && Math.abs(rel) > 1.5) {
        this.host.chase.wheel(x + REAR[0], sy, REAR[2]);
        this.host.chase.wheel(x + FRONT[0], sy, FRONT[2] * 0.7);
      }
      if (name === 'wreck' || name === 'crash' || name === 'wobble') {
        v.smokeT -= f.dt;
        if (v.smokeT <= 0) {
          v.smokeT = name === 'wreck' ? 0.35 : 0.12;
          this.host.fx.puff(x - 0.2 + (rand(f.time + i) - 0.5) * 0.4, y + 0.7, name === 'wreck' ? 0.35 : 0.45, 0x8a8078, 0.9);
        }
      }
    }
    this.updateRiders(f);
  }

  private throwRiders(b: Biker, x: number, y: number, spawn: unknown, f: L2Frame): void {
    const a = this.host.atlas.get('biker.rider.tumble');
    if (!a) return;
    const sp = pts(spawn);
    const list = sp.length ? sp : [[0.44, 1.686], [-0.58, 2.236]];
    for (let i = 0; i < list.length; i++) {
      const [ox, oy] = pt(list[i], [0, 1.7]);
      let r = this.flying.find((q) => !q.s.visible);
      if (!r) {
        if (this.flying.length >= 8) return;
        const s = new Sprite();
        this.riders.addChild(s);
        r = { s, x: 0, y: 0, vx: 0, vy: 0, t: 0, rot: 0, vr: 0, rest: false, bounced: false, fade: 1 };
        this.flying.push(r);
      }
      const k = rand(b.id * 13.1 + i * 5.3 + f.time);
      r.s.visible = true;
      r.s.alpha = 1;
      r.x = x + ox;
      r.y = y + oy;
      r.vx = b.vx + (i === 0 ? 2.5 + k * 2 : -1.5 - k * 2);
      r.vy = 5 + k * 2.5;
      r.t = 0;
      r.rot = 0;
      r.vr = (i === 0 ? -1 : 1) * (7 + k * 5);
      r.rest = false;
      r.bounced = false;
      r.fade = 1;
      setFrame(r.s, a, 0);
    }
  }

  private updateRiders(f: L2Frame): void {
    const a = this.host.atlas.get('biker.rider.tumble');
    if (!a) return;
    for (const r of this.flying) {
      if (!r.s.visible) continue;
      r.t += f.dt;
      const half = 0.34;
      r.vy -= 22 * f.dt;
      r.x += r.vx * f.dt;
      r.y += r.vy * f.dt;
      const g = this.surface(f, r.x, r.y);
      if (r.y - half <= g && r.vy < 0) {
        r.y = g + half;
        const floorV = g > 0.05 ? 0 : f.roadV;
        if (!r.bounced) {
          r.bounced = true;
          r.vy = 3.2;
          r.vx = floorV + (r.vx - floorV) * 0.5;
          this.host.fx.dust(r.x, g, 2, 0.4);
        } else {
          r.s.visible = false;
          this.host.fx.dust(r.x, g, 4, 0.6);
          this.host.fx.puff(r.x, g + 0.3, 0.6, 0xd9c09a, 0.5);
          continue;
        }
      }
      if (r.x < f.camL - 4 || r.x > f.camR + 4 || r.t > 4) {
        r.s.visible = false;
        continue;
      }
      setFrame(r.s, a, loopFrame(a, r.t));
      r.s.x = r.x;
      r.s.y = -r.y;
    }
  }

  destroy(): void {
    this.root.destroy({ children: true });
    this.riders.destroy({ children: true });
  }
}
