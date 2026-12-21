# PR #2 · Persistência de sessões no Android

Base de aplicação do patch Lunary-PR2.patch em teste-estabilidade, commit 79ba08bb8959d5c086bb2111d74a1f64f21b20a8. Não combinar com patches de etapas anteriores. Este documento cobre a alteração de persistência. Os testes físicos continuam pendentes.

## Atualização em pasta separada (PowerShell 7.4+)

Salvar o patch em Downloads. Usar Git e Python 3.12 em um ambiente com as dependências do projeto. Conferir o hash remoto antes de atualizar o PR.

~~~powershell
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true
$dest = Join-Path $HOME ("Lunary-PR2-" + [guid]::NewGuid())
git clone --single-branch --branch teste-estabilidade https://github.com/manuflorenca/Lunary.git $dest
Set-Location $dest
if ((git rev-parse HEAD) -ne "79ba08bb8959d5c086bb2111d74a1f64f21b20a8") { throw "A base mudou. Revise antes de aplicar." }
$patch = Join-Path $HOME "Downloads/Lunary-PR2.patch"
git apply --check $patch
git apply $patch
git diff --check
git status --short
$env:FLET_APP_STORAGE_DATA = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
python -m unittest discover -s tests -v
~~~

Revisar também os arquivos novos de teste e documentação antes de preparar o commit. Enviar posteriormente à mesma branch atualiza o PR existente.

## Regras de contabilização

- Cada sessão Livre, Contínuo ou foco Pomodoro possui UUID próprio. Descansos não geram registros de estudo. A recuperação encerra a etapa interrompida e não inicia outro foco ou descanso.
- O cronômetro usa tempo monotônico, incluindo suspensão quando CLOCK_BOOTTIME está disponível. Sem essa capacidade, o relógio monotônico pode excluir parte do repouso. A notificação nativa pode sobreviver ao processo e não prova quanto tempo foi estudado.
- A coluna adicional journal guarda início, fase, limite, pausa, referência de relógio e parcelas diárias. A gravação ocorre na partida, a cada cinco segundos enquanto houver execução, nas transições e nas mudanças de visibilidade. Não há serviço permanente nem garantia de gravação durante Doze.
- O Início soma tempo em andamento e registros salvos da data. Histórico e estatísticas usam apenas parcelas efetivadas. Cada trecho ativo mantém o deslocamento UTC local do início ou retomada, inclusive em viagens e horário de verão. A duração não muda com o relógio civil. A data pode diferir da hora local após mudar de fuso.
- À meia-noite, o histórico recebe uma parcela por dia ao salvar. A primeira conserva o UUID, as demais usam UUID determinístico da sessão e data. Exportação usa os mesmos IDs. Contagens de linhas podem incluir duas parcelas de uma sessão. Apenas a última marca o foco concluído. Não há reescrita de históricos anteriores.
- Na reabertura, pausas e fases já no limite usam só o valor seguro. Para sessão em execução a revisão mostra o checkpoint e o adicional possível, limitado pelo fim programado. O campo começa em zero. Informar apenas o adicional efetivamente estudado. Fechar antes de confirmar preserva a proposta original. A confirmação grava as parcelas e remove o registro pendente na mesma transação.
- Diferença superior a cinco segundos entre tempo civil e tempo desde a inicialização, ou retrocesso civil, bloqueia a sugestão. Se CLOCK_BOOTTIME faltar, o intervalo civil é apenas um teto a revisar. Uma alteração manual ou reinicialização pode ser indetectável. Para registros antigos sem estado de pausa ou limite, preservar o checkpoint e lançar manualmente apenas o que faltar. Um registro já removido por versão anterior não pode ser reconstruído pela notificação.

## Roteiro físico

Usar perfil de teste e dados fictícios em aparelho separado. Preservar a instalação pessoal. Registrar modelo, Android, fuso, permissões, restrições de bateria e totais anteriores. Repetir em aparelhos de fabricantes diferentes, incluindo Samsung, Motorola, Xiaomi e Pixel, quando disponíveis.

1. Às 23h iniciar Livre. Conferir o cartão no Início e o contador nativo. Bloquear, desconectar o USB e deixar em repouso até 7h. Antes de abrir, anotar o contador. Se a sessão continuou viva, conferir o total de hoje e encerrar. Se houve reinício do processo, revisar o valor seguro e confirmar só o adicional conhecido. Não presumir que a noite inteira foi estudada.
2. Para oito horas efetivas das 23h às 7h sem pausa ou ajuste de fuso, esperar uma hora ontem e sete hoje. Comparar meta, Histórico filtrado, Dados e backup. Reabrir duas vezes e confirmar totais idênticos, sem notificação órfã.
3. Repetir com outra sessão e, após minimizar e aguardar dez segundos, simular encerramento com adb shell am kill com.manuflorenca.lunary. Verificar se o processo terminou. Parada forçada é um ensaio separado e pode cancelar alarmes. Reabrir, fechar durante a revisão e reabrir novamente. O teto deve ficar fixo. Testar adicional parcial e zero.
4. Pausar antes de bloquear e encerrar o processo. Nenhum tempo pausado pode entrar. Repetir com mudança de fuso, alteração da hora e reinicialização em aparelho de teste. Conferir que não há crédito automático do intervalo duvidoso.
5. No Contínuo de dois minutos, voltar muito depois do prazo. Esperar no máximo 120 segundos, sem som. Em dois ciclos Pomodoro curtos, verificar que cada foco conta uma vez, os descansos não somam e o som continua único ao final de cada etapa, conforme permissões. Repetir sem notificações e com economia de bateria.
6. Testar atualização sobre banco anterior com sessão interrompida e registros conhecidos. Comparar IDs, totais antigos e a confirmação do checkpoint. Em falha de persistência, manter os dados do app e repetir a revisão depois de corrigir a causa. Não limpar armazenamento.
