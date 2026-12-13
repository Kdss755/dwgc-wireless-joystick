$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("D:\DWGC\_fmt\probe.docx", $false, $false)
"before pages=" + $d.ComputeStatistics(2)
$t = $d.Tables.Item(2)
$r2 = $t.Rows.Item(2)
"row2 h=" + $r2.Height + " rule=" + $r2.HeightRule + " split=" + $r2.AllowBreakAcrossPages
$r2.HeightRule = 1
$r2.Height = 575.55
$d.Repaginate()
"after pages=" + $d.ComputeStatistics(2)
$d.Close(0)
$w.Quit()
