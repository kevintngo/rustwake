export class Rng {
  private s: number;
  constructor(seed = 1) {
    this.s = seed >>> 0 || 1;
  }
  next(): number {
    let t = (this.s += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  range(a: number, b: number): number {
    return a + (b - a) * this.next();
  }
}

export class GameEvent {
  type = '';
  x = 0;
  y = 0;
  a = 0;
  b = 0;
  s = '';
  g = 0;
  sy = 0;
  cause: ExplodeCause | '' = '';
  surf: SurfMat | '' = '';
}

export type ExplodeCause = 'grenade' | 'drum' | 'launcher' | 'fuel' | 'vehicle' | 'air' | 'mine' | 'shell';
export type SurfMat = 'dirt' | 'stone' | 'wood' | 'metal' | 'water' | 'sand' | 'air';
export type DebrisMat = 'wood' | 'stone' | 'metal' | 'canvas' | 'sand';

export class EventQueue {
  readonly items: GameEvent[] = [];
  n = 0;

  emit(type: string, x = 0, y = 0, a = 0, b = 0, s = ''): GameEvent {
    let e = this.items[this.n];
    if (!e) {
      e = new GameEvent();
      this.items.push(e);
    }
    e.type = type;
    e.x = x;
    e.y = y;
    e.a = a;
    e.b = b;
    e.s = s;
    e.g = 0;
    e.sy = 0;
    e.cause = '';
    e.surf = '';
    this.n++;
    if (this.n > 4096) this.n = 0;
    return e;
  }

  clear(): void {
    this.n = 0;
  }
}

export function clamp(v: number, a: number, b: number): number {
  return v < a ? a : v > b ? b : v;
}

export function approach(v: number, target: number, step: number): number {
  return v < target ? Math.min(target, v + step) : Math.max(target, v - step);
}

export const DEG = Math.PI / 180;

export function segBox(x0: number, y0: number, x1: number, y1: number, bx0: number, by0: number, bx1: number, by1: number): number {
  let t0 = 0;
  let t1 = 1;
  const dx = x1 - x0;
  const dy = y1 - y0;
  if (Math.abs(dx) < 1e-9) {
    if (x0 < bx0 || x0 > bx1) return -1;
  } else {
    let a = (bx0 - x0) / dx;
    let b = (bx1 - x0) / dx;
    if (a > b) {
      const t = a;
      a = b;
      b = t;
    }
    if (a > t0) t0 = a;
    if (b < t1) t1 = b;
    if (t0 > t1) return -1;
  }
  if (Math.abs(dy) < 1e-9) {
    if (y0 < by0 || y0 > by1) return -1;
  } else {
    let a = (by0 - y0) / dy;
    let b = (by1 - y0) / dy;
    if (a > b) {
      const t = a;
      a = b;
      b = t;
    }
    if (a > t0) t0 = a;
    if (b < t1) t1 = b;
    if (t0 > t1) return -1;
  }
  return t0;
}

export function distBox(px: number, py: number, bx0: number, by0: number, bx1: number, by1: number): number {
  const dx = px < bx0 ? bx0 - px : px > bx1 ? px - bx1 : 0;
  const dy = py < by0 ? by0 - py : py > by1 ? py - by1 : 0;
  return Math.sqrt(dx * dx + dy * dy);
}
