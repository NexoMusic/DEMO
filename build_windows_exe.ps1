param(
  [string]$OutputDir = "dist",
  [string]$ZipName = "video_cutter_windows.zip"
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
  Write-Error "Python no encontrado en PATH."
}

python -m pip install --upgrade pip
python -m pip install pyinstaller

if (Test-Path $OutputDir) {
  Remove-Item -Recurse -Force $OutputDir
}

pyinstaller --onefile --name video_cutter video_cutter.py

$exePath = Join-Path $OutputDir "video_cutter.exe"
if (-not (Test-Path $exePath)) {
  Write-Error "No se generó el EXE en $exePath"
}

if (Test-Path $ZipName) {
  Remove-Item $ZipName -Force
}

Compress-Archive -Path $exePath -DestinationPath $ZipName
Write-Host "ZIP generado: $ZipName"
