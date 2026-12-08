import { Container, Graphics, Sprite, Texture } from 'pixi.js';
import type { Anim, Atlas } from './atlas';
import type { Effects } from './effects';
import type { Parallax } from './parallax';
import type { SeaView } from './sea';
import type { Tex } from './textures';

interface Drop {
  s: Sprite;
  x: number;
  y: number;
  v: number;
  len: number;
  a: number;
  floor: number;
}

interface Splash {
  s: Sprite;
  t: number;
  life: number;
  sea: boolean;
  w: number;
  x: number;
  y: number;
}

interface Lamp {
  x: number;
  y: number;
  dx: number;
  dy: number;
  cone: Sprite;
  glow: Sprite;
  pool: Sprite;
  wet: Sprite;
  sea: Sprite[];
  ph: number;
}

interface Beam {
  s: Sprite;
  lens: Sprite;
  on: boolean;
}

interface CableDef {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
  sag: number;
}

interface Strike {
  x: number;
  y: number;
  t: number;
  live: number;
  fell: boolean;
}

const RAIN_TINT = 0xc4d4f4;
const SLANT = 0.24;
const FLASH_TINT = 0xdcd6ff;
const FLASH_MAX = 0.4;
const SKY_LIFT_MAX = 0.62;
const LAMP_TINT = 0xffc27a;
const BEAM_TINT = 0xe4ecff;
const MAX_LAMPS = 8;
const MAX_BEAMS = 4;
const MAX_STRIKES = 4;

function rng(seed: number): () => number {
  let s = seed >>> 0 || 1;
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function canvasTex(w: number, h: number, px: (u: number, v: number) => number): Texture {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d')!;
  const img = g.createImageData(w, h);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const a = Math.max(0, Math.min(1, px((x + 0.5) / w, (y + 0.5) / h)));
      const i = (y * w + x) * 4;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = 255;
      img.data[i + 3] = Math.round(a * 255);
    }
  }
  g.putImageData(img, 0, 0);
  return Texture.from(c);
}

export class Storm {
  readonly far = new Container();
  readonly near = new Container();
  readonly back = new Container();
  readonly top = new Container();
  readonly flashSpr: Sprite;
  ground: (x: number) => number = () => 0;
  flashNow = 0;
  enabled = true;

  private readonly rand = rng(77);
  private readonly drops: Drop[] = [];
  private readonly nearDrops: Drop[] = [];
  private readonly splashes: Splash[] = [];
  private readonly lamps: Lamp[] = [];
  private readonly beams: Beam[] = [];
  private readonly cableG: (Graphics | undefined)[] = [];
  private readonly cableShape: ({ dx: number; dy: number; sag: number } | undefined)[] = [];
  private readonly strikes: Strike[] = [];
  private readonly ring: Sprite[] = [];
  private readonly crackle = new Graphics();
  private readonly skyLift: Sprite;
  private readonly boltG = new Graphics();
  private readonly seaUnder = new Container();
  private readonly seaOver = new Container();
  private readonly texRain: Texture;
  private readonly texCone: Texture;
  private readonly texBeam: Texture;
  private readonly texSplash: Texture;
  private flashAge = 9;
  private flashK = 0;
  private boltAge = 9;
  private time = 0;
  private density = 0;
  private lastCam = NaN;
  private crackleT = 0;
  private phone = false;
  private readonly zap: Anim | undefined;
  private readonly boltArt: Anim | undefined;

