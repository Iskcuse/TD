## Лобби из картинки art_source/lobby_ref.png (2688×1512).
## Мир лобби больше экрана: 1012×569 (камера видит 640×360 ≈ 40% площади и идёт за игроком).
## Текстуры вдвое детальнее мира (2024×1138), в игре масштаб 0.5.
##  - lobby.png        — фон (облака и полотнища флагов вырезаны и дорисованы небом)
##  - lobby_clouds.png — облака отдельным слоем (плывут)
##  - lobby_front.png  — стена, башни, древки (верхняя полоса) поверх облаков
##  - lobby_flag_blue.png / lobby_flag_red.png — 6 кадров волны
##  - lobby.json       — двери, огни, фонтан, сетка «где можно ходить»
## Где ходить — по красным линиям, которые нарисовал игрок на скриншоте art_source/lobby_walk_lines.png.
## Запуск: python tools/lobby_from_image.py   (нужны numpy, pillow, scipy, opencv-python-headless)
import os, json, math
import numpy as np
import cv2
from PIL import Image, ImageFilter
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, 'art_source')
MAPS = os.path.join(ROOT, 'assets', 'maps')

WW, WH = 1012, 569            # мир лобби
TW, TH = WW * 2, WH * 2       # текстура
CELL = 4

# скриншот с линиями: картинка ×S, сдвиг (screenshot = image*S - (OX, OY))
S, OX, OY = 0.634, -1, 136
# замыкаем открытые концы линий (координаты скриншота)
EXTRA = [((369, 738), (369, 828)), ((1295, 734), (1295, 828)), ((757, 821), (757, 828)), ((939, 822), (939, 828)),
         ((2, 620), (0, 620)), ((1703, 659), (1710, 659)), ((1554, 408), (1530, 262)), ((515, 252), (529, 257))]
SEEDS = [(855, 700), (850, 330), (1530, 440), (200, 680), (1500, 720), (850, 800)]

# в координатах текстуры 2024×1138
WALL_TOP = 250
WALL_BLOCKS = [(548, 602), (763, 817), (983, 1032), (1198, 1247), (1408, 1462)]  # выступы стены выше линии
TOWERS = [(268, 185, 352, 195, 340), (1754, 1672, 1838, 1680, 1828)]  # x вершины, x края крыши, x стен
POLES = [(788, 797, 172), (1213, 1222, 175)]   # x0, x1, верх древка
FLAGS_ON = False  # флаги над стеной (выключены: на картинке их нет)
FLAGS = {'blue': (797, 176, 856, 214), 'red': (1222, 180, 1280, 216)}  # полотнища: x0, y0, x1, y1


def screen_to_world(x, y):
    k = WW / 2688.0
    return ((x + OX) / S * k, (y + OY) / S * k)


def walk_mask():
    """Проходимость на скриншоте: заливка от точек на дорожках, красные линии — стены."""
    b = cv2.imread(os.path.join(REF, 'lobby_walk_lines.png')).astype(int)
    a = cv2.imread(os.path.join(REF, 'lobby_ref.png'))
    H, W = b.shape[:2]
    red = (b[..., 2] > 200) & (b[..., 1] < 45) & (b[..., 0] < 45)
    small = cv2.resize(a, (round(a.shape[1] * S), round(a.shape[0] * S)), interpolation=cv2.INTER_AREA).astype(int)
    ys, xs = np.nonzero(red)
    lines = np.zeros((H, W), np.uint8)
    for x, y in zip(xs, ys):
        sx, sy = x + OX, y + OY
        if 0 <= sy < small.shape[0] and 0 <= sx < small.shape[1]:
            o = small[sy, sx]
            if o[2] > 150 and o[1] < 90 and o[0] < 90:
                continue  # красное на самой картинке (навесы, флаги) — не линия
        lines[y, x] = 1
    lines = ndimage.binary_closing(lines, iterations=2)
    lab, n = ndimage.label(lines)
    sizes = ndimage.sum(lines, lab, range(1, n + 1))
    lines = np.isin(lab, 1 + np.where(sizes > 60)[0]).astype(np.uint8)
    for p, q in EXTRA:
        cv2.line(lines, p, q, 1, 4)
    free = ~ndimage.binary_dilation(lines, iterations=2)
    lab, n = ndimage.label(free)
    ids = {int(lab[y, x]) for x, y in SEEDS} - {0}
    return np.isin(lab, list(ids))


