import { L2_FX } from './l2/fx';
import { L3_FX } from './l3/fx';

export type V2Fx =
  | 'explosion'
  | 'hit'
  | 'spark'
  | 'sparks'
  | 'chips'
  | 'planks'
  | 'panels'
  | 'dust'
  | 'smokePuffs'
  | 'splashBig'
  | 'splashSmall'
  | 'dustLand'
  | 'dustSlide'
  | 'kickTrail'
  | 'bonk'
  | 'stars'
  | 'ring'
  | 'punt'
  | 'pop'
  | 'light'
  | 'canopy';

export type FxWhen = 'ground' | 'air' | 'wet' | 'dry' | 'strong' | 'big' | 'bouncer' | 'notBouncer' | 'first' | 'stone';

export interface FxStep {
  k?: string[];
  v2?: V2Fx;
  at?: 'point' | 'surface' | 'water';
  w?: number;
  perR?: number;
  dx?: number;
  dy?: number;
  when?: FxWhen;
  delay?: number;
  start?: number;
  life?: number;
  flip?: 'dir' | 'face' | 'random' | 'away' | 'awayInv';
  additive?: boolean;
  back?: boolean;
  n?: number;
  s?: number;
  tint?: number;
  glow?: [number, number, number, number];
}

export interface FxRecipe {
  fx?: FxStep[];
  also?: string;
  decal?: string[];
  decalW?: number;
  shake?: number | 'explosion' | 'big';
  kick?: [number, number];
  flash?: [number, number];
  flashWhen?: FxWhen;
  sound?: string;
}

const WARM_GLOW: [number, number, number, number] = [4.5, 0xffb060, 0.55, 0.15];

