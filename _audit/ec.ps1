$app = New-Object -ComObject Word.Application
$app.Visible=$false
$doc = $app.Documents.Open("D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
$doc.ExportAsFixedFormat("D:/DWGC/_audit/cur.pdf", 17)
$doc.Close(0)
$app.Quit()
