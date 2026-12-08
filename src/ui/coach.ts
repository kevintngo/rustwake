import { COACH, danger, herX, snap, watch, type CoachEntry, type CoachSnap, type CoachSpot } from '../data/coach';
import type { Device } from '../input/input';
import type { World } from '../sim/world';
import { el } from './dom';
import { glyph, keyFamily, onFamily, spoken } from './glyphs';

interface Box {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

interface CoachFrame {
  play: boolean;
  device: Device;
  auto: boolean;
  alpha: number;
  w: number;
  h: number;
  ppu: number;
  toScreen(x: number, y: number): { x: number; y: number };
  keepOut: () => Box[];
}

interface CoachStore {
  seen(id: string): boolean;
  done(id: string): void;
}

interface Cur {
  e: CoachEntry;
  key: string;
  ref: unknown;
  s: CoachSnap;
  age: number;
  veil: boolean;
  calmT: number;
}

const SLOW = 0.3;
const GAP = 1.4;
const LIFE = 9;
const MARGIN = 8;

const overlap = (a: Box, b: Box): number => Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)) * Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0));

export class Coach {
  enabled = true;
  scale = 1;
  holdFire = false;
  readonly root: HTMLElement;
  private readonly ring: HTMLElement;
  private readonly chev: HTMLElement;
  private readonly tip: HTMLElement;
  private readonly glyphBox: HTMLElement;
  private readonly words: HTMLElement;
  private readonly live: HTMLElement;
  private list: CoachEntry[] = [];
  private lv = '';
  private cur: Cur | null = null;
  private gap = 1;
  private slowT = 0;
  private readonly tries = new Map<string, number>();
  private side = -1;
  private tipW = 0;
  private tipH = 0;
  private glyphKey = '';
  private shown = false;
  private riding = false;
  private device: Device = 'keyboard';
  onShow: () => void = () => undefined;

  constructor(
    parent: HTMLElement,
    private readonly store: CoachStore,
  ) {
    this.root = el('div', '', parent);
    this.root.id = 'coach';
    this.ring = el('div', 'ring', this.root);
    this.chev = el('div', 'chev', this.root);
    const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    s.setAttribute('viewBox', '0 0 24 24');
    const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    p.setAttribute('d', 'M5 8l7 8 7-8');
    s.appendChild(p);
    this.chev.appendChild(s);
    this.tip = el('div', 'tip', this.root);
    this.glyphBox = el('span', 'gl', this.tip);
    this.words = el('span', 'words', this.tip);
    this.live = el('div', 'sr', this.root);
    this.live.setAttribute('role', 'status');
    this.live.setAttribute('aria-live', 'polite');
    onFamily(() => (this.glyphKey = ''));
  }

  setLevel(id: string): void {
    this.lv = id;
    this.list = COACH[id] ?? [];
    this.reset();
  }

  reset(): void {
    this.cur = null;
    this.gap = 1;
    this.slowT = 0;
    this.scale = 1;
    this.holdFire = false;
    this.tries.clear();
    this.hide();
  }

  act(): void {
    if (!this.cur) return;
    this.slowT = 0;
    this.scale = 1;
  }

  get active(): boolean {
    return !!this.cur && !this.cur.veil;
  }

  update(w: World, dt: number, f: CoachFrame): void {
    this.device = f.device;
    if (!this.enabled || !f.play || !w) {
      if (!f.play) this.hide();
      if (!this.enabled) {
        this.cur = null;
        this.hide();
      }
      this.scale = 1;
      this.holdFire = false;
      return;
    }
    this.riding = w.hero.ride > 0;
    this.safe(() => watch(w), undefined);
    if (this.cur) this.track(w, dt, f);
    else {
      this.gap -= dt;
      if (this.gap <= 0 && !(w.hitstop > 0)) this.look(w, f);
    }
    this.slowT -= dt;
    const want = this.cur && !this.cur.veil && this.slowT > 0 ? SLOW : 1;
    const k = Math.min(1, dt * (want < this.scale ? 12 : 4));
    this.scale += (want - this.scale) * k;
    if (Math.abs(this.scale - want) < 0.01) this.scale = want;
    const c = this.cur;
    this.holdFire = c && c.e.calm ? !c.veil : this.calmAhead(w);
  }

  private calmAhead(w: World): boolean {
    for (const e of this.list) {
      if (!e.calm) continue;
      const key = `${this.lv}.${e.id}`;
      if (this.store.seen(key)) continue;
      if (this.safe(() => (e.hold ? e.hold(w) : !!e.when(w)), false)) return true;
    }
    return false;
  }

  private safe<T>(fn: () => T, fallback: T): T {
    try {
      return fn();
    } catch {
      return fallback;
    }
  }

