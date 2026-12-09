$app = New-Object -ComObject Word.Application
$app.Visible = $false
$doc = $app.Documents.Open("D:\DWGC\_audit\three_line.docx")
$doc.ExportAsFixedFormat("D:/DWGC/_audit/f_tlword.pdf", 17)
$doc.Close(0)
$app.Quit()
