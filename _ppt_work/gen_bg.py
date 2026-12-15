import os
from PIL import Image, ImageDraw

OUT = r'd:\DWGC\_ppt_work\gen'

PAPER = (253, 248, 242)
GRID = (222, 208, 196)
INK = (20, 16, 26)
SCHOOL = (148, 25, 106)


def base_grid(bgcolor, gridcolor, alpha):
    W, H = 2560, 1440
    im = Image.new('RGBA', (W, H), bgcolor + (255,))
    d = ImageDraw.Draw(im)
    for x in range(0, W + 1, 64):
        d.rectangle([x, 0, x, H], fill=gridcolor + (alpha,))
    for y in range(0, H + 1, 64):
        d.rectangle([0, y, W, y], fill=gridcolor + (alpha,))
    return im


def ground_dither(im, cell=32, rows=2, color=SCHOOL, alpha=60):
    W, H = im.size
    d = ImageDraw.Draw(im)
    for j in range(rows):
        y = H - (j + 1) * cell
        for i in range(0, W // cell + 1):
            if (i + j) % 2 == 0:
                d.rectangle([i * cell, y, i * cell + cell - 1, y + cell - 1],
                            fill=color + (alpha,))
    return im


if __name__ == '__main__':
    im = base_grid(PAPER, GRID, 130)
    im.convert('RGB').save(os.path.join(OUT, 'bg_content.png'))
    print('content ok')

    im = base_grid(PAPER, GRID, 130)
    ground_dither(im, 24, 1, SCHOOL, 45)
    im.convert('RGB').save(os.path.join(OUT, 'bg_cover.png'))
    print('cover ok')

    im = base_grid(INK, (46, 38, 54), 255)
    ground_dither(im, 24, 1, SCHOOL, 95)
    im.convert('RGB').save(os.path.join(OUT, 'bg_section.png'))
    print('section ok')
