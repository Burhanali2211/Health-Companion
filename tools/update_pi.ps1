# Puts the version on this laptop onto the Raspberry Pi. Run by double-clicking update-pi.cmd.
param([string]$Pi = "cristy@192.168.137.70")

Set-Location (Split-Path $PSScriptRoot -Parent)
$ssh = @("-o", "BatchMode=yes", "-o", "ConnectTimeout=8")

Write-Host "Looking for the Raspberry Pi..."
$power = ssh @ssh $Pi "vcgencmd get_throttled; od -An -tu4 --endian=big /proc/device-tree/chosen/power/max_current"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Cannot reach the Pi. Switch it on, plug the Ethernet cable into this laptop, wait one minute, and run this again." -ForegroundColor Yellow
    exit 1
}
if ((($power -join " ") -notmatch "throttled=0x0\b") -or ([int]("$($power[-1])".Trim()) -lt 3000)) {
    Write-Host "WARNING: the Pi's power supply is weak ($($power -join ', ')). It may switch off." -ForegroundColor Yellow
    if ((Read-Host "Type yes to continue anyway") -ne "yes") { exit 1 }
}

$package = Join-Path $env:TEMP "hc-update.tar.gz"
tar --exclude=__pycache__ -czf $package assistant tools
if ($LASTEXITCODE -ne 0) { Write-Host "Could not pack the files." -ForegroundColor Red; exit 1 }

Write-Host "Copying..."
scp -q @ssh $package "${Pi}:hc-update.tar.gz"
if ($LASTEXITCODE -ne 0) { Write-Host "Copy failed. Nothing changed on the Pi." -ForegroundColor Red; exit 1 }
# Kashmiri voice: the speech model (138 MB, copied once) and two Python packages on the Pi.
if (Test-Path "models\kashmiri-asr\model.int8.onnx") {
    $size = (Get-Item "models\kashmiri-asr\model.int8.onnx").Length
    $onPi = ssh @ssh $Pi "stat -c %s assistant-models/kashmiri-asr/model.int8.onnx 2>/dev/null"
    if ("$onPi".Trim() -ne "$size") {
        Write-Host "Copying the Kashmiri speech model (138 MB)..."
        ssh @ssh $Pi "mkdir -p assistant-models/kashmiri-asr"
        scp -q @ssh models\kashmiri-asr\config.json models\kashmiri-asr\vocab.txt models\kashmiri-asr\model.int8.onnx "${Pi}:assistant-models/kashmiri-asr/"
        if ($LASTEXITCODE -ne 0) { Write-Host "The model did not copy. Run this again." -ForegroundColor Red; exit 1 }
    }
    ssh @ssh $Pi "Documents/Health-Companion/backend/venv/bin/python -c 'import onnx_asr, onnxruntime' 2>/dev/null"
    if ($LASTEXITCODE -ne 0) {
        if ((Read-Host "The Pi needs to download two packages for Kashmiri voice (onnxruntime, onnx-asr). Type yes to download") -eq "yes") {
            ssh @ssh $Pi "Documents/Health-Companion/backend/venv/bin/python -m pip install onnxruntime onnx-asr==0.13.0"
            if ($LASTEXITCODE -ne 0) { Write-Host "Download failed (does the Pi have internet?). Updating without Kashmiri voice." -ForegroundColor Yellow }
        }
    }
} else {
    Write-Host "No speech model on this laptop: updating without Kashmiri voice." -ForegroundColor Yellow
}
# strip Windows line endings, in case an editor added them
ssh @ssh $Pi "tar -xzOf hc-update.tar.gz tools/update_remote.sh | tr -d '\r' | bash"
exit $LASTEXITCODE
