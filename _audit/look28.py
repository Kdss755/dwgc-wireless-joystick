import re
import docx

d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
pat = re.compile(r"\d\s*[—–‑~-]\s*\d")
seen = 0


def scan(paras):
    global seen
    for p in paras:
        t = p.text
        for m in pat.finditer(t):
            seg = t[max(0, m.start() - 10):m.end() + 8]
            print(repr(m.group()), "|", seg)
            seen += 1


for tb in d.tables:
    for tb2 in tb._tbl.iter(docx.oxml.ns.qn("w:tbl")):
        for tr in tb2.findall(docx.oxml.ns.qn("w:tr")):
            for tc in tr.findall(docx.oxml.ns.qn("w:tc")):
                for p in tc.findall(docx.oxml.ns.qn("w:p")):
                    txt = "".join(x.text or "" for x in p.iter(docx.oxml.ns.qn("w:t")))
                    for m in pat.finditer(txt):
                        print(repr(m.group()), "|", txt[max(0, m.start() - 10):m.end() + 8])
                        seen += 1
print("total", seen)
