#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys

import numpy as np
from scipy.signal import butter, correlate, lfilter, sosfilt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_audio_spec as spec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art-src/audio")
OUT = os.path.join(ROOT, "public/assets/audio")
SOUNDS = os.path.join(ROOT, "src/data/sounds.json")
SR = 44100
SFX_KBPS = 96
MUSIC_KBPS = 128


def decode(path, ch, af=None):
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if af:
        cmd += ["-af", af]
    cmd += ["-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, ch).copy()


def encode(a, path, kbps):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", str(a.shape[1]), "-ar", str(SR), "-i", "-",
                    "-codec:a", "libmp3lame", "-b:a", f"{kbps}k", path],
                   input=np.clip(a, -1, 1).astype(np.float32).tobytes(), check=True)


def takes(folder, name):
    pat = re.compile(re.escape(name) + r"_(\d+)\.mp3$")
    found = []
    for f in os.listdir(folder) if os.path.isdir(folder) else []:
        m = pat.match(f)
        if m:
            found.append((int(m.group(1)), os.path.join(folder, f)))
    return [p for _, p in sorted(found)]


def trim(a, head_db=-38.0, tail_db=-50.0):
    env = np.abs(a).max(axis=1)
    peak = env.max() or 1.0
    hi = np.nonzero(env > peak * 10 ** (head_db / 20))[0]
    lo = np.nonzero(env > peak * 10 ** (tail_db / 20))[0]
    if len(hi) == 0:
        return a
    start = max(0, hi[0] - int(0.004 * SR))
    end = min(len(a), lo[-1] + int(0.03 * SR))
    return a[start:end]


def fade(a, head, tail):
    n = len(a)
    h = min(n // 2, int(head * SR))
    t = min(n // 2, int(tail * SR))
    if h:
        a[:h] *= np.linspace(0, 1, h)[:, None]
    if t:
        a[-t:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, t)))[:, None]
    return a


def cut(a, seconds):
    if seconds is None:
        return fade(a, 0.002, 0.04)
    n = int(seconds * SR)
    a = a[:n]
    return fade(a, 0.002, min(0.15, max(0.03, seconds * 0.25)))


def level(a, peak_db, rms_db=None):
    peak = np.abs(a).max() or 1.0
    g = 10 ** (peak_db / 20) / peak
    if rms_db is not None:
        env = np.abs(a).max(axis=1)
        body = a[env > env.max() * 0.1]
        rms = float(np.sqrt((body ** 2).mean())) or 1e-6
        g = min(g, 10 ** (rms_db / 20) / rms)
    return a * g


def compress(a, thr_db=-22.0, ratio=3.0, attack=0.004, release=0.09):
    x = np.abs(a).max(axis=1).astype(np.float64)
    ka, kr = np.exp(-1 / (attack * SR)), np.exp(-1 / (release * SR))
    env = np.empty_like(x)
    e = 0.0
    for i, v in enumerate(x):
        k = ka if v > e else kr
        e = k * e + (1 - k) * v
        env[i] = e
    db = 20 * np.log10(np.maximum(env, 1e-9))
    over = np.maximum(0.0, db - thr_db)
    gain = 10 ** (-over * (1 - 1 / ratio) / 20)
    return a * gain[:, None]


def seamless(a, xf=0.3, align=False):
    x = int(xf * SR)
    n = len(a)
    if align:
        m = a[:, 0].astype(np.float64)
        head = m[:x]
        ks = np.arange(0, min(int(0.25 * SR), n - 2 * x))
        hn = np.sqrt((head * head).sum())
        cs = np.array([(head * m[n - k - x: n - k]).sum() / (hn * np.sqrt((m[n - k - x: n - k] ** 2).sum()) + 1e-9) for k in ks])
        near = ks[cs >= cs.max() - 0.02]
        k_best = int(near[np.argmin(np.abs(m[n - near - x] - m[n - near - x - 1]))])
        a, n = a[: n - k_best], n - k_best
        t = np.linspace(0, 1, x)[:, None]
        fin = 0.5 - 0.5 * np.cos(np.pi * t)
        out = a[: n - x].copy()
        out[:x] = a[:x] * fin + a[n - x:] * (1 - fin)
        return out
    out = a[: n - x].copy()
    t = np.linspace(0, 1, x)[:, None]
    out[:x] = a[:x] * np.sin(t * np.pi / 2) + a[n - x:] * np.cos(t * np.pi / 2)
    return out


