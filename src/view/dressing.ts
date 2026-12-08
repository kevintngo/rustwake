import bgData from '../data/bg.json';
import type { BgPlace, LevelDef } from '../sim/types';

const LAYOUT_FILES = import.meta.glob('../data/bg_layout.json', { eager: true, import: 'default' }) as Record<string, unknown>;

type FileRow = Omit<BgPlace, 'zones'> & { zones?: string[] };

export type BgPlaceX = BgPlace & {
  stream?: boolean;
  every?: number;
  arrive?: { run: number; dx: number };
  hard?: boolean;
  ship?: boolean;
  waterline?: number;
};

let bgLevelNow = 1;
let levelLayout: Record<string, unknown> | null = null;
const LEVEL1_BG = bgData as unknown as Record<string, BgMeta>;

const ZONE_ID = /^\d*[A-Z]$/;

function fileLayout(): Record<string, FileRow[]> | null {
  const raw = bgLevelNow === 1 ? Object.values(LAYOUT_FILES)[0] : levelLayout;
  if (!raw || typeof raw !== 'object') return null;
  const o = raw as Record<string, unknown>;
  const src = (o.layout && typeof o.layout === 'object' ? o.layout : o) as Record<string, unknown>;
  const out: Record<string, FileRow[]> = {};
  for (const [id, v] of Object.entries(src)) {
    if (!ZONE_ID.test(id) || !Array.isArray(v)) continue;
    out[id] = v.filter((r): r is FileRow => !!r && typeof r === 'object' && typeof (r as FileRow).name === 'string' && Number.isFinite((r as FileRow).at));
  }
  return Object.keys(out).length ? out : null;
}

export interface BgMeta {
  file: string;
  w: number;
  h: number;
  layer: string;
  units: number;
  base: number;
  tile: string;
  parallax?: number;
  zones?: string[];
  anchor?: string;
  blend?: string;
  v2?: number;
  kind?: string;
  waterline?: number;
  back?: string;
  vrep?: number;
  sunx?: number;
  open?: string;
  anchor_line?: string;
  underside?: { y: number; x0?: number; x1?: number };
  deck?: number[][];
  lines?: Record<string, number>;
  back_lines?: Record<string, number>;
  ship?: boolean;
}

export const BG: Record<string, BgMeta> = { ...LEVEL1_BG };

export function useLevelBg(level: number, bg?: Record<string, BgMeta>, layout?: Record<string, unknown> | null): void {
  for (const k of Object.keys(BG)) delete BG[k];
  if (level > 1 && bg) {
    Object.assign(BG, bg);
    bgLevelNow = level;
    levelLayout = layout ?? null;
  } else {
    Object.assign(BG, LEVEL1_BG);
    bgLevelNow = 1;
    levelLayout = null;
  }
}

export function bgLevel(): number {
  return bgLevelNow;
}

export function layoutExtra(key: string): unknown {
  return bgLevelNow === 1 ? undefined : (levelLayout as Record<string, unknown> | null | undefined)?.[key];
}

export function layoutRows(name: string): BgPlaceX[] {
  const file = fileLayout();
  const out: BgPlaceX[] = [];
  if (file) for (const [id, rows] of Object.entries(file)) for (const r of rows) if (r.name === name) out.push({ ...r, zones: r.zones?.length ? r.zones : [id] } as BgPlaceX);
  return out;
}

type Row = Omit<BgPlace, 'zones'>;

const SKY: Record<string, string> = { A: 'sky_day', B: 'sky_day', C: 'sky_day', D: 'sky_gold', E: 'sky' };

