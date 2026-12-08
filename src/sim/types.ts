import type { AmmoKind } from '../data/defs';
export type { ExplodeCause, SurfMat, DebrisMat } from './core';

export type EnemyKind = 'rifleman' | 'rusher' | 'shield' | 'grenadier' | 'para' | 'nest' | 'bazooka' | 'sniper' | 'flamer' | 'jetpack' | 'heavy' | 'sapper' | 'diver' | 'welder' | 'mortar' | 'pillbox';
export type PickupKind = 'mg' | 'shotgun' | 'launcher' | 'arc' | 'grenades' | 'heart' | 'medal';
type PropKind = 'drum' | 'crate' | 'sandbags';
type GroundKind = 'path' | 'bank' | 'bridge' | 'flagstone' | 'grass' | 'sand';

export interface InputFrame {
  mx: number;
  up: boolean;
  down: boolean;
  jump: boolean;
  jumpPressed: boolean;
  rollPressed: boolean;
  grenadePressed: boolean;
  fire: boolean;
  auto: boolean;
}

export function emptyInput(): InputFrame {
  return { mx: 0, up: false, down: false, jump: false, jumpPressed: false, rollPressed: false, grenadePressed: false, fire: false, auto: true };
}

export interface SpawnDef {
  k: EnemyKind;
  x?: number;
  y?: number;
  side?: 'L' | 'R' | 'T';
  f?: number;
  d?: number;
  hold?: boolean;
  drop?: boolean;
  perch?: boolean;
  bags?: boolean;
  wait?: number;
}

interface TriggerDef {
  at: number;
  hero?: boolean;
  spawns: SpawnDef[];
}

interface ArenaDef {
  x0: number;
  x1: number;
  enter: number;
  waves: SpawnDef[][];
  boss?: boolean;
}

interface PlatformDef {
  x0: number;
  x1: number;
  y: number;
}

interface SolidDef {
  x0: number;
  x1: number;
  y0: number;
  y1: number;
  art: string;
}

export type GeoKind = 'solid' | 'oneway' | 'moving' | 'crumble' | 'bouncer';

export interface GeoDef {
  id: string;
  kind: GeoKind;
  x0: number;
  x1: number;
  y: number;
  h?: number;
  art: string;
  to?: { x: number; y: number };
  speed?: number;
  pause?: number;
  support?: GeoSupport;
}

type GeoSupport = 'legs' | 'ropes' | 'bracket' | 'trunk' | 'float' | 'self';

interface WaterDef {
  x0: number;
  x1: number;
}

export type HintIcon = 'hop' | 'boot' | 'ride';

interface HintDef {
  x: number;
  y: number;
  icon: HintIcon;
  target?: { prop?: number; trigger?: number };
}

interface PropDef {
  k: PropKind;
  x: number;
  y?: number;
  drop?: PickupKind;
  low?: boolean;
  half?: boolean;
}

interface CaptiveDef {
  x: number;
  y?: number;
  gives: PickupKind[];
}

interface GroundDef {
  x0: number;
  x1: number;
  kind: GroundKind;
}

interface ZoneDef {
  id: string;
  x0: number;
  x1: number;
}

export interface BgPlace {
  name: string;
  at: number;
  p?: number;
  h?: number;
  base?: number;
  flip?: boolean;
  alpha?: number;
  x0?: number;
  x1?: number;
  zones?: string[];
}

interface Ambient {
  welds: [number, number, number][];
  shafts: [number, number, number][];
}

export type HazardKind = 'log_swing' | 'spikes' | 'mine' | 'wire' | 'rockfall' | 'boulder' | 'barrage' | 'drift_log' | 'sandbags' | 'float_mine' | 'boom' | 'gate';

export interface HazardDef {
  kind: HazardKind;
  x: number;
  y?: number;
  w?: number;
  len?: number;
  trig?: number;
  dir?: 1 | -1;
}

