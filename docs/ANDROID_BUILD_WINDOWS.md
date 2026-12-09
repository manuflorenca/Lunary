# Builds Android no Windows

Execute no PowerShell a partir da raiz do repositório. Use uma instalação de Python compatível, Java/Android SDK e as ferramentas solicitadas pelo Flet 1.1.4. A nuvem não possui Flutter/Android SDK e não gerou artefatos.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
```

Flet CLI 1.1.4 aceita `apk`, `aab`, `--split-per-abi`, `--arch`, `--exclude`, `--include` e `--flutter-build-args`. A CLI usa Flutter 3.47.9. `flutter build apk` e `flutter build appbundle` produzem builds release por padrão. Os comandos abaixo passam `--release` explicitamente.

## APK universal

```powershell
flet build apk --flutter-build-args=--release --output build/apk-universal
```

## APKs separados por arquitetura

```powershell
flet build apk --split-per-abi --flutter-build-args=--release --output build/apk-por-arquitetura
```

O Flutter emite variantes para ABIs suportadas pela toolchain e configuração do projeto. `--arch arm64-v8a` restringe o build a uma ABI se for necessária uma variante específica.

```powershell
flet build apk --arch arm64-v8a --flutter-build-args=--release --output build/apk-arm64
```

## Android App Bundle

```powershell
flet build aab --flutter-build-args=--release --output build/aab
```

## Medição e conteúdo

```powershell
Get-ChildItem build/apk-universal, build/apk-por-arquitetura, build/aab -Recurse -File |
  Select-Object FullName, Length

py tools/analyze_android_artifact.py build/apk-universal/app-release.apk
py tools/analyze_android_artifact.py build/aab/app-release.aab
```

O script mostra o tamanho do artefato, entradas maiores, agregação por diretório e alinhamentos `PT_LOAD` das bibliotecas ELF incluídas. Para comparar bases, execute o mesmo build e script em cada commit, com a mesma versão da toolchain. Para validação final de alinhamento 16 KB, confirme também com as ferramentas Android e em um dispositivo compatível. O relatório do script é um diagnóstico e não substitui a validação da Play Console.

## Inclusão de arquivos

O Flet 1.1.4 empacota o diretório da aplicação e oferece exclusões via `--exclude` ou `tool.flet.app.exclude`, e inclusões via `--include` ou `tool.flet.app.include`. Não foram adicionadas exclusões ao projeto porque ainda não há uma lista de caminhos não utilizados comprovada. Os protótipos em `experiments/` ficam fora de `assets/` e não são carregados pelo aplicativo.
