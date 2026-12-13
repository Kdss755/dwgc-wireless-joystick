# M10 扳机五点线性度采集（交互式）
# 扳机是摇杆轴：全行程是"杆顶位移"，不是角度。五点在 0 / 25 / 50 / 75 / 100 % 行程处。
# 用法:
#   powershell -ExecutionPolicy Bypass -File m10_trigger.ps1
#   （量好全行程后按提示填 p0=0、p1=行程长度 mm）
param(
    [string]$Port = 'COM14',
    [double]$A0 = 0,
    [double]$A1 = 0,
    [string]$Out = 'D:\DWGC\_t\w0_m10_trigger.csv',
    [string]$Unit = 'mm'
)
$ErrorActionPreference = 'Stop'

$sp = [System.IO.Ports.SerialPort]::new($Port, 115200, 'None', 8, 'One')
$sp.ReadTimeout = 200
$sp.Open()
# CH343 板 DTR->IO0：不释放会把板子按进下载模式
$sp.DtrEnable = $false
$sp.RtsEnable = $false
Start-Sleep -Milliseconds 600

# ---- 确认 CSV 已开 ----
$sp.DiscardInBuffer()
$sp.Write('q')
Start-Sleep -Milliseconds 300
$r = $sp.ReadExisting()
$csvLine = ($r -split "`n" | Where-Object { $_ -match '# csv=' } | Select-Object -Last 1)
if (-not $csvLine) {
    Start-Sleep -Milliseconds 500
    $sp.Write('q')
    $r = $sp.ReadExisting()
    $csvLine = ($r -split "`n" | Where-Object { $_ -match '# csv=' } | Select-Object -Last 1)
}
if ($csvLine -and $csvLine -match 'off') {
    $sp.Write('q')
    Start-Sleep -Milliseconds 400
    $csvLine = '重新开启'
}
Write-Host ("CSV: " + $csvLine) -ForegroundColor DarkGray

# ---- 全行程 ----
if ($A1 -le $A0) {
    Write-Host ''
    Write-Host '先定全行程基准（两种方式二选一）：' -ForegroundColor Yellow
    Write-Host '  A 用弧规定位 → 填杆的全行程转角（量角器读松手到压到底，如 30，Unit 填 度）' -ForegroundColor DarkGray
    Write-Host '  B 用毫米定位 → 填杆顶水平投影位移（刻度条平放桌面读，如 12，Unit 填 mm）' -ForegroundColor DarkGray
    Write-Host '  行程 >=25 度就选 A：位移等分在 30 度行程上会带来 ~4% 的几何偏差。' -ForegroundColor DarkGray
    $u = Read-Host '  定位基准：填 1=角度(度) / 2=位移(mm)'
    if ($u -eq '1') { $Unit = '度' } else { $Unit = 'mm' }
    if ($Unit -eq '度') { Write-Host '  角度基准：五点按弧规的 25/50/75 虚线定位。' -ForegroundColor DarkGray }
    $A0 = 0
    $A1 = [double](Read-Host ("  压到底时的全行程 p1 (" + $Unit + ")"))
}
if ($A1 -le $A0) { Write-Host '[中止] 全行程必须大于 0' -ForegroundColor Red; $sp.Close(); exit 1 }
Write-Host ("全行程 = {0:N2}（分 5 点：{1}，每点间隔 {2:N2}）" -f $A1, ($A0.ToString('0.##') + ' → ' + $A1.ToString('0.##')), ($A1 / 4.0)) -ForegroundColor Green
Write-Host '  提示：用手把杆压到目标位置就算到位，不用精确到 0.1 mm；每点都是 2 s 平均，差一点无所谓。' -ForegroundColor DarkGray

