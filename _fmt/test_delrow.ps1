$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("D:\DWGC\_fmt\probe.docx", $false, $false)
"start=" + $d.ComputeStatistics(2)
$t2 = $d.Tables.Item(2)
"rows=" + $t2.Rows.Count
$t2.Rows.Item(1).Delete() | Out-Null
$d.Repaginate()
"after deleting header row of ch2 = " + $d.ComputeStatistics(2)
$t3 = $d.Tables.Item(2)
"now T2 first text=" + ($t3.Range.Text.Substring(0, [math]::Min(30, $t3.Range.Text.Length)) -replace "[\r\n\a\f]", "|")
$d.Close(0)
$w.Quit()
