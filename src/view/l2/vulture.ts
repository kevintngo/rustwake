import { Container, Graphics, Sprite } from 'pixi.js';
import type { Vulture } from '../../sim/l2/types';
import type { Anim } from '../atlas';
import { Particles } from '../fx';
import type { L2Frame, L2Host } from './ctx';
import { loopFrame, mk, num, onceFrame, point, rand, setFrame, type Pt, type Shadows } from './parts';

const DEATH_A = 0.8;
const DEATH_B = 1.8;
const DEATH_FD = 0.15;
const DEATH_FADE = 1.8;
const FAR_SCALE = 0.42;
const FAR_MIN = 0.26;
const CUT_MARGIN = 0.3;
const WALL = 'l2_wall_shade';

interface Profile {
  src: unknown;
  top: Float32Array;
}

interface WallRef {
  x: number;
  y: number;
  w: number;
}

export class VultureView {
  readonly root = new Container();
  readonly marks = new Graphics();
  readonly far = new Container();
  readonly smoke = new Particles(72);
  private readonly ship = new Container();
  private readonly rotorR: Sprite;
  private readonly rotorF: Sprite;
  private readonly body: Sprite;
  private readonly bodyFlash: Sprite;
  private readonly bay: Sprite;
  private readonly rope = new Container();
  private readonly ropeTiles: Sprite[] = [];
  private readonly ropeEnd: Sprite;
  private readonly cmdr: Sprite;
  private readonly cmdrFlash: Sprite;
  private readonly door: Sprite;
  private readonly stars: Sprite;
  private readonly dying: Sprite;
  private readonly farS: Sprite;
  private readonly farGlow: Sprite;
  private readonly P: Record<string, Pt> = {};
  private smokeT = 0;
  private washT = 0;
  private boomT = 0;
  private deathT = -1;
  private startX = 0;
  private startY = 0;
  private farX = NaN;
  private farY = 0;
  private farScale = FAR_SCALE;
  private ref: WallRef | null = null;
  private wallV = 0;
  private lastDt = 1 / 60;
  private boomed = false;
  private profile: Profile | null = null;
  private lastState = 'off';
  private hpSeen = -1;
  private ppu = 40;

  constructor(private readonly host: L2Host) {
    const A = host.atlas;
    const body = A.get('vulture.body');
    for (const [k, d] of [
      ['rotorF', [-2.0, 1.54]],
      ['rotorR', [2.42, 1.79]],
      ['door', [-0.62, -0.75]],
      ['belly', [0.3, -1.55]],
      ['rope', [1.96, 0.26]],
      ['skidA', [-3.25, -1.79]],
      ['smoke1', [-0.27, 1.32]],
      ['smoke2', [0.25, 1.3]],
      ['smoke3', [1.91, 1.23]],
    ] as [string, Pt][])
      this.P[k] = point(body, k, d);
    this.root.addChild(this.ship);
    const s = this.ship;
    this.rotorR = mk(s, A.get('vulture.rotor'), 0);
    this.rotorF = mk(s, A.get('vulture.rotor'), 3);
    this.body = mk(s, body, 0);
    this.bodyFlash = mk(s, body, 0);
    this.bodyFlash.blendMode = 'add';
    this.bodyFlash.visible = false;
    this.bay = mk(s, A.get('vulture.bay'), 0);
    s.addChild(this.rope);
    this.ropeEnd = mk(this.rope, A.get('vulture.rope.end'), 0);
    this.cmdr = mk(s, A.get('vulture.cmdr.idle'), 0);
    this.cmdrFlash = mk(s, A.get('vulture.cmdr.idle'), 0);
    this.cmdrFlash.blendMode = 'add';
    this.cmdrFlash.visible = false;
    this.door = mk(s, A.get('vulture.doorframe'), 0);
    this.stars = mk(s);
    this.stars.visible = false;
    this.place(this.rotorR, this.P.rotorR);
    this.place(this.rotorF, this.P.rotorF);
    this.place(this.bay, this.P.belly);
    this.place(this.cmdr, this.P.door);
    this.place(this.cmdrFlash, this.P.door);
    this.rope.x = this.P.rope[0];
    this.rope.y = -this.P.rope[1];
    this.dying = mk(this.root);
    this.dying.visible = false;
    this.farGlow = new Sprite(host.tex.dot);
    this.farGlow.anchor.set(0.5);
    this.farGlow.blendMode = 'add';
    this.farGlow.tint = 0xffa850;
    this.farGlow.visible = false;
    this.far.addChild(this.farGlow);
    this.farS = mk(this.far);
    this.farS.visible = false;
    this.root.visible = false;
  }

