import type { LevelDef, GeoDef } from '../sim/types';
import type { RoadKind } from '../sim/l2/types';

interface L2RoadDef {
  kind: RoadKind;
  x: number;
  key?: string;
}

interface L2BikerDef {
  at: number;
  from: 'L' | 'R';
}

const deck = (id: string, kind: GeoDef['kind'], x: number, d: [number, number, number], h?: number): GeoDef =>
  h === undefined
    ? { id, kind, x0: Math.round((x + d[0]) * 1000) / 1000, x1: Math.round((x + d[1]) * 1000) / 1000, y: d[2], art: 'none', support: 'self' }
    : { id, kind, x0: Math.round((x + d[0]) * 1000) / 1000, x1: Math.round((x + d[1]) * 1000) / 1000, y: d[2], h, art: 'none' };

export const L2_ROAD: L2RoadDef[] = [
  { kind: 'rock', x: 86, key: 'l2.rock.a' },
  { kind: 'rock', x: 98, key: 'l2.rock.b' },
  { kind: 'rock', x: 109.5, key: 'l2.rock.a' },
  { kind: 'ramp', x: 123 },
  { kind: 'rockfall', x: 141 },
  { kind: 'rockfall', x: 153 },
  { kind: 'boulder', x: 163 },
  { kind: 'rockfall', x: 172 },
  { kind: 'boulder', x: 182 },
  { kind: 'rock', x: 192, key: 'l2.rock.b' },
  { kind: 'barricade', x: 212 },
  { kind: 'crack', x: 228.09 },
  { kind: 'barricade', x: 241 },
  { kind: 'rock', x: 264, key: 'l2.rock.a' },
  { kind: 'rock', x: 289, key: 'l2.rock.b' },
  { kind: 'boulder', x: 318 },
  { kind: 'rock', x: 373, key: 'l2.rock.a' },
  { kind: 'rock', x: 392, key: 'l2.rock.b' },
  { kind: 'ramp_stone', x: 422.5 },
];

export const L2_BIKERS: L2BikerDef[] = [
  { at: 146, from: 'L' },
  { at: 176, from: 'R' },
  { at: 276, from: 'L' },
  { at: 296, from: 'R' },
  { at: 436, from: 'R' },
];

export const L2_MORTAR_TRUCK = { at: 303, until: 350 };
export const L2_TRUCK1_AT = 356;

export const LEVEL2: LevelDef = {
  id: 'l2',
  name: 'canyon_convoy',
  length: 497,
  start: 3,
  checkpoints: [3, 32.2, 63.5, 205, 352, 454.4, 464.5],

  zones: [
    { id: '2A', x0: -12, x1: 70 },
    { id: '2B', x0: 70, x1: 430 },
    { id: '2C', x0: 430, x1: 467.1 },
    { id: '2D', x0: 467.1, x1: 500 },
  ],

  ground: [{ x0: -12, x1: 500, kind: 'path' }],
  water: [],

  geo: [
    { id: 'a_cliff1', kind: 'oneway', x0: 6.348, x1: 7.871, y: 1.627, art: 'none', support: 'self' },
    { id: 'a_cliff2', kind: 'oneway', x0: 6.348, x1: 7.895, y: 3.582, art: 'none', support: 'self' },
    { id: 'a_cliff3', kind: 'oneway', x0: 6.348, x1: 7.809, y: 5.416, art: 'none', support: 'self' },
    { id: 'a_bench1', kind: 'solid', x0: 22.677, x1: 26.762, y: 1.992, art: 'none' },
    { id: 'a_bench2', kind: 'solid', x0: 26.762, x1: 31.535, y: 3.68, art: 'none' },
    { id: 'a_bench3', kind: 'solid', x0: 31.535, x1: 37.323, y: 5.484, art: 'none' },
    { id: 'a_conveyor', kind: 'oneway', x0: 38.6, x1: 45.07, y: 1.6, art: 'none', support: 'self' },
    { id: 'b_arch', kind: 'oneway', x0: 248.404, x1: 254.572, y: 4.113, art: 'none', support: 'self' },
    deck('t1_canvas', 'bouncer', 452.0, [-4.425, 1.643, 2.979]),
    deck('t1_cab', 'solid', 452.0, [1.662, 3.281, 2.767], 1.267),
    deck('t1_bonnet', 'solid', 452.0, [3.362, 4.5, 1.867], 0.367),
    deck('t1_bed', 'solid', 452.0, [-4.425, 1.643, 2.959], 1.459),
    deck('t2_bed', 'solid', 462.15, [-3.756, 1.563, 1.652], 0.152),
    deck('t2_cab', 'solid', 462.15, [1.607, 3.157, 2.758], 1.258),
    deck('t2_bonnet', 'solid', 462.15, [3.175, 4.288, 1.964], 0.464),
    deck('t3_walk', 'solid', 472.3, [-4.131, 1.831, 2.65], 1.15),
    deck('t3_cab', 'solid', 472.3, [1.931, 3.456, 2.767], 1.267),
    deck('t3_bonnet', 'solid', 472.3, [3.537, 4.544, 1.899], 0.399),
    deck('t4_box', 'solid', 482.45, [-4.162, 1.538, 2.946], 1.446),
    deck('t4_cab', 'solid', 482.45, [1.557, 2.938, 2.664], 1.164),
    deck('t4_bonnet', 'solid', 482.45, [3.013, 3.888, 1.902], 0.402),
  ],

  hazards: [
    { kind: 'rockfall', x: 15.5, y: 7.5 },
    { kind: 'boulder', x: 35.0, y: 5.484, dir: 1, trig: 33.6, len: 12 },
    { kind: 'log_swing', x: 60.5, y: 9.6, len: 7.0, trig: 55.4, dir: -1 },
  ],

  hints: [],
  platforms: [],
  solids: [],

  props: [
    { k: 'drum', x: 46.6 },
    { k: 'crate', x: 463.0, y: 1.652, drop: 'heart' },
  ],

  captives: [
    { x: 19.0, gives: ['grenades'] },
    { x: 64.3, gives: ['heart'] },
    { x: 459.6, y: 1.652, gives: ['grenades'] },
  ],

  medals: [
    [7.1, 1.877],
    [6.8, 5.666],
    [7.4, 5.666],
    [35.9, 5.734],
    [36.6, 5.734],
    [126.0, 3.6],
    [127.2, 4.0],
    [128.4, 4.0],
    [129.6, 3.6],
  ],

  triggers: [
    { at: 29.5, spawns: [{ k: 'mortar', x: 32.4, y: 5.484, hold: true }] },
    { at: 43, spawns: [{ k: 'rifleman', x: 41.4 }, { k: 'rifleman', x: 44.2, d: 0.4 }] },
    { at: 48.6, spawns: [{ k: 'pillbox', x: 51.4, hold: true }] },
    { at: 58.2, spawns: [{ k: 'rifleman', x: 59.2, hold: true }, { k: 'rifleman', x: 61.8, hold: true }] },
    { at: 249.6, spawns: [{ k: 'sniper', x: 251.8, y: 4.113, hold: true }] },
    { at: 453.7, hero: true, spawns: [{ k: 'rifleman', x: 461.6, y: 1.652, hold: true }] },
    { at: 457.5, hero: true, spawns: [{ k: 'grenadier', x: 465.9, y: 1.964, hold: true, d: 0.6 }] },
  ],

  arenas: [],
  bg: [],
  wet: [],
  ambient: { welds: [], shafts: [] },
  rides: [{ kind: 'jeep', x0: 70, x1: 430, v: 9 }],
  vehicles: [],
};
