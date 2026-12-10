# Otimização avançada do Lunary 0.1.20

A fase começou no commit `8462a2d` de `otimizacao-pre-beta`, com checkout limpo e 110 testes aprovados. A tag `recuperacao-pre-fase2-8462a2d` marca essa referência no GitHub. O APK experimental veio da release `v0.1.20-otimizacao-test.1`. Seu conteúdo difere do checkout, inclusive pela presença de OGG em `assets/sounds/experimental`.

## Composição medida no Android

O arquivo publicado tem **98.441.560 bytes**, apenas a ABI arm64-v8a, e SHA-256 `1896709f8fdec1f278d05894a22f05ba4b88f9d563dc43be8232432dd83fada6`. A tabela conta os contêineres uma vez e exclui cabeçalhos ZIP, alinhamento e assinatura.

| Componente | Bytes no ZIP externo | Bytes após descompressão da entrada |
|---|---:|---:|
| 77 bibliotecas nativas | 51.703.616 | 51.703.616 |
| Aplicativo Python e seus assets, app.zip | 33.834.691 | 37.948.344 |
| Biblioteca padrão, stdlib.zip | 4.238.129 | 10.969.679 |
| Dependências Python, sitepackages.zip | 2.882.998 | 8.250.802 |
| Recursos Android em res/ | 2.498.150 | 2.588.597 |
| classes.dex | 1.109.877 | 2.770.940 |
| Recursos Flutter | 1.077.639 | 2.313.172 |
| Todas as entradas, incluindo as menores | 97.733.991 | 117.131.413 |

Entre as bibliotecas nativas estão Dart AOT (15.991.688 bytes), engine Flutter (11.763.360), CPython 3.14 (5.909.416), libcrypto (4.544.368), zstd (1.995.016) e SQLite (1.217.120). A inspeção dos ELF encontrou alinhamento PT_LOAD de pelo menos 16 KiB e as 77 entradas começam em offsets múltiplos de 16 KiB. Teste de execução em aparelho de 16 KiB continua pendente. Tamanho instalado exige medição no aparelho. Download da Play exige AAB e especificação do aparelho.

Dentro de app.zip há cinco WAV e cinco OGG. As quatro pastas de desenvolvimento excluídas anteriormente já estavam ausentes. Ainda havia README, changelog e três atualizadores de tema compilados. O pyproject agora exclui esses cinco caminhos. A política de privacidade da interface vem de services/privacy.py. O Flet já exclui build, pastas ocultas e ambientes virtuais por padrão. Os documentos e as licenças continuam no repositório.

## Distribuição, runtime e limites

A CLI 1.1.4 espera Flutter 3.47.9 e ativa por padrão a compilação do app e dos pacotes Python e a limpeza de pacotes. No artefato há bytecode, metadados, tzdata, recursos de ícones e plugins de imagem. Não encontramos flet-cli, flet-desktop, flet-web, pip nem pytest em sitepackages.zip. A biblioteca padrão inclui unittest, pdb, pydoc e doctest. Excluir nomes por análise estática seria insuficiente para garantir imports condicionais e compatibilidade. O runtime, a engine, Dart AOT, SQLite, TLS e a descoberta de plugins precisam continuar funcionais. Minificação e resource shrinking exigem inspeção do build Gradle efetivo. Não habilitamos regras R8 adicionais nem removemos símbolos ou codecs à mão.

[PACOTES_APK_ARM64.csv](PACOTES_APK_ARM64.csv) atribui os membros de sitepackages.zip aos RECORD disponíveis, incluindo correspondência .py → .pyc. A contagem exclui bibliotecas ELF externas e caminhos sem dono verificável. [DEPENDENCIAS_PRODUCAO.csv](DEPENDENCIAS_PRODUCAO.csv) registra o grafo de dependências, versões e tamanhos instalados no Linux. O núcleo de interface é Flet, os players usam Flet Audio e os lembretes usam Flet Notifications. Pillow decodifica JPEG, PNG e WebP, orienta a foto segundo EXIF, recorta, redimensiona, compõe transparência, exporta JPEG sem EXIF e valida fotos de backups. A foto é escolhida no aparelho. Adiamos a importação do Pillow para prepare_photo. Um seletor ou decodificador nativo sozinho não reproduz essas operações nem a validação offline dos backups. Não há substituto equivalente validado.

