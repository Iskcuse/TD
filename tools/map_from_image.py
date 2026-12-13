## Карта из готовой картинки (art_source/beginning_ref.png):
## 1) снимаем пиксель-арт в родную сетку (шаг 4 px), увеличиваем ×2 и обрезаем до 640×360;
## 2) находим дорогу по цвету песка, проводим среднюю линию — путь зомби;
## 3) строим сетку «нельзя строить» (клетка 4 px): всё, что не трава, плюс кроны деревьев.
## Запуск: python tools/map_from_image.py
import os, sys, json, math
import numpy as np
from PIL import Image
from scipy import ndimage
from skimage.morphology import skeletonize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'art_source', 'beginning_ref.png')
OUT_PNG = os.path.join(ROOT, 'assets', 'maps', 'beginning.png')
OUT_JSON = os.path.join(ROOT, 'assets', 'maps', 'beginning.json')
W, H = 640, 360
STEP = 4          # размер «пикселя» в исходной картинке
CELL = 4          # клетка сетки постройки
NO_BUILD = [(210, 314, 220, 46)]  # под панелью башен
BASE_X = 600      # где дорога заканчивается и стоит Башня
TREES = [  # деревья
    (46, 12, 18), (8, 8, 10), (103, 2, 10), (425, 12, 18), (577, 10, 16), (610, 12, 18), (632, 22, 12),
    (10, 128, 18), (632, 150, 14), (30, 300, 22), (8, 290, 14), (45, 345, 18), (8, 345, 12),
    (263, 307, 22), (608, 320, 20), (632, 345, 14), (560, 352, 12),
    # кусты
    (22, 45, 10), (128, 45, 10), (385, 67, 10), (40, 137, 10), (135, 185, 10), (552, 142, 10),
    (625, 265, 10), (400, 352, 9)]


def to_native(a):
    h, w = a.shape[0] // STEP, a.shape[1] // STEP
    blk = a[:h * STEP, :w * STEP].reshape(h, STEP, w, STEP, 3)
    core = blk[:, 1:STEP - 1, :, 1:STEP - 1, :].transpose(0, 2, 1, 3, 4).reshape(h, w, -1, 3)
    return np.median(core, axis=2).astype(np.uint8)


