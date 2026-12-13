import sys; sys.path.insert(0, '/sessions/' + __import__('os').environ.get('USER','') + '/ztd/tools')
import os; sys.path.insert(0, os.path.expanduser('~/ztd/tools'))
from px import *

GREEN = dict(skin=hexc('7fb24a'), light=hexc('a6d46a'), dark=hexc('557f2e'), shirt=hexc('5b6e8c'), shirt_l=hexc('7d90ad'), shirt_d=hexc('3f4d66'), pants=hexc('4a3b30'), eye=hexc('ff4040'))
FAST = dict(GREEN, skin=hexc('94c454'), light=hexc('bde27a'), dark=hexc('618c34'), shirt=hexc('c8662e'), shirt_l=hexc('e88a4c'), shirt_d=hexc('8e431c'), pants=hexc('2f3d52'))
ROCK = dict(skin=hexc('8a8478'), light=hexc('b0aa9c'), dark=hexc('5e594f'), shirt=hexc('6b5a44'), shirt_l=hexc('8a765a'), shirt_d=hexc('4a3d2e'), pants=hexc('3b342c'), eye=hexc('9cff5a'))

def zombie(p, frame, w=22, h=30, bulk=0, lean=0, dangling=False):
    c = Canvas(w + bulk*2, h + bulk)
    ox = 2 + bulk; top = 1
    # ноги
    if dangling:
        legs = [(ox+6, 0), (ox+10, 0)]
        sway = 1 if frame else 0
        for i, (lx, _) in enumerate(legs):
            c.rect(lx + (sway if i else -sway) // 1, top+19+bulk, lx+2, top+26+bulk, p['pants'])
    else:
        a = 2 if frame == 0 else -2
        c.rect(ox+5+a, top+19+bulk, ox+7+a, top+26+bulk, p['pants'])
        c.rect(ox+10-a, top+19+bulk, ox+12-a, top+26+bulk, p['pants'])
        c.rect(ox+4+a, top+26+bulk, ox+8+a, top+27+bulk, hexc('2a2420'))
        c.rect(ox+9-a, top+26+bulk, ox+13-a, top+27+bulk, hexc('2a2420'))
    # тело (рубашка) — рваный низ
    c.rect(ox+4-bulk+lean, top+9, ox+13+bulk+lean, top+19+bulk, p['shirt'])
    for i in range(0, 10+bulk*2, 3):
        c.px(ox+4-bulk+lean+i, top+19+bulk, (0,0,0,0)); c.px(ox+4-bulk+lean+i+1, top+19+bulk, p['shirt'])
    c.rect(ox+7+lean, top+12, ox+8+lean, top+14, p['skin'])  # дыра в рубашке
    # голова
    hx = ox+5+lean*2
    c.rect(hx, top, hx+8+bulk, top+8, p['skin'])
    c.px(hx, top, (0,0,0,0)); c.px(hx+8+bulk, top, (0,0,0,0))
    # руки вперёд (вытянуты)
    arm_y = top+10 + (1 if frame else 0)
    c.rect(ox+12+bulk+lean, arm_y, ox+18+bulk+lean, arm_y+2, p['skin'])
    c.rect(ox+11+bulk+lean, arm_y+3, ox+16+bulk+lean, arm_y+4, p['skin'])
    c.shade_edges(p['light'], p['dark'], p['skin'])
    c.shade_edges(p['shirt_l'], p['shirt_d'], p['shirt'])
    # лицо
    c.px(hx+6+bulk, top+3, p['eye']); c.px(hx+7+bulk, top+3, p['eye'])
    c.px(hx+3+bulk, top+3, p['eye'])
    c.rect(hx+4+bulk, top+6, hx+7+bulk, top+6, hexc('3a1c1c'))
    c.px(hx+5+bulk, top+7, hexc('e8e0c8'))
    c.px(hx+2, top+1, p['dark']); c.px(hx+3, top+2, p['dark'])  # шрам/волосы
    c.rect(hx, top-0, hx+3, top, hexc('3a3328'))
    if bulk:
        # камни на плечах
        for (sx, sy) in ((ox+3-bulk, top+8), (ox+12+bulk, top+8)):
            c.rect(sx, sy, sx+3, sy+2, p['light']); c.px(sx+3, sy+2, p['dark'])
    c.outline()
    return c

def balloon(count=1):
    c = Canvas(14 + (count-1)*9, 22)
    for i in range(count):
        bx = 1 + i*9
        c.ell(bx, 0, bx+11, 12, hexc('e0303a'))
        c.ell(bx+2, 2, bx+5, 6, hexc('ff7a7a'))
        c.px(bx+3, 3, hexc('ffd0d0'))
        c.rect(bx+5, 13, bx+6, 13, hexc('a01822'))
        c.line([(bx+6, 14), (7 + (count-1)*4, 21)], hexc('dcd6c8'))
    return c

def flying(p, frame, count=1, bulk=0):
    z = zombie(p, frame, bulk=bulk, dangling=True)
    b = balloon(count)
    w = max(z.w, b.w) + 2
    c = Canvas(w, z.h + 20)
    c.paste(b, (w - b.w)//2, (1 if frame else 0))
    c.paste(z, (w - z.w)//2, 20)
    # без внешнего контура для нитки; у шара контур:
    return c

def golem(frame):
    c = Canvas(44, 46)
    st, stl, std = hexc('7c766a'), hexc('a39c8c'), hexc('514c43')
    moss = hexc('6f9a3c')
    a = 2 if frame == 0 else -2
    # ноги-валуны
    c.rect(10+a, 34, 18+a, 44, st); c.rect(25-a, 34, 33-a, 44, st)
    # тело
    c.ell(6, 12, 37, 38, st)
    # голова
    c.rect(15, 2, 29, 14, st)
    # руки-глыбы вперёд
    c.ell(28, 16 + (1 if frame else 0), 42, 30 + (1 if frame else 0), st)
    c.ell(2, 18, 12, 32, st)
    c.shade_edges(stl, std, st)
    # трещины со светом
    glow = hexc('9cff5a')
    for pts in ([(14, 20), (18, 24), (16, 28)], [(24, 18), (22, 23), (26, 27)], [(33, 20), (36, 24)]):
        c.line(pts, std); 
    c.px(17, 24, glow); c.px(23, 22, glow); c.px(25, 26, glow)
    # мох
    for (mx, my) in ((8, 14), (9, 15), (20, 12), (21, 12), (30, 13), (12, 36), (27, 40)):
        c.px(mx, my, moss)
    # глаза
    c.rect(24, 6, 25, 7, glow); c.rect(19, 6, 20, 7, glow)
    c.rect(19, 10, 26, 10, std)
    c.outline()
    return c

def all_frames():
    out = {}
    out['zombie_green'] = sheet([zombie(GREEN, f) for f in (0, 1)])
    out['zombie_fast'] = sheet([zombie(FAST, f, lean=1) for f in (0, 1)])
    out['zombie_rock'] = sheet([zombie(ROCK, f, bulk=2) for f in (0, 1)])
    out['zombie_golem'] = sheet([golem(f) for f in (0, 1)])
    out['zombie_green_fly'] = sheet([flying(GREEN, f) for f in (0, 1)])
    out['zombie_rock_fly'] = sheet([flying(ROCK, f, count=2, bulk=2) for f in (0, 1)])
    return out

if __name__ == '__main__':
    d = os.path.expanduser('~/ztd/assets/sprites/')
    frames = all_frames()
    for k, v in frames.items():
        v.save(d + k + '.png')
    # превью
    prev = Canvas(400, 70); x = 4
    prev.rect(0, 0, 399, 69, hexc('5d9b45'))
    for k, v in frames.items():
        prev.paste(v, x, 68 - v.h); x += v.w + 6
    prev.save(os.path.expanduser('~/ztd_prev_z.png'), 4)
