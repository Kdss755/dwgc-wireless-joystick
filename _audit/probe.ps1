
Get-Process WINWORD -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 800
$app = New-Object -ComObject Word.Application
$app.Visible = $false
try { $doc = $app.Documents.Open("D:\DWGC\_audit\stage\s5.docx", $false, $true); "OK " + $doc.ComputeStatistics(2); $doc.Close(0) }
catch { "ERR " + $_.Exception.Message }
$app.Quit()
