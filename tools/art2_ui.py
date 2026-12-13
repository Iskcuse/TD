## Иконки и рамки интерфейса в стиле эталона (объём, контур, свет сверху-слева).
import os, sys; sys.path.insert(0, os.path.dirname(__file__))
from px import Canvas, hexc
from style import *

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UIDIR = os.path.join(ROOT, 'assets', 'ui')

ICONS = {
 'play': ([
    "...gg.............",
    "...gLgg...........",
    "...gLLggg.........",
    "...gLllgggg.......",
    "...gLlllllggg.....",
    "...gLllllllllgg...",
    "...gLlllllllllgg..",
    "...gLllllllllllgg.",
    "...gLllllllllllgd.",
    "...gLllllllllldd..",
    "...gLlllllllddd...",
    "...gLlllllldd.....",
    "...gLllllddd......",
    "...gllldd.........",
    "...gldd...........",
    "...dd.............",
 ], {'g': GREENUI[2], 'L': GREENUI[4], 'l': GREENUI[3], 'd': GREENUI[1]}),
 'shop': ([
    "......kkk.........",
    ".....kSSSk........",
    "......kSk.........",
    "....SSSSSSS.......",
    "...SWWWWwwws......",
    "..SWwwwwwwwws.....",
    "..SWwwwwwwwws.....",
    ".SWwwwwwwwwwws....",
    ".SWwwwwwwwwwws.oo.",
    ".SWwwwwwwwwwsoYyo.",
    ".Swwwwwwwwwwsoyyd.",
    "..sssssssssso.dd..",
    "......oo..oYyo....",
    ".....oYyo.oyyd....",
    ".....oyyd..dd.....",
    "......dd..........",
 ], {'k': OR[0], 'S': hexc('8a6a44'), 's': hexc('4a3622'), 'W': hexc('c8a46c'), 'w': hexc('a8844e'), 'o': GO[2], 'Y': GO[4], 'y': GO[3], 'd': GO[1]}),
 'inventory': ([
    "......kkkkkk......",
    ".....kk....kk.....",
    "...SSSSSSSSSSSS...",
    "..SWWWWWWWWWWWWs..",
    "..SWwwwwwwwwwwws..",
    "..SWwwwwwwwwwwws..",
    "..Sqqqqqqqqqqqqs..",
    "..SWwwwgGGgwwwws..",
    "..SWwwwgGggwwwws..",
    "..SWwwwwggwwwwws..",
    "..SWwwwwwwwwwwws..",
    "..SWwwwwwwwwwwws..",
    "..Swwwwwwwwwwwws..",
    "..sssssssssssssss.",
 ], {'k': OR[1], 'S': OR[3], 's': OR[0], 'W': OR[4], 'w': OR[2], 'q': OR[1], 'g': GO[2], 'G': GO[4]}),
 'index': ([
    "..kkkkkkkkkkkkk...",
    ".kRRRRRRRRRRRRrk..",
    ".kRppppppppppprk..",
    ".kRpZZZZZZZZprrk..",
    ".kRpZzzzzzzZprrk..",
    ".kRpZzezzezZprrk..",
    ".kRpZzzzzzzZprrk..",
    ".kRpZzmmmmzZprrk..",
    ".kRpZZZZZZZZprrk..",
    ".kRppppppppppprk..",
    ".kRpllllllllpprk..",
    ".kRppppppppppprk..",
    ".kRpllllllpppprk..",
    ".kRppppppppppprk..",
    ".kRrrrrrrrrrrrrk..",
    "..kkkkkkkkkkkkk...",
 ], {'k': INK2, 'R': RED[2], 'r': RED[1], 'p': WHITE, 'Z': ZG[2], 'z': ZG[3], 'e': RED[3], 'm': INK2, 'l': SL[3]}),
 'exit': ([
    "..kkkkkkkkk.......",
    "..kOOOOOOOk.......",
    "..kOoooooOk.......",
    "..kOoooooOk...rr..",
    "..kOoooooOk...rRr.",
    "..kOoooooOkrrrrRRr",
    "..kOooooyOkRRRRRRr",
    "..kOoooooOkrrrrRrr",
    "..kOoooooOk...rRr.",
    "..kOoooooOk...rr..",
    "..kOoooooOk.......",
    "..kOoooooOk.......",
    "..kkkkkkkkk.......",
 ], {'k': INK2, 'O': OR[3], 'o': OR[1], 'y': GO[4], 'r': RED[1], 'R': RED[3]}),
 'crystal': ([
    "...cc...",
    "..cWCc..",
    ".cWCCCc.",
    "cWCCCCCd",
    "cCCCCCdd",
    ".cCCCdd.",
    "..cCdd..",
    "...dd...",
 ], {'c': CY[2], 'W': CY[4], 'C': CY[3], 'd': CY[1]}),
 'coin': ([
    "..oooo..",
    ".oYYYyo.",
    "oYyyyyyd",
    "oYyOOyyd",
    "oYyOOyyd",
    "oyyyyyyd",
    ".oyyyyd.",
    "..dddd..",
 ], {'o': GO[2], 'Y': GO[4], 'y': GO[3], 'O': GO[1], 'd': GO[1]}),
 'heart': ([
    ".rr..rr.",
    "rWRrrRRr",
    "rRRRRRRq",
    "rRRRRRRq",
    ".rRRRRq.",
    "..rRRq..",
    "...qq...",
 ], {'r': RED[2], 'W': RED[4], 'R': RED[3], 'q': RED[1]}),
 'lock': ([
    "...iiiii...",
    "..ii...ii..",
    "..i.....i..",
    "..i.....i..",
    "OOOOOOOOOOO",
    "OYYYYYYYYYo",
    "OYyyykyyyyo",
    "OYyykkkyyyo",
    "OYyyykyyyyo",
    "OYyyykyyyyo",
    "Oyyyyyyyyyo",
    "ooooooooooo",
 ], {'i': IR[3], 'O': GO[3], 'Y': GO[4], 'y': GO[2], 'o': GO[1], 'k': INK2}),
 'star': ([
    "....y....",
    "...yY....",
    "...yYy...",
    "yyyYYyyyy",
    ".yYYYYYo.",
    "..yYYYo..",
    ".yYYoYYo.",
    ".yo...oo.",
 ], {'y': GO[3], 'Y': GO[4], 'o': GO[1]}),
 'star_off': ([
    "....y....",
    "...yY....",
    "...yYy...",
    "yyyYYyyyy",
    ".yYYYYYo.",
    "..yYYYo..",
    ".yYYoYYo.",
    ".yo...oo.",
 ], {'y': SL[2], 'Y': SL[3], 'o': SL[1]}),
}


