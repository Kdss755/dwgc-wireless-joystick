param(
    [ValidateSet('Off','On')]
    [string]$State = 'Off'
)

$log = 'D:\DWGC\_t\set_11n_mode_result.txt'
$adapter = 'WLAN 2'
$keyword = 'IEEE11nMode'

try {
    if ($State -eq 'Off') {
        # 禁用 11n/ac/ax -> 网卡退回 802.11b/g（等价于固件 legacy 模式）
        Set-NetAdapterAdvancedProperty -Name $adapter -RegistryKeyword $keyword -DisplayValue '1. 已禁用' -NoRestart -ErrorAction Stop
    } else {
        # 恢复 802.11ax
        Set-NetAdapterAdvancedProperty -Name $adapter -RegistryKeyword $keyword -DisplayValue '4. 802.11ax' -NoRestart -ErrorAction Stop
    }
    Start-Sleep -Seconds 2
    $p = Get-NetAdapterAdvancedProperty -Name $adapter -RegistryKeyword $keyword
    "OK state=$State now=" + $p.DisplayValue | Out-File -FilePath $log -Encoding UTF8
} catch {
    "FAIL state=$State err=" + $_.Exception.Message | Out-File -FilePath $log -Encoding UTF8
}
