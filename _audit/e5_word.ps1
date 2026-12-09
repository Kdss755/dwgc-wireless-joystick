$app = New-Object -ComObject Word.Application
$app.Visible = $false
$doc = $app.Documents.Open("D:\DWGC\_audit\stage\s5.docx")
$doc.ExportAsFixedFormat("D:/DWGC/_audit/s5_word.pdf", 17)
$doc.Close(0)
$app.Quit()
