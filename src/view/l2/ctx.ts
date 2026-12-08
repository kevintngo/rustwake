import type { Container, Sprite } from 'pixi.js';
import type { L2State } from '../../sim/l2/types';
import type { World } from '../../sim/world';
import type { Atlas } from '../atlas';
import type { ChaseFx } from '../chaseFx';
import type { Effects } from '../effects';
import type { GeoView } from '../geo';
import type { Parallax } from '../parallax';
import type { Tex } from '../textures';

export interface EShotPool {
  s: Sprite;
  tr: Sprite;
  ring: Sprite;
  fill: Sprite;
}

export interface L2Host {
  atlas: Atlas;
  tex: Tex;
  parallax: Parallax;
  fx: Effects;
  chase: ChaseFx;
  geo: GeoView;
  lane: Container;
  castLayer: Container;
  actorLayer: Container;
  heroLayer: Container;
  shadowLayer: Container;
  hazardRoot: Container;
  eshots: readonly EShotPool[];
  shake(t: number): void;
}

export interface L2Frame {
  w: World;
  l2: L2State;
  alpha: number;
  dt: number;
  time: number;
  camL: number;
  camR: number;
  camB: number;
  camT: number;
  ppu: number;
  vw: number;
  vh: number;
  roadV: number;
}