  private place(s: Sprite, p: Pt): void {
    s.x = p[0];
    s.y = -p[1];
  }

  update(f: L2Frame, shadows: Shadows, deckAt: (x: number, y: number) => number): void {
    this.ppu = f.ppu;
    this.lastDt = f.dt;
    this.smoke.update(f.dt);
    const v = f.l2.vulture;
    this.marks.clear();
    const st = v.state;
    if (st === 'dying' && this.lastState !== 'dying' && this.lastState !== 'dead' && this.deathT === -1) this.startDeath(v);
    if (st !== 'dying' && st !== 'dead' && this.deathT !== -1) this.endDeath();
    this.lastState = st;
    if (this.deathT >= 0) {
      this.updateDeath(v, f);
      return;
    }
    if (st === 'off' || st === 'dead' || st === 'dying') {
      this.root.visible = false;
      return;
    }
    const x = v.px + (v.x - v.px) * f.alpha;
    const y = v.py + (v.y - v.py) * f.alpha;
    this.root.visible = true;
    this.root.alpha = 1;
    this.ship.visible = true;
    this.dying.visible = false;
    this.ship.x = x;
    this.ship.y = -y;
    this.ship.rotation = -v.tilt;
    this.drawShip(v, f, v.cmdr, v.cmdrT, v.flash);
    this.drawSight(v, f, deckAt);
    const skidY = y + this.P.skidA[1];
    const deck = deckAt(x, skidY);
    const hgt = skidY - deck;
    const k = Math.max(0, 1 - hgt / 4.5);
    shadows.add(x + 0.1, deck, 6.6, k * 0.8, 0.55);
    this.wash(f, x, deck, hgt);
    this.wear(v, f, x, y, v.tilt, v.smoke);
  }

  private drawShip(v: Vulture, f: L2Frame, cmdr: string, cmdrT: number, flash: number): void {
    const A = this.host.atlas;
    const worn = v.half === 2 || v.hp <= v.maxHp * 0.5;
    const body = (worn ? A.get('vulture.body.worn') : undefined) ?? A.get('vulture.body');
    if (body) setFrame(this.body, body, 0);
    this.bodyFlash.visible = !!body && flash > 0.02;
    if (body && this.bodyFlash.visible) {
      setFrame(this.bodyFlash, body, 0);
      this.bodyFlash.alpha = Math.min(1, flash) * 0.6;
    }
    const door = (worn ? A.get('vulture.doorframe.worn') : undefined) ?? A.get('vulture.doorframe');
    if (door) setFrame(this.door, door, 0);
    const rotor = A.get('vulture.rotor');
    const rt = v.rotorT > 0 ? v.rotorT : f.time;
    if (rotor) {
      setFrame(this.rotorR, rotor, loopFrame(rotor, rt));
      setFrame(this.rotorF, rotor, loopFrame(rotor, rt + rotor.dur * 3));
    }
    const bay = A.get('vulture.bay');
    if (bay) setFrame(this.bay, bay, v.bayT > 0 ? onceFrame(bay, v.bayT) : 0);
    this.drawRope(v.rope);
    const ca = A.get('vulture.cmdr.' + cmdr) ?? A.get('vulture.cmdr.idle');
    if (!ca) return;
    const fi = cmdr === 'hurt' || cmdr === 'bonk' || cmdr === 'fire' ? this.onceOr(ca, cmdrT) : loopFrame(ca, cmdrT > 0 ? cmdrT : f.time);
    setFrame(this.cmdr, ca, fi);
    this.cmdrFlash.visible = flash > 0.02;
    if (this.cmdrFlash.visible) {
      setFrame(this.cmdrFlash, ca, fi);
      this.cmdrFlash.alpha = Math.min(1, flash) * 0.6;
    }
    const stars = cmdr === 'dazed' || cmdr === 'bonk' ? A.get('fx.stars') : undefined;
    const ht = ca.headTop;
    const hx = ht ? ht[fi * 2] : NaN;
    const hy = ht ? ht[fi * 2 + 1] : NaN;
    this.stars.visible = !!stars && !Number.isNaN(hx);
    if (stars && this.stars.visible) {
      setFrame(this.stars, stars, loopFrame(stars, f.time), 0.7, 0.7);
      this.stars.x = this.P.door[0] + hx;
      this.stars.y = -(this.P.door[1] + hy + 0.1);
    }
  }

