import { Container, Sprite } from 'pixi.js';
import type { Jet } from '../../sim/l3/types';
import type { Anim } from '../atlas';
import type { Frame, L3Host } from './host';
import { loopIndex, onceIndex, setFrame, sprite, type Pt } from './util';

interface JetSprites {
  c: Container;
  s: Sprite;
  glow: Sprite;
  state: string;
  t0: number;
  puffT: number;
}

export class JetsView {
  private readonly layer = new Container();
  private readonly views: JetSprites[] = [];
  private time = 0;

  constructor(private readonly h: L3Host) {
    this.layer.label = 'l3view';
    h.cast.addChild(this.layer);
  }

  private view(i: number): JetSprites {
    let v = this.views[i];
    if (v) return v;
    const c = new Container();
    this.layer.addChild(c);
    const s = sprite(null, 0, c);
    const glow = sprite(null, 0, c);
    glow.blendMode = 'add';
    glow.tint = 0xffffff;
    v = { c, s, glow, state: '', t0: 0, puffT: 0 };
    this.views[i] = v;
    return v;
  }

  update(list: readonly Jet[], f: Frame): void {
    this.time += f.dt;
    const A = (k: string): Anim | undefined => this.h.atlas.get(k);
    for (let i = 0; i < Math.max(list.length, this.views.length); i++) {
      const j = list[i];
      if (!j || !j.active) {
        if (this.views[i]) this.views[i].c.visible = false;
        continue;
      }
      const v = this.view(i);
      const x = j.px + (j.x - j.px) * f.alpha;
      const y = j.py + (j.y - j.py) * f.alpha;
      const vis = x + 2 > f.camL && x - 2 < f.camL + f.viewU;
      v.c.visible = vis;
      if (!vis) continue;
      if (v.state !== j.state) {
        v.state = j.state;
        v.t0 = this.time;
      }
      const st = this.time - v.t0;
      const face = j.face < 0 ? -1 : 1;
      let a: Anim | undefined;
      let fi = 0;
      let dy = 0;
      if (j.state === 'fall') {
        a = A('jetpack.spin');
        if (a) fi = loopIndex(a, st);
        dy = 0.6;
      } else if (j.state === 'fire') {
        a = A('jetpack.drop');
        if (a) fi = onceIndex(a, st);
      } else if (j.flash > 0.5) {
        a = A('jetpack.hurt');
        if (a) fi = loopIndex(a, this.time);
      } else {
        a = A('jetpack.hover') ?? A('jetpack.idle');
        if (a) fi = loopIndex(a, this.time + i * 0.23);
      }
      if (!a) {
        v.c.visible = false;
        continue;
      }
      setFrame(v.s, a, fi, face, 1);
      setFrame(v.glow, a, fi, face, 1);
      v.glow.alpha = Math.min(0.85, Math.max(0, j.flash));
      v.glow.visible = j.flash > 0.02;
      v.c.x = x;
      v.c.y = -(y + dy);
      v.c.rotation = j.state === 'fall' ? 0 : -face * Math.max(-0.2, Math.min(0.2, (j.vx || 0) * 0.04));
      this.wash(v, j, a, fi, x, y, face, f.dt);
    }
  }

  private wash(v: JetSprites, j: Jet, a: Anim, fi: number, x: number, y: number, face: number, dt: number): void {
    v.puffT -= dt;
    if (v.puffT > 0 || dt <= 0) return;
    const F = this.h.fx;
    if (j.state === 'fall') {
      v.puffT = 0.04;
      F.puff(x + (Math.random() - 0.5) * 0.2, y + 0.6 + (Math.random() - 0.5) * 0.2, 0.42, 0x8a8480, 0.6);
      if (Math.random() < 0.3) F.sparks(x, y + 0.6, 0, 1, 0xffc060);
      return;
    }
    v.puffT = 0.05;
    const jets = a.meta.jetF ?? a.meta.jet;
    let pair: Pt[] | null = null;
    if (Array.isArray(jets) && Array.isArray(jets[0])) {
      pair = Array.isArray((jets[0] as unknown[])[0]) ? ((jets as Pt[][])[Math.min(fi, jets.length - 1)] ?? null) : (jets as Pt[]);
    }
    for (const p of pair ?? [[-0.5, 0.5], [-0.3, 0.5]]) {
      const jx = x + p[0] * face;
      const jy = y + p[1];
      const q = F.particles.get(this.h.tex.puff, false, true);
      q.x = jx + (Math.random() - 0.5) * 0.06;
      q.y = jy - 0.05;
      q.vx = (Math.random() - 0.5) * 0.6;
      q.vy = -2.6 - Math.random();
      q.drag = 2;
      q.life = 0.32;
      q.s0 = 0.12;
      q.s1 = 0.42;
      q.a0 = 0.32;
      q.a1 = 0;
      q.s.tint = 0xe8e0d4;
    }
  }

  clear(): void {
    for (const v of this.views) v.state = '';
  }

  destroy(): void {
    this.layer.destroy({ children: true });
  }
}
