import { Container, Graphics, Sprite } from 'pixi.js';
import type { Wave } from '../../sim/l3/types';
import type { Frame, L3Host } from './host';
import { clamp, setFrame, sprite } from './util';

const WARN = 1.2;

interface WaveSprites {
  c: Container;
  wave: Sprite;
  band: Sprite;
  edge: Graphics[];
  sprayT: number;
  last: number;
}

export class DeckView {
  readonly layer = new Container();
  private readonly waves: WaveSprites[] = [];
  private readonly marks = new Container();
  private time = 0;

  constructor(private readonly h: L3Host, before: Container) {
    this.layer.label = 'l3view';
    h.back.addChildAt(this.layer, h.back.getChildIndex(before));
    h.above.addChild(this.marks);
  }

  private wave(i: number): WaveSprites {
    let w = this.waves[i];
    if (w) return w;
    const c = new Container();
    const wave = sprite(this.h.atlas.get('haz.wave'), 0, c);
    const band = new Sprite(this.h.tex.white);
    band.anchor.set(0, 1);
    band.tint = 0xbfe8ff;
    band.blendMode = 'add';
    band.visible = false;
    const edge: Graphics[] = [];
    for (let k = 0; k < 6; k++) {
      const g = new Graphics();
      const path = (): Graphics => g.moveTo(-0.16, -0.62).lineTo(0.16, -0.36).lineTo(-0.16, -0.1);
      path().stroke({ width: 0.2, color: 0x0c1218, alpha: 0.75, cap: 'round', join: 'round' });
      path().stroke({ width: 0.1, color: 0xe8f6ff, cap: 'round', join: 'round' });
      g.visible = false;
      this.marks.addChild(g);
      edge.push(g);
    }
    this.marks.addChild(band);
    this.layer.addChild(c);
    w = { c, wave, band, edge, sprayT: 0, last: -1 };
    this.waves[i] = w;
    return w;
  }

  update(list: readonly Wave[], f: Frame): void {
    this.time += f.dt;
    const wa = this.h.atlas.get('haz.wave');
    const F = this.h.fx;
    for (let i = 0; i < Math.max(list.length, this.waves.length); i++) {
      const q = list[i];
      if (!q || !q.active || !wa) {
        const w = this.waves[i];
        if (w) {
          w.c.visible = false;
          w.band.visible = false;
          for (const s of w.edge) s.visible = false;
        }
        continue;
      }
      const w = this.wave(i);
      const side = q.side < 0 ? -1 : 1;
      w.c.visible = true;
      w.c.x = q.x;
      w.c.y = 0;
      const front = Array.isArray(wa.meta.front) ? (wa.meta.front as number[]) : [];
      if (q.warn > 0) {
        const k = 1 - clamp(q.warn / WARN, 0, 1);
        setFrame(w.wave, wa, 0, side, 0.12 + 0.5 * k * k);
        w.wave.alpha = 0.55 + 0.45 * k;
        const reach = 8;
        const pm = 0.5 + 0.5 * Math.abs(Math.sin(this.time * (6 + 10 * k)));
        w.band.visible = true;
        w.band.x = side > 0 ? q.x : q.x - reach;
        w.band.y = 0;
        w.band.width = reach;
        w.band.height = 0.35 + 0.25 * k;
        w.band.alpha = 0.06 + 0.12 * k * pm;
        for (let e = 0; e < w.edge.length; e++) {
          const g = w.edge[e];
          const u = (e + 0.5) / w.edge.length;
          const run = 0.5 + 0.5 * Math.sin(this.time * 10 - u * 7);
          g.visible = true;
          g.x = q.x + side * u * reach;
          g.y = 0;
          g.scale.set(side * (0.9 + 0.3 * k), 0.9 + 0.3 * k);
          g.alpha = clamp(0.3 + 0.7 * run * (0.4 + 0.6 * k), 0, 1);
        }
        w.sprayT -= f.dt;
        if (w.sprayT <= 0) {
          w.sprayT = 0.12 - 0.07 * k;
          F.splashSmall(q.x + side * Math.random() * 0.6, 0.05 + Math.random() * 0.3 * k, 0.6 + k * 0.9);
        }
        w.last = -1;
        continue;
      }
      w.band.visible = false;
      for (const s of w.edge) s.visible = false;
      w.wave.alpha = 1;
      const fi = Math.floor(Math.max(0, q.t) / wa.dur);
      if (fi >= wa.n) {
        w.c.visible = false;
        continue;
      }
      setFrame(w.wave, wa, fi, side, 1);
      if (fi !== w.last) {
        w.last = fi;
        const fx = front[fi];
        if (typeof fx === 'number') {
          F.splashSmall(q.x + side * fx, 0.1, 1.2);
          if (fi >= 3 && fi <= 5) F.splashSmall(q.x + side * (fx - 0.8), 0.2, 1.0);
        }
        if (fi === 4) this.h.shake(0.12);
      }
    }
  }

  destroy(): void {
    this.layer.destroy({ children: true });
    this.marks.destroy({ children: true });
  }
}
