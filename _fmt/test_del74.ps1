$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("D:\DWGC\_fmt\probe.docx", $false, $false)
"before=" + $d.ComputeStatistics(2)
$p74 = $d.Paragraphs.Item(74)
$p74.Range.Select() | Out-Null
$d.Application.Selection.Delete() | Out-Null
$d.Repaginate()
"after delete p74 = " + $d.ComputeStatistics(2)
# 检查第74段现在是什么
$r = $d.Paragraphs.Item(74).Range
"now p74 page=" + [int]$r.Information(3) + " text='" + ($r.Text -replace "[\r\n\a\f]","|") + "'"
$d.Close(0)
$w.Quit()
