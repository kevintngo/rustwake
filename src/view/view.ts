import { Container, Graphics, Rectangle, Sprite, Text, Texture } from 'pixi.js';
import { BOSS, FEEL, FLAMER, GEO, NEST } from '../data/defs';
import type { GameEvent } from '../sim/core';
import type { Actor, Enemy, LevelDef } from '../sim/types';
import type { World } from '../sim/world';
import { type Anim, Atlas, frameIndex, muzzleAt } from './atlas';
import { Ambient } from './ambient';
import { ChaseFx } from './chaseFx';
import { type Motion, motionFor, reduceMotion } from './comfort';
import { Effects } from './effects';
import { FX_TABLE, fxRow, type FxRecipe, type FxStep, type FxWhen, type V2Fx } from './fxTable';
import { CastFilter, GradeFilter } from './filters';
import { Particles, Popups } from './fx';
import { BG, layoutExtra, riverBackName, riverName } from './dressing';
import { GeoView, releasePieces, RIVER_BACK_H, RIVER_FRONT_H, WATER_Y, type GeoLive } from './geo';
import { WaterFx } from './water';
import { HeroView, emptyPose } from './hero';
import { type Arc, Lightning } from './lightning';
import { HazardView } from './hazardView';
import { VehicleView, type VehicleFx } from './vehicleView';
import { Look } from './look';
import { Parallax, type Rect } from './parallax';
import { SeaView } from './sea';
import { Storm } from './storm';
import type { Tex } from './textures';
import { L3View } from './l3';
import { L2View } from './l2';

interface ViewLayout {
  w: number;
  h: number;
  ppu: number;
  groundY: number;
  portrait: boolean;
  res: number;
  ui: number;
  phone: boolean;
}

const INDIGO = 0x2a1630;
const RIM_PX = 1.5;
const RIM_REF_PPU = 390 / 7;
const CAST_INK = 0x2a1f33;
const CONTOUR_PX = 1;
const CONTOUR_A = 0.8;

const BOX_COLORS: Record<string, number> = {
  hero: 0xe0b040,
  rifleman: 0x2c5490,
  rusher: 0x3a66a6,
  shield: 0x264a82,
  grenadier: 0x305a94,
  para: 0x3862a0,
  nest: 0x24467a,
  captive: 0x6a8a4a,
  boss: 0x2a4c84,
};
const ARMY_BLUE = 0x2c5490;

const MAX_DT = 1 / 30;
const KICK_STEP = 1 / 120;
const DAWN_LIFT = [0.03, 0.018, 0.004];
const DAWN_GAIN = [0.12, 0.05, -0.05];
const DECAL_CAP = 24;
const DECAL_LIFE = 20;
const DECAL_FADE = 1.5;
const DIR_EVENTS = new Set(['step', 'hit', 'spark', 'ricochet', 'drum_hit', 'stagger', 'hurt', 'wreck', 'crate_break', 'pop', 'canopy', 'debris', 'log_hit', 'wire_cut', 'arc_hit']);

const FX_WHEN: Record<FxWhen, (c: FxCtx) => boolean> = {
  ground: (c) => c.g,
  air: (c) => !c.g,
  wet: (c) => c.wet,
  dry: (c) => !c.wet,
  strong: (c) => c.k > 0.5,
  big: (c) => c.big,
  bouncer: (c) => c.bouncer,
  notBouncer: (c) => !c.bouncer,
  first: (c) => c.first,
  stone: (c) => c.stone,
};

interface FxCtx {
  type: string;
  x: number;
  y: number;
  dir: number;
  face: number;
  g: boolean;
  sy: number;
  r: number;
  big: boolean;
  k: number;
  cause: string;
  surf: string;
  wet: boolean;
  stone: boolean;
  bouncer: boolean;
  first: boolean;
}
const PROP_KEY: Record<string, string> = { drum: 'prop.drum', crate: 'prop.crate', sandbags: 'prop.sandbags' };
const PICKUP_KEY: Record<string, string> = {
  mg: 'pickup.mg',
  shotgun: 'pickup.shotgun',
  launcher: 'pickup.launcher',
  arc: 'pickup.arc',
  grenades: 'pickup.grenades',
  heart: 'pickup.heart',
  medal: 'pickup.medal',
};

const DUST: Record<string, number> = { path: 0xe6d2ac, bank: 0xccc4b4, bridge: 0xb8986e, flagstone: 0xd4d0c8, grass: 0xccc49c, sand: 0xead0b8 };

const ALT: Record<string, [string, number][]> = {
  walk: [['run', -1], ['descend', -1]],
  run: [['walk', -1]],
  attack: [['shoot', -1], ['walk', -1]],
  shoot: [['attack', -1], ['walk', -1]],
  throw: [['attack', -1], ['walk', -1]],
  fire: [['walk', -1]],
  idle: [['walk', -3], ['run', -3], ['fire', -3], ['tied', -1], ['drive', -1]],
  hurt: [['walk', -3], ['run', -3], ['descend', -3], ['fire', -3]],
  bonk: [['death', -2]],
  stun: [['death', -2]],
  tumble: [['death', 2]],
  fall: [['walk', -3]],
  dazed: [['fire', -3], ['drive', -1]],
  descend: [['walk', -1]],
  wreck: [['death', -1], ['fire', -1]],
  mg: [['drive', -1]],
  freed: [['tied', -1]],
  run_up: [['idle_up', -1], ['run', -1]],
  idle_up: [['idle', -1]],
};

const ALT_V3: Record<string, string[]> = {
  aim: ['fire', 'shoot', 'idle'],
  spray: ['fire', 'shoot', 'walk'],
  spinup: ['idle', 'fire'],
  vent: ['hurt', 'idle'],
  hover: ['idle', 'descend'],
  drop: ['throw', 'fire', 'idle'],
  spin: ['tumble', 'death'],
};

const KIND_FALLBACK: Record<string, string> = {
  rusher: 'rifleman',
  shield: 'rifleman',
  grenadier: 'rifleman',
  para: 'rifleman',
  bazooka: 'rifleman',
  sniper: 'rifleman',
  flamer: 'rifleman',
  jetpack: 'rifleman',
  heavy: 'rifleman',
  gunner: 'rifleman',
};

const DESIGN_SPEED: Record<string, number> = {
  'rifleman.walk': 1.6,
  'grenadier.walk': 1.6,
  'rusher.run': 5.5,
  'shield.walk': 1.1,
  'captive.run': 4.6,
  'bazooka.walk': 1.4,
  'flamer.walk': 1.4,
  'heavy.walk': 0.8,
};

function strideOf(kind: string, name: string, a: Anim): number {
  const sp = DESIGN_SPEED[kind + '.' + name] ?? (name === 'run' ? 5 : 1.5);
  return Math.max(0.3, a.n * a.dur * sp);
}

const DEBUG_BOXES = typeof location !== 'undefined' && new URLSearchParams(location.search).get('debug') === '1';

interface Resolved {
  anim: Anim | null;
  frame: number;
  alt: boolean;
}

class ActorView {
  readonly root = new Container();
  readonly spr = new Sprite();
  readonly flash = new Sprite();
  readonly shadow: Sprite;
  readonly refl = new Sprite();
  readonly star = new Sprite();
  box: Graphics | null = null;
  label: Text | null = null;
  res: Resolved = { anim: null, frame: -1, alt: false };
  animName = '';
  kind = '';
  debris = false;
  thud = false;
  walkPh = 0;
  xT = 0;
  zapT = 0;

  constructor(parent: Container, shadows: Container, refl: Container, stars: Container, tex: Tex) {
    this.flash.blendMode = 'add';
    this.root.addChild(this.spr, this.flash);
    this.root.visible = false;
    parent.addChild(this.root);
    this.shadow = new Sprite(tex.shadow);
    this.shadow.anchor.set(0.5);
    this.shadow.visible = false;
    shadows.addChild(this.shadow);
    this.refl.visible = false;
    this.refl.tint = 0xa8c4e0;
    refl.addChild(this.refl);
    this.star.visible = false;
    stars.addChild(this.star);
  }

  hide(): void {
    this.root.visible = false;
    this.shadow.visible = false;
    this.refl.visible = false;
    this.star.visible = false;
  }
}

interface ShotView {
  s: Sprite;
  tr: Sprite;
  smokeT: number;
}

interface EShotView {
  s: Sprite;
  tr: Sprite;
  ring: Sprite;
  fill: Sprite;
  smokeT: number;
  dir: number;
}

interface PropView {
  s: Sprite;
  fl: Sprite;
  shadow: Sprite;
}

interface PickupView {
  s: Sprite;
  glow: Sprite;
  shadow: Sprite;
}

interface Glint {
  s: Sprite;
  t: number;
  life: number;
  x: number;
  y: number;
  owner: Enemy | null;
  ox: number;
  oy: number;
  st: string;
}

interface PendingDebris {
  active: boolean;
  t: number;
  x: number;
  y: number;
  dir: number;
  key: string;
}

export class GameView {
  readonly root = new Container();
  readonly parallax: Parallax;
  private readonly lane = new Container();
  private readonly reflLayer = new Container();
  private readonly platLayer = new Container();
  private readonly shadowLayer = new Container();
  private readonly propLayer = new Container();
  private readonly markerLayer = new Container();
  private readonly pickupLayer = new Container();
  private readonly actorLayer = new Container();
  private readonly heroLayer = new Container();
  private readonly starLayer = new Container();
  private readonly hintLayer = new Container();
  private readonly shotLayer = new Container();
  private readonly eshotLayer = new Container();
  private readonly glintLayer = new Container();
  private readonly decalLayer = new Container();
  readonly lightning: Lightning;
  readonly hazardView: HazardView;
  private readonly sightG = new Graphics();
  private readonly streak: Sprite;
  private streakT = 9;
  readonly vehicleView: VehicleView;
  private readonly zapLayer = new Container();
  private readonly zapSpr: Sprite[] = [];
  private frameNo = 0;
  private readonly decals: { s: Sprite; t: number }[] = [];
  private readonly ctx: FxCtx = { type: '', x: 0, y: 0, dir: 0, face: 1, g: false, sy: 0, r: 1, big: false, k: 0, cause: '', surf: '', wet: false, stone: false, bouncer: false, first: false };
  private lastB = 0;
  private readonly ambient: Ambient;
  private readonly fxd: Effects;
  private readonly geoView: GeoView;
  private readonly heroView: HeroView;
  private readonly popups = new Popups(14);
  private readonly weld = new Particles(48);
  private readonly screenFlash: Sprite;
  private readonly grade = new GradeFilter();
  private readonly castLayer = new Container();
  readonly standBack = new Container();
  readonly standCast = new Container();
  readonly chase: ChaseFx;
  private readonly backLane = new Container();
  private readonly cast = new CastFilter(CAST_INK);
  private readonly contourOn = typeof location === 'undefined' || new URLSearchParams(location.search).get('contour') !== '0';
  private readonly rimOn = typeof location === 'undefined' || new URLSearchParams(location.search).get('rim') !== '0';

  private world!: World;
  private L: ViewLayout = { w: 800, h: 450, ppu: 50, groundY: 360, portrait: false, res: 1, ui: 1, phone: false };
  private post = true;

  private readonly enemies: ActorView[] = [];
  private readonly captives: ActorView[] = [];
  private readonly posts: Sprite[] = [];
  private boss!: ActorView;
  private readonly flames: Sprite[] = [];
  private readonly commander = new Container();
  private readonly hatchCmd = new Container();
  private readonly cmdStars = new Sprite();
  private readonly hazards: Sprite[] = [];
  private readonly shots: ShotView[] = [];
  private readonly eshots: EShotView[] = [];
  private readonly props: PropView[] = [];
  private readonly pickups: PickupView[] = [];
  private readonly hints: Sprite[] = [];
  private readonly knots: { g: Container; pop: number; was: boolean }[] = [];
  private readonly glints: Glint[] = [];
  private readonly debrisQ: PendingDebris[] = [];
  private readonly bulbs: { x: number; base: number; s: Sprite; glow: Sprite; pole: Sprite; arm: Sprite; flag: Sprite; shadow: Sprite; st: number; t: number }[] = [];
  private readonly heroLight: Sprite;
  private readonly pose = emptyPose();
  private v2Hero = false;

  private trauma = 0;
  private kickX = 0;
  private kickY = 0;
  private kickVX = 0;
  private kickVY = 0;
  private kickAcc = 0;
  private alpha = 1;
  private readonly ip = (a: number, b: number): number => a + (b - a) * this.alpha;

  private readonly vehicleFx: VehicleFx = {
    smoke: (x, y) => this.fxd.smoke(x, y, 1, 0.45, 0xcfc8bc),
    spray: (x, y, _dir, k) => this.fxd.splashSmall(x, y, 0.5 + 0.5 * k),
    speedlines: (x, y, dir) => {
      const a = this.atlas.get('fx.speedlines');
      if (a) this.fxd.place(a, x, y, 'center', 1.4, 0, { flip: dir < 0 });
      else this.fxd.dustSlide(x, y, dir);
    },
  };
  private time = 0;
  private screenFlashA = 0;
  private screenFlashTint = 0xffffff;
  private motion: Motion = motionFor(0, reduceMotion.get());
  private slideDustT = 0;
  private bossSmokeT = 0;
  private aimHintT = -1;
  private readonly aimHint = new Sprite();
  private bossNod = 0;
  private readonly rakeG = new Graphics();
  private weldT = 0;
  private flashT = 9;
  private readonly rects: Rect[] = [];
  private readonly weldPos = { x: 0, y: 0 };
  private readonly cache = new Map<string, Resolved>();
  private readonly enemyBullet: Texture;
  private readonly enemyBulletPx: number;
  private readonly river = riverName();
  private readonly riverBack = riverBackName();
  private readonly riverBackTop = (() => {
    const d = this.riverBack ? BG[this.riverBack] : undefined;
    return d ? (Number.isFinite(d.base) ? d.base : WATER_Y) + d.units : 0;
  })();
  private backOn = false;
  private readonly water: WaterFx;
  private readonly look: Look;
  private gy = 360;
  private readonly riderXY: number[] = new Array(48).fill(0);
  readonly sea: SeaView;
  readonly storm: Storm;
  private shipTilt = 0;
  private shipPX = NaN;
  private shipPY = 0;
  private dawnNow = 0;
  private dawnTo = 0;
  private dawnRate = 0.25;
  private readonly gLift = [0, 0, 0];
  private readonly gGain = [1, 1, 1];
  private readonly bgCables: { zone: number; stream: boolean; from: number[]; to: number[]; sag: number }[] = [];

