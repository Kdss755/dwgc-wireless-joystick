<#
.SYNOPSIS
    DWGC 文档一致性自检（只读，不改任何文件）

.DESCRIPTION
    2026-12-22（P0-1）新增。手工维护的数字和版本串容易漂移，这个脚本只做三件可自动核对的事：
      1) 源码行数：docs\代码变更记录.md 表格里写的「N 行」与磁盘上的真实行数比对；
      2) 版本号单源：
         - 固件：config.h 的 FW_VERSION / FW_VER_NUM 互相自洽，.ino 头部标题行与之一致，
                 串口横幅与 OLED 的版本串必须引用 FW_VERSION 宏，不允许出现写死的 vX.Y.Z 字面量；
         - 上位机：main.cpp 第 2 行头注释与 setWindowTitle 里的「上位机 vX.Y.Z」一致；
         - 手机端：CMakeLists 的 project(VERSION) / QT_ANDROID_VERSION_NAME 与 main.cpp 的
                   setApplicationVersion 三者一致，udpclient.cpp 不得写死 UA 版本号；
      3) 引用路径：docs\验收规格台账.md 与 docs\收口工单.md 里写到的 _t/、docs/ 等带扩展名的
         证据文件路径是否存在（缺失只算警告，因为不少是通配写法或历史批次）。

    退出码：0 = 全部通过（可有警告）；1 = 存在硬差异。
    兼容 Windows PowerShell 5.1（不依赖 pwsh）。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File D:\DWGC\tools\doc_check.ps1
#>
param(
    [string]$Root = 'D:\DWGC'
)

$ErrorActionPreference = 'Stop'
$script:Errors = @()
$script:Warnings = @()

function Add-Err([string]$m) { $script:Errors += $m }
function Add-Warn([string]$m) { $script:Warnings += $m }

function Get-LineCount([string]$fullPath) {
    # 注意：-Line 在末行无换行时会少算，必须用数组 Count（见评审文档附录 A）
    return (Get-Content -LiteralPath $fullPath -Encoding UTF8).Count
}

