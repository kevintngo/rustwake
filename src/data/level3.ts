import type { GeoDef, LevelDef } from '../sim/types';
import type { L3Data, L3Dress, MatRun } from '../sim/l3/types';

const S = 'steel' as const;
const W = 'wood' as const;

const GROUND_RUNS: [number, number, 'steel' | 'wood'][] = [
  [0, 8, W],
  [8, 13.4, S],
  [13.4, 20, W],
  [20, 23.6, S],
  [23.6, 25.6, W],
  [25.6, 30, S],
  [30, 36.5, W],
  [36.5, 42.7, S],
  [45.3, 52, W],
  [52, 57.4, S],
  [57.4, 65.8, W],
  [65.8, 74.4, S],
  [77.6, 82, S],
  [82, 86, W],
  [86, 90.6, S],
  [90.6, 94, W],
  [94, 100, S],
  [100, 106, W],
  [396, 402.64, S],
  [402.64, 409, S],
  [409, 411, W],
  [411, 421, S],
  [421, 422.5, W],
  [422.5, 431, S],
  [431, 433, W],
  [433, 441, S],
  [441, 443, W],
  [443, 452, S],
  [452, 454, W],
  [454, 466, S],
  [466, 468, W],
  [468, 480, S],
  [480, 484, W],
  [484, 491, S],
  [491, 492.9, W],
  [492.9, 495, S],
  [495, 496.4, W],
  [496.4, 519.6, S],
];

const PIECES: { id: string; key: string; x: number; wd: number; top: number; h: number; mat: 'steel' | 'wood' }[] = [
  { id: 'a_locker', key: 'l3.locker', x: 61.5, wd: 0.92, top: 1.0, h: 1.0, mat: S },
  { id: 'a_cont_a', key: 'l3.container.a', x: 67.4, wd: 3.2, top: 1.6, h: 1.6, mat: S },
  { id: 'a_cont_b', key: 'l3.container.b', x: 70.6, wd: 3.2, top: 1.6, h: 1.6, mat: S },
  { id: 'a_cont_c', key: 'l3.container.c', x: 69.0, wd: 3.2, top: 3.2, h: 1.6, mat: S },
  { id: 'a_capstan', key: 'l3.capstan', x: 84.0, wd: 1.1, top: 1.0, h: 1.0, mat: S },
  { id: 'a_hatch', key: 'l3.hatch', x: 98.5, wd: 1.51, top: 0.38, h: 0.38, mat: W },
  { id: 'c_vent', key: 'l3.vent', x: 412, wd: 1.0, top: 1.6, h: 1.6, mat: S },
  { id: 'c_hatch1', key: 'l3.hatch', x: 418, wd: 1.51, top: 0.38, h: 0.38, mat: W },
  { id: 'c_capstan', key: 'l3.capstan', x: 424, wd: 1.1, top: 1.0, h: 1.0, mat: S },
  { id: 'c_locker1', key: 'l3.locker', x: 428.5, wd: 0.92, top: 1.0, h: 1.0, mat: S },
  { id: 'c_hatch2', key: 'l3.hatch', x: 434.5, wd: 1.51, top: 0.38, h: 0.38, mat: W },
  { id: 'c_locker2', key: 'l3.locker', x: 444, wd: 0.92, top: 1.0, h: 1.0, mat: S },
  { id: 'c_hatch3', key: 'l3.hatch', x: 450.5, wd: 1.51, top: 0.38, h: 0.38, mat: W },
  { id: 'c_locker3', key: 'l3.locker', x: 458, wd: 0.92, top: 1.0, h: 1.0, mat: S },
  { id: 'c_hatch4', key: 'l3.hatch', x: 463, wd: 1.51, top: 0.38, h: 0.38, mat: W },
  { id: 'c_hatch5', key: 'l3.hatch', x: 474, wd: 1.51, top: 0.38, h: 0.38, mat: W },
  { id: 'd_capstan', key: 'l3.capstan', x: 493.6, wd: 1.1, top: 1.0, h: 1.0, mat: S },
];

function pieceGeo(): GeoDef[] {
  const g: GeoDef[] = PIECES.map((p) => ({
    id: p.id,
    kind: 'solid',
    x0: +(p.x - p.wd / 2).toFixed(3),
    x1: +(p.x + p.wd / 2).toFixed(3),
    y: p.top,
    h: p.h,
    art: p.key,
  }));
  g.push({ id: 'b_after_deck', kind: 'solid', x0: 396.2, x1: 402.64, y: 1.0, h: 1.0, art: 'none' });
  return g;
}

function runs(): MatRun[] {
  const r: MatRun[] = GROUND_RUNS.map(([x0, x1, mat]) => ({ x0, x1, y: 0, mat }));
  r[r.findIndex((q) => q.x0 === 396)] = { x0: 396.2, x1: 402.64, y: 1.0, mat: S };
  for (const p of PIECES) r.push({ x0: +(p.x - p.wd / 2).toFixed(3), x1: +(p.x + p.wd / 2).toFixed(3), y: p.top, mat: p.mat });
  return r;
}

