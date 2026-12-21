# Lunary 0.9.0 · validação em Android

Todos os cenários físicos abaixo estão pendentes. Usar perfil test, um aparelho sem histórico pessoal e dados fictícios. Partir da branch teste-estabilidade no commit 829dd70f658b06ab2be5535cd12d9fdaccdc7cad. Aplicar somente Lunary-Alarmes.patch nesta base. O pacote tem o mesmo identificador do aplicativo principal. Não desinstalar a instalação pessoal nem substituir sua base de dados.

Registrar por ensaio modelo, versão Android, versão do fabricante, versão do app, SHA-256, condições de bateria, permissões, horário do início, horário esperado, entrega observada, quantidade de avisos, resultado e eventual diferença de histórico. Repetir em Galaxy (One UI), Motorola, Xiaomi/Redmi/POCO (MIUI ou HyperOS), Pixel e outro Android, incluindo Android 13+ e 14+ em instalação limpa. Usar também API 24 quando disponível.

## Preparação em PowerShell 7.4+

Salvar Lunary-Alarmes.patch em Downloads. Usar Git, Python 3.12, JDK, Flutter, Android SDK, apkanalyzer e adb no PATH. Este procedimento cria uma pasta separada.

```powershell
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true
$dest = Join-Path $HOME ("Lunary-Android-" + [guid]::NewGuid())
git clone --single-branch --branch teste-estabilidade https://github.com/manuflorenca/Lunary.git $dest
Set-Location $dest
if ((git rev-parse HEAD) -ne "829dd70f658b06ab2be5535cd12d9fdaccdc7cad") { throw "A branch avançou. Confira a base antes de aplicar." }
$patch = Join-Path $HOME "Downloads/Lunary-Alarmes.patch"
git apply --check $patch
git apply $patch
git status --short
py -3.12 -m venv .venv
$env:Path = "$PWD\.venv\Scripts;" + $env:Path
$env:PYTHONUTF8 = "1"
python -m pip install "flet[all]==1.1.4" "flet-ads==1.1.4" "flet-audio==1.1.4" "flet-notifications==1.1.4" "Pillow==13.0.0"
$env:FLET_APP_STORAGE_DATA = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
python -m unittest discover -s tests -v
$code = [int](Read-Host "versionCode de teste")
./tools/play.ps1 -Mode test -Code $code
$apk = Read-Host "Caminho absoluto do APK verificado"
apkanalyzer manifest print $apk | Select-String 'POST_NOTIFICATIONS|SCHEDULE_EXACT_ALARM|USE_EXACT_ALARM|ScheduledNotificationReceiver|ScheduledNotificationBootReceiver|minSdkVersion|targetSdkVersion'
Get-FileHash -Algorithm SHA256 $apk
adb devices
adb install $apk
```

Exigir POST_NOTIFICATIONS e SCHEDULE_EXACT_ALARM, receptores de agendamento e SDK mínimo 24 e alvo 36. Investigar qualquer USE_EXACT_ALARM. Confirmar a versão e os canais nas configurações do sistema. Para observar alarmes pendentes em aparelho de teste, usar `adb shell dumpsys alarm | Select-String 'com.manuflorenca.lunary'` antes e depois de começar, pausar e encerrar. Não divulgar logs de dispositivos pessoais.

## Roteiro

