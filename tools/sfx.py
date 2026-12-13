## Звуки и музыка, синтез с нуля (8-бит стиль). Запуск: python tools/sfx.py
import os, wave, math
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'audio')
SR = 22050
rng = np.random.default_rng(1)


def t_(d):
    return np.arange(int(SR * d)) / SR


def env(n, a=0.005, r=None, curve=2.0):
    e = np.ones(n)
    na = max(1, int(SR * a))
    e[:na] = np.linspace(0, 1, na)
    tail = np.linspace(1, 0, n - na) ** curve
    e[na:] = tail
    return e


def square(freq, d, duty=0.5):
    t = t_(d)
    f = np.broadcast_to(freq, t.shape) if np.ndim(freq) else np.full(t.shape, freq)
    ph = np.cumsum(f) / SR
    return np.where((ph % 1.0) < duty, 1.0, -1.0)


def tri(freq, d):
    t = t_(d)
    f = np.broadcast_to(freq, t.shape) if np.ndim(freq) else np.full(t.shape, freq)
    ph = np.cumsum(f) / SR
    return 2 * np.abs(2 * (ph % 1.0) - 1) - 1


def noise(d, step=1):
    n = int(SR * d)
    x = rng.uniform(-1, 1, n // step + 1)
    return np.repeat(x, step)[:n]


def lowpass(x, k):
    if k <= 1: return x
    return np.convolve(x, np.ones(k) / k, mode='same')


def save(name, x, vol=0.7, sub='sfx'):
    x = np.asarray(x, float)
    peak = np.max(np.abs(x)) or 1
    x = x / peak * vol
    d = os.path.join(OUT, sub); os.makedirs(d, exist_ok=True)
    with wave.open(os.path.join(d, name + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def sweep(f0, f1, d, shape='exp'):
    t = t_(d) / d
    return f0 * (f1 / f0) ** t if shape == 'exp' else f0 + (f1 - f0) * t


def sfx():
    d = 0.35
    boom = lowpass(noise(d, 3), 6) * env(len(t_(d)), 0.002, curve=3)
    thump = square(sweep(140, 40, d), d) * env(len(t_(d)), 0.002, curve=4) * 0.8
    save('shot_cannon', boom + thump, 0.55)
    d = 0.12
    save('shot_aa', square(sweep(1400, 500, d), d, 0.25) * env(len(t_(d)), 0.001, curve=2) + noise(d, 2) * 0.2 * env(len(t_(d)), 0.001, curve=6), 0.32)
    d = 0.5
    ex = lowpass(noise(d, 4), 8) * env(len(t_(d)), 0.002, curve=2.5)
    ex += square(sweep(90, 30, d), d) * env(len(t_(d)), 0.002, curve=3) * 0.6
    save('explode', ex, 0.6)
    d = 0.06
    save('hit', noise(d, 2) * env(len(t_(d)), 0.001, curve=3) + square(sweep(600, 200, d), d, 0.5) * 0.3 * env(len(t_(d)), 0.001), 0.3)
    d = 0.14
    save('flak', lowpass(noise(d, 2), 3) * env(len(t_(d)), 0.001, curve=3), 0.3)
    d = 0.22
    sq = square(sweep(320, 70, d), d, 0.5) * env(len(t_(d)), 0.002, curve=2)
    save('die', sq + lowpass(noise(d, 3), 4) * 0.5 * env(len(t_(d)), 0.002, curve=3), 0.4)
    d = 0.6
    save('die_big', square(sweep(160, 30, d), d) * env(len(t_(d)), 0.005, curve=2) + lowpass(noise(d, 5), 10) * env(len(t_(d)), 0.005, curve=2), 0.65)
    # монетка: две ноты
    a = square(988, 0.05, 0.5); b = square(1319, 0.14, 0.5) * env(len(t_(0.14)), 0.001, curve=2)
    save('coin', np.concatenate([a, b]), 0.25)
    d = 0.18
    save('build', lowpass(noise(d, 3), 5) * env(len(t_(d)), 0.002, curve=3) + square(sweep(200, 90, d), d) * 0.6 * env(len(t_(d)), 0.002, curve=3), 0.5)
    notes = [523, 659, 784, 1047]
    save('upgrade', np.concatenate([square(f, 0.06, 0.25) * env(len(t_(0.06)), 0.001, curve=1) for f in notes]), 0.3)
    save('sell', np.concatenate([square(f, 0.05, 0.5) * env(len(t_(0.05)), 0.001, curve=1) for f in (1047, 784, 1319)]), 0.25)
    d = 0.04
    save('click', square(880, d, 0.5) * env(len(t_(d)), 0.001, curve=2), 0.2)
    d = 0.08
    save('deny', square(110, d * 2, 0.5) * env(len(t_(d * 2)), 0.001, curve=1), 0.3)
    # рог начала волны
    d = 0.7
    f = 220 * (1 + 0.01 * np.sin(t_(d) * 30))
    horn = (square(f, d, 0.35) + square(f * 1.5, d, 0.35) * 0.5) * env(len(t_(d)), 0.06, curve=1.2)
    save('wave', lowpass(horn, 3), 0.4)
    d = 0.45
    save('base_hit', square(sweep(200, 60, d), d, 0.5) * env(len(t_(d)), 0.002, curve=2) + lowpass(noise(d, 4), 6) * 0.6 * env(len(t_(d)), 0.002, curve=3), 0.6)
    d = 1.2
    roar = lowpass(noise(d, 6), 14) * env(len(t_(d)), 0.15, curve=1.5) + square(sweep(70, 45, d), d) * 0.5 * env(len(t_(d)), 0.15, curve=1.5)
    save('boss', roar, 0.7)
    win = [523, 659, 784, 1047, 0, 784, 1047]
    save('victory', np.concatenate([square(f, 0.13, 0.25) * env(len(t_(0.13)), 0.003, curve=0.8) if f else np.zeros(len(t_(0.07))) for f in win]), 0.35)
    lose = [392, 370, 349, 262]
    save('defeat', np.concatenate([square(f, 0.25, 0.5) * env(len(t_(0.25)), 0.003, curve=0.7) for f in lose]), 0.35)


# ---------------------------------------------------------------- музыка

NOTE = {n: i for i, n in enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])}


def hz(name):
    # 'A4', 'C#3'
    n, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NOTE[n] + (o - 4) * 12 - 9) / 12)


