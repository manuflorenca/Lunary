# Changelog

## 0.9.0 — Beta Oficial

- Primeira versão Beta pública para Android.
- Assinatura digital oficial de produção.
- APK ARM64 de aproximadamente 89,56 MiB.
- Imagens e animações otimizadas sem perdas.
- Integração definitiva dos áudios OGG.
- Otimização das consultas SQLite.
- Melhorias de processamento e memória.
- Cálculo mais eficiente das conquistas e do humor da Luna.
- Backup JSON mais compacto.
- 114 testes automatizados aprovados.
- Validação manual em dispositivo Android.


## Fase avançada de otimização (em revisão)

- Menos 701.544 bytes nos recursos, preservando RGBA e tempos de animação.
- Consultas resumidas para conquistas e humor, importação tardia do Pillow e JSON de backup compacto.
- Mocks portáveis de relógio, análise de APK e variantes isoladas OGG, FLAC e WebP para teste.
- Medidas do APK experimental e benchmarks em [Relatório avançado](docs/RELATORIO_OTIMIZACAO_AVANCADA.md).

## Otimização — etapa 3 experimental

- Adicionado modo de teste OGG a ser preparado somente em clone separado, mais instruções PowerShell para testar no Windows e gerar APK ARM64.
- Dois protótipos WebP q90 com medições de transparência, duração e erro de cor, e protótipo visual de camadas Luna/acessório.
- Excluídos `docs`, `tests`, `tools` e `experiments` do pacote Flet por configuração suportada; `assets` segue incluído.
- Corrigida a soma inicial dos assets e adicionados testes para a exclusão de distribuição.

## Otimização — etapa 2

- Recompressão sem perdas de 45 PNGs, preservando pixel a pixel, com economia de 284.347 bytes nos assets.
- Protótipos OGG de áudio separados dos recursos usados pelo app, sem substituir WAVs.
- Adicionado analisador de APK/AAB e documentação PowerShell para builds e inspeção Android.
- Suíte aprovada com 109 testes. Builds e reprodução em aparelhos reais permanecem pendentes.

## Auditoria de otimização — etapa inicial

- Registrado diagnóstico e métricas do checkout em `docs/RELATORIO_OTIMIZACAO.md`.
- Suíte automatizada aprovada com dados temporários; builds Android, medições em dispositivo e otimizações de mídia/dependências seguem pendentes de validação.

## 0.1.20 — Prioridade alta (parte 1, em testes)

- Lembrete Android sugerido às 19h na primeira abertura após onboarding/atualização, com permissão do sistema e respeito a escolhas posteriores.
- Tela Meus dados com ações de backup agrupadas, seção de informações expansível e exclusão destacada. Mesmos serviços de segurança.
- Áudios reais e animação bravinha pendentes; não alterados nesta revisão.

## 0.1.20 — Refinamento mobile (prioridade essencial, em testes)

- Notificação silenciosa de cronômetro nativo Android (Livre crescente; Contínuo e Pomodoro regressivos), com ID separado, cancelada ao pausar/encerrar, e expiração nativa para etapas temporizadas. Não é serviço de primeiro plano; permissões e testes reais pendentes.
- Botão voltar do Android usa confirmação da View e histórico das abas, sem recriar o cronômetro.
- Luna sem estudos no primeiro dia não permanece feliz apenas pela regra de boas-vindas; humor calculado com histórico atualizado.

## 0.1.20 — Refinamento mobile (prioridade média, em testes)

- Link do Instagram da desenvolvedora em Sobre o Lunary.
- Perfil mantém apenas o lápis para edição de nome e foto.
- Dez novas conquistas, com variações das medalhas originais e traduções PT/EN. Recalculadas pelo histórico atual, sem migração de dados.
- Próximas etapas: essenciais (notificação de foco, voltar Android e temperamento); altas (lembretes, animação, sons reais e backup).

## 0.1.19 — Segundo plano (etapa 4, em testes)

- Android: checkpoint ao ocultar/reabrir, relógio monotônico que inclui suspensão quando disponível, atualizações visuais do cronômetro suspensas enquanto oculto e reconciliação no retorno. Fase limitada à duração planejada; se o processo morrer, apenas checkpoints gravados são recuperados.
- Aviso nativo independente dos lembretes, agendado ao entrar em segundo plano para fases com prazo; cancelado no retorno e na abertura de novo processo. Usa alarme exato se autorizado, senão aproximado; respeita avisos visuais e som. Tenta reproduzir WAV de 60 segundos se o Python continuar ativo; evita reiniciar o mesmo áudio no retorno. Não garante áudio de 60 segundos com tela bloqueada.
- Validar APK, permissões, Doze, áudio e entrega em aparelhos reais antes do Beta.

## 0.1.19 — SQLite (etapa 3, em testes)

- Histórico usa filtros, contagem, soma e paginação no SQLite; somente até 20 sessões e os totais dos dias visíveis chegam à interface.
- Índice aditivo por matéria e data; leitura não inicia transação de escrita quando a migração está concluída. Ordenação por instante preserva fusos e microssegundos.
- Estatísticas consultam apenas o período escolhido; humor da Luna recebe totais agrupados por dia. Backup e recuperação mantêm o formato e as tabelas existentes.
- Testes de SQLite em banco temporário; medições reais e segundo plano ainda pendentes.

## 0.1.19 — Memória (etapa 2, em testes)

- Histórico monta até 20 cartões por página, substitui os controles ao navegar e mantém os totais e filtros de todos os registros. Totais diários não são cortados quando um dia ocupa duas páginas.
- Referências locais da animação de abertura são liberadas depois da apresentação.
- A consulta ainda carrega os registros do SQLite; otimização de consultas e medição real de RAM continuam pendentes.

## 0.1.19 — Otimização (etapa 1, em testes)

- Cronômetro aguarda o próximo segundo monotônico em vez de consultar a cada 250 ms; mantém recuperação a cada cinco segundos, pausas, conclusão e alarmes.
- Cenário de foco consulta dia/noite a cada 30 s; Início reúne cenário e humor em uma verificação a cada 5 s. Animações WebP não são alteradas.
- Redução teórica de despertares dos loops, não medição de bateria. Validar em Windows e Android, inclusive tela bloqueada; memória, SQLite e segundo plano seguem pendentes.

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
