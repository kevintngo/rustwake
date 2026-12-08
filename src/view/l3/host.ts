import type { Container, Sprite } from 'pixi.js';
import type { LevelDef } from '../../sim/types';
import type { Atlas } from '../atlas';
import type { Effects } from '../effects';
import type { GeoView } from '../geo';
import type { Parallax } from '../parallax';
import type { SeaView } from '../sea';
import type { Storm } from '../storm';
import type { Tex } from '../textures';

interface ShotSprites {
  s: Sprite;
  tr: Sprite;
}

interface EShotSprites {
  s: Sprite;
  tr: Sprite;
  ring: Sprite;
  fill: Sprite;
}

interface ActorSprites {
  root: Container;
  spr: Sprite;
  flash: Sprite;
  shadow: Sprite;
  refl: Sprite;
  star: Sprite;
}

export interface L3Host {
  level: LevelDef;
  atlas: Atlas;
  tex: Tex;
  fx: Effects;
  parallax: Parallax;
  geo: GeoView;
  storm: Storm;
  sea: SeaView;
  lane: Container;
  below: Container;
  shadows: Container;
  back: Container;
  cast: Container;
  above: Container;
  hero: Container;
  heroShadow: Sprite;
  shots: readonly ShotSprites[];
  eshots: readonly EShotSprites[];
  actors: readonly ActorSprites[];
  surface(x: number, y: number): number;
  strike(x: number, y: number, warn: number, live: number): void;
  flash(strength: number): void;
  bolt(strength: number): void;
  tilt(deg: number, px: number, py: number): void;
  dawn(t: number, seconds: number): void;
  shake(t: number): void;
}

export interface Frame {
  alpha: number;
  dt: number;
  time: number;
  camL: number;
  viewU: number;
  camB: number;
  camT: number;
}
