import { BitmapText, Container, Sprite, Texture, TextStyle } from 'pixi.js';
import type { Atlas, Anim } from './atlas';
import { frameIndex } from './atlas';

class Particle {
  active = false;
  readonly s: Sprite;
  add = false;
  x = 0;
  y = 0;
  vx = 0;
  vy = 0;
  g = 0;
  drag = 0;
  life = 1;
  age = 0;
  rot = 0;
  vr = 0;
  s0 = 0.2;
  s1 = 0.2;
  a0 = 1;
  a1 = 0;
  stretch = 0;
  floor = -99;
  bounce = 0.4;
  texW = 64;
  aspect = 1;
  fadeIn = 0;

  constructor() {
    this.s = new Sprite();
    this.s.visible = false;
  }
}

export class Particles {
  readonly normal = new Container();
  readonly add = new Container();
  readonly back = new Container();
  private readonly pool: Particle[] = [];
  private next = 0;
  limit: number;

  constructor(n: number) {
    this.limit = n;
    for (let i = 0; i < n; i++) {
      const p = new Particle();
      this.pool.push(p);
      this.normal.addChild(p.s);
    }
  }

  live = 0;

  get(tex: Texture, additive: boolean, back = false): Particle {
    let p: Particle | null = null;
    if (this.live >= this.limit) {
      p = this.pool[this.next];
      this.next = (this.next + 1) % this.pool.length;
    } else for (let k = 0; k < this.pool.length; k++) {
      const c = this.pool[(this.next + k) % this.pool.length];
      if (!c.active) {
        p = c;
        this.next = (this.next + k + 1) % this.pool.length;
        break;
      }
    }
    if (!p) {
      p = this.pool[this.next];
      this.next = (this.next + 1) % this.pool.length;
    }
    if (!p.active) this.live++;
    const want = back ? this.back : additive ? this.add : this.normal;
    if (p.s.parent !== want) want.addChild(p.s);
    p.add = additive;
    p.active = true;
    p.s.visible = true;
    p.s.texture = tex;
    p.s.blendMode = additive ? 'add' : 'normal';
    p.s.anchor.set(0.5);
    p.s.tint = 0xffffff;
    p.s.scale.set(0);
    p.s.alpha = 0;
    p.texW = tex.width || 64;
    p.aspect = (tex.height || 64) / (tex.width || 64);
    p.vx = p.vy = p.g = p.drag = p.rot = p.vr = p.stretch = p.age = p.fadeIn = 0;
    p.life = 0.5;
    p.s0 = p.s1 = 0.2;
    p.a0 = 1;
    p.a1 = 0;
    p.floor = -99;
    p.bounce = 0.4;
    return p;
  }

  update(dt: number): void {
    for (const p of this.pool) {
      if (!p.active) continue;
      p.age += dt;
      if (p.age >= p.life) {
        p.active = false;
        p.s.visible = false;
        this.live--;
        continue;
      }
      if (p.drag > 0) {
        const k = Math.max(0, 1 - p.drag * dt);
        p.vx *= k;
        p.vy *= k;
      }
      p.vy -= p.g * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.rot += p.vr * dt;
      if (p.y < p.floor && p.vy < 0) {
        p.y = p.floor;
        p.vy = -p.vy * p.bounce;
        p.vx *= 0.6;
        p.vr *= 0.6;
        if (Math.abs(p.vy) < 0.6) {
          p.vy = 0;
          p.g = 0;
          p.vr = 0;
        }
      }
      const k = p.age / p.life;
      const size = p.s0 + (p.s1 - p.s0) * k;
      let a = p.a0 + (p.a1 - p.a0) * k;
      if (p.fadeIn > 0 && p.age < p.fadeIn) a *= p.age / p.fadeIn;
      const s = p.s;
      s.x = p.x;
      s.y = -p.y;
      s.alpha = a;
      const sc = size / p.texW;
      if (p.stretch > 0) {
        const sp = Math.sqrt(p.vx * p.vx + p.vy * p.vy);
        s.rotation = Math.atan2(-p.vy, p.vx);
        s.scale.set(sc * (1 + sp * p.stretch), sc);
      } else {
        s.rotation = p.rot;
        s.scale.set(sc, sc);
      }
    }
  }

