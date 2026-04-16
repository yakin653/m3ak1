# M3AK sur telephone USB : un seul SDK sur le PATH, ADB stabilise, cible explicite (-d SERIAL).

$ErrorActionPreference = "Continue"

function Get-AndroidSdk {
  $root = $env:ANDROID_SDK_ROOT
  if (-not $root) { $root = $env:ANDROID_HOME }
  if (-not $root -or -not (Test-Path $root)) {
    $root = Join-Path $env:LOCALAPPDATA "Android\sdk"
  }
  if (Test-Path $root) { return $root.TrimEnd("\") }
  return $null
}

function Get-FirstAdbDeviceSerial {
  param([string]$AdbPath)
  $raw = & $AdbPath devices -l 2>&1
  foreach ($line in $raw) {
    if ($line -match "^([\w\.\-]+)\s+device\s") {
      return $Matches[1]
    }
  }
  return $null
}

function Test-AdbShellReachable {
  param([string]$AdbPath, [string]$Serial)
  if (-not $Serial) { return $false }
  $out = & $AdbPath -s $Serial shell echo m3ak_ping 2>&1 | Out-String
  return ($out -match "m3ak_ping")
}

$sdk = Get-AndroidSdk
if (-not $sdk) {
  Write-Error "Android SDK introuvable. Installe Android Studio ou definis ANDROID_SDK_ROOT."
  exit 1
}

$env:ANDROID_SDK_ROOT = $sdk
$env:ANDROID_HOME = $sdk
$platformTools = Join-Path $sdk "platform-tools"
if (-not (Test-Path $platformTools)) {
  Write-Error "platform-tools manquant : $platformTools"
  exit 1
}

# Un seul adb en tete de PATH (evite melange Android Studio / Flutter / ancien SDK -> offline)
$badAdb = Get-Command adb -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -ne (Join-Path $platformTools "adb.exe") }
if ($badAdb) {
  Write-Host "[ADB] Autre(s) adb.exe sur le systeme : on force celui du SDK."
}
$env:PATH = "$platformTools;$env:PATH"
$adb = Join-Path $platformTools "adb.exe"

Write-Host "[ADB] Redemarrage du serveur..."
& $adb kill-server 2>$null | Out-Null
Start-Sleep -Milliseconds 800
& $adb start-server 2>$null | Out-Null
Start-Sleep -Milliseconds 600

# Essaie de faire sortir les peripheriques USB du mode offline (ADB recent)
& $adb reconnect offline 2>$null | Out-Null
Start-Sleep -Milliseconds 500

$serial = $null
$maxAttempts = 25
for ($i = 0; $i -lt $maxAttempts; $i++) {
  $list = & $adb devices 2>&1 | Out-String
  if ($list -match "\toffline") {
    Write-Host "[ADB] Peripherique offline (tentative $($i+1)/$maxAttempts)..."
    & $adb usb 2>$null | Out-Null
    & $adb reconnect offline 2>$null | Out-Null
    Start-Sleep -Seconds 2
  }
  $serial = Get-FirstAdbDeviceSerial $adb
  if ($serial -and (Test-AdbShellReachable $adb $serial)) {
    break
  }
  if ($list -match "\tunauthorized") {
    Write-Warning "Debloquez le telephone et acceptez le debogage USB (toujours autoriser)."
  }
  if (-not $serial) {
    Write-Host "[ADB] Aucun appareil en etat 'device'. Branchez USB, mode Fichiers, debogage USB actif."
  }
  Start-Sleep -Seconds 2
}

if ($serial -and (Test-AdbShellReachable $adb $serial)) {
  $env:ANDROID_SERIAL = $serial
  Write-Host "[ADB] OK : $serial (ANDROID_SERIAL fixe pour cette session)"
} else {
  Write-Warning "[ADB] Impossible de joindre un shell sur le telephone. Corrige USB puis relance. Suite du script Flutter quand meme..."
  Remove-Item Env:ANDROID_SERIAL -ErrorAction SilentlyContinue
}

$ndk28 = Join-Path $sdk "ndk\28.2.13676358"
if (-not (Test-Path $ndk28)) {
  $ndk28 = Join-Path (Get-AndroidSdk) "ndk\28.2.13676358"
}
if (Test-Path "$ndk28\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe") {
  $env:ANDROID_NDK_HOME = $ndk28
} elseif ($env:ANDROID_NDK_HOME) {
  Write-Host "ANDROID_NDK_HOME deja defini : $($env:ANDROID_NDK_HOME)"
} else {
  Write-Warning "NDK 28.2 introuvable - SDK Manager ou ANDROID_NDK_HOME."
}

Set-Location $PSScriptRoot

$flutterArgs = $args
if ($env:ANDROID_SERIAL) {
  Write-Host "[Flutter] flutter run -d $($env:ANDROID_SERIAL) ..."
  flutter run -d $env:ANDROID_SERIAL @flutterArgs
} else {
  Write-Host "[Flutter] flutter run (aucun serial sur) ..."
  flutter run @flutterArgs
}
