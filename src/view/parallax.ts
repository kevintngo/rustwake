import { Container, ImageSource, Rectangle, Sprite, Texture } from 'pixi.js';
import type { BgPlace, LevelDef } from '../sim/types';
import { loadImage, resolveAsset } from './assets';
import { reduceMotion } from './comfort';
import { BG, bgLevel, dressing, layoutRows, riverBackName, riverBankName, riverName, riverStrips, type BgPlaceX } from './dressing';
import { zoneBackdrops } from './look';
import { gradient, type Tex } from './textures';
const LAYER_P: Record<string, number> = { sky: 0, clouds: 0.03, horizon: 0.06, far: 0.15, mid: 0.45, overlay: 0.45, near: 0.86, play: 1, ground: 1, fg: 1.4 };
const ZONE_FADE = new Set(['sky', 'clouds', 'horizon', 'far', 'mid', 'overlay']);
const BLEND = 12;
const SEAM_P = 0.25;
const SEAM_F = 1.5;
const SEAM_LAP = 2 * SEAM_F;
const SLICES = 32;
const PIECE_SPRITES = 112;
const SEAMS: Record<string, { x: number; fade?: number }> = {
  'B>C': { x: 149 },
  'C>D': { x: 206 },
  'D>E': { x: 256.75, fade: 259 },
};
const DISSOLVE = 6;
const GROUND_BLEND = 1.5;
const GROUND_SLICES = 24;
const SHORE_SLICES = 20;
const SHORE = 1.0;
const VERT = 0.5;
const FOOT_TUCK = 0.05;
const MIST_A = 0.12;
const MIST_H = 1.2;
const MIST_DROP = 0.3;
const GRID = 32;

const SKY_FALLBACK: Record<string, [number, string][]> = {
  sky_day: [
    [0, '#5f86b0'],
    [0.55, '#a9c4d0'],
    [1, '#e2e4c8'],
  ],
  sky_gold: [
    [0, '#5e5898'],
    [0.5, '#c48a9c'],
    [1, '#f0bc88'],
  ],
  sky: [
    [0, '#4f3f82'],
    [0.35, '#c0607a'],
    [0.7, '#ee9472'],
    [1, '#ffcc90'],
  ],
  dawn: [
    [0, '#55607a'],
    [0.45, '#9aa2b0'],
    [0.8, '#d8c4b0'],
    [1, '#f0d4b4'],
  ],
};
const GROUND_TINT: Record<string, number> = { path: 0xe2cca4, bank: 0xc4beb0, bridge: 0xa8845c, flagstone: 0xd0cdc4, grass: 0xc8bc8a, sand: 0xe4b4a0, deck: 0xb08070, dock: 0xb89078 };
const BACKDROP: Record<string, number> = { A: 0x1f2e26, B: 0x223236, C: 0x29283a, D: 0x33292a, E: 0x2a2140 };

interface TexEntry {
  state: 'idle' | 'loading' | 'ready' | 'missing';
  t: Texture | null;
  zones: Set<number>;
  slices: Texture[] | null;
  subs: Map<string, Texture>;
}

interface Piece {
  name: string;
  layer: string;
  p: number;
  X: number;
  X1: number;
  units: number;
  base: number;
  flip: boolean;
  alpha: number;
  tile: boolean;
  infinite: boolean;
  aspect: number;
  sprites: Sprite[];
  parent: Container;
  fade: number;
  drift: number;
  zones: number[];
  add: boolean;
  top: boolean;
  vtile: boolean;
  vrep: number;
  pin: boolean;
  seam: boolean;
  cl: number;
  cr: number;
  repeat: boolean;
  stream: boolean;
  every: number;
  at: number;
  arrive: { run: number; dx: number } | null;
  openName: string;
  under: number;
  hard: boolean;
  ship: boolean;
  foot: number;
}

interface Strip {
  name: string;
  kind: string;
  x0: number;
  x1: number;
  X: number;
  X1: number;
  blendIn: boolean;
  shoreIn: boolean;
  shoreOut: boolean;
  shore: Sprite[];
  units: number;
  base: number;
  aspect: number;
  sprites: Sprite[];
  slices: Sprite[];
  fallback: Sprite;
}

export interface Rect {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

interface Mote {
  s: Sprite;
  x: number;
  y: number;
  vx: number;
  vy: number;
  ph: number;
}

interface Glint {
  s: Sprite;
  t: number;
  life: number;
  X: number;
  y: number;
}

interface Pit {
  x0: number;
  x1: number;
  s: Sprite;
}

export class Parallax {
  readonly root = new Container();
  readonly fgRoot = new Container();
  readonly riverSlot = new Container();
  private bankP = -1;
  private readonly pinned = riverStrips();
  private readonly layers = new Map<string, Container>();
  private readonly pieces: Piece[] = [];
  private readonly skies: Piece[] = [];
  private readonly skyFallback = new Map<string, Texture>();
  private readonly strips: Strip[] = [];
  private readonly entries = new Map<string, TexEntry>();
  private readonly zoneNames: string[][] = [];
  private readonly zoneW: Float32Array;
  private readonly backdropCol: number[];
  private readonly seamX: Float32Array;
  private readonly fadeX: Float32Array;
  private readonly held: Uint8Array;
  private readonly zoneE: number;
  private readonly welds: [number, number, number, number][];
  private readonly grids = new Map<Texture, Uint8Array>();
  private half = false;
  get isHalf(): boolean {
    return this.half;
  }
  private lazy = true;
  private hasShaftArt = false;
  private seaFallback: Sprite;
  private readonly haze: Sprite;
  private readonly below: Sprite;
  private readonly belowFill: Sprite;
  private readonly backdrop: Sprite;
  private readonly backdropTop: Sprite;
  private readonly pits: Pit[] = [];
  private readonly shafts: { s: Sprite; at: number; p: number; w: number; ph: number }[] = [];
  private readonly motes: Mote[] = [];
  private readonly glints: Glint[] = [];
  private seed = 1;
  private sunPath: { X: number; p: number; top: number; h: number } | null = null;
  private ground0 = 0;
  private groundNow = 0;
  private ppuNow = 1;
  private viewH = 0;
  private streamS = 0;
  private readonly staleSubs: Texture[] = [];
  private readonly frameSubs = new Map<string, Texture[]>();
  private streamLeft = Infinity;
  private gateOpen = false;
  private groundPieces = false;
  static maxTexture = 16384;
  readonly seaBack = new Container();
  readonly seaFront = new Container();
  readonly skyFx = new Container();
  seaFills = false;
  private shipRot = 0;
  private shipPx = 0;
  private shipPy = 0;
  private dawn = 0;
  private readonly dawnName: string | null;
  private readonly dawnSpr: Sprite;
  private dawnFallback: Texture | null = null;
  private readonly crossSkies: { name: string; spr: Sprite; zones: number[]; x0: number; x1: number; fade: number }[] = [];

