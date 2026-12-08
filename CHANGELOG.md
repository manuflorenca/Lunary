# Changelog

## 0.1.18 — Gerenciamento seguro dos dados (em testes)

- Redefinição seletiva das configurações preserva perfil, idioma, histórico, matérias e acessório equipado.
- Exclusão integral dos dados locais exige palavra de confirmação, remove cópia interna de recuperação e retorna ao onboarding; backups exportados não são apagados.
- Bloqueio durante estudos e restaurações pendentes; transação SQLite e diário de arquivos permitem concluir a operação após interrupção. Reutiliza a atualização imediata da interface e sincronização de lembretes.
- Testes SQLite e simulados; interface Windows e Android ainda requer validação.

## 0.1.18 — Atualização da interface após restauração (em testes)

- Após confirmação bem-sucedida, recarrega idioma, tema, perfil, cronômetro e preferências de som na mesma janela, retornando ao Início (ou à apresentação inicial se ainda não concluída).
- Reutiliza serviços de áudio e notificações, preserva cópia de recuperação e bloqueio durante estudo. A sincronização nativa de lembretes é solicitada imediatamente. Reinício manual continua como proteção contra restauração incompleta ou falha ao reconstruir a interface.
- Testes simulados do fluxo de interface; execução real Windows/Android pendente.

## 0.1.18 — Correção do fluxo de restauração (em testes)

- Confirmação aplica o backup no banco usado pela interface imediatamente, com cópia de segurança e bloqueio de estudos ativos. Após gravar, a interface exige reinício para recarregar preferências; restaurações incompletas também bloqueiam o uso. O caminho do banco é registrado no terminal para diagnóstico. Nenhuma migração automática entre perfis.

## 0.1.18 — Segurança dos dados (etapa 2, em testes)

- Backup JSON v2 inclui foto, idioma, tema, modo gentil e data inicial da Luna, sons ambientes e lembrete diário, além dos dados existentes. Conquistas e temperamentos são recalculados do histórico e das preferências.
- Backups v1 permanecem importáveis; preferências e foto ausentes são mantidas no aparelho de destino.
- Checkpoints positivos entram na cópia como sessões interrompidas, sem alterar o cronômetro.
- Restauração cria cópia anterior completa, usa transação SQLite e diário durável para concluir a escrita de arquivos após interrupção. Lembretes são reconciliados no aparelho, com permissões locais.
- Backup não criptografado, limite de 20 MB. Testes reais do seletor de arquivos e notificações Android pendentes. Exclusão de dados ainda pendente.

## 0.1.18 — Segurança dos dados (etapa 1, em testes)

- Checkpoints locais no SQLite a cada cinco segundos de estudo e ao pausar; recuperação automática no Histórico ao reabrir, sem contar tempo fechado.
- Conclusão e recuperação usam a mesma chave e transação para evitar duplicação. Descansos não são contabilizados.
- Backup completo e exclusão de dados seguem pendentes. Testes reais em Windows/Android pendentes.

## 0.1.17 — Refinamento visual do onboarding

- Céu em degradê com luz difusa, nuvens em camadas e mascote original em destaque; cabeçalho integrado à cena, contraste e botões refinados.
- Português e English têm dimensões idênticas e marcador de seleção com espaço reservado, sem acrescentar caracteres à etiqueta.
- Cartões de meta com ícones e marca de seleção sem mudar o tamanho; validação explícita e persistência preservadas.
- Sem alterações no banco, dependências, imagens originais ou versão numérica. Teste gráfico no PC/Android pendente.

## 0.1.17 — Revisão visual da apresentação inicial

- Onboarding em área integral do aplicativo, com cabeçalho de progresso, cenário celeste, quatro animações originais da Luna, conteúdo rolável por etapa e ação fixa no rodapé.
- Idioma e meta exigem confirmação explícita; nome vazio só é aceito pelo botão de pular. A apresentação dos modos de estudo é informativa, sem alterar o modo de foco.
- Meta personalizada de 15 minutos a 8 horas, em intervalos de 15 minutos; mantém PT/EN e a persistência anterior.
- Sem alterações no banco de dados, assets, dependências ou versão numérica; testes reais de layout no PC/Android pendentes.

## 0.1.17 — Acabamento profissional (implementação para testes)

- Configurações: seletor Material de horário no Android, estado de lembrete configurado/desativado, confirmação explícita antes de agendar ou mudar horário e cancelamento. O agendamento nativo existente foi preservado; entrega pode sofrer atraso pelo Android.
- Sobre o Lunary: versão, desenvolvedora, privacidade local e créditos técnicos iniciais. Contato e política pública ainda pendentes.
- Estados vazios: Luna animada e orientações nas matérias, estatísticas e conquistas; preservado o Histórico original.
- Apresentação inicial: quatro etapas, incluindo os três modos de estudo, temperamentos, acessórios e conquistas; mantém idioma, nome, meta, opção de pular e a persistência existente.
- Traduções PT/EN, documentação de continuidade e testes simulados.
- Sem mudanças no banco, no áudio, nos assets ou nas dependências. Homologação em Windows/Android pendente.

## 0.1.16 — Base recebida

Código-fonte original do ZIP do GitHub (commit e37707ce15f37acc424ea7c7b373bda4916203ee). Histórico anterior não reconstruído integralmente.
