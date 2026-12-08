import type { Anim, Atlas } from './atlas';
import { FxAnims, Particles } from './fx';
import type { Tex } from './textures';

interface FxEnv {
  surface(x: number, y: number): number;
  dustColor(x: number): number;
}

const OLD_EXPLOSION_FIRE = 4;
const OLD_BIG_FIRE = 4;
const SMOKE_TINT = 0xd8cfc2;

export class Effects {
  readonly particles: Particles;
  readonly fx: FxAnims;
  private readonly ext = new Map<string, { w: number; below: number; above: number; right: number }>();

  constructor(
    private readonly atlas: Atlas,
    private readonly tex: Tex,
    private readonly env: FxEnv,
    nParticles = 340,
    nFx = 48,
  ) {
    this.particles = new Particles(nParticles);
    this.fx = new FxAnims(atlas, nFx);
  }

  update(dt: number): void {
    this.particles.update(dt);
    this.fx.update(dt);
  }

  clear(): void {
    this.particles.clear();
    this.fx.clear();
  }

  get(key: string): Anim | null {
    return this.atlas.get(key) ?? null;
  }

  extent(a: Anim, limit = 0): { w: number; below: number; above: number; right: number } {
    const k = a.key + ':' + limit;
    let e = this.ext.get(k);
    if (e) return e;
    e = { w: 0, below: 0, above: 0, right: 0 };
    const n = limit > 0 ? Math.min(limit, a.n) : a.n;
    for (let i = 0; i < n; i++) {
      const [, , w, h, ox, oy] = a.rects[i];
      e.w = Math.max(e.w, w * a.scale);
      e.below = Math.max(e.below, (h - oy) * a.scale);
      e.above = Math.max(e.above, oy * a.scale);
      e.right = Math.max(e.right, (w - ox) * a.scale);
    }
    this.ext.set(k, e);
    return e;
  }

  place(a: Anim, x: number, y: number, want: 'bottom' | 'center', width: number, limit = 0, opts: { flip?: boolean; additive?: boolean; vy?: number; fade?: number; life?: number; rot?: number; back?: boolean; delay?: number; start?: number } = {}): void {
    const e = this.extent(a, limit);
    const size = width > 0 ? width / Math.max(0.05, e.w) : 1;
    const origin = a.origin || (a.key.startsWith('fx.dust') || a.key.startsWith('fx.splash') ? 'bottom' : 'center');
    let lift = 0;
    if (want === 'bottom' && origin !== 'bottom') lift = e.below * size;
    else if (want === 'center' && origin === 'bottom') lift = -((e.above - e.below) / 2) * size;
    if (origin === 'left') lift = 0;
    this.fx.playAnim(a, x, y, size, { flip: opts.flip, additive: opts.additive, limit, lift, vy: opts.vy, fade: opts.fade ?? 0.12, life: opts.life, rot: opts.rot, back: opts.back, delay: opts.delay, start: opts.start });
  }