  constructor(
    private readonly level: LevelDef,
    tex: Tex,
  ) {
    this.zoneW = new Float32Array(level.zones.length);
    const fileBack = zoneBackdrops(level.zones.map((z) => z.id));
    this.backdropCol = level.zones.map((z, i) => fileBack[i] ?? BACKDROP[z.id] ?? 0x241c30);
    const nz = level.zones.length;
    this.seamX = new Float32Array(Math.max(0, nz - 1));
    this.fadeX = new Float32Array(Math.max(0, nz - 1));
    this.held = new Uint8Array(Math.max(0, nz - 1));
    for (let i = 0; i + 1 < nz; i++) {
      const a = level.zones[i];
      const b = level.zones[i + 1];
      const s = SEAMS[a.id + '>' + b.id];
      const x = Math.max(a.x0 + 1, Math.min(b.x1 - 1, s?.x ?? b.x0));
      this.seamX[i] = x;
      this.fadeX[i] = Math.max(a.x0 + 1, Math.min(b.x1 - 1, s?.fade ?? x));
    }
    this.zoneE = level.zones.findIndex((z) => z.id === 'E');
    this.backdrop = new Sprite(tex.white);
    this.backdropTop = new Sprite(tex.fade);
    for (const n of ['sky', 'backdrop', 'clouds', 'horizon', 'far', 'mid', 'overlay', 'near', 'haze', 'play', 'ground']) {
      const c = new Container();
      this.layers.set(n, c);
      this.root.addChild(c);
    }
    this.root.addChildAt(this.riverSlot, this.root.getChildIndex(this.layers.get('near')!));
    this.root.addChildAt(this.seaBack, this.root.getChildIndex(this.layers.get('mid')!));
    this.root.addChildAt(this.seaFront, this.root.getChildIndex(this.layers.get('ground')!));
    this.root.addChildAt(this.skyFx, this.root.getChildIndex(this.layers.get('horizon')!));
    this.layers.get('backdrop')!.addChild(this.backdropTop, this.backdrop);
    for (let i = 0; i < level.zones.length; i++) this.zoneNames.push([]);
    this.seaFallback = new Sprite(tex.seaGrad);
    this.seaFallback.visible = false;
    this.layers.get('horizon')!.addChild(this.seaFallback);
    this.haze = new Sprite(tex.haze);
    this.haze.tint = 0xffe2c0;
    this.layers.get('haze')!.addChild(this.haze);
    this.belowFill = new Sprite(tex.white);
    this.belowFill.tint = 0x1d1430;
    this.below = new Sprite(tex.fade);
    this.below.tint = 0x1d1430;
    for (const [at, p, w] of level.ambient?.shafts ?? []) {
      const s = new Sprite(tex.shaft);
      s.blendMode = 'add';
      s.tint = 0xffe2b0;
      s.anchor.set(0.5, 0);
      s.visible = false;
      this.layers.get('overlay')!.addChild(s);
      this.shafts.push({ s, at, p, w, ph: at * 0.37 });
    }
    for (let i = 0; i < 22; i++) {
      const s = new Sprite(tex.dot);
      s.blendMode = 'add';
      s.tint = 0xfff0c0;
      this.layers.get('haze')!.addChild(s);
      this.motes.push({ s, x: this.rand(), y: this.rand(), vx: (this.rand() - 0.3) * 0.02, vy: (this.rand() - 0.6) * 0.012, ph: this.rand() * 6 });
    }
    for (let i = 0; i < 10; i++) {
      const s = new Sprite(tex.streak);
      s.blendMode = 'add';
      s.tint = 0xfff0d0;
      s.anchor.set(0.5);
      s.visible = false;
      this.layers.get('horizon')!.addChild(s);
      this.glints.push({ s, t: 0, life: 0, X: 0, y: 0 });
    }
    const dr = dressing(level);
    this.welds = dr.welds;
    this.build(dr.places, tex);
    const zi = (id: string): number => level.zones.findIndex((q) => q.id === id);
    let dawnName: string | null = null;
    for (const [n, d] of Object.entries(BG)) {
      if (d.layer !== 'sky') continue;
      for (const r of layoutRows(n)) {
        const rr = r as { cross?: { x0?: number; x1?: number; fade?: number }; state?: string };
        if (rr.state === 'dawn') dawnName = n;
        const c = rr.cross;
        if (!c || typeof c.x0 !== 'number' || typeof c.x1 !== 'number') continue;
        const spr = new Sprite(Texture.EMPTY);
        spr.visible = false;
        this.layers.get('sky')!.addChild(spr);
        const zones = (r.zones ?? []).map(zi).filter((z) => z >= 0);
        this.crossSkies.push({ name: n, spr, zones, x0: c.x0, x1: c.x1, fade: Math.max(0.01, c.fade ?? 8) });
        for (const z of zones) this.need(n, z);
      }
    }
    this.dawnName = dawnName ?? Object.keys(BG).find((n) => BG[n].layer === 'sky' && /dawn/.test(n)) ?? null;
    this.dawnSpr = new Sprite(Texture.EMPTY);
    this.dawnSpr.visible = false;
    this.layers.get('sky')!.addChild(this.dawnSpr);
    if (this.dawnName) for (const id of BG[this.dawnName].zones ?? []) {
      const z = zi(id);
      if (z >= 0) this.need(this.dawnName, z);
    }
    const bank = riverBankName();
    const bd = bank ? BG[bank] : undefined;
    if (bd) this.bankP = this.pieces.find((pc) => pc.name === bank)?.p ?? bd.parallax ?? LAYER_P[bd.layer] ?? LAYER_P.mid;
    const sea = this.pieces.find((pc) => !pc.tile && typeof BG[pc.name]?.sunx === 'number');
    if (sea) {
      const wU = sea.units * sea.aspect;
      const X = sea.X + (BG[sea.name].sunx! - 0.5) * wU * (sea.flip ? -1 : 1);
      this.sunPath = { X, p: sea.p, top: sea.base + sea.units, h: sea.units };
      for (const pc of this.pieces) {
        if (pc.name !== 'sun' || pc.tile) continue;
        pc.X = X;
        pc.p = sea.p;
      }
    }
  }

  private rand(): number {
    this.seed = (this.seed * 16807) % 2147483647;
    return (this.seed - 1) / 2147483646;
  }

  private zoneOf(x: number): number {
    const zs = this.level.zones;
    for (let i = 0; i < zs.length; i++) if (x < zs[i].x1) return i;
    return zs.length - 1;
  }

  private need(name: string, zone: number): void {
    let e = this.entries.get(name);
    if (!e) {
      e = { state: BG[name] ? 'idle' : 'missing', t: null, zones: new Set(), slices: null, subs: new Map() };
      this.entries.set(name, e);
    }
    if (!e.zones.has(zone)) {
      e.zones.add(zone);
      this.zoneNames[zone].push(name);
    }
  }

  private footLines(): void {
    const grounded = (q: Piece): boolean => (q.layer === 'mid' || q.layer === 'near') && !q.top && q.base <= 0.05;
    const level1 = this.level.id === 'l1' || bgLevel() === 1;
    for (const piece of this.pieces) {
      if (piece.layer !== 'mid' && piece.layer !== 'near') continue;
      if (level1) {
        piece.foot = grounded(piece) ? piece.base : NaN;
        continue;
      }
      if (piece.top) continue;
      let foot = NaN;
      for (const q of this.pieces) {
        if (!grounded(q) || Math.abs(q.p - piece.p) > 0.005 || !q.zones.some((z) => piece.zones.includes(z))) continue;
        if (!(q.base <= foot)) foot = q.base;
      }
      piece.foot = foot;
    }
  }

  private build(places: BgPlace[], tex: Tex): void {
    const zs = this.level.zones;
    for (const b of places) this.addPiece(b);
    this.footLines();
    this.hasShaftArt = this.pieces.some((p) => p.name === 'shafts');
    const g = this.layers.get('ground')!;
    this.groundPieces = this.pieces.some((p) => p.layer === 'ground');
    const ground = this.groundPieces ? [] : this.level.ground;
    const water = (this.level as { water?: { x0: number; x1: number }[] }).water ?? [];
    for (let i = 0; i + 1 < ground.length; i++) {
      const a = ground[i].x1;
      const b = ground[i + 1].x0;
      if (b - a < 0.05) continue;
      if (water.some((w) => w.x0 <= a + 0.05 && w.x1 >= b - 0.05)) continue;
      const s = new Sprite(tex.fade);
      s.tint = 0x140e22;
      s.visible = false;
      this.pits.push({ x0: a, x1: b, s });
    }
    ground.forEach((gd, i) => {
      const name = 'ground_' + gd.kind;
      const d = BG[name];
      for (let z = 0; z < zs.length; z++) if (gd.x1 > zs[z].x0 - BLEND && gd.x0 < zs[z].x1 + BLEND) this.need(name, z);
      const prev = ground[i - 1];
      const next = ground[i + 1];
      const blendIn = !!prev && Math.abs(prev.x1 - gd.x0) < 0.05;
      const blendOut = !!next && Math.abs(next.x0 - gd.x1) < 0.05;
      const shoreIn = !blendIn && water.some((wr) => Math.abs(wr.x1 - gd.x0) < 0.05);
      const shoreOut = !blendOut && water.some((wr) => Math.abs(wr.x0 - gd.x1) < 0.05);
      const fallback = new Sprite(tex.white);
      fallback.visible = false;
      fallback.tint = GROUND_TINT[gd.kind] ?? 0xc8b8a0;
      const strip: Strip = {
        name,
        kind: gd.kind,
        x0: gd.x0,
        x1: gd.x1,
        X: blendIn ? gd.x0 - GROUND_BLEND / 2 : shoreIn ? gd.x0 - SHORE : gd.x0,
        X1: blendOut ? gd.x1 + GROUND_BLEND / 2 : shoreOut ? gd.x1 + SHORE : gd.x1,
        blendIn,
        shoreIn,
        shoreOut,
        shore: [],
        units: d?.units ?? 3.5,
        base: d?.base ?? -2.8,
        aspect: d ? d.w / d.h : 3.2,
        sprites: [],
        slices: [],
        fallback,
      };
      g.addChild(fallback);
      for (let k = 0; k < 9; k++) {
        const s = new Sprite();
        s.visible = false;
        g.addChild(s);
        strip.sprites.push(s);
      }
      for (let k = 0; k < GROUND_SLICES; k++) {
        const s = new Sprite();
        s.visible = false;
        g.addChild(s);
        strip.slices.push(s);
      }
      const nShore = (shoreIn ? 2 * SHORE_SLICES : 0) + (shoreOut ? 2 * SHORE_SLICES : 0);
      for (let k = 0; k < nShore; k++) {
        const s = new Sprite();
        s.visible = false;
        g.addChild(s);
        strip.shore.push(s);
      }
      this.strips.push(strip);
    });
    for (const river of [riverName(), riverBackName()]) {
      if (river) for (const wr of water) for (let z = 0; z < zs.length; z++) if (wr.x1 > zs[z].x0 - BLEND && wr.x0 < zs[z].x1 + BLEND) this.need(river, z);
    }
    if (bgLevel() > 1 && !water.length) {
      for (const [name, d] of Object.entries(BG)) {
        if (d.kind !== 'water' && d.kind !== 'water_back') continue;
        for (const id of d.zones ?? []) {
          const z = zs.findIndex((q) => q.id === id);
          if (z >= 0) this.need(name, z);
        }
      }
    }
    for (const [name, d] of Object.entries(BG)) {
      if (d.kind !== 'swell') continue;
      for (const id of d.zones ?? []) {
        const z = zs.findIndex((q) => q.id === id);
        if (z >= 0) this.need(name, z);
      }
    }
    for (const p of this.pits) g.addChild(p.s);
    g.addChild(this.belowFill);
    g.addChild(this.below);
  }