  constructor(
    atlas: Atlas,
    private readonly tex: Tex,
    private readonly fxd: Effects,
    parallax: Parallax,
    private readonly sea: SeaView,
  ) {
    this.zap = atlas.get('fx.zap_loop');
    this.boltArt = atlas.get('fx.bolt_strike');
    this.texRain = canvasTex(4, 64, (u, v) => (1 - Math.abs(u - 0.5) * 2) ** 0.6 * (0.15 + 0.85 * v ** 1.6));
    this.texCone = canvasTex(192, 96, (u, v) => {
      const across = (v - 0.5) * 2;
      const wd = 0.1 + 0.9 * u;
      return (1 - u) ** 1.5 * Math.exp(-((across / wd) ** 2) * 2.6) * Math.min(1, u * 14);
    });
    this.texBeam = canvasTex(256, 64, (u, v) => {
      const across = (v - 0.5) * 2;
      const wd = 0.22 + 0.78 * u;
      return (1 - u) ** 0.9 * Math.exp(-((across / wd) ** 2) * 3.2) * Math.min(1, u * 30);
    });
    this.texSplash = canvasTex(32, 16, (u, v) => {
      const dx = (u - 0.5) * 2;
      const dy = (v - 0.75) * 4;
      const r = Math.sqrt(dx * dx + dy * dy);
      return Math.exp(-((r - 0.8) ** 2) * 30) * (v > 0.55 ? 1 : 0.35);
    });

    for (let i = 0; i < 120; i++) this.drops.push(this.drop(this.far));
    for (let i = 0; i < 70; i++) this.nearDrops.push(this.drop(this.near));
    for (let i = 0; i < 50; i++) {
      const s = new Sprite(this.texSplash);
      s.anchor.set(0.5, 0.75);
      s.blendMode = 'add';
      s.tint = RAIN_TINT;
      s.visible = false;
      this.splashes.push({ s, t: 0, life: 0, sea: false, w: 0, x: 0, y: 0 });
    }
    for (let i = 0; i < MAX_STRIKES; i++) {
      const r = new Sprite(tex.ring);
      r.anchor.set(0.5);
      r.blendMode = 'add';
      r.tint = 0xe4f0ff;
      r.visible = false;
      this.top.addChild(r);
      this.ring.push(r);
    }
    this.top.addChild(this.crackle);
    this.crackle.blendMode = 'add';
    parallax.seaFront.addChild(this.seaUnder);
    sea.over.addChild(this.seaOver);
    this.skyLift = new Sprite(tex.white);
    this.skyLift.blendMode = 'add';
    this.skyLift.tint = 0xb8b0ff;
    this.skyLift.visible = false;
    parallax.skyFx.addChild(this.skyLift, this.boltG);
    this.boltG.blendMode = 'add';
    this.flashSpr = new Sprite(tex.white);
    this.flashSpr.blendMode = 'add';
    this.flashSpr.tint = FLASH_TINT;
    this.flashSpr.visible = false;
  }

  private drop(parent: Container): Drop {
    const s = new Sprite(this.texRain);
    s.anchor.set(0.5, 1);
    s.blendMode = 'add';
    s.tint = RAIN_TINT;
    s.rotation = SLANT;
    s.visible = false;
    parent.addChild(s);
    return { s, x: 0, y: -1, v: 0, len: 0, a: 0, floor: 0 };
  }

  setPhone(phone: boolean): void {
    this.phone = phone;
  }

  get live(): number {
    let n = 0;
    for (const d of this.drops) if (d.s.visible) n++;
    for (const d of this.nearDrops) if (d.s.visible) n++;
    for (const s of this.splashes) if (s.life > 0) n++;
    return n;
  }

  flash(strength = 1): void {
    const k = Math.max(0, Math.min(1, strength));
    if (this.flashAge < 0.35 && k <= this.flashK * this.env(this.flashAge)) return;
    this.flashK = k;
    this.flashAge = 0;
  }

  bolt(strength = 1, sx = NaN): void {
    this.boltAge = 0;
    this.boltAt = Number.isFinite(sx) ? sx : 0.12 + this.rand() * 0.76;
    this.boltDirty = true;
    this.flash(strength);
  }

  private boltAt = 0.5;
  private boltDirty = false;

  strike(x: number, y: number, warn = 1, live = 1.5): void {
    let s = this.strikes.find((q) => q.t <= -q.live);
    if (!s) {
      if (this.strikes.length >= MAX_STRIKES) return;
      s = { x, y, t: 0, live, fell: false };
      this.strikes.push(s);
    }
    s.x = x;
    s.y = y;
    s.t = Math.max(0.05, warn);
    s.live = live;
    s.fell = false;
  }