  constructor(
    private readonly level: LevelDef,
    private readonly atlas: Atlas,
    readonly tex: Tex,
    parallax: Parallax,
  ) {
    this.parallax = parallax;
    const self = this;
    this.geoView = new GeoView(atlas, level, tex.white);
    this.water = new WaterFx((level as { water?: { x0: number; x1: number }[] }).water ?? [], WATER_Y, 0, RIVER_FRONT_H);
    this.geoView.setBackdrop(
      (x, y) => parallax.backdropAt(x, y),
      (x, y) => parallax.playPlannedAt(x, y),
    );
    this.fxd = new Effects(atlas, tex, {
      surface: (x, y) => self.surface(x, y),
      dustColor: (x) => self.dustColor(x),
    }, 340, 48);
    this.heroView = new HeroView(atlas);
    this.lightning = new Lightning(atlas);
    this.hazardView = new HazardView(atlas, tex);
    this.vehicleView = new VehicleView(atlas, tex);
    this.chase = new ChaseFx(tex);
    this.ambient = new Ambient(atlas, tex.dot, level.zones.map((z) => z.id), { water: (level as { water?: { x0: number; x1: number }[] }).water ?? [], waterY: WATER_Y }, 90);
    this.ambient.on = new URLSearchParams(location.search).get('amb') !== '0';
    this.root.addChild(parallax.root);
    parallax.layer('mid').addChild(this.weld.add);
    this.root.addChild(this.lane);
    this.sea = new SeaView(level, parallax, tex.white);
    this.root.addChild(this.sea.over);
    this.storm = new Storm(atlas, tex, this.fxd, parallax, this.sea);
    this.storm.ground = (x) => {
      const s = this.world ? this.surface(x, 30) : 0;
      return Number.isFinite(s) && s > -3 ? s : NaN;
    };
    parallax.root.addChildAt(this.storm.far, parallax.root.getChildIndex(parallax.layer('play')));
    const cables = layoutExtra('cables');
    if (Array.isArray(cables)) {
      for (const c of cables as { zone?: string; stream?: boolean; from?: number[]; to?: number[]; sag?: number }[]) {
        const zone = level.zones.findIndex((z) => z.id === c?.zone);
        if (zone < 0 || !Array.isArray(c.from) || !Array.isArray(c.to)) continue;
        this.bgCables.push({ zone, stream: !!c.stream, from: c.from, to: c.to, sag: typeof c.sag === 'number' ? c.sag : 0.4 });
      }
    }
    this.root.addChild(parallax.fgRoot);
    this.root.addChild(this.storm.near);
    this.root.addChild(this.popups.root);
    this.screenFlash = new Sprite(tex.white);
    this.screenFlash.blendMode = 'add';
    this.screenFlash.visible = false;
    this.root.addChild(this.screenFlash);
    this.root.addChild(this.storm.flashSpr);
    this.look = new Look(level.zones.map((z) => z.id));

    const P = this.fxd.particles;
    const F = this.fxd.fx;
    this.backLane.addChild(this.geoView.back, this.water.back);
    parallax.riverSlot.addChild(this.backLane);
    this.lane.addChild(
      this.reflLayer,
      this.platLayer,
      this.geoView.supports,
      this.geoView.root,
      this.hazardView.back,
      this.vehicleView.back,
      this.geoView.front,
      this.water.front,
      this.decalLayer,
      this.storm.back,
      this.shadowLayer,
      this.chase.streaks,
      this.chase.dust,
      this.hazardView.root,
      this.vehicleView.root,
      this.standBack,
      this.propLayer,
      this.markerLayer,
      this.pickupLayer,
      P.back,
      F.back,
      this.ambient.root,
      this.castLayer,
      P.normal,
      F.normal,
      this.starLayer,
      this.shotLayer,
      P.add,
      F.add,
      this.lightning.root,
      this.storm.top,
      this.zapLayer,
      this.eshotLayer,
      this.hintLayer,
      this.glintLayer,
    );
    this.castLayer.addChild(this.vehicleView.crew, this.standCast, this.actorLayer, this.heroLayer);
    this.markerLayer.addChild(this.rakeG);
    this.aimHint.visible = false;
    this.aimHint.anchor.set(0.5);
    this.hintLayer.addChild(this.aimHint);
    this.castLayer.filters = [this.cast];
    this.root.filters = [this.grade];

    this.buildHatchCommander();
    this.boss = new ActorView(this.actorLayer, this.shadowLayer, this.reflLayer, this.starLayer, tex);
    for (let i = 0; i < 2; i++) {
      const f = new Sprite();
      f.visible = false;
      F.normal.addChild(f);
      this.flames.push(f);
    }
    for (let i = 0; i < 6; i++) {
      const s = new Sprite();
      s.visible = false;
      this.propLayer.addChild(s);
      this.hazards.push(s);
    }
    for (let i = 0; i < 48; i++) this.enemies.push(new ActorView(this.actorLayer, this.shadowLayer, this.reflLayer, this.starLayer, tex));
    for (let i = 0; i < level.captives.length; i++) {
      const p = new Sprite();
      p.visible = false;
      this.propLayer.addChild(p);
      this.posts.push(p);
      this.captives.push(new ActorView(this.actorLayer, this.shadowLayer, this.reflLayer, this.starLayer, tex));
    }
    this.buildCommander();
    this.heroLayer.addChild(this.heroView.root);
    F.normal.addChild(this.heroView.kickSpr);
    this.heroLight = new Sprite(tex.dot);
    this.heroLight.anchor.set(0.5);
    this.heroLight.blendMode = 'add';
    this.heroLight.tint = 0xffc070;
    this.heroLight.visible = false;
    P.add.addChild(this.heroLight);
    F.add.addChild(this.heroView.flashSpr);
    this.heroShadow = new Sprite(tex.shadow);
    this.heroShadow.anchor.set(0.5);
    this.shadowLayer.addChild(this.heroShadow);

    for (let i = 0; i < 120; i++) {
      const tr = new Sprite(tex.streak);
      tr.blendMode = 'add';
      tr.anchor.set(1, 0.5);
      tr.visible = false;
      const s = new Sprite();
      s.visible = false;
      this.shotLayer.addChild(tr, s);
      this.shots.push({ s, tr, smokeT: 0 });
    }
    this.enemyBullet = atlas.get('proj.enemy_bullet')?.frames[0] ?? tex.orb;
    this.enemyBulletPx = this.enemyBullet.width || 64;
    for (let i = 0; i < 64; i++) {
      const ring = new Sprite(tex.ring);
      ring.anchor.set(0.5);
      ring.tint = 0xff4f5e;
      ring.visible = false;
      const fill = new Sprite(tex.disc);
      fill.anchor.set(0.5);
      fill.tint = 0xff4f5e;
      fill.visible = false;
      this.markerLayer.addChild(fill, ring);
      const tr = new Sprite(tex.streak);
      tr.blendMode = 'add';
      tr.anchor.set(1, 0.5);
      tr.tint = 0xff6a70;
      tr.visible = false;
      const s = new Sprite();
      s.anchor.set(0.5);
      s.visible = false;
      this.eshotLayer.addChild(tr, s);
      this.eshots.push({ s, tr, ring, fill, smokeT: 0, dir: 1 });
    }
    this.eshotLayer.addChild(this.sightG);
    this.streak = new Sprite(tex.streak);
    this.streak.blendMode = 'add';
    this.streak.anchor.set(0, 0.5);
    this.streak.visible = false;
    this.eshotLayer.addChild(this.streak);
    for (let i = 0; i < 24; i++) {
      const shadow = new Sprite(tex.shadow);
      shadow.anchor.set(0.5);
      shadow.visible = false;
      this.shadowLayer.addChild(shadow);
      const glow = new Sprite(tex.dot);
      glow.anchor.set(0.5);
      glow.blendMode = 'add';
      glow.tint = 0xffe0a0;
      glow.visible = false;
      const s = new Sprite();
      s.visible = false;
      this.pickupLayer.addChild(glow, s);
      this.pickups.push({ s, glow, shadow });
    }
    for (let i = 0; i < 8; i++) {
      const s = new Sprite();
      s.visible = false;
      this.hintLayer.addChild(s);
      this.hints.push(s);
    }
    for (let i = 0; i < 16; i++) {
      const s = new Sprite(tex.star);
      s.anchor.set(0.5);
      s.blendMode = 'add';
      s.visible = false;
      this.glintLayer.addChild(s);
      this.glints.push({ s, t: 0, life: 0, x: 0, y: 0, owner: null, ox: 0, oy: 0, st: '' });
    }
    for (let i = 0; i < 16; i++) this.debrisQ.push({ active: false, t: 0, x: 0, y: 0, dir: 1, key: '' });
    for (let i = 0; i < 64; i++) this.rects.push({ x0: 0, y0: 0, x1: 0, y1: 0 });
    this.buildStatic();
    this.l3 = level.id === 'l3' ? new L3View({ level, atlas, tex, fx: this.fxd, parallax, geo: this.geoView, storm: this.storm, sea: this.sea, lane: this.lane, below: this.decalLayer, shadows: this.shadowLayer, back: this.standBack, cast: this.standCast, above: this.eshotLayer, hero: this.heroView.root, heroShadow: this.heroShadow, shots: this.shots, eshots: this.eshots, actors: this.enemies, surface: (x, y) => this.surface(x, y), strike: (x, y, warn, live) => this.strike(x, y, warn, live), flash: (k) => this.flash(k), bolt: (k) => this.bolt(k), tilt: (d, px, py) => this.setShipTilt(d, px, py), dawn: (t, s) => this.setDawn(t, s), shake: (t) => this.shake(t) }) : null;
    this.l2 = level.id === 'l2' ? new L2View({ atlas, tex, parallax, fx: this.fxd, chase: this.chase, geo: this.geoView, lane: this.lane, castLayer: this.castLayer, actorLayer: this.actorLayer, heroLayer: this.heroLayer, shadowLayer: this.shadowLayer, hazardRoot: this.hazardView.root, eshots: this.eshots, shake: (t) => this.shake(t) }) : null;
  }

  private readonly l2: L2View | null;
  private readonly l3: L3View | null;
  private readonly heroShadow: Sprite;

  private enemyExtras(v: ActorView, e: Enemy, an: Anim | null, res: { frame: number }, ex: number, ey: number, fxDt: number): void {
    const ek = e.ek as string;
    if (ek !== 'sniper' && ek !== 'flamer' && ek !== 'jetpack' && ek !== 'heavy') return;
    const E = e as Enemy & { sight?: number; sightX?: number; sightY?: number; spray?: number; aimAng?: number; vent?: boolean };
    const fi = an ? (res.frame >= 0 ? Math.min(res.frame, an.n - 1) : frameIndex(an, e.animT, e.windup)) : 0;
    const face = e.face < 0 ? -1 : 1;
    const at = (p: number[] | null | undefined, dx: number, dy: number): [number, number] => (p ? [ex + p[0] * face, ey + p[1]] : [ex + dx * face, ey + dy]);
    v.xT -= fxDt;
    if (ek === 'sniper') {
      if (!E.sight) return;
      const aim = an && (an.muzzleF || an.muzzles) ? an : (this.atlas.get('sniper.aim') ?? null);
      const m = aim ? muzzleAt(aim, Math.min(fi, aim.n - 1)) : null;
      const [x0, y0] = at(m, 0.8, 0.8);
      const x1 = E.sightX ?? x0 + face * 12;
      const y1 = E.sightY ?? y0;
      const locked = E.sight === 2;
      const on = !locked || Math.floor(this.time * 16) % 2 === 0;
      if (!on) return;
      this.sightG.moveTo(x0, -y0).lineTo(x1, -y1).stroke({ width: locked ? 0.035 : 0.025, color: 0xff3030, alpha: locked ? 0.95 : 0.5 });
      this.sightG.circle(x1, -y1, locked ? 0.09 : 0.065).fill({ color: 0xff4040, alpha: locked ? 0.95 : 0.7 });
      return;
    }
    if (ek === 'flamer') {
      const F = e as Enemy & { tank?: boolean; firebomb?: boolean };
      if ((e.state === 'stun' && F.tank) || (e.state === 'tumble' && F.firebomb)) {
        const bomb = e.state === 'tumble';
        if (bomb && v.xT > 0.03) v.xT = 0;
        if (v.xT > 0) return;
        v.xT = bomb ? 0.03 : 0.11;
        const tx = bomb ? ex : ex - face * 0.28;
        const ty = bomb ? ey + 0.45 : ey + 1.1;
        const puff = this.atlas.get('fx.flame_puff');
        const p = this.fxd.particles.get(puff ? puff.frames[(Math.random() * puff.n) | 0] : this.tex.puff, false);
        p.x = tx + (Math.random() - 0.5) * 0.1;
        p.y = ty;
        p.vx = -face * 0.3 + (Math.random() - 0.5) * 0.4;
        p.vy = bomb ? 0.9 + Math.random() * 0.5 : 0.5 + Math.random() * 0.4;
        p.life = bomb ? 0.35 : 0.3;
        p.s0 = bomb ? 0.3 : 0.12;
        p.s1 = bomb ? 0.55 : 0.26;
        p.a0 = 1;
        p.a1 = 0;
        p.vr = (Math.random() - 0.5) * 5;
        if (!puff) p.s.tint = 0xffa040;
        if (bomb) this.fxd.smoke(tx, ty, 1, 0.3, 0x8a8078);
        return;
      }
      const len = E.spray ?? 0;
      if (len <= 0.05) return;
      const m = an ? muzzleAt(an, fi) : null;
      const [nx, ny] = at(m, 0.7, 0.7);
      const ang = E.aimAng ?? 0;
      const dx = Math.cos(ang) * face;
      const dy = Math.sin(ang);
      const puff = this.atlas.get('fx.flame_puff');
      if (v.xT <= 0) {
        v.xT = 0.016;
        const k = len / FLAMER.len;
        const r0 = FLAMER.coneY0;
        const r1 = r0 + (FLAMER.coneY1 - r0) * k;
        for (let j = 0; j < 3; j++) {
          const tex = puff ? puff.frames[(Math.random() * puff.n) | 0] : this.tex.puff;
          const p = this.fxd.particles.get(tex, false);
          const life = 0.26 + Math.random() * 0.06;
          const sp = len / life;
          const off = ((Math.random() * 2 - 1) * r1 * 0.3) / Math.max(0.2, len);
          const pre = Math.random() * 0.016;
          p.vx = (dx - dy * off * face) * sp + e.vx;
          p.vy = (dy + dx * off * face) * sp + 0.25;
          p.x = nx + p.vx * pre;
          p.y = ny + p.vy * pre;
          p.life = life;
          p.s0 = r0 * 2;
          p.s1 = r1 * 2 * 1.1;
          p.a0 = 1;
          p.a1 = 0.4;
          p.vr = (Math.random() - 0.5) * 6;
          if (!puff) p.s.tint = 0xffa040;
        }
        if (Math.random() < 0.3) this.fxd.light(nx + dx * len * 0.5, ny + dy * len * 0.5, 1 + k * 1.4, 0xffa050, 0.5);
      }
      return;
    }
    if (ek === 'jetpack') {
      if (e.anim === 'death') return;
      if (e.anim === 'spin') {
        if (v.xT > 0) return;
        v.xT = 0.035;
        this.fxd.puff(ex + (Math.random() - 0.5) * 0.2, ey + 0.55 + (Math.random() - 0.5) * 0.2, 0.42, 0x8a8480, 0.6);
        if (Math.random() < 0.35) this.fxd.sparks(ex, ey + 0.55, 0, 1, 0xffc060);
        return;
      }
      if (v.xT > 0) return;
      v.xT = 0.05;
      const jets = an ? an.meta.jetF ?? an.meta.jet : null;
      const pair = Array.isArray(jets) && Array.isArray((jets as unknown[])[0]) && Array.isArray(((jets as unknown[])[0] as unknown[])[0]) ? (jets as number[][][])[Math.min(fi, (jets as unknown[]).length - 1)] : (jets as number[][] | null);
      for (const j of pair ?? [[-0.5, 0.5], [-0.3, 0.5]]) {
        const [jx, jy] = at(j, -0.4, 0.5);
        const p = this.fxd.particles.get(this.tex.puff, false, true);
        p.x = jx + (Math.random() - 0.5) * 0.06;
        p.y = jy - 0.05;
        p.vx = (Math.random() - 0.5) * 0.6;
        p.vy = -2.6 - Math.random();
        p.drag = 2;
        p.life = 0.32;
        p.s0 = 0.12;
        p.s1 = 0.42;
        p.a0 = 0.32;
        p.a1 = 0;
        p.s.tint = 0xe8e0d4;
        const q = this.fxd.particles.get(this.tex.puff, true);
        q.x = jx + Math.sin(this.time * 37 + jx * 9) * 0.025;
        q.y = jy - 0.08;
        q.vx = Math.sin(this.time * 23 + jy) * 0.25;
        q.vy = -1.6;
        q.life = 0.16;
        q.s0 = 0.1;
        q.s1 = 0.17;
        q.a0 = 0.2 + 0.06 * Math.sin(this.time * 41);
        q.a1 = 0;
        q.stretch = 0.3;
        q.s.tint = 0xfff0dc;
      }
      return;
    }
    if (!E.vent || v.xT > 0) return;
    v.xT = 0.42;
    const va = an?.meta.ventF ?? an?.meta.vent;
    const vp = Array.isArray(va) && Array.isArray((va as unknown[])[0]) ? (va as number[][])[Math.min(fi, (va as unknown[]).length - 1)] : (va as number[] | undefined);
    const [sx2, sy2] = at(vp, 0.88, 0.23);
    const steam = this.atlas.get('fx.steam_vent');
    if (steam) this.fxd.place(steam, sx2, sy2, 'bottom', 1.1, 0, { back: true });
    else this.fxd.smokePuffs(sx2, sy2, 2, 0.4);
  }

