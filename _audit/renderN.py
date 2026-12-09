import subprocess, pathlib, pymupdf
W = pathlib.Path(r"D:\DWGC\_audit")
SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版-交叉引用.docx"
for tag, app in (("nw","KWps"), ("nwd","Word")):
    out = W / f"g_{tag}.pdf"
    if out.exists(): out.unlink()
    ps = f'$app = New-Object -ComObject {app}.Application\n$app.Visible=$false\n'
    ps += f'$doc = $app.Documents.Open("{SRC}")\n$doc.ExportAsFixedFormat("{out.as_posix()}", 17)\n$doc.Close(0)\n$app.Quit()\n'
    f1 = W / f"eg_{tag}.ps1"; f1.write_text(ps, encoding="utf-8-sig")
    subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-File",str(f1)], capture_output=True, encoding="utf-8", timeout=420)
    try:
        pdf = pymupdf.open(str(out)); print(tag, pdf.page_count)
        for i in range(pdf.page_count):
            pdf[i].get_pixmap(dpi=80).save(str(W / f"g_{tag}_p{i+1}.png"))
        print(pdf[15].get_text()[:200].replace("\n"," "))
    except Exception as e:
        print(tag, "FAIL", e)
