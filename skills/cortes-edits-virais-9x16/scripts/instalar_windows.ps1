# Cortês edits virais 9x16 - instalador de ferramentas para Windows 10/11.
# Instala só o que estiver faltando: Python 3, FFmpeg (build completa com libx264) e numpy.
# Usa o winget (já vem no Windows 10/11 atualizado). Pode rodar quantas vezes quiser.
#
#   powershell -ExecutionPolicy Bypass -File instalar_windows.ps1

$ErrorActionPreference = 'Continue'

function Update-PathNow {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
                [Environment]::GetEnvironmentVariable('Path', 'User')
}

function Test-RealPython {
    # O Windows tem um "python" falso que só abre a Microsoft Store; este teste o ignora.
    foreach ($cmd in 'python', 'py') {
        try {
            $v = & $cmd -c "import sys; print(sys.version_info[0])" 2>$null
            if ($LASTEXITCODE -eq 0 -and $v -eq '3') { return $cmd }
        } catch {}
    }
    return $null
}

if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Host "winget nao encontrado. Instale o 'App Installer' pela Microsoft Store e rode de novo," -ForegroundColor Yellow
    Write-Host "ou instale manualmente: Python (python.org) e FFmpeg (gyan.dev/ffmpeg/builds)." -ForegroundColor Yellow
    exit 1
}

$py = Test-RealPython
if (-not $py) {
    Write-Host "Instalando Python 3..."
    winget install -e --id Python.Python.3.12 --scope user --accept-source-agreements --accept-package-agreements
    Update-PathNow
    $py = Test-RealPython
    if (-not $py) { Write-Host "Python instalado, mas feche e abra o terminal (ou o Claude) e rode de novo." -ForegroundColor Yellow; exit 1 }
} else { Write-Host "Python ok ($py)" }

if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue) -or -not (Get-Command ffprobe -ErrorAction SilentlyContinue)) {
    Write-Host "Instalando FFmpeg (Gyan.FFmpeg)..."
    winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
    Update-PathNow
    if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
        Write-Host "FFmpeg instalado, mas o PATH so atualiza ao reabrir o terminal (ou o Claude). Reabra e rode de novo." -ForegroundColor Yellow
        exit 1
    }
} else { Write-Host "FFmpeg ok" }

Write-Host "Instalando/atualizando numpy..."
& $py -m pip install --user --upgrade --quiet numpy

& $py (Join-Path $PSScriptRoot 'checar_ferramentas.py')
exit $LASTEXITCODE
