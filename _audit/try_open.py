import shutil, subprocess, pathlib, importlib.util, sys

W = pathlib.Path(r"D:\DWGC\_audit")
f = W / "v1_nows.docx"
src = pathlib.Path(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx")

def try_open(path, tag):
    ps = f'$app = New-Object -ComObject Word.Application\n$app.Visible = $false\n$doc = $app.Documents.Open("{path}")\n$doc.ExportAsFixedFormat("{(W / (tag + ".pdf")).as_posix()}", 17)\n$doc.Close(0)\n$app.Quit()\n'
    p1 = W / f"t_{tag}.ps1"
    p1.write_text(ps, encoding="utf-8-sig")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(p1)],
                       capture_output=True, encoding="utf-8", errors="strict", timeout=300)
    print(tag, r.returncode, r.stdout[-200:], "|ERR|", r.stderr[-300:])

try_open(str(src), "orig")
