import { Container, Sprite } from 'pixi.js';
import type { Plane } from '../../sim/l3/types';
import type { Anim } from '../atlas';
import type { Frame, L3Host } from './host';
import { DEG, clamp, loopIndex, onceIndex, pt, setFrame, sprite, type Pt } from './util';

const ROLL_T = 0.6;
const ONCE = new Set(['board', 'bomb', 'hurt', 'leap']);

export class PlaneView {
  readonly root = new Container();
  private readonly turn = new Container();
  private readonly body: Sprite;
  private readonly glow: Sprite;
  private readonly bust: Sprite;
  private readonly canopy: Sprite;
  private readonly prop: Sprite;
  private readonly A: (k: string) => Anim | undefined;
  private readonly seat: Pt;
  private readonly propAt: Pt;
  private readonly gunA: Pt;
  private readonly gunB: Pt;
  private readonly exhaust: Pt;
  private readonly wl: number;
  private propT = 0;
  private smokeT = 0;
  private sprayT = 0;
  private sparkT = 0;
  private gunT = 0;
  private gunAlt = false;
  private lastState = '';
  private wasFiring = false;
  visible = false;
  x = 0;
  y = 0;

  constructor(private readonly h: L3Host) {
    const A = (k: string): Anim | undefined => h.atlas.get(k);
    this.A = A;
    const pb = A('plane.body');
    this.body = sprite(pb, 0);
    this.glow = sprite(pb, 0);
    this.glow.blendMode = 'add';
    this.glow.visible = false;
    this.bust = sprite(A('hero.cockpit.idle'), 0);
    this.canopy = sprite(A('plane.canopy'), 0);
    this.prop = sprite(A('plane.prop.still'), 0);
    this.seat = pt(pb?.meta.seat, [-0.056, 0.345]);
    this.propAt = pt(pb?.meta.prop, [2.577, 0.132]);
    this.gunA = pt(pb?.meta.gunA, [2.532, 0.804]);
    this.gunB = pt(pb?.meta.gunB, [2.859, 0.604]);
    this.exhaust = pt(pb?.meta.exhaust, [1.996, 0.049]);
    this.wl = typeof pb?.meta.waterline === 'number' ? pb.meta.waterline : -1.163;
    this.prop.x = this.propAt[0];
    this.prop.y = -this.propAt[1];
    this.turn.addChild(this.body, this.glow, this.bust, this.canopy, this.prop);
    this.root.addChild(this.turn);
    this.root.visible = false;
    this.root.label = 'l3view';
    h.cast.addChild(this.root);
  }

  update(p: Plane, f: Frame, seaLine: number): void {
    const st = p.state;
    const show = st !== 'gone' && Number.isFinite(p.x) && Number.isFinite(p.y);
    const x = p.px + (p.x - p.px) * f.alpha;
    const y = p.py + (p.y - p.py) * f.alpha;
    const vis = show && x > f.camL - 5 && x < f.camL + f.viewU + 5;
    this.root.visible = vis;
    this.visible = vis;
    this.x = x;
    this.y = y;
    if (st !== this.lastState) {
      this.lastState = st;
      this.sparkT = 0;
    }
    if (!vis) return;
    const A = this.A;
    const dt = f.dt;
    const wreck = st === 'skid' || st === 'wreck';
    const engine = st === 'taxi' || st === 'fly' || st === 'roll' || st === 'burn';
    const hurtArt = p.armourMax > 0 && p.armour < p.armourMax * 0.5 ? A('plane.hurt') : undefined;
    this.root.x = x;
    if (wreck) {
      const sk = A('plane.skid');
      const g = this.h.surface(x, y + 0.5);
      const gy = Number.isFinite(g) && g > -3 ? g : y;
      this.root.y = -gy;
      this.turn.rotation = 0;
      if (sk) setFrame(this.body, sk, 0);
      this.prop.visible = false;
      this.canopy.visible = false;
      const seat = pt(sk?.meta.seat, [-0.139, 1.26]);
      this.placeBust(p, seat, true, -1);
      this.wreckFx(p, x, gy, sk, dt);
      this.flashOver(p);
      return;
    }
    this.root.y = -y;
    this.turn.rotation = -clamp(p.nose, -25, 25) * DEG;
    let rf = -1;
    const ra = A('plane.roll');
    if (st === 'roll' && ra) rf = Math.min(ra.n - 1, Math.floor((clamp(p.t, 0, ROLL_T - 1e-3) / ROLL_T) * ra.n));
    if (rf >= 0 && ra) {
      setFrame(this.body, ra, rf);
      const bustOn = Array.isArray(ra.meta.bust) ? !!(ra.meta.bust as unknown[])[rf] : rf === 0;
      this.canopy.visible = bustOn;
      this.prop.visible = rf === 0;
      this.placeBust(p, this.seat, bustOn, rf);
    } else {
      const base = hurtArt ?? A('plane.body');
      if (base) setFrame(this.body, base, 0);
      this.canopy.visible = true;
      this.prop.visible = true;
      this.placeBust(p, this.seat, true, -1);
    }
    const pa = engine ? A('plane.prop') : A('plane.prop.still');
    if (engine) this.propT += dt * (st === 'burn' ? 0.6 : 1);
    if (pa) setFrame(this.prop, pa, engine ? loopIndex(pa, this.propT) : 0);
    this.flashOver(p);
    this.guns(p, x, y, dt);
    this.trail(p, x, y, dt, hurtArt !== undefined, seaLine);
  }

