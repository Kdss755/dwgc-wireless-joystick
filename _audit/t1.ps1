$app = New-Object -ComObject Word.Application
$app.Visible=$false
$doc = $app.Documents.Open("D:\DWGC\_audit\var_ts3.docx")
Write-Output ("OK " + $doc.Pages.Count)
$doc.Close(0)
$app.Quit()
