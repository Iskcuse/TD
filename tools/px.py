# Мини-библиотека пиксель-арта: рисуем фигуры, потом автоконтур.
from PIL import Image, ImageDraw
import random, math

OUT = (24, 20, 28, 255)

def hexc(h, a=255):
    h = h.lstrip('#'); return (int(h[0:2],16), int(h[2:4],16), int(h[4:6],16), a)

class Canvas:
    def __init__(s, w, h):
        s.im = Image.new('RGBA', (w, h), (0,0,0,0)); s.d = ImageDraw.Draw(s.im); s.w=w; s.h=h
    def px(s, x, y, c):
        if 0 <= x < s.w and 0 <= y < s.h: s.im.putpixel((int(x), int(y)), c)
    def rect(s, x0, y0, x1, y1, c): s.d.rectangle([x0, y0, x1, y1], fill=c)
    def ell(s, x0, y0, x1, y1, c): s.d.ellipse([x0, y0, x1, y1], fill=c)
    def poly(s, pts, c): s.d.polygon(pts, fill=c)
    def line(s, pts, c, w=1): s.d.line(pts, fill=c, width=w)
    def get(s, x, y):
        if 0 <= x < s.w and 0 <= y < s.h: return s.im.getpixel((x, y))
        return (0,0,0,0)
    def outline(s, c=OUT):
        src = s.im.copy(); W, H = s.w, s.h
        for y in range(H):
            for x in range(W):
                if src.getpixel((x, y))[3] == 0:
                    for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                        xx, yy = x+dx, y+dy
                        if 0 <= xx < W and 0 <= yy < H and src.getpixel((xx, yy))[3] > 0:
                            s.im.putpixel((x, y), c); break
    def shade_edges(s, light, dark, base):
        """Пиксели цвета base: верх-лево светлее, низ-право темнее (по соседям-прозрачным)."""
        src = s.im.copy()
        for y in range(s.h):
            for x in range(s.w):
                p = src.getpixel((x, y))
                if p[:3] != base[:3] or p[3] == 0: continue
                up = src.getpixel((x, y-1))[3] == 0 if y > 0 else True
                lf = src.getpixel((x-1, y))[3] == 0 if x > 0 else True
                dn = src.getpixel((x, y+1))[3] == 0 if y < s.h-1 else True
                rt = src.getpixel((x+1, y))[3] == 0 if x < s.w-1 else True
                if up or lf: s.im.putpixel((x, y), light)
                elif dn or rt: s.im.putpixel((x, y), dark)
    def paste(s, other, x, y):
        s.im.alpha_composite(other.im if isinstance(other, Canvas) else other, (x, y))
    def flip(s):
        c = Canvas(s.w, s.h); c.im = s.im.transpose(Image.FLIP_LEFT_RIGHT); return c
    def save(s, path, scale=1):
        im = s.im if scale == 1 else s.im.resize((s.w*scale, s.h*scale), Image.NEAREST)
        im.save(path)

def sheet(frames):
    w = sum(f.w for f in frames); h = max(f.h for f in frames)
    c = Canvas(w, h); x = 0
    for f in frames: c.paste(f, x, h - f.h); x += f.w
    return c