- [ ] **Pomodoro bloqueado.** Escolher Matemática, foco de 2 min, iniciar e bloquear imediatamente. Abrir a central de notificações após 20 s. Esperar matéria, fase e cerca de 01:40 em contagem regressiva, sem novo som por segundo. Verificar um aviso de descanso e apenas um som, respeitando os ajustes. Desbloquear e conferir a etapa seguinte e um único registro de 120 s. Repetir com 25 min, inclusive sob economia de energia e repouso prolongado, sem USB. Completar o descanso curto, o último foco e o descanso longo. Conferir mensagens distintas e ausência de descanso no total.
- [ ] **Segundo plano.** Iniciar 5 min, minimizar, abrir outro app, observar matéria, modo e contagem regressiva silenciosa. Tocar no contador e conferir retorno ao foco. Minimizar novamente, aguardar o fim e comparar horário real e duração salva. Repetir no Livre com tempo crescente. Trocar a matéria entre sessões e procurar resíduos da anterior. O lembrete diário deve permanecer independente.
- [ ] **Pausa e retomada.** Pausar após 15 s, confirmar horário congelado e indicação de pausa e aguardar além do prazo antigo. Não pode tocar alarme. Retomar e verificar novo prazo sem o intervalo pausado. Alternar rapidamente pausa e retomada, finalizar e iniciar outra matéria. Não aceitar alerta antigo.
- [ ] **Contínuo e Início.** Configurar 2 min, bloquear a tela por 20 s e verificar aproximadamente 00:20 decorridos na notificação. Desbloquear e usar o cartão para voltar sem reiniciar. Verificar pausa, retorno, explicação do bloqueio de modos e botão de encerrar. Finalizar manualmente e conferir um registro e confirmação visual sem som, mesmo com Som ao concluir ativo. Após o prazo antigo não pode haver novo alerta. Repetir até o final natural, inclusive com a tela bloqueada. Exigir aviso visual sem som. Confirmar conclusão sem iniciar outra sessão nem duplicar o histórico. Repetir sem matéria ativa e com fonte grande, tema escuro e tela estreita.
- [ ] **Permissões.** Testar as quatro combinações de notificações e alarmes exatos permitidos ou negados. Em Perfil → Configurações → Alarmes e lembretes usar Verificar alarmes exatos e Notificações do Android. Verificar canal do contador bloqueado, conclusão silenciada, não perturbe, economia de bateria, concessão posterior e revogação. Sem autorização exata medir eventuais atrasos. O cronômetro deve continuar mesmo sem entrega.
- [ ] **Processo e recuperação.** Voltar ao Início do Android, aguardar checkpoints, testar remoção dos recentes e, separadamente, morte em segundo plano pelo sistema. Após reabrir duas vezes conferir somente o último tempo protegido, um único ID e ausência de contador antigo. Testar também fechamento normal após encerrar e parada forçada nas configurações. A parada forçada pode cancelar alarmes e impedir entregas até reabertura. Remover dos recentes não equivale necessariamente a forçar parada.
- [ ] **Sons.** Ouvir chuva por pelo menos 4 min em alto-falante e fones. Ouvir especialmente as duas voltas nativas em 1:54 e 3:48, também com a tela bloqueada. Alterar volume, misturar noite e Luna, pausar durante o carregamento, continuar e encerrar. Testar o alarme sem reinício de trilhas e sem sobreposição de sons de conclusão.
- [ ] **Luna.** Abrir Início, alternar foco, pausa, descanso e conclusão. Testar cada acessório, temas e navegação repetida. Procurar transparência incorreta, salto de escala, tremulação e perda de acessório. Comparar fluidez e memória na mesma sequência com Perfetto ou Android Studio Profiler.
- [ ] **Atualização e distribuição.** Em instalação de teste com assinatura compatível, verificar migração sem desinstalar, banco e histórico fictícios, totais, conquistas, metas, exportação e restauração. Repetir verificações de UMP, assinatura, APK universal e AAB descritas em PLAY_090.md. Não publicar antes de resolver desvios.

## Interpretação

Um agendamento aceito indica que a ponte recebeu o pedido. Não comprova que o sistema tocou o som. Com Som ao concluir e Avisos na tela ativos, conferir os canais Fim do foco e Fim do descanso. O agendamento já deve ser sonoro na partida. Ao terminar o foco há um som de transição. Iniciar o descanso não deve repeti-lo. Repetir o teste com os canais silenciados e Não Perturbe ativo. Sem autorização do Android ou com avisos visuais desligados, não há garantia de som com o processo suspenso. Registrar separadamente entrega, som e reconciliação do relógio. Em caso de atraso só com economia de bateria, comparar com as mesmas permissões sem economia. Não exigir isenção permanente da otimização de bateria.

## Matriz de compatibilidade física pendente

Aplicar o roteiro em cada família disponível. Registrar também casos sem aparelho como pendentes. O nível de API vem de AndroidDeviceInfo.version.sdk do Flet. Se a consulta falhar, o plugin verifica as capacidades nativas. A marca não participa da decisão.

