import type { Device } from '../input/input';
import { resolveAsset } from '../view/assets';
import { el, iconButton, picture, uiUrl } from './dom';
import { glyph, keyFamily, onFamily } from './glyphs';
import { LEVEL_COUNT } from './progress';
import type { UILayout } from './ui';

interface CardState {
  open: boolean;
  medals: number;
}

const FRAME_IN = { x: 0.055, y: 0.085 };
const FRAME_IN_TALL = { x: 0.055, y: 0.047 };
const SLOT_GAP = 10;

type Mode = 'row' | 'scroll' | 'carousel';

interface Card {
  root: HTMLElement;
  face: HTMLElement;
  pic: HTMLImageElement;
  frame: HTMLImageElement | null;
  tier: string;
  medals: HTMLElement[];
  dot: HTMLElement;
}

function medalSize(cw: number, ui: number): number {
  return Math.max(22, Math.min(44 * ui, cw * 0.19));
}

function fitHeight(h: number, aspect: number, ui: number): number {
  const cap = 44 * ui;
  let cw = (h - SLOT_GAP - cap) / aspect;
  if (cw * 0.19 >= cap) return cw;
  cw = (h - SLOT_GAP) / (aspect + 0.19);
  if (cw * 0.19 >= 22) return cw;
  return (h - SLOT_GAP - 22) / aspect;
}

const clamp = (v: number, lo: number, hi: number): number => Math.max(lo, Math.min(hi, v));

export class LevelStrip {
  readonly root: HTMLElement;
  readonly backBtn: HTMLButtonElement;
  private readonly art: HTMLElement;
  private readonly track: HTMLElement;
  private readonly dotRow: HTMLElement;
  private readonly cards: Card[] = [];
  private states: CardState[] = [];
  private sel = 0;
  private L: UILayout | null = null;
  private mode: Mode = 'row';
  private tall = false;
  private step = 0;
  private cw = 0;
  private baseX = 0;
  private rowX = 0;
  private minX = 0;
  private maxX = 0;
  private edgeL = 0;
  private edgeR = 0;
  private shown = false;
  private drag: { id: number; x0: number; t0: number; lastX: number; lastT: number; v: number; moved: boolean; card: number } | null = null;
  private dragDx = 0;
  private readonly hint: HTMLElement;
  private device: Device = 'keyboard';
  private hintKey = '';

  onPick: (n: number) => void = () => undefined;
  onLocked: (n: number) => void = () => undefined;
  onBack: () => void = () => undefined;
  onMove: () => void = () => undefined;

  constructor(parent: HTMLElement) {
    this.root = el('div', 'screen', parent);
    this.root.id = 'levels';
    this.art = el('div', 'art', this.root);
    el('div', 'shade', this.root);
    this.track = el('div', 'track', this.root);
    const frame = uiUrl('card_frame');
    for (let i = 0; i < LEVEL_COUNT; i++) {
      const n = i + 1;
      const root = el('div', `card c${n}`, this.track);
      const face = el('div', 'face' + (frame ? '' : ' noframe'), root);
      const box = el('div', 'picbox', face);
      const pic = el('img', 'pic', box);
      pic.alt = '';
      pic.draggable = false;
      pic.style.visibility = 'hidden';
      pic.addEventListener('load', () => (pic.style.visibility = ''));
      pic.addEventListener('error', () => (pic.style.visibility = 'hidden'));
      const fr = frame ? (picture('card_frame', 'frame', face) as HTMLImageElement) : null;
      picture('padlock', 'lock', face, 'lock-fb');
      if (uiUrl(`num_${n}`)) picture(`num_${n}`, 'numeral', face);
      else el('span', 'numeral num stencil', face).textContent = String(n);
      const slots = el('div', 'slots', root);
      const medals: HTMLElement[] = [];
      for (let m = 0; m < 3; m++) medals.push(picture('medal', 'slot', slots, 'medal-fb'));
      this.cards.push({ root, face, pic, frame: fr, tier: '', medals, dot: el('i', '', undefined) });
    }
    this.dotRow = el('div', 'dots', this.root);
    for (const c of this.cards) this.dotRow.appendChild(c.dot);

    this.backBtn = iconButton('btn_play', 'small back', this.root, 'play');
    this.backBtn.setAttribute('aria-label', 'Back');
    this.backBtn.addEventListener('click', () => this.onBack());
    this.hint = el('div', 'legend hint', this.root);
    this.hint.setAttribute('aria-hidden', 'true');
    onFamily(() => this.fillHint());

    const t = this.track;
    t.addEventListener('pointerdown', (e) => this.down(e));
    t.addEventListener('pointermove', (e) => this.move(e));
    t.addEventListener('pointerup', (e) => this.up(e, false));
    t.addEventListener('pointercancel', (e) => this.up(e, true));
    t.addEventListener('pointerleave', (e) => {
      if (e.pointerType === 'mouse' && this.drag) this.up(e, true);
    });
  }

