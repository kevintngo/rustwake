import type { CoachControl } from '../data/coach';
import type { Device } from '../input/input';
import type { Anim } from '../view/atlas';
import { el, uiUrl } from './dom';
import { glyph, onFamily, spoken } from './glyphs';
import type { UILayout } from './ui';

type SpriteGet = (key: string) => Anim | undefined;

type Draw = (d: Demo, t: number) => void;

interface Move {
  name: string;
  line: string;
  controls: CoachControl[];
  len: number;
  still: number;
  span: number;
  draw: Draw;
}

interface Card {
  m: Move;
  root: HTMLElement;
  canvas: HTMLCanvasElement;
  glyphs: HTMLElement;
  label: HTMLElement;
}

const smooth = (u: number): number => u * u * (3 - 2 * u);
const clamp01 = (u: number): number => Math.max(0, Math.min(1, u));
const seg = (t: number, a: number, b: number): number => clamp01((t - a) / (b - a));
const arc = (u: number, h: number): number => 4 * h * u * (1 - u);

class Demo {
  ctx!: CanvasRenderingContext2D;
  S = 30;
  W = 0;
  H = 0;
  gy = 0;
  x0 = 0;
  get: SpriteGet = () => undefined;
  reduce = false;

  px(x: number): number {
    return (x - this.x0) * this.S;
  }

  py(y: number): number {
    return this.gy - y * this.S;
  }

  frame(key: string, t: number, loop = true): number {
    const a = this.get(key);
    if (!a) return 0;
    const i = Math.floor(t / a.dur);
    return loop ? ((i % a.n) + a.n) % a.n : Math.max(0, Math.min(a.n - 1, i));
  }

  sprite(key: string, i: number, x: number, y: number, o: { flip?: boolean; rot?: number; alpha?: number; scale?: number } = {}): void {
    const a = this.get(key);
    if (!a || !a.rects[i]) return;
    const tex = a.frames[i];
    const src = tex?.source as unknown as { resource?: CanvasImageSource; resolution?: number } | undefined;
    const img = src?.resource;
    if (!img) return;
    const res = src?.resolution || 1;
    const [fx, fy, fw, fh, ox, oy] = a.rects[i];
    const k = (this.S / a.ppm) * (o.scale ?? 1);
    const c = this.ctx;
    c.save();
    c.globalAlpha = o.alpha ?? 1;
    c.translate(this.px(x), this.py(y));
    if (o.rot) c.rotate(o.rot);
    if (o.flip) c.scale(-1, 1);
    try {
      c.drawImage(img, fx * res, fy * res, fw * res, fh * res, -ox * k, -oy * k, fw * k, fh * k);
    } catch {
      c.restore();
      return;
    }
    c.restore();
  }

  anim(key: string, t: number, x: number, y: number, o: { flip?: boolean; rot?: number; alpha?: number; loop?: boolean; scale?: number } = {}): void {
    this.sprite(key, this.frame(key, t, o.loop ?? true), x, y, o);
  }

  shadow(x: number, y: number, w = 0.55): void {
    const c = this.ctx;
    const k = Math.max(0.25, 1 - y * 0.35);
    c.save();
    c.globalAlpha = 0.32 * k;
    c.fillStyle = '#140818';
    c.beginPath();
    c.ellipse(this.px(x), this.gy, w * this.S * k, 0.11 * this.S * k, 0, 0, Math.PI * 2);
    c.fill();
    c.restore();
  }

  ground(scroll = 0): void {
    const c = this.ctx;
    c.fillStyle = 'rgba(255, 241, 214, 0.08)';
    c.fillRect(0, this.gy, this.W, this.H - this.gy);
    c.fillStyle = 'rgba(255, 241, 214, 0.55)';
    c.fillRect(0, this.gy - 1, this.W, 2);
    c.fillStyle = 'rgba(255, 241, 214, 0.22)';
    const step = 0.9 * this.S;
    let off = -((scroll * this.S) % step);
    if (off > 0) off -= step;
    for (let x = off; x < this.W; x += step) c.fillRect(x, this.gy + 5, step * 0.4, 2);
  }

