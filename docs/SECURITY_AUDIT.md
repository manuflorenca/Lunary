# LUNARY — Auditoria de Segurança, Pentest Controlado, Resiliência e Hardening Pré-Produção

> - **Branch de trabalho:** `seguranca-hardening-lunary`
> - **Commit-base:** `5f84908c83b7515471baf5d5c98879d259024b68` (`perf: merge otimizacao-performance-lunary na main`)
> - **Versão auditada:** Lunary `0.9.0` (Python 3.12 · Flet 1.1.4 · Flet Audio 1.1.4 · Flet Notifications 1.1.4 · Pillow 13.0.0 · SQLite)
> - **Data da auditoria:** 2026-12-22

---

## 1. Escopo

Esta auditoria cobre exclusivamente o código-fonte, arquivos de configuração, persistência local, processamento de mídia, serviços assíncronos, validações de entrada, backup/restauração, políticas de privacidade/anúncios e pipeline de empacotamento Android do aplicativo **Lunary** (`manuflorenca/Lunary`).

Todos os testes ativos foram conduzidos exclusivamente em clones isolados, bancos SQLite descartáveis (`tempfile.TemporaryDirectory`), arquivos sintéticos e diretórios temporários (`FLET_APP_STORAGE_DATA`), sem acesso a dados pessoais do usuário, serviços externos reais, credenciais de produção ou infraestrutura da Google Play.

**Preservação obrigatória verificada:**
- Identidade visual e Redesign Premium V3 preservados integralmente (comparação visual automatizada antes/depois via Playwright/Flet Web).
- Todas as funcionalidades preservadas (cronômetro circular, Pomodoro, Livre, Contínuo, recuperação, overnight, histórico, estatísticas, calendário, Jornada Lunar, conquistas, guarda-roupa, Lunary Sounds, alarmes/notificações, temas, idiomas, onboarding, backup/restauração, privacidade/consentimento).
- Todos os ganhos de desempenho da otimização anterior preservados (48 animações WebP / 714 quadros intocados; 0 bytes adicionados em `assets/`; 154 arquivos no pacote Android).

---

## 2. Metodologia

A auditoria seguiu uma abordagem estruturada em seis camadas, referenciando **STRIDE** para modelagem de ameaças e requisitos aplicáveis do **OWASP MASVS / MASTG** (sem alegação de certificação integral, dado o escopo de auditoria em ambiente Linux/Python/Web):

1. **Modelagem de Ameaças e Superfície de Ataque** (limites de confiança, entradas não confiáveis, arquivos locais, SQLite, Android, empacotamento).
2. **Caixa Branca (White Box):** inspeção manual linha a linha dos 40+ módulos runtime (`main.py`, `services/`, `screens/`, `components/`, `styles/`, `tools/`), análise estática com **Bandit 1.9.4** e **Ruff 0.17.8**, varredura de segredos e auditoria de dependências com **pip-audit 2.10.1** em ambiente isolado (`/tmp/lunary-audit-venv`, jamais empacotado no APK).
3. **Caixa Cinza (Gray Box):** injeção controlada de corrupção em arquivos locais (UTF-8 inválido, JSON quebrado, arquivos >64 KB, symlinks), corrupção de cabeçalho SQLite, linhas malformadas, colunas com tipos divergentes, ausência de registros singleton e bancos somente leitura.
4. **Caixa Preta (Black Box):** execução real do Lunary em **Flet Web 1.1.4 + Playwright Chromium** (viewport mobile 390×844), navegando pelas 5 abas, estressando trocas rápidas de abas (30 cliques consecutivos) e alternâncias rápidas de tema (6×), verificando 0 erros de console, 0 erros de página e 0 tracebacks Python.
5. **Fuzzing Baseado em Propriedades (Hypothesis):** 8 alvos críticos testados com semente reproduzível (`@seed(20261222)`), 150–200 casos por alvo (1.550 casos gerados), com limites de tempo e memória.
6. **Estresse, Concorrência e Recuperação de Falhas:** SQLite progressivo (100 → 1.000 → 10.000 → 100.000 sessões), navegação progressiva (30 → 100 → 300 ciclos), concorrência multi-thread em checkpoints SQLite, salto regressivo de relógio e loops de sincronização de áudio.
7. **Correção em ciclo RED → GREEN → REFACTOR:** testes determinísticos criados antes das correções para confirmar reprodução das falhas, seguidos de correções cirúrgicas na causa raiz e revalidação integral da suíte (248 testes originais + 36 novos testes = **284 testes**).

---

## 3. Commit-Base e Estado Inicial

- **Branch:** `seguranca-hardening-lunary`
- **Commit-base exato:** `5f84908c83b7515471baf5d5c98879d259024b68`
- **Suíte inicial (antes do hardening):** 248 testes aprovados em 51,91s (`EXIT=0`).

## 4. Estado da Versão Otimizada Inicial

| Métrica | Valor no commit-base `5f84908` |
|---|---|
| Tamanho do projeto (sem `.git`/caches) | 24.145.644 bytes (23,03 MB) |
| Tamanho de `assets/` | 23.027.031 bytes (21,96 MB) |
| Tamanho das animações WebP | 14.858.934 bytes (14,17 MB) |
| Arquivos no inventário Play (`tools/play_files.json`) | 154 arquivos |
| Tamanho do pacote interno Android (`play_files.json`) | 20.170.030 bytes (19,24 MB) |
| Testes automatizados aprovados | 248 / 248 |

---

## 5. Modelagem de Ameaças (STRIDE / OWASP MASVS)

### Limites de Confiança

| Origem dos dados | Classificação de confiança | Exemplos no Lunary |
|---|---|---|
| Entradas da interface do usuário | Não confiável (controle do usuário) | Nome de perfil, nome de matérias, duração manual, data/hora, filtros, confirmação de exclusão |
| Arquivos importados externamente | Totalmente não confiável | JSON de backup (`import_data`), foto de perfil (`FilePicker`), `AndroidManifest.xml` (build checker) |
| Arquivos locais em `DATA_DIR` | Semi-confiável (sujeito a corrupção/adulteração) | `lunary.db`, `ad_budget.db`, `language.txt`, `appearance.txt`, `luna_mood.json`, `ambient_sounds.json`, `study_reminder.txt` |
| Sistema operacional / hardware | Semi-confiável | Relógio de parede/fuso horário, permissões Android, `FilePicker` com `size=None`, saída de áudio |
| Integrações de terceiros (Android) | Limite externo | Google AdMob / UMP SDK (somente builds Android `test`/`production`) |
| Código e assets empacotados | Confiável (verificado via SHA-256 em `play_files.json`) | `assets/`, `services/`, `screens/`, `android-res/` |

### Matriz de Ameaças

