## Лобби, нарисованное с нуля пиксель-артом в родном разрешении мира 1012×569 (1 пиксель = 1 пиксель мира).
## Раскладка как у картинки-образца: двери, площадь с фонтаном, лотки, тренировочная площадка, лестницы;
## дорожки — по сетке «где можно ходить» из assets/maps/lobby.json (её делает lobby_from_image.py).
## Пишет: assets/maps/lobby_d.png (фон), lobby_d_clouds.png, lobby_d_front.png (стена/башни поверх облаков),
## lobby_d_flag_blue.png / lobby_d_flag_red.png (6 кадров) и переключает lobby.json на них.
## Запуск: python tools/lobby_draw.py
import os, sys, json, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from px import Canvas, hexc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, 'assets', 'maps')
W, H = 1012, 569
WALL_TOP, WALL_BOT = 128, 236

INK = hexc('1a1410')
SKY = [hexc(h) for h in ('4a94d6', '5aa2dc', '6cb0e2', '80bde8', '96caec', 'acd6f0', 'c0e2f4')]
MTN = [hexc('5e6f8c'), hexc('74859f'), hexc('8d9db4'), hexc('a9b7c9')]
SNOW = [hexc('d6e0ec'), hexc('eef3f8')]
HILL = [hexc('5f9a72'), hexc('73ad80')]
STN = [hexc('3e3a44'), hexc('55505c'), hexc('6c6774'), hexc('85808c'), hexc('a09ca6'), hexc('bcb8c0')]
WD = [hexc('3a2412'), hexc('56361c'), hexc('754a26'), hexc('946032'), hexc('b47c44')]
G = [hexc('274f1e'), hexc('366b27'), hexc('46852f'), hexc('569a37'), hexc('6cb042'), hexc('92cc5a')]
DI = [hexc('6e4a2a'), hexc('8c6136'), hexc('a87644'), hexc('c08c52'), hexc('d4a466')]
CB = [hexc('4c4a50'), hexc('66646a'), hexc('7e7c82'), hexc('96949a'), hexc('b0aeb2')]
WT = [hexc('1e4a70'), hexc('2e6a9a'), hexc('4c96c8'), hexc('86c8e8'), hexc('d0f0fa')]
ROOF = [hexc('2e2a30'), hexc('423c44'), hexc('58505a'), hexc('6e6670')]
GOLD = hexc('e8bc44')
WARM = hexc('ffd27a')
DOOR_COLORS = {'story': [hexc('2c6a2a'), hexc('3e8a36'), hexc('5aae4a')],
               'multiplayer': [hexc('22467e'), hexc('3062a8'), hexc('4c84cc')],
               'duels': [hexc('7a1e1e'), hexc('a42c2a'), hexc('c84a3e')],
               'event': [hexc('4e2474'), hexc('6c34a0'), hexc('9254c8')]}


def W2(x, y):
    """скриншот-образец → мир"""
    return (round(x * 0.5938 - 0.6), round(y * 0.5938 + 80.8))


class Pic:
    def __init__(s, w, h):
        s.im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        s.d = ImageDraw.Draw(s.im)
        s.w, s.h = w, h

    def rect(s, x0, y0, x1, y1, c):
        s.d.rectangle([x0, y0, x1, y1], fill=c)

    def px(s, x, y, c):
        if 0 <= x < s.w and 0 <= y < s.h:
            s.im.putpixel((int(x), int(y)), c)

    def ell(s, x0, y0, x1, y1, c):
        s.d.ellipse([x0, y0, x1, y1], fill=c)

    def poly(s, pts, c):
        s.d.polygon(pts, fill=c)

    def line(s, pts, c, w=1):
        s.d.line(pts, fill=c, width=w)


def outline(img, color=INK):
    a = np.asarray(img).copy()
    op = a[..., 3] > 0
    ring = ndimage.binary_dilation(op) & ~op
    a[ring] = color
    return Image.fromarray(a)


def sprite(w, h, fn, out=True):
    p = Pic(w, h)
    fn(p)
    return outline(p.im) if out else p.im


