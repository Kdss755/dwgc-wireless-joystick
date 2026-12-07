from docx import Document
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
d = Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx")
for i, p in enumerate(d.paragraphs[:30]):
    if not p.text.strip(): continue
    info = []
    for r in p.runs:
        if not r.text.strip(): continue
        rPr = r._element.find(W+"rPr")
        f = rPr.find(W+"rFonts") if rPr is not None else None
        sz = rPr.find(W+"sz") if rPr is not None else None
        fonts = {k.split('}')[-1]: v for k, v in (f.attrib.items() if f is not None else [])} if f is not None else {}
        info.append("%r ea=%s sz=%s" % (r.text[:14], fonts.get("eastAsia") or fonts.get("ascii"), sz.get(W+"val") if sz is not None else None))
    print(i, p.style.name, "|", " || ".join(info))
