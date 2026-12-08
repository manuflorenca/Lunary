# Lunary — contexto de desenvolvimento

**Transforme tempo em progresso.** Seu pequeno universo de estudos.

Aplicativo offline-first de organização e produtividade para estudantes. Luna é a mascote inspirada em uma cachorrinha real; a experiência combina hábitos de estudo, personalização e conquistas, com visual cozy, lunar, minimalista e acolhedor. Desenvolvedora: Manu Florença (conforme README original). Tipografia: Fredoka e Nunito. Paleta: `styles/colors.py` e `styles/appearance.py`.

## Base técnica

Python, Flet 1.1.4, Flet Audio 1.1.4, Flet Notifications 1.1.4, Pillow 13.0.0, SQLite. Android mínimo API 24, alvo configurado API 36, organização `com.manuflorenca`. `main.py` coordena a navegação. `screens/` contém as telas, `services/` a lógica/persistência, `components/` componentes visuais e `assets/` os recursos originais. A versão é registrada em `pyproject.toml` e `services/version.py` (teste confere igualdade).

## Funcionalidades a preservar

Cronômetro Livre, Contínuo e Pomodoro; pausas e ciclos; matérias; histórico e estatísticas; metas; Luna e temperamentos, modo gentil, acessórios, fases lunares e medalhas; temas claro/escuro; sons ambientes e alertas; perfil, backup e português/inglês. Dados no diretório `FLET_APP_STORAGE_DATA` ou `~/.lunary` (não no repositório). Lembretes Android: `services/native_alerts.py` programa 30 dias e renova ao abrir o app. Os alarmes de foco/descanso têm arquivos WAV e limite de 60 s; audibilidade real em Android ainda requer teste.

## Princípios

Não remover funcionalidades sem aprovação. Preservar assets, identidade, idiomas, dados e compatibilidade. Priorizar acabamento, estabilidade e publicação em vez de novas funcionalidades complexas. Nunca incluir dados de usuários, senhas, tokens ou chaves de assinatura no Git. Não considerar uma versão homologada sem testes reais. Atualizar esta documentação e o changelog a cada versão.

## Roadmap

- **0.1.17 — Acabamento:** Sobre, seletor de horário, estados vazios, apresentação inicial. Implementação preparada; homologação pendente.
- **0.1.18 — Segurança dos dados:** recuperação automática de tempo interrompido (implementada para testes); backup completo v2 (implementado para testes); exclusão de dados com confirmação e redefinição seletiva (implementadas para testes).
- **0.1.19 — Otimização:** redução de consultas dos loops, paginação visual e consultas paginadas no SQLite e reconciliação de segundo plano com checkpoint no Android e aviso nativo de fase (quatro etapas implementadas para testes); medições de RAM/bateria, APK, alarmes e tela bloqueada pendentes.
- **0.1.20 — Refinamento mobile:** prioridades médias primeiro (Instagram, edição de perfil e dez novas conquistas), depois essenciais (notificação de foco, voltar Android, atualização do temperamento) e altas (lembretes, Luna bravinha, sons reais com licença e tela de backup). Testes reais pendentes.
- **0.9.0 — Beta:** política de privacidade, página da Play Store, AAB assinado, testes em celulares, teste fechado, correções. Revalidar requisitos atuais (API, páginas de 16 KB, testes e licenças) nesta fase; não afirmar conformidade antecipadamente.
- **1.0.0 — Lançamento:** revisão final, aprovação e publicação.
- **Após lançamento:** 1.1 combinação de acessórios e coleções sazonais; 1.2 sons ambientes; 1.3 widgets; 1.4 idiomas; 2.0 sincronização.

Marketing: "Transforme tempo em progresso. Sua jornada de estudos, uma estrelinha de cada vez." Destacar Luna como companheira; preparar banner, capturas, descrições PT/EN, vídeo e e-mail de suporte.

## Gerenciamento de dados (0.1.18)
Em Perfil → Meus dados, a redefinição preserva nome, foto, idioma, histórico, matérias e acessório equipado; restaura meta, tema, cronômetro, sons, avisos e modo gentil. A exclusão total exige APAGAR (DELETE em inglês), limpa histórico, perfil, preferências e cópia de recuperação interna, repõe matérias padrão e abre o onboarding. Backups exportados não são excluídos. As duas operações bloqueiam estudos ativos e restaurações pendentes, usam transação SQLite e o diário de arquivos existente e solicitam a sincronização de lembretes. Não constitui apagamento forense do dispositivo. Validar interface e cancelamento real dos lembretes em Android.

## Prioridade essencial (0.1.20)
Notificação Android de estudo usa cronômetro nativo, não uma postagem por segundo; depende da permissão, pode ser dispensada pelo Android e não garante execução após encerramento do processo. Etapas com duração expiram; Livre pode ficar visível até próxima abertura se o processo morrer. Pausa e término cancelam o aviso. Voltar navega entre abas visitadas e submenus sem recriar Foco. Humor é recalculado a partir do banco, sem exceção de felicidade no primeiro dia sem estudo. Validar APK e botão físico/gestual.

## Prioridade alta — parte 1 (0.1.20)
Lembrete diário às 19h tentado uma vez no Android após a apresentação ou primeira abertura após atualizar. Horários já configurados são preservados. A marca local de tentativa permanece após redefinição/exclusão para não voltar a solicitar permissão sem escolha; não é exportada no backup. Em instalações antigas não há distinção entre nunca ativado e cancelado antes desta revisão. Permissão negada não é solicitada novamente automaticamente; ativação manual continua possível. Redesign de Meus dados mantém validação e confirmações anteriores. Gravações licenciadas e correção da arte bravinha ainda pendentes.
