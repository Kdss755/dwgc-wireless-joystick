import sys, zipfile
from pathlib import Path
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')
p = Path(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx')
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def q(t): return W + t
with zipfile.ZipFile(p) as z:
    parts = {n: z.read(n) for n in z.namelist()}
root = etree.fromstring(parts['word/document.xml'])
body = root.find(q('body'))
top = [c for c in body if etree.QName(c).localname == 'tbl']
nts = [n for n in top[1].iter(q('tbl')) if n is not top[1]]
t = nts[1]  # 表2.1（续）, 10 rows
trs = t.findall(q('tr'))
assert len(trs) == 10
for tr in trs:
    h = tr.find(q('trPr')).find(q('trHeight'))
    old = int(h.get(q('val')))
    new = max(312, old - 40)
    h.set(q('val'), str(new))
    print('trHeight', old, '->', new)
parts['word/document.xml'] = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as zo:
    for n, data in parts.items():
        zo.writestr(n, data)
print('tuned')