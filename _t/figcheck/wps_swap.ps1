$ErrorActionPreference = 'Stop'
$app = [Runtime.InteropServices.Marshal]::GetActiveObject('KWPS.Application')
$target = $null
for ($i = 1; $i -le $app.Documents.Count; $i++) {
    $d = $app.Documents.Item($i)
    if ($d.FullName -like '*2025520957*.docx') { $target = $d; break }
}
if ($null -eq $target) { throw 'target document not found in WPS' }
if (-not $target.Saved) { throw 'target document has unsaved changes; aborting' }
$full = $target.FullName
$new = $full.Substring(0, $full.Length - 5) + '.new.docx'
if (-not (Test-Path -LiteralPath $new)) { throw ('new file not found: ' + $new) }
$target.Close($false)
Start-Sleep -Milliseconds 800
Move-Item -LiteralPath $new -Destination $full -Force
$reopened = $app.Documents.Open($full)
Write-Output ('REPLACED=' + (Test-Path -LiteralPath $full) + ' REOPENED=' + $reopened.Name)