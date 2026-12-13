## Мир в разрешении 640×360 (родной пиксель, игра увеличивает ×2/×3 целиком):
## карта Beginning, ангар-лобби, главная Башня, декали. Запуск: python tools/art3_world.py
import os, sys, json, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from px import Canvas, hexc, sheet
from style import *
from art2_world import TREE, TREE_PAL, BUSH, ROCK, TUFT, CRATE, stamp
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'assets')
W, H = 640, 360

WATER = [hexc('1c3a5a'), hexc('245074'), hexc('2e6a92'), hexc('4a8cb4'), hexc('8cc8e4')]
STONE = [hexc('3a3c48'), hexc('4e5160'), hexc('646878'), hexc('7e8294'), hexc('9a9eae')]

SMALL_TREE = [
    "....LLLL....",
    "..LLllllL...",
    ".Llllllllg..",
    "LllLllllggg.",
    "lllllllgggG.",
    "gllllggggggG",
    ".gggggggggG.",
    "..GGGGGGGG..",
    ".....tT.....",
    ".....tT.....",
]
PINE = [
    ".....L.....",
    "....Llg....",
    "...Llllg...",
    "....llg....",
    "..LllllgG..",
    ".Llllllggg.",
    "...lllggG..",
    ".LllllllggG",
    "LllllllggggG",
    "..GGGGGGGG..",
    ".....tT.....",
    ".....tT.....",
]
TOMB = [
    ".WWWW.",
    "WwwwwQ",
    "WwqqwQ",
    "WwwwwQ",
    "WwqwwQ",
    "WwwwwQ",
    "QQQQQQ",
]
CROSS = [
    "..W..",
    "WWwwQ",
    "..w..",
    "..wQ.",
    "..wQ.",
]
FENCE_POST = ["Tt", "Tt", "Tt", "tt"]
MUSH = [".RRR.", "RrWrR", "rrrrr", ".wWw.", ".wWw."]
LOG = [
    ".OOOOOOOOOOo.",
    "OYyyyyyyyyyKo",
    "OyyyyyyyyyyKk",
    ".ooooooooooo.",
]


def dist_seg(x, y, a, b):
    ax, ay = a; bx, by = b
    L = (bx - ax) ** 2 + (by - ay) ** 2
    t = 0 if L == 0 else max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L))
    return math.hypot(x - (ax + t * (bx - ax)), y - (ay + t * (by - ay)))