def paste(base, spr, x, y):
    """x, y — точка «ног» спрайта (низ по центру)."""
    base.alpha_composite(spr, (int(x - spr.width // 2), int(y - spr.height)))


def noise(seed, scale, w=W, h=H):
    rng = np.random.default_rng(seed)
    small = rng.random((h // scale + 3, w // scale + 3))
    im = Image.fromarray((small * 255).astype(np.uint8)).resize(((w // scale + 3) * scale, (h // scale + 3) * scale), Image.BICUBIC)
    return np.asarray(im)[:h, :w] / 255.0


# ------------------------------------------------------------ спрайты

def tree_round(r, seed):
    rnd = random.Random(seed)
    w, h = r * 2 + 6, r * 2 + 12

    def fn(p):
        cx, cy = w // 2, r + 2
        p.rect(cx - 2, cy + r - 6, cx + 2, h - 2, WD[2]); p.rect(cx - 2, cy + r - 6, cx - 1, h - 2, WD[3])
        p.rect(cx - 4, h - 3, cx + 4, h - 2, WD[1])
        blobs = [(0, 0, r)] + [(rnd.randint(-r // 2, r // 2), rnd.randint(-r // 2, r // 3), rnd.randint(r // 2, r * 3 // 4)) for _ in range(5)]
        for dx, dy, rr in blobs:
            p.ell(cx + dx - rr, cy + dy - rr, cx + dx + rr, cy + dy + rr, G[2])
        for dx, dy, rr in blobs:
            p.ell(cx + dx - rr + 1, cy + dy - rr + 1, cx + dx + rr - 3, cy + dy + rr - 4, G[3])
        for dx, dy, rr in blobs[:4]:
            p.ell(cx + dx - rr // 2 - 1, cy + dy - rr // 2 - 2, cx + dx + rr // 4, cy + dy - 1, G[4])
        # тень снизу кроны
        a = np.asarray(p.im)
        for y in range(cy + r // 3, cy + r + 1):
            for x in range(w):
                if a[y, x, 3] and tuple(a[y, x]) != tuple(WD[2]) and tuple(a[y, x]) != tuple(WD[3]) and rnd.random() < 0.55:
                    p.px(x, y, G[1])
        for _ in range(r):
            x, y = cx + rnd.randint(-r + 3, r // 2), cy + rnd.randint(-r + 2, 0)
            if a[y, x, 3]:
                p.px(x, y, G[5])
    return sprite(w, h, fn)


def tree_pine(h0, seed):
    w, h = h0 * 2 // 3 + 4, h0 + 6

    def fn(p):
        cx = w // 2
        p.rect(cx - 1, h - 8, cx + 1, h - 2, WD[2])
        tiers = 4
        for t in range(tiers):
            top = 2 + t * (h0 - 8) // tiers
            bot = top + (h0 - 8) // tiers + 6
            half = 4 + (t + 1) * (w // 2 - 4) // tiers
            p.poly([(cx, top), (cx + half, bot), (cx - half, bot)], G[1])
            p.poly([(cx, top + 1), (cx - 1, bot - 1), (cx - half + 2, bot - 1)], G[2])
            p.line([(cx, top + 2), (cx - half // 2, bot - 3)], G[3])
    return sprite(w, h, fn)


def bush(seed):
    return tree_round(6, seed).crop((0, 0, 18, 15)) if False else sprite(18, 12, lambda p: (
        p.ell(1, 2, 11, 11, G[2]), p.ell(6, 1, 16, 11, G[2]), p.ell(3, 3, 9, 7, G[4]), p.ell(8, 2, 13, 6, G[4]),
        p.rect(2, 9, 15, 10, G[1])))


def rock(seed, big=False):
    w, h = (16, 11) if big else (10, 7)
    return sprite(w, h, lambda p: (p.ell(0, 1, w - 1, h - 1, CB[1]), p.ell(1, 1, w - 4, h - 3, CB[3]),
                                   p.ell(2, 1, w // 2, h // 2, CB[4])))


def crate():
    def fn(p):
        p.rect(0, 0, 11, 9, WD[3]); p.rect(0, 0, 11, 0, WD[4]); p.rect(0, 9, 11, 9, WD[1])
        p.line([(1, 1), (10, 8)], WD[1]); p.line([(10, 1), (1, 8)], WD[1]); p.rect(0, 4, 11, 4, WD[2])
    return sprite(12, 10, fn)


def barrel():
    def fn(p):
        p.rect(1, 1, 8, 11, WD[2]); p.rect(1, 1, 2, 11, WD[3]); p.rect(7, 1, 8, 11, WD[1])
        p.rect(0, 3, 9, 3, STN[2]); p.rect(0, 8, 9, 8, STN[2]); p.ell(1, 0, 8, 2, WD[1])
    return sprite(10, 12, fn)


def stall(c1, c2):
    def fn(p):
        # прилавок
        p.rect(4, 22, 43, 33, WD[2]); p.rect(4, 22, 43, 23, WD[4]); p.rect(4, 32, 43, 33, WD[1])
        for x in range(8, 42, 6):
            p.line([(x, 24), (x, 31)], WD[1])
        # товары
        rnd = random.Random(int(c1[0]) + int(c2[1]))
        for x in range(7, 41, 5):
            col = rnd.choice([hexc('e05a4a'), hexc('f0c040'), hexc('6ac0e0'), hexc('9a6ad0'), hexc('8cc850')])
            p.ell(x, 18, x + 4, 22, col)
        # стойки и навес полосками
        p.rect(4, 8, 5, 33, WD[1]); p.rect(42, 8, 43, 33, WD[1])
        for i in range(8):
            col = c1 if i % 2 == 0 else c2
            p.poly([(i * 6, 0), (i * 6 + 6, 0), (i * 6 + 7, 10), (i * 6 + 1, 10)], col)
        p.rect(0, 10, 47, 11, c1)
        for i in range(0, 48, 6):
            p.poly([(i, 11), (i + 6, 11), (i + 3, 14)], c1 if (i // 6) % 2 == 0 else c2)
    return sprite(48, 34, fn)


def cart():
    def fn(p):
        p.rect(6, 6, 34, 15, WD[2]); p.rect(6, 6, 34, 7, WD[4]); p.rect(6, 14, 34, 15, WD[1])
        p.ell(9, 0, 30, 8, hexc('e0b840')); p.ell(12, 1, 24, 5, hexc('f4d878'))
        p.line([(34, 12), (46, 16)], WD[1], 2)
        for cx in (12, 28):
            p.ell(cx - 5, 12, cx + 5, 22, WD[1]); p.ell(cx - 3, 14, cx + 3, 20, WD[3]); p.px(cx, 17, STN[1])
    return sprite(48, 23, fn)


def lamp():
    def fn(p):
        p.rect(3, 6, 4, 33, STN[0]); p.rect(1, 33, 6, 34, STN[0])
        p.rect(1, 1, 6, 7, STN[1]); p.rect(2, 2, 5, 6, WARM); p.rect(0, 0, 7, 0, STN[0])
    return sprite(8, 35, fn)


def sign():
    def fn(p):
        p.rect(7, 4, 8, 26, WD[1])
        p.poly([(0, 2), (15, 2), (18, 5), (15, 8), (0, 8)], WD[3]); p.line([(2, 5), (12, 5)], WD[1])
        p.poly([(2, 10), (16, 10), (16, 15), (2, 15), (-1, 12)], WD[2])
    return sprite(20, 27, fn)


def target():
    def fn(p):
        p.rect(5, 10, 6, 22, WD[1]); p.rect(9, 10, 10, 22, WD[1])
        p.ell(0, 0, 15, 15, hexc('e8e0d0')); p.ell(2, 2, 13, 13, hexc('c83a30')); p.ell(4, 4, 11, 11, hexc('e8e0d0')); p.ell(6, 6, 9, 9, hexc('c83a30'))
    return sprite(16, 23, fn)


def dummy():
    def fn(p):
        p.rect(5, 6, 6, 24, WD[1]); p.rect(0, 9, 11, 10, WD[2])
        p.ell(2, 0, 9, 7, hexc('d8b870')); p.rect(3, 8, 8, 17, hexc('c8a660'))
    return sprite(12, 25, fn)


def rack():
    def fn(p):
        p.rect(0, 16, 19, 17, WD[2]); p.rect(0, 8, 19, 9, WD[2]); p.rect(1, 6, 2, 20, WD[1]); p.rect(17, 6, 18, 20, WD[1])
        for x in (4, 8, 12, 15):
            p.line([(x, 0), (x, 18)], STN[3]); p.px(x, 0, STN[5])
    return sprite(20, 21, fn)


def tent():
    def fn(p):
        p.poly([(0, 8), (40, 8), (36, 0), (4, 0)], hexc('e0d4b4'))
        p.rect(0, 8, 40, 10, hexc('c8b890'))
        p.rect(2, 10, 3, 30, WD[1]); p.rect(37, 10, 38, 30, WD[1])
        p.rect(10, 20, 22, 26, STN[1]); p.rect(12, 18, 20, 20, STN[2])  # наковальня
        p.rect(26, 18, 32, 28, WD[2])
    return sprite(41, 31, fn)


def gazebo():
    def fn(p):
        p.poly([(30, 0), (60, 14), (0, 14)], WD[1]); p.poly([(30, 2), (56, 13), (30, 13)], WD[2]); p.line([(30, 0), (30, 13)], WD[0])
        p.rect(4, 14, 56, 16, WD[3])
        for x in (6, 20, 40, 54):
            p.rect(x, 16, x + 1, 36, WD[1])
        p.rect(4, 26, 56, 27, WD[3]); p.rect(2, 36, 58, 39, WD[2]); p.rect(2, 36, 58, 36, WD[4])
    return sprite(61, 40, fn)


def bench():
    return sprite(22, 9, lambda p: (p.rect(0, 0, 21, 2, WD[3]), p.rect(0, 0, 21, 0, WD[4]), p.rect(2, 3, 3, 8, WD[1]), p.rect(18, 3, 19, 8, WD[1])))


def fence_seg(p, x0, y0, x1, y1):
    n = max(1, int(math.hypot(x1 - x0, y1 - y0) // 9))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n; y = y0 + (y1 - y0) * i / n
        p.rect(x - 1, y - 9, x + 1, y, WD[1]); p.px(x - 1, y - 9, WD[3])
    p.line([(x0, y0 - 7), (x1, y1 - 7)], WD[3], 2); p.line([(x0, y0 - 3), (x1, y1 - 3)], WD[2], 2)


# ------------------------------------------------------------ сборка

def build():
    info = json.load(open(os.path.join(MAPS, 'lobby.json')))
    rnd = random.Random(2024)
    base = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    arr = np.zeros((H, W, 4), np.uint8); arr[..., 3] = 255

    # ---- небо, горы
    for y in range(WALL_TOP + 4):
        k = min(len(SKY) - 1, int(y / (WALL_TOP + 4) * len(SKY)))
        arr[y, :, :] = SKY[k]
    sky = Image.fromarray(arr)
    sp = Pic(W, H); sp.im = sky; sp.d = ImageDraw.Draw(sky)
    for (cx, top, half, seed) in ((170, 52, 150, 1), (420, 70, 120, 2), (640, 60, 160, 3), (880, 48, 150, 4)):
        r2 = random.Random(seed)
        pts = [(cx - half, WALL_TOP)]
        x = cx - half
        while x < cx + half:
            x += r2.randint(10, 22)
            d = abs(x - cx) / half
            pts.append((x, top + d * (WALL_TOP - top) * 0.9 + r2.randint(-5, 5)))
        pts.append((cx + half, WALL_TOP))
        sp.poly(pts, MTN[1])
        sp.poly([(cx, top), (cx + half * 0.25, top + 18), (cx + 4, top + 22), (cx - half * 0.2, top + 16)], SNOW[0])
        sp.poly([(cx, top), (cx + half * 0.12, top + 10), (cx - half * 0.1, top + 9)], SNOW[1])
        sp.poly([(cx, top + 2), (cx + half, WALL_TOP), (cx + half * 0.3, WALL_TOP)], MTN[0])
    hill = noise(7, 30, W, 30)
    for x in range(W):
        hy = int(108 + hill[10, x] * 10)
        sp.rect(x, hy, x, WALL_TOP + 4, HILL[0] if x % 37 < 30 else HILL[1])

    # ---- земля
    gn = noise(11, 40) * 0.6 + noise(12, 9) * 0.4
    grain = np.random.default_rng(5).random((H, W))
    g = np.zeros((H, W, 4), np.uint8); g[..., 3] = 255
    tone = np.digitize(gn, [0.35, 0.55, 0.72])
    for i, c in enumerate([G[2], G[3], G[3], G[4]]):
        g[tone == i] = c
    g[(grain < 0.03)] = G[1]; g[(grain > 0.975)] = G[4]
    # сетка ходьбы (где можно ходить) — для уступов и деревьев
    grid = info['grid']; cell = grid['cell']
    wm = np.array([[c == '0' for c in row] for row in grid['rows']], float)
    wm = np.kron(wm, np.ones((cell, cell)))
    wm = np.pad(wm, ((0, max(0, H - wm.shape[0])), (0, max(0, W - wm.shape[1]))))[:H, :W]
    walk = ndimage.gaussian_filter(wm, 2.0) > 0.5
    f = info['fountain']; fcx, fcy = f['center']
    yy, xx = np.mgrid[0:H, 0:W]
    plaza = ((xx - fcx) / 128.0) ** 2 + ((yy - fcy - 6) / 72.0) ** 2 < 1.0
    # земля дорог — по форме дорог на картинке-образце
    ref = Image.open(os.path.join(ROOT, 'art_source', 'lobby_ref.png')).convert('RGB').resize((W, H), Image.BOX)
    hsv = np.asarray(ref.convert('HSV')).astype(float)
    rh, rs, rv = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    road = ((rh > 18) & (rh < 48) & (rs > 0.28) & (rv > 0.45)) | ((rs < 0.2) & (rv > 0.4) & (rv < 0.85))
    road = ndimage.binary_opening(ndimage.binary_closing(road, iterations=3), iterations=2)
    road = (ndimage.gaussian_filter(road.astype(float), 2.5) + (noise(21, 4) - 0.5) * 0.12) > 0.5
    path = (road & walk) | plaza
    path[:WALL_BOT - 2] = False
    edge_in = path & ~ndimage.binary_erosion(path, iterations=1)
    tn = noise(31, 14)
    g[path] = DI[3]
    g[path & (tn < 0.3)] = DI[2]
    g[path & (tn > 0.78)] = DI[4]
    g[path & (grain < 0.025)] = DI[1]
    g[path & (grain > 0.985)] = DI[4]
    g[edge_in] = DI[1]
    fringe = ndimage.binary_dilation(path, iterations=1) & ~path
    g[fringe] = G[5]
    blade = path & ndimage.binary_dilation(fringe, iterations=2) & (grain < 0.2)
    g[blade] = G[3]
    # уступы: трава над дорожкой — каменный обрыв (объём островков и плато)
    ledge = np.zeros((H, W), bool)
    below = walk.copy()
    for k in range(1, 7):
        ledge |= np.roll(below, -k, axis=0) & ~path
    ledge &= ~walk & ~ndimage.binary_dilation(path, iterations=1)
    ledge[:WALL_BOT + 8] = False
    deep = np.zeros((H, W), int)
    for k in range(1, 7):
        deep[np.roll(below, -k, axis=0) & ledge & (deep == 0)] = k
    lc = [None, DI[0], DI[1], DI[1], DI[2], DI[2], G[1]]
    for k in range(1, 7):
        g[ledge & (deep == k)] = lc[k]
    g[ledge & (deep >= 2) & (deep <= 5) & ((xx // 5 + deep) % 3 == 0)] = DI[0]
    # брусчатка: площадь у фонтана и полоса перед дверями
    cob = (plaza | ((yy < WALL_BOT + 22) & (yy >= WALL_BOT - 2) & path)) & path
    gc = np.zeros((H, W), int)
    sx = (xx + (yy // 6) * 4) // 8
    sy = yy // 6
    rnd_tbl = np.random.default_rng(9).integers(0, 3, (H // 6 + 2, W // 8 + 4))
    gc = rnd_tbl[sy, np.clip(sx, 0, rnd_tbl.shape[1] - 1)]
    for i, c in enumerate([CB[2], CB[3], CB[2]]):
        g[cob & (gc == i)] = c
    gaps = cob & ((yy % 6 == 0) | (((xx + (yy // 6) * 4) % 8) == 0))
    g[gaps] = CB[1]
    hi = cob & ((yy % 6 == 1)) & ~gaps
    g[hi & (grain < 0.5)] = CB[4]
    ground = Image.fromarray(g)
    # цветы и пучки на траве
    gp = Pic(W, H); gp.im = ground; gp.d = ImageDraw.Draw(ground)
    for _ in range(900):
        x, y = rnd.randrange(W), rnd.randrange(WALL_BOT + 4, H)
        if not path[y, x] and not ledge[y, x]:
            c = G[1] if rnd.random() < 0.55 else G[5]
            gp.px(x, y, c); gp.px(x - 1, y - 1, c); gp.px(x + 1, y - 1, c)
    for _ in range(220):
        x, y = rnd.randrange(W), rnd.randrange(WALL_BOT + 4, H)
        if not path[y, x] and not ledge[y, x]:
            c = rnd.choice([hexc('f4f0e0'), hexc('f8d850'), hexc('e88ab0'), hexc('b8a0f0')])
            gp.px(x, y, c); gp.px(x + 1, y, c); gp.px(x, y + 1, GOLD)
    sky.alpha_composite(ground.crop((0, WALL_BOT - 4, W, H)), (0, WALL_BOT - 4))
    base = sky

    # ---- стена, башни, двери (передний план — отдельным слоем поверх облаков)
    front = Pic(W, H)
    fp = front
    # стена
    fp.rect(0, WALL_TOP, W - 1, WALL_BOT, STN[2])
    for y in range(WALL_TOP + 14, WALL_BOT, 6):
        off = 0 if (y // 6) % 2 == 0 else 7
        fp.rect(0, y, W - 1, y, STN[1])
        for x in range(off, W, 14):
            fp.rect(x, y - 5, x, y - 1, STN[1])
            fp.rect(x + 1, y - 5, x + 12, y - 5, STN[3])
    # парапет и зубцы
    fp.rect(0, WALL_TOP, W - 1, WALL_TOP + 12, STN[3]); fp.rect(0, WALL_TOP, W - 1, WALL_TOP + 1, STN[4])
    fp.rect(0, WALL_TOP + 11, W - 1, WALL_TOP + 12, STN[1])
    for x in range(2, W, 14):
        fp.rect(x, WALL_TOP - 8, x + 8, WALL_TOP, STN[3]); fp.rect(x, WALL_TOP - 8, x + 8, WALL_TOP - 7, STN[5])
        fp.rect(x + 8, WALL_TOP - 7, x + 8, WALL_TOP, STN[1])
    # деревянный пояс и балки
    fp.rect(0, WALL_TOP + 14, W - 1, WALL_TOP + 19, WD[2]); fp.rect(0, WALL_TOP + 14, W - 1, WALL_TOP + 14, WD[4])
    fp.rect(0, WALL_TOP + 19, W - 1, WALL_TOP + 19, WD[0])
    fp.rect(0, WALL_BOT - 3, W - 1, WALL_BOT, STN[1])
    for x in range(20, W, 56):
        fp.rect(x, WALL_TOP + 20, x + 3, WALL_BOT - 4, WD[2]); fp.rect(x, WALL_TOP + 20, x, WALL_BOT - 4, WD[4])
        fp.line([(x + 4, WALL_TOP + 22), (x + 20, WALL_TOP + 38)], WD[1], 2)
        fp.line([(x - 1, WALL_TOP + 22), (x - 17, WALL_TOP + 38)], WD[1], 2)
    # двери
    for d in info['doors']:
        cx = d['cx']; dc = DOOR_COLORS[d['id']]
        # пилоны по бокам
        for px_ in (cx - 58, cx + 50):
            fp.rect(px_, WALL_TOP - 14, px_ + 8, WALL_BOT, STN[4]); fp.rect(px_, WALL_TOP - 14, px_ + 1, WALL_BOT, STN[5])
            fp.rect(px_ + 7, WALL_TOP - 14, px_ + 8, WALL_BOT, STN[2])
            fp.rect(px_ - 1, WALL_TOP - 16, px_ + 9, WALL_TOP - 14, STN[5])
            for y in range(WALL_TOP - 10, WALL_BOT, 9):
                fp.rect(px_, y, px_ + 8, y, STN[2])
        # цветная лента и щит-знамя
        fp.rect(cx - 49, WALL_TOP + 22, cx + 49, WALL_TOP + 31, dc[1]); fp.rect(cx - 49, WALL_TOP + 22, cx + 49, WALL_TOP + 22, dc[2])
        fp.rect(cx - 49, WALL_TOP + 31, cx + 49, WALL_TOP + 31, dc[0])
        fp.poly([(cx - 8, WALL_TOP + 20), (cx + 8, WALL_TOP + 20), (cx + 8, WALL_TOP + 38), (cx, WALL_TOP + 44), (cx - 8, WALL_TOP + 38)], dc[1])
        fp.poly([(cx - 6, WALL_TOP + 22), (cx + 6, WALL_TOP + 22), (cx + 6, WALL_TOP + 37), (cx, WALL_TOP + 41), (cx - 6, WALL_TOP + 37)], dc[2])
        fp.rect(cx - 2, WALL_TOP + 27, cx + 2, WALL_TOP + 34, GOLD); fp.rect(cx - 4, WALL_TOP + 29, cx + 4, WALL_TOP + 30, GOLD)
        # арка
        top = WALL_BOT - 46
        frame = STN[4] if d['id'] != 'event' else hexc('8a6ab0')
        fp.ell(cx - 24, top - 2, cx + 24, top + 34, frame); fp.rect(cx - 24, top + 16, cx + 24, WALL_BOT, frame)
        for a in range(0, 181, 20):
            ang = math.radians(180 + a)
            x1, y1 = cx + math.cos(ang) * 24, top + 16 + math.sin(ang) * 18
            fp.line([(cx + math.cos(ang) * 17, top + 16 + math.sin(ang) * 12), (x1, y1)], STN[1] if d['id'] != 'event' else hexc('4e2474'))
        fp.ell(cx - 18, top + 4, cx + 18, top + 30, WD[0]); fp.rect(cx - 18, top + 17, cx + 18, WALL_BOT, WD[0])
        fp.ell(cx - 17, top + 5, cx + 17, top + 29, WD[2]); fp.rect(cx - 17, top + 17, cx + 17, WALL_BOT, WD[2])
        for x in range(cx - 13, cx + 17, 5):
            fp.line([(x, top + 8), (x, WALL_BOT)], WD[1])
        fp.rect(cx, top + 6, cx, WALL_BOT, WD[0])
        for y in (top + 16, top + 32):
            fp.rect(cx - 17, y, cx + 17, y + 2, STN[1]); fp.rect(cx - 17, y, cx + 17, y, STN[3])
        fp.px(cx - 3, top + 25, GOLD); fp.px(cx + 3, top + 25, GOLD)
        if d['id'] == 'event':
            for (gx, gy) in ((cx - 21, top + 20), (cx + 21, top + 20), (cx, top)):
                fp.rect(gx - 1, gy - 1, gx + 1, gy + 1, hexc('d08aff'))
        # ступени
        fp.ell(cx - 22, WALL_BOT - 2, cx + 22, WALL_BOT + 8, STN[3]); fp.ell(cx - 18, WALL_BOT - 1, cx + 18, WALL_BOT + 5, STN[4])
    # фонари у дверей
    for (x, y, kind) in info['lights']:
        if y < WALL_BOT:
            col = WARM if kind != 'violet' else hexc('d8a0ff')
            fp.rect(x - 1, y - 9, x, y - 6, STN[0]); fp.rect(x - 3, y - 6, x + 2, y + 2, STN[0]); fp.rect(x - 2, y - 5, x + 1, y + 1, col)
    # большие башни
    for tx in (134, 877):
        r = 36
        fp.rect(tx - r, 64, tx + r, WALL_BOT + 4, STN[3])
        for x in range(tx - r, tx + r + 1):
            k = (x - (tx - r)) / (2 * r)
            col = STN[4] if k < 0.25 else (STN[3] if k < 0.6 else (STN[2] if k < 0.85 else STN[1]))
            fp.rect(x, 64, x, WALL_BOT + 4, col)
        for y in range(70, WALL_BOT + 4, 7):
            fp.rect(tx - r, y, tx + r, y, STN[1])
            for x in range(tx - r + (0 if (y // 7) % 2 else 6), tx + r, 12):
                fp.rect(x, y - 6, x, y - 1, STN[1])
        for wy in (100, 150):
            fp.ell(tx - 5, wy - 6, tx + 5, wy + 4, STN[0]); fp.rect(tx - 5, wy - 1, tx + 5, wy + 10, STN[0])
            fp.ell(tx - 3, wy - 4, tx + 3, wy + 2, hexc('2a2030')); fp.rect(tx - 3, wy - 1, tx + 3, wy + 8, hexc('2a2030'))
        # деревянная галерея
        fp.rect(tx - r - 6, 50, tx + r + 6, 70, WD[2]); fp.rect(tx - r - 6, 50, tx + r + 6, 51, WD[4])
        fp.rect(tx - r - 6, 69, tx + r + 6, 70, WD[0])
        for x in range(tx - r - 4, tx + r + 6, 8):
            fp.rect(x, 52, x + 1, 68, WD[1])
        fp.rect(tx - r - 6, 59, tx + r + 6, 60, WD[3])
        # конусная крыша
        fp.poly([(tx, 6), (tx + r + 12, 52), (tx - r - 12, 52)], ROOF[1])
        fp.poly([(tx, 6), (tx - r - 12, 52), (tx - 4, 52)], ROOF[2])
        for y in range(14, 52, 5):
            half = (y - 6) / 46 * (r + 12)
            fp.line([(tx - half, y), (tx + half, y)], ROOF[0])
        fp.rect(tx - r - 13, 50, tx + r + 13, 53, ROOF[0])
        fp.rect(tx - 1, 0, tx + 1, 8, STN[0]); fp.px(tx, 0, GOLD)
    # древки флагов
    poles = {}
    for name, fl in info['flags'].items():
        x = int(fl['pos'][0]) - 1 if 'pos' in fl else 0
        poles[name] = x
        fp.rect(x - 1, 86, x, WALL_TOP - 8, WD[1]); fp.px(x - 1, 85, GOLD); fp.px(x, 85, GOLD)
    front_im = outline(front.im)

    # ---- облака (отдельный слой)
    clouds = Pic(W, WALL_TOP)
    for (cx, cy, wdt, seed) in ((90, 30, 110, 1), (300, 44, 80, 2), (470, 22, 120, 3), (690, 40, 90, 4), (860, 26, 130, 5), (980, 58, 70, 6)):
        r2 = random.Random(seed)
        bl = [(r2.randint(-wdt // 2, wdt // 2), r2.randint(-6, 4), r2.randint(wdt // 7, wdt // 4)) for _ in range(7)]
        for dx, dy, rr in bl:
            clouds.ell(cx + dx - rr, cy + dy - rr, cx + dx + rr, cy + dy + rr // 2 + 4, hexc('dbe8f4'))
        for dx, dy, rr in bl:
            clouds.ell(cx + dx - rr + 2, cy + dy - rr, cx + dx + rr - 3, cy + dy + rr // 3, hexc('f6fafd'))
        clouds.rect(cx - wdt // 2 - 6, cy + 6, cx + wdt // 2 + 6, cy + 8, hexc('c8daec'))
    cl = np.asarray(clouds.im).copy()
    cl[(cl[..., 3] > 0) & (np.arange(WALL_TOP)[:, None] > 100)] = 0

    # ---- декор на земле (сортировка по Y)
    deco = []
    def add(spr, x, y):
        deco.append((y, spr, x))
    st = [(stall(hexc('c83a30'), hexc('f4ece0')), 368, 378), (stall(hexc('e07a30'), hexc('f4ece0')), 421, 351),
          (stall(hexc('2e7a4a'), hexc('f4ece0')), 590, 348), (stall(hexc('e0a030'), hexc('e07a30')), 650, 378),
          (stall(hexc('2e7a4a'), hexc('f4ece0')), 406, 491), (stall(hexc('d0502a'), hexc('e07a30')), 614, 491)]
    for s_, x, y in st:
        add(s_, x, y + 12)
    for x, y in ((273, 508), (332, 485), (670, 482)):
        add(cart(), x, y + 8)
    for x, y in ((307, 249), (725, 390), (457, 502), (555, 502)):
        add(lamp(), x, y + 14)
    for x, y in ((317, 390), (703, 396), (751, 467)):
        add(sign(), x, y + 12)
    add(tent(), 56, 280)
    for i, x in enumerate((112, 139, 166)):
        add(target(), x, 272)
    for (x, y) in ((122, 300), (150, 330), (60, 345)):
        add(dummy(), x, y)
    for (x, y) in ((205, 300), (190, 335), (90, 330)):
        add(rack(), x, y)
    add(gazebo(), 960, 282)
    add(bench(), 935, 346)
    for (x, y) in ((300, 275), (290, 282), (520, 330), (645, 320), (660, 325), (700, 360), (705, 368), (470, 380), (720, 296), (900, 300)):
        add(crate() if rnd.random() < 0.5 else barrel(), x, y)
    # тренировочные маты
    mats = Pic(W, H)
    for (x0, y0) in ((95, 300), (130, 312)):
        mats.poly([(x0, y0), (x0 + 36, y0), (x0 + 30, y0 + 18), (x0 - 6, y0 + 18)], hexc('c8a870'))
        mats.line([(x0 + 15, y0), (x0 + 12, y0 + 18)], hexc('a8885a'))
    base.alpha_composite(outline(mats.im))
    # заборы: вдоль низа тренировочной площадки и у плато справа
    fz = Pic(W, H)
    fence_seg(fz, 0, 360, 150, 360); fence_seg(fz, 150, 360, 238, 318)
    fence_seg(fz, 236, 250, 236, 320)
    fence_seg(fz, 712, 282, 800, 282); fence_seg(fz, 880, 392, 1010, 392)
    fence_seg(fz, 820, 300, 870, 268)
    deco.append((360, outline(fz.im), None))
    # лестницы
    stp = Pic(W, H)
    for (x0, y0, x1, y1, n) in ((830, 318, 872, 262, 8), (820, 432, 858, 378, 8)):
        for i in range(n):
            t = i / n
            x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t
            stp.poly([(x - 14, y), (x + 14, y), (x + 12, y - 6), (x - 12, y - 6)], CB[3])
            stp.line([(x - 14, y), (x + 14, y)], CB[1])
    base.alpha_composite(outline(stp.im))
    # деревья и кусты там, где не ходят (не ближе 8 px к дорожке и не на объектах)
    far = ~ndimage.binary_dilation(walk | path, iterations=10)
    taken = [(x, y, 26) for _, _, x in [] for y in []]
    occupied = [(x, y) for (y, s_, x) in deco if x is not None]
    trees = []
    for _ in range(9000):
        x, y = rnd.randrange(8, W - 8), rnd.randrange(WALL_BOT + 14, H + 10)
        if y < H and not far[min(y, H - 1), x]:
            continue
        if 40 < x < 240 and y < 350:   # тренировочная площадка
            continue
        if any(math.hypot(x - ox, y - oy) < 30 for ox, oy in occupied):
            continue
        if any(math.hypot(x - ox, y - oy) < 30 for ox, oy in trees):
            continue
        trees.append((x, y))
        if len(trees) > 55:
            break
    for i, (x, y) in enumerate(trees):
        if x > 760 and rnd.random() < 0.5 or rnd.random() < 0.12:
            add(tree_pine(rnd.randint(38, 50), i), x, y)
        else:
            add(tree_round(rnd.randint(13, 17), i), x, y)
    for _ in range(60):
        x, y = rnd.randrange(8, W - 8), rnd.randrange(WALL_BOT + 10, H - 2)
        if far[y, x]:
            if not path[y, x] and not any(math.hypot(x - ox, y - oy) < 14 for ox, oy in trees):
                add(bush(0) if rnd.random() < 0.6 else rock(0, rnd.random() < 0.4), x, y)
    deco.sort(key=lambda t: t[0])
    for (y, spr, x) in deco:
        if x is None:
            base.alpha_composite(spr)
        else:
            # тень
            sh = Image.new('RGBA', (spr.width, 6), (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse([1, 0, spr.width - 2, 5], fill=(20, 40, 15, 90))
            base.alpha_composite(sh, (int(x - spr.width // 2), int(y - 4)))
            paste(base, spr, x, y)

    # ---- фонтан
    fo = Pic(W, H)
    fx, fy = int(fcx), int(fcy)
    fo.ell(fx - 46, fy - 20, fx + 46, fy + 30, STN[1]); fo.ell(fx - 44, fy - 22, fx + 44, fy + 26, STN[4])
    fo.ell(fx - 40, fy - 18, fx + 40, fy + 22, STN[3]); fo.ell(fx - 37, fy - 15, fx + 37, fy + 19, WT[1])
    fo.ell(fx - 33, fy - 12, fx + 33, fy + 15, WT[2])
    fo.rect(fx - 6, fy - 40, fx + 6, fy + 2, STN[3]); fo.rect(fx - 6, fy - 40, fx - 4, fy + 2, STN[4])
    fo.ell(fx - 20, fy - 46, fx + 20, fy - 32, STN[4]); fo.ell(fx - 17, fy - 44, fx + 17, fy - 35, WT[2])
    fo.rect(fx - 3, fy - 60, fx + 3, fy - 42, STN[3]); fo.ell(fx - 9, fy - 64, fx + 9, fy - 56, STN[4]); fo.ell(fx - 7, fy - 63, fx + 7, fy - 58, WT[2])
    fo.line([(fx, fy - 64), (fx, fy - 54)], WT[4], 2)
    for dx in (-15, 15):
        fo.line([(fx + dx // 3, fy - 44), (fx + dx, fy - 30)], WT[3]); fo.line([(fx + dx * 2 // 3, fy - 38), (fx + dx * 1.6, fy - 12)], WT[3])
    base.alpha_composite(outline(fo.im))

    # ---- облака под стеной, затем стена: в игре те же слои
    base_noclouds = base.copy()
    base_noclouds.alpha_composite(front_im)
    out = {}
    base_noclouds.save(os.path.join(MAPS, 'lobby_d.png'))
    Image.fromarray(cl).save(os.path.join(MAPS, 'lobby_d_clouds.png'))
    fr = np.asarray(front_im).copy()
    fr[WALL_BOT + 12:] = 0
    Image.fromarray(fr[:WALL_BOT + 12]).save(os.path.join(MAPS, 'lobby_d_front.png'))
    # флаги: 6 кадров
    flags = {}
    for name, col in (('blue', [hexc('1e3e8a'), hexc('2e5ab8'), hexc('4c7ad8')]), ('red', [hexc('8a1e1e'), hexc('b82e2a'), hexc('d84c3e')])):
        x0 = poles[name] + 1
        fw, fh = 30, 18
        frames = []
        for f_ in range(6):
            ph = f_ / 6 * math.tau
            p = Pic(fw, fh)
            for x in range(fw - 2):
                t = x / fw
                dy = round(2.0 * t * math.sin(ph - x * 0.3))
                top = 3 + dy + (x // 10)
                bot = 13 + dy - (x // 8)
                if bot <= top:
                    continue
                p.rect(x, top, x, bot, col[1])
                p.px(x, top, col[2])
                if (x + f_) % 7 < 2:
                    p.rect(x, top + 2, x, bot, col[0])
            # хвост-ласточка
            frames.append(outline(p.im))
        sheet = Image.new('RGBA', (fw * 6, fh))
        for i, im in enumerate(frames):
            sheet.alpha_composite(im, (i * fw, 0))
        sheet.save(os.path.join(MAPS, 'lobby_d_flag_%s.png' % name))
        flags[name] = {"texture": "res://assets/maps/lobby_d_flag_%s.png" % name, "pos": [x0, 84], "frames": 6}
    info['image'] = 'res://assets/maps/lobby_d.png'
    info['map_scale'] = 1.0
    info['clouds'] = 'res://assets/maps/lobby_d_clouds.png'
    info['front'] = 'res://assets/maps/lobby_d_front.png'
    info['flags'] = flags
    json.dump(info, open(os.path.join(MAPS, 'lobby.json'), 'w'), ensure_ascii=False, indent=1)
    comp = base_noclouds.copy()
    comp.alpha_composite(Image.fromarray(cl), (0, 0))
    comp.alpha_composite(Image.fromarray(fr[:WALL_BOT + 12]), (0, 0))
    return comp


if __name__ == '__main__':
    im = build()
    im.save('/tmp/lobby_drawn.png')
    print('ok')
