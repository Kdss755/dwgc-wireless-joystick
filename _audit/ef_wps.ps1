$app = New-Object -ComObject KWps.Application
$app.Visible = $false
$doc = $app.Documents.Open("D:\DWGC\_audit\_tmp_wps.docx")
$doc.ExportAsFixedFormat("D:/DWGC/_audit/f_wps.pdf", 17)
$doc.Close(0)
$app.Quit()
