# Lunary 0.9.3 — Hotfix Crítico, Auditoria Completa dos Temporizadores e Confiabilidade das Sessões de Estudo

## 1. Base Git e Versionamento

- **Repositório:** `https://github.com/manuflorenca/Lunary`
- **Commit-base (`origin/main`):** `5ef88161a43a29650fe82a45f3611ea17df72312` (`Merge pull request #8 from manuflorenca/melhorias-luna-alarmes-lembretes`)
- **Presença do commit `2f8d676`:** Confirmada (`2f8d6763f951a625f8080acded33f54c08b748c4` é ancestral direto de `5ef8816`), contendo integralmente todas as entregas da versão `0.9.2` (extensão nativa Android `packages/lunary-alarm`, proporções padronizadas da Luna, lembretes inteligentes, novos latidos, recuperação automática e hardening anterior).
- **Branch de trabalho:** `hotfix-temporizadores-recuperacao-093` (criada diretamente a partir de `origin/main` sem alterar `main` e sem reaplicar patches antigos).
- **Nova versão preparada:** `VersionName = 0.9.3` (em `pyproject.toml` e `services/version.py`), pronto para `VersionCode = 5` (sujeito à confirmação na Play Console), preservando o pacote `com.manuflorenca.lunary`, assinatura oficial e configurações de produção do AdMob/UMP.

---

## 2. Causa Raiz Confirmada do Erro em Produção (`0.9.2`)

### 2.1. Stack Trace Original Reportado no Android

```text
The application encountered an error: name 'subjects' is not defined
  File ".../main.py", line 924, in main
  File ".../main.py", line 906, in show_app
  File ".../screens/focus.py", line 2538, in restore_session
NameError: name 'subjects' is not defined. Did you mean: 'subject_id'?
```

### 2.2. Análise Técnica da Falha

1. Durante uma sessão ativa de ~1h30m, o Android encerrou/recriou o processo Python em segundo plano mantendo a notificação ativa do cronômetro (`STUDY_NOTIFICATION_ID = 7105`).
2. Ao tocar na notificação para voltar ao Lunary, `main()` executou corretamente `recover_interrupted(reviews, auto_resume=auto_resumed)`, que recalculou os ~5400 s pelo relógio monotônico (`CLOCK_BOOTTIME`), atualizou a linha em `study_recovery` e produziu `active_resume = {"action": "resume", ...}`.
3. Em seguida, `show_app()` invocou `focus_screen.restore_session(active_resume)`.
4. Em `screens/focus.py`, a lista local de matérias em `focus_view` chama-se **`subject_items`** (linha 139), e **não** `subjects`. A função `restore_session` (adicionada na `0.9.2`) referenciou o identificador inexistente `subjects` nas linhas 2538–2541, gerando `NameError`.
5. Como `show_app()` não envolvia `restore_session` em tratamento defensivo de contingência, a exceção escapou até `flet.app.on_session_created`, exibindo a tela vermelha de erro e impedindo o uso do aplicativo (embora o registro em `study_recovery` permanecesse salvo no SQLite).

### 2.3. Problemas Adicionais Descobertos na Mesma Auditoria

Além do `NameError`, a auditoria profunda identificou e corrigiu cinco falhas estruturais relacionadas:

1. **Reatribuição indevida / perda visual de matéria arquivada ou excluída:** `update_subject_display()` e `sync_session()` consultavam apenas `subject_items` (matérias ativas). Uma matéria arquivada ou excluída durante uma sessão ativa não teria nome exibido corretamente ou seria trocada para `subject_items[0]`.
2. **Condição de corrida com `watch_reminders()` na inicialização:** `main.py` disparava `alerts.native.watch_reminders()` antes de `show_app()` concluir `restore_session()`, e `watch_reminders()` cancelava `STUDY_NOTIFICATION_ID` / `BACKGROUND_PHASE_ID` quando `_study_revision == 0` / `_phase_revision == 0`.
3. **Toque na notificação durante cold start descartado:** `NativeAlerts._tap` podia disparar antes de `app_visible = True` ou antes de `alerts.native.open_focus` ser conectado, fazendo o toque inicial na notificação não navegar para a aba Foco.
4. **Início da tela Home antes da restauração e `live_allocation` ausente:** `build_home()` era chamado com `get_focus_state() == None`, deixando `allocation = None` na Home até o usuário navegar para outra aba e voltar.
5. **Discriminação de reboot quando SELinux bloqueia `/proc/sys/kernel/random/boot_id` no Android 8+:** Sem `boot_id` legível nem `Settings.Global.BOOT_COUNT`, uma divergência entre `CLOCK_BOOTTIME` e relógio civil era tratada como válida mesmo sem prova de mesma inicialização. Além disso, o fuzzing revelou que sessões já no limite exato (`duration == limit`) salvas em segundo plano não emitiam evento `action='completed'` em `auto_resume`.