  private addPiece(b: BgPlace): void {
    const d = BG[b.name];
    const zs = this.level.zones;
    let zones: number[];
    if (b.zones?.length) zones = b.zones.map((id) => zs.findIndex((z) => z.id === id)).filter((i) => i >= 0);
    else zones = [this.zoneOf(b.x0 ?? b.at)];
    const layerName = d?.layer ?? (b.name.startsWith('sky') ? 'sky' : '');
    if (layerName === 'sky') {
      if (!this.skyFallback.has(b.name)) this.skyFallback.set(b.name, gradient(SKY_FALLBACK[b.name] ?? SKY_FALLBACK.sky_day));
      const s = new Sprite(this.skyFallback.get(b.name)!);
      s.visible = false;
      this.layers.get('sky')!.addChild(s);
      const piece: Piece = { name: b.name, layer: 'sky', p: 0, X: 0, X1: 0, units: 0, base: 0, flip: false, alpha: 1, tile: false, infinite: false, aspect: 1, sprites: [s], parent: this.layers.get('sky')!, fade: 1, drift: 0, zones, add: false, top: false, vtile: false, vrep: 0, pin: false, seam: false, cl: -Infinity, cr: Infinity, repeat: false, stream: false, every: 0, at: 0, arrive: null, openName: '', under: 0, foot: NaN, hard: false, ship: false };
      this.skies.push(piece);
      for (const z of zones) this.need(b.name, z);
      return;
    }
    if (!d) return;
    for (const z of zones) this.need(b.name, z);
    const layer = d.layer === 'shafts' ? 'overlay' : d.layer;
    const p = layer === 'play' ? 1 : (b.p ?? d.parallax ?? LAYER_P[layer] ?? 0.5);
    const bx = b as BgPlaceX;
    const repeat = d.tile === 'repeat';
    const tile = d.tile === 'mirror' || repeat;
    const stream = !!bx.stream;
    const every = typeof bx.every === 'number' && bx.every > 0 ? bx.every : 0;
    const arrive = bx.arrive && typeof bx.arrive.run === 'number' ? { run: bx.arrive.run, dx: bx.arrive.dx ?? 0 } : null;
    const infinite = tile && b.x0 === undefined && b.x1 === undefined;
    const hard = !!bx.hard;
    const ship = !!(d as { ship?: unknown }).ship || !!bx.ship;
    const X = tile && !infinite ? (b.x0 ?? b.at) * p : b.at * p;
    const X1 = tile && !infinite ? (b.x1 ?? b.at + 20) * p : 0;
    const units = b.h ?? d.units;
    const base = b.base ?? d.base;
    const flip = !!b.flip;
    const alpha = b.alpha ?? (layer === 'overlay' ? 0.4 : 1);
    const same = this.pieces.find(
      (o) =>
        o.name === b.name &&
        o.layer === layer &&
        o.p === p &&
        o.X === X &&
        o.X1 === X1 &&
        o.units === units &&
        o.base === base &&
        o.flip === flip &&
        o.alpha === alpha &&
        o.tile === tile &&
        o.infinite === infinite &&
        o.stream === stream &&
        o.every === every &&
        o.hard === hard &&
        o.ship === ship &&
        !o.arrive &&
        !arrive,
    );
    if (same && zones.every((z) => z === same.zones[same.zones.length - 1] + 1 || same.zones.includes(z))) {
      for (const z of zones) if (!same.zones.includes(z)) same.zones.push(z);
      return;
    }
    const parent = new Container();
    (layer === 'fg' ? this.fgRoot : this.layers.get(layer) ?? this.layers.get('mid')!).addChild(parent);
    const pin = this.pinned.has(b.name) && d.tile !== 'mirror';
    const openName = d.open && BG[d.open] ? d.open : '';
    if (openName) for (const z of zones) this.need(openName, z);
    this.pieces.push({
      name: b.name,
      layer,
      p,
      X,
      X1,
      units,
      base,
      flip,
      alpha,
      tile,
      infinite,
      aspect: d.w / d.h,
      sprites: [],
      parent,
      fade: 1,
      drift: layer === 'clouds' ? (b.name.endsWith('_b') ? 0.11 : 0.06) : 0,
      zones,
      add: layer === 'overlay' || d.blend === 'add',
      top: d.anchor === 'top',
      vtile: !!(d as { vtile?: unknown; tileY?: unknown }).vtile || (d as { tileY?: unknown }).tileY === 'up' || d.tile === 'vertical' || d.tile === 'up',
      vrep: typeof d.vrep === 'number' && d.vrep > 0.2 && d.vrep < d.units ? d.vrep : 0,
      pin,
      seam: p >= SEAM_P && (layer !== 'fg' || tile) && !pin && !arrive,
      cl: -Infinity,
      cr: Infinity,
      repeat,
      stream,
      every,
      at: b.at,
      arrive,
      openName,
      under: d.anchor_line === 'underside' && typeof d.underside?.y === 'number' ? d.underside.y : 0,
      foot: NaN,
      hard,
      ship,
    });
  }

  setStream(S: number, left = Infinity): void {
    this.streamS = Number.isFinite(S) ? S : 0;
    this.streamLeft = left >= 0 ? left : 0;
  }

  setGateOpen(open: boolean): void {
    this.gateOpen = open;
  }

  setShipTilt(rad: number, px: number, py: number): void {
    this.shipRot = Number.isFinite(rad) ? rad : 0;
    this.shipPx = px;
    this.shipPy = py;
  }

  setDawn(t: number): void {
    this.dawn = Math.max(0, Math.min(1, Number.isFinite(t) ? t : 0));
  }

  get streamRun(): number {
    return this.streamS;
  }

  destroy(): void {
    for (const e of this.entries.values()) {
      if (e.slices) for (const s of e.slices) s.destroy(false);
      for (const s of e.subs.values()) s.destroy(false);
      e.subs.clear();
      e.slices = null;
      if (e.t) this.grids.delete(e.t);
      e.t?.destroy(true);
      e.t = null;
      e.state = 'idle';
    }
    for (const t of this.skyFallback.values()) t.destroy(true);
    this.skyFallback.clear();
    this.dawnFallback?.destroy(true);
    this.dawnFallback = null;
    this.root.destroy({ children: true });
    this.fgRoot.destroy({ children: true });
  }

