$app = New-Object -ComObject Word.Application
$app.Visible = $false
$doc = $app.Documents.Open("D:\DWGC\_audit\_tmp_word.docx")
$doc.ExportAsFixedFormat("D:/DWGC/_audit/f_word.pdf", 17)
$doc.Close(0)
$app.Quit()