  private look(w: World, f: CoachFrame): void {
    for (const e of this.list) {
      const key = `${this.lv}.${e.id}`;
      if (this.store.seen(key)) continue;
      if (e.manual && f.auto) continue;
      if (e.auto && !f.auto) continue;
      const ref = this.safe(() => e.when(w), null);
      if (!ref) continue;
      if (!e.brave && this.safe(() => danger(w, ref), true)) continue;
      const spot = this.safe(() => e.where(w, ref, f.alpha), null);
      if (!spot) continue;
      this.cur = { e, key, ref, s: snap(w, ref), age: 0, veil: false, calmT: 0 };
      this.slowT = e.slow ?? 1.4;
      this.side = -1;
      this.setContent(e, true);
      this.draw(w, spot, f);
      this.onShow();
      return;
    }
  }

  private track(w: World, dt: number, f: CoachFrame): void {
    const c = this.cur!;
    const e = c.e;
    const done = this.safe(() => e.done(w, c.ref, c.s), false);
    if (done) {
      this.store.done(c.key);
      this.finish(true, e);
      return;
    }
    const spot = this.safe(() => e.where(w, c.ref, f.alpha), null);
    if (!c.veil) c.age += dt;
    if (!spot || c.age > LIFE || this.passed(w, e, spot, f)) {
      const n = (this.tries.get(c.key) ?? 0) + 1;
      this.tries.set(c.key, n);
      if (n >= (e.tries ?? 3)) this.store.done(c.key);
      this.finish(false, e);
      return;
    }
    const risk = !e.brave && this.safe(() => danger(w, c.ref), false);
    if (risk) {
      c.veil = true;
      c.calmT = 0;
    } else if (c.veil) {
      c.calmT += dt;
      if (c.calmT > 0.4) c.veil = false;
    }
    if (this.glyphKey !== this.keyFor(e)) this.setContent(e, false);
    this.draw(w, spot, f);
  }

  private passed(w: World, e: CoachEntry, spot: CoachSpot, f: CoachFrame): boolean {
    const p = f.toScreen(spot.x, spot.y);
    if (p.x < -12 || p.x > f.w + 12 || p.y < -12 || p.y > f.h + 12) return true;
    return !e.her && !e.stay && spot.x < this.safe(() => herX(w), spot.x) - 1.5;
  }

  private finish(ok: boolean, e: CoachEntry): void {
    this.cur = null;
    this.gap = e.her ? 0.5 : GAP;
    this.slowT = 0;
    this.root.classList.toggle('ok', ok);
    this.hide();
  }

  hide(): void {
    if (!this.shown) return;
    this.shown = false;
    this.root.classList.remove('on');
    this.live.textContent = '';
  }

  private keyFor(e: CoachEntry): string {
    return `${e.id}|${this.device}|${this.riding}|${keyFamily()}`;
  }

  private setContent(e: CoachEntry, fresh: boolean): void {
    this.glyphKey = this.keyFor(e);
    this.glyphBox.textContent = '';
    this.glyphBox.style.display = e.control ? '' : 'none';
    this.tip.classList.toggle('bare', !e.control);
    if (e.control) glyph(e.control, { device: this.device, riding: this.riding }, this.glyphBox);
    this.words.textContent = e.words;
    this.tipW = this.tipH = 0;
    if (fresh) {
      this.live.textContent = e.control ? `${e.words}: ${spoken(e.control, this.device)}` : e.words;
      this.root.classList.remove('ok');
    }
  }

