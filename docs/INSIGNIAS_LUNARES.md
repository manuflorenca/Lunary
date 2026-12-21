# Insígnias Lunares · revisão isolada do Lunary 0.9.0

Base `melhoria-cronometro-navegacao` em `c35e95f0b934a0a732f204ea6611e835fa0da05f`. A main consultada estava em `2cfc4534dbdef7b457df3bd3d4184c6f97e7070a`. O commit adicional preserva o cronômetro circular e o calendário. O conteúdo local de `melhoria-conquistas-desafios` foi preservado em uma cópia separada na branch `melhoria-insignias-minimalistas`. Esta revisão usa a branch isolada `melhoria-jornada-lunar`. O patch cumulativo inclui o sistema anterior porque ele não está no commit-base. Nenhum ajuste de versão, pacote Android, anúncios ou publicação.

## Onde testar

- Perfil → Minha jornada lunar abre a grade de 32 insígnias. Toque em uma para ver a regra, a data de reconhecimento e a recompensa. O botão de ajustes abre os filtros de estado, categoria e raridade. Bloqueadas inclui as que estão em progresso.
- Em Missões, alterne entre Semana, Mês e Histórico. O resumo indica quantas missões foram concluídas. O histórico reúne os prêmios por período. Semana considera segunda a domingo no calendário local. As metas são 180 minutos, quatro dias distintos e quatro focos Pomodoro completos. Mês considera 15 horas, 12 dias distintos e quatro semanas com algum estudo dentro do mês. Os seis desafios são fixos. As lembranças são simbólicas e aparecem no histórico de missões concluídas após o fim do período.
- Fases mantém as cinco fases lunares e a prévia da celebração. A tela de comemoração agrupa os ganhos de uma operação, destaca a maior raridade e mostra as demais conquistas com suas recompensas na área rolável. Continuar minha jornada fica disponível imediatamente. A prévia não concede novas insígnias.
- Perfil → Título do perfil permite escolher e retirar um dos seis títulos permanentes disponíveis mediante progresso. Perfil → Minha Luna mantém os cinco acessórios existentes e a coleira gratuita. Laço, óculos, chapéu, ossinho e coroa correspondem a 1, 10, 25, 50 e 100 horas. Nada é equipado automaticamente por uma conquista.
- Festival das Estrelas é um exemplo **desativado** em `SEASONS`. A regra local é uma hora entre 01 e 14/07/2027. O teste habilita a configuração apenas em memória. Manter o ID e os metadados de eventos antigos no catálogo para ler prêmios já conquistados. Sem evento ativo em produção.

## Implementação e compatibilidade

| Arquivos | Responsabilidade |
| --- | --- |
| services/universe.py | Reaproveita os 20 critérios de services/achievements.py e seus IDs em BADGE_ART, acrescenta 12 critérios, missões, raridades e temporadas. |
| services/lunar_collection.py, services/database.py | Migração aditiva, chaves únicas, direitos e seleção de título. |
| services/backup.py, services/data_management.py | Extensão opcional validada, restauração transacional e limpeza mediante exclusão local explícita. |
| services/pomodoro.py, screens/focus.py | Detectam um ciclo completo sem salto, após o descanso final. Funcionamento anterior do relógio, sons, alarmes e recuperação mantido. |
| services/wardrobe.py, screens/wardrobe.py | Validam e preservam itens por ID, inclusive o equipado na migração. |
| services/achievement_art.py, services/insignia_art.py, services/celebrations.py | Composição vetorial por ID, paletas e celebração agrupada. |
| screens/achievements.py, screens/home.py, screens/profile.py, services/i18n.py | Grade e abas, prévias com cinco medalhas, títulos e textos em português e inglês. |
| tools/play_files.json | Inclui os novos módulos e atualiza os hashes dos arquivos do app. |
| tests/test_universe.py | 22 testes adicionais em relação à base Git de regras, migração, apresentação, temporização e recuperação. |