  setLamps(list: { x: number; y: number; dx: number; dy: number }[]): void {
    for (let i = 0; i < MAX_LAMPS; i++) {
      const d = list[i];
      let L = this.lamps[i];
      if (!d) {
        if (L) L.cone.visible = L.glow.visible = L.pool.visible = L.wet.visible = false;
        if (L) for (const s of L.sea) s.visible = false;
        continue;
      }
      if (!L) {
        const mk = (t: Texture, parent: Container, tint: number): Sprite => {
          const s = new Sprite(t);
          s.blendMode = 'add';
          s.tint = tint;
          s.visible = false;
          parent.addChild(s);
          return s;
        };
        L = {
          x: 0,
          y: 0,
          dx: 1,
          dy: 0,
          cone: mk(this.texCone, this.back, LAMP_TINT),
          glow: mk(this.tex.dot, this.back, 0xffd9a0),
          pool: mk(this.tex.dot, this.back, LAMP_TINT),
          wet: mk(this.tex.dot, this.back, 0xffe2b8),
          sea: [],
          ph: i * 1.7,
        };
        L.cone.anchor.set(0, 0.5);
        L.glow.anchor.set(0.5);
        L.pool.anchor.set(0.5);
        L.wet.anchor.set(0.5);
        for (let k = 0; k < 6; k++) L.sea.push(mk(this.tex.dot, this.seaUnder, 0xffcf96));
        for (const s of L.sea) s.anchor.set(0.5);
        this.lamps[i] = L;
      }
      const n = Math.hypot(d.dx, d.dy) || 1;
      L.x = d.x;
      L.y = d.y;
      L.dx = d.dx / n;
      L.dy = d.dy / n;
    }
    this.nLamps = Math.min(MAX_LAMPS, list.length);
  }

  private nLamps = 0;

  searchlight(i: number, x: number, y: number, angle: number, on = true, len = 15): void {
    if (i < 0 || i >= MAX_BEAMS) return;
    let b = this.beams[i];
    if (!b) {
      const s = new Sprite(this.texBeam);
      s.anchor.set(0, 0.5);
      s.blendMode = 'add';
      s.tint = BEAM_TINT;
      const lens = new Sprite(this.tex.dot);
      lens.anchor.set(0.5);
      lens.blendMode = 'add';
      lens.tint = 0xf4f8ff;
      this.back.addChild(s, lens);
      b = { s, lens, on };
      this.beams[i] = b;
    }
    b.on = on;
    b.s.visible = b.lens.visible = on;
    if (!on) return;
    b.s.x = b.lens.x = x;
    b.s.y = b.lens.y = -y;
    b.s.rotation = -angle;
    b.s.scale.set(len / this.texBeam.width, 2.6 / this.texBeam.height);
    b.s.alpha = 0.34;
    b.lens.width = b.lens.height = 0.9;
    b.lens.alpha = 0.8;
  }

  cable(i: number, def: CableDef | null): void {
    if (i < 0 || i > 255) return;
    let g = this.cableG[i];
    if (!def || !Number.isFinite(def.x0 + def.y0 + def.x1 + def.y1 + def.sag)) {
      if (g) g.visible = false;
      return;
    }
    if (!g) {
      g = new Graphics();
      this.back.addChild(g);
      this.cableG[i] = g;
    }
    g.visible = true;
    g.position.set(def.x0, -def.y0);
    const dx = def.x1 - def.x0;
    const dy = def.y1 - def.y0;
    const o = this.cableShape[i];
    if (o && o.dx === dx && o.dy === dy && o.sag === def.sag) return;
    this.cableShape[i] = { dx, dy, sag: def.sag };
    g.clear();
    const N = 18;
    const path = (lift: number): void => {
      for (let k = 0; k <= N; k++) {
        const t = k / N;
        const x = dx * t;
        const y = dy * t - def.sag * 4 * t * (1 - t);
        if (k === 0) g.moveTo(x, -y - lift);
        else g.lineTo(x, -y - lift);
      }
    };
    path(0);
    g.stroke({ width: 0.06, color: 0x120e18, alpha: 0.95 });
    path(0.02);
    g.stroke({ width: 0.022, color: 0xd8c6a4, alpha: 0.7 });
  }

