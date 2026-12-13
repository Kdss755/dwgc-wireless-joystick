$w = New-Object -ComObject Word.Application
$w.Visible = $false
foreach ($f in @("D:\DWGC\_fmt\probe.docx", "D:\DWGC\_fmt\probe_e1.docx")) {
    $d = $w.Documents.Open($f, $false, $true)
    $pgs = $d.ComputeStatistics(2)
    "$f -> $pgs pages"
    $d.Close(0)
}
$w.Quit()
