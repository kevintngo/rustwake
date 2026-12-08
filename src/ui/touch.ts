import type { Button, Input } from '../input/input';
import { el, iconButton, setButtonPicture, uiUrl } from './dom';
import type { UILayout } from './ui';

const DEAD = 0.22;

interface Pad {
  b: Button;
  e: HTMLButtonElement;
  id: number;
}

export class Touch {
  readonly root: HTMLElement;
  readonly deck: HTMLElement;
  private readonly zone: HTMLElement;
  private readonly base: HTMLElement;
  private readonly knob: HTMLElement;
  private readonly ghost: HTMLElement;
  private readonly pads: Pad[] = [];
  private stickId = -1;
  private sx = 0;
  private sy = 0;
  private radius = 56;
  private on = false;
  private manual = false;
  private L: UILayout | null = null;
  zones: { x: number; y: number; r: number }[] = [];

  constructor(parent: HTMLElement, private readonly input: Input) {
    this.deck = el('div', '', parent);
    this.deck.id = 'deck';
    const deckUrl = uiUrl('deck_panel');
    if (deckUrl) this.deck.style.backgroundImage = `url("${deckUrl}")`;
    this.root = el('div', '', parent);
    this.root.id = 'touch';
    this.zone = el('div', 'zone', this.root);
    this.ghost = el('div', 'hint-stick', this.root);
    this.picture('stick_base', this.ghost);
    this.base = el('div', 'stick', this.root);
    this.picture('stick_base', this.base);
    this.knob = el('div', 'knob', this.base);
    this.picture('stick_knob', this.knob);
    for (const b of ['grenade', 'boot', 'jump', 'fire'] as Button[]) {
      const pic = b === 'boot' && !uiUrl('btn_boot') ? 'btn_roll' : 'btn_' + b;
      const e = iconButton(pic, 'pad-' + b, this.root);
      this.pads.push({ b, e, id: -1 });
      e.addEventListener('pointerdown', (ev) => this.press(ev, b));
    }
    this.zone.addEventListener('pointerdown', (ev) => this.stickDown(ev));
    window.addEventListener('pointermove', (ev) => this.move(ev), { passive: true });
    window.addEventListener('pointerup', (ev) => this.up(ev));
    window.addEventListener('pointercancel', (ev) => this.up(ev));
  }

  private picture(name: string, parent: HTMLElement): void {
    const url = uiUrl(name);
    if (url) {
      const i = el('img', '', parent);
      i.src = url;
      i.alt = '';
      i.draggable = false;
    } else el('div', 'ring', parent);
  }

  private riding = false;

  setRiding(on: boolean): void {
    if (on === this.riding) return;
    this.riding = on;
    const pad = this.pads.find((p) => p.b === 'boot');
    if (!pad || !uiUrl('btn_ram')) return;
    setButtonPicture(pad.e, on ? 'btn_ram' : uiUrl('btn_boot') ? 'btn_boot' : 'btn_roll');
  }

  show(on: boolean, manual: boolean): void {
    if (on !== this.on) {
      this.on = on;
      this.root.classList.toggle('on', on);
      if (!on) this.releaseAll();
    }
    if (manual !== this.manual) {
      this.manual = manual;
      if (!manual) this.release(this.pads[3]);
      if (this.L) this.layout(this.L);
    }
    this.ghost.style.display = on && this.stickId < 0 ? 'block' : 'none';
  }

  releaseAll(): void {
    for (const p of this.pads) this.release(p);
    this.stickId = -1;
    this.base.classList.remove('on');
    this.input.touchStick(0, false);
  }

  private release(p: Pad): void {
    if (p.id >= 0 || p.e.classList.contains('down')) {
      p.id = -1;
      p.e.classList.remove('down');
      this.input.touchButton(p.b, false);
    }
  }

  private press(ev: PointerEvent, b: Button): void {
    ev.preventDefault();
    ev.stopPropagation();
    const p = this.pads.find((x) => x.b === b)!;
    p.id = ev.pointerId;
    p.e.classList.add('down');
    this.input.touchButton(b, true);
    if (navigator.vibrate) {
      try {
        navigator.vibrate(8);
      } catch {
      }
    }
  }

  private stickDown(ev: PointerEvent): void {
    ev.preventDefault();
    if (this.stickId >= 0) return;
    this.stickId = ev.pointerId;
    this.sx = ev.clientX;
    this.sy = ev.clientY;
    this.base.style.left = `${this.sx}px`;
    this.base.style.top = `${this.sy}px`;
    this.knob.style.left = '50%';
    this.knob.style.top = '50%';
    this.base.classList.add('on');
    this.ghost.style.display = 'none';
    this.input.touchStick(0, false);
  }

  private move(ev: PointerEvent): void {
    if (ev.pointerId !== this.stickId) return;
    let dx = ev.clientX - this.sx;
    let dy = ev.clientY - this.sy;
    const r = this.radius;
    const d = Math.hypot(dx, dy);
    if (d > r * 1.35) {
      const k = (d - r * 1.35) / d;
      this.sx += dx * k;
      this.sy += dy * k;
      this.base.style.left = `${this.sx}px`;
      this.base.style.top = `${this.sy}px`;
      dx = ev.clientX - this.sx;
      dy = ev.clientY - this.sy;
    }
    const kd = Math.min(1, r / Math.max(1, Math.hypot(dx, dy)));
    this.knob.style.left = `calc(50% + ${dx * kd}px)`;
    this.knob.style.top = `calc(50% + ${dy * kd}px)`;
    let mx = dx / r;
    mx = Math.max(-1, Math.min(1, mx));
    if (Math.abs(mx) < DEAD) mx = 0;
    else mx = Math.sign(mx) * ((Math.abs(mx) - DEAD) / (1 - DEAD)) ** 0.7;
    const down = dy / r > 0.5 && dy > Math.abs(dx) * 0.8;
    this.input.touchStick(down && Math.abs(mx) < 0.5 ? 0 : mx, down);
  }

