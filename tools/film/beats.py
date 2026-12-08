import subprocess
import sys

import numpy as np

SR = 22050


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def main():
    path = sys.argv[1]
    bpm = float(sys.argv[2])
    first = float(sys.argv[3])
    lo = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
    hi = float(sys.argv[5]) if len(sys.argv) > 5 else 999.0
    x = load(path)
    dur = len(x) / SR
    period = 60.0 / bpm
    hop, win = 256, 1024
    frames = 1 + (len(x) - win) // hop
    idx = np.arange(win)[None, :] + hop * np.arange(frames)[:, None]
    spec = np.abs(np.fft.rfft(x[idx] * np.hanning(win), axis=1))
    logs = np.log1p(spec * 10)
    flux = np.maximum(0, np.diff(logs, axis=0)).sum(axis=1)
    flux = np.concatenate([[0], flux])
    ft = (np.arange(frames) * hop + win / 2) / SR
    bands = [(0, 200), (200, 2000), (2000, 11025)]
    freqs = np.fft.rfftfreq(win, 1 / SR)
    print(f'duration {dur:.3f}s  period {period:.5f}s')
    print(' beat   time   bar.b   rms(dB) low  mid  high  onset  novelty')
    n = int((dur - first) / period) + 1
    feats = []
    for b in range(n):
        t0 = first + b * period
        t1 = t0 + period
        a, z = int(t0 * SR), int(min(t1, dur) * SR)
        seg = x[a:z]
        if len(seg) < 10:
            break
        rms = 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)
        m = (ft >= t0) & (ft < t1)
        band = [20 * np.log10(np.mean(spec[m][:, (freqs >= lo_) & (freqs < hi_)]) + 1e-9) for lo_, hi_ in bands]
        m0 = (ft >= t0 - 0.03) & (ft < t0 + 0.06)
        on = float(flux[m0].max()) if m0.any() else 0
        feats.append((b, t0, rms, band, on))
    prof = np.array([[f[2], *f[3]] for f in feats])
    for i, (b, t0, rms, band, on) in enumerate(feats):
        if t0 < lo or t0 > hi:
            continue
        before = prof[max(0, i - 4):i].mean(axis=0) if i > 0 else prof[i]
        after = prof[i:i + 4].mean(axis=0)
        nov = float(np.abs(after - before).sum())
        bar, beat = divmod(b, 4)
        flag = ' <<' if nov > 6 else ''
        print(f'{b:5d} {t0:7.3f}  {bar:3d}.{beat + 1}  {rms:6.1f}  {band[0]:5.1f} {band[1]:5.1f} {band[2]:5.1f}  {on:6.1f}  {nov:5.1f}{flag}')


if __name__ == '__main__':
    main()
