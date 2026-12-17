# Lunary 0.9.0 · validação em Android

Todos os cenários físicos abaixo estão pendentes. Usar perfil test, um aparelho sem histórico pessoal e dados fictícios. Instalar conforme PLAY_090.md, com o patch cumulativo Lunary-estabilidade.patch em lugar do patch antigo. O pacote tem o mesmo identificador do aplicativo principal. Não desinstalar a instalação pessoal nem substituir sua base de dados.

Registrar por ensaio modelo, versão Android, versão do fabricante, versão do app, SHA-256, condições de bateria, permissões, horário do início, horário esperado, entrega observada, quantidade de avisos, resultado e eventual diferença de histórico. Repetir em Galaxy S21, Xiaomi e outro Android, incluindo Android 13+ e 14+ em instalação limpa. Usar também API 24 quando disponível.

## Preparação em PowerShell 7.4+

Depois de instalar as dependências e configurar o SDK conforme PLAY_090.md, executar na raiz da revisão.

```powershell
$code = [int](Read-Host "versionCode de teste")
./tools/play.ps1 -Mode test -Code $code
$apk = Read-Host "Caminho absoluto do APK verificado"
apkanalyzer manifest print $apk | Select-String 'POST_NOTIFICATIONS|SCHEDULE_EXACT_ALARM|USE_EXACT_ALARM|ScheduledNotificationReceiver|ScheduledNotificationBootReceiver|targetSdkVersion'
Get-FileHash -Algorithm SHA256 $apk
adb devices
adb install $apk
```

Exigir POST_NOTIFICATIONS e SCHEDULE_EXACT_ALARM, receptores de agendamento e target 36. Investigar qualquer USE_EXACT_ALARM. Confirmar a versão e os canais nas configurações do sistema. Para observar alarmes pendentes em aparelho de teste, usar `adb shell dumpsys alarm | Select-String 'com.manuflorenca.lunary'` antes e depois de começar, pausar e encerrar. Não divulgar logs de dispositivos pessoais.

## Roteiro

- [ ] **Pomodoro bloqueado.** Escolher Matemática, foco de 1 min, iniciar e bloquear imediatamente. Verificar um aviso de descanso e apenas um som, respeitando os ajustes. Desbloquear e conferir a etapa seguinte e um único registro de 60 s. Repetir com 25 min, inclusive sob economia de energia e repouso prolongado, sem USB. Completar o descanso curto, o último foco e o descanso longo. Conferir mensagens distintas e ausência de descanso no total.
- [ ] **Segundo plano.** Iniciar 5 min, minimizar, abrir outro app, observar matéria, modo e contagem regressiva silenciosa. Tocar no contador e conferir retorno ao foco. Minimizar novamente, aguardar o fim e comparar horário real e duração salva. Repetir no Livre com tempo crescente. Trocar a matéria entre sessões e procurar resíduos da anterior. O lembrete diário deve permanecer independente.
- [ ] **Pausa e retomada.** Pausar após 15 s, confirmar remoção do contador e aguardar além do prazo antigo. Não pode tocar alarme. Retomar e verificar novo prazo sem o intervalo pausado. Alternar rapidamente pausa e retomada, finalizar e iniciar outra matéria. Não aceitar alerta antigo.
- [ ] **Contínuo e Início.** Configurar duração curta, usar o cartão para voltar sem reiniciar. Verificar pausa, retorno, explicação do bloqueio de modos e botão de encerrar. Finalizar manualmente e conferir um registro. Repetir até o final natural. Confirmar conclusão sem iniciar outra sessão nem duplicar o histórico. Repetir sem matéria ativa e com fonte grande, tema escuro e tela estreita.
- [ ] **Permissões.** Testar as quatro combinações de notificações e alarmes exatos permitidos ou negados. Em Perfil → Configurações → Alarmes e lembretes usar Verificar alarmes exatos e Notificações do Android. Verificar canal do contador bloqueado, conclusão silenciada, não perturbe, economia de bateria, concessão posterior e revogação. Sem autorização exata medir eventuais atrasos. O cronômetro deve continuar mesmo sem entrega.
- [ ] **Processo e recuperação.** Voltar ao Início do Android, aguardar checkpoints, testar remoção dos recentes e, separadamente, morte em segundo plano pelo sistema. Após reabrir duas vezes conferir somente o último tempo protegido, um único ID e ausência de contador antigo. Testar também fechamento normal após encerrar e parada forçada nas configurações. A parada forçada pode cancelar alarmes e impedir entregas até reabertura. Remover dos recentes não equivale necessariamente a forçar parada.
- [ ] **Sons.** Ouvir chuva por pelo menos 90 s em alto-falante e fones. Anotar cortes periódicos próximos a múltiplos de 11,904 s. Alterar volume, misturar noite e Luna, pausar durante o carregamento, continuar e encerrar. Testar o alarme sem reinício de trilhas e sem sobreposição de sons de conclusão.
- [ ] **Luna.** Abrir Início, alternar foco, pausa, descanso e conclusão. Testar cada acessório, temas e navegação repetida. Procurar transparência incorreta, salto de escala, tremulação e perda de acessório. Comparar fluidez e memória na mesma sequência com Perfetto ou Android Studio Profiler.
- [ ] **Atualização e distribuição.** Em instalação de teste com assinatura compatível, verificar migração sem desinstalar, banco e histórico fictícios, totais, conquistas, metas, exportação e restauração. Repetir verificações de UMP, assinatura, APK universal e AAB descritas em PLAY_090.md. Não publicar antes de resolver desvios.

## Interpretação

Um agendamento aceito indica que a ponte recebeu o pedido. Não comprova que o sistema tocou o som. Se o bloqueio suspender a aplicação antes da atualização do canal sonoro, a programação inicial silenciosa pode permanecer. Registrar separadamente entrega, som e reconciliação do relógio. Em caso de atraso só com economia de bateria, comparar com as mesmas permissões sem economia. Não exigir isenção permanente da otimização de bateria.
