$ErrorActionPreference = 'Stop'
$hb  = 'D:\DWGC\_t\w0_m5m18m19_1213_190742_hb.csv'
$csv = 'D:\DWGC\_t\w0_m5m18m19_1213_190742.csv'
"--- 心跳表头 ---"
(Get-Content $hb -TotalCount 1)

$h = @(Get-Content -LiteralPath $hb | Select-Object -Skip 1 | Where-Object { $_ -and $_.Split(',').Length -ge 3 })
"心跳行数 = $($h.Count)"

# 列：t_mono_ms, hb_seq, uptime_ms, ...
$arrT = @(); $arrUp = @(); $arrSeq = @()
foreach ($l in $h) {
    $f = $l.Split(',')
    $arrT  += [double]$f[0]
    $arrUp += [double]$f[2]
    $arrSeq += [int]$f[1]
}

# 1) 设备侧周期：uptime_ms 相邻差
$upGaps = @(); for ($i=1; $i -lt $arrUp.Count; $i++) { $g = $arrUp[$i]-$arrUp[$i-1]; if ($g -lt 5000) { $upGaps += $g } }
$u = $upGaps | Measure-Object -Average -Minimum -Maximum
"设备侧 uptime 间隔: n=$($upGaps.Count)  avg=$([math]::Round($u.Average,3)) min=$($u.Minimum) max=$($u.Maximum)"

# 2) 到达侧：t_mono 相邻差
$tGaps = @(); for ($i=1; $i -lt $arrT.Count; $i++) { $g = $arrT[$i]-$arrT[$i-1]; if ($g -lt 1000) { $tGaps += $g } }
$t = $tGaps | Measure-Object -Average -Minimum -Maximum
"到达侧 t_mono 间隔: n=$($tGaps.Count)  avg=$([math]::Round($t.Average,3)) min=$($t.Minimum) max=$($t.Maximum)"

# 3) 丢心跳：hb_seq 是否连号
$bad = 0; for ($i=1; $i -lt $arrSeq.Count; $i++) { $d = ($arrSeq[$i]-$arrSeq[$i-1] + 65536) % 65536; if ($d -ne 1) { $bad++ } }
"心跳序号不连号次数 = $bad"

# 4) 超过 +/-10 ms 的到达间隔有几个、分布
$out = $tGaps | Where-Object { $_ -lt 90 -or $_ -gt 110 }
"超出 90—110 ms 的到达间隔: $($out.Count) / $($tGaps.Count)"
if ($out.Count) { "  具体值: " + (($out | Sort-Object | ForEach-Object { [math]::Round($_,1) }) -join ', ') }

# 5) 数据帧数 / seq 连续性
$rows = @(Get-Content -LiteralPath $csv | Select-Object -Skip 1 | Where-Object { $_ -and $_.Split(',').Length -ge 11 })
"数据帧 = $($rows.Count)"
$s0 = [int]($rows[0].Split(',')[1]); $s1 = [int]($rows[-1].Split(',')[1])
"seq 首尾 = $s0 -> $s1"
$exp = ($s1 - $s0 + 65536) % 65536 + 1
"理论帧数 = $exp，实际 = $($rows.Count)，缺号 = $($exp - $rows.Count)"
