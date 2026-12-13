## Зомби v2: пиксель-арт с нуля, 4 кадра ходьбы (наклон, качание рук, шаг), светотень, детали.
## Пишет assets/sprites/zombie_*.png (кадры в ряд, ноги внизу кадра).
## Запуск: python tools/zombies2.py
import os
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'sprites')
FRAMES = 4


def hx(h, a=255):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


INK = hx('16141c')


class C:
    def __init__(s, w, h):
        s.a = np.zeros((h, w, 4), np.uint8)
        s.w, s.h = w, h

    def px(s, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < s.w and 0 <= y < s.h and c is not None:
            s.a[y, x] = c

    def rect(s, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                s.px(x, y, c)

    def line(s, x0, y0, x1, y1, c):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            t = i / max(n, 1)
            s.px(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, c)

    def thick(s, x0, y0, x1, y1, w, c):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) * 2 + 1
        for i in range(n + 1):
            t = i / max(n, 1)
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            s.rect(round(x - (w - 1) / 2), round(y - (w - 1) / 2), round(x - (w - 1) / 2) + w - 1, round(y - (w - 1) / 2) + w - 1, c)

    def ell(s, cx, cy, rx, ry, c):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                if ((x - cx) / max(rx, 0.5)) ** 2 + ((y - cy) / max(ry, 0.5)) ** 2 <= 1.0:
                    s.px(x, y, c)

    def outline(s, c=INK):
        op = s.a[..., 3] > 0
        ring = ndimage.binary_dilation(op, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]]) & ~op
        s.a[ring] = c
        return s

    def img(s):
        return Image.fromarray(s.a)


def sheet(frames):
    w, h = frames[0].width, frames[0].height
    out = Image.new('RGBA', (w * len(frames), h))
    for i, f in enumerate(frames):
        out.alpha_composite(f, (i * w, 0))
    return out


# ------------------------------------------------------------- палитры

GREEN = dict(skin=[hx('3f6a2c'), hx('5a8f3a'), hx('7fb44c'), hx('a6d46a')], shirt=[hx('2c3550'), hx('3e4b72'), hx('5a6a98')],
             pants=[hx('241f2a'), hx('35303f'), hx('4a4458')], shoe=hx('2a1c14'), eye=hx('ff4a3a'), hair=hx('1e2418'),
             blood=hx('7a1c24'), bone=hx('e8e0c8'))
FAST = dict(skin=[hx('4a7a2a'), hx('6a9e3a'), hx('92c450'), hx('bce47a')], shirt=[hx('7a2e14'), hx('b04a1e'), hx('e0743a')],
            pants=[hx('2a2a3a'), hx('3c3c52'), hx('54546e')], shoe=hx('2a1c14'), eye=hx('ffd23a'), hair=hx('3a2a1a'),
            blood=hx('7a1c24'), bone=hx('e8e0c8'))
ROCK = dict(skin=[hx('4e4a46'), hx('6e6862'), hx('908a82'), hx('b4aea4')], shirt=[hx('3a2c1e'), hx('54402a'), hx('6e563a')],
            pants=[hx('2a2420'), hx('3c342e'), hx('504640')], shoe=hx('221a14'), eye=hx('7dff6a'), hair=hx('3a3632'),
            blood=hx('ff8a3a'), bone=hx('cfc6b4'), moss=[hx('3e6a2a'), hx('5e9238')])

# голова 11×10: S/s/l/h — кожа от тени к блику, H — волосы, w/r — глаз, m — рот, o — зубы, B — кровь/трещина
HEAD = [
    "...HHHH....",
    "..HHHsslh..",
    ".HSssslllh.",
    ".SSsBslwwl.",
    "SSSsssswrl.",
    "SSsSkslllll",
    ".SSssslmoml",
    ".SSSsslommm",
    "..SSSssSSs.",
    "....SSS....",
]
HEAD_FAST = [
    ".HHHHH.....",
    "HHHHsslh...",
    "HHSssslllh.",
    "H.SsBslwwl.",
    "HSSsssswrl.",
    ".SSSkslllll",
    ".SSssslmomo",
    "..SSsslommm",
    "...SSssSSs.",
    "....SSS....",
]
HEAD_ROCK = [
    "...hlll....",
    "..MlllslH..",
    ".gMssslllh.",
    ".SSsssswrl.",
    "SSBsssswrl.",
    "SSsBkslllll",
    ".SSssslmoml",
    ".SSSsslommm",
    "..SSSssSSs.",
    "....SSS....",
]

