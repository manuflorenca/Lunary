# Lunary — Melhorias da Luna, Alarmes Android Multi-Dispositivo, Lembretes Inteligentes e Infraestrutura Play

- **Branch de trabalho:** `melhorias-luna-alarmes-lembretes`
- **Commit-base (`origin/main`):** `570f560bf4adc7ecebccedbaecc2c339da053e78` (`Merge pull request #7 from manuflorenca/hotfix-alarmes-notificacoes-android`)
- **Versão definida no projeto:** `0.9.2` (próxima versão após `0.9.1` build `3`; `versionCode` sugerido para próximo envio: `4`)
- **Pacote Android oficial:** `com.manuflorenca.lunary` (preservado)

---

## 1. Diagnóstico Técnico dos Alarmes Android em Múltiplos Fabricantes

### Causas-raiz confirmadas
1. **Override de `NotificationManagerService` no Android 15+ e ROMs OEM (Samsung OneUI, Xiaomi HyperOS/MIUI, Pixel Android 15/16, OPPO/Realme):**
   - Mesmo com `NotificationChannel` configurado com `AndroidAudioAttributesUsage.ALARM`, o `NotificationManagerService` força `USAGE_NOTIFICATION` ao disparar sons de notificação em modo Silencioso ou Vibração (`AS.AudioService: shouldNotificationSoundPlay false: muted stream:7 attr:USAGE_NOTIFICATION`), silenciando alarmes baseados exclusivamente em `flet-notifications`.
2. **Restrição de `SCHEDULE_EXACT_ALARM` por padrão no Android 14+ (`targetSdk 36`):**
   - Em instalações limpas na Play Store, `AlarmManager.canScheduleExactAlarms()` inicia como `false`. Sem orientação clara e diagnóstico acessível, o agendamento cai em `INEXACT_ALLOW_WHILE_IDLE`, que fabricantes como Samsung, Xiaomi e OPPO adiam em 10 a 60+ minutos durante Doze/App Standby.
3. **Ausência de `android-res/raw/keep.xml`:**
   - Recursos referenciados dinamicamente por nome (`lunary_focus`, `lunary_break`, `ic_lunary_notification`) não possuíam regra explícita `tools:keep` contra resource shrinking no build de release AAB.
4. **Falta de persistência nativa contra reinicialização e mudança de relógio:**
   - Alarmes agendados apenas via fila de notificações não recalculavam o alvo monotônico (`SystemClock.elapsedRealtime()`) em eventos de mudança de hora/fuso horário.

### Solução implementada (`packages/lunary-alarm` + `services/native_alerts.py`)
- **Extensão Android nativa Flet 1.1.4 em Java 17 (`packages/lunary-alarm`):**
  - `LunaryAlarmReceiver`: agenda alarmes com `AlarmManager.setAlarmClock` (fallback `setExactAndAllowWhileIdle` com `ELAPSED_REALTIME_WAKEUP` → `setAndAllowWhileIdle`), persiste estado em `SharedPreferences`, protege contra disparos obsoletos por `revision`, preserva contagem monotônica em `TIME_SET`/`TIMEZONE_CHANGED` e reagenda após `BOOT_COMPLETED` e `MY_PACKAGE_REPLACED`.
  - `LunaryAlarmPlayer`: reproduz `R.raw.lunary_focus` / `R.raw.lunary_break` (com fallback para o toque padrão de alarme do sistema) diretamente via `MediaPlayer` com `AudioAttributes.USAGE_ALARM` + `AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK`, respeitando volume de alarmes = 0 e modo Não Perturbe (Silêncio Total), sem alterar volumes do sistema. Publica notificação silenciosa de alta prioridade (`CATEGORY_ALARM`) com ícone `ic_lunary_notification`, botão **Parar alarme** e `deleteIntent` ao deslizar.
  - `LunaryAlarmPlugin`: expõe `scheduleAlarm`, `ringNow`, `cancelAlarm`, `stopAlarm`, `getDiagnostics`, `openExactAlarmSettings`, `openNotificationSettings` e `openBatterySettings`.
- **Integração segura em `services/native_alerts.py`:**
  - Importação opcional (`try/except ImportError`) para manter 100% de compatibilidade no Windows/Linux desktop sem instalar pacotes extras.
  - Deduplicação estrita por `revision`: ao agendar no motor nativo, cancela `BACKGROUND_PHASE_ID` no `flet_notifications`; em `complete_phase`, consulta `last_triggered_revision` e `active_alarm_ringing` antes de disparar `ring_now`.
  - Fallback automático para `flet_notifications` caso o plugin nativo não esteja presente ou falhe.
