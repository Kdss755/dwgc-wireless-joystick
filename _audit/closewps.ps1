$ErrorActionPreference = "Continue"
$app = [Runtime.InteropServices.Marshal]::GetActiveObject("Kwps.Application")
if ($app -eq $null) { "no-app"; exit }
foreach ($d in $app.Documents) {
    "doc:" + $d.FullName
    if ($d.FullName -like "*王阳-2025520957*") { $d.Close(0); "closed" }
}
foreach ($d in $app.Documents) { "left:" + $d.FullName }