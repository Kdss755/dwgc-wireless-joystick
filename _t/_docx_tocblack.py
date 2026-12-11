from docx import Document
from docx.shared import RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
p = r"D:\DWGC\项目问题与解决记录.docx"
d = Document(p)
n=0
for para in d.paragraphs:
    if para.style.name.lower().startswith("toc"):
        for r in para.runs:
            r.font.color.rgb = RGBColor(0,0,0)
            r.font.underline = False
            n+=1
        # 超链接字符样式换成正文色
        for h in para._p.findall(qn("w:hyperlink")):
            for sub in h.iter(qn("w:r")):
                rPr = sub.find(qn("w:rPr"))
                if rPr is None:
                    rPr = OxmlElement("w:rPr"); sub.insert(0, rPr)
                for tag in ("w:color","w:u"):
                    for el in rPr.findall(qn(tag)):
                        rPr.remove(el)
                c = OxmlElement("w:color"); c.set(qn("w:val"),"000000"); rPr.append(c)
print("TOC run 数", n)
d.save(p)
