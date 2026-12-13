$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("D:\DWGC\_fmt\probe.docx", $false, $true)
$n = $d.Paragraphs.Count
$byPage = @{}
for ($i = 1; $i -le $n; $i++) {
    $p = $d.Paragraphs.Item($i)
    $pg = [int]$p.Range.Information(3)
    $len = ($p.Range.Text -replace "[\r\n\a\f ]", "").Length
    if (-not $byPage.ContainsKey($pg)) { $byPage[$pg] = 0 }
    $byPage[$pg] = $byPage[$pg] + $len
}
$keys = $byPage.Keys | Sort-Object
foreach ($k in $keys) { "page {0}: chars {1}" -f $k, $byPage[$k] }
$d.Close(0)
$w.Quit()