- **Proteção contra resource shrinking:** `android-res/raw/keep.xml` com `tools:keep="@raw/lunary_focus,@raw/lunary_break,@drawable/ic_lunary_notification"`.
- **Diagnóstico discreto em `screens/preferences.py`:**
  - Mostra estado real consultável no Android: Notificações, Alarmes exatos, Canal de alarmes, Volume de alarmes, Não Perturbe (quando bloqueia alarmes) e Otimização de bateria em segundo plano, com atalhos diretos para as configurações do sistema e aviso transparente de que políticas proprietárias de fabricantes não são consultáveis por API oficial.
- **Conformidade Google Play:** nenhuma permissão restrita adicionada (`USE_EXACT_ALARM`, `USE_FULL_SCREEN_INTENT`, `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`, `FOREGROUND_SERVICE` permanecem ausentes).

---

## 2. Lembretes Inteligentes de Horário de Estudo

- `NativeAlerts._daily_goal_reached(target_day)` consulta dados reais do SQLite (`services.database.get_daily_totals` + `services.settings.get_settings()["daily_goal_minutes"]`), contabilizando Livre, Pomodoro, Contínuo, sessões editadas, recuperadas e divididas na meia-noite.
- Ao atingir **100% da meta diária**, o lembrete restante do dia atual é removido do plano e **cancelado efetivamente no Android** (`client.cancel(today_ident)`), mantendo os próximos dias (a partir de amanhã) normalmente agendados.
- Reavaliação imediata ao concluir sessão (`main.py` → `refresh_study_data`), salvar/editar/excluir no Histórico (`screens/history.py` → `on_changed`), alterar meta diária (`screens/profile.py` → `goals_view(on_saved=...)`), restaurar backup ou retomar o app (`watch_reminders`).
- Se o progresso voltar abaixo da meta (exclusão/edição de sessão ou aumento de meta), reagenda **apenas** se o horário de hoje ainda estiver no futuro; horários passados nunca são disparados.
- **Isolamento garantido:** afeta exclusivamente IDs de lembretes (`7200..7231`); alarmes do Pomodoro e Contínuo (`7102`, `7104`, `7105`) nunca são desativados pela meta diária.

---

## 3. Melhoria da Área "Minha Luna"

- Removido `"Coleira original"` da lista `ACCESSORIES` em `services/wardrobe.py`; a coleira roxa e o pingente lunar permanecem permanentemente no visual padrão da Luna.
- Introduzida a opção **"Sem acessório"** (`NO_ACCESSORY_ID = "none"`) com ícone minimalista (`DO_NOT_DISTURB_ALT_ROUNDED`) e botão **"Retirar acessório"** em `screens/wardrobe.py`.
- Contagem da coleção agora reflete apenas os **5 acessórios desbloqueáveis** (`0 de 5` a `5 de 5`).
- Migração segura e automática: usuários com `'original'` gravado no SQLite (`luna_wardrobe`) ou em backups antigos (`services/backup.py`) são migrados automaticamente para `'none'` sem perda de acessórios desbloqueados, conquistas ou progresso.

---

## 4. Animação da Luna Brava (`luna_bravinha_animated.webp`)

- Refeita a partir da arte original autêntica da Luna (`luna_idle.webp` + variantes oficiais dos 5 acessórios), preservando proporções corporais, topete, orelhas caídas simétricas, olhos grandes com brilho, coleira roxa, pingente lunar, patas, contornos, sombreamento e transparência RGBA.
- Evoluiu de **6 quadros bruscos (480×480)** com estilo divergente para **16 quadros fluidos (313×313, 130 ms/quadro, loop contínuo)** com expressão de raiva leve e adorável (sobrancelhas franzidas, biquinho e leve respiração/bufada) em todas as 6 variantes (`base`, `bow`, `glasses`, `hat`, `scarf`, `crown`).

| Arquivo | Antes (6 quadros) | Depois (16 quadros) | Diferença |
|---|---:|---:|---:|
| `assets/luna/luna_bravinha_animated.webp` | 121.468 B | 101.740 B | -19.728 B |
| `assets/accessories/bow/luna_bravinha_animated.webp` | 140.476 B | 125.266 B | -15.210 B |
| `assets/accessories/glasses/luna_bravinha_animated.webp` | 141.714 B | 137.210 B | -4.504 B |
| `assets/accessories/scarf/luna_bravinha_animated.webp` | 126.330 B | 109.692 B | -16.638 B |
| `assets/accessories/crown/luna_bravinha_animated.webp` | 128.594 B | 166.190 B | +37.596 B |
| `assets/accessories/hat/luna_bravinha_animated.webp` | 125.136 B | 154.106 B | +28.970 B |
| **Total (6 animações)** | **783.718 B** | **794.204 B** | **+10.486 B (+1,3%)** |

---

## 5. Novos Latidos da Luna (`assets/sounds/luna.ogg` e `assets/sounds/windows/luna.mp3`)

