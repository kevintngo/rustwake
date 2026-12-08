import { Container, Graphics, GraphicsContext, Matrix, Rectangle, Sprite, Texture, TilingSprite } from 'pixi.js';
import { ReflectFilter } from './filters';

const FOAM = 0xf6f0dc;
const FOAM_TH = 0.045;
const FOAM_STEP = 0.1;
const SQUASH = 0.6;
const FADE_U = 0.8;
const REFL_A = 0.3;
const MAX_COPIES = 180;
const SH_PPU = 160;
const SH_A = 0.1;
const SH_DRIFT = 0.12;

function canvasTex(w: number, h: number, draw: (g: CanvasRenderingContext2D) => void): Texture {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  draw(c.getContext('2d')!);
  return Texture.from(c);
}

function dashTexture(): Texture {
  return canvasTex(48, 12, (g) => {
    g.fillStyle = '#fff';
    g.beginPath();
    g.moveTo(6, 2);
    g.lineTo(42, 2);
    g.arc(42, 6, 4, -Math.PI / 2, Math.PI / 2);
    g.lineTo(6, 10);
    g.arc(6, 6, 4, Math.PI / 2, (3 * Math.PI) / 2);
    g.fill();
    g.globalCompositeOperation = 'destination-in';
    const h = g.createLinearGradient(0, 0, 48, 0);
    h.addColorStop(0, 'rgba(0,0,0,0)');
    h.addColorStop(0.25, 'rgba(0,0,0,1)');
    h.addColorStop(0.75, 'rgba(0,0,0,1)');
    h.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = h;
    g.fillRect(0, 0, 48, 12);
    const v = g.createLinearGradient(0, 0, 0, 12);
    v.addColorStop(0, 'rgba(0,0,0,0.2)');
    v.addColorStop(0.5, 'rgba(0,0,0,1)');
    v.addColorStop(1, 'rgba(0,0,0,0.2)');
    g.fillStyle = v;
    g.fillRect(0, 0, 48, 12);
  });
}

function rippleTexture(seed: number): Texture {
  const W = 256;
  const H = 128;
  let s = seed;
  const rnd = (): number => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
  return canvasTex(W, H, (g) => {
    for (let i = 0; i < 34; i++) {
      const x = rnd() * W;
      const y = rnd() * H;
      const w = 10 + rnd() * 34;
      const h = 3 + rnd() * 4;
      const a = 0.45 + rnd() * 0.55;
      for (const ox of [-W, 0, W]) {
        for (const oy of [-H, 0, H]) {
          const r = g.createRadialGradient(x + ox, y + oy, 0, x + ox, y + oy, w / 2);
          r.addColorStop(0, `rgba(255,255,255,${a})`);
          r.addColorStop(0.6, `rgba(255,255,255,${a * 0.45})`);
          r.addColorStop(1, 'rgba(255,255,255,0)');
          g.save();
          g.translate(x + ox, y + oy);
          g.scale(1, h / w);
          g.translate(-(x + ox), -(y + oy));
          g.fillStyle = r;
          g.beginPath();
          g.arc(x + ox, y + oy, w / 2, 0, Math.PI * 2);
          g.fill();
          g.restore();
        }
      }
    }
  });
}

interface Contact {
  x0: number;
  x1: number;
  vx: number;
  bow: number;
  wake: number;
  ph: number;
  heavy: number;
  str: number;
}

interface Ring {
  x0: number;
  x1: number;
  t: number;
}

const RING_LIFE = 1.1;
const UNDER = 0x1e2630;

export class WaterFx {
  readonly back = new Container();
  readonly front = new Container();
  private readonly refl = new Container();
  private readonly mirror = new Container();
  private readonly foam = new Container();
  private readonly filter = new ReflectFilter();
  private readonly copies: Sprite[] = [];
  private readonly shapes: Graphics[] = [];
  private nCopies = 0;
  private nShapes = 0;
  private readonly emptyCtx = new GraphicsContext();
  private readonly dashes: Sprite[] = [];
  private nDash = 0;
  private readonly dashTex: Texture;
  private readonly ripples: Texture[];
  private readonly under = new Container();
  private readonly darks: Sprite[] = [];
  private nDark = 0;
  private readonly rings: Ring[] = [];
  private copyTint = 0xffffff;
  private copyBoost = 1;
  private readonly contacts: Contact[] = [];
  private nContacts = 0;
  private readonly stack: Matrix[] = [];
  private readonly area = new Rectangle();
  private readonly shBack: TilingSprite[] = [];
  private readonly shFront: TilingSprite[] = [];
  private time = 0;
  private current = 0;
  private shA = 0;
  private shB = 0;
  readonly reflOn: boolean;