| Superfície | Ameaça (STRIDE) | Impacto | Probabilidade | Proteção existente | Teste necessário |
|---|---|---|---|---|---|
| Backup/Restauração (`services/backup.py`) | Tampering / DoS / Symlink Traversal / Bloqueio de restauração por arquivo local corrompido | Alto | Média | Validação de esquema JSON, limite 20 MB, escrita atômica, cópia `RECOVERY`, journal | Gray-box de arquivos corrompidos, symlinks canário, nomes gigantes, rollback |
| SQLite (`services/database.py`, `history.py`, `statistics.py`, `universe.py`, `wardrobe.py`) | SQL Injection / Tampering / Crash por corrupção de arquivo ou linha | Alto | Média | Queries parametrizadas (`?`), `CHECK` constraints, `BEGIN IMMEDIATE` | Payloads SQLi, corrupção de cabeçalho DB, linhas malformadas, falta de singleton, estresse 100k |
| Foto de Perfil (`screens/profile.py`) | DoS (Decompression Bomb / dimensões extremas) / Format Smuggling / Symlink / `size=None` | Médio | Média | Limite 15 MB, 25M pixels, whitelist JPG/PNG/WebP, re-encode JPEG sem EXIF | GIF/TIFF/bytes inválidos, `size=None`, symlink, validação de dimensões |
| Arquivos de Configuração (`appearance.py`, `native_alerts.py`, `i18n.py`, `luna_mood.py`, `ambient.py`) | DoS (leitura ilimitada) / Crash por UTF-8 inválido na inicialização | Alto | Média | Fallbacks parciais em `i18n`, `luna_mood`, `ambient` | Bytes não-UTF-8, arquivos >64 KB, relógio inválido, symlinks |
| Cronômetro e Recuperação (`services/timer.py`, `services/recovery.py`) | Tampering de relógio / DoS (loop em `_allocate`) / Crash por journal corrompido | Alto | Média | Relógio monotônico, checkpoints a cada 5s, divisão na meia-noite | Salto regressivo de relógio, journal JSON quebrado, delta extremo (`10^12`), microssegundos |
| Áudio (`services/ambient.py`) | DoS (loop infinito em `sync()` com `NaN`/oscilação) / Exceção de backend | Alto | Baixa | `asyncio.Lock`, timeouts, liberação segura | Volume `NaN`, nenhuma faixa selecionada, falhas simuladas de player |
| Internacionalização (`services/i18n.py`) | DoS (recursão ilimitada `RecursionError` / ReDoS em regex) | Médio | Baixa | `_Verbatim` para nomes de usuário | Strings aninhadas (`"Faltam " * 1200`), entradas >2048 chars |
| Gráficos SVG (`screens/statistics.py`) | Injeção de markup SVG via cor de matéria adulterada no banco | Médio | Baixa | Paleta fixa na criação de matéria | Cor maliciosa no SQLite (`"/><script>...`) |
| Orçamento de Anúncios (`services/ad_budget.py`) | Falha aberta / Crash por linha corrompida em `ad_budget.db` | Médio | Baixa | Captura de `sqlite3.Error` | Linha não-numérica em `ad_budget.db` |
| Interface Flet (`screens/*.py`, `main.py`) | Race condition de clique duplo / `RuntimeError` em controles desmontados | Médio | Média | Desabilitação parcial de botões | Cliques rápidos, navegação rápida (30/100/300 ciclos), Playwright real |
| Manifesto Android / Build (`tools/check_play_bundle.py`, `pyproject.toml`) | XXE/Billion Laughs no verificador XML / vazamento de dados no Auto Backup | Baixo/Médio | Baixa | `allowBackup=false`, `dataExtractionRules`, inventário SHA-256 | Manifesto XML com `<!DOCTYPE`/`<!ENTITY>`, inspeção estática |

---

## 6. Superfície de Ataque Mapeada

- **Persistência SQLite:** `lunary.db` (tabelas `study_sessions`, `subjects`, `app_settings`, `app_preferences`, `luna_wardrobe`, `study_recovery`, `profile_photo`, `backup_restore_journal`, `lunar_awards`, `lunar_profile`) e `ad_budget.db`.
- **Arquivos locais em `DATA_DIR`:** `language.txt`, `appearance.txt`, `luna_mood.json`, `ambient_sounds.json`, `study_reminder.txt`, `study_reminder_default_v1.txt`, `backup_pending.json`, `backup_processing.json`, `backup_recovery.json`, `backup_reminder_sync.txt`.
- **Entradas de usuário/UI:** `screens/onboarding.py`, `screens/profile.py`, `screens/subjects.py`, `screens/history.py`, `screens/focus.py`, `screens/backup.py`, `screens/preferences.py`, `screens/sounds.py`, `main.py` (`review_interruption`).
- **Configuração Android:** `pyproject.toml`, `android-res/xml/lunary_data_extraction_rules.xml`, `tools/prepare_play_build.py`, `tools/check_play_bundle.py`, `tools/profiles.py`.

---

## 7. Testes de Caixa Branca (White Box)

### Análise Estática Automatizada

| Ferramenta | Escopo | Alertas iniciais | Falsos positivos | Corrigidos / Mitigados |
|---|---|---|---|---|
| **Bandit 1.9.4** | `main.py`, `components/`, `screens/`, `services/`, `styles/`, `tools/` (13.741 LOC) | 0 High, 9 Medium, 11 Low | 8 Medium (`B608` SQL dinâmico com tabelas/cláusulas constantes) + 2 Low (`B110` fallbacks intencionais) + 8 Low em `tools/` dev-only | 1 Medium (`B314` `ElementTree.parse` em `tools/check_play_bundle.py` endurecido com bloqueio explícito de `<!DOCTYPE`/`<!ENTITY` e limite de 2 MB) |
| **Ruff 0.17.8 (`S,B`)** | Mesmo escopo | 32 alertas (`S608`, `S314`, `S110`, `S101`, `S603/S607`, `B905`, `B007`) | Todos os `S608`/`B905` e scripts dev-only | `S314` mitigado em `tools/check_play_bundle.py` |
| **Varredura de segredos / sinks inseguros (`rg`)** | Todo o repositório (exceto `.git`) | 0 segredos, 0 `eval`/`exec`/`pickle`/`shell=True`/`os.system`/`mktemp`, 0 chamadas HTTP em texto claro | Somente URIs de namespace XML (`http://www.w3.org/2000/svg`, `http://schemas.android.com/apk/res/android`) | Nenhum segredo exposto |

### Inspeção Manual

A inspeção manual revelou 16 vulnerabilidades/falhas reais de validação, resiliência, DoS local e concorrência que ferramentas estáticas não detectam (detalhadas na Seção 17).

---

## 8. Testes de Caixa Cinza (Gray Box)