# ---------- 1) 源码行数 ----------
Write-Output '== 1. 源码行数（docs\代码变更记录.md 表格 vs 磁盘） =='
$changeLog = Join-Path $Root 'docs\代码变更记录.md'
if (-not (Test-Path -LiteralPath $changeLog)) {
    Add-Err "找不到 $changeLog"
} else {
    $rowRe = '^\|\s*`([^`]+)`\s*\|\s*(?:约\s*)?(\d+)\s*行'
    $checked = 0
    foreach ($line in (Get-Content -LiteralPath $changeLog -Encoding UTF8)) {
        $m = [regex]::Match($line, $rowRe)
        if (-not $m.Success) { continue }
        $rel = $m.Groups[1].Value
        $declared = [int]$m.Groups[2].Value
        if ($rel -notmatch '\.(ino|c|h|cpp|qml|txt)$') { continue }
        $full = Join-Path $Root ($rel -replace '/', '\')
        if (-not (Test-Path -LiteralPath $full)) { continue }
        $actual = Get-LineCount $full
        $checked++
        if ($actual -ne $declared) {
            Add-Err ("行数不一致: {0} 表格写 {1} 行，实际 {2} 行" -f $rel, $declared, $actual)
        } else {
            Write-Output ("  OK   {0} = {1} 行" -f $rel, $actual)
        }
    }
    if ($checked -eq 0) { Add-Warn '代码变更记录里没有找到可核对的「| `path` | N 行 |」表格行' }
}

# ---------- 2) 版本号单源 ----------
Write-Output '== 2. 版本号单源 =='

# 2.1 固件
$cfg = Join-Path $Root 'firmware\DWGC_Joystick\config.h'
$ino = Join-Path $Root 'firmware\DWGC_Joystick\DWGC_Joystick.ino'
if ((Test-Path -LiteralPath $cfg) -and (Test-Path -LiteralPath $ino)) {
    $cfgText = Get-Content -LiteralPath $cfg -Raw -Encoding UTF8
    $fwVer = ''
    $m = [regex]::Match($cfgText, '#define\s+FW_VERSION\s+"(v\d+\.\d+\.\d+)"')
    if ($m.Success) { $fwVer = $m.Groups[1].Value } else { Add-Err 'config.h 缺少 FW_VERSION 宏' }
    $m = [regex]::Match($cfgText, '#define\s+FW_VER_NUM\s+(\d+)')
    if ($m.Success) {
        $fwNum = [int]$m.Groups[1].Value
        $mm = [regex]::Match($fwVer, '^v(\d+)\.(\d+)\.(\d+)$')
        if ($mm.Success) {
            # 约定：v0.9.56 → 9*100+56 = 956（次版本号 × 100 + 修订号）
            $expect = [int]$mm.Groups[2].Value * 100 + [int]$mm.Groups[3].Value
            if ($fwNum -ne $expect) { Add-Err ("FW_VER_NUM={0} 与 FW_VERSION={1} 不自洽（应为 {2}）" -f $fwNum, $fwVer, $expect) }
        }
    } else { Add-Err 'config.h 缺少 FW_VER_NUM 宏' }

    $inoLines = Get-Content -LiteralPath $ino -Encoding UTF8
    $title = ''
    if ($inoLines.Count -ge 2) { $title = $inoLines[1] }
    $mt = [regex]::Match($title, '固件\s+(v\d+\.\d+\.\d+)')
    if (-not $mt.Success) { Add-Err '.ino 第 2 行找不到「固件 vX.Y.Z」标题' }
    elseif ($fwVer -and $mt.Groups[1].Value -ne $fwVer) {
        Add-Err (".ino 第 2 行标题 {0} 与 config.h FW_VERSION {1} 不一致" -f $mt.Groups[1].Value, $fwVer)
    }

    # 代码行（非注释）里不允许在 Serial.printf / g_oled.printf / g_oled.println 的格式串里写死版本号
    $litRe = '^\s*(?:Serial\.printf|g_oled\.(?:printf|println))\s*\([^;]*"[^"]*v\d+\.\d+\.\d+'
    $hit = 0
    for ($i = 0; $i -lt $inoLines.Count; $i++) {
        $l = $inoLines[$i]
        if ($l -match '^\s*//') { continue }
        if ($l -match $litRe) {
            Add-Err ((".ino:{0} 版本串写死字面量，应改用 FW_VERSION 宏: {1}" -f ($i + 1), $l.Trim()))
            $hit++
        }
    }
    if ($hit -eq 0) {
        $bannerOk = $false
        foreach ($l in $inoLines) {
            if ($l -match 'Serial\.printf\("# DWGC joystick %s' -and $l -notmatch '^\s*//') { $bannerOk = $true; break }
        }
        if (-not $bannerOk) { Add-Err '.ino 串口横幅没有用 FW_VERSION（找不到 "# DWGC joystick %s"）' }
        else { Write-Output ("  OK   固件 {0}：标题/横幅/OLED 与 FW_VERSION 一致" -f $fwVer) }
    }
}

# 2.2 上位机
$hostMain = Join-Path $Root 'host\DWGC_Host\main.cpp'
if (Test-Path -LiteralPath $hostMain) {
    $hl = Get-Content -LiteralPath $hostMain -Encoding UTF8
    $hv1 = ''; $hv2 = ''
    if ($hl.Count -ge 2) { $m = [regex]::Match($hl[1], '上位机\s+(v\d+\.\d+\.\d+)'); if ($m.Success) { $hv1 = $m.Groups[1].Value } }
    $hm = [regex]::Match(($hl -join "`n"), 'setWindowTitle\("[^"]*上位机\s+(v\d+\.\d+\.\d+)')
    if ($hm.Success) { $hv2 = $hm.Groups[1].Value }
    if (-not $hv1) { Add-Err '上位机 main.cpp 第 2 行找不到「上位机 vX.Y.Z」' }
    if (-not $hv2) { Add-Err '上位机 main.cpp 找不到 setWindowTitle 里的「上位机 vX.Y.Z」' }
    if ($hv1 -and $hv2 -and $hv1 -ne $hv2) { Add-Err ("上位机版本不一致: 头注释 {0} vs 窗口标题 {1}" -f $hv1, $hv2) }
    elseif ($hv1 -and $hv2) { Write-Output ("  OK   上位机 {0}：头注释与窗口标题一致" -f $hv1) }
} else { Add-Warn "找不到 $hostMain" }

# 2.3 手机端
$andDir = Join-Path $Root 'android\DWGC_Mobile'
$cmake = Join-Path $andDir 'CMakeLists.txt'
$andMain = Join-Path $andDir 'main.cpp'
$udp = Join-Path $andDir 'udpclient.cpp'
if ((Test-Path -LiteralPath $cmake) -and (Test-Path -LiteralPath $andMain) -and (Test-Path -LiteralPath $udp)) {
    $ct = Get-Content -LiteralPath $cmake -Raw -Encoding UTF8
    $av1 = ''; $av2 = ''; $av3 = ''
    $m = [regex]::Match($ct, 'project\(DWGC_Mobile\s+VERSION\s+([\d\.]+)'); if ($m.Success) { $av1 = $m.Groups[1].Value }
    $m = [regex]::Match($ct, 'QT_ANDROID_VERSION_NAME\s+"([\d\.]+)"'); if ($m.Success) { $av2 = $m.Groups[1].Value }
    $mt = Get-Content -LiteralPath $andMain -Raw -Encoding UTF8
    $m = [regex]::Match($mt, 'setApplicationVersion\(QStringLiteral\("([\d\.]+)"\)\)'); if ($m.Success) { $av3 = $m.Groups[1].Value }
    if (-not $av1 -or -not $av2 -or -not $av3) {
        Add-Err ("手机端版本号没找全: project={0} QT_ANDROID_VERSION_NAME={1} setApplicationVersion={2}" -f $av1, $av2, $av3)
    } elseif (($av1 -ne $av2) -or ($av1 -ne $av3)) {
        Add-Err ("手机端版本不一致: project={0} / QT_ANDROID_VERSION_NAME={1} / setApplicationVersion={2}" -f $av1, $av2, $av3)
    } else {
        Write-Output ("  OK   手机端 {0}：CMake 与 setApplicationVersion 一致" -f $av1)
    }
    $ut = Get-Content -LiteralPath $udp -Raw -Encoding UTF8
    if ($ut -match 'DWGC_Mobile/\d+\.\d+\.\d+') { Add-Err 'udpclient.cpp 里仍有写死的 UA 版本号（应取 QCoreApplication::applicationVersion()）' }
    elseif ($ut -match 'QCoreApplication::applicationVersion\(\)') { Write-Output '  OK   App UA 取 applicationVersion()，无写死版本' }
    else { Add-Err 'udpclient.cpp 既没有写死 UA 也没有用 applicationVersion()，请检查 UA 设置' }
} else { Add-Warn "找不到手机端工程文件 $andDir" }

# ---------- 3) 引用路径 ----------
Write-Output '== 3. 证据路径引用（缺失仅警告） =='
$refRe = '(?<![\w/])(?:_t|docs|tools|firmware|host|android)/[A-Za-z0-9_\-./]+\.(?:log|csv|md|png|txt|bin|json|py|ino|h|c|cpp|qml)'
foreach ($doc in @('docs\验收规格台账.md', 'docs\收口工单.md')) {
    $dp = Join-Path $Root $doc
    if (-not (Test-Path -LiteralPath $dp)) { continue }
    $txt = Get-Content -LiteralPath $dp -Raw -Encoding UTF8
    $tokens = [regex]::Matches($txt, $refRe) | ForEach-Object { $_.Value.TrimEnd('.') } | Sort-Object -Unique
    $n = 0
    foreach ($tk in $tokens) {
        if (Test-Path -LiteralPath (Join-Path $Root ($tk -replace '/', '\'))) { $n++ }
        else { Add-Warn ("{0}: 引用路径不存在 {1}" -f $doc, $tk) }
    }
    Write-Output ("  {0}: 引用 {1} 条，存在 {2} 条" -f $doc, @($tokens).Count, $n)
}

# ---------- 汇总 ----------
Write-Output ''
if ($script:Warnings.Count -gt 0) {
    Write-Output ("警告 {0} 条：" -f $script:Warnings.Count)
    foreach ($w in $script:Warnings) { Write-Output ("  [WARN] " + $w) }
}
if ($script:Errors.Count -gt 0) {
    Write-Output ("差异 {0} 条：" -f $script:Errors.Count)
    foreach ($e in $script:Errors) { Write-Output ("  [DIFF] " + $e) }
    Write-Output ''
    Write-Output 'DOC_CHECK FAIL'
    exit 1
}
Write-Output 'DOC_CHECK OK（0 差异）'
exit 0