A tabela lunar_awards guarda uma linha por ID e a data local do primeiro reconhecimento. Os IDs das missões combinam período, início ISO e métrica. A tabela lunar_profile guarda apenas o título escolhido. Não há saldo paralelo de horas. O cálculo usa study_sessions ao montar as telas e nas transições de dados. Não há consulta nova a cada segundo. As contagens antigas que já atingiam marcos de sessões na migração são preservadas.

O progresso inclui dados manuais e sessões recuperadas após confirmação. O diário grava blocos consecutivos, um por dia. A duração longa e a contagem lógica juntam blocos somente quando o UUID5 corresponde à raiz, conforme recovery.daily_parts. As missões usam a duração por data e a conclusão apenas no último bloco. Se alguém editar a data ou excluir a raiz, segmentos sem vínculo verificável ficam separados. Pausas, descansos e checkpoints pendentes não somam estudo. Um ciclo antigo não pode ser provado pela soma de focos. A meta diária compara o melhor dia registrado com a meta atual, pois não há histórico de configurações.

A data exibida para o histórico importado é a do reconhecimento. Vários ganhos simultâneos usam a ordem de registro, sem tentar estimar a cronologia passada. Alterar ou remover uma sessão recalcula o progresso, mas mantém as insígnias e os direitos já reconhecidos. A mesma regra se aplica à meta após mudanças. A fase lunar continua seguindo o total real. O período é reavaliado ao abrir a tela ou atualizar os dados. Se a tela ficar parada à meia-noite, reabra a jornada.

Backups v1 e v2 antigos continuam aceitos. O campo opcional universe do v2 traz prêmios e título. Restaurar une os direitos locais e os do arquivo, conservando a data local em caso de duplicação, e aplica o título salvo se o campo estiver presente. Os dados de estudo e o acessório equipado seguem a restauração existente. Use apenas backups do mesmo perfil. A exclusão explícita de dados remove a coleção. Redefinir preferências a conserva.

## Arte e validação

Em relação à versão minimalista, as mudanças estão em screens/achievements.py, services/celebrations.py, services/i18n.py, tests/test_universe.py, tools/play_files.json e esta documentação. A comemoração recupera o fundo vetorial, a Luna com o acessório equipado e o rodapé fixo da versão anterior. O componente BottomSheet abre em tela cheia. O botão permanece acessível enquanto o conteúdo rola. A medalha corresponde à arte minimalista da coleção.

A referência visual orientou os desenhos originais em SVG. São onze silhuetas com borda dupla fina, símbolos individuais e seis paletas suavizadas. A patinha e o pingente remetem à Luna. Não há downloads ou dependências gráficas novas. Os PNG antigos permanecem disponíveis para compatibilidade. A arte usada no início, perfil, coleção, missão e diálogo passa pelo mesmo componente. Para alterar um símbolo edite DESIGNS em services/insignia_art.py. Os campos de pose antigos são ignorados.

O diálogo destaca a medalha em 5,5% e revela três brilhos breves. A animação respeita os sinais de acessibilidade do SemanticsService. Se a consulta falhar ou demorar mais de um segundo, o diálogo permanece estático. Não há reprodução de áudio. A celebração usa a diferença entre os IDs reconhecidos antes e depois de salvar. O histórico antigo é reconhecido silenciosamente. Não há fila persistente de avisos. Se o aplicativo fechar entre o registro e a exibição, a conquista permanece disponível sem repetir a janela na próxima abertura.

A validação usa Python 3.12 e Flet 1.1.4 com armazenamento temporário. As capturas são do Flet Web em Chromium com dados fictícios e calendário simulado em 20/12/2026. Os exemplos de celebração simulam a entrega de prêmios. A suíte também aciona o fluxo de detecção via SQLite. Validar em Windows e Android físico, incluindo escala de fonte, redução de movimento e retomada após bloqueio. A preparação de arquivos dev/test não produz ou certifica APK/AAB.

## Catálogo de arte e critérios