  async load(half: boolean, lazy: boolean, x: number, onProgress: (f: number) => void): Promise<void> {
    this.half = half;
    this.lazy = lazy;
    const z = this.zoneOf(x);
    const names = new Set<string>();
    const zones = lazy ? [z] : this.level.zones.map((_, i) => i);
    for (const i of zones) for (const n of this.zoneNames[i]) names.add(n);
    const list = [...names];
    let done = 0;
    await Promise.all(
      list.map(async (n) => {
        await this.fetch(n);
        done++;
        onProgress(done / Math.max(1, list.length));
      }),
    );
    if (!list.length) onProgress(1);
    if (lazy) this.request(z + 1);
  }

  async ensure(x: number): Promise<void> {
    const z = this.zoneOf(x);
    await Promise.all(this.zoneNames[z].map((n) => this.fetch(n)));
  }

  private fetch(name: string): Promise<void> {
    const e = this.entries.get(name);
    if (!e || e.state === 'ready' || e.state === 'missing') return Promise.resolve();
    if (e.state === 'loading') return new Promise((res) => this.waitFor(name, res));
    e.state = 'loading';
    const d = BG[name];
    const r = d ? resolveAsset(d.file, this.half || d.w > Parallax.maxTexture) : null;
    if (!r) {
      e.state = 'missing';
      return Promise.resolve();
    }
    return loadImage(r.url).then((img) => {
      if (e.state !== 'loading') return;
      if (!img) {
        e.state = 'missing';
        return;
      }
      const src = new ImageSource({ resource: img, autoGenerateMipmaps: true, scaleMode: 'linear' });
      e.t = new Texture({ source: src });
      const grid = lumaGrid(img);
      if (grid) this.grids.set(e.t, grid);
      e.state = 'ready';
    });
  }

  private waitFor(name: string, res: () => void): void {
    const e = this.entries.get(name);
    if (!e || e.state !== 'loading') res();
    else setTimeout(() => this.waitFor(name, res), 50);
  }

  private request(z: number): void {
    if (z < 0 || z >= this.zoneNames.length) return;
    for (const n of this.zoneNames[z]) {
      const e = this.entries.get(n)!;
      if (e.state === 'idle') void this.fetch(n);
    }
  }

  private zoneReady(z: number): boolean {
    for (const n of this.zoneNames[z]) {
      const s = this.entries.get(n)!.state;
      if (s === 'idle' || s === 'loading') return false;
    }
    return true;
  }

  private free(z: number): void {
    for (const [name, e] of this.entries) {
      if (e.state !== 'ready') continue;
      let keep = false;
      for (const k of e.zones) if (k >= z - 1) keep = true;
      if (keep) continue;
      for (const p of this.pieces) if (p.name === name) for (const s of p.sprites) {
        s.texture = Texture.EMPTY;
        s.visible = false;
      }
      for (const st of this.strips) if (st.name === name) {
        for (const s of st.sprites) {
          s.texture = Texture.EMPTY;
          s.visible = false;
        }
        for (const s of st.slices) {
          s.texture = Texture.EMPTY;
          s.visible = false;
        }
      }
      if (e.slices) for (const s of e.slices) s.destroy(false);
      for (const s of e.subs.values()) s.destroy(false);
      e.subs.clear();
      e.slices = null;
      if (e.t) this.grids.delete(e.t);
      e.t?.destroy(true);
      e.t = null;
      e.state = 'idle';
    }
  }

  picture(name: string): Texture | null {
    return this.tex(name);
  }

  private tex(name: string): Texture | null {
    const e = this.entries.get(name);
    return e && e.state === 'ready' ? e.t : null;
  }

  private frameOf(name: string, t: Texture, n: number, k: number): Texture {
    let a = this.frameSubs.get(name);
    if (!a || a[0]?.source !== t.source) {
      for (const s of a ?? []) this.staleSubs.push(s);
      const h = t.frame.height / n;
      a = [];
      for (let i = 0; i < n; i++) a.push(new Texture({ source: t.source, frame: new Rectangle(t.frame.x, t.frame.y + i * h, t.frame.width, h) }));
      this.frameSubs.set(name, a);
    }
    return a[((k % n) + n) % n];
  }

  private pieceSprite(piece: Piece, i: number, t: Texture): Sprite {
    let s = piece.sprites[i];
    if (!s) {
      s = new Sprite(t);
      if (piece.add) s.blendMode = 'add';
      piece.parent.addChild(s);
      piece.sprites.push(s);
    }
    if (s.texture !== t) s.texture = t;
    s.visible = true;
    return s;
  }

  private weight(zones: number[]): number {
    let w = 0;
    for (const z of zones) w += this.zoneW[z];
    return w > 1 ? 1 : w;
  }

  layerGround(p: number, gy = this.groundNow): number {
    return this.ground0 + (gy - this.ground0) * Math.min(1, p) * VERT;
  }

  riverTopY(topU: number, gy: number, groundY0: number, sy: number, ppu: number): number {
    if (this.bankP < 0) return gy + sy - topU * ppu;
    const p = Math.min(1, this.bankP);
    return groundY0 + (gy - groundY0) * p * VERT - topU * ppu + sy * p;
  }

