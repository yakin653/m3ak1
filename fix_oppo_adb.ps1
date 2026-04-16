# Remet ADB en ordre quand Flutter affiche "Device ... is offline"
# Usage : .\fix_oppo_adb.ps1

$ErrorActionPreference = "Continue"
$sdk = $env:ANDROID_SDK_ROOT
if (-not $sdk) { $sdk = $env:ANDROID_HOME }
if (-not $sdk) { $sdk = Join-Path $env:LOCALAPPDATA "Android\sdk" }
$adb = Join-Path $sdk "platform-tools\adb.exe"
if (-not (Test-Path $adb)) {
  Write-Error "adb introuvable : $adb"
  exit 1
}

Write-Host "=== 1) Arret / demarrage serveur ADB ===" -ForegroundColor Cyan
& $adb kill-server 2>$null
Start-Sleep -Milliseconds 900
& $adb start-server
Start-Sleep -Milliseconds 600

Write-Host "`n=== 2) Tentative reconnect peripheriques USB offline ===" -ForegroundColor Cyan
& $adb reconnect offline 2>$null
Start-Sleep -Seconds 1

Write-Host "`n=== 3) Liste des peripheriques ===" -ForegroundColor Cyan
& $adb devices -l

Write-Host "`n=== 4) Si encore OFFLINE sur l'OPPO, fais TOUT ca sur le telephone ===" -ForegroundColor Yellow
Write-Host "  - Ecran ALLUME et deverrouille."
Write-Host '  - Options developpeur : REPONDRE "Revoquer les autorisations de debogage USB" puis RECONNECTER le cable.'
Write-Host '  - Accepte la fenetre "Autoriser le debogage USB ?" (coche Toujours).'
Write-Host '  - USB : mode Transfert de fichiers / MTP (pas charge seule).'
Write-Host '  - Desactive temporairement "Connexion USB via Wi-Fi" si active.'
Write-Host "  - ESSAIE un AUTRE CABLE (donnees) et un port USB DIRECT sur le PC."

Write-Host "`n=== 5) Relance ce script apres reconnexion, ou directement :" -ForegroundColor Cyan
Write-Host "  cd c:\Users\yakin\m3ak" 
Write-Host "  .\run_on_android.ps1"
Write-Host ""
