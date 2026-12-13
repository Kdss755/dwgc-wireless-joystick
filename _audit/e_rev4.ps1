$app = New-Object -ComObject Kwps.Application
$app.Visible = $false
$doc = $app.Documents.Open("D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx", $false, $false)
"pages=" + $doc.ComputeStatistics(2)
$doc.SaveAs2("D:\DWGC\_audit\rev2.pdf", 17)
$doc.Close(0)
$app.Quit()
"done"
