import { ImageSource, Rectangle, Texture } from 'pixi.js';
import { loadImage, resolveAsset } from './assets';

type Pt = [number, number];

interface AnimDef {
  sheet: string;
  ppm: number;
  dur: number;
  loop?: boolean;
  fire?: number;
  muzzle?: Pt | Pt[];
  hip?: Pt[];
  shoulder?: Pt;
  hand?: Pt;
  angle?: number;
  origin?: string;
  slice?: Pt;
  top?: number;
  frames: number[][];
  [k: string]: unknown;
}

export interface AtlasFile {
  sheets?: Record<string, { w: number; h: number }>;
  anims?: Record<string, AnimDef>;
}

export interface Anim {
  key: string;
  sheet: string;
  frames: Texture[];
  ax: Float32Array;
  ay: Float32Array;
  scale: number;
  ppm: number;
  dur: number;
  loop: boolean;
  fire: number;
  n: number;
  height: number;
  maxW: number;
  maxH: number;
  below: number;
  above: number;
  right: number;
  left: number;
  muzzle: Pt | null;
  muzzles: Float32Array | null;
  hip: Float32Array | null;
  shoulder: Pt | null;
  hand: Pt | null;
  angle: number;
  origin: string;
  slice: Pt | null;
  top: number;
  muzzleF: Float32Array | null;
  loopFrom: number;
  headTop: Float32Array | null;
  rects: number[][];
  meta: Record<string, unknown>;
}

const FILES = import.meta.glob('../data/atlas/*.json', { eager: true, import: 'default' }) as Record<string, AtlasFile>;

function plausible(img: HTMLImageElement | null, meta: { w: number; h: number }): img is HTMLImageElement {
  if (!img || !(img.naturalWidth > 0) || !(img.naturalHeight > 0)) return false;
  const r = img.naturalWidth / Math.max(1, meta.w);
  return r > 0.2 && r < 2.5;
}

async function loadSheet(name: string, meta: { w: number; h: number }, half: boolean): Promise<HTMLImageElement | null> {
  const tries: string[] = [];
  for (const ext of ['webp', 'png']) {
    const a = resolveAsset(`atlas/${name}.${ext}`, half);
    const b = resolveAsset(`atlas/${name}.${ext}`, !half);
    if (a) tries.push(a.url);
    if (b && (!a || b.url !== a.url)) tries.push(b.url);
    if (a || b) break;
  }
  if (!tries.length) return null;
  let img = await loadImage(tries[0]);
  if (plausible(img, meta)) return img;
  await new Promise((r) => setTimeout(r, 600));
  img = await loadImage(tries[0] + (tries[0].includes('?') ? '&' : '?') + 'retry=' + Date.now());
  if (plausible(img, meta)) return img;
  for (const url of tries.slice(1)) {
    img = await loadImage(url);
    if (plausible(img, meta)) return img;
  }
  return null;
}

function perFrameOpt(v: unknown, n: number): Float32Array | null {
  if (!Array.isArray(v) || !v.length) return null;
  const out = new Float32Array(n * 2).fill(NaN);
  for (let i = 0; i < n; i++) {
    const p = v[Math.min(i, v.length - 1)];
    if (isPt(p)) {
      out[i * 2] = p[0];
      out[i * 2 + 1] = p[1];
    }
  }
  return out;
}

function isPt(v: unknown): v is Pt {
  return Array.isArray(v) && v.length >= 2 && typeof v[0] === 'number' && typeof v[1] === 'number';
}

function perFrame(v: unknown, n: number): Float32Array | null {
  if (isPt(v)) {
    const out = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) {
      out[i * 2] = v[0];
      out[i * 2 + 1] = v[1];
    }
    return out;
  }
  if (Array.isArray(v) && v.length && isPt(v[0])) {
    const list = v as Pt[];
    const out = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) {
      const p = list[Math.min(i, list.length - 1)];
      out[i * 2] = isPt(p) ? p[0] : 0;
      out[i * 2 + 1] = isPt(p) ? p[1] : 0;
    }
    return out;
  }
  return null;
}

export class Atlas {
  readonly anims = new Map<string, Anim>();
  readonly known = new Set<string>();
  readonly fileOf = new Map<string, string>();
  readonly failed = new Set<string>();

  private levelKeys = new Set<string>();
  private levelSources: ImageSource[] = [];
  private shadowed = new Map<string, Anim>();
  level = 1;

  async load(half: boolean, onProgress: (f: number) => void): Promise<void> {
    await this.loadFiles(FILES, half, onProgress, null);
  }

  async loadLevel(level: number, files: Record<string, AtlasFile>, half: boolean, onProgress: (f: number) => void = () => {}): Promise<void> {
    this.unloadLevel();
    this.level = level;
    await this.loadFiles(files, half, onProgress, this.levelKeys);
  }

  unloadLevel(): void {
    for (const k of this.levelKeys) {
      this.anims.delete(k);
      if (this.shadowed.has(k)) continue;
      this.known.delete(k);
      this.fileOf.delete(k);
    }
    for (const [k, a] of this.shadowed) this.anims.set(k, a);
    this.shadowed.clear();
    this.levelKeys.clear();
    for (const src of this.levelSources) src.destroy();
    this.levelSources = [];
    this.level = 1;
  }