  clear(): void {
    this.flashAge = this.boltAge = 9;
    for (const s of this.strikes) s.t = -s.live - 1;
    for (const r of this.ring) r.visible = false;
    this.crackle.clear();
    for (const s of this.splashes) {
      s.life = 0;
      s.s.visible = false;
    }
  }

  private env(a: number): number {
    if (a < 0) return 0;
    const b1 = Math.exp(-a / 0.04);
    const r2 = a < 0.09 ? 0 : a < 0.12 ? (a - 0.09) / 0.03 : 1;
    const b2 = a < 0.09 ? 0 : 0.78 * r2 * Math.exp(-Math.max(0, a - 0.12) / 0.16);
    return Math.max(b1, b2);
  }

  update(dt: number, rain: number, camC: number, viewW: number, viewH: number, ppu: number, gy: number, sx: number, sy: number, horizonY: number): void {
    this.time += dt;
    const on = this.enabled;
    this.flashAge += dt;
    const f = on ? this.flashK * this.env(this.flashAge) : 0;
    this.flashNow = f;
    const fs = this.flashSpr;
    fs.visible = f > 0.004;
    if (fs.visible) {
      fs.x = fs.y = -10;
      fs.width = viewW + 20;
      fs.height = viewH + 20;
      fs.alpha = Math.min(FLASH_MAX, f * FLASH_MAX);
    }
    const sl = this.skyLift;
    sl.visible = f > 0.004;
    if (sl.visible) {
      sl.x = sl.y = -10;
      sl.width = viewW + 20;
      sl.height = viewH + 20;
      sl.alpha = Math.min(SKY_LIFT_MAX, f * SKY_LIFT_MAX);
    }
    this.boltAge += dt;
    if (this.boltDirty) {
      this.boltDirty = false;
      this.drawBolt(viewW, horizonY);
    }
    const bv = on && this.boltAge < 0.34;
    this.boltG.visible = bv;
    if (bv) this.boltG.alpha = this.boltAge < 0.06 ? 1 : this.boltAge < 0.1 ? 0.15 : Math.max(0, 1 - (this.boltAge - 0.1) / 0.24);

    const want = on ? Math.max(0, Math.min(1, rain)) : 0;
    this.density += (want - this.density) * Math.min(1, dt * 2);
    const camDx = Number.isFinite(this.lastCam) ? (camC - this.lastCam) * ppu : 0;
    this.lastCam = camC;
    const nFar = Math.round((this.phone ? 70 : 120) * this.density);
    const nNear = Math.round((this.phone ? 40 : 70) * this.density);
    const lit = 1 + f * 1.6;
    this.rain(this.drops, nFar, dt, camDx * 0.55, viewW, viewH, ppu, 0.42, 0.7, 15, 0.1, 0.2, 1, lit, false, camC, gy, sy);
    this.rain(this.nearDrops, nNear, dt, camDx * 1.0, viewW, viewH, ppu, 0.85, 1.35, 24, 0.18, 0.34, 1.6, lit, true, camC, gy, sy);
    const nSpl = this.phone ? 30 : 50;
    const rate = this.density * (this.phone ? 34 : 56);
    let budget = rate * dt;
    while (budget > 0 && on) {
      if (budget < 1 && this.rand() > budget) break;
      budget -= 1;
      this.spawnSplash(camC, viewW, ppu, nSpl);
    }
    for (const s of this.splashes) {
      if (s.life <= 0) continue;
      s.t += dt;
      if (s.t >= s.life) {
        s.life = 0;
        s.s.visible = false;
        continue;
      }
      const k = s.t / s.life;
      const sp = s.s;
      if (s.sea) {
        sp.x = viewW / 2 + (s.x - camC) * ppu + sx;
        sp.y = gy + sy - s.y * ppu;
        sp.width = s.w * ppu * (0.5 + 0.8 * k);
        sp.height = s.w * ppu * 0.32 * (0.5 + 0.8 * k);
      } else {
        sp.x = s.x;
        sp.y = -s.y;
        sp.width = s.w * (0.45 + 0.75 * k);
        sp.height = s.w * 0.5 * (0.5 + 0.9 * k);
      }
      sp.alpha = (1 - k) * 0.55 * lit;
    }

    for (let i = 0; i < this.lamps.length; i++) {
      const L = this.lamps[i];
      const vis = on && i < this.nLamps;
      L.cone.visible = L.glow.visible = L.pool.visible = L.wet.visible = vis;
      for (const s of L.sea) s.visible = false;
      if (!vis) continue;
      const flick = 1 + 0.03 * Math.sin(this.time * 23 + L.ph) * Math.sin(this.time * 7.1 + L.ph);
      L.cone.x = L.x;
      L.cone.y = -L.y;
      L.cone.rotation = Math.atan2(-L.dy, L.dx);
      L.cone.scale.set(5.6 / this.texCone.width, 3.4 / this.texCone.height);
      L.cone.alpha = 0.2 * flick;
      L.glow.x = L.x;
      L.glow.y = -L.y;
      L.glow.width = L.glow.height = 1.1;
      L.glow.alpha = 0.42 * flick;
      const gy0 = this.ground(L.x);
      const g0 = Number.isFinite(gy0) ? gy0 : 0;
      const tHit = L.dy < -0.05 ? Math.min(4, (L.y - g0) / -L.dy) : 3;
      const px = L.x + L.dx * tHit * 0.8;
      const pg = this.ground(px);
      L.pool.visible = Number.isFinite(pg);
      L.pool.x = px;
      L.pool.y = -(Number.isFinite(pg) ? pg : g0) - 0.02;
      L.pool.width = 3.4;
      L.pool.height = 0.34;
      L.pool.alpha = 0.2 * flick;
      L.wet.x = L.x + L.dx * 0.6;
      L.wet.y = -g0 + 0.035;
      L.wet.width = 1.5;
      L.wet.height = 0.1;
      L.wet.alpha = 0.34 * flick;
      const line = this.sea.on ? this.sea.line : NaN;
      if (!Number.isFinite(line)) continue;
      const parent = this.sea.slotAt(L.x) === 'over' ? this.seaOver : this.seaUnder;
      for (let k = 0; k < L.sea.length; k++) {
        const s = L.sea[k];
        if (s.parent !== parent) parent.addChild(s);
        const yU = line - 0.25 - k * 0.32;
        const wob = Math.sin(this.time * (2.1 + k * 0.37) + L.ph + k) * 0.12;
        s.visible = true;
        s.x = viewW / 2 + (L.x + wob - camC) * ppu + sx;
        s.y = gy + sy - yU * ppu;
        s.width = (0.9 - k * 0.09 + Math.abs(wob)) * ppu;
        s.height = Math.max(2, 0.07 * ppu);
        s.alpha = (0.3 - k * 0.04) * flick;
      }
    }

    this.crackleT -= dt;
    const redraw = this.crackleT <= 0;
    if (redraw) {
      this.crackleT = 1 / 20;
      this.crackle.clear();
    }
    for (let i = 0; i < this.strikes.length; i++) {
      const s = this.strikes[i];
      const r = this.ring[i];
      if (s.t <= -s.live) {
        r.visible = false;
        continue;
      }
      s.t -= dt;
      if (s.t > 0) {
        const k = 1 - Math.min(1, s.t);
        const flick = 0.55 + 0.45 * Math.abs(Math.sin(this.time * (14 + k * 30)));
        r.visible = on;
        r.x = s.x;
        r.y = -s.y;
        r.width = r.height = 1.5 - 0.45 * k;
        r.alpha = flick * 0.85;
        if (redraw && on) this.sparkRing(s.x, s.y, 0.7 - 0.2 * k);
      } else {
        r.visible = false;
        if (!s.fell) {
          s.fell = true;
          if (this.boltArt) this.fxd.place(this.boltArt, s.x, s.y, 'bottom', 0, 0, { additive: true, fade: 0.1 });
          this.fxd.light(s.x, s.y + 1, 5, 0xd8d0ff, 0.9);
          if (this.zap) this.fxd.place(this.zap, s.x, s.y + 0.35, 'center', 1.2, 0, { additive: true, life: s.live, fade: 0.3 });
          this.flash(0.95);
        }
      }
    }
  }