  private drawV3Round(v: EShotView, s: World['eshots'][number], x: number, y: number, i: number, fxDt: number): void {
    const ek = s.kind as string;
    const key = ek === 'rocket' ? 'proj.rocket' : ek === 'bomblet' ? 'proj.bomblet' : 'proj.shell_fall';
    const an = this.atlas.get(key) ?? this.atlas.get('proj.cannon_shell');
    let ang = Math.atan2(-s.vy, s.vx);
    if (an) {
      v.s.texture = an.frames[0];
      v.s.anchor.set(an.ax[0], an.ay[0]);
      v.s.scale.set(an.scale);
      v.s.tint = 0xffffff;
    } else {
      v.s.texture = this.tex.orb;
      v.s.anchor.set(0.5);
      v.s.scale.set((ek === 'bomblet' ? 0.25 : 0.4) / 64);
      v.s.tint = 0x3a3430;
    }
    if (ek === 'rocket') {
      if (!s.dud && Math.abs(s.vx) > 0.01) v.dir = s.vx > 0 ? 1 : -1;
      if (s.dud) {
        const tilt = Math.max(-0.15, Math.min(0.45, -s.vy * 0.12 + 0.05));
        ang = v.dir > 0 ? tilt : Math.PI - tilt;
      }
      if (Math.cos(ang) < 0) v.s.scale.y *= -1;
    }
    v.s.rotation = ek === 'bomblet' ? Math.sin(this.time * 9 + i) * 0.3 : ang;
    v.tr.visible = false;
    v.ring.visible = false;
    v.fill.visible = false;
    if (ek === 'rocket' && s.dud) {
      const gy = this.surface(x, y);
      const half = an ? an.maxH * 0.45 : 0.15;
      if (Number.isFinite(gy) && y - gy < half && y - gy > -0.3) v.s.y = -(gy + half);
      v.smokeT -= fxDt;
      if (v.smokeT <= 0) {
        v.smokeT = 0.07;
        this.fxd.puff(x - Math.cos(-ang) * 0.4, y - Math.sin(-ang) * 0.4, 0.16, 0xcfc8bc, 0.45);
      }
    } else if (ek === 'rocket') {
      const fl = this.atlas.get('fx.rocket_flame');
      const bx = x - Math.cos(-ang) * 0.42;
      const by = y - Math.sin(-ang) * 0.42;
      if (fl) {
        const f = Math.floor(this.time / fl.dur) % fl.n;
        v.tr.texture = fl.frames[f];
        v.tr.anchor.set(fl.ax[f], fl.ay[f]);
        v.tr.scale.set(fl.scale * 0.85);
        v.tr.tint = 0xffffff;
        v.tr.blendMode = 'normal';
        v.tr.alpha = 1;
        v.tr.rotation = ang + Math.PI;
        v.tr.x = bx;
        v.tr.y = -by;
        v.tr.visible = true;
      }
      v.smokeT -= fxDt;
      if (v.smokeT <= 0) {
        v.smokeT = 0.03;
        const tx = bx - Math.cos(-ang) * 0.25;
        const ty = by - Math.sin(-ang) * 0.25;
        const tp = this.atlas.get('fx.trail_puff');
        if (tp) this.fxd.place(tp, tx, ty, 'center', 0.2, 0, { back: true });
        else this.fxd.puff(tx, ty, 0.18, 0xd8d0c8, 0.5);
      }
    } else if (ek === 'bomblet') {
      const mx = s.mark || s.tx || x;
      const gy = s.mark && Number.isFinite(s.ty) ? s.ty : this.surface(mx, y);
      const r = s.radius || 1.2;
      const k = Math.max(0.15, Math.min(1, 1 - (y - gy) / 6));
      const pm = 1 + Math.sin(this.time * (10 + k * 14)) * 0.08;
      v.ring.visible = true;
      v.ring.x = mx;
      v.ring.y = -gy - 0.03;
      v.ring.width = r * 2 * pm;
      v.ring.height = r * 0.5 * pm;
      v.ring.alpha = 0.75;
      v.fill.visible = true;
      v.fill.x = mx;
      v.fill.y = -gy - 0.03;
      v.fill.width = r * 2 * k;
      v.fill.height = r * 0.5 * k;
      v.fill.alpha = 0.3 + k * 0.25;
    } else {
      v.smokeT -= fxDt;
      if (v.smokeT <= 0) {
        v.smokeT = 0.06;
        this.fxd.puff(x - Math.cos(-ang) * 0.4, y - Math.sin(-ang) * 0.4, 0.22, 0xd8d0c8, 0.35);
      }
    }
  }

  private resolve(kind: string, name: string): Resolved {
    const key = kind + '.' + name;
    let r = this.cache.get(key);
    if (r) return r;
    const kinds = [kind];
    for (let k = KIND_FALLBACK[kind]; k && !kinds.includes(k); k = KIND_FALLBACK[k]) kinds.push(k);
    r = { anim: null, frame: -1, alt: false };
    const names = [name, ...(ALT_V3[name] ?? [])];
    outer: for (const kd of kinds) {
      for (const n of names) {
        const a = this.atlas.get(kd + '.' + n);
        if (a) {
          r = { anim: a, frame: -1, alt: n !== name };
          break outer;
        }
      }
      for (const n of names) {
        for (const [alt, fr] of ALT[n] ?? []) {
          const a = this.atlas.get(kd + '.' + alt);
          if (a) {
            r = { anim: a, frame: fr, alt: true };
            break outer;
          }
        }
      }
    }
    this.cache.set(key, r);
    return r;
  }

  private drawCmd(g: Graphics): void {
    g.rect(-0.16, -0.5, 0.12, 0.5).fill(0x3a2a22);
    g.rect(0.04, -0.5, 0.12, 0.5).fill(0x3a2a22);
    g.roundRect(-0.26, -1.1, 0.52, 0.66, 0.08).fill(ARMY_BLUE).stroke({ width: 0.04, color: INDIGO });
    g.rect(-0.26, -0.82, 0.52, 0.06).fill(0xe8dcc0);
    g.circle(0, -1.3, 0.21).fill(0xe2a888).stroke({ width: 0.04, color: INDIGO });
    g.ellipse(-0.02, -1.23, 0.17, 0.055).fill(0x3a2418);
    g.circle(-0.08, -1.36, 0.06).fill({ color: 0x1e1a1a, alpha: 0.55 });
    g.circle(0.1, -1.28, 0.05).fill({ color: 0x1e1a1a, alpha: 0.45 });
    g.roundRect(-0.25, -1.6, 0.5, 0.17, 0.04).fill(ARMY_BLUE).stroke({ width: 0.035, color: INDIGO });
    g.rect(-0.3, -1.46, 0.6, 0.05).fill(0x2a1a14);
  }

  private buildCommander(): void {
    const g = new Graphics();
    this.drawCmd(g);
    this.commander.addChild(g);
    this.commander.visible = false;
    this.actorLayer.addChild(this.commander);
    this.cmdStars.visible = false;
    this.fxd.fx.normal.addChild(this.cmdStars);
  }

  private buildHatchCommander(): void {
    const g = new Graphics();
    this.drawCmd(g);
    this.hatchCmd.addChild(g);
    this.hatchCmd.visible = false;
    this.actorLayer.addChild(this.hatchCmd);
  }

  private buildStatic(): void {
    const lv = this.level;
    for (let i = 1; i < lv.checkpoints.length; i++) {
      const x = lv.checkpoints[i];
      if (lv.rides?.some((r) => r.kind === 'plane' && x > r.x0 && x < r.x1)) continue;
      const foot = this.geoView.surface(x, 30, null);
      const base = foot > -1 ? foot : 0;
      const pole = new Sprite(this.tex.white);
      pole.tint = 0x35262a;
      pole.anchor.set(0.5, 1);
      pole.x = x;
      pole.y = -base;
      pole.width = 0.09;
      pole.height = 2.5;
      const arm = new Sprite(this.tex.white);
      arm.tint = 0x35262a;
      arm.anchor.set(0, 0.5);
      arm.x = x;
      arm.y = -base - 2.45;
      arm.width = 0.35;
      arm.height = 0.07;
      const s = new Sprite(this.tex.bulb);
      s.anchor.set(0.5, 0.2);
      s.x = x + 0.33;
      s.y = -base - 2.45;
      s.width = s.height = 0.3;
      const glow = new Sprite(this.tex.dot);
      glow.anchor.set(0.5);
      glow.blendMode = 'add';
      glow.tint = 0xffd890;
      glow.x = x + 0.33;
      glow.y = -base - 2.35;
      glow.width = glow.height = 1.6;
      glow.visible = false;
      this.platLayer.addChild(pole, arm, s);
      this.fxd.particles.add.addChild(glow);
      const flag = new Sprite();
      flag.visible = false;
      flag.x = x;
      flag.y = -base;
      const shadow = new Sprite(this.tex.shadow);
      shadow.anchor.set(0.5);
      shadow.visible = false;
      this.propLayer.addChild(flag);
      this.shadowLayer.addChild(shadow);
      this.bulbs.push({ x, base, s, glow, pole, arm, flag, shadow, st: 0, t: 0 });
    }
    for (let i = 0; i < 40; i++) {
      const s = new Sprite();
      s.visible = false;
      const fl = new Sprite();
      fl.blendMode = 'add';
      fl.visible = false;
      const shadow = new Sprite(this.tex.shadow);
      shadow.anchor.set(0.5);
      shadow.visible = false;
      this.shadowLayer.addChild(shadow);
      this.propLayer.addChild(s, fl);
      this.props.push({ s, fl, shadow });
    }
  }

  setWorld(w: World): void {
    this.world = w;
    for (const bl of this.bulbs) {
      bl.st = w.checkpoint >= bl.x - 0.01 ? 2 : 0;
      bl.t = 0;
    }
    this.fxd.clear();
    this.weld.clear();
    this.popups.clear();
    this.heroView.reset();
    this.v2Hero = false;
    for (const d of this.debrisQ) d.active = false;
    for (const d of this.decals) {
      d.t = -1;
      d.s.visible = false;
    }
    for (const g of this.glints) {
      g.life = 0;
      g.s.visible = false;
    }
    this.lightning.clear();
    this.hazardView.clear();
    this.vehicleView.clear();
    this.aimHintT = -1;
    this.aimHint.visible = false;
    this.trauma = 0;
    this.kickX = this.kickY = this.kickVX = this.kickVY = this.kickAcc = 0;
    this.flashT = 9;
    this.screenFlashA = 0;
    this.storm.clear();
  }

  setLayout(L: ViewLayout): void {
    this.L = L;
    const half = this.parallax.isHalf;
    this.fxd.particles.limit = L.phone ? 260 : 340;
    this.storm.setPhone(L.phone);
    this.ambient.cap = L.phone ? (half ? 22 : 45) : 90;
    const k = L.ppu / RIM_REF_PPU;
    this.cast.setThickness(Math.max(0.75, Math.min(1.75, CONTOUR_PX * k)), Math.max(1, Math.min(2.5, RIM_PX * k)), this.contourOn ? CONTOUR_A : 0);
    this.root.filterArea = new Rectangle(0, 0, L.w, L.h);
    this.motion = motionFor(L.ppu, reduceMotion.get());
    this.parallax.fgRoot.alpha = this.motion.fg;
    this.parallax.fgRoot.visible = this.motion.fg > 0;
  }

  destroy(): void {
    this.l2?.destroy();
    this.l3?.destroy();
    this.water.release();
    this.root.filters = null;
    this.castLayer.filters = null;
    this.root.destroy({ children: true, context: true });
    this.sea.destroy();
    this.storm.destroy();
    this.water.destroy();
    this.geoView.destroy();
    releasePieces();
    this.grade.destroy();
    this.cast.destroy();
    this.cache.clear();
  }

  setPost(on: boolean): void {
    this.post = on;
    this.root.filters = on ? [this.grade] : null;
  }

  shake(t: number): void {
    if (Number.isFinite(t)) this.trauma = Math.max(0, Math.min(1, this.trauma + t));
  }

  flash(strength = 1): void {
    if (Number.isFinite(strength)) this.storm.flash(strength * this.motion.storm);
  }

  bolt(strength = 1, at = NaN): void {
    if (Number.isFinite(strength)) this.storm.bolt(strength * this.motion.storm, at);
  }

  strike(x: number, y: number, warn = 1, live = 1.5): void {
    if (Number.isFinite(x) && Number.isFinite(y)) this.storm.strike(x, y, warn, live);
  }

  setShipTilt(deg: number, px = NaN, py = 0): void {
    this.shipTilt = Number.isFinite(deg) ? (Math.max(-15, Math.min(15, deg)) * Math.PI) / 180 : 0;
    this.shipPX = px;
    this.shipPY = Number.isFinite(py) ? py : 0;
  }

  setDawn(t: number, seconds = 4): void {
    this.dawnTo = Math.max(0, Math.min(1, Number.isFinite(t) ? t : 0));
    this.dawnRate = seconds > 0 ? 1 / seconds : 1e6;
  }

  get liveParticles(): { fx: number; rain: number } {
    return { fx: this.fxd.particles.live, rain: this.storm.live };
  }

  kick(dx: number, dy: number): void {
    if (!Number.isFinite(dx) || !Number.isFinite(dy)) return;
    this.kickVX = Math.max(-60, Math.min(60, this.kickVX + dx * 30));
    this.kickVY = Math.max(-60, Math.min(60, this.kickVY + dy * 30));
  }

  private live(): GeoLive[] | null {
    const g = (this.world as unknown as { geo?: unknown }).geo;
    return Array.isArray(g) ? (g as GeoLive[]) : null;
  }

  surface(x: number, y: number): number {
    return this.geoView.surface(x, y, this.world ? this.live() : null);
  }

  private dustColor(x: number): number {
    for (const g of this.level.ground) if (x >= g.x0 && x < g.x1) return DUST[g.kind] ?? 0xe0c8a8;
    return 0xe0c8a8;
  }

  private isWet(x: number): boolean {
    for (const r of this.level.wet) if (x >= r[0] && x <= r[1]) return true;
    return false;
  }

  handle(e: GameEvent): void {
    const c = this.fxCtx(e);
    const pre = this.preFx[e.type];
    if (pre) pre(e, c);
    const row = fxRow(e.type, c.cause, c.surf);
    if (row) this.runRow(row, c, 0);
  }

