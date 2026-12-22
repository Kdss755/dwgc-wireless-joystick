<#
.SYNOPSIS
    DWGC joystick_core 单元测试入口（PC 端，纯 C，不需要 Arduino / 不需要板子）

.DESCRIPTION
    2026-12-22（P1-2）新增。编译 firmware\test\test_core.c + firmware\DWGC_Joystick\joystick_core.c，
    断言覆盖台账里的理论值：alpha、Gd 组合群延迟、圆形死区边界、两段折线、扳机双侧满偏 ±1000、
    符号掩码 0x05 只翻 X、HID 降位。

    编译器按顺序找：PATH 里的 gcc -> Qt 自带 MinGW gcc -> D:\msys64\mingw64\bin\gcc.exe。
    产物 exe 写到系统临时目录，不在仓库里留编译产物。
    退出码：0 = 全部通过；1 = 有断言失败；2 = 找不到 C 编译器。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File D:\DWGC\tools\run_core_tests.ps1
#>
param(
    [string]$Root = ''
)

$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = Split-Path -Parent $PSScriptRoot
}

$coreDir = Join-Path $Root 'firmware\DWGC_Joystick'
$testDir = Join-Path $Root 'firmware\test'
$testSrc = Join-Path $testDir 'test_core.c'
$coreSrc = Join-Path $coreDir 'joystick_core.c'

foreach ($p in @($testSrc, $coreSrc)) {
    if (-not (Test-Path -LiteralPath $p)) {
        Write-Output "[FAIL] 找不到源文件: $p"
        exit 1
    }
}

# ---- 找 C 编译器 ----
$gcc = $null
$cand = @()
$cmd = Get-Command gcc -ErrorAction SilentlyContinue
if ($cmd) { $cand += $cmd.Source }
$cand += @(
    'D:\QT\Tools\mingw1310_64\bin\gcc.exe',
    'D:\msys64\mingw64\bin\gcc.exe',
    'D:\msys64\ucrt64\bin\gcc.exe',
    'C:\msys64\mingw64\bin\gcc.exe'
)
foreach ($c in $cand) {
    if ($c -and (Test-Path -LiteralPath $c)) { $gcc = $c; break }
}
if (-not $gcc) {
    Write-Output '[FAIL] 找不到 gcc（PATH / Qt MinGW / msys64 都没有）。可手动运行：'
    Write-Output "  gcc -std=c99 -O2 -Wall -Wextra -I`"$coreDir`" `"$testSrc`" `"$coreSrc`" -lm"
    exit 2
}

# ---- 编译（gcc 若不在 PATH，把它所在目录临时加进 PATH，确保 cc1 / 运行时 DLL 找得到） ----
$gccDir = Split-Path -Parent $gcc
$env:PATH = $gccDir + ';' + $env:PATH
$outExe = Join-Path $env:TEMP 'dwgc_core_tests.exe'

Write-Output "== joystick_core 单元测试 =="
Write-Output ("编译器: {0}" -f $gcc)
Write-Output ("源文件: {0}" -f $testSrc)
Write-Output ''

$errFile = Join-Path $env:TEMP 'dwgc_core_tests_build.err'
$prevEap = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $gcc -std=c99 -O2 -Wall -Wextra "-I$coreDir" -o $outExe $testSrc $coreSrc -lm 2> $errFile
$cc = $LASTEXITCODE
$ErrorActionPreference = $prevEap
if (Test-Path -LiteralPath $errFile) {
    $ccErr = Get-Content -LiteralPath $errFile -Encoding UTF8 | Where-Object { $_ -ne '' }
    if ($ccErr) { $ccErr | ForEach-Object { Write-Output ("  [cc] " + $_) } }
}
if ($cc -ne 0) {
    Write-Output ''
    Write-Output "[FAIL] 编译失败（gcc exit=$cc）"
    exit 1
}

# ---- 运行 ----
& $outExe
$runCode = $LASTEXITCODE
Write-Output ''
if ($runCode -eq 0) {
    Write-Output '结果: 全部通过'
} else {
    Write-Output "[结果] 有断言失败（exit=$runCode）"
}
exit $runCode