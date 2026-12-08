# Lunary 0.1.18 — etapa 1: recuperação de estudos

## Comportamento

A cada cinco segundos de uma fase de estudo e ao pausar, um registro de segurança
é salvo no SQLite local (`study_recovery`). O registro começa com zero segundos.
No encerramento normal, o tempo final é transferido para `study_sessions` e o
registro de segurança é removido na mesma transação. Cada fase tem um UUID.
Descansos do Pomodoro não criam registros. Ao iniciar novamente, registros
interrompidos com tempo positivo entram no Histórico como sessões não concluídas.
Não é feita retomada automática do cronômetro/ciclo nem é somado tempo enquanto
está fechado. O tempo desde a última gravação bem-sucedida pode ser perdido;
cinco segundos é o intervalo planejado, não garantia em suspensão ou falha de I/O.
Se o usuário programou uma restauração, a recuperação ocorre antes dela para que
entre na cópia de segurança anterior à restauração, não no histórico restaurado.
Use somente uma instância do app por diretório de dados.

## Testes automáticos (sem runtime gráfico)

No terminal, execute separadamente:

```
python tests/test_recovery_0118.py -v
python tests/test_release_0117.py -v
```

Os testes usam diretórios descartáveis. Incluem interrupção real de subprocesso,
transação revertida, repetição da recuperação, sessão normal, tempo zero, pausa,
renomeação de matéria, modos e preservação de etapas anteriores do Pomodoro.

## Testes no Windows

Use um perfil temporário **fixo para toda a sequência**, em vez de um novo
perfil a cada abertura. PowerShell:

```powershell
$env:FLET_APP_STORAGE_DATA = Join-Path $env:TEMP ("lunary-recuperacao-" + [guid]::NewGuid())
python main.py
```

1. Complete o onboarding. Inicie Livre, estude por aproximadamente 23 segundos.
2. Feche o app sem encerrar a sessão. Se desejar simular falha, finalize apenas
   o processo do Lunary de teste; não encerre processos de outros aplicativos.
3. Reabra com `python main.py` **no mesmo terminal**, sem criar outra pasta.
   Aguarde o aviso de recuperação e confira o Histórico: aproximadamente 20–23 s
   (se os checkpoints funcionaram normalmente). Não inclua o tempo fechado.
4. Feche e reabra novamente. Verifique que a sessão não foi duplicada.
5. Repita com Contínuo e Pomodoro. Teste pausar antes de fechar: o tempo salvo
   deverá ser o tempo pausado; teste também fechar durante o descanso: não deve
   surgir um novo registro de estudo. O foco concluído anterior fica salvo.
6. Encerre normalmente uma sessão e confira que ela só aparece uma vez.
7. Teste com tema escuro e inglês. Confirme que o aviso foi traduzido.
8. Feche o app de teste e remova a variável para voltar ao perfil real:

```powershell
Remove-Item Env:FLET_APP_STORAGE_DATA
flet run main.py
```

## Android (pendente)

Teste com APK atualizado, backup prévio, interrupção do processo, pausa, bloqueio
de tela e reinício. O Android pode suspender a execução Python e atrasar os
checkpoints. O teste de recuperação não garante funcionamento de timer ou alarme
em segundo plano. O sistema de áudio não foi alterado. Exclusão de dados permanece fora desta etapa.


## Etapa 2 — Backup completo

Use um perfil temporário separado conforme os comandos acima. Não teste substituição de dados no perfil pessoal.

1. Cadastre nome, foto, matéria, meta e estudo. Selecione tema escuro, inglês, modo gentil e volumes de sons. No Android, configure também um lembrete.
2. Em Perfil > Meus dados, exporte o backup JSON e confira que o arquivo não está vazio. Guarde-o fora do projeto. Não envie o arquivo ao GitHub: ele inclui dados pessoais e não é criptografado.
3. Altere o nome, tema, idioma, foto e preferências. Importe o arquivo, confira a prévia e confirme. Encerre qualquer estudo antes de confirmar. A confirmação deve levar ao Início na mesma janela e apresentar o aviso de sucesso, sem exigir reinício. Se o perfil restaurado ainda não concluiu a apresentação inicial, deve exibi-la. Confira o caminho do banco no terminal e mantenha a mesma pasta de dados. Teste também confirmar com estudo pausado ou ativo: deve bloquear sem substituir os dados.
4. Confira os registros, foto, configurações, acessórios e conquistas. A Luna e as conquistas são recalculadas a partir dos dados.
5. Exporte a cópia de recuperação e, se desejar, restaure-a para conferir o estado anterior.
6. Teste cancelar uma restauração e abrir um JSON inválido: os dados devem permanecer. Teste também um backup v1: extras ausentes devem permanecer como estão no aparelho.
7. No Android, teste restaurar lembrete ativo e lembrete desativado; conceda as permissões no aparelho. A sincronização do lembrete é feita quando o app está aberto.
8. Teste exportação durante sessão: apenas tempo até o último checkpoint entra como sessão interrompida; o cronômetro original não é alterado.

Testes automatizados: `python -m unittest discover -s tests -v`. O seletor de arquivos Flet e entrega de notificações exigem validação em aparelhos reais. O formato v2 é importável nesta revisão ou posterior, não nas versões antigas.

## Revisão — Restauração sem reiniciar

- Após confirmar um backup completo, confira imediatamente Início, Histórico, Perfil e Foco (tempos e matéria). Confira também a aparência, o idioma, os sons e a cópia de recuperação.
- Repita a importação no perfil descartável e confirme que o número de registros não aumenta. Verifique que os sons não se duplicam e que o lembrete restaurado é reconciliado no Android.
- Se a restauração estiver incompleta ou a reconstrução visual falhar, o app deve bloquear as telas antigas e solicitar reinício. Não importe novamente sem verificar os dados.
- A suíte automatizada inclui cinco testes novos dos callbacks reais de main.py com serviços e controles simulados. Não substitui a execução visual do Flet.