const LAYOUT: Record<string, Row[]> = {
  A: [
    { name: 'clouds_day_a', at: 0 },
    { name: 'clouds_day_b', at: 0 },
    { name: 'far_hills_a', at: 0 },
    { name: 'far_falls', at: 40 },
    { name: 'mid_forest_deep', at: 0, x0: -30, x1: 10 },
    { name: 'mid_forest_grove', at: 13, flip: true },
    { name: 'mid_forest_grove', at: 60 },
    { name: 'mid_plane', at: 31 },
    { name: 'mid_trunk_a', at: 17 },
    { name: 'mid_trunk_b', at: 48, flip: true },
    { name: 'mid_canopy', at: 0 },
    { name: 'shafts', at: 10 },
    { name: 'shafts', at: 24 },
    { name: 'shafts', at: 50, flip: true },
    { name: 'near_trunk', at: 2 },
    { name: 'near_trunk', at: 58, flip: true },
    { name: 'near_roots', at: 0, x0: -14, x1: 62 },
    { name: 'fg_leaves_a', at: 6 },
    { name: 'fg_root', at: 14 },
    { name: 'fg_leaves_a', at: 26, flip: true },
    { name: 'fg_root', at: 40, flip: true },
    { name: 'fg_leaves_a', at: 54 },
  ],
  B: [
    { name: 'clouds_day_a', at: 0 },
    { name: 'clouds_day_b', at: 0 },
    { name: 'far_hills_a', at: 0 },
    { name: 'far_gorge', at: 0 },
    { name: 'far_fort', at: 118 },
    { name: 'mid_cliffs', at: 0 },
    { name: 'mid_waterfall', at: 92 },
    { name: 'mid_bridge', at: 74 },
    { name: 'mid_river', at: 0 },
    { name: 'shafts', at: 86 },
    { name: 'near_rocks', at: 68 },
    { name: 'near_rocks', at: 97, flip: true },
    { name: 'near_roots', at: 0, x0: 100, x1: 108 },
    { name: 'near_rocks', at: 110 },
    { name: 'fg_rocks', at: 64 },
    { name: 'fg_reeds', at: 71 },
    { name: 'fg_reeds', at: 93, flip: true },
    { name: 'fg_rocks', at: 101, flip: true },
  ],
  C: [
    { name: 'clouds_day_a', at: 0 },
    { name: 'clouds_day_b', at: 0 },
    { name: 'far_hills_a', at: 0 },
    { name: 'far_fort', at: 118 },
    { name: 'mid_ruin_wall', at: 0 },
    { name: 'mid_ruin_arch', at: 151 },
    { name: 'mid_ruin_arch', at: 168, flip: true },
    { name: 'mid_tower', at: 127 },
    { name: 'shafts', at: 125 },
    { name: 'shafts', at: 152, flip: true },
    { name: 'near_rubble', at: 0, x0: 104, x1: 121 },
    { name: 'near_columns', at: 117 },
    { name: 'near_rubble', at: 0, x0: 136, x1: 176 },
    { name: 'near_columns', at: 147, flip: true },
    { name: 'near_columns', at: 163 },
    { name: 'fg_rubble', at: 119 },
    { name: 'fg_rubble', at: 156, flip: true },
  ],
  D: [
    { name: 'clouds_gold', at: 0 },
    { name: 'far_mountains', at: 0 },
    { name: 'far_camp_hills', at: 0 },
    { name: 'mid_terraces', at: 0 },
    { name: 'mid_watchtower', at: 178 },
    { name: 'mid_depot', at: 191 },
    { name: 'mid_watchtower', at: 207, flip: true },
    { name: 'near_posts', at: 0, x0: 160, x1: 196 },
    { name: 'near_camp', at: 181 },
    { name: 'near_camp', at: 199, flip: true },
    { name: 'near_posts', at: 0, x0: 202, x1: 224 },
    { name: 'fg_grass', at: 176 },
    { name: 'fg_grass', at: 197, flip: true },
  ],
  E: [
    { name: 'clouds_a', at: 0, x0: 200, x1: 256 },
    { name: 'clouds_b', at: 0, x0: 200, x1: 256 },
    { name: 'sea', at: 0, x0: 200, x1: 256 },
    { name: 'sun', at: 595, p: 0.008 },
    { name: 'far_wrecks_a', at: 214, p: 0.14 },
    { name: 'far_cranes', at: 236, p: 0.18 },
    { name: 'mid_hull_ribs', at: 226, p: 0.45 },
    { name: 'near_fence', at: 0, x0: 205, x1: 222 },
    { name: 'near_scrap', at: 232 },
    { name: 'fg_chain', at: 225 },
    { name: 'fg_bollard', at: 236 },
  ],
};

const WELDS: [string, number, number][] = [
  ['mid_ribcage', -2.0, 4.9],
  ['mid_hullwall', 2.4, 4.3],
];

interface Dressing {
  places: BgPlace[];
  welds: [number, number, number, number][];
}

export function riverName(): string | null {
  let any: string | null = null;
  for (const [name, d] of Object.entries(BG)) {
    if (d.kind !== 'water') continue;
    if (d.back || name === 'river_front') return name;
    any ??= name;
  }
  return any ?? (BG.near_river ? 'near_river' : null);
}

export function riverBackName(): string | null {
  const front = riverName();
  const named = front ? BG[front]?.back : undefined;
  if (named && BG[named]) return named;
  for (const [name, d] of Object.entries(BG)) if (d.kind === 'water_back') return name;
  return BG.river_back ? 'river_back' : null;
}

export function riverStrips(): Set<string> {
  const out = new Set<string>();
  const back = riverBackName();
  const bd = back ? BG[back] : undefined;
  if (!bd) return out;
  for (const [name, d] of Object.entries(BG)) {
    if (name === back || d.kind || d.layer === 'play' || d.layer === 'ground' || d.parallax !== 1) continue;
    if (!/river/.test(name) || !Number.isFinite(d.base) || Math.abs(d.base - bd.base) > 0.02) continue;
    out.add(name);
  }
  return out;
}

