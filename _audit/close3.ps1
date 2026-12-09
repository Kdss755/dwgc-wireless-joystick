$target = "D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"
foreach ($appName in @("KWps.Application","Word.Application")) {
  try {
    $app = New-Object -ComObject $appName
    $app.Visible = $true
    $names = @()
    foreach ($d in $app.Documents) { $names += $d.FullName; if ($d.FullName -eq $target) { $d.Close(0); "closed in $appName" } }
    "docs in $appName : " + ($names -join "; ")
    $app.Quit()
  } catch { "fail $appName : $_" }
}
