## Карта Beginning (640×360) по образцу: извилистая дорога, плато с обрывами, ручей с мостиком.
## Дорога — сглаженный сплайн; в JSON пишется густая ломаная, по ней ходят зомби.
import os, sys, json, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from px import Canvas, hexc
from style import *
from art2_world import TREE, TREE_PAL, BUSH, ROCK, stamp
from PIL import Image, ImageDraw
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'assets')
W, H = 640, 360
PW = 32

CTRL = [(-30, 198), (20, 198), (70, 199), (130, 208), (178, 236), (204, 274), (232, 286), (254, 268), (254, 236),
        (238, 200), (212, 160), (198, 118), (210, 82), (240, 66), (274, 78), (298, 112), (326, 170), (356, 238),
        (388, 282), (432, 296), (478, 282), (508, 240), (510, 186), (490, 132), (492, 92), (520, 70), (560, 64), (590, 68)]
BASE = (610, 84)
BRIDGE_T = 0.0  # заполняется: индекс точки ручья/моста
NO_BUILD = [(210, 316, 220, 44)]  # x, y, w, h — под панель башен

# палитра образца: светлая трава, песок, бурый камень обрывов
G = [hexc('2f5e22'), hexc('3f7a2a'), hexc('4f9232'), hexc('62a83c'), hexc('7cc04a'), hexc('a0d860')]
S = [hexc('6a4a2c'), hexc('9a6e42'), hexc('c09058'), hexc('d4a86c'), hexc('e2bc80')]
RK = [hexc('3a2e24'), hexc('54442f'), hexc('6e5a3e'), hexc('88744e'), hexc('a08c62')]
WT = [hexc('245478'), hexc('3a7aa8'), hexc('6ab4dc'), hexc('b8e8f8')]
WOOD = [hexc('3e2614'), hexc('5c3a1e'), hexc('7e522a'), hexc('a06c38')]


def catmull(pts, step=3.0):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = [np.array(p, float) for p in P[i - 1:i + 3]]
        L = np.linalg.norm(p2 - p1)
        n = max(2, int(L / step))
        for k in range(n):
            t = k / n
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            out.append((float(q[0]), float(q[1])))
    out.append(tuple(map(float, pts[-1])))
    return out


def dist_field(poly, w=W, h=H):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    best = np.full((h, w), 1e9, np.float32)
    seg = np.zeros((h, w), np.int32)
    for i, (a, b) in enumerate(zip(poly, poly[1:])):
        ax, ay = a; bx, by = b
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy or 1e-6
        t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / L, 0, 1)
        d = np.hypot(xx - (ax + t * dx), yy - (ay + t * dy))
        m = d < best
        best[m] = d[m]; seg[m] = i
    return best, seg