interface RideDef {
  kind: 'boat' | 'jeep' | 'plane' | 'walker';
  x0: number;
  x1: number;
  v: number;
}

export interface LevelDef {
  id: string;
  name: string;
  length: number;
  start: number;
  checkpoints: number[];
  ground: GroundDef[];
  geo: GeoDef[];
  water: WaterDef[];
  hints: HintDef[];
  platforms: PlatformDef[];
  solids: SolidDef[];
  props: PropDef[];
  captives: CaptiveDef[];
  triggers: TriggerDef[];
  arenas: ArenaDef[];
  zones: ZoneDef[];
  bg: BgPlace[];
  wet: [number, number][];
  ambient: Ambient;
  backtrack?: [number, number, number][];
  medals?: [number, number][];
  hazards: HazardDef[];
  rides: RideDef[];
  vehicles?: VehicleDef[];
}

type GeoState = 'idle' | 'shake' | 'fallen' | 'squash';

export interface GeoRuntime {
  x0: number;
  x1: number;
  y: number;
  state: GeoState;
  t: number;
  id: string;
  kind: GeoKind;
  art: string;
  support?: GeoSupport;
  y0: number;
  px0: number;
  py: number;
  vx: number;
  vy: number;
  on: boolean;
}

export interface HintRuntime {
  x: number;
  y: number;
  icon: HintIcon;
  on: boolean;
  prop?: number;
  trig?: number;
  used?: boolean;
}

export class Actor {
  id = 0;
  kind = '';
  anim = 'idle';
  animT = 0;
  windup = 0;
  face: 1 | -1 = 1;
  flash = 0;
  alpha = 1;
  x = 0;
  y = 0;
  px = 0;
  py = 0;
  vx = 0;
  vy = 0;
  w = 0.7;
  h = 1.4;
  grounded = false;
  dropT = 0;
  active = false;
  on = -1;
  rvx = 0;
  rvy = 0;

  setAnim(a: string, windup = 0): void {
    if (this.anim !== a) {
      this.anim = a;
      this.animT = 0;
      this.windup = windup;
    }
  }

  restartAnim(a: string, windup = 0): void {
    this.anim = a;
    this.animT = 0;
    this.windup = windup;
  }
}

type HeroPose = 'layered' | 'full';
export type HeroFull = 'slide' | 'dive' | 'hurt' | 'death' | 'victory' | 'mount';
export type HeroLegs = 'idle' | 'run' | 'air' | 'crouch';
type HeroTorso = 'hold' | 'fire' | 'throw';
type WeaponKind = AmmoKind;

export class Hero extends Actor {
  pose: HeroPose = 'layered';
  full: HeroFull = 'slide';
  fullT = 0;
  legs: HeroLegs = 'idle';
  legsT = 0;
  airPhase = 0;
  torso: HeroTorso = 'hold';
  torsoT = 0;
  weapon: WeaponKind = 'carbine';
  aimUp = false;
  aimAng = 0;
  squash = 0;

  hp = 3;
  inv = 0;
  hurtT = 0;
  down = false;
  downT = 0;
  victory = false;
  rolling = false;
  rollT = 0;
  rollDir: 1 | -1 = 1;
  rollCd = 0;
  diving = false;
  diveT = 0;
  diveLand = 0;
  airBoot = true;
  hopT = 9;
  coyote = 0;
  buffer = 0;
  jumpAgo = 9;
  cut = false;
  crouch = false;
  onPlat = false;
  fireCd = 0;
  ammo: AmmoKind = 'carbine';
  rounds = -1;
  grenades = 8;
  grenCd = 0;
  throwT = 0;
  thrown = false;
  aimHold = 0;
  turnT = 0;
  shotT = 9;
  landT = 9;
  stepT = 0;
  safeX = 0;
  safeY = 0;
  airV0 = 15;
  apexH = 2.7;
  ride = 0;
  wireT = 0;
}

