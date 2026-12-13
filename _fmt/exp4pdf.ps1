$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("D:\DWGC\_fmt\probe_e4.docx", $false, $true)
$d.ExportAsFixedFormat("D:\DWGC\_fmt\e4.pdf", 17, $false, 0, 0, 0, 0, 0)
"pages=" + $d.ComputeStatistics(2)
$d.Close(0)
$w.Quit()
