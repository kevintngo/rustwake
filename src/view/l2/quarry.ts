import { Container, Sprite } from 'pixi.js';
import type { Enemy, Hazard } from '../../sim/types';
import type { Conveyor } from '../../sim/l2/types';
import type { Anim } from '../atlas';
import { sliceSprites } from '../geo';
import type { L2Frame, L2Host } from './ctx';
import { loopFrame, mk, num, pt, setFrame, type Shadows } from './parts';

interface Post {
  x: number;
  y: number;
  face: number;
  a: Sprite;
  b: Sprite | null;
  seen: boolean;
  dead: boolean;
}

const STILL = new Set(['idle', 'aim', 'walk', 'recover', 'stagger', 'stun', 'enter', 'hurt']);

export class QuarryView {
  readonly back = new Container();
  readonly front = new Container();
  private readonly hooks = new Container();
  private readonly mortars = new Map<string, Post>();
  private readonly boxes = new Map<string, Post>();
  private readonly hookSprites: Sprite[] = [];
  private readonly hidden: number[] = [];
  private readonly belts: { i: number; a: Anim }[] = [];
  private belt: { x0: number; x1: number; c: Container; frames: Container[] } | null = null;

  constructor(private readonly host: L2Host) {
    this.back.addChild(this.hooks);
    const defs = host.geo.defs;
    for (let i = 0; i < defs.length; i++) {
      const d = defs[i];
      if (d.art === 'none' || d.art === '') this.hidden.push(i);
      else if (d.art === 'l2.conveyor') {
        const a = host.atlas.get('l2.conveyor');
        if (a && a.n > 1) this.belts.push({ i, a });
      }
    }
  }

  reset(): void {
    for (const p of this.mortars.values()) this.drop(p);
    for (const p of this.boxes.values()) this.drop(p);
    this.mortars.clear();
    this.boxes.clear();
  }

  private drop(p: Post): void {
    p.a.destroy();
    p.b?.destroy();
  }

  private keyOf(e: Enemy): string {
    return Math.round(e.x * 2) + ':' + Math.round(e.y * 2);
  }

  update(f: L2Frame, shadows: Shadows): void {
    const A = this.host.atlas;
    for (const p of this.mortars.values()) p.seen = false;
    for (const p of this.boxes.values()) p.seen = false;
    for (const e of f.w.enemies) {
      if (!e.active) continue;
      const ek = e.ek as string;
      if (ek === 'mortar') this.mortar(e, A.get('mortar.step'), A.get('mortar.wall'));
      else if (ek === 'pillbox') this.pillbox(e, f, shadows);
    }
    for (const p of this.mortars.values()) {
      const vis = p.x > f.camL - 3 && p.x < f.camR + 3;
      p.a.visible = vis;
      if (p.b) p.b.visible = vis;
    }
    const wrecked = A.get('pillbox.wrecked');
    for (const p of this.boxes.values()) {
      const vis = p.x > f.camL - 4 && p.x < f.camR + 4;
      p.a.visible = vis && p.dead && !p.seen && !!wrecked;
      if (p.a.visible) shadows.add(p.x, p.y, 3.6, 0.8, 0.5);
    }
    for (const i of this.hidden) {
      const c = this.host.geo.root.children[i];
      if (c) c.visible = false;
    }
    for (const b of this.belts) {
      const c = this.host.geo.root.children[b.i] as Container | undefined;
      const content = c?.children[0] as Container | undefined;
      if (!c || !c.visible || !content) continue;
      const n = content.children.length;
      const per = Math.floor(n / b.a.n);
      if (per < 1) continue;
      const fi = loopFrame({ ...b.a, loop: true }, f.time);
      for (let k = 0; k < n; k++) content.children[k].visible = Math.floor(k / per) === fi;
    }
    this.blocks(f);
    this.conveyor(f, shadows);
  }

