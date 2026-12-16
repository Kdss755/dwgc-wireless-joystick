$end=(Get-Date).AddSeconds(240)
$log='D:\DWGC\_t\t10_wlan_guard.log'
while((Get-Date) -lt $end){
  $out = netsh wlan show interfaces 2>$null | Out-String
  $ssid = if($out -match 'SSID\s*:\s*(\S+)'){ $Matches[1] } else { '' }
  if($ssid -ne 'DWGC-AP'){
    "$(Get-Date -Format HH:mm:ss) switch from=$ssid -> DWGC-AP" | Add-Content $log
    netsh wlan disconnect interface="WLAN 2" | Out-Null
    Start-Sleep -Milliseconds 500
    netsh wlan connect name="DWGC-AP" ssid="DWGC-AP" interface="WLAN 2" | Out-Null
    Start-Sleep -Seconds 3
  }
  Start-Sleep -Seconds 2
}