- **Origem e licença:** Áudio 100% original sintetizado sob medida para o Lunary por modelagem de formantes vocais caninos (pulsos glotais suaves, 3 formantes móveis, leve sopro inicial e pequenas reflexões acústicas suaves), livre para distribuição comercial sem dependência de licenças de terceiros.
- **Características:** 5 variações sutis de latidinhos curtos, fofos e expressivos de cachorrinha pequena (110–150 ms cada, incluindo latidos simples e duplos suaves) espaçados ao longo de um loop contínuo sem cliques de 24 segundos, com pico normalizado (~`-6 dBFS`), respeitando o ganho de `AmbientSounds` (`0.40` máx.) e o player único (sem sobreposição descontrolada nem interrupção dos demais controles de áudio).

| Arquivo | Antes | Depois | Diferença |
|---|---:|---:|---:|
| `assets/sounds/luna.ogg` (Android) | 16.740 B | 12.038 B | -4.702 B (-28,1%) |
| `assets/sounds/windows/luna.mp3` (Windows) | 190.423 B | 192.723 B | +2.300 B (+1,2%) |

---

## 6. Infraestrutura de Build Play (`0.9.2`, sem versão fixa)

- `tools/prepare_play_build.py`: removida a validação fixa `!= "0.9.0"`; agora expõe `project_version()` (lendo `pyproject.toml`), valida formato semântico estrito (`^\d+\.\d+\.\d+$`), aceita `--version` opcional e inclui `android-res/raw/keep.xml` e `packages/lunary-alarm/**` com conferência SHA-256 em `tools/play_files.json`.
- `tools/check_play_bundle.py`: aceita `--version` opcional (padrão: `project_version()` de `pyproject.toml`), mantendo todas as verificações rigorosas de `versionName`, `versionCode`, pacote `com.manuflorenca.lunary`, `allowBackup=false`, `debuggable=false`, `ic_lunary_notification`, `lunary_focus.ogg`/`lunary_break.ogg`, AdMob/UMP e arquivos sensíveis.
- `tools/play.ps1`: lê automaticamente a versão de `pyproject.toml` (com parâmetro opcional `-Version`), repassando `--build-version` ao `flet build` e `--version` ao `prepare_play_build.py` e `check_play_bundle.py`.

---

## 7. Matriz de Compatibilidade Android

| Cenário / API / Fabricante | Status | Tipo de validação |
|---|---|---|
| API 24 (Android 7) — fallback `AlarmManager` e canal pré-Oreo | Aprovado | Teste automatizado / simulado (Linux) |
| API 31 (Android 12) — `SCHEDULE_EXACT_ALARM` e `VibratorManager` | Aprovado | Teste automatizado / simulado (Linux) |
| API 33 (Android 13) — `POST_NOTIFICATIONS` + `VibrationAttributes.USAGE_ALARM` | Aprovado | Teste automatizado / simulado (Linux) |
| API 34 (Android 14) — `canScheduleExactAlarms() == false` por padrão + prompt contextual | Aprovado | Teste automatizado / simulado (Linux) |
| API 35/36 (Android 15/16) — `MediaPlayer(USAGE_ALARM)` contornando override do `NotificationManagerService` | Aprovado | Teste automatizado / simulado (Linux) |
| Pomodoro (foco, pausa curta, pausa longa) + Contínuo + pausar/retomar/cancelar | Aprovado | Teste automatizado / simulado (Linux) |
| Deduplicação de alarme nativo vs foreground + botão "Parar alarme" | Aprovado | Teste automatizado / simulado (Linux) |
| Lembretes inteligentes (0%, parcial, 100% cancela hoje, queda abaixo da meta, virada de dia, Pomodoro/Contínuo preservados) | Aprovado | Teste automatizado (Linux) |
| Compilação real `flet build aab` com plugin Java `lunary-alarm` (Gradle/Android SDK) | **Pendente** | Requer ambiente Windows com Flutter + Android SDK + JDK |
| Teste físico Samsung (OneUI), Motorola, Xiaomi/Redmi/POCO (MIUI/HyperOS), Realme/OPPO, Pixel — tela bloqueada, silencioso, economia de bateria, instalação limpa e atualização sobre `0.9.1` | **Pendente** | Requer aparelhos físicos Android |

> **Nota sobre limitações oficiais do Android:** O aplicativo nunca burla volume de alarmes = 0, modo Não Perturbe em Silêncio Total, permissões negadas ou encerramento forçado pelo usuário ("Forçar parada"). Políticas proprietárias de bateria/autostart (Xiaomi/OPPO/Realme/Samsung Deep Sleep) precisam ser liberadas manualmente pelo usuário nas configurações do aparelho quando ativas.
