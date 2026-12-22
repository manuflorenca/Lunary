# 🌙 Lunary — Auditoria Técnica e Otimização de Performance

- **Branch de trabalho:** `otimizacao-performance-lunary`
- **Commit-base exato:** `3d8cd77b4b68a14c578cbb9b023f05ae853808a7` (`Merge pull request #6 from manuflorenca/redesign-lunary-premium`)
- **Base verificada:** inclui integralmente o Redesign Premium V3 (`46ea264`), Lunary Sounds (PR #5), Jornada Lunar e Celebrações (PR #4), Cronômetro Circular e Calendário (PR #3) e Estabilidade/Persistência de Sessões Longas (PR #2).
- **Garantia de preservação:** nenhuma alteração visual no Redesign Premium V3, nenhuma remoção de funcionalidade, nenhuma alteração no motor monotônico do cronômetro, persistência, recuperação ou alarmes Android.

---

## 1. Diagnóstico e Inventário Inicial (Commit `3d8cd77`)

### 1.1. Diferenciação das métricas de tamanho

| Métrica | Antes (`3d8cd77`) | Depois (otimizado) | Diferença | Redução |
|---|---:|---:|---:|---:|
| Repositório `.git` (histórico preservado) | 64.841.956 B (61,84 MiB) | 64.841.956 B (61,84 MiB) | 0 B | 0,0% (histórico intacto) |
| Árvore de trabalho (excl. `.git`) | 37,707,132 B (35.96 MiB) (281 arq.) | 24,110,661 B (22.99 MiB) (254 arq.) | -13,596,471 B (12.97 MiB) | **36.1%** |
| Assets totais (`assets/`) | 33,615,859 B (32.06 MiB) (132 arq.) | 23,027,031 B (21.96 MiB) (123 arq.) | -10,588,828 B (10.10 MiB) | **31.5%** |
| Animações da Luna (48 WebPs, 714 quadros) | 21,394,408 B (20.40 MiB) | 14,780,538 B (14.10 MiB) | -6,613,870 B (6.31 MiB) | **30.9%** |
| Imagens estáticas (`assets/`) | 7,370,046 B (7.03 MiB) (62 arq.) | 3,395,088 B (3.24 MiB) (53 arq.) | -3,974,958 B (3.79 MiB) | **53.9%** |
| Áudios (`assets/sounds/`, OGG + MP3 Windows) | 4,687,833 B (4.47 MiB) (20 arq.) | 4,687,833 B (4.47 MiB) (20 arq.) | 0 B | 0,0% (preservados) |
| Código Python de runtime | 654,702 B (639.4 KiB) (61 arq.) | 628,985 B (614.2 KiB) (57 arq.) | -25,717 B (25.1 KiB) | **3.9%** |
| Arquivos distribuídos Android (não comprimidos) | 31,478,438 B (30.02 MiB) (182 arq.) | 20,156,095 B (19.22 MiB) (151 arq.) | -11,322,343 B (10.80 MiB) | **36.0%** |
| Pacote Android `app.zip` (DEFLATE nível 6) | 30,919,834 B (29.49 MiB) | 19,580,370 B (18.67 MiB) | -11,339,464 B (10.81 MiB) | **36.7%** |
| APK equivalente (build Android) | Não medido neste ambiente | Não medido neste ambiente | — | Economia líquida medida de **-10,81 MiB** no `app.zip` interno |
| AAB equivalente / instalação por dispositivo | Não medido neste ambiente | Não medido neste ambiente | — | Requer Android SDK + `bundletool` no Windows |

### 1.2. Inventário inicial por diretório/categoria

| Diretório ou categoria | Quantidade de arquivos | Tamanho total | Observação |
|---|---:|---:|---|
| `assets/accessories` | 56 | 21.617.597 B (20,62 MiB) | Maior peso do app; `bow/*` e `bravinha` estavam em VP8L lossless; 5 `luna_default.png` não utilizados |
| `assets/sounds` | 20 | 4.687.833 B (4,47 MiB) | 11 OGG (`1,83 MiB`) + 9 MP3 exclusivos do Windows (`2,64 MiB`, fora do pacote Android) |
| `assets/luna` | 17 | 4.293.331 B (4,09 MiB) | 4 PNGs estáticos sem uso (`luna_default`, `bravinha`, `carente`, `triste`) e 5 WebPs em VP8L |
| `experiments` | 15 | 2.985.894 B (2,85 MiB) | Protótipos pré-beta superados; removidos na Fase B |
| `assets` (raiz) | 3 | 1.294.742 B (1,23 MiB) | `icon.png`, `icon_android.png` e `lunary_windows.ico` (excluído do Android) |
| `assets/brand` | 7 | 754.327 B (0,72 MiB) | Camadas da splash e logos horizontais; RGB residual em `alpha=0` limpo sem perdas |
| `assets/achievements` | 25 | 726.061 B (0,69 MiB) | 5 `phase_*.png` usados em runtime; 20 medalhas legadas substituídas por SVG (excluídas do pacote) |
| `screens` | 17 | 344.169 B (0,33 MiB) | Continha 3 scripts `atualizar_darkmode_*`, `placeholder.py` e `subjects.profile_view` mortos |
| `services` | 34 | 270.169 B (0,26 MiB) | Serviços de domínio, SQLite, áudio, notificações e conquistas |
| `tests` | 27 | 199.364 B (0,19 MiB) | Suíte automatizada (242 testes iniciais → 248 finais); excluída do pacote |
| `assets/fonts` | 2 | 163.572 B (0,16 MiB) | `Fredoka.ttf` e licença `Fredoka-OFL.txt` (preservados) |
| `docs` | 24 | 145.509 B (0,14 MiB) | Documentação técnica; excluída do pacote |
| `assets/scenes` | 2 | 78.396 B (0,07 MiB) | Cenários diurno/noturno do Redesign Premium V3 (já em WebP leve; intactos) |
| `tools` | 14 | 62.453 B (0,06 MiB) | Scripts de build, auditoria e manifesto `play_files.json`; excluídos do pacote |
| Raiz + `android-res` + `styles` + `components` | 18 | 83.715 B (0,08 MiB) | `main.py`, `pyproject.toml`, estilos, componentes e recursos nativos Android |

### 1.3. Top 30 maiores arquivos do projeto (baseline `3d8cd77`)

| # | Caminho | Tipo | Tamanho | Finalidade | Utilizado? | Otimização aplicada / avaliada | Risco de remoção |
|---:|---|---|---:|---|---|---|---|
| 1 | `assets/accessories/bow/luna_triste_animated.webp` | `.webp` | 1,784,598 B | Animação WebP da Luna (VP8L original) | Sim | VP8 q=92 alfa lossless → 615,348 B (-65.5%) | Alto (remoção) / Médio (otimização) |
| 2 | `assets/accessories/bow/luna_carente_animated.webp` | `.webp` | 1,740,946 B | Animação WebP da Luna (VP8L original) | Sim | VP8 q=92 alfa lossless → 605,158 B (-65.2%) | Alto (remoção) / Médio (otimização) |
| 3 | `assets/accessories/bow/luna_esperancosa_animated.webp` | `.webp` | 1,584,362 B | Animação WebP da Luna (VP8L original) | Sim | VP8 q=92 alfa lossless → 505,720 B (-68.1%) | Alto (remoção) / Médio (otimização) |
| 4 | `assets/icon.png` | `.png` | 951,410 B | Ícone principal da marca (build launcher) | Sim (build) | Já compacto no nível atual (sem perda mantida) | Alto (identidade/build) |
| 5 | `assets/sounds/windows/rain.mp3` | `.mp3` | 912,865 B | Áudio ambiente MP3 específico para compatibilidade Windows | Sim (Windows) | Preservado (excluído do pacote Android) | Alto (quebra áudio Windows) |
| 6 | `experiments/luna_layer_prototype/reconstructed.webp` | `.webp` | 850,850 B | Protótipo experimental pré-beta | Não | Removido na Fase B | Baixo |
| 7 | `experiments/luna_layer_prototype/accessory_overlay.webp` | `.webp` | 830,492 B | Protótipo experimental pré-beta | Não | Removido na Fase B | Baixo |
| 8 | `assets/accessories/glasses/luna_triste_animated.webp` | `.webp` | 657,620 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 9 | `assets/accessories/glasses/luna_carente_animated.webp` | `.webp` | 646,700 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 10 | `assets/sounds/rain.ogg` | `.ogg` | 617,380 B | Áudio ambiente OGG Vorbis (mono 22 kHz ~43 kbps) | Sim (Android/Web) | Já otimizado; preservado para manter loops | Alto (risco nos loops) |
| 11 | `assets/accessories/scarf/luna_triste_animated.webp` | `.webp` | 602,552 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 12 | `assets/accessories/scarf/luna_carente_animated.webp` | `.webp` | 597,946 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 13 | `assets/luna/luna_triste_animated.webp` | `.webp` | 594,120 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 14 | `assets/luna/luna_carente_animated.webp` | `.webp` | 589,410 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 15 | `assets/accessories/glasses/luna_default.png` | `.png` | 584,387 B | Ilustração estática legada (substituída por WebP animado) | Não | Removido na Fase B | Baixo |
| 16 | `assets/accessories/bow/luna_default.png` | `.png` | 579,337 B | Ilustração estática legada (substituída por WebP animado) | Não | Removido na Fase B | Baixo |
| 17 | `assets/accessories/scarf/luna_default.png` | `.png` | 570,576 B | Ilustração estática legada (substituída por WebP animado) | Não | Removido na Fase B | Baixo |
| 18 | `assets/luna/luna_default.png` | `.png` | 568,173 B | Ilustração estática legada (substituída por WebP animado) | Não | Removido na Fase B | Baixo |
| 19 | `assets/accessories/crown/luna_triste_animated.webp` | `.webp` | 551,306 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 20 | `assets/accessories/crown/luna_carente_animated.webp` | `.webp` | 548,932 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 21 | `assets/accessories/glasses/luna_esperancosa_animated.webp` | `.webp` | 532,166 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 22 | `assets/accessories/bow/luna_studying_animated.webp` | `.webp` | 513,594 B | Animação WebP da Luna (VP8L original) | Sim | VP8 q=92 alfa lossless → 154,294 B (-70.0%) | Alto (remoção) / Médio (otimização) |
| 23 | `assets/accessories/bow/luna_idle.webp` | `.webp` | 490,488 B | Animação WebP da Luna (VP8L original) | Sim | VP8 q=92 alfa lossless → 195,034 B (-60.2%) | Alto (remoção) / Médio (otimização) |
| 24 | `assets/accessories/crown/luna_esperancosa_animated.webp` | `.webp` | 475,628 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 25 | `assets/accessories/hat/luna_triste_animated.webp` | `.webp` | 471,426 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 26 | `assets/accessories/crown/luna_default.png` | `.png` | 468,410 B | Ilustração estática legada (substituída por WebP animado) | Não | Removido na Fase B | Baixo |
| 27 | `assets/accessories/hat/luna_carente_animated.webp` | `.webp` | 468,056 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 28 | `assets/accessories/scarf/luna_esperancosa_animated.webp` | `.webp` | 467,092 B | Animação WebP da Luna (VP8 já otimizado) | Sim | Preservado sem recodificação (evita perda de geração) | Alto (remoção) |
| 29 | `assets/accessories/glasses/luna_bravinha_animated.webp` | `.webp` | 446,260 B | Animação WebP da Luna (VP8L original) | Sim | VP8 q=92 alfa lossless → 141,714 B (-68.2%) | Alto (remoção) / Médio (otimização) |
| 30 | `assets/accessories/bow/luna_bravinha_animated.webp` | `.webp` | 442,504 B | Animação WebP da Luna (VP8L original) | Sim | VP8 q=92 alfa lossless → 140,476 B (-68.3%) | Alto (remoção) / Médio (otimização) |

---

## 2. Gargalos Identificados e Otimizações Implementadas

### 2.1. Classificação de risco e decisões

- **Baixo risco (implementado):**
  - Remoção de 28 arquivos comprovadamente sem uso (`6,58 MiB`) e imports não utilizados.
  - Remoção de `screens/subjects.py:profile_view` (código morto nunca importado).
  - Exclusão apenas do empacotamento dos 20 PNGs legados de conquistas (`585 KiB`) e de `assets/lunary_windows.ico` (`134 KiB`) no manifesto Android.
  - Otimização 100% visualmente sem perdas (`max_rgb_diff = 0`, `max_alpha_diff = 0`) de 8 PNGs ativos (zerando RGB sujo em `alpha == 0` + `optipng -o4 -strip all`).
- **Médio risco (implementado com validação automatizada e visual):**
  - Normalização das **17 animações WebP em VP8L** (acidentalmente sem compressão de cor) para **VP8 `q=92` com canal alfa 100% sem perdas (`alpha_q=100`)**, igualando o padrão das outras 31 animações já aprovadas.
  - Imports preguiçosos de telas em `main.py` via wrappers de módulo (reduzindo o import frio em **-15,1%**).
  - Leitura leve sem bloqueio `get_equipped_accessory()` em `services/wardrobe.py`, eliminando varreduras completas de `study_sessions` e travas `BEGIN IMMEDIATE` a cada chamada de `dressed_src()`, `animated_luna()`, `home_view()` e `focus_view()`.
  - Consolidação `get_home_metrics()` + `mood_from_metrics()`, reduzindo conexões SQLite na abertura da Home de **9 → 4** (**-55,6%**).
  - Agregação direta no SQLite (`GROUP BY study_date, subject`) em `services/statistics.py` para `Semana`, `Mês` e `Ano` (reduzindo tempo em 100k sessões de `6,72 ms → 2,08 ms`, **-69,0%**).
  - Unificação da varredura de `study_sessions` em `services/universe.py` e transação `BEGIN` (só adquire bloqueio de escrita quando há novo prêmio a gravar).
  - Reuso da conexão aberta em `_ensure_schema(db)` (`services/history.py`) e leitura sem DDL em `get_profile_photo()` (`screens/profile.py`).
  - Cache de layout em `screens/focus.py:refresh_clock()`, `progress.update()` no loop de 30 passos de `screens/splash.py`, atualização pontual de células no calendário (`screens/statistics.py`), cache de cores de matérias no `CozyPicker` (`screens/history.py`) e intervalo ocioso de 15 s (mantendo 5 s em sessão ativa) em `LivingHome.watch_scene()`.
- **Alto risco (NÃO implementado — propostas futuras dependentes de autorização):**
  1. Empacotamento legado Android (`--android-legacy-packaging`) para comprimir as 77 bibliotecas nativas `.so` (exige validação em dispositivo/emulador de páginas 16 KiB).
  2. Publicação exclusiva via AAB com splits por ABI (já suportada pelo fluxo `tools/play.ps1 -Mode production`; nenhuma ABI foi removida).
  3. Remoção de `Pillow` caso a foto de perfil seja substituída por pipeline nativo Flutter (atualmente necessária para `prepare_photo()` e validação offline de backups).
  4. Regras R8/ProGuard customizadas ou stripping manual da stdlib Python (risco de quebrar imports dinâmicos do Flet/plugins).

---

## 3. Relatório de Arquivos Removidos, Excluídos do Pacote e Preservados

### 3.1. Remoção segura (removidos do Git e do empacotamento)

| Caminho | Tamanho original | Motivo | Evidência de não uso | Impacto | Risco | Recuperação |
|---|---:|---|---|---|---|---|
| `assets/accessories/bow/luna_default.png` | 579,337 B | Asset legado inalcançável em runtime | 0 chamadas a dressed_src('luna/luna_default.png'); componentes usam WebP animado | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `assets/accessories/crown/luna_default.png` | 468,410 B | Asset legado inalcançável em runtime | 0 chamadas a dressed_src('luna/luna_default.png') | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `assets/accessories/glasses/luna_default.png` | 584,387 B | Asset legado inalcançável em runtime | 0 chamadas a dressed_src('luna/luna_default.png') | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `assets/accessories/hat/luna_default.png` | 387,530 B | Asset legado inalcançável em runtime | 0 chamadas a dressed_src('luna/luna_default.png') | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `assets/accessories/scarf/luna_default.png` | 570,576 B | Asset legado inalcançável em runtime | 0 chamadas a dressed_src('luna/luna_default.png') | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `assets/luna/luna_default.png` | 568,173 B | Usado apenas na função morta subjects.profile_view e fallback inalcançável | screens/subjects.py:profile_view nunca importada; fallback migrado para luna_front.png | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `assets/luna/luna_bravinha.png` | 100,470 B | PNG estático substituído por luna_bravinha_animated.webp | 0 referências no código, testes ou ferramentas | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `assets/luna/luna_carente.png` | 146,178 B | PNG estático substituído por luna_carente_animated.webp | 0 referências no código, testes ou ferramentas | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `assets/luna/luna_triste.png` | 158,264 B | PNG estático substituído por luna_triste_animated.webp | 0 referências no código, testes ou ferramentas | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `screens/placeholder.py` | 1,110 B | Protótipo de tela 'Em desenvolvimento' | 0 imports no app ou testes; constava em play_files.json | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `screens/atualizar_darkmode_foco.py` | 2,799 B | Script pontual legado de migração de tema | 0 imports; já constava na lista de exclusão do pyproject.toml | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `screens/atualizar_darkmode_secundarias.py` | 5,146 B | Script pontual legado de migração de tema | 0 imports; já constava na lista de exclusão do pyproject.toml | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `screens/atualizar_darkmode_telas.py` | 7,794 B | Script pontual legado de migração de tema | 0 imports; já constava na lista de exclusão do pyproject.toml | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |
| `experiments/* (15 arquivos)` | 2,985,894 B | Protótipos pré-beta (audio_ogg, luna_layer_prototype, webp_q90) | OGG já está em produção; camadas descartadas no relatório anterior; 0 dependências de testes | Menor tamanho no repo e pacote | Baixo | `git checkout 3d8cd77 -- <caminho>` |

### 3.2. Exclusão apenas do empacotamento (preservados no Git)

- **20 PNGs legados de conquistas** em `assets/achievements/` (`beyond_250.png`, `bloom_25.png`, `book.png`, `calendar.png`, `constellation.png`, `explorer_5.png`, `first_focus.png`, `horizons_500.png`, `journey_1000.png`, `master_25.png`, `moon.png`, `orbit_14.png`, `paw.png`, `shower_100.png`, `star.png`, `stellar.png`, `steps_10.png`, `timer.png`, `trophy.png`, `universe_30.png` — **598.950 B / 585 KiB**): substituídos por SVGs em `services/insignia_art.py`, mas mantidos no Git porque `tests/test_medium_0120.py` valida sua existência em disco. Excluídos de `pyproject.toml` e `tools/play_files.json`.
- **`assets/lunary_windows.ico` (137.718 B / 134,5 KiB):** utilizado exclusivamente em `sys.platform == "win32"` (`main.py`). Preservado no Git e no build Windows; excluído do manifesto Android `tools/play_files.json`.
- **`assets/sounds/windows/*.mp3` (9 arquivos — 2.764.973 B / 2,64 MiB):** indispensáveis no Windows (`services/ambient.py`); preservados no Git e excluídos do pacote Android `tools/play_files.json`.
- **`docs/`, `tests/`, `tools/`, `experiments`, `README.md`, `CHANGELOG.md`:** preservados no Git e mantidos em `[tool.flet.app].exclude`.

### 3.3. Arquivos preservados por segurança

- Todas as **31 animações WebP já em VP8** (sem recompressão de geração).
- Todos os **20 arquivos de áudio** (11 OGG + 9 MP3 Windows) — loops, compatibilidade Windows e alarmes Android 100% intocados.
- `assets/achievements/phase_0.png` a `phase_4.png` (utilizados por `phase_image()`).
- `assets/scenes/lunar-room-day.webp` e `lunar-room-night.webp` (78 KiB no total; Redesign Premium V3 intacto).
- `assets/icon.png`, `assets/icon_android.png`, `assets/fonts/Fredoka.ttf` e `assets/fonts/Fredoka-OFL.txt`.
- `assets/luna/luna_front.png`, `luna_celebrating.png`, `luna_esperancosa.png`, `luna_sleeping.png`, `luna_studying.png` (todos com referências reais verificadas).
- `components/luna.py` (mantido por compatibilidade de módulo, com fallback atualizado para `luna/luna_front.png`).

---

## 4. Relatório de Assets Otimizados

> **Sobre a verificação de qualidade perceptível nos 17 WebPs VP8:** nenhuma das 31 animações que já estavam em VP8 foi recodificada. Apenas as 17 animações salvas acidentalmente em VP8L (sem compressão de cor) foram convertidas para o mesmo formato VP8 (`cwebp -q 92 -alpha_q 100 -m 4 + webpmux`), com canal alfa **100% sem perdas** (`max_alpha_diff = 0`). Cada quadro foi compositado sobre os fundos reais dos temas claro (`#F8F2F1`) e escuro (`#211B2B`) e comparado contra o original; todos atingiram **PSNR mínimo entre 41,82 dB e 46,71 dB** (acima do limiar típico de transparência perceptual de ~40 dB) e passaram na comparação visual completa nas telas reais. Como se trata de compressão com perdas nos canais RGB (alfa sem perdas), trata-se de equivalência perceptual verificada, e não identidade bit-a-bit.

| Caminho | Formato original | Formato final | Dim. orig. | Dim. final | Tamanho original | Tamanho final | Economia | Método | Quadros / Duração | Validação visual |
|---|---|---|---|---|---:|---:|---:|---|---|---|
| `assets/accessories/scarf.png` | PNG | PNG | 336x142 | 336x142 | 8,909 B | 8,734 B | -175 B (2.0%) | Zero RGB em alpha=0 + optipng -o4 -strip all (lossless visual) | N/A | max_rgb_diff=0 (claro/escuro), max_alpha_diff=0 |
| `assets/brand/lunary_clouds.png` | PNG | PNG | 941x392 | 941x392 | 221,727 B | 175,047 B | -46,680 B (21.1%) | Zero RGB em alpha=0 + optipng -o4 -strip all (lossless visual) | N/A | max_rgb_diff=0 (claro/escuro), max_alpha_diff=0 |
| `assets/brand/lunary_details.png` | PNG | PNG | 505x412 | 505x412 | 118,074 B | 22,128 B | -95,946 B (81.3%) | Zero RGB em alpha=0 + optipng -o4 -strip all (lossless visual) | N/A | max_rgb_diff=0 (claro/escuro), max_alpha_diff=0 |
| `assets/brand/lunary_horizontal.png` | PNG | PNG | 338x99 | 338x99 | 38,683 B | 34,369 B | -4,314 B (11.2%) | Zero RGB em alpha=0 + optipng -o4 -strip all (lossless visual) | N/A | max_rgb_diff=0 (claro/escuro), max_alpha_diff=0 |
| `assets/brand/lunary_horizontal_dark.png` | PNG | PNG | 335x98 | 335x98 | 19,614 B | 15,065 B | -4,549 B (23.2%) | Zero RGB em alpha=0 + optipng -o4 -strip all (lossless visual) | N/A | max_rgb_diff=0 (claro/escuro), max_alpha_diff=0 |
| `assets/brand/lunary_luna.png` | PNG | PNG | 505x412 | 505x412 | 119,056 B | 40,797 B | -78,259 B (65.7%) | Zero RGB em alpha=0 + optipng -o4 -strip all (lossless visual) | N/A | max_rgb_diff=0 (claro/escuro), max_alpha_diff=0 |
| `assets/brand/lunary_moon.png` | PNG | PNG | 505x412 | 505x412 | 117,942 B | 15,867 B | -102,075 B (86.5%) | Zero RGB em alpha=0 + optipng -o4 -strip all (lossless visual) | N/A | max_rgb_diff=0 (claro/escuro), max_alpha_diff=0 |
| `assets/brand/lunary_wordmark.png` | PNG | PNG | 505x412 | 505x412 | 119,231 B | 39,596 B | -79,635 B (66.8%) | Zero RGB em alpha=0 + optipng -o4 -strip all (lossless visual) | N/A | max_rgb_diff=0 (claro/escuro), max_alpha_diff=0 |
| `assets/accessories/bow/luna_bravinha_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 480x480 | 480x480 | 442,504 B | 140,476 B | -302,028 B (68.3%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 6 quadros preservados (1420 ms, loop=0) | minPSNR=45.51 dB (claro/escuro), max_alpha_diff=0, 6 quadros, 1420 ms, loop=0 |
| `assets/accessories/bow/luna_carente_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 480x480 | 480x480 | 1,740,946 B | 605,158 B | -1,135,788 B (65.2%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 16 quadros preservados (2240 ms, loop=0) | minPSNR=44.77 dB (claro/escuro), max_alpha_diff=0, 16 quadros, 2240 ms, loop=0 |
| `assets/accessories/bow/luna_celebrating_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 313x313 | 313x313 | 430,748 B | 170,128 B | -260,620 B (60.5%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 16 quadros preservados (1280 ms, loop=0) | minPSNR=41.82 dB (claro/escuro), max_alpha_diff=0, 16 quadros, 1280 ms, loop=0 |
| `assets/accessories/bow/luna_esperancosa_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 480x480 | 480x480 | 1,584,362 B | 505,720 B | -1,078,642 B (68.1%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 17 quadros preservados (2880 ms, loop=0) | minPSNR=44.51 dB (claro/escuro), max_alpha_diff=0, 17 quadros, 2880 ms, loop=0 |
| `assets/accessories/bow/luna_idle.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 313x313 | 313x313 | 490,488 B | 195,034 B | -295,454 B (60.2%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 16 quadros preservados (1920 ms, loop=0) | minPSNR=42.92 dB (claro/escuro), max_alpha_diff=0, 16 quadros, 1920 ms, loop=0 |
| `assets/accessories/bow/luna_sleeping_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 318x318 | 318x318 | 441,652 B | 146,872 B | -294,780 B (66.7%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 16 quadros preservados (2560 ms, loop=0) | minPSNR=43.87 dB (claro/escuro), max_alpha_diff=0, 16 quadros, 2560 ms, loop=0 |
| `assets/accessories/bow/luna_studying_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 315x311 | 315x311 | 513,594 B | 154,294 B | -359,300 B (70.0%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 16 quadros preservados (1920 ms, loop=0) | minPSNR=43.47 dB (claro/escuro), max_alpha_diff=0, 16 quadros, 1920 ms, loop=0 |
| `assets/accessories/bow/luna_triste_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 480x480 | 480x480 | 1,784,598 B | 615,348 B | -1,169,250 B (65.5%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 16 quadros preservados (2560 ms, loop=0) | minPSNR=44.76 dB (claro/escuro), max_alpha_diff=0, 16 quadros, 2560 ms, loop=0 |
| `assets/accessories/crown/luna_bravinha_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 480x480 | 480x480 | 360,178 B | 128,594 B | -231,584 B (64.3%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 6 quadros preservados (1420 ms, loop=0) | minPSNR=45.86 dB (claro/escuro), max_alpha_diff=0, 6 quadros, 1420 ms, loop=0 |
| `assets/accessories/glasses/luna_bravinha_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 480x480 | 480x480 | 446,260 B | 141,714 B | -304,546 B (68.2%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 6 quadros preservados (1420 ms, loop=0) | minPSNR=45.67 dB (claro/escuro), max_alpha_diff=0, 6 quadros, 1420 ms, loop=0 |
| `assets/accessories/hat/luna_bravinha_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 480x480 | 480x480 | 365,094 B | 125,136 B | -239,958 B (65.7%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 6 quadros preservados (1420 ms, loop=0) | minPSNR=45.58 dB (claro/escuro), max_alpha_diff=0, 6 quadros, 1420 ms, loop=0 |
| `assets/accessories/scarf/luna_bravinha_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 480x480 | 480x480 | 411,882 B | 126,330 B | -285,552 B (69.3%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 6 quadros preservados (1420 ms, loop=0) | minPSNR=46.44 dB (claro/escuro), max_alpha_diff=0, 6 quadros, 1420 ms, loop=0 |
| `assets/luna/luna_bravinha_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 480x480 | 480x480 | 396,294 B | 121,468 B | -274,826 B (69.3%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 6 quadros preservados (1420 ms, loop=0) | minPSNR=46.71 dB (claro/escuro), max_alpha_diff=0, 6 quadros, 1420 ms, loop=0 |
| `assets/luna/luna_celebrating_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 313x313 | 313x313 | 197,330 B | 139,088 B | -58,242 B (29.5%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 16 quadros preservados (1280 ms, loop=0) | minPSNR=43.18 dB (claro/escuro), max_alpha_diff=0, 16 quadros, 1280 ms, loop=0 |
| `assets/luna/luna_idle.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 313x313 | 313x313 | 241,812 B | 164,080 B | -77,732 B (32.1%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 16 quadros preservados (1920 ms, loop=0) | minPSNR=44.52 dB (claro/escuro), max_alpha_diff=0, 16 quadros, 1920 ms, loop=0 |
| `assets/luna/luna_sleeping_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 318x318 | 318x318 | 214,868 B | 116,432 B | -98,436 B (45.8%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 16 quadros preservados (2560 ms, loop=0) | minPSNR=46.00 dB (claro/escuro), max_alpha_diff=0, 16 quadros, 2560 ms, loop=0 |
| `assets/luna/luna_studying_animated.webp` | WebP VP8L | WebP VP8 q=92 (alfa lossless) | 315x311 | 315x311 | 262,434 B | 115,302 B | -147,132 B (56.1%) | cwebp -q 92 -alpha_q 100 -m 4 + webpmux (RGB zerado em alpha=0) | 16 quadros preservados (1920 ms, loop=0) | minPSNR=45.50 dB (claro/escuro), max_alpha_diff=0, 16 quadros, 1920 ms, loop=0 |

---

## 5. Dependências Analisadas

- **`pyproject.toml` (produção):** `flet==1.1.4`, `flet-audio==1.1.4`, `flet-notifications==1.1.4`, `Pillow==13.0.0`. Todas as 4 são comprovadamente utilizadas (`Pillow` faz decode, EXIF transpose, crop/resize, remoção de EXIF e validação de foto em `screens/profile.py:prepare_photo` e `services/backup.py`, já com import sob demanda). Versões estáveis preservadas integralmente.
- **`requirements.txt` (ambiente de desenvolvimento):** mantém os pins do ambiente local (incluindo `flet-cli`, `flet-desktop`, `flet-web`, `flet-ads`); o empacotamento Android usa `pyproject.toml` (`tools/prepare_play_build.py`).

---

## 6. Benchmarks Antes e Depois

Mesma metodologia, mesma máquina Linux (Python 3.12.16, Flet 1.1.4, banco sintético com 300 sessões em 90 dias para telas e 1k/10k/100k para `tools/benchmark_sqlite.py`):

| Métrica | Antes | Depois | Diferença | Redução percentual |
|---|---:|---:|---:|---:|
| Tamanho dos assets (`assets/`) | 33,615,859 B | 23,027,031 B | -10,588,828 B | **31.5%** |
| Tamanho das animações (48 WebPs) | 21,394,408 B | 14,780,538 B | -6,613,870 B | **30.9%** |
| Tamanho das imagens estáticas | 7,370,046 B | 3,395,088 B | -3,974,958 B | **53.9%** |
| Tamanho dos áudios | 4,687,833 B | 4,687,833 B | 0 B | 0,0% (preservado) |
| Tamanho do código runtime | 654,702 B | 628,985 B | -25,717 B | **3.9%** |
| Arquivos distribuídos (`app.zip`) | 182 arq. (30,919,834 B) | 151 arq. (19,580,370 B) | -31 arq. (-11,339,464 B) | **36.7%** |
| APK equivalente | Não medido neste ambiente | Não medido neste ambiente | — | — |
| AAB equivalente | Não medido neste ambiente | Não medido neste ambiente | — | — |
| Inicialização (import frio `main.py`, mediana 5x) | 524.6 ms | 445.4 ms | -79.2 ms | **15.1%** |
| Abertura tela Início claro (mediana 10x / conexões DB) | 19.73 ms / 9 con. | 16.26 ms / 4 con. | -3.47 ms / -5 con. | **17.6%** (-55,6% con.) |
| Abertura tela Início escuro (mediana 10x / conexões DB) | 19.72 ms / 9 con. | 16.78 ms / 4 con. | -2.94 ms / -5 con. | **14.9%** (-55,6% con.) |
| Abertura tela Dados — Ano (mediana 10x / conexões DB) | 20.92 ms / 4 con. | 18.89 ms / 3 con. | -2.03 ms / -1 con. | **9.7%** (-25,0% con.) |
| SQLite `estatísticas/gráfico` (1.000 / 100.000 sessões) | 1,00 ms / 6,72 ms | 0,47 ms / 2,08 ms | -0,53 ms / -4,64 ms | **53,0% / 69,0%** |
| Navegação repetida 30 ciclos (delta heap Python / pico) | +3.6 KiB / 4456.1 KiB | +3.7 KiB / 4453.5 KiB | Estável (sem vazamento) | — |
| RAM em repouso (dispositivo real) | Não medido neste ambiente | Não medido neste ambiente | — | — |
| RAM durante estudo (dispositivo real) | Não medido neste ambiente | Não medido neste ambiente | — | — |
| CPU durante animações (dispositivo real) | Não medido neste ambiente | Não medido neste ambiente | — | — |
| Fluidez/FPS das animações (dispositivo real) | Não medido neste ambiente | Não medido neste ambiente | — | — |

---

## 7. Comparação Visual Obrigatória (10 Telas — `390x844` @ 2x)

Capturas geradas com o mesmo renderizador Flet 1.1.4 Web + Playwright, mesmos dados fictícios, acessório `bow` equipado e horário controlado:

| Tela | Dimensões | Pixels idênticos | Diferença ≤ 4/255 | MAE | PSNR (dB) | Observação |
|---|---|---:|---:|---:|---:|---|
| 1. Início (tema claro, cenário diurno) | `780x1688` | 93.31% | 99.79% | 0.125 | 51.75 | Diferença restrita à fase do quadro animado da Luna WebP |
| 2. Início (tema escuro, cenário noturno) | `780x1688` | 90.57% | 93.96% | 2.179 | 26.28 | Diferença restrita à fase do quadro animado da Luna WebP |
| 3. Foco (cronômetro circular + Luna) | `780x1688` | 97.31% | 99.93% | 0.052 | 55.99 | Diferença restrita à fase do quadro animado da Luna WebP |
| 4. Dados (gráficos + calendário mensal) | `780x1688` | 100.00% | 100.00% | 0.000 | inf | Idêntico pixel a pixel |
| 5. Histórico | `780x1688` | 100.00% | 100.00% | 0.000 | inf | Idêntico pixel a pixel |
| 6. Perfil | `780x1688` | 100.00% | 100.00% | 0.000 | inf | Idêntico pixel a pixel |
| 7. Jornada Lunar / Conquistas | `780x1688` | 100.00% | 100.00% | 0.000 | inf | Idêntico pixel a pixel |
| 8. Guarda-roupa / Minha Luna | `780x1688` | 96.07% | 99.89% | 0.075 | 54.36 | Diferença restrita à fase do quadro animado da Luna WebP |
| 9. Lunary Sounds | `780x1688` | 100.00% | 100.00% | 0.000 | inf | Idêntico pixel a pixel |
| 10. Celebração de conquista | `780x1688` | 95.30% | 97.77% | 0.768 | 31.29 | Diferença restrita à fase do quadro animado da Luna WebP |

---

## 8. Resultados dos Testes Automatizados

- **Antes (baseline `3d8cd77`):** `Ran 242 tests in 51.707s — OK`
- **Depois (otimizado):** `Ran 248 tests in 49.906s — OK` (todos os 242 testes originais sem enfraquecimento + 6 novos testes em `tests/test_performance_optimization.py`)
- **Integridade do patch em clone limpo:** verificado com `git apply --check`, `git apply`, `git diff --check`, suíte completa de 248 testes e `tools/prepare_play_build.py`.

---

## 9. Limitações, Riscos Pendentes e Instruções de Validação Android / Windows

1. **Ambiente de execução desta auditoria:** Linux sem Android SDK, sem dispositivo físico Android e sem saída de áudio Windows. Portanto, APK/AAB final, RAM/CPU/bateria em aparelho, FPS real das animações e reprodução auditiva real no Windows/Android precisam ser validados na máquina Windows do projeto.
2. **Validação rápida no Windows (script incluso no pacote):**
   ```powershell
   .\Revisar-Lunary-Performance.ps1 -Abrir
   ```
3. **Validação Android no Windows:**
   - Gerar builds via `tools/play.ps1 -Mode dev -Code <N>` (APK) e `tools/play.ps1 -Mode production -Code <N>` (AAB).
   - Medir APK/AAB com `python tools/analyze_android_artifact.py <arquivo>` e tamanho por dispositivo com `bundletool get-size total`.
   - Em aparelho físico/emulador: medir abertura (`adb shell am start -W`), RAM (`adb shell dumpsys meminfo com.manuflorenca.lunary`), fluidez das animações da Luna com todos os acessórios, sons ambientes (chuva, loop, troca de faixa, volume), cronômetro com tela bloqueada, alarmes e recuperação.