  clear(): void {
    for (const p of this.pool) {
      p.active = false;
      p.s.visible = false;
    }
    this.live = 0;
  }
}

class FxAnim {
  active = false;
  readonly s = new Sprite();
  anim: Anim | null = null;
  t = 0;
  life = 0;
  x = 0;
  y = 0;
  vx = 0;
  vy = 0;
  limit = 0;
  fade = 0;
  delay = 0;
  fixAx = -1;
  fixAy = -1;
  oy = 0;
  constructor() {
    this.s.visible = false;
  }
}

interface PlayOpts {
  rot?: number;
  flip?: boolean;
  additive?: boolean;
  life?: number;
  vx?: number;
  vy?: number;
  limit?: number;
  fade?: number;
  lift?: number;
  sy?: number;
  back?: boolean;
  delay?: number;
  start?: number;
}

export class FxAnims {
  readonly normal = new Container();
  readonly add = new Container();
  readonly back = new Container();
  private readonly pool: FxAnim[] = [];

  constructor(private readonly atlas: Atlas, n: number) {
    for (let i = 0; i < n; i++) {
      const f = new FxAnim();
      this.pool.push(f);
      this.normal.addChild(f.s);
    }
  }

  has(key: string): boolean {
    return !!this.atlas.get(key);
  }

  play(key: string, x: number, y: number, size = 1, rot = 0, flip = false, additive = false, life = 0, vy = 0): boolean {
    const a = this.atlas.get(key);
    if (!a) return false;
    this.playAnim(a, x, y, size, { rot, flip, additive, life, vy });
    return true;
  }

  playAnim(a: Anim, x: number, y: number, size: number, o: PlayOpts): void {
    let f: FxAnim | null = null;
    for (const c of this.pool) if (!c.active) {
      f = c;
      break;
    }
    if (!f) return;
    const additive = !!o.additive;
    const want = o.back ? this.back : additive ? this.add : this.normal;
    if (f.s.parent !== want) want.addChild(f.s);
    f.active = true;
    f.anim = a;
    f.limit = o.limit && o.limit > 0 ? Math.min(o.limit, a.n) : 0;
    const n = f.limit || a.n;
    f.life = o.life && o.life > 0 ? o.life : n * a.dur;
    f.t = o.start && o.start > 0 && !o.life ? Math.min(n - 1, o.start) * a.dur : 0;
    f.delay = o.delay && o.delay > 0 ? o.delay : 0;
    f.fade = o.fade ?? 0;
    f.x = x;
    f.y = y;
    f.vx = o.vx ?? 0;
    f.vy = o.vy ?? 0;
    f.oy = o.lift ?? 0;
    f.fixAx = f.fixAy = -1;
    f.s.visible = true;
    f.s.blendMode = additive ? 'add' : 'normal';
    f.s.rotation = -(o.rot ?? 0);
    f.s.alpha = 1;
    f.s.scale.set(a.scale * size * (o.flip ? -1 : 1), a.scale * size * (o.sy ?? 1));
    this.frame(f);
    if (f.delay > 0) f.s.visible = false;
  }

  private frame(f: FxAnim): void {
    const a = f.anim!;
    const n = f.limit || a.n;
    let i: number;
    if (a.loop) i = Math.floor(f.t / a.dur) % n;
    else if (f.limit) i = Math.min(n - 1, Math.floor((f.t / f.life) * n));
    else i = Math.min(n - 1, frameIndex(a, f.t, 0));
    f.s.texture = a.frames[i];
    f.s.anchor.set(a.ax[i], a.ay[i]);
    f.s.x = f.x;
    f.s.y = -(f.y + f.oy);
    const left = f.life - f.t;
    if (f.fade > 0 && left < f.fade) f.s.alpha = Math.max(0, left / f.fade);
    else if (a.loop && left < 0.3) f.s.alpha = left / 0.3;
  }

