import os
from PIL import Image, ImageDraw

OUT = r'd:\DWGC\_ppt_work\gen'
os.makedirs(OUT, exist_ok=True)

INK = (20, 16, 26, 255)
SCHOOL = (148, 25, 106, 255)
PAPER = (253, 248, 242, 255)

G = 16  # icon grid


def new():
    im = Image.new('RGBA', (G, G), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def r(d, x, y, w, h, c):
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=c)


def icon_joystick(c):
    im, d = new()
    r(d, 6, 1, 4, 1, c)
    r(d, 5, 2, 6, 2, c)
    r(d, 6, 4, 4, 1, c)
    r(d, 7, 5, 2, 5, c)
    r(d, 3, 10, 10, 1, c)
    r(d, 2, 11, 12, 3, c)
    r(d, 4, 14, 8, 1, c)
    return im


def icon_chip(c):
    im, d = new()
    for x in (4, 7, 10):
        r(d, x, 1, 2, 2, c)
        r(d, x, 13, 2, 2, c)
    for y in (4, 7, 10):
        r(d, 1, y, 2, 2, c)
        r(d, 13, y, 2, 2, c)
    r(d, 3, 3, 10, 10, c)
    r(d, 5, 5, 6, 6, (0, 0, 0, 0))
    return im


def icon_wave(c):
    im, d = new()
    bars = [(2, 6), (5, 10), (8, 13), (11, 9)]
    for x, h in bars:
        r(d, x, 14 - h, 2, h, c)
    r(d, 1, 15, 14, 1, c)
    return im


def icon_target(c):
    im, d = new()
    r(d, 3, 1, 10, 1, c); r(d, 3, 14, 10, 1, c)
    r(d, 1, 3, 1, 10, c); r(d, 14, 3, 1, 10, c)
    r(d, 2, 2, 2, 2, c); r(d, 12, 2, 2, 2, c)
    r(d, 2, 12, 2, 2, c); r(d, 12, 12, 2, 2, c)
    r(d, 6, 6, 4, 4, c)
    r(d, 7, 1, 2, 2, c); r(d, 7, 13, 2, 2, c)
    r(d, 1, 7, 2, 2, c); r(d, 13, 7, 2, 2, c)
    return im


def icon_clock(c):
    im, d = new()
    r(d, 4, 1, 8, 1, c); r(d, 4, 14, 8, 1, c)
    r(d, 2, 2, 2, 2, c); r(d, 12, 2, 2, 2, c)
    r(d, 2, 12, 2, 2, c); r(d, 12, 12, 2, 2, c)
    r(d, 1, 4, 1, 8, c); r(d, 14, 4, 1, 8, c)
    r(d, 7, 4, 2, 5, c)
    r(d, 9, 8, 3, 2, c)
    return im


def icon_battery(c):
    im, d = new()
    r(d, 1, 3, 2, 10, c)
    r(d, 3, 3, 11, 2, c)
    r(d, 3, 11, 11, 2, c)
    r(d, 13, 6, 2, 4, c)
    r(d, 5, 6, 2, 4, c)
    r(d, 8, 6, 2, 4, c)
    return im


def icon_wifi(c):
    im, d = new()
    r(d, 6, 12, 4, 3, c)
    for y, w in ((9, 4), (6, 8), (3, 12)):
        x = (16 - w) // 2
        r(d, x, y, w, 1, c)
    r(d, 2, 4, 1, 2, c); r(d, 13, 4, 1, 2, c)
    r(d, 4, 7, 1, 2, c); r(d, 11, 7, 1, 2, c)
    return im


def icon_doc(c):
    im, d = new()
    r(d, 3, 1, 9, 14, c)
    r(d, 5, 4, 5, 1, (0, 0, 0, 0))
    r(d, 5, 7, 5, 1, (0, 0, 0, 0))
    r(d, 5, 10, 4, 1, (0, 0, 0, 0))
    return im


ICONS = {
    'joystick': icon_joystick,
    'chip': icon_chip,
    'wave': icon_wave,
    'target': icon_target,
    'clock': icon_clock,
    'battery': icon_battery,
    'wifi': icon_wifi,
    'doc': icon_doc,
}

if __name__ == '__main__':
    for j, col in enumerate([INK, SCHOOL, (255, 255, 255, 255)]):
        for k, fn in ICONS.items():
            fn(col).resize((96, 96), Image.NEAREST).save(
                os.path.join(OUT, 'ic_%s_%d.png' % (k, j)))
    print('icons ok')

