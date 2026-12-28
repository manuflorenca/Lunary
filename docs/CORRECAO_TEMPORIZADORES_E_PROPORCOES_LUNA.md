# Lunary 0.9.2 — Correção Crítica dos Temporizadores em Segundo Plano, Recuperação Automática e Proporções da Luna

- **Base utilizada:** `570f560bf4adc7ecebccedbaecc2c339da053e78` (`origin/main`) + `Lunary-Melhorias-Luna-Alarmes-Lembretes.patch` (SHA-256 `2726f9b6ba533ee4042b75be9450132f09ea22c16d610b13c010ed476a0df42e`)
- **Branch de trabalho:** `melhorias-luna-alarmes-lembretes`
- **Patch incremental:** `Lunary-Fix-Temporizadores-Luna.patch` (contém exclusivamente as novas correções sobre a base já com o patch anterior)

---

## 1. Causa Raiz — Proporções da Luna com Chapéu Lunar e Coroa

A auditoria pixel a pixel de todos os 54 assets (9 animações/poses × 6 estados: base, laço, óculos, chapéu, ossinho, coroa) comprovou a causa raiz:
- `base`, `bow`, `glasses` e `scarf` mantinham **100,0%** da largura corporal da Luna.
- `hat` (chapéu lunar) tinha o corpo inteiro da Luna encolhido para **78,7% – 83,9%**, deixando **13,5% – 30,2% de margem transparente vazia acima da ponta do chapéu** dentro do mesmo canvas quadrado (`313×313`, `480×480`, `320×320`).
- `crown` (coroa lunar) também estava encolhida para **87,6% – 92,1%** com margem transparente excedente no topo.

### Correção aplicada
- Reescalonamento afim uniforme ancorado na base das patas e no centro horizontal da Luna (`base_cx`, `base_bot`) para todos os 18 arquivos de `hat` e `crown` (9 animações × 2 acessórios), mantendo exatamente as mesmas dimensões de canvas, zero cortes em todos os quadros (margem de segurança de 2 px no bounding box união de todos os quadros) e impacto mínimo de tamanho (**+38.052 B / +0,7%** no conjunto dos 18 arquivos).
- **Resultado:** `crown` passou para **93,3% – 100,6%** (99,5% na `luna_idle.webp`) e `hat` passou para **86,6% – 98,3%** (92,8% na `luna_idle.webp`, 98,3% na `luna_front.png`).

---

## 2. Causa Raiz — Perda de Tempo em Segundo Plano ("Revisar estudo interrompido")

### Diagnóstico técnico do caso real (Modo Livre: `04:17` protegido + `01:10:12` adicional)
1. O usuário iniciou o modo Livre (~11:25:59), estudou `04:17` com checkpoints gravados até `11:30:16` e bloqueou a tela / alternou de aplicativo por ~1h10m.
2. O Android encerrou o processo Python/Flet em segundo plano (comportamento padrão do SO/OEM após poucos minutos sob Doze/App Standby).
3. Ao reabrir o Lunary às 12:40, `main.py` executava `recover_interrupted(reviews)`:
   - Embora `services/recovery.py` já gravasse `CLOCK_BOOTTIME` (`boot`) e confirmasse que **não houve reinicialização nem alteração de relógio** (`inconsistent == False`, diferença `01:10:12` perfeitamente verificada), a função tratava **qualquer** linha `running=True` como "estudo interrompido exigindo confirmação manual", congelando `offer` e abrindo o diálogo bloqueante **"Revisar estudo interrompido"** com `00:00:00` e encerrando a sessão.
   - Além disso, `screens/focus.py` não possuía mecanismo de hidratação (`restore_session`) para retomar uma sessão ativa reconstruída do banco, e `main.py` (`show_app`) cancelava incondicionalmente o alarme de fase e a notificação de cronômetro ao abrir o app.