  private fxCtx(e: GameEvent): FxCtx {
    const c = this.ctx;
    const ev = e as GameEvent & { cause?: unknown; surf?: unknown };
    c.type = e.type;
    c.x = e.x;
    c.y = e.y;
    c.face = this.world.hero.face < 0 ? -1 : 1;
    c.dir = DIR_EVENTS.has(e.type) ? (e.a < 0 ? -1 : e.a > 0 ? 1 : 0) : 0;
    c.r = 1;
    c.big = false;
    c.k = 0;
    c.first = false;
    c.bouncer = false;
    c.cause = typeof ev.cause === 'string' ? ev.cause : '';
    c.surf = typeof ev.surf === 'string' ? ev.surf : '';
    c.wet = this.isWet(e.x);
    if (e.type === 'explode') {
      c.r = e.a > 0 ? e.a : 1.5;
      c.big = e.b > 0;
      if (e.g === 1) {
        c.g = true;
        c.sy = e.sy;
      } else {
        const s = this.surface(e.x, e.y + 0.3);
        const reach = c.cause === 'air' ? 0.35 : Math.max(0.35, Math.min(1.2, c.r * 0.5));
        c.g = e.y - s < reach;
        c.sy = c.g ? s : e.y;
      }
    } else {
      const s = this.surface(e.x, e.y + 0.3);
      c.sy = Number.isFinite(s) ? s : e.y;
      c.g = e.y - c.sy < 0.35;
    }
    if (!c.surf && c.sy < -0.05 && this.overWater(e.x) && e.y < 0.6) c.surf = 'water';
    c.stone = c.surf === 'stone' || this.groundKind(e.x) === 'flagstone';
    if (e.type === 'debris') c.cause = e.s;
    else if (e.type === 'hit' && e.s === 'boss_mg') c.cause = 'boss_mg';
    else if (e.type === 'veh_arrive') c.cause = e.s;
    else if (e.type === 'land') {
      c.k = Math.min(1, Math.abs(e.a) / 14);
      if (c.k > 0.5) c.cause = 'strong';
    } else if (e.type === 'crumble' && e.a > 0) c.cause = 'big';
    else if (e.type === 'bounce') {
      c.bouncer = this.geoView.pieceAt(e.x, e.y, 'bouncer', this.live()) >= 0;
      if (c.bouncer) c.cause = 'bouncer';
    } else if (e.type === 'roll' || e.type === 'boot') {
      c.first = e.type === 'roll' || e.a === 0;
      this.slideDustT = 0;
    } else if (e.type === 'dive_land') c.k = 1;
    else if (e.type === 'splash' && !(e.a > 0)) c.cause = 'small';
    return c;
  }

  private fxWhen(w: FxWhen, c: FxCtx): boolean {
    return FX_WHEN[w](c);
  }

  private runRow(row: FxRecipe, c: FxCtx, depth: number): void {
    if (row.fx) for (const st of row.fx) this.runStep(st, c);
    if (row.decal && c.g) this.addDecal(row.decal, c);
    if (row.shake !== undefined) {
      const s = row.shake === 'explosion' ? (c.big ? FEEL.shakeBig : FEEL.shakeExplosion) : row.shake === 'big' ? (c.type === 'hurt' ? FEEL.shakeHurt : FEEL.shakeBossStep) : row.shake;
      this.shake(s);
    }
    if (row.kick) this.kick(row.kick[0] * c.face, row.kick[1]);
    if (row.flash && (!row.flashWhen || this.fxWhen(row.flashWhen, c))) this.flashScreen(row.flash[0], row.flash[1]);
    if (row.also && depth < 3) {
      const more = FX_TABLE[row.also];
      if (more) this.runRow(more, c, depth + 1);
    }
  }

  private runStep(st: FxStep, c: FxCtx): void {
    if (st.when && !this.fxWhen(st.when, c)) return;
    const F = this.fxd;
    const side = st.flip === 'face' ? c.face : c.dir || 1;
    const x = c.x + (st.dx ?? 0) * side;
    let y = st.at === 'surface' ? c.sy : st.at === 'water' ? WATER_Y : c.y;
    y += st.dy ?? 0;
    let a: Anim | null = null;
    if (st.k) for (const k of st.k) if ((a = F.get(k))) break;
    if (a) {
      const width = st.perR ? st.perR * c.r : st.w ?? 0;
      let flip = false;
      let rot = 0;
      if (st.flip === 'random') flip = Math.random() < 0.5;
      else if (st.flip === 'face') flip = c.face > 0;
      else if (st.flip === 'away' || st.flip === 'awayInv') {
        if (c.g && c.y - c.sy < 0.12) rot = st.flip === 'away' ? -Math.PI / 2 : Math.PI / 2;
        else flip = st.flip === 'away' ? c.dir < 0 : c.dir > 0;
      }
      const want = st.at === 'surface' || st.at === 'water' ? 'bottom' : 'center';
      F.place(a, x, y, want, width, 0, { flip, rot, additive: st.additive, back: st.back, delay: st.delay, start: st.start, life: st.life, fade: st.life ? 0.4 : undefined });
      if (st.glow) {
        const g = st.glow;
        const p = F.particles.get(this.tex.dot, true);
        p.x = x;
        p.y = y + (want === 'bottom' ? g[0] * 0.25 : 0);
        p.life = g[3] + 0.1;
        p.s0 = g[0];
        p.s1 = g[0] * 1.15;
        p.a0 = g[2];
        p.a1 = 0;
        p.s.tint = g[1];
      }
    } else if (st.v2) this.v2Fx[st.v2](st, x, y, c);
  }

  private readonly v2Fx: Record<V2Fx, (st: FxStep, x: number, y: number, c: FxCtx) => void> = {
    explosion: (_st, _x, _y, c) => this.fxd.explosion(c.x, c.y, c.r, c.g ? 1 : 0, c.sy, c.big),
    hit: (_st, x, y, c) => this.fxd.hit(x, y, c.dir, this.lastB),
    spark: (_st, x, y, c) => {
      const s = this.fxd.get('fx.spark');
      if (s) this.fxd.place(s, x, y, 'center', 0, 0, { flip: c.dir < 0, additive: true, fade: 0 });
    },
    sparks: (st, x, y, c) => this.fxd.sparks(x, y, c.dir, st.n ?? 4, st.tint ?? 0xffe090),
    chips: (st, x, y, c) => this.fxd.chips(x, y, c.dir, st.n ?? 5, st.tint ?? 0xa87a48),
    planks: (st, x, y, c) => this.fxd.planks(x, y, c.dir, st.n ?? 4),
    panels: (st, x, y) => this.fxd.panels(x, y, st.n ?? 4),
    dust: (st, x, y) => this.fxd.dust(x, y, st.n ?? 3, st.s ?? 0.5),
    smokePuffs: (st, x, y) => this.fxd.smokePuffs(x, y, st.n ?? 3, st.s ?? 0.6),
    splashBig: (_st, x) => this.fxd.splashBig(x, WATER_Y),
    splashSmall: (st, x, y, c) => this.fxd.splashSmall(x, y, st.s ?? 0.9 + c.k * 0.5),
    dustLand: (st, x, y, c) => this.fxd.dustLand(x, y, st.s ?? c.k),
    dustSlide: (_st, x, y, c) => this.fxd.dustSlide(x, y, c.face),
    kickTrail: (_st, x, y, c) => this.fxd.kickTrail(x, y, c.face),
    bonk: (_st, x, y) => this.fxd.bonk(x, y),
    stars: (st, x, y) => this.fxd.starsAt(x, y, st.s ?? 1),
    ring: (st, x, y) => this.fxd.ringAt(x, y, st.tint ?? 0xfff0c0, st.s ?? 1.4),
    punt: (_st, x, y, c) => this.fxd.punt(x, y, c.face),
    pop: (_st, x, y, c) => this.fxd.pop(x, y, c.dir < 0 ? -1 : 1),
    light: (st, x, y) => this.fxd.light(x, y, st.s ?? 2, st.tint ?? 0xffb070, 0.6),
    canopy: (_st, x, y, c) => void this.fxd.fx.play('fx.canopy', x, y, 1, 0, c.dir < 0),
  };

  private readonly preFx: Record<string, (e: GameEvent, c: FxCtx) => void> = {
    shot: (e) => {
      const hv = this.heroView;
      const F = this.fxd;
      hv.shot(e.s);
      this.vehicleView.heroShot();
      this.flashT = 0;
      this.shake(e.b);
      if (e.s === 'launcher') F.smokePuffs(hv.hasMuzzle ? hv.muzzle.x : e.x, hv.hasMuzzle ? hv.muzzle.y : e.y, 2, 0.4);
      else if (e.s !== 'arc') F.casing(hv.breech.x, hv.breech.y, this.world.hero.face, e.s);
    },
    eshot: (e) => {
      const big = e.s === 'nest' || e.s === 'boss_mg' || e.s === 'tracer';
      const vm = e.s === 'tracer' ? this.vehicleView.muzzleNear(e.x, e.y) : null;
      const m = vm ?? this.drawnMuzzle(e.x, e.y, e.s === 'boss_mg');
      const left = e.s === 'tracer' ? Math.cos(e.a) < 0 : e.a < 0;
      this.fxd.enemyMuzzle(m ? m[0] : e.x, m ? m[1] : e.y, left ? Math.PI : 0, big);
      this.fxd.light(e.x, e.y, big ? 1.1 : 0.8, 0xffb070, 0.3);
      if (e.s === 'nest') this.shake(0.04);
      if (e.s === 'tracer' && !vm && this.world) {
        for (const h of this.world.enemies) {
          if (!h.active || h.ek !== 'heavy' || Math.abs(h.x - e.x) > 2 || Math.abs(h.y + 0.9 - e.y) > 1) continue;
          this.fxd.casing(h.x + h.face * 0.62, h.y + 0.78, -h.face * 0.5, 'mg');
          break;
        }
      }
    },
    hit: (e) => {
      this.lastB = e.b;
    },
    glint: (e) => this.glint(e.x, e.y, e.b),
    sniper_fire: (e) => {
      const len = e.b > 0 ? e.b : Number(e.s) || 12;
      this.streakT = 0;
      this.streak.x = e.x;
      this.streak.y = -e.y;
      this.streak.rotation = -e.a;
      this.streak.width = Math.max(1, len);
      this.streak.height = 0.09;
      this.streak.tint = 0xfff8ee;
    },
    chain: (e) => this.shake(0.03 + Math.min(5, e.a) * 0.01),
    popup: (e) => {
      const big = e.b > 1 || e.a >= 1000;
      this.popups.show(String(Math.round(e.a)), e.x, e.y + 1.6, big, e.b >= 3 ? 0xffb43c : e.b >= 2 ? 0xffd860 : 0xfff4dc);
    },
    checkpoint: (e) => {
      if (!this.atlas.get('prop.checkpoint.up')) this.fxd.ringAt(e.x + 0.33, this.surface(e.x, 30) + 2.4, 0xffe0a0, 1.6);
    },
    swing: (e) => {
      const p = this.fxd.particles.get(this.tex.streak, true);
      p.x = e.x;
      p.y = e.y;
      p.vx = e.a * 6;
      p.vy = -2;
      p.drag = 8;
      p.life = 0.15;
      p.s0 = 0.9;
      p.s1 = 0.5;
      p.a0 = 0.7;
      p.stretch = 0.02;
    },
    boss_cannon: (e) => {
      this.fxd.fx.play('fx.muzzle_big', e.x, e.y, 1.0, 2.2, false);
      this.fxd.light(e.x, e.y, 3, 0xffc080, 1);
      this.fxd.smokePuffs(e.x, e.y, 3, 0.8);
      this.shake(0.22);
    },
    fire_start: (e) => {
      const a = this.fxd.get('fx.ground_fire');
      const wdt = Math.max(1.2, e.a || 2.4);
      const n = Math.max(1, Math.round(wdt / 1.0));
      for (let i = 0; i < n; i++) {
        const x = e.x - wdt / 2 + (i + 0.5) * (wdt / n);
        const sy = this.surface(x, e.y + 0.3);
        if (a) this.fxd.place(a, x, sy, 'bottom', 1.2, 0, { life: 2.5, fade: 0.4, flip: i % 2 === 1, start: i % a.n });
        else this.fxd.smokePuffs(x, sy + 0.3, 1, 0.4);
      }
    },
  };

  private addDecal(keys: string[], c: FxCtx): void {
    const live = this.live();
    const onGround = Math.abs(c.sy) < 0.05;
    if (c.surf === 'water' || (!onGround && this.geoView.pieceAt(c.x, c.sy, 'solid', live) < 0)) return;
    const cand = c.stone ? [...keys, 'decal.crack'] : keys;
    const key = cand[Math.floor(Math.random() * cand.length)];
    const a = this.fxd.get(key);
    if (!a) return;
    const size = Array.isArray(a.meta.size) ? (a.meta.size as number[]) : [a.maxW, a.maxH];
    const w = size[0] * Math.max(0.6, Math.min(1.3, c.r / 2));
    const sp = this.geoView.surfaceSpan(c.x, c.sy + 0.05, live);
    if (!sp || sp.x1 - sp.x0 < w * 0.7) return;
    const x = Math.max(sp.x0 + w / 2, Math.min(sp.x1 - w / 2, c.x));
    let d = this.decals.find((q) => q.t < 0);
    if (!d) {
      if (this.decals.length < DECAL_CAP) {
        const s = new Sprite();
        this.decalLayer.addChild(s);
        d = { s, t: -1 };
        this.decals.push(d);
      } else d = this.decals.reduce((o, q) => (q.t > o.t ? q : o));
    }
    const k = (w / Math.max(0.05, size[0])) * a.scale;
    const sink = typeof a.meta.sink === 'number' ? (a.meta.sink as number) : 0.8;
    d.t = 0;
    d.s.texture = a.frames[0];
    d.s.anchor.set(a.ax[0], a.ay[0]);
    d.s.scale.set(Math.random() < 0.5 ? -k : k, k);
    d.s.x = x;
    d.s.y = -(c.sy - sink * size[1] * (w / size[0]));
    d.s.alpha = 1;
    d.s.visible = true;
  }

  private drawArcs(w: World, ppu: number, frozen: boolean): void {
    if (!frozen) this.frameNo++;
    const arcs = (w as unknown as { arcs?: Arc[] }).arcs;
    const L = this.lightning;
    L.draw(arcs, this.frameNo, ppu);
    const F = this.fxd;
    for (const arc of L.fresh) {
      const pts = arc.pts;
      const [mx, my] = pts[0];
      const ang = Math.atan2(pts[1][1] - my, pts[1][0] - mx);
      const left = Math.abs(ang) > Math.PI / 2;
      const mz = F.get('fx.arc_muzzle');
      if (mz) F.fx.playAnim(mz, mx, my, 1, { additive: true, flip: left, rot: left ? ang - Math.PI : ang });
      F.light(mx, my, 1.4, 0x9a8cff, 0.6);
      const hit = F.get('fx.arc_hit');
      for (let j = 1; j < pts.length; j++) {
        const [nx, ny] = pts[j];
        if (hit) F.place(hit, nx, ny, 'center', 1.0, 0, { additive: true, flip: Math.random() < 0.5, fade: 0 });
        else F.sparks(nx, ny, 0, 5, 0xc0d8ff);
        F.light(nx, ny, 1.6, 0x9a8cff, 0.5);
        for (let i = 0; i < w.enemies.length && i < this.enemies.length; i++) {
          const en = w.enemies[i];
          if (!en || !en.active || Math.abs(en.x - nx) > 0.8 || ny < en.y - 0.3 || ny > en.y + en.h + 0.4) continue;
          this.enemies[i].zapT = 2;
        }
      }
      this.flashScreen(0.04, 0xe4e8ff);
    }
    const zaps = (w as unknown as { zaps?: { x0: number; x1: number; y: number; t: number }[] }).zaps;
    const za = F.get('fx.zap_loop');
    let n = 0;
    if (Array.isArray(zaps)) {
      for (const z of zaps) {
        if (!z || !(z.t > 0) || !(z.x1 > z.x0)) continue;
        const k = Math.max(1, Math.round((z.x1 - z.x0) / 1.1));
        const fade = Math.min(1, z.t / 0.25);
        for (let i = 0; i < k && n < 24; i++) {
          const x = z.x0 + ((i + 0.5) * (z.x1 - z.x0)) / k;
          if (!za) {
            if (Math.random() < 0.25) F.sparks(x + (Math.random() - 0.5), z.y + 0.1, 0, 1, 0xc0d8ff);
            continue;
          }
          let s = this.zapSpr[n];
          if (!s) {
            s = new Sprite();
            s.blendMode = 'add';
            this.zapLayer.addChild(s);
            this.zapSpr.push(s);
          }
          n++;
          const f = (Math.floor(this.time / za.dur) + i * 3) % za.n;
          s.texture = za.frames[f];
          s.anchor.set(za.ax[f], za.ay[f]);
          const sc = (1.1 / Math.max(0.05, za.maxW)) * za.scale;
          s.scale.set(i % 2 ? -sc : sc, sc);
          s.x = x;
          s.y = -(z.y + 0.2);
          s.alpha = fade;
          s.visible = true;
        }
      }
    }
    for (let i = n; i < this.zapSpr.length; i++) this.zapSpr[i].visible = false;
  }

