$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("D:\DWGC\_fmt\probe.docx", $false, $true)
foreach ($i in 71..76) {
    $p = $d.Paragraphs.Item($i)
    $r = $p.Range
    $line = "P{0} page={1} inTable={2} cells={3} text='{4}'" -f $i, [int]$r.Information(3), $r.Tables.Count, $r.Cells.Count, ($r.Text -replace "[\r\n\a\f]", "|")
    $line
    "    style=" + $p.Style.NameLocal + " spaceBefore=" + $p.SpaceBefore + " spaceAfter=" + $p.SpaceAfter + " lineSpacing=" + $p.LineSpacing + " rule=" + $p.LineSpacingRule + " fontsize=" + $r.Font.Size + " pbBefore=" + $p.PageBreakBefore + " keepNext=" + $p.KeepWithNext
}
$d.Close(0)
$w.Quit()