### Nova Arquitetura de Temporização Durável e Recuperação Automática
- **Fonte monotônica confiável + detecção inequívoca de reinicialização:**
  - `services/recovery.py` persiste `boot` (`CLOCK_BOOTTIME`), `boot_id` (`/proc/sys/kernel/random/boot_id`), `cursor`, `days`, `limit`, `running` e metadados do `PomodoroCycle` (`focus`, `short`, `long`, `cycles`, `index`, `all_completed`) na coluna JSON `journal` (zero alteração destrutiva de esquema SQLite; 100% compatível com a versão `0.9.1`).
  - `LunaryAlarmPlugin.java` também expõe `SystemClock.elapsedRealtime()` e `Settings.Global.BOOT_COUNT` (API 24+) no diagnóstico nativo.
  - `_monotonic_elapsed()` valida que `boot_id` não mudou e `CLOCK_BOOTTIME` não recuou; mesmo se o usuário alterar o relógio civil manualmente ou mudar de fuso horário, o tempo físico transcorrido é medido pelo relógio monotônico (`CLOCK_BOOTTIME`), nunca pelo relógio civil.
- **Reconstrução automática sem janela manual em situações normais:**
  - **Modo Livre:** avança a linha durável em `study_recovery` pelo delta monotônico verificado, hidrata `focus_view.restore_session(...)` mantendo a sessão ativa e o cronômetro sincronizado, e exibe apenas um SnackBar discreto (`"Seu estudo foi restaurado com sucesso."`).
  - **Modo Contínuo:** se ainda dentro do limite, retoma ativo com o tempo restante exato e rearma o alarme nativo; se já atingiu ou ultrapassou o limite (ex.: sessão de 60 min com retorno após 75 min), finaliza automaticamente gravando **exatamente 60 min** (`completed=True`), sem disparar alarme duplicado e atualizando os lembretes inteligentes.
  - **Modo Pomodoro:** restaura exatamente a fase (`Foco N`), o índice do ciclo e o tempo restante; se a fase de foco já concluiu em segundo plano, salva a duração exata daquela fase sem inventar ciclos futuros nem contar pausas como estudo.
- **Janela excepcional redesenhada (`Vamos recuperar seu estudo?`):**
  - Exibida **somente** quando não há continuidade monotônica confiável (reinicialização do aparelho, dados legados sem estado ou plataforma sem `CLOCK_BOOTTIME`).
  - Linguagem acolhedora, cartões separados de **Tempo já salvo** e **Tempo adicional máximo**, campos numéricos separados **Horas / Min / Seg** com teclado numérico (`KeyboardType.NUMBER`) + `NumbersOnlyInputFilter`, validação estrita (`00..59`, máximo = intervalo recuperável, rejeita `"292929"`, negativos e letras), layout rolável responsivo (modo claro/escuro) e ações **Salvar só o tempo salvo**, **Continuar estudando** (`resume_review`) e **Confirmar e salvar**.

---

## 3. Diagramas de Ciclo de Vida e Recuperação Automática

### Ciclo de vida de uma sessão
```mermaid
flowchart TD
    A["Iniciar estudo (Livre / Contínuo / Pomodoro)"] --> B["Gravar journal durável em SQLite\n(boot, boot_id, cursor, limit, pomodoro)"]
    B --> C["Armar notificação cronômetro + alarme nativo\n(Contínuo/Pomodoro)"]
    C --> D{"App vai para segundo plano\nou tela bloqueada"}
    D --> E["Checkpoint imediato em handle_lifecycle(HIDE/PAUSE)"]
    E --> F{"Android manteve\no processo vivo?"}
    F -- "Sim" --> G["Ao voltar: StudyTimer(CLOCK_BOOTTIME)\njá reflete o tempo exato + checkpoint"]
    F -- "Não (processo encerrado pelo SO)" --> H["Ao reabrir: recover_interrupted(auto_resume)"]
    H --> I{"boot_id igual e\nCLOCK_BOOTTIME válido?"}
    I -- "Sim" --> J["Reconstrução automática\n(sem janela manual)"]
    I -- "Não (reboot / legado / corrompido)" --> K["Janela excepcional:\nVamos recuperar seu estudo?"]
```

