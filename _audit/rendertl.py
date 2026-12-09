import subprocess, pathlib, shutil, pymupdf
W = pathlib.Path(r"D:\DWGC\_audit")
SRC = W / "three_line.docx"
for tag, app in (("tlwps", "KWps"), ("tlword", "Word")):
    out = W / f"f_{tag}.pdf"
    if out.exists(): out.unlink()
    ps = f'$app = New-Object -ComObject {app}.Application\n$app.Visible = $false\n'
    ps += f'$doc = $app.Documents.Open("{SRC}")\n'
    ps += f'$doc.ExportAsFixedFormat("{out.as_posix()}", 17)\n$doc.Close(0)\n$app.Quit()\n'
    f1 = W / f"ef_{tag}.ps1"; f1.write_text(ps, encoding="utf-8-sig")
    r = subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-File",str(f1)], capture_output=True, encoding="utf-8", timeout=420)
    try:
        pdf = pymupdf.open(str(out)); print(tag, pdf.page_count)
        n = pdf.page_count
        for i in range(n):
            pdf[i].get_pixmap(dpi=80).save(str(W / f"tl_{tag}_p{i+1}.png"))
    except Exception as e:
        print(tag, "FAIL", e, str(r.stderr)[:200])
