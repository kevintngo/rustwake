export const HERO_BOX = [-0.7, -0.05, 0.7, 1.6];
export const BOSS_BOX = [-3.75, -0.1, 3.75, 5.3];

const KEEP = {
  explode: { before: 6, after: 40, box: (e) => { const r = Math.max(1, e.a || 1); return e.y > 1 ? [-0.8 * r, -0.8 * r, 0.8 * r, 0.8 * r] : [-r, -0.3, r, 1.6 * r]; } },
  veh_wreck: { before: 30, after: 40, box: () => [-1.8, -0.4, 1.8, 2] },
  hop: { before: 20, after: 10, box: () => [-0.6, -0.2, 0.6, 1.7] },
  punt: { before: 15, after: 20, box: () => [-0.6, -0.3, 0.6, 0.8] },
  drum_hit: { before: 10, after: 10, box: () => [-0.6, -0.5, 0.6, 0.8] },
  commander_out: { before: 0, after: 60, box: () => [-0.7, -0.3, 0.7, 1.6] },
};

export function boxes(meta, events = [], { keep = Object.keys(KEEP), extra = [] } = {}) {
  const want = new Set(keep);
  const live = events.filter((e) => want.has(e.type) && KEEP[e.type]);
  return meta.map((m) => {
    const p = m.pose;
    const px = (X) => (X - p.cx) * p.ppu;
    const py = (Y) => p.gy - Y * p.ppu;
    const box = (label, X, Y, b) => ({ label, x0: px(X + b[0]), y0: py(Y + b[3]), x1: px(X + b[2]), y1: py(Y + b[1]) });
    const out = [box('her', p.hx, p.hy, p.hb ?? HERO_BOX)];
    if (p.bx !== null && p.bx !== undefined) out.push(box('boss', p.bx, p.by, p.bb ?? BOSS_BOX));
    for (const e of live) {
      const k = KEEP[e.type];
      if (m.tick < e.tick - k.before || m.tick > e.tick + k.after) continue;
      out.push(box(`${e.type}${e.s ? ' ' + e.s : ''} @${e.tick}`, e.x, e.y, k.box(e)));
    }
    for (const x of extra) if (m.tick >= x.from && m.tick <= x.to) out.push(box(x.label, x.x, x.y, x.box));
    return out;
  });
}

function band(d0, d1, d2, rhs) {
  const n = d0.length;
  const l0 = new Float64Array(n);
  const l1 = new Float64Array(n);
  const l2 = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    l2[i] = i >= 2 ? d2[i - 2] / l0[i - 2] : 0;
    l1[i] = i >= 1 ? (d1[i - 1] - (i >= 2 ? l2[i] * l1[i - 1] : 0)) / l0[i - 1] : 0;
    l0[i] = Math.sqrt(d0[i] - l1[i] * l1[i] - l2[i] * l2[i]);
  }
  const y = new Float64Array(n);
  for (let i = 0; i < n; i++) y[i] = (rhs[i] - (i >= 1 ? l1[i] * y[i - 1] : 0) - (i >= 2 ? l2[i] * y[i - 2] : 0)) / l0[i];
  const x = new Float64Array(n);
  for (let i = n - 1; i >= 0; i--) x[i] = (y[i] - (i + 1 < n ? l1[i + 1] * x[i + 1] : 0) - (i + 2 < n ? l2[i + 2] * x[i + 2] : 0)) / l0[i];
  return x;
}

function glide(goal, wt, lo, hi, secs, fps) {
  const n = goal.length;
  if (n < 3) return goal.map((g, i) => Math.min(hi[i], Math.max(lo[i], g)));
  const per = (secs * 2 * fps) / (2 * Math.PI);
  const k2 = per ** 4;
  const k1 = per ** 2 / 4;
  const base0 = new Float64Array(n);
  const base1 = new Float64Array(n);
  const base2 = new Float64Array(n);
  for (let i = 0; i < n; i++) base0[i] = wt[i];
  for (let i = 0; i + 1 < n; i++) {
    base0[i] += k1;
    base0[i + 1] += k1;
    base1[i] -= k1;
  }
  for (let r = 1; r + 1 < n; r++) {
    const c = [1, -2, 1];
    for (let a = 0; a < 3; a++) {
      for (let b = a; b < 3; b++) {
        const v = k2 * c[a] * c[b];
        if (a === b) base0[r - 1 + a] += v;
        else if (b - a === 1) base1[r - 1 + a] += v;
        else base2[r - 1 + a] += v;
      }
    }
  }
  const big = 1e6 * (1 + k2);
  const fix = new Int8Array(n);
  let x = null;
  for (let it = 0; it < 300; it++) {
    const d0 = Float64Array.from(base0);
    const rhs = goal.map((g, i) => wt[i] * g);
    for (let i = 0; i < n; i++) {
      if (!fix[i]) continue;
      d0[i] += big;
      rhs[i] += big * (fix[i] < 0 ? lo[i] : hi[i]);
    }
    x = band(d0, base1, base2, rhs);
    let changed = false;
    for (let i = 0; i < n; i++) {
      if (lo[i] > hi[i]) continue;
      if (!fix[i] && x[i] < lo[i] - 1e-6) {
        fix[i] = -1;
        changed = true;
      } else if (!fix[i] && x[i] > hi[i] + 1e-6) {
        fix[i] = 1;
        changed = true;
      }
    }
    if (!changed) {
      for (let i = 0; i < n; i++) {
        if ((fix[i] < 0 && x[i] > lo[i] + 1e-7) || (fix[i] > 0 && x[i] < hi[i] - 1e-7)) {
          fix[i] = 0;
          changed = true;
        }
      }
      if (!changed) break;
    }
  }
  return Array.from(x, (v, i) => (lo[i] <= hi[i] ? Math.min(hi[i], Math.max(lo[i], v)) : v));
}