type EnemyState =
  | 'enter'
  | 'walk'
  | 'aim'
  | 'recover'
  | 'stagger'
  | 'air'
  | 'dead'
  | 'idle'
  | 'swing'
  | 'skid'
  | 'stun'
  | 'tumble'
  | 'fall';

export class Enemy extends Actor {
  ek: EnemyKind = 'rifleman';
  hp = 1;
  maxHp = 1;
  state: EnemyState = 'walk';
  st = 0;
  cd = 0;
  spot = 0;
  hold = false;
  shieldUp = true;
  stagger = 0;
  burst = 0;
  burstT = 0;
  deathT = 0;
  score = 0;
  knock = 0;
  wave = -1;
  src: SpawnDef | null = null;
  phase = 0;
  baseX = 0;
  wasAir = false;
  plat = -1;
  seen = false;
  dropIn = false;
  solid = -1;
  stunT = 0;
  hits = 0;
  perch = false;
  hover = 0;
  spin = 0;
  bounces = 0;
  hazT = 0;
  shotAt = -1;
  shotTop = 0;
  shotX = 0;
  awayT = 0;
  hurtT = 0;
  dbl = false;
  hitIds: number[] = [0, 0, 0];
  sx0 = 0;
  sx1 = 0;
  spanOn = -9;
  spanY = 0;
  aimAng = 0;
  sight: 0 | 1 | 2 = 0;
  sightX = 0;
  sightY = 0;
  spray = 0;
  tank = false;
  vent = false;
  spinT = 0;
  tankHp = 0;
  firebomb = false;
  acts = 0;
}

type ShotKind = 'bullet' | 'pellet' | 'shell' | 'grenade' | 'dud' | 'rocket_back' | 'mine' | 'fbomb';

export class Shot {
  active = false;
  kind: ShotKind = 'bullet';
  ammo: AmmoKind = 'carbine';
  x = 0;
  y = 0;
  px = 0;
  py = 0;
  vx = 0;
  vy = 0;
  dmg = 1;
  life = 0;
  age = 0;
  bounces = 0;
  fuse = 0;
  knock = 0;
  rot = 0;
  ret = false;
  gravity = 0;
}

type EShotKind = 'bullet' | 'grenade' | 'cannon' | 'dud' | 'rocket' | 'bomblet' | 'tracer' | 'arty' | 'satchel' | 'harpoon' | 'mortar' | 'vbomb';

export class EShot {
  active = false;
  kind: EShotKind = 'bullet';
  x = 0;
  y = 0;
  px = 0;
  py = 0;
  vx = 0;
  vy = 0;
  r = 0.16;
  age = 0;
  life = 4;
  fuse = 0;
  landed = false;
  tx = 0;
  ty = 0;
  radius = 0;
  rot = 0;
  gravity = 0;
  dud = false;
  ang = 0;
  hp = 0;
  mark = 0;
  rake = false;
  owner = -1;
}

export class Prop {
  active = false;
  kind: PropKind = 'drum';
  x = 0;
  y = 0;
  px = 0;
  py = 0;
  vx = 0;
  vy = 0;
  w = 0.7;
  h = 1;
  hp = 2;
  dead = false;
  flash = 0;
  fuse = -1;
  drop: PickupKind | '' = '';
  idx = 0;
  grounded = true;
  dropT = 0;
  on = -1;
  flying = false;
  bounces = 0;
  rot = 0;
  puntT = 9;
  rvx = 0;
  rvy = 0;
  low = false;
  half = false;
}

type CaptiveState = 'tied' | 'freed' | 'run' | 'gone';

export class Captive extends Actor {
  state: CaptiveState = 'tied';
  st = 0;
  gives: PickupKind[] = [];
  tossed = false;
  postX = 0;
  postY = 0;
}

