param([int]$Seconds=5,[string]$OutFile)
$p=Start-Process 'D:\Tools\Wireshark\tshark.exe' -ArgumentList '-i','\\.\USBPcap1','-w',$OutFile -PassThru -WindowStyle Hidden
Start-Sleep -Seconds $Seconds
if(-not $p.HasExited){ $p.Kill(); Start-Sleep -Milliseconds 800 }