function axis(meta, bx, { size, room, lo0, hi1, margin, need, prefer, soft }) {
  const lo = [];
  const hi = [];
  const goal = [];
  const wt = [];
  let short = 0;
  const top = room - size;
  for (let i = 0; i < meta.length; i++) {
    const ppu = meta[i].pose.ppu;
    let a = 0;
    let c = -1;
    for (const drop of [false, true]) {
      let L = Infinity;
      let R = -Infinity;
      for (const b of bx[i]) {
        if (drop && soft.includes(b.label)) continue;
        L = Math.min(L, Math.max(0, lo0(b)));
        R = Math.max(R, Math.min(room, hi1(b)));
      }
      if (L === Infinity) {
        a = 0;
        c = top;
        break;
      }
      for (const m of [margin, need]) {
        const px = m * ppu;
        a = Math.max(0, R >= room - 0.5 ? top : R + px - size);
        c = Math.min(top, L <= 0.5 ? 0 : L - px);
        if (a <= c) break;
      }
      if (a <= c) break;
    }
    if (a > c) short++;
    lo.push(a);
    hi.push(c);
    const want = prefer ? prefer(meta[i]) : null;
    goal.push(a <= c ? (want === null ? (a + c) / 2 : Math.min(c, Math.max(a, want))) : Math.min(top, Math.max(0, (a + c) / 2)));
    wt.push(a <= c ? 1 : 25);
  }
  return { lo, hi, goal, wt, short, top };
}

function solve(meta, ax, { smooth, still, fps, prefer }) {
  const { lo, hi, goal, wt, short, top } = ax;
  const A = Math.max(...lo);
  const C = Math.min(...hi.map((c, i) => (lo[i] <= c ? c : Infinity)));
  const fits = !short && A <= C;
  if (top <= 0.5) return { x: new Array(meta.length).fill(0), held: true, short: 0 };
  if (still === true || (still === 'auto' && fits)) {
    const sorted = [...goal].sort((p, q) => p - q);
    const mid = prefer ? goal[0] : sorted[Math.floor(sorted.length / 2)];
    const v = A <= C ? Math.min(C, Math.max(A, mid)) : (A + C) / 2;
    return { x: new Array(meta.length).fill(Math.min(top, Math.max(0, v))), held: true, short };
  }
  return { x: glide(goal, wt, lo, hi, smooth, fps).map((v) => Math.min(top, Math.max(0, v))), held: false, short };
}

export function pan(meta, bx, page, { margin = 0.6, need = 0.3, smooth = 1.2, still = 'auto', fps = 60, frame = [page.H, page.H], soft = ['boss'], zoom = 1 } = {}) {
  const wh = zoom >= 1 ? Math.min(page.H, frame[1]) / zoom : Math.min(page.H, Math.min(page.H, frame[1]) / zoom);
  const ww = Math.min(page.W, wh * (frame[0] / frame[1]));
  const ground = (m) => m.pose.gy - 0.8 * wh;
  const ax = axis(meta, bx, { size: ww, room: page.W, lo0: (b) => b.x0, hi1: (b) => b.x1, margin, need, soft });
  const ay = axis(meta, bx, { size: wh, room: page.H, lo0: (b) => b.y0, hi1: (b) => b.y1, margin, need, soft, prefer: ground });
  const x = solve(meta, ax, { smooth, still, fps });
  const y = solve(meta, ay, { smooth, still, fps, prefer: ground });
  let fastest = 0;
  for (let i = 1; i < meta.length; i++) fastest = Math.max(fastest, (Math.hypot(x.x[i] - x.x[i - 1], y.x[i] - y.x[i - 1]) * fps) / meta[i].pose.ppu);
  return { track: x.x.map((v, i) => [(v + ww / 2) / page.W, (y.x[i] + wh / 2) / page.H, zoom]), fastest, held: x.held && y.held, short: Math.max(x.short, y.short) };
}

export function clearance(meta, bx, page) {
  return meta.map((m, i) => {
    const [wx, wy, ww, wh = ww] = m.win ?? [0, 0, page.W, page.H];
    return bx[i].map((b) => {
      const past = Math.max(0, -b.x0, b.x1 - page.W, -b.y0, b.y1 - page.H) / m.pose.ppu;
      const x0 = Math.max(0, b.x0);
      const x1 = Math.min(page.W, b.x1);
      const y0 = Math.max(0, b.y0);
      const y1 = Math.min(page.H, b.y1);
      const inner = Math.min(x0 - wx, wx + ww - x1, y0 - wy, wy + wh - y1) / m.pose.ppu;
      return { label: b.label, room: past > 0 ? Math.min(inner, -past) : inner, past };
    });
  });
}

export function report(name, meta, bx, page, need = 0.3, from = 0, to = meta.length - 1) {
  const cl = clearance(meta, bx, page);
  const worst = new Map();
  for (let i = from; i <= to && i < cl.length; i++) {
    for (const c of cl[i]) {
      const key = c.label.replace(/ @\d+$/, '');
      const w = worst.get(key);
      if (!w || c.room < w.room) worst.set(key, { room: c.room, past: c.past, i });
    }
  }
  const lines = [];
  let bad = 0;
  for (const [label, w] of worst) {
    const ok = w.room >= need;
    if (!ok) bad++;
    const why = w.past > 0 ? ` (${w.past.toFixed(2)} units of it lie outside the game's own view)` : '';
    lines.push(`${ok ? '  ok ' : '  BAD'} ${label.padEnd(22)} least room ${w.room.toFixed(2)} units at frame ${w.i}${why}`);
  }
  return { bad, text: `${name}: frames ${from}..${to}\n${lines.join('\n')}` };
}
