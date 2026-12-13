# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
for name,p in [('改前',r"D:\DWGC\_backup\可行性报告_改体感加精简前_20261212.docx")]:
    d=docx.Document(p)
    for i,s in enumerate(d.sections):
        fld=[e.text for e in s.footer._element.iter(qn('w:instrText'))]
        print(name,i+1,'页脚域:',fld,'页脚文本:',repr(' '.join(x.text.strip() for x in s.footer.paragraphs)))