export const FX_TABLE: Record<string, FxRecipe> = {
  explode: {
    fx: [
      { v2: 'explosion' },
      { k: ['fx.shock_ring'], at: 'surface', perR: 2.3, when: 'ground', back: true },
    ],
    decal: ['decal.crater_a', 'decal.crater_b'],
    shake: 'explosion',
    flash: [0.35, 0xfff0d0],
    flashWhen: 'big',
  },
  'explode:drum': {
    also: 'explode',
    fx: [{ k: ['fx.smoke_column'], at: 'surface', w: 2.3, dx: 0.7, delay: 0.35, back: true }],
    decal: ['decal.scorch'],
  },
  'explode:shell': { also: 'explode', fx: [{ k: ['fx.dirt_burst'], at: 'surface', w: 2.2, when: 'ground' }] },
  'explode:fuel': {
    fx: [
      { k: ['fx.fire_blast'], v2: 'explosion', at: 'surface', perR: 1.6, glow: WARM_GLOW, when: 'ground' },
      { v2: 'explosion', when: 'air' },
      { k: ['fx.shock_ring'], at: 'surface', perR: 2.3, when: 'ground', back: true },
    ],
    decal: ['decal.scorch'],
    shake: 'explosion',
  },
  'explode:vehicle': {
    fx: [
      { k: ['fx.vehicle_blast'], v2: 'explosion', at: 'surface', w: 4.5, glow: WARM_GLOW, when: 'ground' },
      { k: ['fx.smoke_column'], at: 'surface', w: 2.6, dx: 0.8, delay: 0.4, back: true, when: 'ground' },
      { v2: 'explosion', when: 'air' },
    ],
    decal: ['decal.scorch'],
    shake: 'big',
    flash: [0.25, 0xfff0d0],
  },
  'explode:vehicle:water': {
    fx: [
      { k: ['fx.vehicle_blast'], v2: 'explosion', at: 'water', w: 4.0, glow: WARM_GLOW },
      { k: ['fx.water_plume'], at: 'water', perR: 1.3, delay: 0.06 },
      { v2: 'splashBig', at: 'water' },
    ],
    shake: 'big',
    flash: [0.25, 0xfff0d0],
  },
  'explode:air': {
    fx: [{ k: ['fx.airburst'], v2: 'explosion', at: 'point', perR: 1.1, start: 1 }],
    shake: 'explosion',
  },
  'explode::water': {
    fx: [
      { k: ['fx.water_plume'], at: 'water', perR: 1.3 },
      { v2: 'splashBig', at: 'water' },
    ],
    shake: 'explosion',
  },

  hit: { fx: [{ v2: 'hit' }] },
  'hit::dirt': { fx: [{ k: ['fx.hit_dirt'], v2: 'hit', at: 'point', flip: 'away' }] },
  'hit::sand': { fx: [{ k: ['fx.hit_dirt'], v2: 'hit', at: 'point', flip: 'away' }] },
  'hit::stone': { fx: [{ k: ['fx.hit_stone', 'fx.hit_dirt'], v2: 'hit', at: 'point', flip: 'away' }] },
  'hit::wood': { fx: [{ k: ['fx.hit_wood', 'fx.hit_dirt'], v2: 'hit', at: 'point', flip: 'away' }] },
  'hit::metal': {
    fx: [
      { k: ['fx.hit_metal'], v2: 'spark', at: 'point', flip: 'away' },
      { v2: 'sparks', n: 3, tint: 0xffe090 },
    ],
  },
  'hit:boss_mg:sand': {
    fx: [
      { k: ['fx.hit_dirt'], v2: 'hit', at: 'point', flip: 'away' },
      { k: ['fx.hit_dirt'], at: 'point', flip: 'away', dx: -0.54, delay: 0.143 },
      { k: ['fx.hit_dirt'], at: 'point', flip: 'away', dx: -1.08, delay: 0.286 },
      { v2: 'dust', at: 'surface', n: 2, s: 0.45 },
    ],
  },
  'hit::water': { fx: [{ k: ['fx.hit_water'], v2: 'splashSmall', at: 'water', s: 0.5 }] },
  'spark::water': { fx: [{ k: ['fx.hit_water'], v2: 'splashSmall', at: 'water', s: 0.5 }] },
  spark: { fx: [{ k: ['fx.spark_shower'], v2: 'sparks', at: 'point', w: 0.8, flip: 'away', additive: true, n: 5, tint: 0xffe090 }, { v2: 'spark' }] },
  'spark::wood': { fx: [{ k: ['fx.spark_shower'], v2: 'sparks', at: 'point', w: 0.7, flip: 'away', additive: true, n: 4, tint: 0xffe090 }, { k: ['fx.hit_wood'], at: 'point', w: 0.5, flip: 'awayInv' }] },
  'spark::dirt': { fx: [{ k: ['fx.spark_shower'], v2: 'sparks', at: 'point', w: 0.7, flip: 'away', additive: true, n: 4, tint: 0xffe090 }, { k: ['fx.hit_dirt'], at: 'point', w: 0.5, flip: 'awayInv' }] },
  'spark::sand': { fx: [{ k: ['fx.spark_shower'], v2: 'sparks', at: 'point', w: 0.7, flip: 'away', additive: true, n: 4, tint: 0xffe090 }, { k: ['fx.hit_dirt'], at: 'point', w: 0.5, flip: 'awayInv' }] },
  ricochet: { fx: [{ k: ['fx.spark_shower'], v2: 'sparks', at: 'point', w: 1.1, flip: 'away', additive: true, n: 7, tint: 0xffe090 }, { v2: 'spark' }] },
  drum_hit: { fx: [{ v2: 'sparks', n: 4, tint: 0xffe090 }, { v2: 'spark' }] },
  stagger: { fx: [{ v2: 'sparks', n: 8, tint: 0xffe090 }] },
  interrupt: { fx: [{ v2: 'smokePuffs', dy: -1.1, n: 3, s: 0.45 }, { v2: 'sparks', dy: -1.1, n: 5, tint: 0xffe090 }], shake: 0.1, sound: 'hit_steel' },

  debris: { fx: [{ v2: 'chips', n: 6, tint: 0xa87a48 }, { v2: 'dust', at: 'surface', n: 3, s: 0.5 }] },
  'debris:wood': { fx: [{ k: ['fx.burst_wood'], v2: 'planks', at: 'point', w: 1.7, flip: 'random' }, { v2: 'planks', n: 3 }] },
  'debris:stone': { fx: [{ k: ['fx.burst_stone'], v2: 'chips', at: 'point', w: 1.6, flip: 'random', n: 8, tint: 0x8a8070 }, { v2: 'dust', at: 'surface', n: 3, s: 0.8 }] },
  'debris:metal': { fx: [{ k: ['fx.burst_metal'], v2: 'panels', at: 'point', w: 2.0, flip: 'random', n: 4 }, { v2: 'sparks', n: 6, tint: 0xffd070 }] },
  'debris:canvas': { fx: [{ k: ['fx.burst_canvas'], v2: 'chips', at: 'point', w: 1.7, flip: 'random', n: 6, tint: 0x9a9060 }] },
  'debris:sand': { fx: [{ k: ['fx.burst_sand'], v2: 'dust', at: 'point', w: 1.7, flip: 'random', n: 5, s: 0.9 }] },
  crate_break: { fx: [{ k: ['fx.burst_wood'], v2: 'planks', at: 'point', w: 1.6, flip: 'random', n: 4 }, { v2: 'chips', n: 6, tint: 0xa87a48 }, { v2: 'dust', dy: -0.4, n: 3, s: 0.4 }] },
  wreck: { fx: [{ k: ['fx.burst_metal'], v2: 'planks', at: 'point', w: 2.0, flip: 'random', n: 4 }, { v2: 'smokePuffs', n: 4, s: 1.2 }, { v2: 'sparks', n: 8, tint: 0xffd070 }] },
  scrap_break: { fx: [{ k: ['fx.burst_metal'], v2: 'panels', at: 'point', w: 1.8, flip: 'random', n: 4 }, { v2: 'dust', at: 'surface', n: 4, s: 0.6 }] },
  crumble: { fx: [{ v2: 'chips', n: 3, tint: 0x8a8070 }] },
  'crumble:big': { fx: [{ k: ['fx.burst_stone'], v2: 'chips', at: 'point', w: 1.6, flip: 'random', n: 8, tint: 0x8a8070 }, { v2: 'dust', dy: -0.2, n: 4, s: 1.2 }], shake: 0.06 },

  land: {
    fx: [
      { v2: 'splashSmall', when: 'wet' },
      { v2: 'dustLand' },
      { k: ['fx.land_ring'], at: 'surface', w: 1.4, when: 'strong', back: true },
    ],
  },
  'land:strong': { also: 'land', shake: 0.06 },
  jump: { fx: [{ v2: 'dust', n: 3, s: 0.35 }] },
  step: { fx: [{ v2: 'splashSmall', when: 'wet', dx: -0.1, s: 0.55 }, { v2: 'dust', when: 'dry', dx: -0.15, n: 1, s: 0.25 }] },
  roll: { fx: [{ v2: 'dustSlide' }, { v2: 'kickTrail' }, { k: ['fx.skid'], at: 'surface', w: 1.2, flip: 'face', back: true }], shake: 0.04 },
  boot: { fx: [{ v2: 'dustSlide', when: 'first' }, { v2: 'kickTrail', when: 'first' }, { k: ['fx.skid'], at: 'surface', w: 1.2, flip: 'face', back: true, when: 'first' }], shake: 0.04 },
  dive: { fx: [{ v2: 'kickTrail', dy: 0.3 }, { k: ['fx.speedlines'], at: 'point', w: 1.6, dx: -0.25, dy: 0.7, flip: 'face' }], kick: [0.05, -0.04] },
  dive_land: { fx: [{ v2: 'dustLand', s: 1 }, { k: ['fx.land_ring'], at: 'surface', w: 1.8, back: true }], shake: 0.12, kick: [0, -0.08] },
  hop: { fx: [{ v2: 'bonk' }], shake: 0.1, kick: [0, -0.1] },
  bonk: { fx: [{ v2: 'stars', dy: 0.2, s: 0.9 }] },
  punt: { fx: [{ v2: 'punt', dy: 0.4 }], shake: 0.16, kick: [0.12, 0] },
  return: { fx: [{ v2: 'punt', dy: 0.4 }], shake: 0.16, kick: [0.12, 0] },
  tumble_hit: { fx: [{ v2: 'hit', dy: 0.8 }, { v2: 'stars', dy: 1.4, s: 0.6 }], shake: 0.1 },
  bounce: { fx: [{ v2: 'dust', when: 'bouncer', n: 3, s: 0.5 }, { v2: 'dust', when: 'notBouncer', n: 1, s: 0.2 }] },
  'bounce:bouncer': { also: 'bounce', kick: [0, -0.05] },
  grenade_bounce: { fx: [{ v2: 'dust', n: 1, s: 0.2 }] },
  splash: { fx: [{ v2: 'splashBig', at: 'water' }], shake: 0.05 },
  'splash:small': { fx: [{ k: ['fx.splash'], v2: 'splashSmall', at: 'water', w: 0.9 }] },
  pop: { fx: [{ v2: 'pop' }], shake: 0.05 },
  kill: { fx: [{ v2: 'dust', n: 3, s: 0.5 }] },
  dud: { fx: [{ v2: 'dust', n: 3, s: 0.5 }, { v2: 'smokePuffs', dy: 0.2, n: 2, s: 0.5 }], shake: 0.08 },
  fizzle: { fx: [{ v2: 'smokePuffs', dy: 0.2, n: 3, s: 0.6 }] },
  'dud::water': { fx: [{ k: ['fx.splash'], v2: 'splashSmall', at: 'water', w: 1 }, { v2: 'smokePuffs', dy: 0.2, n: 2, s: 0.5 }], shake: 0.08 },
  'fizzle::water': { fx: [{ k: ['fx.splash'], v2: 'splashSmall', at: 'water', w: 0.8 }] },
  hurt: { fx: [{ v2: 'sparks', n: 5, tint: 0xfff0c0 }], shake: 'big', flash: [0.18, 0xff6050] },
  herodown: { fx: [{ v2: 'stars', dy: 0.55, s: 1.8 }] },
  respawn: { fx: [{ v2: 'ring', dy: 0.8, s: 2.2, tint: 0xfff0c0 }] },
  water_respawn: { fx: [{ v2: 'ring', dy: 0.8, s: 2.2, tint: 0xfff0c0 }] },
  chain_reward: { fx: [{ v2: 'ring', dy: 0.4, s: 2.0, tint: 0xffd860 }, { v2: 'sparks', dy: 0.4, n: 8, tint: 0xffe8a0 }] },
  captive_free: { fx: [{ v2: 'ring', s: 1.4, tint: 0xfff0c0 }, { v2: 'chips', n: 5, tint: 0xc8a070 }] },
  pickup: { fx: [{ v2: 'ring', dy: 0.4, s: 1.4, tint: 0xfff0c0 }, { v2: 'sparks', dy: 0.4, n: 6, tint: 0xffe8a0 }] },
  pickup_weapon: { fx: [{ v2: 'ring', dy: 0.4, s: 2.4, tint: 0xffd860 }, { v2: 'sparks', dy: 0.4, n: 6, tint: 0xffe8a0 }] },
  canopy: { fx: [{ v2: 'canopy' }] },
  poof: { fx: [{ v2: 'dust', dy: -0.5, n: 4, s: 0.6 }] },
  victory: { fx: [{ v2: 'ring', dy: 0.8, s: 3, tint: 0xffe0a0 }] },

  boss_enter: { fx: [{ v2: 'dust', at: 'surface', n: 4, s: 0.8 }, { v2: 'smokePuffs', dx: 3.5, dy: 3.2, n: 2, s: 0.5 }] },
  boss_rev: { fx: [{ v2: 'dust', at: 'surface', n: 4, s: 0.8 }, { v2: 'smokePuffs', dx: 3.5, dy: 3.2, n: 2, s: 0.5 }] },
  boss_shove: { fx: [{ v2: 'dust', at: 'surface', n: 6, s: 1.1 }, { k: ['fx.shock_ring'], at: 'surface', w: 4, back: true }], shake: 'big' },
  boss_stop: { fx: [{ v2: 'dust', at: 'surface', n: 6, s: 1.1 }], shake: 'big' },
  boss_hit: { fx: [{ v2: 'sparks', n: 3, tint: 0xffd070 }] },
  boss_phase: { fx: [{ v2: 'sparks', n: 10, tint: 0xffd070 }, { v2: 'smokePuffs', n: 5, s: 1.6 }], shake: 0.4 },
  boss_death: { fx: [{ k: ['fx.vehicle_blast'], at: 'surface', w: 6, glow: WARM_GLOW }, { k: ['fx.smoke_column'], at: 'surface', w: 3.2, dx: 0.8, delay: 0.5, back: true }], shake: 0.6, flash: [0.45, 0xffffff] },
  commander_out: { fx: [{ v2: 'smokePuffs', n: 4, s: 0.8 }] },

  arc_hit: {},
  zap_water: { fx: [{ k: ['fx.zap_loop'], v2: 'sparks', at: 'water', w: 1.4, additive: true, life: 1, n: 6, tint: 0xc0d8ff }], sound: 'zap_water' },
  rocket_fire: { fx: [{ v2: 'smokePuffs', n: 2, s: 0.4 }, { v2: 'light', s: 1.8, tint: 0xffb070 }], sound: 'rocket_fire' },
  rocket_dud: { fx: [{ v2: 'dust', n: 3, s: 0.5 }, { v2: 'smokePuffs', dy: 0.2, n: 2, s: 0.5 }], shake: 0.08, sound: 'rocket_dud' },
  'rocket_dud::water': { shake: 0.05, sound: 'rocket_dud' },
  rocket_back: { fx: [{ v2: 'light', s: 1.3, tint: 0xffc080 }], sound: 'rocket_fire' },
  sniper_lock: { sound: 'sniper_lock' },
  sniper_fire: { fx: [{ v2: 'light', s: 1.6, tint: 0xfff0d0 }], shake: 0.05, sound: 'sniper_shot' },
  flame_on: {},
  tank_burst: { fx: [{ v2: 'light', s: 2.4, tint: 0xffa050 }], sound: 'tank_burst' },
  jet_sputter: { fx: [{ k: ['fx.trail_puff'], v2: 'smokePuffs', at: 'point', w: 0.5, n: 2, s: 0.4 }], sound: 'jet_sputter' },
  airburst: { fx: [{ k: ['fx.airburst'], v2: 'explosion', at: 'point', w: 2.2, start: 1 }], shake: 'explosion' },
  heavy_spinup: { sound: 'heavy_spinup' },
  heavy_fire: {},
  heavy_vent: { fx: [{ k: ['fx.steam_vent'], v2: 'smokePuffs', at: 'point', w: 1.1, back: true, n: 3, s: 0.5 }], sound: 'steam_vent' },
  veh_arrive: { fx: [{ v2: 'dust', at: 'surface', n: 4, s: 0.9 }] },
  'veh_arrive:boat': { fx: [{ v2: 'splashSmall', at: 'water', s: 1.2 }] },
  veh_wreck: { sound: 'veh_wreck' },
  veh_sink: { fx: [{ k: ['fx.water_plume'], v2: 'splashBig', at: 'water', w: 2.4 }, { v2: 'smokePuffs', n: 3, s: 1 }], shake: 0.1 },
  gunner_out: { fx: [{ v2: 'dust', dy: -0.5, n: 4, s: 0.6 }] },
  bail: { fx: [{ v2: 'dust', at: 'surface', n: 3, s: 0.5 }], sound: 'land' },
  log_creak: { sound: 'log_creak' },
  log_swing: { sound: 'log_whoosh' },
  log_hit: { fx: [{ k: ['fx.burst_wood'], v2: 'chips', at: 'point', w: 1.2, flip: 'random', n: 5, tint: 0xa87a48 }, { v2: 'stars', dy: 0.6, s: 0.7 }], shake: 0.14 },
  spike_break: { fx: [{ k: ['fx.burst_wood'], v2: 'planks', at: 'point', w: 1.4, flip: 'random', n: 3 }], sound: 'spike_break' },
  mine_arm: { fx: [{ v2: 'sparks', n: 2, tint: 0xff6040 }], sound: 'mine_click' },
  mine_kick: { fx: [{ v2: 'dust', n: 2, s: 0.4 }], kick: [0.08, 0] },
  wire_cut: { fx: [{ k: ['fx.hit_metal'], v2: 'sparks', at: 'point', flip: 'random', n: 6, tint: 0xffe090 }], sound: 'wire_snag' },
  rock_warn: { fx: [{ v2: 'chips', n: 3, tint: 0x8a8070 }, { v2: 'dust', n: 2, s: 0.4 }], sound: 'rock_crumble' },
  rock_land: { fx: [{ k: ['fx.burst_stone'], v2: 'chips', at: 'surface', w: 1.8, n: 8, tint: 0x8a8070 }, { v2: 'dust', at: 'surface', n: 5, s: 1.2 }, { k: ['fx.shock_ring'], at: 'surface', w: 3, back: true }], decal: ['decal.crater_b'], shake: 0.18 },
  boulder_start: { fx: [{ v2: 'dust', at: 'surface', n: 4, s: 0.9 }] },
  boulder_crush: { fx: [{ k: ['fx.burst_stone'], v2: 'chips', at: 'point', w: 2, n: 8, tint: 0x8a8070 }, { v2: 'dust', at: 'surface', n: 5, s: 1.2 }], shake: 0.2 },
  barrage_mark: { sound: 'shell_whistle' },
  arc: { sound: 'arc_zap' },
  ...L2_FX,
  ...L3_FX,
};

export function fxRow(type: string, cause: string, surf: string): FxRecipe | null {
  return (
    (cause && surf ? FX_TABLE[`${type}:${cause}:${surf}`] : undefined) ??
    (surf ? FX_TABLE[`${type}::${surf}`] : undefined) ??
    (cause ? FX_TABLE[`${type}:${cause}`] : undefined) ??
    FX_TABLE[type] ??
    null
  );
}

export function fxSound(type: string): string {
  return FX_TABLE[type]?.sound ?? '';
}
