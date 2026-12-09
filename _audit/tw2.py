import subprocess, pathlib, os, sys
W = pathlib.Path(r"D:\DWGC\_audit")
def wopen(path):
    ps = ('$app = New-Object -ComObject Word.Application\n$app.Visible=$false\n'
          f'$doc = $app.Documents.Open("{path}")\n'
          'Write-Output ("OK " + $doc.Pages.Count)\n$doc.Close(0)\n$app.Quit()\n')
    f = W/"t1.ps1"; f.write_text(ps, encoding="utf-8-sig")
    r = subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-File",str(f)], capture_output=True, encoding="utf-8", timeout=180)
    print(os.path.basename(path), "|", (r.stdout or "").strip()[:80], (r.stderr or "").strip()[:80])
for f in sorted(W.glob("var_*.docx")):
    wopen(f)
