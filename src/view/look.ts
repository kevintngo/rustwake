const FILES = import.meta.glob('../data/look.json', { eager: true, import: 'default' }) as Record<string, unknown>;

type V3 = [number, number, number];

interface ZoneLook {
  ambient: V3;
  ambientK: number;
  rim: V3;
  rimA: number;
  fog: Record<string, [number, number, number, number]>;
  shadow: V3;
  shadowA: number;
  lift: V3;
  gamma: V3;
  gain: V3;
  sat: number;
  vignette: number;
  backdrop: V3 | null;
  rain: number;
}

const RAIN_DEFAULT: Record<string, number> = { '3A': 0.7, '3B': 1, '3C': 0.85, '3D': 1 };

const AMBIENT_MAX = 0.08;
const DEFAULT: ZoneLook = {
  ambient: [1, 1, 1],
  ambientK: 0,
  rim: [1, 0.945, 0.84],
  rimA: 0.35,
  fog: {},
  shadow: [0.1, 0.06, 0.16],
  shadowA: 0.5,
  lift: [0, 0, 0],
  gamma: [1, 1, 1],
  gain: [1, 1, 1],
  sat: 1,
  vignette: 0.26,
  backdrop: null,
  rain: NaN,
};

function num(v: unknown, d: number): number {
  return typeof v === 'number' && Number.isFinite(v) ? v : d;
}

function colour(v: unknown): V3 | null {
  if (typeof v === 'string' && /^#?[0-9a-f]{6}$/i.test(v)) {
    const n = parseInt(v.replace('#', ''), 16);
    return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
  }
  if (Array.isArray(v) && v.length >= 3 && v.slice(0, 3).every((c) => typeof c === 'number' && Number.isFinite(c))) {
    const big = v[0] > 1.5 || v[1] > 1.5 || v[2] > 1.5;
    const k = big ? 1 / 255 : 1;
    return [v[0] * k, v[1] * k, v[2] * k];
  }
  return null;
}

function fourth(v: unknown, d: number): number {
  if (Array.isArray(v) && v.length >= 4) return num(v[3], d);
  if (v && typeof v === 'object') {
    const o = v as Record<string, unknown>;
    return num(o.strength ?? o.alpha ?? o.a ?? o.k, d);
  }
  return d;
}

function colourOf(v: unknown): V3 | null {
  if (v && typeof v === 'object' && !Array.isArray(v)) {
    const o = v as Record<string, unknown>;
    return colour(o.color ?? o.colour ?? o.rgb);
  }
  return colour(v);
}

function triple(v: unknown, d: V3): V3 {
  if (typeof v === 'number' && Number.isFinite(v)) return [v, v, v];
  if (Array.isArray(v) && v.length >= 3 && v.slice(0, 3).every((c) => typeof c === 'number' && Number.isFinite(c))) return [v[0], v[1], v[2]];
  return d;
}

function parseZone(raw: unknown): ZoneLook {
  const z: ZoneLook = { ...DEFAULT, fog: {} };
  if (!raw || typeof raw !== 'object') return z;
  const o = raw as Record<string, unknown>;
  const amb = colourOf(o.ambient);
  if (amb) {
    z.ambient = amb;
    z.ambientK = Math.max(0, Math.min(AMBIENT_MAX, fourth(o.ambient, AMBIENT_MAX)));
  }
  z.rim = colourOf(o.rim) ?? z.rim;
  z.rimA = Math.max(0, Math.min(1, fourth(o.rim, DEFAULT.rimA)));
  if (o.fog && typeof o.fog === 'object' && !Array.isArray(o.fog)) {
    for (const [layer, v] of Object.entries(o.fog as Record<string, unknown>)) {
      const c = colourOf(v);
      if (c) z.fog[layer] = [c[0], c[1], c[2], Math.max(0, Math.min(1, fourth(v, 0)))];
    }
  }
  const sh = colourOf(o.shadow);
  if (sh) {
    z.shadow = sh;
    z.shadowA = Math.max(0, Math.min(1, fourth(o.shadow, DEFAULT.shadowA)));
  }
  const g = o.grade && typeof o.grade === 'object' ? (o.grade as Record<string, unknown>) : {};
  z.lift = triple(g.lift, z.lift);
  z.gamma = triple(g.gamma, z.gamma);
  z.gain = triple(g.gain, z.gain);
  z.sat = num(g.sat ?? g.saturation, z.sat);
  z.vignette = num(o.vignette ?? g.vignette, z.vignette);
  z.backdrop = colourOf(o.backdrop);
  const r = o.rain && typeof o.rain === 'object' ? (o.rain as Record<string, unknown>).density : o.rain;
  if (typeof r === 'number' && Number.isFinite(r)) z.rain = Math.max(0, Math.min(1, r));
  return z;
}

