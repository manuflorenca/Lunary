# Relatório de auditoria e otimização

O APK experimental publicado posteriormente e as medições da fase seguinte estão no [relatório avançado](RELATORIO_OTIMIZACAO_AVANCADA.md).

## Etapa 2 — otimizações implementadas

Trabalho realizado na branch `otimizacao-pre-beta`, baseada no commit da auditoria inicial. `main` e `backup-0.1.20-pre-codex` permaneceram intactas. Não havia APK nem AAB no checkout.

Foi aplicada recompressão PNG sem perdas a 45 imagens. Dimensões, modo de cor e pixels decodificados foram comparados com os arquivos do commit base. Nenhuma animação WebP ou imagem foi redimensionada. Os protótipos OGG estão fora de `assets/`, não são referenciados pelo app e não substituem os WAV.

### Correção da medição inicial

O primeiro relatório registrou 36.019.682 bytes por uma soma incompleta dos subdiretórios e dos arquivos diretamente em `assets/`. A soma dos blobs do commit base `c6c89da`, conferida com `git ls-tree -r -l`, é **37.183.067 bytes** em 115 arquivos. Os arquivos diretamente na raiz de `assets/` somavam 1.445.329 bytes. A diferença publicada de 1.163.385 bytes ficou fora da primeira soma. Portanto, o total de 36.019.682 bytes estava incorreto. Após a recompressão, os arquivos de assets somam 36.898.720 bytes.

## Diagnóstico inicial

- `pyproject.toml` declara quatro dependências diretas: Flet, Flet Audio, Flet Notifications e Pillow. As três extensões Flet estão fixadas na mesma versão do Flet.
- `requirements.txt` contém 56 linhas fixadas que incluem ferramentas CLI/build e runtimes desktop/web além das dependências transitivas. O pacote de produção é definido pelos quatro itens de `project.dependencies` em `pyproject.toml`.
- `assets` ocupa 37.183.067 bytes (aproximadamente 35,5 MiB) em 115 arquivos. A pasta `assets/accessories` ocupa 21.964.058 bytes, `assets/sounds` 7.347.546 bytes e `assets/luna` 4.428.564 bytes. Há também 25 medalhas/conquistas, 7 arquivos de marca e 2 arquivos de fonte/licença.
- Não foram encontrados arquivos de assets idênticos por SHA-256. A repetição entre acessórios é estrutural, com arquivos correspondentes a vários estados da mascote, e não duplicação binária simples.
- Os cinco WAV são mono, 22.050 Hz, 16 bits. Durações: `luna.wav` 23,7 s, dois alarmes 60 s, `night.wav` 11 s e `rain.wav` 11,9 s. Conversão de formato exige validação no Flet Audio em Android e Windows e comparação auditiva dos loops.
- `target_sdk_version` está em 36, `min_sdk_version` em 24 e a permissão de alarme exato está declarada. O identificador da organização e a versão permanecem conforme o projeto.
- O histórico registra melhorias anteriores em timer, paginação de histórico e consultas SQLite. As medições de bateria, memória e inicialização em dispositivos reais continuam pendentes.

## Arquivos e recursos alterados