  update(camC: number, viewW: number, viewH: number, ppu: number, groundY0: number, gy: number, time: number, dt: number, shakeX: number, shakeY: number, actors: Rect[], nActors: number): void {
    this.ground0 = groundY0;
    this.groundNow = gy;
    this.ppuNow = ppu;
    this.viewH = viewH;
    for (const t of this.staleSubs) t.destroy(false);
    this.staleSubs.length = 0;
    const cx = viewW / 2;
    const zs = this.level.zones;
    const cur = this.zoneOf(camC);

    if (this.lazy) {
      this.request(cur);
      this.request(cur + 1);
      if (cur >= 2) this.free(cur);
    }

    let fadeC = camC;
    let hold = false;
    for (let k = 1; k < zs.length; k++) {
      const h = hold || (k >= Math.max(1, cur) && !this.zoneReady(k));
      this.held[k - 1] = h ? 1 : 0;
      if (h && !hold) {
        hold = true;
        fadeC = Math.min(fadeC, this.fadeX[k - 1] - DISSOLVE / 2);
      }
    }
    for (let i = 0; i < zs.length; i++) {
      const lo = i === 0 ? -1e9 : this.fadeX[i - 1] - DISSOLVE / 2;
      const hi = i === zs.length - 1 ? 1e9 : this.fadeX[i] + DISSOLVE / 2;
      const a = Math.min(1, Math.max(0, (fadeC - lo) / DISSOLVE));
      const b = Math.min(1, Math.max(0, (hi - fadeC) / DISSOLVE));
      this.zoneW[i] = a * b;
    }
    for (const pc of this.pieces) {
      if (!pc.seam) continue;
      let z0 = zs.length;
      let z1 = -1;
      for (const z of pc.zones) {
        if (z < z0) z0 = z;
        if (z > z1) z1 = z;
      }
      if (z1 < 0) continue;
      pc.cl = z0 > 0 ? (this.held[z0 - 1] ? Infinity : this.seamX[z0 - 1] * pc.p) : -Infinity;
      pc.cr = z1 < zs.length - 1 && !this.held[z1] ? this.seamX[z1] * pc.p + SEAM_LAP : Infinity;
    }

    let cum = 0;
    for (const sk of this.skies) {
      const s = sk.sprites[0];
      const w = this.weight(sk.zones);
      if (w <= 0.001) {
        s.visible = false;
        continue;
      }
      const t = this.tex(sk.name) ?? this.skyFallback.get(sk.name)!;
      if (s.texture !== t) s.texture = t;
      s.visible = true;
      s.alpha = cum <= 0 ? 1 : w / (cum + w);
      cum += w;
      const isArt = t !== this.skyFallback.get(sk.name);
      const bottom = Math.max(groundY0 + 30, viewH + 6);
      if (isArt) {
        const tw = t.width;
        const th = t.height;
        const hNeed = Math.max(bottom + 10, 13 * ppu);
        const sc = Math.max(viewW / tw, hNeed / th);
        s.scale.set(sc);
        s.x = cx - (tw * sc) / 2;
        s.y = bottom - th * sc + shakeY * 0.1;
      } else {
        s.scale.set(1);
        s.x = 0;
        s.y = 0;
        s.width = viewW;
        s.height = bottom;
      }
    }

    const bottomS = Math.max(groundY0 + 30, viewH + 6);
    const fitSky = (sp: Sprite, t: Texture): void => {
      const sc = Math.max(viewW / t.width, Math.max(bottomS + 10, 13 * ppu) / t.height);
      sp.scale.set(sc);
      sp.x = cx - (t.width * sc) / 2;
      sp.y = bottomS - t.height * sc + shakeY * 0.1;
    };
    for (const cs of this.crossSkies) {
      const pos = camC + this.streamS;
      const d = pos < cs.x0 ? cs.x0 - pos : pos > cs.x1 ? pos - cs.x1 : 0;
      const a = Math.max(0, 1 - d / cs.fade) * this.weight(cs.zones);
      const t = a > 0.002 ? this.tex(cs.name) : null;
      cs.spr.visible = !!t;
      if (!t) continue;
      if (cs.spr.texture !== t) cs.spr.texture = t;
      fitSky(cs.spr, t);
      cs.spr.alpha = a;
    }

    const ds = this.dawnSpr;
    ds.visible = this.dawn > 0.002;
    if (ds.visible) {
      let t = this.dawnName ? this.tex(this.dawnName) : null;
      if (!t) t = this.dawnFallback ??= gradient(SKY_FALLBACK.dawn);
      if (ds.texture !== t) ds.texture = t;
      const bottom = Math.max(groundY0 + 30, viewH + 6);
      const isArt = t !== this.dawnFallback;
      const sc = isArt ? Math.max(viewW / t.width, Math.max(bottom + 10, 13 * ppu) / t.height) : 1;
      ds.scale.set(sc);
      ds.x = isArt ? cx - (t.width * sc) / 2 : 0;
      ds.y = isArt ? bottom - t.height * sc + shakeY * 0.1 : 0;
      if (!isArt) {
        ds.width = viewW;
        ds.height = bottom;
      }
      ds.alpha = this.dawn;
    }
    this.layers.get('clouds')!.alpha = 1 - 0.7 * this.dawn;

    let br = 0;
    let bg = 0;
    let bb = 0;
    let bw = 0;
    for (let i = 0; i < zs.length; i++) {
      const w = this.zoneW[i];
      if (w <= 0) continue;
      const c = this.backdropCol[i];
      br += ((c >> 16) & 255) * w;
      bg += ((c >> 8) & 255) * w;
      bb += (c & 255) * w;
      bw += w;
    }
    if (bw > 0) {
      const tint = (Math.round(br / bw) << 16) | (Math.round(bg / bw) << 8) | Math.round(bb / bw);
      const top = this.layerGround(LAYER_P.far, gy) + 0.25 * ppu + shakeY * 0.15;
      this.backdrop.tint = tint;
      this.backdrop.x = -10;
      this.backdrop.width = viewW + 20;
      this.backdrop.y = top;
      this.backdrop.height = Math.max(0, viewH - top + 20);
      this.backdrop.visible = this.backdrop.height > 0;
      this.backdropTop.tint = tint;
      this.backdropTop.x = -10;
      this.backdropTop.width = viewW + 20;
      this.backdropTop.height = 1.4 * ppu;
      this.backdropTop.y = top - 1.4 * ppu + 1;
      this.backdropTop.visible = top < viewH;
    }

    const wE = this.zoneE >= 0 ? this.zoneW[this.zoneE] : 0;
    const seaMissing = this.entries.get('sea')?.state === 'missing' || !this.entries.has('sea');
    this.seaFallback.visible = seaMissing && wE > 0.01;
    if (this.seaFallback.visible) {
      this.seaFallback.x = 0;
      this.seaFallback.y = this.layerGround(LAYER_P.horizon, gy) - 2.6 * ppu;
      this.seaFallback.width = viewW;
      this.seaFallback.height = 3.2 * ppu;
      this.seaFallback.alpha = wE;
    }

    for (const piece of this.pieces) {
      if (piece.ship) {
        const pr = piece.parent;
        pr.rotation = this.shipRot;
        pr.pivot.set(this.shipRot ? this.shipPx : 0, this.shipRot ? this.shipPy : 0);
        pr.position.set(this.shipRot ? this.shipPx : 0, this.shipRot ? this.shipPy : 0);
      }
      if (piece.layer === 'fg' && piece.tile) this.place(piece, camC, viewW, ppu, gy, time, shakeX * piece.p, shakeY);
      else if (piece.layer === 'fg') this.placeFg(piece, camC, viewW, ppu, gy, shakeX, shakeY, actors, nActors, dt);
      else if (piece.layer === 'play' || piece.layer === 'ground') this.place(piece, camC, viewW, ppu, gy, time, shakeX, shakeY);
      else if (piece.pin) this.placePinned(piece, camC, viewW, ppu, gy, groundY0, shakeX, shakeY);
      else {
        let lg = this.layerGround(piece.p, gy);
        const sp = shakeY * Math.min(1, piece.p);
        if (!Number.isNaN(piece.foot)) lg = Math.max(lg, gy + shakeY - sp + (piece.foot + FOOT_TUCK) * ppu);
        this.place(piece, camC, viewW, ppu, lg, time, shakeX * piece.p, sp);
      }
    }

    for (const sh of this.shafts) {
      const z = this.zoneOf(sh.at);
      const w = this.zoneW[z];
      const x = cx + (sh.at - camC) * sh.p * ppu + shakeX * sh.p;
      const wp = sh.w * ppu;
      const vis = !this.hasShaftArt && w > 0.01 && x > -wp * 2 && x < viewW + wp * 2;
      sh.s.visible = vis;
      if (!vis) continue;
      const lg = this.layerGround(sh.p, gy);
      sh.s.x = x;
      sh.s.y = lg - 9.5 * ppu;
      sh.s.width = wp;
      sh.s.height = 9.5 * ppu;
      sh.s.rotation = -0.32;
      sh.s.alpha = (0.1 + 0.05 * Math.sin(time * 0.7 + sh.ph)) * w;
    }

    this.haze.x = -20;
    this.haze.width = viewW + 40;
    this.haze.height = (MIST_H + MIST_DROP) * ppu;
    this.haze.y = gy + MIST_DROP * ppu - this.haze.height + 2 + shakeY;
    this.haze.alpha = MIST_A;

    for (const m of this.motes) {
      m.x += m.vx * dt;
      m.y += m.vy * dt + Math.sin(time * 0.6 + m.ph) * 0.0006;
      if (m.x > 1.05) m.x -= 1.1;
      if (m.x < -0.05) m.x += 1.1;
      if (m.y < -0.05) m.y += 1.0;
      if (m.y > 0.95) m.y -= 1.0;
      m.s.x = m.x * viewW;
      m.s.y = m.y * Math.min(viewH, gy);
      const sz = Math.max(3, ppu * 0.07) * (0.7 + 0.3 * Math.sin(m.ph * 3));
      m.s.width = m.s.height = sz;
      m.s.alpha = 0.25 + 0.2 * Math.sin(time * 1.3 + m.ph);
    }

    const sp = this.sunPath;
    const hg = this.layerGround(sp ? sp.p : LAYER_P.horizon, gy);
    const gp = sp ? sp.p : 0.06;
    for (const gl of this.glints) {
      if (gl.life <= 0) {
        if (wE > 0.2 && this.rand() < dt * 3) {
          gl.life = 0.6 + this.rand() * 0.9;
          gl.t = 0;
          if (sp) {
            const down = this.rand() * this.rand() * sp.h * 0.55;
            gl.y = sp.top - 0.06 - down;
            gl.X = sp.X + (this.rand() - 0.5) * (0.35 + down * 0.9);
          } else {
            gl.X = camC * gp + (this.rand() - 0.2) * (viewW / ppu);
            gl.y = 1.6 + this.rand() * 0.9;
          }
        }
        gl.s.visible = false;
        continue;
      }
      gl.t += dt;
      if (gl.t >= gl.life) {
        gl.life = 0;
        gl.s.visible = false;
        continue;
      }
      const k = gl.t / gl.life;
      gl.s.visible = true;
      gl.s.x = cx + (gl.X - camC * gp) * ppu + shakeX * gp;
      gl.s.y = hg - gl.y * ppu + shakeY * Math.min(1, gp);
      gl.s.width = ppu * (0.25 + 0.35 * (1 - Math.abs(k - 0.5) * 2));
      gl.s.height = Math.max(2, ppu * 0.035);
      gl.s.alpha = Math.sin(k * Math.PI) * 0.8 * wE;
    }

    let anyArt = this.groundPieces;
    for (const st of this.strips) if (this.placeStrip(st, camC, viewW, viewH, ppu, gy, shakeX, shakeY)) anyArt = true;
    const artBottom = this.seaFills ? viewH + 40 : gy + (anyArt ? 2.8 * ppu * 0.92 : 1.2 * ppu) + shakeY;
    for (const pt of this.pits) {
      const x0 = cx + (pt.x0 - camC) * ppu + shakeX;
      const x1 = cx + (pt.x1 - camC) * ppu + shakeX;
      const vis = x1 > 0 && x0 < viewW && artBottom > 0;
      pt.s.visible = vis;
      if (!vis) continue;
      pt.s.x = x0;
      pt.s.width = x1 - x0;
      pt.s.y = gy - 0.15 * ppu + shakeY;
      pt.s.height = Math.max(1, artBottom - pt.s.y);
    }
    this.below.x = 0;
    this.below.width = viewW;
    this.below.y = artBottom - 0.6 * ppu;
    this.below.height = 0.6 * ppu;
    this.below.visible = this.below.y < viewH;
    this.belowFill.x = 0;
    this.belowFill.width = viewW;
    this.belowFill.y = artBottom - 1;
    this.belowFill.height = Math.max(0, viewH - artBottom + 20);
    this.belowFill.visible = this.belowFill.height > 0 && artBottom < viewH;
  }

