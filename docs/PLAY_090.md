# Lunary 0.9.0 · preparação Android

Base local `678b8c733da81456c856a28db6d75492be24afc0`. Publicação bloqueada até concluir os itens abaixo. Nenhuma chave ou configuração de assinatura foi alterada.

## Obter a revisão no Windows

Baixe o patch fornecido no chat para Downloads. Abra PowerShell 7.4+ com Git, Python 3.12, JDK, Flutter e Android SDK instalados. Inclua platform-tools e cmdline-tools/latest/bin no PATH. Use uma pasta nova. Cada comando externo deve concluir sem erro.

```powershell
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true
$dest = Join-Path $HOME ("Lunary-Play-" + [guid]::NewGuid())
git clone --no-checkout https://github.com/manuflorenca/Lunary.git $dest
Set-Location $dest
git switch -c preparacao-play-store 678b8c733da81456c856a28db6d75492be24afc0
$patch = Join-Path $HOME "Downloads/Lunary-090.patch"
git apply --check $patch
git apply $patch
git status --short
py -3.12 -m venv .venv
$env:Path = "$PWD\.venv\Scripts;" + $env:Path
python -m pip install "flet[all]==1.1.4" "flet-ads==1.1.4" "flet-audio==1.1.4" "flet-notifications==1.1.4" "Pillow==13.0.0"
$env:PYTHONUTF8 = "1"
$env:FLET_APP_STORAGE_DATA = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
New-Item -ItemType Directory $env:FLET_APP_STORAGE_DATA
python -m unittest discover -s tests
python main.py
```

Feche a janela para continuar. O Windows usa o perfil dev. Para inspecionar a preparação separadamente, execute

```powershell
$dir = Join-Path $env:TEMP ("Lunary-" + [guid]::NewGuid())
python tools/prepare_play_build.py $dir --profile test
Get-Content "$dir/pyproject.toml"
```

O diretório gerado contém só os 169 arquivos autorizados por tools/play_files.json. As alterações futuras de código, mídia e XML exigem revisão e atualização dos hashes SHA-256 correspondentes, com LF nos arquivos de texto. Nunca gere a distribuição diretamente da pasta de desenvolvimento.

## APK e aparelho

O script cria outra pasta nova, testa, prepara, compila, extrai o manifesto, verifica o pacote e grava SHA-256. Use um versionCode de teste acordado. O identificador oficial é compartilhado, portanto use emulador ou aparelho separado sem uma instalação pessoal. Não desinstale a versão com dados reais para resolver conflitos de assinatura.

```powershell
$testCode = [int](Read-Host "versionCode de teste")
./tools/play.ps1 -Mode test -Code $testCode
$apk = Read-Host "Caminho completo do APK aprovado na verificacao tecnica"
apkanalyzer manifest print $apk
apkanalyzer manifest application-id $apk
apkanalyzer manifest version-name $apk
apkanalyzer manifest version-code $apk
Get-FileHash $apk -Algorithm SHA256
adb devices
adb install $apk
```

Para um APK sem publicidade use -Mode dev. A variante test usa Lunary TESTE e os IDs Google de demonstração. Para testar geografia EEE, defina $env:LUNARY_UMP_DEVICE com o hash de 32 dígitos hexadecimais informado pelo UMP no adb logcat e repita o build test. Não compartilhe o log. O App ID demo pode não servir as mensagens da conta real. Confirme a configuração da própria conta em teste interno com aparelho registrado como teste no AdMob, sem clicar em anúncios reais.

- Testar instalação limpa, inicialização offline, recusa e revisão do consentimento, retomada de rede e alterações em Perfil → Configurações. Verificar no dispositivo a ausência de pedidos de anúncios antes da autorização do UMP, inclusive em falhas. Distinguir tráfego de consentimento do tráfego publicitário.
- Testar sessão livre e Pomodoro, pausa, descanso, recuperação, salvamento, tela bloqueada, alarme, vibração, notificações e retorno ao primeiro plano. Conferir o limite inclusivo de 300 s, intervalo de 900 s e cinco tentativas diárias persistentes. Uma tentativa reservada pode contar mesmo se o SDK falhar.
- Examinar banner em tela pequena, rotação, temas, fontes grandes, navegação e controles. Verificar perfil, foto fictícia, matérias, metas, gráficos, sons, Luna, exportação e restauração manual, exclusão local e reinício.
- Conferir o recurso Android apontado por dataExtractionRules no APK Analyzer, exclusões nos dois blocos, restauração em aparelho novo e transferência entre aparelhos. O verificador confere a referência no manifesto e o XML de origem, sem decodificar o recurso compilado. Fabricantes podem diferir.

## AAB

Confirme antes a chave de upload existente, configuração de assinatura do Flet, requisitos atuais de SDK e o maior versionCode em todas as faixas da Play. O script não configura assinatura. Não distribua uma saída assinada para depuração. Obtenha bundletool-all.jar em https://github.com/google/bundletool/releases e confira a procedência.