let lookLevel = 1;
let levelLook: unknown = null;

export function useLevelLook(level: number, raw: unknown = null): void {
  lookLevel = level > 1 ? level : 1;
  levelLook = level > 1 ? raw : null;
}

function loadFile(): Record<string, ZoneLook> {
  const raw = (lookLevel === 1 ? Object.values(FILES)[0] : levelLook) as Record<string, unknown> | undefined;
  const out: Record<string, ZoneLook> = {};
  if (!raw || typeof raw !== 'object') return out;
  const zones = (raw.zones && typeof raw.zones === 'object' ? raw.zones : raw) as Record<string, unknown>;
  for (const [id, v] of Object.entries(zones)) if (/^\d*[A-Z]$/.test(id)) out[id] = parseZone(v);
  return out;
}

const pack = (c: V3): number => (Math.round(Math.max(0, Math.min(1, c[0])) * 255) << 16) | (Math.round(Math.max(0, Math.min(1, c[1])) * 255) << 8) | Math.round(Math.max(0, Math.min(1, c[2])) * 255);

export function zoneBackdrops(zoneIds: string[]): (number | null)[] {
  const file = loadFile();
  return zoneIds.map((id) => {
    const b = file[id]?.backdrop;
    return b ? pack(b) : null;
  });
}

export class Look {
  private readonly zones: ZoneLook[];
  readonly fromFile: boolean;
  ambientTint = 0xffffff;
  readonly rim: V3 = [...DEFAULT.rim];
  rimA = DEFAULT.rimA;
  readonly fogTint = new Map<string, number>();
  shadowTint = pack(DEFAULT.shadow);
  shadowA = DEFAULT.shadowA;
  readonly lift: V3 = [0, 0, 0];
  readonly gamma: V3 = [1, 1, 1];
  readonly gain: V3 = [1, 1, 1];
  sat = 1;
  vignette = DEFAULT.vignette;
  rain = 0;
  private readonly rains: number[];
  private readonly layers: string[];

  constructor(zoneIds: string[]) {
    const file = loadFile();
    this.fromFile = Object.keys(file).length > 0;
    this.zones = zoneIds.map((id) => file[id] ?? { ...DEFAULT, fog: {} });
    this.rains = zoneIds.map((id, i) => (Number.isNaN(this.zones[i].rain) ? (RAIN_DEFAULT[id] ?? 0) : this.zones[i].rain));
    const names = new Set<string>(['far', 'mid']);
    for (const z of this.zones) for (const k of Object.keys(z.fog)) names.add(k);
    this.layers = [...names];
    for (const n of this.layers) this.fogTint.set(n, 0xffffff);
  }

  private readonly amb: V3 = [1, 1, 1];
  private readonly sh: V3 = [0, 0, 0];
  private readonly t3: V3 = [0, 0, 0];

  update(weights: ArrayLike<number>): void {
    let tw = 0;
    for (let i = 0; i < this.zones.length; i++) tw += weights[i] ?? 0;
    if (tw <= 0) return;
    const { amb, sh, rim, lift, gamma, gain } = this;
    for (let c = 0; c < 3; c++) amb[c] = sh[c] = rim[c] = lift[c] = gamma[c] = gain[c] = 0;
    let shA = 0;
    let rimA = 0;
    let sat = 0;
    let vig = 0;
    let rain = 0;
    for (let i = 0; i < this.zones.length; i++) {
      const w = (weights[i] ?? 0) / tw;
      if (w <= 0) continue;
      const z = this.zones[i];
      for (let c = 0; c < 3; c++) {
        amb[c] += (1 + (z.ambient[c] - 1) * z.ambientK) * w;
        rim[c] += z.rim[c] * w;
        sh[c] += z.shadow[c] * w;
        lift[c] += z.lift[c] * w;
        gamma[c] += z.gamma[c] * w;
        gain[c] += z.gain[c] * w;
      }
      shA += z.shadowA * w;
      rimA += z.rimA * w;
      sat += z.sat * w;
      vig += z.vignette * w;
      rain += this.rains[i] * w;
    }
    this.rain = rain;
    this.ambientTint = pack(amb);
    this.shadowTint = pack(sh);
    this.shadowA = shA;
    this.rimA = rimA;
    this.sat = sat;
    this.vignette = vig;
    const t = this.t3;
    for (const n of this.layers) {
      t[0] = t[1] = t[2] = 0;
      for (let i = 0; i < this.zones.length; i++) {
        const w = (weights[i] ?? 0) / tw;
        if (w <= 0) continue;
        const f = this.zones[i].fog[n];
        for (let c = 0; c < 3; c++) t[c] += (f ? 1 + (f[c] - 1) * f[3] : 1) * w;
      }
      this.fogTint.set(n, pack(t));
    }
  }
}
