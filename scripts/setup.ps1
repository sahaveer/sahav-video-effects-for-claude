# One-time setup on Windows. Safe to run again: it prints READY when everything is in place.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue) -or -not (Get-Command ffprobe -ErrorAction SilentlyContinue)) {
    Write-Output 'NEED_FFMPEG: run "winget install ffmpeg", open a new window, then run this again'; exit 1
}
$py = '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) {
    if (Get-Command py -ErrorAction SilentlyContinue) { py -3.12 -m venv .venv }
    if (-not (Test-Path $py) -and (Get-Command python -ErrorAction SilentlyContinue)) { python -m venv .venv }
    if (-not (Test-Path $py)) { Write-Output 'NEED_PYTHON: run "winget install Python.Python.3.12", then run this again'; exit 1 }
}
& $py -m pip install -q -r requirements.txt
& $py -c "import mediapipe, cv2, PIL, numpy; print('READY')"
exit $LASTEXITCODE
