param(
    [Parameter(Mandatory = $true)]
    [string]$RepositoryPath
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path $RepositoryPath).Path
$prototypeDir = Join-Path $repo 'experiments\audio_ogg'
$assetDir = Join-Path $repo 'assets\sounds\experimental'

if (-not (Test-Path (Join-Path $repo '.git'))) {
    throw 'RepositoryPath must point to a separate Lunary Git checkout.'
}
if (-not (Test-Path $prototypeDir)) {
    throw "OGG prototypes not found: $prototypeDir"
}

New-Item -ItemType Directory -Force -Path $assetDir | Out-Null
Get-ChildItem -Path $prototypeDir -Filter '*.ogg' | Copy-Item -Destination $assetDir -Force

$ambientPath = Join-Path $repo 'services\ambient.py'
$ambient = Get-Content -Raw -Encoding UTF8 $ambientPath
foreach ($name in @('rain', 'night', 'luna')) {
    if (-not $ambient.Contains("`"$name.wav`"") -and
        -not $ambient.Contains("`"experimental/$name.ogg`"")) {
        throw "Could not find the expected ambient track entry: $name"
    }
    $ambient = $ambient.Replace("`"$name.wav`"", "`"experimental/$name.ogg`"")
}
[System.IO.File]::WriteAllText($ambientPath, $ambient, [System.Text.UTF8Encoding]::new($false))

$alertsPath = Join-Path $repo 'services\alerts.py'
$alerts = Get-Content -Raw -Encoding UTF8 $alertsPath
if (-not $alerts.Contains('sounds/lunary_alarm.wav') -and
    -not $alerts.Contains('sounds/experimental/lunary_alarm.ogg')) {
    throw 'Could not find the expected focus alarm source.'
}
if (-not $alerts.Contains('sounds/lunary_rest_alarm.wav') -and
    -not $alerts.Contains('sounds/experimental/lunary_rest_alarm.ogg')) {
    throw 'Could not find the expected rest alarm source.'
}
$alerts = $alerts.Replace('sounds/lunary_alarm.wav', 'sounds/experimental/lunary_alarm.ogg')
$alerts = $alerts.Replace('sounds/lunary_rest_alarm.wav', 'sounds/experimental/lunary_rest_alarm.ogg')
[System.IO.File]::WriteAllText($alertsPath, $alerts, [System.Text.UTF8Encoding]::new($false))

Write-Host "OGG test variant prepared in $repo"
Write-Host 'This checkout now points at experimental OGG files. Keep it separate from your original project.'