  constructor(
    private readonly spans: { x0: number; x1: number }[],
    private readonly waterY: number,
    private backH: number,
    private readonly frontH: number,
  ) {
    this.reflOn = typeof location === 'undefined' || new URLSearchParams(location.search).get('refl') !== '0';
    this.dashTex = dashTexture();
    this.mirror.scale.set(1, -SQUASH);
    this.refl.addChild(this.mirror);
    this.refl.filters = [this.filter];
    this.refl.filterArea = this.area;
    this.refl.visible = this.reflOn;
    const tA = rippleTexture(7);
    const tB = rippleTexture(4211);
    this.ripples = [tA, tB];
    for (const [list, parent] of [
      [this.shBack, this.back],
      [this.shFront, this.front],
    ] as [TilingSprite[], Container][]) {
      for (const t of [tA, tB]) {
        const s = new TilingSprite({ texture: t, width: 1, height: 1 });
        s.tileScale.set(1 / SH_PPU);
        s.blendMode = 'add';
        s.alpha = SH_A;
        s.visible = false;
        parent.addChild(s);
        list.push(s);
      }
    }
    this.front.addChild(this.refl, this.under, this.foam);
  }

  setBackHeight(h: number): void {
    this.backH = h;
  }

  over(x: number, pad = 0): boolean {
    for (const s of this.spans) if (x >= s.x0 - pad && x <= s.x1 + pad) return true;
    return false;
  }

  begin(): void {
    this.nCopies = 0;
    this.nShapes = 0;
    this.nContacts = 0;
  }

  contact(x0: number, x1: number, vx = 0, bow = NaN, wake = NaN, heavy = 0, str = 1): void {
    if (x1 <= x0 || str <= 0.01) return;
    let c = this.contacts[this.nContacts];
    if (!c) {
      c = { x0: 0, x1: 0, vx: 0, bow: NaN, wake: NaN, ph: 0, heavy: 0, str: 1 };
      this.contacts.push(c);
    }
    c.x0 = x0;
    c.x1 = x1;
    c.vx = vx;
    c.bow = bow;
    c.wake = wake;
    c.ph = this.nContacts * 1.37;
    c.heavy = Math.max(0, Math.min(1, heavy));
    c.str = Math.min(1, str);
    this.nContacts++;
  }

  ring(x0: number, x1: number): void {
    if (this.rings.length < 12) this.rings.push({ x0, x1, t: 0 });
  }

  reflect(src: Container, lane: Container, shade = 1): void {
    if (!this.reflOn || !src.visible || this.nCopies >= MAX_COPIES) return;
    if (shade < 1) {
      const v = Math.round(255 * Math.max(0, shade));
      this.copyTint = (Math.round(v * 0.82) << 16) | (Math.round(v * 0.9) << 8) | v;
      this.copyBoost = 1.35;
    } else {
      this.copyTint = 0xffffff;
      this.copyBoost = 1;
    }
    const m = this.mat(0);
    src.updateLocalTransform();
    m.copyFrom(src.localTransform);
    let alpha = src.alpha;
    for (let p = src.parent; p && p !== lane; p = p.parent) {
      if (!p.visible) return;
      p.updateLocalTransform();
      m.prepend(p.localTransform);
      alpha *= p.alpha;
    }
    if (alpha < 0.02) return;
    this.take(src, m, alpha);
    this.walk(src, 1, alpha);
  }

  private mat(i: number): Matrix {
    while (this.stack.length <= i) this.stack.push(new Matrix());
    return this.stack[i];
  }