def noise(seed, scale):
    rng = np.random.default_rng(seed)
    small = rng.random((H // scale + 3, W // scale + 3))
    im = Image.fromarray((small * 255).astype(np.uint8)).resize(((W // scale + 3) * scale, (H // scale + 3) * scale), Image.BICUBIC)
    return np.asarray(im)[:H, :W] / 255.0


def build():
    rnd = random.Random(21)
    poly = catmull(CTRL)
    dist, seg = dist_field(poly)
    yy, xx = np.mgrid[0:H, 0:W]
    arr = np.zeros((H, W, 4), np.uint8)

    # ---------- трава: пятна тонов + «зерно»
    n1 = noise(3, 40); n2 = noise(4, 10); grain = np.random.default_rng(5).random((H, W))
    v = n1 * 0.7 + n2 * 0.3
    tone = np.digitize(v, [0.35, 0.62])  # 0..2
    base_cols = [hexc('56983a'), hexc('5fa43e'), hexc('69ae44')]
    for i, c in enumerate(base_cols):
        arr[tone == i] = c
    arr[(grain < 0.05)] = G[2]
    arr[(grain > 0.965)] = G[4]

    # ---------- плато (приподнятые участки) — по шуму в выбранных зонах, подальше от дороги
    zones = np.zeros((H, W))
    for (cx, cy, rx, ry) in ((30, 40, 170, 120), (400, 10, 120, 70), (660, 220, 140, 150), (10, 360, 150, 90), (600, 0, 60, 40)):
        zones = np.maximum(zones, 1 - np.clip(np.hypot((xx - cx) / rx, (yy - cy) / ry), 0, 1))
    pn = noise(9, 26)
    plateau = (zones * 0.85 + pn * 0.35 > 0.62) & (dist > PW / 2 + 18)
    plateau &= ~((np.hypot(xx - BASE[0], (yy - BASE[1]) * 1.4) < 46))
    for (x, y, w, h) in NO_BUILD:
        plateau[y - 14:y + h, x:x + w] = False
    # убрать крошки
    from scipy import ndimage
    plateau = ndimage.binary_opening(plateau, iterations=3)
    plateau = ndimage.binary_closing(plateau, iterations=2)
    plateau = ndimage.binary_fill_holes(plateau)
    lab, n = ndimage.label(plateau)
    for i in range(1, n + 1):
        part = lab == i
        if part.sum() < 900 or (part.any(axis=0).sum() < 30):
            plateau[part] = False
    FACE = 12
    face = np.zeros_like(plateau)
    for k in range(1, FACE + 1):
        face |= np.roll(plateau, k, axis=0)
    face &= ~plateau
    face[:FACE] &= False
    # верх плато чуть светлее
    top = plateau.copy()
    arr[top] = hexc('7abf4c')
    arr[top & (grain < 0.06)] = G[3]
    arr[top & (grain > 0.96)] = G[5]
    # обрыв: каменные блоки
    depth = np.zeros((H, W), np.int32)  # сколько пикселей от верхней кромки обрыва
    for k in range(1, FACE + 1):
        m = np.roll(plateau, k, axis=0) & face & (depth == 0)
        depth[m] = k
    rowband = depth // 3
    brick = ((xx + rowband * 4 + (np.random.default_rng(7).integers(0, 3, (H, W)) * 0)) // 6) % 2
    fc = np.where(depth <= 3, 3, np.where(depth <= 7, 2, 1)) - brick * 0
    for i in range(1, 4):
        arr[face & (fc == i)] = RK[i]
    arr[face & (depth % 3 == 0) & (depth > 0)] = RK[1]
    vert = ((xx * 7 + rowband * 13) % 11 == 0)
    arr[face & vert & (depth > 1)] = RK[0]
    arr[face & (depth == FACE)] = RK[0]
    # тень под обрывом
    shadow = np.roll(face, 2, axis=0) & ~face & ~plateau
    arr[shadow] = G[1]
    # светлая кромка плато и нависающая трава
    rim = plateau & ~np.roll(plateau, -1, axis=0)
    arr[rim] = G[5]
    hang = np.roll(rim, 1, axis=0) & face & (grain < 0.55)
    arr[hang] = G[3]
    edge_any = plateau & (~np.roll(plateau, 1, axis=1) | ~np.roll(plateau, -1, axis=1) | ~np.roll(plateau, 1, axis=0))
    arr[edge_any & ~rim] = G[2]

    # ---------- дорога: песок, тёмная бровка, яркая кайма травы с «бахромой»
    jit = (noise(11, 3) - 0.5) * 3.0
    r = PW / 2 + jit
    halo = (dist >= r) & (dist < r + 3) & ~face & ~plateau
    arr[halo] = G[4]
    arr[(dist >= r) & (dist < r + 1.2) & ~face] = G[5]
    sand = dist < r
    arr[sand] = S[3]
    arr[sand & (dist > r - 3)] = S[2]
    arr[sand & (dist > r - 1.3)] = S[1]
    arr[sand & (dist < r * 0.45) & (noise(12, 12) > 0.5)] = S[4]
    # бахрома: травинки, заходящие на песок
    blade = sand & (dist > r - 3) & (grain < 0.18)
    arr[blade] = G[3]
    # тёмные песчинки и мелкие камешки
    spk = sand & (grain > 0.985)
    arr[spk] = S[1]
    # ---------- ручей с мостом: от родника у плато до лужицы внутри петли
    im = Image.fromarray(arr, 'RGBA'); dr = ImageDraw.Draw(im)
    PX, PY = 268, 138  # пруд внутри петли
    stream = []
    pts = [(PX + 2, PY + 6), (262, 170), (252, 200), (246, 221), (236, 238), (228, 250)]
    for (a, b) in zip(pts, pts[1:]):
        for k in range(8):
            t = k / 8
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
            stream.append((int(x + math.sin(y * 0.35) * 2.0), int(y)))
    stream.append(pts[-1])
    for wdt, col in ((8, RK[1]), (6, WT[0]), (4, WT[1])):
        dr.line(stream, fill=col, width=wdt, joint='curve')
    for (cx, cy, rx, ry) in ((PX, PY, 13, 8), (229, 252, 9, 5)):
        dr.ellipse([cx - rx - 2, cy - ry - 1, cx + rx + 2, cy + ry + 3], fill=G[1])
        dr.ellipse([cx - rx - 1, cy - ry - 1, cx + rx + 1, cy + ry + 1], fill=RK[1])
        dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=WT[0])
        dr.ellipse([cx - rx + 2, cy - ry + 2, cx + rx - 1, cy + ry], fill=WT[1])
    arr = np.array(im)
    for (x, y) in stream[::3]:
        arr[y, x] = WT[2]
    for (x, y) in ((PX - 5, PY - 3), (PX + 3, PY + 1), (PX - 1, PY + 3)):
        arr[y, x] = WT[3]; arr[y, x + 1] = WT[2]
    # камыш у пруда
    for k in range(9):
        a = math.pi * (0.95 + k * 0.13)
        x = int(PX + math.cos(a) * 14); y = int(PY + math.sin(a) * 9)
        for h in range(3 + k % 3):
            arr[y - h, x] = G[4] if h < 2 else G[3]
        arr[y - 4 - k % 3, x] = WOOD[2]
    stream += [(PX + dx, PY) for dx in (-10, 0, 10)]

    im = Image.fromarray(arr, 'RGBA'); c = Canvas(W, H); c.im = im; c.d = ImageDraw.Draw(im); dr = c.d
    # булыжники в несколько мест на дороге (как в образце)
    for frac in (0.08, 0.27, 0.46, 0.63, 0.81, 0.93):
        i = int(frac * (len(poly) - 1)); px_, py_ = poly[i]
        for k in range(rnd.randrange(4, 8)):
            x = int(px_ + rnd.uniform(-9, 9)); y = int(py_ + rnd.uniform(-7, 7))
            if dist[min(H - 1, max(0, y)), min(W - 1, max(0, x))] < PW / 2 - 4:
                dr.ellipse([x - 2, y - 1, x + 2, y + 1], fill=hexc('b4a088')); c.px(x - 1, y - 1, hexc('d8c8b0')); c.px(x + 1, y + 1, S[1])

    # ---------- мостик через ручей (там, где ручей пересекает дорогу)
    bx, by = 246, 221
    # направление дороги в этой точке
    j = int(np.argmin([math.hypot(p[0] - bx, p[1] - by) for p in poly]))
    tx, ty = poly[min(j + 2, len(poly) - 1)][0] - poly[max(j - 2, 0)][0], poly[min(j + 2, len(poly) - 1)][1] - poly[max(j - 2, 0)][1]
    ang = math.atan2(ty, tx)
    plank = Image.new('RGBA', (26, 40), (0, 0, 0, 0)); pd = ImageDraw.Draw(plank)
    pd.rectangle([2, 0, 23, 39], fill=WOOD[0])
    for k in range(0, 38, 5):
        pd.rectangle([3, k + 1, 22, k + 4], fill=WOOD[2 + (k // 5) % 2]); pd.line([(3, k + 1), (22, k + 1)], fill=WOOD[3])
    pd.rectangle([0, 0, 2, 39], fill=WOOD[1]); pd.rectangle([23, 0, 25, 39], fill=WOOD[1])
    rot = plank.rotate(-math.degrees(ang) + 90, resample=Image.NEAREST, expand=True)
    sh = Image.new('RGBA', rot.size, (0, 0, 0, 0)); sh.paste((20, 30, 20, 110), mask=rot.split()[3])
    im.alpha_composite(sh, (bx - rot.width // 2 + 1, by - rot.height // 2 + 3))
    im.alpha_composite(rot, (bx - rot.width // 2, by - rot.height // 2))

    # ---------- проплешины земли на траве
    for _ in range(14):
        x, y = rnd.randrange(10, W - 10), rnd.randrange(30, H - 10)
        if dist[y, x] > PW / 2 + 8 and not face[y, x]:
            for k in range(rnd.randrange(3, 6)):
                ox, oy = x + rnd.randrange(-6, 7), y + rnd.randrange(-3, 4)
                dr.ellipse([ox - 3, oy - 1, ox + 3, oy + 2], fill=S[1])
                dr.ellipse([ox - 2, oy - 1, ox + 2, oy + 1], fill=S[2])
    # пучки травы и цветы
    for _ in range(380):
        x, y = rnd.randrange(3, W - 3), rnd.randrange(3, H - 3)
        if dist[y, x] > PW / 2 + 4 and not face[y, x] and not face[min(H - 1, y + 2), x]:
            col = G[1] if rnd.random() < 0.6 else G[5]
            c.px(x, y, col); c.px(x - 1, y - 1, col); c.px(x + 1, y - 1, col); c.px(x, y - 2, col)
    for _ in range(70):
        x, y = rnd.randrange(3, W - 3), rnd.randrange(3, H - 3)
        if dist[y, x] > PW / 2 + 5 and not face[y, x]:
            col = rnd.choice([WHITE, GO[4], hexc('c8a0f0'), hexc('f4b0d0')])
            c.px(x, y, col); c.px(x + 1, y, col); c.px(x, y + 1, GO[2])

    # ---------- крупные объекты
    blockers = []
    placed = []
    def ok(x, y, rad):
        if not (0 <= x < W and 0 <= y < H): return False
        if dist[y, x] < PW / 2 + rad + 4: return False
        y0, y1 = max(0, y - rad), min(H, y + 4)
        if face[y0:y1, max(0, x - rad):x + rad].any(): return False
        if math.hypot(x - BASE[0], (y - BASE[1]) * 1.4) < 42: return False
        for (nx, ny, nw, nh) in NO_BUILD:
            if nx - rad < x < nx + nw + rad and ny - rad < y < ny + nh + rad: return False
        if y < 30 and x < 220: return False  # под верхней панелью
        return all(math.hypot(x - a, y - b) > rad + pr for a, b, pr in placed)
    things = []
    for _ in range(6000):
        if len(things) >= 26: break
        edge_bias = rnd.random() < 0.92
        if edge_bias:
            if rnd.random() < 0.5:
                x, y = rnd.choice([rnd.randrange(4, 50), rnd.randrange(590, 636)]), rnd.randrange(8, 358)
            else:
                x, y = rnd.randrange(4, 636), rnd.choice([rnd.randrange(8, 40), rnd.randrange(320, 358)])
        else:
            x, y = rnd.randrange(4, 636), rnd.randrange(8, 358)
        if ok(x, y, 11):
            placed.append((x, y, 11)); things.append((x, y, 'tree'))
    for _ in range(3000):
        if len(things) >= 50: break
        x, y = rnd.randrange(6, 634), rnd.randrange(10, 356)
        if ok(x, y, 6):
            placed.append((x, y, 6)); things.append((x, y, rnd.choice(['bush', 'bush', 'rock', 'rock', 'stones'])))
    # большой валун, забор, табличка, бочки — как в образце
    extras = [(60, 150, 'boulder'), (20, 176, 'fence'), (58, 182, 'sign'), (560, 290, 'barrel2'), (560, 40, 'fence')]
    for x, y, kind in extras:
        if ok(x, y, 6):
            placed.append((x, y, 10)); things.append((x, y, kind))
    things.sort(key=lambda t: t[1])
    for x, y, kind in things:
        if kind == 'tree':
            dr.ellipse([x - 11, y - 3, x + 11, y + 3], fill=G[1])
            stamp(c, TREE, {'L': G[5], 'l': G[4], 'g': G[3], 'G': G[1], 't': WOOD[1], 'T': WOOD[2]}, x, y + 1)
            blockers.append([x, y - 4, 11])
        elif kind == 'bush':
            dr.ellipse([x - 8, y - 2, x + 8, y + 2], fill=G[1])
            stamp(c, BUSH, {'L': G[5], 'l': G[4], 'g': G[3], 'G': G[1], 'f': G[4]}, x, y + 1); blockers.append([x, y - 2, 7])
        elif kind == 'rock':
            dr.ellipse([x - 7, y - 2, x + 7, y + 2], fill=G[1])
            stamp(c, ROCK, {'W': hexc('c8c4bc'), 'w': hexc('9e9a94'), 'q': hexc('6a6862')}, x, y + 1); blockers.append([x, y - 2, 6])
        elif kind == 'stones':
            for k in range(3):
                ox, oy = x + rnd.randrange(-5, 6), y + rnd.randrange(-3, 3)
                dr.ellipse([ox - 2, oy - 1, ox + 2, oy + 1], fill=hexc('9e9a94')); c.px(ox - 1, oy - 1, hexc('c8c4bc'))
        elif kind == 'boulder':
            dr.ellipse([x - 15, y - 3, x + 15, y + 4], fill=G[1])
            dr.ellipse([x - 13, y - 17, x + 11, y + 1], fill=hexc('24242e'))
            dr.ellipse([x - 12, y - 16, x + 10, y], fill=hexc('8a8680'))
            dr.ellipse([x - 10, y - 15, x + 4, y - 6], fill=hexc('b0aca4')); dr.ellipse([x - 8, y - 14, x - 2, y - 10], fill=hexc('d0ccc4'))
            dr.ellipse([x + 6, y - 6, x + 16, y + 2], fill=hexc('24242e')); dr.ellipse([x + 7, y - 5, x + 15, y + 1], fill=hexc('9e9a94'))
            blockers.append([x, y - 6, 13])
        elif kind == 'fence':
            for k in range(4):
                fx = x - 18 + k * 12
                dr.rectangle([fx - 1, y - 11, fx + 1, y], fill=WOOD[0]); dr.rectangle([fx, y - 10, fx, y - 1], fill=WOOD[3])
            dr.rectangle([x - 19, y - 9, x + 19, y - 8], fill=WOOD[2]); dr.rectangle([x - 19, y - 5, x + 19, y - 4], fill=WOOD[2])
            dr.line([(x - 19, y - 9), (x + 19, y - 9)], fill=WOOD[3])
            blockers.append([x, y - 4, 8]); blockers.append([x - 14, y - 4, 6]); blockers.append([x + 14, y - 4, 6])
        elif kind == 'sign':
            dr.rectangle([x - 1, y - 12, x + 1, y], fill=WOOD[0])
            dr.rectangle([x - 7, y - 15, x + 7, y - 9], fill=WOOD[0]); dr.rectangle([x - 6, y - 14, x + 6, y - 10], fill=WOOD[2])
            dr.line([(x - 4, y - 12), (x + 3, y - 12)], fill=WOOD[0])
            blockers.append([x, y - 6, 6])
        elif kind == 'barrel2':
            for ox in (-6, 6):
                bx2 = x + ox
                dr.ellipse([bx2 - 6, y - 2, bx2 + 6, y + 2], fill=G[1])
                dr.rectangle([bx2 - 5, y - 12, bx2 + 5, y], fill=WOOD[0])
                dr.rectangle([bx2 - 4, y - 11, bx2 + 4, y - 1], fill=WOOD[2]); dr.rectangle([bx2 - 4, y - 11, bx2 - 3, y - 1], fill=WOOD[3])
                dr.line([(bx2 - 4, y - 9), (bx2 + 4, y - 9)], fill=hexc('5a5a64')); dr.line([(bx2 - 4, y - 3), (bx2 + 4, y - 3)], fill=hexc('5a5a64'))
                dr.ellipse([bx2 - 4, y - 13, bx2 + 4, y - 10], fill=WOOD[1])
            blockers.append([x, y - 5, 11])

    # ---------- площадка под Башней
    bx, by = BASE
    plaza = Image.new('RGBA', (W, H), (0, 0, 0, 0)); pdr = ImageDraw.Draw(plaza)
    pdr.ellipse([bx - 28, by - 18, bx + 26, by + 10], fill=hexc('24242e'))
    pdr.ellipse([bx - 27, by - 17, bx + 25, by + 9], fill=hexc('8a8680'))
    for ring, n in ((0, 10), (1, 16), (2, 22)):
        for k in range(n):
            a = k / n * math.tau
            sx = int(bx - 1 + math.cos(a) * (6 + ring * 8)); sy = int(by - 4 + math.sin(a) * (4 + ring * 4.5))
            pdr.rectangle([sx - 2, sy - 1, sx + 2, sy + 1], fill=hexc('a8a49c') if (k + ring) % 2 else hexc('9a968e'))
            plaza.putpixel((sx - 2, sy - 1), hexc('c8c4bc'))
    im.alpha_composite(plaza)

    # ---------- блокеры обрывов (нельзя ставить на стену)
    fy, fx = np.nonzero(face)
    seen = set()
    for x, y in zip(fx, fy):
        key = (x // 7, y // 7)
        if key in seen: continue
        seen.add(key); blockers.append([int(x), int(y), 5])
    # блокер ручья
    for (x, y) in stream:
        if dist[y, x] > PW / 2:
            blockers.append([x, y, 5])

    im.save(os.path.join(A, 'maps', 'beginning.png'))
    dense = [[round(p[0], 1), round(p[1], 1)] for p in catmull(CTRL, 6.0)]
    length = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(dense, dense[1:]))
    json.dump({'path': dense, 'path_width': PW, 'blockers': blockers, 'tower': list(BASE),
               'no_build': [list(r) for r in NO_BUILD]},
              open(os.path.join(A, 'maps', 'beginning.json'), 'w'))
    print('path length', round(length), 'points', len(dense), 'blockers', len(blockers))


if __name__ == '__main__':
    build()
