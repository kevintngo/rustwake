import type { Deck, L2State } from '../../sim/l2/types';
import type { GeoLive, GeoView } from '../geo';

type SurfaceFn = GeoView['surface'];
type SpanFn = GeoView['surfaceSpan'];
type PieceFn = GeoView['pieceAt'];

export class DeckPatch {
  private l2: L2State | null = null;
  private readonly list: Deck[] = [];
  private readonly surface: SurfaceFn;
  private readonly span: SpanFn;
  private readonly piece: PieceFn;

  constructor(private readonly geo: GeoView) {
    this.surface = geo.surface;
    this.span = geo.surfaceSpan;
    this.piece = geo.pieceAt;
    const self = this;
    geo.surface = function (x: number, y: number, live: GeoLive[] | null, edge?: number): number {
      let best = self.surface.call(geo, x, y, live, edge);
      for (const d of self.decks()) if (x >= d.x0 - 0.05 && x <= d.x1 + 0.05 && d.y <= y + 0.05 && d.y > best) best = d.y;
      return best;
    };
    geo.surfaceSpan = function (x: number, y: number, live: GeoLive[] | null): { y: number; x0: number; x1: number } | null {
      let best = self.span.call(geo, x, y, live);
      for (const d of self.decks()) if (x >= d.x0 && x <= d.x1 && d.y <= y + 0.05 && (!best || d.y > best.y)) best = { y: d.y, x0: d.x0, x1: d.x1 };
      return best;
    };
    geo.pieceAt = function (x: number, y: number, kind: string, live: GeoLive[] | null): number {
      const i = self.piece.call(geo, x, y, kind, live);
      if (i >= 0 || kind !== 'bouncer') return i;
      for (const d of self.decks()) if (d.bouncer && x >= d.x0 - 0.4 && x <= d.x1 + 0.4 && Math.abs(d.y - y) < 0.6) return 100000;
      return -1;
    };
  }

  set(l2: L2State | null): void {
    this.l2 = l2;
    this.list.length = 0;
    if (!l2) return;
    for (const t of l2.trucks) if (t.active) for (const d of t.decks) this.list.push(d);
    for (const b of l2.bikers) if (b.active && b.deck && b.state !== 'gone') this.list.push(b.deck);
  }

  decks(): readonly Deck[] {
    return this.l2 ? this.list : [];
  }

  restore(): void {
    this.geo.surface = this.surface;
    this.geo.surfaceSpan = this.span;
    this.geo.pieceAt = this.piece;
    this.l2 = null;
    this.list.length = 0;
  }
}
