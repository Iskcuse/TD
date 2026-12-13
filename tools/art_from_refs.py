## Ассеты из присланных картинок (art_source/*_ref.png) — уменьшаем ровно до экранного размера
## (×2 к игровым координатам: игра рисует интерфейс и спрайты в окне 1280×720 при мире 640×360).
## - menu_icons_ref.png -> assets/ui/menu_play|shop|inventory|index.png (88×88, на экране 44×44)
## - currency_ref.png   -> assets/ui/icon_coin.png, icon_crystal.png (24×24, на экране 12×12)
##                         + icon_coin_big.png, icon_crystal_big.png (48×48)
## - player_ref.png     -> assets/sprites/hero.png: 4 кадра (вперёд, вправо, влево, назад), высота 88
## Запуск: python tools/art_from_refs.py
import os
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, 'art_source')
UI = os.path.join(ROOT, 'assets', 'ui')
SPR = os.path.join(ROOT, 'assets', 'sprites')


def cut_bg(a, tol, flood=True):
    """Маска фона: пиксели, близкие к цвету фона (и связанные с краем картинки, если flood)."""
    bg = np.median(np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]), axis=0)
    near = np.abs(a.astype(int) - bg).max(2) <= tol
    if not flood:
        return near
    lab, _ = ndimage.label(near)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    return np.isin(lab, list(edge))


def shrink(rgba, size):
    """Уменьшение с учётом прозрачности и жёсткий край альфы (пиксель-арт без ореола)."""
    im = Image.fromarray(rgba, 'RGBA').convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA')
    a = np.asarray(im).copy()
    a[..., 3] = np.where(a[..., 3] > 120, 255, 0)
    return Image.fromarray(a, 'RGBA')


def to_rgba(rgb, bgmask):
    out = np.dstack([rgb, np.where(bgmask, 0, 255).astype(np.uint8)])
    return out


