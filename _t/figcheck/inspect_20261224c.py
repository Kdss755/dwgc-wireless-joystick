import sys, zipfile
from lxml import etree
sys.stdout.reconfigure(encoding='utf-8')
SRC=r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx'
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
z=zipfile.ZipFile(SRC); root=etree.fromstring(z.read('word/document.xml')); body=root.find(W+'body')
def ptext(el): return ''.join(t.text or '' for t in el.iter(W+'t'))
def walk(el, path):
    for idx,ch in enumerate(el):
        tag=etree.QName(ch).localname
        if tag=='tbl':
            yield ch, path+(idx,)
        if tag in ('tc','tr','body','txbxContent','sdt','sdtContent','tbl'):
            yield from walk(ch, path+(idx,))
def bs(tbl):
    tp=tbl.find(W+'tblPr'); out={}
    if tp is not None:
        b=tp.find(W+'tblBorders')
        if b is not None: out['borders']={etree.QName(e).localname:(e.get(W+'val'),e.get(W+'sz')) for e in b}
        for key,tag,att in [('jc','jc','val'),('layout','tblLayout','type'),('style','tblStyle','val')]:
            e=tp.find(W+tag); out[key]=e.get(W+att) if e is not None else None
        w=tp.find(W+'tblW'); out['w']=(w.get(W+'w'),w.get(W+'type')) if w is not None else None
        cm=tp.find(W+'tblCellMar'); out['cellMar']={etree.QName(e).localname:(e.get(W+'w'),e.get(W+'type')) for e in cm} if cm is not None else None
    return out
for ti,(tbl,path) in enumerate(walk(body,())):
    trs=tbl.findall(W+'tr')
    print(f'\nT{ti} path={path} rows={len(trs)} {bs(tbl)}')
    for ri,tr in enumerate(trs):
        trPr=tr.find(W+'trPr'); hdr=trPr is not None and trPr.find(W+'tblHeader') is not None; cant=trPr is not None and trPr.find(W+'cantSplit') is not None
        h=None
        if trPr is not None:
            e=trPr.find(W+'trHeight')
            if e is not None: h=(e.get(W+'val'),e.get(W+'hRule'))
        tcs=tr.findall(W+'tc')
        texts=[ptext(tc).strip().replace('\n',' ')[:28] for tc in tcs]
        print(f'  R{ri} h={h} hdr={hdr} cant={cant} cells={len(tcs)} | {texts}')
        if ri in (0,1):
            for ci,tc in enumerate(tcs[:2]):
                tcPr=tc.find(W+'tcPr'); tcb=tcPr.find(W+'tcBorders') if tcPr is not None else None
                v={etree.QName(e).localname:(e.get(W+'val'),e.get(W+'sz')) for e in tcb} if tcb is not None else None
                va=tcPr.find(W+'vAlign').get(W+'val') if tcPr is not None and tcPr.find(W+'vAlign') is not None else None
                mar=tcPr.find(W+'tcMar') if tcPr is not None else None
                print(f'    tc{ci} vAlign={va} borders={v} mar={etree.tostring(mar,encoding="unicode")[:200] if mar is not None else None}')