def noise(seed, scale, w=W, h=H):
    rng = np.random.default_rng(seed)
    small = rng.random((h // scale + 3, w // scale + 3))
    im = Image.fromarray((small * 255).astype(np.uint8)).resize(((w // scale + 3) * scale, (h // scale + 3) * scale), Image.BICUBIC)
    return np.asarray(im)[:h, :w] / 255.0


# ---------------------------------------------------------------- Beginning

PATH = [(-24, 262), (92, 262), (92, 92), (250, 92), (250, 236), (404, 236), (404, 112), (528, 112)]
PW = 36
BASE = (556, 124)          # точка «ног» главной Башни
POND = (556, 262, 44, 22)  # cx, cy, rx, ry
NO_BUILD = [(320, 340, 110, 26)]  # cx, cy, rx(полуширина), ry — место под панель башен


def beginning():
    rnd = random.Random(7)
    yy, xx = np.mgrid[0:H, 0:W]
    # трава: 3 тона по шуму + тёмная виньетка по краям
    n1 = noise(1, 48); n2 = noise(2, 14)
    edge = np.minimum.reduce([xx / 90.0, (W - xx) / 90.0, yy / 70.0, (H - yy) / 70.0]).clip(0, 1)
    v = n1 * 0.4 + n2 * 0.15 + edge * 0.6
    q = np.digitize(v, [0.3, 0.58, 0.82])
    ramp = [GR[0], GR[1], GR[2], GR[3]]
    arr = np.zeros((H, W, 4), np.uint8)
    for i, col in enumerate(ramp):
        arr[q == i] = col
    # клетчатая «плитка» дёрна 16×16 — еле заметная, даёт масштаб
    chk = ((xx // 16 + yy // 16) % 2 == 0) & (q >= 2)
    arr[chk & (q == 2)] = hexc('4e8a42')
    arr[chk & (q == 3)] = hexc('64a24e')
    c = Canvas(W, H); c.im = Image.fromarray(arr, 'RGBA'); c.d = ImageDraw.Draw(c.im)
    dr = c.d

    def dpath(x, y):
        return min(dist_seg(x, y, a, b) for a, b in zip(PATH, PATH[1:]))

    # пруд
    px_, py_, rx, ry = POND
    dr.ellipse([px_ - rx - 3, py_ - ry - 1, px_ + rx + 3, py_ + ry + 4], fill=GR[0])
    dr.ellipse([px_ - rx - 2, py_ - ry - 2, px_ + rx + 2, py_ + ry + 2], fill=DI[1])
    dr.ellipse([px_ - rx, py_ - ry, px_ + rx, py_ + ry], fill=WATER[1])
    dr.ellipse([px_ - rx + 4, py_ - ry + 4, px_ + rx - 4, py_ + ry - 2], fill=WATER[2])
    for i in range(7):
        x = px_ - rx + 10 + rnd.randrange(0, rx * 2 - 20); y = py_ - ry + 6 + rnd.randrange(0, ry * 2 - 12)
        dr.line([(x, y), (x + rnd.randrange(3, 8), y)], fill=WATER[3])
    for (lx, ly) in ((px_ - 22, py_ + 4), (px_ + 18, py_ - 8)):  # кувшинки
        dr.ellipse([lx - 4, ly - 2, lx + 4, ly + 2], fill=GR[3]); c.px(lx, ly - 2, GR[4]); c.px(lx + 2, ly, WHITE)
    for i in range(14):  # камыш по краю
        a = rnd.uniform(math.pi * 0.9, math.pi * 2.1)
        x = int(px_ + math.cos(a) * (rx + 1)); y = int(py_ + math.sin(a) * (ry + 1))
        for k in range(rnd.randrange(4, 8)):
            c.px(x, y - k, GR[4] if k < 3 else GR[3])
        c.px(x, y - 7, OR[1]); c.px(x, y - 8, OR[1])

    # площадка под Башней: камень
    bx, by = BASE
    dr.ellipse([bx - 34, by - 22, bx + 34, by + 14], fill=GR[0])
    dr.ellipse([bx - 32, by - 24, bx + 32, by + 10], fill=INK2)
    dr.ellipse([bx - 31, by - 23, bx + 31, by + 9], fill=STONE[1])
    for ring in range(3):
        for k in range(18 + ring * 6):
            a = k / (18 + ring * 6) * math.tau
            sx = int(bx + math.cos(a) * (10 + ring * 9)); sy = int(by - 7 + math.sin(a) * (6 + ring * 5))
            dr.rectangle([sx - 2, sy - 1, sx + 2, sy + 1], fill=STONE[2 + (k + ring) % 2])
            c.px(sx - 2, sy - 1, STONE[4])

    # дорога: тень, контур, бровка, грунт, светлая середина, колеи
    def band(width, color, off=(0, 0)):
        for a, b in zip(PATH, PATH[1:]):
            dr.line([(a[0] + off[0], a[1] + off[1]), (b[0] + off[0], b[1] + off[1])], fill=color, width=width)
        for p in PATH:
            h2 = width // 2
            dr.rectangle([p[0] + off[0] - h2, p[1] + off[1] - h2, p[0] + off[0] + h2 - 1, p[1] + off[1] + h2 - 1], fill=color)
    band(PW + 4, GR[0], (0, 3))
    band(PW + 2, INK2)
    band(PW, DI[1])
    band(PW - 4, DI[2])
    band(PW - 8, DI[3])
    band(PW - 20, DI[4])
    # колеи: две тёмные линии
    for off in (-7, 6):
        pts = []
        for a, b in zip(PATH, PATH[1:]):
            vert = a[0] == b[0]
            o = (off, 0) if vert else (0, off)
            dr.line([(a[0] + o[0], a[1] + o[1]), (b[0] + o[0], b[1] + o[1])], fill=DI[2], width=1)
    # камешки и трещинки на дороге
    for _ in range(260):
        x, y = rnd.randrange(W), rnd.randrange(H)
        d = dpath(x, y)
        if d < PW / 2 - 4:
            col = rnd.choice([DI[2], DI[2], DI[1], STONE[2]])
            c.px(x, y, col); c.px(x + 1, y, col); c.px(x, y - 1, DI[4] if col != STONE[2] else STONE[4])
    # травяная кайма: пучки, нависающие на бровку
    for _ in range(320):
        x, y = rnd.randrange(W), rnd.randrange(H)
        d = dpath(x, y)
        if PW / 2 - 1 < d < PW / 2 + 3:
            c.px(x, y, GR[3]); c.px(x, y - 1, GR[4])

    # кладбище-спавн слева внизу
    for (tx, ty, kind) in ((14, 228, 't'), (34, 222, 'c'), (58, 226, 't'), (20, 306, 'c'), (44, 300, 't'), (66, 310, 't')):
        dr.ellipse([tx - 5, ty - 1, tx + 5, ty + 2], fill=GR[0])
        dr.rectangle([tx - 3, ty + 1, tx + 3, ty + 5], fill=DI[1])  # холмик земли
        if kind == 't':
            stamp(c, TOMB, {'W': STONE[4], 'w': STONE[3], 'q': STONE[1], 'Q': STONE[1]}, tx, ty + 1)
        else:
            stamp(c, CROSS, {'W': OR[3], 'w': OR[2], 'Q': OR[0]}, tx, ty + 1)
    # сломанный забор вдоль кладбища
    for x in range(2, 80, 9):
        if x in (29, 47):
            continue
        for fy in (212, 322):
            stamp(c, FENCE_POST, {'T': OR[2], 't': OR[1]}, x, fy)
            if x + 9 < 80 and x + 9 not in (29, 47):
                dr.line([(x + 1, fy - 4), (x + 8, fy - 4)], fill=OR[2]); dr.line([(x + 1, fy - 2), (x + 8, fy - 2)], fill=OR[1])

    # цветы и пучки
    tuft_pal = {'l': GR[4], 'L': GR[4], 'g': GR[1]}
    def far_from_all(x, y, pad):
        if dpath(x, y) < PW / 2 + pad: return False
        if ((x - POND[0]) / (POND[2] + pad)) ** 2 + ((y - POND[1]) / (POND[3] + pad)) ** 2 < 1: return False
        if math.hypot(x - BASE[0], (y - BASE[1]) * 1.6) < 36 + pad: return False
        return True
    for _ in range(360):
        x, y = rnd.randrange(4, W - 4), rnd.randrange(6, H - 2)
        if far_from_all(x, y, 4):
            stamp(c, TUFT, tuft_pal, x, y, outline=False)
    for _ in range(26):  # клумбы цветов кучками
        cx, cy = rnd.randrange(20, W - 20), rnd.randrange(30, H - 10)
        col = rnd.choice([WHITE, GO[4], RED[3], hexc('b48cf0'), hexc('f0a0d0')])
        for k in range(rnd.randrange(3, 7)):
            x, y = cx + rnd.randrange(-8, 9), cy + rnd.randrange(-5, 6)
            if far_from_all(x, y, 3):
                c.px(x, y, col); c.px(x + 1, y, col); c.px(x, y + 1, col); c.px(x + 1, y + 1, GO[2]); c.px(x, y + 2, GR[1])

    # крупный декор (мешает строить)
    blockers = []
    placed = []
    def free(x, y, r):
        if not far_from_all(x, y, r + 6): return False
        for (nx, ny, rx2, ry2) in NO_BUILD:
            if abs(x - nx) < rx2 + r and abs(y - ny) < ry2 + r: return False
        if x < 86 and 205 < y < 330: return False  # кладбище
        if y < 34: return False  # верхняя панель
        return all(math.hypot(x - a, y - b) > r + pr for a, b, pr in placed)
    things = []
    # кромка леса по краям — плотнее
    for _ in range(4000):
        if len(things) >= 30: break
        side = rnd.random()
        if side < 0.3: x, y = rnd.randrange(6, 40), rnd.randrange(40, 356)
        elif side < 0.6: x, y = rnd.randrange(600, 636), rnd.randrange(40, 356)
        elif side < 0.8: x, y = rnd.randrange(10, 630), rnd.randrange(338, 358)
        else: x, y = rnd.randrange(10, 630), rnd.randrange(40, 356)
        if free(x, y, 11):
            placed.append((x, y, 11)); things.append((x, y, rnd.choice(['tree', 'tree', 'pine'])))
    for _ in range(3000):
        if len(things) >= 58: break
        x, y = rnd.randrange(12, 628), rnd.randrange(40, 356)
        if free(x, y, 6):
            placed.append((x, y, 6)); things.append((x, y, rnd.choice(['bush', 'bush', 'rock', 'stree', 'mush'])))
    for (lx, ly) in ((176, 180), (330, 160)):
        if free(lx, ly, 8):
            placed.append((lx, ly, 8)); things.append((lx, ly, 'log'))
    things.sort(key=lambda t: t[1])
    for x, y, kind in things:
        if kind in ('tree', 'pine'):
            dr.ellipse([x - 11, y - 3, x + 11, y + 3], fill=GR[0])
            if kind == 'tree':
                stamp(c, TREE, TREE_PAL, x, y + 1)
            else:
                stamp(c, PINE, {'L': GR[3], 'l': GR[2], 'g': GR[1], 'G': GR[0], 't': OR[1], 'T': OR[2]}, x, y + 1)
            blockers.append([x, y - 4, 11])
        elif kind == 'stree':
            dr.ellipse([x - 7, y - 2, x + 7, y + 2], fill=GR[0])
            stamp(c, SMALL_TREE, TREE_PAL, x, y + 1); blockers.append([x, y - 3, 7])
        elif kind == 'bush':
            dr.ellipse([x - 8, y - 2, x + 8, y + 2], fill=GR[0])
            stamp(c, BUSH, {'L': GR[4], 'l': GR[3], 'g': GR[2], 'G': GR[1], 'f': RED[3]}, x, y + 1); blockers.append([x, y - 2, 7])
        elif kind == 'rock':
            dr.ellipse([x - 7, y - 2, x + 7, y + 2], fill=GR[0])
            stamp(c, ROCK, {'W': SL[4], 'w': SL[3], 'q': SL[1]}, x, y + 1); blockers.append([x, y - 2, 6])
        elif kind == 'mush':
            stamp(c, MUSH, {'R': RED[3], 'r': RED[2], 'W': WHITE, 'w': hexc('d8ccb0')}, x, y + 1); blockers.append([x, y - 2, 4])
        else:
            dr.ellipse([x - 9, y - 1, x + 9, y + 3], fill=GR[0])
            stamp(c, LOG, {'O': OR[3], 'o': OR[0], 'Y': OR[4], 'y': OR[2], 'K': GO[3], 'k': OR[1]}, x, y + 1); blockers.append([x, y - 2, 8])
    # пруд тоже блокер (несколько кругов)
    for k in range(-2, 3):
        blockers.append([POND[0] + k * 16, POND[1], 16])
    c.im.save(os.path.join(A, 'maps', 'beginning.png'))
    json.dump({'path': PATH, 'path_width': PW, 'blockers': blockers, 'tower': list(BASE),
               'no_build': [[x - rx, y - ry, rx * 2, ry * 2] for (x, y, rx, ry) in NO_BUILD]},
              open(os.path.join(A, 'maps', 'beginning.json'), 'w'))


# ---------------------------------------------------------------- главная Башня

def main_tower():
    """Каменный донжон ~36×50 с флагом: 2 кадра (флаг колышется)."""
    frames = []
    for f in range(2):
        c = Canvas(40, 56)
        # корпус
        c.rect(8, 22, 31, 53, STONE[2])
        for y in range(23, 53, 5):
            off = 0 if (y // 5) % 2 == 0 else 4
            for x in range(8 + off, 32, 8):
                c.rect(x, y, x, y + 4, STONE[1])
            c.rect(8, y + 4, 31, y + 4, STONE[1])
        c.rect(8, 22, 9, 53, STONE[3]); c.rect(30, 22, 31, 53, STONE[0])
        # зубцы
        c.rect(6, 16, 33, 22, STONE[3])
        c.rect(6, 16, 33, 16, STONE[4]); c.rect(6, 22, 33, 22, STONE[1])
        for x in (6, 14, 22, 30):
            c.rect(x, 11, x + 3, 16, STONE[3]); c.rect(x, 11, x + 3, 11, STONE[4]); c.rect(x + 3, 12, x + 3, 16, STONE[1])
        # окно с огнём
        c.rect(17, 28, 22, 34, INK); c.rect(18, 29, 21, 34, OR[3]); c.rect(18, 29, 21, 30, GO[4])
        c.rect(19, 27, 20, 27, INK)
        # дверь
        c.ell(14, 40, 25, 50, INK); c.rect(14, 45, 25, 53, INK)
        c.rect(15, 44, 24, 53, OR[1]); c.ell(15, 41, 24, 49, OR[1])
        for x in (17, 20, 23):
            c.rect(x, 43, x, 53, OR[0])
        c.px(22, 48, GO[3])
        # знамя на стене
        c.rect(26, 24, 29, 33, RED[2]); c.rect(26, 24, 29, 24, RED[3]); c.poly([(26, 33), (29, 33), (27, 35)], RED[2])
        c.rect(10, 24, 13, 33, RED[2]); c.rect(10, 24, 13, 24, RED[3]); c.poly([(10, 33), (13, 33), (11, 35)], RED[2])
        # флагшток и флаг
        c.rect(19, 0, 19, 11, IR[3])
        if f == 0:
            c.poly([(20, 1), (30, 3), (20, 6)], OR[3]); c.rect(20, 1, 26, 2, OR[4])
        else:
            c.poly([(20, 1), (29, 2), (31, 5), (20, 6)], OR[3]); c.rect(20, 1, 25, 1, OR[4])
        c.outline(INK)
        frames.append(c)
    sheet(frames).save(os.path.join(A, 'sprites', 'main_tower.png'))


# ---------------------------------------------------------------- ангар 640×360

def hangar():
    rnd = random.Random(5)
    c = Canvas(W, H)
    WALL = 100
    c.rect(0, 0, W - 1, H - 1, SL[1])
    T = 32
    for ty in range(WALL + 4, H, T):
        for tx in range(0, W, T):
            shade = SL[2] if (tx // T + ty // T) % 2 == 0 else hexc('42465a')
            c.rect(tx + 1, ty + 1, tx + T - 2, ty + T - 2, shade)
            c.rect(tx + 1, ty + 1, tx + T - 2, ty + 1, SL[3]); c.rect(tx + 1, ty + 1, tx + 1, ty + T - 2, SL[3])
            c.rect(tx + 1, ty + T - 2, tx + T - 2, ty + T - 2, SL[0]); c.rect(tx + T - 2, ty + 1, tx + T - 2, ty + T - 2, SL[0])
            c.rect(tx, ty, tx + T - 1, ty, INK2); c.rect(tx, ty, tx, ty + T - 1, INK2)
            if rnd.random() < 0.2:
                x, y = tx + rnd.randrange(5, T - 7), ty + rnd.randrange(5, T - 7)
                c.rect(x, y, x + 2, y, SL[1]); c.rect(x + 1, y + 1, x + 3, y + 1, SL[1])
    # пятна масла
    for (ox, oy) in ((150, 260), (470, 300), (520, 180)):
        c.ell(ox - 9, oy - 4, ox + 9, oy + 4, hexc('2e3040')); c.ell(ox - 5, oy - 2, ox + 4, oy + 2, hexc('34364a'))
    # стена
    c.rect(0, 0, W - 1, WALL, hexc('2a2c38'))
    for x in range(0, W, 6):
        c.rect(x, 9, x + 2, WALL, SL[1]); c.rect(x, 9, x, WALL, SL[2]); c.rect(x + 2, 9, x + 2, WALL, SL[0])
    c.rect(0, 0, W - 1, 8, INK2); c.rect(0, 7, W - 1, 8, OR[1])
    c.rect(0, WALL - 3, W - 1, WALL + 3, INK2); c.rect(0, WALL - 2, W - 1, WALL - 1, OR[2]); c.rect(0, WALL, W - 1, WALL, OR[1])
    for x in range(40, W, 100):
        c.rect(x - 7, 9, x + 7, 12, INK2); c.rect(x - 6, 10, x + 6, 11, IR[2]); c.rect(x - 4, 13, x + 4, 13, hexc('fff0b0'))
    doors = []
    labels = ['STORY', 'MULTIPLAYER', 'DUELS', 'EVENT']
    accents = [GREENUI, [None, hexc('2a4a8a'), hexc('3a64b0'), hexc('5a86d0'), hexc('8ab0f0')], RED,
               [None, hexc('5a2a7a'), hexc('7a3aa4'), hexc('9a5ac8'), hexc('c08ae8')]]
    dw, gap = 112, 32
    x0 = (W - (4 * dw + 3 * gap)) // 2
    for i in range(4):
        x = x0 + i * (dw + gap); y = 22
        c.rect(x - 6, y - 6, x + dw + 5, WALL - 1, INK)
        c.rect(x - 5, y - 5, x + dw + 4, WALL - 1, OR[2])
        c.rect(x - 5, y - 5, x + dw + 4, y - 5, OR[4]); c.rect(x - 5, y - 5, x - 5, WALL - 1, OR[3])
        c.rect(x + dw + 4, y - 5, x + dw + 4, WALL - 1, OR[0])
        c.rect(x - 1, y - 1, x + dw, WALL - 1, INK)
        for yy in range(y, WALL - 1, 4):
            c.rect(x, yy, x + dw - 1, yy + 3, SL[2]); c.rect(x, yy, x + dw - 1, yy, SL[4]); c.rect(x, yy + 3, x + dw - 1, yy + 3, SL[0])
        c.rect(x + dw // 2 - 8, WALL - 7, x + dw // 2 + 8, WALL - 5, INK); c.rect(x + dw // 2 - 7, WALL - 6, x + dw // 2 + 7, WALL - 6, IR[3])
        sx, sy, sw, sh = x + 10, y + 7, dw - 20, 18
        c.rect(sx - 1, sy - 1, sx + sw, sy + sh, INK)
        ac = accents[i]
        c.rect(sx, sy, sx + sw - 1, sy + sh - 1, ac[2])
        c.rect(sx, sy, sx + sw - 1, sy, ac[4]); c.rect(sx, sy, sx, sy + sh - 1, ac[3])
        c.rect(sx, sy + sh - 1, sx + sw - 1, sy + sh - 1, ac[1]); c.rect(sx + sw - 1, sy, sx + sw - 1, sy + sh - 1, ac[1])
        for xx in range(x - 4, x + dw + 4, 8):
            c.poly([(xx, WALL + 4), (xx + 4, WALL + 4), (xx + 8, WALL + 8), (xx + 4, WALL + 8)], GO[3])
        c.rect(x - 4, WALL + 4, x + dw + 3, WALL + 4, INK2)
        doors.append({'label': labels[i], 'rect': [x, y, dw, WALL - y], 'sign': [sx, sy, sw, sh]})
    crate_pal = {'O': OR[3], 'o': OR[0], 'Y': OR[4], 'y': OR[2], 'k': OR[1]}
    for (cx, cy) in ((600, 250), (618, 250), (609, 235), (24, 350), (42, 350)):
        stamp(c, CRATE, crate_pal, cx, cy)
    c.im.save(os.path.join(A, 'maps', 'hangar.png'))
    json.dump({'doors': doors, 'spawn': [320, 230], 'floor_top': WALL + 12},
              open(os.path.join(A, 'maps', 'hangar.json'), 'w'))


# ---------------------------------------------------------------- декали и мелочи

def decals():
    # воронка от ядра 3 вида, пятно зомби-слизи 2 вида
    out = []
    rnd = random.Random(3)
    for k in range(3):
        c = Canvas(16, 10)
        c.ell(1, 1, 14, 8, (30, 26, 22, 150)); c.ell(4, 3, 11, 6, (20, 18, 16, 190))
        for _ in range(5):
            c.px(rnd.randrange(0, 16), rnd.randrange(0, 10), (40, 34, 28, 160))
        out.append(c)
    sheet(out).save(os.path.join(A, 'sprites', 'decal_crater.png'))
    out = []
    for k in range(2):
        c = Canvas(14, 8)
        for _ in range(9):
            x, y = rnd.randrange(2, 12), rnd.randrange(2, 6)
            c.ell(x - 2, y - 1, x + 2, y + 1, (70, 110, 40, 170))
        c.ell(4, 2, 9, 5, (50, 84, 30, 200))
        out.append(c)
    sheet(out).save(os.path.join(A, 'sprites', 'decal_goo.png'))


if __name__ == '__main__':
    # карта Beginning теперь из картинки: tools/map_from_image.py (старый генератор — art3_beginning.py)
    main_tower(); hangar(); decals()
    print('ok')