def menu_icons():
    a = np.asarray(Image.open(os.path.join(REF, 'menu_icons_ref.png')).convert('RGB'))
    boxes = [(51, 472, 255, 674), (290, 472, 495, 674), (529, 472, 732, 674), (769, 472, 973, 674)]
    names = ['play', 'shop', 'inventory', 'index']
    side = 204
    for (x0, y0, x1, y1), n in zip(boxes, names):
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        crop = a[cy - side // 2:cy + side // 2, cx - side // 2:cx + side // 2]
        rgba = to_rgba(crop, cut_bg(crop, 14))
        shrink(rgba, (88, 88)).save(os.path.join(UI, 'menu_%s.png' % n))


def currency():
    a = np.asarray(Image.open(os.path.join(REF, 'currency_ref.png')).convert('RGB'))
    # вокруг иконок свечение — режем строже, чтобы ореол не попал в иконку
    for (x0, y0, x1, y1), n in (((325, 234, 618, 527), 'coin'), ((763, 228, 1010, 529), 'crystal')):
        pad = 6
        crop = a[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
        mask = cut_bg(crop, 70, flood=True)
        rgba = to_rgba(crop, mask)
        ys, xs = np.nonzero(~mask)
        rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        h, w = rgba.shape[:2]
        side = max(h, w)
        sq = np.zeros((side, side, 4), np.uint8)
        sq[(side - h) // 2:(side - h) // 2 + h, (side - w) // 2:(side - w) // 2 + w] = rgba
        shrink(sq, (24, 24)).save(os.path.join(UI, 'icon_%s.png' % n))
        shrink(sq, (48, 48)).save(os.path.join(UI, 'icon_%s_big.png' % n))


def hero():
    a = np.asarray(Image.open(os.path.join(REF, 'player_ref.png')).convert('RGB'))
    cols = [(50, 400), (405, 640), (712, 945), (970, 1295)]  # вперёд, вправо, влево, назад
    y0, y1 = 120, 690
    H = 88
    frames = []
    for (x0, x1) in cols:
        crop = a[y0:y1, x0:x1]
        mask = cut_bg(crop, 6)
        # серые направляющие линии (горизонтальные, ~3 px): убираем по их оттенку, если касаются фона
        ci = crop.astype(int)
        line = (np.abs(ci - np.array([46, 47, 53])).max(2) <= 9) & (ci[..., 2] - ci[..., 0] >= 3)
        for _ in range(3):
            grow = ndimage.binary_dilation(mask, structure=np.array([[0, 0, 0], [1, 1, 1], [0, 0, 0]])) & line
            grow |= ndimage.binary_dilation(mask) & line
            mask |= grow
        lab, _ = ndimage.label(line & ~mask)
        for sl in ndimage.find_objects(lab) or []:
            if sl is not None and (sl[0].stop - sl[0].start) <= 5 and (sl[1].stop - sl[1].start) >= 6:
                mask[sl] |= line[sl]
        # полупрозрачная кайма фона по краю силуэта
        edge = ndimage.binary_dilation(mask) & ~mask & (np.abs(ci - np.array([24, 25, 29])).max(2) <= 18)
        mask |= edge
        # всё, что внутри силуэта, — персонаж (тёмные штаны похожи на фон, но окружены телом)
        mask = ~ndimage.binary_fill_holes(ndimage.binary_closing(~mask, iterations=2))
        rgba = to_rgba(crop, mask)
        ys, xs = np.nonzero(~mask)
        rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        h, w = rgba.shape[:2]
        k = H / h
        frames.append(shrink(rgba, (max(1, round(w * k)), H)))
    fw = max(f.width for f in frames)
    fw += fw % 2
    sheet = Image.new('RGBA', (fw * 4, H), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.alpha_composite(f, (i * fw + (fw - f.width) // 2, 0))
    sheet.save(os.path.join(SPR, 'hero.png'))
    print('hero frame', fw, 'x', H)


def _cut_figure(crop, line_rows=()):
    """Вырезает фигуру: фон — заливкой от краёв, серые направляющие линии — по оттенку."""
    ci = crop.astype(int)
    bgc = np.median(np.concatenate([ci[0], ci[-1], ci[:, 0], ci[:, -1]]), axis=0)
    near = np.abs(ci - bgc).max(2) <= 8
    line = np.abs(ci - np.array([62, 69, 77])).max(2) <= 16
    lab, _ = ndimage.label(near | line)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    mask = np.isin(lab, list(edge))
    # строки линий: что похоже на фон/линию и касается фона — тоже фон
    for y in line_rows:
        for yy in (y - 1, y, y + 1):
            if 0 <= yy < mask.shape[0]:
                mask[yy] |= (np.abs(ci[yy] - bgc).max(1) <= 40) & ndimage.binary_dilation(mask[yy], iterations=2)
    mask = ~ndimage.binary_fill_holes(ndimage.binary_closing(~mask, iterations=2))
    fgm = ndimage.binary_opening(~mask, iterations=1)
    # обрывки линий: тонкие серые кусочки (по высоте до 7 px) — выкидываем; искры (яркие) остаются
    lab2, n2 = ndimage.label(fgm)
    for i, sl in enumerate(ndimage.find_objects(lab2), start=1):
        part = lab2[sl] == i
        col = ci[sl][part].mean(0)
        grayish = np.abs(col - np.array([62, 69, 77])).max() <= 35 or np.abs(col - bgc).max() <= 35
        if (sl[0].stop - sl[0].start) <= 7 and grayish:
            fgm[sl][part] = False
    # строки линий у самой фигуры: пиксели цвета линии на этих строках, касающиеся фона
    for y in line_rows:
        for yy in (y - 2, y - 1, y, y + 1, y + 2):
            if 0 <= yy < fgm.shape[0]:
                lin = np.abs(ci[yy] - np.array([62, 69, 77])).max(1) <= 22
                fgm[yy] &= ~(lin & ~ndimage.binary_erosion(fgm[yy], iterations=3))
    lab3, n3 = ndimage.label(fgm)
    if n3 > 1:
        sizes = ndimage.sum(fgm, lab3, range(1, n3 + 1))
        big = sizes.max()
        for i, sz in enumerate(sizes, start=1):
            part = lab3 == i
            bright = ci[part].max(1).mean() > 140
            if sz < big and sz < 60 and not bright:
                fgm[part] = False
    return to_rgba(crop, ~fgm), fgm


def hero_anim():
    """Лист героя: 0 — к нам, 1 — спиной, 2 — профиль (стоит), 3–6 ходьба, 7–10 бег, 11–14 удар молотом.
    Все кадры смотрят вправо (влево — отражение в игре). Кадр FW×FH, ноги на нижней строке."""
    FW, FH = 100, 100
    frames = []
    # статичные виды из первого листа (высота 88)
    st = Image.open(os.path.join(SPR, 'hero.png'))
    sw = st.width // 4
    for i in (0, 3, 1):
        f = st.crop((i * sw, 0, (i + 1) * sw, st.height))
        frames.append((f, f.width / 2.0))
    a = np.asarray(Image.open(os.path.join(REF, 'hero_anim_ref.png')).convert('RGB'))
    line_rows = [75, 135, 136, 187, 250, 321, 377, 378, 429, 483, 484, 559, 616, 664, 718, 719]
    rows = {'walk': (60, 262, [(129, 281), (451, 562), (747, 900), (1063, 1183)]),
            'run': (300, 495, [(110, 290), (425, 602), (735, 903), (1039, 1211)]),
            'build': (540, 732, [(114, 283), (438, 597), (730, 926), (1041, 1237)])}
    k = None
    for name in ('walk', 'run', 'build'):
        y0, y1, segs = rows[name]
        for (x0, x1) in segs:
            crop = a[y0:y1, x0 - 6:x1 + 6]
            lr = [y - y0 for y in line_rows if y0 <= y < y1]
            rgba, fgm = _cut_figure(crop, lr)
            # крупнейший кусок + всё, что рядом (искры удара оставляем)
            ys, xs = np.nonzero(fgm)
            rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            fg = fgm[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            if k is None:
                k = 88.0 / fg.shape[0]  # первая фигура ходьбы = 88 px, как статичные виды
            h, w = fg.shape
            img = shrink(rgba, (max(1, round(w * k)), max(1, round(h * k))))
            # опорная точка по X — середина корпуса (строки 30–60 % высоты)
            band = fg[int(h * 0.3):int(h * 0.6)]
            cx = np.nonzero(band)[1].mean() * k
            frames.append((img, cx))
    # 15–18 ходьба вверх, 19–22 бег вверх, 23–26 ходьба вниз, 27–30 бег вниз (второй лист)
    b = np.asarray(Image.open(os.path.join(REF, 'hero_updown_ref.png')).convert('RGB'))
    lr2 = [68, 133, 199, 247, 312, 377, 426, 491, 556, 557, 605, 666, 728]
    k2 = 88.0 / 143.0  # фигура «ходьба вниз» = 88 px, как вид спереди
    ud = [(60, 207, [(161, 274), (462, 567), (777, 883), (1086, 1175)]),
          (240, 385, [(158, 279), (458, 578), (763, 879), (1065, 1182)]),
          (418, 566, [(167, 267), (471, 568), (777, 878), (1083, 1182)]),
          (597, 736, [(156, 275), (462, 582), (766, 878), (1074, 1190)])]
    for (y0, y1, segs) in ud:
        for (x0, x1) in segs:
            crop = b[y0:y1, x0 - 6:x1 + 6]
            rgba, fgm = _cut_figure(crop, [y - y0 for y in lr2 if y0 <= y < y1])
            ys, xs = np.nonzero(fgm)
            rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            fg = fgm[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            h, w = fg.shape
            img = shrink(rgba, (max(1, round(w * k2)), max(1, round(h * k2))))
            band = fg[int(h * 0.15):int(h * 0.6)]
            frames.append((img, np.nonzero(band)[1].mean() * k2))
    sheet = Image.new('RGBA', (FW * len(frames), FH), (0, 0, 0, 0))
    for i, (img, cx) in enumerate(frames):
        x = i * FW + round(FW / 2 - cx)
        y = FH - 2 - img.height
        sheet.alpha_composite(img, (max(i * FW, x), max(0, y)))
    # финальная чистка: тонкие горизонтальные полоски цвета направляющих линий
    arr = np.asarray(sheet).copy()
    for _ in range(3):
        rgb = arr[..., :3].astype(int)
        op = arr[..., 3] > 0
        linelike = op & (rgb[..., 2] - rgb[..., 0] >= 6) & (rgb.max(2) < 110) & (np.abs(rgb[..., 0] - rgb[..., 1]) < 18)
        above = np.zeros_like(op); above[1:] = op[:-1]
        below = np.zeros_like(op); below[:-1] = op[1:]
        thin = linelike & (~above | ~below)
        run = thin.copy()
        run[:, 1:-1] = thin[:, 1:-1] & (thin[:, :-2] | thin[:, 2:])
        arr[run, 3] = 0
    Image.fromarray(arr).save(os.path.join(SPR, 'hero_anim.png'))
    print('hero_anim frames', len(frames), 'scale %.3f' % k)


def _cut_box(a, box, tol=10):
    x0, y0, x1, y1 = box
    crop = a[y0 - 4:y1 + 4, x0 - 4:x1 + 4]
    mask = cut_bg(crop, tol)
    mask = ~ndimage.binary_fill_holes(~mask)
    rgba = to_rgba(crop, mask)
    ys, xs = np.nonzero(~mask)
    return rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def base_tower():
    """Главная Башня (цель зомби): высота 104 px (на экране 52 мира — флаг не заходит под кнопки HUD)."""
    a = np.asarray(Image.open(os.path.join(REF, 'base_tower_ref.png')).convert('RGB'))
    rgba = _cut_box(a, (217, 126, 644, 997))
    h, w = rgba.shape[:2]
    H = 104
    shrink(rgba, (round(w * H / h), H)).save(os.path.join(SPR, 'base_tower.png'))


def buttons():
    """Квадратные кнопки: назад, настройки, выход. 64 px (кнопка 32 мира) и 44 px (22 мира)."""
    a = np.asarray(Image.open(os.path.join(REF, 'buttons_ref.png')).convert('RGB'))
    for box, n in (((170, 237, 456, 520), 'back'), ((529, 237, 815, 521), 'settings'), ((888, 237, 1174, 521), 'exit')):
        rgba = _cut_box(a, box)
        shrink(rgba, (64, 64)).save(os.path.join(UI, 'btn_%s.png' % n))
        shrink(rgba, (44, 44)).save(os.path.join(UI, 'btn_%s_small.png' % n))


if __name__ == '__main__':
    menu_icons(); currency(); hero(); hero_anim(); base_tower(); buttons()
    print('ok')
