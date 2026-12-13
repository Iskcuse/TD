## Юниты и башни в стиле эталона.
import os, sys; sys.path.insert(0, os.path.dirname(__file__))
from px import Canvas, sheet, hexc
from style import *
from PIL import Image

HERE = os.path.dirname(__file__)
ROOT = os.path.dirname(HERE)
SPR = os.path.join(ROOT, 'assets', 'sprites')

HEAD = [
    ".....hhhhhh.........",
    "....hhhSSSSh........",
    "....hSSSssssk.......",
    "....SSssssrrk.......",
    "....Sssssssss.......",
    "....zsssskkkk.......",
    "....zzssswkwk.......",
    ".....zzzzzzz........",
    "......zzsz..........",
]
BODY = [
    "....CCCCCcc.........",
    "...CCcccccczsssssSS.",
    "...Ccccxcccsssssssz.",
    "...Cccxzzcccxzzzzzz.",
    "...Ccccxccccsssss...",
    "...Ccccccccxzzzzz...",
    "...cccccccxx........",
    "...xcx.cxc.x........",
]
LEGS_A = [
    "....pppppppP........",
    "....ppPP.pppP.......",
    "...ppPP...pppP......",
    "...pPP.....ppP......",
    "..ppP.......pP......",
    "..ppP.......pP......",
    ".bbbb.......bbbb....",
]
LEGS_B = [
    "....pppppppP........",
    ".....pppppP.........",
    ".....ppPpP..........",
    ".....ppPpP..........",
    ".....ppPpP..........",
    ".....ppPpP..........",
    "....bbbbbbbb........",
]
LEGS_HANG_A = [
    "....pppppppP........",
    ".....ppP.pP.........",
    ".....ppP.pP.........",
    ".....ppP..pP........",
    "....bbb...bbb.......",
]
LEGS_HANG_B = [
    "....pppppppP........",
    ".....ppP.pP.........",
    "....ppP..pP.........",
    "....ppP..ppP........",
    "...bbb....bbb.......",
]


def zpal(skin, shirt, pants, eye=RED[3]):
    return {'h': INK2, 'S': skin[4], 's': skin[3], 'z': skin[2], 'k': INK, 'w': WHITE, 'r': eye,
            'C': shirt[3], 'c': shirt[2], 'x': shirt[1], 'p': pants[2], 'P': pants[1], 'b': INK2}


def zombie(pal, legs, extra=None):
    rows = HEAD + BODY + legs
    c = ascii_sprite(rows, pal)
    if extra: extra(c)
    return c


def rock_plates(c):
    # каменные наросты на голове и плечах
    for (x, y) in ((6, 1), (7, 1), (5, 2), (4, 11), (5, 11), (4, 12)):
        c.px(x, y, ZR[4])
    for (x, y) in ((8, 1), (6, 2), (5, 12)):
        c.px(x, y, ZR[1])


SHIRT_BLUE = [None, hexc('3a465e'), hexc('4e5e7c'), hexc('687a9a')]
SHIRT_ORNG = [None, OR[1], OR[2], OR[3]]
SHIRT_BRWN = [None, hexc('4a3a2a'), hexc('64503a'), hexc('7e684c')]
PANTS = [None, hexc('2a2a34'), hexc('3c3c4a')]
PANTS_B = [None, hexc('2a2216'), hexc('403424')]

BALLOON = [
    "...rrrr...",
    ".rRRrrrrr.",
    ".RWRrrrrq.",
    "rRRrrrrrqq",
    "rrrrrrrrqq",
    "rrrrrrrqqq",
    ".rrrrrqqq.",
    ".qrrrqqqq.",
    "..qqqqqq..",
    "....kk....",
]
BPAL = {'r': RED[2], 'R': RED[3], 'W': RED[4], 'q': RED[1], 'k': RED[0]}


def balloon_canvas(count):
    one = ascii_sprite(BALLOON, BPAL)
    w = one.w * count + (count - 1) * 2 + 4
    c = Canvas(w, one.h + 9)
    for i in range(count):
        c.paste(one, 2 + i * (one.w + 2), 0)
    return c