  private onceOr(a: Anim, t: number): number {
    const fi = Math.floor(Math.max(0, t) / a.dur);
    if (fi < a.n) return fi;
    if (a.loop) return fi % a.n;
    return a.loopFrom >= 0 ? a.loopFrom + ((fi - a.n) % (a.n - a.loopFrom)) : a.n - 1;
  }

  private drawRope(len: number): void {
    const A = this.host.atlas;
    const ra = A.get('vulture.rope');
    const ea = A.get('vulture.rope.end');
    const on = len > 0.05 && !!ra;
    this.rope.visible = on;
    if (!on || !ra) return;
    const tile = Math.max(0.2, num(ra.meta.tile, ra.maxH || 0.797));
    const endH = ea ? ea.maxH : 0;
    const body = Math.max(0, len - endH);
    let n = 0;
    for (let y = 0; y < body - 0.01 && n < 40; y += tile, n++) {
      let s = this.ropeTiles[n];
      if (!s) {
        s = mk(this.rope, ra, 0);
        this.rope.addChildAt(s, 0);
        this.ropeTiles.push(s);
      }
      s.visible = true;
      setFrame(s, ra, 0);
      s.y = Math.min(y, Math.max(0, body - tile));
    }
    for (let i = n; i < this.ropeTiles.length; i++) this.ropeTiles[i].visible = false;
    this.ropeEnd.visible = !!ea;
    if (ea) {
      setFrame(this.ropeEnd, ea, 0);
      this.ropeEnd.y = body;
    }
  }

  private drawSight(v: Vulture, f: L2Frame, deckAt: (x: number, y: number) => number): void {
    const s = v.sight;
    if (!s || !s.on) return;
    const g = this.marks;
    const blink = Math.floor(f.time * 14) % 2 === 0;
    const x0 = Math.min(s.x0, s.x1);
    const x1 = Math.max(s.x0, s.x1);
    const roofs = v.state === 'rake' || v.state === 'rakeTele';
    const yAt = (x: number): number => (roofs ? deckAt(x, 4.2) + 0.05 : s.y);
    const step = 0.2;
    let py = yAt(x0);
    g.moveTo(x0, -py);
    for (let x = x0 + step; x < x1 + step; x += step) {
      const q = Math.min(x, x1);
      const y = yAt(q);
      if (Math.abs(y - py) > 0.3) g.moveTo(q, -y);
      else g.lineTo(q, -y);
      py = y;
    }
    g.stroke({ width: 0.06, color: 0xff3a30, alpha: blink ? 0.95 : 0.65 });
    for (let x = x0; x <= x1 + 0.01; x += 0.6) {
      const y = yAt(x);
      g.moveTo(x, -y - 0.18).lineTo(x, -y + 0.03).stroke({ width: 0.05, color: 0xff5a40, alpha: 0.85 });
    }
    g.circle(s.x1, -yAt(s.x1), blink ? 0.15 : 0.11).fill({ color: 0xff4038, alpha: 0.95 });
  }

