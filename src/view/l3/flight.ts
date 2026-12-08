import { Container, Sprite } from 'pixi.js';
import type { Barge, Flak } from '../../sim/l3/types';
import type { Anim } from '../atlas';
import type { Frame, L3Host } from './host';
import { DEG, clamp, onceIndex, pt, setFrame, sprite, type Pt } from './util';

interface BargeSprites {
  c: Container;
  gun: Sprite;
  body: Sprite;
  glow: Sprite;
  ph: number;
  sinkSeen: boolean;
}

interface Marker {
  ring: Sprite;
  fill: Sprite;
  cross: Sprite;
}

const FLAK_TINT = 0xff5a4a;

export class FlightView {
  private readonly barges: BargeSprites[] = [];
  private readonly marks: Marker[] = [];
  private readonly flakSeen = new Map<number, boolean>();
  private readonly gunAt: Pt;
  private readonly gunScale: number;
  private readonly markLayer = new Container();
  private time = 0;

  constructor(private readonly h: L3Host) {
    const bb = h.atlas.get('barge.body');
    this.gunAt = pt(bb?.meta.gun, [0, 1.771]);
    this.gunScale = h.atlas.get('barge.gun')?.scale ?? 1 / 160;
    h.above.addChild(this.markLayer);
  }

  private barge(i: number): BargeSprites {
    let b = this.barges[i];
    if (b) return b;
    const A = (k: string): Anim | undefined => this.h.atlas.get(k);
    const c = new Container();
    const gun = sprite(A('barge.gun'), 0);
    gun.x = this.gunAt[0];
    gun.y = -this.gunAt[1];
    const body = sprite(A('barge.body'), 0);
    const glow = sprite(A('barge.body'), 0);
    glow.blendMode = 'add';
    glow.visible = false;
    c.addChild(gun, body, glow);
    c.label = 'l3view';
    this.h.cast.addChildAt(c, 0);
    b = { c, gun, body, glow, ph: i * 1.3, sinkSeen: false };
    this.barges[i] = b;
    return b;
  }

  private marker(i: number): Marker {
    let m = this.marks[i];
    if (m) return m;
    const mk = (t: Sprite['texture'], add: boolean): Sprite => {
      const s = new Sprite(t);
      s.anchor.set(0.5);
      s.tint = FLAK_TINT;
      s.visible = false;
      if (add) s.blendMode = 'add';
      this.markLayer.addChild(s);
      return s;
    };
    m = { fill: mk(this.h.tex.disc, false), ring: mk(this.h.tex.ring, false), cross: mk(this.h.tex.white, false) };
    this.marks[i] = m;
    return m;
  }

  update(barges: readonly Barge[], flak: readonly Flak[], f: Frame, seaLine: number, planeX: number, planeY: number): void {
    this.time += f.dt;
    const A = (k: string): Anim | undefined => this.h.atlas.get(k);
    for (let i = 0; i < Math.max(barges.length, this.barges.length); i++) {
      const b = barges[i];
      if (!b || !b.active || b.state === 'gone') {
        if (this.barges[i]) this.barges[i].c.visible = false;
        continue;
      }
      const v = this.barge(i);
      const x = b.px + (b.x - b.px) * f.alpha;
      v.c.visible = x > f.camL - 5 && x < f.camL + f.viewU + 5;
      if (!v.c.visible) continue;
      const bob = Math.sin(this.time * 1.3 + v.ph) * 0.06;
      v.c.x = x;
      v.c.y = -(seaLine + bob);
      v.c.rotation = Math.sin(this.time * 0.9 + v.ph) * 0.02;
      if (b.state === 'sink') {
        const sa = A('barge.sink');
        v.gun.visible = false;
        if (sa) setFrame(v.body, sa, onceIndex(sa, b.t));
        if (!v.sinkSeen) {
          v.sinkSeen = true;
          this.h.fx.smoke(x, seaLine + 1, 3, 1.2, 0x4a4448);
        }
      } else {
        v.sinkSeen = false;
        const ba = A('barge.body');
        if (ba) setFrame(v.body, ba, 0);
        v.gun.visible = true;
        const ang = Number.isFinite(b.gunAng) ? b.gunAng : Math.atan2(planeY - seaLine - this.gunAt[1], planeX - x);
        const left = Math.cos(ang) < 0;
        const el = clamp(left ? Math.PI - ang : ang, 0, 60 * DEG);
        const sc = this.gunScale;
        v.gun.scale.set(left ? -sc : sc, sc);
        v.gun.rotation = left ? el : -el;
      }
      const g = v.glow;
      if (b.flash > 0.02) {
        g.visible = true;
        g.texture = v.body.texture;
        g.anchor.copyFrom(v.body.anchor);
        g.scale.copyFrom(v.body.scale);
        g.alpha = Math.min(1, b.flash) * 0.8;
      } else g.visible = false;
    }
    let n = 0;
    const seen = this.flakSeen;
    for (const k of flak) {
      if (!k.active) continue;
      if (k.warn > 0) {
        seen.set(k.id, false);
        const m = this.marker(n++);
        const kk = 1 - clamp(k.warn / 1.0, 0, 1);
        const r = Math.max(0.4, k.r || 0.9);
        const pm = 1 + Math.sin(this.time * (10 + kk * 16)) * 0.08;
        m.ring.visible = true;
        m.ring.x = k.x;
        m.ring.y = -k.y;
        m.ring.width = m.ring.height = r * 2 * pm;
        m.ring.alpha = 0.85;
        m.fill.visible = true;
        m.fill.x = k.x;
        m.fill.y = -k.y;
        m.fill.width = m.fill.height = r * 2 * Math.max(0.12, kk);
        m.fill.alpha = 0.22 + kk * 0.3;
        m.cross.visible = true;
        m.cross.x = k.x;
        m.cross.y = -k.y;
        m.cross.width = r * 0.5;
        m.cross.height = 0.06;
        m.cross.rotation = Math.PI / 4;
        m.cross.alpha = 0.9;
      } else if (!seen.get(k.id)) {
        seen.set(k.id, true);
        const fa = this.h.fx.get('fx.flak');
        const r = Math.max(0.5, k.r || 0.9);
        if (fa) this.h.fx.place(fa, k.x, k.y, 'center', r * 2.1, 0, { fade: 0.3 });
        else this.h.fx.explosion(k.x, k.y, r, 0, k.y, false);
        this.h.fx.light(k.x, k.y, r * 3, 0xffb070, 0.7);
      }
    }
    for (let i = n; i < this.marks.length; i++) {
      const m = this.marks[i];
      m.ring.visible = m.fill.visible = m.cross.visible = false;
    }
    if (seen.size > 64) for (const [id, done] of seen) if (done) seen.delete(id);
  }

  clear(): void {
    this.flakSeen.clear();
  }

  destroy(): void {
    for (const b of this.barges) b.c.destroy({ children: true });
    this.markLayer.destroy({ children: true });
  }
}
