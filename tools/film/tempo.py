import subprocess
import sys

import numpy as np

SR = 22050
HOP = 256


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def onset_env(x):
    win = 1024
    frames = 1 + (len(x) - win) // HOP
    idx = np.arange(win)[None, :] + HOP * np.arange(frames)[:, None]
    spec = np.abs(np.fft.rfft(x[idx] * np.hanning(win), axis=1))
    flux = np.maximum(0, np.diff(np.log1p(spec * 10), axis=0)).sum(axis=1)
    flux = np.concatenate([[0], flux])
    flux -= np.convolve(flux, np.ones(16) / 16, mode='same')
    return np.maximum(flux, 0), spec


def tempo(env):
    fps = SR / HOP
    ac = np.correlate(env, env, mode='full')[len(env) - 1:]
    best, bpm = -1, 0
    for b in np.arange(70, 190, 0.05):
        lag = 60 * fps / b
        v = 0
        for m, wgt in ((1, 1.0), (2, 0.5), (4, 0.25)):
            L = lag * m
            i = int(L)
            if i + 1 >= len(ac):
                continue
            v += wgt * (ac[i] * (1 - (L - i)) + ac[i + 1] * (L - i))
        if v > best:
            best, bpm = v, b
    return bpm


def phase(env, bpm):
    fps = SR / HOP
    period = 60 * fps / bpm
    best, ph = -1, 0
    for p in np.arange(0, period, 0.25):
        pos = np.arange(p, len(env) - 1, period).astype(int)
        v = env[pos].sum()
        if v > best:
            best, ph = v, p
    return ph / fps


def main():
    path = sys.argv[1]
    lo = float(sys.argv[2]) if len(sys.argv) > 2 else 0
    hi = float(sys.argv[3]) if len(sys.argv) > 3 else 999
    x = load(path)
    env, spec = onset_env(x)
    bpm = tempo(env)
    first = phase(env, bpm)
    period = 60 / bpm
    print(f'{path}: {len(x) / SR:.2f}s  bpm {bpm:.2f}  first beat {first:.3f}s  period {period:.5f}s')
    fps = SR / HOP
    t = np.arange(len(env)) / fps
    freqs = np.fft.rfftfreq(1024, 1 / SR)
    low = (freqs < 180)
    n = int((len(x) / SR - first) / period)
    print(' beat    time    rms   lowdB  onset')
    for b in range(n):
        t0 = first + b * period
        if t0 < lo or t0 > hi:
            continue
        a, z = int(t0 * SR), int((t0 + period) * SR)
        seg = x[a:z]
        rms = 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)
        m = (t >= t0 - 0.03) & (t < t0 + 0.07)
        on = env[m].max() if m.any() else 0
        mm = (t >= t0) & (t < t0 + period)
        lowdb = 20 * np.log10(spec[:len(t)][mm][:, low].mean() + 1e-9) if mm.any() else 0
        bar = '#' * int(min(60, on / 3))
        print(f'{b:5d} {t0:7.3f} {rms:6.1f} {lowdb:6.1f} {on:6.1f} {bar}')


if __name__ == '__main__':
    main()
