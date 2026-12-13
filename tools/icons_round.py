## Иконки боя: серебро (валюта раунда — постройка и улучшение башен; не путать с золотыми монетами Магазина),
## «земля» и «воздух» (кого бьёт башня). Запуск: python tools/icons_round.py
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, 'assets', 'ui')
INK = (22, 20, 28, 255)


def hx(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def outline(im):
    a = np.asarray(im).copy()
    op = a[..., 3] > 0
    ring = ndimage.binary_dilation(op, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]]) & ~op
    a[ring] = INK
    return Image.fromarray(a)


def silver():
    """Серебряная восьмигранная монета с молотком (24×24, вдвое детальнее экрана)."""
    im = Image.new('RGBA', (24, 24))
    d = ImageDraw.Draw(im)
    oct_ = [(7, 1), (16, 1), (22, 7), (22, 16), (16, 22), (7, 22), (1, 16), (1, 7)]
    d.polygon(oct_, fill=hx('8e9cb4'))
    d.polygon([(7, 1), (16, 1), (22, 7), (22, 12), (1, 12), (1, 7)], fill=hx('b4c0d4'))
    d.polygon([(8, 3), (15, 3), (20, 8), (20, 15), (15, 20), (8, 20), (3, 15), (3, 8)], outline=hx('6a7890'))
    # молоток
    d.rectangle([7, 7, 15, 10], fill=hx('4e5a70'))
    d.rectangle([10, 10, 12, 17], fill=hx('7a5434'))
    d.rectangle([8, 8, 14, 8], fill=hx('e8eef8'))
    # блики
    d.point([(5, 6), (6, 5), (17, 4), (18, 5)], fill=hx('f4f8ff'))
    d.line([(4, 15), (7, 19)], fill=hx('6a7890'))
    return outline(im)


def ground():
    """Кусок земли с травой (12×12)."""
    rows = [
        "............",
        "..g.G..g....",
        ".gGGGgGGg.g.",
        "GGGgGGGGGGG.",
        "dDDdDDDDdDDd",
        "dDDDDsDDDDDd",
        "dDsDDDDDDsDd",
        ".dDDDDDsDDd.",
        "..dDDDDDDd..",
        "....dddd....",
        "............",
        "............",
    ]
    cm = {'g': hx('9ad45a'), 'G': hx('5aa03a'), 'd': hx('6a4428'), 'D': hx('9a6a3c'), 's': hx('c8b498')}
    return outline(from_rows(rows, cm))


def air():
    """Красный шарик на нитке (12×12) — как у летающих зомби."""
    rows = [
        "...RRRR.....",
        "..RrhRRR....",
        "..RhRRRRR...",
        "..RRRRRRd...",
        "..RRRRRRd...",
        "...RRRRd....",
        "....RRd.....",
        ".....d......",
        ".....w......",
        "......w.....",
        ".....w......",
        "............",
    ]
    cm = {'R': hx('d8303a'), 'r': hx('f05a5a'), 'h': hx('ffd0c8'), 'd': hx('a01c28'), 'w': hx('e8e0c8')}
    return outline(from_rows(rows, cm))


def from_rows(rows, cm):
    im = Image.new('RGBA', (len(rows[0]), len(rows)))
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in cm:
                im.putpixel((x, y), cm[ch])
    return im


if __name__ == '__main__':
    s = silver()
    s.save(os.path.join(UI, 'icon_silver.png'))
    s.resize((48, 48), Image.NEAREST).save(os.path.join(UI, 'icon_silver_big.png'))
    ground().save(os.path.join(UI, 'icon_ground.png'))
    air().save(os.path.join(UI, 'icon_air.png'))
    pv = Image.new('RGBA', (80, 26), (38, 42, 53, 255))
    pv.alpha_composite(s.resize((12, 12), Image.LANCZOS), (2, 2))
    pv.alpha_composite(Image.open(os.path.join(UI, 'icon_coin.png')).resize((12, 12), Image.LANCZOS), (18, 2))
    pv.alpha_composite(ground(), (34, 2)); pv.alpha_composite(air(), (50, 2))
    pv.alpha_composite(s, (2, 2) if False else (60, 1))
    pv.resize((640, 208), Image.NEAREST).save('/tmp/ic/icons.png')
    print('ok')
