import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { open } from './rig.mjs';
import { build, readJson, ROOT } from './script.mjs';
import { snap as makeSnap } from './snap.mjs';
import { boxes, pan, report } from './frame.mjs';

const args = process.argv.slice(2);
const flags = new Set(args.filter((a) => a.startsWith('--')));
const opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const [listPath, only] = args.filter((a, i) => !a.startsWith('--') && !(i > 0 && ['--out', '--scale', '--every', '--snap'].includes(args[i - 1])));
if (!listPath) {
  console.log('usage: npx tsx tools/film/record.mjs <shot list.json> [shot,shot,...] [--fresh] [--snap id|new] [--peek | --every n] [--out dir] [--scale n]');
  process.exit(1);
}
const list = readJson(listPath);
const out = path.resolve(ROOT, opt('--out', list.out ?? 'film/shots/' + path.basename(listPath, '.json')));
const scale = Number(opt('--scale', String(list.scale ?? 1)));
const peek = flags.has('--peek');
const every = Number(opt('--every', '0'));
const want = only ? new Set(only.split(',')) : null;
const chosen = Object.entries(list.shots).filter(([name]) => !want || want.has(name));
let snapId = opt('--snap', list.snap ?? null);
if (snapId === 'new') snapId = makeSnap().name;
const snapRel = snapId ? `film/snap/${snapId}` : null;
if (snapRel && !fs.existsSync(path.join(ROOT, snapRel, 'src/main.ts'))) throw new Error(`no snapshot at ${snapRel}`);
const code = snapRel ? path.join(ROOT, snapRel) : ROOT;
const { resolve, run, stamp } = await import(path.join(code, 'tools/film/replay.ts'));
if (snapRel) console.log(`filming the snapshot ${snapRel}`);

const baseOf = (spec) => (typeof spec === 'string' ? spec : spec.base ? baseOf(spec.base) : null);

if (flags.has('--fresh')) {
  const files = new Set(chosen.map(([, s]) => baseOf(s.replay)).filter(Boolean));
  for (const file of files) {
    const how = list.runs?.[file];
    if (!how) throw new Error(`--fresh: the list's "runs" does not say how ${file} is made`);
    const v = how.view ?? list.view;
    let ok = false;
    for (const seed of how.seeds ?? [7]) {
      const cmd = ['tsx', path.join(ROOT, 'tools/film/play.mjs'), '--out', file, '--view', `${v[0]},${v[1]},${v[2] ? 1 : 0}`, '--seed', String(seed), '--level', String(how.level ?? 1), '--bot', how.bot, ...(snapId ? ['--snap', snapId] : []), ...(how.ppu ? ['--ppu', String(how.ppu)] : []), ...(how.args ?? [])];
      const r = spawnSync('npx', cmd, { cwd: ROOT, encoding: 'utf8' });
      const said = (r.stdout + r.stderr).trim().split('\n').pop();
      console.log(`run ${file} seed ${seed}: ${said}`);
      if (r.status === 0 && fs.existsSync(path.join(ROOT, file)) && (said.startsWith('PASS') || how.partial)) {
        ok = true;
        break;
      }
    }
    if (!ok) throw new Error(`--fresh: no seed of ${how.bot} finished for ${file}`);
  }
}

const eventsOf = new Map();
const events = (key, rep) => {
  if (!eventsOf.has(key)) eventsOf.set(key, rep.events ?? run(rep).events);
  return eventsOf.get(key);
};
const shots = [];
for (const [name, s] of chosen) {
  const rep = build(s.replay);
  const key = JSON.stringify(s.replay);
  let at = s.at;
  if (typeof at === 'object') {
    try {
      at = resolve(events(key, rep), at);
    } catch (e) {
      console.log(`SKIPPED ${name}: ${e.message}`);
      continue;
    }
  }
  shots.push({ name, s, at, rep, key, group: `${rep.level}|${rep.view.w},${rep.view.top},${rep.view.portrait ? 1 : 0}|${list.runs?.[baseOf(s.replay)]?.ppu ?? rep.ppu ?? ''}` });
}
const groups = new Map();
for (const sh of shots) {
  if (!groups.has(sh.group)) groups.set(sh.group, []);
  groups.get(sh.group).push(sh);
}

