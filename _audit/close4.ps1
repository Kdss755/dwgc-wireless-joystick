$target = "D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"
try {
  $app = [Runtime.InteropServices.Marshal]::GetActiveObject("KWps.Application")
  "attached, docs: " + ($app.Documents.Count)
  foreach ($d in $app.Documents) {
    "doc: " + $d.FullName
    if ($d.FullName -eq $target) { $d.Close(0); "closed target" }
  }
} catch { "no active instance: $_" }