  private up(ev: PointerEvent): void {
    if (ev.pointerId === this.stickId) {
      this.stickId = -1;
      this.base.classList.remove('on');
      this.input.touchStick(0, false);
      if (this.on) this.ghost.style.display = 'block';
    }
    for (const p of this.pads) if (p.id === ev.pointerId) this.release(p);
  }

  layout(L: UILayout): void {
    this.L = L;
    const sf = L.safe;
    const shown: { e: HTMLElement; x: number; y: number; r: number }[] = [];
    const place = (p: Pad, x: number, y: number, size: number, hidden = false): void => {
      p.e.style.left = `${x}px`;
      p.e.style.top = `${y}px`;
      p.e.style.width = `${size}px`;
      p.e.style.height = `${size}px`;
      p.e.classList.toggle('hidden', hidden);
      if (!hidden) shown.push({ e: p.e, x, y, r: size / 2 });
    };
    const [gren, boot, jump, fire] = this.pads;
    this.root.classList.toggle('translucent', !L.portrait);
    this.deck.classList.toggle('on', L.portrait);
    let ring = { x: 0, y: 0, r: 0 };
    if (L.portrait) {
      const top = L.viewY + L.viewH;
      const h = L.H - top;
      this.deck.style.top = `${top}px`;
      this.deck.style.height = `${h}px`;
      const usable = h - sf.b;
      const wide = L.W - sf.l - sf.r;
      const k = Math.min(1.25, Math.max(0.8, usable / 250), Math.max(0.8, wide / 380));
      const J = 104 * k;
      const S = 80 * k;
      const F = 84 * k;
      const gap = 18 * k;
      const jx = L.W - sf.r - 18 * k - J / 2;
      const jy = top + usable - 16 * k - J / 2;
      const R = J / 2 + S / 2 + gap;
      place(jump, jx, jy, J);
      place(gren, jx, jy - R, S);
      let bx: number;
      let by: number;
      if (this.manual) {
        const fx = jx - (J / 2 + F / 2 + gap);
        place(fire, fx, jy, F);
        bx = fx;
        by = jy - (F / 2 + S / 2 + gap);
      } else {
        place(fire, 0, 0, F, true);
        const clear = 2 * Math.asin(Math.min(1, (S + gap) / (2 * R)));
        const a = Math.PI / 2 + Math.max(clear, 0.95);
        bx = jx + Math.cos(a) * R;
        by = jy - Math.sin(a) * R;
      }
      place(boot, bx, by, S);
      let left = Infinity;
      for (const s of shown) left = Math.min(left, s.x - s.r);
      const B = Math.max(96 * k, Math.min(150 * k, left - gap - (sf.l + 10)));
      ring = { x: sf.l + 10 + B / 2, y: Math.min(top + usable * 0.58, top + usable - 10 - B / 2), r: B / 2 };
      this.zone.style.left = '0px';
      this.zone.style.top = `${top}px`;
      this.zone.style.width = `${Math.max(B + sf.l + 10, left - gap)}px`;
      this.zone.style.height = `${h}px`;
      this.radius = 0.41 * B;
      this.sizeStick(B, 0.49 * B);
    } else {
      const k = L.compact ? 1 : 1.2;
      const J = 88 * k;
      const S = 68 * k;
      const F = 80 * k;
      const jx = L.W - sf.r - 18 * k - J / 2;
      const jy = L.H - sf.b - 12 * k - J / 2;
      place(jump, jx, jy, J);
      const rx = jx - J / 2 - 14 * k - S / 2;
      const ry = L.H - sf.b - 12 * k - S / 2;
      place(boot, rx, ry, S);
      place(gren, rx - S - 12 * k, ry, S);
      place(fire, jx, jy - J / 2 - 12 * k - F / 2, F, !this.manual);
      this.zone.style.left = '0px';
      this.zone.style.top = `${L.H * 0.28}px`;
      this.zone.style.width = `${L.W * 0.5}px`;
      this.zone.style.height = `${L.H * 0.72}px`;
      this.radius = 56 * k;
      this.sizeStick(128 * k, 62 * k);
      ring = { x: sf.l + 20 * k + 64 * k, y: L.H - sf.b - 16 * k - 64 * k, r: 64 * k };
    }
    this.ghost.style.left = `${ring.x}px`;
    this.ghost.style.top = `${ring.y}px`;
    this.zones = [...shown.map((z) => ({ x: z.x, y: z.y, r: z.r })), ring];
    for (const s of shown) {
      let g = Infinity;
      for (const o of shown) if (o !== s) g = Math.min(g, Math.hypot(o.x - s.x, o.y - s.y) - o.r - s.r);
      g = Math.min(g, Math.hypot(ring.x - s.x, ring.y - s.y) - ring.r - s.r);
      s.e.style.setProperty('--hit', `${Math.max(0, Math.min(12, Math.floor((g - 8) / 2)))}px`);
    }
  }

  private sizeStick(base: number, knob: number): void {
    for (const e of [this.base, this.ghost]) {
      e.style.width = `${base}px`;
      e.style.height = `${base}px`;
    }
    this.knob.style.width = `${knob}px`;
    this.knob.style.height = `${knob}px`;
  }
}