  hero(t: number, x: number, y: number, pose: 'run' | 'idle' | 'jump' | 'slide' | 'crouch' | 'throw', u = 0): void {
    this.shadow(x + 0.05, y);
    if (pose === 'jump') this.sprite('hero.jump', Math.min(7, Math.floor(clamp01(u) * 8)), x, y);
    else if (pose === 'slide') this.sprite('hero.slide', Math.min(7, Math.floor(clamp01(u) * 8)), x, y);
    else if (pose === 'throw') this.anim('hero.throw', t, x, y, { loop: false });
    else this.anim('hero.' + pose, t, x, y);
  }
}

const runJump: Draw = (d, t) => {
  const v = 3.4;
  const hx = 1.5;
  const s0 = 6.0;
  const sx = s0 - t * v;
  d.ground(t * v);
  d.sprite('haz.spikes', 0, sx, 0);
  const j0 = (s0 - hx) / v - 0.31;
  const u = (t - j0) / 0.62;
  if (u > 0 && u < 1) d.hero(t, hx, arc(u, 1.3), 'jump', u);
  else d.hero(t, hx, 0, 'run');
};

const hop: Draw = (d, t) => {
  d.ground();
  const ex = 3.4;
  const go = 0.4;
  const land = 0.95;
  const top = 1.42;
  const x1 = 0.2 + go * 2.4;
  if (t <= land) {
    d.shadow(ex, 0, 0.45);
    d.anim('rifleman.idle', t, ex, 0, { flip: true });
  } else {
    const k = t - land;
    const fade = 1 - seg(t, 2.3, 2.7);
    d.shadow(ex, 0, 0.45);
    d.anim('rifleman.bonk', k, ex, 0, { flip: true, loop: false, alpha: fade });
    if (k < 0.4) d.anim('fx.bonk', k, ex, top + 0.15, { loop: false });
    else if (fade > 0.05) d.anim('fx.stars', k, ex, top - 0.2, { alpha: fade });
  }
  if (t < go) d.hero(t, 0.2 + t * 2.4, 0, 'run');
  else if (t < land) {
    const u = (t - go) / (land - go);
    d.hero(t, x1 + (ex - x1) * u, top * u + arc(u, 1.0), 'jump', u);
  } else if (t < land + 0.65) {
    const u = (t - land) / 0.65;
    d.hero(t, ex + u * 1.3, Math.max(0, top * (1 - u) + arc(u, 1.1)), 'jump', u);
  } else d.hero(t, ex + 1.3, 0, 'idle');
};

const boot: Draw = (d, t) => {
  d.ground();
  const drumX = 2.1;
  const ex = 4.4;
  const hit = 0.62;
  const fly = 0.4;
  const boom = hit + fly;
  if (t < hit) {
    d.shadow(drumX, 0, 0.4);
    d.sprite('prop.drum', 0, drumX, 0);
  } else if (t < boom) {
    const u = (t - hit) / fly;
    const x = drumX + (ex - drumX) * u;
    const y = 0.15 + arc(u, 1.0);
    d.shadow(x, y, 0.35);
    d.sprite('prop.drum', 0, x, y - 0.5, { rot: u * 7 });
  }
  if (t < boom) {
    d.shadow(ex, 0, 0.45);
    d.anim('rifleman.idle', t, ex, 0, { flip: true });
  } else {
    const k = t - boom;
    const tx = ex + k * 2.0;
    const ty = Math.max(0, arc(Math.min(1, k / 0.9), 1.3));
    const a = 1 - seg(t, 2.2, 2.6);
    if (k < 0.9) d.anim('rifleman.tumble', k, tx, ty + 0.55, { flip: true, alpha: a });
    else d.sprite('rifleman.death', 7, tx, 0, { flip: true, alpha: a });
    d.anim('fx.explosion', k, ex - 0.1, 0, { loop: false, scale: 0.55 });
  }
  if (t < 0.3) d.hero(t, 0.3 + t * 2.4, 0, 'run');
  else if (t < 0.3 + 0.34) {
    const u = (t - 0.3) / 0.34;
    d.hero(t, 1.02 + smooth(u) * 0.5, 0, 'slide', u);
    if (u > 0.2) d.anim('fx.dust_slide', t - 0.37, 0.9, 0, { loop: false, alpha: 0.8 });
  } else d.hero(t - 0.64, 1.52, 0, 'idle');
};