VOICE_AF = f"asetrate={SR}*{2 ** (-1.5 / 12):.5f},aresample={SR},atempo={2 ** (1.5 / 12):.5f}"
DEEP_AF = f"asetrate={SR}*{2 ** (-5 / 12):.5f},aresample={SR}"
DECODE_AF = {"voice": VOICE_AF, "deep": DEEP_AF}


def rumble(a, seconds=2.2, level_db=-9.0, seed=7):
    n = max(len(a), int(seconds * SR))
    rng = np.random.default_rng(seed)
    r = sosfilt(butter(4, 140, btype="low", fs=SR, output="sos"), rng.standard_normal(n))
    t = np.arange(n) / SR
    r *= np.minimum(1.0, t / 0.04) * np.exp(-t / (seconds / 3.2))
    env = np.abs(a).max(axis=1)
    body = float(np.sqrt((a[env > env.max() * 0.1] ** 2).mean()))
    r *= body * 10 ** (level_db / 20) / (np.sqrt((r[: int(0.5 * SR)] ** 2).mean()) + 1e-9)
    out = np.zeros((n, a.shape[1]), dtype=np.float64)
    out[: len(a)] = a
    out += r[:, None]
    return fade(out, 0.0, 0.25)


def spinup(a, r0=0.5, rise=0.55, quiet_db=-12.0):
    n = len(a)
    t = np.arange(n) / SR
    u = np.minimum(1.0, t / rise)
    r = r0 + (1.0 - r0) * (1.0 - (1.0 - u) ** 2)
    pos = np.concatenate([[0.0], np.cumsum(r)[:-1]])
    out = np.interp(pos, np.arange(n), a[:, 0])[:, None]
    out *= (10 ** (quiet_db / 20) + (1 - 10 ** (quiet_db / 20)) * (1.0 - (1.0 - u) ** 2))[:, None]
    return fade(out, 0.002, 0.1)


def zap(a, shelf_db=-8.0, hold=0.03, tau=0.09):
    lo = sosfilt(butter(2, 6000, btype="low", fs=SR, output="sos"), a, axis=0)
    a = lo + 10 ** (shelf_db / 20) * (a - lo)
    tt = np.arange(len(a)) / SR
    return a * np.exp(-np.maximum(0.0, tt - hold) / tau)[:, None]


def treat(name, d, a):
    t = d.get("treat")
    if name == "explosion_big":
        a = rumble(a, d.get("cut", 3.0))
    if t == "tight":
        tt = np.arange(len(a)) / SR
        a = a * np.exp(-np.maximum(0.0, tt - 0.025) / 0.055)[:, None]
    if t == "voice":
        a = compress(level(a, -1.0), -20.0, 3.0)
    if t == "spinup":
        a = spinup(a)
    if t == "zap":
        a = zap(a)
    return a


def kweight(a):
    def biquad(b, a_):
        return np.array(b) / a_[0], np.array(a_) / a_[0]
    g, q, fc = 4.0, 1 / np.sqrt(2), 1500.0
    A = 10 ** (g / 40)
    w = 2 * np.pi * fc / SR
    al = np.sin(w) / (2 * q)
    c = np.cos(w)
    b1, a1 = biquad([A * ((A + 1) + (A - 1) * c + 2 * np.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - 2 * np.sqrt(A) * al)],
                    [(A + 1) - (A - 1) * c + 2 * np.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - 2 * np.sqrt(A) * al])
    w = 2 * np.pi * 38.0 / SR
    al = np.sin(w) / (2 * 0.5)
    c = np.cos(w)
    b2, a2 = biquad([(1 + c) / 2, -(1 + c), (1 + c) / 2], [1 + al, -2 * c, 1 - al])
    return lfilter(b2, a2, lfilter(b1, a1, a, axis=0), axis=0)


def blocks(a, win=0.4, hop=0.05):
    k = kweight(np.concatenate([a, np.zeros((int(win * SR), a.shape[1]), dtype=a.dtype)]))
    p = (k ** 2).sum(axis=1)
    cs = np.concatenate([[0.0], np.cumsum(p)])
    n = int(win * SR)
    h = int(hop * SR)
    idx = np.arange(0, max(1, len(p) - n + 1), h)
    ms = (cs[idx + n] - cs[idx]) / n
    return -0.691 + 10 * np.log10(np.maximum(ms, 1e-12))


def loud_peak(a):
    return float(blocks(a).max())


