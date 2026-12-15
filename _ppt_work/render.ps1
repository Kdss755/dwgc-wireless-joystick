$OutDir = 'D:\DWGC\_ppt_work\render'
$Pptx = (Get-ChildItem 'D:\DWGC\*.pptx' | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
Write-Output "opening: $Pptx"
if (Test-Path $OutDir) { Remove-Item $OutDir -Recurse -Force }
New-Item -ItemType Directory -Path $OutDir | Out-Null
$app = New-Object -ComObject PowerPoint.Application
$pres = $app.Presentations.Open($Pptx, $true, $false, $false)
$i = 0
foreach ($slide in $pres.Slides) {
  $i++
  $path = Join-Path $OutDir ("s{0:d2}.png" -f $i)
  $slide.Export($path, "PNG", 1600, 900)
}
$pres.Close()
$app.Quit()
[System.Runtime.Interopservices.Marshal]::ReleaseComObject($app) | Out-Null
Write-Output "exported $i slides"
