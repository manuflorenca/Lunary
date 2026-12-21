# Lunary Sounds · revisão para Windows e Android

A revisão para o cliente nativo Windows está em [LUNARY_SOUNDS_WINDOWS.md](LUNARY_SOUNDS_WINDOWS.md).

## Como revisar sem usar seus dados

Extraia todo o ZIP. Abra a pasta extraída no PowerShell 7.4 ou superior, com Git, Python 3.12 e o launcher `py` instalados. A preparação requer internet para GitHub e dependências. As faixas são locais.

```powershell
pwsh -NoProfile -File .\Revisar-Lunary-Sounds.ps1 -Abrir
```

Sem `-Abrir`, a revisão termina depois dos testes. Cada execução cria outra pasta em sua pasta de usuário. O script verifica SHA-256, origem e commit, cria a branch local, aplica o patch binário uma vez, verifica o conteúdo do build dev, executa a suíte e deixa as mudanças no índice para `git diff --cached`. O ambiente Python, os dados de testes e os de visualização ficam separados. Se o commit da main mudou, pare e revalide a base. Não force a aplicação. Não importe backups pessoais para testar.

Base verificada em manuflorenca/Lunary, main `de73b37f1a6a3d52e40458eb0a2f3965b29dadfc`. O commit da Jornada Lunar `c8ccf20f1f408f211f0a7104032e4fb2c2064c7f` já é ancestral e as árvores são iguais. A cópia de trabalho começou limpa na branch local `melhoria-lunary-sounds`. Sem commit, push, merge ou mudança de versão, identificador ou permissões.

## Uso

Abra **Foco → Lunary Sounds**. Toque no cartão para selecionar e no botão para tocar ou pausar. Fora de um foco ativo, o botão dá uma prévia até fechar o painel. Ative **Usar no foco** para acompanhar o próximo estudo. Durante o estudo, reproduzir ativa a preferência. Fechar o painel ou trocar de aba mantém o áudio do estudo. Pausar o relógio pausa a faixa, retomar continua da mesma posição. Uma pausa manual do áudio permanece até a retomada manual ou o fim da sessão. Descanso, conclusão e desligamento encerram a reprodução. O próximo foco habilitado começa uma nova reprodução. Abrir o app sozinho não dispara som.

O volume é salvo por faixa ao soltar o controle, inclusive em zero. O ganho máximo por faixa é 0,65 e o dos latidos é 0,40. Zero mantém a posição avançando. Desligue para interromper. A migração conserva os volumes antigos. Entre várias escolhas ativas, prevalece a primeira na ordem chuva, noite, Luna. Se nenhuma estava ativa, o automático fica desligado. A validação aceita os dois catálogos completos. Versões antigas podem rejeitar backups novos.

## Diagnóstico e mudanças

- A chuva de 114,042 s já usava loop nativo. FFmpeg decodificou o Vorbis. Nos primeiros e últimos 100 ms, o RMS era −30,15 e −29,65 dBFS. Não havia silêncio de borda. A diferença absoluta na emenda, 0,003839 em escala de 0 a 1, era pequena. Havia forte repetição interna a cada 11,404 s, com correlação 0,911. A noite de 11 s tinha salto de 0,050184. Esses achados não isolam a causa dos cortes no aparelho.
- O serviço criava três players com fontes definidas, permitia sobreposição e liberava o áudio ao pausar o estudo. Voltar com play reiniciava a faixa. A navegação de main.py já preservava o serviço. Não identifiquei reinício por tick ou por troca de aba. Preferências e alarmes não precisaram de mudanças.
- services/ambient.py registra um único Audio por serviço, sem fonte inicial. Uma trava serializa comandos e reavalia a última intenção após operações assíncronas. A fonte é preparada em silêncio. A troca reduz o ganho em quatro passos espaçados em 25 ms, encerra a anterior, carrega a seguinte e sobe o ganho. Pode haver tempo de carregamento. Não há sobreposição de players para crossfade nem reinício Python no fim do arquivo. O loop é do backend. Na web, pausa ao encerrar evita a falha reproduzida ao liberar e reabrir a mesma URL. A fonte pausada pode ficar residente até troca ou descarte. Nos clientes nativos é solicitada a liberação. Falhas têm limite de espera e aviso no painel.
- screens/focus.py sinaliza pausa separadamente do fim. O relógio não espera o player. screens/sounds.py contém o painel rolável, filtros de disponibilidade e prévia. services/sound_catalog.py centraliza as fontes e padrões. services/i18n.py inclui inglês. services/backup.py valida a ampliação. tools/play_files.json controla a distribuição por hash.
- Flet Audio 1.1.4 delega a reprodução ao audioplayers. O serviço usa MIX_WITH_OTHERS para todas as faixas. Antes só a chuva especificava essa política no mixer. Os players de alarme continuam separados, assim como vibração e canais nativos. O volume ambiente não escreve no volume do sistema. O volume de mídia do aparelho pode afetar ambos. Um alarme nativo pode coincidir com a faixa até o processo voltar a executar a transição de fase.

