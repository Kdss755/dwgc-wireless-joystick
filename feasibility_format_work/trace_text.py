from docx import Document
import os, time
files = [
 r"D:\DWGC\_backup\可行性报告_修订版_改排版前_20261207.docx",
 r"D:\DWGC\_backup\可行性报告_修订版_改黑体加边框前_20261207.docx",
 r"D:\DWGC\_backup\可行性报告_修订版_末页拆节前_20261207.docx",
 r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx",
 r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-202301(1).docx",
]
for f in files:
    if not os.path.exists(f):
        print("缺失", f); continue
    d = Document(f)
    txt = "\n".join(c.text for r in d.tables[-1].rows for c in r.cells)
    print("%-70s 综上=%s | %s" % (os.path.basename(f), "综述" in txt or "综上所述" in txt,
          time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(f)))))
    print("     ", txt.splitlines()[-3:])
for p in [r"D:\DWGC\feasibility_format_work\report_check3.pdf", r"D:\DWGC\feasibility_format_work\embed_test.pdf", r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.pdf"]:
    print(os.path.basename(p), time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(p))))
