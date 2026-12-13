import os, sys, json, math, random; sys.path.insert(0, os.path.expanduser('~/ztd/tools'))
from px import *
from PIL import Image, ImageDraw

W, H = 960, 540
D = os.path.expanduser('~/ztd/assets/')

def tree(seed):
    r = random.Random(seed)
    c = Canvas(30, 38)
    c.rect(13, 24, 16, 36, hexc('6a4426')); c.px(13, 30, hexc('8a5c34'))
    g, gl, gd = hexc('3f8a3a'), hexc('5fae4a'), hexc('2c6a2e')
    c.ell(3, 4, 26, 27, g); c.ell(1, 12, 14, 26, g); c.ell(15, 10, 28, 25, g)
    c.shade_edges(gl, gd, g)
    for _ in range(14):
        x, y = r.randint(6, 22), r.randint(7, 22)
        if c.get(x, y)[3]: c.px(x, y, gl if r.random() < 0.5 else gd)
    c.outline(); return c

def bush(seed):
    r = random.Random(seed); c = Canvas(18, 12)
    g, gl, gd = hexc('4b9a3e'), hexc('6cbc54'), hexc('357a32')
    c.ell(1, 2, 10, 11, g); c.ell(7, 1, 16, 11, g); c.shade_edges(gl, gd, g)
    if r.random() < 0.5: c.px(5, 4, hexc('ff6a8a')); c.px(11, 3, hexc('ffd84a'))
    c.outline(); return c

def rockdeco(seed):
    c = Canvas(12, 9); s, sl, sd = hexc('8f9196'), hexc('b5b7bc'), hexc('63656b')
    c.ell(1, 1, 10, 8, s); c.shade_edges(sl, sd, s); c.outline(); return c