## Arquivos locais e direitos

Todos em assets/sounds, OGG Vorbis mono, 22.050 Hz. Oito faixas preparadas em q4. Valores integrados aproximados após decodificar, antes do ganho do player.

| Arquivo | s | bytes | LUFS | Origem e tratamento |
|---|---:|---:|---:|---|
| rain.ogg | 114 | 617380 | −30,5 | Manim8, duas camadas, filtragem e nivelamento |
| heavy.ogg | 30 | 164711 | −29,0 | Manim8 com corpo grave e ruído filtrado |
| forest.ogg | 36 | 198131 | −30,8 | vento e folhas sintetizados com fundo de LukaCafuka |
| sea.ogg | 42 | 220835 | −30,8 | síntese de ondas, bandas moduladas |
| fire.ogg | 30 | 178096 | −30,9 | síntese de brasa e estalos de decaimento curto |
| night.ogg | 33 | 188822 | −30,8 | LukaCafuka com brisa sintetizada |
| white.ogg | 18 | 108891 | −31,2 | ruído gaussiano sintetizado |
| brown.ogg | 18 | 98813 | −30,9 | síntese com queda espectral e graves limitados |
| luna.ogg | 23,702 | 16740 | — | Joao_Janz, original do app, pausas intencionais |

Os elementos sintetizados foram gerados para o projeto sem gravações adicionais, música ou voz. Podem ser incorporados ao aplicativo sem dependência de um catálogo externo. Cafeteria ficou de fora por falta de uma gravação adequada. Os WAV já adaptados do commit 1e00222 e os créditos em [SONS_AMBIENTES.md](SONS_AMBIENTES.md) são a fonte de procedência. [Chuva](https://freesound.org/people/Manim8/sounds/469050/), [grilos](https://freesound.org/people/LukaCafuka/sounds/750874/) e [latidos](https://freesound.org/people/Joao_Janz/sounds/483697/) estão documentados como [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/), que permite adaptar e distribuir comercialmente sem atribuição obrigatória. Créditos mantidos. Não foi feita autenticação independente das gravações originais. Os hashes dos WAV adaptados diferem dos hashes de entrada publicados. Para rastreabilidade, os WAV efetivamente processados têm SHA-256:

- rain.wav `3b55c9079c1eadcdff6169b3640a1448b47f7c65fa4ce053b0ff0665fd142ce0`
- night.wav `2bc627c5543e99162c4ba51debb1446abe6fd6d97244c6dca6b4e8a35872aa4b`

Processamento externo em NumPy, SciPy e FFmpeg, sem dependências adicionais no app. As gravações foram recombinadas circularmente em trechos de seis segundos sobrepostos por três, com janela senoidal de potência constante. As sínteses usam modulações periódicas ou filtragem de ruído. A escolha do corte considera a amplitude, o salto e o equilíbrio após codificar e decodificar.

## Medições e limites

- Chuva nova com correlação −0,0004 no atraso antigo, salto 0,000298 e bordas −32,00 e −32,32 dBFS. Noite com salto 0,000162. Pico absoluto máximo de 0,249 ou menos nas faixas tratadas. Sem janela de 100 ms abaixo de −39 dBFS nessas oito faixas. No FFmpeg, seis voltas de cada uma das nove faixas coincidiram amostra a amostra com o PCM repetido. Ver Sounds-audio.log. Para reproduzir a decodificação, use `ffmpeg -v error -stream_loop 5 -i assets/sounds/rain.ogg -f f32le rain-6.f32` em pasta de teste.
- A pasta de sons, incluindo os dois alarmes, passou de 822.682 para 1.922.860 bytes, aumento de 1.100.178 bytes (1,05 MiB). Em ZIP Deflate o acréscimo dos sons foi de 1.086.020 bytes. Incluindo código alterado e novos módulos do inventário, a estimativa Deflate é +1.089.241 bytes. O tamanho real de APK e AAB depende do build.
- Linux, Python 3.12 e Flet 1.1.4. A suíte anterior tinha 225 testes. A nova passou nos 236 testes em uma cópia limpa após aplicar o patch. Ela inclui concorrência, falha do decoder e de liberação, interrupção, troca, volume zero, preferências, backups, reconstrução do painel, navegação real com relógio simulado, persistência de 40.457 segundos, alarmes e staging Android. Os avisos de falha simulada nos logs fazem parte dos testes.
- Flet Web com Chromium local, em tela de teste do painel real. As nove fontes avançaram. O volume mudou sem voltar ao início. A pausa manteve 1,505 s e a retomada avançou para 2,218 s. Desligar e religar a chuva funcionou. Cliques reais confirmaram fechamento da prévia pelo botão e Esc. As capturas são do painel em navegador, sem moldura de telefone.
- Na execução longa, o navegador passou pelas cinco primeiras viradas sem um novo comando de reprodução em Python. Os eventos de espera até retomada nessas viradas duraram de 3,8 a 6,8 ms. O log de posições e eventos acompanha o pacote.
- Em ensaio separado com busca até três segundos antes do fim, a captura do sinal por Web Audio mostrou 4,13, 4,13 e 8,30 ms de zeros nas três viradas automáticas. Os demais intervalos do log incluem buscas e uma pausa comandada. Houve um evento HTML de erro ao trocar a fonte, seguido de avanço normal da floresta. O PCM do arquivo não contém essa lacuna. O backend e o dispositivo influenciam o resultado. A medição não atesta imperceptibilidade auditiva.

## Validação física pendente

Windows e Android não foram executados neste ambiente. Não houve escuta humana, medição de bateria ou memória por horas, execução de PowerShell no Windows, compilação ou inspeção de APK/AAB. O staging valida entradas para a compilação.

### Windows

1. Execute o script com -Abrir. Teste abertura sem autoplay, prévia, fechamento e escolha de som offline.
2. Ative a chuva no foco livre por dez minutos. Ouça especialmente em 1min54, 3min48, 5min42, 7min36 e 9min30. Anote ruídos, dispositivo e horário.
3. Troque rapidamente as faixas e confira ausência de duas fontes simultâneas. Ajuste para zero, teste alarme e volte a 25%. Confira a preferência após reabrir.
4. Pause e retome pelo painel e pelo timer. Navegue por todas as abas. Finalize e confira o silêncio, histórico único e duração.
5. Repita com Pomodoro e contínuo. Confira temas, janela baixa e escala de texto.

### Android

Use um dispositivo de testes e o fluxo de teste de [ANDROID_BUILD_WINDOWS.md](ANDROID_BUILD_WINDOWS.md). Confira o conteúdo final do pacote antes de distribuir. Não substitua uma instalação com dados pessoais.

1. Em API 24, versões intermediárias e API 36 quando disponíveis, teste offline com tela ligada, depois bloqueada, e volte ao app. Registre modelo, Android e políticas de bateria.
2. Alterne abas, aplicativos e saídas Bluetooth. Teste uma ligação e outro player. Ao retornar, confira posição e som real. O Flet pode não emitir PAUSED no Android durante ligações. Se a interface continuar indicando reprodução sem som, pause e retome manualmente.
3. Provoque fim de foco e descanso com tela ligada e bloqueada. Teste som, vibração, volume ambiente zero, permissão de notificações e alarme exato concedida e negada conforme a versão. Verifique volume do canal e Não Perturbe.
4. Faça uma sessão de várias horas. Mude faixa e volume, pause, retome, finalize e confira registro único, bateria e memória. Teste encerramento pelo sistema e recuperação das horas separadamente.
5. Se houver corte, compare o mesmo OGG em outro player offline e anote se coincide com a volta ou com mudança de estado.

O app mantém minSdk 24 e targetSdk 36. Não há mecanismo novo de execução persistente. Restrições do sistema, chamadas, concorrência de áudio, economia de bateria e encerramento do processo podem interromper o som. A recuperação das horas não garante recuperação da posição do áudio. Uma exigência de reprodução persistente demandaria avaliar serviço de mídia em primeiro plano, MediaSession, notificação, permissões, consumo e políticas da Play.