  private conveyor(f: L2Frame, shadows: Shadows): void {
    const cv = (f.l2 as { conveyor?: Conveyor }).conveyor;
    const a = this.host.atlas.get('l2.conveyor');
    if (!cv || !(cv.x1 - cv.x0 > 0.5) || !a) {
      if (this.belt) this.belt.c.visible = false;
      return;
    }
    let b = this.belt;
    if (!b || b.x0 !== cv.x0 || b.x1 !== cv.x1) {
      b?.c.destroy({ children: true });
      const c = new Container();
      this.back.addChild(c);
      const frames: Container[] = [];
      for (let i = 0; i < a.n; i++) {
        const fc = new Container();
        for (const s of sliceSprites(a, i, cv.x1 - cv.x0, 0, false)) fc.addChild(s);
        fc.visible = i === 0;
        c.addChild(fc);
        frames.push(fc);
      }
      b = { x0: cv.x0, x1: cv.x1, c, frames };
      this.belt = b;
    }
    const vis = cv.x1 > f.camL - 1 && cv.x0 < f.camR + 1;
    b.c.visible = vis;
    if (!vis) return;
    b.c.x = cv.x0;
    b.c.y = -cv.y;
    const step = num(a.meta.loop, 0.259) / a.n;
    const dir = num(a.meta.dir, 1) >= 0 ? 1 : -1;
    const n = b.frames.length;
    const fi = (((Math.floor((cv.s * dir) / step) % n) + n) % n) | 0;
    for (let i = 0; i < n; i++) b.frames[i].visible = i === fi;
    const base = cv.y - num(a.meta.deckY, 1.6);
    shadows.add((cv.x0 + cv.x1) / 2, Math.max(0, base), cv.x1 - cv.x0 + 0.6, 0.8, 0.4, true);
  }

  private mortar(e: Enemy, step: Anim | undefined, wall: Anim | undefined): void {
    if (!STILL.has(e.state) && !e.anim.startsWith('fire') && !e.anim.startsWith('load') && !e.anim.startsWith('idle')) return;
    if (e.state === 'air' || e.state === 'tumble' || e.state === 'fall') return;
    const key = this.keyOf(e);
    let p = this.mortars.get(key);
    if (!p) {
      for (const q of this.mortars.values()) if (Math.abs(q.x - e.x) < 1.2 && Math.abs(q.y - e.y) < 0.6) p = q;
      if (p) return;
      const a = mk(this.back, step, 0);
      const b = mk(this.front, wall, 0);
      if (!step) a.visible = false;
      if (!wall) b.visible = false;
      p = { x: e.x, y: e.y, face: e.face, a, b, seen: true, dead: false };
      a.x = b.x = e.x;
      a.y = b.y = -e.y;
      if (step) setFrame(a, step, 0, e.face < 0 ? -1 : 1, 1);
      if (wall) setFrame(b, wall, 0, e.face < 0 ? -1 : 1, 1);
      this.mortars.set(key, p);
    }
    p.seen = true;
  }

  private pillbox(e: Enemy, f: L2Frame, shadows: Shadows): void {
    const key = this.keyOf(e);
    let p = this.boxes.get(key);
    if (!p) {
      for (const q of this.boxes.values()) if (Math.abs(q.x - e.x) < 2 && Math.abs(q.y - e.y) < 0.6) p = q;
    }
    if (!p) {
      const wr = this.host.atlas.get('pillbox.wrecked');
      const a = mk(this.back, wr, 0);
      a.visible = false;
      p = { x: e.x, y: e.y, face: e.face, a, b: null, seen: true, dead: false };
      a.x = e.x;
      a.y = -e.y;
      if (wr) setFrame(a, wr, 0, e.face < 0 ? -1 : 1, 1);
      this.boxes.set(key, p);
    }
    p.seen = true;
    if (e.state === 'dead' || e.hp <= 0) p.dead = true;
    const x = e.px + (e.x - e.px) * f.alpha;
    shadows.add(x, e.y, 3.7, 0.85, 0.5);
  }

  private blocks(f: L2Frame): void {
    const hook = this.host.atlas.get('l2.hook');
    const block = this.host.atlas.get('l2.block');
    let n = 0;
    if (hook && block) {
      const eye = pt(hook.meta.eye, [0, 1.15])[1];
      for (const z of f.w.hazards as Hazard[]) {
        if (!z.active || z.kind !== 'log_swing' || z.state === 'gone') continue;
        let s = this.hookSprites[n];
        if (!s) {
          s = mk(this.hooks, hook, 0);
          this.hookSprites.push(s);
        }
        n++;
        s.visible = true;
        setFrame(s, hook, 0);
        const ang = z.ang;
        const d = z.len + eye;
        s.x = z.pivotX + Math.sin(ang) * d;
        s.y = -(z.pivotY - Math.cos(ang) * d);
        s.rotation = -ang;
      }
    }
    for (let i = n; i < this.hookSprites.length; i++) this.hookSprites[i].visible = false;
  }

  destroy(): void {
    this.back.destroy({ children: true });
    this.front.destroy({ children: true });
  }
}
