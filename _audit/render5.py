import subprocess, pathlib
import pymupdf

W = pathlib.Path(r"D:\DWGC\_audit")
f = W / "stage" / "s5.docx"
for tag, app in (("word", "Word"), ("wps", "KWps")):
    ps = f'$app = New-Object -ComObject {app}.Application\n$app.Visible = $false\n'
    ps += f'$doc = $app.Documents.Open("{f}")\n'
    ps += f'$doc.ExportAsFixedFormat("{(W / ("s5_" + tag)).as_posix()}.pdf", 17)\n$doc.Close(0)\n$app.Quit()\n'
    p1 = W / f"e5_{tag}.ps1"
    p1.write_text(ps, encoding="utf-8-sig")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(p1)],
                   capture_output=True, encoding="utf-8", errors="strict", timeout=420)
    pdf = pymupdf.open(str(W / f"s5_{tag}.pdf"))
    print(tag, "pages", pdf.page_count)
    for i in range(min(3, pdf.page_count)):
        pdf[i].get_pixmap(dpi=80).save(str(W / f"s5_{tag}_p{i+1}.png"))
        print("   p", i + 1, pdf[i].get_text().strip().replace("\n", " ")[:55])
