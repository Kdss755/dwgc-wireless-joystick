$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("D:\DWGC\_fmt\probe.docx", $false, $false)
"start=" + $d.ComputeStatistics(2)
$t2 = $d.Tables.Item(2)
for ($i = 1; $i -le $t2.Rows.Count; $i++) {
    $t2.Rows.Item($i).AllowBreakAcrossPages = $true
}
$d.Repaginate()
"after force allow break = " + $d.ComputeStatistics(2)
# 再看第2章正文单元格第一段之前是否还有东西
$c = $t2.Cell(2, 1)
"cell paras=" + $c.Range.Paragraphs.Count
$p1 = $c.Range.Paragraphs.Item(1)
"p1 page=" + [int]$p1.Range.Information(3) + " text='" + ($p1.Range.Text -replace "[\r\n\a\f]","|") + "'"
$d.Close(0)
$w.Quit()