  private rain(pool: Drop[], n: number, dt: number, camDx: number, viewW: number, viewH: number, ppu: number, l0: number, l1: number, v: number, a0: number, a1: number, wPx: number, lit: number, near: boolean, camC: number, gy: number, sy: number): void {
    const vx = -Math.sin(SLANT);
    const vy = Math.cos(SLANT);
    for (let i = 0; i < pool.length; i++) {
      const d = pool[i];
      const s = d.s;
      if (i >= n) {
        s.visible = false;
        d.y = -1;
        continue;
      }
      if (d.y < 0 || !s.visible) this.respawn(d, viewW, viewH, ppu, l0, l1, v, a0, a1, true, near, camC, gy, sy);
      d.x += vx * d.v * ppu * dt - camDx;
      d.y += vy * d.v * ppu * dt;
      if (d.y > d.floor) this.respawn(d, viewW, viewH, ppu, l0, l1, v, a0, a1, false, near, camC, gy, sy);
      if (d.x < -40) d.x += viewW + 80;
      else if (d.x > viewW + 40) d.x -= viewW + 80;
      s.visible = true;
      s.x = d.x;
      s.y = d.y;
      s.scale.set(wPx / this.texRain.width, (d.len * ppu) / this.texRain.height);
      s.alpha = Math.min(0.9, d.a * lit);
    }
  }

