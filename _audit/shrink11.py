from docx import Document
from docx.oxml.ns import qn

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
REPL = {
    "一键校准、四套配置断电保存、OneNET 档案备份、漂移检测": "一键校准、四套档案保存与漂移检测",
    "面向缓变量，未处理死区与映射": "仅面向缓变量，缺死区与映射",
}

d = Document(SRC)
n = 0
for outer in d.tables:
    for tb in outer._tbl.iter(qn("w:tbl")):
        for tr in tb.findall(qn("w:tr")):
            for tc in tr.findall(qn("w:tc")):
                for p in tc.findall(qn("w:p")):
                    ts = list(p.iter(qn("w:t")))
                    if not ts:
                        continue
                    full = "".join(t.text or "" for t in ts)
                    for k, v in REPL.items():
                        if k in full:
                            ts[0].text = full.replace(k, v)
                            ts[0].set(qn("xml:space"), "preserve")
                            for t in ts[1:]:
                                t.text = ""
                            print("->", v)
                            n += 1
                            break
d.save(SRC)
print("cells changed:", n)
