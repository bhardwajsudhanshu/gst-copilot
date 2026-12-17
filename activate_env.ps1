# Activates project .venv and pins all Python, UV, HF, FastEmbed, and temp caches to F:
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvActivate = Join-Path $ProjectRoot ".venv\Scripts\Activate.ps1"

if (Test-Path $VenvActivate) {
    & $VenvActivate
} else {
    Write-Warning ".venv not found at $VenvActivate"
}

$env:PYTHONPATH = Join-Path $ProjectRoot "src"
$env:UV_CACHE_DIR = "F:\.uv-cache"
$env:UV_PYTHON_INSTALL_DIR = "F:\.uv-python"
$env:PIP_CACHE_DIR = Join-Path $ProjectRoot ".cache\pip"
$env:FASTEMBED_CACHE_PATH = Join-Path $ProjectRoot ".cache\fastembed"
$env:HF_HOME = "F:\.hf-cache"
$env:TORCH_HOME = Join-Path $ProjectRoot ".cache\torch"
$env:TMP = Join-Path $ProjectRoot ".cache\tmp"
$env:TEMP = Join-Path $ProjectRoot ".cache\tmp"

Write-Host "gst-copilot .venv active (all caches pinned to F:)" -ForegroundColor Green