  private walk(c: Container, depth: number, alpha: number): void {
    const parentM = this.mat(depth - 1);
    for (const ch of c.children) {
      if (this.nCopies >= MAX_COPIES) return;
      if (!ch.visible || !ch.renderable || ch.alpha < 0.02) continue;
      ch.updateLocalTransform();
      const m = this.mat(depth);
      m.copyFrom(parentM).append(ch.localTransform);
      const a = alpha * ch.alpha;
      this.take(ch, m, a);
      if (ch.children.length) this.walk(ch, depth + 1, a);
    }
  }

  private take(o: Container, m: Matrix, a: number): void {
    if (o instanceof Sprite) {
      if (o.texture === Texture.EMPTY || o.blendMode === 'add') return;
      let s = this.copies[this.nCopies];
      if (!s) {
        s = new Sprite();
        this.mirror.addChild(s);
        this.copies.push(s);
      }
      this.nCopies++;
      s.texture = o.texture;
      s.anchor.copyFrom(o.anchor);
      s.setFromMatrix(m);
      s.alpha = Math.min(1, a * this.copyBoost);
      s.tint = this.copyTint;
      s.visible = true;
    } else if (o instanceof Graphics) {
      let g = this.shapes[this.nShapes];
      if (!g) {
        g = new Graphics();
        this.mirror.addChild(g);
        this.shapes.push(g);
      }
      this.nShapes++;
      if (g.context !== o.context) g.context = o.context;
      g.setFromMatrix(m);
      g.alpha = Math.min(1, a * this.copyBoost);
      g.tint = this.copyTint;
      g.visible = true;
    }
  }

  release(): void {
    for (const s of this.copies) s.texture = Texture.EMPTY;
    for (const g of this.shapes) g.context = this.emptyCtx;
  }

  destroy(): void {
    this.dashTex.destroy(true);
    for (const t of this.ripples) t.destroy(true);
    this.emptyCtx.destroy();
    this.filter.destroy();
  }

  end(dt: number, camL: number, camR: number, ride: number): void {
    this.time += dt;
    const t = this.time;
    const yl = -this.waterY;
    for (let i = this.nCopies; i < this.copies.length; i++) {
      const s = this.copies[i];
      if (!s.visible) continue;
      s.visible = false;
      s.texture = Texture.EMPTY;
    }
    for (let i = this.nShapes; i < this.shapes.length; i++) {
      const g = this.shapes[i];
      if (!g.visible) continue;
      g.visible = false;
      g.context = this.emptyCtx;
    }
    this.mirror.y = yl * (1 + SQUASH);
    let ax0 = Infinity;
    let ax1 = -Infinity;
    for (const s of this.spans) {
      if (s.x1 < camL - 1 || s.x0 > camR + 1) continue;
      ax0 = Math.min(ax0, Math.max(s.x0, camL - 1));
      ax1 = Math.max(ax1, Math.min(s.x1, camR + 1));
    }
    const anyWater = ax1 > ax0;
    this.refl.visible = this.reflOn && anyWater && this.nCopies + this.nShapes > 0;
    if (this.refl.visible) {
      this.area.x = ax0;
      this.area.y = yl;
      this.area.width = ax1 - ax0;
      this.area.height = FADE_U;
      this.filter.set(t, 0.035 / Math.max(1, this.area.width), 2 * Math.PI * 6.5, REFL_A);
    }

    this.nDash = 0;
    this.nDark = 0;
    for (let i = 0; i < this.nContacts; i++) {
      const c = this.contacts[i];
      if (c.x1 < camL - 3 || c.x0 > camR + 3) continue;
      this.foamLine(c, yl, t);
      if (Number.isFinite(c.wake) && Math.abs(c.vx) > 0.3) this.wakeV(c, yl, t);
    }
    for (let i = this.rings.length - 1; i >= 0; i--) {
      const r = this.rings[i];
      r.t += dt;
      if (r.t > RING_LIFE + 0.25) this.rings.splice(i, 1);
      else if (r.x1 > camL - 3 && r.x0 < camR + 3) this.ringLine(r, yl);
    }
    for (let i = this.nDash; i < this.dashes.length; i++) this.dashes[i].visible = false;
    for (let i = this.nDark; i < this.darks.length; i++) this.darks[i].visible = false;

    this.current += (-ride * 0.5 - this.current) * Math.min(1, dt * 2);
    this.shA += (SH_DRIFT + this.current) * dt;
    this.shB += (-SH_DRIFT * 0.7 + this.current) * dt;
    this.layShimmer(this.shFront, anyWater, ax0, ax1, yl, this.frontH);
    this.layShimmer(this.shBack, anyWater && this.backH > 0.05, ax0, ax1, yl - this.backH, this.backH);
  }