def render(bpm, bars, chords, melody_fn, bass_oct=2, lead_duty=0.25, drums=True):
    beat = 60.0 / bpm
    step = beat / 4  # шестнадцатые
    total = int(SR * step * 16 * bars)
    out = np.zeros(total)

    def put(x, at):
        i = int(at * SR); j = min(total, i + len(x)); out[i:j] += x[:j - i]
    for bar in range(bars):
        root, kind = chords[bar % len(chords)]
        third = 3 if kind == 'm' else 4
        base = hz(root + str(bass_oct))
        # бас: восьмые, корень/квинта
        for k in range(8):
            f = base * (1.5 if k % 4 == 3 else 1.0)
            x = tri(f, step * 2) * env(len(t_(step * 2)), 0.003, curve=0.6) * 0.55
            put(x, (bar * 16 + k * 2) * step)
        # арпеджио
        arp = [0, third, 7, 12, 7, third]
        for k in range(16):
            f = base * 4 * 2 ** (arp[k % len(arp)] / 12)
            x = square(f, step, 0.125) * env(len(t_(step)), 0.002, curve=2) * 0.12
            put(x, (bar * 16 + k) * step)
        # мелодия
        for (pos, length, semis) in melody_fn(bar, root, kind):
            f = base * 4 * 2 ** (semis / 12)
            d = step * length
            vib = f * (1 + 0.006 * np.sin(t_(d) * 2 * math.pi * 5.5))
            x = square(vib, d, lead_duty) * env(len(t_(d)), 0.005, curve=0.9) * 0.2
            put(x, (bar * 16 + pos) * step)
        if drums:
            for k in range(16):
                at = (bar * 16 + k) * step
                if k in (0, 8, 10):
                    d = 0.12
                    put(square(sweep(150, 45, d), d) * env(len(t_(d)), 0.001, curve=3) * 0.5, at)
                if k in (4, 12):
                    d = 0.1
                    put(lowpass(noise(d, 2), 2) * env(len(t_(d)), 0.001, curve=3) * 0.3, at)
                if k % 2 == 1:
                    d = 0.03
                    put(noise(d, 1) * env(len(t_(d)), 0.001, curve=4) * 0.08, at)
    return out