  private place(piece: Piece, camC: number, viewW: number, ppu: number, groundY: number, time: number, sx: number, sy: number): void {
    let t = this.tex(piece.name);
    const frames = (BG[piece.name] as { frames?: number; fps?: number } | undefined) ?? {};
    if (t && frames.frames && frames.frames > 1) t = this.frameOf(piece.name, t, frames.frames, reduceMotion.get() ? 0 : Math.floor(time * (frames.fps ?? 8)));
    let aspect = piece.aspect;
    if (this.gateOpen && piece.openName) {
      const o = this.tex(piece.openName);
      const od = BG[piece.openName];
      if (o && od) {
        t = o;
        aspect = od.w / od.h;
      }
    }
    const za = !piece.seam && ZONE_FADE.has(piece.layer) ? this.weight(piece.zones) : 1;
    const away = !!piece.arrive && !(this.streamLeft <= piece.arrive.run);
    if (!t || za <= 0.002 || piece.cr <= piece.cl || away) {
      for (const s of piece.sprites) s.visible = false;
      return;
    }
    const cx = viewW / 2;
    const hPx = piece.units * ppu;
    const wPx = hPx * aspect;
    let top = groundY - (piece.base - piece.under + piece.units) * ppu + sy;
    if (piece.top && top > -2) top = -2;
    const alpha = piece.alpha * za;
    const cc = piece.stream ? camC + this.streamS : camC;
    const base = cx - cc * piece.p * ppu + sx;
    const clipBase = cx - camC * piece.p * ppu + sx;
    const clipL = clipBase + piece.cl * ppu;
    const clipR = clipBase + piece.cr * ppu;
    const F = SEAM_F * ppu;
    if (!piece.tile) {
      let x = base + piece.X * ppu;
      if (piece.arrive) {
        x = cx + (piece.arrive.dx + this.streamLeft * piece.p) * ppu + sx;
      } else if (piece.every > 0) {
        const k = Math.round((cc - piece.at) / piece.every);
        x = base + (piece.at + k * piece.every) * piece.p * ppu;
      }
      const xl = x - wPx / 2;
      const xr = x + wPx / 2;
      const reachUp = piece.vtile || piece.vrep > 0;
      const vis = xr > -4 && xl < viewW + 4 && top < this.viewH + 4 && (reachUp || top + hPx > -4) && xr > clipL && xl < clipR;
      if (!vis) {
        for (const s of piece.sprites) s.visible = false;
        return;
      }
      if (piece.layer !== 'near' && piece.layer !== 'play' && !reachUp && (xl < clipL + F || xr > clipR - F)) {
        const n = this.fadeSpans(piece, this.entries.get(piece.name)!, 0, t, xl, wPx, piece.flip, Math.max(xl, clipL), Math.min(xr, clipR), clipL, clipR, F, top, hPx, alpha);
        for (let k = n; k < piece.sprites.length; k++) piece.sprites[k].visible = false;
        return;
      }
      const s = this.pieceSprite(piece, 0, t);
      s.anchor.set(0.5, 0);
      s.x = x;
      s.y = top;
      s.scale.set((wPx / t.width) * (piece.flip ? -1 : 1), hPx / t.height);
      s.alpha = alpha;
      let n = 1;
      if (piece.vrep > 0 && top > -4) {
        const band = this.topBand(piece, t);
        const hB = piece.vrep * ppu;
        for (let j = 1; top - (j - 1) * (hB - 1) > -4 && n < 16; j++, n++) {
          const u = this.pieceSprite(piece, n, band);
          u.anchor.set(0.5, 0);
          u.x = x;
          u.y = top - j * (hB - 1);
          u.scale.set(s.scale.x, hB / band.height);
          u.alpha = alpha;
        }
      } else if (piece.vtile) {
        for (let j = 1; top - j * (hPx - 1) + hPx > -4 && n < 8; j++, n++) {
          const u = this.pieceSprite(piece, n, t);
          u.anchor.set(0.5, 0);
          u.x = x;
          u.y = top - j * (hPx - 1);
          u.scale.set(s.scale.x, s.scale.y);
          u.alpha = alpha;
        }
      }
      for (let k = n; k < piece.sprites.length; k++) piece.sprites[k].visible = false;
      return;
    }
    let n = 0;
    const onScreen = top < this.viewH + 4 && top + hPx > -4;
    if (onScreen) {
      const origin = piece.infinite ? base + ((piece.repeat ? piece.X : 0) + piece.drift * time) * ppu : base + piece.X * ppu;
      const runL = Math.max(piece.infinite ? -Infinity : origin, clipL);
      const runR = Math.min(piece.infinite ? Infinity : base + piece.X1 * ppu, clipR);
      const x0 = Math.max(runL, -4);
      const x1 = Math.min(runR, viewW + 4);
      if (x1 > x0) {
        const e = this.entries.get(piece.name)!;
        const atSeam = runL === clipL || runR === clipR;
        const f = piece.hard && !atSeam ? 0 : Math.min(F, (runR - runL) / 3);
        const i0 = Math.floor((x0 - origin) / wPx);
        const i1 = Math.floor((x1 - origin - 0.001) / wPx);
        for (let i = i0; i <= i1 && n < PIECE_SPRITES; i++) {
          const tileL = origin + i * wPx;
          const a = Math.max(tileL, runL);
          const b = Math.min(tileL + wPx, runR);
          if (b <= a) continue;
          const mirror = piece.repeat ? piece.flip : ((i & 1) === 1) !== piece.flip;
          n = this.fadeSpans(piece, e, n, t, tileL, wPx, mirror, a, b, runL, runR, f, top, hPx, alpha);
        }
      }
    }
    for (let k = n; k < piece.sprites.length; k++) piece.sprites[k].visible = false;
  }

  private fadeSpans(piece: Piece, e: TexEntry, n: number, t: Texture, tileL: number, wPx: number, mirror: boolean, a: number, b: number, runL: number, runR: number, f: number, top: number, hPx: number, alpha: number): number {
    const slices = Math.max(8, Math.min(SLICES, Math.round(f / 2.5)));
    const step = f / slices;
    let p0 = a;
    while (p0 < b - 0.01 && n < PIECE_SPRITES) {
      let p1 = b;
      if (p0 < runL + f - 0.01) p1 = Math.min(b, runL + (Math.floor((p0 - runL) / step + 1e-3) + 1) * step);
      else if (p0 < runR - f - 0.01) p1 = Math.min(b, runR - f);
      else p1 = Math.min(b, runR - (slices - 1 - Math.floor((p0 - (runR - f)) / step + 1e-3)) * step);
      if (p1 <= p0 + 0.01) p1 = b;
      const mid = (p0 + p1) / 2;
      const r = Math.max(0, Math.min(1, Math.min(mid - runL, runR - mid) / Math.max(1, f)));
      const ramp = r * r * (3 - 2 * r);
      if (ramp > 0.004) this.span(piece, e, n++, t, tileL, wPx, mirror, p0, p1, top, hPx, alpha * ramp);
      p0 = p1;
    }
    return n;
  }

