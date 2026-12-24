import sys, zipfile, collections
from lxml import etree
sys.stdout.reconfigure(encoding='utf-8')
SRC=r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx'
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
z=zipfile.ZipFile(SRC); root=etree.fromstring(z.read('word/document.xml')); body=root.find(W+'body')
def ptext(el): return ''.join(t.text or '' for t in el.iter(W+'t'))
def walk(el, path):
    for idx,ch in enumerate(el):
        tag=etree.QName(ch).localname
        if tag=='tbl': yield ch, path+(idx,)
        if tag in ('tc','tr','body','txbxContent','sdt','sdtContent','tbl'):
            yield from walk(ch, path+(idx,))
tables=list(walk(body,()))
for ti in [1,3,4,5,6,8]:
    tbl,path=tables[ti]
    print(f'\n=== T{ti} path={path} ===')
    cnt=collections.Counter()
    for tr in tbl.findall(W+'tr'):
        for tc in tr.findall(W+'tc'):
            for p in tc.findall(W+'p'):
                pPr=p.find(W+'pPr')
                sp=pPr.find(W+'spacing') if pPr is not None else None
                jc=pPr.find(W+'jc') if pPr is not None else None
                for r in p.findall(W+'r'):
                    rPr=r.find(W+'rPr')
                    fonts=rPr.find(W+'rFonts') if rPr is not None else None
                    sz=rPr.find(W+'sz') if rPr is not None else None
                    b=rPr.find(W+'b') if rPr is not None else None
                    key=(
                        fonts.get(W+'ascii') if fonts is not None else None,
                        fonts.get(W+'eastAsia') if fonts is not None else None,
                        sz.get(W+'val') if sz is not None else None,
                        b is not None,
                        sp.get(W+'line') if sp is not None else None,
                        sp.get(W+'lineRule') if sp is not None else None,
                        jc.get(W+'val') if jc is not None else None,
                    )
                    if r.find(W+'t') is not None: cnt[key]+=len(r.find(W+'t').text or '')
    for k,v in cnt.most_common():
        print(v,k)
    # print header cell runs full
    tr0=tbl.findall(W+'tr')[0]
    for ci,tc in enumerate(tr0.findall(W+'tc')[:2]):
        print('header cell',ci,etree.tostring(tc,encoding='unicode')[:1200])