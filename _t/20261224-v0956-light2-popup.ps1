Add-Type -AssemblyName System.Windows.Forms
Start-Sleep -Seconds 150
[System.Windows.Forms.MessageBox]::Show("v0.9.56 轻量实测（第2轮）：静置段结束。请轻推左摇杆、右摇杆各几圈，持续约 2 分钟；不要拔线。", "DWGC v0.9.56 提示", [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]::Information) | Out-Null