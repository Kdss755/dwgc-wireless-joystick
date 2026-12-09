import subprocess, pathlib

W = pathlib.Path(r"D:\DWGC\_audit")

def try_open(path):
    ps = '''
Get-Process WINWORD -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 800
$app = New-Object -ComObject Word.Application
$app.Visible = $false
try { $doc = $app.Documents.Open("D:\FILE", $false, $true); "OK " + $doc.ComputeStatistics(2); $doc.Close(0) }
catch { "ERR " + $_.Exception.Message }
$app.Quit()
'''.replace("D:\\FILE", str(path))
    f = W / "probe.ps1"
    f.write_text(ps, encoding="utf-8-sig")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(f)],
                       capture_output=True, encoding="utf-8", errors="strict", timeout=240)
    return r.stdout.strip()

for st in ("s1", "s2", "s3", "s4", "s5"):
    p = W / "stage" / f"{st}.docx"
    print(st, try_open(p))
