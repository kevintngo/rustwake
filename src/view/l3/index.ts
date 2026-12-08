import type { World } from '../../sim/world';
import { AnvilView } from './anvil';
import { CastView } from './cast3';
import { DeckView } from './deck';
import { FlightView } from './flight';
import type { Frame, L3Host } from './host';
import { JetsView } from './jets';
import { KitView, type DressPiece } from './kit';
import { PlaneView } from './plane';
import { RiggingView } from './rigging';
import { SternView } from './stern';
import { StormView } from './storm3';
import { DEG } from './util';

export type { L3Host } from './host';

export class L3View {
  private readonly kit: KitView;
  private readonly deck: DeckView;
  private readonly storm: StormView;
  private readonly plane: PlaneView;
  private readonly flight: FlightView;
  private readonly anvil: AnvilView;
  private readonly cast: CastView;
  private readonly rigging: RiggingView;
  private readonly jets: JetsView;
  private readonly stern: SternView;
  private readonly frame: Frame = { alpha: 1, dt: 0, time: 0, camL: 0, viewU: 1, camB: 0, camT: 1 };
  private readonly flightZone: { x0: number; x1: number } | null;
  private world: World | null = null;
  private fedStream = false;

  constructor(private readonly h: L3Host) {
    const z = h.level.zones.find((q) => q.id === '3B');
    this.flightZone = z ? { x0: z.x0, x1: z.x1 } : null;
    this.stern = new SternView(h, this.flightZone);
    this.kit = new KitView(h);
    this.deck = new DeckView(h, this.kit.props);
    this.storm = new StormView(h);
    this.rigging = new RiggingView(h);
    this.anvil = new AnvilView(h);
    this.flight = new FlightView(h);
    this.plane = new PlaneView(h);
    this.jets = new JetsView(h);
    this.cast = new CastView(h);
    const dress = (h.level as { dress?: DressPiece[] }).dress;
    if (Array.isArray(dress)) this.kit.build(dress);
    this.storm.setPuddles(this.kit.puddles);
    if (this.kit.lamps.length) h.storm.setLamps(this.kit.lamps);
  }

  update(w: World, alpha: number, dt: number, camL: number, viewU: number, camB: number, camT: number): void {
    const l3 = w.l3;
    const f = this.frame;
    f.alpha = alpha;
    f.dt = dt;
    f.time += dt;
    f.camL = camL;
    f.viewU = viewU;
    f.camB = camB;
    f.camT = camT;
    if (w !== this.world) {
      this.world = w;
      this.storm.clear();
      this.flight.clear();
      this.cast.clear();
      this.jets.clear();
      this.stern.reset();
    }
    if (!l3) return;
    const h = this.h;
    const seaLine = h.sea.on ? h.sea.line : 0;
    const tiltDeg = Number.isFinite(l3.tilt) ? l3.tilt : 0;
    h.tilt(tiltDeg, NaN, 0);
    const tilt = tiltDeg * DEG;
    h.dawn(l3.dawn, 0.4);
    this.storm.update(l3.strikes, l3.plates, l3.rods, l3.flash, l3.phase === 'flight', f);
    this.storm.ambient(f, l3.dawn < 0.2 && l3.phase !== 'dawn');
    this.rigging.update(l3.loads ?? [], l3.cables ?? [], l3.beams ?? [], f);
    this.plane.update(l3.plane, f, seaLine);
    const p = l3.plane;
    if (p.pilot !== 'none' && p.state !== 'gone') {
      h.hero.visible = false;
      h.heroShadow.visible = false;
    } else if (tilt !== 0) h.hero.rotation = tilt;
    else if (h.hero.rotation !== 0) h.hero.rotation = 0;
    this.flight.update(l3.barges, l3.flak, f, seaLine, this.plane.x, this.plane.y);
    this.jets.update(l3.jets ?? [], f);
    this.deck.update(l3.waves, f);
    this.anvil.update(l3.anvil, f);
    this.cast.update(w, f, seaLine, tilt);
    this.warship(w, camL + viewU / 2);
  }

  private warship(w: World, camC: number): void {
    const z = this.flightZone;
    const f = this.frame;
    const own = !w.stream.on && w.stream.s === 0 && !w.gateOpen;
    if (!z || !own) {
      this.fedStream = false;
      this.stern.update(camC, f.camL, f.camL + f.viewU, false);
      return;
    }
    const pin = camC > z.x1 - 60 && camC <= z.x1;
    if (pin || this.fedStream) this.h.parallax.setStream(0, pin ? z.x1 - camC : Infinity);
    this.fedStream = pin;
    this.stern.update(camC, f.camL, f.camL + f.viewU, pin && z.x1 - camC <= 40);
  }

  destroy(): void {
    this.kit.destroy();
    this.deck.destroy();
    this.storm.destroy();
    this.plane.destroy();
    this.flight.destroy();
    this.anvil.destroy();
    this.cast.destroy();
    this.rigging.destroy();
    this.jets.destroy();
    this.stern.destroy();
  }
}
