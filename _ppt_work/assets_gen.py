import os
from PIL import Image, ImageEnhance

SRC = r'd:\DWGC\开题报告PPT\assets'
OUT = r'd:\DWGC\_ppt_work\gen'
os.makedirs(OUT, exist_ok=True)


def pixel_mosaic(src_path, cells_w, cells_h, sat=1.08, contrast=1.03, palette_n=12):
    im = Image.open(src_path).convert('RGB')
    w, h = im.size
    target_ratio = cells_w / cells_h
    src_ratio = w / h
    if src_ratio > target_ratio:
        nw = int(h * target_ratio)
        x0 = (w - nw) // 2
        im = im.crop((x0, 0, x0 + nw, h))
    else:
        nh = int(w / target_ratio)
        y0 = (h - nh) // 2
        im = im.crop((0, y0, w, y0 + nh))
    small = im.resize((cells_w, cells_h), Image.LANCZOS)
    small = ImageEnhance.Color(small).enhance(sat)
    small = ImageEnhance.Contrast(small).enhance(contrast)
    if palette_n:
        small = small.quantize(colors=palette_n, method=Image.MEDIANCUT).convert('RGB')
    return small


def bar(img, color, size=8):
    """overlay faint grid lines every `size` px to sell the pixel grid"""
    from PIL import ImageDraw
    im = img.copy()
    d = ImageDraw.Draw(im)
    w, h = im.size
    for x in range(0, w, size):
        if x % (size * 2) == 0:
            d.rectangle([x, 0, x + size - 1, h], outline=None)
    return im


if __name__ == '__main__':
    jobs = [
        ('photo_cover.jpg', 44, 60, 'm_cov'),
        ('photo_board.jpg', 34, 60, 'm_brd'),
        ('photo_joystick.jpg', 38, 54, 'm_joy'),
        ('photo_breadboard.jpg', 110, 26, 'm_strip'),
    ]
    tiles = []
    for name, cw, ch, tag in jobs:
        p = os.path.join(SRC, name)
        sm = pixel_mosaic(p, cw, ch)
        # preview at 12x
        prev = sm.resize((cw * 12, ch * 12), Image.NEAREST)
        prev.save(os.path.join(OUT, tag + '_preview.png'))
        print(tag, sm.size, prev.size)
