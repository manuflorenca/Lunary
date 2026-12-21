# PowerShell 7.4+, Python 3.12, Flet CLI, Android SDK, JDK, bundletool.
param(
    [Parameter(Mandatory)][ValidateSet("dev","test","production")][string]$Mode,
    [Parameter(Mandatory)][ValidateRange(1,2100000000)][int]$Code,
    [string]$Bundletool = $env:BUNDLETOOL,
    [string]$Apkanalyzer = "apkanalyzer"
)
#Requires -Version 7.4
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true
$root = (Resolve-Path "$PSScriptRoot/..").Path
$work = Join-Path ([IO.Path]::GetTempPath()) ("lunary-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $work | Out-Null
$stage = Join-Path $work "lunary"
$previous = $env:FLET_APP_STORAGE_DATA
function Inspect-Package([string]$File) {
    $xml = "$File.xml"
    if ($File.EndsWith(".aab")) {
        java -jar $Bundletool validate "--bundle=$File"
        java -jar $Bundletool dump manifest "--bundle=$File" --module=base > $xml
    } else {
        & $Apkanalyzer manifest print $File > $xml
    }
    python "$root/tools/check_play_bundle.py" $File --manifest $xml --profile $Mode --code $Code
    Get-FileHash -Algorithm SHA256 $File | Format-List | Tee-Object -FilePath "$File.sha256"
}
Push-Location $root
try {
    $env:FLET_APP_STORAGE_DATA = Join-Path $work "fake-data"
    python -m unittest discover -s tests
    python tools/prepare_play_build.py $stage --profile $Mode
    $target = "apk"
    if ($Mode -eq "production") {
        $target = "aab"
        if (!$Bundletool -or !(Test-Path $Bundletool)) { throw "Defina BUNDLETOOL" }
        $Bundletool = (Resolve-Path $Bundletool).Path
    }
    Set-Location $stage
    Write-Host "Diretorio de trabalho $work"
    flet build $target --build-number $Code --build-version 0.9.0 --bundle-id com.manuflorenca.lunary -o "$work/out"
    $files = @(Get-ChildItem "$work/out" -File -Recurse -Filter "*.$target")
    if ($files.Count -ne 1) { throw "Saida inesperada" }
    $file = $files[0].FullName
    Inspect-Package $file
    if ($target -eq "aab") {
        java -jar $Bundletool build-apks "--bundle=$file" "--output=$work/check.apks" --mode=universal
        [IO.Compression.ZipFile]::ExtractToDirectory("$work/check.apks","$work/check")
        Inspect-Package "$work/check/universal.apk"
        Write-Warning "Somente verificacao tecnica. Bloqueado para publicacao ate validacao fisica, UMP, assinatura e publico-alvo."
    }
} finally {
    $env:FLET_APP_STORAGE_DATA = $previous
    Pop-Location
}
