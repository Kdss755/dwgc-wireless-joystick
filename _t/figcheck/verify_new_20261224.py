import sys, zipfile, hashlib
from pathlib import Path
from lxml import etree
sys.stdout.reconfigure(encoding='utf-8')
NEW = Path(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.new.docx')
IMG = Path(r'D:\DWGC\_t\figcheck\func_modules_new.png')
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
z=zipfile.ZipFile(NEW)
root=etree.fromstring(z.read('word/document.xml')); body=root.find(W+'body')
print('new exists', NEW.exists(), NEW.stat().st_size)
print('image match', hashlib.sha256(z.read('word/media/image1.png')).hexdigest()==hashlib.sha256(IMG.read_bytes()).hexdigest())
print('hyperlinks', len(root.findall('.//'+W+'hyperlink')), 'bookmarks', len(root.findall('.//'+W+'bookmarkStart')))
def ptext(el): return ''.join(t.text or '' for t in el.iter(W+'t'))
def walk(el,out):
    for ch in el:
        tag=etree.QName(ch).localname
        if tag=='tbl': out.append(ch)
        if tag in ('tc','tr','body','txbxContent','sdt','sdtContent','tbl'): walk(ch,out)
tables=[]; walk(body,tables)
tl=[t for t in tables if len(t.findall(W+'tr'))>=2 and len(t.findall(W+'tr')[0].findall(W+'tc'))>=2]
print('three-line tables', len(tl))
for ti,t in enumerate(tl):
    bad=[]
    trs=t.findall(W+'tr')
    for ri,tr in enumerate(trs):
        trPr=tr.find(W+'trPr')
        if trPr is None or trPr.find(W+'cantSplit') is None or (ri==0 and trPr.find(W+'tblHeader') is None): bad.append('rowprops')
        for tc in tr.findall(W+'tc'):
            for r in tc.iter(W+'r'):
                rPr=r.find(W+'rPr')
                rf=rPr.find(W+'rFonts') if rPr is not None else None
                sz=rPr.find(W+'sz') if rPr is not None else None
                if rf is None or any(rf.get(W+a)!='宋体' for a in ('ascii','hAnsi','eastAsia','cs')) or sz is None or sz.get(W+'val')!='21':
                    bad.append('font')
    b=t.find(W+'tblPr').find(W+'tblBorders')
    bs={etree.QName(e).localname:(e.get(W+'val'),e.get(W+'sz')) for e in b}
    print(' T',ti,'rows',len(trs),'borders',bs,'bad',len(bad))
print('--- eight paragraphs ---')
for p in body.iter(W+'p'):
    t=ptext(p).strip()
    if t[:3] in [f'（{i}）' for i in range(1,9)] and any(k in t for k in ['采集。','处理。','输出。','保持。','模式。','管理。','存储。','输入。']):
        print(t[:80])