  explosion(x: number, y: number, r: number, g: number, sy: number, big: boolean): void {
    if (g < 0) {
      const s = this.env.surface(x, y + 0.3);
      g = y - s < 0.7 ? 1 : 0;
      sy = s;
    }
    const fit = (a: Anim, limit = 0): number => (typeof a.meta.r === 'number' && a.meta.r > 0 ? (this.extent(a, limit).w * r) / a.meta.r : 2 * r * 0.9);
    let drawn = false;
    if (big) {
      const nb = this.get('fx.explosion_big');
      const surf = g ? sy : this.env.surface(x, y + 0.3);
      if (nb) {
        const fresh = nb.origin === 'bottom';
        this.place(nb, x, surf, 'bottom', Math.max(fit(nb, fresh ? 0 : OLD_BIG_FIRE), 3.2), fresh ? 0 : OLD_BIG_FIRE, { flip: Math.random() < 0.5 });
        drawn = true;
      }
    } else if (g) {
      const ng = this.get('fx.explosion_ground');
      if (ng) {
        this.place(ng, x, sy, 'bottom', fit(ng), 0, { flip: Math.random() < 0.5 });
        drawn = true;
      } else {
        const old = this.get('fx.explosion');
        if (old) {
          this.place(old, x, sy, 'bottom', fit(old, OLD_EXPLOSION_FIRE), OLD_EXPLOSION_FIRE, { flip: Math.random() < 0.5 });
          drawn = true;
        }
      }
    } else {
      const na = this.get('fx.explosion_air') ?? this.get('fx.explosion');
      if (na) {
        this.place(na, x, y, 'center', fit(na, na.key === 'fx.explosion' ? OLD_EXPLOSION_FIRE : 0), na.key === 'fx.explosion' ? OLD_EXPLOSION_FIRE : 0, { flip: Math.random() < 0.5 });
        drawn = true;
      }
    }
    const cy = g ? sy : y;
    if (!drawn) {
      for (let i = 0; i < 6; i++) this.puff(x + (Math.random() - 0.5) * r, cy + Math.random() * r * 0.6 + (g ? r * 0.3 : 0), r * 0.8, i < 3 ? 0xffd070 : 0xff7040, 0.35, true);
    }
    this.light(x, cy + (g ? r * 0.45 : 0), r * 2.2, 0xffc080, 0.7);
    this.smokePuffs(x, cy + (g ? r * 0.55 : 0), big ? 5 : 3 + (r > 1.8 ? 1 : 0), r);
    this.sparks(x, cy + (g ? 0.3 : 0), 0, big ? 14 : 8, 0xffc060);
    if (g) {
      this.chips(x, sy + 0.1, 0, big ? 6 : 3, 0x3a2a26, true);
      this.dust(x, sy, 3, r * 0.6);
    }
  }

  smokePuffs(x: number, y: number, n: number, spread: number): void {
    const a = this.get('fx.smoke_puff');
    for (let i = 0; i < n; i++) {
      const px = x + (Math.random() - 0.5) * spread * 0.9;
      const py = y + Math.random() * 0.4;
      const size = 0.55 + Math.random() * 0.35;
      const delay = 0.12 + i * 0.03;
      if (a) {
        this.place(a, px, py, 'center', size, 0, { vy: 1.5 / 0.6, life: 0.6 + delay, fade: 0.3, back: true });
      } else {
        const p = this.particles.get(this.tex.puff, false, true);
        p.x = px;
        p.y = py;
        p.vx = (Math.random() - 0.5) * 0.6;
        p.vy = 1.5 / 0.6;
        p.life = 0.6 + delay;
        p.fadeIn = delay;
        p.s0 = size * 0.55;
        p.s1 = size;
        p.a0 = 0.7;
        p.a1 = 0;
        p.rot = Math.random() * 6;
        p.vr = (Math.random() - 0.5) * 1.2;
        p.s.tint = SMOKE_TINT;
      }
    }
  }

  hit(x: number, y: number, dir: number, kind: number): void {
    if (kind === 1) {
      this.sparks(x, y, -dir, 6, 0xffd070);
      const s = this.get('fx.spark');
      if (s) this.place(s, x, y, 'center', 0, 0, { flip: dir > 0, additive: true, fade: 0 });
    } else if (kind === 2) {
      this.chips(x, y, -dir, 5, 0x9a6a40);
    } else {
      const h = this.get('fx.hit');
      if (h) this.place(h, x, y, 'center', h.origin ? 0 : 0.8, 0, { flip: dir < 0, fade: 0 });
      else this.puff(x, y, 0.35, 0xfff0d8, 0.25);
      this.sparks(x, y, -dir, 2, 0xfff0c0);
    }
  }

  bonk(x: number, y: number): void {
    const a = this.get('fx.bonk');
    if (a) this.place(a, x, y, 'center', a.origin ? 0 : 1.0);
    else {
      this.ringAt(x, y + 0.05, 0xfff4d0, 1.1);
      this.starsAt(x, y + 0.25, 0.7);
      this.puff(x, y, 0.5, 0xfff6e8, 0.18);
    }
    this.sparks(x, y, 0, 5, 0xfff0b0);
  }