  private wash(f: L2Frame, x: number, deck: number, hgt: number): void {
    if (hgt > 2.8 || hgt < -0.2) return;
    this.washT -= f.dt;
    if (this.washT > 0) return;
    this.washT = 0.07;
    const side = rand(f.time * 3.1) < 0.5 ? -1 : 1;
    const p = this.host.fx.particles.get(this.host.tex.puff, false, true);
    p.x = x + side * (0.5 + rand(f.time * 7.3) * 2.2);
    p.y = deck + 0.05;
    p.vx = side * (2.5 + rand(f.time * 5.1) * 2) + f.roadV * 0.2;
    p.vy = 0.15;
    p.drag = 2.5;
    p.life = 0.55;
    p.s0 = 0.25;
    p.s1 = 0.8;
    p.a0 = 0.3 * (1 - Math.max(0, hgt) / 2.8);
    p.a1 = 0;
    p.s.tint = 0xd9c09a;
  }

  private wear(v: Vulture, f: L2Frame, x: number, y: number, tilt: number, smokeIn: number): void {
    const hp = v.maxHp > 0 ? Math.max(0, v.hp) / v.maxHp : 1;
    const smoke = Math.max(smokeIn, 1 - hp);
    if (this.hpSeen > v.maxHp * 0.5 && v.hp <= v.maxHp * 0.5) {
      this.host.fx.smokePuffs(x + 1.9, y + 1.2, 6, 1.6);
      this.host.fx.sparks(x + 1.9, y + 1.2, 1, 10, 0xffd070);
    }
    this.hpSeen = v.hp;
    if (smoke < 0.2) return;
    this.smokeT -= f.dt;
    if (this.smokeT > 0) return;
    this.smokeT = Math.max(0.05, 0.16 - smoke * 0.1);
    const list: Pt[] = [this.P.smoke3];
    if (smoke > 0.45) list.push(this.P.smoke1);
    if (smoke > 0.7) list.push(this.P.smoke2);
    const c = Math.cos(tilt);
    const sn = Math.sin(tilt);
    for (const q of list) {
      const wx = x + q[0] * c - q[1] * sn;
      const wy = y + q[0] * sn + q[1] * c;
      const p = this.smoke.get(this.host.tex.puff, false);
      p.x = wx + (rand(f.time * 9 + q[0]) - 0.5) * 0.15;
      p.y = wy;
      p.vx = f.roadV * 0.55 + 0.8;
      p.vy = 0.9 + rand(f.time * 4 + q[1]) * 0.5;
      p.drag = 0.6;
      p.life = 1.1;
      p.s0 = 0.3;
      p.s1 = 1.1 + smoke * 0.6;
      p.a0 = 0.45 + smoke * 0.3;
      p.a1 = 0;
      p.vr = 0.6;
      p.s.tint = smoke > 0.6 ? 0x5a5250 : 0x8a8480;
    }
  }

  private startDeath(v: Vulture): void {
    this.deathT = 0;
    this.startX = v.x;
    this.startY = v.y;
    this.farX = NaN;
    this.boomed = false;
    this.boomT = 0;
    this.host.shake(0.35);
  }

  private endDeath(): void {
    this.deathT = -1;
    this.farS.visible = false;
    this.farGlow.visible = false;
    this.dying.visible = false;
    this.ship.visible = true;
  }

