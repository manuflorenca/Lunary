# Lunary — Hotfix Crítico de Produção: Alarmes Android e Ícone de Notificação

- **Branch de trabalho:** `hotfix-alarmes-notificacoes-android`
- **Commit-base (versão publicada / `origin/main`):** `cf0bcc976555ea008f236cb7fbb032de5577e712`
- **App ID:** `com.manuflorenca.lunary` (preservado, sem alterações de assinatura ou keystore)

---

## 1. Causas Raízes Confirmadas

### Problema 1 — Ícone padrão do Flet na barra de status e notificações
1. Em `services/native_alerts.py`, `ftn.Notifications(on_tap=self._tap)` era inicializado sem `android_default_icon`.
2. O padrão interno de `flet-notifications==1.1.4` é `android_default_icon = "flet_notifications_icon"` (silhueta do logo do Flet).
3. Nenhum `AndroidOptions` definia `icon`, e `android-res/` não possuía nenhum recurso `drawable-*/ic_lunary_notification.png`.

### Problema 2 — Alarmes não tocando no Pomodoro, no modo Contínuo e no silencioso
Foram identificadas **cinco causas combinadas**:
1. **Modo Contínuo silenciado no código (`screens/focus.py`):** `completion_sound(mode)` retornava `natural and mode == "Pomodoro"`, fazendo com que o modo `"Contínuo"` sempre agendasse e finalizasse com `sound=False`.
2. **Canal Android com `USAGE_NOTIFICATION` (`services/native_alerts.py`):** os canais `lunary_phase_*_v3_*` não definiam `audio_attributes_usage`. O padrão do `flet-notifications` é `AndroidAudioAttributesUsage.NOTIFICATION`, que segue o volume de notificações/toque e é **silenciado no modo silencioso e no modo vibração**.
3. **Fallback de áudio local com `respect_silence=True` (`services/alerts.py`):** `fta.AudioContext(respect_silence=True)` no Android roteava o player local pelo stream de toque e o silenciava no modo silencioso.
4. **Acoplamento indevido com `visual_alerts` e reuso de ID (`screens/focus.py`, `services/alerts.py`, `services/native_alerts.py`):**
   - Desativar `visual_alerts` impedia o agendamento e disparo do alarme sonoro.
   - `complete_phase` verificava apenas `item.id == BACKGROUND_PHASE_ID` sem conferir `payload` da revisão — uma notificação antiga não dispensada de uma etapa anterior podia suprimir a nova etapa.
   - `complete_phase` definia `only_alert_once = True` ao atualizar o ID `7104`, suprimindo o som em transições seguidas.
5. **Throttling de Doze e corrida de permissão na primeira execução (`services/native_alerts.py`):**
   - `EXACT_ALLOW_WHILE_IDLE` sofre limite de cota do Android Doze (até 1 alarme a cada ~9 min), atrasando intervalos curtos do Pomodoro; `ALARM_CLOCK` (`setAlarmClock`) é a API apropriada para alarmes visíveis ao usuário com tela bloqueada.
   - Em Android 14+ (`targetSdk 36`), `SCHEDULE_EXACT_ALARM` vem desativado por padrão e não havia solicitação contextual não bloqueante ao cair em modo inexato.

---

## 2. Correções Implementadas

### 2.1. Ícone de notificação da Luna (`ic_lunary_notification`)
- Gerado a partir da silhueta original da cabeça da mascote Luna (`assets/luna/luna_front.png`): branco puro (`#FFFFFF`), fundo 100% transparente, sem texto, sem quadrado e sem gradientes, compatível com a tintura automática do Android em tema claro e escuro.
- Empacotado de forma persistente via `res_dir = "android-res"` nas 5 densidades padrão:
  - `android-res/drawable-mdpi/ic_lunary_notification.png` (24×24, 601 B)
  - `android-res/drawable-hdpi/ic_lunary_notification.png` (36×36, 899 B)
  - `android-res/drawable-xhdpi/ic_lunary_notification.png` (48×48, 1.232 B)
  - `android-res/drawable-xxhdpi/ic_lunary_notification.png` (72×72, 1.903 B)
  - `android-res/drawable-xxxhdpi/ic_lunary_notification.png` (96×96, 2.502 B)
- Configurado como `android_default_icon="ic_lunary_notification"` em `ftn.Notifications(...)` e explicitamente em todos os `ftn.AndroidOptions` (alarme de foco, alarme de descanso, cronômetro persistente, lembretes diários e teste), com cor de destaque `#7C5C9E`.
- Validado automaticamente em `tools/prepare_play_build.py`, `tools/check_play_bundle.py` e `tools/play_files.json`.

### 2.2. Sistema de alarmes confiável no Android
- **Pomodoro e Contínuo com alarme; Livre preservado silencioso:** `completion_sound(mode, natural)` agora retorna `natural and mode in ("Pomodoro", "Contínuo")`.
- **Canais de alarme `v4` com `USAGE_ALARM`:** migração controlada de `lunary_phase_{focus|break}_v3_*` para `lunary_phase_{focus|break}_v4_*` (necessária pois o Android 8+ torna `audio_attributes_usage` imutável após a criação do canal), configurados com:
  - `audio_attributes_usage=AndroidAudioAttributesUsage.ALARM`
  - `importance=AndroidImportance.HIGH`
  - `category=AndroidCategory.ALARM`, `priority=AndroidPriority.HIGH`, `visibility=AndroidVisibility.PUBLIC`
  - `additional_flags=AndroidFlag.INSISTENT` e `timeout_after=60000` (60 s de limite seguro — nunca toca indefinidamente)
  - `sound="lunary_focus"` / `"lunary_break"` (recursos `android-res/raw/*.ogg`) e padrão de vibração quando habilitado.
