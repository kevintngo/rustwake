import json
import math
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheet import sheet

SR = 48000


def run(*a):
    return subprocess.run(a, capture_output=True, check=True)


def main():
    mp4, out = sys.argv[1], sys.argv[2]
    step = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.startswith('t') and f.endswith('.jpg'):
            os.remove(os.path.join(out, f))
    info = subprocess.run(['ffmpeg', '-hide_banner', '-i', mp4], capture_output=True, text=True).stderr
    print('\n'.join(l.strip() for l in info.splitlines() if 'Stream' in l or 'Duration' in l))
    raw = run('ffmpeg', '-v', 'error', '-i', mp4, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-').stdout
    a = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
    dur = len(a) / SR
    times = [0.0] + [k * step for k in range(1, int(dur / step) + 1) if k * step < dur - 0.02]
    for t in times:
        run('ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', mp4, '-frames:v', '1', '-q:v', '3', os.path.join(out, f't{t:06.2f}.jpg'))
    paths = [os.path.join(out, f't{t:06.2f}.jpg') for t in times]
    print(sheet(paths, os.path.join(out, 'sheet.jpg'), 5, 300, [f'{t:.1f}s' for t in times]))
    from PIL import Image
    first = np.asarray(Image.open(paths[0]).convert('L'), dtype=np.float32)
    print(f'first frame: mean luma {first.mean():.1f}, darkest 5% {np.percentile(first, 5):.1f}')
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', mp4, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    keep = [l.strip() for l in r.splitlines()[-14:] if l.strip().startswith(('I:', 'LRA:', 'Peak:', 'Threshold'))]
    print('loudness:', ' | '.join(keep))
    peak = float(np.abs(a).max())
    clip = int((np.abs(a) >= 0.999).sum())
    print(f'sample peak {20 * math.log10(peak + 1e-9):.2f} dBFS, samples at full scale {clip}')
    secs = []
    for k in range(int(math.ceil(dur))):
        seg = a[k * SR:(k + 1) * SR]
        v = 20 * math.log10(float(np.sqrt((seg.astype(np.float64) ** 2).mean())) + 1e-9) if len(seg) else -120
        secs.append(v)
    print('rms per second (dB):', ' '.join(f'{v:.0f}' for v in secs))
    quiet = [k for k, v in enumerate(secs) if v < -40]
    print('quiet seconds (< -40 dB):', quiet or 'none')
    print(f'start: first 50 ms rms {20 * math.log10(float(np.sqrt((a[:SR // 20] ** 2).mean())) + 1e-9):.1f} dB')


if __name__ == '__main__':
    main()
