import { Container, Sprite } from 'pixi.js';
import type { Anvil } from '../../sim/l3/types';
import type { Anim } from '../atlas';
import { ANVIL } from '../../sim/l3/defs';
import type { Frame, L3Host } from './host';
import { DEG, clamp, loopIndex, onceIndex, pt, setFrame, smooth, sprite, type Pt } from './util';

const ONCE_CMDR = new Set(['hurt', 'bonk']);
const BLAST_PUFFS = 7;

export class AnvilView {
  readonly root = new Container();
  private readonly hatch: Sprite;
  private readonly cmdr: Sprite;
  private readonly body: Sprite;
  private readonly glow: Sprite;
  private readonly barrels: Sprite;
  private readonly barrelGlow: Sprite;
  private readonly lamp = new Container();
  private readonly lampSpr: Sprite;
  private readonly death: Sprite;
  private readonly band: Sprite;
  private readonly bandEdge: Sprite;
  private readonly pool: Sprite;
  private readonly heat: Sprite[] = [];
  private readonly A: (k: string) => Anim | undefined;
  private readonly P: Record<string, Pt> = {};
  private readonly lens: Pt;
  private readonly lampFoot: Pt;
  private readonly muzzleA: Pt;
  private readonly muzzleB: Pt;
  private rise = 0;
  private last = '';
  private smokeT = 0;
  private starT = 0;
  private zapT = 0;
  private blastN = 0;
  private time = 0;
  x = NaN;
  visible = false;

  constructor(private readonly h: L3Host) {
    const A = (k: string): Anim | undefined => h.atlas.get(k);
    this.A = A;
    const ab = A('anvil.body');
    const points = (ab?.meta.points ?? {}) as Record<string, unknown>;
    const at = (n: string, d: Pt): Pt => (this.P[n] = pt(points[n], d));
    at('pivot', [-2.291, 1.65]);
    at('cupola', [1.154, 3.394]);
    at('strike', [-1.756, 2.791]);
    at('smoke1', [-1.164, 2.885]);
    at('smoke2', [2.352, 2.892]);
    at('smoke3', [0.988, 2.149]);
    at('lamp', [-0.135, 3.396]);
    const bp = (A('anvil.barrels')?.meta.points ?? {}) as Record<string, unknown>;
    this.muzzleA = pt(bp.muzzleA, [-4.2, 0.161]);
    this.muzzleB = pt(bp.muzzleB, [-4.2, -0.251]);
    const la = A('anvil.lamp');
    const lp = (la?.meta.points ?? {}) as Record<string, unknown>;
    this.lens = pt(lp.lens, [-0.56, 0.016]);
    this.lampFoot = pt(lp.foot, [-0.168, -0.497]);
    const put = (s: Sprite, p: Pt): Sprite => {
      s.x = p[0];
      s.y = -p[1];
      return s;
    };
    this.hatch = put(sprite(A('anvil.hatch'), 0), this.P.cupola);
    this.cmdr = put(sprite(A('anvil.cmdr.idle'), 0), this.P.cupola);
    this.body = sprite(ab, 0);
    this.glow = sprite(ab, 0);
    this.glow.blendMode = 'add';
    this.glow.visible = false;
    this.barrels = put(sprite(A('anvil.barrels'), 0), this.P.pivot);
    this.barrelGlow = put(sprite(A('anvil.barrels'), 0), this.P.pivot);
    this.barrelGlow.blendMode = 'add';
    this.barrelGlow.visible = false;
    this.lampSpr = sprite(la, 0);
    this.lamp.addChild(this.lampSpr);
    this.lamp.x = this.P.lamp[0] + this.lampFoot[0];
    this.lamp.y = -(this.P.lamp[1] + this.lampFoot[1]);
    this.lampSpr.x = -this.lampFoot[0];
    this.lampSpr.y = this.lampFoot[1];
    this.death = sprite(A('anvil.death'), 0);
    this.death.visible = false;
    for (let i = 0; i < 2; i++) {
      const g = new Sprite(h.tex.dot);
      g.anchor.set(0.5);
      g.blendMode = 'add';
      g.tint = 0xffb060;
      g.visible = false;
      this.heat.push(g);
    }
    this.root.addChild(this.hatch, this.cmdr, this.body, this.glow, this.barrels, this.barrelGlow, this.lamp, this.death, ...this.heat);
    this.root.visible = false;
    this.root.label = 'l3view';
    h.cast.addChild(this.root);
    this.band = new Sprite(h.tex.white);
    this.band.anchor.set(1, 0.5);
    this.band.tint = 0xff5a4a;
    this.band.visible = false;
    this.bandEdge = new Sprite(h.tex.white);
    this.bandEdge.anchor.set(1, 0.5);
    this.bandEdge.tint = 0xff5a4a;
    this.bandEdge.visible = false;
    this.pool = new Sprite(h.tex.dot);
    this.pool.anchor.set(0.5);
    this.pool.blendMode = 'add';
    this.pool.tint = 0xe8f0ff;
    this.pool.visible = false;
    h.below.parent?.addChildAt(this.pool, h.below.parent.getChildIndex(h.below) + 1);
    h.above.addChild(this.band, this.bandEdge);
  }