| ID | Insígnia | Critério | Raridade | Formato e símbolo | Recompensa |
| --- | --- | --- | --- | --- | --- |
| paw | Primeiros passos | Primeira sessão | Comum | Hexágono · Escada e bandeira | Aprendiz Lunar |
| first_focus | Primeiro foco | 1 foco Pomodoro completo | Comum | Hexágono · Cronômetro | Companheiro da Luna |
| start | Pequeno começo | Acumule 10 minutos | Comum | Círculo · Ampulheta | — |
| days3 | Céu iluminado | Estude em 3 dias diferentes | Comum | Arco · Três amanheceres | — |
| free | Voo livre | Salve um estudo no modo Livre | Comum | Losango · Avião de papel | — |
| manual | Diário lunar | Adicione um estudo manualmente | Comum | Placa · Caderno e lápis | — |
| moon | Ao luar | 1 hora estudada | Incomum | Arco · Leitura ao luar | Laço rosa |
| book | Mente curiosa | 3 matérias estudadas | Incomum | Placa · Biblioteca | — |
| timer | Ritual de foco | 5 focos Pomodoro completos | Incomum | Selo · Chama de foco | — |
| calendar | Rotina constante | 3 dias consecutivos | Incomum | Bilhete · Calendário marcado | — |
| steps_10 | Pequenos passos | 10 sessões de estudo | Incomum | Marcador · Trilha | — |
| days7 | Constelação crescente | Estude em 7 dias diferentes | Incomum | Círculo · Sete luzes | — |
| goal | Na medida | Alcance a meta diária atual em um dia | Incomum | Escudo · Alvo diário | — |
| outfit | Estilo da Luna | Equipe um acessório diferente da coleira original | Incomum | Oval · Pingente da Luna | — |
| constellation | Constelação | 7 dias consecutivos | Rara | Arco · Constelação | Guardião das Estrelas |
| star | Estudante dedicada | 10 horas estudadas | Rara | Selo · Estrela guia | Óculos de estudante |
| explorer_5 | Exploradora do saber | 5 matérias estudadas | Rara | Octógono · Bússola | Explorador de Constelações |
| hours5 | Órbita azul | Acumule 5 horas | Rara | Círculo · Planeta em órbita | — |
| focus20 | Pulso lunar | Complete 20 focos Pomodoro | Rara | Hexágono · Pulso de foco | — |
| cycle | Volta completa | Complete um ciclo Pomodoro sem pular etapas, incluindo o descanso final | Rara | Círculo · Ciclo completo | — |
| long | Imersão lunar | Registre 1 hora em uma única sessão | Rara | Losango · Camadas de concentração | — |
| modes | Novos caminhos | Estude em Livre, Contínuo e Pomodoro | Rara | Bilhete · Três caminhos | — |
| bloom_25 | Florescendo | 25 horas estudadas | Épica | Escudo · Broto | Chapéu lunar |
| orbit_14 | Órbita constante | 14 dias consecutivos | Épica | Oval · Órbita dupla | — |
| master_25 | Mestre do tempo | 25 focos Pomodoro completos | Épica | Marcador · Laureado do tempo | Mestre do Foco |
| stellar | Estrela lunar | 50 horas estudadas | Lendária | Arco · Farol estelar | Ossinho |
| trophy | Brilho lunar | 100 horas estudadas | Lendária | Círculo · Troféu | Coroa lunar |
| universe_30 | Universo de dedicação | 30 dias consecutivos | Lendária | Selo · Lua coroada | — |
| shower_100 | Chuva de estrelas | 100 sessões de estudo | Lendária | Losango · Chuva de estrelas | — |
| beyond_250 | Além da Lua | 250 horas estudadas | Celestial | Arco · Além do horizonte | — |
| horizons_500 | Horizontes infinitos | 500 horas estudadas | Celestial | Hexágono · Telescópio | — |
| journey_1000 | Uma jornada lunar | 1.000 horas estudadas | Celestial | Círculo · Lua e patinha | Lenda do Universo Lunary |

## Missões e coleção sazonal

- `festival_demo` · Selo · Lanterna
- `week:seconds` · Hexágono · Pegadas
- `week:days` · Arco · Aurora
- `week:focus` · Losango · Cristal
- `month:seconds` · Oval · Lua de ouro
- `month:days` · Bilhete · Mapa
- `month:weeks` · Círculo · Aurora lunar