  update(dt: number): void {
    for (const f of this.pool) {
      if (!f.active || !f.anim) continue;
      if (f.delay > 0) {
        f.delay -= dt;
        if (f.delay > 0) continue;
        f.s.visible = true;
      }
      f.t += dt;
      if (f.t >= f.life) {
        f.active = false;
        f.s.visible = false;
        continue;
      }
      f.x += f.vx * dt;
      f.y += f.vy * dt;
      this.frame(f);
    }
  }

  clear(): void {
    for (const f of this.pool) {
      f.active = false;
      f.s.visible = false;
    }
  }
}

let popStyle: TextStyle | null = null;
function popupStyle(): TextStyle {
  popStyle ??= new TextStyle({ fontFamily: 'Saira Stencil One', fontSize: 40, fill: '#fff4dc', stroke: { color: '#2a1630', width: 7 } });
  return popStyle;
}

export class Popups {
  readonly root = new Container();
  private readonly items: { t: BitmapText; age: number; life: number; x: number; y: number; big: boolean; active: boolean }[] = [];
  private ppu = 50;
  private uiScale = 1;

  constructor(n: number) {
    for (let i = 0; i < n; i++) {
      const t = new BitmapText({ text: '0', style: popupStyle() });
      t.anchor.set(0.5);
      t.visible = false;
      this.root.addChild(t);
      this.items.push({ t, age: 0, life: 1, x: 0, y: 0, big: false, active: false });
    }
  }

  show(text: string, x: number, y: number, big: boolean, tint: number): void {
    let it = this.items.find((i) => !i.active);
    if (!it) it = this.items.reduce((a, b) => (a.age > b.age ? a : b));
    const em = (b: boolean): number => (40 * (b ? 0.75 : 0.48) * 1.2 * this.uiScale) / Math.max(1, this.ppu);
    const wide = (b: boolean, s: string): number => s.length * 0.62 * em(b);
    const myW = wide(big, text);
    for (let n = 0; n < 4; n++) {
      const over = this.items.some((o) => {
        if (o === it || !o.active || o.age > 0.6) return false;
        const oy = o.y + (o.age / o.life) * 0.9;
        return Math.abs(o.x - x) < (myW + wide(o.big, o.t.text)) / 2 && Math.abs(oy - y) < (em(o.big) + em(big)) * 0.45;
      });
      if (!over) break;
      y += em(big) * 0.95;
    }
    it.active = true;
    it.age = 0;
    it.life = big ? 1.3 : 0.9;
    it.x = x;
    it.y = y;
    it.big = big;
    it.t.text = text;
    it.t.tint = tint;
    it.t.visible = true;
  }

  update(dt: number, camX: number, ppu: number, groundY: number, uiScale: number): void {
    this.ppu = ppu;
    this.uiScale = uiScale;
    for (const it of this.items) {
      if (!it.active) continue;
      it.age += dt;
      if (it.age >= it.life) {
        it.active = false;
        it.t.visible = false;
        continue;
      }
      const k = it.age / it.life;
      const pop = k < 0.12 ? 0.6 + (k / 0.12) * 0.6 : 1.2 - Math.min(0.2, (k - 0.12) * 0.6);
      const base = (it.big ? 0.75 : 0.48) * uiScale;
      it.t.scale.set(base * pop);
      it.t.x = (it.x - camX) * ppu;
      it.t.y = groundY - (it.y + k * 0.9) * ppu;
      it.t.alpha = k > 0.7 ? 1 - (k - 0.7) / 0.3 : 1;
    }
  }

  clear(): void {
    for (const it of this.items) {
      it.active = false;
      it.t.visible = false;
    }
  }
}