  set(states: CardState[], next: number, focus = next): void {
    this.states = states;
    this.cards.forEach((c, i) => {
      const s = states[i] ?? { open: false, medals: -1 };
      c.root.classList.toggle('locked', !s.open);
      c.root.classList.toggle('next', i + 1 === next);
      c.medals.forEach((m, k) => m.classList.toggle('won', k < s.medals));
    });
    this.select(Math.max(0, Math.min(LEVEL_COUNT - 1, focus - 1)), false);
  }

  show(): void {
    this.shown = true;
    if (this.L) this.layout(this.L);
    else this.loadPictures();
  }

  preload(): void {
    this.loadPictures();
  }

  private loadPictures(): void {
    const need = this.cw > 0 ? this.cw * (window.devicePixelRatio || 1) : 0;
    const shape = this.tall ? 'tall' : 'wide';
    const want: 'half' | 'full' = need > (this.tall ? 330 : 440) ? 'full' : 'half';
    this.cards.forEach((c, i) => {
      if (c.tier === `${shape}:${want}` || c.tier === `${shape}:full`) return;
      const r = (this.tall ? resolveAsset(`ui/card_${i + 1}_tall.webp`, want === 'half') : null) ?? resolveAsset(`ui/card_${i + 1}.webp`, want === 'half');
      if (!r) return;
      c.tier = `${shape}:${r.half ? 'half' : 'full'}`;
      if (c.pic.src !== new URL(r.url, location.href).href) c.pic.src = r.url;
    });
  }

  setDevice(d: Device): void {
    this.device = d;
    this.fillHint();
  }

  private fillHint(): void {
    const d = this.device;
    const key = `${d}|${keyFamily()}`;
    const h = this.hint;
    h.classList.toggle('on', d !== 'touch' && !this.L?.compact);
    if (key === this.hintKey) return;
    this.hintKey = key;
    h.textContent = '';
    if (d === 'touch') return;
    const item = (): HTMLElement => el('span', 'it', h);
    const a = item();
    glyph('steer', { device: d, riding: false }, a);
    el('span', 'w', a).textContent = 'Choose';
    const b = item();
    const gb = el('span', 'glyph', b);
    if (d === 'keyboard') el('span', 'kc wide', gb).textContent = 'Enter';
    else el('span', 'pb', gb).textContent = 'A';
    el('span', 'w', b).textContent = 'Play';
    const c = item();
    const gc = el('span', 'glyph', c);
    if (d === 'keyboard') el('span', 'kc', gc).textContent = 'Esc';
    else el('span', 'pb', gc).textContent = 'B';
    el('span', 'w', c).textContent = 'Back';
    if (this.L) this.placeHint(this.L);
  }

  private placeHint(L: UILayout): void {
    const h = this.hint;
    const hh = h.offsetHeight || 44;
    h.style.left = `${L.W / 2}px`;
    h.style.top = `${L.H - L.safe.b - 18 - hh / 2}px`;
    h.style.transform = 'translate(-50%, -50%)';
  }

  nav(dx: number): void {
    const i = Math.max(0, Math.min(LEVEL_COUNT - 1, this.sel + Math.sign(dx)));
    if (i !== this.sel) {
      this.select(i, true);
      this.onMove();
    }
  }

  confirm(): void {
    this.activate(this.sel);
  }

  shake(n: number): void {
    const c = this.cards[n - 1];
    if (!c) return;
    c.face.classList.remove('shake');
    void c.face.offsetWidth;
    c.face.classList.add('shake');
  }

  private activate(i: number): void {
    const s = this.states[i];
    if (s?.open) this.onPick(i + 1);
    else this.onLocked(i + 1);
  }

  private select(i: number, animate: boolean): void {
    this.sel = i;
    this.cards.forEach((c, k) => {
      c.root.classList.toggle('sel', k === i);
      c.dot.classList.toggle('on', k === i);
    });
    if (this.mode === 'scroll') this.reveal(i);
    this.place(animate);
  }

