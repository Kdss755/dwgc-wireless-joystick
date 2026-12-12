<#
  把 AX201 的「漫游主动性」调到 1. 最低值，减少连接状态下 Windows 的后台扫描
  （M12/M13 的长尾尖刺怀疑来自后台扫描时射频离开当前信道）。

  用法：双击 set_roam_low.bat（会弹 UAC，点“是”）
        恢复默认：set_roam_low.bat -Restore
  原始值：RoamAggressiveness = 1（显示为 “2. 中低”）
#>
param([switch] $Restore)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# 没提权就自己拉起来（UAC 弹窗）
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
             [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"")
    if ($Restore) { $argList += '-Restore' }
    Start-Process powershell -Verb RunAs -ArgumentList $argList | Out-Null
    exit
}

$kw     = 'RoamAggressiveness'
$target = if ($Restore) { 1 } else { 0 }        # 0 = 1.最低值，1 = 2.中低（原值）
$label  = if ($Restore) { '2. 中低（还原）' } else { '1. 最低值' }

$before = Get-NetAdapterAdvancedProperty -Name 'WLAN*' -RegistryKeyword $kw
Write-Host ("当前：{0}（RegistryValue={1}）" -f $before.DisplayValue, ($before.RegistryValue -join ',')) -ForegroundColor Gray

Set-NetAdapterAdvancedProperty -Name 'WLAN*' -RegistryKeyword $kw -RegistryValue $target
Start-Sleep -Seconds 3

$after = Get-NetAdapterAdvancedProperty -Name 'WLAN*' -RegistryKeyword $kw
Write-Host ("现在：{0}（RegistryValue={1}）→ 目标 {2}" -f $after.DisplayValue, ($after.RegistryValue -join ','), $label) -ForegroundColor Green

Write-Host ''
netsh wlan show interfaces | Select-String 'SSID|Signal|信号' | ForEach-Object { Write-Host ('  ' + $_.Line.Trim()) -ForegroundColor Gray }
Write-Host ''
Write-Host '网卡会短暂断一下再自动连回，属正常。可以关窗口了。' -ForegroundColor Yellow
Write-Host '按回车关闭...'
Read-Host | Out-Null