# ---- 五点采样 ----
$pts = @()
$angles = 0..4 | ForEach-Object { $A0 + ($A1 - $A0) * $_ / 4.0 }
foreach ($i in 0..4) {
    $ang = $angles[$i]
    $pct = $i * 25
    Write-Host ''
    Write-Host ("第 {0}/5 点（{1}% 行程）：把杆压到位置 {2:N2}，稳住别动" -f ($i + 1), $pct, $ang) -ForegroundColor Cyan
    [void](Read-Host '  按住后按回车开始 2 s 采样')
    $sp.DiscardInBuffer()
    $vals = @()
    $buf = ''
    $end = (Get-Date).AddSeconds(2)
    while ((Get-Date) -lt $end) {
        $chunk = $sp.ReadExisting()          # 非阻塞，一次拿光缓冲区，保证 50 Hz 密度
        if (-not $chunk) { Start-Sleep -Milliseconds 15; continue }
        $buf += $chunk
        $parts = $buf -split "`n"
        $buf = $parts[$parts.Count - 1]
        for ($j = 0; $j -lt $parts.Count - 1; $j++) {
            $ln = $parts[$j].Trim()
            if (-not $ln -or $ln.StartsWith('#')) { continue }
            $f = $ln.Split(',')
            if ($f.Count -ge 6) {
                $v = 0.0
                if ([double]::TryParse($f[5], [ref]$v)) { $vals += $v }   # 第 6 列 = 扳机对外输出
            }
        }
    }
    if ($vals.Count -eq 0) { $m = 0.0; $sd = 0.0 } else {
        $sum = 0.0; foreach ($v in $vals) { $sum += $v }
        $m = $sum / $vals.Count
        $sd = 0.0
        if ($vals.Count -gt 1) {
            $acc = 0.0
            foreach ($v in $vals) { $acc += ($v - $m) * ($v - $m) }
            $sd = [Math]::Sqrt($acc / ($vals.Count - 1))
        }
    }
    $pts += [pscustomobject]@{ Angle = $ang; Pct = $pct; Out = $m; N = $vals.Count; SD = $sd }
    Write-Host ("  {0}% 行程 → 输出均值 {1:0}（σ {2:N1}，{3} 帧）" -f $pct, $m, $sd, $vals.Count) -ForegroundColor Green
}
$sp.Close()

# ---- 写 CSV ----
$sb = New-Object System.Text.StringBuilder
[void]$sb.AppendLine(('pos_' + $Unit + ',pct,trig_out,n,sd'))
foreach ($p in $pts) { [void]$sb.AppendLine(('{0:N2},{1},{2:0},{3},{4:N1}' -f $p.Angle, $p.Pct, $p.Out, $p.N, $p.SD)) }
[System.IO.File]::WriteAllText($Out, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))

# ---- 线性度 ----
$n = $pts.Count
$sx = ($pts | Measure-Object Angle -Sum).Sum
$sy = ($pts | Measure-Object Out -Sum).Sum
$sxx = 0.0; $sxy = 0.0
foreach ($p in $pts) { $sxx += $p.Angle * $p.Angle; $sxy += $p.Angle * $p.Out }
$k = ($n * $sxy - $sx * $sy) / ($n * $sxx - $sx * $sx)
$b = ($sy - $k * $sx) / $n
$maxDev = 0.0
foreach ($p in $pts) { $d = [Math]::Abs($p.Out - ($k * $p.Angle + $b)); if ($d -gt $maxDev) { $maxDev = $d } }
$FS = 2000.0
$devPct = $maxDev / $FS * 100.0

Write-Host ''
Write-Host '  ---------------- M10 扳机五点 ----------------' -ForegroundColor Cyan
foreach ($p in $pts) { Write-Host ("  {0,3}%  输出 {1,6:0}" -f $p.Pct, $p.Out) -ForegroundColor DarkGray }
Write-Host ("  拟合：输出 = {0:N2} × 位置 + {1:N1}" -f $k, $b) -ForegroundColor DarkGray
Write-Host ("  五点最大偏差 {0:N1} 码 = {1:N2}% FS（判据 ≤3% FS）" -f $maxDev, $devPct) `
    -ForegroundColor $(if ($devPct -le 3) { 'Green' } else { 'Yellow' })
Write-Host ("  端点：{0:0}（期望 ≥950）  中点：{1:0}（期望 ≤60）" -f $pts[4].Out, $pts[2].Out) `
    -ForegroundColor $(if ([Math]::Abs($pts[4].Out) -ge 950 -and [Math]::Abs($pts[2].Out) -le 60) { 'Green' } else { 'Yellow' })

Write-Host ''
Write-Host ("  M10 线性度: {0:N2}% FS" -f $devPct)
Write-Host ("  M10 端点输出: {0:0}" -f $pts[4].Out)
Write-Host ("  M10 中点输出: {0:0}" -f $pts[2].Out)
Write-Host ("  全行程 p1: {0:N2} $Unit" -f $A1)
Write-Host ("  数据存: " + $Out) -ForegroundColor Green
Write-Host '  把这四行数发我，我进台账。' -ForegroundColor Cyan