  private reveal(i: number): void {
    const l = this.rowX + i * this.step;
    const m = this.cw * 0.04;
    if (l - m < this.edgeL) this.rowX += this.edgeL - (l - m);
    else if (l + this.cw + m > this.edgeR) this.rowX -= l + this.cw + m - this.edgeR;
    this.rowX = clamp(this.rowX, this.minX, this.maxX);
  }

  private whole(i: number): boolean {
    if (this.mode !== 'scroll' || !this.L) return true;
    const l = this.rowX + i * this.step;
    return l >= this.L.safe.l - 1 && l + this.cw <= this.L.W - this.L.safe.r + 1;
  }

  private cardAt(e: PointerEvent): number {
    const c = (e.target as HTMLElement).closest?.('.card');
    return c ? this.cards.findIndex((k) => k.root === c) : -1;
  }

  private down(e: PointerEvent): void {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    if (this.drag) return;
    this.drag = { id: e.pointerId, x0: e.clientX, t0: performance.now(), lastX: e.clientX, lastT: performance.now(), v: 0, moved: false, card: this.cardAt(e) };
    try {
      this.track.setPointerCapture(e.pointerId);
    } catch {
    }
  }

  private move(e: PointerEvent): void {
    const d = this.drag;
    if (!d) {
      if (e.pointerType === 'mouse' && this.mode !== 'carousel') {
        const i = this.cardAt(e);
        if (i >= 0 && i !== this.sel && this.whole(i)) this.select(i, true);
      }
      return;
    }
    if (e.pointerId !== d.id) return;
    const now = performance.now();
    const dt = Math.max(1, now - d.lastT);
    d.v = d.v * 0.5 + ((e.clientX - d.lastX) / dt) * 0.5;
    d.lastX = e.clientX;
    d.lastT = now;
    const dx = e.clientX - d.x0;
    if (Math.abs(dx) > 8) d.moved = true;
    if (this.mode !== 'row' && d.moved) {
      let x = dx;
      const scroll = this.mode === 'scroll';
      const lo = scroll ? this.minX - this.rowX : -(LEVEL_COUNT - 1 - this.sel) * this.step;
      const hi = scroll ? this.maxX - this.rowX : this.sel * this.step;
      if (x > hi) x = hi + (x - hi) * 0.3;
      if (x < lo) x = lo + (x - lo) * 0.3;
      this.dragDx = x;
      this.place(false);
    }
  }

  private up(e: PointerEvent, cancel: boolean): void {
    const d = this.drag;
    if (!d || e.pointerId !== d.id) return;
    this.drag = null;
    const dx = this.dragDx;
    this.dragDx = 0;
    if (cancel) {
      this.place(true);
      return;
    }
    if (!d.moved) {
      const i = this.cardAt(e) >= 0 ? this.cardAt(e) : d.card;
      if (i < 0) return;
      if (i !== this.sel && (this.mode === 'carousel' || !this.whole(i))) {
        this.select(i, true);
        this.onMove();
      } else {
        if (i !== this.sel) this.select(i, false);
        this.activate(i);
      }
      return;
    }
    if (this.mode === 'row') return;
    if (this.mode === 'scroll') {
      this.rowX = clamp(this.rowX + dx + d.v * 160, this.minX, this.maxX);
      if (!this.whole(this.sel)) {
        let best = this.sel;
        for (let k = 0; k < LEVEL_COUNT; k++) if (this.whole(k) && (best === this.sel || Math.abs(k - this.sel) < Math.abs(best - this.sel))) best = k;
        if (best !== this.sel) {
          this.sel = best;
          this.cards.forEach((c, k) => {
            c.root.classList.toggle('sel', k === best);
            c.dot.classList.toggle('on', k === best);
          });
          this.onMove();
        }
      }
      this.place(true);
      return;
    }
    let i = Math.round(this.sel - dx / this.step);
    if (Math.abs(d.v) > 0.35 && i === this.sel) i -= Math.sign(d.v);
    i = Math.max(0, Math.min(LEVEL_COUNT - 1, i));
    const moved = i !== this.sel;
    this.select(i, true);
    if (moved) this.onMove();
  }