```powershell
$env:BUNDLETOOL = Read-Host "Caminho completo do bundletool-all.jar"
$env:LUNARY_APP_ID = Read-Host "AdMob Android App ID com til"
$env:LUNARY_BANNER_ID = Read-Host "Bloco banner com barra"
$env:LUNARY_INTERSTITIAL_ID = Read-Host "Bloco intersticial com barra"
$code = [int](Read-Host "versionCode novo maior que todos os enviados")
./tools/play.ps1 -Mode production -Code $code
$aab = Read-Host "Caminho do AAB gerado"
java -jar $env:BUNDLETOOL validate "--bundle=$aab"
java -jar $env:BUNDLETOOL dump manifest "--bundle=$aab" --module=base > "$aab.xml"
Select-String -Path "$aab.xml" -Pattern 'package=|versionName|versionCode|allowBackup|dataExtractionRules|AD_ID|APPLICATION_ID'
python tools/check_play_bundle.py $aab --manifest "$aab.xml" --profile production --code $code
jarsigner -verify -verbose -certs $aab
keytool -printcert -jarfile $aab
Get-FileHash $aab -Algorithm SHA256
```

Compare a impressão digital com o certificado de upload da Play. O APK universal gerado por bundletool serve apenas para inspeção, pode usar assinatura de depuração padrão e não substitui os APKs divididos entregues pela Play. Não instalar esse APK sobre dados reais. Arquive hashes, commit base, patch, versão e evidências de teste. Revalidar o arquivo final exato após qualquer alteração. O script não publica nem certifica a implantação.

## Segurança dos dados · proposta monetizada

Referências para reconferir antes do envio — [declarações do Google Mobile Ads](https://developers.google.com/admob/android/privacy/play-data-disclosure), [UMP](https://developers.google.com/admob/android/privacy), [Play](https://support.google.com/googleplay/android-developer/answer/10787469). Proposta conservadora para o SDK Google, sem presumir mediação adicional. Verificar versões finais, consentimento, regiões e parceiros. A classificação de compartilhamento depende também das exceções da Play.

|Categoria|Coleta / compartilhamento|Efêmero|Obrigatoriedade proposta|Finalidade a confirmar|
|---|---|---|---|---|
|Local aproximado por IP|Sim / sim|Não presumir efêmero|Obrigatório se automático|Publicidade, análise, prevenção de fraude|
|Interações no app, visualizações e toques em anúncios|Sim / sim|Não|Obrigatório se automático|Análise, medição e publicidade|
|Registros de falhas do SDK|Sim / sim, validar classificação|Não|Obrigatório se automático|Diagnóstico, análise e estabilidade|
|Outros diagnósticos e desempenho|Sim / sim|Não|Obrigatório se automático|Análise, desempenho e fraude|
|Identificadores do dispositivo ou outros IDs, incluindo publicidade|Sim / sim|Não|Obrigatório se automático|Publicidade, análise e segurança|
|Nome, foto, matérias, tempo, metas, histórico e backups manuais|Locais no código, sem envio próprio identificado|Não aplicável|Fornecimento local opcional para nome e foto|Perfil, progresso e recuperação|
|Estado UMP e sinais de consentimento|Validar tráfego, destinatários e enquadramento em IDs|A confirmar|Conforme região|Gestão de escolhas e conformidade|

- Proposta de coleta e compartilhamento geral — sim. Marcar opcional apenas se for possível recusar a coleta inteira daquela categoria. Recusar personalização pode manter publicidade contextual. Confirmar personalização conforme mensagens e parceiros.
- Criptografia em trânsito — Google declara TLS para seu SDK. Só marcar sim globalmente após confirmar todos os fluxos do pacote final. O JSON manual local não é criptografado pelo Lunary.
- Conta Lunary — não há cadastro ou criação de conta. Exclusão local disponível em Perfil → Meus dados. Não afirmar exclusão remota pelo Google nem mecanismo de solicitação externo sem verificar o processo. A limpeza local não apaga exportações ou dados de terceiros.
- Anúncios — sim. Identificador de publicidade — sim para o perfil monetizado com AD_ID, declarar finalidades reais. Confirmar política de famílias, idade, classificação de conteúdo, mensagens publicadas, suporte, domínio e app-ads.txt. Se o público exigir tratamento específico, bloquear publicação até configurá-lo e testá-lo. Não foi pressuposto público adulto.
- O formulário, o consentimento real, os dados enviados automaticamente e o comportamento de rede ainda dependem da verificação no dispositivo. Política PT/EN editada localmente, pendente revisão e publicação separada.

## Retirada de anexos antigos

Nas releases v0.1.19, v0.9.0-beta e v0.9.0-admob-test.1 até .4, registrar URL, hash e data. Em Edit release remover somente lunary.apk e salvar. Preservar tags, código, branches e releases. Conferir anonimamente os links antigos, avaliar exposição e eventuais obrigações do incidente. A retirada não revoga downloads anteriores. Nenhuma remoção foi executada.
