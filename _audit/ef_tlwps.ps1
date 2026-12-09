$app = New-Object -ComObject KWps.Application
$app.Visible = $false
$doc = $app.Documents.Open("D:\DWGC\_audit\three_line.docx")
$doc.ExportAsFixedFormat("D:/DWGC/_audit/f_tlwps.pdf", 17)
$doc.Close(0)
$app.Quit()
