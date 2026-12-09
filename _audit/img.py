from docx import Document
from docx.oxml.ns import qn

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(SRC)
body = d.element.body
for tbl in [c for c in body if c.tag == qn("w:tbl")]:
    for p in tbl.iter(qn("w:p")):
        for r in p.findall(qn("w:r")):
            dr = r.find(qn("w:drawing"))
            if dr is not None:
                ext = dr.find(".//" + qn("wp:extent"))
                blip = dr.find(".//" + "{http://schemas.openxmlformats.org/drawingml/2006/main}blip")
                print("drawing extent", ext.get("cx"), ext.get("cy"), "embed", blip.get(qn("r:embed")))
                part = d.part.related_parts[blip.get(qn("r:embed"))]
                print("   part", part.partname, len(part.blob), "bytes")