function dress(): L3Dress[] {
  const d: L3Dress[] = [];
  for (const [x0, x1, mat] of GROUND_RUNS) {
    if (x0 >= 396 && x1 <= 402.7) continue;
    d.push({ key: mat === S ? 'l3.plate' : 'l3.plank', x: x0, x1, y: 0 });
  }
  const puddles: [string, number][] = [
    ['l3.puddle', 10.2],
    ['l3.puddle.small', 28],
    ['l3.puddle', 39.5],
    ['l3.puddle.small', 54.6],
    ['l3.puddle', 88.6],
    ['l3.puddle', 426.5],
    ['l3.puddle.small', 471],
    ['l3.puddle', 487.5],
  ];
  for (const [key, x] of puddles) d.push({ key, x, y: 0 });
  d.push({ key: 'l3.lamp', x: 12.5 }, { key: 'l3.lamp', x: 39.6 }, { key: 'l3.lamp', x: 64.2, flip: true }, { key: 'l3.lamp', x: 437 }, { key: 'l3.lamp', x: 482, flip: true });
  d.push({ key: 'l3.bollard', x: 50.5 }, { key: 'l3.bollard', x: 79.6 }, { key: 'l3.bollard', x: 104.2 }, { key: 'l3.bollard', x: 486 });
  d.push({ key: 'l3.tyres', x: 33.6 }, { key: 'l3.tyres', x: 101.2 });
  d.push({ key: 'l3.rail', x: 427, x1: 449.2, y: 0 });
  for (const p of PIECES) d.push({ key: p.key, x: p.x, y: p.top - p.h });
  return d;
}

export const L3: L3Data = {
  runs: runs(),
  puddles: [
    { x: 10.2, y: 0, w: 1.8 },
    { x: 28, y: 0, w: 1.0 },
    { x: 39.5, y: 0, w: 1.8 },
    { x: 54.6, y: 0, w: 1.0 },
    { x: 88.6, y: 0, w: 1.8 },
    { x: 426.5, y: 0, w: 1.8 },
    { x: 471, y: 0, w: 1.0 },
    { x: 487.5, y: 0, w: 1.8 },
  ],
  masts: [
    { x: 12.68, y: 0, top: 3.6, kind: 'lamp', x0: 12.2, x1: 12.8 },
    { x: 39.78, y: 0, top: 3.6, kind: 'lamp', x0: 39.3, x1: 39.9 },
    { x: 64.02, y: 0, top: 3.6, kind: 'lamp', x0: 63.9, x1: 64.5 },
    { x: 35.0, y: 0, top: 5.5, kind: 'crane', x0: 31.2, x1: 33.1 },
    { x: 60.5, y: 0, top: 5.3, kind: 'crane', x0: 57.9, x1: 59.8 },
    { x: 89.5, y: 0, top: 5.5, kind: 'crane', x0: 90.9, x1: 92.8 },
    { x: 213.67, y: 0.4, top: 5.29, kind: 'crane', x0: 210.5, x1: 212.5 },
    { x: 227.67, y: 0.4, top: 5.29, kind: 'crane', x0: 224.5, x1: 226.5 },
    { x: 437.18, y: 0, top: 3.6, kind: 'lamp', x0: 436.7, x1: 437.3 },
    { x: 481.82, y: 0, top: 3.6, kind: 'lamp', x0: 481.7, x1: 482.3 },
  ],
  storms: [
    { x0: 6, x1: 42.7, every: 3.2, first: 0.5 },
    { x0: 82, x1: 100, every: 4.6, first: 1.5 },
    { x0: 214, x1: 300, every: 2.2, first: 0.4, col: true },
  ],
  loads: [
    { kind: 'swing', pivotX: 88.33, pivotY: 4.89, len: 2.4, amp: 0.35, period: 3.4, phase: 0 },
    { kind: 'swing', pivotX: 447, pivotY: 12, len: 9.5, amp: 0.2, period: 4.6, phase: 1.1 },
    { kind: 'hoist', pivotX: 179.67, pivotY: 5.29, len: 0, amp: 0, period: 4.4, phase: 1.0, lo: 1.0, hi: 3.1 },
    { kind: 'hoist', pivotX: 227.67, pivotY: 5.29, len: 0, amp: 0, period: 4.4, phase: 3.2, lo: 1.0, hi: 3.1 },
  ],
  rods: [
    { x: 24.6, y: 0, standing: true },
    { x: 495.7, y: 0, standing: false },
  ],
  cables: [
    { x0: 127.344, y0: 2.436, x1: 136.291, y1: 2.448, sag: 0.4 },
    { x0: 325.709, y0: 2.448, x1: 336.656, y1: 2.436, sag: 0.49 },
  ],
  flight: [
    { at: 172, kind: 'jet', y: 3.6, n: 2 },
    { at: 200, kind: 'jet', y: 2.4, n: 2 },
    { at: 248, kind: 'jet', y: 3.0, n: 2 },
    { at: 276, kind: 'jet', y: 2.2, n: 1 },
    { at: 362, kind: 'lane', n: 14 },
  ],
  barges: [
    { x: 204, kind: 'flak' },
    { x: 262, kind: 'flak' },
    { x: 316, kind: 'picket' },
    { x: 346, kind: 'picket' },
  ],
  moorX: 109.6,
  boardX: 105.3,
  quayEnd: 106,
  flightX0: 106,
  flightX1: 396,
  sternX: 396,
  afterDeck: { x0: 396.2, x1: 402.64, y: 1.0 },
  wreckX: 399.4,
  deckX0: 396,
  deckX1: 519.6,
  waveX0: 404,
  waveX1: 470,
  turretX: 503.24,
  bossX0: 491,
  bossX1: 508,
  rail: [{ x0: 427, x1: 449.2 }],
  seaY: [
    { x0: -10, x1: 110, y: -0.9 },
    { x0: 110, x1: 400, y: 0 },
    { x0: 400, x1: 600, y: -1.0 },
  ],
};

