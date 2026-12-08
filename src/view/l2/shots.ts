import type { Sprite } from 'pixi.js';
import type { EShot } from '../../sim/types';
import type { Anim } from '../atlas';
import type { EShotPool, L2Frame, L2Host } from './ctx';
import { framePt, loopFrame } from './parts';

export class ShotSkins {
  private sparkT = 0;
  private smokeT = 0;

  constructor(private readonly host: L2Host) {}

  update(f: L2Frame): void {
    const A = this.host.atlas;
    this.sparkT -= f.dt;
    this.smokeT -= f.dt;
    const spark = this.sparkT <= 0;
    const smoke = this.smokeT <= 0;
    if (spark) this.sparkT = 0.06;
    if (smoke) this.smokeT = 0.16;
    const list = f.w.eshots;
    const pool = this.host.eshots;
    for (let i = 0; i < pool.length; i++) {
      const s = list[i];
      if (!s || !s.active) continue;
      const k = s.kind as string;
      if (k !== 'mortar' && k !== 'vbomb') continue;
      const p = pool[i];
      const x = s.px + (s.x - s.px) * f.alpha;
      const y = s.py + (s.y - s.py) * f.alpha;
      const lying = s.landed;
      const kicked = !lying && s.hp > 0;
      const key = k === 'mortar' ? 'proj.mortar' : lying ? 'proj.vbomb.dud' : 'proj.vbomb';
      const a = A.get(key) ?? (k === 'vbomb' ? A.get('proj.vbomb') : undefined);
      if (!a) continue;
      const fi = lying && k === 'mortar' ? 0 : loopFrame(a, s.age);
      this.skin(p.s, a, fi);
      p.s.x = x;
      if (lying) {
        p.ring.visible = false;
        p.fill.visible = false;
        if (k === 'mortar') {
          p.s.rotation = 0.08 * Math.sin(f.time * 9 + i);
          p.s.y = -(y + a.maxH * 0.45);
          if (smoke) this.host.fx.smoke(x + (Math.random() - 0.5) * 0.2, y + 0.25, 1, 0.25, 0xcfc8bc);
        } else {
          p.s.rotation = 0;
          p.s.y = -y;
          if (spark) {
            const q = framePt(a, 'fuse', fi, [-0.27, 0.17]);
            this.host.fx.sparks(x + q[0], y + q[1], 0, 2, 0xffc060);
          }
        }
        continue;
      }
      p.s.y = -y;
      if (kicked) {
        p.s.rotation = -s.rot;
        p.ring.visible = false;
        p.fill.visible = false;
        continue;
      }
      if (k === 'mortar') p.s.rotation = Math.atan2(-s.vy, s.vx);
      else p.s.rotation = Math.max(-0.4, Math.min(0.4, s.vx * 0.05));
      this.marker(p, s);
    }
  }

  private marker(p: EShotPool, s: EShot): void {
    if (!(s.radius > 0)) return;
    const k = Math.min(1, s.age / Math.max(0.2, s.age + Math.max(0, s.fuse)));
    const r = s.radius;
    p.fill.width = r * 2 * Math.max(0.1, k);
    p.fill.height = r * 0.5 * Math.max(0.1, k);
    p.fill.alpha = 0.3 + k * 0.3;
  }

  private skin(s: Sprite, a: Anim, fi: number): void {
    if (s.texture !== a.frames[fi]) s.texture = a.frames[fi];
    s.anchor.set(a.ax[fi], a.ay[fi]);
    s.scale.set(a.scale);
  }
}