Executados contra bancos e arquivos descartáveis (`probe_gray_and_fuzz.py`, `probe_stress_sqli_fault.py`, `test_security_database.py`, `test_security_backup.py`, `test_security_files.py`, `test_resilience.py`):
- **Arquivos de configuração corrompidos:** UTF-8 inválido em `appearance.txt` e `study_reminder.txt` derrubava o app; JSON inválido em `luna_mood.json` impedia exportar e até restaurar um backup válido (**corrigidos**).
- **Arquivos de configuração inflados (>64 KB) e symlinks:** lidos sem limite ou seguidos em `snapshot_extras`/`read_limited` (**corrigidos**).
- **Corrupção de dados no SQLite:** `app_preferences` com texto, ausência de linha `id=1` em `app_settings` ou `luna_wardrobe`, `study_date`/`ended_at` inválidos, `lunar_awards` com chave malformada, `duration` negativa e `study_recovery.journal` com JSON quebrado causavam exceções não tratadas (**todos corrigidos**).
- **Arquivo SQLite corrompido (cabeçalho inválido):** quebrava `init_db()` sem tela segura (**corrigido:** arquivo preservado intacto sem exclusão/sobrescrita e aviso claro ao usuário).
- **Banco somente leitura (`chmod 444`):** leituras de histórico, estatísticas, configurações e guarda-roupa passaram sem erro.

---

## 9. Testes de Caixa Preta (Black Box)

Executados contra o aplicativo real em **Flet Web 1.1.4 + Playwright Chromium** (viewport `390×844`, armazenamento temporário isolado, sem mocks de interface):

| Cenário Black Box | Antes | Depois | Evidência |
|---|---|---|---|
| Carregamento inicial (splash → Início) | Aprovado (0 erros console/página) | Aprovado (0 erros console/página) | `bb_before_home.png` / `bb_after_home.png` |
| Renderização das 5 abas (Início, Foco, Dados, Histórico, Perfil) | Aprovado (0 erros) | Aprovado (0 erros) | 5 pares de capturas comparados por pixel |
| Troca rápida de abas (30 cliques consecutivos em ~3,1s) | Aprovado (0 erros) | Aprovado (0 erros) | 0 exceções no navegador e 0 tracebacks Python |
| Alternância rápida de tema claro/escuro (6×) | Aprovado (0 erros) | Aprovado (0 erros) | `blackbox_before_results.json` / `blackbox_after_results.json` |
| Estabilidade do servidor Python (sem tracebacks) | Aprovado | Aprovado | `server_traceback: false` |

**Limitação explícita:** Testes de caixa preta via Flet Web validam o runtime Python + renderização Flutter Web (CanvasKit), mas **não substituem** validação nativa no Windows desktop nem em aparelho Android físico (áudio nativo Windows/Android, alarmes exatos Android, bloqueio de tela e UMP/AdMob).

---

## 10. Fuzzing (Hypothesis)

Executado em `/tmp/lunary-audit-venv` com semente reproduzível `@seed(20261222)` e limites estritos (`deadline=500ms`, tamanhos máximos controlados, 1.550 entradas geradas):

| Alvo fuzzeado | Casos | Antes | Caso mínimo de falha | Depois |
|---|---|---|---|---|
| `settings.validate_name` | 200 | Aprovado (aceitava chars de controle) | `"Manu\x00\x07\x1b"` (via boundary probe) | Aprovado (rejeita `Cc`/`Cf`) |
| `clock_input.format_clock_input` | 200 | Aprovado | — | Aprovado |
| `native_alerts.NativeAlerts._clock` | 200 | Aprovado (falhava em `None`/int) | `None`, `1900` | Aprovado |
| `backup.decode_backup` | 200 | Aprovado | — | Aprovado |
| `universe.valid_key` | 200 | **Reprovado** (`ValueError`) | `""` (`ValueError: not enough values to unpack`) | **Corrigido e validado** |
| `profile.prepare_photo` | 200 | Aprovado (falhava em non-bytes) | `"not bytes"` | Aprovado |
| `history.save_history_session` | 200 | Aprovado (falhava em `bool`/non-str) | `duration=True`, `date_text=None` | Aprovado |
| `i18n.tr` (modo `en`) | 150 | Aprovado (falhava em profundidade >1000) | `"Faltam " * 1200 + "10m"` | **Corrigido e validado** |

Todos os casos mínimos de falha foram convertidos em testes determinísticos em `tests/test_fuzz_regressions.py` e `tests/test_security_inputs.py`.

---

## 11. Testes de Estresse e Longa Duração

### Estresse Progressivo de SQLite (100 → 100.000 sessões sintéticas)