## Medições comparáveis

| Métrica | Original | Primeira otimização | Avançada |
|---|---:|---:|---:|
| APK universal | ~188 MiB informados | — | — |
| APK ARM64 | — | 93,88 MiB medidos na release | Sem novo build |
| AAB / download Play / instalado | — | — | Não medidos |
| Assets em Git, bytes | 37.183.067 | 36.898.720 | 36.197.176 |
| PNG, bytes | 8.104.707 | 7.820.360 | 7.153.932 |
| Animações WebP, bytes | 21.429.524 | 21.429.524 | 21.394.408 |
| WAV padrão, bytes | 7.347.546 | 7.347.546 | 7.347.546 |
| Runtime Python | — | CPython e stdlib na tabela acima | Mesmas dependências declaradas |
| Bibliotecas nativas | — | 51.703.616 bytes | Sem novo build |
| Dependências diretas | 4 | 4 | 4 |
| Import de main no Linux | — | 220 ms | 140 ms |
| Pico de alocação Python em conquistas | — | 68.491.402 bytes | 7.046 bytes |
| CPU em conquistas com tracemalloc ativo | — | 1,165 s | 0,021 s |
| Bateria e RAM total em aparelho | — | — | Não medidas |
| SQLite, conquistas com 100 mil sessões | — | 466,80 ms | 39,61 ms |
| Testes aprovados | 107 | 110 | 114 |

O import é uma observação em processo novo, sem primeira renderização. Pico e CPU correspondem a uma chamada com 100 mil sessões fictícias, todas da mesma matéria e dia. O pico depende da quantidade de dias e matérias distintos. Valores de Linux não medem Android, Windows, FPS ou bateria. O script de SQLite abaixo distribui as sessões por 365 dias e mede tempo de parede sem tracemalloc.

## Imagens e animações

OxiPNG 9.1.1 nível 3 reduziu **59 PNG em 666.428 bytes**. Foram verificadas dimensões, RGBA decodificado e informações de cor. A recompressão WebP sem perdas manteve 7 candidatos menores com RGBA idêntico quadro a quadro, duração individual, loop e metadados verificados, poupando **35.116 bytes**. A seleção comparou medianas de oito decodificações alternadas por versão no Pillow/Linux e descartou um candidato cuja mediana aumentou. O novo total economiza **701.544 bytes (1,90%)** sobre a etapa anterior e **985.891 bytes (2,65%)** sobre o original. Nenhuma alteração com perdas entrou em assets.

O experimento Q90 percorreu as 48 animações anteriores à recompressão desta fase, abrangendo 714 quadros. O total caiu para 13.526.924 bytes, com zero diferenças no alfa, mesmas dimensões, contagens, durações e loops. Quarenta e sete candidatos ficaram menores. Somente os menores economizariam 7.904.000 bytes naquela base. Os três maiores ganhos vieram do laço nos estados triste, carente e esperançosa, juntos 3.484.044 bytes. O erro absoluto RGB médio máximo foi 24,748 em escala 0–255, incluindo pixels transparentes. A decodificação de alguns candidatos ficou mais lenta. O ranking lista cada tamanho, tempo e erro. [Ranking das 48 animações](RANKING_WEBP_Q90.csv)

O experimento de acessórios usa a caixa alfa como âncora, escala e posiciona a base por quadro e armazena uma correção RGBA diferencial sem perdas, incluindo oclusões. Nos cinco acessórios em idle, a reconstrução em memória atingiu **zero diferenças em todos os 80 quadros**. Mesmo desconsiderando índices e a base compartilhada, os resíduos custaram 700.895 a 1.615.035 bytes por acessório, contra 178.024 a 490.488 bytes dos originais. Só reconstruir os 16 quadros custou de 19,76 a 53,11 ms por acessório no Linux, além da decodificação da base. Isso descarta essa implementação. Não estabelece que toda composição por camadas seja inviável. Artes-fonte com âncoras e máscaras autorais seriam outro experimento. Atlas de quadros inteiros também exigiriam decodificação e retenção de superfícies adicionais. Permanecem as animações renderizadas nativamente pelo Flet.

