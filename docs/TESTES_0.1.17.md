# Validação — 0.1.17

## Aplicação dos arquivos

O ZIP de atualização contém apenas os arquivos novos/alterados. Extraia na raiz do projeto (pasta que contém `main.py`), mantendo a estrutura das pastas. Antes, confira `git status` e salve alterações locais. Não apague o banco, não desinstale o APK atual para atualizar e faça backup dos dados pelo aplicativo. A versão não inclui alteração do esquema SQLite nem de dependências.

Windows: no ambiente virtual já usado pelo projeto, execute `flet run main.py`. Testes de lógica: `python -m unittest discover -s tests -v`. Para testar o Android, use seu processo habitual de geração de APK e instale como atualização com o mesmo identificador e assinatura.

## Testes manuais pendentes

- [ ] PC: configurações, Sobre, versão 0.1.17, créditos e privacidade; tema claro/escuro e PT/EN.
- [ ] Android: seletor abre, cancelar a seleção não agenda; confirmar a seleção e ativar salva o horário; mudar horário e salvar; desativar; reabrir e conferir estado; testar permissão negada; verificar entrega real da notificação e ausência de duplicatas.
- [ ] Perfil de teste separado (não apagar dados reais): tutorial em quatro etapas; idioma muda ao vivo; voltar, pular, nome, meta e conclusão; telas vazias de matérias, estatísticas, conquistas; histórico mantém estado original. Verificar também filtros e matérias arquivadas.
- [ ] Perfil existente: tutorial não reaparece; dados, acessórios, preferências e histórico permanecem; alternar tema e idioma.
- [ ] Regressão: cronômetro e alarmes no PC/Android (60 s, dispensar, volume, tela bloqueada e app minimizado); sons ambientes; backup.

## Verificações executadas no ambiente de preparação

Compilação sintática Python e cinco testes simulados de lógica (versão e traduções; ativar/alterar/cancelar lembrete; erro de permissão; reabrir lembrete salvo; tutorial e idioma). O Flet 1.1.4 não estava disponível para instalação nesse ambiente. Não houve execução da interface real, teste de APK, publicação ou alteração no GitHub. O serviço de alarmes e o serviço nativo de notificações não foram modificados nesta versão.


## Revisão visual do onboarding (0.1.17)

Aplicar `atualizar_onboarding_lunary_0117.py` com o app fechado, no diretório de `main.py`. O instalador inclui apenas os arquivos da revisão, requer a 0.1.17 já aplicada e cria backup fora do repositório.

- [ ] Perfil temporário: selecionar explicitamente português ou inglês; botão principal bloqueado antes da escolha, textos mudam imediatamente.
- [ ] A segunda etapa explica os modos sem configurar um modo de estudo; verificar rolagem e Luna animada.
- [ ] Nome vazio ou somente espaços não avança; nome válido avança; pular explicitamente funciona.
- [ ] Nenhuma meta selecionada inicialmente; escolher preset ou confirmar meta personalizada; voltar e verificar nome/meta preservados.
- [ ] Rodapé sempre acessível em telas pequenas, inclusive com teclado aberto; cada etapa começa no topo; verificar Android e redimensionamento no PC.
- [ ] Perfil já existente não exibe o tutorial novamente; registros e configurações intactos.

Nesta revisão: seis testes simulados aprovados (incluindo validação e escolha de meta personalizada); execução gráfica real ainda não realizada.

## Refinamento visual do onboarding (0.1.17)

- [ ] Alternar Português / English repetidamente: os dois botões permanecem iguais em altura e largura, sem quebra de linha.
- [ ] Conferir cenas, logo, contraste e posição da Luna em cada etapa, nos dois temas.
- [ ] Em telas menores, verificar rolagem até os últimos elementos e rodapé acessível; testar teclado aberto no nome.
- [ ] Conferir cartões de meta com marca de seleção sem alteração de dimensões.
- [ ] Repetir testes de idioma obrigatório, nome válido ou pular explicitamente, meta obrigatória e confirmação personalizada.

Oito testes simulados (incluindo dimensões configuradas dos controles e SVGs válidos) aprovados. Não houve execução gráfica real, portanto medidas renderizadas, gradientes e adaptação de layout ainda precisam ser conferidos no Flet/Android.