  private muzzleWorld(q: Pt, x: number, y: number): Pt {
    const r = this.barrels.rotation;
    const c = Math.cos(r);
    const s = Math.sin(r);
    const lx = q[0] * c + q[1] * s;
    const ly = -q[0] * s + q[1] * c;
    return [x + this.P.pivot[0] + lx, y + this.P.pivot[1] + ly];
  }

  update(a: Anvil, f: Frame): void {
    this.time += f.dt;
    const x = a.x;
    const y = Number.isFinite(a.y) ? a.y : 0;
    const vis = Number.isFinite(x) && x > f.camL - 8 && x < f.camL + f.viewU + 8;
    this.x = x;
    this.visible = vis;
    this.root.visible = vis;
    if (!vis) {
      this.band.visible = this.bandEdge.visible = this.pool.visible = false;
      this.h.storm.searchlight(1, 0, 0, 0, false);
      return;
    }
    const A = this.A;
    this.root.x = x;
    this.root.y = -y;
    const st = a.state;
    const entered = st !== this.last;
    this.last = st;
    const dying = st === 'dying' || st === 'dead';
    if (dying) {
      this.drawDeath(a, x, y, f, entered);
      return;
    }
    this.death.visible = false;
    for (const s of [this.hatch, this.body, this.barrels, this.lamp]) s.visible = true;
    const body = a.worn ? A('anvil.body.worn') ?? A('anvil.body') : A('anvil.body');
    if (body) setFrame(this.body, body, 0);
    this.barrels.rotation = clamp(a.barrels, -30, 60) * DEG;
    const ha = A('anvil.hatch');
    const open = typeof ha?.meta.open === 'number' ? ha.meta.open : 5;
    const hk = a.hatch <= 1 ? clamp(a.hatch, 0, 1) : clamp(a.hatch / open, 0, 1);
    if (ha) setFrame(this.hatch, ha, Math.round(hk * open));
    const up = a.cmdr !== 'down' && hk > 0.6;
    this.rise = clamp(this.rise + (up ? 1 : -1) * f.dt * 2.2, 0, 1);
    const r = smooth(this.rise);
    const ck = A('anvil.cmdr.' + (a.cmdr === 'down' ? 'idle' : a.cmdr)) ?? A('anvil.cmdr.idle');
    this.cmdr.visible = r > 0.01;
    if (ck) setFrame(this.cmdr, ck, ONCE_CMDR.has(a.cmdr) ? onceIndex(ck, a.cmdrT) : loopIndex(ck, a.cmdrT));
    this.cmdr.y = -(this.P.cupola[1] - 1.25 * (1 - r));
    const g = this.glow;
    if (a.flash > 0.02) {
      g.visible = true;
      g.texture = this.body.texture;
      g.anchor.copyFrom(this.body.anchor);
      g.scale.copyFrom(this.body.scale);
      g.alpha = Math.min(1, a.flash) * 0.75;
      this.barrelGlow.visible = true;
      this.barrelGlow.texture = this.barrels.texture;
      this.barrelGlow.anchor.copyFrom(this.barrels.anchor);
      this.barrelGlow.scale.copyFrom(this.barrels.scale);
      this.barrelGlow.rotation = this.barrels.rotation;
      this.barrelGlow.alpha = g.alpha;
    } else {
      g.visible = false;
      this.barrelGlow.visible = false;
    }
    this.lights(a, x, y, f);
    this.attacks(a, x, y, f, entered);
    this.wear(a, x, y, f);
  }