  private placeBust(p: Plane, seat: Pt, allowed: boolean, rollFrame: number): void {
    const key = p.pilot;
    const b = this.bust;
    if (key === 'none' || !allowed) {
      b.visible = false;
      return;
    }
    const a = this.A('hero.cockpit.' + key) ?? this.A('hero.cockpit.idle');
    if (!a) {
      b.visible = false;
      return;
    }
    const i = ONCE.has(key) ? onceIndex(a, p.pilotT) : loopIndex(a, p.pilotT);
    setFrame(b, a, i);
    b.visible = true;
    b.x = seat[0];
    b.y = -seat[1];
    const over = Array.isArray(a.meta.overCanopy) && !!(a.meta.overCanopy as unknown[])[i];
    const t = this.turn;
    const want = over || rollFrame > 0 ? t.getChildIndex(this.canopy) : t.getChildIndex(this.canopy) - 1;
    if (t.getChildIndex(b) !== want) t.setChildIndex(b, want);
  }

  private flashOver(p: Plane): void {
    const g = this.glow;
    if (p.flash > 0.02) {
      g.visible = true;
      g.texture = this.body.texture;
      g.anchor.copyFrom(this.body.anchor);
      g.scale.copyFrom(this.body.scale);
      g.alpha = Math.min(1, p.flash) * 0.8;
    } else g.visible = false;
  }

  private toWorld(q: Pt, x: number, y: number): Pt {
    const r = this.turn.rotation;
    const c = Math.cos(-r);
    const s = Math.sin(-r);
    return [x + q[0] * c - q[1] * s, y + q[0] * s + q[1] * c];
  }

  private guns(p: Plane, x: number, y: number, dt: number): void {
    const F = this.h.fx;
    if (p.firing && p.state !== 'roll') {
      this.gunT -= dt;
      if (this.gunT <= 0 || !this.wasFiring) {
        this.gunT = 0.07;
        this.gunAlt = !this.gunAlt;
        const m = this.toWorld(this.gunAlt ? this.gunA : this.gunB, x, y);
        const ang = -this.turn.rotation;
        const a = F.get('fx.muzzle_mg') ?? F.get('fx.muzzle');
        if (a) {
          const e = F.extent(a, 4);
          F.fx.playAnim(a, m[0] + Math.cos(ang) * 0.05, m[1] + Math.sin(ang) * 0.05, 0.55 / Math.max(0.05, a.origin === 'center' ? e.w : e.right), { rot: ang, additive: true, limit: 4, life: 0.06 });
        }
        F.light(m[0], m[1], 1.6, 0xffc070, 0.5);
      }
    }
    this.wasFiring = p.firing;
  }

  private trail(p: Plane, x: number, y: number, dt: number, battered: boolean, seaLine: number): void {
    const F = this.h.fx;
    const st = p.state;
    this.smokeT -= dt;
    if ((battered || st === 'burn') && this.smokeT <= 0) {
      const ex = this.toWorld(this.exhaust, x, y);
      if (st === 'burn') {
        this.smokeT = 0.045;
        F.smoke(ex[0] - 0.2, ex[1] + 0.1, 1, 0.55, 0x3a3436);
        F.puff(ex[0], ex[1] + 0.15, 0.45, 0xffa040, 0.25, true);
      } else {
        this.smokeT = 0.12;
        F.smoke(ex[0] - 0.2, ex[1] + 0.1, 1, 0.35, 0x8a8488);
      }
    }
    const floats = y + this.wl;
    this.sprayT -= dt;
    if ((st === 'taxi' || st === 'moored' || (st !== 'roll' && floats - seaLine < 0.25)) && this.sprayT <= 0 && Number.isFinite(seaLine)) {
      const moving = st !== 'moored' && Math.abs(p.vx) + Math.abs(p.vy) > 0.5;
      this.sprayT = moving ? 0.06 : 0.6;
      if (moving) F.splashSmall(x + 1.6 + (Math.random() - 0.5) * 0.4, seaLine, 0.7 + Math.random() * 0.4);
      else F.splashSmall(x + (Math.random() - 0.5) * 3.6, seaLine, 0.35);
    }
  }

  private wreckFx(p: Plane, x: number, gy: number, sk: Anim | undefined, dt: number): void {
    const F = this.h.fx;
    const cowl = pt(sk?.meta.cowl, [2.378, 0.674]);
    this.sparkT += dt;
    this.smokeT -= dt;
    if (p.state === 'skid' && this.sparkT < 1.4) {
      if (this.smokeT <= 0) {
        this.smokeT = 0.04;
        F.sparks(x + (Math.random() - 0.3) * 4.4, gy + 0.05, -1, 3, 0xffd890);
        if (Math.random() < 0.4) F.dust(x - 2 + Math.random() * 4, gy, 1, 0.5);
      }
    } else if (this.smokeT <= 0) {
      this.smokeT = 0.16;
      F.smoke(x + cowl[0], gy + cowl[1] + 0.2, 1, 0.5, 0x6a6266);
    }
  }

  destroy(): void {
    this.root.destroy({ children: true });
  }
}
