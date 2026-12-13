## Снимает пиксель-арт, увеличенный ИИ-генератором, обратно в родную сетку (1 клетка = 1 пиксель).
import sys, numpy as np
from PIL import Image

def find_grid(a):
    g = np.abs(np.diff(a.astype(int), axis=1)).sum(2).sum(0)
    best = None
    for cells in range(24, 80):
        step = a.shape[1] / cells
        for off in np.linspace(0, step, 8, endpoint=False):
            idx = np.round(np.arange(1, cells) * step + off).astype(int) - 1
            idx = idx[(idx >= 0) & (idx < len(g))]
            sc = g[idx].mean() / (g.mean() + 1e-9)
            if best is None or sc > best[0]: best = (sc, cells, off)
    return best

def sample(path, cells=None, off=0.0, tol=14):
    a = np.asarray(Image.open(path).convert('RGB'))
    if cells is None:
        sc, cells, off = find_grid(a)
    step = a.shape[1] / cells
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    bg = np.median(border, axis=0)
    n = int(round(a.shape[0] / step))
    out = np.zeros((n, cells, 4), np.uint8)
    for j in range(n):
        for i in range(cells):
            x0 = int(off + i * step + step * 0.3); x1 = int(off + (i + 1) * step - step * 0.3)
            y0 = int(off + j * step + step * 0.3); y1 = int(off + (j + 1) * step - step * 0.3)
            if x1 <= x0 or y1 <= y0 or y1 > a.shape[0] or x1 > a.shape[1]: continue
            c = np.median(a[y0:y1, x0:x1].reshape(-1, 3), axis=0)
            if np.abs(c - bg).max() <= tol: continue
            out[j, i, :3] = c; out[j, i, 3] = 255
    im = Image.fromarray(out)
    return im.crop(im.getbbox()), cells, step

if __name__ == '__main__':
    for p in sys.argv[1:]:
        im, cells, step = sample(p)
        print(p, 'cells', cells, 'step %.2f' % step, 'sprite', im.size)
        im.save(p.replace('.png', '_native.png'))