# шаг: (смещение передней ноги, задней ноги, подъём корпуса)
WALK = [(2, -2, 0), (0, 0, -1), (-2, 2, 0), (0, 0, -1)]


def legs(c, x, y, pal, phase, run=False, hang=False):
    """Ноги от бедра (x, y) вниз до земли (низ кадра)."""
    p = pal['pants']
    if hang:
        sw = [0, 1, 0, -1][phase]
        c.thick(x + 1, y, x + 2 + sw, y + 6, 2, p[0])
        c.thick(x + 4, y, x + 5 - sw, y + 7, 2, p[1])
        c.rect(x + 1 + sw, y + 7, x + 3 + sw, y + 7, pal['shoe'])
        c.rect(x + 4 - sw, y + 8, x + 6 - sw, y + 8, pal['shoe'])
        return
    gy = c.h - 1
    f, b, _ = WALK[phase]
    if run:
        f, b = f * 2, b * 2
    # задняя нога темнее
    c.thick(x + 1, y, x + 1 + b, gy - 1, 2, p[0])
    c.rect(x + b, gy, x + b + 2, gy, pal['shoe'])
    c.thick(x + 4, y, x + 4 + f, gy - 1, 3, p[1])
    c.px(x + 5 + f, y + 2, p[2])
    c.px(x + 5 + f, y + 3, p[2])
    c.rect(x + 3 + f, gy, x + 6 + f, gy, pal['shoe'])
    c.px(x + 6 + f, gy - 1, pal['shoe'])
    # рваная штанина
    c.px(x + 3 + f, gy - 2, p[0])


def zombie(pal, phase, kind='basic', hang=False):
    W, H = 24, 28
    c = C(W, H)
    s = pal['skin']
    sh = pal['shirt']
    _, _, bob = WALK[phase]
    run = kind == 'fast'
    lean = 2 if run else 0
    hip_y = 18 + bob
    # ноги
    legs(c, 7, hip_y, pal, phase, run=run, hang=hang)
    # заднее плечо и рука (темнее, вытянута вперёд, качается)
    sway = [0, 1, 0, -1][phase]
    if run:
        c.thick(10 + lean, 12 + bob, 6 + lean, 16 + bob - sway, 2, s[0])  # рука назад при беге
        c.rect(5 + lean, 16 + bob - sway, 6 + lean, 17 + bob - sway, s[1])
    else:
        c.thick(11, 12 + bob, 19, 13 + bob + sway, 2, s[0])
        c.rect(19, 12 + bob + sway, 21, 13 + bob + sway, s[1])
    # туловище (рубаха) — наклон вперёд
    for y in range(11 + bob, hip_y + 1):
        k = (hip_y - y) / 8.0
        off = round(lean * k)
        c.rect(7 + off, y, 14 + off, y, sh[1])
        c.px(7 + off, y, sh[0])
        c.px(8 + off, y, sh[0])
        c.px(14 + off, y, sh[2])
    # рваный низ рубахи, дыра с рёбрами
    for x in (8, 10, 13):
        c.px(x + 0, hip_y + 1, sh[1])
    c.px(9, hip_y + 1, None)
    hx0 = 10 + round(lean * 0.4)
    c.rect(hx0, 14 + bob, hx0 + 2, 16 + bob, s[1])
    c.px(hx0, 14 + bob, pal['bone']); c.px(hx0 + 2, 15 + bob, pal['bone']); c.px(hx0 + 1, 16 + bob, s[0])
    # пятна крови
    c.px(12 + lean, 12 + bob, pal['blood']); c.px(13 + lean, 13 + bob, pal['blood'])
    # шея
    c.rect(11 + lean, 9 + bob, 12 + lean, 10 + bob, s[0])
    # голова по пиксельной схеме (смотрит вправо, чуть опущена)
    hx_, hy = 9 + lean, 1 + bob
    head = HEAD_ROCK if kind == 'rock' else (HEAD_FAST if run else HEAD)
    cmap = {'S': s[0], 's': s[1], 'l': s[2], 'h': s[3], 'H': pal['hair'], 'w': hx('f4f0d8'), 'r': pal['eye'],
            'm': hx('2a0e12'), 'o': pal['bone'], 'B': pal['blood'], 'k': INK, 'M': pal.get('moss', [s[0], s[1]])[1],
            'g': pal.get('moss', [s[0], s[0]])[0]}
    for y, row in enumerate(head):
        for x, ch in enumerate(row):
            if ch != '.':
                c.px(hx_ + x, hy + y, cmap[ch])
    # переднее плечо и рука (светлее)
    if run:
        c.thick(11 + lean, 12 + bob, 17 + lean, 15 + bob + sway, 2, s[1])
        c.rect(17 + lean, 14 + bob + sway, 19 + lean, 16 + bob + sway, s[2])
        c.px(19 + lean, 14 + bob + sway, s[3])
    else:
        c.rect(12, 11 + bob, 14, 13 + bob, sh[2])  # рукав
        c.thick(14, 12 + bob, 20, 12 + bob - sway, 2, s[2])
        c.px(16, 12 + bob, s[3]); c.px(18, 12 + bob - sway, s[3])
        # пальцы
        c.px(21, 11 + bob - sway, s[2]); c.px(22, 12 + bob - sway, s[1]); c.px(21, 13 + bob - sway, s[1])
    if kind == 'rock':
        # каменные пластины на плечах и груди
        c.rect(8, 11 + bob, 11, 12 + bob, s[2]); c.px(9, 10 + bob, s[3]); c.px(8, 12 + bob, s[0])
        c.rect(10, 16 + bob, 12, 17 + bob, s[1]); c.px(11, 16 + bob, s[3])
        c.px(9, 14 + bob, pal['moss'][0]); c.px(13, 18 + bob, pal['moss'][1])
    c.outline()
    return c.img()


