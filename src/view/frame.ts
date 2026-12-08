import { FRAME, HERO } from '../data/defs';

interface Frame {
  x: number;
  y: number;
  w: number;
  h: number;
  groundY: number;
  ppu: number;
  inset: boolean;
}

export function fitFrame(W: number, H: number, safeTop: number, portrait: boolean, compact: boolean): Frame {
  let y = 0;
  let h = H;
  if (portrait) {
    y = Math.round(safeTop);
    h = Math.round((H - safeTop) * FRAME.portrait.viewFrac);
  }
  const f = portrait ? FRAME.portrait : compact ? FRAME.landscapeCompact : FRAME.landscape;
  const groundY = Math.round(h * FRAME.groundFrac);
  const ppu = Math.max(Math.min(W / f.minW, groundY / f.minAbove), FRAME.heroMinPx / HERO.spriteH);
  const big = FRAME.big;
  if (portrait || compact || ppu <= big.ppu) return { x: 0, y, w: W, h, groundY, ppu, inset: false };
  const cap = Math.min(ppu, Math.max(big.ppu, Math.min(big.ppuMax, (W * big.fill) / big.maxW)));
  let fw = Math.min(W, Math.round(big.maxW * cap));
  if (W - fw < W * big.thin) fw = W;
  let gy = Math.min(groundY, Math.round(big.maxAbove * cap));
  let fh = Math.min(H, Math.round(gy / FRAME.groundFrac));
  if (H - fh < H * big.thin) {
    fh = H;
    gy = groundY;
  }
  return { x: Math.round((W - fw) / 2), y: Math.round((H - fh) / 2), w: fw, h: fh, groundY: gy, ppu: cap, inset: fw < W || fh < H };
}
