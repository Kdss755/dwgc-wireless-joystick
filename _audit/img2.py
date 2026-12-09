from docx import Document
from docx.oxml.ns import qn
from lxml import etree

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(SRC)
body = d.element.body
for tbl in [c for c in body if c.tag == qn("w:tbl")]:
    for p in tbl.iter(qn("w:p")):
        for r in p.findall(qn("w:r")):
            dr = r.find(qn("w:drawing"))
            if dr is None:
                continue
            ext = dr.find(".//" + qn("wp:extent"))
            blips = [e for e in dr.iter() if etree.QName(e).localname == "blip"]
            embeds = [e.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed") for e in blips]
            print("extent", ext.get("cx") if ext is not None else None, ext.get("cy") if ext is not None else None, "embeds", embeds)
            for rid in embeds:
                if rid:
                    part = d.part.related_parts[rid]
                    print("   ", part.partname, len(part.blob))
