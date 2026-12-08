import { Container, Sprite } from 'pixi.js';
import type { Anim } from '../atlas';
import { sliceSprites } from '../geo';
import type { L3Host } from './host';
import type { Puddle } from './storm3';
import { num, pt, sprite } from './util';

export interface DressPiece {
  key: string;
  x: number;
  x1?: number;
  y?: number;
  flip?: boolean;
}

interface LampHead {
  x: number;
  y: number;
  dx: number;
  dy: number;
}

const GROUND_KEYS = /^l3\.(plate|plank|puddle)/;

export class KitView {
  readonly ground = new Container();
  readonly rails = new Container();
  readonly props = new Container();
  readonly puddles: Puddle[] = [];
  readonly lamps: LampHead[] = [];
  private readonly shadows: Sprite[] = [];

  constructor(private readonly h: L3Host) {
    const below = h.below;
    below.parent?.addChildAt(this.ground, below.parent.getChildIndex(below));
    this.rails.label = this.props.label = this.ground.label = 'l3view';
    h.back.addChild(this.rails, this.props);
  }

  build(list: readonly DressPiece[]): void {
    const A = (k: string): Anim | undefined => this.h.atlas.get(k);
    const geo = this.h.level.geo ?? [];
    for (const p of list) {
      const a = A(p.key);
      if (!a || !Number.isFinite(p.x)) continue;
      const y = num(p.y, 0);
      const run = p.x1 !== undefined && Number.isFinite(p.x1) && p.x1 > p.x;
      const cx = run ? (p.x + (p.x1 as number)) / 2 : p.x;
      if (geo.some((g) => g.art === p.key && cx > g.x0 - 0.05 && cx < g.x1 + 0.05 && Math.abs(g.y - y) < 2.5)) continue;
      const ground = GROUND_KEYS.test(p.key);
      const parent = p.key === 'l3.rail' ? this.rails : ground ? this.ground : this.props;
      if (run && a.slice) {
        const g = new Container();
        g.x = p.x;
        g.y = a.top >= 0 ? -y : -y - (a.rects[0][3] - 1) * a.scale;
        for (const s of sliceSprites(a, 0, (p.x1 as number) - p.x, 0, false)) g.addChild(s);
        parent.addChild(g);
        continue;
      }
      const s = sprite(a, 0, parent);
      s.x = p.x;
      s.y = -y;
      if (p.flip) s.scale.x *= -1;
      if (a.meta.decal) {
        const size = pt(a.meta.size, [1.8, 0.15]);
        this.puddles.push({ s, x: p.x, y, w: size[0], dry: a, live: A(p.key + '.live') });
        continue;
      }
      if (ground) continue;
      if (p.key === 'l3.lamp') {
        const f = p.flip ? -1 : 1;
        const head = pt(a.meta.lamp, [0.177, 2.938]);
        const dir = pt(a.meta.dir, [0.866, -0.5]);
        this.lamps.push({ x: p.x + head[0] * f, y: y + head[1], dx: dir[0] * f, dy: dir[1] });
      }
      const size = pt(a.meta.size, [a.maxW, a.maxH]);
      const sh = new Sprite(this.h.tex.shadow);
      sh.anchor.set(0.5);
      sh.x = p.x;
      sh.y = -y - 0.02;
      sh.width = Math.max(0.5, (p.key === 'l3.lamp' ? 0.7 : size[0]) * 1.15);
      sh.height = Math.max(0.12, sh.width * 0.14);
      sh.alpha = 0.9;
      this.h.shadows.addChild(sh);
      this.shadows.push(sh);
    }
  }

  destroy(): void {
    this.ground.destroy({ children: true });
    this.rails.destroy({ children: true });
    this.props.destroy({ children: true });
    for (const s of this.shadows) s.destroy();
  }
}
