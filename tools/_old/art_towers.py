import os, sys; sys.path.insert(0, os.path.expanduser('~/ztd/tools'))
from px import *

WOOD, WOODL, WOODD = hexc('9a6a3c'), hexc('c08a52'), hexc('6a4426')
STONE, STONEL, STONED = hexc('8d8d96'), hexc('b4b4bc'), hexc('5f5f6a')
STEEL, STEELL, STEELD = hexc('5d6b7a'), hexc('8495a6'), hexc('3c4652')
IRON, IRONL, IROND = hexc('3d3f48'), hexc('6a6e7c'), hexc('25262c')
GOLD, GOLDL = hexc('d9a62e'), hexc('f6d46a')
OLIVE, OLIVEL, OLIVED = hexc('6b7a3a'), hexc('94a656'), hexc('4a5528')

def base(c, lvl, cx, bottom, w=26):
    mat = [(WOOD, WOODL, WOODD), (STONE, STONEL, STONED), (STEEL, STEELL, STEELD)][lvl]
    x0, x1 = cx - w//2, cx + w//2
    c.rect(x0, bottom-9, x1, bottom, mat[0])
    c.rect(x0+2, bottom-12, x1-2, bottom-9, mat[0])
    c.shade_edges(mat[1], mat[2], mat[0])
    # доски / кладка
    for x in range(x0+4, x1-1, 6):
        c.line([(x, bottom-8), (x, bottom-1)], mat[2])
    c.line([(x0+1, bottom-5), (x1-1, bottom-5)], mat[2])
    if lvl == 2:
        c.line([(x0+1, bottom-10), (x1-1, bottom-10)], GOLD)
        c.px(x0+2, bottom-3, GOLDL); c.px(x1-2, bottom-3, GOLDL)

def cannon(lvl):
    c = Canvas(40, 40)
    base(c, lvl, 18, 38)
    # лафет
    c.rect(10, 18, 24, 26, WOODD if lvl == 0 else IROND)
    # ствол(ы)
    n = 2 if lvl == 2 else 1
    for i in range(n):
        y = 13 - i*5 + (2 if n == 2 else 0)
        L = 14 + lvl*3
        c.rect(12, y, 12+L, y+5, IRON)
        c.rect(12+L-2, y-1, 12+L+1, y+6, IRON)  # дуло-раструб
        c.rect(12, y+1, 12+L, y+1, IRONL)
        c.rect(12, y+5, 12+L, y+5, IROND)
        c.px(12+L+1, y+2, IROND); c.px(12+L+1, y+3, IROND)
        if lvl >= 1:
            c.rect(16, y, 17, y+5, GOLD if lvl == 2 else STEELL)
    # колесо
    c.ell(7, 20, 17, 30, WOODD if lvl == 0 else IROND)
    c.ell(9, 22, 15, 28, WOOD if lvl == 0 else STEEL)
    c.px(12, 25, IROND)
    c.outline()
    return c

def aa(lvl):
    c = Canvas(40, 42)
    base(c, lvl, 19, 40)
    # поворотная платформа
    c.rect(11, 22, 27, 28, OLIVED)
    c.rect(13, 18, 25, 23, OLIVE)
    c.shade_edges(OLIVEL, OLIVED, OLIVE)
    # стволы вверх-вправо
    pairs = [1, 2, 2][lvl]
    for i in range(pairs):
        off = i * 4
        L = 13 + lvl * 2
        c.line([(18+off, 19), (18+off+L, 19-L)], IRON, 3)
        c.line([(18+off, 18), (18+off+L, 18-L)], IRONL, 1)
        c.rect(18+off+L-1, 18-L-1, 18+off+L+1, 18-L+1, IROND)
    if lvl == 2:
        # радар
        c.ell(4, 6, 12, 14, STEELL); c.ell(6, 8, 10, 12, STEEL)
        c.line([(8, 14), (12, 20)], STEELD, 2)
        c.px(8, 10, hexc('7affd0'))
    # кабина-щиток
    c.rect(12, 20, 20, 25, OLIVED)
    c.px(14, 21, hexc('9fd6ff')); c.px(15, 21, hexc('9fd6ff'))
    c.outline()
    return c

def main_tower():
    c = Canvas(56, 84)
    st, stl, std = hexc('a39f94'), hexc('c9c4b6'), hexc('6e6a61')
    # основание
    c.rect(8, 50, 47, 82, st)
    c.rect(12, 24, 43, 50, st)
    # зубцы
    for x in range(8, 48, 8):
        c.rect(x, 44, x+4, 50, st)
    for x in range(10, 46, 7):
        c.rect(x, 18, x+4, 24, st)
    c.shade_edges(stl, std, st)
    # кладка
    for y in range(54, 82, 5):
        off = 0 if (y//5) % 2 else 4
        c.line([(9, y), (46, y)], std)
        for x in range(9+off, 46, 8): c.line([(x, y), (x, y+4)], std)
    for y in range(28, 50, 5):
        c.line([(13, y), (42, y)], std)
    # дверь
    c.rect(22, 66, 33, 82, hexc('5a3a22')); c.rect(22, 64, 33, 66, hexc('5a3a22'))
    c.line([(27, 66), (27, 82)], hexc('3a2414'))
    c.px(30, 74, GOLD)
    # окно со светом
    c.rect(24, 32, 31, 40, hexc('2a2430')); c.rect(25, 33, 30, 39, hexc('f6d46a'))
    c.line([(27, 33), (27, 39)], hexc('c89b3a'))
    # флаг
    c.line([(28, 2), (28, 18)], hexc('4a3b30'), 2)
    c.poly([(30, 2), (44, 5), (30, 9)], hexc('3e9c4a'))
    c.poly([(30, 3), (40, 5), (30, 7)], hexc('62c46e'))
    c.outline()
    return c

def cannonball():
    c = Canvas(7, 7); c.ell(1, 1, 5, 5, IRON); c.px(2, 2, IRONL); c.outline(); return c

def rocket():
    c = Canvas(11, 5)
    c.rect(1, 1, 7, 3, hexc('d8d8d8')); c.rect(8, 1, 9, 3, hexc('d23a3a')); c.px(9, 2, hexc('d23a3a'))
    c.px(1, 0, hexc('8a8a8a')); c.px(1, 4, hexc('8a8a8a')); c.outline(); return c

if __name__ == '__main__':
    d = os.path.expanduser('~/ztd/assets/sprites/')
    sheet([cannon(i) for i in range(3)]).save(d + 'tower_cannon.png')
    sheet([aa(i) for i in range(3)]).save(d + 'tower_aa.png')
    main_tower().save(d + 'main_tower.png')
    cannonball().save(d + 'shot_cannon.png')
    rocket().save(d + 'shot_aa.png')
    prev = Canvas(330, 90); prev.rect(0, 0, 329, 89, hexc('5d9b45')); x = 2
    for im in [cannon(i) for i in range(3)] + [aa(i) for i in range(3)] + [main_tower()]:
        prev.paste(im, x, 88 - im.h); x += im.w + 4
    prev.paste(cannonball(), 300, 10); prev.paste(rocket(), 312, 10)
    prev.save(os.path.expanduser('~/ztd_prev_t.png'), 4)
