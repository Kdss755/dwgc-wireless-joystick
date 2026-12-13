# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
d=docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx")
for i,s in enumerate(d.sections):
    h=' / '.join(p.text.strip() for p in s.header.paragraphs if p.text.strip())
    f=' / '.join(p.text.strip() for p in s.footer.paragraphs if p.text.strip())
    fld=[e.text for e in s.footer._element.iter(qn('w:instrText'))]
    print(i+1,'页眉:',h[:30],'| 页脚:',f[:20],'| 域:',fld)