### Fluxo da recuperação automática
```mermaid
flowchart LR
    R["study_recovery (running=True)"] --> M{"_monotonic_elapsed()"}
    M -- "mono_ok = True\n(sem reboot)" --> L{"limit definido e\nnew_duration >= limit?"}
    L -- "Sim (Contínuo / Pomodoro concluído)" --> C["Alocar dias (meia-noite) + commit(limit, completed=True)\n+ atualizar lembretes inteligentes\n(sem alarme duplicado)"]
    L -- "Não (Livre ou etapa em curso)" --> S["Avançar study_recovery + focus_screen.restore_session()\n+ sincronizar cronômetro e alarme nativo\n+ SnackBar discreto"]
    M -- "mono_ok = False\n(reboot / corrompido / legado)" --> E["Congelar proposta em reviews\n+ abrir diálogo numérico HH:MM:SS"]
```

---

## 4. Teste Ignorado no Windows (Explicação Técnica)

Na execução anterior no Windows (`318 executados, 317 aprovados, 1 ignorado`), o único teste ignorado foi:
- `tests/test_security_timezone.py` (linha 247): `@unittest.skipUnless(hasattr(time, "tzset"), "TZ por processo exige time.tzset (POSIX)")`.
- **Motivo:** a API `time.tzset()` da biblioteca padrão do Python existe apenas em sistemas POSIX (Linux/macOS) e não está disponível no Windows. Os demais testes de fuso horário que não dependem de `tzset()` rodam normalmente no Windows.

---

## 5. Matriz de Compatibilidade

| Ambiente / Fabricante | Versão Android | Cenário | Tempo esperado | Tempo registrado | Diferença | Estado após recuperação | Alarme | Janela manual | Resultado |
|---|---|---|---:|---:|---:|---|---|---|---|
| Linux (simulado, `CLOCK_BOOTTIME` + `boot_id`) | APIs 24–36 (simulado) | Livre: 04:17 FG + 01:10:12 BG (morte do processo) | 01:14:29 | 01:14:29 | 0s | Ativo (retomado) | N/A (Livre) | Não exibida | **Aprovado (simulado)** |
| Linux (simulado) | APIs 24–36 (simulado) | Livre: 5m, 15m, 30m, 1h, 2h, 4h, 8h (com meia-noite) | 15h 50m | 15h 50m | 0s | Ativo -> salvo | N/A | Não exibida | **Aprovado (simulado)** |
| Linux (simulado) | APIs 24–36 (simulado) | Contínuo 60 min (retorno após 75 min) | 60:00 | 60:00 | 0s | Concluído (`completed=1`) | Sem duplicação | Não exibida | **Aprovado (simulado)** |
| Linux (simulado) | APIs 24–36 (simulado) | Pomodoro Foco 2/4 (13m e 33m) | 13:00 / 25:00 | 13:00 / 25:00 | 0s | Retomado / Concluído | Sem duplicação | Não exibida | **Aprovado (simulado)** |
| Linux (simulado) | APIs 24–36 (simulado) | Relógio civil adiantado +5h (20m reais) | 21:00 | 21:00 | 0s | Ativo (retomado) | Consistente | Não exibida | **Aprovado (simulado)** |
| Linux (simulado) | APIs 24–36 (simulado) | Reinicialização real (`boot_id` alterado) | 01:35 protegido | 01:35 protegido | 0s (sem inventar) | Aguardando confirmação | Cancelado | Exibida (HH:MM:SS) | **Aprovado (simulado)** |
| Samsung, Motorola, Xiaomi/Redmi/POCO, Realme/OPPO, Pixel | Android 7–16 (APIs 24–36) | Sessão real 1h+ tela bloqueada, Doze, silencioso, atualização sobre 0.9.1 | — | — | — | — | — | — | **Pendente teste físico** |

> **Limitações honestas documentadas:** Após uma **reinicialização do aparelho** (`boot_id` muda e `CLOCK_BOOTTIME` zera) ou **Forçar parada** seguido de reinício sem referência monotônica válida, não é tecnicamente possível comprovar se o usuário continuou estudando durante o período; nesses casos excepcionais o Lunary protege 100% do tempo já salvo e exibe a janela redesenhada `"Vamos recuperar seu estudo?"`. Além disso, a compilação Java/Gradle da extensão `packages/lunary-alarm` e o comportamento em aparelhos físicos (Samsung, Xiaomi, Motorola, OPPO/Realme, Pixel) permanecem pendentes de validação no ambiente Windows + dispositivos reais.
