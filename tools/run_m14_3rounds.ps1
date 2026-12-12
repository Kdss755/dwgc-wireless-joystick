<#
  DWGC M14 三轮复测（关 11n，仅 11b/g）—— 对应 docs\测试手册.md 的 T1 / 指标 M14（≤0.5%）
  ============================================================================
  为什么要有这个脚本（2026-12-12 夜）：
    · 12-11 三轮 5 m 中位 1.00%，差 0.5% 一步；12-12 又发现长尾（max 42 ms、偶发
      60 s 黑洞）与空口重传相关，怀疑 11n 的 A-MPDU 聚合在重传时成串补发。
    · 固件 v0.9.24 新增 WIFI_LEGACY_ONLY=1：AP 只跑 11b/g，砍掉 11n 与聚合。
      本脚本就是在该固件下跑三轮取中位，与 12-11 的三轮做对照。
  ============================================================================
  板子侧前置（脚本管不了，必须先做）：
    1) 烧 v0.9.24 后看串口横幅：应出现
         # wifi: legacy_only=1 set_protocol=ok
       没有这行（或显示 fail）说明这轮不是 11b/g，数据不可用。
    2) 5V 适配器供电，板的放 5 m 外。
    3) 摇杆压出死区并用胶带固定，或按住 A 键——否则 30 s 进待机就停发。
  电脑侧：本脚本会自己连 DWGC-AP、跑 udp_recv.py、每 10 s 记 RSSI，跑完再切回原网络。
  ============================================================================
  用法：双击 run_m14_3rounds.bat，或
        pwsh -File run_m14_3rounds.ps1              # 默认 3 轮 × 600 s
        pwsh -File run_m14_3rounds.ps1 -Seconds 300 # 先来一轮短的探路
#>

param(
    [int]    $Seconds = 600,     # 单轮时长（秒），M14 要求连续 10 min
    [int]    $Rounds  = 3,       # 轮数，取中位用
    [string] $Ssid    = 'DWGC-AP'
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$root  = 'D:\DWGC'
$tDir  = Join-Path $root '_t'
$child = Join-Path $PSScriptRoot 'run_5m_loss_test.ps1'

function Say([string]$m, [string]$c = 'Gray') { Write-Host $m -ForegroundColor $c }

if (-not (Test-Path -LiteralPath $child)) { throw "缺少 $child，先确认 tools 目录完整" }
if (-not (Test-Path -LiteralPath $tDir))  { New-Item -ItemType Directory -Path $tDir | Out-Null }

Say ''
Say '  ==================== DWGC M14 三轮复测（11b/g 模式） ====================' Cyan
Say '  开始前请确认三件事：' Yellow
Say '    1) 板上跑的是 v0.9.24，横幅里有 "# wifi: legacy_only=1 set_protocol=ok"' Yellow
Say '    2) 板子 5V 适配器供电，摆在 5 m 处' Yellow
Say '    3) 摇杆已压出死区固定住（或按住 A 键），不会 30 s 进待机' Yellow
Say ("  本轮计划：{0} 轮 × {1} s，之间自动重连，共约 {2} 分钟" -f
     $Rounds, $Seconds, [Math]::Round($Rounds * ($Seconds + 45) / 60.0, 0)) Yellow
Say '  =======================================================================' Cyan
Say ''

$results = @()

for ($i = 1; $i -le $Rounds; $i++) {
    Say ''
    Say ('  ------------------------------------------------------------------') Cyan
    Say ("  第 {0}/{1} 轮开始  {2}" -f $i, $Rounds, (Get-Date -Format 'HH:mm:ss')) Cyan
    Say ('  ------------------------------------------------------------------') Cyan

    $before = @(Get-ChildItem -LiteralPath $tDir -Filter '*5m-M14_run*_summary.txt' -ErrorAction SilentlyContinue |
                Select-Object -ExpandProperty FullName)

    # 用独立进程跑子脚本：run_5m_loss_test.ps1 内部有 exit（连不上热点/预热失败时会 exit 1），
    # 同一 runspace 里 & 调用会被它的 exit 带走，换成子进程最稳。
    $pwshExe = (Get-Process -Id $PID).Path
    & $pwshExe -NoProfile -ExecutionPolicy Bypass -File $child -Seconds $Seconds -Ssid $Ssid
    $childExit = $LASTEXITCODE
    if ($childExit -ne 0) {
        Say ("  子脚本退出码 {0}（多半是没连上热点或预热收不到帧），本轮按作废处理" -f $childExit) Red
    }

    $newSum = Get-ChildItem -LiteralPath $tDir -Filter '*5m-M14_run*_summary.txt' -ErrorAction SilentlyContinue |
              Where-Object { $before -notcontains $_.FullName } |
              Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $newSum) {
        Say ("  第 {0} 轮没有找到新的摘要文件，按作废处理" -f $i) Red
        $results += [pscustomobject]@{ Round = $i; Rate = $null; Valid = $false; Rssi = ''; Summary = '' }
        continue
    }

    $txt = Get-Content -LiteralPath $newSum.FullName -Raw -Encoding UTF8
    $rate  = $null
    $valid = $false
    $rssi  = ''
    if ($txt -match '丢包率\s*:\s*([\d.]+)%')  { $rate  = [double]$Matches[1] }
    if ($txt -match '有效性\s*:\s*有效')       { $valid = $true }
    if ($txt -match 'RSSI\s*:\s*(-?\d+)\s*dBm'){ $rssi = $Matches[1] + ' dBm' }

    if ($valid -and $null -ne $rate) {
        Say ("  第 {0} 轮有效：丢包 {1:F2}%  RSSI {2}" -f $i, $rate, $rssi) Green
    } else {
        Say ("  第 {0} 轮作废（未跑满 / 中途停发 / 掉线），这轮不能进中位" -f $i) Red
    }

    $results += [pscustomobject]@{
        Round   = $i
        Rate    = $rate
        Valid   = $valid
        Rssi    = $rssi
        Summary = $newSum.FullName
    }

    if ($i -lt $Rounds) {
        Say ''
        Say ("  第 {0} 轮结束，休息 30 s 后接着跑（可以趁这段时间检查板子和压杆）" -f $i) Gray
        Start-Sleep -Seconds 30
    }
}

