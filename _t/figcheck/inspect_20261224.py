import sys, zipfile, os, json
from pathlib import Path
from lxml import etree
sys.stdout.reconfigure(encoding='utf-8')
SRC = r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx'
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
WP='{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'
z=zipfile.ZipFile(SRC)
root=etree.fromstring(z.read('word/document.xml'))
body=root.find(W+'body')

def ptext(el):
    return ''.join(t.text or '' for t in el.iter(W+'t'))

print('=== BODY CHILDREN ===')
for i,ch in enumerate(body):
    tag=etree.QName(ch).localname
    txt=ptext(ch).replace('\n',' ')[:70]
    print(i, tag, txt)

print('\n=== PARAGRAPHS AROUND 功能/八项 ===')
ps=list(body.iter(W+'p'))
for i,p in enumerate(ps):
    t=ptext(p).strip()
    if any(k in t for k in ['功能模块图','按此划分','八项功能','（1）','（2）','（3）','（4）','（5）','（6）','（7）','（8）']):
        print('P',i,'|',t[:500])

print('\n=== ALL TABLES ===')
def walk(el, path):
    for idx,ch in enumerate(el):
        tag=etree.QName(ch).localname
        if tag=='tbl':
            yield ch, path+(idx,)
        elif tag in ('tc','body','txbxContent','sdt','sdtContent'):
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
        cm=tblPr.find(W+'tblCellMar')
        if cm is not None:
            out['cellMar']={etree.QName(e).localname:(e.get(W+'w'),e.get(W+'type')) for e in cm}
    return out

for ti,(tbl,path) in enumerate(walk(body,())):
    trs=tbl.findall(W+'tr')
    print(f'\nTABLE {ti} path={path} rows={len(trs)}')
    print(' borders:', border_summary(tbl))
    for ri,tr in enumerate(trs[:4]):
        trPr=tr.find(W+'trPr')
        hdr = trPr is not None and trPr.find(W+'tblHeader') is not None
        cant = trPr is not None and trPr.find(W+'cantSplit') is not None
        h = None
        if trPr is not None:
            e=trPr.find(W+'trHeight')
            if e is not None: h=(e.get(W+'val'),e.get(W+'hRule'))
        tcs=tr.findall(W+'tc')
        texts=[ptext(tc).strip().replace('\n',' ')[:32] for tc in tcs]
        print(f'  R{ri} h={h} header={hdr} cantSplit={cant} cells={len(tcs)} | {texts}')
        if ri==0:
            # inspect tc borders first cell
            if tcs:
                tcPr=tcs[0].find(W+'tcPr')
                if tcPr is not None:
                    print('   tc0Pr:', etree.tostring(tcPr,encoding='unicode')[:600])

print('\n=== IMAGES/DRAWINGS ===')
for i,p in enumerate(ps):
    draw=p.findall('.//'+W+'drawing')
    if draw:
        print('P',i,'text=',ptext(p)[:60])
        for d in draw:
            blips=d.findall('.//'+A+'blip')
            ext=d.find('.//'+WP+'extent')
            for bl in blips:
                rid=bl.get(R+'embed')
                target=''
                rels=etree.fromstring(z.read('word/_rels/document.xml.rels'))
                for rel in rels:
                    if rel.get('Id')==rid: target=rel.get('Target')
                print('  image rid',rid,target,'cx',ext.get('cx') if ext is not None else None,'cy',ext.get('cy') if ext is not None else None)
            inline=d.find(WP+'inline')
            if inline is not None:
                docPr=inline.find(WP+'docPr')
                print('  docPr', docPr.get('name') if docPr is not None else None, docPr.get('descr') if docPr is not None else None)