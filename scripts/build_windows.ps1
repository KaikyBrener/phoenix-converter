<#
  Build do PHOENIX Converter para Windows.

  Uso (PowerShell, na raiz do projeto):
      powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
      powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1 -SampleDav C:\caminho\arquivo.dav

  O que faz:
    1. cria .venv e instala requirements-dev.txt (precisa de Python 3.12+; veja README.md)
    2. baixa o FFmpeg (build "essentials", gyan.dev) para vendor\ffmpeg, se ainda não estiver lá
    3. roda os testes
    4. gera dist\PHOENIX_Converter\ com o FFmpeg dentro
    5. executa dist\PHOENIX_Converter\PHOENIX_Converter.exe --selftest e mostra o relatório
#>
param(
    [string]$SampleDav = "",
    [switch]$SkipTests,
    [string]$FfmpegUrl = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Step($text) { Write-Host "`n=== $text" -ForegroundColor Cyan }

Step "1/5 Ambiente Python"
# Prefere o launcher "py" (instalado pelo instalador do python.org); "python" pode ser só o
# atalho da Microsoft Store, que não executa nada.
$pythonLauncher = $null
foreach ($candidate in @(@("py", "-3"), @("python"), @("python3"))) {
    $cmd = Get-Command $candidate[0] -ErrorAction SilentlyContinue
    if (-not $cmd) { continue }
    $extra = @($candidate | Select-Object -Skip 1)
    $version = & $candidate[0] @extra -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
    if ($LASTEXITCODE -eq 0 -and $version -match '^3\.(\d+)$' -and [int]$Matches[1] -ge 12) {
        $pythonLauncher = $candidate
        Write-Host "Python $version encontrado ($($candidate -join ' '))"
        break
    }
}
if (-not $pythonLauncher) {
    throw @"
Python 3.12 ou superior não encontrado.
1. Baixe o Python 3.12 em https://www.python.org/downloads/windows/
2. No instalador, MARQUE "Add python.exe to PATH" e conclua.
3. Feche e abra um novo PowerShell, confira com:  py --version
4. Rode este script de novo.
"@
}
$pyExe = $pythonLauncher[0]
$pyArgs = @($pythonLauncher | Select-Object -Skip 1)

if (-not (Test-Path ".venv\Scripts\python.exe")) { & $pyExe @pyArgs -m venv .venv }
$py = Join-Path $root ".venv\Scripts\python.exe"
& $py -m pip install --upgrade pip --quiet
& $py -m pip install -r requirements-dev.txt --quiet
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar dependências" }

Step "2/5 FFmpeg embutido"
$vendor = Join-Path $root "vendor\ffmpeg"
if (-not ((Test-Path "$vendor\ffmpeg.exe") -and (Test-Path "$vendor\ffprobe.exe"))) {
    New-Item -ItemType Directory -Force -Path $vendor | Out-Null
    $zip = Join-Path $env:TEMP "phoenix_ffmpeg.zip"
    $extract = Join-Path $env:TEMP "phoenix_ffmpeg"
    Write-Host "Baixando $FfmpegUrl"
    Invoke-WebRequest -Uri $FfmpegUrl -OutFile $zip
    if (Test-Path $extract) { Remove-Item -Recurse -Force $extract }
    Expand-Archive -Path $zip -DestinationPath $extract -Force
    $bin = Get-ChildItem -Path $extract -Recurse -Filter ffmpeg.exe | Select-Object -First 1
    Copy-Item (Join-Path $bin.DirectoryName "ffmpeg.exe") $vendor
    Copy-Item (Join-Path $bin.DirectoryName "ffprobe.exe") $vendor
    $licenseDir = Split-Path -Parent $bin.DirectoryName
    foreach ($name in "LICENSE", "README.txt") {
        $file = Join-Path $licenseDir $name
        if (Test-Path $file) { Copy-Item $file (Join-Path $vendor $name) }
    }
}
& "$vendor\ffmpeg.exe" -version | Select-Object -First 1

if (-not $SkipTests) {
    Step "3/5 Testes"
    & $py -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw "Testes falharam" }
}

Step "4/5 PyInstaller"
& $py -m PyInstaller pyinstaller.spec --noconfirm --clean
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falhou" }

Step "5/5 Autoteste do executável"
$exe = Join-Path $root "dist\PHOENIX_Converter\PHOENIX_Converter.exe"
$arguments = @("--selftest")
if ($SampleDav) { $arguments += $SampleDav }
$proc = Start-Process -FilePath $exe -ArgumentList $arguments -Wait -PassThru
$report = Join-Path $env:LOCALAPPDATA "PHOENIX Converter\selftest.txt"
if (Test-Path $report) { Get-Content $report }
if ($proc.ExitCode -ne 0) { throw "Autoteste reportou falhas (veja acima)" }

Write-Host "`nPronto: $exe" -ForegroundColor Green