  private respawn(d: Drop, viewW: number, viewH: number, ppu: number, l0: number, l1: number, v: number, a0: number, a1: number, anywhere: boolean, near: boolean, camC: number, gy: number, sy: number): void {
    d.len = l0 + (l1 - l0) * this.rand();
    d.v = v * (0.85 + 0.3 * this.rand());
    d.a = a0 + (a1 - a0) * this.rand();
    d.x = this.rand() * (viewW + 80) - 20;
    d.y = anywhere ? this.rand() * viewH : -this.rand() * 40;
    d.floor = viewH + d.len * ppu;
    if (near) {
      const wx = camC + (d.x + (d.floor - d.y) * -Math.tan(SLANT) * 0.5 - viewW / 2) / ppu;
      const g = this.ground(wx);
      if (Number.isFinite(g)) {
        const fy = gy + sy - g * ppu;
        if (fy > d.y + 10 && fy < viewH + 20) d.floor = fy + this.rand() * 0.05 * ppu;
      }
    }
  }

  private spawnSplash(camC: number, viewW: number, ppu: number, cap: number): void {
    let sp: Splash | null = null;
    let used = 0;
    for (const s of this.splashes) {
      if (s.life > 0) used++;
      else if (!sp) sp = s;
    }
    if (!sp || used >= cap) return;
    const x = camC + (this.rand() - 0.5) * (viewW / ppu + 2);
    const g = this.ground(x);
    const line = this.sea.on ? this.sea.line : NaN;
    const onSea = !Number.isFinite(g) || (Number.isFinite(line) && this.rand() < 0.35);
    if (onSea && !Number.isFinite(line)) return;
    sp.t = 0;
    sp.life = 0.16 + this.rand() * 0.12;
    sp.sea = onSea;
    sp.x = x;
    if (onSea) {
      sp.y = line - 0.1 - this.rand() * this.rand() * 1.8;
      sp.w = 0.22 + this.rand() * 0.18;
      const parent = this.sea.slotAt(x) === 'over' ? this.seaOver : this.seaUnder;
      if (sp.s.parent !== parent) parent.addChild(sp.s);
    } else {
      sp.y = g + 0.01;
      sp.w = 0.2 + this.rand() * 0.14;
      if (sp.s.parent !== this.back) this.back.addChild(sp.s);
    }
    sp.s.visible = true;
  }

