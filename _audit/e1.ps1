$app = New-Object -ComObject Word.Application
$app.Visible=$false
$doc = $app.Documents.Open("D:\DWGC\_audit\vb.docx")
$doc.ExportAsFixedFormat("D:/DWGC/_audit/vb.pdf", 17)
$doc.Close(0)
$app.Quit()