  private lights(a: Anvil, x: number, y: number, f: Frame): void {
    const on = a.lamp.on && a.state !== 'dazed';
    const lx = x + this.P.lamp[0] + this.lens[0];
    const ly = y + this.P.lamp[1] + this.lens[1];
    const tx = Number.isFinite(a.lamp.x) ? a.lamp.x : x - 8;
    const ang = Math.atan2(y - ly, tx - lx);
    const aim = on ? ang : Math.PI + 0.05;
    this.lamp.rotation = -(aim - Math.PI);
    if (!on) {
      this.h.storm.searchlight(1, 0, 0, 0, false);
      this.pool.visible = false;
      return;
    }
    const len = Math.hypot(tx - lx, y - ly) + 2.5;
    this.h.storm.searchlight(1, lx, ly, ang, true, len);
    const k = clamp(a.lamp.t, 0, 1);
    const p = this.pool;
    p.visible = true;
    p.x = tx;
    p.y = -y - 0.03;
    p.width = 2.4 + 0.6 * Math.sin(this.time * 6) * k;
    p.height = 0.42;
    p.alpha = 0.35 + 0.35 * k;
    if (k > 0.5) {
      this.zapT -= f.dt;
      if (this.zapT <= 0) {
        this.zapT = 0.22 - 0.12 * k;
        this.h.fx.ringAt(tx, y + 0.05, 0xe8f0ff, 0.9 + k * 0.8);
      }
    }
  }

  private attacks(a: Anvil, x: number, y: number, f: Frame, entered: boolean): void {
    const F = this.h.fx;
    const st = a.state;
    const tele = st === 'salvoTele' || st === 'blastTele';
    const k = tele ? clamp(a.t / 0.8, 0, 1) : 0;
    for (let i = 0; i < 2; i++) {
      const s = this.heat[i];
      s.visible = tele;
      if (!tele) continue;
      const m = this.muzzleWorld(i === 0 ? this.muzzleA : this.muzzleB, 0, 0);
      s.x = m[0];
      s.y = -m[1];
      s.width = s.height = 0.6 + 0.9 * k + 0.15 * Math.sin(this.time * 30 + i);
      s.alpha = 0.35 + 0.5 * k;
    }
    const blastLen = ANVIL.blastLen;
    if (st === 'blastTele') {
      const m = this.muzzleWorld(this.muzzleA, x, y);
      const mb = this.muzzleWorld(this.muzzleB, x, y);
      const yy = y + (ANVIL.blastY0 + ANVIL.blastY1) / 2;
      const pm = 0.5 + 0.5 * Math.abs(Math.sin(this.time * (8 + k * 18)));
      this.band.visible = true;
      this.band.x = Math.min(m[0], mb[0]);
      this.band.y = -yy;
      this.band.width = blastLen;
      this.band.height = ANVIL.blastY1 - ANVIL.blastY0;
      this.band.alpha = 0.1 + 0.16 * k * pm;
      this.bandEdge.visible = true;
      this.bandEdge.x = Math.min(m[0], mb[0]) - blastLen;
      this.bandEdge.y = -yy;
      this.bandEdge.width = 0.08;
      this.bandEdge.height = this.band.height + 0.3;
      this.bandEdge.alpha = 0.5 + 0.4 * pm;
    } else {
      this.band.visible = false;
      this.bandEdge.visible = false;
    }
    if (entered && st === 'salvo') {
      for (const q of [this.muzzleA, this.muzzleB]) {
        const m = this.muzzleWorld(q, x, y);
        const ang = Math.PI - this.barrels.rotation;
        const mb = F.get('fx.muzzle_big');
        if (mb) {
          const e = F.extent(mb, 4);
          F.fx.playAnim(mb, m[0], m[1], 1.4 / Math.max(0.05, mb.origin === 'center' ? e.w : e.right), { rot: ang, additive: true, limit: 4, life: 0.12 });
        }
        F.smokePuffs(m[0] - Math.cos(this.barrels.rotation) * 0.4, m[1] + Math.sin(this.barrels.rotation) * 0.4, 2, 0.7);
        F.light(m[0], m[1], 3.2, 0xffc080, 0.9);
      }
      this.h.shake(0.18);
    }
    if (entered && st === 'blast') {
      const m = this.muzzleWorld(this.muzzleA, x, y);
      const mb = this.muzzleWorld(this.muzzleB, x, y);
      const yy = (m[1] + mb[1]) / 2;
      const big = F.get('fx.muzzle_big');
      if (big) {
        const e = F.extent(big, 4);
        F.fx.playAnim(big, m[0], yy, 3.0 / Math.max(0.05, big.origin === 'center' ? e.w : e.right), { rot: Math.PI, additive: true, limit: 4, life: 0.18 });
      }
      F.light(m[0] - 2.5, yy, 7, 0xffc080, 1);
      const sl = F.get('fx.speedlines');
      if (sl) F.place(sl, m[0] - 3, yy, 'center', 5.5, 0, { flip: true });
      this.h.shake(0.3);
      this.blastN = 0;
    }
    if (st === 'blast' && this.blastN < BLAST_PUFFS) {
      const fp = F.get('fx.flame_puff');
      const m = this.muzzleWorld(this.muzzleA, x, y);
      const mb = this.muzzleWorld(this.muzzleB, x, y);
      const x0 = Math.min(m[0], mb[0]);
      const yy = y + (ANVIL.blastY0 + ANVIL.blastY1) / 2;
      const want = Math.min(BLAST_PUFFS, 1 + Math.floor(a.t / 0.035));
      while (fp && this.blastN < want) {
        const i = this.blastN++;
        const k = i / (BLAST_PUFFS - 1);
        F.place(fp, x0 - 0.35 - k * (blastLen - 0.9), yy + (i % 2 ? 0.16 : -0.1), 'center', 1.05 + 0.55 * k, 0, {});
      }
      if (!fp) this.blastN = BLAST_PUFFS;
    }
    if (st === 'dazed') {
      this.starT -= f.dt;
      if (this.starT <= 0) {
        this.starT = 0.9;
        F.starsAt(x + this.P.cupola[0], y + this.P.cupola[1] + 0.6, 0.9);
      }
      if (entered) {
        const z = F.get('fx.zap_loop');
        if (z) F.place(z, x + this.P.strike[0], y + this.P.strike[1] - 0.6, 'center', 3.2, 0, { additive: true, life: 1.4, fade: 0.3 });
        F.sparks(x + this.P.pivot[0], y + this.P.pivot[1], -1, 10, 0xd8e8ff);
      }
    }
  }

