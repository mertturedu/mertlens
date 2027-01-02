# Windows kurulumu. Önce uv ve Ollama: winget install astral-sh.uv Ollama.Ollama
# Çalıştırma: powershell -ExecutionPolicy Bypass -File kur.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:HF_HUB_DISABLE_TELEMETRY = "1"
$env:DO_NOT_TRACK = "1"

function Denetle { if ($LASTEXITCODE -ne 0) { throw "Komut başarısız oldu (çıkış $LASTEXITCODE)." } }

$python = ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { uv venv --python 3.13 .venv; Denetle }
# NVIDIA varsa diffusers yolu; AMD için gereksinim-rocm.txt başındaki adımlar elle yapılır.
$gereksinim = "gereksinim-ortak.txt"
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    $dizin = if ($env:TORCH_DIZINI) { $env:TORCH_DIZINI } else { "cu130" }
    uv pip install --python $python torch==2.14.1 --index-url "https://download.pytorch.org/whl/$dizin"; Denetle
    $gereksinim = "gereksinim-cuda.txt"
}
uv pip install --python $python -r $gereksinim; Denetle

function indir($depo, $surum, $klasor) {
    & .venv\Scripts\hf.exe download $depo @args --revision $surum --local-dir "base\$klasor"
    Denetle
}
indir opencv/face_detection_yunet 3cc26e7f1014a5ee5d74a42acee58bafc9d0a310 yuz-bul face_detection_yunet_2023mar.onnx LICENSE
indir opencv/face_recognition_sface 3d7082438a6e4551e840c9b2bb60b71e8da4b524 yuz-tani face_recognition_sface_2021dec.onnx LICENSE

$beyin = "gemma3:12b"
$parca = $beyin.Split(":")
$modeller = if ($env:OLLAMA_MODELS) { $env:OLLAMA_MODELS } else { Join-Path $env:USERPROFILE ".ollama\models" }
if (-not (Test-Path (Join-Path $modeller "manifests\registry.ollama.ai\library\$($parca[0])\$($parca[1])"))) {
    $sunucu = $null
    try { Invoke-RestMethod http://127.0.0.1:11434/api/version -TimeoutSec 2 | Out-Null }
    catch {
        $sunucu = Start-Process ollama -ArgumentList serve -WindowStyle Hidden -PassThru
        Start-Sleep 3
    }
    try { ollama pull $beyin; Denetle }
    finally { if ($sunucu -and -not $sunucu.HasExited) { Stop-Process $sunucu } }
}
Write-Host "Not: çizim motoru modelleri bu betikte henüz yok; yalnız yardımcı modeller ve beyin kuruldu."
Write-Host "KURULDU"
