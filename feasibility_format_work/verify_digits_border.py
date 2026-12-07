import re
from docx import Document
from docx.oxml.ns import qn
SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
BAK = r"D:\DWGC\_backup\可行性报告_修订版_改黑体加边框前_20261207.docx"
a = Document(SRC); b = Document(BAK)
ta = "\n".join(p.text for p in a.paragraphs)
tb = "\n".join(p.text for p in b.paragraphs)
print("body text identical:", ta == tb, len(ta), len(tb))
# collect text in tables
def tt(d):
    out=[]
    for t in d.tables:
        for r in t.rows:
            for c in r.cells:
                out.append(c.text)
    return "\n".join(out)
print("table text identical:", tt(a)==tt(b))

def digit_runs_font(par):
    res = {"black":0,"other":0,"samples":[]}
    for r in par.runs:
        if re.search(r"[0-9]", r.text or ""):
            f = r.font.name
            if f == "黑体":
                res["black"] += 1
            else:
                res["other"] += 1
                if len(res["samples"])<6:
                    res["samples"].append((r.text[:20], f))
    return res

tot = {"black":0,"other":0,"samples":[]}
def acc(res):
    tot["black"]+=res["black"]; tot["other"]+=res["other"]
    tot["samples"] += res["samples"][:3]
for p in a.paragraphs[:103]:
    acc(digit_runs_font(p))
print("BODY digits runs:", tot["black"], "黑体 /", tot["other"], "其他", tot["samples"][:8])

tot2 = {"black":0,"other":0,"samples":[]}
for p in a.paragraphs[103:]:
    acc2 = digit_runs_font(p)
    tot2["black"]+=acc2["black"]; tot2["other"]+=acc2["other"]; tot2["samples"].append(acc2["samples"][:3])
print("REF digits runs:", tot2["black"], "黑体 /", tot2["other"], "其他")

t3 = {"black":0,"other":0,"samples":[]}
for t in a.tables:
    for r in t.rows:
        for c in r.cells:
            for p in c.paragraphs:
                acc3 = digit_runs_font(p)
                t3["black"]+=acc3["black"]; t3["other"]+=acc3["other"]
print("TABLE digits runs:", t3["black"], "黑体 /", t3["other"], "其他")

# border xml
for i,s in enumerate(a.sections):
    pgb = s._sectPr.find(qn("w:pgBorders"))
    print("sect",i,"pgBorders:", pgb.xml.replace("\n"," ") if pgb is not None else None)
# sample a heading paragraph
print([ (r.text, r.font.name) for r in a.paragraphs[20].runs][:6])
for p in a.paragraphs:
    if p.text.startswith("2.2 "):
        print("H:", p.text[:20], [(r.text, r.font.name) for r in p.runs])
        break
