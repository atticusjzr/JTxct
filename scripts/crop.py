#!/usr/bin/env python3
"""把航照裁一小塊放大，格線上標的還是圖紙座標，陰影處可調亮。
用法：python3 scripts/crop.py x0 y0 x1 y1 [--bright 2] [--src out/航照.png] [--to out/裁.png]
每 10 px 一條細線，每 50 px 標數字。
"""
import argparse
from PIL import Image, ImageDraw, ImageEnhance, ImageFont
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('box', nargs=4, type=int); ap.add_argument('--bright', type=float, default=1)
ap.add_argument('--src', default='out/航照.png'); ap.add_argument('--to', default='out/裁.png')
o = ap.parse_args(); x0, y0, x1, y1 = o.box
if x1 <= x0 or y1 <= y0: ap.error('順序是 左 上 右 下')
z = max(2, min(8, 1500 // max(x1 - x0, y1 - y0)))
im = Image.open(o.src).convert('RGB').crop((x0 * 2, y0 * 2, x1 * 2, y1 * 2)).resize(((x1 - x0) * z, (y1 - y0) * z), Image.BICUBIC)
if o.bright != 1: im = im.point(lambda v: int(255 * (v / 255) ** (1 / o.bright))); im = ImageEnhance.Contrast(im).enhance(1.3)
d = ImageDraw.Draw(im, 'RGBA'); f = ImageFont.load_default(size=18)
for ax, a, b, L in ((0, x0, x1, im.height), (1, y0, y1, im.width)):
    for v in range(-(-a // 10) * 10, b, 10):
        p = (v - a) * z; d.line([(p, 0), (p, L)] if ax == 0 else [(0, p), (L, p)], fill=(255, 235, 0, 150 if v % 50 == 0 else 45))
        if v % 50 == 0:
            xy = (p + 3, 2) if ax == 0 else (2, p + 3); t = 'xy'[ax] + str(v); d.rectangle(d.textbbox(xy, t, font=f), fill=(0, 0, 0, 190)); d.text(xy, t, font=f, fill=(255, 255, 0, 255))
im.save(o.to); print(o.to, im.size, f'放大 {z} 倍')
