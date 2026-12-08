import { Container, Sprite, Texture } from 'pixi.js';
import type { Atlas } from './atlas';

interface Mote {
  s: Sprite;
  active: boolean;
  x: number;
  y: number;
  vx: number;
  vy: number;
  g: number;
  life: number;
  age: number;
  rot: number;
  vr: number;
  sway: number;
  ph: number;
  size: number;
  a: number;
}

interface Emitter {
  key: string[];
  rate: number;
  where: 'air' | 'low' | 'water' | 'canopy';
  vx: [number, number];
  vy: [number, number];
  g: number;
  life: [number, number];
  size: [number, number];
  a: number;
  sway: number;
  spin: number;
  add: boolean;
  tint: number;
}

const E = (o: Partial<Emitter> & Pick<Emitter, 'key' | 'rate' | 'where'>): Emitter => ({
  vx: [-0.2, 0.2],
  vy: [-0.1, 0.1],
  g: 0,
  life: [3, 5],
  size: [1, 1],
  a: 0.6,
  sway: 0,
  spin: 0,
  add: false,
  tint: 0xffffff,
  ...o,
});

const ZONES: Record<string, Emitter[]> = {
  A: [
    E({ key: ['amb.leaf_a', 'amb.leaf_b'], rate: 1.4, where: 'canopy', vx: [0.1, 0.6], vy: [-0.6, -0.35], life: [6, 9], size: [0.9, 1.3], a: 0.85, sway: 0.5, spin: 2.2 }),
    E({ key: ['amb.mote'], rate: 2.2, where: 'air', vx: [-0.08, 0.12], vy: [-0.05, 0.06], life: [4, 7], size: [0.8, 1.4], a: 0.55, sway: 0.15, add: true, tint: 0xfff0c8 }),
  ],
  B: [
    E({ key: ['amb.spray'], rate: 5, where: 'water', vx: [-0.5, 0.5], vy: [0.8, 1.8], g: 3.2, life: [0.7, 1.2], size: [0.7, 1.2], a: 0.7, tint: 0xf2fffc }),
    E({ key: ['amb.mote'], rate: 1.2, where: 'air', vx: [-0.05, 0.1], vy: [-0.04, 0.05], life: [4, 7], size: [0.8, 1.2], a: 0.45, sway: 0.15, add: true, tint: 0xf0fff8 }),
    E({ key: ['amb.leaf_b', 'amb.leaf_a'], rate: 0.4, where: 'canopy', vx: [0.1, 0.5], vy: [-0.5, -0.3], life: [6, 9], size: [0.9, 1.2], a: 0.8, sway: 0.5, spin: 2 }),
  ],
  C: [
    E({ key: ['amb.mote'], rate: 2.6, where: 'air', vx: [0.02, 0.14], vy: [-0.08, -0.02], life: [5, 8], size: [0.7, 1.2], a: 0.5, sway: 0.1, add: true, tint: 0xffe8c0 }),
    E({ key: ['amb.sand', 'amb.mote'], rate: 0.8, where: 'low', vx: [0.2, 0.6], vy: [-0.05, 0.05], life: [2, 3.5], size: [0.8, 1.1], a: 0.4, tint: 0xd8ccb8 }),
  ],
  D: [
    E({ key: ['amb.ember'], rate: 2.2, where: 'air', vx: [0.1, 0.4], vy: [0.1, 0.35], life: [4, 6], size: [0.8, 1.3], a: 0.75, sway: 0.25, spin: 1, add: true, tint: 0xffd0a0 }),
    E({ key: ['amb.mote'], rate: 0.8, where: 'air', vx: [-0.05, 0.1], vy: [-0.03, 0.05], life: [4, 6], size: [0.8, 1.1], a: 0.4, add: true, tint: 0xffe0b0 }),
  ],
  E: [
    E({ key: ['amb.sand'], rate: 4, where: 'low', vx: [1.2, 2.4], vy: [-0.1, 0.15], life: [1.5, 2.6], size: [0.8, 1.3], a: 0.55, sway: 0.08, tint: 0xf4dcc8 }),
    E({ key: ['amb.ember', 'amb.mote'], rate: 0.6, where: 'air', vx: [0.1, 0.3], vy: [0.05, 0.2], life: [4, 6], size: [0.7, 1.1], a: 0.5, add: true, tint: 0xffc8a8 }),
  ],
};

interface AmbientEnv {
  water: { x0: number; x1: number }[];
  waterY: number;
}

export class Ambient {
  readonly root = new Container();
  private readonly pool: Mote[] = [];
  private readonly acc: number[][] = [];
  private seed = 9157;
  on = true;
  cap: number;
  private nLive = 0;