---

## 3. Por Que os 326 Testes Anteriores Não Detectaram o Erro

1. **Ausência de teste de integração real com `focus_view` + `restore_session` + `main()`:** `tests/test_background_timer_and_luna_proportions.py` validava `services.recovery.recover_interrupted` isoladamente, sem chamar `focus_view(...)[0].restore_session(...)` nem `main.main(page)` com uma sessão recuperável.
2. **Ausência de verificação estática (`ruff --select F821`) no fechamento da 0.9.2:** Uma checagem estática de nomes indefinidos teria acusado `screens/focus.py:2538: F821 Undefined name 'subjects'` em menos de 1 segundo.
3. **Reprodução verificada antes da correção:** Antes de qualquer edição nesta branch, executamos a chamada real de `focus_view(page).restore_session(resumed[0])` sobre `5ef8816` e reproduzimos integralmente o `NameError: name 'subjects' is not defined` na linha 2538.

---

## 4. Auditoria Estática Preventiva (`Ruff`)

Comando executado sobre toda a base de produção (`main.py`, `screens/`, `services/`, `components/`, `packages/`):

```bash
ruff check --select F,E9,PLE --output-format concise main.py screens services components packages
```

| Arquivo | Regra | Diagnóstico | Ação |
|---|---|---|---|
| `screens/focus.py:2538-2541` | `F821` | `Undefined name 'subjects'` (causa raiz do crash 0.9.2) | **Corrigido** com `subject_items` + `resolve_restored_subject` |
| `screens/backup.py:11,29` | `F401`/`F811` | `from styles import colors` não utilizado e sombreado por `colors = secondary_colors(page)` | **Corrigido** (import removido) |
| `screens/preferences.py:18,35` | `F401`/`F811` | `from styles import colors` não utilizado e sombreado por `colors = secondary_colors(page)` | **Corrigido** (import removido) |
| Demais módulos de produção | `F, E9, PLE` | 0 erros após correções (`All checks passed!`) | **Validado** |

---

## 5. Arquitetura de Sessão, Restauração e Toque na Notificação

### 5.1. Ciclo de Vida da Sessão e Recuperação

```mermaid
flowchart TD
    A["Iniciar sessão (Livre / Contínuo / Pomodoro)"] --> B["start_checkpoint(): grava study_recovery com boot, boot_id, boot_count, cursor e days"]
    B --> C["Execução ativa (relógio monotônico CLOCK_BOOTTIME)"]
    C --> D{"App em segundo plano ou processo encerrado?"}
    D -- "Ativo em 1º plano" --> E["Checkpoint a cada 5s + atualização do relógio"]
    D -- "Processo recriado" --> F["main() -> recover_interrupted(reviews, auto_resume)"]
    F --> G{"CLOCK_BOOTTIME válido e sem reboot?"}
    G -- "Sim (mesmo boot)" --> H{"Atingiu limite?"}
    H -- "Sim (Contínuo/Pomodoro)" --> I["Finaliza no limite exato -> study_sessions + limpa study_recovery"]
    H -- "Não (Livre ou em curso)" --> J["Atualiza study_recovery e envia item action=resume"]
    G -- "Não (reboot / legado / relógio divergente sem prova de boot)" --> K["Exibe janela excepcional protegendo tempo confirmado"]
    J --> L["show_app() -> try_restore_active() -> focus_view.restore_session()"]
    L -- "Sucesso" --> M["Retoma contagem sem duplicar tarefas; se toque pendente, abre aba Foco"]
    L -- "Erro inesperado na UI" --> N["Preserva study_recovery intacto + log anonimizado + SnackBar com Tentar novamente"]
```