  private layShimmer(list: TilingSprite[], on: boolean, x0: number, x1: number, y: number, h: number): void {
    for (let k = 0; k < list.length; k++) {
      const s = list[k];
      s.visible = on && h > 0.05;
      if (!s.visible) continue;
      s.x = x0;
      s.y = y;
      s.width = x1 - x0;
      s.height = h;
      const off = k === 0 ? this.shA : this.shB + 0.83;
      s.tilePosition.set(-x0 + off, k === 0 ? 0 : 0.26);
      if (k === 1) s.tileScale.set(1.35 / SH_PPU);
    }
  }

  private dash(x: number, y: number, len: number, th: number, a: number): void {
    if (a < 0.03) return;
    let s = this.dashes[this.nDash];
    if (!s) {
      if (this.dashes.length >= 600) return;
      s = new Sprite(this.dashTex);
      s.anchor.set(0.5);
      s.tint = FOAM;
      this.foam.addChild(s);
      this.dashes.push(s);
    }
    this.nDash++;
    s.visible = true;
    s.x = x;
    s.y = y;
    s.width = len;
    s.height = th * 1.5;
    s.alpha = Math.min(1, a);
  }

  private dark(x: number, y: number, len: number, th: number, a: number): void {
    if (a < 0.03) return;
    let s = this.darks[this.nDark];
    if (!s) {
      if (this.darks.length >= 400) return;
      s = new Sprite(this.dashTex);
      s.anchor.set(0.5);
      s.tint = UNDER;
      this.under.addChild(s);
      this.darks.push(s);
    }
    this.nDark++;
    s.visible = true;
    s.x = x;
    s.y = y;
    s.width = len;
    s.height = th * 1.5;
    s.alpha = Math.min(1, a);
  }

  private ringLine(r: Ring, yl: number): void {
    const cx = (r.x0 + r.x1) / 2;
    const hw = (r.x1 - r.x0) / 2;
    for (const [delay, amp] of [
      [0, 1],
      [0.24, 0.65],
    ] as [number, number][]) {
      const u = (r.t - delay) / RING_LIFE;
      if (u <= 0 || u >= 1) continue;
      const e = 1 - (1 - u) * (1 - u);
      const rx = hw + 0.12 + 1.15 * e;
      const ry = 0.05 + 0.15 * e;
      const a = amp * (1 - u) * 0.95;
      const n = Math.min(90, Math.ceil((rx * 2 * Math.PI) / 0.09));
      for (let i = 0; i < n; i++) {
        const th = (i / n) * Math.PI * 2;
        const x = cx + rx * Math.cos(th);
        const y = yl + ry * Math.sin(th);
        if (y < yl && x > r.x0 - 0.05 && x < r.x1 + 0.05) continue;
        const br = Math.sin(th * 9 + r.t * 3 + delay * 20) + 0.7 * Math.sin(th * 23 - r.t * 5 + delay * 13);
        const wob = 0.012 * Math.sin(th * 17 + r.t * 4);
        this.dash(x, y + wob, 0.13 + 0.05 * Math.sin(th * 5 + delay * 7), FOAM_TH * (1.15 - 0.5 * u), a * Math.max(0, Math.min(1, (br + 0.3) / 0.9)));
      }
    }
  }

