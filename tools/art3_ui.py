## Рамки и кнопки интерфейса под графику карт: тёмное дерево, железные уголки, камень.
## Перезаписывает assets/ui/{panel,panel_inner,btn*,slot*}.png и рисует icon_gear.png.
## Запуск: python tools/art3_ui.py
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from px import Canvas, hexc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, 'assets', 'ui')

INK = hexc('1a1410')
W = [hexc('34200f'), hexc('54361d'), hexc('74492a'), hexc('946036'), hexc('b47c46'), hexc('d09a5e')]
IR = [hexc('26262c'), hexc('45454f'), hexc('6e6e7a'), hexc('a2a2ae'), hexc('d0d0d8')]
GRN = [hexc('1c4416'), hexc('2c6420'), hexc('428a32'), hexc('5eae46'), hexc('86cc62'), hexc('b2e88a')]
ST = [hexc('221e1a'), hexc('302b26'), hexc('3e3832'), hexc('544c44'), hexc('6e655a')]
GOLD = hexc('e8bc44')
FILL = hexc('2b221c', 246)
FILL_IN = hexc('1f1814', 250)


def cut_corners(c):
    for x, y in ((0, 0), (c.w - 1, 0), (0, c.h - 1), (c.w - 1, c.h - 1)):
        c.im.putpixel((x, y), (0, 0, 0, 0))


def panel():
    S, E = 24, 6
    c = Canvas(S, S)
    c.rect(0, 0, S - 1, S - 1, INK)
    c.rect(1, 1, S - 2, S - 2, W[2])
    # объём рамки: свет сверху-слева, тень снизу-справа
    c.rect(1, 1, S - 2, 1, W[4]); c.rect(1, 1, 1, S - 2, W[3])
    c.rect(1, S - 2, S - 2, S - 2, W[0]); c.rect(S - 2, 1, S - 2, S - 2, W[1])
    # волокна дерева вдоль сторон
    for x in range(3, S - 3, 3):
        c.px(x, 3, W[1]); c.px(x + 1, 3, W[1])
        c.px(x, S - 4, W[1])
    for y in range(4, S - 4, 3):
        c.px(3, y, W[1]); c.px(S - 4, y, W[1])
    # внутренняя тёмная кромка и заливка
    c.rect(E - 1, E - 1, S - E, S - E, INK)
    c.rect(E, E, S - E - 1, S - E - 1, FILL)
    c.rect(E, E, S - E - 1, E, hexc('3a2e25', 246))  # подсветка под верхней планкой
    # железные уголки с заклёпкой
    for (x, y) in ((1, 1), (S - 6, 1), (1, S - 6), (S - 6, S - 6)):
        c.rect(x, y, x + 4, y + 4, IR[1])
        c.rect(x, y, x + 4, y, IR[2]); c.rect(x, y, x, y + 4, IR[2])
        c.rect(x, y + 4, x + 4, y + 4, IR[0]); c.rect(x + 4, y, x + 4, y + 4, IR[0])
        c.px(x + 2, y + 2, IR[4]); c.px(x + 3, y + 3, IR[0])
    cut_corners(c)
    c.save(os.path.join(UI, 'panel.png'))


def panel_inner():
    S = 16
    c = Canvas(S, S)
    c.rect(0, 0, S - 1, S - 1, INK)
    c.rect(1, 1, S - 2, S - 2, FILL_IN)
    c.rect(1, 1, S - 2, 1, hexc('120e0b', 250)); c.rect(1, 1, 1, S - 2, hexc('120e0b', 250))
    c.rect(1, S - 2, S - 2, S - 2, W[1]); c.rect(S - 2, 2, S - 2, S - 2, W[1])
    cut_corners(c)
    c.save(os.path.join(UI, 'panel_inner.png'))


def button(name, R, pressed=False, dim=False):
    S = 16
    c = Canvas(S, S)
    c.rect(0, 0, S - 1, S - 1, INK)
    base = R[2]
    c.rect(1, 1, S - 2, S - 2, base)
    if not pressed:
        c.rect(1, 1, S - 2, 1, R[5 if len(R) > 5 else 4]); c.rect(1, 2, S - 2, 2, R[4] if len(R) > 4 else R[3])
        c.rect(1, 1, 1, S - 3, R[3])
        c.rect(1, S - 3, S - 2, S - 3, R[1]); c.rect(1, S - 2, S - 2, S - 2, R[0])
        c.rect(S - 2, 2, S - 2, S - 3, R[1])
    else:
        c.rect(1, 1, S - 2, 2, R[0]); c.rect(1, 1, 1, S - 2, R[1])
        c.rect(1, S - 2, S - 2, S - 2, R[3])
    # гвоздики
    for (x, y) in ((3, 4), (S - 4, 4), (3, S - 5), (S - 4, S - 5)):
        c.px(x, y, IR[3] if not dim else IR[2])
    cut_corners(c)
    c.save(os.path.join(UI, name + '.png'))


def slot(name, hover=False):
    S = 16
    c = Canvas(S, S)
    c.rect(0, 0, S - 1, S - 1, INK)
    c.rect(1, 1, S - 2, S - 2, ST[1])
    c.rect(1, 1, S - 2, 2, ST[0]); c.rect(1, 1, 2, S - 2, ST[0])
    c.rect(2, S - 2, S - 2, S - 2, ST[3]); c.rect(S - 2, 3, S - 2, S - 2, ST[3])
    c.px(6, 8, ST[2]); c.px(10, 5, ST[2]); c.px(9, 11, ST[2])
    if hover:
        c.rect(0, 0, S - 1, 0, GOLD); c.rect(0, S - 1, S - 1, S - 1, GOLD)
        c.rect(0, 0, 0, S - 1, GOLD); c.rect(S - 1, 0, S - 1, S - 1, GOLD)
    cut_corners(c)
    c.save(os.path.join(UI, name + '.png'))


def gear():
    import math
    S = 14
    c = Canvas(S, S)
    cx = cy = (S - 1) / 2
    for y in range(S):
        for x in range(S):
            dx, dy = x - cx, y - cy
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            tooth = math.cos(a * 8) > 0.35
            outer = 6.4 if tooth else 4.8
            if 2.0 < r <= outer:
                light = (-dx - dy) > 1.5
                c.px(x, y, IR[3] if light else (IR[2] if r < 4.2 else IR[1]))
    c.outline(INK)
    c.save(os.path.join(UI, 'icon_gear.png'))


if __name__ == '__main__':
    panel(); panel_inner()
    button('btn', W); button('btn_hover', W[1:] + [hexc('e8b478')]); button('btn_down', W, pressed=True)
    button('btn_off', ST + [ST[4]], dim=True)
    button('btn_green', GRN); button('btn_green_hover', GRN[1:] + [hexc('d4f4b0')])
    slot('slot'); slot('slot_hover', True)
    gear()
    print('ok')
