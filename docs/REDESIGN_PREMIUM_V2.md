# Lunary · redesign premium V2

## Base e escopo

A V2 continua o trabalho aprovado na branch `redesign-lunary-premium`, sobre o commit `e839a3b0c329cbd430a64e96f00e65e0f8fbcb25`. A verificação reversa da primeira entrega confirmou que ela já estava aplicada. O patch V2 inclui a V1 e este refinamento em uma única aplicação sobre o commit original. As alterações locais foram preservadas.

Em relação à V1, o código de apresentação mudou em `screens/statistics.py` e `screens/home.py`. `services/statistics.py` ganhou a leitura mensal da mesma fonte de totais diários. O inventário e os testes foram atualizados. A V2 não acrescenta imagens nem substitui os assets da V1.

## Dados

O cabeçalho usa a logo original do tema e uma superfície de creme e lavanda. O seletor conserva Dia, Semana, Mês e Ano. Seu destaque usa lavanda. O gráfico, o total do período e o intervalo de datas agora dividem um cartão. A pequena decoração lunar é composta com ícones do Flet. Sessões e média usam superfícies suaves com ícones de contorno. A distribuição por matéria continua abaixo do calendário.

A referência mostra a aba Mês selecionada com rótulos de uma semana e números ilustrativos. O aplicativo mantém os intervalos reais de cada filtro. O eixo e as alturas usam a mesma escala automática da V1. As cores pastel distinguem terços do maior valor exibido, e o roxo escuro marca a barra selecionada. A barra selecionada continua mostrando a duração exata. O calendário usa contornos independentes para hoje e seleção.

A grade mensal usa segunda-feira como primeira coluna. Todos os dias do mês são exibidos, inclusive futuros, que ficam sem interação e sem intensidade de estudo. A seta anterior pode consultar meses antigos. A seta seguinte para no mês atual. A classificação continua com os limiares existentes de 30 minutos, uma hora e duas horas. A legenda e o detalhe da data selecionada foram preservados.

## Início

Na V1, a máscara inferior saía praticamente transparente até 71% da altura e concentrava a mudança para a cor de fundo nos últimos 29%. No escuro, isso fazia a imagem clara terminar em uma faixa. A máscara nova começa a reduzir a luz antes e usa pontos intermediários com a própria cor do fundo. Ela permanece atrás da Luna. As cenas de dia e noite, a lógica de horário, a logo e todas as animações são as mesmas. A máscara do tema claro continua intacta.

O cartão Minha Jornada Lunar reaproveita a arte das fases da coleção e mostra fase, nível, tempo acumulado, progresso, percentual e próxima meta. A barra fica mais fina e o acabamento usa creme no claro e ameixa no escuro. O cartão conserva o comportamento de toque da V1.

## Verificação

- Antes das alterações, 240 testes no Linux. Com a V2, 242 testes, incluindo grade de 28, 29, 30 e 31 dias, seis linhas, registros antigos e filtros.
- As capturas mostram controles reais do Flet Web no Chromium, com banco fictício, nas larguras de 320, 360, 390, 430 e 850 px. O desktop de 850 px é uma simulação no navegador. A captura da primeira versão serviu de evidência para a faixa escura.
- O patch cumulativo aplica em um clone limpo, inclui os dois cenários WebP da V1 e os perfis Android dev e test preparam os arquivos pelo inventário.
- A validação nativa no Windows, a compilação de APK e os testes em Android físico permanecem pendentes.

## Revisar no Windows

Extraia o ZIP completo e execute a partir da pasta extraída, com Git, PowerShell 7.4 e Python 3.12 disponíveis.

```powershell
pwsh -NoProfile -File .\Revisar-Lunary-Redesign-V2.ps1 -Abrir
```

O script cria um clone separado, verifica o SHA-256 e o commit-base, aplica o patch uma vez e roda a suíte com armazenamento isolado. Se houver falha, preserva o log e interrompe antes de abrir o app. A revisão não altera a main e não faz commit, push ou merge.
