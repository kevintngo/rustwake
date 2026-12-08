import type { AtlasFile } from './atlas';
import type { BgMeta } from './dressing';

type Loader = () => Promise<unknown>;

const BG_FILES = import.meta.glob('../data/l*/bg.json', { import: 'default' }) as Record<string, Loader>;
const LAYOUT_FILES = import.meta.glob('../data/l*/bg_layout.json', { import: 'default' }) as Record<string, Loader>;
const LOOK_FILES = import.meta.glob('../data/l*/look.json', { import: 'default' }) as Record<string, Loader>;
const ATLAS_FILES = import.meta.glob('../data/atlas/l*/*.json', { import: 'default' }) as Record<string, Loader>;

interface LevelData {
  level: number;
  bg: Record<string, BgMeta>;
  layout: Record<string, unknown> | null;
  look: unknown;
  atlas: Record<string, AtlasFile>;
}

async function one(files: Record<string, Loader>, path: string): Promise<unknown> {
  const f = files[path];
  if (!f) return null;
  try {
    return await f();
  } catch {
    return null;
  }
}

export async function loadLevelData(level: number): Promise<LevelData | null> {
  if (!(level > 1)) return null;
  const dir = `../data/l${level}/`;
  const [bg, layout, look] = await Promise.all([one(BG_FILES, dir + 'bg.json'), one(LAYOUT_FILES, dir + 'bg_layout.json'), one(LOOK_FILES, dir + 'look.json')]);
  const atlas: Record<string, AtlasFile> = {};
  const prefix = `../data/atlas/l${level}/`;
  await Promise.all(
    Object.keys(ATLAS_FILES)
      .filter((p) => p.startsWith(prefix))
      .map(async (p) => {
        const f = await one(ATLAS_FILES, p);
        if (f && typeof f === 'object') atlas[p] = f as AtlasFile;
      }),
  );
  return {
    level,
    bg: bg && typeof bg === 'object' ? (bg as Record<string, BgMeta>) : {},
    layout: layout && typeof layout === 'object' ? (layout as Record<string, unknown>) : null,
    look,
    atlas,
  };
}
