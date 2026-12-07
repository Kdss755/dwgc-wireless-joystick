import re, zipfile
from docx import Document
from docx.oxml.ns import qn
A = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
B = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-202301(1).docx"
for p, lab in ((A, "我的最新版"), (B, "王阳...(1) 拷贝")):
    d = Document(p)
    print("==", lab)
    print("   sections:", len(d.sections), "border per sect:", [s._sectPr.find(qn('w:pgBorders')) is not None for s in d.sections])
    dig = 0; black = 0
    for par in d.paragraphs:
        for r in par.runs:
            if re.search(r"[0-9]", r.text or ""):
                dig += 1
                if r.font.name == "黑体":
                    black += 1
    print("   数字run:", dig, "其中黑体:", black)
    print("   tables:", len(d.tables))
    z = zipfile.ZipFile(p)
    print("   条目数:", len(z.namelist()), "| docProps:", [n for n in z.namelist() if 'docProps' in n])
    print("   是否 WPS 保存:", b'wps' in z.read('docProps/app.xml').lower() if 'docProps/app.xml' in z.namelist() else None)