async function arrive(film, sh, state) {
  const pre = sh.s.pre ?? 90;
  const at = sh.at;
  const from = Math.max(0, at - 1 - pre);
  if (state.cur !== sh.key || state.tick > from) {
    await film.start(sh.rep);
    state.cur = sh.key;
    state.tick = 0;
  }
  const stride = 500;
  const marks = [];
  for (let k = Math.ceil((state.tick + 1) / stride) * stride; k <= from; k += stride) marks.push(k);
  const got = await film.ff(from - state.tick, marks);
  const ref = sh.rep.check ? sh.rep.check : run(sh.rep, marks, from).samples;
  let worst = 0;
  let checked = 0;
  for (const m of marks) {
    const a = got[m];
    const b = ref[m];
    if (!a || !b) continue;
    checked++;
    worst = Math.max(worst, Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]));
  }
  if (!(worst <= 1e-9)) throw new Error(`${sh.name}: the page does not replay ${sh.rep.file ?? 'this run'} (hero off by ${worst} by tick ${from}); the game has changed since it was recorded: record it again (--fresh)`);
  await film.run(at - 1 - from);
  const st = await film.eval(() => window.__dir.state());
  if (st.tick !== at - 1) throw new Error(`${sh.name}: expected tick ${at - 1} before the first frame, the world is at ${st.tick}`);
  state.checked = checked;
}

fs.mkdirSync(out, { recursive: true });
const t0 = Date.now();
const summary = [];
for (const [, group] of groups) {
  group.sort((a, b) => (a.key < b.key ? -1 : a.key > b.key ? 1 : a.at - b.at));
  const { level, view } = group[0].rep;
  const ppu = list.runs?.[baseOf(group[0].s.replay)]?.ppu ?? group[0].rep.ppu;
  const film = await open({ level, view, scale, snap: snapRel, frame: list.frame ?? [1080, 1080], ppu });
  const page = film.page;
  const state = { cur: null, tick: 0, checked: 0 };
  for (const sh of group) {
    const s0 = Date.now();
    const dir = path.join(out, sh.name);
    const frames = sh.s.frames;
    const evs = events(sh.key, sh.rep);
    const keepOpts = { keep: sh.s.keep ?? undefined, extra: sh.s.extra ?? [] };
    const lens = { slow: sh.s.slow ?? [], zoom: sh.s.zoom ?? 1, center: sh.s.center ?? [0.5, 0.5], move: sh.s.move ?? null, follow: sh.s.follow ?? null, flash: sh.s.flash ?? list.flash ?? 1 };
    const auto = (page.W > film.frame[0] + 0.5 || page.H > film.frame[1] + 0.5) && !sh.s.move && !sh.s.center && !sh.s.follow && !sh.s.whole;
    let panned = '';
    if (auto) {
      await arrive(film, sh, state);
      const dry = await film.shoot(dir, frames, { ...lens, peek: [] });
      const p = pan(dry.meta, boxes(dry.meta, evs, keepOpts), page, { margin: sh.s.margin ?? 0.6, smooth: sh.s.smooth ?? 1.2, still: sh.s.still ?? 'auto', frame: film.frame, zoom: sh.s.zoom ?? 1 });
      lens.path = p.track;
      panned = p.held ? '  window held still' : `  window pans ${p.fastest.toFixed(2)} units/s at most${p.short ? `, ${p.short} frames too wide for it` : ''}`;
      state.tick = Infinity;
    }
    await arrive(film, sh, state);
    const peekAt = every ? Array.from({ length: frames }, (_, i) => i).filter((i) => i % every === 0 || i === frames - 1) : peek ? [0, Math.floor(frames / 3), Math.floor((frames * 2) / 3), frames - 1] : null;
    const shot = await film.shoot(dir, frames, { ...lens, peek: peekAt });
    const bx = boxes(shot.meta, evs, keepOpts);
    fs.writeFileSync(path.join(dir, 'keep.json'), JSON.stringify(bx.map((list) => list.map((b) => ({ ...b, x0: Math.round(b.x0), y0: Math.round(b.y0), x1: Math.round(b.x1), y1: Math.round(b.y1) })))));
    fs.writeFileSync(path.join(dir, 'shot.json'), JSON.stringify({ name: sh.name, ...sh.s, at: sh.at, level, view, page, frame: list.frame ?? [1080, 1080], scale, seed: sh.rep.seed, snap: snapRel }, null, 1));
    const end = await film.eval(() => window.__dir.state());
    state.tick = end.tick;
    console.log(`${sh.name.padEnd(18)} ticks ${sh.at}..${end.tick}  ${frames} frames  page ${page.W}x${page.H}  checks ${state.checked} ok  ${((Date.now() - s0) / 1000).toFixed(1)} s${panned}`);
    summary.push(report(sh.name, shot.meta, bx, page).text);
  }
  if (film.logs.length) console.log('page:', film.logs.slice(0, 6).join(' | '));
  await film.close();
}
console.log('framing, least room inside the frame (units):\n' + summary.join('\n'));
console.log('done in', ((Date.now() - t0) / 1000).toFixed(1), 's ->', path.relative(ROOT, out));
