import os
import sys

from PIL import Image, ImageDraw


def sheet(paths, out, cols=4, cell=360, labels=None):
    rows = (len(paths) + cols - 1) // cols
    first = next((p for p in paths if os.path.exists(p)), None)
    ch = cell
    if first:
        w, h = Image.open(first).size
        ch = round(cell * h / w)
    im = Image.new('RGB', (cols * cell, rows * ch), (20, 16, 30))
    d = ImageDraw.Draw(im)
    for k, p in enumerate(paths):
        r, c = divmod(k, cols)
        try:
            im.paste(Image.open(p).convert('RGB').resize((cell, ch), Image.LANCZOS), (c * cell, r * ch))
        except FileNotFoundError:
            continue
        lab = labels[k] if labels else os.path.basename(os.path.dirname(p)) + '/' + os.path.basename(p)
        d.rectangle((c * cell, r * ch, c * cell + 8 + 7 * len(lab), r * ch + 16), fill=(0, 0, 0))
        d.text((c * cell + 4, r * ch + 3), lab, fill=(255, 230, 80))
    im.save(out, quality=88)
    return out


def boxed(shot, out, cols=4, cell=480, frames=None):
    import json
    meta = json.load(open(os.path.join(shot, 'meta.json')))
    keep = json.load(open(os.path.join(shot, 'keep.json')))
    have = sorted(int(f[:4]) for f in os.listdir(shot) if f.endswith('.jpg'))
    if frames:
        have = [i for i in have if i in frames]
    fw, fh = meta.get('frame', [1080, 1080])
    ch = round(cell * fh / fw)
    rows = (len(have) + cols - 1) // cols
    im = Image.new('RGB', (cols * cell, rows * ch), (20, 16, 30))
    d = ImageDraw.Draw(im)
    for k, i in enumerate(have):
        r, c = divmod(k, cols)
        x0, y0 = c * cell, r * ch
        im.paste(Image.open(os.path.join(shot, f'{i:04d}.jpg')).convert('RGB').resize((cell, ch), Image.LANCZOS), (x0, y0))
        m = meta['meta'][i]
        win = m.get('win') or [0, 0, meta['page']['W'], meta['page']['H']]
        ww = win[2]
        wh = win[3] if len(win) > 3 else ww
        for b in keep[i]:
            col = (80, 255, 120) if b['label'] == 'her' else (255, 200, 60) if b['label'] == 'boss' else (255, 90, 200)
            d.rectangle((x0 + (b['x0'] - win[0]) / ww * cell, y0 + (b['y0'] - win[1]) / wh * ch, x0 + (b['x1'] - win[0]) / ww * cell, y0 + (b['y1'] - win[1]) / wh * ch), outline=col, width=2)
        lab = f"#{i} t{m['tick']}"
        d.rectangle((x0, y0, x0 + 8 + 7 * len(lab), y0 + 16), fill=(0, 0, 0))
        d.text((x0 + 4, y0 + 3), lab, fill=(255, 230, 80))
    im.save(out, quality=88)
    return out


def main():
    if sys.argv[1] == '--shot':
        pick = {int(v) for v in sys.argv[4].split(',')} if len(sys.argv) > 4 else None
        print(boxed(sys.argv[2], sys.argv[3], frames=pick))
        return
    src, out = sys.argv[1], sys.argv[2]
    cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    cell = int(sys.argv[4]) if len(sys.argv) > 4 else 360
    if os.path.isdir(src):
        paths = sorted(os.path.join(src, f) for f in os.listdir(src) if f.endswith('.jpg'))
    else:
        paths = src.split(',')
    print(sheet(paths, out, cols, cell))


if __name__ == '__main__':
    main()
