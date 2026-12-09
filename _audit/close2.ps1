foreach ($appName in @("Word.Application","KWps.Application")) {
  try {
    $app = New-Object -ComObject $appName
    $app.Visible = $false
    foreach ($d in $app.Documents) {
      Write-Output ("$appName : " + $d.FullName)
      if ($d.FullName -like "*模板版*") { $d.Close(0); Write-Output "closed" }
    }
    $app.Quit()
  } catch { Write-Output "$appName none" }
}
