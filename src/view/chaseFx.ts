import { Container, Sprite } from 'pixi.js';
import type { Tex } from './textures';

interface Streak {
  s: Sprite;
  u: number;
  y: number;
  len: number;
  mul: number;
  a: number;
}

interface Mote {
  s: Sprite;
  x: number;
  y: number;
  vx: number;
  vy: number;
  t: number;
  life: number;
  s0: number;
  s1: number;
}

const STREAKS = 16;
const MOTES = 64;
const DUST = 0xd9c09a;

export function spinStep(omega: number, dt: number, lugs: number): number {
  const cap = (0.4 * 2 * Math.PI) / Math.max(1, lugs);
  return Math.max(-cap, Math.min(cap, omega * dt));
}

export class ChaseFx {
  readonly streaks = new Container();
  readonly dust = new Container();
  flow = 0;
  roadV = 0;
  private readonly lines: Streak[] = [];
  private readonly motes: Mote[] = [];
  private readonly wheels: number[] = [];
  private nWheels = 0;
  private live = 0;
  private acc = 0;

  constructor(tex: Tex) {
    for (let i = 0; i < STREAKS; i++) {
      const s = new Sprite(tex.streak);
      s.anchor.set(1, 0.5);
      s.visible = false;
      s.tint = 0xfff4e2;
      this.streaks.addChild(s);
      this.lines.push({ s, u: Math.random() * 20, y: 1, len: 1, mul: 1.6, a: 0.2 });
    }
    for (let i = 0; i < MOTES; i++) {
      const s = new Sprite(tex.puff);
      s.anchor.set(0.5);
      s.visible = false;
      s.tint = DUST;
      this.dust.addChild(s);
      this.motes.push({ s, x: 0, y: 0, vx: 0, vy: 0, t: 1, life: 1, s0: 0.3, s1: 1 });
    }
    this.streaks.visible = false;
    this.dust.visible = false;
  }

  wheel(x: number, y: number, r: number): void {
    const i = this.nWheels * 3;
    this.wheels[i] = x;
    this.wheels[i + 1] = y;
    this.wheels[i + 2] = r;
    this.nWheels++;
  }

  static strength(flow: number): number {
    const t = Math.max(0, Math.min(1, (flow - 4) / 6));
    return t * t * (3 - 2 * t);
  }

  update(dt: number, camL: number, viewU: number, camB: number, camT: number): void {
    const k = ChaseFx.strength(Number.isFinite(this.flow) ? this.flow : 0);
    const nW = this.nWheels;
    this.nWheels = 0;
    if (k <= 0 && this.live === 0) {
      this.streaks.visible = false;
      this.dust.visible = false;
      return;
    }
    this.streaks.visible = k > 0;
    if (k > 0) {
      const lo = Math.max(camB + 0.2, 0.25);
      const hi = Math.max(lo + 1, Math.min(camT - 0.4, 5.5));
      for (const l of this.lines) {
        l.u -= this.flow * l.mul * dt;
        if (l.u < -l.len || l.u > viewU * 1.6) {
          l.u = viewU + Math.random() * viewU * 0.6;
          const r = Math.random();
          l.y = lo + (hi - lo) * r * r;
          l.len = (0.9 + Math.random() * 1.4) * (0.6 + 0.05 * this.flow);
          l.mul = 1.3 + Math.random() * 0.9;
          l.a = 0.1 + Math.random() * 0.16;
        }
        const s = l.s;
        s.visible = true;
        s.x = camL + l.u;
        s.y = -l.y;
        s.width = -l.len;
        s.height = 0.045 + 0.03 * (l.a / 0.26);
        s.alpha = l.a * k;
      }
    }
    if (k > 0 && nW > 0) {
      this.acc += dt * k * 16 * nW;
      let w = 0;
      while (this.acc >= 1) {
        this.acc -= 1;
        const i = (w++ % nW) * 3;
        this.spawn(this.wheels[i], this.wheels[i + 1], this.wheels[i + 2]);
      }
    } else this.acc = 0;
    this.live = 0;
    for (const m of this.motes) {
      if (m.t >= m.life) {
        m.s.visible = false;
        continue;
      }
      m.t += dt;
      const f = Math.min(1, m.t / m.life);
      m.vx += (this.roadV - m.vx) * Math.min(1, dt * 2.5);
      m.vy *= Math.max(0, 1 - dt * 1.5);
      m.x += m.vx * dt;
      m.y += m.vy * dt;
      const s = m.s;
      if (m.t >= m.life || m.x < camL - 3 || m.x > camL + viewU + 3) {
        m.t = m.life;
        s.visible = false;
        continue;
      }
      this.live++;
      s.visible = true;
      s.x = m.x;
      s.y = -m.y;
      const size = m.s0 + (m.s1 - m.s0) * Math.sqrt(f);
      s.width = size * 1.35;
      s.height = size;
      s.alpha = 0.5 * (1 - f) * (f < 0.1 ? f / 0.1 : 1);
    }
    this.dust.visible = this.live > 0;
  }

  private spawn(x: number, y: number, r: number): void {
    const m = this.motes.find((q) => q.t >= q.life);
    if (!m) return;
    m.x = x - r * (0.5 + Math.random() * 0.4);
    m.y = y + 0.04 + Math.random() * r * 0.3;
    m.vx = this.roadV - (0.6 + Math.random() * 1.2);
    m.vy = 0.25 + Math.random() * 0.6;
    m.t = 0;
    m.life = 0.45 + Math.random() * 0.45;
    m.s0 = r * (0.5 + Math.random() * 0.3);
    m.s1 = r * (1.6 + Math.random() * 1.2);
    m.s.rotation = Math.random() * Math.PI * 2;
  }
}
