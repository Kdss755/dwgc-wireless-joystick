import sys, zipfile, os
from pathlib import Path
from lxml import etree
sys.stdout.reconfigure(encoding='utf-8')
SRC = r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx'
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
z=zipfile.ZipFile(SRC)
root=etree.fromstring(z.read('word/document.xml'))
body=root.find(W+'body')
def ptext(el): return ''.join(t.text or '' for t in el.iter(W+'t'))

print('=== ALL TABLES RECURSIVE ===')
def walk(el, path):
    for idx,ch in enumerate(el):
        tag=etree.QName(ch).localname
        if tag=='tbl':
            yield ch, path+(idx,)
        if tag in ('tc','body','txbxContent','sdt','sdtContent','tbl'):
            yield from walk(ch, path+(idx,))

def border_summary(tbl):
    tblPr=tbl.find(W+'tblPr')
    out={}
    if tblPr is not None:
        b=tblPr.find(W+'tblBorders')
        if b is not None:
            for e in b:
                out[etree.QName(e).localname]=(e.get(W+'val'),e.get(W+'sz'))
        jc=tblPr.find(W+'jc'); out['jc']=jc.get(W+'val') if jc is not None else None
        w=tblPr.find(W+'tblW'); out['w']=(w.get(W+'w'),w.get(W+'type')) if w is not None else None
        lay=tblPr.find(W+'tblLayout'); out['layout']=lay.get(W+'type') if lay is not None else None
        st=tblPr.find(W+'tblStyle'); out['style']=st.get(W+'val') if st is not None else None
    return out

for ti,(tbl,path) in enumerate(walk(body,())):
    trs=tbl.findall(W+'tr')
    print(f'\nT{ti} path={path} rows={len(trs)} borders={border_summary(tbl)}')
    for ri,tr in enumerate(trs):
        trPr=tr.find(W+'trPr')
        hdr = trPr is not None and trPr.find(W+'tblHeader') is not None
        cant = trPr is not None and trPr.find(W+'cantSplit') is not None
        h=None
        if trPr is not None:
            e=trPr.find(W+'trHeight')
            if e is not None: h=(e.get(W+'val'),e.get(W+'hRule'))
        tcs=tr.findall(W+'tc')
        texts=[ptext(tc).strip().replace('\n',' ')[:36] for tc in tcs]
        print(f'  R{ri} h={h} hdr={hdr} cant={cant} cells={len(tcs)} | {texts}')
        if ri==0:
            tc=tcs[0]; tcPr=tc.find(W+'tcPr')
            if tcPr is not None:
                tcb=tcPr.find(W+'tcBorders')
                if tcb is not None:
                    print('   tc0 borders:', {etree.QName(e).localname:(e.get(W+'val'),e.get(W+'sz')) for e in tcb})
                va=tcPr.find(W+'vAlign')
                print('   tc0 vAlign:', va.get(W+'val') if va is not None else None)

print('\n=== SECTION 2.1 PARAS 60-90 ===')
ps=list(body.iter(W+'p'))
for i in range(55,91):
    p=ps[i]
    t=ptext(p)
    pPr=p.find(W+'pPr')
    info=[]
    if pPr is not None:
        ind=pPr.find(W+'ind'); sp=pPr.find(W+'spacing'); jc=pPr.find(W+'jc'); st=pPr.find(W+'pStyle')
        if ind is not None: info.append('ind='+str({etree.QName(k).localname:v for k,v in ind.attrib.items()}))
        if sp is not None: info.append('sp='+str({etree.QName(k).localname:v for k,v in sp.attrib.items()}))
        if jc is not None: info.append('jc='+jc.get(W+'val'))
        if st is not None: info.append('style='+st.get(W+'val'))
    print(f'P{i} [{";".join(info)}] {t[:300]}')

print('\n=== IMAGE FILES ===')
out=Path(r'D:\DWGC\_t\figcheck\imgs20261224'); out.mkdir(exist_ok=True)
for n in ['word/media/image1.png','word/media/image2.png','word/media/image3.png']:
    if n in z.namelist():
        data=z.read(n); fp=out/Path(n).name; fp.write_bytes(data); print(n,len(data),fp)
print('rels:')
print(z.read('word/_rels/document.xml.rels').decode('utf-8')[:3000])