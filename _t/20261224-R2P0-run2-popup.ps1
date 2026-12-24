Add-Type -AssemblyName System.Windows.Forms
Start-Sleep -Seconds 320
[System.Windows.Forms.MessageBox]::Show("R-2 第 2 轮已到 5 分钟：请轻推左摇杆、右摇杆各几圈，保持约 1 分钟，不要拔线、不要松开 C 键胶带。", "DWGC R-2 第2轮提示", [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]::Information) | Out-Null