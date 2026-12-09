$app = New-Object -ComObject KWps.Application
$app.Visible = $false
foreach ($d in $app.Documents) {
  if ($d.FullName -like "*模板版*") { Write-Output ("closing " + $d.FullName); $d.Close(0) }
}
$app.Quit()