const crouch: Draw = (d, t) => {
  d.ground();
  const hx = 1.1;
  const ex = 4.4;
  const down = t > 0.35 && t < 2.15;
  d.shadow(ex, 0, 0.45);
  const shots = [0.75, 1.05, 1.35];
  const shooting = t > 0.6 && t < 1.6;
  if (shooting) d.anim('rifleman.shoot', (t - 0.6) * 1.6, ex, 0, { flip: true });
  else d.anim('rifleman.idle', t, ex, 0, { flip: true });
  for (const s of shots) {
    const k = t - s;
    if (k < 0 || k > 0.9) continue;
    const x = ex - 0.65 - k * 7;
    if (x < -0.5) continue;
    d.sprite('proj.enemy_bullet', 0, x, 1.06, { rot: Math.PI });
  }
  d.hero(t, hx, 0, down ? 'crouch' : 'idle');
};

const grenade: Draw = (d, t) => {
  d.ground();
  const hx = 0.8;
  const bagX = 2.9;
  const ex = 4.4;
  const rel = 0.5;
  const land = 1.3;
  d.shadow(bagX, 0, 0.9);
  d.sprite('haz.sandbags', 0, bagX, 0);
  if (t < land) {
    d.anim('rifleman.idle', t, ex, 0, { flip: true });
  } else {
    const k = t - land;
    const a = 1 - seg(t, 2.4, 2.8);
    d.anim('rifleman.death', k, ex, 0, { flip: true, loop: false, alpha: a });
    d.anim('fx.explosion', k, ex, 0, { loop: false, scale: 0.6 });
  }
  if (t >= rel && t < land) {
    const u = (t - rel) / (land - rel);
    const x = hx + 0.3 + (ex - hx - 0.3) * u;
    const y = 1.3 + (0.1 - 1.3) * u + arc(u, 1.6);
    d.sprite('proj.grenade', 0, x, y, { rot: u * 9 });
  }
  if (t > 0.3 && t < 0.3 + 0.48) d.hero(t - 0.3, hx, 0, 'throw');
  else d.hero(t, hx, 0, 'idle');
};

const captive: Draw = (d, t) => {
  d.ground();
  const cx = 3.5;
  const reach = 1.0;
  if (t < reach) {
    d.shadow(cx, 0, 0.4);
    d.anim('captive.tied', t, cx, 0, { flip: true });
  } else if (t < reach + 0.88) {
    d.shadow(cx, 0, 0.4);
    d.anim('captive.freed', t - reach, cx, 0, { flip: true, loop: false });
  } else {
    const k = t - reach - 0.88;
    const a = 1 - seg(t, 2.6, 3.0);
    const x = cx + k * 2.6;
    d.shadow(x, 0, 0.4);
    d.anim('captive.run', k, x, 0, { alpha: a });
  }
  if (t < reach) d.hero(t, 0.4 + (cx - 0.75 - 0.4) * (t / reach), 0, 'run');
  else d.hero(t, cx - 0.75, 0, 'idle');
};

const MOVES: Move[] = [
  { name: 'Run and jump', line: 'Over gaps and spikes', controls: ['steer', 'jump'], len: 2.4, still: 1.32, span: 5.0, draw: runJump },
  { name: 'Hop', line: 'Land on a head: he is out', controls: ['jump'], len: 2.9, still: 0.9, span: 5.2, draw: hop },
  { name: 'Boot', line: 'Kick drums, duds and shells back', controls: ['boot'], len: 2.8, still: 0.78, span: 5.0, draw: boot },
  { name: 'Crouch', line: 'Duck under shots', controls: ['down'], len: 2.5, still: 1.3, span: 5.0, draw: crouch },
  { name: 'Grenade', line: 'Throw it over cover', controls: ['grenade'], len: 3.0, still: 0.95, span: 5.0, draw: grenade },
  { name: 'Free a captive', line: 'Run into him to untie him', controls: ['right'], len: 3.0, still: 1.3, span: 5.0, draw: captive },
];

export class HowTo {
  readonly root: HTMLElement;
  readonly closeBtn: HTMLButtonElement;
  private readonly art: HTMLElement;
  private readonly grid: HTMLElement;
  private readonly cards: Card[] = [];
  private readonly demo = new Demo();
  private raf = 0;
  private t0 = 0;
  private on = false;
  private device: Device = 'keyboard';
  private L: UILayout | null = null;
  private reduce = false;
  onClose: () => void = () => undefined;

