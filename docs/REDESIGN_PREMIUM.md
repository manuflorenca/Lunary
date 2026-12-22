# Lunary · redesign premium

## Base e objetivo

A branch local `redesign-lunary-premium` acompanha a branch de mesmo nome no GitHub. Ambas partem de `e839a3b0c329cbd430a64e96f00e65e0f8fbcb25`. A base é também a revisão verificada de `origin/main`. Ela inclui a Jornada Lunar (`c8ccf20f1f408f211f0a7104032e4fb2c2064c7f`, PR 4) e as correções finais do Lunary Sounds (`511da2db7d79e0e8157e9a7689dbbf6d38ee0e89`, PR 5). A cópia anterior de áudio foi preservada. O trabalho ficou em um clone dedicado sem commit, push ou merge.

## Identidade visual

| Papel | Claro | Escuro |
|---|---|---|
| Fundo | `#F8F2F1` | `#211B2B` |
| Superfície | `#FFFCF9` | `#30263A` |
| Lavanda | `#EDE0F2` | `#3C3048` |
| Acento | `#79588F` | `#D7C1E6` |
| Texto | `#493253` | `#F4EDF7` |
| Texto secundário | `#71637A` | `#C0B2CA` |
| Progresso | `#A66AC8` | `#C8A3E0` |

Fredoka, já incluída no projeto, permanece nos títulos e no relógio. Os textos informativos usam a fonte padrão local do cliente. A versão anterior apontava para arquivos Nunito ausentes no checkout. A logo continua usando os PNG originais de cada tema. Diálogos, formulários, folhas inferiores e navbar usam o tema compartilhado. A navbar permanece uma barra Material de largura integral, com as cinco abas, destaque lavanda e a área segura já existente. Sua seleção usa a cápsula e o rótulo do widget Material, que diferem da seleção ilustrada da referência.

Dois cenários independentes foram gerados com a imagem aprovada como referência. As versões de dia e noite foram recortadas e exportadas em WebP de 720 × 960 em `assets/scenes/`. A camada ilustra a janela arqueada, livros, plantas, lâmpada e almofadas. Ela não inclui Luna, textos ou controles. A hora local segue determinando a cena em Início e Foco. A paleta e a máscara de contraste seguem o tema. A Luna aparece com a pose e o acessório da sessão, então pode diferir da pose da imagem aprovada.

## Telas e preservação

- **Início.** Logo, alternância de tema, saudação, cenário e Luna em camadas do Flet. Corações e acessório mantêm as regras existentes. O anel da meta e os indicadores de tempo, sessões e sequência usam consultas existentes. A contagem de sessões corresponde ao filtro Dia de Dados. O botão fica no cartão da meta e conserva o retorno ao estudo ativo. A Jornada Lunar e a coleção continuam acessíveis.
- **Foco.** Cena integrada ao cartão, anel circular, superfície e contraste atualizados. As animações de estudo, descanso e celebração usam a seleção original. Pomodoro, Livre, Contínuo, pausas, alarmes, ciclos, navegação e gravação de sessões mantêm suas implementações.
- **Dados e Histórico.** Filtros, calendário, gráfico, resumo, sessões, edição, exclusão e registro manual mantêm suas ações e regras. Dados perdeu frases decorativas e o cartão motivacional ilustrado. Os estados vazios informativos continuam presentes.
- **Perfil, Matérias e Metas.** Superfícies, atalhos, cartões e formulários usam a paleta compartilhada. Foto, título, progresso e rotas continuam disponíveis.
- **Jornada Lunar, Celebração e Guarda-roupa.** Coleção, Missões e Fases mantêm suas seções. As insígnias e recompensas permanecem. A celebração em tela cheia usa a mesma arte e animação com fundo ajustado. O camarim ganhou cenário e contorno para o item equipado.
- **Lunary Sounds, Preferências, Backup e Privacidade.** Painéis, controles e linhas usam a paleta. Player, áudios, troca de faixas, consentimento, alertas e os formatos de backup foram preservados.
- **Onboarding e Splash.** Fundos, campos e botões usam o novo esquema. Etapas do onboarding, logo, timeline e entrada permanecem.

A revisão visual toca `styles/`, `components/navbar.py`, as telas listadas, as cores da apresentação de `services/celebrations.py` e o inventário de distribuição. Os caminhos de cálculo, anúncios, configurações Android, versão e SQLite ficaram fora do patch. As rotinas existentes de mudança do cenário e animação foram reaproveitadas.

## Verificação

- Suíte inicial e final com **240 testes** em Linux. A verificação final usa clone limpo e armazenamento temporário.
- As capturas foram renderizadas em Chromium com o Flet Web. O banco é fictício. Os estados de foco longo, pausa e Pomodoro usam relógio controlado para reprodução. A captura noturna seleciona a arte noturna no cenário de demonstração. As larguras são 320, 360, 390 e 430 px.
- Os dois novos assets somam **78.396 bytes** antes do empacotamento. Cada cenário decodifica até aproximadamente 2,64 MiB em RGBA na resolução fornecida, além da memória de cache do cliente. Logo, frames, áudios, ícone do app e configurações nativas são idênticos aos da base.
- Os perfis Android dev e test são preparados pelo inventário. Ainda faltam build final, verificação de desempenho, área segura, áudio e notificações em Android físico e execução nativa no Windows. O Chromium offline pode registrar tentativas de carregar fontes auxiliares do próprio Flutter para glifos ausentes. Fredoka e os cenários são empacotados localmente.

## Revisão isolada no Windows

Extraia o ZIP completo e execute a partir da pasta extraída, com Git, Python 3.12 e PowerShell 7.4.

```powershell
pwsh -NoProfile -File .\Revisar-Lunary-Redesign.ps1 -Abrir
```

Sem `-Abrir`, o processo para após a suíte. O script valida o SHA-256 do patch e o commit-base, confere o inventário e aplica o patch no índice de uma cópia isolada. Os logs e dados de teste são gravados na pasta de revisão. Se o remoto avançar ou algum teste falhar, o script interrompe a revisão e informa o motivo.