- 45 PNG em `assets/` foram recomprimidos sem perdas com Pillow. Pixels, dimensões e modo de cor são idênticos aos originais.
- `experiments/audio_ogg/` contém protótipos OGG Vorbis qualidade 4. Eles ficam fora de `assets/` e não são usados pelo app.
- `tools/analyze_android_artifact.py` analisa entradas, tamanhos por pasta e segmentos ELF `PT_LOAD` das bibliotecas `.so` em APK/AAB.
- `tests/test_android_artifact.py` testa os principais caminhos do analisador.
- `docs/ANDROID_BUILD_WINDOWS.md` registra comandos PowerShell de build e análise.
- `docs/ASSET_INVENTORY.csv` registra formato, dimensões, quadros, modo, transparência e tamanhos antes/depois para os 73 arquivos em `assets/accessories` e `assets/luna`.
- `experiments/webp_q90/` contém duas animações experimentais e uma comparação visual. `luna_idle.webp` 242.004 → 146.068 bytes. `crown/luna_idle.webp` 254.384 → 230.640 bytes. Ambas preservam alpha, 16 quadros, 1.920 ms e loop. PSNR RGB de 26,35 dB e 24,10 dB. Em amostra lossless, os pixels e a duração foram preservados, mas o WebP cresceu de 589.410 para 1.592.674 bytes, então não apliquei essa recompressão.
- `experiments/luna_layer_prototype/` guarda animação base, sobreposição derivada, reconstrução e imagem comparativa. Na amostra, 238.758/1.567.504 pixels (15,2317%) diferiram após composição. O alinhamento/escala impede substituir as imagens vestidas.
- `tools/prepare_ogg_test.ps1` cria uma variante de teste no clone separado indicado pelo usuário.
- `docs/TESTE_EXPERIMENTAL_AUDIO.md` contém instruções para testar OGG no Windows e gerar APK ARM64 no Android.
- `docs/RELATORIO_OTIMIZACAO.md` e `CHANGELOG.md` documentam os resultados.

## Recursos, dependências e arquitetura

Nenhum asset foi removido. A recompressão alterou a codificação de 45 PNGs, preservando pixels. A economia foi 284.347 bytes em `assets`, sendo 156.936 bytes em `assets/accessories` e `assets/luna`.

Os protótipos OGG mantêm as durações WAV. Tamanhos WAV → OGG: `luna.wav` 1.045.294 → 16.740 bytes, alarme 2.646.044 → 58.635 bytes, alarme de descanso 2.646.044 → 71.806 bytes, `night.wav` 485.144 → 65.552 bytes e `rain.wav` 525.020 → 70.302 bytes. O conjunto protótipo ocupa 283.035 bytes de áudio contra 7.347.546 bytes, 96,1% menos em tamanho. São arquivos com perdas e a medição não atesta qualidade auditiva nem compatibilidade com Flet Audio. Os WAV originais continuam em produção.

O Flet CLI 1.1.4 foi instalado apenas em `/tmp` para inspeção. Ele declara Flutter 3.47.9 e oferece `tool.flet.app.exclude`/`include` e flags equivalentes. O pacote `flet` requer `httpx`, `oauthlib`, `repath` e `msgpack` além das integrações opcionais CLI, Web e desktop. O pacote CLI requer `flet`, `flet-platform-assets`, `watchdog`, `packaging`, `qrcode`, `cookiecutter` e suas transitivas. As extensões `flet-audio`, `flet-notifications` e Pillow seguem declaradas diretamente pelo app. `requirements.txt` contém 56 pins, inclusive CLI/build, runtimes desktop/web e dependências transitivas. A CLI resolve as dependências de runtime do `project.dependencies` em `pyproject.toml`; manter essa lista de instalação não as empacota automaticamente como dependências do app. Não foram removidas linhas sem conhecer o fluxo local de desenvolvimento/CI.

Foi configurado `tool.flet.app.exclude = ["docs", "tests", "tools", "experiments"]`, compatível com a CLI 1.1.4 e coberto por teste. `assets` permanece incluído. A variante OGG copia seus arquivos para `assets/sounds/experimental` apenas no clone temporário antes de compilar.

As animações com acessórios foram inspecionadas e possuem 6 a 17 quadros. Não foram fundidas com uma animação base compartilhada, pois o novo método pode alterar alinhamento, transparência e fluidez e não há renderização de dispositivo para validar.

## Métricas e testes