# ---------------- 汇总 ----------------
$ok   = @($results | Where-Object { $_.Valid -and $null -ne $_.Rate })
$rates = @($ok | ForEach-Object { $_.Rate } | Sort-Object)

Say ''
Say '  ======================== 三轮汇总 ========================' Cyan
foreach ($r in $results) {
    $flag = if ($r.Valid -and $null -ne $r.Rate) { ('{0,6:F2}%' -f $r.Rate) } else { '  作废 ' }
    Say ("  第 {0} 轮   {1}   {2}" -f $r.Round, $flag, $r.Rssi)
}

$median = $null
$verdict = '数据不足，无法判定'
if ($rates.Count -ge 3) {
    $median = $rates[[int][Math]::Floor($rates.Count / 2)]
    $verdict = if ($median -le 0.5) { '达标（中位 ≤0.5%）' } else { '不达标（中位 >0.5%）' }
} elseif ($rates.Count -eq 2) {
    $median = ($rates[0] + $rates[1]) / 2
    $verdict = '只有 2 轮有效，先按参考值看，凑齐三轮再定稿'
} elseif ($rates.Count -eq 1) {
    $median = $rates[0]
    $verdict = '只有 1 轮有效，不能当 M14 结论'
}

Say ''
if ($null -ne $median) {
    $col = if ($verdict -like '达标*') { 'Green' } else { 'Yellow' }
    Say ("  中位丢包率 {0:F2}%   → M14 {1}" -f $median, $verdict) $col
} else {
    Say ("  {0}" -f $verdict) Red
}
Say ("  参照：12-11（11n 开启）三轮 0.29 / 1.00 / 6.33%，中位 1.00%" ) Gray
Say '  ==========================================================' Cyan

# ---------------- 落盘 ----------------
$stamp = Get-Date -Format 'yyyyMMdd_HHmm'
$outPath = Join-Path $tDir ("m14_3r_{0}_summary.txt" -f $stamp)
$lines = @(
    'DWGC M14 三轮复测汇总（固件 v0.9.24，WIFI_LEGACY_ONLY=1，仅 11b/g）'
    "时间        : $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
    "计划        : $Rounds 轮 × $Seconds s，5 m 同房间，适配器供电"
    ''
    '每轮结果：'
)
foreach ($r in $results) {
    $lines += ("  第 {0} 轮  {1}  RSSI {2}  {3}" -f $r.Round,
               $(if ($r.Valid -and $null -ne $r.Rate) { ('{0:F2}%' -f $r.Rate) } else { '作废' }),
               $r.Rssi, $r.Summary)
}
$lines += ''
$lines += ("有效轮数    : {0}/{1}" -f $rates.Count, $Rounds)
if ($null -ne $median) { $lines += ("中位丢包率  : {0:F2}%" -f $median) }
$lines += ("判定        : $verdict")
$lines += ''
$lines += '对照（12-11，11n 开启）：0.29 / 1.00 / 6.33%，中位 1.00%'
$lines += ''
$lines += '口径提醒：'
$lines += '  · 三轮必须都有效才取中位；作废轮要重跑，不许拿两轮顶三轮。'
$lines += '  · 帧率只认串口 # hz 的 tx=，不用收包数换算（混空口丢包）。'
$lines += '  · 结论落地后把 config.h 的 WIFI_LEGACY_ONLY 改回 0 重编，交付固件不保留该开关；'
$lines += '    若保留 11b/g 作最终配置，须在报告里写明理由（抗聚合重传）与速率上限 54 Mbps。'
Set-Content -LiteralPath $outPath -Value ($lines -join "`r`n") -Encoding utf8

Say ''
Say ("  汇总已存：$outPath") Green
Say ''
