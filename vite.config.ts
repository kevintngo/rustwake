import { defineConfig, type Plugin } from 'vite';
import { readdirSync, statSync } from 'node:fs';
import { join, relative, sep } from 'node:path';

const ASSETS = join(import.meta.dirname, 'public', 'assets');
const VIRTUAL = 'virtual:asset-list';
const RESOLVED = '\0' + VIRTUAL;

function scan(dir: string, out: string[] = []): string[] {
  let names: string[] = [];
  try {
    names = readdirSync(dir);
  } catch {
    return out;
  }
  for (const n of names) {
    if (n.startsWith('.')) continue;
    const p = join(dir, n);
    let st;
    try {
      st = statSync(p);
    } catch {
      continue;
    }
    if (st.isDirectory()) scan(p, out);
    else out.push(relative(ASSETS, p).split(sep).join('/'));
  }
  return out;
}

function assetList(): Plugin {
  return {
    name: 'rustwake-asset-list',
    resolveId(id) {
      return id === VIRTUAL ? RESOLVED : null;
    },
    load(id) {
      if (id !== RESOLVED) return null;
      return 'export default ' + JSON.stringify(scan(ASSETS)) + ';';
    },
    configureServer(server) {
      const bump = (file: string): void => {
        if (!file.startsWith(ASSETS)) return;
        const mod = server.moduleGraph.getModuleById(RESOLVED);
        if (mod) server.moduleGraph.invalidateModule(mod);
      };
      server.watcher.add(ASSETS);
      server.watcher.on('add', bump);
      server.watcher.on('unlink', bump);
    },
  };
}

export default defineConfig({
  base: './',
  plugins: [assetList()],
  build: { target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 1500 },
  server: { host: '127.0.0.1' },
});