export function riverBankName(): string | null {
  if (BG.mid_river && BG.mid_river.parallax !== 1) return 'mid_river';
  for (const [name, d] of Object.entries(BG)) if (!d.kind && /river/.test(name) && d.layer === 'mid' && (d.parallax ?? 0.5) < 1) return name;
  return null;
}

const isWater = (d: BgMeta): boolean => d.kind === 'water' || d.kind === 'water_back';

export function dressing(level: LevelDef): Dressing {
  const zones = level.zones;
  const file = fileLayout();
  const table: Record<string, FileRow[]> = bgLevelNow === 1 ? { ...LAYOUT } : {};
  if (file) for (const [id, rows] of Object.entries(file)) table[id] = rows;
  const isSky = (name: string): boolean => (BG[name]?.layer ?? (name.startsWith('sky') ? 'sky' : '')) === 'sky';
  const fileSky = new Map<string, string>();
  const overSky = (r: FileRow): boolean => !!(r as { cross?: unknown }).cross || !!(r as { state?: unknown }).state;
  if (file) for (const [id, rows] of Object.entries(file)) for (const r of rows) if (isSky(r.name) && !overSky(r)) fileSky.set(id, r.name);
  const out: BgPlace[] = [];
  const welds: [number, number, number, number][] = [];
  const zoneAt = (i: number, f: number): number => zones[i].x0 + (zones[i].x1 - zones[i].x0) * f;
  const fades = (d: BgMeta): boolean => d.layer !== 'near' && d.layer !== 'fg' && d.layer !== 'ground';
  const water = (level as { water?: { x0: number; x1: number }[] }).water ?? [];
  const dry = (x: number, d: BgMeta): number => {
    if (d.layer !== 'fg') return x;
    const half = ((d.units * d.w) / d.h) * 0.4 + 0.5;
    for (const w of water) if (x + half > w.x0 && x - half < w.x1) return x - w.x0 < w.x1 - x ? w.x0 - half : w.x1 + half;
    return x;
  };

  const skyZones = new Map<string, string[]>();
  for (let i = 0; i < zones.length; i++) {
    let name = fileSky.get(zones[i].id) ?? SKY[zones[i].id] ?? (bgLevelNow === 1 ? 'sky_day' : `l${bgLevelNow}_sky`);
    if (!BG[name]) {
      let best = '';
      for (let d = 1; d < zones.length && !best; d++) {
        for (const j of [i - d, i + d]) {
          if (j < 0 || j >= zones.length) continue;
          const n = SKY[zones[j].id];
          if (n && BG[n]) {
            best = n;
            break;
          }
        }
      }
      if (best) name = best;
    }
    if (!skyZones.has(name)) skyZones.set(name, []);
    skyZones.get(name)!.push(zones[i].id);
  }
  for (const [name, zs] of skyZones) out.push({ name, at: 0, zones: zs });

  const used = new Set<string>();
  for (const z of zones) {
    for (const row of table[z.id] ?? []) {
      const d = BG[row.name];
      used.add(row.name);
      if (!d || isWater(d) || isSky(row.name)) continue;
      const r: BgPlace = { ...row, zones: row.zones?.length ? row.zones : [z.id] };
      if (d.tile === 'mirror' && fades(d) && r.x0 !== undefined && r.x1 !== undefined && r.x0 <= z.x0 && r.x1 >= z.x1) {
        delete r.x0;
        delete r.x1;
      }
      if (r.x0 === undefined && r.x1 === undefined) r.at = dry(r.at, d);
      out.push(r);
      const p = r.p ?? d.parallax;
      for (const [wn, dxu, y] of WELDS) if (wn === row.name && p) welds.push([r.at + ((r.flip ? -1 : 1) * dxu) / p, y, p, BG[wn]?.base ?? 0]);
    }
  }

  const extra = new Map<string, string[]>();
  for (const [name, d] of Object.entries(BG)) {
    if (used.has(name) || !d.v2 || isWater(d) || d.layer === 'ground' || d.layer === 'sky') continue;
    for (const id of d.zones ?? []) {
      if (!zones.some((z) => z.id === id) || file?.[id]) continue;
      if (!extra.has(id)) extra.set(id, []);
      extra.get(id)!.push(name);
    }
  }
  for (const [id, names] of extra) {
    const i = zones.findIndex((z) => z.id === id);
    names.forEach((name, k) => {
      const d = BG[name];
      if (d.tile === 'mirror' && fades(d)) {
        out.push({ name, at: 0, zones: [id] });
        return;
      }
      const at = dry(zoneAt(i, (k + 0.5) / names.length), d);
      if (d.tile === 'mirror') out.push({ name, at, x0: at - 6, x1: at + 6, zones: [id] });
      else out.push({ name, at, zones: [id] });
    });
  }
  return { places: out, welds };
}