  kickTrail(x: number, y: number, face: number): void {
    if (this.get('fx.kick')) return;
    for (let i = 0; i < 3; i++) {
      const p = this.particles.get(this.tex.streak, true);
      p.x = x + face * (0.2 + i * 0.15);
      p.y = y + 0.15 + i * 0.1;
      p.vx = face * 7;
      p.drag = 10;
      p.life = 0.16;
      p.s0 = 1.0;
      p.s1 = 0.5;
      p.a0 = 0.65;
      p.stretch = 0.01;
      p.s.tint = 0xfff0d0;
    }
  }

  punt(x: number, y: number, dir: number): void {
    this.ringAt(x, y, 0xfff4d8, 0.9);
    this.sparks(x, y, dir, 6, 0xfff0b0);
    this.puff(x, y, 0.4, 0xfff6e8, 0.15);
  }

  dustLand(x: number, y: number, strength: number): void {
    const a = this.get('fx.dust_land') ?? this.get('fx.dust');
    if (a) this.place(a, x, y, 'bottom', 0.8 + strength * 0.7, 0, { back: true });
    else this.dust(x, y, 4, 0.5);
    this.dust(x, y, 1 + Math.round(strength * 3), 0.4 + strength * 0.4);
  }

  dustSlide(x: number, y: number, dir: number): void {
    const a = this.get('fx.dust_slide');
    if (a) this.place(a, x, y, 'bottom', a.origin ? 0 : 0.9, 0, { flip: dir < 0, back: true });
    else this.dust(x, y, 1, 0.35);
  }

  splashBig(x: number, y: number): void {
    const a = this.get('fx.splash_big');
    if (a) this.place(a, x, y, 'bottom', a.origin ? 0 : 1.8);
    else {
      const s = this.get('fx.splash');
      if (s) this.place(s, x, y, 'bottom', 1.8);
    }
    for (let i = 0; i < 10; i++) {
      const p = this.particles.get(this.tex.disc, false);
      p.x = x + (Math.random() - 0.5) * 0.6;
      p.y = y + 0.1;
      p.vx = (Math.random() - 0.5) * 5;
      p.vy = 4 + Math.random() * 5;
      p.g = 24;
      p.life = 0.6 + Math.random() * 0.3;
      p.s0 = 0.12 + Math.random() * 0.08;
      p.s1 = 0.05;
      p.a0 = 0.9;
      p.a1 = 0.3;
      p.s.tint = Math.random() < 0.5 ? 0xe8f4f0 : 0x9cd0d0;
    }
  }

  splashSmall(x: number, y: number, size: number): void {
    const s = this.get('fx.splash');
    if (s) this.place(s, x, y, 'bottom', size);
  }

  pop(x: number, y: number, face: number): void {
    const a = this.get('fx.pop');
    if (a) this.place(a, x, y, 'center', a.origin ? 0 : 1.6, 0, { flip: face < 0 });
    else {
      const c = this.get('fx.canopy');
      if (c) this.fx.playAnim(c, x, y - 1.6, 0.9, { flip: face < 0 });
      this.ringAt(x, y, 0xfff0d8, 1.6);
      this.puff(x, y, 0.8, 0xf4ece0, 0.25);
    }
  }

  enemyMuzzle(x: number, y: number, ang: number, big: boolean): void {
    const fresh = this.get('fx.muzzle_enemy');
    const a = fresh ?? this.get(big ? 'fx.muzzle_big' : 'fx.muzzle');
    if (!a) return;
    const limit = fresh ? 0 : 4;
    const e = this.extent(a, limit);
    const len = big ? 0.7 : 0.5;
    const size = len / Math.max(0.05, a.origin === 'center' ? e.w : e.right);
    this.fx.playAnim(a, x, y, size, { rot: ang, additive: true, limit, life: fresh ? 0 : 0.08 });
  }

  casing(x: number, y: number, face: number, weapon: string): void {
    const brass = this.atlas.get('proj.brass');
    const t = brass ? brass.frames[0] : this.tex.white;
    const p = this.particles.get(t, false);
    p.x = x;
    p.y = y;
    p.vx = -face * (1.2 + Math.random() * 1.6);
    p.vy = 3 + Math.random() * 2;
    p.g = 26;
    p.vr = (Math.random() - 0.5) * 30;
    p.life = 1.1;
    p.s0 = p.s1 = weapon === 'shotgun' ? 0.2 : weapon === 'mg' ? 0.16 : 0.14;
    p.a0 = 1;
    p.a1 = 0.6;
    p.floor = this.env.surface(x, y);
    p.bounce = 0.35;
    if (weapon === 'shotgun') p.s.tint = 0xd0503a;
    if (!brass) p.s.tint = weapon === 'shotgun' ? 0xd0503a : 0xd8b050;
  }

