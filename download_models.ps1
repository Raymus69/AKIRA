# ============================================
# AKIRA - Script de descarga de modelos
# Descarga automáticamente Llama 3.2 (GGUF) y Vosk (voz→texto)
# Estos modelos son genéricos y NO se versionan en Git por su peso.
# ============================================

$ErrorActionPreference = "Stop"

# Rutas base (relativas a la raíz del proyecto AKIRA)
$root = $PSScriptRoot
$llamaDir = Join-Path $root "services\ai_service\models"
$voskDir = Join-Path $root "services\voice_client\models"

# URLs de descarga directa
$llamaUrl = "https://huggingface.co/unsloth/Llama-3.2-1B-Instruct-GGUF/resolve/main/Llama-3.2-1B-Instruct-Q4_K_M.gguf"
$voskUrl = "https://alphacephei.com/vosk/models/vosk-model-small-es-0.42.zip"

$llamaFile = Join-Path $llamaDir "Llama-3.2-1B-Instruct-Q4_K_M.gguf"
$voskZip = Join-Path $voskDir "vosk-model-small-es-0.42.zip"
$voskExtracted = Join-Path $voskDir "vosk-model-small-es-0.42"

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  AKIRA - Descarga de modelos" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

# ---- Crear carpetas si no existen ----
New-Item -ItemType Directory -Force -Path $llamaDir | Out-Null
New-Item -ItemType Directory -Force -Path $voskDir | Out-Null

# ---- Descargar modelo de Llama ----
if (Test-Path $llamaFile) {
    Write-Host "`n✅ Modelo de Llama ya existe, se omite descarga." -ForegroundColor Green
} else {
    Write-Host "`n🔄 Descargando modelo de Llama 3.2 (1B, ~808MB)..." -ForegroundColor Yellow
    Write-Host "   Esto puede tardar varios minutos según tu conexión."
    Invoke-WebRequest -Uri $llamaUrl -OutFile $llamaFile
    Write-Host "✅ Modelo de Llama descargado correctamente." -ForegroundColor Green
}

# ---- Descargar y extraer modelo de Vosk ----
if (Test-Path $voskExtracted) {
    Write-Host "`n✅ Modelo de Vosk ya existe, se omite descarga." -ForegroundColor Green
} else {
    Write-Host "`n🔄 Descargando modelo de Vosk (español, ~40MB)..." -ForegroundColor Yellow
    Invoke-WebRequest -Uri $voskUrl -OutFile $voskZip

    Write-Host "📦 Extrayendo..." -ForegroundColor Yellow
    Expand-Archive -Path $voskZip -DestinationPath $voskDir -Force

    # Limpiar el zip después de extraer
    Remove-Item $voskZip

    Write-Host "✅ Modelo de Vosk descargado y extraído correctamente." -ForegroundColor Green
}

Write-Host "`n============================================" -ForegroundColor Cyan
Write-Host "  ✅ Todos los modelos están listos" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "`nYa puedes correr: docker compose up --build`n"