  constructor(parent: HTMLElement) {
    this.root = el('div', 'screen', parent);
    this.root.id = 'howto';
    this.root.setAttribute('role', 'dialog');
    this.root.setAttribute('aria-modal', 'true');
    this.root.setAttribute('aria-labelledby', 'howto-title');
    this.art = el('div', 'art', this.root);
    el('div', 'shade', this.root);
    const head = el('div', 'head', this.root);
    const h = el('h2', '', head);
    h.id = 'howto-title';
    h.textContent = 'How to play';
    this.closeBtn = el('button', 'pill', head);
    this.closeBtn.type = 'button';
    this.closeBtn.textContent = 'Got it';
    this.closeBtn.addEventListener('click', () => this.onClose());
    this.grid = el('div', 'grid', this.root);
    for (const m of MOVES) {
      const root = el('div', 'card', this.grid);
      const canvas = el('canvas', '', root);
      canvas.setAttribute('aria-hidden', 'true');
      const text = el('div', 'text', root);
      el('div', 'name', text).textContent = m.name;
      el('div', 'line', text).textContent = m.line;
      const glyphs = el('div', 'ctl', text);
      const label = el('span', 'sr', text);
      this.cards.push({ m, root, canvas, glyphs, label });
    }
    onFamily(() => this.glyphs());
    const art = uiUrl('title_wide');
    if (art) this.art.style.backgroundImage = `url("${art}")`;
  }

  setSprites(get: SpriteGet): void {
    this.demo.get = get;
  }

  setReduce(on: boolean): void {
    this.reduce = on;
  }

  setDevice(d: Device): void {
    if (d === this.device) return;
    this.device = d;
    this.glyphs();
  }

  private glyphs(): void {
    for (const c of this.cards) {
      c.glyphs.textContent = '';
      for (const k of c.m.controls) glyph(k, { device: this.device, riding: false }, c.glyphs);
      c.label.textContent = ` ${c.m.controls.map((k) => spoken(k, this.device)).join(' and ')}`;
    }
  }

  show(): void {
    this.on = true;
    this.glyphs();
    if (this.L) this.layout(this.L);
    this.t0 = performance.now();
    cancelAnimationFrame(this.raf);
    const tick = (): void => {
      if (!this.on) return;
      this.paint((performance.now() - this.t0) / 1000);
      this.raf = requestAnimationFrame(tick);
    };
    this.raf = requestAnimationFrame(tick);
  }

  hide(): void {
    this.on = false;
    cancelAnimationFrame(this.raf);
  }

  layout(L: UILayout): void {
    this.L = L;
    const sf = L.safe;
    const r = this.root.style;
    r.setProperty('--pt', `${Math.max(10, sf.t + 8)}px`);
    r.setProperty('--pr', `${Math.max(14, sf.r + 12)}px`);
    r.setProperty('--pb', `${Math.max(10, sf.b + 8)}px`);
    r.setProperty('--pl', `${Math.max(14, sf.l + 12)}px`);
    const wide = !L.portrait;
    const side = wide && L.H < 620;
    this.root.classList.toggle('side', side);
    this.root.classList.toggle('tall', !wide);
    if (!this.on) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    for (const c of this.cards) {
      const b = c.canvas.getBoundingClientRect();
      const w = Math.max(1, Math.round(b.width * dpr));
      const h = Math.max(1, Math.round(b.height * dpr));
      if (c.canvas.width !== w || c.canvas.height !== h) {
        c.canvas.width = w;
        c.canvas.height = h;
      }
    }
  }

  private paint(time: number): void {
    const d = this.demo;
    d.reduce = this.reduce;
    for (const c of this.cards) {
      const cv = c.canvas;
      if (!cv.width || !cv.height) continue;
      const ctx = cv.getContext('2d');
      if (!ctx) continue;
      d.ctx = ctx;
      d.W = cv.width;
      d.H = cv.height;
      d.gy = Math.round(cv.height * 0.84);
      d.S = Math.min(cv.width / c.m.span, (d.gy - 4) / 3.3);
      d.x0 = -(cv.width / d.S - c.m.span) / 2;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, cv.width, cv.height);
      ctx.imageSmoothingEnabled = true;
      const t = this.reduce ? c.m.still : time % c.m.len;
      c.m.draw(d, t);
    }
  }
}
