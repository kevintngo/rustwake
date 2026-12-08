import glob
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FPS = 60
SR = 48000
SFX_BUS = 0.9
MUSIC_BUS = 0.8
NEW_SFX_GAIN = 0.28
TAIL = 0.3
LEAD = 0.25


def ff(*args, inp=None):
    return subprocess.run(['ffmpeg', '-v', 'error', '-y', *args], input=inp, capture_output=True, check=True).stdout


def decode(path, start=0.0, dur=None):
    a = ['-ss', f'{start:.4f}'] if start else []
    if dur:
        a += ['-t', f'{dur:.4f}']
    raw = ff(*a, '-i', path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-')
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def rel(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def db(x):
    return 20 * math.log10(max(1e-9, float(x)))


def rms(x):
    return float(np.sqrt((x.astype(np.float64) ** 2).mean())) if len(x) else 0.0


def grid(cut):
    segs = []
    t = 0.0
    for m in cut['music']:
        period = 60.0 / m['bpm']
        segs.append({**m, 'period': period, 'at': t})
        t += m['beats'] * period
    return segs, t


def beat_time(segs, k):
    for s in segs:
        if k <= s['beats']:
            return s['at'] + k * s['period']
        k -= s['beats']
    s = segs[-1]
    return s['at'] + (s['beats'] + k) * s['period']


def timeline(cut, segs):
    out = []
    beat = 0.0
    for e in cut['edit']:
        a = round(beat_time(segs, beat) * FPS)
        b = round(beat_time(segs, beat + e['beats']) * FPS)
        out.append({**e, 'start': a, 'n': b - a, 'first': e.get('first', 0), 'beat': beat})
        beat += e['beats']
    total = round(beat_time(segs, beat) * FPS) + round(cut.get('tail', 0) * FPS)
    if cut.get('tail'):
        out[-1]['n'] += total - (out[-1]['start'] + out[-1]['n'])
    return out, total


class Bank:
    def __init__(self):
        table = json.load(open(os.path.join(ROOT, 'src/data/sounds.json')))
        self.defs = {k: list(v['files']) for k, v in table['sfx'].items()}
        known = {f for v in self.defs.values() for f in v}
        for p in sorted(glob.glob(os.path.join(ROOT, 'public/assets/audio/sfx/*'))):
            f = 'sfx/' + os.path.basename(p)
            if f in known:
                continue
            base = re.sub(r'(_\d+)?\.[a-z0-9]+$', '', os.path.basename(p), flags=re.I)
            if base in table['sfx']:
                continue
            self.defs.setdefault(base, []).append(f)
        self.cache = {}
        self.rng = random.Random(7)

    def has(self, name):
        return bool(self.defs.get(name))

    def load(self, f):
        if f not in self.cache:
            self.cache[f] = decode(os.path.join(ROOT, 'public/assets/audio', f)).mean(axis=1)
        return self.cache[f]

    def pick(self, name):
        files = self.defs[name]
        return self.load(files[self.rng.randrange(len(files))])

    def first(self, name):
        return self.load(self.defs[name][0])


def resample(x, rate):
    if abs(rate - 1) < 1e-4:
        return x
    idx = np.arange(0, len(x) - 1, rate)
    return np.interp(idx, np.arange(len(x)), x).astype(np.float32)


def place(mix, x, at, gain, pan, lo=None, hi=None, fade_in=0.02, tail=TAIL):
    x = x.astype(np.float32) * gain
    if lo is not None and at < lo:
        x = x[lo - at:]
        at = lo
        k = min(len(x), int(fade_in * SR))
        x[:k] *= np.linspace(0, 1, k)
    if hi is not None and at + len(x) > hi:
        k = max(0, hi - at)
        tail = int(tail * SR)
        env = np.ones(len(x), dtype=np.float32)
        seg = env[k:k + tail]
        env[k:k + tail] = np.cos(np.linspace(0, np.pi / 2, len(seg))) ** 2
        env[k + tail:] = 0
        x = x * env
    x = x[: max(0, len(mix) - at)]
    if at < 0 or not len(x):
        return
    a = (max(-1.0, min(1.0, pan)) + 1) * np.pi / 4
    mix[at:at + len(x), 0] += x * math.cos(a)
    mix[at:at + len(x), 1] += x * math.sin(a)


def approach(target, start, tau, n):
    if tau <= 0:
        return np.full(n, target, dtype=np.float32)
    t = np.arange(n) / SR
    return (target + (start - target) * np.exp(-t / tau)).astype(np.float32)


def shot_sounds(bank, shots, c, total, opts, rng):
    mix = np.zeros((int(total / FPS * SR) + SR, 2), dtype=np.float32)
    path = os.path.join(rel(shots), c['shot'], 'sfx.json')
    if not os.path.exists(path):
        return mix, 0
    rec = json.load(open(path))
    meta_path = os.path.join(rel(shots), c['shot'], 'meta.json')
    speeds = [m['speed'] for m in json.load(open(meta_path))['meta']] if os.path.exists(meta_path) else []
    skip = set(opts.get('skip', []))
    first = c['first']
    lo = int(c['start'] / FPS * SR)
    hi = int((c['start'] + c['n']) / FPS * SR)
    to_film = lambda t: c['start'] / FPS + t - first / FPS
    loops = {l['name']: {'gain': l['gain'], 'on': True, 'since': -1e9} for l in rec.get('loops', [])}
    timeline_loops = {}
    count = 0
    solos = {}
    for e in sorted(rec['events'], key=lambda e: e['t']):
        name = e['name'] if 'name' in e else ''
        if e['k'] == 'loop':
            if name in skip:
                continue
            timeline_loops.setdefault(name, []).append(e)
            continue
        if e['k'] not in ('play', 'solo') or name in skip or not bank.has(name):
            continue
        tf = to_film(e['t'])
        if tf < c['start'] / FPS - LEAD or tf >= (c['start'] + c['n']) / FPS - 0.01:
            continue
        x = bank.pick(name)
        sp = speeds[e['i']] if 0 <= e.get('i', -1) < len(speeds) else 1
        jitter = 0.96 + rng.random() * 0.08 if e['k'] == 'play' else 0.97 + rng.random() * 0.06
        rate = e.get('rate', 1) * jitter * (max(0.55, sp ** 0.6) if sp < 1 else 1)
        x = resample(x, rate)
        at = int(tf * SR)
        g = e['gain'] * SFX_BUS * 10 ** (opts.get('sound', {}).get(name, 0) / 20)
        pan = e.get('pan', 0) * opts.get('width', 1)
        if e['k'] == 'solo':
            solos.setdefault(name, []).append((at, x, g, pan))
        else:
            place(mix, x, at, g, pan, lo=lo, hi=hi)
        count += 1
    for name, voices in solos.items():
        for j, (at, x, g, pan) in enumerate(voices):
            nxt = voices[j + 1][0] if j + 1 < len(voices) else None
            if nxt is not None and nxt < hi:
                place(mix, x, at, g, pan, lo=lo, hi=nxt, tail=0.015)
            else:
                place(mix, x, at, g, pan, lo=lo, hi=hi)
    for name, evs in timeline_loops.items():
        if not bank.has(name):
            continue
        src = bank.first(name)
        n = hi - lo
        env = np.zeros(n, dtype=np.float32)
        state = loops.get(name)
        cur = state['gain'] if state else 0.0
        target = cur
        tau = 0.1
        pos = 0
        on = state is not None
        marks = []
        for e in evs:
            k = int(to_film(e['t']) * SR) - lo
            marks.append((k, e))
        marks.sort(key=lambda m: m[0])
        pre = [m for m in marks if m[0] <= 0]
        for k, e in pre:
            if e['on']:
                on = True
                target = e['gain']
                cur = e['gain']
            else:
                on = False
                target = 0.0
                cur = 0.0
        for k, e in [m for m in marks if m[0] > 0] + [(n, None)]:
            k = min(n, k)
            if k > pos:
                seg = approach(target, cur, tau, k - pos)
                env[pos:k] = seg
                cur = float(seg[-1])
                pos = k
            if e is None:
                break
            target = e['gain'] if e['on'] else 0.0
            tau = e.get('fade', 0.1)
            on = on or e['on']
        if not env.any():
            continue
        reps = int(math.ceil((n + SR) / len(src))) + 1
        tiled = np.tile(src, reps)
        off = int(rng.random() * len(src))
        body = tiled[off:off + n]
        out = body * env * SFX_BUS * 10 ** (opts.get('sound', {}).get(name, 0) / 20)
        k = min(len(out), int(TAIL * SR))
        out[-k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2
        mix[lo:lo + n, 0] += out * math.cos(np.pi / 4)
        mix[lo:lo + n, 1] += out * math.sin(np.pi / 4)
        count += 1
    return mix, count


def music(cut, segs, total):
    dur = total / FPS
    n = int(dur * SR)
    m = np.zeros((n, 2), dtype=np.float32)
    table = json.load(open(os.path.join(ROOT, 'src/data/sounds.json')))['music']
    for i, s in enumerate(segs):
        start = s['first'] + s['from'] * s['period']
        last = i == len(segs) - 1
        seg_dur = (dur - s['at']) if last else s['beats'] * s['period']
        x = decode(rel(s['file']), start, seg_dur + 0.6)
        name = os.path.splitext(os.path.basename(s['file']))[0]
        g = table.get(name, {}).get('gain', 0.5) * MUSIC_BUS * 10 ** (s.get('gain', 0) / 20)
        a = int(s['at'] * SR)
        k = min(len(x), n - a)
        if not last:
            k = min(k, int(seg_dur * SR) + int(0.012 * SR))
        x = x[:k] * g
        f = int(0.012 * SR)
        x[:f] *= np.linspace(0, 1, f)[:, None]
        if not last:
            x[-f:] *= np.linspace(1, 0, f)[:, None]
        m[a:a + k] += x
    end = cut.get('music_end')
    if end:
        a = int(end['at'] * SR)
        b = min(n, a + int(end['fade'] * SR))
        m[a:b] *= (np.cos(np.linspace(0, np.pi / 2, b - a)) ** 2)[:, None]
        m[b:] = 0
    for d in cut.get('music_duck', []):
        a, b = int(d['from'] * SR), int(d['to'] * SR)
        g = 10 ** (d['db'] / 20)
        r = int(d.get('ramp', 0.05) * SR)
        env = np.ones(n, dtype=np.float32)
        env[a:b] = g
        env[max(0, a - r):a] = np.linspace(1, g, a - max(0, a - r))
        env[b:min(n, b + r)] = np.linspace(g, 1, min(n, b + r) - b)
        m *= env[:, None]
    return m


def loudness(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True)
    lufs = peak = None
    for line in r.stderr.splitlines()[::-1]:
        s = line.strip()
        if s.startswith('I:') and lufs is None:
            lufs = float(s.split()[1])
        if s.startswith('Peak:') and peak is None:
            peak = float(s.split()[1])
    return lufs, peak


def write_wav(path, x):
    pcm = np.clip(x, -1, 1).astype('<f4').tobytes()
    ff('-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', path, inp=pcm)


def limit(x, ceiling_db=-2.0, look=0.004, release=0.06):
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    from scipy.signal import resample_poly
    ceil = 10 ** (ceiling_db / 20)
    up = np.abs(resample_poly(x, 4, 1, axis=0)).max(axis=1)
    peak = up[: len(x) * 4].reshape(-1, 4).max(axis=1)
    peak = np.maximum(peak, np.abs(x).max(axis=1))
    g = np.minimum(1.0, ceil / np.maximum(peak, 1e-9))
    w = max(1, int(look * SR))
    r = max(w, int(release * SR))
    g = minimum_filter1d(g, size=2 * r + 1)
    g = uniform_filter1d(g, size=r)
    g = minimum_filter1d(g, size=2 * w + 1)
    g = uniform_filter1d(g, size=w)
    y = x * g[:, None].astype(np.float32)
    return np.clip(y, -ceil, ceil), float(1 - g.min())


def envelope(x, win):
    from scipy.ndimage import uniform_filter1d
    p = uniform_filter1d((x.astype(np.float64) ** 2).mean(axis=1), size=max(1, int(win * SR)))
    return np.sqrt(np.maximum(p, 1e-12))


def lid(mus, sfx, over, attack=0.004, release=0.18):
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    m = envelope(mus, 0.4)
    s = envelope(sfx, 0.03)
    ceil = m * 10 ** (over / 20)
    g = np.minimum(1.0, ceil / np.maximum(s, 1e-9))
    hold = max(1, int(release * SR))
    g = minimum_filter1d(g, size=2 * max(1, int(attack * SR)) + 1)
    g = minimum_filter1d(g, size=hold)
    g = uniform_filter1d(g, size=hold)
    return sfx * g[:, None].astype(np.float32), float(db(g.min()))


def frame_size(cut, cuts):
    from PIL import Image
    if cut.get('size'):
        return tuple(cut['size'])
    c = cuts[0]
    return Image.open(os.path.join(rel(cut['shots']), c['shot'], f"{c['first']:04d}.jpg")).size


def framing(cut, c, need=0.3):
    d = os.path.join(rel(cut['shots']), c['shot'])
    kp, mp = os.path.join(d, 'keep.json'), os.path.join(d, 'meta.json')
    if not (os.path.exists(kp) and os.path.exists(mp)):
        return None, {}
    keep = json.load(open(kp))
    meta = json.load(open(mp))
    page = meta['page']
    worst = {}
    for i in range(c['first'], c['first'] + c['n']):
        m = meta['meta'][i]
        win = m.get('win') or [0, 0, page['W'], page['H']]
        wx, wy, ww = win[0], win[1], win[2]
        wh = win[3] if len(win) > 3 else ww
        ppu = m['pose']['ppu']
        for b in keep[i]:
            past = max(0, -b['x0'], b['x1'] - page['W'], -b['y0'], b['y1'] - page['H']) / ppu
            x0, x1 = max(0, b['x0']), min(page['W'], b['x1'])
            y0, y1 = max(0, b['y0']), min(page['H'], b['y1'])
            room = min(x0 - wx, wx + ww - x1, y0 - wy, wy + wh - y1) / ppu
            if past > 0:
                room = min(room, -past)
            key = re.sub(r' @\d+$', '', b['label'])
            if key not in worst or room < worst[key][0]:
                worst[key] = (room, i, past)
    return meta, worst


def check(cut, cuts, out, step=0.5):
    from PIL import Image, ImageDraw
    fw, fh = frame_size(cut, cuts)
    W = 384
    H = round(W * fh / fw)
    total = cuts[-1]['start'] + cuts[-1]['n']
    picks = []
    for c in cuts:
        for i in (c['first'], c['first'] + c['n'] // 2, c['first'] + c['n'] - 1):
            picks.append((c, i))
    k = 0
    while k * step * FPS < total:
        f = round(k * step * FPS)
        for c in cuts:
            if c['start'] <= f < c['start'] + c['n']:
                picks.append((c, c['first'] + f - c['start']))
        k += 1
    seen = set()
    rows = []
    for c, i in sorted(picks, key=lambda p: p[0]['start'] + p[1] - p[0]['first']):
        if (c['shot'], i) in seen:
            continue
        seen.add((c['shot'], i))
        rows.append((c, i))
    cols = 5
    sheet = Image.new('RGB', (W * cols, H * ((len(rows) + cols - 1) // cols)), (20, 16, 30))
    d = ImageDraw.Draw(sheet)
    bad = 0
    for c in cuts:
        meta, worst = framing(cut, c)
        c['meta'] = meta
        lines = []
        for key, (room, i, past) in sorted(worst.items(), key=lambda kv: kv[1][0]):
            ok = room >= 0.3
            bad += not ok
            why = f' ({past:.2f} outside the game view)' if past > 0 else ''
            lines.append(f"     {'ok ' if ok else 'BAD'} {key:24s} least room {room:5.2f} at frame {i}{why}")
        print(f"  {c['shot']} frames {c['first']}..{c['first'] + c['n'] - 1}")
        print('\n'.join(lines) if lines else '     (no keep boxes)')
    keeps = {}
    for n, (c, i) in enumerate(rows):
        r, q = divmod(n, cols)
        p = os.path.join(rel(cut['shots']), c['shot'], f'{i:04d}.jpg')
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert('RGB')
        sx, sy = W / im.size[0], H / im.size[1]
        sheet.paste(im.resize((W, H), Image.LANCZOS), (q * W, r * H))
        meta = c.get('meta')
        if meta:
            if c['shot'] not in keeps:
                keeps[c['shot']] = json.load(open(os.path.join(rel(cut['shots']), c['shot'], 'keep.json')))
            m = meta['meta'][i]
            win = m.get('win') or [0, 0, meta['page']['W'], meta['page']['H']]
            z = im.size[1] / (win[3] if len(win) > 3 else win[2])
            for b in keeps[c['shot']][i]:
                box = [(b['x0'] - win[0]) * z * sx + q * W, (b['y0'] - win[1]) * z * sy + r * H, (b['x1'] - win[0]) * z * sx + q * W, (b['y1'] - win[1]) * z * sy + r * H]
                d.rectangle(box, outline=(80, 255, 120) if b['label'] == 'her' else (255, 200, 60) if b['label'] == 'boss' else (255, 90, 200), width=1)
        t = (c['start'] + i - c['first']) / FPS
        lab = f"{t:5.2f}s {c['shot']} #{i}"
        d.rectangle((q * W, r * H, q * W + 7 * len(lab) + 8, r * H + 15), fill=(0, 0, 0))
        d.text((q * W + 4, r * H + 2), lab, fill=(255, 230, 80))
    sheet.save(out, quality=88)
    print('sheet', out, f'({len(rows)} frames)')
    print('framing:', 'clean' if not bad else f'{bad} labels short of 0.3 units of room')


def main():
    cut_path, out = sys.argv[1], sys.argv[2]
    cut = json.load(open(rel(cut_path)))
    segs, _ = grid(cut)
    cuts, total = timeline(cut, segs)
    shots = cut['shots']
    for c in cuts:
        d = os.path.join(rel(shots), c['shot'])
        have = len([f for f in os.listdir(d) if f.endswith('.jpg')])
        if c['first'] + c['n'] > have:
            raise SystemExit(f"{c['shot']}: needs frames up to {c['first'] + c['n']}, has {have}")
        print(f"{c['shot']:16s} beat {c['beat']:5.1f}  {c['start'] / FPS:6.2f}s  {c['n'] / FPS:5.2f}s  frames {c['first']}..{c['first'] + c['n'] - 1}")
    print(f'total {total} frames, {total / FPS:.2f} s')
    if '--check' in sys.argv:
        check(cut, cuts, out, float(sys.argv[sys.argv.index('--step') + 1]) if '--step' in sys.argv else 0.5)
        return
    tmp = tempfile.mkdtemp(prefix='cut_', dir=os.path.dirname(os.path.abspath(out)))
    try:
        k = 0
        for c in cuts:
            for i in range(c['first'], c['first'] + c['n']):
                os.symlink(os.path.join(rel(shots), c['shot'], f'{i:04d}.jpg'), os.path.join(tmp, f'{k:05d}.jpg'))
                k += 1
        mus = music(cut, segs, total)
        n = len(mus)
        bank = Bank()
        rng = random.Random(11)
        sfx = np.zeros((n, 2), dtype=np.float32)
        opts = cut.get('sfx', {})
        level = opts.get('level', 0)
        for c in cuts:
            own, count = shot_sounds(bank, shots, c, total, opts, rng)
            own = own[:n]
            a, b = int(c['start'] / FPS * SR), int((c['start'] + c['n']) / FPS * SR)
            trim = level + c.get('sfx', 0)
            under = c.get('under', opts.get('under'))
            if under is not None and own[a:b].any():
                want = db(rms(mus[a:b])) + under
                trim += max(-opts.get('trim', 9), min(opts.get('trim', 9), want - db(rms(own[a:b]))))
            own *= 10 ** (trim / 20)
            c['trim'] = trim
            c['count'] = count
            sfx += own
        held = None
        if opts.get('lid') is not None:
            sfx, held = lid(mus, sfx, opts['lid'])
            print(f"sound lid {opts['lid']:+.1f} dB over the music: deepest hold-down {held:.1f} dB")
        for c in cuts:
            a, b = int(c['start'] / FPS * SR), int((c['start'] + c['n']) / FPS * SR)
            ms = db(rms(mus[a:b]))
            ss = db(rms(sfx[a:b])) if sfx[a:b].any() else -120
            loud = db(envelope(sfx[a:b], 0.4).max() / max(1e-9, envelope(mus[a:b], 0.4).max())) if sfx[a:b].any() else -120
            print(f"   {c['shot']:16s} music {ms:6.1f} dB  sounds {ss:6.1f} dB ({ss - ms:+5.1f} under)  loudest sound moment {loud:+5.1f} re music  trim {c['trim']:+5.1f}  ({c['count']} sounds)")
        raw = os.path.join(tmp, 'mix.wav')
        write_wav(raw, mus + sfx)
        lufs, peak = loudness(raw)
        print(f'mix before: {lufs} LUFS, peak {peak} dBFS')
        target = cut.get('lufs', -14.0)
        mixed = (mus + sfx) * (10 ** ((target - lufs) / 20))
        mixed, red = limit(mixed)
        probe = os.path.join(tmp, 'probe.wav')
        write_wav(probe, mixed)
        got, _ = loudness(probe)
        if got is not None and abs(target - got) > 0.2:
            mixed = (mus + sfx) * (10 ** ((target - lufs + target - got) / 20))
            mixed, red = limit(mixed)
        print(f'limiter: deepest gain reduction {db(1 - red):.1f} dB')
        k = int(0.004 * SR)
        mixed[:k] *= np.linspace(0, 1, k)[:, None]
        k = int(0.03 * SR)
        mixed[-k:] *= np.linspace(1, 0, k)[:, None]
        wav = os.path.join(tmp, 'final.wav')
        write_wav(wav, mixed)
        lufs, peak = loudness(wav)
        print(f'mix after: {lufs} LUFS, true peak {peak} dBFS')
        if '--wav' in sys.argv:
            shutil.copy(wav, os.path.splitext(out)[0] + '.wav')
        fw, fh = frame_size(cut, cuts)
        size_filter = f'scale={fw}:{fh}:flags=lanczos,' if cut.get('size') else ''
        ff('-framerate', str(FPS), '-i', os.path.join(tmp, '%05d.jpg'), '-i', wav,
           '-vf', size_filter + 'format=rgb24,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p',
           '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p', '-preset', 'slow', '-crf', '17',
           '-maxrate', '24M', '-bufsize', '48M', '-g', '60', '-bf', '2', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
           '-x264-params', 'colorprim=bt709:transfer=bt709:colormatrix=bt709',
           '-c:a', 'aac', '-b:a', '192k', '-ar', str(SR), '-movflags', '+faststart', '-shortest', rel(out) if not os.path.isabs(out) else out)
        print('wrote', out, f'{os.path.getsize(rel(out)) / 1e6:.1f} MB')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
