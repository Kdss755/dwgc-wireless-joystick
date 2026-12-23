import sys
from xml.etree import ElementTree as ET
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
WP = 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
ns = {'w': W, 'a': A, 'r': R, 'wp': WP}
sys.stdout.reconfigure(encoding='utf-8')
p = sys.argv[1]
root = ET.parse(p).getroot()

def para_info(el, idx):
    txt = ''.join(x.text or '' for x in el.iter('{%s}t' % W))
    blips = [b.get('{%s}embed' % R) for b in el.iter('{%s}blip' % A)]
    exts = []
    for ext in el.iter('{%s}extent' % WP):
        exts.append((ext.get('cx'), ext.get('cy')))
    docpr = [(d.get('name'), d.get('descr')) for d in el.iter('{%s}docPr' % WP)]
    st = el.find('w:pPr/w:pStyle', ns)
    style = st.get('{%s}val' % W) if st is not None else ''
    jc = el.find('w:pPr/w:jc', ns)
    jcv = jc.get('{%s}val' % W) if jc is not None else ''
    return txt, blips, exts, docpr, style, jcv

def walk(el, path):
    for i, child in enumerate(el):
        tag = child.tag.split('}')[1]
        if tag == 'p':
            txt, blips, exts, docpr, style, jcv = para_info(child, i)
            if blips or txt.strip():
                flag = ' <<IMG %s ext=%s name=%s>>' % (','.join(blips), exts, docpr) if blips else ''
                print('%s P%d [style=%s jc=%s] %s%s' % (path, i, style, jcv, txt[:120], flag))
        elif tag == 'tbl':
            for ri, tr in enumerate(child.findall('w:tr', ns)):
                for ci, tc in enumerate(tr.findall('w:tc', ns)):
                    walk(tc, path + '/tbl%d' % ri)
        elif tag == 'sdt':
            c = child.find('w:sdtContent', ns)
            if c is not None:
                walk(c, path)

body = root.find('w:body', ns)
walk(body, '')