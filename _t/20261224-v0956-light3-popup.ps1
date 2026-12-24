Add-Type -AssemblyName System.Windows.Forms
Start-Sleep -Seconds 42
[System.Windows.Forms.MessageBox]::Show("v0.9.56 quick test: PUSH left and right sticks now for 30 seconds, keep USB connected.", "DWGC", [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]::Information) | Out-Null
