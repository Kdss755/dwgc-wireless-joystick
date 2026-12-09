$app = New-Object -ComObject Word.Application
$app.Visible = $false
$src = "D:\DWGC\_audit\tplF.doc"
$dst = "D:\DWGC\_audit\tplF.docx"
if (Test-Path $dst) { Remove-Item $dst -Force }
$doc = $app.Documents.Open($src)
$doc.SaveAs2($dst, 16)
$doc.Close(0)
$app.Quit()
"done"