  constructor(
    private readonly atlas: Atlas,
    private readonly dot: Texture,
    private readonly zoneIds: string[],
    private readonly env: AmbientEnv,
    max: number,
  ) {
    this.cap = max;
    for (let i = 0; i < max; i++) {
      const s = new Sprite(dot);
      s.anchor.set(0.5);
      s.visible = false;
      this.root.addChild(s);
      this.pool.push({ s, active: false, x: 0, y: 0, vx: 0, vy: 0, g: 0, life: 1, age: 0, rot: 0, vr: 0, sway: 0, ph: 0, size: 0.1, a: 0.5 });
    }
    for (let z = 0; z < zoneIds.length; z++) this.acc.push((ZONES[zoneIds[z]] ?? []).map(() => 0));
  }

  private rand(): number {
    this.seed = (this.seed * 16807) % 2147483647;
    return (this.seed - 1) / 2147483646;
  }

  private range(r: [number, number]): number {
    return r[0] + (r[1] - r[0]) * this.rand();
  }

  clear(): void {
    for (const m of this.pool) {
      m.active = false;
      m.s.visible = false;
    }
    this.nLive = 0;
  }

  update(dt: number, weights: ArrayLike<number>, l: number, r: number, b: number, t: number, time: number): void {
    if (!this.on) {
      if (this.pool[0]?.s.visible) this.clear();
      return;
    }
    const w = r - l;
    const k = Math.max(0.35, Math.min(1.6, w / 14));
    for (let z = 0; z < this.zoneIds.length; z++) {
      const zw = weights[z] ?? 0;
      const list = ZONES[this.zoneIds[z]];
      if (!list || zw <= 0.01) continue;
      for (let i = 0; i < list.length; i++) {
        const em = list[i];
        this.acc[z][i] += em.rate * zw * k * dt;
        while (this.acc[z][i] >= 1) {
          this.acc[z][i] -= 1;
          this.spawn(em, l, r, b, t);
        }
      }
    }
    for (const m of this.pool) {
      if (!m.active) continue;
      m.age += dt;
      if (m.age >= m.life || m.x < l - 3 || m.x > r + 3 || m.y < b - 2) {
        m.active = false;
        m.s.visible = false;
        this.nLive--;
        continue;
      }
      m.vy -= m.g * dt;
      m.x += (m.vx + Math.sin(time * 1.7 + m.ph) * m.sway) * dt;
      m.y += m.vy * dt;
      m.rot += m.vr * dt;
      const f = m.age / m.life;
      const fa = Math.min(1, m.age / 0.4, (m.life - m.age) / 0.6);
      m.s.x = m.x;
      m.s.y = -m.y;
      m.s.rotation = m.rot;
      m.s.alpha = Math.max(0, m.a * fa * (1 - f * 0.2));
    }
  }

  private spawn(em: Emitter, l: number, r: number, b: number, t: number): void {
    if (this.nLive >= this.cap) return;
    let m: Mote | null = null;
    for (const c of this.pool) if (!c.active) {
      m = c;
      break;
    }
    if (!m) return;
    let x = l + this.rand() * (r - l);
    let y: number;
    if (em.where === 'water') {
      const spans = this.env.water.filter((s) => s.x1 > l && s.x0 < r);
      if (!spans.length) return;
      const s = spans[Math.floor(this.rand() * spans.length)];
      x = Math.max(s.x0, l) + this.rand() * (Math.min(s.x1, r) - Math.max(s.x0, l));
      y = this.env.waterY + 0.05;
    } else if (em.where === 'low') y = Math.max(b, 0) + this.rand() * 0.9;
    else if (em.where === 'canopy') y = t - this.rand() * 1.5;
    else y = Math.max(b, 0.2) + this.rand() * Math.max(0.5, t - Math.max(b, 0.2));
    const key = em.key[Math.floor(this.rand() * em.key.length)];
    const a = this.atlas.get(key) ?? (em.key.length > 1 ? this.atlas.get(em.key[0]) : undefined);
    const s = m.s;
    if (a) {
      s.texture = a.frames[0];
      s.anchor.set(a.ax[0], a.ay[0]);
      m.size = a.scale * this.range(em.size);
      s.scale.set(m.size);
      s.tint = em.add ? em.tint : 0xffffff;
    } else {
      s.texture = this.dot;
      s.anchor.set(0.5);
      const px = this.dot.width || 32;
      m.size = ((key.includes('leaf') ? 0.14 : key.includes('spray') ? 0.1 : 0.07) * this.range(em.size)) / px;
      s.scale.set(m.size);
      s.tint = key.includes('leaf') ? 0x9a8a3a : em.tint;
    }
    s.blendMode = em.add ? 'add' : 'normal';
    s.visible = true;
    m.active = true;
    this.nLive++;
    m.x = x;
    m.y = y;
    m.vx = this.range(em.vx);
    m.vy = this.range(em.vy);
    m.g = em.g;
    m.life = this.range(em.life);
    m.age = 0;
    m.rot = this.rand() * 6.28;
    m.vr = (this.rand() - 0.5) * 2 * em.spin;
    m.sway = em.sway;
    m.ph = this.rand() * 6.28;
    m.a = em.a;
    s.alpha = 0;
  }
}
