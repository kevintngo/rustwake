import list from 'virtual:asset-list';

const files = new Set(list);
export const ASSET_BASE = import.meta.env.BASE_URL + 'assets/';

export function hasAsset(path: string): boolean {
  return files.has(path);
}

export function listAssets(prefix: string): string[] {
  const out: string[] = [];
  for (const f of files) if (f.startsWith(prefix)) out.push(f);
  return out;
}

export function wantHalf(): boolean {
  const q = new URLSearchParams(location.search).get('tier');
  if (q === 'full') return false;
  if (q === 'half') return true;
  const mem = (navigator as Navigator & { deviceMemory?: number }).deviceMemory;
  return Math.min(screen.width, screen.height) < 500 || Math.min(innerWidth, innerHeight) < 500 || (mem !== undefined && mem <= 4);
}

export function resolveAsset(path: string, half: boolean): { url: string; half: boolean } | null {
  const dot = path.lastIndexOf('.');
  const halfPath = path.slice(0, dot) + '@half' + path.slice(dot);
  if (half && files.has(halfPath)) return { url: ASSET_BASE + halfPath, half: true };
  if (files.has(path)) return { url: ASSET_BASE + path, half: false };
  if (files.has(halfPath)) return { url: ASSET_BASE + halfPath, half: true };
  return null;
}

export function findAsset(base: string, exts: string[] = ['webp', 'png', 'jpg']): string | null {
  for (const e of exts) if (files.has(`${base}.${e}`)) return ASSET_BASE + `${base}.${e}`;
  return null;
}

export function loadImage(url: string): Promise<HTMLImageElement | null> {
  return new Promise((resolve) => {
    const img = new Image();
    img.decoding = 'async';
    img.onload = () => resolve(img);
    img.onerror = () => resolve(null);
    img.src = url;
  });
}