def build():
    a = np.asarray(Image.open(SRC).convert('RGB'))
    nat = to_native(a)
    big = Image.fromarray(nat).resize((nat.shape[1] * 2, nat.shape[0] * 2), Image.NEAREST)
    ox, oy = (big.width - W) // 2, (big.height - H) // 2
    m = big.crop((ox, oy, ox + W, oy + H))  # для анализа — в мировых координатах 640×360
    # в игру идёт оригинал в полном разрешении (1280×720, та же обрезка), Sprite2D масштаб 0.5
    src = Image.open(SRC).convert('RGB')
    sx, sy = ox * STEP // 2, oy * STEP // 2
    src.crop((sx, sy, sx + W * 2, sy + H * 2)).save(OUT_PNG)

    rgb = np.asarray(m).astype(int)
    hsv = np.asarray(m.convert('HSV')).astype(float)
    h, s, v = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

    # ---------- дорога
    sand = (r > 170) & (g > 120) & (b < 140) & (r - b > 60) & (r > g)
    sand = ndimage.binary_closing(ndimage.binary_opening(sand, iterations=2), iterations=4)
    lab, n = ndimage.label(sand)
    sizes = ndimage.sum(sand, lab, range(1, n + 1))
    road = np.isin(lab, 1 + np.where(sizes > 3000)[0])
    # мостик рвёт дорогу на две части — сшиваем по ближайшим точкам
    lab2, n2 = ndimage.label(road)
    if n2 > 1:
        pts = [np.argwhere(lab2 == i) for i in range(1, n2 + 1)]
        A, B = pts[0], pts[1]
        sa = A[::7]; sb = B[::7]
        d = ((sa[:, None, :] - sb[None, :, :]) ** 2).sum(-1)
        i, j = np.unravel_index(np.argmin(d), d.shape)
        p, q = sa[i], sb[j]
        for t in np.linspace(0, 1, 60):
            y, x = (p + (q - p) * t).astype(int)
            road[max(0, y - 12):y + 13, max(0, x - 12):x + 13] = True
    dist = ndimage.distance_transform_edt(road)
    width = float(2 * np.median(dist[skeletonize(road)]))
    sk = skeletonize(road)
    # кратчайший путь по скелету от левого края до правого (обрезает «усы»)
    ys, xs = np.nonzero(sk)
    nodes = {(y, x) for y, x in zip(ys, xs)}
    start = min(nodes, key=lambda p: p[1])
    goal = max(nodes, key=lambda p: (p[1], -p[0]))
    from collections import deque
    prev = {start: None}; dq = deque([start])
    while dq:
        c = dq.popleft()
        if c == goal: break
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nb = (c[0] + dy, c[1] + dx)
                if nb in nodes and nb not in prev:
                    prev[nb] = c; dq.append(nb)
    chain = []; c = goal
    while c is not None:
        chain.append(c); c = prev[c]
    chain.reverse()
    pts = np.array([(x, y) for y, x in chain], float)
    # сглаживание скользящим средним и прореживание до ~6 px
    k = 9
    pad = np.vstack([np.repeat(pts[:1], k, 0), pts, np.repeat(pts[-1:], k, 0)])
    sm = np.array([pad[i:i + 2 * k + 1].mean(0) for i in range(len(pts))])
    path = [sm[0]]
    for p in sm[1:]:
        if np.hypot(*(p - path[-1])) >= 6: path.append(p)
    path = [list(map(float, p)) for p in path]
    # вход из-за левого края, конец — у Башни справа
    path.insert(0, [-24.0, path[0][1]])
    cut = next((i for i, p in enumerate(path) if p[0] >= BASE_X), len(path) - 1)
    path = path[:cut + 1]
    # Башня стоит в конце дороги, зомби заходят прямо в её дверь
    end = path[-1]
    base = [round(end[0] + 12), round(end[1] + 9)]
    path.append([float(base[0]), float(base[1] - 3)])
    path = [[round(x, 1), round(y, 1)] for x, y in path]

    # ---------- где нельзя строить
    grass = (h > 50) & (h < 120) & (s > 0.28) & (v > 0.3)
    obstacle = ~grass & ~sand
    # кроны: тёмный контур деревьев/кустов замыкается — заливаем внутренность
    dark = (v < 0.3) | (~grass & ~sand)
    canopy = ndimage.binary_fill_holes(ndimage.binary_closing(dark, iterations=2)) & ~dark
    obstacle |= canopy
    obstacle = ndimage.binary_opening(obstacle, iterations=1)  # мелкий мусор (цветы, травинки)
    # кроны деревьев и кусты по цвету от травы не отличить — отмечены вручную (x, y, радиус)
    yy, xx = np.mgrid[0:H, 0:W]
    for (cx, cy, rr) in TREES:
        obstacle |= (xx - cx) ** 2 + (yy - cy) ** 2 <= rr ** 2
    # проплешины земли — не препятствие (песчаный цвет вне дороги уже исключён через ~sand)
    gw, gh = W // CELL, H // CELL
    frac = obstacle[:gh * CELL, :gw * CELL].reshape(gh, CELL, gw, CELL).mean((1, 3))
    blocked = frac > 0.35
    bl_lab, bl_n = ndimage.label(blocked)
    bl_sizes = ndimage.sum(blocked, bl_lab, range(1, bl_n + 1))
    blocked &= np.isin(bl_lab, 1 + np.where(bl_sizes >= 4)[0])  # одиночные клетки — травинки
    blocked = ndimage.binary_dilation(blocked, iterations=1)  # башне нужен запас
    rows = [''.join('1' if c else '0' for c in row) for row in blocked]

    json.dump({'map_scale': 0.5, 'path': path, 'path_width': round(width, 1), 'blockers': [], 'tower': base,
               'no_build': [list(r) for r in NO_BUILD],
               'grid': {'cell': CELL, 'w': gw, 'h': gh, 'rows': rows}},
              open(OUT_JSON, 'w'))
    L = sum(math.dist(p, q) for p, q in zip(path, path[1:]))
    print('path pts', len(path), 'length', round(L), 'width', round(width, 1), 'base', base,
          'blocked %.0f%%' % (blocked.mean() * 100))
    return m, path, blocked, base


if __name__ == '__main__':
    m, path, blocked, base = build()
    # превью: путь красным, «нельзя строить» затемнено
    o = np.asarray(m.convert('RGBA')).copy()
    bl = np.repeat(np.repeat(blocked, CELL, 0), CELL, 1)
    sub = o[:bl.shape[0], :bl.shape[1]]
    sub[bl, :3] = (sub[bl, :3] * 0.4).astype(np.uint8)
    im = Image.fromarray(o)
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    d.line([tuple(p) for p in path], fill=(255, 40, 40, 255), width=1)
    d.ellipse([base[0] - 4, base[1] - 4, base[0] + 4, base[1] + 4], outline=(255, 255, 0, 255))
    im.resize((1280, 720), Image.NEAREST).save('/tmp/map_debug.png')
