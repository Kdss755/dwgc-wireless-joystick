# -*- coding: utf-8 -*-
import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
s=d.sections[0]
s.different_first_page_header_footer=True   # 封面不显示页码
def add_pg(par):
    for r in list(par.runs): r._element.getparent().remove(r._element)
    par.alignment=WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.line_spacing=Pt(12)
    run=par.add_run(); run.font.size=Pt(9); run.font.name='宋体'
    rPr=run._element.get_or_add_rPr()
    rf=rPr.find(qn('w:rFonts'))
    if rf is None:
        rf=rPr.makeelement(qn('w:rFonts'),{}); rPr.insert(0,rf)
    for k in ('w:eastAsia','w:ascii','w:hAnsi'): rf.set(qn(k),'宋体')
    for tag,attr,text in (('w:fldChar','w:fldCharType','begin'),
                          ('w:instrText',None,' PAGE  \\* MERGEFORMAT '),
                          ('w:fldChar','w:fldCharType','separate'),
                          ('w:t',None,'2'),
                          ('w:fldChar','w:fldCharType','end')):
        e=run._element.makeelement(qn(tag),{qn(attr):text} if attr else {})
        if attr is None: e.text=text
        run._element.append(e)
# 非首页页脚（第2页起）
s.footer.is_linked_to_previous=False
p=s.footer.paragraphs[0] if s.footer.paragraphs else s.footer.add_paragraph()
add_pg(p)
# 首页页脚清空
fp=s.first_page_footer
fp.is_linked_to_previous=False
for par in fp.paragraphs:
    for r in list(par.runs): r._element.getparent().remove(r._element)
print('第1节已加页码（首页不显示）')
d.save(F)
