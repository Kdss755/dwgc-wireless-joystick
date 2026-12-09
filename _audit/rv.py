import subprocess, pathlib, pymupdf
W = pathlib.Path(r"D:\DWGC\_audit")
for name in ("va","vb"):
    src = str(W / (name + ".docx"))
    out = W / (name + ".pdf")
    if out.exists(): out.unlink()
    ps = f'$app = New-Object -ComObject Word.Application\n$app.Visible=$false\n$doc = $app.Documents.Open("{src}")\n$doc.ExportAsFixedFormat("{out.as_posix()}", 17)\n$doc.Close(0)\n$app.Quit()\n'
    f1 = W / "e1.ps1"; f1.write_text(ps, encoding="utf-8-sig")
    r = subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-File",str(f1)], capture_output=True, encoding="utf-8", timeout=420)
    try:
        pdf = pymupdf.open(str(out)); print(name, pdf.page_count, repr(pdf[pdf.page_count-1].get_text()[:40]))
    except Exception as e:
        print(name, "FAIL", e, (r.stderr or "")[:100])