GOLEM = dict(st=[hx('3e3a38'), hx('5a5450'), hx('7a736c'), hx('9e968c'), hx('c2baae')], moss=[hx('2e5a24'), hx('4a8432'), hx('6eb048')],
             glow=[hx('2a8a3a'), hx('5ae06a'), hx('c8ffb0')])


def golem(phase):
    W, H = 34, 32
    c = C(W, H)
    st, mo, gl = GOLEM['st'], GOLEM['moss'], GOLEM['glow']
    lift = [(0, 0), (2, 0), (0, 0), (0, 2)][phase]  # подъём передней / задней ноги
    bob = [0, -1, 0, -1][phase]
    sw = [0, 1, 0, -1][phase]
    gy = H - 1

    def boulder(x0, y0, x1, y1, base):
        """Камень со светом сверху-слева: светлый верх, тёмный низ и правый край."""
        c.rect(x0 + 1, y0, x1 - 1, y1, st[base])
        c.rect(x0, y0 + 1, x1, y1 - 1, st[base])
        c.rect(x0 + 1, y0, x1 - 2, y0, st[base + 1])
        c.rect(x0, y0 + 1, x0, y1 - 2, st[base + 1])
        c.rect(x0 + 1, y1, x1 - 1, y1, st[base - 1])
        c.rect(x1, y0 + 2, x1, y1 - 1, st[base - 1])

    # ноги
    boulder(10, 22 + bob, 15, gy - lift[1], 1)
    boulder(19, 22 + bob, 24, gy - lift[0], 2)
    # задняя рука и кулак
    boulder(3, 10 + bob, 9, 18 + bob, 1)
    boulder(2, 18 + bob + sw, 9, 24 + bob + sw, 1)
    # туловище
    boulder(8, 7 + bob, 26, 23 + bob, 2)
    boulder(11, 9 + bob, 22, 17 + bob, 3)
    # трещины и светящееся ядро
    for (x, y) in ((16, 12), (17, 13), (17, 14), (18, 15), (16, 15), (15, 16), (19, 16)):
        c.px(x, y + bob, gl[1])
    c.px(17, 14 + bob, gl[2]); c.px(16, 13 + bob, gl[0]); c.px(18, 16 + bob, gl[0])
    c.line(12, 18 + bob, 14, 21 + bob, st[0]); c.line(23, 9 + bob, 24, 12 + bob, st[0]); c.px(10, 12 + bob, st[0])
    # мох по верху
    for x in range(9, 26):
        if (x * 7) % 5 < 3:
            c.px(x, 7 + bob, mo[1])
        if (x * 3) % 7 < 2:
            c.px(x, 8 + bob, mo[0])
    for (x, y) in ((10, 6), (13, 6), (14, 5), (21, 6), (24, 6)):
        c.px(x, y + bob, mo[2])
    # голова: вжата в плечи, светящиеся глаза под бровью
    boulder(17, 2 + bob, 26, 9 + bob, 3)
    c.rect(18, 4 + bob, 25, 4 + bob, st[1])
    c.rect(19, 5 + bob, 20, 5 + bob, gl[1]); c.rect(23, 5 + bob, 24, 5 + bob, gl[1])
    c.px(20, 5 + bob, gl[2]); c.px(24, 5 + bob, gl[2])
    c.rect(20, 7 + bob, 23, 7 + bob, st[0])
    c.px(18, 2 + bob, mo[1]); c.px(19, 2 + bob, mo[2]); c.px(20, 1 + bob, mo[1])
    # передняя рука и большой кулак
    boulder(25, 9 + bob, 31, 17 + bob, 2)
    boulder(25, 17 + bob - sw, 33, 24 + bob - sw, 3)
    c.line(27, 20 + bob - sw, 27, 22 + bob - sw, st[1]); c.line(30, 20 + bob - sw, 30, 22 + bob - sw, st[1])
    c.outline()
    return c.img()


