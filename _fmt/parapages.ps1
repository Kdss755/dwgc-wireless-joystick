$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("D:\DWGC\_fmt\probe.docx", $false, $true)
$n = $d.Paragraphs.Count
"paras=$n"
$rows = @()
for ($i = 1; $i -le $n; $i++) {
    $p = $d.Paragraphs.Item($i)
    $pg = [int]$p.Range.Information(3)
    $t = $p.Range.Text -replace "[\r\n\a\f]", " "
    if ($t.Length -gt 24) { $t = $t.Substring(0, 24) }
    $rows += ("{0}`t{1}`t{2}" -f $i, $pg, $t)
}
$rows | Out-File -FilePath "D:\DWGC\_fmt\parapages.txt" -Encoding utf8
$rows | Select-Object -First 45
$d.Close(0)
$w.Quit()
