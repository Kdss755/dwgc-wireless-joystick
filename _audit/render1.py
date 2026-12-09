import subprocess, pathlib
import pymupdf

W = pathlib.Path(r"D:\DWGC\_audit")
f = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"
for tag, app in (("word", "Word"), ("wps", "KWps")):
    ps = f'$app = New-Object -ComObject {app}.Application\n$app.Visible = $false\n'
    ps += f'$doc = $app.Documents.Open("{f}")\n'
    ps += f'$doc.ExportAsFixedFormat("{(W / ("v1_" + tag)).as_posix()}.pdf", 17)\n$doc.Close(0)\n$app.Quit()\n'
    p1 = W / f"e_{tag}1.ps1"
    p1.write_text(ps, encoding="utf-8-sig")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(p1)],
                       capture_output=True, encoding="utf-8", errors="strict", timeout=420)
    try:
        pdf = pymupdf.open(str(W / f"v1_{tag}.pdf"))
        print(tag, "pages", pdf.page_count)
        for i in range(min(4, pdf.page_count)):
            t = pdf[i].get_text().strip().replace("\n", " ")
            print("   p", i + 1, t[:60])
            pdf[i].get_pixmap(dpi=80).save(str(W / f"v1_{tag}_p{i+1}.png"))
    except Exception as e:
        print(tag, "FAIL", e, r.stderr[:150])
