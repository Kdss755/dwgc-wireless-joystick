from docx import Document
from docx.oxml.ns import qn
d = Document(r"D:\DWGC\_audit\tplF.docx")
for i,p in enumerate(d.paragraphs[:19]):
    runs = p.runs
    print(i, repr(p.text.strip()[:40]), "| runs:", [(r.text, r.bold, r.underline) for r in runs][:8])