  private updateDecals(dt: number): void {
    for (const d of this.decals) {
      if (d.t < 0) continue;
      d.t += dt;
      if (d.t > DECAL_LIFE + DECAL_FADE) {
        d.t = -1;
        d.s.visible = false;
      } else if (d.t > DECAL_LIFE) d.s.alpha = 1 - (d.t - DECAL_LIFE) / DECAL_FADE;
    }
  }

  private overWater(x: number): boolean {
    for (const s of (this.level as { water?: { x0: number; x1: number }[] }).water ?? []) if (x >= s.x0 && x <= s.x1) return true;
    return false;
  }

  private groundKind(x: number): string {
    for (const g of this.level.ground) if (x >= g.x0 && x < g.x1) return g.kind;
    return '';
  }

  private drawKnot(i: number, x: number, y: number, tied: boolean, dt: number): void {
    while (this.knots.length <= i) {
      const g = new Container();
      const art = this.atlas.get('ui.icon_knot') ?? this.atlas.get('ui.icon_captive');
      if (art) {
        const sp = new Sprite(art.frames[0]);
        sp.anchor.set(0.5);
        sp.scale.set((0.5 / Math.max(0.01, art.maxW)) * art.scale);
        g.addChild(sp);
      } else {
        const k = new Graphics();
        const rope = { width: 0.07, color: 0xd8b47a } as const;
        const ink = { width: 0.13, color: INDIGO } as const;
        for (const st of [ink, rope]) {
          k.ellipse(-0.09, 0, 0.12, 0.09).stroke(st);
          k.ellipse(0.09, 0, 0.12, 0.09).stroke(st);
          k.moveTo(-0.05, 0.06).lineTo(-0.16, 0.22).stroke(st);
          k.moveTo(0.05, 0.06).lineTo(0.16, 0.22).stroke(st);
        }
        k.circle(0, 0.01, 0.05).fill(0xf0d6a0);
        g.addChild(k);
      }
      g.visible = false;
      this.hintLayer.addChild(g);
      this.knots.push({ g, pop: -1, was: false });
    }
    const kn = this.knots[i];
    if (kn.was && !tied && kn.pop < 0) kn.pop = 0;
    kn.was = tied;
    if (tied) {
      kn.pop = -1;
      kn.g.visible = true;
      kn.g.x = x;
      kn.g.y = -(y + 1.75 + Math.sin(this.time * 3 + i) * 0.08);
      kn.g.scale.set(1);
      kn.g.alpha = 0.95;
      return;
    }
    if (kn.pop >= 0 && kn.pop < 0.3) {
      kn.pop += dt;
      const t = Math.min(1, kn.pop / 0.3);
      kn.g.visible = true;
      kn.g.scale.set(1 + t * 0.9);
      kn.g.alpha = 1 - t;
      return;
    }
    kn.g.visible = false;
  }

  private throwHand(x: number, y: number): [number, number] | null {
    for (const en of this.world.enemies) {
      if (!en || !en.active || en.anim !== 'throw' || Math.abs(en.x - x) > 2.5) continue;
      const an = this.resolve(en.ek, 'throw').anim;
      if (!an || !an.hand) return null;
      return [en.x + en.face * an.hand[0], en.y + an.hand[1]];
    }
    return null;
  }

  private drawnMuzzle(x: number, y: number, boss: boolean): [number, number] | null {
    const w = this.world;
    if (boss) {
      const b = w.boss;
      const an = this.resolve('boss', b.anim).anim;
      if (!an || !an.muzzleF) return null;
      const i = frameIndex(an, b.animT, b.windup);
      const m = muzzleAt(an, i);
      if (!m) return null;
      return [b.x - b.face * m[0], m[1]];
    }
    let best: Enemy | null = null;
    let bd = 2.5;
    for (const en of w.enemies) {
      if (!en || !en.active) continue;
      const d = Math.abs(en.x - x) + Math.abs(en.y + 1 - y) * 0.5;
      if (d < bd) {
        bd = d;
        best = en;
      }
    }
    if (!best) return null;
    const r = this.resolve(best.ek, best.anim);
    const an = r.anim;
    if (!an || (!an.muzzleF && !an.muzzles)) return null;
    const i = r.frame >= 0 ? Math.min(r.frame, an.n - 1) : frameIndex(an, best.animT, best.windup);
    const m = muzzleAt(an, i);
    if (!m) return null;
    return [best.x + best.face * m[0], best.y + m[1]];
  }

  private glint(x: number, y: number, windup: number): void {
    let g = this.glints[0];
    for (const c of this.glints) if (c.life <= 0) {
      g = c;
      break;
    }
    g.t = 0;
    g.life = Math.max(0.2, windup) + 0.12;
    g.x = x;
    g.y = y;
    g.s.visible = true;
    g.owner = null;
    let best = 2.2;
    const b = this.world?.boss;
    const boss = !!b && b.state !== 'off' && b.state !== 'dead' && Math.abs(x - b.x) < 5;
    for (const e of boss ? [] : this.world?.enemies ?? []) {
      if (!e.active || e.state === 'dead') continue;
      const d = Math.abs(e.x - x) + Math.abs(e.y + 0.9 - y) * 0.5;
      if (d < best) {
        best = d;
        g.owner = e;
      }
    }
    if (g.owner) {
      g.ox = x - g.owner.x;
      g.oy = y - g.owner.y;
      g.st = g.owner.state;
    }
  }

  private flashScreen(aIn: number, tint: number): void {
    const a = aIn * this.motion.flash;
    if (a > this.screenFlashA) {
      this.screenFlashA = a;
      this.screenFlashTint = tint;
    }
  }

  private queueDebris(key: string, x: number, y: number, dir: number, delay: number): void {
    for (const d of this.debrisQ) {
      if (d.active) continue;
      d.active = true;
      d.key = key;
      d.x = x;
      d.y = y;
      d.dir = dir;
      d.t = delay;
      return;
    }
  }

  private drawActor(v: ActorView, a: Actor, kind: string, name: string, x: number, y: number, alpha: number, artLeft: boolean, frame: number, spin = 0): Anim | null {
    if (v.kind !== kind || v.animName !== name) {
      v.kind = kind;
      v.animName = name;
      v.res = this.resolve(kind, name);
    }
    const r = v.res;
    const an = r.anim;
    v.root.visible = true;
    const lift = spin !== 0 ? 0.45 : an && an.origin === 'center' ? Math.max(0.3, a.h * 0.5) : 0;
    v.root.x = x;
    v.root.y = -(y + lift);
    v.root.rotation = spin !== 0 ? -spin * a.face : 0;
    v.root.alpha = alpha;
    const sign = artLeft ? -a.face : a.face;
    if (an) {
      let f = frame;
      if (f === -1 && r.frame !== -1) f = r.frame;
      const i = f === -2 ? an.n - 1 : f === -3 ? 0 : f >= 0 ? Math.min(f, an.n - 1) : frameIndex(an, a.animT, a.windup);
      const t = an.frames[i];
      v.spr.visible = true;
      v.spr.texture = t;
      v.spr.anchor.set(an.ax[i], an.ay[i]);
      v.spr.scale.set(sign * an.scale, an.scale);
      v.spr.y = lift;
      const zap = v.zapT > 0;
      if (zap) v.zapT--;
      v.spr.alpha = zap ? 0.3 : 1;
      if (a.flash > 0.02 || zap) {
        v.flash.visible = true;
        v.flash.texture = t;
        v.flash.anchor.set(an.ax[i], an.ay[i]);
        v.flash.scale.set(sign * an.scale, an.scale);
        v.flash.y = lift;
        v.flash.tint = zap ? 0xe8f0ff : 0xffffff;
        v.flash.alpha = zap ? 1 : Math.min(1, a.flash) * 0.85;
      } else v.flash.visible = false;
      if (v.box) v.box.visible = false;
      if (v.label) v.label.visible = false;
    } else {
      v.spr.visible = false;
      v.flash.visible = false;
      this.placeholder(v, a, kind + '.' + name);
    }
    if (an && spin === 0 && this.isWet(x) && y < 1.6) {
      const rf = v.refl;
      rf.visible = true;
      rf.texture = v.spr.texture;
      rf.anchor.copyFrom(v.spr.anchor);
      rf.scale.set(v.spr.scale.x, -v.spr.scale.y);
      rf.x = x;
      rf.y = y;
      rf.alpha = 0.2 * alpha * (1 - y / 1.6);
    } else v.refl.visible = false;
    return an;
  }

  private hookRiver(): void {
    this.geoView.setRiver(this.river ? this.parallax.picture(this.river) : null);
    const back = this.riverBack ? this.parallax.picture(this.riverBack) : null;
    this.geoView.setRiverBack(back);
    this.backOn = !!back;
    if (!back) this.water.setBackHeight(0);
  }

  private waterFrame(w: World, dt: number, camL: number, camR: number): void {
    const fx = this.water;
    const lane = this.lane;
    fx.begin();
    this.geoView.waterContacts(fx, camL, camR);
    this.geoView.reflectSources(fx, lane, camL, camR);
    this.hazardView.water(fx, lane);
    const vehicles = (w as unknown as { vehicles?: { id: number; vx?: number; active: boolean }[] }).vehicles ?? [];
    this.vehicleView.water(fx, lane);
    const near = (x: number, y: number): boolean => y - WATER_Y < 1.2 && y > WATER_Y - 0.25 && fx.over(x, 0.3);
    const hr = this.heroView.root;
    if (hr.visible && near(this.ip(w.hero.px, w.hero.x), this.ip(w.hero.py, w.hero.y))) fx.reflect(hr, lane);
    let n = 0;
    for (const v of this.enemies) {
      if (n >= 6) break;
      if (!v.root.visible || !near(v.root.x, -v.root.y)) continue;
      fx.reflect(v.root, lane);
      n++;
    }
    const rideId = (w.hero as { ride?: number }).ride ?? 0;
    let ride = 0;
    if (rideId > 0) for (const v of vehicles) if (v && v.active && v.id === rideId) ride = v.vx ?? 0;
    fx.end(dt, camL, camR, ride);
  }

  private placeholder(v: ActorView, a: Actor, key: string): void {
    if (!v.box) {
      v.box = new Graphics();
      v.root.addChild(v.box);
      v.label = new Text({ text: '', style: { fontFamily: 'sans-serif', fontSize: 26, fill: '#ffffff', stroke: { color: '#2a1630', width: 4 } } });
      v.label.anchor.set(0.5, 1);
      v.label.scale.set(0.011);
      v.label.visible = DEBUG_BOXES;
      v.root.addChild(v.label);
    }
    const g = v.box;
    if (v.label!.text !== key) {
      g.clear();
      const ww = Math.max(0.4, a.w);
      const hh = Math.max(0.4, a.h);
      if (DEBUG_BOXES) {
        g.roundRect(-ww / 2, -hh, ww, hh, 0.12).fill({ color: BOX_COLORS[v.kind] ?? 0x888888, alpha: 0.9 }).stroke({ width: 0.05, color: INDIGO });
        g.rect(ww / 2 - 0.15, -hh * 0.8, 0.15, 0.15).fill(0xffffff);
      } else {
        const r = Math.min(ww, hh) * 0.22;
        g.circle(0, -hh + r, r).fill({ color: INDIGO, alpha: 0.85 });
        g.roundRect(-ww * 0.32, -hh + r * 1.9, ww * 0.64, hh * 0.45, 0.08).fill({ color: INDIGO, alpha: 0.85 });
        g.roundRect(-ww * 0.26, -hh * 0.42, ww * 0.2, hh * 0.42, 0.05).fill({ color: INDIGO, alpha: 0.85 });
        g.roundRect(ww * 0.06, -hh * 0.42, ww * 0.2, hh * 0.42, 0.05).fill({ color: INDIGO, alpha: 0.85 });
      }
      v.label!.text = key;
      v.label!.y = -hh - 0.05;
    }
    g.visible = true;
    g.scale.x = a.face;
    v.label!.visible = DEBUG_BOXES;
  }

  private shadowFor(s: Sprite, x: number, y: number, width: number, alpha = 1): void {
    const sp = this.geoView.surfaceSpan(x, y + 0.05, this.world ? this.live() : null);
    if (!sp || sp.y < -0.01) {
      s.visible = false;
      return;
    }
    const hgt = Math.max(0, y - sp.y);
    const k = Math.max(0, 1 - hgt / 5);
    const half = (width * (0.4 + 0.6 * k)) / 2;
    const l = Math.max(x - half, sp.x0);
    const r = Math.min(x + half, sp.x1);
    s.visible = k > 0.05 && r - l > 0.08;
    if (!s.visible) return;
    s.x = (l + r) / 2;
    s.y = -(sp.y + this.geoView.floatOffset(x, sp.y)) - 0.02;
    s.width = r - l;
    s.height = Math.max(0.12, width * 0.16) * (0.4 + 0.6 * k);
    s.alpha = k * alpha * Math.min(1, (r - l) / (2 * half) + 0.2);
  }

  private headStars(v: ActorView, x: number, y: number, on: boolean): void {
    const s = v.star;
    const a = on ? this.atlas.get('fx.stars') : undefined;
    if (!a) {
      s.visible = false;
      return;
    }
    s.visible = true;
    const fr = Math.floor(this.time / a.dur) % a.n;
    s.texture = a.frames[fr];
    s.anchor.set(a.ax[fr], a.ay[fr]);
    s.scale.set(a.scale * 0.6);
    s.x = x;
    s.y = -y;
  }

  private streamFed = false;

