# Diagnostic complet : pourquoi Flutter voit encore "offline" ou ne lance pas sur l'OPPO
$ErrorActionPreference = "Continue"
$sdk = $env:ANDROID_SDK_ROOT
if (-not $sdk) { $sdk = $env:ANDROID_HOME }
if (-not $sdk) { $sdk = Join-Path $env:LOCALAPPDATA "Android\sdk" }
$adb = Join-Path $sdk "platform-tools\adb.exe"

Write-Host "========== OU SONT LES adb.exe ? (conflit = souvent offline) ==========" -ForegroundColor Cyan
Get-Command adb -All -ErrorAction SilentlyContinue | ForEach-Object { $_.Source }

Write-Host "`n========== SDK utilise ==========" -ForegroundColor Cyan
Write-Host "ANDROID_SDK_ROOT=$env:ANDROID_SDK_ROOT"
Write-Host "adb=$adb exists=$(Test-Path $adb)"

if (Test-Path $adb) {
  Write-Host "`n========== adb version ==========" -ForegroundColor Cyan
  & $adb version

  Write-Host "`n========== adb devices -l ==========" -ForegroundColor Cyan
  & $adb devices -l

  Write-Host "`n========== Test shell par serial ==========" -ForegroundColor Cyan
  $lines = & $adb devices 2>&1
  foreach ($line in $lines) {
    if ($line -match "^([\w\.\-]+)\s+(\w+)") {
      $serial = $Matches[1]
      $state = $Matches[2]
      Write-Host "--- $serial [$state] ---"
      if ($state -eq "device") {
        & $adb -s $serial shell echo "shell_ok"
      } else {
        Write-Host "(pas de shell : etat pas OK)"
      }
    }
  }
}

Write-Host "`n========== flutter devices (extrait) ==========" -ForegroundColor Cyan
Set-Location $PSScriptRoot
flutter devices 2>&1

Write-Host "`n========== Si OFFLINE persiste (OPPO / ColorOS) ==========" -ForegroundColor Yellow
Write-Host "1) Options developpeur : activer AUSSI 'Debogage USB (parametres de securite)' si la ligne existe."
Write-Host "2) Reparer pilote : Gestionnaire de peripheriques Windows > Portable / Android > mettre a jour le pilote (Google USB Driver ou site OPPO)."
Write-Host "3) Wi-Fi : Sur le tel, 'Debogage sans fil' > 'Appairer avec code'. Puis sur PC :"
Write-Host "   adb pair IP:PORT   (code affiche sur le tel)"
Write-Host "   adb connect IP:PORT"
Write-Host "4) Un SEUL adb : cette session doit utiliser celui du SDK. Lance TOUJOURS : .\\run_on_android.ps1"
