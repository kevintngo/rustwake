import { Container } from 'pixi.js';
import type { L2State } from '../../sim/l2/types';
import type { World } from '../../sim/world';
import { ArtAliases } from './aliases';
import { BikerLayer } from './bikers';
import type { L2Frame, L2Host } from './ctx';
import { emptyL2 } from './empty';
import { JeepFx } from './jeep';
import { Shadows } from './parts';
import { QuarryView } from './quarry';
import { RoadLayer } from './road';
import { ShotSkins } from './shots';
import { DeckPatch } from './surfaces';
import { TruckLayer } from './trucks';
import { VultureView } from './vulture';

export type { L2Host } from './ctx';

export class L2View {
  private readonly back = new Container();
  private readonly cast = new Container();
  private readonly castFront = new Container();
  private readonly front = new Container();
  private readonly marks = new Container();
  private readonly shadows: Shadows;
  private readonly trucks: TruckLayer;
  private readonly road: RoadLayer;
  private readonly bikers: BikerLayer;
  private readonly vulture: VultureView;
  private readonly jeep: JeepFx;
  private readonly quarry: QuarryView;
  private readonly shots: ShotSkins;
  private readonly decks: DeckPatch;
  private readonly aliases: ArtAliases;
  private readonly parUpdate: L2Host['parallax']['update'];
  private lastW: World | null = null;
  private readonly empty = emptyL2();
  private time = 0;

  constructor(private readonly host: L2Host) {
    this.aliases = new ArtAliases(host.atlas);
    this.shadows = new Shadows(host.tex);
    this.trucks = new TruckLayer(host);
    this.road = new RoadLayer(host, host.parallax.isHalf);
    this.bikers = new BikerLayer(host);
    this.vulture = new VultureView(host);
    this.jeep = new JeepFx(host);
    this.quarry = new QuarryView(host);
    this.shots = new ShotSkins(host);
    this.decks = new DeckPatch(host.geo);
    this.back.addChild(this.shadows.low, this.quarry.back, this.trucks.root, this.shadows.high, this.road.root);
    this.cast.addChild(this.vulture.root, this.vulture.smoke.normal, this.bikers.root, this.bikers.riders);
    this.castFront.addChild(this.quarry.front);
    this.front.addChild(this.jeep.flame, this.road.front, this.road.arches);
    this.marks.addChild(this.vulture.marks, this.road.marks);
    const lane = host.lane;
    lane.addChildAt(this.back, lane.getChildIndex(host.shadowLayer));
    lane.addChildAt(this.front, lane.getChildIndex(host.castLayer) + 1);
    lane.addChild(this.marks);
    const cl = host.castLayer;
    cl.addChildAt(this.cast, cl.getChildIndex(host.actorLayer));
    cl.addChildAt(this.castFront, cl.getChildIndex(host.heroLayer));
    host.parallax.layer('mid').addChildAt(this.vulture.far, 0);
    const par = host.parallax;
    const orig = par.update;
    this.parUpdate = orig;
    const vulture = this.vulture;
    par.update = function (...args: Parameters<typeof orig>): void {
      orig.apply(par, args);
      vulture.late();
    };
  }

  private reset(): void {
    this.vulture.reset();
    this.quarry.reset();
  }

  update(w: World, alpha: number, dt: number, camL: number, viewU: number, camB: number, camT: number): void {
    if (w !== this.lastW) {
      this.lastW = w;
      this.reset();
    }
    this.time += dt;
    const l2: L2State | null = w.l2;
    this.decks.set(l2);
    const ppu = this.host.lane.scale.x || 1;
    const scroll = w.scroll.on ? w.scroll.v : 0;
    const stream = w.stream.on ? w.stream.v : 0;
    this.host.chase.roadV = w.roadV;
    this.host.chase.flow = scroll + stream;
    this.back.tint = this.cast.tint = this.castFront.tint = this.front.tint = this.host.hazardRoot.tint;
    this.shadows.low.tint = this.shadows.high.tint = this.host.shadowLayer.tint;
    this.shadows.low.alpha = this.shadows.high.alpha = this.host.shadowLayer.alpha;
    this.shadows.begin();
    const ground = (x: number, y: number): number => this.host.geo.surface(x, y, null);
    const f = this.frame(w, l2 ?? this.empty, alpha, dt, camL, viewU, camB, camT, ppu);
    if (!l2) {
      this.jeep.update(f, this.shadows, ground);
      this.quarry.update(f, this.shadows);
      this.shadows.end();
      return;
    }
    this.quarry.update(f, this.shadows);
    this.trucks.update(f, this.shadows);
    const hero = w.hero;
    let roof = 3.0;
    for (const t of l2.trucks) if (t.active) for (const d of t.decks) if (hero.x >= d.x0 && hero.x <= d.x1) roof = Math.max(roof, d.y);
    this.road.update(f, this.shadows, hero.x, roof);
    const jeep = this.jeep.update(f, this.shadows, ground);
    if (jeep && jeep.ram > 0) this.host.chase.flow += 6;
    this.bikers.update(f, this.shadows);
    this.vulture.update(f, this.shadows, ground);
    this.shots.update(f);
    this.shadows.end();
  }

  private frame(w: World, l2: L2State, alpha: number, dt: number, camL: number, viewU: number, camB: number, camT: number, ppu: number): L2Frame {
    return { w, l2, alpha, dt, time: this.time, camL, camR: camL + viewU, camB, camT, ppu, vw: viewU * ppu, vh: (camT - camB) * ppu, roadV: w.roadV };
  }

  destroy(): void {
    this.host.parallax.update = this.parUpdate;
    this.decks.restore();
    this.aliases.restore();
    this.road.destroy();
    this.trucks.destroy();
    this.bikers.destroy();
    this.jeep.destroy();
    this.quarry.destroy();
    if (!this.vulture.far.destroyed) this.vulture.far.removeFromParent();
    this.vulture.destroy();
    for (const c of [this.back, this.cast, this.castFront, this.front, this.marks]) if (!c.destroyed) c.destroy({ children: true });
  }
}
