import sys, json, zipfile, os
from pathlib import Path
from lxml import etree
sys.stdout.reconfigure(encoding='utf-8')
j=json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_check_tables.json').read_text(encoding='utf-8'))
SRC=Path(j['data']['document']['content'])
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
z=zipfile.ZipFile(SRC)
root=etree.fromstring(z.read('word/document.xml')); body=root.find(W+'body')
def walk(el,out):
    for ch in el:
        tag=etree.QName(ch).localname
        if tag=='tbl': out.append(ch)
        if tag in ('tc','tr','body','txbxContent','sdt','sdtContent','tbl'): walk(ch,out)
tables=[]; walk(body,tables)

def make_border(tag,val,sz):
    e=etree.Element(W+tag)
    e.set(W+'val',val); e.set(W+'sz',str(sz)); e.set(W+'space','0'); e.set(W+'color','auto')
    return e

def child_before(parent, sucessors):
    for i,ch in enumerate(parent):
        if etree.QName(ch).localname in sucessors: return i
    return len(parent)

fixed=0
for tbl in tables:
    trs=tbl.findall(W+'tr')
    if len(trs)<2 or len(trs[0].findall(W+'tc'))<2: continue
    tblPr=tbl.find(W+'tblPr')
    if tblPr is None:
        tblPr=etree.Element(W+'tblPr'); tbl.insert(0,tblPr)
    old=tblPr.find(W+'tblBorders')
    if old is not None: tblPr.remove(old)
    tb=etree.Element(W+'tblBorders')
    for tag,val,sz in [('top','single',12),('left','none',0),('bottom','single',12),('right','none',0),('insideH','none',0),('insideV','none',0)]:
        tb.append(make_border(tag,val,sz))
    idx=child_before(tblPr,{'shd','tblLayout','tblCellMar','tblLook','tblCaption','tblDescription'})
    tblPr.insert(idx,tb)
    # make sure every header cell still has its 0.75pt bottom border
    for tc in trs[0].findall(W+'tc'):
        tcPr=tc.find(W+'tcPr')
        if tcPr is None:
            tcPr=etree.Element(W+'tcPr'); tc.insert(0,tcPr)
        oldb=tcPr.find(W+'tcBorders')
        if oldb is not None: tcPr.remove(oldb)
        tcb=etree.Element(W+'tcBorders'); tcb.append(make_border('bottom','single',6))
        idx=child_before(tcPr,{'shd','noWrap','tcMar','textDirection','tcFitText','vAlign','hideMark','headers','cellIns','cellDel','cellMerge'})
        tcPr.insert(idx,tcb)
    fixed+=1
print('fixed tables:', fixed)

new_doc=etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
tmp=SRC.with_name(SRC.stem+'.fixed.docx')
with zipfile.ZipFile(SRC,'r') as zin, zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data=zin.read(item.filename)
        if item.filename=='word/document.xml':
            data=new_doc
        zout.writestr(item,data)
os.replace(tmp,SRC)
print('saved', SRC, SRC.stat().st_size)