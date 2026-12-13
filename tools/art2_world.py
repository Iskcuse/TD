## Карта Beginning, ангар-лобби, игрок — в стиле эталона.
import os, sys, json, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from px import Canvas, hexc
from style import *
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'assets')
W, H = 960, 540

TREE = [
    ".......LLLLLL.........",
    ".....LLlllllLL........",
    "....LlllllllllLg......",
    "...LllllLlllllllg.....",
    "..LlllllllllllLlgg....",
    "..LlllLllllllllllg....",
    ".LllllllllllllllggG...",
    ".LlllllllLllllllgggG..",
    ".llllllllllllllggggG..",
    ".lllLllllllllgggggggG.",
    "..lllllllllggggggggG..",
    "..gllllllgggggggggGG..",
    "...gglggggggggggGGG...",
    "....GGgggggggggGGG....",
    "......GGGGGGGGGG......",
    "........tTTtt.........",
    "........tTttt.........",
    "........tTttt.........",
    ".......ttTtttt........",
]
TREE_PAL = {'L': GR[4], 'l': GR[3], 'g': GR[2], 'G': GR[1], 't': OR[1], 'T': OR[2]}
BUSH = [
    "...LLLL..LLL...",
    ".LLllllLLlllL..",
    "Llllllllllllgg.",
    "lllllfllllllggG",
    "gglllllllgggggG",
    ".GGgggggggggGG.",
]
ROCK = [
    "...WWWw...",
    ".WWwwwwwq.",
    "Wwwwwwwqqq",
    "wwwwwwqqqq",
    ".qqqqqqqq.",
]
TUFT = ["l.l.l", ".lLl.", "..g.."]


