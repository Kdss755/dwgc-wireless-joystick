import subprocess, pathlib, shutil
import pymupdf

W = pathlib.Path(r"D:\DWGC\_audit")
SRC = pathlib.Path(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx")
for tag, app in (("word", "Word"), ("wps", "KWps")):
    tmp = W / f"_tmp_{tag}.docx"
    shutil.copyfile(SRC, tmp)
    out = W / f"f_{tag}.pdf"
    if out.exists():
        out.unlink()
    ps = f'$app = New-Object -ComObject {app}.Application\n$app.Visible = $false\n'
    ps += f'$doc = $app.Documents.Open("{tmp}")\n'
    ps += f'$doc.ExportAsFixedFormat("{out.as_posix()}", 17)\n$doc.Close(0)\n$app.Quit()\n'
    p1 = W / f"ef_{tag}.ps1"
    p1.write_text(ps, encoding="utf-8-sig")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(p1)],
                       capture_output=True, encoding="utf-8", errors="strict", timeout=420)
    try:
        pdf = pymupdf.open(str(out))
        print(tag, "pages", pdf.page_count)
        for i in range(pdf.page_count):
            t = pdf[i].get_text().strip().replace("\n", " ")
            print(f"   p{i+1}", len(t), t[:45])
        pdf[pdf.page_count - 1].get_pixmap(dpi=80).save(str(W / f"f_{tag}_last.png"))
    except Exception as e:
        print(tag, "FAIL", e, str(r.stderr)[:300])