  private wear(a: Anvil, x: number, y: number, f: Frame): void {
    const amt = clamp(a.smoke > 0 ? a.smoke : a.worn ? 0.5 : a.maxHp > 0 && a.hp < a.maxHp * 0.5 ? 0.35 : 0, 0, 1);
    if (amt <= 0) return;
    this.smokeT -= f.dt;
    if (this.smokeT > 0) return;
    this.smokeT = 0.3 - amt * 0.18;
    const pts = [this.P.smoke1, this.P.smoke2, this.P.smoke3];
    const p = pts[Math.floor(Math.random() * pts.length)];
    this.h.fx.smoke(x + p[0], y + p[1] + 0.1, 1, 0.35 + amt * 0.4, 0x4a4246);
  }

  private drawDeath(a: Anvil, x: number, y: number, f: Frame, entered: boolean): void {
    for (const s of [this.hatch, this.cmdr, this.body, this.glow, this.barrels, this.barrelGlow, this.lamp, ...this.heat]) s.visible = false;
    this.band.visible = this.bandEdge.visible = this.pool.visible = false;
    this.h.storm.searchlight(1, 0, 0, 0, false);
    const da = this.A('anvil.death');
    if (!da) return;
    const F = this.h.fx;
    const over = a.state === 'dead' ? clamp(typeof a.over === 'number' ? a.over : a.t / 1.6, 0, 1) : 0;
    const fi = a.state === 'dying' ? Math.floor(Math.max(0, a.deathT) / da.dur) % 2 : Math.min(da.n - 1, 2 + Math.floor(over * (da.n - 2)));
    setFrame(this.death, da, fi);
    this.death.visible = true;
    void entered;
    this.smokeT -= f.dt;
    if (this.smokeT <= 0) {
      this.smokeT = 0.18;
      F.puff(x + (Math.random() - 0.5) * 3, y + 0.3, 0.6, 0xffa040, 0.3, true);
      if (a.state === 'dying' && Math.random() < 0.4) {
        F.explosion(x - 2 + Math.random() * 4, y + 1 + Math.random() * 1.6, 0.9, 0, y, false);
        this.h.shake(0.08);
      }
    }
  }

  destroy(): void {
    this.root.destroy({ children: true });
    this.band.destroy();
    this.bandEdge.destroy();
    this.pool.destroy();
  }
}
