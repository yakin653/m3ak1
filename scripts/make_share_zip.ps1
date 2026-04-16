# Cree un zip leger a la racine du projet pour partage (sans venv, builds, .git, copie dupliquee m3ak/)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$stamp = Get-Date -Format "yyyyMMdd-HHmm"
$staging = Join-Path $env:TEMP "m3ak_share_$stamp"
$zipName = "m3ak_partage_$stamp.zip"
$zipPath = Join-Path $root $zipName

Write-Host "Dossier source: $root"
Write-Host "Copie (robocopy, exclusions venv/build/.git/m3ak duplique)..."

if (Test-Path $staging) { Remove-Item $staging -Recurse -Force }
New-Item -ItemType Directory -Path $staging | Out-Null

& robocopy.exe $root $staging /E /NFL /NDL /NJH /NJS /NP /R:1 /W:1 `
    /XD venv .venv __pycache__ .dart_tool build .git .gradle .idea node_modules Pods .symlinks DerivedData m3ak `
    /XF *.pyc *.zip
if ($LASTEXITCODE -ge 8) {
    Write-Error "robocopy a echoue (code $LASTEXITCODE)"
}

if (Test-Path $zipPath) { Remove-Item $zipPath -Force }

Write-Host "Compression -> $zipName ..."
Push-Location $staging
try {
    # tar -a cree un .zip (souvent plus rapide que Compress-Archive sur beaucoup de petits fichiers)
    & tar.exe -a -cf $zipPath *
    if ($LASTEXITCODE -ne 0) {
        Write-Host "tar a echoue, repli Compress-Archive..."
        if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
        Compress-Archive -Path (Join-Path $staging "*") -DestinationPath $zipPath -CompressionLevel Fastest
    }
} finally {
    Pop-Location
}

Remove-Item $staging -Recurse -Force

$sizeMb = [math]::Round((Get-Item $zipPath).Length / 1MB, 2)
Write-Host "OK -> $zipPath ($sizeMb Mo)"
Write-Host "Lis INTEGRATION.md (backend + dart_defines.json)."