  private updateDeath(v: Vulture, f: L2Frame): void {
    this.deathT += f.dt;
    const t = this.deathT;
    const A = this.host.atlas;
    const death = A.get('vulture.death');
    const lx = this.host.lane.x;
    const ly = this.host.lane.y;
    if (t < DEATH_A || !death) {
      const k = Math.min(1, t / DEATH_A);
      this.root.visible = true;
      this.ship.visible = true;
      this.dying.visible = false;
      const x = this.startX + k * 0.8;
      const y = this.startY + k * 0.6 + Math.sin(t * 40) * 0.04;
      this.ship.x = x;
      this.ship.y = -y;
      this.ship.rotation = k * 0.18 + Math.sin(t * 23) * 0.03;
      this.drawShip({ ...v, rope: 0, bayT: 0, half: 2 }, f, 'hurt', t, Math.sin(t * 30) > 0.6 ? 0.6 : 0);
      const slow = A.get('vulture.rotor.slow');
      if (slow) {
        setFrame(this.rotorR, slow, loopFrame(slow, t));
        setFrame(this.rotorF, slow, loopFrame(slow, t + slow.dur * 4));
      }
      this.boomT -= f.dt;
      if (this.boomT <= 0) {
        this.boomT = 0.17;
        this.host.fx.explosion(x + (rand(t * 17.3) - 0.5) * 5, y + (rand(t * 9.1) - 0.3) * 2, 0.8, 0, 0, false);
      }
      this.wear({ ...v, hp: 0 }, f, x, y, -this.ship.rotation, 1);
      if (!death) {
        this.root.alpha = Math.max(0, 1 - Math.max(0, t - DEATH_A) / 0.6);
        if (t > DEATH_A + 0.7) this.root.visible = false;
      }
      return;
    }
    this.ship.visible = false;
    this.root.alpha = 1;
    if (Number.isNaN(this.farX)) this.pickFar(f, death);
    if (t < DEATH_B) {
      const k = (t - DEATH_A) / (DEATH_B - DEATH_A);
      const e = k * k * (3 - 2 * k);
      const x0 = (this.startX + 0.8) * f.ppu + lx;
      const y0 = -(this.startY + 0.6) * f.ppu + ly;
      const px = x0 + (this.farX - x0) * e;
      const py = y0 + (this.farY - y0) * e - Math.sin(e * Math.PI) * 0.3 * f.ppu;
      const sc = 1 + (this.farScale - 1) * e;
      this.root.visible = true;
      this.dying.visible = true;
      setFrame(this.dying, death, 0, sc, sc);
      this.dying.x = (px - lx) / f.ppu;
      this.dying.y = (py - ly) / f.ppu;
      this.dying.rotation = Math.sin(t * 7) * 0.04;
      this.trail(f, this.dying.x, -this.dying.y, sc);
      return;
    }
    this.root.visible = false;
    this.dying.visible = false;
    if (t > DEATH_B + death.n * DEATH_FD + DEATH_FADE + 0.5) this.deathT = -2;
  }

  late(): void {
    this.trackWall(this.root.visible || this.deathT >= 0);
    if (this.deathT < DEATH_B || Number.isNaN(this.farX)) {
      this.farS.visible = false;
      this.farGlow.visible = false;
      return;
    }
    const death = this.host.atlas.get('vulture.death');
    if (!death) return;
    const ppu = this.ppu;
    const ft = this.deathT - DEATH_B;
    const fi = Math.min(death.n - 1, Math.floor(ft / DEATH_FD));
    const end = death.n * DEATH_FD;
    const s = this.farS;
    s.visible = true;
    setFrame(s, death, fi, this.farScale * ppu, this.farScale * ppu);
    s.x = this.farX;
    s.y = this.farY;
    s.alpha = ft < end ? 1 : Math.max(0, 1 - (ft - end) / DEATH_FADE);
    const hitF = Math.max(1, death.n - 4);
    if (!this.boomed && fi >= hitF) {
      this.boomed = true;
      this.host.shake(0.3);
    }
    const g = this.farGlow;
    const gk = this.boomed ? Math.max(0, 1 - (ft - hitF * DEATH_FD) / 1.6) : 0;
    g.visible = gk > 0.01;
    if (g.visible) {
      g.x = this.farX + 0.4 * this.farScale * ppu;
      g.y = this.farY + (death.below - CUT_MARGIN) * this.farScale * ppu;
      g.width = g.height = 7 * ppu * (this.farScale / FAR_SCALE) * (0.7 + 0.5 * (1 - gk));
      g.alpha = 0.85 * gk;
    }
    if (ft > end + DEATH_FADE) {
      s.visible = false;
      g.visible = false;
    }
  }

