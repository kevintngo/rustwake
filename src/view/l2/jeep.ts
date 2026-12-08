import { Container, Sprite } from 'pixi.js';
import type { Vehicle } from '../../sim/types';
import type { L2Frame, L2Host } from './ctx';
import { pts, rand, type Shadows } from './parts';

export class JeepFx {
  readonly flame = new Container();
  private readonly jet: Sprite;
  private readonly glow: Sprite;
  private puffT = 0;
  private lineT = 0;
  private wasAir = false;
  private armour = NaN;
  private armourId = -1;
  private wheels: number[][] = [];

  constructor(private readonly host: L2Host) {
    const body = host.atlas.get('jeep.body');
    this.wheels = pts(body?.meta.wheels);
    if (!this.wheels.length) this.wheels = [[-1.185, 0.365, 0.346], [1.09, 0.354, 0.354]];
    this.jet = new Sprite(host.tex.streak);
    this.jet.anchor.set(1, 0.5);
    this.jet.blendMode = 'add';
    this.jet.tint = 0xffb050;
    this.glow = new Sprite(host.tex.dot);
    this.glow.anchor.set(0.5);
    this.glow.blendMode = 'add';
    this.glow.tint = 0xff9040;
    this.flame.addChild(this.glow, this.jet);
    this.flame.visible = false;
  }

  find(f: L2Frame): Vehicle | null {
    for (const v of f.w.vehicles) if (v.active && v.kind === 'jeep' && v.owner === 'hero' && v.state !== 'gone' && v.state !== 'wreck') return v;
    return null;
  }

  update(f: L2Frame, shadows: Shadows, ground: (x: number, y: number) => number): Vehicle | null {
    const v = this.find(f);
    if (!v) {
      this.flame.visible = false;
      this.wasAir = false;
      this.armourId = -1;
      return null;
    }
    const x = v.px + (v.x - v.px) * f.alpha;
    const y = v.py + (v.y - v.py) * f.alpha;
    const face = v.face < 0 ? -1 : 1;
    if (this.armourId === v.id && v.armour < this.armour - 0.01) {
      this.host.fx.sparks(x, y + 0.9, face, 8, 0xffd070);
      this.host.shake(0.12);
    }
    this.armourId = v.id;
    this.armour = v.armour;
    const g = ground(x, y + 0.05);
    const hop = Math.max(0, y - g);
    const k = Math.max(0, 1 - hop / 3.2);
    shadows.add(x + face * 0.05, g, 4.4, k, 0.45);
    const air = hop > 0.12;
    if (this.wasAir && !air) this.host.fx.dustLand(x, g, 1);
    this.wasAir = air;
    if (!air) for (const w of this.wheels) this.host.chase.wheel(x + w[0] * face, g, w[2]);
    const nitro = v.ram > 0;
    this.flame.visible = nitro;
    if (nitro) {
      const tx = x - face * 2.2;
      const ty = y + 0.55;
      const flick = 0.75 + 0.25 * Math.sin(f.time * 61) + 0.1 * rand(f.time * 13);
      this.jet.x = tx;
      this.jet.y = -ty;
      this.jet.rotation = face > 0 ? 0 : Math.PI;
      this.jet.width = 1.5 * flick;
      this.jet.height = 0.32 * flick;
      this.jet.alpha = 0.9;
      this.glow.x = tx;
      this.glow.y = -ty;
      this.glow.width = this.glow.height = 1.2 * flick;
      this.glow.alpha = 0.55;
      this.puffT -= f.dt;
      if (this.puffT <= 0) {
        this.puffT = 0.04;
        const p = this.host.fx.particles.get(this.host.tex.puff, false, true);
        p.x = tx - face * 0.2;
        p.y = ty + (rand(f.time * 7) - 0.5) * 0.2;
        p.vx = -face * (3 + rand(f.time * 3) * 2);
        p.vy = 0.4;
        p.drag = 2.2;
        p.life = 0.45;
        p.s0 = 0.25;
        p.s1 = 0.75;
        p.a0 = 0.5;
        p.a1 = 0;
        p.s.tint = 0xcfc4b4;
      }
      this.lineT -= f.dt;
      if (this.lineT <= 0) {
        this.lineT = 0.03;
        const p = this.host.fx.particles.get(this.host.tex.streak, true, false);
        p.x = x + (rand(f.time * 5.3) - 0.2) * 4;
        p.y = y + 0.3 + rand(f.time * 2.9) * 1.6;
        p.vx = -face * 16;
        p.vy = 0;
        p.drag = 0;
        p.life = 0.18;
        p.s0 = 0.6;
        p.s1 = 0.8;
        p.stretch = 0.1;
        p.a0 = 0.35;
        p.a1 = 0;
        p.s.tint = 0xfff0d0;
      }
    }
    return v;
  }

  destroy(): void {
    this.flame.destroy({ children: true });
  }
}