  render(alphaIn: number, dtIn: number): void {
    const dt = Number.isFinite(dtIn) ? Math.min(MAX_DT, Math.max(0, dtIn)) : 0;
    const alpha = Number.isFinite(alphaIn) ? Math.min(1, Math.max(0, alphaIn)) : 1;
    const w = this.world;
    const L = this.L;
    const ppu = L.ppu;
    this.time += dt;
    if (!Number.isFinite(this.time)) this.time = 0;
    const frozen = w.hitstop > 0;
    const fxDt = frozen ? 0 : w.slowmo > 0 ? dt * BOSS.slowmoScale : dt;
    this.alpha = alpha;
    const lerp = this.ip;

    const cam = w.cam as typeof w.cam & { y?: number; py?: number; h?: number };
    const camL = lerp(cam.px, cam.x);
    const viewU = L.w / ppu;
    const camC = camL + viewU / 2;
    let rise = 0;
    if (cam.h !== undefined && cam.y !== undefined) {
      const camY = lerp(cam.py ?? cam.y, cam.y);
      rise = camY - (cam.top - cam.h);
    }
    if (frozen) this.alpha = 1;
    const m = this.motion;
    this.trauma = Math.max(0, Math.min(1, this.trauma - FEEL.shakeDecay * dt));
    if (!Number.isFinite(this.trauma)) this.trauma = 0;
    const tr = this.trauma * this.trauma;
    const amp = FEEL.shakeMax * ppu * tr * m.shake;
    this.kickAcc += dt;
    while (this.kickAcc >= KICK_STEP) {
      this.kickAcc -= KICK_STEP;
      const k = 900;
      const c = 32;
      this.kickVX += (-k * this.kickX - c * this.kickVX) * KICK_STEP;
      this.kickVY += (-k * this.kickY - c * this.kickVY) * KICK_STEP;
      this.kickX += this.kickVX * KICK_STEP;
      this.kickY += this.kickVY * KICK_STEP;
    }
    if (!(Math.abs(this.kickX) < 2 && Math.abs(this.kickY) < 2 && Math.abs(this.kickVX) < 400 && Math.abs(this.kickVY) < 400)) {
      this.kickX = this.kickY = this.kickVX = this.kickVY = 0;
    }
    const sx = amp * (Math.sin(this.time * 47.3) * 0.6 + Math.sin(this.time * 83.1 + 1.3) * 0.4) + this.kickX * ppu * m.kick;
    const sy = amp * 0.8 * (Math.sin(this.time * 53.7 + 2.1) * 0.6 + Math.sin(this.time * 91.9) * 0.4) - this.kickY * ppu * m.kick;
    const gy = L.groundY + rise * ppu;
    this.gy = gy;
    this.lane.scale.set(ppu);
    const laneX = -camL * ppu + sx;
    const laneY = gy + sy;
    if (Number.isFinite(laneX) && Number.isFinite(laneY)) {
      this.lane.x = laneX;
      this.lane.y = laneY;
    }
    this.backLane.position.copyFrom(this.lane.position);
    this.backLane.scale.set(ppu);
    if (this.riverBack) {
      const topS = this.parallax.riverTopY(this.riverBackTop, gy, L.groundY, sy, ppu);
      const k = this.geoView.setBackTop((topS - this.lane.y) / ppu);
      this.water.setBackHeight(this.backOn ? RIVER_BACK_H * k : 0);
    }
    let tiltX = 0;
    let tiltY = 0;
    if (this.shipTilt !== 0 && Number.isFinite(laneX) && Number.isFinite(laneY)) {
      const px = Number.isFinite(this.shipPX) ? this.shipPX : camC;
      tiltX = laneX + px * ppu;
      tiltY = laneY - this.shipPY * ppu;
      this.lane.pivot.set(px, -this.shipPY);
      this.lane.position.set(tiltX, tiltY);
      this.lane.rotation = -this.shipTilt;
    } else if (this.lane.rotation !== 0 || this.lane.pivot.x !== 0 || this.lane.pivot.y !== 0) {
      this.lane.rotation = 0;
      this.lane.pivot.set(0, 0);
    }
    this.parallax.setShipTilt(-this.shipTilt, tiltX, tiltY);
    const camB = -(L.h - gy) / ppu;
    const camT = gy / ppu;

    this.hookRiver();
    const trunk = BG.near_trunk;
    this.geoView.setTrunk(trunk ? this.parallax.picture('near_trunk') : null, trunk?.units ?? 15, trunk?.base ?? 0);
    let nRide = 0;
    const rd = this.riderXY;
    rd[nRide * 2] = lerp(w.hero.px, w.hero.x);
    rd[nRide * 2 + 1] = lerp(w.hero.py, w.hero.y);
    nRide++;
    for (const en of w.enemies) {
      if (!en || !en.active || nRide >= 24) continue;
      rd[nRide * 2] = en.x;
      rd[nRide * 2 + 1] = en.y;
      nRide++;
    }
    this.geoView.setRiders(rd, nRide);
    this.geoView.update(this.live(), w.ticks, this.alpha, fxDt, camL, camL + viewU);

    this.hazardView.update(w as unknown as Parameters<HazardView['update']>[0], this.alpha, fxDt, camL - 2, camL + viewU + 2, (x, y) => this.surface(x, y));
    this.vehicleView.update((w as unknown as { vehicles?: Parameters<VehicleView['update']>[0] }).vehicles ?? [], (w.hero as { ride?: number }).ride ?? 0, this.alpha, fxDt, camL - 2, camL + viewU + 2, this.vehicleFx);

    const h = w.hero;
    const hx = lerp(h.px, h.x);
    const hy = lerp(h.py, h.y) + (h.grounded ? this.geoView.floatOffset(lerp(h.px, h.x), lerp(h.py, h.y)) : 0);
    const p = this.pose;
    if (!this.v2Hero && (h.legsT > 0 || h.torsoT > 0 || h.fullT > 0)) this.v2Hero = true;
    p.x = hx;
    p.y = hy;
    p.face = h.face;
    p.pose = this.v2Hero ? h.pose : '';
    p.full = h.full;
    p.fullT = h.fullT;
    p.legs = h.legs;
    p.legsT = h.legsT;
    p.airPhase = h.airPhase;
    p.torso = h.torso;
    p.torsoT = h.torsoT;
    p.weapon = h.weapon;
    p.aimUp = h.aimUp;
    p.aimAng = this.v2Hero ? h.aimAng : (h.aimAng * 180) / Math.PI;
    p.squash = h.squash;
    p.anim = h.anim;
    p.animT = h.animT;
    p.vy = h.vy;
    let heroAlpha = 1;
    if (h.inv > 0 && !h.rolling && !h.down && !h.victory) heroAlpha = Math.floor(this.time * 16) % 2 === 0 ? 1 : 0.35;
    this.flashT += fxDt;
    const lit = this.flashT < 0.09 && !h.down;
    const heroFlash = h.hurtT > 0 ? 0.6 : Math.max(h.flash, lit ? 0.16 * (1 - this.flashT / 0.09) : 0);
    this.heroView.update(p, fxDt, heroFlash, heroAlpha);
    this.shadowFor(this.heroShadow, hx, hy, 1.0);
    if (this.vehicleView.riding) {
      this.heroView.root.visible = false;
      this.heroShadow.visible = false;
    }
    if (h.rolling && h.grounded) {
      this.slideDustT -= fxDt;
      if (this.slideDustT <= 0) {
        this.slideDustT = 0.05;
        const hv0 = this.heroView;
        this.fxd.dustSlide(hv0.hasFoot ? hv0.foot.x - h.rollDir * 0.15 : hx - h.rollDir * 0.3, hy, h.rollDir);
      }
    }
    const hv = this.heroView;
    this.heroLight.visible = lit && hv.hasMuzzle;
    if (this.heroLight.visible) {
      this.heroLight.x = hv.muzzle.x;
      this.heroLight.y = -hv.muzzle.y;
      this.heroLight.width = this.heroLight.height = h.weapon === 'carbine' ? 0.9 : 1.2;
      this.heroLight.alpha = 0.22 * (1 - this.flashT / 0.09);
    }

    let nr = 0;
    nr = this.pushRect(nr, hx, hy, 0.8, 1.6, camL, ppu, sx, sy);

    this.sightG.clear();
    this.streakT += fxDt;
    this.streak.visible = this.streakT < 0.1;
    if (this.streak.visible) this.streak.alpha = 1 - this.streakT / 0.1;
    for (let i = 0; i < this.enemies.length; i++) {
      const e = w.enemies[i];
      const v = this.enemies[i];
      if (!e || !e.active) {
        v.hide();
        v.debris = false;
        continue;
      }
      const ex = lerp(e.px, e.x);
      const ey0 = lerp(e.py, e.y);
      const ey = ey0 + this.geoView.floatOffset(ex, ey0);
      if (ex < camL - 4 || ex > camL + viewU + 4 || ey < camB - 4 || ey > camT + 6) {
        v.hide();
        continue;
      }
      let frame = -1;
      let name = e.anim;
      let spin = 0;
      if ((name === 'walk' || name === 'run') && e.state !== 'dead') {
        const ground = Math.abs(e.x - e.px) * 60;
        if (ground < 0.05 && Math.abs(e.vx) < 0.05) name = 'idle';
        else {
          const wr = this.resolve(e.ek, name);
          if (wr.anim && !wr.alt) {
            const stride = strideOf(e.ek, name, wr.anim);
            v.walkPh = (v.walkPh + (Math.max(ground, Math.abs(e.vx)) * fxDt) / stride) % 1;
            frame = Math.floor(v.walkPh * wr.anim.n) % wr.anim.n;
          }
        }
      }
      const res = this.resolve(e.ek, name);
      if (name === 'tumble' && res.alt) spin = e.spin || this.time * 12;
      let x = ex;
      if (e.ek === 'nest' && e.state === 'recover' && e.burstT > NEST.gap - 0.05 && e.burst >= 0) x += 0.05;
      const an = this.drawActor(v, e, e.ek, name, x, ey, e.alpha, false, frame, spin);
      this.shadowFor(v.shadow, ex, ey, e.ek === 'nest' ? 2.2 : e.ek === 'shield' ? 1.2 : 1.0, e.alpha);
      if (e.state !== 'dead') this.enemyExtras(v, e, an, this.resolve(e.ek, name), ex, ey, fxDt);
      if (e.ek === 'heavy') {
        if (e.state !== 'dead') v.thud = false;
        else if (!v.thud && e.deathT >= 0.58) {
          v.thud = true;
          this.shake(0.22);
          this.fxd.dustLand(ex - e.face * 0.5, ey, 1);
          this.fxd.dust(ex - e.face * 0.9, ey, 3, 0.7);
        }
      }
      const dazed = e.state === 'stun' || name === 'dazed' || name === 'bonk';
      const lying = res.alt && (name === 'bonk' || name === 'stun');
      this.headStars(v, ex, ey + (lying ? 0.7 : e.ek === 'nest' ? 1.7 : e.h + 0.15), dazed && (res.alt || name !== 'bonk'));
      if (e.state === 'dead') {
        if (!v.debris && an && e.animT >= an.dur) {
          v.debris = true;
          this.deathKit(e, ex, ey);
        } else if (!v.debris && !an) {
          v.debris = true;
          this.deathKit(e, ex, ey);
        }
      } else v.debris = false;
      if (e.state !== 'dead') nr = this.pushRect(nr, ex, ey, e.w, e.ek === 'para' ? 2.4 : e.h, camL, ppu, sx, sy);
    }

    const post = this.atlas.get('prop.post');
    for (let i = 0; i < this.captives.length; i++) {
      const c = w.captives[i];
      const v = this.captives[i];
      const ps = this.posts[i];
      if (!c) {
        v.hide();
        ps.visible = false;
        continue;
      }
      const px = c.postX + 0.46;
      if (post && px > camL - 3 && px < camL + viewU + 3) {
        ps.visible = true;
        ps.texture = post.frames[0];
        ps.anchor.set(post.ax[0], post.ay[0]);
        ps.scale.set(post.scale * 0.8);
        ps.x = px;
        ps.y = -((c as { postY?: number }).postY ?? 0);
      } else ps.visible = false;
      if (!c.active || c.state === 'gone') {
        v.hide();
        continue;
      }
      const cx = lerp(c.px, c.x);
      const cy = lerp(c.py, c.y);
      let cf = -1;
      if (c.anim === 'run') {
        const cr = this.resolve('captive', 'run');
        if (cr.anim && !cr.alt) {
          v.walkPh = (v.walkPh + (Math.abs(c.x - c.px) * 60 * fxDt) / strideOf('captive', 'run', cr.anim)) % 1;
          cf = Math.floor(v.walkPh * cr.anim.n) % cr.anim.n;
        }
      }
      this.drawActor(v, c, 'captive', c.anim, cx, cy, c.alpha, false, cf);
      v.flash.visible = false;
      this.shadowFor(v.shadow, cx, cy, 0.9);
      if (c.state === 'tied') nr = this.pushRect(nr, cx, cy, 0.9, 1.1, camL, ppu, sx, sy);
      this.drawKnot(i, cx, cy, c.state === 'tied', fxDt);
    }
    for (let i = this.captives.length; i < this.knots.length; i++) this.knots[i].g.visible = false;

    this.drawBoss(w, fxDt);
    const b = w.boss;
    if (b.state !== 'off') nr = this.pushRect(nr, lerp(b.px, b.x), 0, BOSS.len, BOSS.height, camL, ppu, sx, sy);

    const wave = this.atlas.get('proj.scrap_wave');
    const scrap = w.scrap ?? [];
    for (let i = 0; i < this.hazards.length; i++) {
      const z = scrap[i];
      const s = this.hazards[i];
      if (!z || !z.active) {
        s.visible = false;
        continue;
      }
      s.visible = true;
      const zx = lerp(z.px, z.x);
      if (wave) {
        s.texture = wave.frames[0];
        s.anchor.set(wave.ax[0], wave.ay[0]);
        const k = (z.h * 1.1) / (wave.frames[0].height * wave.scale);
        s.scale.set(wave.scale * k * 0.85, wave.scale * k);
        s.tint = 0xffffff;
      } else {
        s.texture = this.tex.white;
        s.anchor.set(0.5, 1);
        s.width = z.w;
        s.height = z.h;
        s.tint = 0x6a4a3a;
      }
      s.x = zx;
      s.y = Math.sin(this.time * 30 + i) * 0.02;
    }

    for (let i = 0; i < this.props.length; i++) {
      const pr = w.props[i];
      const v = this.props[i];
      if (!pr || !pr.active || pr.dead || pr.x < camL - 3 || pr.x > camL + viewU + 3) {
        v.s.visible = false;
        v.fl.visible = false;
        v.shadow.visible = false;
        continue;
      }
      const px = lerp(pr.px ?? pr.x, pr.x);
      const py = lerp(pr.py ?? pr.y, pr.y);
      const flying = !!pr.flying;
      const an = this.resolve('prop', pr.kind).anim ?? this.atlas.get(PROP_KEY[pr.kind]) ?? null;
      v.s.visible = true;
      if (an) {
        v.s.texture = an.frames[0];
        v.s.anchor.set(an.ax[0], flying ? 0.5 : an.ay[0]);
        v.s.scale.set(an.scale);
        v.s.tint = pr.fuse >= 0 && Math.floor(this.time * 20) % 2 === 0 ? 0xff9070 : 0xffffff;
      } else {
        v.s.texture = this.tex.white;
        v.s.anchor.set(0.5, flying ? 0.5 : 1);
        v.s.width = pr.w;
        v.s.height = pr.h;
        v.s.tint = pr.kind === 'drum' ? 0xb03a2a : pr.kind === 'crate' ? 0x9a6a40 : 0xb8a070;
      }
      v.s.x = px;
      v.s.y = -(py + (flying ? pr.h / 2 : 0));
      v.s.rotation = flying ? -(pr.rot ?? 0) : 0;
      if (pr.flash > 0.02 && an) {
        v.fl.visible = true;
        v.fl.texture = v.s.texture;
        v.fl.anchor.copyFrom(v.s.anchor);
        v.fl.scale.copyFrom(v.s.scale);
        v.fl.x = v.s.x;
        v.fl.y = v.s.y;
        v.fl.rotation = v.s.rotation;
        v.fl.alpha = pr.flash * 0.8;
      } else v.fl.visible = false;
      this.shadowFor(v.shadow, px, py, pr.w * 1.3);
    }

    for (let i = 0; i < this.pickups.length; i++) {
      const pk = w.pickups[i];
      const v = this.pickups[i];
      if (!pk || !pk.active) {
        v.s.visible = false;
        v.glow.visible = false;
        v.shadow.visible = false;
        continue;
      }
      const px = lerp(pk.px, pk.x);
      const py = lerp(pk.py, pk.y);
      const bob = pk.grounded ? 0.12 + Math.sin(pk.age * 4) * 0.08 : 0;
      const an = this.atlas.get(PICKUP_KEY[pk.kind] ?? `pickup.${pk.kind}`);
      const zap = an ? null : this.atlas.get('fx.zap_loop');
      v.s.visible = !!(an || zap);
      v.s.blendMode = zap ? 'add' : 'normal';
      v.s.tint = 0xffffff;
      let lift = 0;
      if (an) {
        v.s.texture = an.frames[0];
        v.s.anchor.set(an.ax[0], an.ay[0]);
        v.s.scale.set(an.scale);
      } else if (zap) {
        const f = Math.floor(pk.age / zap.dur) % zap.n;
        v.s.texture = zap.frames[f];
        v.s.anchor.set(zap.ax[f], zap.ay[f]);
        v.s.scale.set((0.8 / Math.max(0.05, zap.maxW)) * zap.scale);
        lift = 0.4;
      }
      v.s.x = px;
      v.s.y = -(py + bob + lift);
      v.glow.visible = true;
      v.glow.x = px;
      v.glow.y = -(py + bob + 0.3);
      v.glow.width = v.glow.height = 1.6 + Math.sin(pk.age * 5) * 0.2;
      v.glow.alpha = 0.35;
      v.glow.tint = an ? 0xffe0a0 : 0xa890ff;
      this.shadowFor(v.shadow, px, py, 0.7);
    }

    for (let i = 0; i < this.shots.length; i++) {
      const s = w.shots[i];
      const v = this.shots[i];
      if (!s || !s.active) {
        v.s.visible = false;
        v.tr.visible = false;
        continue;
      }
      const x = lerp(s.px, s.x);
      const y = lerp(s.py, s.y);
      const ang = Math.atan2(-s.vy, s.vx);
      const sk = s.kind as string;
      const key =
        s.kind === 'bullet' ? 'proj.bullet' : s.kind === 'pellet' ? 'proj.pellet' : s.kind === 'shell' ? 'proj.shell' : s.kind === 'dud' ? 'proj.dud' : sk === 'rocket_back' ? 'proj.rocket' : sk === 'mine' ? 'haz.mine' : s.ret ? 'proj.enemy_grenade' : 'proj.grenade';
      const an = this.atlas.get(key) ?? (s.ret ? this.atlas.get('proj.grenade') : s.kind === 'dud' || sk === 'rocket_back' ? this.atlas.get('proj.cannon_shell') : undefined);
      v.s.visible = true;
      const fi = sk === 'mine' && an ? Math.min(2, an.n - 1) : 0;
      if (an) {
        v.s.texture = an.frames[fi];
        v.s.anchor.set(an.ax[fi], an.ay[fi]);
        v.s.scale.set(an.scale * (s.kind === 'dud' && an.key !== 'proj.dud' ? 1.1 : 1));
        v.s.tint = 0xffffff;
      } else {
        v.s.texture = this.tex.dot;
        v.s.anchor.set(0.5);
        v.s.width = v.s.height = 0.25;
        v.s.tint = 0xffe080;
      }
      v.s.x = x;
      v.s.y = -y;
      v.s.rotation = s.kind === 'grenade' || sk === 'mine' ? -s.rot : ang;
      if (sk === 'rocket_back') {
        const dir = s.vx >= 0 ? 1 : -1;
        v.s.rotation = ang + dir * s.age * 17;
        const len = Math.min(0.25 + s.age * 18, 1.6);
        v.tr.visible = true;
        v.tr.x = x;
        v.tr.y = -y;
        v.tr.rotation = ang;
        v.tr.width = len;
        v.tr.height = 0.26;
        v.tr.tint = 0xffc070;
        v.tr.alpha = 0.8;
      } else if (s.kind === 'bullet' || s.kind === 'pellet') {
        const len = Math.min(s.age * 24, s.kind === 'bullet' ? 1.5 : 0.7);
        v.tr.visible = len > 0.05;
        v.tr.x = x;
        v.tr.y = -y;
        v.tr.rotation = ang;
        v.tr.width = len;
        v.tr.height = s.kind === 'bullet' ? 0.12 : 0.08;
        v.tr.tint = s.ammo === 'mg' ? 0xffb050 : 0xffd890;
        v.tr.alpha = 0.85;
      } else v.tr.visible = false;
      if (s.kind === 'shell' || s.kind === 'dud' || sk === 'rocket_back' || (s.kind === 'grenade' && s.ret)) {
        v.smokeT -= fxDt;
        if (v.smokeT <= 0) {
          const thin = sk === 'rocket_back';
          v.smokeT = thin ? 0.03 : 0.035;
          this.fxd.puff(x - Math.cos(ang) * (thin ? 0.35 : 0.2), y + Math.sin(ang) * 0.2, thin ? 0.18 : 0.3, 0xd8d0c8, thin ? 0.4 : 0.5);
        }
      }
    }

    const roundU = Math.max(12 / ppu, 0.36);
    const pulse = 1 + Math.sin(this.time * 18) * 0.1;
    for (let i = 0; i < this.eshots.length; i++) {
      const s = w.eshots[i];
      const v = this.eshots[i];
      if (!s || !s.active) {
        v.s.visible = false;
        v.tr.visible = false;
        v.ring.visible = false;
        v.fill.visible = false;
        continue;
      }
      let x = lerp(s.px, s.x);
      let y = lerp(s.py, s.y);
      if (s.kind === 'grenade' && s.age < 0.12) {
        const hand = this.throwHand(x, y);
        if (hand) {
          const k = Math.max(0, Math.min(1, s.age / 0.12));
          x = hand[0] + (x - hand[0]) * k;
          y = hand[1] + (y - hand[1]) * k;
        }
      }
      v.s.visible = true;
      v.s.x = x;
      v.s.y = -y;
      const ek = s.kind as string;
      if (s.kind === 'bullet' || ek === 'tracer') {
        v.s.texture = this.enemyBullet;
        v.s.anchor.set(0.5);
        v.s.scale.set((roundU * pulse) / this.enemyBulletPx);
        v.s.rotation = 0;
        const ang = Math.atan2(-s.vy, s.vx);
        if (v.tr.texture !== this.tex.streak) {
          v.tr.texture = this.tex.streak;
          v.tr.anchor.set(1, 0.5);
          v.tr.blendMode = 'add';
          v.tr.tint = 0xff6a70;
        }
        v.tr.visible = true;
        v.tr.x = x;
        v.tr.y = -y;
        v.tr.rotation = ang;
        v.tr.width = Math.min(s.age * 8, 0.9) * (ek === 'tracer' ? 1.4 : 1);
        v.tr.height = roundU * 0.55;
        v.tr.alpha = 0.7;
        v.ring.visible = false;
        v.fill.visible = false;
      } else if (ek === 'rocket' || ek === 'arty' || ek === 'bomblet') {
        this.drawV3Round(v, s, x, y, i, fxDt);
      } else if (s.kind === 'dud' && s.hp > 0 && this.atlas.get('proj.rocket')) {
        const an = this.atlas.get('proj.rocket')!;
        v.s.texture = an.frames[0];
        v.s.anchor.set(an.ax[0], an.ay[0]);
        v.s.scale.set(an.scale);
        const half = an.maxH * 0.5;
        const tilt = 0.06 + Math.sin(this.time * 9 + i) * 0.03;
        v.s.rotation = v.dir > 0 ? tilt : Math.PI - tilt;
        if (v.dir < 0) v.s.scale.y *= -1;
        v.s.y = -(y + half * 0.9);
        v.tr.visible = false;
        v.ring.visible = false;
        v.fill.visible = false;
        v.smokeT -= fxDt;
        if (v.smokeT <= 0) {
          v.smokeT = 0.12;
          this.fxd.smoke(x - v.dir * 0.4, y + 0.2, 1, 0.18, 0xcfc8bc);
        }
      } else if (s.kind === 'dud') {
        const dud = this.atlas.get('proj.dud');
        const an = dud ?? this.atlas.get('proj.cannon_shell');
        if (an) {
          v.s.texture = an.frames[0];
          v.s.anchor.set(an.ax[0], 1);
          v.s.scale.set(an.scale * (dud ? 1 : 1.1));
        } else {
          v.s.texture = this.tex.orb;
          v.s.anchor.set(0.5, 1);
          v.s.scale.set(0.5 / 64);
        }
        v.s.rotation = Math.sin(this.time * 9 + i) * 0.04;
        v.tr.visible = false;
        v.ring.visible = false;
        v.fill.visible = false;
        v.smokeT -= fxDt;
        if (v.smokeT <= 0) {
          v.smokeT = 0.18;
          this.fxd.smoke(x + (Math.random() - 0.5) * 0.3, y + 0.25, 1, 0.3, 0xcfc8bc);
        }
      } else {
        const an = this.atlas.get(s.kind === 'grenade' ? 'proj.enemy_grenade' : 'proj.cannon_shell');
        if (an) {
          v.s.texture = an.frames[0];
          v.s.anchor.set(an.ax[0], an.ay[0]);
          v.s.scale.set(an.scale * (s.kind === 'cannon' ? 1.1 : 1.15));
        } else {
          v.s.texture = this.tex.orb;
          v.s.anchor.set(0.5);
          v.s.scale.set((s.kind === 'cannon' ? 0.5 : 0.3) / 64);
        }
        v.s.rotation = s.kind === 'grenade' ? -s.rot : Math.atan2(-s.vy, s.vx);
        v.tr.visible = false;
        const r = s.radius || 1;
        const k = s.kind === 'cannon' ? Math.min(1, s.age / Math.max(0.2, s.age + s.fuse)) : s.landed ? 1 - Math.max(0, s.fuse) / 0.7 : 0.15;
        const pm = 1 + Math.sin(this.time * (10 + k * 14)) * 0.08;
        v.ring.visible = true;
        v.ring.x = s.tx;
        v.ring.y = -s.ty - 0.03;
        v.ring.width = r * 2 * pm;
        v.ring.height = r * 0.5 * pm;
        v.ring.alpha = 0.75;
        v.fill.visible = true;
        v.fill.x = s.tx;
        v.fill.y = -s.ty - 0.03;
        v.fill.width = r * 2 * Math.max(0.1, k);
        v.fill.height = r * 0.5 * Math.max(0.1, k);
        v.fill.alpha = 0.3 + k * 0.25;
      }
    }

    this.drawHints(w, fxDt);
    this.drawAimHint(w, fxDt);

    for (const g of this.glints) {
      if (g.life <= 0) continue;
      g.t += fxDt;
      const o = g.owner;
      if (o) {
        if (!o.active || o.state !== g.st) g.life = Math.min(g.life, g.t + 0.05);
        else {
          g.x = o.x + g.ox;
          g.y = o.y + g.oy;
        }
      }
      if (g.t >= g.life) {
        g.life = 0;
        g.s.visible = false;
        continue;
      }
      const k = g.t / g.life;
      const sz = (0.35 + 0.45 * Math.min(1, k * 1.3)) * (k > 0.85 ? (1 - k) / 0.15 : 1);
      g.s.x = g.x;
      g.s.y = -g.y;
      g.s.width = g.s.height = Math.max(0.05, sz);
      g.s.rotation = this.time * 4;
      g.s.alpha = 0.95;
      g.s.tint = 0xfff6c8;
    }

    for (const d of this.debrisQ) {
      if (!d.active) continue;
      d.t -= fxDt;
      if (d.t <= 0) {
        d.active = false;
        this.fxd.kit(d.key, d.x, d.y, d.dir);
      }
    }

    this.drawCheckpoints(w, fxDt, camL, viewU);

    this.weldT -= dt;
    if (this.weldT <= 0) {
      this.weldT = 0.06;
      for (let i = 0; i < this.parallax.weldCount; i++) {
        if (Math.random() > 0.5) continue;
        if (!this.parallax.weldScreen(i, camC, L.w, ppu, this.weldPos)) continue;
        const n = 1 + Math.floor(Math.random() * 3);
        for (let k = 0; k < n; k++) {
          const sp = this.weld.get(this.tex.spark, true);
          sp.x = this.weldPos.x;
          sp.y = -this.weldPos.y;
          sp.vx = (Math.random() - 0.5) * ppu * 1.4;
          sp.vy = Math.random() * ppu * 1.2;
          sp.g = ppu * 6;
          sp.life = 0.3 + Math.random() * 0.4;
          sp.s0 = Math.max(3, ppu * 0.08);
          sp.s1 = 1;
          sp.a0 = 1;
          sp.a1 = 0.2;
          sp.stretch = 0.6 / ppu;
          sp.s.tint = Math.random() < 0.5 ? 0xffe8a0 : 0xa8e8ff;
        }
      }
    }

    this.l2?.update(w, this.alpha, fxDt, camL, viewU, camB, camT);
    this.l3?.update(w, this.alpha, fxDt, camL, viewU, camB, camT);
    this.drawArcs(w, ppu, frozen);
    this.fxd.update(fxDt);
    this.chase.update(fxDt, camL, viewU, camB, camT);
    this.updateDecals(fxDt);
    this.ambient.update(fxDt, this.parallax.weights, camL - 1, camL + viewU + 1, camB, camT, this.time);
    this.weld.update(dt);
    this.cmdStarsUpdate();

    this.waterFrame(w, fxDt, camL, camL + viewU);

    const dd = this.dawnTo - this.dawnNow;
    if (dd !== 0) this.dawnNow += Math.sign(dd) * Math.min(Math.abs(dd), this.dawnRate * dt);
    this.parallax.setDawn(this.dawnNow);
    const stream = w.stream;
    const streaming = stream.on || stream.s !== 0 || w.gateOpen;
    if (streaming || this.streamFed) {
      this.parallax.setStream(streaming ? stream.s : 0, streaming ? stream.left : Infinity);
      this.parallax.setGateOpen(w.gateOpen);
      this.streamFed = streaming;
    }
    this.parallax.update(camC, L.w, L.h, ppu, L.groundY, gy, this.time, dt, sx, sy, this.rects, nr);
    this.sea.update(camC, L.w, L.h, ppu, gy, sx, sy, this.parallax.weights, this.parallax.streamRun, this.time);
    for (let i = 0; i < this.bgCables.length; i++) {
      const c = this.bgCables[i];
      const off = c.stream ? this.parallax.streamRun : 0;
      const on = (this.parallax.weights[c.zone] ?? 0) > 0.01 && c.to[0] - off > camL - 2 && c.from[0] - off < camL + viewU + 2;
      const wl = this.sea.on ? this.sea.line : 0;
      this.storm.cable(200 + i, on ? { x0: c.from[0] - off, y0: wl + c.from[1], x1: c.to[0] - off, y1: wl + c.to[1], sag: c.sag } : null);
    }
    this.hookRiver();
    this.geoView.setTrunk(BG.near_trunk ? this.parallax.picture('near_trunk') : null, BG.near_trunk?.units ?? 15, BG.near_trunk?.base ?? 0);
    this.popups.update(dt, camL, ppu, gy, L.ui);
    this.popups.root.x = sx;
    this.popups.root.y = sy;

    const lk = this.look;
    lk.update(this.parallax.weights);
    this.actorLayer.tint = lk.ambientTint;
    this.heroLayer.tint = lk.ambientTint;
    this.vehicleView.crew.tint = lk.ambientTint;
    this.propLayer.tint = lk.ambientTint;
    this.platLayer.tint = lk.ambientTint;
    this.geoView.supports.tint = lk.ambientTint;
    this.geoView.root.tint = lk.ambientTint;
    this.hazardView.back.tint = lk.ambientTint;
    this.hazardView.root.tint = lk.ambientTint;
    this.vehicleView.back.tint = lk.ambientTint;
    this.vehicleView.root.tint = lk.ambientTint;
    this.shadowLayer.tint = lk.shadowTint;
    this.shadowLayer.alpha = lk.shadowA;
    this.hazardView.setShadow(lk.shadowTint, lk.shadowA);
    for (const [layer, t] of lk.fogTint) this.parallax.setLayerTint(layer, t);
    const st = this.storm;
    st.update(fxDt, lk.rain * (1 - this.dawnNow), camC, L.w, L.h, ppu, gy, sx, sy, gy - 1.2 * ppu);
    const fl = st.flashNow;
    this.cast.setRim(lk.rim, this.rimOn ? Math.min(0.6 + 0.3 * fl, lk.rimA * 1.4 + 0.6 * fl) : 0);
    if (this.post) {
      const d = this.dawnNow;
      const gl = this.gLift;
      const gg = this.gGain;
      for (let c = 0; c < 3; c++) {
        gl[c] = lk.lift[c] + d * DAWN_LIFT[c];
        gg[c] = lk.gain[c] * (1 + d * DAWN_GAIN[c]);
      }
      this.grade.setLook(gl, lk.gamma, gg, lk.sat * (1 + 0.1 * d), lk.vignette * (1 - 0.3 * d));
    }


    if (this.screenFlashA > 0.01) {
      const f = this.screenFlash;
      f.visible = true;
      f.x = -10;
      f.y = -10;
      f.width = L.w + 20;
      f.height = L.h + 20;
      f.tint = this.screenFlashTint;
      f.alpha = this.screenFlashA;
      this.screenFlashA = Math.max(0, this.screenFlashA - dt * 2.5 * this.motion.fade);
    } else this.screenFlash.visible = false;

    if (this.post) this.grade.set(this.time, (gy - 2.9 * ppu) / L.h, (gy + 0.3 * ppu) / L.h, L.phone ? 0.004 : 0.006);
  }

