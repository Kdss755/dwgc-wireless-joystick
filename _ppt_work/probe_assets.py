from PIL import Image
from collections import Counter
import os, sys

base = r'd:\DWGC\开题报告PPT\assets'
for n in ['校徽_重庆科技大学.png', 'logo_cqust.png', 'logo_college.png', 'pix_logo_w.png', 'pix_logo_ink.png', 'pix_logo_w_soft.png', 'bg_pixel_content.png', 'bg_pixel_tint.png']:
    p = os.path.join(base, n)
    if not os.path.exists(p):
        print(n, 'MISSING'); continue
    im = Image.open(p)
    print('---', n, im.mode, im.size)
    im2 = im.convert('RGBA')
    px = list(im2.getdata())
    cnt = Counter([c for c in px if c[3] > 40])
    print('  top:', [('#%02X%02X%02X' % c[:3], v) for c, v in cnt.most_common(6)])
    op = sum(1 for c in px if c[3] > 40)
    print('  opaque ratio: %.2f' % (op / len(px)))