def beginning():
    rnd = random.Random(7)
    sx, sy = W / 1506.0, H / 873.0
    PATH = [(183, H + 30), (183, 165), (688, 165), (688, 478)]
    PW = 56
    im = Image.new('RGBA', (W, H)); px = im.load()
    G = [hexc('5c9e44'), hexc('64a84a'), hexc('6db150'), hexc('77bb57'), hexc('83c55f')]
    cx, cy = 450, 290
    # холм: светлее к центру, ступенями (пиксель-арт), шум 2x2
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            d = math.hypot((x - cx) / 520.0, (y - cy) / 330.0)
            lvl = 3 - d * 3.2 + rnd.uniform(-0.45, 0.45)
            i = max(0, min(4, int(round(lvl))))
            c = G[i]
            for dx in (0, 1):
                for dy in (0, 1): px[x+dx, y+dy] = c
    dr = ImageDraw.Draw(im)
    # травинки
    for _ in range(1400):
        x, y = rnd.randrange(W), rnd.randrange(2, H)
        dr.point([(x, y), (x, y-1)], fill=hexc('4a8a36') if rnd.random() < .5 else hexc('94d06a'))
    # тропа
    def band(width, color):
        for a, b in zip(PATH, PATH[1:]):
            dr.line([a, b], fill=color, width=width)
        for p in PATH:
            dr.rectangle([p[0]-width//2, p[1]-width//2, p[0]+width//2 - 1, p[1]+width//2 - 1], fill=color)
    band(PW + 6, hexc('4f7a36'))
    band(PW + 2, hexc('8a6a42'))
    band(PW - 2, hexc('b08a5a'))
    band(PW - 14, hexc('bd976a'))
    # камешки/пятна на тропе
    def on_path(x, y, pad=0):
        best = 1e9
        for a, b in zip(PATH, PATH[1:]):
            ax, ay = a; bx, by = b
            t = max(0, min(1, ((x-ax)*(bx-ax) + (y-ay)*(by-ay)) / ((bx-ax)**2 + (by-ay)**2)))
            best = min(best, math.hypot(x - (ax + t*(bx-ax)), y - (ay + t*(by-ay))))
        return best < PW/2 + pad
    for _ in range(500):
        x, y = rnd.randrange(W), rnd.randrange(H)
        if on_path(x, y, -6):
            c = rnd.choice([hexc('9a7650'), hexc('c9a678'), hexc('8a6a46')])
            dr.rectangle([x, y, x+1, y], fill=c)
    # цветы
    for _ in range(260):
        x, y = rnd.randrange(4, W-4), rnd.randrange(4, H-4)
        if not on_path(x, y, 8):
            c = rnd.choice([hexc('ffffff'), hexc('ffd84a'), hexc('ff7aa0'), hexc('b88cff')])
            dr.point([(x, y)], fill=c); dr.point([(x+1, y+1)], fill=hexc('3f7a30'))
    canvas = Canvas(W, H); canvas.im = im
    # деревья/кусты/камни (не на тропе, не у башни, по краям чаще)
    blockers = []
    placed = []
    def free(x, y, r):
        if on_path(x, y, r + 10): return False
        if math.hypot(x - 688, y - 478) < 70: return False
        if x < 70 and y > 330: return False   # место под UI
        return all(math.hypot(x-px_, y-py_) > r + pr for px_, py_, pr in placed)
    tries = 0
    while len([p for p in placed if p[2] == 14]) < 26 and tries < 4000:
        tries += 1
        edge = rnd.random() < 0.75
        x = rnd.choice([rnd.randrange(20, 120), rnd.randrange(840, 945)]) if edge and rnd.random() < .5 else rnd.randrange(20, 945)
        y = rnd.choice([rnd.randrange(20, 90), rnd.randrange(450, 530)]) if edge and rnd.random() < .5 else rnd.randrange(30, 530)
        if free(x, y, 14):
            placed.append((x, y, 14))
    for i, (x, y, r) in enumerate(sorted(placed, key=lambda p: p[1])):
        t = tree(i); canvas.paste(t, x - 15, y - 34); blockers.append([x, y - 4, 12])
    for i in range(30):
        x, y = rnd.randrange(20, 940), rnd.randrange(20, 530)
        if free(x, y, 8):
            b = bush(i) if i % 3 else rockdeco(i)
            canvas.paste(b, x - b.w//2, y - b.h//2); placed.append((x, y, 8)); blockers.append([x, y, 8])
    canvas.save(D + 'maps/beginning.png')
    json.dump({'path': PATH, 'path_width': PW, 'blockers': blockers, 'tower': [688, 478]},
              open(D + 'maps/beginning.json', 'w'))

def hangar():
    rnd = random.Random(3)
    c = Canvas(W, H)
    # пол: бетонные плиты
    floor, fl, fd = hexc('6e7078'), hexc('7a7c84'), hexc('5c5e66')
    c.rect(0, 0, W-1, H-1, floor)
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            if rnd.random() < 0.18: c.rect(x, y, x+1, y+1, fl if rnd.random() < .5 else fd)
    for x in range(0, W, 64): c.rect(x, 150, x, H-1, hexc('55575f'))
    for y in range(150, H, 64): c.rect(0, y, W-1, y, hexc('55575f'))
    # жёлтая разметка
    for x in range(40, W-40, 24): c.rect(x, 168, x+12, 170, hexc('d9b23a'))
    c.rect(380, 300, 580, 302, hexc('d9b23a')); c.rect(380, 420, 580, 422, hexc('d9b23a'))
    c.rect(380, 300, 382, 422, hexc('d9b23a')); c.rect(578, 300, 580, 422, hexc('d9b23a'))
    # стена с гофрой
    wall, wl, wd = hexc('7d8b99'), hexc('95a3b0'), hexc('5f6c78')
    c.rect(0, 0, W-1, 150, wall)
    for x in range(0, W, 6): c.rect(x, 0, x+1, 150, wl); c.rect(x+4, 0, x+4, 150, wd)
    c.rect(0, 146, W-1, 152, hexc('4a525c'))
    # балки и лампы
    c.rect(0, 0, W-1, 10, hexc('3c434c'))
    for x in range(60, W, 140):
        c.rect(x, 10, x+2, 24, hexc('3c434c')); c.rect(x-8, 24, x+10, 28, hexc('2c3238'))
        c.rect(x-6, 29, x+8, 30, hexc('fff2b0'))
    # гаражные двери: 4 штуки
    doors = []
    labels = ['STORY', 'MULTIPLAYER', 'DUELS', 'EVENT']
    colors = [hexc('3e9c4a'), hexc('3a78c4'), hexc('c4483a'), hexc('a050c8')]
    dw, gap = 170, 56
    x0 = (W - (4*dw + 3*gap)) // 2
    for i in range(4):
        x = x0 + i*(dw + gap); y = 40
        c.rect(x-6, y-8, x+dw+5, 150, hexc('3c434c'))
        c.rect(x, y, x+dw-1, 150, hexc('9aa4ae'))
        for yy in range(y, 150, 7):
            c.rect(x, yy, x+dw-1, yy, hexc('7b858f')); c.rect(x, yy+1, x+dw-1, yy+1, hexc('b6c0ca'))
        c.rect(x + dw//2 - 14, 140, x + dw//2 + 14, 143, hexc('4a525c'))  # ручка
        # табличка
        c.rect(x+10, y+14, x+dw-11, y+40, hexc('1e2228')); c.rect(x+12, y+16, x+dw-13, y+38, colors[i])
        # полоса предупреждения внизу
        for xx in range(x, x+dw, 12):
            c.poly([(xx, 150), (xx+6, 150), (xx+12, 156), (xx+6, 156)], hexc('d9b23a'))
        doors.append({'label': labels[i], 'rect': [x, y, dw, 116], 'sign': [x+12, y+16, dw-24, 22]})
    # ящики и бочки по углам
    def crate(cx_, cy_):
        k = Canvas(26, 24); wd_ = hexc('a87a44')
        k.rect(0, 0, 25, 23, wd_); k.shade_edges(hexc('c89a5e'), hexc('7a5530'), wd_)
        k.line([(2, 2), (23, 21)], hexc('7a5530'), 2); k.line([(23, 2), (2, 21)], hexc('7a5530'), 2); k.outline()
        c.paste(k, cx_, cy_)
    for (cx_, cy_) in ((30, 470), (58, 478), (40, 446), (880, 440), (906, 452)):
        crate(cx_, cy_)
    c.save(D + 'maps/hangar.png')
    json.dump({'doors': doors, 'spawn': [480, 360]}, open(D + 'maps/hangar.json', 'w'))

def player():
    frames = []
    for f in range(3):
        c = Canvas(18, 26)
        skin, hair, jacket, jl, jd, pants = hexc('f0c08a'), hexc('5a3a22'), hexc('3a78c4'), hexc('5a98e4'), hexc('2a58a0'), hexc('3a3f4a')
        a = [0, 2, -2][f]
        c.rect(5+a, 17, 7+a, 23, pants); c.rect(10-a, 17, 12-a, 23, pants)
        c.rect(4+a, 23, 7+a, 24, hexc('22242a')); c.rect(10-a, 23, 13-a, 24, hexc('22242a'))
        c.rect(4, 9, 13, 17, jacket); c.shade_edges(jl, jd, jacket)
        c.rect(5, 1, 12, 8, skin)
        c.rect(5, 0, 12, 2, hair); c.rect(5, 3, 5, 5, hair)
        c.px(10, 4, hexc('1e1e24')); c.rect(9, 6, 11, 6, hexc('c08060'))
        c.rect(13, 10, 14, 15, jacket); c.rect(3, 10, 4, 15, jacket)
        c.px(14, 16, skin); c.px(3, 16, skin)
        c.outline(); frames.append(c)
    sheet(frames).save(D + 'sprites/player.png')

def icons():
    def ic(): return Canvas(32, 32)
    out = {}
    c = ic(); c.poly([(9, 5), (27, 16), (9, 27)], hexc('6fd46a')); c.poly([(11, 9), (22, 16), (11, 23)], hexc('9cf08a')); c.outline(); out['play'] = c
    c = ic(); c.rect(5, 12, 26, 27, hexc('d9a62e')); c.shade_edges(hexc('f6d46a'), hexc('a8781c'), hexc('d9a62e'))
    c.rect(9, 5, 11, 12, hexc('8a5c2a')); c.rect(20, 5, 22, 12, hexc('8a5c2a')); c.rect(9, 5, 22, 6, hexc('8a5c2a'))
    c.rect(13, 17, 18, 20, hexc('fff2b0')); c.outline(); out['shop'] = c
    c = ic(); c.rect(5, 9, 26, 27, hexc('8a5c34')); c.shade_edges(hexc('b07a48'), hexc('6a4426'), hexc('8a5c34'))
    c.rect(5, 14, 26, 15, hexc('5a3a22')); c.rect(14, 12, 17, 18, hexc('d9a62e')); c.rect(9, 5, 22, 8, hexc('6a4426')); c.outline(); out['inventory'] = c
    c = ic(); c.rect(6, 4, 25, 28, hexc('a04040')); c.shade_edges(hexc('c86060'), hexc('702828'), hexc('a04040'))
    c.rect(9, 6, 23, 26, hexc('e8dcc0')); c.rect(12, 10, 20, 17, hexc('7fb24a')); c.px(14, 12, hexc('ff4040')); c.px(18, 12, hexc('ff4040'))
    c.rect(14, 15, 18, 15, hexc('3a1c1c')); c.rect(11, 20, 21, 20, hexc('8a8478')); c.rect(11, 23, 19, 23, hexc('8a8478')); c.outline(); out['index'] = c
    c = Canvas(14, 14); c.poly([(7, 1), (12, 6), (7, 12), (2, 6)], hexc('46d4e8')); c.poly([(7, 2), (9, 6), (7, 10), (4, 6)], hexc('a8f4ff')); c.outline(); out['crystal'] = c
    c = Canvas(14, 14); c.ell(1, 1, 12, 12, hexc('e8b83a')); c.ell(3, 3, 10, 10, hexc('f6d46a')); c.rect(6, 4, 7, 9, hexc('c8901c')); c.outline(); out['coin'] = c
    c = Canvas(14, 13); c.ell(1, 1, 6, 6, hexc('e0303a')); c.ell(6, 1, 11, 6, hexc('e0303a')); c.poly([(1, 5), (11, 5), (6, 11)], hexc('e0303a')); c.px(3, 3, hexc('ff9a9a')); c.outline(); out['heart'] = c
    c = Canvas(20, 22); c.rect(2, 9, 17, 20, hexc('d9a62e')); c.shade_edges(hexc('f6d46a'), hexc('a8781c'), hexc('d9a62e'))
    c.rect(5, 2, 6, 9, hexc('8a8a96')); c.rect(13, 2, 14, 9, hexc('8a8a96')); c.rect(5, 2, 14, 3, hexc('8a8a96')); c.rect(9, 12, 10, 17, hexc('6a4a1a')); c.outline(); out['lock'] = c
    c = ic(); c.rect(6, 5, 18, 27, hexc('6a4426')); c.rect(8, 7, 16, 25, hexc('2a2430')); c.poly([(16, 16), (26, 10), (26, 22)], hexc('e0303a')); c.rect(18, 14, 26, 18, hexc('e0303a')); c.outline(); out['exit'] = c
    for k, v in out.items(): v.save(D + 'ui/icon_%s.png' % k)

if __name__ == '__main__':
    beginning(); hangar(); player(); icons()