def flyer(pal, legs, count, extra=None):
    z = zombie(pal, legs, extra)
    b = balloon_canvas(count)
    W = max(z.w, b.w)
    c = Canvas(W, b.h + z.h - 2)
    bx = (W - b.w) // 2
    c.paste(b, bx, 0)
    # нитки от шаров к рукам
    hand = (z.w - 4 + (W - z.w) // 2, b.h + 11)
    for i in range(count):
        sx = bx + 2 + i * (12) + 6
        c.line([(sx, b.h - 9), hand], hexc('d8d0bc'))
    c.paste(z, (W - z.w) // 2, b.h - 2)
    return c


GOLEM = [
    "..........kkkkkkk...........",
    "........kRRRRRRRRk..........",
    ".......kRrrrrrrrrrk.........",
    ".......Rrrrrrrrrrrrk........",
    ".......RrrgGrrrgGrrk........",
    ".......rrrrrrrrrrrrk........",
    ".......rrqqkkkkqqrrk........",
    "........rqqqqqqqqrk.........",
    "....RRRRRRrrrrrrrrrRRRR.....",
    "...RRrrrrrrrrrrrrrrrrrrRR...",
    "..RRrrmmrrrrrrrrrrrrrrrrrRR.",
    "..RrrrmrrrrrrkrrrrrrrrrrrrrR",
    ".RrrrrrrrrrrkGkrrrrrrrrrrrrq",
    ".RrrrrrrrrrrrkrrrrrrrrrrrRRq",
    ".rrrrrrrrrrrrrrrkrrrrrrrRrrq",
    ".rrqrrrrrrrrrrrkGkrrrrrrrrrq",
    ".rqqrrrrrrrrrrrrkrrrrrrrrrqq",
    ".qqq.rrrrrrrrrrrrrrrrrrrqqq.",
    ".qq..rrrrrrrrrrrrrrrrrrrrq..",
    "......rrrrrrrrrrrrrrrrrrq...",
    "......qrrrrrrrrrrrrrrrrqq...",
    ".......qqqqqqqqqqqqqqqqq....",
    "........RRrrq....RRrrq......",
    "........Rrrrq....Rrrrq......",
    "........rrrqq....rrrqq......",
    ".......RRrrqq...RRrrqq......",
    ".......kkkkkk...kkkkkk......",
]


def golem(frame):
    pal = {'R': ZR[4], 'r': ZR[3], 'q': ZR[1], 'm': GR[3], 'k': INK2, 'g': hexc('9cff5a'), 'G': hexc('5ad83a')}
    rows = list(GOLEM)
    if frame:
        rows = rows[:22] + [
            ".........RRrrq....RRrrq.....",
            ".........Rrrrq...Rrrrq......",
            "........rrrqq....rrrqq......",
            "........RRrrqq..RRrrqq......",
            "........kkkkkk..kkkkkk......",
        ]
    return ascii_sprite(rows, pal)


def make_zombies():
    green = zpal(ZG, SHIRT_BLUE, PANTS)
    fast = zpal([None, None, hexc('6a9a3e'), hexc('8abc52'), hexc('aed872')], SHIRT_ORNG, PANTS)
    rock = zpal(ZR, SHIRT_BRWN, PANTS_B, eye=hexc('9cff5a'))
    out = {
        'zombie_green': sheet([zombie(green, LEGS_A), zombie(green, LEGS_B)]),
        'zombie_fast': sheet([zombie(fast, LEGS_A), zombie(fast, LEGS_B)]),
        'zombie_rock': sheet([zombie(rock, LEGS_A, rock_plates), zombie(rock, LEGS_B, rock_plates)]),
        'zombie_golem': sheet([golem(0), golem(1)]),
        'zombie_green_fly': sheet([flyer(green, LEGS_HANG_A, 1), flyer(green, LEGS_HANG_B, 1)]),
        'zombie_rock_fly': sheet([flyer(rock, LEGS_HANG_A, 2, rock_plates), flyer(rock, LEGS_HANG_B, 2, rock_plates)]),
    }
    return out


# ---------- башни ----------

def _load(name):
    c = Canvas(1, 1); c.im = Image.open(os.path.join(ROOT, 'art_source', name)).convert('RGBA'); c.w, c.h = c.im.size
    return c


def tower_levels(name):
    base = _load(name)
    slate_ref = [hexc('404048'), hexc('404858'), hexc('606078'), hexc('404050'), hexc('484858'), hexc('606068')]
    orange_ref = [hexc('803010'), hexc('984818'), hexc('b86028'), hexc('d07830'), hexc('e89040')]
    steel = [ST[1], ST[1], ST[3], ST[1], ST[2], ST[3]]
    gold = [GO[0], GO[1], GO[2], GO[3], GO[4]]

    def base_only(c, mapping):
        out = recolor(c, mapping)
        cut = c.h - 13
        res = Canvas(c.w, c.h); res.im = c.im.copy()
        res.im.paste(out.im.crop((0, cut, c.w, c.h)), (0, cut))
        return res
    l2 = base_only(base, [(slate_ref, steel)])
    l3 = recolor(l2, [(orange_ref, gold)])
    # выравниваем по общей рамке
    W = max(base.w, 28) + 6; H = max(base.h, 36) + 2
    frames = []
    for c in (base, l2, l3):
        f = Canvas(W, H); f.paste(c, (W - c.w) // 2, H - c.h); frames.append(f)
    return sheet(frames)


def main_tower():
    # каменная сторожевая башня в стиле: сланец + оранжевые деревянные детали
    rows = [
        "...........oo.............",
        "...........oOFFFF.........",
        "...........oOFFFFFF.......",
        "...........oOFFFF.........",
        "...........oo.............",
        "...........oo.............",
        "..wWw.wWw.wWw.wWw.wWw.....",
        "..wsw.wsw.wsw.wsw.wsw.....",
        "..WWWWWWWWWWWWWWWWWWWw....",
        "..wsssssssssssssssssss....",
        "...ksssssssssssssssssk....",
        "...wsssskkkkkksssssssk....",
        "...wsssskyyyyksssssssk....",
        "...wsssskyYYykssssssqk....",
        "...wsssskyyyyksssssssk....",
        "...wsssskkkkkksssssqsk....",
        "...wsssssssssssssssssk....",
        "...wssqsssssssssssssqk....",
        "..oooooooooooooooooooooo..",
        "..OOOOOOOOOOOOOOOOOOOOOo..",
        "...kkkkkkkkkkkkkkkkkkkk...",
        "...wsssssssssssssssssssk..",
        "...wssssssssqssssssssssk..",
        "...wssssssssssssssssssqk..",
        "...wsssssssssssssssssssk..",
        "...wsssssskkkkkkksssssssk.",
        "...wsssssskooooOksssssssk.",
        "...wssqsssskoOooOksssqssk.",
        "...wsssssskooooOksssssssk.",
        "...wssssssskoooOOkssssssk.",
        "...wsssssskoooooOksssssssk",
        "..wwssssssskoooooOkssssssk",
        "..wsssssssskooYooOksssssssk",
        "..wsssssssskoooooOkssssssk.",
        ".kkkkkkkkkkkkkkkkkkkkkkkkkk",
    ]
    rows = [r.ljust(27, '.') for r in rows]
    pal = {'s': SL[2], 'w': SL[3], 'W': SL[4], 'q': SL[1], 'k': INK2, 'o': OR[2], 'O': OR[1], 'F': OR[3],
           'y': GO[3], 'Y': GO[4]}
    c = ascii_sprite(rows, pal)
    # кладка: горизонтальные швы
    for y in range(24, 33, 3):
        for x in range(5, 25):
            p = c.get(x, y)
            if p[3] and p[:3] == SL[2][:3]: c.px(x, y, SL[1])
    return c


SHOT_CANNON = ["..kk..", ".kIIk.", "kIiiIk", "kiiiqk", ".kqqk.", "..kk.."]
SHOT_AA = ["..ooo....", "kwwwwwrr.", "kwwwwwrrr", "kwwwwwrr.", "..ooo...."]


def shots():
    a = ascii_sprite(SHOT_CANNON, {'k': IR[0], 'I': IR[4], 'i': IR[2], 'q': IR[1]}, outline=False)
    b = ascii_sprite(SHOT_AA, {'k': IR[1], 'w': WHITE, 'r': RED[2], 'o': OR[3]}, outline=True)
    return a, b


if __name__ == '__main__':
    for k, v in make_zombies().items():
        v.save(os.path.join(SPR, k + '.png'))
    tower_levels('cannon_ref_native.png').save(os.path.join(SPR, 'tower_cannon.png'))
    tower_levels('aa_ref_native.png').save(os.path.join(SPR, 'tower_aa.png'))
    main_tower().save(os.path.join(SPR, 'main_tower.png'))
    a, b = shots()
    a.save(os.path.join(SPR, 'shot_cannon.png')); b.save(os.path.join(SPR, 'shot_aa.png'))