## Áudio e estimativa de tamanho

A variante descartável gerada por stage_audio_experiment.py contém somente cinco arquivos do codec escolhido, muda as cinco referências na cópia e preserva os serviços, o volume, os callbacks, os alarmes e os WAV originais no Git. OGG soma 283.035 bytes. Também testamos FLAC no FFmpeg com reconstrução PCM byte a byte dos cinco WAV. Os fluxos FLAC medidos somaram 1.405.417 bytes. Os grilos duram 11 s. Ambos os alarmes contêm exatamente 20 repetições de 3 s; o arquivo de 60 s mantém o limite mesmo se Python estiver suspenso. Não substituímos a parada nativa pelo encerramento de um loop via Python. A compatibilidade dos codecs, interrupção e emenda do loop exigem audição em ambos os sistemas. Licenças e proveniência estão em SONS_AMBIENTES.md.

O modelo reproduz o ZIP interno com os membros reais e mede DEFLATE nível 6. O controle de app.zip divergiu da compressão publicada em apenas 216 bytes. Mantendo os demais componentes do APK fixos, os seguintes cenários **estimados**, sem assinatura ou instalação nova, resultam em:

| Cenário sobre o APK experimental publicado | Tamanho modelado |
|---|---:|
| PNG/WebP sem perdas e exclusões novas, com os dois codecs de áudio da release | 93,16 MiB |
| Idem com OGG único | 89,54 MiB |
| OGG e todos os candidatos q90 menores | 82,04 MiB |
| OGG e compactação das bibliotecas nativas | 59,77 MiB |
| OGG, q90 e compactação das bibliotecas nativas | 52,26 MiB |

O cálculo comprime separadamente as 77 .so, de 51.703.616 para 20.484.872 bytes. A opção oficial de empacotamento legado Android permite testar essa hipótese. Pode exigir extração das bibliotecas durante instalação, aumentar espaço instalado, afetar o carregamento e alterar o alinhamento do ZIP. Os números não são builds verificados nem um limite mínimo da arquitetura. Sem q90, já há uma hipótese concreta para investigar a meta de 60 MiB em APK para instalação direta. A entrega pela Play distribui splits e tem compressão própria.

## CPU, SQLite e memória

services/achievements.py consulta contagem e Pomodoros, agrupa durações por data e lê matérias distintas dentro do mesmo snapshot. Preserva strip/casefold Unicode, níveis, sequência, progresso e as vinte medalhas. A atualização periódica do humor lê apenas o total de hoje e a última data anterior com estudo. EXPLAIN mostrou busca em idx_sessions_date para ambos e índice de cobertura para MAX. O cálculo de notificações futuras continua usando o histórico diário completo. A remoção de trabalho ocorre a cada consulta sem criar cache sujeito a invalidação por edição, restauração ou exclusão.

O backup v2 passou a escrever JSON compacto. A validação, o diário de restauração, a transação e o limite de 20 MiB continuam ativos. O cronômetro conserva os mesmos relógios e checkpoints. Ajustamos os mocks de clock_gettime para Windows e cobrimos ausência de uma ou ambas APIs. Os loops de Home e Foco têm cancelamento ao desmontar ou invalidar a tarefa. Evitamos mudar frequência e permissões sem evidência de dispositivo.

| Operação, tempo em ms anterior → avançado | 1.000 sessões | 10.000 | 100.000 |
|---|---:|---:|---:|
| Primeira página do histórico | 1,63 → 1,64 | 14,15 → 11,15 | 109,58 → 115,69 |
| Filtro por matéria | 0,63 → 0,64 | 2,70 → 2,60 | 27,77 → 28,71 |
| Estatísticas semanais e dados do gráfico | 0,28 → 0,28 | 0,54 → 0,53 | 2,80 → 2,72 |
| Conquistas usadas em Início | 3,59 → 0,85 | 29,44 → 3,62 | 466,80 → 39,61 |
| Dados para o humor atual | 0,49 → 0,16 | 2,77 → 0,17 | 29,22 → 0,51 |
| Exportar | 15,13 → 13,17 | 126,60 → 106,13 | excede 20 MiB |
| Preparar e aplicar restauração | 28,90 → 22,90 | 242,13 → 195,74 | sem exportação válida |