| API | Comportamento esperado e teste |
| --- | --- |
| 24–25 (Android 7) | Contagem nativa nos dois sentidos. Som e vibração por aviso. Não existem canais nem expiração automática por timeout. Verificar cancelamento explícito no fim e ao reabrir. Com processo suspenso o contador pode persistir até a retomada. |
| 26–30 (8–11) | Conferir canais, volume e expiração do contador. Sem fluxo de autorização especial de alarme exato. |
| 31–32 (12 e 12L) | Conferir acesso especial a alarmes e alternativa inexata. Até a API 32, notificações desativadas são tratadas nas configurações, sem diálogo de permissão em tempo de execução. |
| 33 (13) | Testar permissão POST_NOTIFICATIONS separadamente do acesso a alarmes. Negar e depois habilitar nas configurações. |
| 34–36 (14–16) | Repetir em instalação limpa, sem presumir acesso exato. Revogar durante uma sessão, reabrir e verificar novo agendamento. O sistema pode cancelar alarmes já agendados e encerrar o processo na revogação. Testar também a dispensa manual do contador. |

O acesso especial só é solicitado por ação explícita nas configurações. Sem acesso ou com erro ao agendar, usa-se INEXACT_ALLOW_WHILE_IDLE no mesmo ID. Mesmo alarmes exatos estão sujeitos a cotas de repouso. Medir o atraso com a tela bloqueada. Sem notificações, o estudo continua, mas a entrega nativa fica indisponível. O som do canal fica definido na criação e o usuário pode silenciá-lo.

| Aparelho | Comparar com os ajustes padrão |
| --- | --- |
| Samsung One UI | Apps suspensos e suspensão profunda |
| Motorola | Economia de bateria e modo restrito por aplicativo |
| Xiaomi, Redmi e POCO | MIUI e HyperOS, restrições em segundo plano e reinício automático quando disponível |
| Pixel e demais Androids | Bateria adaptável, Doze e restrições por aplicativo |

Não exigir permissões de fabricante, inicialização automática ou isenção de bateria. A reprodução em loop depende do player e da disponibilidade do processo. Testar com Bluetooth, chamadas e perda de foco de áudio. Conferir cartão em 320, 360, 411 e 600 dp, retrato, paisagem, janela dividida, densidades diferentes e fonte de 100%, 150% e 200%. Usar matéria longa em português e inglês. Conferir quebra de texto, acesso ao botão, rolagem e legibilidade do relógio.

## Revisão antes de atualizar o GitHub

Usar somente o patch completo sobre a base limpa indicada. Se o patch anterior já foi aplicado, partir de outro clone. Não adicionar arquivos de build, dados pessoais ou a pasta virtual. Antes de qualquer commit revisar git status --short, git diff --check e os arquivos novos em android-res/raw e tests. Confirmar novamente a branch teste-estabilidade e o hash remoto. Se o remoto avançar, interromper e revisar a compatibilidade. Manter a publicação separada da atualização de código.

## Ensaio de regressão dos alarmes após a versão Android 92

Usar dois ciclos de 1 minuto por etapa. Esperar foco, descanso curto, foco e descanso longo. Contar quatro sons, sem som adicional no encerramento ou ao iniciar a etapa seguinte. Repetir em primeiro plano, com tela bloqueada e ao retornar logo após o prazo. Pausar, pular um descanso e cancelar antes do fim devem invalidar o aviso correspondente. Repetir com som desativado e com o canal silenciado. Testar atualização sobre instalação de teste anterior para conferir que o canal v3 mantém as escolhas do usuário.

O app consulta avisos ativos e pendentes antes de substituir um agendamento atrasado. O Android não confirma reprodução acústica. Há uma janela de corrida entre consultar, cancelar e postar. Dispensar imediatamente um aviso pode torná-lo indistinguível de uma falha de entrega. Medir também esse caso. Se o aviso já sumiu e não há pendência, o app evita reenviar após cinco segundos. O fallback local depende do processo em execução. Com o sistema suspenso e sem permissão de notificações, a entrega não é garantida.