export class Pickup {
  active = false;
  kind: PickupKind = 'grenades';
  x = 0;
  y = 0;
  px = 0;
  py = 0;
  vx = 0;
  vy = 0;
  w = 0.6;
  h = 0.5;
  grounded = false;
  age = 0;
  dropT = 0;
  on = -1;
  n = 0;
  bounces = 0;
  rvx = 0;
  rvy = 0;
}

export class ScrapWave {
  active = false;
  x = 0;
  y = 0;
  px = 0;
  w = 1.1;
  h = 0.9;
  vx = 0;
  left = 0;
  attached = true;
  age = 0;
  hit = false;
}

export class Hazard {
  active = false;
  id = 0;
  kind: HazardKind | 'firepatch' = 'spikes';
  x = 0;
  y = 0;
  px = 0;
  py = 0;
  w = 1;
  h = 1;
  state = 'idle';
  t = 0;
  hp = 0;
  ang = 0;
  pivotX = 0;
  pivotY = 0;
  len = 0;
  marks: { x: number; y: number; t: number; r: number }[] = [];
  vx = 0;
  vy = 0;
  av = 0;
  def = -1;
  surf = -1;
  byHero = false;
  load = 0;
  phase = 0;
  dir: 1 | -1 = 1;
  dip = 0;
}

type VehicleKind = 'boat' | 'jeep';
type VehicleState = 'in' | 'stop' | 'out' | 'free' | 'wreck' | 'sink' | 'gone';

export class Vehicle {
  active = false;
  id = 0;
  kind: VehicleKind = 'boat';
  x = 0;
  y = 0;
  px = 0;
  py = 0;
  face: 1 | -1 = 1;
  hp = 14;
  state: VehicleState = 'in';
  t = 0;
  gunner: 0 | 1 | 2 = 1;
  gunT = 0;
  driver = true;
  wheel = 0;
  tilt = 0;
  flash = 0;
  decks: { x0: number; x1: number; y: number }[] = [];
  owner: 'enemy' | 'hero' | 'none' = 'enemy';
  ram = 0;
  armour = 0;
  armourMax = 0;
  vx = 0;
  vy = 0;
  maxHp = 14;
  cd = 0;
  burst = 0;
  ramCd = 0;
  surfs: number[] = [];
  body = -1;
  gunFace: 1 | -1 = 1;
  gunHp = 3;
  bursts = 0;
  moored = false;
  steer = 0;
  mountCd = 0;
  def = -1;
  station = 0;
  skidX0 = 0;
  skidX1 = 0;
}

export interface VehicleDef {
  kind: VehicleKind;
  x?: number;
  moor?: boolean;
  at?: number;
  from?: 'L' | 'R';
  station?: number;
  hold?: number;
}

export interface ScrollState {
  on: boolean;
  v: number;
  x0: number;
  x1: number;
}

export interface StreamState {
  on: boolean;
  v: number;
  s: number;
  left: number;
}

export interface BossMeter {
  on: boolean;
  frac: number;
}

type BossState =
  | 'off'
  | 'enter'
  | 'idle'
  | 'shoveTele'
  | 'shove'
  | 'raised'
  | 'reverse'
  | 'cannonTele'
  | 'cannon'
  | 'mgTele'
  | 'mg'
  | 'dying'
  | 'dead';

export class Boss extends Actor {
  hp = 300;
  maxHp = 300;
  state: BossState = 'off';
  st = 0;
  phase = 1;
  next = 0;
  bladeUp = false;
  count = 0;
  shoveFrom = 0;
  shovesLeft = 0;
  hurtFlash = 0;
  dyingT = 0;
  boomT = 0;
  cx = 0;
  cy = 0;
  cvx = 0;
  cvy = 0;
  cOut = false;
  smoke = 0;
  cmdUp = false;
  cmdSpent = false;
  dazedT = 0;
  knockT = 0;
  parasAt = -1;
  deck = { on: false, x0: 0, x1: 0, y: 0 };
  bazookas = 0;
  rakeHit = false;
  halfDrop = false;
}