### 5.2. Fluxo de Abertura pela Notificação

```mermaid
sequenceDiagram
    participant User as Usuário
    participant Android as Android System UI
    participant Alerts as NativeAlerts
    participant Main as main.py / show_app
    participant Focus as screens/focus.py

    User->>Android: Toca na notificação do cronômetro (ID 7105)
    Android->>Alerts: on_tap(STUDY_NOTIFICATION_ID)
    alt Cold start (UI ainda não visível)
        Alerts->>Alerts: _pending_open_focus = True
        Main->>Focus: restore_session(active_resume)
        Main->>Main: Monta interface e chama consume_pending_open_focus()
        Main->>Focus: navigate(1) -> abre diretamente aba Foco
    else Warm start (sessão ativa)
        Alerts->>Main: open_running_focus()
        Main->>Focus: navigate(1) (idempotente se já estiver em Foco)
    else Toque tardio (sessão já encerrada)
        Alerts->>Main: open_running_focus() -> get_focus_state() is None -> False
        Main-->>User: Permanece na aba atual; nunca ressuscita sessão encerrada
    end
```

---

## 6. Correções Implementadas por Arquivo

- [`screens/focus.py`](file:///home/antigravity/manuflorenca/Lunary/screens/focus.py):
  - Criado helper puro [`resolve_restored_subject`](file:///home/antigravity/manuflorenca/Lunary/screens/focus.py#L94-L144) cobrindo matéria ativa (inclusive renomeada), arquivada (`active=0`), excluída (preservando `subject_id` e snapshot sem reatribuir), lista não carregada e sessão legada.
  - Corrigida [`restore_session`](file:///home/antigravity/manuflorenca/Lunary/screens/focus.py#L2595-L2696) removendo o `NameError`, tornando-a idempotente por `recovery_id`, preservando limites exatos do modo Contínuo via `restored_limit` sem sobrescrever `config["continuous"]`, e aplicando clamp seguro aos parâmetros de Pomodoro.
  - Atualizadas `update_subject_display`, `phase_limit`, `sync_session` e `finish_phase` para manter consistência visual e limpar estados restaurados ao finalizar.
- [`services/recovery.py`](file:///home/antigravity/manuflorenca/Lunary/services/recovery.py):
  - Adicionado suporte a `set_boot_count` / `_boot_count()` (`Settings.Global.BOOT_COUNT` nativo do Android) como prova adicional de mesma inicialização quando o SELinux restringe `/proc/sys/kernel/random/boot_id`.
  - Reforçada validação numérica (`_valid_number` rejeitando `bool`, `NaN`, `inf`), proteção contra `cursor` naive ou corrompido em `_allocate`, fallback seguro quando há divergência de relógio civil sem prova de mesmo boot, e emissão consistente de `action='completed'` em `auto_resume` para sessões já no limite.
- [`main.py`](file:///home/antigravity/manuflorenca/Lunary/main.py):
  - Proteção completa da chamada `restore_session` em `show_app()` com contingência não destrutiva (nunca apaga `study_recovery`, mantém o app utilizável e oferece botão `"Tentar novamente"`).
  - Restauração executada antes de `build_home()` + consumo de `_pending_open_focus` para navegar diretamente à aba Foco quando aberto pela notificação.
  - Proteção `_skip_initial_cleanup` antes de iniciar `watch_reminders` + sincronização assíncrona de `sync_boot_count()` no Android.
  - `open_running_focus()` idempotente e imune a toques tardios de sessões já encerradas.
- [`services/native_alerts.py`](file:///home/antigravity/manuflorenca/Lunary/services/native_alerts.py):
  - Enfileiramento seguro de toques em cold start (`_pending_open_focus`, `consume_pending_open_focus`), guarda `_skip_initial_cleanup` em `watch_reminders`, e `sync_boot_count()` via `LunaryAlarm.get_diagnostics()`.
- [`screens/home.py`](file:///home/antigravity/manuflorenca/Lunary/screens/home.py):
  - Hidratação preguiçosa de `live_allocation` em `daily_total(current)` quando `recovery_id` é associado/alterado.
- [`services/diagnostics.py`](file:///home/antigravity/manuflorenca/Lunary/services/diagnostics.py):
  - Novo serviço leve de log técnico estruturado com whitelist estrita de campos (zero PII), buffer em memória (200 eventos) e arquivo local rotacionado (máximo 64 KB) + `export_anonymized_report()`.
- [`screens/preferences.py`](file:///home/antigravity/manuflorenca/Lunary/screens/preferences.py), [`screens/backup.py`](file:///home/antigravity/manuflorenca/Lunary/screens/backup.py), [`services/i18n.py`](file:///home/antigravity/manuflorenca/Lunary/services/i18n.py):
  - Remoção de imports sombreados (`F401`/`F811`), adição discreta do visualizador/cópia de diagnóstico técnico anonimizado em *Sobre o Lunary* e traduções PT-BR/EN correspondentes.
- [`pyproject.toml`](file:///home/antigravity/manuflorenca/Lunary/pyproject.toml), [`services/version.py`](file:///home/antigravity/manuflorenca/Lunary/services/version.py), [`tests/test_release_0117.py`](file:///home/antigravity/manuflorenca/Lunary/tests/test_release_0117.py), [`tools/play_files.json`](file:///home/antigravity/manuflorenca/Lunary/tools/play_files.json):
  - Atualização da versão para `0.9.3` e atualização de todos os hashes SHA-256 (173 entradas incluindo `services/diagnostics.py`).

---

## 7. Sessões de 24h+, Virada de Meia-Noite, Calendário e Compatibilidade de Upgrades

- **Durações validadas:** 5 min, 30 min, 1h, 1h30, 2h, 4h, 8h, 12h, 16h, 23h59m59s, 24h00m00s, 24h00m01s, 26h, 48h e 72h no modo Livre sem truncamento, sem módulo 24 (`24:00:00`, `26:30:00`, `48:00:00`, `72:00:05`) e com fatiamento exato por dia civil (`1 <= duration <= 86400` por linha em `study_sessions`, 100% compatível com `backup.export_backup()` / `decode_backup()`).
- **Fronteiras de calendário validadas:** virada de dia, mês, ano (`31/12/2026 -> 01/01/2027`), ano bissexto (`28/02/2028 -> 29/02/2028 -> 01/03/2028`), pausas atravessando a meia-noite e troca de fuso horário durante sessão ativa.
- **Upgrades validados:** `0.9.0 -> 0.9.3` (sem coluna `journal`), `0.9.1 -> 0.9.3` (journal sem `boot_id`/`boot_count`/`pomodoro`) e `0.9.2 -> 0.9.3` (recuperação limpa de sessão que havia ficado travada pelo crash do `NameError` em `0.9.2`).

---

## 8. Matriz de Testes e Limitações Honestas de Ambiente

- **Executado e aprovado neste ambiente Linux:**
  - `ruff check --select F,E9,PLE`: 0 erros em todo o código de produção e nos novos testes.
  - Suíte automatizada completa (**337 testes** = 326 preservados + 11 novos cenários compostos em [`tests/test_hotfix_temporizadores_093.py`](file:///home/antigravity/manuflorenca/Lunary/tests/test_hotfix_temporizadores_093.py)) validada em múltiplos fusos horários isolados (`UTC`, `America/Sao_Paulo`, `America/New_York`, `Asia/Tokyo`).
  - Empacotamento Play (`tools/prepare_play_build.py`) validado nos perfis `dev` e `test` com `--version 0.9.3`.
  - Aplicação limpa do patch `Lunary-Hotfix-Temporizadores-093.patch` validada sobre clone isolado de `5ef8816`.
- **Pendente de validação em ambiente Windows / dispositivo Android físico:**
  - Compilação final do APK/AAB via Gradle/Flet no Windows (`tools/play.ps1` com `VersionCode = 5`).
  - Teste em aparelho Android real cobrindo: clique na notificação após suspensão prolongada real (>1h30), Doze real, alarme em modo silencioso e atualização *in-place* sobre a build `0.9.2` (code 4) instalada da Play Store.
