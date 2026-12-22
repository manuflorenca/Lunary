# Lunary · redesign premium V3

Branch `redesign-lunary-premium`, base `e839a3b0c329cbd430a64e96f00e65e0f8fbcb25`. A verificação reversa confirmou que a V2 já estava aplicada antes das mudanças. O patch cumulativo inclui V1, V2 e V3.

| Tela | Acabamento da V3 |
|---|---|
| Histórico | Resumo horizontal, filtro compacto, cartão de sessão com duração e ações acessíveis. Registrar estudo compartilha o gradiente e acabamento de Começar a estudar. |
| Perfil | Avatar horizontal, edição discreta e seletor de títulos em lavanda. Jornada Lunar usa a arte original da fase. Os atalhos e a seção de insígnias continuam acessíveis. |
| Dados | Cabeçalho integrado ao fundo, cartão principal com gráfico e indicadores mais discretos. O calendário mensal e a distribuição por matérias foram preservados. |

Foram reutilizados o gradiente, as superfícies, o cabeçalho com os assets de logo originais, a tipografia e a paleta da V2. Os indicadores têm os mesmos ícones de Início. Tempo usa `ft.Icons.ACCESS_TIME`, sessões usa `ft.Icons.LAYERS_OUTLINED` e sequência usa `ft.Icons.LOCAL_FIRE_DEPARTMENT_OUTLINED`.

O escopo da V3 se limita a `screens/history.py`, `screens/profile.py`, `screens/statistics.py`, `styles/premium.py`, ao inventário e a este documento. Início, navbar, arquivos originais da Luna, cenários e serviços são idênticos aos da V2. Nenhuma regra, função de callback, cálculo ou mecanismo de persistência foi alterado. A V3 não adiciona assets. Os dois cenários da V1 estão incluídos no patch binário.

## Verificação

Os 242 testes passaram antes das mudanças e passaram depois em um clone limpo no Linux. Os perfis de preparação Android dev e test foram conferidos. As capturas usam Flet Web, Chromium e dados fictícios, com exemplos de 320, 360, 390, 430 e 850 px. A largura desktop é simulada no navegador. Windows nativo, build final de APK e Android físico continuam pendentes.

## Revisão no Windows

Extraia todo o ZIP e execute no PowerShell 7.4, com Git e Python 3.12 disponíveis.

```powershell
pwsh -NoProfile -File .\Revisar-Lunary-Redesign-V3.ps1 -Abrir
```

O script localiza o patch ao lado do próprio arquivo, confere SHA-256 e commit-base, cria o clone isolado e roda a suíte antes de abrir. Os dados de testes e visualização ficam separados. A main foi preservada, sem commit, push ou merge.