  private trackWall(on: boolean): void {
    const r = on ? this.wallRef() : null;
    if (r && this.ref) {
      let dx = r.x - this.ref.x;
      if (r.w > 1) dx -= Math.round(dx / r.w) * r.w;
      const dt = Math.max(1 / 240, this.lastDt);
      this.wallV += (dx / dt - this.wallV) * 0.15;
      if (!Number.isNaN(this.farX)) {
        this.farX += dx;
        this.farY += r.y - this.ref.y;
      }
    }
    if (!r) this.wallV = 0;
    this.ref = r;
  }

  private trail(f: L2Frame, x: number, y: number, sc: number): void {
    this.smokeT -= f.dt;
    if (this.smokeT > 0) return;
    this.smokeT = 0.05;
    const p = this.smoke.get(this.host.tex.puff, false);
    p.x = x + 2.0 * sc;
    p.y = y + 1.2 * sc;
    p.vx = f.roadV * 0.3;
    p.vy = 0.6;
    p.drag = 0.5;
    p.life = 1.0;
    p.s0 = 0.5 * sc;
    p.s1 = 1.6 * sc;
    p.a0 = 0.5;
    p.a1 = 0;
    p.s.tint = 0x6a625e;
  }

  private pickFar(f: L2Frame, death: Anim): void {
    const cut = death.below;
    const tall = (death.above + death.below - CUT_MARGIN) * f.ppu;
    const half = (death.maxW * FAR_SCALE * f.ppu) / 2;
    const fly = DEATH_B - DEATH_A;
    const show = fly + 5 * DEATH_FD + 0.6;
    const want = f.vw * 0.7;
    let best = NaN;
    let bestY = 0;
    let bestSc = FAR_SCALE;
    let bestScore = Infinity;
    for (let i = 0; i <= 40; i++) {
      const cx = f.vw * (0.1 + 1.6 * (i / 40));
      let lo = -Infinity;
      let hi = Infinity;
      for (let k = -2; k <= 2; k++) {
        const r = this.ridgeAt(cx + (k / 2) * half * 0.8);
        if (!Number.isFinite(r)) continue;
        lo = Math.max(lo, r);
        hi = Math.min(hi, r);
      }
      if (!Number.isFinite(lo)) continue;
      const sc = Math.max(FAR_MIN, Math.min(FAR_SCALE, (hi * 0.95) / tall));
      const ax = cx + this.wallV * fly;
      const ex = cx + this.wallV * show;
      const out = Math.max(0, f.vw * 0.15 - ax, ax - f.vw * 0.95) + Math.max(0, f.vw * 0.08 - ex, ex - f.vw * 0.97);
      const high = Math.max(0, FAR_MIN * tall * 0.8 - hi);
      const low = Math.max(0, lo - f.vh * 0.6);
      const score = (lo - hi) / f.ppu + (Math.abs(ax - want) / f.ppu) * 0.05 + ((out + high + low) / f.ppu) * 4 + (FAR_SCALE - sc) * 12;
      if (score < bestScore) {
        bestScore = score;
        best = cx;
        bestY = lo;
        bestSc = sc;
      }
    }
    if (Number.isNaN(best)) {
      best = f.vw * 0.62;
      bestY = f.vh * 0.36;
      bestSc = FAR_SCALE;
    }
    this.farX = best;
    this.farScale = bestSc;
    this.farY = bestY - (cut - CUT_MARGIN) * bestSc * f.ppu;
  }

