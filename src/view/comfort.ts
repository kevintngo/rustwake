const KEY = 'rustwake.reduceMotion';

type Listener = (on: boolean) => void;

const listeners = new Set<Listener>();

function stored(): boolean | null {
  try {
    const v = localStorage.getItem(KEY);
    return v === '1' ? true : v === '0' ? false : null;
  } catch {
    return null;
  }
}

function save(value: boolean): void {
  try {
    localStorage.setItem(KEY, value ? '1' : '0');
  } catch (e) {
    if (!(e instanceof DOMException)) throw e;
  }
}

function query(): MediaQueryList | null {
  return typeof matchMedia === 'function' ? matchMedia('(prefers-reduced-motion: reduce)') : null;
}

let on = stored() ?? query()?.matches ?? false;

function notify(): void {
  for (const f of listeners) f(on);
}

query()?.addEventListener?.('change', (e) => {
  if (stored() !== null || e.matches === on) return;
  on = e.matches;
  notify();
});

export const reduceMotion = {
  get(): boolean {
    return on;
  },
  set(value: boolean): void {
    save(value);
    if (value === on) return;
    on = value;
    notify();
  },
  subscribe(f: Listener): () => void {
    listeners.add(f);
    return () => listeners.delete(f);
  },
};

export interface Motion {
  shake: number;
  kick: number;
  flash: number;
  fade: number;
  fg: number;
  storm: number;
}

const SMALL_PPU = 56;
const BIG_PPU = 76;

export function motionFor(ppu: number, reduce: boolean): Motion {
  if (reduce) return { shake: 0, kick: 0, flash: 0, fade: 4, fg: 0, storm: 0.35 };
  const big = Math.max(0, Math.min(1, (ppu - SMALL_PPU) / (BIG_PPU - SMALL_PPU)));
  return { shake: 1 - 0.45 * big, kick: 1 - 0.5 * big, flash: 1 - 0.45 * big, fade: 1 + 0.8 * big, fg: 1 - 0.25 * big, storm: 1 };
}