| Sessões | Inserção (ms) | `get_home_metrics` (ms) | `get_history_page(0)` (ms) | `get_statistics("Semana")` (ms) | `get_statistics("Ano")` (ms) | `month_activity` (ms) | `get_universe` (ms) | Pico heap Python (KB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 18,1 | 3,30 | 3,67 | 0,81 | 7,49 | 0,94 | 20,53 | 81,0 |
| 1.000 | 26,3 | 8,41 | 3,44 | 0,69 | 17,93 | 1,01 | 45,02 | 263,8 |
| 10.000 | 96,2 | 10,10 | 6,57 | 1,00 | 28,08 | 1,54 | 67,23 | 221,9 |
| 100.000 | 1.949,0 | 30,81 | 43,50 | 3,38 | 200,07 | 6,88 | 193,46 | 292,2 |

### Estresse Progressivo de Navegação (30 → 100 → 300 ciclos entre as 5 abas)

| Ciclos | Antes (ms/aba) | Depois (ms/aba) | Delta heap Python após GC (KB) | Pico heap Python (KB) | Descritores abertos (FD) |
|---:|---:|---:|---:|---:|---:|
| 30 | 28,53 | 31,08 | +778,8 (aquecimento inicial) | 2.171,9 | 4 |
| 100 | 19,11 | 18,42 | +10,9 | 2.060,8 | 4 |
| 300 | 19,12 | 18,69 | +14,7 | 2.868,0 | 4 |

Não houve crescimento linear de memória Python nem vazamento de conexões SQLite (`open_fds` constante em 4). Nota: a medição cobre heap Python e descritores do processo Python; memória nativa Flutter/Skia no Android não foi medida neste ambiente Linux.

---

## 12. Segurança do SQLite

- **Auditoria completa de todas as queries SQL:** 100% dos valores fornecidos pelo usuário utilizam binding parametrizado (`?`). Os 8 alertas `B608` do Bandit referem-se exclusivamente a nomes constantes de tabelas/colunas (`backup.TABLES`, tupla fixa em `data_management.py`, cláusulas fixas em `history.py`).
- **Testes ativos de SQL Injection:** payloads clássicos (`'; DROP TABLE study_sessions; --`, `" OR 1=1 --`, `UNION SELECT`, etc.) foram inseridos como matérias/sessões e filtrados no histórico, confirmando tratamento estrito como dados literais e integridade integral das tabelas.
- **Integridade sem destruição:** nova função `database.check_database_health()` usa `PRAGMA quick_check` em modo somente leitura (`?mode=ro`) sem alterar ou apagar o arquivo original.

---

## 13. Segurança Android (Inspeção Estática de Configuração)

- `pyproject.toml`:
  - `min_sdk_version = 24`, `target_sdk_version = 36`.
  - `allowBackup = false`, `fullBackupContent = false`, `dataExtractionRules = "@xml/lunary_data_extraction_rules"`.
  - `android-res/xml/lunary_data_extraction_rules.xml`: exclui explicitamente `root`, `file`, `database`, `sharedpref`, `external` e equivalentes `device_*` tanto de `<cloud-backup>` quanto de `<device-transfer>`.
  - Permissão `android.permission.SCHEDULE_EXACT_ALARM = true` — estritamente necessária para os alarmes de fim de foco/descanso em tela bloqueada; verificada em runtime com fallback gracioso para `INEXACT_ALLOW_WHILE_IDLE`.
  - Nenhum `versionCode`, `package` (`com.manuflorenca.lunary`), assinatura ou permissão foi alterado.
- `tools/check_play_bundle.py`:
  - Verifica `allowBackup=false`, `fullBackupContent=false`, `debuggable=false`, `testOnly=false`, `dataExtractionRules`, `AD_ID` condicional ao perfil, ausência de chaves privadas e entradas proibidas (`.db`, `.env`, `.keystore`, `..`, caminhos absolutos).
  - Endurecido contra XML `<!DOCTYPE`/`<!ENTITY` e manifestos >2 MB.
- `tools/profiles.py`:
  - IDs AdMob de produção vêm somente de variáveis de ambiente validadas por regex; nunca fazem fallback para o ID público de demonstração do Google (`3940256099942544`).
- **Limitação explícita:** nenhuma build APK/AAB foi compilada ou inspecionada neste ambiente Linux (sem Android SDK/keystore); a inspeção acima é estática sobre o código-fonte e o verificador de bundle.

---

## 14. Segurança de Arquivos e Imagens

- **Foto de perfil (`screens/profile.py`):**
  - Valida `isinstance(raw, (bytes, bytearray))`, tamanho `<= 15 MB`, whitelist estrita de formato (`JPEG`, `PNG`, `WEBP` — rejeita GIF, TIFF, SVG, etc.), limites dimensionais (`width <= 12.000`, `height <= 12.000`, `width * height <= 25.000.000`), `probe.verify()` antes da decodificação e tratamento seguro de `SyntaxError`/`RuntimeError` em EXIF malformado.
  - `read_selected_photo()` trata `file.size is None` (comum em SAF/Android) e bloqueia symlinks e arquivos não regulares (FIFOs/dispositivos) via `os.lstat` + `O_NOFOLLOW`.
- **Arquivos de configuração locais (`DATA_DIR`):**
  - Leituras limitadas a 64 KB com verificação de arquivo regular e rejeição de symlinks em `appearance.py`, `i18n.py`, `luna_mood.py`, `ambient.py` e `native_alerts.py`.
  - Escritas atômicas via arquivo temporário + `os.replace` padronizadas inclusive para `study_reminder.txt`.

---

## 15. Segurança de Backup e Restauração

- **Formato:** JSON UTF-8 (`format="lunary-backup"`, versões `1` e `2`), sem compactação ZIP nem execução de código ou importação direta de SQLite bruto.
- **Proteções existentes preservadas:** validação rigorosa de esquema, limite 20 MB, bloqueio durante sessão ativa ou `study_recovery` pendente, criação automática de `backup_recovery.json` antes de substituir o banco, transação `BEGIN IMMEDIATE`, journal durável `backup_restore_journal` para escrita idempotente de arquivos extras.
- **Correções aplicadas:**
  - Arquivo de preferência local corrompido em `DATA_DIR` não bloqueia mais `export_backup()` nem impede restaurar um backup válido (`apply_pending_restore()`).
  - `read_limited()` e `snapshot_extras()` rejeitam symlinks e arquivos não regulares (`O_NOFOLLOW`/`S_ISREG`).
  - `decode_backup()` agora aplica `validate_name()` aos nomes de matérias (máx. 40 chars, sem caracteres de controle) e limita `id` a 128 chars.
  - `lunar_collection.validate_collection()` valida tipos estritos e limita `awards` a 5.000 entradas.

---

## 16. Auditoria de Dependências (`pip-audit`)

Executado em 2026-12-22 contra `requirements.txt` e contra o ambiente runtime `/tmp/lunary-venv`:

| Pacote | Versão instalada | Vulnerabilidade | Versão corrigida | Aplicabilidade ao Lunary | Ação |
|---|---|---|---|---|---|
| `flet` | `1.1.4` | Nenhuma conhecida | — | Runtime principal | Preservada |
| `flet-audio` | `1.1.4` | Nenhuma conhecida | — | Áudio/alarmes | Preservada |
| `flet-notifications` | `1.1.4` | Nenhuma conhecida | — | Notificações Android | Preservada |
| `Pillow` | `13.0.0` | **CVE-2026-137940** (`GHSA-rr9w-vmjp-9cg9`): overflow `INT32_MIN / -1` em `PIL.ImageMath` com imagem TIFF modo `I` | Nenhuma liberada (`fix=[]`) | **Não alcançável / Mitigada:** Lunary nunca importa nem chama `PIL.ImageMath`, e `prepare_photo`/`validate_extras` bloqueiam formato TIFF antes de decodificar (teste de regressão adicionado em `test_security_files.py`). | Manter `13.0.0` e monitorar patch oficial do Pillow |
| `pip` (devbox venv) | `25.0.1` | 6 CVEs (`CVE-2025-8869`, `CVE-2026-1703`, `CVE-2026-3219`, `CVE-2026-6357`, `CVE-2026-8643`, `CVE-2026-13346`) | `26.2.0` | **Não aplicável ao APK/runtime:** `pip` é ferramenta apenas do ambiente de build/dev e não integra o aplicativo distribuído. | Recomendar atualização do `pip` na máquina de build |

---

## 17. Vulnerabilidades Confirmadas e Relatórios Individuais

Resumo quantitativo: **16 vulnerabilidades confirmadas**, **16 corrigidas e validadas**, **0 pendentes**, **8 falsos positivos de análise estática** (`B608` SQL parametrizado).

### `VULN-01` — Arquivo de preferência local corrompido bloqueia exportação e restauração de backup
- **Gravidade:** Alta
- **Componente / Arquivo / Função:** `services/backup.py` → `snapshot_extras`, `apply_pending_restore`
- **Causa raiz:** `snapshot_extras()` validava rigidamente todos os arquivos locais em `DATA_DIR` e abortava se qualquer arquivo estivesse corrompido. Como `apply_pending_restore()` gera `RECOVERY` via `snapshot()` antes de restaurar, um arquivo local danificado tornava impossível até restaurar um backup bom.
- **Pré-requisitos:** Qualquer arquivo em `FILES` (`luna_mood.json`, `appearance.txt`, etc.) corrompido em disco.
- **Impacto:** Indisponibilidade total de exportação e restauração de backup (lockout de recuperação).
- **Evidência local:** `backup_export_with_corrupt_local_mood` → `JSONDecodeError`; `backup_restore_blocked_by_corrupt_local_file` → `"Não foi possível restaurar."`
- **Correção:** Validação individual em `_validate_extra_file()` com omissão segura (`None`) e log diagnóstico quando um arquivo local está corrompido, preservando validação estrita em `decode_backup()` para arquivos importados.
- **Teste de regressão:** `tests/test_security_backup.py::test_corrupt_local_config_file_does_not_block_export_or_restore`.
- **Risco residual:** Baixo (o arquivo local corrompido específico é omitido do snapshot de saída).

### `VULN-02` — Seguimento de symlinks e arquivos especiais (FIFO) em operações de backup
- **Gravidade:** Média
- **Componente / Arquivo / Função:** `services/backup.py` → `read_limited`, `snapshot_extras`
- **Causa raiz:** `Path.open("rb")` seguia links simbólicos e abria arquivos não regulares sem `O_NOFOLLOW` / `S_ISREG`.
- **Pré-requisitos:** Symlink ou FIFO presente em `DATA_DIR` ou passado ao leitor de backup.
- **Impacto:** Leitura indevida de arquivo fora de `DATA_DIR` (se formato compatível) ou bloqueio indefinido em FIFO.
- **Evidência local:** `backup_follows_symlink_in_data_dir` leu arquivo-canário externo em diretório separado.
- **Correção:** Adicionado `_read_regular_limited()` verificando `os.lstat` (`not S_ISLNK`, `S_ISREG`) e `os.O_NOFOLLOW`.
- **Teste de regressão:** `tests/test_security_backup.py::test_symlink_in_data_dir_not_followed_by_export_or_read_limited`.
- **Risco residual:** Mínimo.

### `VULN-03` — Importação de backup ignora limite de 40 caracteres e caracteres de controle em matérias e limite de coleção
- **Gravidade:** Média
- **Componente / Arquivo / Função:** `services/backup.py` (`decode_backup`), `services/lunar_collection.py` (`validate_collection`), `services/universe.py` (`valid_key`)
- **Causa raiz:** `decode_backup()` não aplicava `validate_name()` a `subjects.name` nem limitava `row["id"]`; `validate_collection()` não verificava tipo `str` antes de `date.fromisoformat()` nem limitava quantidade de `awards`; `valid_key()` lançava `ValueError` em vez de retornar `False` para strings sem dois `:` (confirmado via Hypothesis).
- **Impacto:** Injeção de nomes de matéria de milhares de caracteres/NUL via backup; exceções inesperadas em validação de coleção.
- **Correção:** Aplicado `validate_name()` e `len(id) <= 128` em `decode_backup()`; `MAX_AWARDS = 5000` e checagem de tipos em `validate_collection()`; `valid_key()` seguro retornando `bool`.
- **Testes de regressão:** `tests/test_security_backup.py`, `tests/test_fuzz_regressions.py::test_universe_valid_key_fuzz_inputs_never_raise`.
- **Risco residual:** Mínimo.

### `VULN-04` — Banco SQLite corrompido derruba inicialização sem aviso nem preservação documentada
- **Gravidade:** Alta
- **Componente / Arquivo / Função:** `services/database.py` (`check_database_health`), `main.py` (`main`)
- **Causa raiz:** `init_db()` não era protegido na inicialização contra `sqlite3.DatabaseError` / `OSError` quando `lunary.db` está corrompido.
- **Impacto:** Crash imediato na abertura do aplicativo sem orientação ao usuário.
- **Evidência local:** `corrupt_sqlite_file_init_db` → `sqlite3.DatabaseError: file is not a database`.
- **Correção:** Adicionado `check_database_health()` somente leitura em `services/database.py` e tela segura de aviso em `main.py` que preserva `lunary.db` intacto (nunca apaga nem sobrescreve).
- **Testes de regressão:** `tests/test_security_database.py::test_corrupt_sqlite_file_detected_and_preserved_untouched`, `tests/test_resilience.py::test_main_shows_safe_notice_on_corrupt_database_without_wiping`.
- **Risco residual:** Baixo (recuperação manual/backup orientada ao usuário).

### `VULN-05` — Linhas SQLite malformadas ou ausência de registros singleton derrubam telas principais
- **Gravidade:** Alta
- **Componente / Arquivo / Função:** `services/preferences.py`, `services/settings.py`, `services/wardrobe.py`, `services/history.py`, `services/statistics.py`, `services/universe.py`, `services/achievements.py`, `services/luna_mood.py`, `services/database.py`, `screens/history.py`
- **Causa raiz:** Tipagem dinâmica do SQLite permite valores `TEXT`/`NULL` em colunas `INTEGER` e exclusões acidentais de linhas `id=1`; UDF `_timestamp_key` e `date.fromisoformat` lançavam exceções não tratadas; durações negativas quebravam `max()` em `_journey` e formatavam valores negativos.
- **Impacto:** Quebra completa das abas Início, Histórico, Dados, Perfil e Conquistas após corrupção parcial.
- **Evidência local:** 11 falhas reproduzidas nos probes gray-box (`TypeError`, `OperationalError`, `ValueError`).
- **Correção:** Validação estrita de tipos (`type(v) is int`), fallbacks seguros para singletons ausentes, parsing resiliente de datas/timestamps e clamp `max(0, ...)` para durações exibidas.
- **Testes de regressão:** `tests/test_security_database.py`.
- **Risco residual:** Mínimo.

### `VULN-06` — Journal corrompido em `study_recovery` e delta extremo em `_allocate` causam crash/DoS na inicialização
- **Gravidade:** Alta
- **Componente / Arquivo / Função:** `services/recovery.py` (`_allocate`, `_update`, `daily_parts`, `recover_interrupted`, `confirm_review`), `main.py` (`review_interruption`)
- **Causa raiz:** `json.loads(row['journal'])` falhava sem fallback; `_allocate()` iterava dia a dia sem limite superior (10^12 s travava CPU por dezenas de segundos até `OverflowError`) e não zerava microssegundos do `cursor`; `review_interruption` não tratava `field.value is None`.
- **Impacto:** Loop de falha na abertura ou congelamento de CPU (DoS local) ao recuperar checkpoint danificado.
- **Evidência local:** `corrupt_recovery_journal_json` → `JSONDecodeError`; `test_recovery_allocate_handles_microseconds_and_extreme_delta` travou na fase RED.
- **Correção:** `_parse_journal()`, fallback para duração confirmada em `recover_interrupted()`, limite `MAX_ALLOCATE_SECONDS = 366 * 86400`, normalização `microsecond=0` e proteção em `review_interruption`.
- **Testes de regressão:** `tests/test_resilience.py`.
- **Risco residual:** Mínimo.

### `VULN-07` — Arquivos de configuração com UTF-8 inválido ou tamanho excessivo derrubam abertura
- **Gravidade:** Alta
- **Componente / Arquivo / Função:** `styles/appearance.py`, `services/native_alerts.py`, `services/i18n.py`, `services/luna_mood.py`, `services/ambient.py`
- **Causa raiz:** `load_dark_mode()` e `saved_time()` não capturavam `UnicodeError`; nenhum leitor limitava tamanho do arquivo (64 KB) nem bloqueava symlinks; `study_reminder.txt` era escrito de forma não atômica e não validava formato `HH:MM` ao ler.
- **Impacto:** Crash imediato na inicialização ou exaustão de memória com arquivo corrompido/inflado.
- **Evidência local:** `corrupt_utf8_appearance_txt` e `corrupt_utf8_study_reminder` → `UnicodeDecodeError`.
- **Correção:** Leitura limitada a 64 KB com `os.lstat` (`S_ISREG`, sem symlinks), captura de `(OSError, UnicodeError, ValueError)` e escrita atômica em `NativeAlerts._write_reminder()`.
- **Testes de regressão:** `tests/test_security_files.py`, `tests/test_resource_limits.py`.
- **Risco residual:** Mínimo.

### `VULN-08` — Loop infinito em `AmbientSounds.sync()` com volume `NaN` ou oscilação
- **Gravidade:** Alta
- **Componente / Arquivo / Função:** `services/ambient.py` (`AmbientSounds.sync`, `volume`, `selected`, `set_enabled`)
- **Causa raiz:** `while True` comparava tupla contendo `self.volume`; com `NaN`, `NaN == NaN` é sempre `False`, mantendo `self.lock` bloqueado eternamente. Além disso, `selected` podia lançar `StopIteration` e `set_enabled` aceitava não-`bool`.
- **Impacto:** Negação de serviço local (travamento permanente do subsistema de áudio).
- **Evidência local:** `ambient_nan_volume_sync_loop` excedeu timeout de 1,5s em loop infinito.
- **Correção:** Checagem `math.isfinite` em `volume`, fallback `'rain'` em `selected`, coerção `bool(enabled)` e limite de 16 iterações no loop de convergência em `sync()`.
- **Teste de regressão:** `tests/test_security_concurrency.py::test_ambient_sync_terminates_on_nan_volume_and_missing_selection`.
- **Risco residual:** Mínimo.

### `VULN-09` — DoS por recursão ilimitada (`RecursionError`) e strings longas em `i18n.tr()`
- **Gravidade:** Alta
- **Componente / Arquivo / Função:** `services/i18n.py` → `tr`
- **Causa raiz:** Chamadas recursivas `tr(v)` em grupos capturados por regex sem limite de profundidade nem tamanho máximo.
- **Impacto:** `RecursionError` ou degradação de CPU em modo inglês com entradas repetitivas.
- **Evidência local:** `i18n_tr_recursion_dos` (`"Faltam " * 1200 + "10m"`) → `RecursionError`.
- **Correção:** Parâmetro `_depth=0` limitado a `MAX_TR_DEPTH = 4` e `MAX_TR_PATTERN_LEN = 2048`.
- **Testes de regressão:** `tests/test_security_inputs.py::test_i18n_tr_resists_recursion_dos`, `tests/test_resource_limits.py::test_i18n_tr_long_input_fast_without_redos`.
- **Risco residual:** Mínimo.

### `VULN-10` — Injeção de caracteres de controle/BiDi e confusão de tipos (`bool` como `int`) em validadores
- **Gravidade:** Média
- **Componente / Arquivo / Função:** `services/settings.py`, `services/subjects.py`, `services/preferences.py`, `services/pomodoro.py`, `services/history.py`
- **Causa raiz:** `validate_name` e `save_subject` aceitavam NUL (`\x00`), ESC (`\x1b`) e BiDi overrides (`\u202e`) e lançavam `AttributeError` para não-strings; `isinstance(x, int)` aceitava `bool`; `save_history_session` não tratava `OverflowError`/`OSError` de `astimezone()` em anos extremos (`0001`).
- **Correção:** Filtro de categorias Unicode `Cc`/`Cf` (preservando emojis/ZWJ `\u200d`, `\ufe0e`, `\ufe0f`), `type(x) is int`, validação de `active` em `set_subject_active` e rejeição limpa de datas `< 1970` / `OverflowError` / `OSError`.
- **Testes de regressão:** `tests/test_security_inputs.py`.
- **Risco residual:** Mínimo.

### `VULN-11` — Falhas de validação em ingestão de foto de perfil e seletor de arquivos (`size=None`, symlinks, dimensões extremas)
- **Gravidade:** Média
- **Componente / Arquivo / Função:** `screens/profile.py` (`prepare_photo`, `read_selected_photo`), `screens/backup.py` (`import_data`)
- **Causa raiz:** `file.size > LIMIT` quebrava com `TypeError` quando `file.size is None`; `prepare_photo` falhava com `TypeError` em não-bytes e não checava `width > 12000`/`height > 12000`, `probe.verify()` nem `SyntaxError`/`RuntimeError` de EXIF; `read_selected_photo` seguia symlinks/FIFOs.
- **Correção:** Verificação `size is not None`, validação estrita de tipo/formato/dimensões/`verify()` e leitura segura sem symlinks (`O_NOFOLLOW`/`S_ISREG`).
- **Teste de regressão:** `tests/test_security_files.py::test_prepare_photo_rejects_invalid_types_formats_and_huge_dimensions`.
- **Risco residual:** Mínimo.

### `VULN-12` — Injeção de markup SVG via cor de matéria não validada em `donut_chart`
- **Gravidade:** Média
- **Componente / Arquivo / Função:** `screens/statistics.py` → `donut_chart`
- **Causa raiz:** `stroke="{color}"` era interpolado diretamente na string SVG sem validação de formato hexadecimal `#RRGGBB`.
- **Correção:** Adicionado `_safe_svg_color()` restringindo estritamente a `#RRGGBB` com fallback seguro.
- **Teste de regressão:** `tests/test_security_inputs.py::test_statistics_donut_chart_sanitizes_svg_color`.
- **Risco residual:** Nulo.

### `VULN-13` — Linha corrompida em `ad_budget.db` causa exceção não tratada em vez de fail-closed
- **Gravidade:** Média
- **Componente / Arquivo / Função:** `services/ad_budget.py` → `AdBudget._check`
- **Causa raiz:** Bloco `except sqlite3.Error` não cobria `TypeError`/`ValueError`/`OverflowError` se a linha de `ad_budget` contivesse tipos corrompidos.
- **Correção:** Validação explícita dos tipos da linha + `math.isfinite` + fail-closed (`return False`) em `(sqlite3.Error, ValueError, TypeError, OverflowError, OSError)`.
- **Teste de regressão:** `tests/test_resilience.py::test_ad_budget_fails_closed_on_corrupted_row`.
- **Risco residual:** Nulo.

### `VULN-14` — Salto regressivo de relógio produz duração negativa em `StudyTimer`
- **Gravidade:** Média
- **Componente / Arquivo / Função:** `services/timer.py` → `StudyTimer.pause`, `_elapsed_seconds`, `format_time`
- **Causa raiz:** Subtração `self._clock() - self.started_at` não aplicava `max(0.0, ...)`.
- **Correção:** Clamp não negativo em `pause()`, `_elapsed_seconds()` e `format_time()`.
- **Teste de regressão:** `tests/test_resilience.py::test_timer_backward_clock_never_produces_negative_duration`.
- **Risco residual:** Nulo.

### `VULN-15` — Condições de corrida de clique duplo e `RuntimeError` em atualizações de controles desmontados
- **Gravidade:** Média
- **Componente / Arquivo / Função:** `screens/history.py`, `screens/backup.py`, `screens/subjects.py`, `screens/profile.py`, `screens/home.py`, `screens/focus.py`, `screens/sounds.py`
- **Causa raiz:** Falta de guardas booleanos de reentrância em `save_form`/`delete`/`confirm_import`/`save`/`toggle_archive`; falta de `try/except (ValueError, sqlite3.Error)` em `choose_title`; chamadas assíncronas `.update()` sem proteção contra `RuntimeError` após desmontagem rápida de aba/sheet.
- **Correção:** Guardas de reentrância locais, tratamento de erro em `choose_title` e proteção contra `RuntimeError` em controles desmontados.
- **Validação:** Testes de concorrência + 30 cliques rápidos em Playwright + 300 ciclos de navegação.
- **Risco residual:** Baixo.

### `VULN-16` — Verificador de manifesto Android sem rejeição explícita de `<!DOCTYPE`/`<!ENTITY`
- **Gravidade:** Baixa
- **Componente / Arquivo / Função:** `tools/check_play_bundle.py` → `check_manifest`
- **Causa raiz:** `ElementTree.parse(path)` sinalizado por Bandit `B314`/Ruff `S314` sem verificação prévia de DTD/tamanho.
- **Correção:** Limite de 2 MB e rejeição explícita de `<!DOCTYPE`/`<!ENTITY` antes de `ElementTree.fromstring()`.
- **Teste de regressão:** `tests/test_security_files.py::test_check_play_bundle_rejects_xml_doctype_entities`.
- **Risco residual:** Nulo.

---

## 18. Matriz Consolidada de Resultados

| ID | Tipo de teste | Componente | Condição testada | Antes | Correção | Depois | Gravidade |
|---|---|---|---|---|---|---|---|
| VULN-01 | Caixa Cinza | `services/backup.py` | Exportar/restaurar com arquivo local corrompido | Reprovado | Validação por arquivo com fallback `None` | Corrigido e validado | Alta |
| VULN-02 | Caixa Branca / Cinza | `services/backup.py` | Symlink / FIFO em `DATA_DIR` | Reprovado | `_read_regular_limited` (`lstat` + `O_NOFOLLOW`) | Corrigido e validado | Média |
| VULN-03 | Caixa Branca / Fuzz | `backup.py`, `lunar_collection.py`, `universe.py` | Matéria >40 chars/NUL, `awards` >5000, `valid_key("")` | Reprovado | `validate_name`, `MAX_AWARDS`, `valid_key` seguro | Corrigido e validado | Média |
| VULN-04 | Caixa Cinza / Recuperação | `services/database.py`, `main.py` | Cabeçalho SQLite corrompido na abertura | Reprovado | `check_database_health` + tela segura sem apagar DB | Corrigido e validado | Alta |
| VULN-05 | Caixa Cinza | Serviços de dados / UI | Linhas malformadas, singletons ausentes, durações negativas | Reprovado | Tipagem estrita, fallbacks, clamp `>= 0` | Corrigido e validado | Alta |
| VULN-06 | Caixa Cinza / DoS | `services/recovery.py`, `main.py` | Journal JSON quebrado, delta `10^12`, `field.value=None` | Reprovado | `_parse_journal`, `MAX_ALLOCATE_SECONDS`, guardas | Corrigido e validado | Alta |
| VULN-07 | Caixa Cinza / DoS | Configs em `DATA_DIR` | Bytes não-UTF-8 e arquivos >64 KB | Reprovado | Leitura limitada 64 KB, `UnicodeError`, escrita atômica | Corrigido e validado | Alta |
| VULN-08 | Concorrência / DoS | `services/ambient.py` | Volume `NaN` / oscilação em `sync()` | Reprovado | `math.isfinite`, fallback `rain`, cap 16 iterações | Corrigido e validado | Alta |
| VULN-09 | Fuzz / DoS | `services/i18n.py` | Recursão `"Faltam " * 1200` e ReDoS | Reprovado | `MAX_TR_DEPTH=4`, `MAX_TR_PATTERN_LEN=2048` | Corrigido e validado | Alta |
| VULN-10 | Caixa Branca / Fuzz | Validadores de entrada | Chars de controle/BiDi, `bool` como `int`, ano `0001` | Reprovado | Filtro Unicode `Cc`/`Cf`, `type(x) is int`, guardas | Corrigido e validado | Média |
| VULN-11 | Caixa Branca / Cinza | `screens/profile.py`, `screens/backup.py` | `file.size=None`, non-bytes, symlink, TIFF/GIF | Reprovado | Verificação `size`, `verify()`, `O_NOFOLLOW`, dims | Corrigido e validado | Média |
| VULN-12 | Caixa Branca | `screens/statistics.py` | Cor maliciosa no SQLite interpolada em SVG | Reprovado | `_safe_svg_color` (`^#[0-9A-Fa-f]{6}$`) | Corrigido e validado | Média |
| VULN-13 | Caixa Cinza | `services/ad_budget.py` | Linha não numérica em `ad_budget.db` | Reprovado | Validação de tipos + fail-closed | Corrigido e validado | Média |
| VULN-14 | Caixa Branca / Relógio | `services/timer.py` | Relógio retrocedendo no tempo | Reprovado | `max(0.0, ...)` e `max(0, ...)` | Corrigido e validado | Média |
| VULN-15 | Concorrência / UI | `screens/*.py` | Clique duplo em salvar/excluir/restaurar e unmount | Reprovado | Guardas de reentrância + `RuntimeError` seguro | Corrigido e validado | Média |
| VULN-16 | Caixa Branca (Estática) | `tools/check_play_bundle.py` | XML com `<!DOCTYPE`/`<!ENTITY` | Reprovado | Rejeição explícita de DTD/ENTITY e limite 2 MB | Corrigido e validado | Baixa |
| SQLI-01 | Caixa Branca / Cinza | `services/subjects.py`, `services/history.py` | Payloads SQLi em matérias/filtros | Aprovado | Nenhuma necessária (já parametrizado) | Aprovado | Informativa |
| UI-BB-01 | Caixa Preta (Flet Web) | App completo (5 abas) | Carga, navegação, 30 cliques rápidos, tema 6× | Aprovado | Mantido (0 erros console/página/traceback) | Aprovado | Informativa |

### Contagem Separada por Categoria

- **Testes de caixa branca (estáticos + probes diretos):** 20 verificações Bandit/Ruff + 14 probes diretos de código.
- **Testes de caixa cinza:** 19 cenários de corrupção/injeção de estado local.
- **Testes de caixa preta (Flet Web + Playwright):** 5 cenários reais de interface + comparação visual de 5 telas.
- **Casos de fuzzing (Hypothesis):** 1.550 exemplos gerados em 8 alvos (`seed=20261222`).
- **Testes de estresse:** 4 escalas SQLite (100 a 100.000 sessões) + 3 escalas de navegação (30 a 300 ciclos).
- **Testes de concorrência:** 2 suítes (6 threads SQLite concorrentes + loop assíncrono `AmbientSounds`).
- **Testes de recuperação de falhas:** 5 cenários (corrupção DB, journal quebrado, rollback de backup, `AdBudget` fail-closed, relógio regressivo).
- **Novos testes automatizados de regressão adicionados:** 36 testes em 8 módulos (`tests/test_security_*.py`, `tests/test_resilience.py`, `tests/test_resource_limits.py`, `tests/test_fuzz_regressions.py`).
- **Suíte total aprovada:** 284 / 284 testes (248 originais preservados + 36 novos).
- **Vulnerabilidades confirmadas:** 16 | **Corrigidas:** 16 | **Pendentes:** 0 | **Falsos positivos:** 8 (`B608`).

---

## 19. Testes de Regressão Adicionados

1. `tests/test_security_inputs.py` (7 testes)
2. `tests/test_security_database.py` (7 testes)
3. `tests/test_security_backup.py` (5 testes)
4. `tests/test_security_files.py` (3 testes)
5. `tests/test_security_concurrency.py` (2 testes)
6. `tests/test_resilience.py` (5 testes)
7. `tests/test_resource_limits.py` (3 testes)
8. `tests/test_fuzz_regressions.py` (4 testes)

---

## 20. Comparação de Desempenho (Antes vs. Depois do Hardening)

| Métrica | Antes (`5f84908`) | Depois (Hardening) | Diferença |
|---|---:|---:|---:|
| Tamanho de `assets/` | 23.027.031 bytes | 23.027.031 bytes | 0 bytes (0,00%) |
| Tamanho das animações WebP | 14.858.934 bytes | 14.858.934 bytes | 0 bytes (0,00%) |
| Arquivos no pacote Android (`play_files.json`) | 154 | 154 | 0 arquivos |
| Tamanho do pacote interno Android | 20.170.030 bytes | 20.187.083 bytes | +17.053 bytes (+0,08%) |
| Navegação (100 ciclos, ms/aba) | 19,11 ms | 18,42 ms | -0,69 ms (equivalente) |
| Navegação (300 ciclos, ms/aba) | 19,12 ms | 18,69 ms | -0,43 ms (equivalente) |
| Delta memória Python (300 ciclos) | +14,7 KB | +14,7 KB | 0,0 KB (sem vazamento) |
| Descritores abertos (300 ciclos) | 4 | 4 | 0 |
| Tempo total suíte de testes | 51,91s (248 testes) | ~52s (284 testes) | Equivalente |
| APK / AAB compilado | Não medido neste ambiente | Não medido neste ambiente | Requer build Android no Windows |

---

## 21. Riscos Residuais

1. **Backups em JSON sem criptografia:** por decisão explícita de produto (documentada em `services/privacy.py` e `screens/backup.py`), o arquivo JSON exportado não é criptografado. Usuários devem guardá-lo em local seguro.
2. **Armazenamento local em dispositivo com root/acesso físico:** dados em `lunary.db` no armazenamento privado do app dependem da criptografia de disco e sandboxing do Android/Windows; dados locais em aparelhos modificados pelo proprietário não são invioláveis.
3. **Pillow `13.0.0` (`CVE-2026-137940`):** sem versão corrigida disponível ainda, porém **não alcançável** no Lunary (`ImageMath` não é utilizado e TIFF é bloqueado).

---

## 22. Limitações do Ambiente de Auditoria

Diferenciação explícita das validações executadas vs. não executadas neste ambiente Linux:
- **Executado:** Testes unitários/integração Python (284/284), análise estática (Bandit/Ruff/pip-audit), fuzzing (Hypothesis), estresse SQLite/memória, e testes caixa-preta reais em **Flet Web + Playwright Chromium**.
- **Não executado neste ambiente:** Testes nativos no **Windows desktop** (áudio MP3/WASAPI, `FilePicker` nativo), compilação/inspeção de **APK/AAB real**, testes em **emulador Android** e testes em **aparelho Android físico** (tela bloqueada, alarmes exatos, notificações nativas, vibração, consentimento UMP/AdMob real).

---

## 23. Recomendações Futuras (Baixa Prioridade / Fora do Escopo Seguro)

1. Monitorar liberação de patch oficial do Pillow para `CVE-2026-137940` e validar em branch futura antes de atualizar `pyproject.toml`.
2. Atualizar `pip` (`>= 26.2.0`) na máquina Windows de desenvolvimento/build (não afeta o APK, mas reduz risco de supply-chain no ambiente local).
3. Considerar futuramente (como feature opcional separada) criptografia opcional com senha para backups exportados.
4. Na build Android de release, sempre executar `tools/check_play_bundle.py --profile production --manifest <AndroidManifest.xml> --code <versionCode> <arquivo.aab>` antes do envio à Play Store.

---

## 24. Checklist Pré-Produção

- [x] Branch `seguranca-hardening-lunary` baseada no commit `5f84908c83b7515471baf5d5c98879d259024b68`
- [x] Todos os 248 testes originais preservados e aprovados
- [x] 36 novos testes de segurança, resiliência, limites e fuzzing aprovados (total: 284/284)
- [x] `tools/play_files.json` sincronizado com hashes SHA-256 de todos os 154 arquivos distribuídos
- [x] `tools/prepare_play_build.py` validado em clone limpo
- [x] Zero ferramentas de auditoria/fuzzing adicionadas a `pyproject.toml` ou `requirements.txt`
- [x] Zero segredos ou chaves privadas no código
- [x] Redesign Premium V3 e animações da Luna preservados sem alteração visual
- [x] Patch validado em clone limpo (`git apply --check`, `git apply`, `git diff --check`)
- [ ] Validação manual final no Windows com `pwsh -NoProfile -File .\Revisar-Lunary-Security.ps1 -Abrir`
- [ ] Build Android (`dev`/`test`/`production`) + validação com `tools/check_play_bundle.py` e teste em aparelho físico (alarmes, notificações, tela bloqueada, AdMob/UMP)
