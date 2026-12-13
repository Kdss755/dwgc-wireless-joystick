# -*- coding: utf-8 -*-
import copy, os, zipfile
import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

F = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d = docx.Document(F)
items=[]
def walk(c):
    for ch in c.iterchildren():
        t=ch.tag.split('}')[-1]
        if t=='p': items.append(Paragraph(ch,d))
        elif t=='tbl':
            for r in Table(ch,d).rows:
                for cc in r.cells: walk(cc._tc)
walk(d.element.body)
def sub(p, old, new):
    for r in p.runs:
        if old in r.text:
            r.text=r.text.replace(old,new); return True
    return False

p=next(x for x in items if '归纳起来有六个关键问题' in x.text)
assert sub(p,'六个关键问题','七个关键问题'); print('1 关键问题数 6->7')

p=next(x for x in items if x.text.startswith('预算是本次可行性判断'))
r16,r17,r18=p.runs[16],p.runs[17],p.runs[18]
assert (r16.text,r17.text,r18.text)==('元、杜邦线','4','元、电阻'),(r16.text,r17.text,r18.text)
n1=copy.deepcopy(r16._element); n2=copy.deepcopy(r17._element)
for el,txt in ((n1,'元、数据线'),(n2,'6')):
    for t in el.findall(qn('w:t')): el.remove(t)
    te=el.makeelement(qn('w:t'),{}); te.text=txt; el.append(te)
r18._element.addprevious(n1); r18._element.addprevious(n2)
print('2 预算补数据线6元，合计112')

p=next(x for x in items if x.text.strip()=='终端内部的数据处理流程如图2.3所示。')
r=p.runs[-1]; assert r.text=='所示。'
r.text='所示；图中为摇杆主链，体感通道在采样后即分流，经互补滤波后单独成帧，不进入滤波与死区环节。'
print('3 图2.3 说明已补')

for idx,s in enumerate(d.sections):
    if idx==0: continue
    s.footer.is_linked_to_previous=False
    p=s.footer.paragraphs[0] if s.footer.paragraphs else s.footer.add_paragraph()
    for r in list(p.runs): r._element.getparent().remove(r._element)
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing=Pt(12)
    run=p.add_run(); run.font.size=Pt(9); run.font.name='宋体'
    rPr=run._element.get_or_add_rPr()
    rf=rPr.find(qn('w:rFonts'))
    if rf is None:
        rf=rPr.makeelement(qn('w:rFonts'),{}); rPr.insert(0,rf)
    for k in ('w:eastAsia','w:ascii','w:hAnsi'): rf.set(qn(k),'宋体')
    for tag,attr,text in (('w:fldChar','w:fldCharType','begin'),
                          ('w:instrText',None,' PAGE  \\* MERGEFORMAT '),
                          ('w:fldChar','w:fldCharType','separate'),
                          ('w:t',None,'1'),
                          ('w:fldChar','w:fldCharType','end')):
        e=run._element.makeelement(qn(tag),{qn(attr):text} if attr else {})
        if attr is None: e.text=text
        run._element.append(e)
print('4 页码已加')
d.save(F)

new_img=r"D:\DWGC\_audit\fig_arch3.png"; tmp=F+'.tmp'
old=zipfile.ZipFile(F); new=zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED)
for it in old.infolist():
    data=old.read(it.filename)
    if it.filename=='word/media/image2.png': data=open(new_img,'rb').read()
    new.writestr(it,data)
new.close(); old.close(); os.replace(tmp,F)
print('5 图2.2 已替换')