  private placePinned(piece: Piece, camC: number, viewW: number, ppu: number, gy: number, groundY0: number, sx: number, sy: number): void {
    const t = this.tex(piece.name);
    if (!t) {
      for (const s of piece.sprites) s.visible = false;
      return;
    }
    const top = this.riverTopY(piece.base + piece.units, gy, groundY0, sy, ppu);
    const bottom = gy + sy - piece.base * ppu;
    const hPx = Math.max(1, bottom - top);
    const wPx = piece.units * ppu * piece.aspect;
    const x = viewW / 2 + (piece.X - camC * piece.p) * ppu + sx * piece.p;
    const vis = x + wPx / 2 > -4 && x - wPx / 2 < viewW + 4 && top < this.viewH + 4 && bottom > -4;
    for (let k = vis ? 1 : 0; k < piece.sprites.length; k++) piece.sprites[k].visible = false;
    if (!vis) return;
    const s = this.pieceSprite(piece, 0, t);
    s.anchor.set(0.5, 0);
    s.x = x;
    s.y = top;
    s.scale.set((wPx / t.width) * (piece.flip ? -1 : 1), hPx / t.height);
    s.alpha = piece.alpha;
  }

  private span(piece: Piece, e: TexEntry, n: number, t: Texture, tileL: number, wPx: number, mirror: boolean, x0: number, x1: number, top: number, hPx: number, alpha: number): void {
    const W = t.width;
    const k = wPx / W;
    const u0 = (x0 - tileL) / k;
    const u1 = (x1 - tileL) / k;
    const whole = u0 <= 0.5 && u1 >= W - 0.5;
    const tex = whole ? t : this.sub(e, t, mirror ? W - u1 : u0, u1 - u0);
    const s = this.pieceSprite(piece, n, tex);
    s.anchor.set(0, 0);
    const hair = alpha >= 0.999 ? 0.3 : 0;
    const sx = (x1 - x0 + 2 * hair) / tex.width;
    s.scale.set(mirror ? -sx : sx, hPx / t.height);
    s.x = mirror ? x1 + hair : x0 - hair;
    s.y = top;
    s.alpha = alpha;
  }

  private topBand(piece: Piece, t: Texture): Texture {
    const e = this.entries.get(piece.name)!;
    const h = Math.max(1, Math.min(t.height, Math.round((piece.vrep / piece.units) * t.height)));
    const key = 'top:' + h;
    let s = e.subs.get(key);
    if (!s) {
      s = new Texture({ source: t.source, frame: new Rectangle(t.frame.x, t.frame.y, t.width, h) });
      e.subs.set(key, s);
    }
    return s;
  }

  private sub(e: TexEntry, t: Texture, x: number, w: number): Texture {
    const xi = Math.max(0, Math.min(t.width - 1, Math.round(x)));
    const wi = Math.max(1, Math.min(t.width - xi, Math.round(w)));
    const key = xi + ':' + wi;
    let s = e.subs.get(key);
    if (!s && e.subs.size > 400) {
      for (const v of e.subs.values()) this.staleSubs.push(v);
      e.subs.clear();
    }
    if (!s) {
      s = new Texture({ source: t.source, frame: new Rectangle(t.frame.x + xi, t.frame.y, wi, t.height) });
      e.subs.set(key, s);
    }
    return s;
  }

  private placeStrip(st: Strip, camC: number, viewW: number, viewH: number, ppu: number, groundY: number, sx: number, sy: number): boolean {
    const cx = viewW / 2;
    let t = this.tex(st.name);
    let tint = 0xffffff;
    if (!t) {
      for (const o of this.strips) {
        const ot = o !== st ? this.tex(o.name) : null;
        if (ot) {
          t = ot;
          tint = GROUND_TINT[st.kind] ?? 0xffffff;
          break;
        }
      }
    }
    const x0px = cx + (st.X - camC) * ppu + sx;
    const x1px = cx + (st.X1 - camC) * ppu + sx;
    if (!t || x1px < -2 || x0px > viewW + 2) {
      for (const s of st.sprites) s.visible = false;
      for (const s of st.slices) s.visible = false;
      for (const s of st.shore) s.visible = false;
      const f = st.fallback;
      const fx0 = cx + (st.x0 - camC) * ppu + sx;
      const fx1 = cx + (st.x1 - camC) * ppu + sx;
      f.visible = !t && fx1 > 0 && fx0 < viewW;
      if (f.visible) {
        f.x = fx0;
        f.width = fx1 - fx0;
        f.y = groundY - 0.12 * ppu + sy;
        f.height = Math.max(1, viewH - f.y + 10);
      }
      return !!t;
    }
    st.fallback.visible = false;
    const borrowed = tint !== 0xffffff;
    const e = this.entries.get(borrowed ? this.texName(t) : st.name)!;
    const W = t.width;
    const hPx = st.units * ppu;
    const wPx = hPx * st.aspect;
    const wU = st.units * st.aspect;
    const spanU = st.X1 - st.X;
    const count = Math.max(1, Math.ceil(spanU / wU - 1e-4));
    const lastLim = Math.min(W, (spanU / wU - (count - 1)) * W);
    const top = groundY - (st.base + st.units) * ppu + sy;
    const originX = x0px;
    const i0 = Math.max(0, Math.floor(-originX / wPx));
    const i1 = Math.min(count - 1, Math.floor((viewW - originX) / wPx));
    const ky = hPx / t.height;
    const kx = wPx / W;
    const shorePx = SHORE * ppu;
    const coreL = st.shoreIn ? x0px + shorePx : -1e9;
    const coreR = st.shoreOut ? x1px - shorePx : 1e9;
    let n = 0;
    let slicesShown = false;
    for (let i = i0; i <= i1 && n < st.sprites.length; i++) {
      const left = originX + i * wPx;
      const lim = i === count - 1 ? lastLim : W;
      const mirror = (i & 1) === 1 && BG[st.name]?.tile !== 'repeat';
      const ca = Math.max(0, coreL - left);
      const cb = Math.min(lim * kx, coreR - left);
      if ((ca > 0.01 || cb < lim * kx - 0.01) && !(i === 0 && st.blendIn)) {
        if (cb > ca + 0.01) this.cols(st.sprites[n++], e, t, left, kx, ky, mirror, ca, cb, top, tint, 1);
        continue;
      }
      if (i === 0 && st.blendIn) {
        if (!e.slices) this.cutSlices(e, t, st.units);
        const sw = e.slices![0].width;
        for (let k = 0; k < GROUND_SLICES; k++) {
          const sl = st.slices[k];
          const from = k * sw;
          if (from >= lim) {
            sl.visible = false;
            continue;
          }
          const tex = from + sw <= lim ? e.slices![k] : this.sub(e, t, from, lim - from);
          if (sl.texture !== tex) sl.texture = tex;
          sl.visible = true;
          sl.anchor.set(0, 0);
          sl.scale.set(kx, ky);
          sl.x = left + from * kx;
          sl.y = top;
          sl.alpha = (k + 0.5) / GROUND_SLICES;
          sl.tint = tint;
        }
        slicesShown = true;
        const bodyFrom = sw * GROUND_SLICES;
        const bodyTo = Math.min(lim, (coreR - left) / kx);
        if (bodyTo > bodyFrom + 0.5) {
          const s = st.sprites[n++];
          const body = this.sub(e, t, bodyFrom, bodyTo - bodyFrom);
          if (s.texture !== body) s.texture = body;
          s.visible = true;
          s.tint = tint;
          s.alpha = 1;
          s.anchor.set(0, 0);
          s.scale.set(kx + (bodyTo >= W - 0.5 ? 1 / W : 0), ky);
          s.x = left + bodyFrom * kx;
          s.y = top;
        }
        continue;
      }
      const s = st.sprites[n++];
      s.visible = true;
      s.tint = tint;
      s.alpha = 1;
      s.y = top;
      s.anchor.set(0, 0);
      if (lim >= W - 0.5) {
        if (s.texture !== t) s.texture = t;
        const k = (wPx + 1) / W;
        s.scale.set(mirror ? -k : k, ky);
        s.x = mirror ? left + wPx + 0.5 : left - 0.5;
      } else {
        const part = mirror ? this.sub(e, t, W - lim, lim) : this.sub(e, t, 0, lim);
        if (s.texture !== part) s.texture = part;
        s.scale.set(mirror ? -kx : kx, ky);
        s.x = mirror ? left + lim * kx : left - 0.5;
      }
    }
    for (let k = n; k < st.sprites.length; k++) st.sprites[k].visible = false;
    if (!slicesShown) for (const s of st.slices) s.visible = false;

    let m = 0;
    const fade = (za: number, out: boolean): void => {
      const step = shorePx / SHORE_SLICES;
      for (let k = 0; k < SHORE_SLICES; k++) {
        const a = za + k * step;
        const b = a + step;
        if (b < -2 || a > viewW + 2) continue;
        const alpha = out ? 1 - (k + 0.5) / SHORE_SLICES : (k + 0.5) / SHORE_SLICES;
        for (let i = Math.floor((a - originX) / wPx); i <= Math.floor((b - originX - 0.001) / wPx) && m < st.shore.length; i++) {
          if (i < 0 || i >= count) continue;
          const left = originX + i * wPx;
          const lim = i === count - 1 ? lastLim : W;
          const ca = Math.max(0, a - left);
          const cb = Math.min(lim * kx, b - left);
          if (cb > ca + 0.01) this.cols(st.shore[m++], e, t, left, kx, ky, (i & 1) === 1 && BG[st.name]?.tile !== 'repeat', ca, cb, top, tint, alpha, 0);
        }
      }
    };
    if (st.shoreIn) fade(x0px, false);
    if (st.shoreOut) fade(x1px - shorePx, true);
    for (let k = m; k < st.shore.length; k++) st.shore[k].visible = false;
    return true;
  }