  private wallSprites(): Sprite[] {
    const wall = this.host.parallax.picture(WALL);
    if (!wall) return [];
    const out: Sprite[] = [];
    const walk = (c: Container, depth: number): void => {
      if (!c.visible || c.alpha < 0.05) return;
      for (const ch of c.children) {
        if (ch instanceof Sprite) {
          if (ch.visible && ch.alpha > 0.05 && ch.texture.source === wall.source) out.push(ch);
        } else if (depth < 2) walk(ch as Container, depth + 1);
      }
    };
    walk(this.host.parallax.layer('mid'), 0);
    return out;
  }

  private wallRef(): WallRef | null {
    let best: Sprite | null = null;
    for (const s of this.wallSprites()) if (!best || Math.abs(s.width) > Math.abs(best.width)) best = s;
    if (!best) return null;
    const fr = best.texture.frame;
    const src = best.texture.source;
    const full = (Math.abs(best.width) * src.width) / Math.max(1, fr.width);
    const fullH = (Math.abs(best.height) * src.height) / Math.max(1, fr.height);
    const left = best.x - best.anchor.x * Math.abs(best.width) - (fr.x / Math.max(1, src.width)) * full;
    const top = best.y - best.anchor.y * Math.abs(best.height) - (fr.y / Math.max(1, src.height)) * fullH;
    return { x: left, y: top, w: full };
  }

  private ridgeAt(screenX: number): number {
    let best = NaN;
    for (const s of this.wallSprites()) {
      const prof = this.wallProfile(s.texture.source as unknown as { resource?: unknown; width: number; height: number });
      if (!prof) return NaN;
      const fr = s.texture.frame;
      const w = Math.abs(s.width);
      const h = Math.abs(s.height);
      const left = s.x - s.anchor.x * w;
      if (screenX < left || screenX > left + w) continue;
      let u = (screenX - left) / w;
      if (s.scale.x < 0) u = 1 - u;
      const srcW = s.texture.source.width || 1;
      const srcH = s.texture.source.height || 1;
      const col = Math.max(0, Math.min(prof.top.length - 1, Math.floor(((fr.x + u * fr.width) / srcW) * prof.top.length)));
      const rowPx = prof.top[col] * srcH;
      const top = s.y - s.anchor.y * h;
      const y = top + ((Math.max(fr.y, rowPx) - fr.y) / Math.max(1, fr.height)) * h;
      if (Number.isNaN(best) || y < best) best = y;
    }
    return best;
  }

  private wallProfile(src: { resource?: unknown; width: number; height: number }): Profile | null {
    if (this.profile && this.profile.src === src) return this.profile;
    const img = src.resource as CanvasImageSource | undefined;
    if (!img || typeof document === 'undefined') return null;
    const W = 512;
    const H = 256;
    const cv = document.createElement('canvas');
    cv.width = W;
    cv.height = H;
    const g = cv.getContext('2d', { willReadFrequently: true });
    if (!g) return null;
    try {
      g.drawImage(img, 0, 0, W, H);
      const d = g.getImageData(0, 0, W, H).data;
      const top = new Float32Array(W);
      for (let x = 0; x < W; x++) {
        let y = 0;
        while (y < H && d[(y * W + x) * 4 + 3] < 128) y++;
        top[x] = y / H;
      }
      this.profile = { src, top };
      return this.profile;
    } catch {
      return null;
    }
  }

  reset(): void {
    this.endDeath();
    this.smoke.clear();
    this.ref = null;
    this.wallV = 0;
    this.lastState = 'off';
    this.hpSeen = -1;
    this.root.visible = false;
  }

  destroy(): void {
    this.root.destroy({ children: true });
    this.marks.destroy();
    this.far.destroy({ children: true });
    this.smoke.normal.destroy({ children: true });
    this.smoke.add.destroy({ children: true });
    this.smoke.back.destroy({ children: true });
  }
}