  layout(L: UILayout): void {
    this.L = L;
    const W = L.W;
    const H = L.H;
    const ui = L.ui;
    const sf = L.safe;
    const pad = 12 * Math.min(1.4, ui);
    const backS = 60 * ui;
    const b = this.backBtn;
    b.style.left = `${sf.l + pad + backS / 2}px`;
    b.style.top = `${sf.t + pad + backS / 2}px`;
    const art = uiUrl(L.portrait ? 'title_tall' : 'title_wide') ?? uiUrl('title_wide');
    this.art.style.backgroundImage = art && this.shown ? `url("${art}")` : '';

    const portrait = L.portrait;
    const frameUrl = uiUrl('card_frame');
    const tallFrame = uiUrl('card_frame_tall');
    this.tall = portrait && (!frameUrl || !!tallFrame);
    const aspect = this.tall ? 4 / 3 : 0.75;
    const was = this.mode;
    let cw: number;
    let gap: number;
    let y0: number;
    const dotsH = 32;
    if (!portrait) {
      gap = Math.max(10, 16 * ui);
      const side = Math.max(24, W * 0.04);
      const clear = Math.max(sf.t + pad + backS + 6, sf.b + 8);
      cw = Math.max(60, Math.min(fitHeight(H - 2 * clear, aspect * 1.13, ui), 400 * ui));
      const n = L.compact ? 4 : LEVEL_COUNT;
      if (!L.compact) {
        gap = Math.max(gap, 28 * Math.min(1.25, ui));
        cw = Math.max(60, Math.min(cw, (0.8 * (W - sf.l - sf.r - 2 * side) - (n - 1) * gap) / n, fitHeight(H - 2 * clear - 120, aspect * 1.13, ui)));
      }
      const rowW = n * cw + (n - 1) * gap;
      this.edgeL = sf.l + side;
      this.edgeR = W - sf.r - side;
      this.mode = rowW <= this.edgeR - this.edgeL ? 'row' : 'scroll';
      this.baseX = sf.l + (W - sf.l - sf.r - rowW) / 2;
      this.maxX = this.edgeL;
      this.minX = this.edgeR - rowW;
      y0 = (H - (cw * aspect + SLOT_GAP + medalSize(cw, ui))) / 2;
    } else {
      gap = Math.max(8, 10 * ui);
      const peek = Math.max(60, W * 0.165);
      const top = sf.t + pad + backS + 14;
      const bottom = H - sf.b - 12;
      cw = Math.max(60, Math.min((W / 2 - gap - peek) / 0.55, fitHeight(bottom - top - dotsH, aspect, ui), 420 * ui));
      this.mode = 'carousel';
      this.baseX = W / 2 - cw / 2;
      y0 = Math.max(top, (H - (cw * aspect + SLOT_GAP + medalSize(cw, ui) + dotsH)) / 2);
    }
    this.root.classList.toggle('carousel', this.mode === 'carousel');
    this.root.classList.toggle('desk', !L.compact);
    this.root.classList.toggle('tall', this.tall);
    this.root.classList.toggle('dotted', this.mode !== 'row');
    this.cw = cw;
    this.step = cw + gap;
    if (this.mode === 'scroll') {
      this.rowX = was === 'scroll' ? clamp(this.rowX, this.minX, this.maxX) : this.maxX;
      this.reveal(this.sel);
    }
    const ch = cw * aspect;
    const fin = this.tall && frameUrl ? FRAME_IN_TALL : FRAME_IN;
    const r = this.root.style;
    r.setProperty('--cw', `${cw}px`);
    r.setProperty('--ch', `${ch}px`);
    r.setProperty('--fx', `${fin.x * 100}%`);
    r.setProperty('--fy', `${fin.y * 100}%`);
    const medal = medalSize(cw, ui);
    r.setProperty('--medal', `${medal}px`);
    const fsrc = this.tall ? tallFrame : frameUrl;
    for (const c of this.cards) if (c.frame && fsrc && c.frame.getAttribute('src') !== fsrc) c.frame.src = fsrc;
    this.track.style.top = `${y0}px`;
    this.cards.forEach((c, i) => {
      c.root.style.left = `${i * this.step}px`;
    });
    this.dotRow.style.top = `${y0 + ch + SLOT_GAP + medal + 14}px`;
    this.fillHint();
    this.placeHint(L);
    this.place(false);
    if (this.shown) this.loadPictures();
  }

  private place(animate: boolean): void {
    const x =
      this.mode === 'carousel' ? this.baseX - this.sel * this.step + this.dragDx : this.mode === 'scroll' ? this.rowX + this.dragDx : this.baseX;
    this.track.classList.toggle('glide', animate);
    this.track.style.transform = `translateX(${x}px)`;
  }
}