Uma execução por escala em SQLite temporário. Medimos o serviço que fornece o gráfico, sem renderização. O banco de 100 mil sessões é utilizável no histórico, mas o backup ultrapassa o limite mesmo compacto. Corrigir esse limite exige um formato ou fluxo de exportação discutido separadamente. Não reduzimos durabilidade para melhorar tempos.

## Reprodução no PowerShell

Use pastas novas. Para comparar a referência, clone novamente e use a tag de recuperação em uma cópia somente para build. Repita na mesma máquina, toolchain e configuração de assinatura. Use emulador de teste para evitar atualizar uma instalação com dados pessoais.

~~~powershell
git clone --single-branch -b otimizacao-pre-beta https://github.com/manuflorenca/Lunary.git Lunary-fase2
Set-Location Lunary-fase2
py -m venv .venv
$py = (Resolve-Path .venv/Scripts/python.exe).Path
$flet = Join-Path (Split-Path $py) 'flet.exe'
& $py -m pip install -r requirements.txt
$env:FLET_APP_STORAGE_DATA = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
& $py -m unittest discover -s tests -v
& $py tools/benchmark_sqlite.py
& $flet run main.py
& $flet build apk --arch arm64-v8a --output build/arm64 -- --release
& $flet build apk --output build/universal -- --release
& $flet build aab --output build/bundle -- --release
$apk = (Get-ChildItem build/arm64 -Recurse -Filter *.apk | Select-Object -First 1).FullName
& $py tools/analyze_android_artifact.py $apk
Get-FileHash $apk
~~~

Execute cada experimento separadamente. O staging lê o HEAD do checkout e recusa destinos existentes. FLAC requer ffmpeg no PATH. Para q90 use o diretório experimental novo abaixo e inspecione movimentos, bordas e transparência nos dois temas. O modelo usa o APK **publicado com os dois codecs**, e não um build futuro.

~~~powershell
& $py tools/stage_audio_experiment.py ../Lunary-OGG
& $py tools/stage_audio_experiment.py ../Lunary-FLAC --codec flac
& $py tools/rank_animations.py ../Lunary-Q90 --quality 90
& $py tools/stage_audio_experiment.py ../Lunary-OGG-Q90 --candidates ../Lunary-Q90
& $py tools/accessory_residual.py assets/luna/luna_idle.webp assets/accessories/crown/luna_idle.webp
& $py tools/model_android_size.py C:/testes/lunary-publicado.apk --candidates ../Lunary-Q90
Push-Location ../Lunary-OGG
& $flet run main.py
& $flet build apk --arch arm64-v8a --output build/arm64 -- --release
& $flet build apk --arch arm64-v8a --android-legacy-packaging --output build/arm64-legacy -- --release
Pop-Location
~~~

Repita o par run/build em Lunary-FLAC para testar FLAC. Para avaliar Q90 no app, repita run/build em Lunary-OGG-Q90. Essa pasta combina OGG com os candidatos WebP menores. Verifique grilos, chuva, latido, pausa, volume, alarme manual e os 60 s em primeiro e segundo plano. Para os builds ARM64 normal e legado, compare tamanho, instalação, abertura, consumo em disco e a execução em um emulador de 16 KiB. Para o AAB, use bundletool get-device-spec, build-apks e get-size total com a mesma especificação de aparelho. Meça a RAM com adb shell dumpsys meminfo e o tempo de abertura com adb shell am start -W no mesmo dispositivo. A decisão de incorporar codecs, compressão q90 e empacotamento legado depende dos resultados desses testes. Os commits de desempenho, testes, compressão sem perdas e exclusões podem ser revisados separadamente no PR.
