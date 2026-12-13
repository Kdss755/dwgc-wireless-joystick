$app = New-Object -ComObject Word.Application
$app.Visible=$false
$doc = $app.Documents.Open("D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx")
"pages=" + $doc.ComputeStatistics(2)
$doc.ExportAsFixedFormat("D:\DWGC\_audit\rev.pdf", 17)
$doc.Close(0)
$app.Quit()
