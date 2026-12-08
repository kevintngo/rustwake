import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { LEVEL1 } from '../../src/data/level1';
import { FRAMINGS, WIDE_SEEDS } from './bot';
import { specialsTable, type SpecialRun } from './specials';

export interface WideRun {
  f: string;
  seed: number;
  v: string;
  ok: boolean;
  msg: string;
  time: number;
  deaths: number;
  hits: number;
  at: string[];
  zh: Record<string, number>;
  zd: Record<string, number>;
  zc: Record<string, number>;
  specials: SpecialRun;
}

const BOT = fileURLToPath(new URL('./bot.ts', import.meta.url));

function child(framing: string, seeds: number[]): Promise<WideRun[]> {
  return new Promise((resolve, reject) => {
    const p = spawn(process.execPath, [...process.execArgv, BOT, 'json', framing, seeds.join(',')], { stdio: ['ignore', 'pipe', 'pipe'] });
    let out = '';
    let err = '';
    p.stdout.on('data', (d) => (out += d));
    p.stderr.on('data', (d) => (err += d));
    p.on('close', (code) => {
      const runs = out
        .split('\n')
        .filter((l) => l.startsWith('{'))
        .map((l) => JSON.parse(l) as WideRun);
      if (code !== 0 || runs.length !== seeds.length) reject(new Error(`bot json ${framing} ${seeds.join(',')}: exit ${code}; ${err.slice(-400)}`));
      else resolve(runs);
    });
  });
}

export async function wideRuns(seeds = WIDE_SEEDS): Promise<WideRun[]> {
  const jobs: Promise<WideRun[]>[] = [];
  for (const f of FRAMINGS) for (let i = 0; i < seeds.length; i += 3) jobs.push(child(f.name, seeds.slice(i, i + 3)));
  return (await Promise.all(jobs)).flat();
}

export function wideReport(runs: WideRun[], detail = false): { lines: string[]; fails: string[] } {
  const lines: string[] = [];
  const fails: string[] = [];
  const zones = LEVEL1.zones.map((z) => z.id);
  const sum = (rs: WideRun[], m: 'zh' | 'zd', z: string): number => rs.reduce((a, r) => a + (r[m][z] ?? 0), 0);
  const row = (rs: WideRun[], label: string): string =>
    `  ${label} (${rs.length} runs): ${zones.map((z) => `${z} ${sum(rs, 'zh', z)}/${sum(rs, 'zd', z)}`).join('  ')}  deaths ${rs.reduce((a, r) => a + r.deaths, 0)}, finished ${rs.filter((r) => r.ok).length}`;
  lines.push('hearts lost / deaths per zone:');
  lines.push(row(runs, 'all'));
  for (const f of FRAMINGS) lines.push(row(runs.filter((r) => r.f === f.name), f.name.padEnd(15)));
  for (const r of runs) if (!r.ok) fails.push(`${r.f} seed ${r.seed} (${r.v}): ${r.msg}`);
  if (detail) {
    const zc = new Map<string, number>();
    for (const r of runs) for (const [k, n] of Object.entries(r.zc ?? {})) zc.set(k, (zc.get(k) ?? 0) + n);
    for (const z of zones) {
      const parts = [...zc].filter(([k]) => k.startsWith(z + ' ')).sort((a, b) => b[1] - a[1]);
      if (parts.length) lines.push(`    ${z} by cause: ${parts.map(([k, n]) => `${k.slice(2)} ${n}`).join(', ')}`);
    }
  }
  if (detail) for (const r of runs) lines.push(`    ${r.f.padEnd(15)} ${String(r.seed).padEnd(5)} ${r.v.padEnd(10)} ${Math.round(r.time)} s  deaths ${r.deaths} ${r.at.join(' ')}`);
  const t = specialsTable(
    runs.map((r) => r.specials),
    detail,
  );
  lines.push(...t.lines);
  for (const l of t.low) fails.push(`V3.15: ${l} (at least 1)`);
  return { lines, fails };
}

async function main(): Promise<void> {
  const detail = process.argv.includes('--detail');
  const t0 = Date.now();
  const runs = await wideRuns();
  const { lines, fails } = wideReport(runs, detail);
  for (const l of lines) console.log(l);
  for (const f of fails) console.log(`  FAIL  ${f}`);
  console.log(`\n${runs.length} runs in ${((Date.now() - t0) / 1000).toFixed(0)} s: ${fails.length ? `${fails.length} problem(s)` : 'passed'}`);
  if (fails.length) process.exit(1);
}

if ((process.argv?.[1] ?? '').replace(/\\/g, '/').endsWith('tools/sim/wide.ts')) void main();
