import docx
from docx.oxml.ns import qn

d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
for tb in d.element.body.iter(qn("w:tbl")):
    for tr in tb.findall(qn("w:tr")):
        for tc in tr.findall(qn("w:tc")):
            for p in tc.findall(qn("w:p")):
                t = "".join(x.text or "" for x in p.iter(qn("w:t"))).strip()
                if t.startswith("2.2.") or t.startswith("2.3.") or t.startswith("2.1"):
                    print("[", t[:30], "]")
                elif t and any(k in t for k in ["续航", "mAh", "Wh", "功耗", "300 mA", "校准", "漂移", "60 s"]):
                    print("  *", t[:200])
