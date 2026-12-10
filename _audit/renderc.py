import subprocess, pathlib, pymupdf
W = pathlib.Path(r"D:\DWGC\_audit")
SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
out = W / "cur.pdf"
if out.exists(): out.unlink()
ps = f'$app = New-Object -ComObject Word.Application\n$app.Visible=$false\n$doc = $app.Documents.Open("{SRC}")\n$doc.ExportAsFixedFormat("{out.as_posix()}", 17)\n$doc.Close(0)\n$app.Quit()\n'
f1 = W / "ec.ps1"; f1.write_text(ps, encoding="utf-8-sig")
r = subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-File",str(f1)], capture_output=True, encoding="utf-8", timeout=420)
pdf = pymupdf.open(str(out)); print("pages", pdf.page_count)
for i in range(pdf.page_count):
    t = pdf[i].get_text()
    has = [k for k in ("表1.1","表2.1","表2.2","表2.3","表3.1","图2.1","图2.2","参考文献","指导教师意见") if k in t]
    print("p%d chars=%d imgs=%d %s" % (i+1, len(t.strip()), len(pdf[i].get_images()), has))
    pdf[i].get_pixmap(dpi=80).save(str(W / f"cur_p{i+1}.png"))