def loud_whole(a):
    b = blocks(a, 0.4, 0.1)
    b = b[b > -70]
    if len(b) == 0:
        return -70.0
    mean = 10 * np.log10(np.mean(10 ** (b / 10)))
    b = b[b > mean - 10]
    return float(10 * np.log10(np.mean(10 ** (b / 10))))


HOP = 512


def bands(mono, nfft=2048, nb=32):
    n = 1 + (len(mono) - nfft) // HOP
    freqs = np.fft.rfftfreq(nfft, 1 / SR)
    edges = np.geomspace(40, 16000, nb + 1)
    which = np.digitize(freqs, edges) - 1
    win = np.hanning(nfft).astype(np.float32)
    out = np.zeros((n, nb), dtype=np.float32)
    for c0 in range(0, n, 1024):
        idx = np.arange(nfft)[None, :] + HOP * np.arange(c0, min(n, c0 + 1024))[:, None]
        X = np.abs(np.fft.rfft(mono[idx] * win, axis=1)) ** 2
        for b in range(nb):
            sel = which == b
            if sel.any():
                out[c0:c0 + len(idx), b] = X[:, sel].sum(axis=1)
    return np.log(out + 1e-9)


FPS = SR / HOP


def grid(B, bpm):
    flux = np.maximum(0, np.diff(B, axis=0, prepend=B[:1])).sum(axis=1)
    f = flux - flux.mean()
    ac = correlate(f, f, mode="full", method="fft")[len(f) - 1:]
    best = (-np.inf, 60 * FPS / bpm)
    for b in np.arange(bpm * 0.97, bpm * 1.03, 0.02):
        P = 60 * FPS / b
        lags = np.round(P * np.arange(1, 65)).astype(int)
        v = ac[lags[lags < len(ac)]].mean()
        if v > best[0]:
            best = (v, P)
    P = best[1]
    n = int(len(flux) / P) - 1
    beats = lambda ph, step=1: np.round(ph + P * step * np.arange(n // step)).astype(int)
    ph = max(range(int(P)), key=lambda q: flux[beats(q)].sum())
    d0 = ph + P * max(range(4), key=lambda o: flux[beats(ph + o * P, 4)[: max(1, n // 4 - 1)]].mean())
    return P, d0, flux


def features(B):
    Z = (B - B.mean(0)) / (B.std(0) + 1e-6)
    O = np.maximum(0, np.diff(B, axis=0, prepend=B[:1]))
    O = (O - O.mean(0)) / (O.std(0) + 1e-6)
    F = np.concatenate([Z, O], axis=1)
    return F / (np.linalg.norm(F, axis=1, keepdims=True) + 1e-9)


def find_loop(a, target, bpm, smax=20.0, guard=1.5, post=6.0, pre=3.0):
    mono = a.mean(axis=1)
    B = bands(mono)
    F = features(B)
    P, d0, _ = grid(B, bpm)
    bar = 4 * P
    N = len(F)
    Wo, Wi, G = int(post * FPS), int(pre * FPS), int(guard * FPS)
    d0 = d0 % bar
    best = (-9.0, 0, 0, 0, 0.0, 0.0)
    for m in range(int((smax * FPS - d0) / bar) + 1):
        for k in range(int(np.ceil(target * 0.82 * FPS / bar)), int(target * 1.06 * FPS / bar) + 1):
            for js in range(-2, 3):
                s = int(round(d0 + m * bar)) + js
                if s < 0:
                    continue
                for jl in range(-2, 3):
                    L = int(round(k * bar)) + jl
                    if s + L + Wo + G > N:
                        continue
                    after = float((F[s:s + Wo] * F[s + L:s + L + Wo]).sum(axis=1).mean())
                    before = float((F[s - Wi:s] * F[s + L - Wi:s + L]).sum(axis=1).mean()) if s >= Wi else after
                    sc = (after + 0.5 * before) / 1.5 - 0.5 * abs(L / FPS - target) / target + (0.02 if k % 4 == 0 else 0.0)
                    if sc > best[0]:
                        best = (sc, s, L, k, after, before)
    score, S, L, k, after, before = best
    s0, e0 = S * HOP, (S + L) * HOP
    seg = int(1.0 * SR)
    r = 2 * HOP
    ref = mono[s0: s0 + seg]
    zone = mono[max(0, e0 - r): e0 + r + seg]
    c = correlate(zone, ref, mode="valid", method="fft")
    e = max(0, e0 - r) + int(np.argmax(c))
    return s0, e, (after, before), k, 60 * FPS / P


def make_loop(a, s, e, xf=0.3):
    x = int(xf * SR)
    out = a[s:e].copy()
    t = np.linspace(0, 1, x)[:, None]
    fin = 0.5 - 0.5 * np.cos(np.pi * t)
    out[:x] = a[s:s + x] * fin + a[e:e + x] * (1 - fin)
    return out


def bar_cut(a, target, bpm):
    B = bands(a.mean(axis=1))
    P = grid(B, bpm)[0]
    k = max(1, int(round(target * FPS / (4 * P))))
    return a[: int(round(k * 4 * P * HOP))], k, 60 * FPS / P


def do_sfx(only):
    for name, d in spec.SFX.items():
        if only and name not in only:
            continue
        paths = takes(os.path.join(SRC, "sfx"), name)
        if not paths:
            print(f"sfx   {name:22s} MISSING raw takes")
            continue
        outs = []
        for p in paths:
            a = decode(p, 1, DECODE_AF.get(d.get("treat")))
            if d.get("loop"):
                if d.get("span"):
                    a = a[int(d["span"][0] * SR): int(d["span"][1] * SR)]
                a = seamless(a - a.mean(), 0.3, d.get("align", False))
            else:
                a = trim(a, -24.0 if d.get("snap") else -38.0, -50.0)
                a = cut(a, d.get("cut"))
                a = treat(name, d, a)
            outs.append(level(a, -1.5, -14.0))
        ls = [loud_peak(a) for a in outs]
        for p, a, l in zip(paths, outs, ls):
            a = a * 10 ** ((min(ls) - l) / 20)
            encode(a, os.path.join(OUT, "sfx", os.path.basename(p)), SFX_KBPS)
            print(f"sfx   {os.path.basename(p):26s} {len(a) / SR:5.2f}s  {min(ls):6.1f} LUFS")


def do_music(only):
    for name, d in spec.MUSIC.items():
        if only and name not in only:
            continue
        p = os.path.join(SRC, "music", name + ".mp3")
        if not os.path.exists(p):
            print(f"music {name:10s} MISSING raw take")
            continue
        a = decode(p, 2)
        note = ""
        if name == "title":
            a = trim(a, -40.0, -60.0)
            a, k, bpm = bar_cut(a, d["target"], d["bpm"])
            a = fade(a, 0.004, 0.06)
            note = f"{k} bars at {bpm:.1f} bpm, cut so its opening fanfare comes back in on the beat"
        elif d.get("loop"):
            s, e, score, k, bpm = find_loop(a, d["target"], d["bpm"])
            a = make_loop(a, s, e)
            note = f"{k} bars at {bpm:.1f} bpm, loop from raw {s / SR:.2f}s to {e / SR:.2f}s (match after {score[0]:.2f}, before {score[1]:.2f})"
        else:
            a = fade(trim(a, -45.0, -45.0), 0.01, 0.3)
        a = a * min(10 ** (-1.0 / 20) / (np.abs(a).max() or 1.0), 10 ** ((-17.0 - loud_whole(a)) / 20))
        encode(a, os.path.join(OUT, "music", name + ".mp3"), MUSIC_KBPS)
        print(f"music {name:10s} {len(a) / SR:6.2f}s  {note}")


def write_sounds(data):
    out = ["{"]
    kinds = list(data.keys())
    for ki, kind in enumerate(kinds):
        out.append(f'  "{kind}": {{')
        items = list(data[kind].items())
        for i, (name, d) in enumerate(items):
            body = ", ".join(f'"{k}": {json.dumps(v)}' for k, v in d.items())
            out.append(f'    "{name}": {{ {body} }}' + ("," if i < len(items) - 1 else ""))
        out.append("  }" + ("," if ki < len(kinds) - 1 else ""))
    out.append("}")
    with open(SOUNDS, "w") as f:
        f.write("\n".join(out) + "\n")


def gain_for(want, have, name):
    g = 10 ** ((want - have) / 20)
    if g > 1.0:
        print(f"  {name}: cannot reach {want} LUFS (file is {have:.1f}); playing it at full level")
        g = 1.0
    return round(g, 3)


def do_mix():
    data = {"sfx": {}, "music": {}}
    for name, d in spec.SFX.items():
        files = takes(os.path.join(OUT, "sfx"), name)
        if not files:
            print(f"  (no file for sfx/{name}: left out of sounds.json, so it is silent)")
            continue
        have = max(loud_peak(decode(f, 1)) for f in files)
        e = {"files": [os.path.relpath(f, OUT) for f in files], "gain": gain_for(d["lufs"], have, name)}
        if d.get("loop"):
            e["loop"] = True
        data["sfx"][name] = e
        print(f"mix   sfx   {name:22s} file {have:6.1f}  plays at {d['lufs']:4d} LUFS  gain {e['gain']:.3f}")
    for name, d in spec.MUSIC.items():
        f = os.path.join(OUT, "music", name + ".mp3")
        if not os.path.exists(f):
            print(f"  (no file for music/{name}: left out of sounds.json)")
            continue
        have = loud_whole(decode(f, 2))
        data["music"][name] = {"file": f"music/{name}.mp3", "gain": gain_for(d["lufs"], have, name), "loop": bool(d.get("loop"))}
        print(f"mix   music {name:22s} file {have:6.1f}  plays at {d['lufs']:4d} LUFS  gain {data['music'][name]['gain']:.3f}")
    write_sounds(data)
    print("wrote", os.path.relpath(SOUNDS, ROOT))


def do_check():
    data = json.load(open(SOUNDS))
    bad = 0
    total = 0
    rows = []
    for kind in ("sfx", "music"):
        for name, d in data[kind].items():
            files = d["files"] if kind == "sfx" else [d["file"]]
            table = spec.SFX.get(name, {}) if kind == "sfx" else spec.MUSIC.get(name, {})
            for rel in files:
                f = os.path.join(OUT, rel)
                warn = []
                if not os.path.exists(f):
                    print(f"MISSING {rel}")
                    bad += 1
                    continue
                total += os.path.getsize(f)
                r = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-f", "null", "-"], capture_output=True, text=True)
                if r.returncode != 0 or r.stderr.strip():
                    warn.append("DECODE ERROR " + r.stderr.strip()[:120])
                a = decode(f, 1 if kind == "sfx" else 2)
                dur = len(a) / SR
                pk = 20 * np.log10(np.abs(a).max() + 1e-12)
                lu = loud_peak(a) if kind == "sfx" else loud_whole(a)
                plays = lu + 20 * np.log10(max(d["gain"], 1e-6))
                if pk > -0.3:
                    warn.append("CLIPS")
                if lu < -45:
                    warn.append("SILENT")
                limit = table.get("cut") or (table.get("dur", 3) + 0.5 if kind == "sfx" else table.get("target", 60) * 1.12)
                if kind == "sfx" and dur > limit + 0.05:
                    warn.append(f"LONG (> {limit:.2f}s)")
                if kind == "music" and dur > limit:
                    warn.append("LONG")
                extra = ""
                if d.get("loop"):
                    edge = int(0.5 * SR)
                    head = 10 * np.log10(np.mean(kweight(a[:edge]) ** 2) + 1e-12)
                    tail = 10 * np.log10(np.mean(kweight(a[-edge:]) ** 2) + 1e-12)
                    step = np.abs(np.diff(a, axis=0)).mean(axis=1)
                    jump = float(np.abs(a[0] - a[-1]).mean() / (np.percentile(step, 99) + 1e-9))
                    extra = f"  loop ends {head - tail:+5.1f} dB, wrap step {jump:4.2f} of p99"
                    if abs(head - tail) > 3.0 and name != "title":
                        warn.append("LOOP LEVEL JUMP")
                    if jump > 1.0:
                        warn.append("LOOP CLICK")
                bad += bool(warn)
                rows.append(f"{kind:5s} {rel:34s} {dur:6.2f}s  peak {pk:6.1f} dBFS  {lu:6.1f} LUFS  plays {plays:6.1f}{extra}  {' '.join(warn)}")
    print("\n".join(rows))
    size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(OUT) for f in fs)
    print(f"{len(rows)} files referenced, {total / 1e6:.2f} MB; folder {size / 1e6:.2f} MB; {bad} with warnings")
    missing = [n for n in spec.SFX if n not in data["sfx"]] + [n for n in spec.MUSIC if n not in data["music"]]
    if missing:
        print("not in sounds.json:", ", ".join(missing))
    return bad


def main():
    args = sys.argv[1:]
    only = None
    if "--only" in args:
        i = args.index("--only")
        only = set(args[i + 1].split(","))
        args = args[:i] + args[i + 2:]
    what = set(args) or {"sfx", "music", "mix", "check"}
    if "sfx" in what:
        do_sfx(only)
    if "music" in what:
        do_music(only)
    if "mix" in what:
        do_mix()
    if "check" in what:
        sys.exit(1 if do_check() else 0)


if __name__ == "__main__":
    main()