BALLOON = [hx('a01c28'), hx('d8303a'), hx('f05a5a'), hx('ffd0c8')]


def flyer(pal, phase, kind='basic', balloons=1):
    body = zombie(pal, phase, kind, hang=True)
    W = 24 if balloons == 1 else 30
    H = 44
    c = C(W, H)
    img = Image.new('RGBA', (W, H))
    # шарики с ниткой, покачиваются
    sway = [0, 1, 0, -1][phase]
    bl = [(15 + sway, 6)] if balloons == 1 else [(9 + sway, 6), (21 - sway, 5)]
    hand = (W // 2 + 6 if balloons == 1 else 21, 16 + 12)
    for (bx, by) in bl:
        c.line(bx, by + 6, hand[0] - 1, hand[1] - 1, hx('e8e0c8'))
    for (bx, by) in bl:
        c.ell(bx, by, 4.6, 5.4, BALLOON[1])
        c.ell(bx + 0.8, by + 0.8, 3.4, 4.2, BALLOON[1])
        c.ell(bx - 1.6, by - 1.8, 1.6, 2.0, BALLOON[2])
        c.px(bx - 2, by - 3, BALLOON[3]); c.px(bx - 1, by - 3, BALLOON[3])
        for y in range(by - 2, by + 5):
            c.px(bx + 4, y, BALLOON[0])
        c.rect(bx, by + 5, bx + 1, by + 6, BALLOON[0])
        c.px(bx, by + 6, BALLOON[1])
    c.outline()
    img.alpha_composite(c.img())
    img.alpha_composite(body, ((W - 24) // 2 + (0 if balloons == 1 else 1), 16))
    return img


def build():
    out = {
        'zombie_green': sheet([zombie(GREEN, f) for f in range(FRAMES)]),
        'zombie_fast': sheet([zombie(FAST, f, 'fast') for f in range(FRAMES)]),
        'zombie_rock': sheet([zombie(ROCK, f, 'rock') for f in range(FRAMES)]),
        'zombie_golem': sheet([golem(f) for f in range(FRAMES)]),
        'zombie_green_fly': sheet([flyer(GREEN, f) for f in range(FRAMES)]),
        'zombie_rock_fly': sheet([flyer(ROCK, f, 'rock', 2) for f in range(FRAMES)]),
    }
    for k, v in out.items():
        v.save(os.path.join(OUT, k + '.png'))
    return out


if __name__ == '__main__':
    out = build()
    # превью
    W = sum(v.width for v in out.values()) + 10 * len(out)
    H = max(v.height for v in out.values())
    pv = Image.new('RGBA', (W, H), (96, 150, 70, 255))
    x = 0
    for v in out.values():
        pv.alpha_composite(v, (x, H - v.height)); x += v.width + 10
    pv.resize((W * 4, H * 4), Image.NEAREST).save('/tmp/zombies2.png')
    print('ok', {k: v.size for k, v in out.items()})
