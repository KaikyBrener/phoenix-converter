<#
  Build do PHOENIX Converter para Windows.

  Uso (PowerShell, na raiz do projeto):
      powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
      powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1 -SampleDav C:\caminho\arquivo.dav

  O que faz:
    1. cria .venv e instala requirements-lock.txt (versões e hashes fixos; Python 3.12+)
    2. baixa o FFmpeg da versão fixada em -FfmpegVersion (build "essentials" do gyan.dev) para vendor\ffmpeg, confere o
       SHA-256 e para se ele não bater
    3. roda os testes
    4. gera dist\PHOENIX_Converter\ com o FFmpeg dentro
    5. executa dist\PHOENIX_Converter\PHOENIX_Converter.exe --selftest e mostra o relatório
    6. gera o instalador dist\installer\PHOENIX_Converter_Setup_<versão>.exe (Inno Setup 6) e o
       arquivo .sha256 dele. Sem o Inno Setup instalado a etapa é pulada, a menos que
       -RequireInstaller seja passado (o build de release usa).
#>
param(
    [string]$SampleDav = "",
    [switch]$SkipTests,
    [switch]$RequireInstaller,
    # Versão exibida no instalador e no nome do arquivo, ex. 2.0.0-rc.1 (padrão: a do app)
    [string]$ReleaseLabel = "",
    # Assinatura Authenticode (opcional): certificado .pfx; a senha vem de $env:PHOENIX_CERT_PASSWORD.
    # Sem certificado, nada é assinado e o Windows SmartScreen alerta quem instalar.
    [string]$CertificatePath = "",
    # FFmpeg fixo: mudar a versão exige o SHA-256 publicado pelo gyan.dev para o mesmo arquivo
    # (https://www.gyan.dev/ffmpeg/builds/packages/ffmpeg-<versão>-essentials_build.zip.sha256).
    # Fica na série 8.x: o FFmpeg 9 usa a API 13.1 do NVENC, que exige driver NVIDIA 610+, e as
    # GTX 900/1000 param no driver 580 — com ele, essas placas nunca usariam a GPU.
    [string]$FfmpegVersion = "8.1",
    [string]$FfmpegSha256 = "8748283d821613d930b0e7be685aaa9df4ca6f0ad4d0c42fd02622b3623463c6"
)
# Mesmo arquivo em dois lugares: o espelho do gyan.dev no GitHub (mais estável) e o próprio site.
# O SHA-256 é conferido de qualquer forma, então a origem não muda o que entra no build.
$FfmpegUrls = @(
    "https://github.com/GyanD/codexffmpeg/releases/download/$FfmpegVersion/ffmpeg-$FfmpegVersion-essentials_build.zip",
    "https://www.gyan.dev/ffmpeg/builds/packages/ffmpeg-$FfmpegVersion-essentials_build.zip"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Step($text) { Write-Host "`n=== $text" -ForegroundColor Cyan }

function Get-Download($urls, $outFile) {
    # Sites de download às vezes respondem 503 por alguns minutos: tenta de novo com espera
    # crescente e passa para o próximo endereço antes de desistir.
    $ProgressPreference = "SilentlyContinue"
    $errors = @()
    foreach ($url in $urls) {
        foreach ($wait in 0, 10, 30, 60) {
            if ($wait) { Write-Host "Nova tentativa em $wait s..."; Start-Sleep -Seconds $wait }
            try {
                Write-Host "Baixando $url"
                Invoke-WebRequest -Uri $url -OutFile $outFile -UseBasicParsing
                return
            } catch {
                $reason = $_.Exception.Message
                Write-Warning "Falha ao baixar ${url}: $reason"
                $errors += "${url}: $reason"
            }
        }
    }
    throw "Não foi possível baixar o FFmpeg:`n$($errors -join "`n")"
}

function Sign-File($file) {
    if (-not $CertificatePath) { return }
    $signtool = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\signtool.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName | Select-Object -Last 1
    if (-not $signtool) { throw "signtool.exe não encontrado (Windows SDK)" }
    & $signtool.FullName sign /f $CertificatePath /p $env:PHOENIX_CERT_PASSWORD /fd SHA256 `
        /tr "http://timestamp.digicert.com" /td SHA256 /d "PHOENIX Converter" $file
    if ($LASTEXITCODE -ne 0) { throw "Falha ao assinar $file" }
}

Step "1/6 Ambiente Python"
# Prefere o launcher "py" (instalado pelo instalador do python.org); "python" pode ser só o
# atalho da Microsoft Store, que não executa nada.
# O lock (requirements-lock.txt) foi gerado para o Python 3.12: ele tem prioridade; outra versão
# 3.12+ só é usada, com aviso, se não houver 3.12.
$pythonLauncher = $null
$candidates = @(@("py", "-3.12"), @("python"), @("python3"), @("py", "-3"))
foreach ($exactOnly in $true, $false) {
    foreach ($candidate in $candidates) {
        $cmd = Get-Command $candidate[0] -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        $extra = @($candidate | Select-Object -Skip 1)
        $version = & $candidate[0] @extra -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($LASTEXITCODE -ne 0 -or $version -notmatch '^3\.(\d+)$') { continue }
        $minor = [int]$Matches[1]
        if (($exactOnly -and $minor -eq 12) -or (-not $exactOnly -and $minor -ge 12)) {
            $pythonLauncher = $candidate
            Write-Host "Python $version encontrado ($($candidate -join ' '))"
            if ($minor -ne 12) { Write-Warning "O lock foi gerado para o Python 3.12; usando $version" }
            break
        }
    }
    if ($pythonLauncher) { break }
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
# Exatamente as versões do lock, conferidas pelo hash (o pip do venv não é atualizado)
& $py -m pip install --require-hashes -r requirements-lock.txt --quiet
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar dependências" }

Step "2/6 FFmpeg embutido"
$vendor = Join-Path $root "vendor\ffmpeg"
$vendorVersion = Join-Path $vendor "VERSION"
$haveVersion = if (Test-Path $vendorVersion) { (Get-Content $vendorVersion -Raw).Trim() } else { "" }
if (-not ((Test-Path "$vendor\ffmpeg.exe") -and (Test-Path "$vendor\ffprobe.exe") -and
          ($haveVersion -eq $FfmpegVersion))) {
    if (Test-Path $vendor) { Remove-Item -Recurse -Force $vendor }
    New-Item -ItemType Directory -Force -Path $vendor | Out-Null
    $zip = Join-Path $env:TEMP "phoenix_ffmpeg.zip"
    $extract = Join-Path $env:TEMP "phoenix_ffmpeg"
    Get-Download $FfmpegUrls $zip
    $hash = (Get-FileHash -Algorithm SHA256 $zip).Hash.ToLower()
    if ($hash -ne $FfmpegSha256.ToLower()) {
        Remove-Item -Force $zip
        throw "SHA-256 do FFmpeg não confere (esperado $FfmpegSha256, obtido $hash). Build interrompido."
    }
    Write-Host "SHA-256 do FFmpeg conferido"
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
    if (-not (Test-Path (Join-Path $vendor "LICENSE"))) { throw "Licença do FFmpeg não encontrada no pacote" }
    Set-Content -Path $vendorVersion -Value $FfmpegVersion -Encoding ascii
}
& "$vendor\ffmpeg.exe" -version | Select-Object -First 1
# Os testes que chamam "ffmpeg" usam o mesmo binário que vai no instalador
$env:PATH = "$vendor;$env:PATH"

if (-not $SkipTests) {
    Step "3/6 Testes"
    & $py -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw "Testes falharam" }
}

Step "4/6 PyInstaller"
& $py -m PyInstaller pyinstaller.spec --noconfirm --clean
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falhou" }
Sign-File (Join-Path $root "dist\PHOENIX_Converter\PHOENIX_Converter.exe")

Step "5/6 Autoteste do executável"
$exe = Join-Path $root "dist\PHOENIX_Converter\PHOENIX_Converter.exe"
$arguments = @("--selftest")
if ($SampleDav) { $arguments += $SampleDav }
$proc = Start-Process -FilePath $exe -ArgumentList $arguments -Wait -PassThru
$report = Join-Path $env:LOCALAPPDATA "PHOENIX Converter\selftest.txt"
if (Test-Path $report) { Get-Content $report }
if ($proc.ExitCode -ne 0) { throw "Autoteste reportou falhas (veja acima)" }

Step "6/6 Instalador (Inno Setup)"
$version = (Select-String -Path "app\__init__.py" -Pattern '__version__ = "([^"]+)"').Matches[0].Groups[1].Value
$iscc = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
$isccPath = if ($iscc) { $iscc.Source } else { Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe" }
if (-not (Test-Path $isccPath)) {
    $hint = "Inno Setup 6 não encontrado (instale com: winget install JRSoftware.InnoSetup)"
    if ($RequireInstaller) { throw $hint }
    Write-Warning "$hint. Instalador não gerado."
} else {
    $label = if ($ReleaseLabel) { $ReleaseLabel } else { $version }
    if (-not $label.StartsWith($version)) { throw "ReleaseLabel '$label' não corresponde à versão do app $version" }
    & $isccPath "/DAppVersion=$version" "/DAppVersionLabel=$label" "installer\phoenix_converter.iss"
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup falhou" }
    $installer = Join-Path $root "dist\installer\PHOENIX_Converter_Setup_$label.exe"
    Sign-File $installer
    $installerHash = (Get-FileHash -Algorithm SHA256 $installer).Hash.ToLower()
    Set-Content -Path "$installer.sha256" -Value "$installerHash  $(Split-Path -Leaf $installer)" -Encoding ascii
    Write-Host "Instalador: $installer"
    Write-Host "SHA-256:    $installerHash"
}

Write-Host "`nPronto: $exe" -ForegroundColor Green