def music():
    rng2 = np.random.default_rng(42)
    # бой: минор, бодро
    chords = [('A', 'm'), ('F', ''), ('C', ''), ('G', ''), ('A', 'm'), ('F', ''), ('D', 'm'), ('E', '')]
    scale_m = [0, 2, 3, 5, 7, 8, 10, 12, 14, 15]
    motifs = [[(0, 3, 7), (4, 2, 5), (6, 2, 3), (8, 4, 0), (12, 4, 3)],
              [(0, 2, 12), (2, 2, 10), (4, 4, 7), (8, 2, 5), (10, 2, 7), (12, 4, 3)],
              [(0, 4, 7), (4, 4, 8), (8, 2, 7), (10, 2, 5), (12, 4, 4)]]
    def mel(bar, root, kind):
        if bar % 8 < 2 and bar < 8: return []
        return motifs[(bar // 2) % len(motifs)]
    save('battle', render(132, 16, chords, mel), 0.55, 'music')
    # лобби: мажор, спокойно
    chords2 = [('C', ''), ('A', 'm'), ('F', ''), ('G', '')]
    motifs2 = [[(0, 6, 7), (6, 2, 9), (8, 8, 7)], [(0, 4, 4), (4, 4, 2), (8, 8, 0)],
               [(0, 6, 5), (6, 2, 4), (8, 8, 2)], [(0, 4, 7), (4, 4, 11), (8, 8, 12)]]
    def mel2(bar, root, kind):
        return [] if bar < 4 else motifs2[bar % 4]
    save('lobby', render(96, 16, chords2, mel2, lead_duty=0.5, drums=False), 0.5, 'music')


def sfx_towers():
    """Звуки башен Липун, Салютница, Лучемёт, Бомбарда."""
    d = 0.18  # Липун: «плевок» слизью — бульк вниз
    save('shot_slime', tri(sweep(520, 160, d), d) * env(len(t_(d)), 0.002, curve=1.5)
         + lowpass(noise(d, 3), 5) * 0.4 * env(len(t_(d)), 0.001, curve=4), 0.35)
    d = 0.12
    save('slime_hit', tri(sweep(300, 120, d), d) * env(len(t_(d)), 0.001, curve=2), 0.3)
    d = 0.4  # Салютница: ракета — шипение с подъёмом
    save('shot_rocket', lowpass(noise(d, 1), 2) * env(len(t_(d)), 0.01, curve=1.2) * 0.8
         + square(sweep(300, 900, d), d, 0.25) * 0.2 * env(len(t_(d)), 0.01, curve=2), 0.4)
    d = 0.5  # салют: хлопок и треск искр
    crack = np.zeros(len(t_(d)))
    for i in range(14):
        at = int(rng.uniform(0.03, 0.45) * SR); n = int(0.012 * SR)
        crack[at:at + n] += noise(0.012, 1)[:len(crack[at:at + n])] * 0.6
    save('rocket_hit', lowpass(noise(d, 2), 4) * env(len(t_(d)), 0.001, curve=4) + crack, 0.5)
    d = 0.25  # Лучемёт: гудящий разряд
    save('beam', (square(220, d, 0.5) * 0.4 + square(331, d, 0.25) * 0.3 + noise(d, 1) * 0.15)
         * env(len(t_(d)), 0.02, curve=0.6), 0.25)
    d = 0.3
    save('beam_ready', np.concatenate([square(f, 0.07, 0.25) * env(len(t_(0.07)), 0.001, curve=1) for f in (660, 880, 1320)]), 0.25)
    d = 0.35  # Бомбарда: глухой выстрел вверх
    save('bomb_fire', lowpass(noise(d, 4), 8) * env(len(t_(d)), 0.002, curve=2.5)
         + square(sweep(140, 50, d), d) * 0.7 * env(len(t_(d)), 0.002, curve=2), 0.6)
    d = 0.8  # свист падающей бомбы
    save('bomb_fall', tri(sweep(1800, 500, d), d) * env(len(t_(d)), 0.05, curve=0.3), 0.25)
    d = 1.1  # большой взрыв
    save('bomb_boom', lowpass(noise(d, 5), 10) * env(len(t_(d)), 0.002, curve=2.2)
         + square(sweep(90, 25, d), d) * 0.8 * env(len(t_(d)), 0.002, curve=1.8), 0.8)


if __name__ == '__main__':
    import sys
    if 'towers' in sys.argv:
        sfx_towers(); print('ok towers')
    else:
        sfx(); sfx_towers(); music(); print('ok')
