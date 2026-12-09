import shutil, subprocess, pathlib

W = pathlib.Path(r"D:\DWGC\_audit")
src = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"
dst = W / "v1_copy.docx"
shutil.copyfile(src, dst)

ps = r'''
Get-Process WINWORD -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 1
$app = New-Object -ComObject Word.Application
$app.Visible = $false
try {
  $doc = $app.Documents.Open("D:\FILE", $false, $true)
  "opened ok: " + $doc.Name
  $doc.Close(0)
} catch { "OPEN ERR: " + $_.Exception.Message }
$app.Quit()
'''.replace("D:\\FILE", str(dst))
f = W / "t2.ps1"
f.write_text(ps, encoding="utf-8-sig")
r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(f)],
                   capture_output=True, encoding="utf-8", errors="strict", timeout=300)
print(r.stdout[-400:], "|ERR|", r.stderr[-400:])