  private drawCheckpoints(w: World, dt: number, camL: number, viewU: number): void {
    const down = this.atlas.get('prop.checkpoint.down');
    const raise = this.atlas.get('prop.checkpoint.raise');
    const up = this.atlas.get('prop.checkpoint.up');
    const art = !!(down || raise || up);
    for (const bl of this.bulbs) {
      const on = w.checkpoint >= bl.x - 0.01;
      if (!on) {
        bl.st = 0;
        bl.t = 0;
      } else if (bl.st === 0) {
        bl.st = 1;
        bl.t = 0;
      } else bl.t += dt;
      if (bl.st === 1 && (!raise || bl.t >= raise.n * raise.dur)) {
        bl.st = 2;
        bl.t = raise ? bl.t - raise.n * raise.dur : 0;
        const cl = (up?.meta.cloth as number[] | undefined) ?? [0.33, 2.4];
        if (art) this.fxd.ringAt(bl.x + (cl[0] ?? 0.33), bl.base + (cl[1] ?? 2.4), 0xffe0a0, 1.6);
      }
      bl.pole.visible = bl.arm.visible = bl.s.visible = !art;
      if (!art) {
        bl.flag.visible = false;
        bl.shadow.visible = false;
        bl.s.tint = on ? 0xfff4c8 : 0x8a7058;
        bl.glow.visible = on;
        if (on) bl.glow.alpha = 0.55 + Math.sin(this.time * 3 + bl.x) * 0.1;
        continue;
      }
      bl.glow.visible = false;
      let an = bl.st === 0 ? down ?? raise ?? up : bl.st === 1 ? raise : up ?? raise ?? down;
      let f = 0;
      if (an && bl.st === 1) f = Math.min(an.n - 1, Math.floor(bl.t / an.dur));
      else if (an && bl.st === 2) f = an === up ? Math.floor(bl.t / an.dur) % an.n : an === raise ? an.n - 1 : 0;
      if (!an) continue;
      const fl = bl.flag;
      const vis = bl.x > camL - 3 && bl.x < camL + viewU + 3;
      fl.visible = vis;
      if (!vis) {
        bl.shadow.visible = false;
        continue;
      }
      fl.texture = an.frames[f];
      fl.anchor.set(an.ax[f], an.ay[f]);
      fl.scale.set(an.scale);
      this.shadowFor(bl.shadow, bl.x, bl.base, 0.7);
    }
  }

