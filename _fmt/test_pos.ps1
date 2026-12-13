$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("D:\DWGC\_fmt\probe.docx", $false, $true)
"page height=" + $d.PageSetup.PageHeight + " top margin=" + $d.PageSetup.TopMargin + " bottom=" + $d.PageSetup.BottomMargin
foreach ($i in 70..78) {
    $p = $d.Paragraphs.Item($i)
    $r = $p.Range
    "P{0} page={1} y={2} tbls={3} text='{4}'" -f $i, [int]$r.Information(3), [math]::Round([double]$r.Information(6), 1), $r.Tables.Count, (($r.Text -replace "[\r\n\a\f]", "|").Substring(0, [math]::Min(18, ($r.Text -replace "[\r\n\a\f]", "|").Length)))
}
"--- style paragraph ---"
$st = $d.Styles.Item("paragraph")
"type=" + $st.Type + " pbBefore=" + $st.ParagraphFormat.PageBreakBefore + " keepNext=" + $st.ParagraphFormat.KeepWithNext + " spaceBefore=" + $st.ParagraphFormat.SpaceBefore + " lineSpacing=" + $st.ParagraphFormat.LineSpacing
$t2 = $d.Tables.Item(2)
"row2 pbBefore=" + $t2.Rows.Item(2).Range.ParagraphFormat.PageBreakBefore
$d.Close(0)
$w.Quit()