  private foamLine(c: Contact, yl: number, t: number): void {
    const spd = Math.abs(c.vx);
    const dir = c.vx >= 0 ? 1 : -1;
    const hv = c.heavy;
    const a0 = c.x0 - 0.06 - hv * 0.06;
    const a1 = c.x1 + 0.06 + hv * 0.06;
    const n = Math.max(2, Math.ceil((a1 - a0) / FOAM_STEP));
    const step = (a1 - a0) / n;
    for (let i = 0; i <= n; i++) {
      const x = a0 + i * step;
      const s = Math.sin(x * 7.3 + t * 2.1 + c.ph) + 0.7 * Math.sin(x * 17.9 - t * 3.4 + c.ph * 1.7);
      let a = Math.max(0, Math.min(1, (s + 0.1) / 0.7));
      const sw = hv > 0 ? 0.5 + 0.25 * Math.sin(x * 3.3 - t * 1.4 + c.ph) + 0.25 * Math.sin(x * 8.7 + t * 2.2 + c.ph * 0.7) : 0;
      if (hv > 0) a = Math.max(a, hv * (0.5 + 0.45 * sw));
      const e = Math.min(x - a0, a1 - x);
      a *= Math.min(1, 0.35 + e / 0.25);
      let th = FOAM_TH * (0.75 + 0.45 * a) * (1 + hv * (0.2 + 0.6 * sw));
      if (hv > 0 && (i & 1) === 0) {
        const fe = Math.min(1, 0.2 + e / 0.35);
        this.dark(x, yl + 0.06, step * 3.2, 0.1, hv * 0.35 * fe * c.str);
      }
      if (Number.isFinite(c.bow) && spd > 0.3) {
        const d = Math.abs(x - c.bow);
        const k = Math.max(0, 1 - d / (0.6 + spd * 0.08));
        th *= 1 + k * 1.4;
        a = Math.min(1, a + k * 0.8);
      }
      const wob = 0.012 * Math.sin(x * 11.0 + t * 2.7 + c.ph) + 0.016 * hv * Math.sin(x * 5.2 + t * 1.9 + c.ph * 1.3);
      this.dash(x, yl + wob, step * 1.9, th, a * 0.95 * c.str);
    }
    if (hv > 0) this.lap(c, yl, t);
    if (Number.isFinite(c.bow) && spd > 0.3) {
      const k = Math.min(1, spd / 4);
      for (let j = 1; j <= 4; j++) {
        const x = c.bow + dir * j * 0.07 * (1 + k);
        const a = (1 - j / 5) * (0.5 + 0.5 * k) * (0.75 + 0.25 * Math.sin(t * 9 + j));
        this.dash(x, yl - 0.02 - j * 0.012 * k, 0.12, FOAM_TH * (1.6 - j * 0.2), a);
      }
    }
  }

  private lap(c: Contact, yl: number, t: number): void {
    const hv = c.heavy * c.str;
    const len = c.x1 - c.x0;
    const n = Math.max(1, Math.floor(len / 0.38));
    const sp = len / n;
    for (let k = 0; k < n; k++) {
      const x = c.x0 + (k + 0.5 + 0.22 * Math.sin(k * 1.7 + c.ph)) * sp;
      const up = Math.max(0, Math.sin(t * 3.9 + k * 2.1 + c.ph));
      this.dash(x, yl - 0.03 - 0.035 * up, 0.12 + 0.08 * up, FOAM_TH * (0.8 + 0.4 * up), 0.8 * up * hv);
    }
    for (const [end, dir] of [
      [c.x0, 1],
      [c.x1, -1],
    ] as [number, number][]) {
      for (let j = 0; j < 3; j++) {
        const a = hv * (0.85 - j * 0.24) * (0.75 + 0.25 * Math.sin(t * 4.3 + j + end));
        this.dash(end - dir * 0.03 + dir * j * 0.025, yl - 0.02 - j * 0.04, 0.1 - j * 0.018, FOAM_TH * (1.2 - j * 0.2), a);
      }
    }
  }

  private wakeV(c: Contact, yl: number, t: number): void {
    const spd = Math.abs(c.vx);
    const back = c.vx >= 0 ? -1 : 1;
    const len = Math.min(4.5, 1.2 + spd * 0.5);
    const n = Math.ceil(len / 0.13);
    for (const [slope, fade] of [
      [-0.06, 0.85],
      [0.16, 1],
    ] as [number, number][]) {
      for (let i = 1; i <= n; i++) {
        const d = (i / n) * len;
        const x = c.wake + back * d;
        const s = Math.sin(d * 6.1 - t * 4.2 + slope * 40) + 0.6 * Math.sin(d * 13.7 + t * 2.3);
        const a = Math.max(0, Math.min(1, (s + 0.6) / 1.2)) * (1 - d / len) * fade * Math.min(1, spd / 2);
        this.dash(x, yl + d * slope, 0.16 + d * 0.03, FOAM_TH * (1.2 - 0.5 * (d / len)), a);
      }
    }
  }
}
