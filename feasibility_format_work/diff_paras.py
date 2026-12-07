import difflib
from docx import Document
OLD = r"D:\DWGC\_backup\可行性报告_修订版_改排版前_20261207.docx"
NEW = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
o = [p.text.strip() for p in Document(OLD).paragraphs]
n = [p.text.strip() for p in Document(NEW).paragraphs]
sm = difflib.SequenceMatcher(a=o, b=n, autojunk=False)
print("old paras", len(o), "new paras", len(n))
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal":
        continue
    print("--", tag, "old[%d:%d]" % (i1, i2), "new[%d:%d]" % (j1, j2))
    for t in o[i1:i2][:6]: print("   OLD:", repr(t[:50]))
    for t in n[j1:j2][:6]: print("   NEW:", repr(t[:50]))