| Métrica | Antes | Depois | Redução |
|---|---:|---:|---:|
| APK universal | Não disponível | Não gerado | Não medida |
| APK por arquitetura | Não disponível | Não gerado | Não medida |
| AAB | Não disponível | Não gerado | Não medida |
| Assets do repositório | 37.183.067 bytes | 36.898.720 bytes | 284.347 bytes (0,76%) |
| Imagens e animações em accessories + luna | 26.392.622 bytes | 26.235.686 bytes | 156.936 bytes (0,59%) |
| Protótipos WebP q90 fora do app | — | 376.708 bytes (dois arquivos) | Originais combinados 496.388 bytes; redução experimental 24,1% |
| Áudios WAV em produção | 7.347.546 bytes | 7.347.546 bytes | 0 |
| Protótipos OGG fora do app | — | 283.035 bytes | 96,1% menores que WAV combinados |
| Fontes e licença | 163.572 bytes | 163.572 bytes | 0 |
| Dependências diretas no projeto | 4 | 4 | 0 |
| Linhas fixadas em requirements.txt | 56 | 56 | 0 |
| Inicialização, RAM e bateria | Não medida em dispositivo | Não medida | Não medida |
| Consultas SQLite | Sem benchmark de referência | Sem alteração | Não medida |

`python -m compileall -q main.py services screens components styles tests tools` concluiu com sucesso. A suíte original aprovou 107 testes com `FLET_APP_STORAGE_DATA=/tmp/lunary-optimization-tests`. Os testes de analisador e configuração do pacote também passaram, totalizando 110 testes. PNGs alterados foram comparados contra o commit base e preservam pixels, dimensões e modo. `git diff --check` passou.

Não foram realizados testes em Android ou Windows, teste auditivo dos OGGs, benchmark de memória/bateria/inicialização, nem build release. Não há medição de tamanho APK/AAB ou ganho de desempenho.

## Riscos e limitações

- Os arquivos de animação com acessórios ocupam a maior parcela do conjunto de assets. Sobreposição em tempo de execução pode reduzir armazenamento, mas pode introduzir diferenças de alinhamento e custo de composição. Precisa de validação visual e de desempenho em dispositivo.
- Os protótipos OGG usam compressão com perdas e precisam de audição e teste no Flet Audio. Valide alarmes, interrupção e transições dos loops em Windows e Android antes de qualquer troca.
- Os protótipos WebP q90 reduzem tamanho, mas têm erro RGB medido. A qualidade deve ser aprovada manualmente antes de qualquer uso no app.
- A composição base + acessório tem diferença de pixels e posicionamento na amostra e permanece experimental.
- O ambiente não possui Flutter/Android SDK nem artefatos release. O tamanho de distribuição e o alinhamento 16 KB das bibliotecas nativas ainda não foram verificados. O script local prepara a inspeção.
- Os testes são automatizados e locais. Não representam validação da experiência em aparelhos reais.

## Próximas verificações

- Executar os comandos PowerShell de `docs/ANDROID_BUILD_WINDOWS.md` e inspecionar os artefatos gerados.
- Mapear por referência estática e dinâmica o uso de assets, funções e imports antes de qualquer remoção.
- Gerar builds Android release por ABI e AAB em toolchain compatível, medir cada componente e verificar alinhamento de páginas de 16 KB das bibliotecas nativas.
- Fazer testes visuais e auditivos em Android e Windows antes de otimizar mídia.
- Medir inicialização, memória, consultas SQLite e consumo em aparelhos representativos com dados fictícios.
- Reexecutar a suíte com o diretório temporário `FLET_APP_STORAGE_DATA` configurado.

## Instruções de build

Os comandos PowerShell de build universal, por ABI e AAB estão em `docs/ANDROID_BUILD_WINDOWS.md`. A clonagem isolada para teste OGG e build ARM64 está em `docs/TESTE_EXPERIMENTAL_AUDIO.md`. CLI Flet 1.1.4 foi inspecionada, mas não compilou Android nesta nuvem por falta do SDK e da toolchain. O documento inclui análise local do APK/AAB e verificação preliminar dos segmentos ELF.