- **Ação "Parar alarme" na notificação:** botão `NotificationAction(id="lunary_stop_alarm", foreground=False, cancel_notification=True)` acessível na barra/tela de bloqueio; cancela a notificação ativa e interrompe qualquer player local.
- **Agendamento em Doze:** alarmes audíveis usam `AndroidScheduleMode.ALARM_CLOCK` → fallback `EXACT_ALLOW_WHILE_IDLE` → fallback `INEXACT_ALLOW_WHILE_IDLE` com aviso contextual único e não bloqueante (`prompt_exact_alarm_once`) levando às configurações de *Alarmes e lembretes*.
- **Isolamento de revisões e idempotência:** `payload=f"phase:{revision}"`, cancelamento prévio antes de `show()` em `complete_phase` e remoção de `only_alert_once=True` na conclusão.
- **AudioContext e Lunary Sounds:** `AlertService` usa `respect_silence=False` e `AudioFocus.MIX_WITH_OTHERS`; `AmbientSounds.pause_for_alarm()` / `resume_after_alarm()` pausa temporariamente prévias de sons ambientes durante o alarme sem criar players duplicados nem afetar o áudio do Windows.
- **Logs diagnósticos sem PII:** eventos `[LunaryAlarm]` registram apenas revisão, modo de agendamento, canal, deadline e código de erro (nunca matérias ou dados pessoais).

---

## 3. Permissões Android e Conformidade Google Play

| Permissão | Estado | Justificativa |
|---|---|---|
| `android.permission.SCHEDULE_EXACT_ALARM` | Mantida | Permissão padrão aceita pela Google Play para temporizadores de estudo/Pomodoro com consentimento do usuário em Android 14+. |
| `android.permission.VIBRATE` | Adicionada | Permissão normal (sem declaração restrita na Play Console) para garantir vibração de alarmes em todos os aparelhos. |
| `POST_NOTIFICATIONS` / `RECEIVE_BOOT_COMPLETED` | Mescladas pelo `flet-notifications` | Exibição de notificações e restauração de agendamentos após reinício. |
| `USE_EXACT_ALARM` / `USE_FULL_SCREEN_INTENT` / `FOREGROUND_SERVICE` | **Não adicionadas** | Evita rejeição na Play Store e consumo desnecessário de bateria. |

**Mudanças na Play Console:** nenhuma nova declaração de permissão restrita é exigida. Basta incrementar o `versionCode` ao enviar o novo AAB.

---

## 4. Impacto em Tamanho e Recursos
- **Tamanho adicional no AAB:** **+7.137 bytes (~7 KB)** referentes aos 5 PNGs de `ic_lunary_notification.png`.
- **Dependências:** nenhuma biblioteca adicionada (`flet==1.1.4`, `flet-audio==1.1.4`, `flet-notifications==1.1.4`, `Pillow==13.0.0` preservadas).
- **Bateria / CPU / Memória:** nenhum serviço permanente em segundo plano, nenhum wake lock durante a sessão e nenhum polling adicional.

---

## 5. Limitações de Ambiente e Fabricantes
- **Ambiente desta validação:** os testes automatizados (305 testes) e o staging de empacotamento (159 arquivos) foram executados em **Linux**. Compilação de AAB, verificação física do som no modo silencioso, tela bloqueada e inspeção visual da barra de status exigem validação no **Windows + aparelho Android físico**.
- **Limitações de sistema e fabricantes:**
  - Se o usuário zerar o **volume de alarmes** do aparelho ou ativar **Não Perturbe bloqueando alarmes**, o Android impedirá o som por política do sistema (o Lunary respeita essas configurações).
  - Aparelhos com gerenciamento agressivo de bateria (Samsung, Xiaomi/Redmi/POCO, OPPO, Realme, Vivo) podem atrasar alarmes após inatividade prolongada caso o usuário ative restrições severas de bateria para o app ou force a parada nas configurações.

---

## 6. Roteiro de Validação Física no Android
1. Instalar o APK/AAB gerado sobre a versão atual da Play Store (testando atualização sem perda de dados) e também em instalação limpa.
2. Confirmar que o ícone da cabeça branca da Luna aparece na barra de status e na bandeja de notificações (tema claro e tema escuro), sem o logo do Flet.
3. Colocar o celular no **modo silencioso** (e depois em **vibração**) com **volume de mídia = 0**, **volume de notificações = 0** e **volume de alarmes > 0**:
   - Iniciar Pomodoro (1 min foco / 1 min descanso), bloquear a tela e aguardar término do foco e do descanso.
   - Confirmar que o alarme toca, que o botão **Parar alarme** na notificação interrompe o som imediatamente e que não há disparo duplicado.
   - Iniciar modo **Contínuo** (1 min), bloquear a tela e confirmar alarme ao finalizar.
   - Iniciar modo **Livre**, encerrar manualmente e confirmar ausência de alarme indevido.
   - Repetir com **Lunary Sounds** (ex.: Chuva) ativo e confirmar que o alarme toca normalmente.
