# 验证：模拟设备进入「待机」（停 0xA5/0xA6，只回 1 Hz 参数轮询，且随机丢 25% 应答）时，App 是否红绿闪
param([int]$Seconds = 42, [double]$Drop = 0.25, [string]$Tag = 'standby_v019')
$t = 'D:\DWGC\_t'
$simDir = 'D:\DWGC\_audit\test_app_v019'
$dir = Join-Path $t $Tag
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$simLog = Join-Path $dir 'sim.log'; $simErr = Join-Path $dir 'sim.err'
$outLog = Join-Path $dir 'app.out.txt'; $errLog = Join-Path $dir 'app.err.txt'
foreach ($f in @($simLog, $simErr, $outLog, $errLog)) { if (Test-Path $f) { Remove-Item $f -Force } }
$sim = Start-Process -FilePath 'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @("$simDir\sim_standby.py", "$Drop") -PassThru -RedirectStandardOutput $simLog -RedirectStandardError $simErr
Start-Sleep -Milliseconds 800
$env:Path = 'D:\QT\6.10.3\mingw_64\bin;' + $env:Path
$env:DWGC_LOCAL_PORT = '4212'
$p = Start-Process -FilePath 'D:\DWGC\android\build-desktop\appDWGC_Mobile.exe' -ArgumentList @('--tab=0', '--ip=127.0.0.1') -PassThru -RedirectStandardOutput $outLog -RedirectStandardError $errLog
Start-Sleep -Seconds $Seconds
if (-not $p.HasExited) { $p.CloseMainWindow() | Out-Null; Start-Sleep -Milliseconds 700; if (-not $p.HasExited) { $p.Kill() } }
if (-not $sim.HasExited) { $sim.Kill() }
$err = Get-Content $errLog -Raw
Write-Output ('GREEN=' + ([regex]::Matches($err,'DWGC_STATE GREEN')).Count + ' RED=' + ([regex]::Matches($err,'DWGC_STATE RED')).Count)
Select-String -Path $errLog -Pattern 'DWGC_STATE' | ForEach-Object { $_.Line }
Write-Output '--- sim.log:'; Get-Content $simLog -ErrorAction SilentlyContinue
Get-Content $simErr -ErrorAction SilentlyContinue | Select-Object -First 5