  private draw(w: World, spot: CoachSpot, f: CoachFrame): void {
    const c = this.cur!;
    const on = !c.veil;
    if (on !== this.shown) {
      this.shown = on;
      this.root.classList.toggle('on', on);
    }
    if (!on) return;
    const p = f.toScreen(spot.x, spot.y);
    const h = w.hero;
    const a = f.toScreen(h.x - 0.5, h.y + (h.crouch ? 1.1 : 1.75));
    const b = f.toScreen(h.x + 0.5, h.y - 0.05);
    const hb = { x0: Math.min(a.x, b.x), y0: Math.min(a.y, b.y), x1: Math.max(a.x, b.x), y1: Math.max(a.y, b.y) };
    const gap = Math.hypot(Math.max(hb.x0 - p.x, 0, p.x - hb.x1), Math.max(hb.y0 - p.y, 0, p.y - hb.y1));
    const R = spot.r > 0 ? Math.max(14, Math.min(Math.max(20, spot.r * f.ppu), gap - 4)) : 0;
    const ring = this.ring.style;
    if (R > 0) {
      ring.display = '';
      ring.width = ring.height = `${R * 2}px`;
      ring.transform = `translate(${p.x - R}px, ${p.y - R}px)`;
    } else ring.display = 'none';
    const mark = c.e.mark ?? '';
    const cs = Math.max(22, Math.min(34, 0.55 * f.ppu));
    const keep: Box[] = [];
    let up = R > 0 ? R : 8;
    if (mark && R > 0) {
      const rot = { down: 0, up: 180, right: -90, left: 90 }[mark];
      const off = R + cs * 0.75;
      const cx = mark === 'right' ? p.x - off : mark === 'left' ? p.x + off : p.x;
      const cy = mark === 'down' || mark === 'up' ? p.y - off : p.y;
      const st = this.chev.style;
      st.display = '';
      st.width = st.height = `${cs}px`;
      st.transform = `translate(${cx - cs / 2}px, ${cy - cs / 2}px) rotate(${rot}deg)`;
      keep.push({ x0: cx - cs / 2 - 2, y0: cy - cs / 2 - 2, x1: cx + cs / 2 + 2, y1: cy + cs / 2 + 2 });
      if (mark === 'down') up = off + cs / 2;
    } else this.chev.style.display = 'none';
    const bw = Math.max(R, 0.45 * f.ppu);
    keep.push({ x0: p.x - bw, y0: p.y, x1: p.x + bw, y1: p.y + Math.max(R, 1.5 * f.ppu) });
    keep.push({ x0: hb.x0 - 6, y0: hb.y0 - 6, x1: hb.x1 + 6, y1: hb.y1 + 6 });
    if (R > 0) keep.push({ x0: p.x - R - 4, y0: p.y - R - 4, x1: p.x + R + 4, y1: p.y + R + 4 });
    for (const e of w.enemies ?? []) {
      if (!e.active || e.state === 'dead' || e === c.ref) continue;
      const ea = f.toScreen(e.x - e.w / 2, e.y + e.h);
      if (ea.x < -60 || ea.x > f.w + 60) continue;
      const eb = f.toScreen(e.x + e.w / 2, e.y);
      keep.push({ x0: Math.min(ea.x, eb.x) - 4, y0: Math.min(ea.y, eb.y) - 4, x1: Math.max(ea.x, eb.x) + 4, y1: Math.max(ea.y, eb.y) + 4 });
    }
    for (const k of f.keepOut()) keep.push(k);
    if (!this.tipW) {
      this.tipW = this.tip.offsetWidth;
      this.tipH = this.tip.offsetHeight;
    }
    const tw = this.tipW;
    const th = this.tipH;
    const g = 10;
    const rr = Math.max(R, 8);
    const cand: [number, number][] = [
      [p.x - tw / 2, p.y - up - g - th],
      [p.x - tw / 2, p.y + rr + g],
      [p.x + rr + g, p.y - th / 2],
      [p.x - rr - g - tw, p.y - th / 2],
      [p.x + rr * 0.5, p.y - up - g - th],
      [p.x - rr * 0.5 - tw, p.y - up - g - th],
      [p.x + rr * 0.5, p.y + rr + g],
      [p.x - rr * 0.5 - tw, p.y + rr + g],
      [p.x + rr + g, p.y - rr - th],
      [p.x - rr - g - tw, p.y - rr - th],
    ];
    let best = -1;
    let bestScore = Infinity;
    const boxes: Box[] = [];
    for (let i = 0; i < cand.length; i++) {
      const x = Math.max(MARGIN, Math.min(f.w - MARGIN - tw, cand[i][0]));
      const y = Math.max(MARGIN, Math.min(f.h - MARGIN - th, cand[i][1]));
      const bx = { x0: x, y0: y, x1: x + tw, y1: y + th };
      boxes.push(bx);
      let o = 0;
      for (const k of keep) o += overlap(bx, k);
      const drift = Math.hypot(x - cand[i][0], y - cand[i][1]);
      const score = o * 10 + drift * 2 + i * 6 - (i === this.side ? 40 : 0);
      if (score < bestScore) {
        bestScore = score;
        best = i;
      }
    }
    this.side = best;
    const bx = boxes[best];
    const t = this.tip.style;
    t.transform = `translate(${Math.round(bx.x0)}px, ${Math.round(bx.y0)}px)`;
    const dir = best === 1 || best === 6 || best === 7 ? 'up' : best === 2 || best === 8 ? 'left' : best === 3 || best === 9 ? 'right' : 'down';
    this.tip.dataset.dir = R > 0 || c.e.her ? dir : '';
    const px = Math.max(14, Math.min(tw - 14, p.x - bx.x0));
    const py = Math.max(12, Math.min(th - 12, p.y - bx.y0));
    t.setProperty('--px', `${px}px`);
    t.setProperty('--py', `${py}px`);
  }
}