  private readonly hintA = new Float32Array(8);

  hintsOn = true;

  private drawHints(w: World, dt: number): void {
    if (!this.hintsOn) {
      for (const s of this.hints) s.visible = false;
      return;
    }
    const list = (w as unknown as { hints?: { x: number; y: number; icon: string; on: boolean }[] }).hints ?? [];
    const done = (w as unknown as { hintsDone?: Record<string, boolean> }).hintsDone ?? {};
    const n = Math.min(list.length, this.hints.length);
    for (let i = 0; i < n; i++) {
      const hn = list[i];
      const s = this.hints[i];
      const want = hn.on && !done[hn.icon] ? 1 : 0;
      const k = this.hintA[i] + Math.sign(want - this.hintA[i]) * Math.min(Math.abs(want - this.hintA[i]), dt * (want ? 3 : 5));
      this.hintA[i] = k;
      const fresh = this.atlas.get('ui.hint_' + hn.icon);
      const a = fresh ?? (hn.icon === 'hop' ? this.atlas.get('ui.btn_jump') : this.atlas.get('ui.btn_boot') ?? this.atlas.get('ui.btn_roll'));
      if (!a || k <= 0.01) {
        s.visible = false;
        continue;
      }
      s.visible = true;
      s.texture = a.frames[0];
      s.anchor.set(0.5);
      const sc = 0.8 + 0.2 * k;
      if (fresh) s.scale.set(a.scale * sc);
      else s.scale.set(((a.scale * 0.75) / Math.max(0.01, Math.max(a.maxW, a.maxH))) * sc);
      s.rotation = !fresh && hn.icon === 'hop' ? Math.PI : 0;
      const bob = Math.sin(this.time * 4 + hn.x) * 0.12;
      s.x = hn.x;
      s.y = -(hn.y + bob);
      s.alpha = (0.75 + 0.25 * Math.sin(this.time * 6 + hn.x)) * k;
    }
    for (let i = n; i < this.hints.length; i++) {
      this.hints[i].visible = false;
      this.hintA[i] = 0;
    }
  }

  private drawAimHint(w: World, dt: number): void {
    const s = this.aimHint;
    const a = this.atlas.get('ui.go_arrow');
    if (!this.hintsOn || !(a || this.atlas.get('ui.hint_up')) || this.aimHintT === -2) {
      s.visible = false;
      return;
    }
    const h = w.hero;
    if (this.aimHintT < 0) {
      const defs = this.level.hazards ?? [];
      const gate = defs.find((d) => d.kind === 'gate');
      if (!gate) return;
      let boom: { x: number; w?: number } | null = null;
      for (const d of defs) if (d.kind === 'boom' && d.x < gate.x && (!boom || d.x > boom.x)) boom = d;
      if (!boom) return;
      const on = !(h.ride > 0) && h.grounded && h.x >= boom.x - 0.1 && h.x <= boom.x + (boom.w ?? 3) + 0.2 && h.y > WATER_Y + 0.5;
      if (!on) return;
      const nest = w.enemies.some((e) => e.active && e.ek === 'nest' && e.state !== 'dead' && Math.abs(e.x - gate.x) < 2.5);
      if (!nest) return;
      this.aimHintT = 0;
    }
    this.aimHintT += dt;
    const t = this.aimHintT;
    const firedUp = h.aimUp && h.torso === 'fire' && t > 0.6;
    if (t > 4 || firedUp || h.ride > 0) {
      this.aimHintT = -2;
      s.visible = false;
      return;
    }
    s.visible = true;
    s.alpha = Math.min(1, t / 0.2, (4 - t) / 0.4) * (0.8 + 0.2 * Math.sin(this.time * 6));
    const up = this.atlas.get('ui.hint_up');
    if (up) {
      s.texture = up.frames[0];
      s.anchor.set(0.5);
      s.scale.set(up.scale);
      s.rotation = 0;
      s.x = h.x + h.face * 0.2;
      s.y = -(h.y + 2.45 + Math.sin(this.time * 4) * 0.12);
      return;
    }
    if (!a) return;
    const ang = -50 * (Math.PI / 180);
    const slide = 0.1 * Math.sin(this.time * 5);
    s.texture = a.frames[0];
    s.anchor.set(0.5);
    s.scale.set((a.scale * 0.8) / Math.max(0.01, a.maxW));
    s.rotation = h.face >= 0 ? ang : Math.PI - ang;
    s.scale.y *= h.face >= 0 ? 1 : -1;
    s.x = h.x + h.face * (0.55 + slide * Math.cos(ang));
    s.y = -(h.y + 2.35 - slide * Math.sin(ang));
  }

  private pushRect(n: number, x: number, y: number, ww: number, hh: number, camL: number, ppu: number, sx: number, sy: number): number {
    if (n >= this.rects.length) return n;
    const r = this.rects[n];
    r.x0 = (x - ww / 2 - camL) * ppu + sx;
    r.x1 = (x + ww / 2 - camL) * ppu + sx;
    r.y1 = this.gy - y * ppu + sy;
    r.y0 = r.y1 - hh * ppu;
    return n + 1;
  }

  private deathKit(e: Enemy, x: number, y: number): void {
    const dir = e.knock !== 0 ? Math.sign(e.knock) : -e.face;
    const F = this.fxd;
    if (e.ek === 'nest') return;
    if (e.ek === 'rusher') {
      F.kit('debris.shovel', x + e.face * 0.4, y + 0.9, dir);
      F.kit('debris.helmet', x, y + 1.3, -dir * 0.4);
    } else if (e.ek === 'shield') {
      F.kit('debris.shield', x + e.face * 0.45, y + 0.9, dir);
      this.queueDebris('debris.helmet', x, y + 1.4, dir * 0.6, 0.06);
    } else {
      F.kit('debris.helmet', x, y + (e.wasAir ? 1.0 : 1.3), dir);
    }
    F.starsAt(x - e.face * 0.3, y + 0.5, 1.4);
  }

  private drawBoss(w: World, fxDt: number): void {
    const lerp = this.ip;
    const b = w.boss;
    const v = this.boss;
    if (b.state === 'off') {
      v.hide();
      for (const f of this.flames) f.visible = false;
      this.commander.visible = false;
      this.hatchCmd.visible = false;
      this.cmdStars.visible = false;
      return;
    }
    let bx = lerp(b.px, b.x);
    if (b.state === 'shoveTele' || b.state === 'cannonTele' || b.state === 'mgTele') bx += Math.sin(this.time * 70) * 0.025;
    const raised = b.state === 'raised' || (b.knockT ?? 0) > 0;
    const dazed = (b.dazedT ?? 0) > 0;
    const name = dazed && this.atlas.get('boss.dazed') ? 'dazed' : b.anim;
    this.drawActor(v, b, 'boss', name, bx, 0, 1, true, raised && name !== 'dazed' ? 99 : -1);
    this.drawRake(b, v, bx, fxDt);
    const dying = b.state === 'dying' || b.state === 'dead';
    const char = b.state === 'dead' ? 1 : b.state === 'dying' ? Math.min(1, b.dyingT / BOSS.deathChain) : 0;
    const c = Math.round(255 - 150 * char);
    v.spr.tint = (c << 16) | (Math.round(c * 0.92) << 8) | Math.round(c * 0.9);
    v.spr.y = dying ? char * 0.12 : 0;
    this.shadowFor(v.shadow, bx, 0, BOSS.len * 1.1);
    v.shadow.height = 0.8;
    const cmdArt = name === 'dazed' || !!this.atlas.get('boss.mg');
    const up = !!b.cmdUp && !dying && !cmdArt;
    this.hatchCmd.visible = up || (dazed && !cmdArt);
    if (this.hatchCmd.visible) {
      this.hatchCmd.x = bx + (BOSS.commander.x0 + BOSS.commander.x1) / 2;
      this.hatchCmd.y = -(BOSS.commander.y1 - 1.6 + (dazed ? -0.15 : 0));
      this.hatchCmd.rotation = dazed ? 0.35 + Math.sin(this.time * 3) * 0.05 : 0;
    }
    this.headStars(v, bx + (BOSS.commander.x0 + BOSS.commander.x1) / 2, BOSS.commander.y1 + 0.2, dazed && name !== 'dazed');
    if (b.phase >= 2 || dying) {
      this.bossSmokeT -= fxDt;
      if (this.bossSmokeT <= 0) {
        this.bossSmokeT = dying ? 0.05 : b.phase >= 3 ? 0.09 : 0.14;
        this.fxd.smoke(bx + 2.2, 3.4, 1, dying ? 1.0 : 0.7, dying || b.phase >= 3 ? 0x5e5652 : 0x8a827c);
        if (b.phase >= 3 && Math.random() < 0.3) this.fxd.sparks(bx - 1 + Math.random() * 3, 2.4, 0, 2, 0xffc060);
      }
    }
    const flame = this.atlas.get('fx.flame');
    const fires = b.phase >= 3 || dying;
    for (let i = 0; i < this.flames.length; i++) {
      const f = this.flames[i];
      f.visible = fires && !!flame;
      if (!f.visible || !flame) continue;
      const fr = Math.floor(this.time / flame.dur + i * 3) % flame.n;
      f.texture = flame.frames[fr];
      f.anchor.set(flame.ax[fr], flame.ay[fr]);
      const ox = i === 0 ? 1.3 : -1.4;
      const oy = i === 0 ? 2.5 : 2.2;
      f.x = v.root.x + ox;
      f.y = v.root.y - oy;
      const sc = flame.scale * (i === 0 ? 1 : 0.8) * (dying ? 1.3 : 1);
      f.scale.set(sc);
    }
    if (b.cOut && !this.atlas.get('boss.death')) {
      this.commander.visible = true;
      this.commander.x = b.cx;
      this.commander.y = -b.cy;
      const air = Math.abs(b.cvy) > 0.01 || b.cy > 0.02;
      this.commander.rotation = air ? this.time * 9 : 0;
      this.cmdStars.visible = !air;
      this.cmdStars.x = b.cx;
      this.cmdStars.y = -(b.cy + 1.65);
    } else {
      this.commander.visible = false;
      this.cmdStars.visible = false;
    }
  }

  private drawRake(b: World['boss'], v: ActorView, bx: number, fxDt: number): void {
    const M = BOSS.mg;
    const tele = b.state === 'mgTele';
    const rake = b.state === 'mg';
    const nodTo = tele ? 2.2 * Math.min(1, b.st / 0.18) : rake ? 1.7 + 0.35 * Math.sin(this.time * 55) : 0;
    this.bossNod += (nodTo - this.bossNod) * Math.min(1, fxDt * (nodTo > this.bossNod ? 18 : 7));
    v.root.skew.y = 0;
    if (this.bossNod > 0.01 && v.root.visible) {
      const k = b.face * this.bossNod * (Math.PI / 180);
      v.root.skew.y = k;
      v.root.y -= -b.face * 0.8 * Math.sin(k);
    }
    const g = this.rakeG;
    g.clear();
    if (!tele && !rake) return;
    const front = bx + b.face * (BOSS.len / 2);
    const far = front + b.face * M.far;
    const near = front + b.face * M.near;
    const s = this.surface((far + near) / 2, 0.5);
    const gy = -(Number.isFinite(s) ? s : 0) - 0.02;
    const fl = Math.sin(this.time * 47) * Math.sin(this.time * 31.3) > -0.25 ? 1 : 0.35;
    const done = rake ? Math.min(1, b.count / Math.max(1, M.rounds - 1)) : 0;
    const from = far + (near - far) * done;
    const RED = 0xff4a30;
    const CORE = 0xffe0b0;
    const k = rake ? 0.45 : 1;
    g.moveTo(from, gy).lineTo(near, gy).stroke({ width: 0.1, color: RED, alpha: 0.4 * k * fl });
    g.moveTo(from, gy).lineTo(near, gy).stroke({ width: 0.025, color: CORE, alpha: 0.9 * k * fl });
    if (!tele) return;
    for (const x of [far, near]) {
      g.moveTo(x, gy + 0.03).lineTo(x, gy - 0.22).stroke({ width: 0.08, color: RED, alpha: 0.45 * fl });
      g.moveTo(x, gy + 0.03).lineTo(x, gy - 0.22).stroke({ width: 0.025, color: CORE, alpha: 0.9 * fl });
    }
    const u = ((b.st * 2) / M.windup) % 1;
    const x1 = far + (near - far) * u;
    const x0 = far + (near - far) * Math.max(0, u - 0.14);
    g.moveTo(x0, gy).lineTo(x1, gy).stroke({ width: 0.075, color: 0xffe2b8, alpha: 0.95 * fl });
    const mx = bx - b.face * M.muzzle[0];
    g.moveTo(mx, -M.muzzle[1]).lineTo(far, gy).stroke({ width: 0.02, color: RED, alpha: 0.4 * fl });
  }

  private cmdStarsUpdate(): void {
    if (!this.cmdStars.visible) return;
    const a = this.atlas.get('fx.stars');
    if (!a) {
      this.cmdStars.visible = false;
      return;
    }
    const fr = Math.floor(this.time / a.dur) % a.n;
    this.cmdStars.texture = a.frames[fr];
    this.cmdStars.anchor.set(a.ax[fr], a.ay[fr]);
    this.cmdStars.scale.set(a.scale * 0.8);
  }

  isBouncer(x: number, y: number): boolean {
    return this.geoView.pieceAt(x, y, 'bouncer', this.live()) >= 0;
  }

  get debugHero(): HeroView {
    return this.heroView;
  }
}

void GEO;
