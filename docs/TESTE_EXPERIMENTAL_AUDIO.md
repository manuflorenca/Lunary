# Teste experimental de áudio OGG no Windows e Android

O teste deve ser feito em um clone separado. A preparação copia os OGG para `assets/sounds/experimental` e altera os caminhos de áudio somente nesse clone. Os arquivos de produção WAV do repositório original não são tocados. O teste também altera os fontes no clone e não deve ser mesclado sem validação.

## Clone isolado no PowerShell

```powershell
$TestRepo = Join-Path $env:USERPROFILE 'Lunary-ogg-test'
git clone --single-branch --branch otimizacao-pre-beta https://github.com/manuflorenca/Lunary.git $TestRepo
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
& (Join-Path $TestRepo 'tools\prepare_ogg_test.ps1') -RepositoryPath $TestRepo
Set-Location $TestRepo
```

## Instalação, testes e reprodução no Windows

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
$env:FLET_APP_STORAGE_DATA = Join-Path $env:TEMP 'lunary-ogg-test-data'
py -m unittest discover -s tests -v
flet run main.py
```

Teste cada som ambiente, pausa/retomada, mudança de volume, alarmes e interrupção manual. Confira início e fim dos loops. O som de grilos (`night.ogg`) mantém 11 segundos. Registre o modelo do aparelho, sistema operacional e resultado. A reprodução nativa dos OGG precisa ser verificada no Flet Audio da plataforma.

## Build APK ARM64

Instale Android Studio/SDK, Java e a toolchain solicitada pelo Flet 1.1.4. Emulador ou dispositivo Android deve estar disponível para validar a instalação.

```powershell
flet build apk --arch arm64-v8a --flutter-build-args=--release --output build/apk-arm64-ogg
Get-ChildItem build/apk-arm64-ogg -Recurse -File | Select-Object FullName, Length
py tools/analyze_android_artifact.py (Get-ChildItem build/apk-arm64-ogg -Filter '*.apk' -Recurse | Select-Object -First 1 -ExpandProperty FullName)
```

O build deve ser realizado no clone de teste. Para retornar ao app padrão, descarte o clone experimental e use o checkout original.