  private async loadFiles(files: Record<string, AtlasFile>, half: boolean, onProgress: (f: number) => void, own: Set<string> | null): Promise<void> {
    const sheets = new Map<string, { w: number; h: number }>();
    const defs: [string, AnimDef][] = [];
    for (const [path, f] of Object.entries(files)) {
      const file = path.slice(path.lastIndexOf('/', path.lastIndexOf('/') - 1) + 1).replace(/^atlas\//, '');
      for (const [k, v] of Object.entries(f.sheets ?? {})) sheets.set(k, v);
      for (const [k, a] of Object.entries(f.anims ?? {})) {
        defs.push([k, a]);
        if (own) {
          own.add(k);
          const old = this.anims.get(k);
          if (old && !this.shadowed.has(k)) this.shadowed.set(k, old);
        }
        this.known.add(k);
        this.fileOf.set(k, file);
      }
    }
    const names = [...sheets.keys()];
    let done = 0;
    const sources = new Map<string, ImageSource>();
    await Promise.all(
      names.map(async (name) => {
        const meta = sheets.get(name)!;
        const img = await loadSheet(name, meta, half);
        if (img) {
          const res = img.naturalWidth / meta.w;
          const src = new ImageSource({ resource: img, resolution: res > 0 ? res : 1, autoGenerateMipmaps: true, scaleMode: 'linear' });
          sources.set(name, src);
          if (own) this.levelSources.push(src);
        } else this.failed.add(name);
        done++;
        onProgress(done / Math.max(1, names.length));
      }),
    );
    if (!names.length) onProgress(1);
    for (const [key, a] of defs) {
      const src = sources.get(a.sheet);
      if (!src || !a.frames?.length || !(a.ppm > 0)) continue;
      const n = a.frames.length;
      const frames: Texture[] = [];
      const ax = new Float32Array(n);
      const ay = new Float32Array(n);
      const k = 1 / a.ppm;
      let maxW = 0;
      let maxH = 0;
      let below = 0;
      let above = 0;
      let right = 0;
      let left = 0;
      let bad = false;
      a.frames.forEach((fr, i) => {
        const [x, y, w, h, ox, oy] = fr;
        if (!(w > 0 && h > 0) || x + w > src.width + 1 || y + h > src.height + 1) {
          bad = true;
          frames.push(Texture.EMPTY);
          return;
        }
        frames.push(new Texture({ source: src, frame: new Rectangle(x, y, w, h) }));
        ax[i] = w > 0 ? ox / w : 0.5;
        ay[i] = h > 0 ? oy / h : 1;
        maxW = Math.max(maxW, w * k);
        maxH = Math.max(maxH, h * k);
        below = Math.max(below, (h - oy) * k);
        above = Math.max(above, oy * k);
        right = Math.max(right, (w - ox) * k);
        left = Math.max(left, ox * k);
      });
      if (bad) continue;
      const meta: Record<string, unknown> = {};
      for (const [mk, mv] of Object.entries(a)) if (mk !== 'frames') meta[mk] = mv;
      this.anims.set(key, {
        key,
        sheet: a.sheet,
        frames,
        ax,
        ay,
        scale: k,
        ppm: a.ppm,
        dur: a.dur > 0 ? a.dur : 0.1,
        loop: !!a.loop,
        fire: typeof a.fire === 'number' ? a.fire : -1,
        n,
        height: (a.frames[0][3] ?? 0) * k,
        maxW,
        maxH,
        below,
        above,
        right,
        left,
        muzzle: isPt(a.muzzle) ? [a.muzzle[0], a.muzzle[1]] : null,
        muzzles: perFrame(a.muzzle, n),
        hip: perFrame(a.hip, n),
        shoulder: isPt(a.shoulder) ? [a.shoulder[0], a.shoulder[1]] : null,
        hand: isPt(a.hand) ? [a.hand[0], a.hand[1]] : null,
        angle: typeof a.angle === 'number' ? a.angle : 0,
        origin: typeof a.origin === 'string' ? a.origin : '',
        slice: isPt(a.slice) ? [a.slice[0], a.slice[1]] : null,
        top: typeof a.top === 'number' ? a.top : -1,
        muzzleF: perFrameOpt(a.muzzleF, n),
        loopFrom: typeof a.loopFrom === 'number' && a.loopFrom >= 0 && a.loopFrom < n ? a.loopFrom : -1,
        headTop: perFrameOpt(a.headTop, n),
        rects: a.frames,
        meta,
      });
    }
  }

  get(key: string): Anim | undefined {
    return this.anims.get(key);
  }
}

export function frameIndex(a: Anim, t: number, windup: number): number {
  if (windup > 0 && a.fire > 0) {
    if (t < windup) return Math.min(a.fire - 1, Math.floor((t / windup) * a.fire));
    return Math.min(a.n - 1, a.fire + Math.floor((t - windup) / a.dur));
  }
  const f = Math.floor(t / a.dur);
  if (a.loop) return f % a.n;
  if (a.loopFrom >= 0 && f >= a.n) return a.loopFrom + ((f - a.n) % (a.n - a.loopFrom));
  return Math.min(f, a.n - 1);
}

export function muzzleAt(a: Anim, i: number): Pt | null {
  if (a.muzzleF) {
    const x = a.muzzleF[i * 2];
    if (!Number.isNaN(x)) return [x, a.muzzleF[i * 2 + 1]];
  }
  if (a.muzzles) return [a.muzzles[i * 2], a.muzzles[i * 2 + 1]];
  return a.muzzle;
}
