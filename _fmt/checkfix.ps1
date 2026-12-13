$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("D:\DWGC\_fmt\merge_fix.docx", $false, $true)
"pages=" + $d.ComputeStatistics(2)
$n = $d.Paragraphs.Count
$byPage = @{}
for ($i = 1; $i -le $n; $i++) {
    $p = $d.Paragraphs.Item($i)
    $pg = [int]$p.Range.Information(3)
    $len = ($p.Range.Text -replace "[\r\n\a\f ]", "").Length
    if (-not $byPage.ContainsKey($pg)) { $byPage[$pg] = 0 }
    $byPage[$pg] = $byPage[$pg] + $len
}
foreach ($k in ($byPage.Keys | Sort-Object)) { "page {0}: {1}" -f $k, $byPage[$k] }
$d.ExportAsFixedFormat("D:\DWGC\_fmt\fix.pdf", 17, $false, 0, 0, 0, 0, 0)
$d.Close(0)
$w.Quit()