  private sparkRing(x: number, y: number, r: number): void {
    const g = this.crackle;
    for (let k = 0; k < 3; k++) {
      const a0 = this.rand() * Math.PI * 2;
      const span = 0.5 + this.rand() * 0.6;
      const n = 5;
      for (let j = 0; j <= n; j++) {
        const a = a0 + (span * j) / n;
        const rr = r * (0.85 + this.rand() * 0.3);
        const px = x + Math.cos(a) * rr;
        const py = -(y + Math.sin(a) * rr * 0.75);
        if (j === 0) g.moveTo(px, py);
        else g.lineTo(px, py);
      }
      g.stroke({ width: 0.035, color: 0xe8f4ff, alpha: 0.9 });
    }
  }

  private drawBolt(viewW: number, horizonY: number): void {
    const g = this.boltG;
    g.clear();
    const x0 = this.boltAt * viewW;
    const y1 = Math.max(60, horizonY - 4);
    const x1 = x0 + (this.rand() - 0.5) * y1 * 0.5;
    const main = this.jag(x0, -20, x1, y1, 7, y1 * 0.16);
    const forks: number[][] = [];
    const nf = 1 + Math.floor(this.rand() * 2);
    for (let k = 0; k < nf; k++) {
      const i = 20 + Math.floor(this.rand() * (main.length / 2 - 50));
      const fx = main[i * 2];
      const fy = main[i * 2 + 1];
      const len = (y1 - fy) * (0.3 + this.rand() * 0.3);
      const ang = (this.rand() < 0.5 ? -1 : 1) * (0.5 + this.rand() * 0.5);
      forks.push(this.jag(fx, fy, fx + Math.sin(ang) * len, fy + Math.cos(ang) * len, 5, len * 0.18));
    }
    const pass = (pts: number[], width: number, color: number, alpha: number): void => {
      g.moveTo(pts[0], pts[1]);
      for (let i = 2; i < pts.length; i += 2) g.lineTo(pts[i], pts[i + 1]);
      g.stroke({ width, color, alpha, join: 'round', cap: 'round' });
    };
    for (const p of [main, ...forks]) pass(p, p === main ? 9 : 5, 0x8a78ff, 0.22);
    for (const p of [main, ...forks]) pass(p, p === main ? 3.2 : 1.8, 0xc4bcff, 0.6);
    for (const p of [main, ...forks]) pass(p, p === main ? 1.4 : 0.9, 0xfbf9ff, 1);
  }

  private jag(x0: number, y0: number, x1: number, y1: number, depth: number, d: number): number[] {
    let pts = [x0, y0, x1, y1];
    let amp = d;
    for (let l = 0; l < depth; l++) {
      const out: number[] = [pts[0], pts[1]];
      for (let i = 0; i + 3 < pts.length; i += 2) {
        const ax = pts[i];
        const ay = pts[i + 1];
        const bx = pts[i + 2];
        const by = pts[i + 3];
        const len = Math.hypot(bx - ax, by - ay) || 1;
        const off = (this.rand() - 0.5) * 2 * amp;
        out.push((ax + bx) / 2 + ((-(by - ay)) / len) * off, (ay + by) / 2 + ((bx - ax) / len) * off * 0.4, bx, by);
      }
      pts = out;
      amp *= 0.55;
    }
    return pts;
  }

  destroy(): void {
    this.flashSpr.destroy();
    this.skyLift.destroy();
    this.boltG.destroy();
    this.seaUnder.destroy({ children: true });
    this.seaOver.destroy({ children: true });
    this.far.destroy({ children: true });
    this.near.destroy({ children: true });
    this.texRain.destroy(true);
    this.texCone.destroy(true);
    this.texBeam.destroy(true);
    this.texSplash.destroy(true);
  }
}