def tower_mask(h, w):
    m = np.zeros((h, w), np.uint8)
    for (apex, rx0, rx1, bx0, bx1) in TOWERS:
        cv2.fillPoly(m, [np.array([(apex - 6, 30), (apex + 6, 30), (rx1, 165), (rx0, 165)], np.int32)], 1)
        cv2.rectangle(m, (apex - 5, 30), (apex + 5, 80), 1, -1)
        cv2.rectangle(m, (bx0, 160), (bx1, h), 1, -1)
    for (x0, x1, top) in (POLES if FLAGS_ON else []):
        cv2.rectangle(m, (x0 - 1, top), (x1 + 1, h), 1, -1)
    for (x0, x1) in WALL_BLOCKS:
        cv2.rectangle(m, (x0, 226), (x1, h), 1, -1)
    m[WALL_TOP:] = 1
    return m.astype(bool)


def build():
    src = Image.open(os.path.join(REF, 'lobby_ref.png')).convert('RGB')
    img = src.resize((TW, TH), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.6, percent=70, threshold=2))
    arr = np.asarray(img).copy()
    H, W = arr.shape[:2]
    # на новой картинке нет флагов: древки и полотнища переносим с прежней (art_source/lobby_flags_ref.png)
    fsrc = os.path.join(REF, 'lobby_flags_ref.png')
    if FLAGS_ON and os.path.exists(fsrc):
        old = np.asarray(Image.open(fsrc).convert('RGB').resize((TW, TH), Image.LANCZOS)
                         .filter(ImageFilter.UnsharpMask(radius=1.6, percent=70, threshold=2)))
        ohsv = cv2.cvtColor(old, cv2.COLOR_RGB2HSV).astype(int)
        oh, os_, ov = ohsv[..., 0], ohsv[..., 1] / 255.0, ohsv[..., 2] / 255.0
        osky = ((oh >= 88) & (oh <= 116) & (ov > 0.5) & (os_ < 0.75)) | ((ov > 0.78) & (os_ < 0.22))
        put = np.zeros((H, W), bool)
        for (x0, x1, top) in POLES:
            put[top:WALL_TOP + 40, x0 - 1:x1 + 2] = True
        for (x0, y0, x1, y1) in FLAGS.values():
            put[y0 - 2:y1 + 2, x0:x1 + 2] = True
        put &= ~osky
        # синее полотнище по оттенку совпадает с небом — берём его по насыщенности, как ниже для флагов
        for (x0, y0, x1, y1) in FLAGS.values():
            box = np.zeros((H, W), bool)
            box[y0 - 2:y1 + 2, x0:x1 + 2] = True
            core = box & (os_ > 0.5)
            pale = (oh >= 90) & (oh <= 115) & (os_ > 0.10) & (os_ < 0.5) & (ov > 0.6)
            put |= box & ndimage.binary_dilation(core, iterations=3) & ~pale
        put = ndimage.binary_opening(put, iterations=1) | (put & ndimage.binary_dilation(put, iterations=1))
        newsky = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV).astype(int)
        nsky = (newsky[..., 0] >= 88) & (newsky[..., 0] <= 116) | ((newsky[..., 2] > 200) & (newsky[..., 1] < 56))
        put &= nsky  # только поверх неба новой картинки, стену не трогаем
        arr[put] = old[put]
    front = tower_mask(H, W)
    sky = ~front
    hsv = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV).astype(int)
    hh, s, v = hsv[..., 0], hsv[..., 1] / 255.0, hsv[..., 2] / 255.0
    skyblue = sky & (hh >= 95) & (hh <= 112) & (s > 0.22) & (v > 0.55)
    skyloose = sky & (hh >= 90) & (hh <= 115) & (s > 0.10) & (s < 0.5) & (v > 0.6)  # бледное небо у облаков
    # цвет неба по строкам (градиент): медиана чистого голубого в строке, сглаженная по высоте
    rowcol = np.zeros((H, 3))
    last = np.array([120, 180, 225.0])
    for y in range(WALL_TOP + 10):
        px = arr[y][skyblue[y]]
        if len(px) > 20:
            last = np.median(px, axis=0)
        rowcol[y] = last
    rowcol = ndimage.uniform_filter1d(rowcol, 9, axis=0)
    # облака: светлые малонасыщенные пятна; двигаем только те, что висят в чистом небе
    cand = sky & (v > 0.80) & (s < 0.20)
    cand = ndimage.binary_closing(cand, iterations=2) & sky
    cand[WALL_TOP:] = False
    lab, n = ndimage.label(cand)
    clouds = np.zeros((H, W), bool)
    ring_all = ndimage.binary_dilation(cand, iterations=3) & ~cand
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        part = lab[sl] == i
        if part.sum() < 600 or sl[0].stop > 205:
            continue  # мелочь и низкий туман у горизонта/на горах остаются на месте
        ring = ndimage.binary_dilation(part, iterations=3) & ~part
        y0, x0 = sl[0].start, sl[1].start
        # кольцо вокруг облака в исходных координатах (кусок окна, достаточный для проверки)
        ys, xs = np.nonzero(ring)
        ys = np.clip(ys + y0 - 0, 0, H - 1)
        xs = np.clip(xs + x0 - 0, 0, W - 1)
        frac = skyloose[ys, xs].mean() if len(ys) else 0
        if frac >= 0.6:
            clouds[sl] |= part
    clouds = ndimage.binary_dilation(clouds, iterations=1) & sky
    # полотнища флагов: насыщенные пиксели в рамке + их тёмный контур
    cloth = np.zeros((H, W), bool)
    flag_imgs = {}
    for name, (x0, y0, x1, y1) in (FLAGS.items() if FLAGS_ON else []):
        box = np.zeros((H, W), bool)
        box[y0:y1, x0:x1] = True
        core = box & (s > 0.5) & sky
        m = box & sky & ~skyloose & ndimage.binary_dilation(core, iterations=3)
        cloth |= m
        flag_imgs[name] = (m, (x0, y0, x1, y1))
    # фон: на месте облаков и полотнищ — цвет неба своей строки
    base = arr.copy()
    hole = clouds | cloth
    yy = np.nonzero(hole)[0]
    base[hole] = rowcol[yy].astype(np.uint8)
    Image.fromarray(base).save(os.path.join(MAPS, 'lobby.png'))
    # облака — только верхняя полоса неба
    cl = np.zeros((WALL_TOP, W, 4), np.uint8)
    cl[..., :3] = arr[:WALL_TOP]
    cl[..., 3] = np.where(clouds[:WALL_TOP], 255, 0)
    Image.fromarray(cl).save(os.path.join(MAPS, 'lobby_clouds.png'))
    # передний план верхней полосы: стена, башни, древки
    FH = 300
    fr = np.zeros((FH, W, 4), np.uint8)
    fr[..., :3] = arr[:FH]
    fr[..., 3] = np.where(front[:FH] & ~cloth[:FH], 255, 0)
    Image.fromarray(fr).save(os.path.join(MAPS, 'lobby_front.png'))
    # флаги: 6 кадров волны (у древка неподвижно, к краю сильнее)
    flags_json = {}
    for name, (m, (x0, y0, x1, y1)) in flag_imgs.items():
        pad = 4
        bx0, by0, bx1, by1 = x0, y0 - pad, x1 + 2, y1 + pad
        crop = np.zeros((by1 - by0, bx1 - bx0, 4), np.uint8)
        crop[..., :3] = arr[by0:by1, bx0:bx1]
        crop[..., 3] = np.where(m[by0:by1, bx0:bx1], 255, 0)
        N = 6
        span = crop.shape[1]
        sheet = np.zeros((crop.shape[0], span * N, 4), np.uint8)
        for f in range(N):
            ph = f / N * math.tau
            fr2 = np.zeros_like(crop)
            for x in range(span):
                t = x / span
                dy = round(2.5 * t * math.sin(ph - x * 0.22))
                fr2[:, x] = np.roll(crop[:, x], dy, axis=0)
            sheet[:, f * span:(f + 1) * span] = fr2
        Image.fromarray(sheet).save(os.path.join(MAPS, 'lobby_flag_%s.png' % name))
        flags_json[name] = [bx0 / 2.0, by0 / 2.0]  # левый верхний угол в мире
    # проходимость
    walk = walk_mask()
    gw, gh = WW // CELL, WH // CELL
    rows = []
    fx, fy, frx, fry = 508.0, 430.0, 48.0, 28.0  # фонтан (мир)
    k = WW / 2688.0
    for cy in range(gh):
        row = ''
        for cx in range(gw):
            wx, wy = cx * CELL + CELL / 2, cy * CELL + CELL / 2
            sx = int(wx / k * S - OX)
            sy = int(wy / k * S - OY)
            ok = 0 <= sy < walk.shape[0] and 0 <= sx < walk.shape[1] and walk[sy, sx]
            # фонтан целиком непроходим: чаша и колонна со шпилем (иначе игрок «встаёт» на него)
            if ((wx - 508.0) / 50.0) ** 2 + ((wy - 425.0) / 30.0) ** 2 < 1.0 or (494 <= wx <= 522 and 366 <= wy <= 425):
                ok = False
            row += '0' if ok else '1'
        rows.append(row)

    def w(p):
        x, y = screen_to_world(*p)
        return [round(x, 1), round(y, 1)]
    doors = []
    for (sx, lbl, idd) in ((575, "Сюжет", "story"), (760, "Мультиплеер", "multiplayer"),
                           (945, "Дуэли", "duels"), (1130, "Ивент", "event")):
        cx = round(screen_to_world(sx, 0)[0])
        doors.append({"id": idd, "label": lbl, "cx": cx, "x0": cx - 18, "x1": cx + 18})
    lights = [w(p) + [kind] for p, kind in (((516, 200), "warm"), ((633, 200), "warm"), ((700, 200), "warm"), ((818, 200), "warm"),
                                           ((885, 200), "warm"), ((1003, 200), "warm"), ((1070, 200), "warm"), ((1188, 200), "warm"),
                                           ((518, 283), "warm"), ((1222, 520), "warm"), ((770, 710), "warm"), ((935, 710), "warm"))]
    data = {"image": "res://assets/maps/lobby.png", "map_scale": 0.5, "size": [WW, WH],
            "spawn": w((850, 380)), "bounds": [4, 4, WW - 4, WH - 4],
            "doors": doors, "door_y": round(screen_to_world(0, 258)[1]), "label_y": 144,
            "circles": [], "rects": [], "grid": {"cell": CELL, "w": gw, "h": gh, "rows": rows},
            "lights": lights,
            "clouds": "res://assets/maps/lobby_clouds.png", "front": "res://assets/maps/lobby_front.png",
            "flags": {n: {"texture": "res://assets/maps/lobby_flag_%s.png" % n, "pos": p, "frames": 6}
                      for n, p in flags_json.items()} if FLAGS_ON else {},
            "fountain": {"center": [fx, fy], "radius": [frx * 0.82, fry * 0.78], "spout": [507.0, 377.0]}}
    json.dump(data, open(os.path.join(MAPS, 'lobby.json'), 'w'), ensure_ascii=False, indent=1)
    print('lobby', TW, 'x', TH, 'walk %.0f%%' % (100 * sum(r.count('0') for r in rows) / (gw * gh)),
          'door_y', data['door_y'], 'doors', [d['cx'] for d in doors], 'spawn', data['spawn'])
    return base, rows


if __name__ == '__main__':
    base, rows = build()
    o = base.copy()
    for cy, row in enumerate(rows):
        for cx, c in enumerate(row):
            if c == '1':
                o[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8] = (o[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8] * 0.45).astype(np.uint8)
    Image.fromarray(o).resize((1012, 569)).save('/tmp/lobby_walk.png')