def stamp(c, rows, pal, x, y, outline=True):
    s = ascii_sprite(rows, pal, outline)
    c.paste(s, int(x - s.w // 2), int(y - s.h))
    return s


def smooth_noise(seed, scale):
    rng = np.random.default_rng(seed)
    small = rng.random((H // scale + 2, W // scale + 2))
    im = Image.fromarray((small * 255).astype(np.uint8)).resize(((W // scale + 2) * scale, (H // scale + 2) * scale), Image.BICUBIC)
    im = im.filter(ImageFilter.GaussianBlur(scale / 3))
    return np.asarray(im)[:H, :W] / 255.0


def beginning():
    rnd = random.Random(11)
    PATH = [(183, H + 30), (183, 165), (688, 165), (688, 470)]
    PW = 56
    n1 = smooth_noise(1, 40); n2 = smooth_noise(2, 18)
    yy, xx = np.mgrid[0:H, 0:W]
    hill = 1.0 - np.clip(np.hypot((xx - 440) / 560.0, (yy - 300) / 340.0), 0, 1)
    v = hill * 0.85 + n1 * 0.15 + n2 * 0.05
    q = np.digitize(v, [0.22, 0.62])  # 0..2: край темнее, вершина холма светлее
    ramp = [GR[1], GR[2], GR[3]]
    arr = np.zeros((H, W, 4), np.uint8)
    for i, col in enumerate(ramp):
        arr[q == i] = col
    im = Image.fromarray(arr, 'RGBA')
    c = Canvas(W, H); c.im = im; c.d = ImageDraw.Draw(c.im)
    dr = c.d
    # тропа: тень, контур, обод, заливка, светлая середина
    def band(width, color, off=(0, 0)):
        for a, b in zip(PATH, PATH[1:]):
            dr.line([(a[0] + off[0], a[1] + off[1]), (b[0] + off[0], b[1] + off[1])], fill=color, width=width)
        for p in PATH:
            dr.rectangle([p[0] + off[0] - width // 2, p[1] + off[1] - width // 2, p[0] + off[0] + width // 2 - 1, p[1] + off[1] + width // 2 - 1], fill=color)
    band(PW + 4, GR[0], (0, 3))
    band(PW + 2, INK2)
    band(PW, DI[1])
    band(PW - 4, DI[3])
    band(PW - 18, DI[4])

    def dist_path(x, y):
        best = 1e9
        for a, b in zip(PATH, PATH[1:]):
            ax, ay = a; bx, by = b
            t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
            best = min(best, math.hypot(x - (ax + t * (bx - ax)), y - (ay + t * (by - ay))))
        return best
    # камешки на тропе
    for _ in range(140):
        x, y = rnd.randrange(W), rnd.randrange(H)
        if dist_path(x, y) < PW / 2 - 8:
            c.px(x, y, DI[2]); c.px(x + 1, y, DI[2]); c.px(x, y - 1, DI[4])
    # травяные пучки и цветы
    tuft_pal = {'l': GR[4], 'L': GR[4], 'g': GR[1]}
    for _ in range(420):
        x, y = rnd.randrange(6, W - 6), rnd.randrange(8, H - 2)
        if dist_path(x, y) > PW / 2 + 6:
            stamp(c, TUFT, tuft_pal, x, y, outline=False)
    for _ in range(140):
        x, y = rnd.randrange(6, W - 6), rnd.randrange(6, H - 6)
        if dist_path(x, y) > PW / 2 + 6:
            col = rnd.choice([WHITE, GO[4], RED[3], hexc('b48cf0')])
            c.px(x, y, col); c.px(x + 1, y, col); c.px(x, y + 1, col); c.px(x + 1, y + 1, GO[2] if col != GO[4] else OR[3])
    # деревья/кусты/камни
    blockers = []; placed = []
    def free(x, y, r):
        if dist_path(x, y) < r + PW / 2 + 10: return False
        if math.hypot(x - 688, y - 470) < 70: return False
        if 300 < x < 660 and y > 460: return False
        if x > 730 and y > 470: return False
        if y < 60: return False
        return all(math.hypot(x - a, y - b) > r + pr for a, b, pr in placed)
    tries = 0
    while len(placed) < 22 and tries < 5000:
        tries += 1
        x = rnd.choice([rnd.randrange(20, 140), rnd.randrange(800, 945), rnd.randrange(20, 945)])
        y = rnd.randrange(70, 530)
        if free(x, y, 16): placed.append((x, y, 16))
    things = sorted([(x, y, 'tree') for x, y, r in placed], key=lambda t: t[1])
    for _ in range(40):
        x, y = rnd.randrange(20, 940), rnd.randrange(70, 530)
        if free(x, y, 9):
            placed.append((x, y, 9)); things.append((x, y, rnd.choice(['bush', 'bush', 'rock'])))
    things.sort(key=lambda t: t[1])
    for x, y, kind in things:
        # тень
        dr.ellipse([x - 10, y - 3, x + 10, y + 3], fill=GR[0])
        if kind == 'tree':
            stamp(c, TREE, TREE_PAL, x, y + 1); blockers.append([x, y - 4, 13])
        elif kind == 'bush':
            stamp(c, BUSH, {'L': GR[4], 'l': GR[3], 'g': GR[2], 'G': GR[1], 'f': RED[3]}, x, y + 1); blockers.append([x, y - 2, 9])
        else:
            stamp(c, ROCK, {'W': SL[4], 'w': SL[3], 'q': SL[1]}, x, y + 1); blockers.append([x, y - 2, 8])
    c.im.save(os.path.join(A, 'maps', 'beginning.png'))
    json.dump({'path': PATH, 'path_width': PW, 'blockers': blockers, 'tower': [688, 470]},
              open(os.path.join(A, 'maps', 'beginning.json'), 'w'))


CRATE = [
    "OOOOOOOOOOOOOOOO",
    "OYYYYYYYYYYYYYYo",
    "OYkkkkkkkkkkkkyo",
    "OYkoYyyyyyyYokyo",
    "OYkyoYyyyyYoykyo",
    "OYkyyoYyyYoyykyo",
    "OYkyyyoYYoyyykyo",
    "OYkyyyyooyyyykyo",
    "OYkyyyoYYoyyykyo",
    "OYkyyoYyyYoyykyo",
    "OYkyoYyyyyYoykyo",
    "OYkoYyyyyyyYokyo",
    "OYkkkkkkkkkkkkyo",
    "Oyyyyyyyyyyyyyyo",
    "oooooooooooooooo",
]


def hangar():
    rnd = random.Random(5)
    c = Canvas(W, H)
    # пол: плиты 40×40
    c.rect(0, 0, W - 1, H - 1, SL[1])
    T = 40
    for ty in range(150, H, T):
        for tx in range(0, W, T):
            shade = SL[2] if (tx // T + ty // T) % 2 == 0 else hexc('42465a')
            c.rect(tx + 1, ty + 1, tx + T - 2, ty + T - 2, shade)
            c.rect(tx + 1, ty + 1, tx + T - 2, ty + 1, SL[3])
            c.rect(tx + 1, ty + 1, tx + 1, ty + T - 2, SL[3])
            c.rect(tx + 1, ty + T - 2, tx + T - 2, ty + T - 2, SL[0])
            c.rect(tx + T - 2, ty + 1, tx + T - 2, ty + T - 2, SL[0])
            c.rect(tx, ty, tx + T - 1, ty, INK2); c.rect(tx, ty, tx, ty + T - 1, INK2)
            if rnd.random() < 0.25:
                x, y = tx + rnd.randrange(6, T - 8), ty + rnd.randrange(6, T - 8)
                c.rect(x, y, x + 2, y, SL[1]); c.rect(x + 1, y + 1, x + 3, y + 1, SL[1])
    # стена
    c.rect(0, 0, W - 1, 146, hexc('2a2c38'))
    for x in range(0, W, 8):
        c.rect(x, 12, x + 3, 146, SL[1]); c.rect(x, 12, x, 146, SL[2]); c.rect(x + 3, 12, x + 3, 146, SL[0])
    c.rect(0, 0, W - 1, 11, INK2); c.rect(0, 10, W - 1, 11, OR[1])
    c.rect(0, 142, W - 1, 149, INK2); c.rect(0, 143, W - 1, 144, OR[2]); c.rect(0, 145, W - 1, 145, OR[1])
    # лампы
    for x in range(48, W, 128):
        c.rect(x - 9, 12, x + 9, 17, INK2); c.rect(x - 8, 13, x + 8, 15, IR[2]); c.rect(x - 6, 17, x + 6, 18, hexc('fff0b0'))
    # двери
    doors = []
    labels = ['STORY', 'MULTIPLAYER', 'DUELS', 'EVENT']
    accents = [GREENUI, [None, hexc('2a4a8a'), hexc('3a64b0'), hexc('5a86d0'), hexc('8ab0f0')], RED, [None, hexc('5a2a7a'), hexc('7a3aa4'), hexc('9a5ac8'), hexc('c08ae8')]]
    dw, gap = 176, 48
    x0 = (W - (4 * dw + 3 * gap)) // 2
    for i in range(4):
        x = x0 + i * (dw + gap); y = 34
        # рама — оранжевые балки
        c.rect(x - 8, y - 8, x + dw + 7, 145, INK)
        c.rect(x - 7, y - 7, x + dw + 6, 145, OR[2])
        c.rect(x - 7, y - 7, x + dw + 6, y - 6, OR[4]); c.rect(x - 7, y - 7, x - 6, 145, OR[3])
        c.rect(x + dw + 5, y - 7, x + dw + 6, 145, OR[0])
        c.rect(x - 1, y - 1, x + dw, 145, INK)
        # жалюзи
        for yy in range(y, 145, 6):
            c.rect(x, yy, x + dw - 1, yy + 5, SL[2])
            c.rect(x, yy, x + dw - 1, yy, SL[4]); c.rect(x, yy + 1, x + dw - 1, yy + 1, SL[3])
            c.rect(x, yy + 5, x + dw - 1, yy + 5, SL[0])
        c.rect(x + dw // 2 - 12, 136, x + dw // 2 + 12, 139, INK); c.rect(x + dw // 2 - 11, 137, x + dw // 2 + 11, 137, IR[3])
        # табличка
        sx, sy, sw, sh = x + 14, y + 10, dw - 28, 28
        c.rect(sx - 2, sy - 2, sx + sw + 1, sy + sh + 1, INK)
        ac = accents[i]
        c.rect(sx, sy, sx + sw - 1, sy + sh - 1, ac[2])
        c.rect(sx, sy, sx + sw - 1, sy, ac[4]); c.rect(sx, sy, sx, sy + sh - 1, ac[3])
        c.rect(sx, sy + sh - 1, sx + sw - 1, sy + sh - 1, ac[1]); c.rect(sx + sw - 1, sy, sx + sw - 1, sy + sh - 1, ac[1])
        for (bx, by) in ((sx + 3, sy + 3), (sx + sw - 4, sy + 3), (sx + 3, sy + sh - 4), (sx + sw - 4, sy + sh - 4)):
            c.px(bx, by, INK2)
        # жёлто-чёрная полоса на полу перед дверью
        for xx in range(x - 6, x + dw + 6, 10):
            c.poly([(xx, 150), (xx + 5, 150), (xx + 10, 156), (xx + 5, 156)], GO[3])
        c.rect(x - 6, 150, x + dw + 5, 150, INK2)
        doors.append({'label': labels[i], 'rect': [x, y, dw, 111], 'sign': [sx, sy, sw, sh]})
    # ящики
    crate_pal = {'O': OR[3], 'o': OR[0], 'Y': OR[4], 'y': OR[2], 'k': OR[1]}
    for (cx, cy) in ((34, 500), (52, 500), (43, 485), (896, 500), (916, 500), (906, 485)):
        stamp(c, CRATE, crate_pal, cx, cy)
    c.im.save(os.path.join(A, 'maps', 'hangar.png'))
    json.dump({'doors': doors, 'spawn': [480, 360]}, open(os.path.join(A, 'maps', 'hangar.json'), 'w'))


PLAYER = [
    "....hhhhh.....",
    "...hhhhhhh....",
    "...hSSSSsh....",
    "...SSSsssk....",
    "...SssssEs....",
    "...zssssss....",
    "....zzzzz.....",
    "..OOOOOOOOo...",
    ".OOYYooYYOOo..",
    ".OYyoooyyyOo..",
    ".OyyoWoyyyOo..",
    ".syyoooyyyos..",
    ".syyyyyyyyos..",
    "..kkkkkkkkk...",
]
P_LEGS = [
    ["..ppp..ppP....", "..ppP..ppP....", "..ppP..ppP....", "..bbb..bbbb...", ],
    ["..ppP...ppP...", ".ppP.....ppP..", ".ppP.....ppP..", ".bbb.....bbbb.", ],
    ["...ppP.ppP....", "...ppPppP.....", "....pppP......", "...bbbbbb.....", ],
]


def player():
    pal = {'h': hexc('3a2414'), 'S': hexc('f4c890'), 's': hexc('e0a870'), 'z': hexc('b8805a'), 'k': INK2, 'E': INK,
           'O': OR[3], 'o': OR[1], 'Y': OR[4], 'y': OR[2], 'W': WHITE, 'p': SL[2], 'P': SL[1], 'b': INK2}
    frames = [ascii_sprite(PLAYER + legs, pal) for legs in P_LEGS]
    from px import sheet
    sheet(frames).save(os.path.join(A, 'sprites', 'player.png'))


if __name__ == '__main__':
    beginning(); hangar(); player()