  private cols(s: Sprite, e: TexEntry, t: Texture, left: number, kx: number, ky: number, mirror: boolean, a: number, b: number, top: number, tint: number, alpha: number, pad = 0.25): void {
    const W = t.width;
    const u0 = mirror ? W - b / kx : a / kx;
    const tex = this.sub(e, t, u0, (b - a) / kx);
    if (s.texture !== tex) s.texture = tex;
    s.visible = true;
    s.tint = tint;
    s.alpha = alpha;
    s.anchor.set(0, 0);
    const sx = (b - a + 2 * pad) / tex.width;
    s.scale.set(mirror ? -sx : sx, ky);
    s.x = mirror ? left + b + pad : left + a - pad;
    s.y = top;
  }

  private texName(t: Texture): string {
    for (const [n, e] of this.entries) if (e.t === t) return n;
    return '';
  }

  private cutSlices(e: TexEntry, t: Texture, units: number): void {
    const src = t.source;
    const H = t.height;
    const sw = Math.max(1, Math.round(((GROUND_BLEND / GROUND_SLICES) * H) / units));
    e.slices = [];
    for (let k = 0; k < GROUND_SLICES; k++) e.slices.push(new Texture({ source: src, frame: new Rectangle(k * sw, 0, sw, H) }));
  }

  private placeFg(piece: Piece, camC: number, viewW: number, ppu: number, groundY: number, sx: number, sy: number, actors: Rect[], nActors: number, dt: number): void {
    const t = this.tex(piece.name);
    if (!t) {
      for (const s of piece.sprites) s.visible = false;
      return;
    }
    const cx = viewW / 2;
    const hPx = piece.units * ppu;
    const wPx = hPx * piece.aspect;
    const x = cx + (piece.X - camC * piece.p) * ppu + sx * piece.p;
    const top = groundY - (piece.base + piece.units) * ppu + sy;
    const vis = x + wPx / 2 > -4 && x - wPx / 2 < viewW + 4 && top < this.viewH + 4;
    if (!vis) {
      for (const s of piece.sprites) s.visible = false;
      return;
    }
    const s = this.pieceSprite(piece, 0, t);
    s.anchor.set(0.5, 0);
    s.x = x;
    s.y = top;
    s.scale.set((wPx / t.width) * (piece.flip ? -1 : 1), hPx / t.height);
    const x0 = x - wPx / 2;
    const x1 = x + wPx / 2;
    let over = false;
    for (let i = 0; i < nActors; i++) {
      const r = actors[i];
      if (r.x1 > x0 + wPx * 0.08 && r.x0 < x1 - wPx * 0.08 && r.y1 > top + hPx * 0.08 && r.y0 < top + hPx) {
        over = true;
        break;
      }
    }
    const want = over ? 0.25 : 1;
    piece.fade += (want - piece.fade) * Math.min(1, dt * 8);
    s.alpha = piece.fade * piece.alpha;
  }

  get weights(): Float32Array {
    return this.zoneW;
  }

  get backdropTint(): number {
    return this.backdrop.tint as number;
  }

  setLayerTint(name: string, tint: number): void {
    const c = this.layers.get(name);
    if (c && c.tint !== tint) c.tint = tint;
  }

  backdropAt(x: number, y: number): boolean {
    for (const pc of this.pieces) {
      if (pc.layer !== 'play' || pc.tile) continue;
      const t = this.tex(pc.name);
      if (!t) continue;
      const cov = this.playCover(pc, t, x, y);
      if (cov >= 0.5) return true;
    }
    return false;
  }

  playPlannedAt(x: number, y: number): boolean {
    for (const pc of this.pieces) {
      if (pc.layer !== 'play' || pc.tile || this.entries.get(pc.name)?.state === 'missing') continue;
      const half = (pc.units * pc.aspect) / 2;
      if (Math.abs(x - pc.X) > half * 0.6) continue;
      if (y < pc.base - 0.2 || (!pc.vtile && !pc.vrep && y > pc.base + pc.units)) continue;
      return true;
    }
    return false;
  }

  private playCover(pc: Piece, t: Texture, x: number, y: number): number {
    const wU = pc.units * pc.aspect;
    let u = (x - (pc.X - wU / 2)) / wU;
    if (pc.flip) u = 1 - u;
    const topY = pc.base + pc.units;
    let v: number;
    if (y <= topY) v = (topY - y) / pc.units;
    else if (pc.vrep > 0) v = (pc.vrep - ((y - topY) % pc.vrep)) / pc.units;
    else if (pc.vtile) v = (pc.units - ((y - topY) % pc.units)) / pc.units;
    else return -1;
    if (u < 0 || u >= 1 || v < 0 || v >= 1) return -1;
    const g = this.grids.get(t);
    if (!g) return Math.abs(u - 0.5) < 0.4 ? 1 : 0;
    const k = ((v * GRID) | 0) * GRID + ((u * GRID) | 0);
    return g[k * 2 + 1] / 255;
  }

  layer(name: string): Container {
    return this.layers.get(name)!;
  }

  get weldCount(): number {
    return this.welds.length;
  }

  weldScreen(i: number, camC: number, viewW: number, ppu: number, out: { x: number; y: number }): boolean {
    const w = this.welds[i];
    if (!w) return false;
    if (this.zoneE > 0) {
      if (this.held[this.zoneE - 1]) return false;
      if (w[0] * w[2] < this.seamX[this.zoneE - 1] * w[2] + SEAM_F) return false;
    }
    out.x = viewW / 2 + (w[0] - camC) * w[2] * ppu;
    out.y = Math.max(this.layerGround(w[2]), this.groundNow + (w[3] + FOOT_TUCK) * this.ppuNow) - w[1] * ppu;
    return out.x > -20 && out.x < viewW + 20;
  }
}

function lumaGrid(img: HTMLImageElement): Uint8Array | null {
  try {
    const c = document.createElement('canvas');
    c.width = c.height = GRID;
    const g = c.getContext('2d', { willReadFrequently: true });
    if (!g) return null;
    g.drawImage(img, 0, 0, GRID, GRID);
    const d = g.getImageData(0, 0, GRID, GRID).data;
    const out = new Uint8Array(GRID * GRID * 2);
    for (let i = 0; i < GRID * GRID; i++) {
      const r = d[i * 4];
      const gr = d[i * 4 + 1];
      const b = d[i * 4 + 2];
      out[i * 2] = Math.round(0.2126 * r + 0.7152 * gr + 0.0722 * b);
      out[i * 2 + 1] = d[i * 4 + 3];
    }
    return out;
  } catch {
    return null;
  }
}
