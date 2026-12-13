$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("D:\DWGC\_fmt\merge_fix.docx", $false, $true)
"pages=" + $d.ComputeStatistics(2)
$d.ExportAsFixedFormat("D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.pdf", 17, $false, 0, 0, 0, 0, 0)
"exported"
$d.Close(0)
$w.Quit()
