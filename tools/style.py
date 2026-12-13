## Палитра и правила стиля (сняты с эталонных Пушки и Зенитки):
## 1px чёрно-фиолетовый контур, 3–4 тона на материал, свет сверху-слева, крупный пиксель без шума.
import os, sys; sys.path.insert(0, os.path.dirname(__file__))
from px import hexc, Canvas

INK = hexc('1a1a22')
INK2 = hexc('24242e')
# сланец/камень (основания башен)
SL = [hexc('2e3040'), hexc('3c3f4c'), hexc('464a5a'), hexc('5e6276'), hexc('767a8e')]
# чугун (стволы)
IR = [hexc('26262e'), hexc('3a3a44'), hexc('4e4e58'), hexc('686872'), hexc('86868e')]
# ржаво-оранжевый (дерево/медь)
OR = [hexc('6a3010'), hexc('8a4218'), hexc('b25e28'), hexc('d07830'), hexc('e89442')]
# золото (3-й уровень)
GO = [hexc('6a4a10'), hexc('9a6e18'), hexc('c8962a'), hexc('e8bc44'), hexc('f8de7a')]
# сталь с синевой (2-й уровень)
ST = [hexc('28344a'), hexc('34445e'), hexc('445a7a'), hexc('5e7898'), hexc('86a0bc')]
# зомби-кожа
ZG = [hexc('2e4a24'), hexc('46682e'), hexc('5e863a'), hexc('7aa64a'), hexc('9cc462')]
ZR = [hexc('3a3630'), hexc('524c44'), hexc('6a645a'), hexc('878070'), hexc('a49c8a')]
# трава
GR = [hexc('2c5a2a'), hexc('3a7034'), hexc('4a843e'), hexc('5c9a48'), hexc('74b058')]
# земля тропы
DI = [hexc('4a3020'), hexc('6a4a30'), hexc('8a6440'), hexc('a67e52'), hexc('bf9866')]
RED = [hexc('5a1418'), hexc('8a2024'), hexc('c0303a'), hexc('e05a5a'), hexc('f8a0a0')]
CY = [hexc('164a5a'), hexc('2a7a8e'), hexc('3eb2c8'), hexc('6ad8e8'), hexc('b8f4fa')]
GREENUI = [hexc('1e4a24'), hexc('2e6a30'), hexc('46943e'), hexc('6abe52'), hexc('a2e080')]
WHITE = hexc('ece4d0')


def ascii_sprite(rows, pal, outline=True):
    """rows — строки одинаковой длины; символы — ключи pal, '.' — прозрачный."""
    h = len(rows); w = max(len(r) for r in rows)
    pad = 1 if outline else 0
    c = Canvas(w + pad * 2, h + pad * 2)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.' and ch != ' ':
                c.px(x + pad, y + pad, pal[ch])
    if outline:
        c.outline(INK)
    return c


def recolor(canvas, mapping):
    """Заменяет цвета (по близости) из одной рампы в другую."""
    out = Canvas(canvas.w, canvas.h)
    src = canvas.im.load(); dst = out.im.load()
    pairs = []
    for a, b in mapping:
        for ca, cb in zip(a, b): pairs.append((ca, cb))
    for y in range(canvas.h):
        for x in range(canvas.w):
            p = src[x, y]
            if p[3] == 0: continue
            best = None
            for ca, cb in pairs:
                d = sum(abs(p[i] - ca[i]) for i in range(3))
                if best is None or d < best[0]: best = (d, cb)
            dst[x, y] = best[1] if best and best[0] < 40 else p
    return out
