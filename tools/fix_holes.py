## Латает «дыры» в спрайтах: прозрачные пиксели, со всех сторон окружённые телом спрайта
## (остались после вырезания фона из эталонных картинок). Мелкие дыры и основание башни —
## цветом ближайшего соседа; крупные просветы между опорами — тёмным полом платформы.
## Запуск: python tools/fix_holes.py tower_cannon:3 tower_aa:3 main_tower:2
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, 'assets', 'sprites')
FLOOR = np.array([0x2e, 0x30, 0x40, 255], np.uint8)
BASE_ROWS = 14  # нижние строки кадра — каменное основание, там всё сплошное


def fix(name, frames):
    path = os.path.join(SPR, name + '.png')
    a = np.asarray(Image.open(path).convert('RGBA')).copy()
    fw = a.shape[1] // frames
    total = 0
    for f in range(frames):
        fr = a[:, f * fw:(f + 1) * fw]
        solid = fr[..., 3] > 0
        holes = ndimage.binary_fill_holes(solid) & ~solid
        lab, n = ndimage.label(holes)
        # индекс ближайшего непрозрачного пикселя для каждого пикселя
        _, (iy, ix) = ndimage.distance_transform_edt(~solid, return_indices=True)
        for i in range(1, n + 1):
            m = lab == i
            ys, xs = np.nonzero(m)
            for y, x in zip(ys, xs):
                if m.sum() <= 8 or y >= fr.shape[0] - BASE_ROWS:
                    fr[y, x] = fr[iy[y, x], ix[y, x]]
                else:
                    fr[y, x] = FLOOR
            total += m.sum()
        a[:, f * fw:(f + 1) * fw] = fr
    Image.fromarray(a).save(path)
    print(name, 'filled', total)


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        n, k = arg.split(':')
        fix(n, int(k))
