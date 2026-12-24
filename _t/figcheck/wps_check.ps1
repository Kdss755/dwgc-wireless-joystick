$app = [Runtime.InteropServices.Marshal]::GetActiveObject('KWPS.Application')
Write-Output ('DOCS=' + $app.Documents.Count)
for ($i = 1; $i -le $app.Documents.Count; $i++) {
    $d = $app.Documents.Item($i)
    Write-Output ($d.FullName + ' | saved=' + $d.Saved + ' | readonly=' + $d.ReadOnly)
}