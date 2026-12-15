$OutDir = 'D:\DWGC\_ppt_work\probe_render'
if (Test-Path $OutDir) { Remove-Item $OutDir -Recurse -Force }
New-Item -ItemType Directory -Path $OutDir | Out-Null
$app = New-Object -ComObject PowerPoint.Application
$pres = $app.Presentations.Open('D:\DWGC\_ppt_work\probe_font.pptx', $true, $false, $false)
$pres.Slides(1).Export((Join-Path $OutDir 'p.png'), 'PNG', 1600, 900)
$pres.Close()
$app.Quit()
Write-Output 'done'