def nine(name, fill, light, dark, accent=None, size=24, border=3, inset=False):
    """9-slice рамка: контур, фаска светлая сверху-слева и тёмная снизу-справа, заклёпки по углам."""
    c = Canvas(size, size)
    c.rect(0, 0, size - 1, size - 1, INK)
    c.rect(1, 1, size - 2, size - 2, fill)
    tl, br = (dark, light) if inset else (light, dark)
    c.rect(1, 1, size - 2, 1, tl); c.rect(1, 1, 1, size - 2, tl)
    c.rect(1, size - 2, size - 2, size - 2, br); c.rect(size - 2, 1, size - 2, size - 2, br)
    if not inset:
        c.rect(2, size - 3, size - 3, size - 3, dark)  # толстая тень снизу
    if accent:
        for (x, y) in ((3, 3), (size - 4, 3), (3, size - 5), (size - 4, size - 5)):
            c.px(x, y, accent)
    c.save(os.path.join(UIDIR, name + '.png'))


def make():
    os.makedirs(UIDIR, exist_ok=True)
    for name, (rows, pal) in ICONS.items():
        ascii_sprite(rows, pal).save(os.path.join(UIDIR, 'icon_%s.png' % name))
    # панели и кнопки
    nine('panel', hexc('2a2c38'), hexc('454a5e'), hexc('1e2029'), accent=OR[2], size=24)
    nine('panel_inner', hexc('22242e'), hexc('1a1c24'), hexc('3a3e50'), size=16, inset=True)
    nine('btn', SL[2], SL[4], SL[0], size=16)
    nine('btn_hover', OR[2], OR[4], OR[0], size=16)
    nine('btn_down', OR[1], OR[0], OR[2], size=16, inset=True)
    nine('btn_off', hexc('2e303a'), hexc('3a3d4a'), hexc('24262e'), size=16)
    nine('slot', hexc('1e2029'), hexc('15161d'), hexc('3a3e50'), size=16, inset=True)
    nine('slot_hover', hexc('2a2c38'), hexc('15161d'), OR[2], size=16, inset=True)
    nine('btn_green', GREENUI[2], GREENUI[4], GREENUI[0], size=16)
    nine('btn_green_hover', GREENUI[3], GREENUI[4], GREENUI[1], size=16)


if __name__ == '__main__':
    make()