  dust(x: number, y: number, n: number, size: number): void {
    const c = this.env.dustColor(x);
    for (let i = 0; i < n; i++) {
      const p = this.particles.get(this.tex.puff, false, true);
      p.x = x + (Math.random() - 0.5) * size;
      p.y = y + 0.05;
      p.vx = (Math.random() - 0.5) * 3;
      p.vy = 0.4 + Math.random() * 1.2;
      p.drag = 3;
      p.life = 0.45 + Math.random() * 0.35;
      p.s0 = size * 0.5;
      p.s1 = size * (1.1 + Math.random() * 0.5);
      p.a0 = 0.75;
      p.a1 = 0;
      p.s.tint = c;
    }
  }

  puff(x: number, y: number, size: number, tint: number, life: number, add = false): void {
    const p = this.particles.get(this.tex.puff, add, !add);
    p.x = x;
    p.y = y;
    p.life = life;
    p.s0 = size * 0.6;
    p.s1 = size * 1.3;
    p.a0 = 0.9;
    p.a1 = 0;
    p.s.tint = tint;
  }

  smoke(x: number, y: number, n: number, size: number, tint: number): void {
    for (let i = 0; i < n; i++) {
      const p = this.particles.get(this.tex.puff, false, true);
      p.x = x + (Math.random() - 0.5) * size;
      p.y = y + Math.random() * size * 0.5;
      p.vx = (Math.random() - 0.5) * 1.2;
      p.vy = 0.8 + Math.random() * 1.2;
      p.drag = 0.8;
      p.life = 1.1 + Math.random() * 0.8;
      p.s0 = size * 0.7;
      p.s1 = size * (2 + Math.random());
      p.a0 = 0.5;
      p.a1 = 0;
      p.fadeIn = 0.08;
      p.rot = Math.random() * 6;
      p.vr = (Math.random() - 0.5) * 1.5;
      p.s.tint = tint;
    }
  }

  sparks(x: number, y: number, dir: number, n: number, tint: number): void {
    for (let i = 0; i < n; i++) {
      const p = this.particles.get(this.tex.spark, true);
      const a = dir === 0 ? Math.random() * Math.PI * 2 : (dir > 0 ? 0 : Math.PI) + (Math.random() - 0.5) * 2.2;
      const sp = 4 + Math.random() * 7;
      p.x = x;
      p.y = y;
      p.vx = Math.cos(a) * sp;
      p.vy = Math.sin(a) * sp + 2;
      p.g = 22;
      p.drag = 2;
      p.life = 0.2 + Math.random() * 0.3;
      p.s0 = 0.12;
      p.s1 = 0.06;
      p.a0 = 1;
      p.a1 = 0.2;
      p.stretch = 0.05;
      p.s.tint = tint;
    }
  }

  chips(x: number, y: number, dir: number, n: number, tint: number, round = false): void {
    const floor = this.env.surface(x, y);
    for (let i = 0; i < n; i++) {
      const p = this.particles.get(round ? this.tex.disc : this.tex.white, false);
      p.x = x;
      p.y = y;
      p.vx = (dir === 0 ? (Math.random() - 0.5) * 2 : dir) * (1.5 + Math.random() * 3);
      p.vy = 2 + Math.random() * 4;
      p.g = 22;
      p.vr = (Math.random() - 0.5) * 20;
      p.life = 0.7 + Math.random() * 0.4;
      p.s0 = p.s1 = round ? 0.09 + Math.random() * 0.07 : 0.07 + Math.random() * 0.06;
      p.aspect = round ? 0.7 + Math.random() * 0.3 : 0.3 + Math.random() * 0.35;
      p.a0 = 1;
      p.a1 = 0.7;
      p.floor = floor;
      p.bounce = 0.3;
      p.s.tint = tint;
    }
  }

