export type TruckKey = 'truck.1' | 'truck.2' | 'truck.3' | 'truck.4' | 'truck.supply';

export interface Deck {
  x0: number;
  x1: number;
  y: number;
  bouncer: boolean;
}

type TruckState = 'station' | 'hidden' | 'travel' | 'hold' | 'brake' | 'peel';

export interface Truck {
  id: number;
  active: boolean;
  key: TruckKey;
  x: number;
  px: number;
  vx: number;
  station: number;
  wheel: number;
  canvas: 0 | 1 | 2;
  canvasT: number;
  flash: number;
  decks: Deck[];
  state: TruckState;
  t: number;
  surfs: number[];
}

type BikerState = 'in' | 'ride' | 'fire' | 'swerve' | 'wobble' | 'crash' | 'wreck' | 'gone';
type BikerAnim = 'ride' | 'fire.fwd' | 'fire.back' | 'swerve' | 'hurt' | 'wobble' | 'crash' | 'wreck';

export interface Biker {
  id: number;
  active: boolean;
  x: number;
  y: number;
  px: number;
  py: number;
  vx: number;
  vy: number;
  state: BikerState;
  t: number;
  anim: BikerAnim;
  animT: number;
  driver: boolean;
  gunner: boolean;
  hp: number;
  driverHp: number;
  gunnerHp: number;
  flash: number;
  deck: Deck | null;
  station: number;
  cd: number;
  burst: number;
  bursts: number;
  surf: number;
  hit: boolean;
}

export type RoadKind = 'rock' | 'barricade' | 'crack' | 'ramp' | 'ramp_stone' | 'arch' | 'boulder' | 'rockfall';
type RoadState = 'whole' | 'broken' | 'gone';

export interface RoadThing {
  id: number;
  active: boolean;
  kind: RoadKind;
  key: string;
  x: number;
  px: number;
  y: number;
  w: number;
  h: number;
  state: RoadState;
  t: number;
  warn: number;
  py: number;
  vx: number;
  vy: number;
  ang: number;
  r: number;
  surf: number;
  hit: boolean;
}

type VultureState = 'off' | 'enter' | 'hover' | 'rakeTele' | 'rake' | 'bombTele' | 'bombs' | 'rope' | 'dazed' | 'sweepTele' | 'sweep' | 'dying' | 'dead';
type VultureCmdr = 'idle' | 'fire' | 'hurt' | 'dazed' | 'bonk';

export interface Vulture {
  state: VultureState;
  t: number;
  x: number;
  y: number;
  px: number;
  py: number;
  tilt: number;
  hp: number;
  maxHp: number;
  half: 1 | 2;
  spin: number;
  rotorT: number;
  bayT: number;
  rope: number;
  cmdr: VultureCmdr;
  cmdrT: number;
  sight: { on: boolean; x0: number; x1: number; y: number };
  flash: number;
  smoke: number;
  deathT: number;
  rake: { on: boolean; x: number; y: number; gx: number; gy: number; dir: 1 | -1; hit: boolean };
  sweep: { on: boolean; y: number; dir: 1 | -1 };
  next: number;
  bombs: number;
  dropX: number;
  dir: 1 | -1;
  tx: number;
  ty: number;
  troopers: number;
  cmdSpent: boolean;
}

export type L2Phase = 'quarry' | 'chase' | 'leap' | 'catch' | 'convoy' | 'boss' | 'gate';

export interface Conveyor {
  x0: number;
  x1: number;
  y: number;
  v: number;
  s: number;
}

interface Leap {
  on: boolean;
  t: number;
  T: number;
  x0: number;
  y0: number;
  tx: number;
  ty: number;
}

export interface L2State {
  phase: L2Phase;
  trucks: Truck[];
  bikers: Biker[];
  road: RoadThing[];
  vulture: Vulture;
  t: number;
  conveyor: Conveyor;
  jeep: number;
  fresh: number;
  leap: Leap;
  frameV: number;
  brakeV: number;
  archT: number;
  gateT: number;
  roadFalls: number;
  nitros: number;
  jeepHops: number;
  rams: number;
  duds: number;
  cmdrHops: number;
  wrecks: number;
  bikersDone: number;
}
