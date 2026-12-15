import sys
from pptx import Presentation
p = Presentation(sys.argv[1])
sl = p.slides[int(sys.argv[2])]
mode = sys.argv[3]
if mode == 'list':
    for i, sh in enumerate(sl.shapes):
        t = sh.text_frame.text[:30].replace('\n', ' ') if sh.has_text_frame else ''
        print(i, sh.shape_type, sh.name, '|', t)
else:
    i = int(mode)
    print(sl.shapes[i]._element.xml[:4000])
