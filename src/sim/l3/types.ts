type PlaneState = 'moored' | 'taxi' | 'fly' | 'roll' | 'burn' | 'skid' | 'wreck' | 'gone';

export interface Plane {
  state: PlaneState;
  t: number;
  x: number;
  y: number;
  px: number;
  py: number;
  vx: number;
  vy: number;
  nose: number;
  roll: number;
  rollCd: number;
  bombCd: number;
  prop: number;
  armour: number;
  armourMax: number;
  flash: number;
  firing: boolean;
  pilot: 'none' | 'board' | 'idle' | 'fire' | 'bomb' | 'hurt' | 'leap';
  pilotT: number;
  inv?: number;
  gun?: number;
  fireCd?: number;
  auto?: boolean;
}

export type StrikeTarget = 'ground' | 'hero' | 'mast' | 'rod' | 'welder' | 'barrels' | 'turret' | 'plane' | 'crane' | 'jet' | 'sea';

export interface Strike {
  id: number;
  active: boolean;
  x: number;
  y: number;
  warn: number;
  live: number;
  rod: boolean;
  target?: StrikeTarget;
  gy?: number;
  col?: boolean;
  hit?: boolean;
  ref?: number;
}

export interface LivePlate {
  x0: number;
  x1: number;
  y: number;
  t: number;
  src?: 'strike' | 'torch';
}

export interface Wave {
  active: boolean;
  side: 1 | -1;
  x: number;
  warn: number;
  t: number;
  hit?: boolean;
}

export interface Flak {
  id: number;
  active: boolean;
  x: number;
  y: number;
  warn: number;
  t: number;
  r: number;
  src?: 'barge' | 'light' | 'ship';
}

export interface Barge {
  id: number;
  active: boolean;
  x: number;
  px: number;
  hp: number;
  gunAng: number;
  cd: number;
  flash: number;
  state: 'float' | 'sink' | 'gone';
  t: number;
  kind?: 'flak' | 'picket';
  aim?: number;
  maxHp?: number;
}

type AnvilState = 'off' | 'enter' | 'idle' | 'salvoTele' | 'salvo' | 'blastTele' | 'blast' | 'light' | 'dazed' | 'dying' | 'dead';
type AnvilCmdr = 'down' | 'idle' | 'light' | 'hurt' | 'dazed' | 'bonk';

export interface Anvil {
  state: AnvilState;
  t: number;
  x: number;
  y: number;
  hp: number;
  maxHp: number;
  half: 1 | 2;
  barrels: number;
  hatch: number;
  cmdr: AnvilCmdr;
  cmdrT: number;
  lamp: { on: boolean; x: number; t: number };
  ramp: boolean;
  flash: number;
  smoke: number;
  worn: boolean;
  deathT: number;
  next?: AnvilState;
  cycle?: number;
  shots?: number;
  dazeT?: number;
  stormT?: number;
  bonked?: boolean;
  rampX0?: number;
  rampY0?: number;
  rampX1?: number;
  rampY1?: number;
  over?: number;
}

export interface Rod {
  active: boolean;
  x: number;
  y: number;
  px: number;
  py: number;
  vx: number;
  vy: number;
  rot: number;
  standing: boolean;
  state?: 'stand' | 'lying' | 'fly';
  home?: number;
  homeY?: number;
  armed?: boolean;
}

export interface Load {
  id: number;
  active: boolean;
  kind: 'swing' | 'hoist';
  pivotX: number;
  pivotY: number;
  len: number;
  ang: number;
  x: number;
  y: number;
  px: number;
  py: number;
  w: number;
  h: number;
  t: number;
  amp: number;
  period: number;
  lo: number;
  hi: number;
}

export interface Jet {
  id: number;
  active: boolean;
  x: number;
  y: number;
  px: number;
  py: number;
  vx: number;
  vy: number;
  hp: number;
  face: 1 | -1;
  state: 'in' | 'hover' | 'aim' | 'fire' | 'out' | 'fall';
  t: number;
  rx: number;
  ry: number;
  shots: number;
  flash: number;
  rot: number;
}

export interface Beam {
  id: number;
  active: boolean;
  x: number;
  y: number;
  ang: number;
  len: number;
  hold: number;
  t: number;
  owner: number;
}

export interface Cable {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
  sag: number;
}

type L3Phase = 'docks' | 'flight' | 'landing' | 'deck' | 'boss' | 'dawn';

export interface L3State {
  phase: L3Phase;
  plane: Plane;
  strikes: Strike[];
  plates: LivePlate[];
  waves: Wave[];
  flak: Flak[];
  barges: Barge[];
  rods: Rod[];
  anvil: Anvil;
  tilt: number;
  dawn: number;
  flash: number;
  loads?: Load[];
  jets?: Jet[];
  beams?: Beam[];
  cables?: Cable[];
  storm?: number;
  stormNext?: number;
  waveNext?: number;
  waveSide?: 1 | -1;
  tiltT?: number;
  boarded?: boolean;
  scrollV?: number;
  dawnT?: number;
  nextId?: number;
  fired?: boolean[];
}

type Mat = 'steel' | 'wood';

export interface MatRun {
  x0: number;
  x1: number;
  y: number;
  mat: Mat;
}

interface Mast {
  x: number;
  y: number;
  top: number;
  kind: 'lamp' | 'crane' | 'mast';
  x0: number;
  x1: number;
}

interface StormZone {
  x0: number;
  x1: number;
  every: number;
  first: number;
  col?: boolean;
}

interface LoadDef {
  kind: 'swing' | 'hoist';
  pivotX: number;
  pivotY: number;
  len: number;
  amp: number;
  period: number;
  phase: number;
  lo?: number;
  hi?: number;
}

interface FlightSpawn {
  at: number;
  kind: 'jet' | 'flak' | 'picket' | 'lane';
  x?: number;
  y?: number;
  n?: number;
}

export interface L3Dress {
  key: string;
  x: number;
  x1?: number;
  y?: number;
  flip?: boolean;
}

export interface L3Data {
  runs: MatRun[];
  puddles: { x: number; y: number; w: number }[];
  masts: Mast[];
  storms: StormZone[];
  loads: LoadDef[];
  rods: { x: number; y: number; standing: boolean }[];
  cables: Cable[];
  flight: FlightSpawn[];
  barges: { x: number; kind: 'flak' | 'picket' }[];
  moorX: number;
  boardX: number;
  quayEnd: number;
  flightX0: number;
  flightX1: number;
  sternX: number;
  afterDeck: { x0: number; x1: number; y: number };
  wreckX: number;
  deckX0: number;
  deckX1: number;
  waveX0: number;
  waveX1: number;
  turretX: number;
  bossX0: number;
  bossX1: number;
  rail: { x0: number; x1: number }[];
  seaY: { x0: number; x1: number; y: number }[];
}