export const LEVEL3: LevelDef & { dress: L3Dress[] } = {
  id: 'l3',
  name: 'Storm Harbour',
  length: 520,
  start: 3,
  checkpoints: [45.6, 78.2, 101.5, 170, 230, 300, 360, 403.5, 478],
  ground: [
    { x0: 0, x1: 42.7, kind: 'flagstone' },
    { x0: 45.3, x1: 74.4, kind: 'flagstone' },
    { x0: 77.6, x1: 106, kind: 'flagstone' },
    { x0: 396, x1: 519.6, kind: 'bridge' },
  ],
  geo: pieceGeo(),
  water: [
    { x0: 42.7, x1: 45.3 },
    { x0: 74.4, x1: 77.6 },
    { x0: 106, x1: 396 },
  ],
  hints: [
    { x: 24.6, y: 3.1, icon: 'boot' },
    { x: 107.4, y: 2.6, icon: 'ride' },
  ],
  platforms: [],
  solids: [],
  props: [
    { k: 'crate', x: 47.4 },
    { k: 'drum', x: 459.2 },
    { k: 'crate', x: 469.4 },
    { k: 'crate', x: 480.6, drop: 'heart' },
  ],
  captives: [
    { x: 63.4, gives: ['mg'] },
    { x: 413.3, gives: ['grenades'] },
  ],
  triggers: [
    { at: 47.5, hero: true, spawns: [{ k: 'sapper', x: 60.6 }] },
    { at: 66.2, hero: true, spawns: [{ k: 'rifleman', x: 70.0, y: 3.2, hold: true }, { k: 'grenadier', x: 72.0, y: 1.6, hold: true }] },
    { at: 71.0, hero: true, spawns: [{ k: 'diver', x: 78.4, d: 0.6 }] },
    { at: 79.5, hero: true, spawns: [{ k: 'welder', x: 96.6 }] },
    { at: 99.6, hero: true, spawns: [{ k: 'rifleman', x: 105.0 }, { k: 'sapper', x: 104.0, d: 1.4 }] },
    { at: 405, hero: true, spawns: [{ k: 'rifleman', x: 416.5 }, { k: 'diver', x: 430.5, d: 1.0 }] },
    { at: 420, hero: true, spawns: [{ k: 'welder', x: 440.5 }, { k: 'grenadier', x: 444, y: 1.0, hold: true }] },
    { at: 436, hero: true, spawns: [{ k: 'diver', x: 446.5 }, { k: 'sapper', x: 449.5, d: 0.8 }] },
    { at: 467.5, hero: true, spawns: [{ k: 'rifleman', x: 477.5 }, { k: 'sapper', x: 483.5, d: 1.0 }] },
  ],
  arenas: [
    {
      x0: 448,
      x1: 466,
      enter: 451.5,
      waves: [[{ k: 'heavy', x: 461.0, hold: true }], [{ k: 'diver', x: 455.0 }, { k: 'welder', x: 465.0 }]],
    },
    { x0: 491, x1: 508, enter: 493, waves: [], boss: true },
  ],
  zones: [
    { id: '3A', x0: 0, x1: 110 },
    { id: '3B', x0: 110, x1: 400 },
    { id: '3C', x0: 400, x1: 470 },
    { id: '3D', x0: 470, x1: 520 },
  ],
  bg: [],
  wet: [],
  ambient: { welds: [], shafts: [] },
  medals: [
    [68.4, 3.45],
    [69.0, 3.45],
    [69.6, 3.45],
    [411.8, 1.85],
    [412.2, 1.85],
    [423.8, 1.25],
    [424.2, 1.25],
  ],
  hazards: [],
  rides: [{ kind: 'plane', x0: 106, x1: 396, v: 7.6 }],
  dress: dress(),
};
