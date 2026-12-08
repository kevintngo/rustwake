import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './script.mjs';

export function snap(id) {
  const name = id || new Date().toISOString().replace(/[-:]/g, '').replace(/\..*/, '').replace('T', '-');
  const dir = path.join(ROOT, 'film/snap', name);
  fs.rmSync(dir, { recursive: true, force: true });
  for (const p of ['src', 'tools/sim', 'tools/film', 'index.html', 'tsconfig.json']) {
    fs.cpSync(path.join(ROOT, p), path.join(dir, p), { recursive: true, filter: (s) => !s.includes('__pycache__') });
  }
  pageBots(dir);
  const html = path.join(dir, 'index.html');
  fs.writeFileSync(html, fs.readFileSync(html, 'utf8').replace('src="/src/main.ts"', 'src="./src/main.ts"'));
  fs.writeFileSync(path.join(dir, 'SNAP.json'), JSON.stringify({ made: new Date().toISOString() }));
  return { name, dir, rel: path.relative(ROOT, dir) };
}

export function pageBots(dir) {
  const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]));
  for (const f of walk(path.join(dir, 'tools/sim')).filter((f) => f.endsWith('.ts'))) {
    const a = fs.readFileSync(f, 'utf8');
    const rel = path.relative(dir, f).replace(/\\/g, '/');
    const b = a
      .replace(/^import \{([^}]*)\} from 'node:fs';$/m, "const {$1} = globalThis.process?.getBuiltinModule?.('node:fs') ?? {};")
      .replace(/^main\(\);$/m, `if (typeof process !== 'undefined' && (process.argv?.[1] ?? '').replace(/\\\\/g, '/').endsWith('${rel}')) main();`)
      .replace(/^if \(\(process\.argv\[1\] \?\? ''\)/m, "if (typeof process !== 'undefined' && (process.argv[1] ?? '')")
      .replace(/^class Bot \{/m, 'export class Bot {');
    if (b !== a) fs.writeFileSync(f, b);
  }
}

if ((process.argv[1] ?? '').endsWith('tools/film/snap.mjs')) {
  if (process.argv[2] === '--page-bots') {
    pageBots(path.join(ROOT, 'film/snap', process.argv[3]));
  } else {
    const s = snap(process.argv[2]);
    console.log(s.rel);
  }
}
