import subprocess, pathlib
W = pathlib.Path(r"D:\DWGC\_audit")
for f in sorted(W.glob("var_w*.docx")):
    ps = ('$app = New-Object -ComObject Word.Application\n$app.Visible=$false\n'
          f'$doc = $app.Documents.Open("{f}")\nWrite-Output ("OK " + $doc.Pages.Count)\n$doc.Close(0)\n$app.Quit()\n')
    p1 = W/"t3.ps1"; p1.write_text(ps, encoding="utf-8-sig")
    r = subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-File",str(p1)], capture_output=True, encoding="utf-8", timeout=180)
    print(f.name, "|", (r.stdout or "").strip()[:60], (r.stderr or "").strip()[:60])
