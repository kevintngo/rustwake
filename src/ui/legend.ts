import type { CoachControl, RideMode } from '../data/coach';
import type { Device } from '../input/input';
import { el } from './dom';
import { glyph, keyFamily, spoken } from './glyphs';

type LegendUse = 'move' | 'jump' | 'crouch' | 'up' | 'fire' | 'boot' | 'grenade' | 'pause';

interface Item {
  c: CoachControl;
  word: string;
  use: LegendUse;
  manual?: boolean;
}

const SETS: Record<RideMode, Item[]> = {
  foot: [
    { c: 'steer', word: 'Move', use: 'move' },
    { c: 'jump', word: 'Jump', use: 'jump' },
    { c: 'down', word: 'Crouch', use: 'crouch' },
    { c: 'fire', word: 'Fire', use: 'fire', manual: true },
    { c: 'boot', word: 'Kick', use: 'boot' },
    { c: 'grenade', word: 'Grenade', use: 'grenade' },
    { c: 'pause', word: 'Pause', use: 'pause' },
  ],
  boat: [
    { c: 'steer', word: 'Steer', use: 'move' },
    { c: 'fire', word: 'Fire', use: 'fire', manual: true },
    { c: 'up', word: 'Aim up', use: 'up' },
    { c: 'ram', word: 'Ram', use: 'boot' },
    { c: 'jump', word: 'Get off', use: 'jump' },
    { c: 'pause', word: 'Pause', use: 'pause' },
  ],
  jeep: [
    { c: 'steer', word: 'Drive', use: 'move' },
    { c: 'jump', word: 'Hop', use: 'jump' },
    { c: 'boot', word: 'Nitro', use: 'boot' },
    { c: 'fire', word: 'Fire', use: 'fire', manual: true },
    { c: 'up', word: 'Aim up', use: 'up' },
    { c: 'pause', word: 'Pause', use: 'pause' },
  ],
  plane: [
    { c: 'steer', word: 'Fly', use: 'move' },
    { c: 'up', word: 'Climb', use: 'up' },
    { c: 'down', word: 'Dive', use: 'crouch' },
    { c: 'jump', word: 'Roll', use: 'jump' },
    { c: 'fire', word: 'Fire', use: 'fire', manual: true },
    { c: 'boot', word: 'Bomb', use: 'boot' },
    { c: 'grenade', word: 'Three bombs', use: 'grenade' },
    { c: 'pause', word: 'Pause', use: 'pause' },
  ],
};

export class Legend {
  readonly root: HTMLElement;
  private key = '';
  private mode: RideMode = 'foot';
  private items: Item[] = [];
  private readonly used = new Set<string>();
  private wakeT = 0;
  private quiet = false;
  private x = 0;
  private y = 0;
  private maxW = 0;
  private placed = false;

  constructor(parent: HTMLElement, cls: string) {
    this.root = el('div', 'legend ' + cls, parent);
    this.root.setAttribute('role', 'list');
    this.root.setAttribute('aria-label', 'Controls');
  }

  set(device: Device, auto: boolean, mode: RideMode): void {
    const key = `${device}|${keyFamily()}|${auto}|${mode}`;
    if (key === this.key) return;
    const was = this.mode;
    this.key = key;
    this.mode = mode;
    if (mode !== was) this.wakeT = Math.max(this.wakeT, 3);
    this.items = SETS[mode].filter((i) => !(i.manual && auto));
    this.root.textContent = '';
    for (const i of this.items) {
      const it = el('span', 'it', this.root);
      it.setAttribute('role', 'listitem');
      glyph(i.c, { device, riding: mode !== 'foot' }, it);
      el('span', 'w', it).textContent = i.word;
      el('span', 'sr', it).textContent = `: ${spoken(i.c, device)}`;
    }
    this.apply();
  }

  use(u: LegendUse): void {
    this.used.add(`${this.mode}:${u}`);
  }

  wake(t: number): void {
    this.wakeT = Math.max(this.wakeT, t);
  }

  update(dt: number): void {
    this.wakeT = Math.max(0, this.wakeT - dt);
    const all = this.items.length > 0 && this.items.every((i) => i.use === 'pause' || this.used.has(`${this.mode}:${i.use}`));
    const q = all && this.wakeT <= 0;
    if (q !== this.quiet) {
      this.quiet = q;
      this.root.classList.toggle('quiet', q);
    }
  }

  show(on: boolean): void {
    this.root.classList.toggle('on', on);
  }

  place(x: number, y: number, maxW: number): void {
    this.x = x;
    this.y = y;
    this.maxW = maxW;
    this.placed = true;
    this.apply();
  }

  box(): { x0: number; y0: number; x1: number; y1: number } | null {
    if (!this.root.classList.contains('on')) return null;
    const r = this.root.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return null;
    return { x0: r.left, y0: r.top, x1: r.right, y1: r.bottom };
  }

  private apply(): void {
    if (!this.placed) return;
    const s = this.root.style;
    s.left = `${this.x}px`;
    s.top = `${this.y}px`;
    s.transform = 'translate(-50%, -50%)';
    const w = this.root.offsetWidth;
    const k = w > this.maxW && w > 0 ? this.maxW / w : 1;
    if (k < 1) s.transform = `translate(-50%, -50%) scale(${k.toFixed(3)})`;
  }
}
