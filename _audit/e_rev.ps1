$app = New-Object -ComObject Kwps.Application
$app.Visible = $true
$doc = $app.Documents.Open("D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx")
$doc.ExportPdf("D:\DWGC\_audit\rev.pdf")
"pages=" + $doc.ComputeStatistics(2)
$doc.Close(0)
$app.Quit()