  planks(x: number, y: number, dir: number, n: number): void {
    const pl = this.atlas.get('prop.plank');
    const t = pl ? pl.frames[0] : null;
    const floor = this.env.surface(x, y + 0.5);
    for (let i = 0; i < n; i++) {
      const p = this.particles.get(t ?? this.tex.white, false);
      p.x = x + (Math.random() - 0.5) * 0.5;
      p.y = y + Math.random() * 0.4;
      p.vx = (dir || (Math.random() < 0.5 ? -1 : 1)) * (1 + Math.random() * 3) + (Math.random() - 0.5) * 2;
      p.vy = 4 + Math.random() * 4;
      p.g = 24;
      p.vr = (Math.random() - 0.5) * 16;
      p.life = 1.3;
      p.s0 = p.s1 = t ? 0.55 + Math.random() * 0.25 : 0.4;
      p.a0 = 1;
      p.a1 = 0.6;
      p.floor = floor;
      p.bounce = 0.3;
      if (!t) {
        p.aspect = 0.25;
        p.s.tint = 0x8a5a38;
      }
    }
  }

  panels(x: number, y: number, n: number): void {
    const floor = this.env.surface(x, y);
    for (let i = 0; i < n * 2; i++) {
      const p = this.particles.get(this.tex.white, false);
      p.x = x + (Math.random() - 0.5) * 1.2;
      p.y = y + 0.2 + Math.random() * 0.6;
      p.vx = (Math.random() - 0.5) * 9;
      p.vy = 4 + Math.random() * 6;
      p.g = 24;
      p.vr = (Math.random() - 0.5) * 20;
      p.life = 0.9 + Math.random() * 0.4;
      p.s0 = p.s1 = 0.06 + Math.random() * 0.06;
      p.aspect = 0.3 + Math.random() * 0.3;
      p.a0 = 1;
      p.a1 = 0.6;
      p.floor = floor;
      p.bounce = 0.25;
      p.s.tint = Math.random() < 0.5 ? 0x4a3a30 : 0x2e2a28;
    }
    this.sparks(x, y + 0.4, 0, n * 2, 0xffd070);
    this.smoke(x, y + 0.6, Math.max(2, n >> 1), 0.7, 0x4a4440);
  }

  kit(key: string, x: number, y: number, dir: number): void {
    const a = this.atlas.get(key);
    if (!a) return;
    const t = a.frames[0];
    const p = this.particles.get(t, false);
    p.x = x;
    p.y = y;
    p.vx = dir * (1.5 + Math.random() * 1.5);
    p.vy = 6 + Math.random() * 2;
    p.g = 24;
    p.vr = dir * (8 + Math.random() * 8);
    p.life = 1.6;
    p.s0 = p.s1 = t.width * a.scale;
    p.a0 = 1;
    p.a1 = 0.6;
    p.floor = this.env.surface(x, y);
    p.bounce = 0.35;
  }

  light(x: number, y: number, size: number, tint: number, a: number): void {
    const p = this.particles.get(this.tex.dot, true);
    p.x = x;
    p.y = y;
    p.life = 0.12;
    p.s0 = size;
    p.s1 = size * 1.2;
    p.a0 = a * 0.6;
    p.a1 = 0;
    p.s.tint = tint;
  }

  ringAt(x: number, y: number, tint: number, size: number): void {
    const p = this.particles.get(this.tex.ring, true);
    p.x = x;
    p.y = y;
    p.life = 0.45;
    p.s0 = size * 0.3;
    p.s1 = size;
    p.a0 = 0.9;
    p.a1 = 0;
    p.s.tint = tint;
  }

  starsAt(x: number, y: number, life: number): void {
    if (this.fx.play('fx.stars', x, y, 0.8, 0, false, false, life)) return;
    for (let i = 0; i < 3; i++) {
      const p = this.particles.get(this.tex.star, true);
      p.x = x + Math.cos(i * 2.1) * 0.3;
      p.y = y;
      p.vx = -Math.sin(i * 2.1) * 1.5;
      p.life = life;
      p.s0 = p.s1 = 0.28;
      p.a0 = 1;
      p.a1 = 0;
      p.s.tint = 0xfff0a0;
    }
  }
}
